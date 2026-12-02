// node scripts/shoot.js <html-dir> <png-dir>
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [src, out] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 2 });
  for (const f of fs.readdirSync(src).filter(f => f.endsWith('.html'))) {
    await page.goto('file://' + path.resolve(src, f));
    const body = await page.$('body');
    await body.screenshot({ path: path.join(out, f.replace('.html', '.png')), omitBackground: false });
    console.log('shot', f);
  }
  await browser.close();
})();
