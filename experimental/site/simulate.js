// The Simulate mode: change a mask and see its star, calculated on the graphics card.
{
// The kinds of mask that sim.js can draw. kind: its number in sim.js. Each slider: which of
// the mask's settings in sim.js (k) it changes, label, unit, min, max, step.
const STRIP = [3, "Closed middle", " mm", 1, 60, .2];
const TILT = (max = 30) => [0, "Tilt", "°", 0, max, .25], PITCH = [1, "Slot width", " mm", .6, 4, .025];
const FAMILIES = {
  bahtinov: {kind: 0, sliders: [TILT(), PITCH, [2, "Tilted slots", "×", .4, 1.2, .05], STRIP]},
  fork: {kind: 1, sliders: [TILT(12), PITCH, [2, "Arms", "", 2, 14, 4]]},
  fork_cross: {kind: 2, sliders: [TILT(12), PITCH]},
  tri_bahtinov: {kind: 3, sliders: [TILT(), PITCH]},
  zipper: {kind: 4, sliders: [[1, "Left slot width", " mm", .8, 5, .05]]},
  arcs: {kind: 5, sliders: [[0, "Slot radius", " mm", 100, 2000, 20], PITCH]},
  bead: {kind: 6, sliders: [PITCH]},
  carey: {kind: 8, sliders: [[0, "Arm angle", "°", 1, 30, .25], PITCH, [2, "Angle between X shapes", "°", 0, 4, .05]]},
  four_lines: {kind: 9, sliders: [[0, "Line angle", "°", .5, 6, .1], PITCH]},
  dark_lines: {kind: 10, sliders: [[0, "Line angle", "°", .5, 8, .25], [2, "Gap", "°", -.5, 2, .01], PITCH, STRIP]}};
const LIGHTS = {"No filter": [400, 700], "Red": [600, 690], "Green": [500, 580], "Blue": [410, 500], "H-alpha": [652.8, 659.8], "OIII": [497.2, 504.2]};
const SKY = [["light", "Brightness", 6, 10, .1, v => (10 ** (v - 8.6)).toPrecision(2).replace(/e.*/, "") + "×"], ["seeing", "Seeing", 1, 6, .1, v => (+v).toFixed(1) + "″"],
  ["stretch", "Stretch", .3, 3, .1, v => (+v).toFixed(1)], ["span", "Width", 60, 480, 4, v => v + " px"]];
const LOOKS = {full: {light: 8.6, stretch: 2.3, span: 400}, arm: {light: 8.6, stretch: 1.5, span: 200}, inner: {light: 6.2, stretch: 1.2, span: 96}};

// Masks in masks.js list their starting values in the order of sim.js settings 0, 1, 2, 3.
const order = id => FAMILIES[maskById[id].live[0]].sliders;
const original = id => { const k = [0, 0, 0, 0], all = order(id).map(s => s[0]).sort(); all.forEach((n, i) => { k[n] = maskById[id].live[1 + i]; }); return k; };
const pane = [0, 1].map(i => { const [want, set] = (q.get(["left", "right"][i]) || "").split(":"), id = maskById[want]?.live ? want : ["dark_lines", "known_bahtinov"][i], k = original(id);
  if (want === id && set) order(id).map(s => s[0]).sort().forEach((n, j) => { const v = parseFloat(set.split(",")[j]); if (Number.isFinite(v)) k[n] = v; }); return {id, k}; });
const changed = p => p.k.join() !== original(p.id).join();

let target = 0, sim, acc, optics = 1, display = 1, busy = false, batch = 2, active = false, problem;
const slider = (id, name, lo, hi, step, v) => `<div><label for="${id}">${name}<output id="${id}-v"></output></label><input id="${id}" type="range" min="${lo}" max="${hi}" step="${step}" value="${v}"></div>`;
$("panes").innerHTML = `<div class="wait" id="wait"></div>` + [0, 1].map(i => `<div class="pane"><div class="tile"><canvas id="c${i}" width="800" height="800"></canvas><div class="cap"><button class="name" id="n${i}" title="Choose another mask"></button><button class="icon" id="r${i}" title="Undo my changes">${icon("reset")}</button></div><button class="disc" title="Mask design"><canvas id="s${i}" width="600" height="600"></canvas></button></div><div class="set" id="o${i}"></div></div>`).join("");
$("sky").innerHTML = SKY.map(([id, n, a, b, s]) => slider(id, n, a, b, s, {seeing: 2.5}[id] ?? LOOKS.full[id])).join("") +
  `<select id="color" aria-label="Filter">${Object.keys(LIGHTS).map(k => `<option>${k}</option>`).join("")}</select><label class="check"><input type="checkbox" id="noisy" checked>Camera noise</label>`;
for (const d of $("panes").querySelectorAll(".disc")) big(d);

const words = () => { for (const [id, , , , , f] of SKY) $(id + "-v").textContent = f($(id).value);
  pane.forEach((p, i) => { order(p.id).forEach((s, j) => { $(`k${i}${j}-v`).textContent = p.k[s[0]] + s[2]; }); $("r" + i).style.visibility = changed(p) ? "" : "hidden"; }); };
const redo = () => { optics++; words(); wake(); }, redraw = () => { display++; words(); wake(); };
const build = i => { const p = pane[i]; $("n" + i).innerHTML = esc(nameOf(p.id)) + icon("down");
  $("o" + i).innerHTML = order(p.id).map((s, j) => slider(`k${i}${j}`, s[1], ...s.slice(3), p.k[s[0]])).join("");
  order(p.id).forEach((s, j) => { const e = $(`k${i}${j}`); e.oninput = () => { p.k[s[0]] = +e.value; redo(); }; e.onchange = save; }); };
const mark = () => [...$("panes").querySelectorAll(".pane")].forEach((e, i) => e.classList.toggle("on", i === target && drawerOpen()));
[0, 1].forEach(i => { build(i);
  $("n" + i).onclick = () => { const again = drawerOpen() && target === i; target = i; openDrawer(!again); ticks(); mark(); };
  $("r" + i).onclick = () => { pane[i].k = original(pane[i].id); build(i); redo(); save(); }; });
$("masks").addEventListener("click", mark);
for (const [id] of SKY) $(id).oninput = redraw;
$("color").onchange = redo; $("noisy").onchange = redraw;
const pop = on => { $("sky").hidden = !on; $("camera").setAttribute("aria-expanded", on); };
$("camera").onclick = () => pop($("sky").hidden);
addEventListener("pointerdown", e => { if (!$("sky").hidden && !e.target.closest("#sky,#camera")) pop(false); });
addEventListener("keydown", e => { if (e.key === "Escape") pop(false); });

// Work in short batches and wait for the card between them, so the page stays responsive.
const settle = async () => { const g = sim.g, f = g.fenceSync(g.SYNC_GPU_COMMANDS_COMPLETE, 0); g.flush();
  for (;;) { await new Promise(r => requestAnimationFrame(r)); if (g.clientWaitSync(f, 0, 0) !== g.TIMEOUT_EXPIRED) break; } g.deleteSync(f); };
const GOLD = 0.6180339887498949, FULL = +q.get("pairs") || 72;   // pairs of wavelengths in a finished picture; ?pairs=8 for slow machines
const fail = e => { problem = true; $("panes").innerHTML = `<p class="none" style="grid-column:1/-1">The simulator can't run on this computer. ${esc(e.message)}</p>`; };
const wake = () => { if (sim && active && !busy && !problem) { busy = true; loop().catch(fail).finally(() => busy = false); } };
const first = () => batch < 2 ? 4 : 12;
let pairs = 0;
const loop = async () => {
  let done = -1, drawn = -1, job; pairs = 0;
  while (active) {
    // A change restarts the picture, but only once the last one was good enough to show.
    if (optics !== done && (pairs === 0 || pairs >= first())) {
      done = optics; pairs = 0; acc.forEach(a => sim.reset(a));
      const [lo, hi] = LIGHTS[$("color").value], ms = pane.map(p => ({kind: FAMILIES[maskById[p.id].live[0]].kind, k: p.k.map((v, n) => n === 1 ? 2 * v : v)}));
      job = {ms, z: S.z, lo, hi}; ms.forEach((m, i) => sim.slots(m, $("s" + i)));
    }
    const t = performance.now();
    if (pairs < FULL) {
      const n = Math.min(batch, FULL - pairs);
      for (let b = 0; b < n; b++) { const c = pairs + b, l = [2 * c, 2 * c + 1].map(i => job.lo + (job.hi - job.lo) * ((.5 + i * GOLD) % 1)), w = l.map(response);
        job.ms.forEach((m, i) => sim.add(acc[i], m, job.z, l, w)); }
      pairs += n;
    }
    if (pairs >= first() || drawn !== display) {
      drawn = display; const light = 10 ** $("light").value;
      const s = {seeing: +$("seeing").value, glow: S.view === "inner" ? 0 : .015, up: S.view === "arm" ? 150 : 0, light, white: Math.min(6e4, Math.max(1500, light / 1000)), stretch: 10 ** $("stretch").value, noisy: $("noisy").checked, span: +$("span").value};
      acc.forEach((a, i) => sim.draw(a, $("c" + i), s));
    }
    await settle();
    const ms = performance.now() - t; batch = Math.max(1, Math.min(24, Math.round(batch * Math.max(.5, Math.min(2, 30 / ms)))));
    $("wait").style.width = pairs < FULL && !S.playing ? 100 * pairs / FULL + "%" : 0;
    if (pairs >= FULL && done === optics && drawn === display) return;
  }
};
let response;
const ready = async () => { if (sim || problem) return wake();
  try { const m = await import("./sim.js" + version); if (sim) return; response = m.response; sim = new m.Sim(); acc = [sim.begin(), sim.begin()];
    sim.canvas.addEventListener("webglcontextlost", () => fail(Error("The graphics card stopped. Reload the page."))); wake(); } catch (e) { fail(e); } };
// Makes the pictures as large as the height allows, with the sliders below them.
const size = () => { if (problem) return; const two = innerWidth > 600, W = $("stage").clientWidth - 24, H = $("stage").clientHeight - 24, set = Math.max($("o0").offsetHeight, $("o1").offsetHeight) + 10;
  $("panes").style.setProperty("--size", Math.floor(Math.max(Math.min(240, W), Math.min(two ? (W - 14) / 2 : W, two ? H - set : H))) + "px"); };

MODES.simulate = {range: () => [300, 5], size, busy: () => busy && pairs < first(),
  enter() { active = true; $("panes").hidden = false; for (const k in LOOKS[S.view]) $(k).value = LOOKS[S.view][k]; words(); size(); mark(); redo(); ready(); },
  leave() { active = false; $("panes").hidden = true; pop(false); },
  view() { for (const k in LOOKS[S.view]) $(k).value = LOOKS[S.view][k]; redraw(); }, focus: redo,
  picked: () => [pane[target].id],
  pick(id) { pane[target] = {id, k: original(id)}; build(target); ticks(); size(); redo(); save(); if (innerWidth <= 820) openDrawer(false); },
  start(id) { target = 0; pane[0] = {id, k: original(id)}; if (pane[1].id === id) pane[1] = {id: id === "known_bahtinov" ? "dark_lines" : "known_bahtinov", k: original(id === "known_bahtinov" ? "dark_lines" : "known_bahtinov")}; build(0); build(1); },
  address: () => pane.map((p, i) => `${["left", "right"][i]}=${p.id}${changed(p) ? ":" + order(p.id).map(s => s[0]).sort().map(n => p.k[n]) : ""}`)};
}
