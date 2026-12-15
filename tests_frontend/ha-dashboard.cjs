/* Test real HA startup, resource loading, scoped registries and idle rendering.
 * Creates its own HA, fake light and temporary account. Never uses the user's HA.
 * Requires Docker and a Playwright Chromium installation (or CHROMIUM_PATH).
 */
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const {chromium} = require('playwright-core');

const image = process.env.HA_TEST_IMAGE || 'ghcr.io/home-assistant/home-assistant:2026.9.2';
const container = `illumination-ui-${crypto.randomBytes(6).toString('hex')}`;
const config = fs.mkdtempSync(path.join(os.tmpdir(), 'illumination-ui-'));
const docker = (...args) => execFileSync('docker', args, {encoding:'utf8', stdio:['ignore','pipe','pipe']}).trim();
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
let browser;
let started = false;

async function post(base, endpoint, data, token) {
  const response = await fetch(base + endpoint, {method:'POST', headers:{'Content-Type':'application/json',
    ...(token ? {Authorization:`Bearer ${token}`} : {})}, body:JSON.stringify(data)});
  assert.equal(response.status, 200, `Test onboarding failed: ${endpoint} (${response.status})`);
  return response.json();
}

async function main() {
  const component = path.resolve(__dirname, '../custom_components/illumination_ble');
  fs.cpSync(component, path.join(config,'custom_components/illumination_ble'),
    {recursive:true, filter: source => !source.includes('__pycache__')});
  fs.writeFileSync(path.join(config,'configuration.yaml'), `homeassistant:
  name: Illumination UI Test
  latitude: 52.23
  longitude: 21.01
  elevation: 100
  unit_system: metric
  time_zone: Europe/Warsaw
  country: PL
frontend:
config:
http:
  server_port: 8123
lovelace:
`);
  const bootstrap = `import json
from pathlib import Path
from homeassistant.config_entries import ConfigEntry
entry=ConfigEntry(version=1,minor_version=1,domain="illumination_ble",title="I Illumination",
 data={"devices":{"12:34:56:78:9A:BC":"Test lights"},"create_dashboard":True},options={},
 source="user",unique_id="illumination_ble",discovery_keys={},subentries_data=[])
root=Path("/config/.storage"); root.mkdir(exist_ok=True)
(root/"core.config_entries").write_text(json.dumps({"version":1,"minor_version":5,
 "key":"core.config_entries","data":{"entries":[entry.as_dict()]}}))`;
  docker('run','--rm','--network','none','-v',`${config}:/config`,'--entrypoint','python',image,'-c',bootstrap);
  docker('run','-d','--name',container,'-p','127.0.0.1::8123','-v',`${config}:/config`,image);
  started = true;
  const port = docker('inspect','--format','{{(index (index .NetworkSettings.Ports "8123/tcp") 0).HostPort}}',container);
  const base = `http://127.0.0.1:${port}`;
  let ready = false;
  for(let i=0;i<90;i++) {
    try { if((await fetch(base+'/api/onboarding')).ok) {ready=true;break;} } catch {}
    await delay(1000);
  }
  assert.ok(ready, 'Temporary HA did not start');
  const created = await post(base,'/api/onboarding/users',{name:'UI test',username:'ui-test',
    password:crypto.randomUUID(),language:'en',client_id:base+'/'});
  const auth = await fetch(base+'/auth/token',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},
    body:new URLSearchParams({grant_type:'authorization_code',code:created.auth_code,client_id:base+'/'})});
  assert.ok(auth.ok, 'Could not authenticate temporary test account');
  const tokens = await auth.json();
  for(const step of ['core_config','analytics','integration']) {
    await post(base,`/api/onboarding/${step}`,{client_id:base+'/',redirect_uri:base+'/'},tokens.access_token);
  }
  // HTTP/onboarding can start before config entries register their panels.
  // Navigating too early gets HA's plain 404 page, which never boots the app.
  let panelReady=false;
  for(let i=0;i<60;i++) {
    if((await fetch(base+'/illumination-lights/lights')).ok) {panelReady=true;break;}
    await delay(1000);
  }
  assert.ok(panelReady,'The integration did not register its dashboard panel');
  browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH || undefined,
    headless:true,args:['--no-sandbox']});
  const context = await browser.newContext();
  await context.addInitScript(({tokens,base}) => localStorage.setItem('hassTokens',JSON.stringify({
    ...tokens,hassUrl:base,client_id:base+'/',expires:Date.now()+tokens.expires_in*1000})),{tokens,base});
  const page = await context.newPage();
  await page.goto(base+'/illumination-lights/lights',{waitUntil:'domcontentloaded'});
  // The registry can be replaced during startup. Check after HA has initialized,
  // rather than accepting a definition seen briefly before the scoped polyfill.
  try {
    await page.waitForFunction(() => {
      let cards=0;
      const visit=root=>{for(const element of root.querySelectorAll('*')){
        if(element.localName.startsWith('illumination-') && element.shadowRoot?.textContent) cards++;
        if(element.shadowRoot) visit(element.shadowRoot);
      }};
      visit(document);
      return cards===3;
    },undefined,{timeout:30000});
  } catch(error) {
    console.error(await page.evaluate(()=>({path:location.pathname,
      lightDefined:!!customElements.get('illumination-light-card'),
      textDefined:!!customElements.get('illumination-dashboard-text'),text:document.body.innerText.slice(0,200)})));
    throw error;
  }
  await delay(5000);
  const state = await page.evaluate(() => {
    const errors = [], cards = [];
    const visit = root => {
      for(const element of root.querySelectorAll('*')) {
        if(element.localName==='hui-error-card') errors.push(element._config?.message || 'Configuration error');
        if(element.localName.startsWith('illumination-')) cards.push({type:element.localName,rendered:!!element.shadowRoot?.textContent});
        if(element.shadowRoot) visit(element.shadowRoot);
      }
    };
    visit(document);
    return {light:!!customElements.get('illumination-light-card'),
      text:!!customElements.get('illumination-dashboard-text'),errors,cards};
  });
  assert.ok(state.light && state.text, 'Card definitions were lost during HA startup');
  assert.deepEqual(state.errors, [], 'HA rendered configuration errors');
  assert.equal(state.cards.length,3,'Expected a header, light control and footer');
  assert.ok(state.cards.every(card=>card.rendered));
  const unavailable = await page.evaluate(() => {
    let card;
    const visit = root => {
      for (const element of root.querySelectorAll('*')) {
        if (element.localName === 'illumination-light-card') card = element;
        if (element.shadowRoot) visit(element.shadowRoot);
      }
    };
    visit(document);
    return {
      retryEnabled:card.shadowRoot.querySelector('[data-action=reconnect]')?.disabled === false,
      error:card.shadowRoot.querySelector('[role=alert]')?.textContent,
    };
  });
  assert.equal(unavailable.retryEnabled,true,'Unavailable cards must allow a manual retry');
  assert.match(unavailable.error,/outside Bluetooth range/,'HA must expose the connection error on unavailable entities');
  const retryResult = await page.evaluate(async () => {
    let card;
    const visit = root => {
      for (const element of root.querySelectorAll('*')) {
        if (element.localName === 'illumination-light-card') card = element;
        if (element.shadowRoot) visit(element.shadowRoot);
      }
    };
    visit(document);
    return new Promise(resolve => {
      const timeout = setTimeout(() => resolve({ok:false,error:'Native retry action did not finish'}),10000);
      const original = card._hass.callService.bind(card._hass);
      card._hass = {...card._hass,callService:async (...args) => {
        try {
          const result = await original(...args);
          clearTimeout(timeout);
          resolve({ok:true,domain:args[0],service:args[1],entity:args[2].entity_id});
          return result;
        } catch (error) {
          clearTimeout(timeout);
          resolve({ok:false,error:String(error)});
          throw error;
        }
      }};
      card.shadowRoot.querySelector('[data-action=reconnect]').click();
    });
  });
  assert.equal(retryResult.ok,true,JSON.stringify(retryResult));
  assert.equal(retryResult.domain,'homeassistant');
  assert.equal(retryResult.service,'update_entity');
  assert.ok(retryResult.entity.startsWith('light.'));
  const cdp = await context.newCDPSession(page);
  await cdp.send('Performance.enable');
  const duration = async() => (await cdp.send('Performance.getMetrics')).metrics.find(m=>m.name==='TaskDuration').value;
  await page.evaluate(() => {
    window.__illuminationRenders=0;
    for(const name of ['illumination-light-card','illumination-dashboard-text']) {
      const prototype=customElements.get(name).prototype;
      const original=prototype._render;
      prototype._render=function(...args){window.__illuminationRenders++;return original.apply(this,args);};
    }
  });
  const before=await duration();
  await delay(3000);
  const cpuSeconds=(await duration())-before;
  const renders=await page.evaluate(()=>window.__illuminationRenders);
  assert.ok(renders<=3,`Unexpected idle render loop: ${renders} renders in 3 seconds`);
  console.log(JSON.stringify({ha: image, cards:state.cards.length,configurationErrors:0,idleSeconds:3,
    mainThreadSeconds:cpuSeconds,customRenders:renders}));
}

main().catch(error=>{
  console.error(error);
  if(started) {try {console.error(docker('logs','--tail','70',container));}catch{}}
  process.exitCode=1;
}).finally(async()=>{
  if(browser) await browser.close();
  if(started) {try {docker('rm','-f',container);}catch{}}
  // HA writes root-owned files. Clean only the generated temporary fixture.
  try {
    docker('run','--rm','--network','none','-v',`${config}:/cleanup`,'--entrypoint','python',image,'-c',
      'from pathlib import Path; import shutil; [(shutil.rmtree(p) if p.is_dir() else p.unlink()) for p in Path("/cleanup").iterdir()]');
    fs.rmdirSync(config);
  }catch{console.error('Temporary test files remain at',config);}
});
