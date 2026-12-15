/* Retry an unavailable entity using HA's native update action. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright-core');

async function main() {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH || undefined,
    headless:true,args:['--no-sandbox']});
  try {
    const page = await browser.newPage();
    await page.setContent('<main></main>');
    await page.addScriptTag({content:fs.readFileSync(path.resolve(__dirname,
      '../custom_components/illumination_ble/www/illumination-light-card.js'),'utf8')});
    await page.evaluate(() => {
      window.card = document.createElement('illumination-light-card');
      card.setConfig({entity:'light.tree'});
      window.calls = [];
      window.fixture = {
        locale:{language:'en'},
        states:{},
        callService(domain, service, data) {
          return new Promise((resolve,reject) => calls.push({domain,service,data,resolve,reject}));
        },
      };
      window.publish = (state, error=null) => {
        fixture.states['light.tree'] = {state,attributes:{brightness:128,
          effect_list:['off','waves'],connection_error:error}};
        card.hass = fixture;
      };
      publish('unavailable','Bluetooth connection timed out');
      document.querySelector('main').append(card);
    });
    const view = () => page.evaluate(() => ({
      retry:card.shadowRoot.querySelector('[data-action=reconnect]')?.textContent ?? null,
      retryDisabled:card.shadowRoot.querySelector('[data-action=reconnect]')?.disabled ?? null,
      controlsDisabled:[...card.shadowRoot.querySelectorAll('button:not([data-action=reconnect]),input,select')]
        .every(element => element.disabled),
      subtitle:card.shadowRoot.querySelector('.subtitle').textContent,
      error:card.shadowRoot.querySelector('[role=alert]')?.textContent ?? null,
    }));
    const click = () => page.evaluate(() => card.shadowRoot.querySelector('[data-action=reconnect]').click());

    assert.deepEqual(await view(),{
      retry:'Retry connection',retryDisabled:false,controlsDisabled:true,
      subtitle:'Unavailable. Retrying automatically.',error:'Bluetooth connection timed out',
    });
    for (const [language,label] of Object.entries({pl:'Połącz ponownie',de:'Erneut verbinden',
      es:'Reintentar conexión',en:'Retry connection'})) {
      await page.evaluate(language => {fixture.locale.language=language;card.hass=fixture;},language);
      assert.equal((await view()).retry,label);
    }
    await click();
    assert.deepEqual(await page.evaluate(() => {
      const {domain,service,data}=calls[0];return {domain,service,data};
    }),{domain:'homeassistant',service:'update_entity',data:{entity_id:'light.tree'}});
    assert.deepEqual(await view(),{
      retry:'Connecting…',retryDisabled:true,controlsDisabled:true,subtitle:'Connecting…',error:null,
    });
    await click();
    assert.equal(await page.evaluate(() => calls.length),1); // No duplicate request while pending.
    await page.evaluate(() => {publish('on');calls[0].resolve();});
    assert.equal((await view()).retry,null);
    assert.equal((await view()).controlsDisabled,false);
    assert.equal((await view()).error,null);

    await page.evaluate(() => publish('unavailable','Bluetooth connection timed out'));
    await click();
    await page.evaluate(() => calls[1].reject(new Error('Adapter disconnected')));
    assert.equal((await view()).error,'Adapter disconnected');
    assert.equal((await view()).retryDisabled,false);
    assert.equal((await view()).controlsDisabled,true);
    await click();
    assert.equal((await view()).error,null);
    // HA can complete the refresh service while the device is still unavailable.
    await page.evaluate(() => calls[2].resolve());
    assert.equal((await view()).error,'Bluetooth connection timed out');
    assert.equal((await view()).retryDisabled,false);
    assert.equal(await page.evaluate(() => calls.length),3);
    console.log('Reconnect UI: four languages, native update action, pending state, recovery and failures passed.');
  } finally { await browser.close(); }
}
main().catch(error => {console.error(error);process.exitCode=1;});
