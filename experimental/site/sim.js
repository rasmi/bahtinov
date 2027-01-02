// Star images through a focusing mask, computed on the graphics card.
// Same optics as experimental/bench.py and field.py: for each wavelength, draw the
// pupil, add the defocus phase, Fourier transform, and add up the brightness.
// Then one more transform pair applies seeing, glow and the camera pixel.

export const F = 612, D = 92, PX = 4.42e-3, N = 1024, OS = 2, DU = PX / OS;   // mm
const HEAD = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
const float PI = 3.14159265358979;
`;

// The slot patterns from masks.py. k holds the mask's own settings.
const MASKS = `
uniform int kind; uniform vec4 k;
bool slots(float u, float pitch) { float v = u / pitch - .5; return abs(v - floor(v + .5)) <= .25; }
bool grating(vec2 p, float deg, float pitch) { float t = radians(deg); return slots(-sin(t) * p.x + cos(t) * p.y, pitch); }
bool fork(vec2 p, float n, float tilt, float pitch) {
  for (float j = 0.; j < n; j++) {
    float a = 2. * PI / n * j, s = mod(j, 2.) < .5 ? 1. : -1.;
    float u = cos(a) * p.x + sin(a) * p.y, v = -sin(a) * p.x + cos(a) * p.y;
    if (u * sin(PI / n) - abs(v) * cos(PI / n) > (n < 3. ? 1.3 : .65)) return grating(vec2(u, v), s * tilt, pitch);
  }
  return false;
}
const float R2 = ${(D / 2) ** 2}.;
float quarter(float y, float x0) { y = clamp(y, 0., sqrt(R2 - x0 * x0)); return .5 * (y * sqrt(R2 - y * y) + R2 * asin(y / sqrt(R2))) - x0 * y; }   // open area below y
bool isOpen(vec2 p) {
  float g = 1.3;
  if (dot(p, p) > ${(D / 2) ** 2}.) return false;
  if (kind == 0) {                                              // Bahtinov: tilt, pitch, fine/coarse, closed strip
    if (p.x < -k.w / 2.) return grating(p, 0., k.y);
    return p.x > k.w / 2. && abs(p.y) > g && grating(p, sign(p.y) * k.x, k.y * k.z);
  }
  if (kind == 1) return fork(p, k.z, k.x, k.y);                 // Trifork: tilt, pitch, arms
  if (kind == 2) {                                              // fork cross: tilt, pitch
    for (int j = 0; j < 4; j++) {
      float a = PI / 2. * float(j), s = j < 2 ? 1. : -1.;
      float u = cos(a) * p.x + sin(a) * p.y, v = -sin(a) * p.x + cos(a) * p.y;
      if (u > abs(v) + g) return grating(vec2(u, v), s * k.x, k.y);
    }
    return false;
  }
  if (kind == 3) {                                              // tri-Bahtinov: tilt, pitch
    float az = degrees(atan(p.y, p.x));
    for (float j = 0.; j < 3.; j++) {
      float a = 120. * j, d = mod(az - a + 180., 360.) - 180., e = mod(az - a + 360., 360.) - 180.;
      if (abs(d) < 30.) return grating(p, a, k.y);
      if (abs(e) < 30.) return grating(p, a + (e > 0. ? k.x : -k.x), k.y);
    }
    return false;
  }
  if (kind == 4) return abs(p.x) > g && grating(p, 0., p.x < 0. ? k.y : k.y / 2.);   // zipper
  if (kind == 5) return slots(p.y - p.x * p.x / (2. * k.x), k.y);                    // arcs: radius, pitch
  if (kind == 6) return p.x > g || (p.x < -g && grating(p, 0., k.y));                // bead on a wire
  if (kind == 10) {                                             // dark lines: angle, pitch, gap, closed strip
    float x0 = max(.5, k.w / 2.), ay = abs(p.y), y = ay, top = sqrt(R2 - x0 * x0);
    if (abs(p.x) < x0 || ay < .5) return false;
    float side = sign(p.x), xc = side * (.45 * ${D / 2}. + x0 / 2.);
    float t0 = k.x + side * k.z / 2., t1 = side < 0. ? 0. : 2. * k.x;
    for (int i = 0; i < 3; i++) y = ay - (p.x - xc) * tan(radians(mix(t0, t1, clamp(quarter(y, x0) / quarter(top, x0), 0., 1.))));
    return slots(y, k.y);
  }
  if (kind >= 8) {                                              // Carey: tilt, pitch, spacing; four lines: tilt, pitch
    if (min(abs(p.x), abs(p.y)) < .65) return false;
    vec2 s = sign(p);
    float a = kind == 8 ? s.y * (k.x - s.x * k.z / 2.) : k.x * (s.x < 0. ? (s.y < 0. ? -1.5 : .5) : (s.y < 0. ? -.5 : 1.5));
    return grating(vec2(p.x, p.y - s.y * 23.325), a, k.y);
  }
  return true;                                                                       // no mask
}
float cover(vec2 p, float dx) {                                 // open share of one cell
  float s = 0.;
  for (int i = 0; i < 6; i++) for (int j = 0; j < 6; j++)
    s += isOpen(p + (vec2(i, j) - 2.5) / 6. * dx) ? 1. : 0.;
  return s / 36.;
}`;

const SHADERS = {
  pupil: MASKS + `
