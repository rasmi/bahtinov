// Shared by the comparison page and the blind test: loading and drawing the star pictures.
// The live simulator uses only the last part, and maskById.

// Two sets of pictures: size of one picture, um from one to the next, folder. Each set
// runs from -200 to +200 um out of focus.
const VIEWS = {
  full: {N: 400, step: 20, dir: "field", name: "bright star"},
  inner: {N: 96, step: 10, dir: "frames", name: "fainter star"}};
const maskById = Object.fromEntries(MASKS.map(m => [m.id, m]));
const focusText = z => z ? `${z > 0 ? "+" : "−"}${Math.abs(z)} µm` : "in focus";

const loading = {};   // one promise for each file, which gives the picture, or null if it is missing
const loaded = {};
const load = (view, id) => {
  const file = `${VIEWS[view].dir}/${id}.webp`;
  return loading[file] ||= new Promise(done => {
    const im = new Image();
    im.onload = () => done(loaded[file] = im);
    im.onerror = () => done(loaded[file] = null);
    im.src = file;
  });
};

// Draws one star picture that has been loaded. dx, dy and noise are for the blind test.
const draw = (cv, view, id, z, dx = 0, dy = 0, noise = 0) => {
  const g = cv.getContext("2d"), W = cv.width, {N, step, dir} = VIEWS[view], k = W / N, im = loaded[`${dir}/${id}.webp`];
  g.fillStyle = "#000"; g.fillRect(0, 0, W, W);
  if (im === null) { g.fillStyle = "#b9a9a5"; g.font = `${W / 18}px Archivo, sans-serif`; g.textAlign = "center"; g.fillText("This picture did not load.", W / 2, W / 2); }
  if (!im) return;
  g.imageSmoothingQuality = "high";
  g.drawImage(im, 0, (z + 200) / step * N, N, N, dx * k, dy * k, W, W);
  if (noise) { const d = g.getImageData(0, 0, W, W);
    const r = Float32Array.from({length: N * N}, () => (Math.random() + Math.random() - 1) * noise);
    for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) { const q = r[(y / k | 0) * N + (x / k | 0)], i = 4 * (y * W + x);
      d.data[i] += q; d.data[i + 1] += q; d.data[i + 2] += q; }
    g.putImageData(d, 0, 0); }
};

// The comparison page stores its address here, so that the Compare link on the other
// pages brings back the same masks.
const lastComparison = {
  save: () => { try { sessionStorage.setItem("comparison", location.search); } catch {} },
  link: () => { let s = ""; try { s = sessionStorage.getItem("comparison") || ""; } catch {}
    document.querySelector("nav a").href = "./" + s; }};
