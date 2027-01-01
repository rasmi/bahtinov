// Render the STL previews used in the README with three.js in headless Chromium.
//   node generator/tools/render_stl.js output/<name>
// Needs: node + playwright (Chromium). three.js is loaded from unpkg.
const path = require('path');
const {chromium} = require('playwright');
const dir = path.resolve(process.argv[2] || 'output/stowaway92');
const jobs = [
  {q: 'f=cap_print.stl&el=-35&az=-120&c=222222&d=250', out: 'cap_render_front.png'},
  {q: 'f=cap_print.stl&el=40&az=-110&c=222222&d=250', out: 'cap_render_collar.png'},
  {q: 'f=fit_test_ring.stl&el=45&az=-110&c=222222&d=250', out: 'fit_test_ring_render.png'},
  {q: 'f=dustcap_cnc_fixture.stl&el=35&az=-110&c=c08a3e&d=250', out: 'dustcap_cnc_fixture_render.png'},
];
(async () => {
  const b = await chromium.launch({args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist']});
  const pg = await b.newPage({viewport: {width: 1400, height: 1000}});
  await pg.route('http://stl.local/**', r => {
    const name = path.basename(new URL(r.request().url()).pathname);
    return r.fulfill({path: path.join(name.endsWith('.html') ? __dirname : dir, name)});
  });
  for (const j of jobs) {
    await pg.goto('http://stl.local/render_stl.html?' + j.q);
    await pg.waitForFunction(() => document.title === 'done', null, {timeout: 60000});
    await pg.screenshot({path: path.join(dir, j.out)});
  }
  await b.close();
})();
