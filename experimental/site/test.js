// The Test mode: bring each star into focus. It records the time and the focus error.
{
const MOST = 6;                 // more masks at once would need too much memory
const START = [45, 90];         // how far out of focus a star can start, in um
const LIMIT = 100;              // the pictures end here
// The part of the 1000 x 1000 pixel pictures that is shown: left, top, size. Around it is
// a margin, so that the star can move a little.
const PART = {arm: [300, 40, 400], full: [20, 20, 960]}, MARGIN = 20;
const LIGHT = {1: "Bright", 5: "Medium", 25: "Faint"}, SHOWN = {arm: "upper arm", full: "whole pattern"};

const shuffle = a => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const between = (a, b) => a + Math.random() * (b - a);
const median = a => { a = [...a].sort((x, y) => x - y); const n = a.length; return n % 2 ? a[(n - 1) / 2] : (a[n / 2 - 1] + a[n / 2]) / 2; };

// ---- Before the test
const O = {dim: 1, reps: 5, ...store.get("test", {})};
const choice = (key, all) => `<div class="seg" role="group">${all.map(([v, name]) => `<button data-o="${key}" data-v="${v}" aria-pressed="${O[key] === v}">${name}</button>`).join("")}</div>`;
const setup = (problem = "") => {
  const n = S.masks.length, ok = n > 0 && n <= MOST;
  $("setup").innerHTML = `<h2>Focus each star</h2><p>We time you and measure how close you get.</p>
<div class="opt">Star${choice("dim", [[1, "Bright"], [5, "Medium"], [25, "Faint"]])}</div>
<div class="opt">Stars per mask${choice("reps", [[3, "3"], [5, "5"], [10, "10"]])}</div>
<button class="go" id="go" ${ok ? "" : "disabled"}>${problem || (ok ? `Start ${n * O.reps} stars` : n ? `Choose up to ${MOST} masks` : "Choose masks")}</button>`;
  for (const b of $("setup").querySelectorAll("[data-o]")) b.onclick = () => { O[b.dataset.o] = +b.dataset.v; store.set("test", O); setup(); };
  $("go").onclick = begin;
};

// ---- The star pictures: cut to size once, and made fainter if needed
const pictures = {};            // "mask z" -> canvas
const prepare = async (view, masks, dim) => {
  const {step, far} = VIEWS[view], [left, top, size] = PART[view], N = size + 2 * MARGIN;
  for (const k in pictures) delete pictures[k];
  // The pictures use the brightness curve v = asinh(200 e) / asinh(200), see look() in field.py.
  const curve = Math.asinh(200), map = Uint8ClampedArray.from({length: 256}, (_, v) => 255 * Math.asinh(Math.sinh(v / 255 * curve) / dim) / curve);
  await Promise.all(masks.map(m => loadAll(view, m)));
  for (const m of masks) for (let z = -far; z <= far; z += step) {
    const im = loaded[fileOf(view, m, z)];
    if (!im) return false;
    if (view === "full" && z < 0) continue;              // turned while drawing, to save memory
    const c = document.createElement("canvas"); c.width = c.height = N;
    const g = c.getContext("2d");
    g.translate(MARGIN - left, MARGIN - top); if (z < 0) g.transform(...TURN);
    g.drawImage(im, 0, 0);
    if (dim > 1) { const d = g.getImageData(0, 0, N, N), p = d.data;
      for (let i = 0; i < p.length; i += 4) p[i] = p[i + 1] = p[i + 2] = map[p[i]];
      g.putImageData(d, 0, 0); }
    pictures[`${m} ${z}`] = c;
  }
  return true;
};
// Camera noise: a few tiles, placed at random for every picture.
const noise = Array.from({length: 4}, () => { const c = document.createElement("canvas"); c.width = c.height = 256;
  const g = c.getContext("2d"), d = g.createImageData(256, 256);
  for (let i = 0; i < d.data.length; i += 4) { d.data[i] = d.data[i + 1] = d.data[i + 2] = 18 * (Math.random() + Math.random()) / 2; d.data[i + 3] = 255; }
  g.putImageData(d, 0, 0); return c; });
const sky = $("star"), g = sky.getContext("2d");
const show = (m, z, x, y) => {
  const N = sky.width;
  g.globalCompositeOperation = "source-over"; g.globalAlpha = 1; g.fillStyle = "#000"; g.fillRect(0, 0, N, N);
  for (const [n, alpha] of around(test.view, z)) { const c = pictures[`${m} ${n}`];
    g.save(); g.globalAlpha = alpha; g.translate(x - MARGIN, y - MARGIN); if (!c) g.transform(...TURN);
    g.drawImage(c || pictures[`${m} ${-n}`], 0, 0); g.restore(); }
  g.globalCompositeOperation = "lighter"; g.globalAlpha = 1;
  for (let i = 0; i < N; i += 256) for (let j = 0; j < N; j += 256) g.drawImage(noise[Math.random() * 4 | 0], i, j);
};

// ---- Running the test
let test, trials = [], at = 0, on = false, run = 0, now;
const held = new Set(); let slow = false, speed = 0, last = 0, drawn = 0, knob = 0;
const stage = which => { for (const id of ["setup", "run", "result"]) $(id).hidden = id !== which; $("tiles").hidden = which === "run";
  S.running = which === "run"; document.body.classList.toggle("running", S.running); $("turn").hidden = !S.running;
  openDrawer(S.running ? false : S.drawer); if (S.running) size(); };
const size = () => { if (!$("run").hidden) $("run").style.setProperty("--size", Math.floor(Math.min($("stage").clientWidth, $("stage").clientHeight) - 24) + "px"); fit(); };
const spin = d => { if (on) now.z = Math.max(-LIMIT, Math.min(LIMIT, now.z + d * now.gear)); };
const roll = d => { knob += d; $("knob").style.backgroundPositionX = knob + "px"; };

const begin = async () => {
  const mine = ++run, masks = shuffle(S.masks.slice(0, MOST));
  test = {masks, view: S.view, dim: O.dim, reps: O.reps};
  if ($("go")) { $("go").disabled = true; $("go").textContent = "Loading…"; }
  const ok = await prepare(test.view, masks, test.dim);
  if (mine !== run) return;
  if (!ok) { stage("setup"); return setup("Pictures missing. Try again"); }
  sky.width = sky.height = PART[test.view][2];
  const side = () => Math.random() < .5 ? -1 : 1;
  trials = masks.map(mask => ({mask, practice: true, start: side() * between(...START)}));
  // One star for each mask, in random order, then the next one for each mask, and so on.
  // In each round, all masks start equally far out of focus, each in a random direction.
  for (let r = 0; r < test.reps; r++) { const far = between(...START);
    trials.push(...shuffle([...masks]).map(mask => ({mask, start: side() * far}))); }
  at = -1; stage("run"); next();
};
const next = () => {
  if (++at >= trials.length) return finish();
  now = trials[at]; now.z = now.start; now.gear = between(.8, 1.25);   // so that counting the turns doesn't help
  now.x = between(-6, 6); now.y = between(-6, 6); now.dx = now.dy = 0;
  const n = test.masks.length;
  $("count").textContent = now.practice ? `Practice ${at + 1}/${n}` : `${at - n + 1}/${trials.length - n}`;
  $("goal").hidden = !now.practice;
  if (now.practice) { const cv = $("goal").firstElementChild, G = cv.getContext("2d"); G.drawImage(pictures[`${now.mask} 0`], MARGIN, MARGIN, sky.width, sky.width, 0, 0, cv.width, cv.width); }
  $("said").textContent = ""; $("submit").textContent = "Submit";
  on = true; now.t0 = performance.now(); last = now.t0; drawn = 0; held.clear(); speed = 0;
  const star = now; requestAnimationFrame(t => frame(t, star));
  $("knob").focus({preventScroll: true});
};
const frame = (t, star) => {
  if (!on || star !== now) return;
  const dt = Math.min(.1, Math.max(0, t - last) / 1000); last = t;
  const way = (held.has("ArrowRight") ? 1 : 0) - (held.has("ArrowLeft") ? 1 : 0);
  speed = way ? Math.min(60, speed + 60 * dt) : 0;                      // um per second; gets faster while the key is held
  if (way) { const d = way * (slow ? 4 : 6 + speed) * dt; spin(d); roll(5 * d); }
  if (t - drawn > 60) { drawn = t;                                      // the star moves a little, as in moving air
    now.dx = .8 * now.dx + between(-.7, .7); now.dy = .8 * now.dy + between(-.7, .7);
    show(now.mask, now.z, now.x + now.dx, now.y + now.dy); }
  requestAnimationFrame(t => frame(t, star));
};
const press = () => {
  if (!S.running) return;
  if (!on) return next();
  on = false; now.time = (performance.now() - now.t0) / 1000;
  if (!now.practice) return next();
  $("said").textContent = `${Math.round(Math.abs(now.z))} µm off, ${now.time.toFixed(0)} s`;
  $("submit").textContent = at + 1 < test.masks.length ? "Next" : "Start test";
};
const stop = () => { on = false; run++; stage("setup"); setup(); };

// ---- The results
let text = "", fresh = [], all = false;
const finish = () => {
  fresh = trials.filter(t => !t.practice).map(t => ({mask: t.mask, view: test.view, dim: test.dim, start: +t.start.toFixed(1), z: +t.z.toFixed(1), time: +t.time.toFixed(1)}));
  store.set("focus-test", [...store.get("focus-test", []), ...fresh]); all = false; stage("result"); report();
};
const report = () => {
  const same = store.get("focus-test", []).filter(t => t.view === test.view && t.dim === test.dim && maskById[t.mask]), earlier = same.length > fresh.length;
  const use = all ? same : fresh, um = v => v.toFixed(v < 10 ? 1 : 0);
  const rows = MASKS.map(m => m.id).filter(id => use.some(t => t.mask === id)).map(id => { const a = use.filter(t => t.mask === id), e = a.map(t => Math.abs(t.z));
    return {id, a, err: median(e), worst: Math.max(...e), time: median(a.map(t => t.time))}; }).sort((x, y) => x.err - y.err);
  const wide = Math.ceil(Math.max(20, ...rows.map(r => r.worst)) / 10) * 10, few = Math.min(...rows.map(r => r.a.length));
  const about = `${LIGHT[test.dim]} star, ${SHOWN[test.view]}`;
  $("result").innerHTML = `<h2>Your results</h2><p>${about}</p>
${earlier ? `<div class="seg" role="group" style="width:fit-content;background:var(--bg)"><button data-all="" aria-pressed="${!all}">This test</button><button data-all="1" aria-pressed="${all}">All my tests</button></div>` : ""}
<div class="rows"><span></span><div class="ends"><span>−${wide}</span><span>in focus</span><span>+${wide} µm</span></div><span class="h n" title="Median: half of your stars were closer">Error</span><span class="h n" title="Median">Time</span>
${rows.map(r => `<span>${esc(nameOf(r.id))}</span><div class="dots">${r.a.map(t => `<i style="left:${50 + 47 * t.z / wide}%" title="${Math.abs(t.z)} µm, ${t.time} s"></i>`).join("")}</div><span class="n" title="Largest: ${um(r.worst)} µm">${um(r.err)} µm</span><span class="n">${r.time.toFixed(1)} s</span>`).join("")}</div>
${few < 15 ? `<p>${few} stars per mask so far. Small differences can be luck until you have about 15.</p>` : ""}
<div class="acts"><button class="go" id="again">Test again</button><button id="done">Done</button><button id="copy">Copy results</button>${all ? `<button id="forget">Delete all</button>` : ""}</div>`;
  text = `Focusing test. ${about}\n` + rows.map(r => `${nameOf(r.id)}: ${r.a.length} stars, typical error ${um(r.err)} um, largest ${um(r.worst)} um, typical time ${r.time.toFixed(1)} s\n  ` + r.a.map(t => `${t.start}>${t.z} ${t.time}s`).join(", ")).join("\n");
  for (const b of $("result").querySelectorAll("[data-all]")) b.onclick = () => { all = !!b.dataset.all; report(); };
  $("again").onclick = begin; $("done").onclick = stop;
  $("copy").onclick = () => navigator.clipboard.writeText(text).then(() => $("copy").textContent = "Copied", () => $("copy").textContent = text);
  if (all) $("forget").onclick = () => { store.set("focus-test", store.get("focus-test", []).filter(t => !(t.view === test.view && t.dim === test.dim))); stop(); };
};

// ---- Controls
for (const el of [sky, $("knob")]) { let x = null;
  el.addEventListener("pointerdown", e => { x = e.clientX; el.setPointerCapture(e.pointerId); });
  el.addEventListener("pointermove", e => { if (x === null) return; const d = e.clientX - x; x = e.clientX; if (on) { spin(d * (e.shiftKey ? .05 : .2)); roll(d); } });
  for (const k of ["pointerup", "pointercancel"]) el.addEventListener(k, () => x = null); }
const push = key => { if (held.has(key)) return; held.add(key); speed = 0; spin((key === "ArrowRight" ? 1 : -1) * (slow ? .5 : 1)); };
for (const b of $("turn").querySelectorAll("[data-k]")) { b.onpointerdown = e => { b.setPointerCapture(e.pointerId); push(b.dataset.k); };
  b.onpointerup = b.onpointercancel = () => held.delete(b.dataset.k); b.oncontextmenu = e => e.preventDefault(); }
addEventListener("keydown", e => {
  slow = e.shiftKey; if (!S.running) return;
  if (e.key === "ArrowLeft" || e.key === "ArrowRight") { e.preventDefault(); push(e.key); }
  if (e.key === "Enter" && document.activeElement !== $("stop")) { e.preventDefault(); if (!e.repeat) press(); }
  if (e.key === "Escape") stop(); });
addEventListener("keyup", e => { slow = e.shiftKey; held.delete(e.key); });
addEventListener("blur", () => held.clear());
$("submit").onclick = press;
$("stop").onclick = stop;

MODES.test = {range: () => [LIMIT, 1], size,
  enter() { stage("setup"); setup(); showTiles(); this.view(); },
  leave() { on = false; run++; for (const id of ["setup", "run", "result", "turn"]) $(id).hidden = true; $("tiles").hidden = true; S.running = false; document.body.classList.remove("running"); for (const k in pictures) delete pictures[k]; },
  masks() { showTiles(); if (!$("setup").hidden) setup(); }, view() { MODES.compare.view(); if (!$("result").hidden) stop(); }};
}