uniform vec2 lam; uniform float dz; out vec4 o;
void main() {
  vec2 q = gl_FragCoord.xy - ${N / 2}.;
  for (int i = 0; i < 2; i++) {                                 // two wavelengths at once
    float dx = lam[i] * ${F}. / (${N}. * ${DU});
    vec2 p = q * dx;
    vec2 e = vec2(0.);
    if (dot(p, p) < ${(D / 2 + 1) ** 2}.) {
      float a = PI * dz * 1e-3 * dot(p, p) / (${F * F}. * lam[i]);
      e = cover(p, dx) * vec2(cos(a), sin(a));
    }
    if (i == 0) o.xy = e; else o.zw = e;
  }
}`,
  fft: `
uniform sampler2D src; uniform int ns; uniform bool vertical; uniform float dir; out vec4 o;
vec4 mul(vec2 w, vec4 a) { return vec4(w.x * a.x - w.y * a.y, w.x * a.y + w.y * a.x, w.x * a.z - w.y * a.w, w.x * a.w + w.y * a.z); }
void main() {                                                   // one radix-4 Stockham pass
  ivec2 c = ivec2(gl_FragCoord.xy); int j = vertical ? c.y : c.x, sub = 4 * ns;
  int s = (j / sub) * ns + j % ns;
  o = vec4(0.);
  for (int r = 0; r < 4; r++) {
    int i = s + r * ${N / 4};
    float a = dir * 2. * PI * float((r * (j % sub)) % sub) / float(sub);
    o += mul(vec2(cos(a), sin(a)), texelFetch(src, vertical ? ivec2(c.x, i) : ivec2(i, c.y), 0));
  }
}`,
  add: `
uniform sampler2D src, sum; uniform vec2 w; uniform bool first; out vec4 o;
void main() {
  ivec2 c = ivec2(gl_FragCoord.xy); vec4 e = texelFetch(src, c, 0);
  float v = w.x * dot(e.xy, e.xy) + w.y * dot(e.zw, e.zw);
  o = vec4(v + (first ? 0. : texelFetch(sum, c, 0).x), 0., 0., 0.);
}`,
  blur: `
uniform sampler2D src; uniform float sig, glow; out vec4 o;
float sinc(float x) { return abs(x) < 1e-5 ? 1. : sin(PI * x) / (PI * x); }
void main() {
  ivec2 c = ivec2(gl_FragCoord.xy);
  vec2 f = vec2(c - ${N} * ivec2(greaterThanEqual(c, ivec2(${N / 2})))) / (${N}. * ${DU});
  float k2 = dot(f, f);
  float h = (1. - glow) * exp(-2. * PI * PI * sig * sig * k2) + glow * exp(-2. * PI * .05 * sqrt(k2));
  o = texelFetch(src, c, 0) * h * sinc(f.x * ${PX}) * sinc(f.y * ${PX}) / ${N * N}.;
}`,
  camera: `
