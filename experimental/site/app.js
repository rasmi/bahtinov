// The window around the three modes: the list of masks, the view, the focus slider, and
// the Compare mode. test.js and simulate.js hold the other two modes.

const $ = id => document.getElementById(id);
const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
const icon = n => `<svg><use href="#i-${n}"/></svg>`;
const store = {get: (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
  set: (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} }};
const version = new URL(document.currentScript.src).search;   // "?v=...", so that new files replace old ones
const maskById = Object.fromEntries(MASKS.map(m => [m.id, m]));
const nameOf = id => maskById[id]?.name || "No mask";
const focusText = z => z ? `${z > 0 ? "+" : "−"}${Math.abs(Math.round(z))} µm` : "In focus";
const SHARP = 59;               // a star this close to focus, in um, still looks sharp

// The list of masks, in groups. Every other mask goes under "More designs" or "Classic masks".
const GROUPS = [
  ["Dark lines", ["dark_lines", "close_dark_lines", "bold_dark_lines", "four_dark_lines", "vanishing_lines"]],
  ["Long arms", ["six_degree", "five_lines", "four_lines", "twin_lines", "close_carey", "narrow", "longfork"]],
  ["Trifork", ["trifork", "ten_arms", "trifork_arcs", "fork_cross", "scissors"]]];
GROUPS.push(["More designs", MASKS.filter(m => m.isNew && !GROUPS.some(g => g[1].includes(m.id))).map(m => m.id)],
  ["Classic masks", MASKS.filter(m => !m.isNew).map(m => m.id).sort((a, b) => (b === "known_bahtinov") - (a === "known_bahtinov"))]);
GROUPS.unshift(GROUPS.pop());

// ---- State. The address holds the mode, the masks, the view and the focus.
const q = new URLSearchParams(location.search);
const S = {mode: ["test", "simulate"].includes(q.get("mode")) ? q.get("mode") : "compare",
  masks: (q.get("masks") === "all" ? MASKS.map(m => m.id) : (q.get("masks") ?? store.get("masks", "known_bahtinov,dark_lines,close_dark_lines,four_dark_lines")).split(",")).filter(id => Object.hasOwn(maskById, id)),
  view: {arm: "arm", faint: "inner", whole: "full"}[q.get("view")] || (q.get("mode") === "test" ? "arm" : "full"), z: +q.get("z") || 0, playing: false, running: false,
  designs: store.get("designs", true), drawer: store.get("drawer", true) && innerWidth > 820};
const MODES = {};               // each mode: enter, leave, and what to do when the masks, the view or the focus change
const mode = () => MODES[S.mode];
const save = () => {
  const p = []; if (S.mode !== "compare") p.push("mode=" + S.mode);
  if (S.mode === "simulate") p.push(...mode().address()); else p.push("masks=" + S.masks);
  p.push("view=" + {full: "whole", arm: "arm", inner: "faint"}[S.view]);
  if (S.z) p.push("z=" + Math.round(S.z));
  try { history.replaceState(null, "", "./?" + p.join("&")); } catch {}
  store.set("masks", S.masks.join());
};

// ---- The star pictures. step and far: um from one picture to the next, and to the last one.
// The bright star has one file for each step from 0 to +far, 1000 x 1000 pixels. The other
// side of focus is the same picture turned by 180 degrees. part is what is shown: left, top,
// size. The fainter star has one file with all its pictures, from -far to +far, stacked top
// to bottom, each 96 x 96 pixels.
const VIEWS = {full: {step: 10, far: 100, part: [0, 0, 1000]}, arm: {step: 10, far: 100, part: [300, 40, 400]}, inner: {step: 10, far: 200, part: [0, 0, 96]}};
const TURN = [-1, 0, 0, -1, 1001, 999];      // by 180 degrees around the star
const loading = {}, loaded = {};             // for each file: a promise, and the picture, or null if it is missing
const fileOf = (view, id, z) => view === "inner" ? `frames/${id}.webp` : `star/${id}/${Math.abs(z)}.webp`;
const fetchPicture = file => loading[file] ||= new Promise(done => { const im = new Image();
    im.onload = () => done(loaded[file] = im); im.onerror = () => done(loaded[file] = null); im.src = file + version; });
const load = (view, id, z) => fetchPicture(fileOf(view, id, z));
const loadAll = (view, id) => { const {step, far} = VIEWS[view];
  return Promise.all(Array.from({length: view === "inner" ? 1 : far / step + 1}, (_, i) => load(view, id, i * step))); };
