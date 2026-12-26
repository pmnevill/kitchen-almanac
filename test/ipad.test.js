// Checks the iPad page in a simulated iPad: node test/ipad.test.js
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const docs = path.join(__dirname, '../docs');

const server = http.createServer((req, res) => {
  const file = path.join(docs, req.url === '/' ? 'index.html' : path.normalize(req.url.split('?')[0]));
  if (!fs.existsSync(file)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': file.endsWith('.png') ? 'image/png' : file.endsWith('.json') ? 'application/json' : 'text/html' });
  res.end(fs.readFileSync(file));
});

let failures = 0;
function check(what, ok, detail = '') { if (!ok) failures++; console.log(ok ? 'ok  ' : 'FAIL', what, ok ? '' : detail); }

async function open(browser, width, height, address) {
  const context = await browser.newContext({ viewport: { width, height }, screen: { width, height }, hasTouch: true, isMobile: true });
  const page = await context.newPage();
  page.problems = [];
  page.on('pageerror', e => page.problems.push(e.message));
  page.on('response', r => { if (r.status() >= 400) page.problems.push(r.url()); });
  await page.addInitScript(() => Object.defineProperty(navigator, 'maxTouchPoints', { get: () => 5 }));    // as a real iPad reports
  await page.clock.install();
  await page.goto(address, { waitUntil: 'networkidle' });
  return page;
}
const shown = page => page.evaluate(() => document.getElementById('page').dataset.page);
async function pass(page, ms) { for (; ms > 0; ms -= 500) { await page.clock.runFor(500); await page.waitForTimeout(15); } }
async function swipe(page, dx, dy) {
  const touch = await page.context().newCDPSession(page), at = (x, y) => [{ x: 410 + x, y: 550 + y }];
  await touch.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: at(0, 0) });
  for (let i = 1; i <= 5; i++) await touch.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: at(dx * i / 5, dy * i / 5) });
  await touch.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  await pass(page, 4000);
}

server.listen(0, async () => {
  const address = `http://localhost:${server.address().port}/`, browser = await chromium.launch();
  for (const [name, width, height] of [['11-inch', 820, 1106], ['13-inch', 1032, 1302], ['mini', 744, 1059], ['sideways', 1180, 746]]) {
    const page = await open(browser, width, height, address);
    const size = await page.evaluate(() => { const r = document.getElementById('screen').getBoundingClientRect(); return [r.width, r.height]; });
    check(`${name} iPad: the whole screen fits, no errors`, size[0] <= width && size[1] <= height && !page.problems.length, `${size} ${page.problems}`);
    await page.context().close();
  }
  const page = await open(browser, 820, 1106, address);
  for (const [way, dx, dy, to] of [['left', -250, 0, 'week-to-come'], ['right', 250, 0, 'week-past'], ['down', 0, 200, 'month'], ['up', 0, -200, 'today-detail']]) {
    await swipe(page, dx, dy); check(`swipe ${way} shows ${to}`, await shown(page) === to, await shown(page));
    await swipe(page, -dx, -dy); check('  and the opposite swipe goes back', await shown(page) === 'today', await shown(page));
  }
  await swipe(page, -250, 0);
  await pass(page, 100000); check('stays for most of two minutes', await shown(page) === 'week-to-come', await shown(page));
  await pass(page, 25000); check('then returns to today by itself', await shown(page) === 'today', await shown(page));
  await swipe(page, 0, 0); await page.click('text=Night'); await pass(page, 4000);
  check('a tap opens the options, and Night can be chosen', await shown(page) === 'night', await shown(page));
  await swipe(page, 0, 0); await page.click('text=Icon'); await pass(page, 4000);
  check('and so can the icon', await shown(page) === 'icon', await shown(page));
  // The server withdraws a page just as someone turns to it.
  const news = JSON.parse(fs.readFileSync(path.join(docs, 'now.json')));
  delete news.pages.month;
  await swipe(page, 0, 0); await page.click('text=Today'); await pass(page, 4000);
  await page.route('**/now.json', r => r.fulfill({ json: news }));
  await page.keyboard.press('ArrowUp');                                     // to the month
  await page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));      // and it looks for news at once
  await page.waitForTimeout(300); await pass(page, 65000);
  check('a page withdrawn while turning to it gives way to today', await shown(page) === 'today' && !page.problems.length, `${await shown(page)} ${page.problems}`);
  await swipe(page, -250, 0); check('  and pages still turn', await shown(page) === 'week-to-come', await shown(page));
  await browser.close(); server.close();
  console.log(failures ? `${failures} failed` : 'all passed'); process.exitCode = failures ? 1 : 0;
});
