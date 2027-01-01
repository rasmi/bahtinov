// Render the STL previews used in the README with three.js in headless Chromium.
//   cd output/<name> && cp ../../generator/tools/render_stl.html . && uv run python -m http.server 8765 &
//   node ../../generator/tools/render_stl.js
// Needs: node + playwright (Chromium). three.js is loaded from unpkg.
const {chromium} = require('playwright');
const jobs = [
  {q: 'f=cap_print.stl&el=-35&az=-120&c=222222&d=250', out: 'cap_render_front.png'},
  {q: 'f=cap_print.stl&el=40&az=-110&c=222222&d=250', out: 'cap_render_collar.png'},
  {q: 'f=fit_test_ring.stl&el=45&az=-110&c=222222&d=250', out: 'fit_test_ring_render.png'},
  {q: 'f=dustcap_cnc_fixture.stl&el=35&az=-110&c=c08a3e&d=250', out: 'dustcap_cnc_fixture_render.png'},
];
(async () => {
  const b = await chromium.launch({args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist']});
  const pg = await b.newPage({viewport: {width: 1400, height: 1000}});
  for (const j of jobs) {
    await pg.goto('http://127.0.0.1:8765/render_stl.html?' + j.q);
    await pg.waitForFunction(() => document.title === 'done', null, {timeout: 60000});
    await pg.screenshot({path: j.out});
  }
  await b.close();
})();
