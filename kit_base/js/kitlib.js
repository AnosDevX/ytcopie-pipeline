// kitlib.js : bibliothèque générale des kits (fournie par le pipeline, ne pas réécrire).
// Rendu toon avec contours encrés, monde complet (sol, ciel, montagnes, arbres, maison...), pièces courantes,
// caméra, animation et sous-titres. Tout est une fonction pure du temps : aucun hasard non seedé, aucune horloge.
// Voir kitlib.md pour la liste des fonctions.
import * as THREE from 'three';
export { THREE };

// ───────────────────────── maths, temps, hasard seedé ─────────────────────────
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, u) => a + (b - a) * u;
export const ease = (u) => u * u * (3 - 2 * u);
export const k = (t, a, b) => ease(clamp((t - a) / (b - a)));              // 0→1 entre a et b (adouci)
export const win = (t, a, b, f = 0.25) => Math.min(k(t, a, a + f), 1 - k(t, b - f, b)); // 0→1→0
export const pop = (t, a) => { const x = (t - a) / 0.25; return x <= 0 ? 0 : x < 0.7 ? lerp(0.6, 1.05, x / 0.7) : x < 1 ? lerp(1.05, 1, (x - 0.7) / 0.3) : 1; };
export const back = (x) => { x = clamp(x); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2; };
export function track(keys, t) {                                              // [[t, valeur|[v...]], ...]
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) if (t < keys[i][0]) {
    const [a, va] = keys[i - 1], [b, vb] = keys[i], u = k(t, a, b);
    return Array.isArray(va) ? va.map((v, j) => lerp(v, vb[j], u)) : lerp(va, vb, u);
  }
  return keys[keys.length - 1][1];
}
export function rng(seed = 1) { let s = seed >>> 0 || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647; }
let _rnd = rng(7); export const rnd = () => _rnd();
const hash2 = (i, j, s = 0) => { let h = (i * 374761393 + j * 668265263 + s * 1442695041) | 0; h = (h ^ (h >>> 13)) * 1274126177 | 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
export function noise2(x, z, s = 0) {
  const i = Math.floor(x), j = Math.floor(z), fx = x - i, fz = z - j, ux = ease(fx), uz = ease(fz);
  return lerp(lerp(hash2(i, j, s), hash2(i + 1, j, s), ux), lerp(hash2(i, j + 1, s), hash2(i + 1, j + 1, s), ux), uz);
}
export const fbm = (x, z, s = 0) => noise2(x, z, s) * 0.55 + noise2(x * 2.1, z * 2.1, s + 1) * 0.3 + noise2(x * 4.3, z * 4.3, s + 2) * 0.15;
const col = (c) => new THREE.Color(c);
export const mixHex = (a, b, u) => '#' + col(a).lerp(col(b), u).getHexString();

// ───────────────────────── matériaux toon + contour encré ─────────────────────────
const gradTex = (() => { const d = new Uint8Array([110, 170, 222, 255]); const t = new THREE.DataTexture(d, 4, 1, THREE.RedFormat); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; })();
const mats = new Map();
export function toon(color, o = {}) {
  const key = color + JSON.stringify(o);
  if (o.map || o.alphaMap || !mats.has(key)) { const m = new THREE.MeshToonMaterial({ color, gradientMap: gradTex, ...o }); if (o.map || o.alphaMap) return m; mats.set(key, m); }
  return mats.get(key);
}
export const flat = (color, o = {}) => new THREE.MeshBasicMaterial({ color, ...o });
const inkMat = new THREE.ShaderMaterial({
  side: THREE.BackSide,
  uniforms: { px: { value: 2.4 }, res: { value: new THREE.Vector2(1920, 1080) }, col: { value: new THREE.Color('#141c30') } },
  vertexShader: `attribute vec3 sn; uniform float px; uniform vec2 res;
    void main(){ vec4 p = projectionMatrix*modelViewMatrix*vec4(position,1.0);
      vec3 n = normalize(normalMatrix*sn); vec2 d = (projectionMatrix*vec4(n,0.0)).xy*res;
      float l = length(d); if(l>1e-5) p.xy += d/l*px*2.0/res*p.w; p.z += 0.00004*p.w; gl_Position = p; }`,
  fragmentShader: `uniform vec3 col; void main(){ gl_FragColor = vec4(col,1.0); }`,
});
export const setInk = (w, h, px = 2.4, color = '#141c30') => { inkMat.uniforms.res.value.set(w, h); inkMat.uniforms.px.value = px * h / 1080; inkMat.uniforms.col.value.set(color); };
function smoothNormals(g) {
  if (g.attributes.sn) return;
  const p = g.attributes.position, n = g.attributes.normal, acc = new Map(), keys = [];
  for (let i = 0; i < p.count; i++) {
    const key = `${Math.round(p.getX(i) * 500)},${Math.round(p.getY(i) * 500)},${Math.round(p.getZ(i) * 500)}`;
    keys.push(key); if (!acc.has(key)) acc.set(key, V());
    acc.get(key).add(V(n.getX(i), n.getY(i), n.getZ(i)));
  }
  const out = new Float32Array(p.count * 3);
  keys.forEach((key, i) => acc.get(key).clone().normalize().toArray(out, i * 3));
  g.setAttribute('sn', new THREE.BufferAttribute(out, 3));
}
export function mesh(geo, mat, parent, pos, o = {}) {
  const m = new THREE.Mesh(geo, mat);
  if (pos) m.position.set(...pos);
  if (o.rot) m.rotation.set(...o.rot);
  if (o.scale) m.scale.set(...o.scale);
  m.castShadow = o.cast !== false; m.receiveShadow = o.receive !== false;
  if (o.ink !== false) { smoothNormals(geo); const e = new THREE.Mesh(geo, inkMat); e.userData.ink = true; m.add(e); }
  if (parent) parent.add(m);
  return m;
}
export function group(parent, pos, rotY = 0) { const g = new THREE.Group(); if (pos) g.position.set(...pos); g.rotation.y = rotY; if (parent) parent.add(g); return g; }

export function rboxGeo(w, h, d, b = 0.02) {
  b = Math.min(b, w * 0.3, h * 0.3, d * 0.3);
  const s = new THREE.Shape(), x = w / 2 - b, y = h / 2 - b;
  s.moveTo(-x, -y); s.lineTo(x, -y); s.lineTo(x, y); s.lineTo(-x, y); s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth: Math.max(0.001, d - 2 * b), bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelSegments: 2, curveSegments: 4 });
  g.translate(0, 0, -(d - 2 * b) / 2);
  return g;
}
export const box = (p, w, h, d, color, pos, o = {}) => mesh(rboxGeo(w, h, d, o.b ?? 0.02), o.mat || toon(color), p, pos, o);
export const cyl = (p, r1, r2, h, color, pos, o = {}) => mesh(new THREE.CylinderGeometry(r1, r2, h, o.seg || 18), o.mat || toon(color), p, pos, o);
export const ball = (p, r, color, pos, o = {}) => mesh(new THREE.SphereGeometry(r, o.seg || 18, 12), o.mat || toon(color), p, pos, o);
export const cone = (p, r, h, color, pos, o = {}) => mesh(new THREE.ConeGeometry(r, h, o.seg || 12), o.mat || toon(color), p, pos, o);
export const tube = (p, pts, r, color, o = {}) => mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((a) => (Array.isArray(a) ? V(...a) : a)), !!o.closed, 'catmullrom', o.tension ?? 0.3), o.seg || 48, r, o.radial || 8, !!o.closed), o.mat || toon(color), p, null, o);
const screwG = new THREE.CylinderGeometry(0.022, 0.022, 0.012, 8), screwM = toon('#c9ced6');
export function screw(p, pos, rot) { const m = new THREE.Mesh(screwG, screwM); m.position.set(...pos); if (rot) m.rotation.set(...rot); p.add(m); return m; }
export function screwRow(p, a, b, n, rot) { for (let i = 0; i < n; i++) screw(p, [lerp(a[0], b[0], i / (n - 1)), lerp(a[1], b[1], i / (n - 1)), lerp(a[2], b[2], i / (n - 1))], rot); }
export function glint(p, pos, w = 0.06, h = 0.3, rot = -0.5) { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), flat('#ffffff', { transparent: true, opacity: 0.55 })); m.position.set(...pos); m.rotation.z = rot; p.add(m); return m; }
export function canvasTex(w, h, draw, repeat) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...repeat); }
  return t;
}
export function label(p, text, w, h, pos, bg = '#f2ece1', fg = '#14203a', rot) {
  const tex = canvasTex(256, Math.round(256 * h / w), (g, W, H) => { g.fillStyle = bg; g.fillRect(0, 0, W, H); g.fillStyle = fg; g.font = `900 ${Math.round(H * 0.5)}px sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, W / 2, H / 2); });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex })); m.position.set(...pos); if (rot) m.rotation.set(...rot); p.add(m); return m;
}

// Assemblage de très nombreuses petites formes en UN seul mesh (herbe, fleurs, arbres lointains) : pas de contour, très rapide.
export class Batch {
  constructor() { this.pos = []; this.nor = []; this.col = []; this.idx = []; }
  add(geo, color, x = 0, y = 0, z = 0, sx = 1, sy = 1, sz = 1, ry = 0) {
    const g = geo.index ? geo.toNonIndexed() : geo.clone(); g.computeVertexNormals();
    const m = new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, ry, 0)), V(sx, sy, sz));
    const nm = new THREE.Matrix3().getNormalMatrix(m), c = col(color), p = g.attributes.position, n = g.attributes.normal, v = V(), nn = V();
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i).applyMatrix4(m); nn.fromBufferAttribute(n, i).applyMatrix3(nm).normalize();
      this.pos.push(v.x, v.y, v.z); this.nor.push(nn.x, nn.y, nn.z); this.col.push(c.r, c.g, c.b);
    }
    return this;
  }
  build(parent, o = {}) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.nor, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3));
    const m = new THREE.Mesh(g, new THREE.MeshToonMaterial({ vertexColors: true, gradientMap: gradTex, side: o.double ? THREE.DoubleSide : THREE.FrontSide }));
    m.castShadow = !!o.cast; m.receiveShadow = true; if (parent) parent.add(m); return m;
  }
}

// ───────────────────────── lumière, ciel, heure de la journée ─────────────────────────
export const SKY = {
  day: { top: '#6fa8dc', bot: '#dbeaf2', fog: '#cfe0e8', sun: '#fff3da', sunI: 1.5, hemi: 1.6, ground: '#8c8470', sunPos: [60, 90, 40] },
  morning: { top: '#8fb4da', bot: '#ffe2b8', fog: '#f1dcc4', sun: '#ffe2b0', sunI: 1.35, hemi: 1.45, ground: '#8f8570', sunPos: [90, 40, 30] },
  golden: { top: '#7ea0d0', bot: '#ffc98a', fog: '#f2c9a0', sun: '#ffc27a', sunI: 1.4, hemi: 1.25, ground: '#8a7458', sunPos: [-90, 34, 40] },
  dusk: { top: '#4a5684', bot: '#f0a878', fog: '#c9a392', sun: '#ff9d6a', sunI: 0.9, hemi: 0.95, ground: '#6d5c58', sunPos: [-100, 14, 20] },
  night: { top: '#0d1530', bot: '#2c3c60', fog: '#25324f', sun: '#7f9fe0', sunI: 0.35, hemi: 0.5, ground: '#1c2438', sunPos: [-40, 80, -30] },
  overcast: { top: '#8d9aa6', bot: '#d3d9de', fog: '#c3cbd1', sun: '#e8edf0', sunI: 0.7, hemi: 1.7, ground: '#7c8088', sunPos: [30, 90, 20] },
};
export function skyMix(a, b, u) { const A = SKY[a] || a, B = SKY[b] || b, o = {}; for (const key of ['top', 'bot', 'fog', 'sun', 'ground']) o[key] = mixHex(A[key], B[key], u); for (const key of ['sunI', 'hemi']) o[key] = lerp(A[key], B[key], u); o.sunPos = A.sunPos.map((v, i) => lerp(v, B.sunPos[i], u)); return o; }

// ───────────────────────── scène (stage) : renderer, caméra, lumières, sous-titres ─────────────────────────
export async function createStage(output, { W = 1920, H = 1080, fov = 32, shadow = 24, far = 1500, ink = 2.4 } = {}) {
  output.width = W; output.height = H;
  const ctx = output.getContext('2d');
  try { for (const [n, f] of [['KitHand', 'hand'], ['KitMono', 'mono']]) { const ff = new FontFace(n, `url(./vendor/fonts/${f}.woff2)`); await ff.load(); document.fonts.add(ff); } } catch (e) { /* police système */ }
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, preserveDrawingBuffer: true });
  renderer.setSize(W, H, false); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  setInk(W, H, ink);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(fov, W / H, 0.1, far);
  const hemi = new THREE.HemisphereLight('#ffffff', '#8c8470', 1.6); scene.add(hemi);
  const sun = new THREE.DirectionalLight('#fff3da', 1.5); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -shadow, right: shadow, top: shadow, bottom: -shadow, near: 1, far: 260 });
  sun.shadow.radius = 4; sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03; scene.add(sun, sun.target);
  const gl = renderer.getContext(), ext = gl.getExtension('WEBGL_debug_renderer_info');
  const st = {
    W, H, ctx, renderer, scene, cam, hemi, sun, skyUni: null, gpu: ext ? String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)) : 'inconnu',
    setSky(s) {                                                             // nom de SKY.* ou objet issu de skyMix
      s = typeof s === 'string' ? SKY[s] : s;
      scene.background = col(s.bot); scene.fog = new THREE.Fog(s.fog, 120, 900);
      sun.color.set(s.sun); sun.intensity = s.sunI; hemi.intensity = s.hemi; hemi.color.set(s.top).lerp(col('#ffffff'), 0.6); hemi.groundColor.set(s.ground);
      sun.position.set(...s.sunPos); if (st.skyUni) { st.skyUni.top.value.set(s.top); st.skyUni.bot.value.set(s.bot); }
    },
    setCam(pos, target, f) { cam.position.set(...pos); cam.lookAt(...target); if (f && f !== cam.fov) { cam.fov = f; cam.updateProjectionMatrix(); } },
    camTrack(keys, t) { const p = track(keys.map((q) => [q[0], q[1]]), t), g = track(keys.map((q) => [q[0], q[2]]), t); st.setCam(p, g); },
    present() { ctx.drawImage(renderer.domElement, 0, 0, W, H); },
    draw() { renderer.render(scene, cam); st.present(); },
  };
  return st;
}

// ───────────────────────── sous-titres : [y:jaune] [g:vert] [c:cyan] [o:orange] [r:rouge] [i:bleu clair], « | » = nouveau groupe ─────────────────────────
const SUBCOL = { y: '#ffc533', g: '#4be862', c: '#3fd0ff', i: '#a9d4ff', o: '#ff8040', r: '#ff5050' };
export function parseSubs(list) {
  return list.flatMap(([a, b, s]) => {
    const parts = s.split('|').map((p) => { const segs = []; p.replace(/\[(\w):([^\]]+)\]|([^\[]+)/g, (_, c, txt, plain) => segs.push([txt || plain, c ? SUBCOL[c] : '#fff'])); return { segs, n: segs.reduce((m, q) => m + q[0].length, 0) + 3 }; });
    const tot = parts.reduce((m, p) => m + p.n, 0); let acc = a;
    return parts.map((p) => { const s0 = acc; acc += (b - a) * p.n / tot; return { a: s0, b: acc, segs: p.segs }; });
  });
}
export function drawSubs(st, chunks, t, { y = 0.88, size = 0.062 } = {}) {
  const c = chunks.find((q) => t >= q.a && t < q.b); if (!c) return;
  const { ctx, W, H } = st; let fs = Math.round(H * size); ctx.save();
  const setF = () => { ctx.font = `900 ${fs}px "Nunito","Segoe UI","Helvetica Neue",Arial,sans-serif`; }; setF(); ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
  let w = c.segs.reduce((m, [s]) => m + ctx.measureText(s).width, 0);
  if (w > W * 0.9) { fs = Math.floor(fs * W * 0.9 / w); setF(); w = c.segs.reduce((m, [s]) => m + ctx.measureText(s).width, 0); }   // le texte tient toujours dans l'image
  let x = (W - w) / 2; const yy = H * y;
  const a = Math.min(1, (t - c.a) / 0.08, (c.b - t) / 0.08); ctx.globalAlpha = clamp(a, 0, 1);
  for (const [s, color] of c.segs) { ctx.lineWidth = fs * 0.2; ctx.strokeStyle = '#0b1020'; ctx.strokeText(s, x, yy); ctx.fillStyle = color; ctx.fillText(s, x, yy); x += ctx.measureText(s).width; }
  ctx.restore();
}

// ───────────────────────── terrain, montagnes, vraie campagne ─────────────────────────
export function terrainH(x, z, R0 = 42) {                                    // 0 sur la parcelle, collines puis montagnes au loin
  const r = Math.hypot(x, z), u = ease(clamp((r - R0) / 130));
  return u * (fbm(x * 0.011 + 3, z * 0.011 + 7, 1) * 34 - 4) + ease(clamp((r - 180) / 220)) * 22;
}
const FIELD = ['#9fbf5a', '#b4c466', '#c9b35a', '#7ea04a', '#8a9a4a', '#a8a06a'];
export function makeWorld(scene, { R0 = 42, seed = 3, grass = '#6fae45', trees = true, rural = true } = {}) {
  const w = { group: group(scene), updaters: [], R0 };
  // sol continu jusqu'à l'horizon, avec collines, champs et bois en couleurs de sommets
  const N = 220, SZ = 1500, g = new THREE.PlaneGeometry(SZ, SZ, N, N); g.rotateX(-Math.PI / 2);
  const p = g.attributes.position, cs = new Float32Array(p.count * 3), c = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i), h = terrainH(x, z, R0); p.setY(i, h - 0.03);
    const r = Math.hypot(x, z), far = clamp((r - R0) / 260), n = fbm(x * 0.02, z * 0.02, 5), f = fbm(x * 0.006 + 9, z * 0.006 + 2, 8);
    c.set(grass).lerp(col(mixHex('#4f8a3a', '#7aa04a', n)), 0.5 + 0.5 * far);
    if (rural && r > R0 * 1.2) { const k2 = clamp((f - 0.42) * 6); c.lerp(col(FIELD[Math.floor(hash2(Math.floor(x / 90), Math.floor(z / 90), seed) * FIELD.length)]), k2 * 0.75 * (1 - clamp((h - 22) / 14))); }
    if (h > 20) c.lerp(col('#8d8f86'), clamp((h - 20) / 22));
    if (h > 34) c.lerp(col('#e9eef2'), clamp((h - 34) / 10));
    cs[i * 3] = c.r; cs[i * 3 + 1] = c.g; cs[i * 3 + 2] = c.b;
  }
  g.setAttribute('color', new THREE.BufferAttribute(cs, 3)); g.computeVertexNormals();
  const terr = new THREE.Mesh(g, new THREE.MeshToonMaterial({ vertexColors: true, gradientMap: gradTex })); terr.receiveShadow = true; w.group.add(terr); w.terrain = terr;
  // pelouse détaillée autour de la maison (texture d'herbe, bord fondu)
  const lawnTex = canvasTex(1024, 1024, (cx, W, H) => {
    cx.fillStyle = grass; cx.fillRect(0, 0, W, H); const r = rng(11);
    for (let i = 0; i < 5200; i++) { cx.fillStyle = `hsla(${88 + r() * 40},${42 + r() * 20}%,${28 + r() * 24}%,${0.12 + r() * 0.25})`; cx.beginPath(); cx.ellipse(r() * W, r() * H, 3 + r() * 9, 1 + r() * 3, r() * 3.14, 0, 6.28); cx.fill(); }
  }, [7, 7]);
  const alpha = canvasTex(256, 256, (cx, W, H) => { const gr = cx.createRadialGradient(W / 2, H / 2, W * 0.28, W / 2, H / 2, W * 0.5); gr.addColorStop(0, '#fff'); gr.addColorStop(1, '#000'); cx.fillStyle = gr; cx.fillRect(0, 0, W, H); });
  alpha.colorSpace = THREE.NoColorSpace;
  const lawn = new THREE.Mesh(new THREE.CircleGeometry(R0 * 0.95, 64).rotateX(-Math.PI / 2), new THREE.MeshToonMaterial({ map: lawnTex, alphaMap: alpha, transparent: true, depthWrite: false, gradientMap: gradTex }));
  lawn.geometry.setAttribute('uv', new THREE.Float32BufferAttribute(Array.from({ length: lawn.geometry.attributes.position.count }, (_, i) => { const x = lawn.geometry.attributes.position.getX(i), z = lawn.geometry.attributes.position.getZ(i); return [x / (R0 * 1.9) + 0.5, z / (R0 * 1.9) + 0.5]; }).flat(), 2));
  lawn.position.y = 0.012; lawn.receiveShadow = true; lawn.renderOrder = 1; w.group.add(lawn);
  // chaînes de montagnes lointaines (deux couches, bleutées par la brume)
  for (const [R, hh, cl, cl2, sd] of [[760, 120, '#7d8ea6', '#d9e3ee', 1], [640, 78, '#6f8c9a', '#cfdce4', 2]]) {
    const S = 220, pos = [], colr = [], idx = [], cc = new THREE.Color();
    for (let i = 0; i <= S; i++) {
      const a = i / S * Math.PI * 2, rr = fbm(Math.cos(a) * 3 + sd, Math.sin(a) * 3, 20 + sd) * 0.9 + 0.25, hgt = hh * rr * (0.6 + 0.4 * noise2(i * 0.35, sd, 4));
      pos.push(Math.cos(a) * R, -20, Math.sin(a) * R, Math.cos(a) * R, hgt - 12, Math.sin(a) * R);
      cc.set(cl); colr.push(cc.r, cc.g, cc.b); cc.set(cl).lerp(col(cl2), clamp((hgt - hh * 0.5) / (hh * 0.5))); colr.push(cc.r, cc.g, cc.b);
      if (i < S) { const q = i * 2; idx.push(q, q + 1, q + 2, q + 1, q + 3, q + 2); }
    }
    const mg = new THREE.BufferGeometry(); mg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); mg.setAttribute('color', new THREE.Float32BufferAttribute(colr, 3)); mg.setIndex(idx); mg.computeVertexNormals();
    const mm = new THREE.Mesh(mg, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide, fog: true })); w.group.add(mm);
  }
  // bois, haies et arbres dispersés dans la campagne (un seul mesh)
  if (trees) w.forest = scatterTrees(w.group, { count: 420, rMin: R0 * 0.95, rMax: 420, seed, clump: true });
  // nuages qui avancent lentement (fonction du temps)
  w.clouds = Array.from({ length: 9 }, (_, i) => { const r = rng(40 + i), cg = group(w.group, [(r() - 0.5) * 700, 90 + r() * 60, (r() - 0.5) * 700]); cg.userData.x0 = cg.position.x; cg.userData.sp = 1.5 + r() * 1.5; for (let j = 0; j < 5; j++) ball(cg, 12 + r() * 12, '#ffffff', [(j - 2) * 14, r() * 5, (r() - 0.5) * 12], { ink: false, cast: false, mat: flat('#ffffff', { transparent: true, opacity: 0.93 }) }); return cg; });
  w.update = (t) => { for (const c2 of w.clouds) { c2.position.x = ((c2.userData.x0 + t * c2.userData.sp + 380) % 760) - 380; } for (const u of w.updaters) u(t); };
  return w;
}

// ───────────────────────── végétation ─────────────────────────
const CROWN = { round: ['#4f9a3c', '#5fae48', '#3f8a35'], pine: ['#2f6a45', '#3a7a50', '#285c3c'], birch: ['#7fb84a', '#8cc457', '#6fa63f'], autumn: ['#d8892b', '#c9602a', '#e0a63a'] };
let _bark = null;
const barkTex = () => _bark || (_bark = canvasTex(128, 256, (c, W, H) => { c.fillStyle = '#6a4a2e'; c.fillRect(0, 0, W, H); const r = rng(17); for (let i = 0; i < 90; i++) { c.strokeStyle = `rgba(${r() < 0.5 ? '30,18,8' : '140,105,70'},${0.2 + r() * 0.35})`; c.lineWidth = 1 + r() * 3; const x = r() * W; c.beginPath(); c.moveTo(x, 0); c.bezierCurveTo(x + (r() - 0.5) * 14, H * 0.3, x + (r() - 0.5) * 14, H * 0.6, x + (r() - 0.5) * 10, H); c.stroke(); } }, [2, 3]));
function trunkGeo(h, r0, r1, flare = 1.7) { const pts = []; for (let i = 0; i <= 10; i++) { const u = i / 10; pts.push(new THREE.Vector2(lerp(r0, r1, u) * (1 + (flare - 1) * Math.pow(1 - u, 4)), u * h)); } return new THREE.LatheGeometry(pts, 12); }
export function makeTree(parent, pos, { kind = 'round', h = 6, seed = 1, ink = true, rotY = 0, colors = null } = {}) {
  const g = group(parent, pos, rotY), r = rng(seed), cs = colors || CROWN[kind] || CROWN.round, S = h / 6, bark = kind === 'birch' ? toon('#ece8de') : toon('#ffffff', { map: barkTex() });
  if (kind === 'pine') {
    mesh(trunkGeo(h * 0.45, 0.14 * S, 0.07 * S), bark, g, [0, 0, 0], { ink });
    for (let i = 0; i < 7; i++) { const u = i / 6, rad = h * (0.3 - u * 0.2) * (0.9 + r() * 0.2), cn = cone(g, rad, h * 0.24, cs[i % 3], [0, h * (0.2 + u * 0.68), 0], { seg: 10, ink }); cn.rotation.y = r() * 3; cn.scale.set(1 + (r() - 0.5) * 0.12, 1, 1 + (r() - 0.5) * 0.12); }
    cone(g, h * 0.04, h * 0.14, cs[0], [0, h * 0.98, 0], { seg: 8, ink });
  } else if (kind === 'poplar') {
    mesh(trunkGeo(h * 0.3, 0.1 * S, 0.07 * S), bark, g, [0, 0, 0], { ink });
    for (let i = 0; i < 5; i++) mesh(new THREE.IcosahedronGeometry(h * (0.17 - i * 0.012), 1), toon(cs[i % 3]), g, [(r() - 0.5) * 0.3, h * (0.38 + i * 0.13), (r() - 0.5) * 0.3], { scale: [1, 1.5, 1], ink });
  } else {
    mesh(trunkGeo(h * 0.5, 0.15 * S, 0.075 * S), bark, g, [0, 0, 0], { ink });
    const N = 4 + Math.floor(r() * 2); for (let i = 0; i < N; i++) { const a = i / N * 6.283 + r(), ln = h * (0.28 + r() * 0.1), tip = [Math.cos(a) * h * 0.2, h * (0.62 + r() * 0.1), Math.sin(a) * h * 0.2]; tube(g, [[0, h * 0.42, 0], [Math.cos(a) * h * 0.08, h * 0.5, Math.sin(a) * h * 0.08], tip], 0.04 * S, kind === 'birch' ? '#ece8de' : '#6a4a2e', { seg: 10, radial: 6, ink }); }
    const cl = []; for (let i = 0; i < 24; i++) { const a = r() * 6.283, d = Math.sqrt(r()) * h * 0.3, y = h * (0.55 + r() * 0.34) - d * 0.35, rad = h * (0.075 + r() * 0.085), top = clamp((y - h * 0.5) / (h * 0.45)); cl.push({ x: Math.cos(a) * d, y, z: Math.sin(a) * d, rad }); mesh(new THREE.IcosahedronGeometry(rad, 1), toon(mixHex(mixHex(cs[i % 3], '#000000', 0.04), '#c8f08a', 0.05 + top * 0.22)), g, [Math.cos(a) * d, y, Math.sin(a) * d], { scale: [1, 0.82, 1], ink: ink && rad > h * 0.1 }); }
    g.userData.clusters = cl;
  }
  return g;
}
export function scatterTrees(parent, { count = 200, rMin = 40, rMax = 400, seed = 1, kinds = ['round', 'pine', 'round', 'birch', 'pine'], avoid = [], clump = false } = {}) {
  const r = rng(seed * 97 + 5), B = new Batch(), ico = new THREE.IcosahedronGeometry(1, 1), trunk = new THREE.CylinderGeometry(0.15, 0.25, 1, 6), co = new THREE.ConeGeometry(1, 1, 8);
  for (let i = 0, tries = 0; i < count && tries < count * 8; tries++) {
    const a = r() * Math.PI * 2, rad = lerp(rMin, rMax, Math.sqrt(r())), x = Math.cos(a) * rad, z = Math.sin(a) * rad;
    if (clump && fbm(x * 0.012, z * 0.012, 30) < 0.5 && r() < 0.8) continue;
    if (avoid.some((q) => Math.hypot(x - q.x, z - q.z) < q.r)) continue;
    const y = terrainH(x, z) - 0.05, h = 5 + r() * 8, kind = kinds[Math.floor(r() * kinds.length)], cs = CROWN[kind] || CROWN.round, cc = cs[Math.floor(r() * 3)];
    if (y > 24) continue;
    B.add(trunk, '#6b4a2e', x, y + h * 0.2, z, h * 0.5, h * 0.4, h * 0.5);
    if (kind === 'pine') { for (let q = 0; q < 3; q++) B.add(co, cc, x, y + h * (0.35 + q * 0.22), z, h * (0.34 - q * 0.07), h * 0.36, h * (0.34 - q * 0.07)); }
    else { B.add(ico, cc, x, y + h * 0.62, z, h * 0.3, h * 0.28, h * 0.3); B.add(ico, cs[(Math.floor(r() * 3) + 1) % 3], x + h * 0.12, y + h * 0.5, z + h * 0.06, h * 0.2, h * 0.2, h * 0.2); }
    i++;
  }
  return B.build(parent, { cast: false });
}
export function makeBush(parent, pos, { s = 1, color = '#4c9a3a', seed = 1, flowers = null } = {}) {
  const g = group(parent, pos), r = rng(seed);
  for (let i = 0; i < 4; i++) ball(g, (0.32 + r() * 0.2) * s, mixHex(color, '#7dbb4a', r() * 0.4), [(r() - 0.5) * 0.7 * s, 0.3 * s, (r() - 0.5) * 0.7 * s], { seg: 10 });
  if (flowers) for (let i = 0; i < 9; i++) ball(g, 0.05 * s, flowers, [(r() - 0.5) * 0.9 * s, (0.2 + r() * 0.35) * s, (r() - 0.5) * 0.9 * s], { seg: 6, ink: false });
  return g;
}
export function makeFlowerPatch(parent, cx, cz, rad, { count = 120, colors = ['#ffd24d', '#ff7aa8', '#ffffff', '#b78cff', '#ff8c42'], seed = 2 } = {}) {
  const r = rng(seed), B = new Batch(), stem = new THREE.CylinderGeometry(0.01, 0.01, 0.3, 4), head = new THREE.SphereGeometry(0.06, 6, 5);
  for (let i = 0; i < count; i++) { const a = r() * 6.283, d = Math.sqrt(r()) * rad, x = cx + Math.cos(a) * d, z = cz + Math.sin(a) * d, hh = 0.2 + r() * 0.25; B.add(stem, '#4f8a3a', x, hh / 2, z, 1, hh / 0.3, 1); B.add(head, colors[Math.floor(r() * colors.length)], x, hh, z, 1, 0.8, 1); }
  return B.build(parent);
}
export function makeGrassTufts(parent, { count = 900, rMax = 30, avoid = [], seed = 3, color = '#5aa13b' } = {}) {
  const r = rng(seed), B = new Batch(), bl = new THREE.ConeGeometry(0.035, 0.32, 3);
  for (let i = 0, tr = 0; i < count && tr < count * 4; tr++) { const a = r() * 6.283, d = Math.sqrt(r()) * rMax, x = Math.cos(a) * d, z = Math.sin(a) * d; if (avoid.some((q) => Math.hypot(x - q.x, z - q.z) < q.r)) continue; for (let j = 0; j < 4; j++) B.add(bl, mixHex(color, '#8fc455', r() * 0.6), x + (r() - 0.5) * 0.12, 0.15, z + (r() - 0.5) * 0.12, 1, 0.6 + r() * 0.9, 1, r() * 6.28); i++; }
  return B.build(parent, { double: true });
}

// ───────────────────────── maison, cabane, éléments de jardin ─────────────────────────
export function makeHouse(parent, { w = 8, d = 6, h = 3, pitch = 33, wall = '#efe4cf', roof = '#b5523a', trim = '#ffffff', door = '#3f6f8f', windows = null, chimney = true, gutter = true, pos = [0, 0, 0], rotY = 0, wood = false } = {}) {
  const g = group(parent, pos, rotY), A = {}, ov = 0.4, pr = pitch * Math.PI / 180, rise = (d / 2) * Math.tan(pr);
  const wallTex = wood
    ? canvasTex(256, 256, (c, W, H) => { c.fillStyle = wall; c.fillRect(0, 0, W, H); for (let y = 0; y < H; y += 32) { c.fillStyle = 'rgba(0,0,0,0.18)'; c.fillRect(0, y, W, 3); } const r = rng(4); for (let i = 0; i < 220; i++) { c.fillStyle = `rgba(60,35,15,${0.05 + r() * 0.08})`; c.fillRect(r() * W, r() * H, 1 + r() * 30, 1); } }, [Math.max(1, Math.round(w / 3)), Math.max(1, Math.round(h / 2))])
    : canvasTex(256, 256, (c, W, H) => { c.fillStyle = wall; c.fillRect(0, 0, W, H); const r = rng(5); for (let i = 0; i < 700; i++) { c.fillStyle = `rgba(${r() < 0.5 ? '255,255,255' : '90,70,40'},${0.04 + r() * 0.07})`; c.fillRect(r() * W, r() * H, 1 + r() * 4, 1 + r() * 4); } }, [Math.max(1, Math.round(w / 3)), 1]);
  const wm = toon('#ffffff', { map: wallTex }); wm.color.set('#ffffff');
  box(g, w, h, d, wall, [0, h / 2, 0], { mat: wm, b: 0.04 });
  box(g, w + 0.16, 0.35, d + 0.16, '#a39a8a', [0, 0.17, 0], { b: 0.03 });                       // soubassement
  // pignons (triangles pleins) et toit à tuiles
  const gs = new THREE.Shape(); gs.moveTo(-d / 2, 0); gs.lineTo(d / 2, 0); gs.lineTo(0, rise); gs.closePath();
  for (const sx of [-1, 1]) { const gg = new THREE.ExtrudeGeometry(gs, { depth: 0.12, bevelEnabled: false }); mesh(gg, wm, g, [sx * (w / 2 - 0.06), h, 0], { rot: [0, Math.PI / 2, 0], ink: false }); }
  const slope = (d / 2 + ov) / Math.cos(pr), tileTex = canvasTex(256, 256, (c, W, H) => { c.fillStyle = roof; c.fillRect(0, 0, W, H); for (let y = 0; y < H; y += 32) { c.fillStyle = 'rgba(0,0,0,0.25)'; c.fillRect(0, y, W, 3); for (let x = (y / 32 % 2) * 16; x < W; x += 32) { c.fillStyle = 'rgba(0,0,0,0.16)'; c.fillRect(x, y, 2, 32); } } }, [Math.max(2, Math.round(w / 1.2)), Math.max(2, Math.round(slope / 1.2))]);
  const rm = toon('#ffffff', { map: tileTex });
  for (const s of [-1, 1]) {
    const xm = d / 4 + ov / 2, sl = box(g, w + ov * 2, 0.14, slope, roof, [0, h + rise - xm * Math.tan(pr) + 0.07 / Math.cos(pr), s * xm], { mat: rm, b: 0.04 });
    sl.rotation.x = s * pr;
  }
  box(g, w + ov * 2, 0.16, 0.34, '#8c4030', [0, h + rise + 0.03, 0], { b: 0.05 });               // faîtage
  if (chimney) { const cx = w * 0.25, cy = h + rise * 0.55; box(g, 0.7, rise * 1.3 + 0.5, 0.7, '#b9a79a', [cx, cy + 0.45, -d * 0.2], { b: 0.04 }); box(g, 0.85, 0.12, 0.85, '#6b625a', [cx, cy + 0.45 + (rise * 1.3 + 0.5) / 2, -d * 0.2], { b: 0.03 }); A.chimneyTop = [cx, cy + 0.45 + (rise * 1.3 + 0.5) / 2 + 0.1, -d * 0.2]; }
  // porte (face avant, +z) et fenêtres
  const dw = 1.0, dh = 2.1, dx = windows ? windows.doorX ?? 0 : 0;
  box(g, dw + 0.2, dh + 0.12, 0.1, trim, [dx, dh / 2 + 0.2, d / 2 + 0.03], { b: 0.02 }); box(g, dw, dh, 0.08, door, [dx, dh / 2 + 0.2, d / 2 + 0.07], { b: 0.02 });
  ball(g, 0.05, '#d8b04a', [dx + dw * 0.35, 1.2, d / 2 + 0.14], { seg: 8 }); box(g, 1.6, 0.14, 0.7, '#a39a8a', [dx, 0.1, d / 2 + 0.45], { b: 0.03 });  // poignée, marche
  const win = (x, y, wwid, hh, wallSide) => {
    const gw = group(g); const front = wallSide === 'front', back = wallSide === 'back', side = wallSide === 'left' || wallSide === 'right';
    const z = front ? d / 2 : back ? -d / 2 : 0, xx = side ? (wallSide === 'right' ? w / 2 : -w / 2) : x, zz = side ? x : z; gw.position.set(xx, y, zz); gw.rotation.y = front ? 0 : back ? Math.PI : wallSide === 'right' ? Math.PI / 2 : -Math.PI / 2;
    box(gw, wwid + 0.2, hh + 0.2, 0.1, trim, [0, 0, 0.03], { b: 0.02 }); box(gw, wwid, hh, 0.05, '#9fd0ee', [0, 0, 0.09], { b: 0.01, mat: toon('#9fd0ee', { emissive: '#3b6a8a', emissiveIntensity: 0.25 }) });
    box(gw, 0.05, hh, 0.07, trim, [0, 0, 0.12], { b: 0.01 }); box(gw, wwid, 0.05, 0.07, trim, [0, 0, 0.12], { b: 0.01 }); box(gw, wwid + 0.35, 0.09, 0.3, trim, [0, -hh / 2 - 0.14, 0.18], { b: 0.02 });
    for (const s of [-1, 1]) box(gw, wwid * 0.45, hh + 0.2, 0.05, '#5a7d6a', [s * (wwid / 2 + wwid * 0.3), 0, 0.07], { b: 0.01 });
  };
  const wl = windows?.list || [['front', -w * 0.3, 1.6, 1.2, 1.2], ['front', w * 0.3, 1.6, 1.2, 1.2], ['left', 0, 1.6, 1.3, 1.2], ['right', 0, 1.6, 1.3, 1.2], ['back', -w * 0.25, 1.6, 1.2, 1.2], ['back', w * 0.25, 1.6, 1.2, 1.2]];
  for (const [sd, x, y, ww, hh] of wl) win(x, y, ww, hh, sd);
  if (gutter) {                                                                                   // gouttière avant + descente d'eau pluviale
    const ez = d / 2 + ov + 0.05, ey = h - ov * Math.tan(pr) - 0.02; cyl(g, 0.07, 0.07, w + ov * 2, '#8d939c', [0, ey, ez], { seg: 10, rot: [0, 0, Math.PI / 2] });
    const dx2 = w / 2 + ov - 0.15; cyl(g, 0.055, 0.055, ey - 0.05, '#8d939c', [dx2, (ey - 0.05) / 2 + 0.05, ez], { seg: 10 }); box(g, 0.14, 0.3, 0.14, '#7d838c', [dx2, 0.2, ez], { b: 0.02 });
    A.gutterEnd = [dx2, 0.02, ez]; A.gutterTop = [dx2, ey, ez];
  }
  A.door = [dx, 0, d / 2 + 0.6]; A.roofTop = [0, h + rise, 0]; A.eaveFront = [0, h, d / 2 + ov]; A.size = { w, d, h, rise };
  return { g, anchors: A };
}
export function makeFence(parent, pts, { h = 1.1, color = '#c9a982', post = '#a8865f', seed = 1 } = {}) {
  const g = group(parent);
  for (let i = 0; i < pts.length - 1; i++) {
    const [x0, z0] = pts[i], [x1, z1] = pts[i + 1], L = Math.hypot(x1 - x0, z1 - z0), a = Math.atan2(x1 - x0, z1 - z0), n = Math.max(1, Math.round(L / 2.2)), seg = group(g, [x0, 0, z0], a);
    for (let j = 0; j <= n; j++) box(seg, 0.14, h + 0.15, 0.14, post, [0, (h + 0.15) / 2, (j / n) * L], { b: 0.02 });
    for (const yy of [h * 0.3, h * 0.75]) box(seg, 0.06, 0.12, L, color, [0, yy, L / 2], { b: 0.01 });
    for (let j = 0; j < Math.floor(L / 0.28); j++) box(seg, 0.05, h * 0.95, 0.16, color, [0.07, h * 0.47, 0.14 + j * 0.28], { b: 0.01, ink: false });
  }
  return g;
}
export function makePath(parent, pts, { width = 1.4, color = '#cbbfa8' } = {}) {
  const tex = canvasTex(256, 256, (c, W, H) => { c.fillStyle = color; c.fillRect(0, 0, W, H); const r = rng(8); for (let i = 0; i < 900; i++) { c.fillStyle = `hsla(${30 + r() * 20},${10 + r() * 15}%,${50 + r() * 35}%,0.55)`; c.beginPath(); c.arc(r() * W, r() * H, 1 + r() * 4, 0, 6.28); c.fill(); } }, [1, Math.max(2, pts.length * 4)]);
  const curve = new THREE.CatmullRomCurve3(pts.map(([x, z]) => V(x, 0.03, z))), N = pts.length * 20, pos = [], uv = [], idx = [];
  for (let i = 0; i <= N; i++) { const p = curve.getPointAt(i / N), tg = curve.getTangentAt(i / N), nx = -tg.z, nz = tg.x; pos.push(p.x + nx * width / 2, p.y, p.z + nz * width / 2, p.x - nx * width / 2, p.y, p.z - nz * width / 2); uv.push(0, i / N * pts.length * 4, 1, i / N * pts.length * 4); if (i < N) { const q = i * 2; idx.push(q, q + 2, q + 1, q + 1, q + 2, q + 3); } }
  const gg = new THREE.BufferGeometry(); gg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); gg.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); gg.setIndex(idx); gg.computeVertexNormals();
  const m = new THREE.Mesh(gg, new THREE.MeshToonMaterial({ map: tex, gradientMap: gradTex })); m.receiveShadow = true; m.renderOrder = 2; parent.add(m); return m;
}
export function makeVegBed(parent, pos, { w = 3, d = 1.2, rows = 3, rotY = 0 } = {}) {
  const g = group(parent, pos, rotY), wood = '#a67b4f';
  box(g, w, 0.35, 0.08, wood, [0, 0.175, d / 2]); box(g, w, 0.35, 0.08, wood, [0, 0.175, -d / 2]); box(g, 0.08, 0.35, d, wood, [w / 2, 0.175, 0]); box(g, 0.08, 0.35, d, wood, [-w / 2, 0.175, 0]);
  box(g, w - 0.05, 0.3, d - 0.05, '#5b3c26', [0, 0.16, 0], { ink: false });
  const r = rng(6), cols = ['#4f9a3c', '#6fb04a', '#8bb84a'];
  for (let i = 0; i < rows; i++) for (let j = 0; j < Math.floor(w / 0.32); j++) ball(g, 0.1 + r() * 0.05, cols[(i + j) % 3], [-w / 2 + 0.2 + j * 0.32, 0.4, -d / 2 + 0.25 + i * ((d - 0.5) / Math.max(1, rows - 1))], { seg: 8, ink: false });
  return g;
}
export function makeWateringCan(parent, pos, color = '#3f8f6f', rotY = 0) {
  const g = group(parent, pos, rotY); cyl(g, 0.17, 0.2, 0.3, color, [0, 0.15, 0]); cyl(g, 0.03, 0.03, 0.4, color, [0.28, 0.32, 0], { rot: [0, 0, -0.9] }); cyl(g, 0.07, 0.07, 0.04, '#c9ced6', [0.45, 0.5, 0], { rot: [0, 0, -0.9] });
  tube(g, [[-0.12, 0.3, 0], [-0.1, 0.5, 0], [0.1, 0.52, 0], [0.14, 0.3, 0]], 0.02, color); return g;
}
export function makeWheelbarrow(parent, pos, rotY = 0) {
  const g = group(parent, pos, rotY); box(g, 0.9, 0.3, 0.6, '#d44a3a', [0, 0.45, 0], { b: 0.05 }); cyl(g, 0.2, 0.2, 0.08, '#2b2f36', [0.55, 0.2, 0], { rot: [Math.PI / 2, 0, 0], seg: 16 });
  box(g, 0.7, 0.04, 0.05, '#a67b4f', [-0.55, 0.38, 0.22], { b: 0.01 }); box(g, 0.7, 0.04, 0.05, '#a67b4f', [-0.55, 0.38, -0.22], { b: 0.01 }); return g;
}
export function makeWoodPile(parent, pos, rotY = 0) {
  const g = group(parent, pos, rotY), r = rng(9);
  for (let i = 0; i < 4; i++) for (let j = 0; j < 6 - i; j++) cyl(g, 0.11, 0.11, 1.0, mixHex('#a87b4a', '#8a5f38', r()), [(j - (5 - i) / 2) * 0.22, 0.12 + i * 0.2, 0], { seg: 10, rot: [Math.PI / 2, 0, 0] });
  return g;
}
export function makeBench(parent, pos, rotY = 0) { const g = group(parent, pos, rotY); box(g, 1.5, 0.08, 0.45, '#b98a5a', [0, 0.45, 0]); box(g, 1.5, 0.4, 0.06, '#b98a5a', [0, 0.75, -0.2]); for (const x of [-0.65, 0.65]) box(g, 0.08, 0.45, 0.45, '#6b4a2e', [x, 0.22, 0]); return g; }
export function makeRock(parent, pos, s = 1, seed = 1) { const r = rng(seed), g = new THREE.IcosahedronGeometry(0.5 * s, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setXYZ(i, p.getX(i) * (0.8 + r() * 0.4), p.getY(i) * (0.6 + r() * 0.3), p.getZ(i) * (0.8 + r() * 0.4)); g.computeVertexNormals(); return mesh(g, toon(mixHex('#8d8f86', '#a8a79b', r())), parent, pos); }
export function makeBirds(world, { n = 4, seed = 2, h = 40 } = {}) {
  const r = rng(seed), birds = Array.from({ length: n }, (_, i) => { const g = group(world.group); const wl = box(g, 0.6, 0.02, 0.2, '#2b2f36', [-0.3, 0, 0], { ink: false, cast: false }), wr = box(g, 0.6, 0.02, 0.2, '#2b2f36', [0.3, 0, 0], { ink: false, cast: false }); return { g, wl, wr, ph: r() * 6.28, R: 30 + r() * 30, sp: 0.15 + r() * 0.1, y: h * (0.6 + r() * 0.5) }; });
  world.updaters.push((t) => { for (const b of birds) { const a = t * b.sp + b.ph; b.g.position.set(Math.cos(a) * b.R, b.y + Math.sin(t * 0.6 + b.ph) * 2, Math.sin(a) * b.R); b.g.rotation.y = -a; const f = Math.sin(t * 9 + b.ph) * 0.5; b.wl.rotation.z = f; b.wr.rotation.z = -f; b.wl.position.y = Math.sin(f) * 0.3; b.wr.position.y = Math.sin(f) * 0.3; } });
  return birds;
}
export function sway(world, objs, amp = 0.012) { objs = [].concat(objs); world.updaters.push((t) => { objs.forEach((o, i) => { o.rotation.z = Math.sin(t * 0.9 + i * 1.7) * amp; o.rotation.x = Math.cos(t * 0.7 + i) * amp * 0.7; }); }); }

// ───────────────────────── pièces techniques réutilisables (adaptables : tailles, couleurs, étiquettes) ─────────────────────────
export function makePipe(parent, pts, { r = 0.04, color = '#5a6a7a', joints = true, seg = 60, collars = true, clamps = false } = {}) {
  const P = pts.map((a) => (Array.isArray(a) ? V(...a) : a.clone())), g = group(parent), up = V(0, 1, 0), light = mixHex(color, '#ffffff', 0.18);
  tube(g, P, r, color, { seg, radial: 12, tension: 0.05 });
  const aim = (m, d) => { m.quaternion.setFromUnitVectors(up, d.clone().normalize()); return m; };
  P.forEach((q, i) => {
    const d = P[Math.min(i + 1, P.length - 1)].clone().sub(P[Math.max(i - 1, 0)]); if (d.lengthSq() < 1e-6) return;
    if (joints && i > 0 && i < P.length - 1) ball(g, r * 1.28, color, q.toArray(), { seg: 14 });
    if (collars) { aim(cyl(g, r * 1.32, r * 1.32, r * 2.2, light, q.toArray(), { seg: 16 }), d); aim(cyl(g, r * 1.42, r * 1.42, r * 0.35, light, q.toArray(), { seg: 16 }), d); }
  });
  if (clamps) for (let i = 0; i < P.length - 1; i++) { const d = P[i + 1].clone().sub(P[i]), len = d.length(), n = Math.floor(len / 0.7); for (let j = 1; j <= n; j++) { const q = P[i].clone().lerp(P[i + 1], j / (n + 1)); aim(cyl(g, r * 1.5, r * 1.5, r * 0.7, '#8d939c', q.toArray(), { seg: 14 }), d); const bx = box(g, r * 0.5, r * 0.5, r * 0.5, '#6b7078', [q.x, q.y, q.z + r * 1.55], { b: 0.004 }); } }
  return g;
}
export function makeTank(parent, pos, { kind = 'cuve', r = 0.6, h = 1.6, color = '#3f7fc4', cap = '#2b2f36', label: lb = null, rotY = 0 } = {}) {
  const g = group(parent, pos, rotY), A = {};
  if (kind === 'ibc') {                                                   // cuve 1000 L : cage métallique autour d'une cuve blanche
    const w = r * 2, d = r * 1.8; box(g, w - 0.05, h - 0.2, d - 0.05, '#e8ecef', [0, h / 2 + 0.05, 0], { b: 0.08, mat: toon('#e8ecef', { transparent: true, opacity: 0.92 }) });
    for (const x of [-1, 1]) for (const z of [-1, 1]) box(g, 0.05, h, 0.05, '#9aa2ab', [x * w / 2, h / 2, z * d / 2], { b: 0.01 });
    for (let i = 0; i <= 5; i++) { box(g, w, 0.04, 0.04, '#9aa2ab', [0, 0.1 + i * (h - 0.2) / 5, d / 2], { b: 0.01 }); box(g, w, 0.04, 0.04, '#9aa2ab', [0, 0.1 + i * (h - 0.2) / 5, -d / 2], { b: 0.01 }); }
    box(g, w + 0.1, 0.12, d + 0.1, '#7b6a55', [0, 0.06, 0], { b: 0.02 }); cyl(g, 0.16, 0.16, 0.06, cap, [0.2, h + 0.04, 0.1], { seg: 14 }); cyl(g, 0.06, 0.06, 0.12, '#c9ced6', [0, 0.28, d / 2 + 0.08], { rot: [Math.PI / 2, 0, 0], seg: 10 }); A.outlet = [0, 0.28, d / 2 + 0.16]; A.inlet = [0.2, h + 0.1, 0.1];
  } else if (kind === 'barrel') {
    cyl(g, r, r, h, color, [0, h / 2, 0], { seg: 28 }); for (const y of [0.15, h - 0.15]) cyl(g, r + 0.02, r + 0.02, 0.06, '#2f4a6a', [0, y, 0], { seg: 28 }); cyl(g, r * 0.8, r * 0.8, 0.06, cap, [0, h + 0.03, 0], { seg: 24 }); cyl(g, 0.05, 0.05, 0.12, '#c9ced6', [r + 0.05, 0.25, 0], { rot: [0, 0, Math.PI / 2], seg: 10 }); A.outlet = [r + 0.12, 0.25, 0]; A.inlet = [0, h + 0.1, 0];
  } else if (kind === 'buried') {                                          // cuve enterrée : dôme + regard visibles
    cyl(g, r * 0.5, r * 0.5, 0.45, '#8d939c', [0, 0.22, 0], { seg: 20 }); cyl(g, r * 0.55, r * 0.55, 0.06, cap, [0, 0.47, 0], { seg: 20 }); A.outlet = [r * 0.5 + 0.05, 0.2, 0]; A.inlet = [0, 0.5, 0];
  } else {                                                                 // cuve verticale
    cyl(g, r, r, h, color, [0, h / 2, 0], { seg: 28 }); ball(g, r, color, [0, h, 0], { scale: [1, 0.35, 1], seg: 24 }); cyl(g, r * 0.3, r * 0.3, 0.12, cap, [0, h + r * 0.33, 0], { seg: 14 });
    for (let i = 0; i < 4; i++) cyl(g, r + 0.015, r + 0.015, 0.05, '#2f5f98', [0, 0.25 + i * (h - 0.4) / 3, 0], { seg: 28 }); box(g, 0.1, h * 0.8, 0.02, '#e8ecef', [r * 0.98, h * 0.5, 0], { b: 0.005 }); cyl(g, 0.05, 0.05, 0.12, '#c9ced6', [r + 0.05, 0.22, 0], { rot: [0, 0, Math.PI / 2], seg: 10 }); A.outlet = [r + 0.12, 0.22, 0]; A.inlet = [0, h + r * 0.4, 0];
  }
  if (lb) label(g, lb, 0.5, 0.2, [0, h * 0.55, r + 0.01]); return { g, anchors: A };
}
export function makePump(parent, pos, { color = '#d44a3a', rotY = 0 } = {}) {
  const g = group(parent, pos, rotY); box(g, 0.7, 0.06, 0.4, '#4a5260', [0, 0.03, 0], { b: 0.02 });
  cyl(g, 0.17, 0.17, 0.4, color, [-0.12, 0.28, 0], { seg: 22, rot: [0, 0, Math.PI / 2] }); cyl(g, 0.2, 0.2, 0.12, '#8d939c', [0.15, 0.28, 0], { seg: 22, rot: [0, 0, Math.PI / 2] });
  box(g, 0.14, 0.12, 0.14, '#2b2f36', [-0.12, 0.5, 0], { b: 0.02 }); for (let i = 0; i < 5; i++) box(g, 0.02, 0.28, 0.34, '#b53a2c', [-0.28 + i * 0.07, 0.28, 0], { ink: false }); cyl(g, 0.045, 0.045, 0.12, '#c9ced6', [0.26, 0.28, 0], { seg: 10, rot: [0, 0, Math.PI / 2] }); cyl(g, 0.045, 0.045, 0.2, '#c9ced6', [0.1, 0.42, 0.18], { seg: 10 });
  return { g, anchors: { inlet: [0.26, 0.28, 0], outlet: [0.1, 0.55, 0.18] } };
}
export function makeFilter(parent, pos, { color = '#4aa3d4', rotY = 0 } = {}) {
  const g = group(parent, pos, rotY); cyl(g, 0.11, 0.11, 0.3, '#e8f4fb', [0, 0.25, 0], { seg: 20, mat: toon('#e8f4fb', { transparent: true, opacity: 0.85 }) }); cyl(g, 0.1, 0.1, 0.26, color, [0, 0.25, 0], { seg: 16 });
  cyl(g, 0.13, 0.13, 0.08, '#2b2f36', [0, 0.43, 0], { seg: 20 }); cyl(g, 0.13, 0.13, 0.08, '#2b2f36', [0, 0.07, 0], { seg: 20 }); box(g, 0.06, 0.1, 0.06, '#c9ced6', [0.15, 0.4, 0]); return { g, anchors: { top: [0, 0.5, 0], bottom: [0, 0.0, 0] } };
}
export function makeValve(parent, pos, { color = '#d44a3a', rotY = 0 } = {}) { const g = group(parent, pos, rotY); cyl(g, 0.05, 0.05, 0.18, '#b8860b', [0, 0, 0], { seg: 12, rot: [0, 0, Math.PI / 2] }); ball(g, 0.07, '#b8860b', [0, 0, 0]); cyl(g, 0.015, 0.015, 0.12, '#8d939c', [0, 0.1, 0]); box(g, 0.14, 0.03, 0.04, color, [0, 0.17, 0]); return g; }
export function makeSolarPanel(parent, pos, { w = 1.72, h = 1.13, cols = 6, rows = 10, rotX = -0.5, rotY = 0, frame = '#c9ced6' } = {}) {
  const g = group(parent, pos, rotY), tilt = group(g); tilt.rotation.x = rotX;
  box(tilt, w, 0.04, h, frame, [0, 0, 0], { b: 0.01 });
  const tex = canvasTex(256, 384, (c, W, H) => { c.fillStyle = '#12285a'; c.fillRect(0, 0, W, H); c.strokeStyle = '#6f8fc9'; c.lineWidth = 1.5; const cw = W / cols, ch = H / rows; for (let i = 0; i <= cols; i++) { c.beginPath(); c.moveTo(i * cw, 0); c.lineTo(i * cw, H); c.stroke(); } for (let j = 0; j <= rows; j++) { c.beginPath(); c.moveTo(0, j * ch); c.lineTo(W, j * ch); c.stroke(); } c.strokeStyle = '#c9d6ee'; c.lineWidth = 1; for (let i = 0; i < cols; i++) { c.beginPath(); c.moveTo(i * cw + cw / 2, 0); c.lineTo(i * cw + cw / 2, H); c.stroke(); } });
  const f = new THREE.Mesh(new THREE.PlaneGeometry(w - 0.08, h - 0.08).rotateX(-Math.PI / 2), new THREE.MeshToonMaterial({ map: tex, gradientMap: gradTex })); f.position.y = 0.026; f.receiveShadow = true; tilt.add(f);
  glint(tilt, [0.2, 0.03, 0.1], 0.08, 0.5, 0.4).rotation.x = -Math.PI / 2;
  const y0 = pos[1]; if (y0 > 0.05) { g.position.y = y0; for (const x of [-w * 0.35, w * 0.35]) { box(g, 0.06, y0 + h * 0.5 * Math.sin(-rotX), 0.06, '#8d939c', [x, -(y0 + h * 0.5 * Math.sin(-rotX)) / 2 + h * 0.5 * Math.sin(-rotX) * 0.5, -h * 0.2], { b: 0.01 }); box(g, 0.06, y0 + 0.2, 0.06, '#8d939c', [x, -(y0) / 2 + 0.1, h * 0.3], { b: 0.01 }); } }
  return { g, tilt };
}
export function makeBattery(parent, pos, { w = 0.32, h = 0.4, d = 0.2, color = '#2d6a4f', text = '12 V', rotY = 0 } = {}) {
  const g = group(parent, pos, rotY); box(g, w, h, d, color, [0, h / 2, 0], { b: 0.02 }); box(g, w * 0.9, 0.04, d * 0.9, '#1f2a30', [0, h + 0.02, 0], { b: 0.01 });
  cyl(g, 0.025, 0.025, 0.04, '#d33', [-w * 0.3, h + 0.06, 0], { seg: 8 }); cyl(g, 0.025, 0.025, 0.04, '#222', [w * 0.3, h + 0.06, 0], { seg: 8 }); label(g, text, w * 0.6, h * 0.3, [0, h * 0.6, d / 2 + 0.005]); return g;
}
export function makeEnclosure(parent, pos, { w = 0.5, h = 0.6, d = 0.2, color = '#d8dde3', text = '', rotY = 0 } = {}) { const g = group(parent, pos, rotY); box(g, w, h, d, color, [0, h / 2, 0], { b: 0.02 }); box(g, w * 0.9, h * 0.9, 0.02, '#c3c9d1', [0, h / 2, d / 2 + 0.005], { b: 0.005 }); screwRow(g, [-w * 0.43, h * 0.93, d / 2 + 0.02], [w * 0.43, h * 0.93, d / 2 + 0.02], 4, [Math.PI / 2, 0, 0]); if (text) label(g, text, w * 0.7, 0.12, [0, h * 0.72, d / 2 + 0.03]); return g; }
export function makeCable(parent, pts, { r = 0.015, color = '#222' } = {}) { return tube(parent, pts, r, color, { seg: 40, radial: 6 }); }

// ───────────────────────── effets animés (fonctions du temps) ─────────────────────────
// Points qui circulent le long d'une courbe (eau, courant, flux). t en secondes ; vitesse en tours/seconde.
export function makeFlow(parent, pts, { n = 18, r = 0.035, color = '#4ab8ff', glow = true } = {}) {
  const curve = new THREE.CatmullRomCurve3(pts.map((a) => (Array.isArray(a) ? V(...a) : a)), false, 'catmullrom', 0.05), dots = Array.from({ length: n }, () => ball(parent, r, color, [0, 0, 0], { ink: false, cast: false, seg: 8, mat: flat(color, { transparent: true }) }));
  return { curve, dots, update(t, { speed = 0.25, on = 1 } = {}) { dots.forEach((d, i) => { const u = (((i / n) + t * speed) % 1 + 1) % 1; d.position.copy(curve.getPointAt(u)); d.visible = on > 0.01; d.material.opacity = on * Math.min(1, u * 8, (1 - u) * 8); d.scale.setScalar(on); }); } };
}
export function makeRain(parent, { n = 400, area = 14, h = 14, seed = 5 } = {}) {
  const r = rng(seed), B = new THREE.BufferGeometry(), base = [], pos = new Float32Array(n * 6);
  for (let i = 0; i < n; i++) base.push([(r() - 0.5) * area, r() * h, (r() - 0.5) * area, 0.6 + r() * 0.5]);
  B.setAttribute('position', new THREE.BufferAttribute(pos, 3)); const m = new THREE.LineSegments(B, new THREE.LineBasicMaterial({ color: '#bcd8f0', transparent: true, opacity: 0.7 })); m.frustumCulled = false; parent.add(m);
  return { mesh: m, update(t, on = 1) { m.visible = on > 0.01; m.material.opacity = 0.7 * on; for (let i = 0; i < n; i++) { const [x, y0, z, sp] = base[i], y = ((y0 - t * 14 * sp) % h + h) % h; pos.set([x, y, z, x - 0.04, y + 0.45, z], i * 6); } B.attributes.position.needsUpdate = true; } };
}