// The two pictures on either side of this focus.
const around = (view, z) => { const {step, far} = VIEWS[view], c = Math.max(-far, Math.min(far, z)), lo = Math.min(far - step, Math.floor(c / step) * step), t = (c - lo) / step;
  return t ? [[lo, 1], [lo + step, t]] : [[lo, 1]]; };
// Each picture, cut out and scaled to the size on the screen. Drawing from the large files
// every time would be too slow with many masks.
const ready = new Map();
const scaled = (view, id, n, want) => {
  const im = loaded[fileOf(view, id, n)], {far, part: [left, top, size]} = VIEWS[view], w = Math.min(want, size), key = `${id} ${view} ${n}`;
  if (!im) return null;
  let c = ready.get(key); if (c?.width === w) return c;
  ready.set(key, c = document.createElement("canvas")); c.width = c.height = w;
  const g = c.getContext("2d"), k = w / size; g.imageSmoothingQuality = "high";
  if (view === "inner") g.drawImage(im, 0, (n + far) / 10 * size, size, size, 0, 0, w, w);
  else { g.setTransform(k, 0, 0, k, -left * k, -top * k); if (n < 0) g.transform(...TURN); g.drawImage(im, 0, 0); }
  return c; };
const forget = keep => { for (const key of ready.keys()) { const [id, view] = key.split(" "); if (!keep(id, view)) ready.delete(key); } };
// Draws the star at any focus by blending the two nearest pictures. False: not loaded yet.
const draw = (cv, view, id, z) => {
  const g = cv.getContext("2d"), W = cv.width, two = around(view, z);
  if (two.some(([n]) => loaded[fileOf(view, id, n)] === undefined)) return false;
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.fillStyle = "#000"; g.fillRect(0, 0, cv.width, cv.width); g.imageSmoothingQuality = "high";
  for (const [n, alpha] of two) { const turned = view === "full" && n < 0, c = scaled(view, id, turned ? -n : n, W); if (!c) continue;
    g.globalAlpha = alpha; if (turned) g.setTransform(-1, 0, 0, -1, 1.001 * W, .999 * W); else g.setTransform(1, 0, 0, 1, 0, 0);
    g.drawImage(c, 0, 0, W, W); }
  return true;
};

// ---- The list of masks
const disc = id => `<img src="masks/${id}.png${version}" alt="" loading="lazy">`;
const entry = m => `<div class="mask" data-id="${m.id}"><div class="pick"><label><input type="checkbox" value="${m.id}">${disc(m.id)}<canvas class="s" width="80" height="80"></canvas><span>${esc(m.name)}</span></label><button class="icon" aria-expanded="false" title="About this mask" aria-label="About ${esc(m.name)}">${icon("down")}</button></div>
<div class="info" hidden><p>${esc(m.text)}</p><dl title="On a fainter star. By eye: how far out of focus it must be before you see a change. By software: the smallest focus error a program can measure. Lower is better."><dt>By eye, faint star</dt><dd>${m.eye}</dd><dt>By software</dt><dd>${m.software}</dd></dl>${m.live ? `<button>Change this mask</button>` : ""}</div></div>`;
$("list").innerHTML = GROUPS.map(([name, ids], i) => `<section><label class="group"><input type="checkbox" data-g="${i}">${name}</label>${ids.map(id => entry(maskById[id])).join("")}</section>`).join("");
for (const row of document.querySelectorAll(".mask")) { const m = maskById[row.dataset.id], [more, edit] = row.querySelectorAll("button"), info = row.querySelector(".info");
  more.onclick = () => { info.hidden = !info.hidden; more.setAttribute("aria-expanded", !info.hidden); };
  if (edit) edit.onclick = () => change(m.id); }
$("list").onchange = e => { const t = e.target;
  if (S.mode === "simulate") return MODES.simulate.pick(t.value);
  const ids = t.dataset.g ? GROUPS[t.dataset.g][1] : [t.value];
  S.masks = t.checked ? [...new Set([...S.masks, ...ids])] : S.masks.filter(id => !ids.includes(id));
  masksChanged(); };
