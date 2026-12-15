/* HA's resolved profile language controls the card, heading and footer. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright-core');

async function main() {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH || undefined,
    headless:true,args:['--no-sandbox']});
  try {
    const context = await browser.newContext({locale:'pl-PL'});
    const page = await context.newPage();
    await page.setContent('<main></main>');
    await page.addScriptTag({content:fs.readFileSync(path.resolve(__dirname,
      '../custom_components/illumination_ble/www/illumination-light-card.js'),'utf8')});
    await page.evaluate(() => {
      window.card = document.createElement('illumination-light-card');
      window.header = document.createElement('illumination-dashboard-text');
      window.footer = document.createElement('illumination-dashboard-text');
      // Old YAML language settings must no longer override HA.
      card.setConfig({entity:'light.tree',language:'de'});
      header.setConfig({variant:'header',language:'de'});
      footer.setConfig({variant:'footer',language:'de'});
      document.querySelector('main').append(header,card,footer);
      window.setLanguage = properties => {
        const hass = {...properties,states:{'light.tree':{state:'on',attributes:{brightness:128}}}};
        for(const element of [card,header,footer]) element.hass=hass;
      };
    });
    const expected = {
      en:['Brightness','Little lights. Big atmosphere.','Your lights, your rules'],
      pl:['Jasność','Małe światła. Wielki klimat.','Na Twoich zasadach'],
      de:['Helligkeit','Kleine Lichter. Große Stimmung.','Dein Licht, deine Regeln'],
      es:['Brillo','Pequeñas luces. Un gran ambiente.','Tus luces, tus reglas'],
    };
    const expect = async (properties,language) => {
      await page.evaluate(properties => setLanguage(properties),properties);
      assert.deepEqual(await page.evaluate(() => [
        card.shadowRoot.querySelector('label[for=brightness]').textContent,
        header.shadowRoot.querySelector('h1').textContent,
        footer.shadowRoot.querySelector('.title').textContent,
      ]),expected[language]);
    };
    await expect({},'en'); // No HA language, even with a Polish browser and German YAML.
    for(const language of ['en','pl','de','es']) await expect({locale:{language}},language);
    await expect({locale:{language:'de-DE'}},'de');
    await expect({locale:{language:'es_MX'}},'es');
    await expect({locale:{language:'fr-FR'}},'en');
    await expect({locale:{language:''}},'en');
    await expect({language:'pl'},'pl'); // Compatibility with older HA objects.
    await expect({locale:{language:'es'},language:'de',selectedLanguage:'pl'},'es');
    await expect({locale:{language:'de'},selectedLanguage:'system'},'de');
    await expect({},'en'); // Changing language alone updates all three components.

    // The standalone demo starts in English and retains its existing UI checks.
    await page.goto('file://' + path.resolve(__dirname,'../docs/card-preview.html') + '?test=1');
    await page.waitForFunction(() => document.documentElement.dataset.tests);
    assert.equal(await page.getAttribute('html','data-tests'),'passed',
      await page.locator('#test-results').textContent());
    assert.equal(await page.getAttribute('html','lang'),'en');
    assert.equal(await page.locator('#language').inputValue(),'en');
    console.log('Language UI: automatic HA profile language, reactive changes, regional languages, English fallback and demo checks passed.');
  } finally { await browser.close(); }
}
main().catch(error => {console.error(error);process.exitCode=1;});
