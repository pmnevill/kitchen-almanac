// Turn build/*.html into pictures the panel can show: 1404 x 1872, 16 grays.
//     node render.js [folder of pages] [folder for pictures]      (default: build and docs/pages, the demonstration)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), zlib = require('zlib');

const WIDTH = 1404, HEIGHT = 1872;
const build = path.resolve(process.argv[2] || path.join(__dirname, 'build'));
const out = path.resolve(process.argv[3] || path.join(__dirname, 'docs/pages'));

// A 4-bit gray PNG, written by hand so the project needs no image library. `gray` has one byte (0-15) per pixel.
function png(gray) {
  const row = WIDTH / 2 + 1, raw = Buffer.alloc(row * HEIGHT);
  for (let y = 0; y < HEIGHT; y++)
    for (let x = 0; x < WIDTH; x += 2)
      raw[y * row + 1 + x / 2] = gray[y * WIDTH + x] << 4 | gray[y * WIDTH + x + 1];
  const chunk = (type, data) => {
    const body = Buffer.concat([Buffer.from(type), data]), size = Buffer.alloc(4), crc = Buffer.alloc(4);
    size.writeUInt32BE(data.length); crc.writeUInt32BE(zlib.crc32(body));
    return Buffer.concat([size, body, crc]);
  };
  const head = Buffer.alloc(13);
  head.writeUInt32BE(WIDTH, 0); head.writeUInt32BE(HEIGHT, 4); head[8] = 4;      // 4 bits, grayscale
  return Buffer.concat([Buffer.from('\x89PNG\r\n\x1a\n', 'latin1'), chunk('IHDR', head), chunk('IDAT', zlib.deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
}

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: WIDTH, height: HEIGHT } });
  const reader = await browser.newPage();
  for (const file of fs.readdirSync(build).filter(f => f.endsWith('.html')).sort()) {
    const failed = [];
    const listen = r => failed.push(r.url());
    page.on('requestfailed', listen);
    await page.goto('file://' + path.join(build, file), { waitUntil: 'networkidle' });
    await page.waitForFunction(() => 'ready' in document.body.dataset);          // set by fit.js when it has finished
    const full = await page.evaluate(() => document.body.dataset.ready);
    if (full) console.warn(`${file}: does not quite fit: ${full}`);
    page.off('requestfailed', listen);
    if (failed.length) throw new Error(`${file}: could not load ${failed.join(', ')}`);
    const shot = (await page.screenshot()).toString('base64');
    const gray = await reader.evaluate(async shot => {
      const image = new Image(); image.src = 'data:image/png;base64,' + shot; await image.decode();
      const canvas = new OffscreenCanvas(image.width, image.height), pen = canvas.getContext('2d');
      pen.drawImage(image, 0, 0);
      const { data } = pen.getImageData(0, 0, image.width, image.height);
      let s = '';
      for (let i = 0; i < data.length; i += 4) s += Math.round((data[i] * .299 + data[i + 1] * .587 + data[i + 2] * .114) / 17).toString(16);
      return s;
    }, shot);
    const name = path.basename(file, '.html') + '.png';
    fs.writeFileSync(path.join(out, name), png(Uint8Array.from(gray, c => parseInt(c, 16))));
    console.log(name);
  }
  await browser.close();
})();
