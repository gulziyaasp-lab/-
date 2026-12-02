// Рендер картинки 1080x1920: node render.js NPM_DIR out.png
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const [NPM, OUT] = process.argv.slice(2), tmp = path.join(__dirname, '.tmp.html');
fs.writeFileSync(tmp, fs.readFileSync(path.join(__dirname, 'card.html'), 'utf8').replaceAll('__NPM__', 'file://' + path.resolve(NPM)));
(async () => { const b = await chromium.launch(), pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + tmp); await pg.waitForSelector('body[data-ready]'); await pg.waitForTimeout(200);
  await pg.screenshot({ path: OUT }); await b.close(); fs.unlinkSync(tmp); })();
