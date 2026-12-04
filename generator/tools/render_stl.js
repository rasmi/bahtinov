// Render the STL previews used in the README with three.js in headless Chromium.
//   cd output/<name> && python3 -m http.server 8765 &
//   cp ../../generator/tools/render_stl.html . && node ../../generator/tools/render_stl.js
// Needs: node + playwright (Chromium). three.js is loaded from unpkg.
const {chromium} = require('playwright');
const jobs = [
  {q: 'f=onepiece_print.stl&el=-35&az=-120&c=222222&d=260', out: 'onepiece_render.png'},
  {q: 'f=onepiece_print.stl&el=40&az=-110&c=222222&d=260', out: 'onepiece_render_collar.png'},
  {q: 'f=plate_print_test.stl&el=55&az=-100&c=b8bcc2&m=0.6&d=250', out: 'plate_render.png'},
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
