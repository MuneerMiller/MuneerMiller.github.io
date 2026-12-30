// Prints portfolio/index.html to "Mogamat Muneer Miller Portfolio.pdf".
// Run tool/portfolio.py first. Needs Playwright with Chromium.
//
//   node tool/portfolio-pdf.js
const path = require('path');
const { chromium } = require('playwright');

const root = path.resolve(__dirname, '..');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + path.join(root, 'portfolio', 'index.html'), { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  const fontsOk = await page.evaluate(() => document.fonts.check('600 20pt Fraunces') && document.fonts.check('500 10pt Inter'));
  if (!fontsOk) console.warn('Warning: the web fonts did not load, so the PDF uses fallback fonts.');
  const out = path.join(root, 'Mogamat Muneer Miller Portfolio.pdf');
  await page.pdf({
    path: out,
    preferCSSPageSize: true,
    printBackground: true,
    displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate:
      '<div style="width:100%;padding:0 18mm 6mm;display:flex;justify-content:space-between;font-family:Arial,sans-serif;font-size:7pt;color:#8a918d">' +
      '<span>Mogamat Muneer Miller · Portfolio · muneermiller.github.io</span>' +
      '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>'
  });
  await browser.close();
  console.log('Wrote ' + path.relative(root, out));
})();
