// Shared by the comparison page and the blind test: loading and drawing the star pictures.
// The live simulator uses only the last part, and maskById.

// The star pictures. step and far: um from one picture to the next, and to the last one.
// The bright star has one file for each step from 0 to +far, 1000 x 1000 pixels. The other
// side of focus is the same picture turned by 180 degrees. crop is the part that is shown:
// left, top, size. The fainter star has one file with all its pictures, from -far to +far,
// stacked top to bottom.
const VIEWS = {
  full: {N: 1000, step: 10, far: 100, crop: [0, 0], name: "bright star"},
  arm: {N: 400, step: 10, far: 100, crop: [300, 40], name: "bright star, upper arm"},
  inner: {N: 96, step: 10, far: 200, name: "fainter star"}};
const maskById = Object.fromEntries(MASKS.map(m => [m.id, m]));
const focusText = z => z ? `${z > 0 ? "+" : "−"}${Math.abs(z)} µm` : "in focus";

const version = new URL(document.currentScript.src).search;   // "?v=...", so that new pictures replace old ones
const loading = {};   // one promise for each file, which gives the picture, or null if it is missing
const loaded = {};
const fileOf = (view, id, z) => VIEWS[view].crop ? `star/${id}/${Math.abs(z)}.webp` : `frames/${id}.webp`;
const load = (view, id, z) => {
  const file = fileOf(view, id, z);
  return loading[file] ||= new Promise(done => {
    const im = new Image();
    im.onload = () => done(loaded[file] = im);
    im.onerror = () => done(loaded[file] = null);
    im.src = file + version;
  });
};
// Loads all steps of focus, so that the slider moves without waiting.
const loadAll = (view, id) => { const {step, far, crop} = VIEWS[view];
  return Promise.all(Array.from({length: crop ? far / step + 1 : 1}, (_, i) => load(view, id, i * step))); };

const cut = document.createElement("canvas");
// Draws one star picture that has been loaded. dx, dy and noise are for the blind test.
// It returns false if the picture is not there yet.
const draw = (cv, view, id, z, dx = 0, dy = 0, noise = 0) => {
  const im = loaded[fileOf(view, id, z)];
  if (im === undefined) return false;
  const g = cv.getContext("2d"), W = cv.width, {N, step, far, crop} = VIEWS[view], k = W / N;
  g.fillStyle = "#000"; g.fillRect(0, 0, W, W);
  if (im === null) { g.fillStyle = "#b9a9a5"; g.font = `${W / 18}px Archivo, sans-serif`; g.textAlign = "center"; g.fillText("This picture did not load.", W / 2, W / 2); return true; }
  // Cut the picture out first. Scaling it straight from the file mixes in its neighbors.
  cut.width = cut.height = N; const c = cut.getContext("2d");
  if (!crop) c.drawImage(im, 0, -(z + far) / step * N);
  else if (z >= 0) c.drawImage(im, -crop[0], -crop[1]);
  else { c.setTransform(-1, 0, 0, -1, 1001 - crop[0], 999 - crop[1]); c.drawImage(im, 0, 0); }   // the star is in column 500, row 499
  g.imageSmoothingQuality = "high";
  g.drawImage(cut, dx * k, dy * k, W, W);
  if (noise) { const d = g.getImageData(0, 0, W, W);
    const r = Float32Array.from({length: N * N}, () => (Math.random() + Math.random() - 1) * noise);
    for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) { const q = r[(y / k | 0) * N + (x / k | 0)], i = 4 * (y * W + x);
      d.data[i] += q; d.data[i + 1] += q; d.data[i + 2] += q; }
    g.putImageData(d, 0, 0); }
  return true;
};

// The comparison page stores its address here, so that the Compare link on the other
// pages brings back the same masks.
const lastComparison = {
  save: () => { try { sessionStorage.setItem("comparison", location.search); } catch {} },
  link: () => { let s = ""; try { s = sessionStorage.getItem("comparison") || ""; } catch {}
    document.querySelector("nav a").href = "./" + s; }};