const masksChanged = () => { ticks(); mode().masks?.(); save(); };
const ticks = () => {
  const sim = S.mode === "simulate", on = sim ? MODES.simulate.picked() : S.masks;
  for (const b of $("list").querySelectorAll("input[value]")) { b.type = sim ? "radio" : "checkbox"; if (sim) b.name = "sim"; else b.removeAttribute("name"); b.checked = on.includes(b.value); b.closest(".mask").hidden = sim && !maskById[b.value].live; }
  GROUPS.forEach(([, ids], i) => { const b = $("list").querySelector(`[data-g="${i}"]`), n = ids.filter(id => on.includes(id)).length; b.checked = n === ids.length; b.indeterminate = n > 0 && n < ids.length;
    b.closest("section").hidden = sim && !ids.some(id => maskById[id].live); });
};
const openDrawer = (on, keep) => { document.body.classList.toggle("drawer", on); $("masks").setAttribute("aria-expanded", on); if (keep) { S.drawer = on; store.set("drawer", on); } if (on) thumbs(); };
const drawerOpen = () => document.body.classList.contains("drawer");
$("masks").onclick = () => openDrawer(!drawerOpen(), S.mode !== "simulate");
$("stage").addEventListener("pointerdown", () => { if (innerWidth <= 820 && drawerOpen()) openDrawer(false); });
const change = id => { MODES.simulate.start(id); setMode("simulate", true); };

// The small star pictures in the list. They follow the view and the focus.
const small = new Map(), seen = new Set();
const thumb = id => { const cv = small.get(id), inner = S.view === "inner", file = inner ? fileOf("inner", id) : `thumbs/${id}.webp`, im = loaded[file];
  if (im === undefined) return fetchPicture(file).then(() => seen.has(id) && thumb(id));
  if (!im) return; const g = cv.getContext("2d"), {far} = VIEWS[S.view], n = inner ? 96 : 80;
  for (const [z, alpha] of around(S.view, S.z)) { g.globalAlpha = alpha; g.drawImage(im, S.view === "arm" ? n : 0, (z + far) / 10 * n, n, n, 0, 0, 80, 80); } };
const thumbs = () => { if (drawerOpen()) for (const id of seen) thumb(id); };
const watch = new IntersectionObserver(all => { for (const e of all) { const id = e.target.closest(".mask").dataset.id; if (e.isIntersecting) { seen.add(id); thumb(id); } else seen.delete(id); } });
for (const cv of document.querySelectorAll(".s")) { small.set(cv.closest(".mask").dataset.id, cv); watch.observe(cv); }

// ---- Compare
const tiles = new Map();
const sharpness = size => Math.min(1200, Math.round(size * Math.min(2, devicePixelRatio || 1)));
const paint = id => { const cv = tiles.get(id)?.firstElementChild; if (!cv) return;
  cv.setAttribute("aria-label", `${nameOf(id)}, ${focusText(S.z)}`);
  const v = S.view, z = S.z; if (!draw(cv, v, id, z)) Promise.all(around(v, z).map(([n]) => load(v, id, n))).then(() => { if (v === S.view) paint(id); }); };
const big = d => d.onclick = () => d.classList.toggle("big");
const tile = id => { const m = maskById[id], t = document.createElement("figure"); t.className = "tile"; t.style.margin = 0;
  t.innerHTML = `<canvas role="img"></canvas><div class="cap"><span>${esc(m.name)}</span>${m.live ? `<button class="icon edit" title="Change this mask">${icon("tune")}</button>` : ""}<button class="icon x" title="Remove">${icon("x")}</button></div><button class="disc" title="Mask design">${disc(id)}</button>`;
  t.querySelector(".x").onclick = () => { S.masks = S.masks.filter(i => i !== id); masksChanged(); };
  if (m.live) t.querySelector(".edit").onclick = () => change(id);
  big(t.querySelector(".disc")); return t; };
const showTiles = () => {
  for (const [id, t] of tiles) if (!S.masks.includes(id)) { t.remove(); tiles.delete(id); forget(i => i !== id); }
  $("tiles").querySelector(".none")?.remove();
  S.masks.forEach((id, i) => { if (!tiles.has(id)) { tiles.set(id, tile(id)); loadAll(S.view, id); }
    const t = tiles.get(id); if ($("tiles").children[i] !== t) $("tiles").insertBefore(t, $("tiles").children[i] || null); });
  if (!S.masks.length) $("tiles").innerHTML = `<button class="none">Choose masks</button>`, $("tiles").firstChild.onclick = () => openDrawer(true, true);
  fit();
};
// Chooses the number of columns that makes the pictures as large as possible. When they get
// small, it switches from the whole pattern to the upper arm, unless the person chose the
// whole pattern for the small pictures.
const SMALL = 260; let keepWhole = q.get("view") === "whole";
const fit = () => {
  const n = S.masks.length, gap = n > 12 ? 6 : 12, W = $("stage").clientWidth - 24, H = $("stage").clientHeight - 24; if (!n || W < 1 || $("tiles").hidden) return;
  let cols = 1, size = 0;
  for (let c = 1; c <= n; c++) { const s = Math.min((W - gap * (c - 1)) / c, (H - gap * (Math.ceil(n / c) - 1)) / Math.ceil(n / c)); if (s > size) { size = s; cols = c; } }
  size = Math.floor(size); $("tiles").style.gridTemplateColumns = `repeat(${cols},${size}px)`; $("tiles").style.gridAutoRows = size + "px"; $("tiles").style.gap = gap + "px";
  if (size >= SMALL) keepWhole = false; else if (S.mode === "compare" && S.view === "full" && !keepWhole) { S.view = "arm"; showView(); MODES.compare.view(); save(); }
  for (const [id, t] of tiles) { const cv = t.firstElementChild, px = sharpness(size); if (cv.width !== px) { cv.width = cv.height = px; paint(id); } }
};
MODES.compare = {range: () => [VIEWS[S.view].far, 1], enter() { $("tiles").hidden = false; showTiles(); this.view(); }, leave() { $("tiles").hidden = true; forget(() => false); },
  masks: showTiles, view() { forget((id, view) => view === S.view); for (const id of S.masks) { paint(id); loadAll(S.view, id); } }, focus() { for (const id of S.masks) paint(id); }, size: fit};

