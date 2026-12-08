// Optional browser regression checks. Install Playwright separately; see README.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '..');
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));

(async () => {
  const browser = await chromium.launch({headless:true,
    ...(process.env.PHILIPS_TEST_BROWSER ? {executablePath:process.env.PHILIPS_TEST_BROWSER} : {})});
  try {
    const context = await browser.newContext({viewport:{width:1280,height:1000}});
    const page = await context.newPage();
    const errors = [], keys = [], commands = [];
    let statusDelay = 0, failKey = false, activeKeys = 0, maxActiveKeys = 0;
    const state = {connected:true,model:'Philips 55OLED754/12',ip:'192.168.178.24',platform:'Linux',
      volume:{current:10,min:0,max:60,muted:false},apps:[],warnings:[],
      features:{ambilight_mode:true,ambilight_menu:true,ambilight_color:true},ambilight:{state:'off',mode:'internal'}};
    page.on('pageerror', error => errors.push(error.message));
    await context.route('**/*', async route => {
      const url = new URL(route.request().url());
      if (url.hostname === 'www.netflix.com') return route.fulfill({contentType:'text/html',body:'<title>Mock Netflix search</title>'});
      assert.equal(url.hostname, '127.0.0.1');
      if (url.pathname === '/') return route.fulfill({contentType:'text/html',body:fs.readFileSync(path.join(root,'templates/index.html'),'utf8').replace('{{ token }}','test-token')});
      if (url.pathname.startsWith('/static/')) return route.fulfill({path:path.join(root,url.pathname)});
      if (url.pathname === '/api/status') {
        const captured = structuredClone(state);
        await delay(statusDelay);
        return route.fulfill({json:captured});
      }
      const body = route.request().postDataJSON();
      assert.equal(route.request().headers()['x-remote-token'], 'test-token');
      commands.push(url.pathname);
      if (url.pathname === '/api/key') {
        keys.push(body.key);
        maxActiveKeys = Math.max(maxActiveKeys, ++activeKeys);
        await delay(50);
        activeKeys--;
        if (failKey) { failKey = false; return route.fulfill({status:503,json:{error:'TV unreachable'}}); }
      }
      if (url.pathname === '/api/ambilight') {
        state.ambilight = body.action === 'color' ? {state:'color',mode:'internal',color:'#804000'} :
          {state:body.action === 'follow' ? 'follow' : 'off',mode:'internal'};
        return route.fulfill({json:{ambilight:state.ambilight,message:'Confirmed'}});
      }
      if (url.pathname === '/api/volume') state.volume.current = body.current;
      if (url.pathname === '/api/connect') return route.fulfill({json:{pairing:false}});
      return route.fulfill({json:{message:'Sent'}});
    });
    await page.goto('http://127.0.0.1:5001');
    await page.waitForFunction(() => ready && !refreshing);
    await page.evaluate(() => { for (let i=0;i<5;i++) document.querySelector('[data-key="CursorDown"]').click(); });
    await page.waitForFunction(() => pending === 0);
    assert.deepEqual(keys, Array(5).fill('CursorDown'));
    assert.equal(maxActiveKeys, 1, 'Commands must remain ordered');

    // Stale polling must not roll back a successful light change or block clicks.
    statusDelay = 250;
    await page.evaluate(() => { refresh({background:true}); });
    await page.locator('[data-light="color"]').click();
    await page.waitForFunction(() => pending === 0 && !refreshing);
    assert.equal(await page.locator('[data-light="color"]').getAttribute('aria-pressed'),'true');
    assert.equal(await page.locator('#light-preview').getAttribute('data-state'),'color');
    statusDelay = 0;

    // An in-progress slider edit must survive a background refresh.
    await page.locator('#volume-slider').evaluate(element => { element.value = '23'; element.dispatchEvent(new Event('input',{bubbles:true})); });
    await page.evaluate(() => refresh({background:true}));
    assert.equal(await page.locator('#volume-slider').inputValue(), '23');
    await page.locator('#volume-slider').dispatchEvent('change');
    await page.waitForFunction(() => pending === 0);
    assert.equal(state.volume.current,23);

    // Language changes must preserve boolean mute state.
    await page.locator('#language').selectOption('en');
    assert.equal(await page.locator('#mute-button').getAttribute('aria-pressed'),'false');
    state.volume.muted = true;
    await page.evaluate(() => refresh());
    await page.locator('#language').selectOption('de');
    assert.equal(await page.locator('#volume').textContent(),'Stummgeschaltet');

    // Search opens only on the Mac; no TV commands are sent.
    const countBefore = commands.length;
    await page.locator('#film-query').fill('Dünen & Sterne');
    const [popup] = await Promise.all([page.waitForEvent('popup'),page.locator('#film-search button').click()]);
    await popup.waitForLoadState();
    assert.equal(new URL(popup.url()).hostname,'www.netflix.com');
    assert.equal(new URL(popup.url()).searchParams.get('q'),'Dünen & Sterne');
    assert.equal(commands.length,countBefore);
    await popup.close();

    // Losing the connection mid-queue must drain skipped commands and allow reconnect.
    failKey = true;
    await page.evaluate(() => { for (let i=0;i<3;i++) document.querySelector('[data-key="CursorDown"]').click(); });
    await page.waitForFunction(() => pending === 0 && !ready);
    assert.equal(await page.locator('#connect-button').isEnabled(),true);
    await page.locator('#connect-button').click();
    await page.waitForFunction(() => ready && !connecting);
    for (const width of [360,390,768,1280]) {
      await page.setViewportSize({width,height:1000});
      await page.locator('details').evaluate(element => element.open = true);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth),false,`Horizontal overflow at ${width}px`);
      if (width === 390 || width === 1280) {
        await page.locator('details').evaluate(element => element.open = false);
        await page.screenshot({path:`/private/tmp/philips-ui-${width}.png`,fullPage:true});
      }
    }
    assert.deepEqual(errors,[]);
    assert.equal(await page.locator('[data-i18n]').evaluateAll(elements => elements.some(element => element.textContent === 'undefined')),false);
    console.log('PASS: ordered rapid keys, stale polling, volume edit, language/mute, Mac-only search, reconnect, four viewport widths; no browser errors.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