uniform sampler2D src; uniform float light, white, stretch, seed; uniform bool noisy; out vec4 o;
float h(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031 + seed); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void main() {                                                   // one texel is one camera pixel
  ivec2 c = ivec2(gl_FragCoord.xy);
  float e = max(texelFetch(src, (c * ${OS} + ${N / 2}) % ${N}, 0).x, 0.) * ${OS * OS}. * light;
  if (noisy) { vec2 p = vec2(c);
    e += sqrt(e + 12.) * sqrt(-2. * log(max(h(p), 1e-6))) * cos(2. * PI * h(p + 517.)); }
  float s = white / stretch;
  o = vec4(vec3(asinh(clamp(e, 0., white) / s) / asinh(stretch)), 1.);
}`,
  show: `
uniform sampler2D src; uniform vec2 size; uniform float span, up; out vec4 o;
void main() {
  vec2 p = (gl_FragCoord.xy / size - .5) * span / ${N / OS}. + .5 + .5 / ${N / OS}.;
  p.y += up / ${N / OS}.;                                       // pixels above the star
  o = vec4(texture(src, p).rgb, 1.);
}`,
  slots: MASKS + `
uniform vec2 size; out vec4 o;
void main() { float dx = ${D + 4}. / size.x; o = vec4(vec3(cover((gl_FragCoord.xy - size / 2.) * dx, dx)), 1.); }`,
};

// 400-700 nm response used in bench.py (weight per wavelength, nm)
export const response = l => Math.exp(-0.5 * ((l - 530) / 110) ** 2) / (1 + Math.exp(-(l - 410) / 6)) / (1 + Math.exp((l - 690) / 6));

export class Sim {
  constructor() {
    this.canvas = document.createElement("canvas");
    const g = this.g = this.canvas.getContext("webgl2", {preserveDrawingBuffer: true, antialias: false});
    if (!g) throw Error("This browser has no WebGL 2.");
    if (!g.getExtension("EXT_color_buffer_float")) throw Error("This graphics card can't draw to floating-point pictures.");
    this.p = {};
    for (const [name, body] of Object.entries(SHADERS)) {
      const pr = g.createProgram();
      for (const [type, src] of [[g.VERTEX_SHADER, `#version 300 es\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0.,1.);}`], [g.FRAGMENT_SHADER, HEAD + body]]) {
        const s = g.createShader(type); g.shaderSource(s, src); g.compileShader(s); g.attachShader(pr, s);
        if (!g.getShaderParameter(s, g.COMPILE_STATUS)) throw Error(name + ": " + g.getShaderInfoLog(s));
      }
      g.linkProgram(pr);
      if (!g.getProgramParameter(pr, g.LINK_STATUS)) throw Error(name + ": " + g.getProgramInfoLog(pr));
      const u = {}; for (let i = 0; i < g.getProgramParameter(pr, g.ACTIVE_UNIFORMS); i++) { const a = g.getActiveUniform(pr, i); u[a.name] = [g.getUniformLocation(pr, a.name), a.type]; }
      this.p[name] = {pr, u};
    }
    g.bindVertexArray(g.createVertexArray());
    this.a = this.target(N); this.b = this.target(N); this.cam = this.target(N / OS, true);
    if (g.checkFramebufferStatus(g.FRAMEBUFFER) !== g.FRAMEBUFFER_COMPLETE) throw Error("This graphics card can't draw to floating-point pictures.");
  }
  target(n, bytes) {
    const g = this.g, t = g.createTexture(), f = g.createFramebuffer();
    g.bindTexture(g.TEXTURE_2D, t); g.texStorage2D(g.TEXTURE_2D, 1, bytes ? g.RGBA8 : g.RGBA32F, n, n);
    for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, bytes ? g.LINEAR : g.NEAREST);
    for (const k of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, k, g.CLAMP_TO_EDGE);
    g.bindFramebuffer(g.FRAMEBUFFER, f); g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, t, 0);
    return {t, f, n};
  }
  run(name, out, vals) {
    const g = this.g, {pr, u} = this.p[name]; let unit = 0;
    g.useProgram(pr); g.bindFramebuffer(g.FRAMEBUFFER, out ? out.f : null);
    const n = out ? out.n : this.canvas.width; g.viewport(0, 0, n, out ? n : this.canvas.height);
    for (const [k, v] of Object.entries(vals)) { if (!u[k]) continue; const [loc, type] = u[k];
      if (type === g.SAMPLER_2D) { g.activeTexture(g.TEXTURE0 + unit); g.bindTexture(g.TEXTURE_2D, v.t); g.uniform1i(loc, unit++); }
      else if (type === g.FLOAT) g.uniform1f(loc, v); else if (type === g.FLOAT_VEC2) g.uniform2fv(loc, v); else if (type === g.FLOAT_VEC4) g.uniform4fv(loc, v); else g.uniform1i(loc, v); }
    g.drawArrays(g.TRIANGLES, 0, 3);
  }
  fft(dir) {                                                    // transforms this.a in place
    for (const vertical of [0, 1]) for (let ns = 1; ns < N; ns *= 4) { this.run("fft", this.b, {src: this.a, ns, vertical, dir}); [this.a, this.b] = [this.b, this.a]; }
  }
  // A picture that gets better as wavelengths are added.
  begin() { return {s: this.target(N), t: this.target(N), total: 0, n: 0}; }
  reset(acc) { acc.total = acc.n = 0; }
  // Adds two wavelengths (nm) with weights.
  add(acc, mask, dz, l, w) {
    const lam = l.map(x => x * 1e-6);
    this.run("pupil", this.a, {...mask, lam, dz}); this.fft(-1);
    const norm = lam.map((x, i) => w[i] * (x * F / (N * DU)) ** 2 / (N * N) / (Math.PI * D * D / 4));
    this.run("add", acc.t, {src: this.a, sum: acc.s, w: norm, first: acc.n === 0});
    [acc.s, acc.t] = [acc.t, acc.s]; acc.total += w[0] + w[1]; acc.n += 2;
  }
  blur(acc, seeing, glow) {
    const g = this.g;
    this.run("add", this.a, {src: acc.s, sum: acc.s, w: [0, 0], first: false});   // copy
    this.fft(-1); this.run("blur", this.b, {src: this.a, sig: seeing * Math.PI / 648000 * F / 2.3548, glow}); [this.a, this.b] = [this.b, this.a]; this.fft(1);
  }
  draw(acc, cv, s) {
    this.blur(acc, s.seeing, s.glow);
    this.run("camera", this.cam, {src: this.a, light: s.light / acc.total, white: s.white, stretch: s.stretch, noisy: s.noisy, seed: s.seed || 0});
    this.size(cv); this.run("show", null, {src: this.cam, size: [cv.width, cv.height], span: s.span, up: s.up || 0});
    cv.getContext("2d").drawImage(this.canvas, 0, 0);
  }
  slots(mask, cv) { this.size(cv); this.run("slots", null, {...mask, size: [cv.width, cv.height]}); cv.getContext("2d").drawImage(this.canvas, 0, 0); }
  size(cv) { if (this.canvas.width !== cv.width || this.canvas.height !== cv.height) { this.canvas.width = cv.width; this.canvas.height = cv.height; } }
  // For tests: camera pixels as fractions of the bare aperture's light.
  read(acc, seeing, glow) {
    this.blur(acc, seeing, glow); const g = this.g, d = new Float32Array(4 * N * N), o = [];
    g.bindFramebuffer(g.FRAMEBUFFER, this.a.f); g.readPixels(0, 0, N, N, g.RGBA, g.FLOAT, d);
    for (let y = 0; y < N; y += OS) for (let x = 0; x < N; x += OS) o.push(d[4 * (((y + N / 2) % N) * N + (x + N / 2) % N)] * OS * OS / acc.total);
    return o;
  }
}
