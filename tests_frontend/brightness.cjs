/* Exercise delayed HA service replies and state pushes in the real card DOM. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright-core');

async function main() {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH || undefined,
    headless:true,args:['--no-sandbox']});
  try {
    const page = await browser.newPage();
    await page.clock.install();
    await page.setContent('<main></main>');
    await page.addScriptTag({content:fs.readFileSync(path.resolve(__dirname,
      '../custom_components/illumination_ble/www/illumination-light-card.js'),'utf8')});
    await page.evaluate(() => {
      window.card = document.createElement('illumination-light-card');
      card.setConfig({entity:'light.tree'});
      window.calls = [];
      window.fixture = {
        language:'en',
        states:{'light.tree':{state:'on',attributes:{brightness:51,effect:'off'}}},
        callService(domain, service, data) {
          return new Promise((resolve,reject) => calls.push({domain,service,data,resolve,reject}));
        },
      };
      window.publish = (percent, stored=false) => {
        fixture.states['light.tree'] = {state:'on',attributes:{
          [stored ? 'stored_brightness' : 'brightness']:Math.round(percent*255/100),
          effect:stored ? 'waves' : 'off',
        }};
        card.hass = fixture;
      };
      card.hass = fixture;
      document.querySelector('main').append(card);
    });
    const change = percent => page.evaluate(percent => {
      const input = card.shadowRoot.querySelector('#brightness');
      if(input.disabled) throw new Error('Brightness control is unexpectedly disabled');
      input.value = percent;
      input.dispatchEvent(new Event('input',{bubbles:true}));
      input.dispatchEvent(new Event('change',{bubbles:true}));
    },percent);
    const display = () => page.evaluate(() => ({
      value:Number(card.shadowRoot.querySelector('#brightness').value),
      percent:card.shadowRoot.querySelector('.percent').textContent,
      busy:card.shadowRoot.querySelector('#brightness').disabled,
      error:card.shadowRoot.querySelector('[role=alert]')?.textContent || null,
    }));
    const expect = async (value,busy,error=null) => assert.deepEqual(await display(),
      {value,percent:`${value}%`,busy,error});
    const publish = (percent,stored=false) => page.evaluate(({percent,stored}) => publish(percent,stored),{percent,stored});
    const resolve = () => page.evaluate(() => calls.at(-1).resolve());

    await expect(20,false);
    await change(73);
    await expect(73,true); // Must not jump to the old 20% on release.
    assert.deepEqual(await page.evaluate(() => calls[0].data),{entity_id:'light.tree',brightness_pct:73});
    await publish(40);
    await expect(73,true); // A stale state frame must not replace the selection.
    await resolve();
    await expect(73,false); // Service completion can arrive before state confirmation.
    await publish(73);
    await expect(73,false);
    await publish(25);
    await expect(25,false); // Later external changes work after confirmation.

    await change(61);
    await page.evaluate(() => calls.at(-1).reject(new Error('Device unavailable')));
    await expect(25,false,'Device unavailable');

    await change(86);
    await publish(86);
    await expect(86,true); // State confirmation can also arrive first.
    await resolve();
    await expect(86,false);
    await publish(32,true);
    await expect(32,false); // Effect mode exposes stored_brightness.

    for(const percent of [1,37,100]) {
      await change(percent);
      await expect(percent,true);
      await resolve();
      await publish(percent);
      await expect(percent,false);
    }

    await change(54);
    await resolve();
    await expect(54,false);
    await page.clock.fastForward(11000);
    await expect(100,false,'The brightness update was not confirmed. Showing the last known value.');

    await change(64);
    await resolve();
    await page.clock.fastForward(6000);
    await change(78);
    await publish(64); // Previous request's late state must not override this request.
    await expect(78,true);
    await page.clock.fastForward(6000);
    await expect(78,true); // Previous request's timeout must be cancelled.
    await resolve();
    await publish(78);
    await page.clock.fastForward(11000);
    await expect(78,false); // Confirmation cancels the new timeout too.

    await change(35);
    await resolve();
    await page.evaluate(() => {
      fixture.states['light.window']={state:'on',attributes:{brightness:102}};
      card.setConfig({entity:'light.window'});
      card.hass=fixture;
    });
    await expect(40,false); // A card reconfigured for another set has no old draft.
    await page.clock.fastForward(11000);
    await expect(40,false);
    console.log('Brightness UI: delayed replies, stale states, errors, confirmation timeout, repeated changes and entity changes passed.');
  } finally { await browser.close(); }
}
main().catch(error => {console.error(error);process.exitCode=1;});