// ---- Focus
let soon = 0;
const showFocus = () => { const [far] = mode().range(), pct = v => `calc(9px + (100% - 18px)*${(.5 + v / far / 2).toFixed(4)})`;
  $("z").value = S.z; $("z").setAttribute("aria-valuetext", focusText(S.z)); $("zt").textContent = focusText(S.z);
  $("z").style.setProperty("--track", `linear-gradient(90deg,var(--line) ${pct(-SHARP)},#8a6a64 0 ${pct(SHARP)},var(--line) 0)`); };
const setZ = z => { const [far] = mode().range(); S.z = Math.max(-far, Math.min(far, z)); showFocus(); soon ||= requestAnimationFrame(() => { soon = 0; mode().focus?.(); thumbs(); }); };
const SWING = 530;               // the animation: ms for each radian, so 3.3 s back and forth
const play = on => { S.playing = on; $("play").innerHTML = icon(on ? "pause" : "play"); $("play").title = on ? "Stop" : "Animate";
  if (!on) return; const t0 = performance.now() - SWING * Math.asin(Math.max(-1, Math.min(1, S.z / 80))), from = S.mode;
  const step = t => { if (!S.playing || S.mode !== from) return; if (!mode().busy?.()) setZ(Math.round(80 * Math.sin((t - t0) / SWING))); requestAnimationFrame(step); }; requestAnimationFrame(step); };
$("play").onclick = () => { play(!S.playing); save(); };
$("z").oninput = e => { play(false); setZ(+e.target.value); };
$("z").onchange = save;
$("zt").onclick = () => { play(false); setZ(0); save(); };
$("z").title = "Lighter part: the star still looks sharp (92 mm f/6.65 telescope)";

// ---- View, mask designs, mode
const showView = () => { for (const b of $("views").children) { b.setAttribute("aria-pressed", b.dataset.v === S.view); b.hidden = S.mode === "test" && b.dataset.v === "inner"; }
  const [far, step] = mode().range(); $("z").min = -far; $("z").max = far; $("z").step = step; S.z = Math.max(-far, Math.min(far, S.z)); showFocus(); thumbs(); };
for (const b of $("views").children) b.onclick = () => { S.view = b.dataset.v; keepWhole = S.view === "full"; showView(); mode().view?.(); save(); };
const showDesigns = () => { document.body.classList.toggle("nodesign", !S.designs); $("designs").setAttribute("aria-pressed", S.designs); };
$("designs").onclick = () => { S.designs = !S.designs; store.set("designs", S.designs); showDesigns(); };
const setMode = (m, push) => {
  play(false); mode().leave(); S.mode = m; if (m === "test" && S.view === "inner") S.view = "arm";
  if (push) try { history.pushState(null, "", "./?mode=" + m); } catch {}
  document.body.classList.remove("compare", "test", "simulate"); document.body.classList.add(m);
  for (const b of $("modes").children) b.setAttribute("aria-selected", b.dataset.m === m);
  $("camera").hidden = m !== "simulate"; $("focus").hidden = m === "test"; $("designs").hidden = false;
  openDrawer(m !== "simulate" && S.drawer); ticks(); showView(); mode().enter(); save();
};
for (const b of $("modes").children) b.onclick = () => { if (b.dataset.m !== S.mode) setMode(b.dataset.m, true); };
addEventListener("popstate", () => setMode(new URLSearchParams(location.search).get("mode") || "compare"));
const start = () => { showDesigns(); new ResizeObserver(() => mode().size?.()).observe($("stage")); for (const m in MODES) if (m !== S.mode) MODES[m].leave(); setMode(S.mode); };
