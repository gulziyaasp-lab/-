// Карусель 1080x1350: node render.js NPM_DIR -> slide_1.png … slide_7.png
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const NPM = process.argv[2], tmp = path.join(__dirname, '.tmp.html');
fs.writeFileSync(tmp, fs.readFileSync(path.join(__dirname, 'carousel.html'), 'utf8').replaceAll('__NPM__', 'file://' + path.resolve(NPM)));
(async () => { const b = await chromium.launch(), pg = await b.newPage({ viewport: { width: 1080, height: 1350 } });
  await pg.goto('file://' + tmp); await pg.waitForSelector('body[data-ready]');
  for (let n = 1; n <= 7; n++) { await pg.evaluate(n => show(n), n); await pg.waitForTimeout(150); await pg.screenshot({ path: path.join(__dirname, `slide_${n}.png`) }); }
  await b.close(); fs.unlinkSync(tmp); })();
