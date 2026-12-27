// parts.js : catalogue de pièces de base réglables (taille, couleur, matière), à assembler pour construire n'importe quoi.
// Toutes les fonctions : fn(parent, pos, options) → groupe Three.js (g.userData.anchors = points utiles). Unités : mètres.
// L'origine d'une pièce est le centre de sa base (au sol) sauf indication contraire. rotY = rotation autour de la verticale.
// Voir kitlib.md (section « Catalogue de pièces »).
import * as L from './kitlib.js';
const { THREE, V, group, box, cyl, ball, cone, tube, mesh, toon, label, canvasTex, rng, mixHex, lerp, screwRow, glint } = L;

// ───────────────────────── matières procédurales (1 carreau de texture = `tile` mètres) ─────────────────────────
const TEX = new Map();
const MAT = {
  wood: { tile: 0.8, draw: (c, W, H, col, r) => { c.fillStyle = col; c.fillRect(0, 0, W, H); for (let k = 0; k < 3; k++) { const kx = r() * W, ky = r() * H; for (let q = 5; q > 0; q--) { c.strokeStyle = `rgba(45,24,8,${0.18 + (5 - q) * 0.08})`; c.lineWidth = 2; c.beginPath(); c.ellipse(kx, ky, q * 5, q * 2.6, 0, 0, 6.28); c.stroke(); } } for (let i = 0; i < 70; i++) { c.strokeStyle = `rgba(50,28,10,${0.06 + r() * 0.12})`; c.lineWidth = 1 + r() * 2; const y = r() * H; c.beginPath(); c.moveTo(0, y); c.bezierCurveTo(W * 0.3, y + (r() - 0.5) * 8, W * 0.7, y + (r() - 0.5) * 8, W, y + (r() - 0.5) * 6); c.stroke(); } } },
  planks: { tile: 0.5, draw: (c, W, H, col, r) => { for (let i = 0; i < 4; i++) { c.fillStyle = mixHex(col, r() < 0.5 ? '#000000' : '#ffffff', 0.06 * r()); c.fillRect(0, i * H / 4, W, H / 4); for (let j = 0; j < 14; j++) { c.strokeStyle = `rgba(50,28,10,${0.07 + r() * 0.1})`; c.lineWidth = 1; const y = i * H / 4 + r() * H / 4; c.beginPath(); c.moveTo(0, y); c.lineTo(W, y + (r() - 0.5) * 4); c.stroke(); } c.fillStyle = 'rgba(30,15,5,0.55)'; c.fillRect(0, i * H / 4, W, 3); } } },
  metal: { tile: 0.6, draw: (c, W, H, col, r) => { const g = c.createLinearGradient(0, 0, W, 0); g.addColorStop(0, mixHex(col, '#ffffff', 0.25)); g.addColorStop(0.5, col); g.addColorStop(1, mixHex(col, '#000000', 0.2)); c.fillStyle = g; c.fillRect(0, 0, W, H); for (let i = 0; i < 160; i++) { c.fillStyle = `rgba(255,255,255,${r() * 0.12})`; c.fillRect(0, r() * H, W, 1); } } },
  brick: { tile: 1.0, draw: (c, W, H, col, r) => { c.fillStyle = '#cfc6b8'; c.fillRect(0, 0, W, H); const rows = 8, bw = W / 4; for (let j = 0; j < rows; j++) for (let i = -1; i < 5; i++) { c.fillStyle = mixHex(col, r() < 0.5 ? '#000000' : '#ffffff', 0.12 * r()); c.fillRect(i * bw + (j % 2) * bw / 2 + 3, j * H / rows + 3, bw - 6, H / rows - 6); } } },
  stone: { tile: 1.2, draw: (c, W, H, col, r) => { c.fillStyle = '#8f8a80'; c.fillRect(0, 0, W, H); for (let j = 0; j < 5; j++) { let x = 0; while (x < W) { const w = 50 + r() * 70; c.fillStyle = mixHex(col, r() < 0.5 ? '#000000' : '#ffffff', 0.18 * r()); c.beginPath(); c.roundRect(x + 3, j * H / 5 + 3, w - 6, H / 5 - 6, 10); c.fill(); x += w; } } } },
  concrete: { tile: 2.0, draw: (c, W, H, col, r) => { c.fillStyle = col; c.fillRect(0, 0, W, H); for (let i = 0; i < 1400; i++) { c.fillStyle = `rgba(${r() < 0.5 ? '255,255,255' : '0,0,0'},${r() * 0.07})`; c.fillRect(r() * W, r() * H, 1 + r() * 5, 1 + r() * 5); } } },
  plaster: { tile: 2.0, draw: (c, W, H, col, r) => { c.fillStyle = col; c.fillRect(0, 0, W, H); for (let i = 0; i < 900; i++) { c.fillStyle = `rgba(${r() < 0.5 ? '255,255,255' : '90,70,40'},${0.04 + r() * 0.07})`; c.fillRect(r() * W, r() * H, 1 + r() * 4, 1 + r() * 4); } } },
  tile: { tile: 0.4, draw: (c, W, H, col) => { c.fillStyle = col; c.fillRect(0, 0, W, H); c.strokeStyle = 'rgba(0,0,0,0.35)'; c.lineWidth = 4; c.strokeRect(0, 0, W, H); c.fillStyle = 'rgba(255,255,255,0.12)'; c.fillRect(6, 6, W * 0.5, 8); } },
  roofTile: { tile: 1.2, draw: (c, W, H, col) => { c.fillStyle = col; c.fillRect(0, 0, W, H); for (let y = 0; y < H; y += H / 8) { c.fillStyle = 'rgba(0,0,0,0.25)'; c.fillRect(0, y, W, 3); for (let x = ((y / (H / 8)) % 2) * W / 8; x < W; x += W / 4) { c.fillStyle = 'rgba(0,0,0,0.16)'; c.fillRect(x, y, 2, H / 8); } } } },
  soil: { tile: 2.0, draw: (c, W, H, col, r) => { c.fillStyle = col; c.fillRect(0, 0, W, H); for (let i = 0; i < 1500; i++) { c.fillStyle = `rgba(${r() < 0.5 ? '255,235,200' : '20,10,0'},${r() * 0.12})`; c.beginPath(); c.arc(r() * W, r() * H, 1 + r() * 4, 0, 6.28); c.fill(); } } },
  gravel: { tile: 1.5, draw: (c, W, H, col, r) => { c.fillStyle = col; c.fillRect(0, 0, W, H); for (let i = 0; i < 900; i++) { c.fillStyle = `hsla(${30 + r() * 20},${8 + r() * 12}%,${45 + r() * 40}%,0.7)`; c.beginPath(); c.arc(r() * W, r() * H, 1.5 + r() * 4, 0, 6.28); c.fill(); } } },
  fabric: { tile: 0.3, draw: (c, W, H, col) => { c.fillStyle = col; c.fillRect(0, 0, W, H); c.strokeStyle = 'rgba(0,0,0,0.12)'; c.lineWidth = 1; for (let i = 0; i < W; i += 6) { c.beginPath(); c.moveTo(i, 0); c.lineTo(i, H); c.stroke(); c.beginPath(); c.moveTo(0, i); c.lineTo(W, i); c.stroke(); } } },
};
// Matière : mat('wood', '#b98a5a') ; options {tile} pour changer l'échelle. Types : wood planks metal brick stone concrete plaster tile roofTile soil gravel fabric. Autre nom = toon uni.
export function mat(kind, color = '#b98a5a', { tile } = {}) {
  const def = MAT[kind]; if (!def) return toon(color);
  const tl = tile || def.tile, key = kind + color + tl; let tx = TEX.get(key);
  if (!tx) {
    tx = canvasTex(512, 512, (c, W, H) => def.draw(c, W, H, color, rng(13)), [1 / tl, 1 / tl]);
    const src = tx.image, bc = document.createElement('canvas'); bc.width = src.width; bc.height = src.height; const bx = bc.getContext('2d'), id = src.getContext('2d').getImageData(0, 0, src.width, src.height), d = id.data;
    for (let i = 0; i < d.length; i += 4) { const l = d[i] * 0.3 + d[i + 1] * 0.59 + d[i + 2] * 0.11; d[i] = d[i + 1] = d[i + 2] = Math.min(255, Math.max(0, (l - 128) * (def.contrast || 1.6) + 128)); d[i + 3] = 255; }
    bx.putImageData(id, 0, 0); const bt = new THREE.CanvasTexture(bc); bt.wrapS = bt.wrapT = THREE.RepeatWrapping; bt.repeat.set(1 / tl, 1 / tl); bt.anisotropy = 8; tx = { map: tx, bump: bt }; TEX.set(key, tx);
  }
  return toon('#ffffff', { map: tx.map, bumpMap: tx.bump, bumpScale: def.bumpScale ?? 2.2 });
}
const A = (g, a) => { g.userData.anchors = a; return g; };
const half = (x) => x / 2;

// ───────────────────────── structure : bois, murs, toits, sols, portes, fenêtres ─────────────────────────
// Planche (posée à plat par défaut : longueur l sur x, largeur w sur z, épaisseur t). stand:true la dresse (largeur verticale).
export function plank(p, pos, { l = 2, w = 0.2, t = 0.03, color = '#c9a070', kind = 'planks', stand = false, nails = true, rotY = 0 } = {}) {
  const g = group(p, pos, rotY), y0 = stand ? w / 2 : t / 2; box(g, l, stand ? w : t, stand ? t : w, color, [0, y0, 0], { mat: mat(kind, color), b: Math.min(0.008, t * 0.3) });
  if (nails && !stand) for (const sx of [-1, 1]) for (const sz of [-1, 1]) { const x = sx * (l / 2 - 0.04), z = sz * w * 0.28; cyl(g, 0.008, 0.008, 0.004, '#6b7078', [x, t + 0.001, z], { seg: 8, ink: false }); cyl(g, 0.0035, 0.0035, 0.005, '#3b3f46', [x, t + 0.003, z], { seg: 6, ink: false }); }
  return A(g, { end: [l / 2, 0, 0] });
}
// Poutre / chevron / poteau : section s×s (ou s×s2). axis 'x' (couchée), 'y' (debout), 'z'.
export function beam(p, pos, { l = 2, s = 0.1, s2 = null, color = '#a87b4f', axis = 'x', rotY = 0 } = {}) { const g = group(p, pos, rotY), h2 = s2 ?? s, b = box(g, axis === 'x' ? l : s, axis === 'y' ? l : h2, axis === 'z' ? l : s, color, [0, axis === 'y' ? l / 2 : h2 / 2, 0], { mat: mat('wood', color), b: 0.01 }); return A(g, { top: [0, l, 0] }); }
// Plancher / terrasse en lames : w×d, lames de largeur bw.
export function deck(p, pos, { w = 3, d = 2, bw = 0.14, t = 0.03, h = 0.3, color = '#b98a5a', rotY = 0 } = {}) { const g = group(p, pos, rotY), n = Math.floor(d / (bw + 0.01)); for (let i = 0; i < n; i++) box(g, w, t, bw, color, [0, h, -d / 2 + (i + 0.5) * (d / n)], { mat: mat('wood', color), b: 0.004 }); for (let x = -w / 2 + 0.2; x <= w / 2 - 0.15; x += Math.max(0.6, w / 4)) beam(g, [x, 0, 0], { l: d, s: 0.07, s2: h - t, axis: 'z', color: '#8a6a45' }).position.z = -d / 2; for (const sx of [-1, 1]) for (const sz of [-1, 1]) box(g, 0.1, h, 0.1, '#7a5a3a', [sx * (w / 2 - 0.1), h / 2, sz * (d / 2 - 0.1)], { b: 0.01 }); return g; }
// Dalle / fondation / chape.
export function slab(p, pos, { w = 4, d = 3, t = 0.15, color = '#b9b6ae', kind = 'concrete', rotY = 0 } = {}) { const g = group(p, pos, rotY); box(g, w, t, d, color, [0, t / 2, 0], { mat: mat(kind, color), b: 0.01 }); return g; }
// Mur détaillé avec ouvertures : openings = [{x, y, w, h, type:'window'|'door'|'hole'}] (x depuis le centre, y depuis le bas ; non chevauchantes en x).
export function wall(p, pos, { w = 4, h = 2.6, t = 0.2, kind = 'plaster', color = '#efe4cf', openings = [], trim = '#ffffff', mortar = '#cfc6b8', rotY = 0 } = {}) {
  const g = group(p, pos, rotY), relief = kind === 'brick' || kind === 'stone', M = relief ? toon(mortar) : mat(kind, color), ops = [...openings].sort((a, b) => a.x - b.x), B = relief ? new L.Batch() : null, r = rng(21), unit = new THREE.BoxGeometry(1, 1, 1); let x0 = -w / 2;
  const fill = (xa, xb, ya, yb) => {                                   // briques ou pierres en vraie géométrie sur un rectangle plein
    if (!relief) return; const zf = t / 2 - 0.012;
    if (kind === 'brick') { for (let j = 0; ya + j * 0.075 + 0.065 <= yb + 1e-6; j++) { const y = ya + j * 0.075, off = (j % 2) * 0.1125; for (let x = xa - off; x < xb; x += 0.225) { const a = Math.max(x, xa) + 0.004, b2 = Math.min(x + 0.215, xb) - 0.004; if (b2 - a < 0.03) continue; const c = mixHex(color, r() < 0.5 ? '#000000' : '#ffffff', 0.14 * r()); for (const sz of [1, -1]) B.add(unit, c, (a + b2) / 2, y + 0.0325, sz * (zf + 0.011), b2 - a, 0.065, 0.034); } } }
    else { let y = ya; while (y < yb - 0.05) { const hh = Math.min(0.17 + r() * 0.12, yb - y); let x = xa; while (x < xb - 0.04) { const ww = Math.min(0.28 + r() * 0.3, xb - x); const c = mixHex(color, r() < 0.5 ? '#000000' : '#ffffff', 0.2 * r()); for (const sz of [1, -1]) B.add(unit, c, x + ww / 2, y + hh / 2, sz * (zf + 0.014), ww - 0.016, hh - 0.016, 0.04 + r() * 0.012); x += ww; } y += hh; } }
  };
  const slabAt = (xa, xb, ya, yb) => { if (xb - xa > 0.005 && yb - ya > 0.005) { box(g, xb - xa, yb - ya, relief ? t - 0.024 : t, color, [(xa + xb) / 2, (ya + yb) / 2, 0], { mat: M, b: 0.01 }); fill(xa, xb, ya, yb); } };
  for (const o of ops) { const xa = o.x - o.w / 2, xb = o.x + o.w / 2; slabAt(x0, xa, 0, h); slabAt(xa, xb, 0, o.y); slabAt(xa, xb, o.y + o.h, h); x0 = xb;
    if (o.type === 'window') windowFrame(g, [o.x, o.y + o.h / 2, 0], { w: o.w, h: o.h, trim, d: t, shutters: o.shutters }); else if (o.type === 'door') door(g, [o.x, o.y, 0], { w: o.w, h: o.h, trim, d: t, color: o.color }); }
  slabAt(x0, w / 2, 0, h); if (B) B.build(g, { cast: true }); box(g, w + 0.04, 0.12, t + 0.04, '#a39a8a', [0, 0.06, 0], { b: 0.01 }); box(g, w + 0.04, 0.06, t + 0.06, mixHex(color, '#000000', 0.2), [0, h + 0.03, 0], { b: 0.01 }); return g;
}
// Fenêtre autonome (centrée) : cadre, vitre, croisillon, appui, volets en option.
export function windowFrame(p, pos, { w = 1.2, h = 1.2, trim = '#ffffff', glass = '#9fd0ee', shutters = false, shutterColor = '#5a7d6a', curtain = null, d = 0.2, rotY = 0 } = {}) {
  const g = group(p, pos, rotY), z = d / 2; box(g, w + 0.14, h + 0.14, 0.08, trim, [0, 0, z], { b: 0.015 }); box(g, w, h, 0.04, glass, [0, 0, z + 0.03], { b: 0.01, mat: toon(glass, { emissive: '#3b6a8a', emissiveIntensity: 0.25 }) });
  box(g, 0.05, h, 0.06, trim, [0, 0, z + 0.07], { b: 0.01 }); box(g, w, 0.05, 0.06, trim, [0, 0, z + 0.07], { b: 0.01 }); box(g, w + 0.3, 0.07, 0.26, trim, [0, -h / 2 - 0.1, z + 0.1], { b: 0.015 });
  if (w > 0.9) { box(g, 0.035, h, 0.06, trim, [-w / 4, 0, z + 0.07], { b: 0.008 }); box(g, 0.035, h, 0.06, trim, [w / 4, 0, z + 0.07], { b: 0.008 }); }       // croisillons de petits carreaux
  if (h > 1) box(g, w, 0.035, 0.06, trim, [0, h / 4, z + 0.07], { b: 0.008 });
  if (curtain) { box(g, w * 0.42, h * 0.8, 0.02, curtain, [-w * 0.27, h * 0.05, z + 0.045], { b: 0.005, mat: mat('fabric', curtain) }); box(g, w * 0.42, h * 0.8, 0.02, curtain, [w * 0.27, h * 0.05, z + 0.045], { b: 0.005, mat: mat('fabric', curtain) }); }
  if (shutters) for (const s of [-1, 1]) { const sx = s * (w / 2 + w * 0.28), sw = w * 0.46, sh = h + 0.1, sg = group(g, [sx, 0, z + 0.04]);
    box(sg, sw, sh, 0.035, shutterColor, [0, 0, 0], { b: 0.008 }); for (let i = 0; i < 9; i++) box(sg, sw * 0.8, 0.025, 0.03, mixHex(shutterColor, '#000000', 0.22), [0, -sh / 2 + (i + 0.7) * sh / 9.4, 0.03], { b: 0.004, rot: [0.5, 0, 0], ink: false });
    box(sg, 0.05, sh, 0.045, mixHex(shutterColor, '#000000', 0.18), [s * sw * 0.45, 0, 0.01], { b: 0.005 }); } return g;
}
// Porte autonome (origine au bas, centrée).
export function door(p, pos, { w = 1, h = 2.1, color = '#3f6f8f', trim = '#ffffff', d = 0.2, knob = '#d8b04a', rotY = 0 } = {}) {
  const g = group(p, pos, rotY), z = d / 2; box(g, w + 0.2, h + 0.1, 0.08, trim, [0, h / 2 + 0.03, z], { b: 0.015 }); box(g, w, h, 0.06, color, [0, h / 2, z + 0.04], { b: 0.015 });
  box(g, w * 0.7, h * 0.35, 0.02, mixHex(color, '#000000', 0.15), [0, h * 0.68, z + 0.08], { b: 0.01 }); box(g, w * 0.7, h * 0.35, 0.02, mixHex(color, '#000000', 0.15), [0, h * 0.28, z + 0.08], { b: 0.01 }); ball(g, 0.05, knob, [w * 0.35, h * 0.48, z + 0.12], { seg: 8 }); return g;
}
// Tuiles en vraie géométrie (un seul mesh) sur un pan : lw = largeur, sl = longueur du pan, s = sens (±1).
function tiles(slab, lw, sl, t, color, s) {
  const B = new L.Batch(), r = rng(31), tw = 0.22, th = 0.31, step = 0.26, tg = new THREE.BoxGeometry(tw - 0.012, 0.03, th), n = Math.floor(sl / step); tg.rotateX(-0.13 * s);
  for (let k = 0; k < n; k++) { const z = -sl / 2 + (k + 0.5) * step, off = (k % 2) * tw / 2; for (let x = -lw / 2 + tw / 2 + off; x <= lw / 2 - tw / 2 + 0.001; x += tw) B.add(tg, mixHex(color, r() < 0.5 ? '#000000' : '#ffffff', 0.16 * r()), x, t / 2 + 0.012 + k * 0.0006, z); }
  B.build(slab, { cast: false });
}
// Toit : kind 'gable' (2 pans), 'mono' (1 pan), 'flat'. w = longueur du faîtage (x), d = profondeur (z), pente en degrés, débord ov.
export function roof(p, pos, { w = 8, d = 6, pitch = 33, kind = 'gable', color = '#b5523a', ov = 0.4, t = 0.14, rotY = 0 } = {}) {
  const g = group(p, pos, rotY), pr = pitch * Math.PI / 180, M = mat('roofTile', color), tn = Math.tan(pr);
  if (kind === 'flat') { box(g, w + 2 * ov, t, d + 2 * ov, color, [0, t / 2, 0], { mat: mat('concrete', color), b: 0.03 }); return A(g, { top: [0, t, 0] }); }
  if (kind === 'mono') { const run = d + ov, sl = run / Math.cos(pr), b = box(g, w + 2 * ov, t, sl, color, [0, d * tn / 2 + t / 2, 0], { mat: M, b: 0.03 }); b.rotation.x = pr; return A(g, { top: [0, d * tn, -d / 2] }); }
  const rise = (d / 2) * tn; for (const s of [-1, 1]) { const xm = d / 4 + ov / 2, sl = (d / 2 + ov) / Math.cos(pr), b = box(g, w + 2 * ov, t, sl, color, [0, rise - xm * tn + t / 2 / Math.cos(pr), s * xm], { mat: M, b: 0.03 }); b.rotation.x = s * pr; tiles(b, w + 2 * ov, sl, t, color, s); }
  box(g, w + 2 * ov, 0.16, 0.34, mixHex(color, '#000000', 0.3), [0, rise + 0.03, 0], { b: 0.05 });
  const gs = new THREE.Shape(); gs.moveTo(-d / 2, 0); gs.lineTo(d / 2, 0); gs.lineTo(0, rise); gs.closePath(); for (const sx of [-1, 1]) mesh(new THREE.ExtrudeGeometry(gs, { depth: 0.1, bevelEnabled: false }), toon('#efe4cf'), g, [sx * (w / 2 - 0.05), -0.02, 0], { rot: [0, Math.PI / 2, 0], ink: false });
  return A(g, { ridge: [0, rise, 0], eaveFront: [0, 0, d / 2 + ov] });
}
export function stairs(p, pos, { n = 5, rise = 0.18, run = 0.28, w = 1.2, color = '#a39a8a', kind = 'concrete', rotY = 0 } = {}) { const g = group(p, pos, rotY); for (let i = 0; i < n; i++) box(g, w, rise * (i + 1), run, color, [0, rise * (i + 1) / 2, i * run], { mat: mat(kind, color), b: 0.01 }); return A(g, { top: [0, rise * n, (n - 1) * run] }); }
export function ladder(p, pos, { h = 3, w = 0.45, rungs = 0, color = '#c9ced6', rotY = 0, lean = 0.2 } = {}) { const g = group(p, pos, rotY), n = rungs || Math.floor(h / 0.3), tilt = group(g); tilt.rotation.x = -lean; for (const s of [-1, 1]) box(tilt, 0.05, h, 0.04, color, [s * w / 2, h / 2, 0], { b: 0.008 }); for (let i = 1; i <= n; i++) cyl(tilt, 0.017, 0.017, w, color, [0, i * h / (n + 1), 0], { seg: 8, rot: [0, 0, Math.PI / 2] }); return g; }
export function railing(p, pos, { l = 2, h = 1, color = '#8d939c', rotY = 0 } = {}) { const g = group(p, pos, rotY), n = Math.max(2, Math.round(l / 0.12)); for (let i = 0; i <= 1; i++) cyl(g, 0.03, 0.03, h, color, [i * l - l / 2, h / 2, 0], { seg: 8 }); cyl(g, 0.025, 0.025, l, color, [0, h, 0], { seg: 8, rot: [0, 0, Math.PI / 2] }); for (let i = 1; i < n; i++) cyl(g, 0.012, 0.012, h * 0.95, color, [-l / 2 + i * l / n, h / 2, 0], { seg: 6 }); return g; }

// ───────────────────────── métal : barres, profilés, plaques, visserie, roues ─────────────────────────
export function bar(p, pos, { l = 1, r = 0.015, color = '#a9b0b9', axis = 'x', rotY = 0 } = {}) { const g = group(p, pos, rotY), c = cyl(g, r, r, l, color, [0, 0, 0], { seg: 12, mat: mat('metal', color) }); if (axis === 'x') c.rotation.z = Math.PI / 2; else if (axis === 'z') c.rotation.x = Math.PI / 2; else c.position.y = l / 2; if (axis !== 'y') c.position.y = r; return g; }
// Profilé : kind 'L' 'U' 'T' 'I' 'rect' (tube carré) ; longueur l (axe x), taille s, épaisseur t.
export function profile(p, pos, { l = 2, s = 0.06, t = 0.006, kind = 'L', color = '#a9b0b9', rotY = 0 } = {}) {
  const g = group(p, pos, rotY), m = { mat: mat('metal', color), b: 0.002 }, y = s / 2;
  if (kind === 'L') { box(g, l, t, s, color, [0, t / 2, 0], m); box(g, l, s, t, color, [0, s / 2, -s / 2 + t / 2], m); }
  else if (kind === 'U') { box(g, l, t, s, color, [0, t / 2, 0], m); box(g, l, s, t, color, [0, s / 2, -s / 2 + t / 2], m); box(g, l, s, t, color, [0, s / 2, s / 2 - t / 2], m); }
  else if (kind === 'T') { box(g, l, t, s, color, [0, s - t / 2, 0], m); box(g, l, s, t, color, [0, s / 2, 0], m); }
  else if (kind === 'I') { box(g, l, t, s, color, [0, t / 2, 0], m); box(g, l, t, s, color, [0, s - t / 2, 0], m); box(g, l, s, t, color, [0, y, 0], m); }
  else { box(g, l, s, s, color, [0, y, 0], { ...m, b: 0.006 }); }
  return g;
}
export function plate(p, pos, { w = 0.3, h = 0.3, t = 0.01, holes = 4, color = '#a9b0b9', rotY = 0 } = {}) { const g = group(p, pos, rotY); box(g, w, h, t, color, [0, h / 2, 0], { mat: mat('metal', color), b: 0.004 }); if (holes) for (let i = 0; i < holes; i++) screwRow(g, [(i % 2 ? 1 : -1) * w * 0.38, h * (i < 2 ? 0.15 : 0.85), t / 2 + 0.004], [(i % 2 ? 1 : -1) * w * 0.38, h * (i < 2 ? 0.15 : 0.85), t / 2 + 0.004], 2, [Math.PI / 2, 0, 0]); return g; }
export function bracket(p, pos, { s = 0.12, t = 0.01, w = 0.04, color = '#8d939c', rotY = 0 } = {}) { const g = group(p, pos, rotY); box(g, w, t, s, color, [0, t / 2, s / 2], { b: 0.002 }); box(g, w, s, t, color, [0, s / 2, 0], { b: 0.002 }); const d = box(g, w * 0.6, t, s * 1.2, color, [0, s * 0.45, s * 0.45], { b: 0.002 }); d.rotation.x = Math.PI / 4; return g; }
export function bolt(p, pos, { r = 0.012, l = 0.06, color = '#c9ced6', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, r * 1.8, r * 1.8, r * 1.4, color, [0, l + r * 0.7, 0], { seg: 6 }); cyl(g, r, r, l, color, [0, l / 2, 0], { seg: 10 }); return g; }
export function hinge(p, pos, { h = 0.12, color = '#4a5260', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, 0.012, 0.012, h, color, [0, h / 2, 0], { seg: 8 }); box(g, 0.05, h, 0.006, color, [-0.025, h / 2, 0.01], { b: 0.001 }); box(g, 0.05, h, 0.006, color, [0.025, h / 2, 0.01], { b: 0.001 }); return g; }
export function spring(p, pos, { r = 0.04, l = 0.25, turns = 8, wire = 0.006, color = '#c9ced6', rotY = 0 } = {}) { const g = group(p, pos, rotY), pts = []; for (let i = 0; i <= turns * 12; i++) { const a = i / 12 * 6.283; pts.push([Math.cos(a) * r, i / (turns * 12) * l, Math.sin(a) * r]); } tube(g, pts, wire, color, { seg: turns * 24, radial: 5, tension: 0.5 }); return g; }
export function gear(p, pos, { r = 0.15, teeth = 12, t = 0.04, color = '#8d939c', hole = 0.03, rotY = 0 } = {}) { const g = group(p, pos, rotY), s = new THREE.Shape(); for (let i = 0; i < teeth * 4; i++) { const a = i / (teeth * 4) * 6.283, rr = (i % 4 < 2) ? r : r * 0.82; s[i ? 'lineTo' : 'moveTo'](Math.cos(a) * rr, Math.sin(a) * rr); } const hs = new THREE.Path(); hs.absarc(0, 0, hole, 0, 6.283, true); s.holes.push(hs); const gg = new THREE.ExtrudeGeometry(s, { depth: t, bevelEnabled: true, bevelSize: 0.004, bevelThickness: 0.004, bevelSegments: 1 }); gg.translate(0, 0, -t / 2); mesh(gg, mat('metal', color), g, [0, 0, 0]); return g; }
export function wheel(p, pos, { r = 0.3, w = 0.12, tire = '#2b2f36', rim = '#c9ced6', spokes = 6, rotY = 0 } = {}) { const g = group(p, pos, rotY), a = group(g); a.rotation.x = Math.PI / 2; mesh(new THREE.TorusGeometry(r * 0.85, r * 0.15, 12, 28), toon(tire), a, [0, 0, 0], { rot: [Math.PI / 2, 0, 0] }); cyl(a, r * 0.72, r * 0.72, w * 0.6, rim, [0, 0, 0], { seg: 24 }); cyl(a, r * 0.2, r * 0.2, w, '#8d939c', [0, 0, 0], { seg: 12 }); for (let i = 0; i < spokes; i++) { const s = box(a, 0.03, w * 0.5, r * 0.62, rim, [Math.sin(i / spokes * 6.283) * r * 0.36, 0, Math.cos(i / spokes * 6.283) * r * 0.36], { b: 0.004 }); s.rotation.y = i / spokes * 6.283; } return g; }

// ───────────────────────── tuyauterie ─────────────────────────
export function elbow(p, pos, { r = 0.04, color = '#5a6a7a', rotY = 0 } = {}) { const g = group(p, pos, rotY); tube(g, [[0, 0, 0], [0, r * 1.2, 0], [r * 1.2, r * 2.4, 0], [r * 2.4, r * 2.4, 0]], r, color, { seg: 20, radial: 10, tension: 0.4 }); return g; }
export function tee(p, pos, { r = 0.04, l = 0.3, color = '#5a6a7a', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, r, r, l, color, [0, r, 0], { seg: 12, rot: [0, 0, Math.PI / 2] }); cyl(g, r, r, l / 2, color, [0, r + l / 4, 0], { seg: 12 }); return g; }
export function flange(p, pos, { r = 0.06, color = '#8d939c', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, r * 1.7, r * 1.7, r * 0.5, color, [0, 0, 0], { seg: 20 }); for (let i = 0; i < 6; i++) cyl(g, 0.01, 0.01, r * 0.6, '#c9ced6', [Math.cos(i / 6 * 6.283) * r * 1.3, 0, Math.sin(i / 6 * 6.283) * r * 1.3], { seg: 6 }); return g; }
export function hose(p, pts, { r = 0.02, color = '#2f8f5a' } = {}) { return tube(p, pts, r, color, { seg: 80, radial: 8 }); }
export function tap(p, pos, { color = '#c9ced6', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, 0.03, 0.03, 0.12, color, [0, 0.06, 0], { seg: 10 }); tube(g, [[0, 0.12, 0], [0, 0.16, 0], [0.04, 0.18, 0], [0.09, 0.15, 0], [0.09, 0.1, 0]], 0.02, color, { seg: 20, tension: 0.4 }); box(g, 0.1, 0.02, 0.03, '#d44a3a', [0, 0.17, 0], { b: 0.005 }); return A(g, { out: [0.09, 0.09, 0] }); }
export function sprinkler(p, pos, { color = '#2f8f5a', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, 0.015, 0.015, 0.25, '#2b2f36', [0, 0.12, 0], { seg: 8 }); cyl(g, 0.04, 0.03, 0.08, color, [0, 0.27, 0], { seg: 12 }); cyl(g, 0.01, 0.01, 0.1, '#c9ced6', [0.04, 0.3, 0], { seg: 6, rot: [0, 0, 1.0] }); return g; }

// ───────────────────────── nature ─────────────────────────
// Arbre de forêt (tronc fin, couronne haute) — kinds de kitlib : round pine birch poplar autumn.
export function forestTree(p, pos, { kind = 'pine', h = 12, seed = 1, rotY = 0 } = {}) { return L.makeTree(p, pos, { kind, h, seed, rotY }); }
// Arbre de jardin : fruitier / ornemental, tronc court, couronne large, fruits ou fleurs. kind : 'fruit' | 'cherry' | 'oak' | 'palm' | 'olive'.
export function gardenTree(p, pos, { kind = 'fruit', h = 4, seed = 1, rotY = 0 } = {}) {
  const r = rng(seed + 50);
  if (kind === 'palm') { const g = group(p, pos, rotY); mesh(new THREE.CylinderGeometry(0.1 * h / 4, 0.2 * h / 4, h * 0.85, 12), toon('#8a6a45'), g, [0, h * 0.425, 0]); for (let i = 0; i < 9; i++) { const a = i / 9 * 6.283, f = group(g, [0, h * 0.86, 0], -a + Math.PI / 2); f.rotation.x = 0; const pts = [[0, 0, 0], [0, h * 0.14, h * 0.2], [0, h * 0.1, h * 0.42], [0, -h * 0.06, h * 0.6]]; tube(f, pts, 0.03, '#3f9a4a', { seg: 14, radial: 5 }); for (let j = 1; j < 8; j++) { const u = j / 8, q = [0, lerp(0, h * 0.1, 1 - Math.abs(u * 2 - 1)) , h * 0.6 * u]; const lf = box(f, 0.3 * (1 - u * 0.6), 0.012, 0.05, '#4aa85a', q, { b: 0.003, ink: false }); lf.rotation.z = 0.5; const lf2 = box(f, 0.3 * (1 - u * 0.6), 0.012, 0.05, '#4aa85a', q, { b: 0.003, ink: false }); lf2.rotation.z = -0.5; } } return g; }
  const pal = { fruit: ['#5aa84a', '#69b552', '#4a9a3e'], cherry: ['#f4b6c8', '#f8c9d6', '#ee9fb6'], oak: ['#3f8a35', '#4f9a3c', '#2f7a2e'], olive: ['#8fa86a', '#9fb87a', '#7f986a'] }[kind] || null, g = L.makeTree(p, pos, { kind: 'round', h, seed, rotY, colors: pal });
  const cl = g.userData.clusters || [], onCrown = (rad) => { const c = cl[Math.floor(r() * cl.length)], a = r() * 6.283, e = 0.2 + r() * 1.2; return [c.x + Math.cos(a) * Math.cos(e) * c.rad * 1.0, c.y + Math.sin(e) * c.rad * 0.85, c.z + Math.sin(a) * Math.cos(e) * c.rad * 1.0]; };
  if (kind === 'fruit') for (let i = 0; i < 22; i++) ball(g, 0.07, r() < 0.65 ? '#d8382c' : '#e8b030', onCrown(), { seg: 8, ink: false });
  if (kind === 'olive') for (let i = 0; i < 26; i++) ball(g, 0.035, '#2b3a22', onCrown(), { seg: 6, ink: false });
  if (kind === 'cherry') for (let i = 0; i < 40; i++) ball(g, 0.05, '#ffffff', onCrown(), { seg: 6, ink: false });
  return g;
}
export function hedge(p, pos, { l = 4, h = 1.2, t = 0.7, color = '#3f8a35', rotY = 0 } = {}) { const g = group(p, pos, rotY), r = rng(3); for (let i = 0; i < Math.round(l / 0.5); i++) { box(g, 0.6, h * (0.9 + r() * 0.2), t, mixHex(color, '#7dbb4a', r() * 0.3), [-l / 2 + i * 0.5 + 0.25, h / 2, 0], { b: 0.12 }); } return g; }
export function log(p, pos, { l = 1.2, r = 0.15, color = '#8a5f38', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, r, r, l, color, [0, r, 0], { seg: 14, rot: [0, 0, Math.PI / 2] }); cyl(g, r * 0.8, r * 0.8, 0.01, '#d9b98a', [l / 2 + 0.003, r, 0], { seg: 14, rot: [0, 0, Math.PI / 2], ink: false }); return g; }
export function stump(p, pos, { r = 0.3, h = 0.4, color = '#7a5a3a', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, r * 0.9, r, h, color, [0, h / 2, 0], { seg: 14 }); cyl(g, r * 0.88, r * 0.88, 0.01, '#d9b98a', [0, h + 0.003, 0], { seg: 14, ink: false }); return g; }
export function pottedPlant(p, pos, { h = 0.5, pot = '#c8683e', leaf = '#3f9a4a', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, h * 0.3, h * 0.22, h * 0.45, pot, [0, h * 0.225, 0], { seg: 14 }); const r = rng(5); for (let i = 0; i < 7; i++) { const a = i / 7 * 6.283, lf = ball(g, h * 0.16, mixHex(leaf, '#9fdc6a', r() * 0.4), [Math.cos(a) * h * 0.18, h * (0.6 + r() * 0.2), Math.sin(a) * h * 0.18], { seg: 8 }); lf.scale.set(1, 1.7, 0.5); lf.rotation.y = -a; } return g; }

// ───────────────────────── objets du quotidien et outils ─────────────────────────
export function mug(p, pos, { r = 0.04, h = 0.09, color = '#f2ece1', coffee = true, steam = false, rotY = 0 } = {}) {
  const g = group(p, pos, rotY), prof = []; for (let i = 0; i <= 8; i++) { const u = i / 8; prof.push(new THREE.Vector2(lerp(r * 0.88, r, Math.sin(u * 1.4)) , u * h)); }
  mesh(new THREE.LatheGeometry([new THREE.Vector2(0.001, 0), ...prof], 24), toon(color), g, [0, 0, 0]); cyl(g, r * 0.82, r * 0.82, 0.004, '#4a2e1a', [0, h - 0.012, 0], { seg: 22, ink: false, mat: toon('#4a2e1a') });
  mesh(new THREE.TorusGeometry(r * 0.96, 0.004, 8, 26), toon(color), g, [0, h, 0], { rot: [Math.PI / 2, 0, 0], ink: false }); mesh(new THREE.TorusGeometry(r * 0.9, 0.0035, 6, 20), toon('#d8cdbb'), g, [0, 0.004, 0], { rot: [Math.PI / 2, 0, 0], ink: false });
  tube(g, [[r * 0.95, h * 0.8, 0], [r * 1.55, h * 0.78, 0], [r * 1.7, h * 0.5, 0], [r * 1.5, h * 0.25, 0], [r * 0.9, h * 0.22, 0]], 0.0085, color, { seg: 20, tension: 0.5 });
  glint(g, [r * 0.5, h * 0.5, r * 0.88], 0.012, h * 0.5, 0.0); return g;
}
export function bottle(p, pos, { r = 0.04, h = 0.24, color = '#4aa3d4', cap = '#2b2f36', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, r, r, h * 0.65, color, [0, h * 0.325, 0], { seg: 16, mat: toon(color, { transparent: true, opacity: 0.85 }) }); cyl(g, r * 0.4, r, h * 0.2, color, [0, h * 0.75, 0], { seg: 16, mat: toon(color, { transparent: true, opacity: 0.85 }) }); cyl(g, r * 0.4, r * 0.4, h * 0.1, cap, [0, h * 0.9, 0], { seg: 12 }); return g; }
export function bucket(p, pos, { r = 0.15, h = 0.28, color = '#d44a3a', rotY = 0 } = {}) {
  const g = group(p, pos, rotY); mesh(new THREE.LatheGeometry([new THREE.Vector2(0.001, 0), new THREE.Vector2(r * 0.78, 0), new THREE.Vector2(r * 0.8, 0.02), new THREE.Vector2(r, h - 0.02), new THREE.Vector2(r * 1.04, h)], 28), toon(color), g, [0, 0, 0]);
  for (const y of [h * 0.35, h * 0.6, h * 0.85]) mesh(new THREE.TorusGeometry(r * (0.8 + 0.2 * y / h) + 0.002, 0.007, 6, 28), toon(mixHex(color, '#000000', 0.18)), g, [0, y, 0], { rot: [Math.PI / 2, 0, 0], ink: false });
  mesh(new THREE.TorusGeometry(r * 1.04, 0.01, 8, 28), toon(mixHex(color, '#ffffff', 0.12)), g, [0, h, 0], { rot: [Math.PI / 2, 0, 0] });
  for (const s of [-1, 1]) { box(g, 0.025, 0.04, 0.02, '#8d939c', [s * r * 1.02, h - 0.01, 0], { b: 0.004 }); } tube(g, [[-r * 1.02, h - 0.01, 0], [-r * 0.8, h + r * 0.85, 0], [r * 0.8, h + r * 0.85, 0], [r * 1.02, h - 0.01, 0]], 0.0085, '#8d939c', { seg: 28, tension: 0.4 }); return g;
}
export function jerrycan(p, pos, { color = '#e0c030', rotY = 0 } = {}) { const g = group(p, pos, rotY); box(g, 0.35, 0.45, 0.17, color, [0, 0.225, 0], { b: 0.03 }); cyl(g, 0.035, 0.035, 0.05, '#2b2f36', [0.1, 0.48, 0], { seg: 10 }); box(g, 0.12, 0.03, 0.03, color, [-0.06, 0.47, 0], { b: 0.01 }); return g; }
export function crate(p, pos, { w = 0.6, h = 0.4, d = 0.4, color = '#b98a5a', rotY = 0 } = {}) {
  const g = group(p, pos, rotY), n = 4, ph = h / n; for (const s of [-1, 1]) for (let i = 0; i < n; i++) { box(g, w, ph - 0.012, 0.025, color, [0, ph * (i + 0.5), s * (d / 2 - 0.0125)], { mat: mat('wood', mixHex(color, '#000000', 0.06 * (i % 2))), b: 0.004 }); box(g, 0.025, ph - 0.012, d, color, [s * (w / 2 - 0.0125), ph * (i + 0.5), 0], { mat: mat('wood', mixHex(color, '#000000', 0.06 * ((i + 1) % 2))), b: 0.004 }); }
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) { box(g, 0.05, h, 0.05, '#8a6a45', [sx * (w / 2 - 0.025), h / 2, sz * (d / 2 - 0.025)], { b: 0.006, mat: mat('wood', '#8a6a45') }); for (const y of [h * 0.2, h * 0.8]) cyl(g, 0.007, 0.007, 0.004, '#6b7078', [sx * (w / 2 + 0.001), y, sz * (d / 2 - 0.025)], { seg: 6, ink: false, rot: [0, 0, Math.PI / 2] }); }
  box(g, w - 0.04, 0.025, d - 0.04, '#8a6a45', [0, 0.02, 0], { b: 0.004, mat: mat('wood', '#8a6a45') }); return g;
}
export function cardboardBox(p, pos, { w = 0.5, h = 0.35, d = 0.4, color = '#c9a070', rotY = 0 } = {}) { const g = group(p, pos, rotY); box(g, w, h, d, color, [0, h / 2, 0], { b: 0.01 }); box(g, 0.06, 0.004, d, '#d9bc8a', [0, h + 0.003, 0], { ink: false }); box(g, w, 0.004, 0.06, '#e8e0cf', [0, h + 0.005, 0], { ink: false }); return g; }
export function sack(p, pos, { h = 0.7, color = '#d9c9a0', rotY = 0 } = {}) { const g = group(p, pos, rotY); ball(g, h * 0.38, color, [0, h * 0.38, 0], { scale: [1, 1.2, 0.7], mat: mat('fabric', color) }); cyl(g, h * 0.1, h * 0.16, h * 0.18, color, [0, h * 0.88, 0], { seg: 10 }); return g; }
export function table(p, pos, { w = 1.4, d = 0.8, h = 0.75, color = '#c9a982', leg = '#6b4a2e', rotY = 0 } = {}) {
  const g = group(p, pos, rotY), top = 0.035, W = mat('wood', color); box(g, w, top, d, color, [0, h - top / 2, 0], { mat: W, b: 0.008 }); box(g, w - 0.12, 0.07, d - 0.12, mixHex(color, '#000000', 0.12), [0, h - top - 0.035, 0], { mat: W, b: 0.006 });
  for (const x of [-1, 1]) for (const z of [-1, 1]) { const lg = cyl(g, 0.03, 0.022, h - top - 0.07, leg, [x * (w / 2 - 0.07), (h - top - 0.07) / 2, z * (d / 2 - 0.07)], { seg: 10, mat: mat('wood', leg) }); cyl(g, 0.026, 0.026, 0.012, '#2b2f36', [x * (w / 2 - 0.07), 0.006, z * (d / 2 - 0.07)], { seg: 10, ink: false }); }
  return A(g, { top: [0, h, 0] });
}
export function chair(p, pos, { h = 0.9, color = '#b98a5a', rotY = 0 } = {}) {
  const g = group(p, pos, rotY), W = mat('wood', color), sh = h * 0.5; box(g, 0.44, 0.04, 0.44, color, [0, sh, 0], { mat: W, b: 0.01 });
  for (const x of [-1, 1]) for (const z of [-1, 1]) cyl(g, 0.022, 0.016, sh, '#6b4a2e', [x * 0.19, sh / 2, z * 0.19], { seg: 8, mat: mat('wood', '#6b4a2e') });
  for (const x of [-1, 1]) cyl(g, 0.02, 0.02, h - sh, '#6b4a2e', [x * 0.19, sh + (h - sh) / 2, -0.19], { seg: 8, mat: mat('wood', '#6b4a2e') });
  for (let i = 0; i < 3; i++) box(g, 0.36, 0.06, 0.025, color, [0, sh + 0.14 + i * 0.1, -0.19], { mat: W, b: 0.006 }); for (const z of [-1, 1]) box(g, 0.36, 0.02, 0.02, '#6b4a2e', [0, sh * 0.45, z * 0.19], { b: 0.004 }); return g;
}
export function shelf(p, pos, { w = 1, h = 1.6, d = 0.3, n = 4, color = '#b98a5a', rotY = 0 } = {}) { const g = group(p, pos, rotY); for (const s of [-1, 1]) box(g, 0.03, h, d, color, [s * (w / 2 - 0.015), h / 2, 0], { mat: mat('wood', color), b: 0.005 }); for (let i = 0; i <= n; i++) box(g, w, 0.03, d, color, [0, 0.02 + i * (h - 0.04) / n, 0], { mat: mat('wood', color), b: 0.005 }); return g; }
export function lamp(p, pos, { h = 0.45, shade = '#f2e0a0', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, 0.1, 0.12, 0.03, '#2b2f36', [0, 0.015, 0], { seg: 16 }); cyl(g, 0.012, 0.012, h * 0.7, '#8d939c', [0, h * 0.35, 0], { seg: 8 }); cone(g, 0.14, 0.2, shade, [0, h * 0.85, 0], { seg: 16, mat: toon(shade, { emissive: shade, emissiveIntensity: 0.35 }) }); return g; }
export function bulb(p, pos, { r = 0.05, on = 0, rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, r * 0.5, r * 0.5, r * 1.2, '#8d939c', [0, r * 1.5, 0], { seg: 10 }); ball(g, r, on > 0.5 ? '#fff2a8' : '#e9eef2', [0, 0, 0], { seg: 14, mat: on > 0.5 ? L.flat('#fff2a8') : toon('#e9eef2', { transparent: true, opacity: 0.8 }) }); return g; }
export function socket(p, pos, { color = '#f2f2ee', rotY = 0 } = {}) { const g = group(p, pos, rotY); box(g, 0.08, 0.08, 0.015, color, [0, 0, 0], { b: 0.005 }); for (const x of [-0.015, 0.015]) cyl(g, 0.004, 0.004, 0.012, '#222', [x, 0, 0.01], { seg: 6, rot: [Math.PI / 2, 0, 0], ink: false }); return g; }
export function cableReel(p, pos, { r = 0.2, w = 0.2, color = '#2b2f36', cable = '#e0c030', rotY = 0 } = {}) { const g = group(p, pos, rotY), a = group(g, [0, r, 0]); a.rotation.z = Math.PI / 2; for (const s of [-1, 1]) cyl(a, r, r, 0.02, color, [0, s * w / 2, 0], { seg: 22 }); cyl(a, r * 0.75, r * 0.75, w, cable, [0, 0, 0], { seg: 22 }); cyl(a, r * 0.25, r * 0.25, w + 0.02, '#8d939c', [0, 0, 0], { seg: 12 }); return g; }
export function toolbox(p, pos, { color = '#d44a3a', rotY = 0 } = {}) { const g = group(p, pos, rotY); box(g, 0.5, 0.2, 0.22, color, [0, 0.1, 0], { b: 0.02 }); box(g, 0.5, 0.04, 0.24, '#8d939c', [0, 0.22, 0], { b: 0.008 }); tube(g, [[-0.15, 0.24, 0], [-0.1, 0.32, 0], [0.1, 0.32, 0], [0.15, 0.24, 0]], 0.012, '#2b2f36', { seg: 20, tension: 0.4 }); return g; }
export function hammer(p, pos, { l = 0.32, color = '#a87b4f', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, 0.014, 0.014, l, color, [0, 0.014, 0], { seg: 8, rot: [0, 0, Math.PI / 2] }); box(g, 0.05, 0.04, 0.045, '#8d939c', [l / 2 - 0.01, 0.03, 0], { b: 0.006, mat: mat('metal', '#8d939c') }); return g; }
export function wrench(p, pos, { l = 0.25, color = '#c9ced6', rotY = 0 } = {}) { const g = group(p, pos, rotY); box(g, l, 0.012, 0.025, color, [0, 0.006, 0], { b: 0.003, mat: mat('metal', color) }); cyl(g, 0.03, 0.03, 0.012, color, [l / 2, 0.006, 0], { seg: 12, mat: mat('metal', color) }); cyl(g, 0.03, 0.03, 0.012, color, [-l / 2, 0.006, 0], { seg: 12, mat: mat('metal', color) }); return g; }
export function screwdriver(p, pos, { l = 0.22, color = '#d44a3a', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, 0.016, 0.014, l * 0.45, color, [-l * 0.2, 0.016, 0], { seg: 10, rot: [0, 0, Math.PI / 2] }); cyl(g, 0.004, 0.004, l * 0.55, '#c9ced6', [l * 0.27, 0.016, 0], { seg: 6, rot: [0, 0, Math.PI / 2] }); return g; }
export function drill(p, pos, { color = '#2f8fd4', rotY = 0 } = {}) { const g = group(p, pos, rotY); box(g, 0.22, 0.09, 0.07, color, [0, 0.14, 0], { b: 0.02 }); box(g, 0.06, 0.16, 0.06, '#2b2f36', [-0.04, 0.06, 0], { b: 0.012 }); cyl(g, 0.025, 0.025, 0.07, '#8d939c', [0.145, 0.14, 0], { seg: 10, rot: [0, 0, Math.PI / 2] }); cyl(g, 0.004, 0.004, 0.08, '#c9ced6', [0.22, 0.14, 0], { seg: 6, rot: [0, 0, Math.PI / 2] }); return g; }
export function shovel(p, pos, { l = 1.2, color = '#a87b4f', rotY = 0 } = {}) { const g = group(p, pos, rotY); cyl(g, 0.016, 0.016, l, color, [0, l / 2, 0], { seg: 8 }); box(g, 0.22, 0.28, 0.012, '#8d939c', [0, 0.14, 0.01], { b: 0.004, mat: mat('metal', '#8d939c') }); return g; }
export function sign(p, pos, { text = 'ICI', w = 0.8, h = 0.35, color = '#f2ece1', fg = '#14203a', post = true, rotY = 0 } = {}) { const g = group(p, pos, rotY); if (post) cyl(g, 0.03, 0.03, 1.2, '#8a6a45', [0, 0.6, 0], { seg: 8 }); box(g, w, h, 0.03, color, [0, 1.25, 0], { b: 0.01 }); label(g, text, w * 0.9, h * 0.8, [0, 1.25, 0.018], color, fg); return g; }
export function arrow3D(p, pos, { l = 1, w = 0.25, t = 0.06, color = '#33d14a', rotY = 0 } = {}) { const g = group(p, pos, rotY); box(g, l * 0.65, t, w * 0.45, color, [-l * 0.175, t / 2, 0], { b: 0.01 }); const c = cone(g, w * 0.7, l * 0.38, color, [l * 0.31, t / 2, 0], { seg: 4 }); c.rotation.z = -Math.PI / 2; c.scale.z = t / (w * 1.2); return g; }
export function screen(p, pos, { w = 0.5, h = 0.3, text = '', color = '#14203a', fg = '#4be862', rotY = 0 } = {}) { const g = group(p, pos, rotY); box(g, w + 0.04, h + 0.04, 0.03, '#2b2f36', [0, h / 2 + 0.02, 0], { b: 0.008 }); if (text) label(g, text, w, h, [0, h / 2 + 0.02, 0.018], color, fg); else box(g, w, h, 0.005, color, [0, h / 2 + 0.02, 0.016], { ink: false }); return g; }


// Maison détaillée, entière et fermée : murs (plâtre / brique / pierre en vraies pierres), soubassement en pierre, chaînage d'angle, toit à vraies tuiles,
// cheminée en briques, porche avec poteaux, marches, fenêtres à petits carreaux avec volets à lames, jardinières fleuries, lanterne, gouttières, lucarne.
// Options : w d h (un étage) floors (1|2) kind color roofColor doorColor shutterColor trim pitch chimney porch dormer flowerBoxes rotY seed
export function house(p, pos, { w = 9, d = 6.5, h = 2.8, floors = 1, kind = 'plaster', color = '#efe4cf', roofColor = '#b5523a', doorColor = '#3f6f8f', shutterColor = '#5a7d6a', trim = '#ffffff', pitch = 35, chimney = true, porch = true, dormer = false, flowerBoxes = true, curtains = true, rotY = 0, seed = 1 } = {}) {
  const g = group(p, pos, rotY), r = rng(seed * 7 + 3), t = 0.3, H = h * floors, ov = 0.45, tn = Math.tan(pitch * Math.PI / 180), rise = (d / 2) * tn, A_ = {};
  const nwin = Math.max(2, Math.round(w / 3.2)), xs = [...Array(nwin)].map((_, i) => (i - (nwin - 1) / 2) * (w * 0.58 / Math.max(1, nwin - 1)) * (nwin > 1 ? 1 : 0));
  const frontWins = xs.filter(x => Math.abs(x) > 0.9);
  box(g, w - 0.2, H, d - 0.2, mixHex(color, '#ffffff', 0.2), [0, H / 2, 0], { b: 0.02 });                                      // volume intérieur (on ne voit jamais à travers)
  box(g, w + 0.2, 0.45, d + 0.2, '#8f8a80', [0, 0.225, 0], { mat: mat('stone', '#9a948a', { tile: 1.0 }), b: 0.02 });             // soubassement en pierre
  for (let f = 0; f < floors; f++) {
    const y0 = f * h + (f === 0 ? 0.0 : 0), op = (ws, extra = []) => [...ws.map(x => ({ x, y: 0.95, w: 1.15, h: 1.3, type: 'window', shutters: true })), ...extra];
    const fOp = f === 0 ? op(frontWins, porch !== null ? [{ x: 0, y: 0, w: 1.05, h: 2.15, type: 'door', color: doorColor }] : []) : op(xs.length % 2 ? xs : [...xs.filter(x => Math.abs(x) > 0.9), 0]);
    const wopt = { h, t, kind, color, trim };
    wall(g, [0, y0, d / 2 - t / 2], { ...wopt, w, openings: fOp.map(o => ({ ...o })), rotY: 0 });
    wall(g, [0, y0, -d / 2 + t / 2], { ...wopt, w, openings: op(frontWins.map(x => -x)).map(o => ({ ...o, shutters: false })), rotY: Math.PI });
    for (const sx of [-1, 1]) wall(g, [sx * (w / 2 - t / 2), y0, 0], { ...wopt, w: d - 2 * t, openings: d > 5 ? [{ x: 0, y: 0.95, w: 1.1, h: 1.3, type: 'window' }] : [], rotY: sx * Math.PI / 2 });
  }
  // chaînage d'angle en pierres claires
  { const B = new L.Batch(), unit = new THREE.BoxGeometry(1, 1, 1); for (const sx of [-1, 1]) for (const sz of [-1, 1]) for (let y = 0.45, i = 0; y < H - 0.1; y += 0.3, i++) { const long = i % 2 ? 0.5 : 0.3; B.add(unit, mixHex('#d8cfbd', r() < 0.5 ? '#000000' : '#ffffff', 0.1 * r()), sx * (w / 2 - (i % 2 ? 0.25 : 0.15) + 0.02), y + 0.14, sz * (d / 2 + 0.03), i % 2 ? 0.5 : 0.3, 0.27, 0.06); B.add(unit, mixHex('#d8cfbd', '#000000', 0.08 * r()), sx * (w / 2 + 0.03), y + 0.14, sz * (d / 2 - (i % 2 ? 0.25 : 0.15) + 0.02), 0.06, 0.27, i % 2 ? 0.5 : 0.3); } B.build(g, { cast: false }); }
  roof(g, [0, H, 0], { w, d, pitch, color: roofColor, ov, kind: 'gable' });
  // cheminée en briques avec chapeau et deux boisseaux
  if (chimney) { const cx = w * 0.27, cz = -d * 0.18, base = H + rise * 0.4, hh = rise * 0.9 + 1.0; box(g, 0.85, hh, 0.85, '#a8553c', [cx, base + hh / 2, cz], { mat: mat('brick', '#b05a40', { tile: 0.9 }), b: 0.02 }); box(g, 1.05, 0.14, 1.05, '#8a8279', [cx, base + hh + 0.05, cz], { b: 0.02 }); box(g, 0.95, 0.1, 0.95, '#8a8279', [cx, base + hh - 0.06, cz], { b: 0.02 });
    for (const dx of [-0.2, 0.2]) cyl(g, 0.13, 0.15, 0.4, '#c46a3c', [cx + dx, base + hh + 0.3, cz], { seg: 12 }); A_.chimneyTop = [cx, base + hh + 0.5, cz]; }
  // porche : deux poteaux, petit toit à tuiles, marches, lanterne
  if (porch) { const pw = 2.6, pd = 1.7, py = 2.55;
    roof(g, [0, py, d / 2 + pd / 2 - 0.1], { w: pw, d: pd, pitch: 24, color: roofColor, ov: 0.2, kind: 'gable' });
    for (const sx of [-1, 1]) { beam(g, [sx * (pw / 2 - 0.1), 0, d / 2 + pd - 0.25], { l: py, s: 0.14, axis: 'y', color: '#d9d2c4' }); box(g, 0.3, 0.12, 0.3, '#8f8a80', [sx * (pw / 2 - 0.1), 0.06, d / 2 + pd - 0.25], { b: 0.02 }); }
    stairs(g, [0, 0, d / 2 + 0.2], { n: 2, rise: 0.15, run: 0.45, w: 1.8, color: '#a8a296', kind: 'stone', rotY: 0 });
    slab(g, [0, 0, d / 2 + pd / 2 + 0.05], { w: 2.4, d: pd - 0.1, t: 0.12, color: '#b0a99b', kind: 'stone' });
    const lx = 0.95; cyl(g, 0.012, 0.012, 0.3, '#2b2f36', [lx, 2.3, d / 2 + 0.12], { seg: 6 }); box(g, 0.12, 0.2, 0.12, '#f6e3a0', [lx, 2.05, d / 2 + 0.2], { mat: toon('#f6e3a0', { emissive: '#ffd27a', emissiveIntensity: 0.5 }), b: 0.01 }); box(g, 0.16, 0.04, 0.16, '#2b2f36', [lx, 2.17, d / 2 + 0.2], { b: 0.005 });
    pottedPlant(g, [-1.35, 0, d / 2 + 0.55], { h: 0.7 }); pottedPlant(g, [1.4, 0, d / 2 + 0.55], { h: 0.55, pot: '#a85a3a', leaf: '#4aa05a' }); }
  // jardinières fleuries sous les fenêtres de façade
  if (flowerBoxes) for (const x of frontWins) { box(g, 1.25, 0.2, 0.26, '#8a5a3a', [x, 0.55, d / 2 + 0.16], { mat: mat('planks', '#8a5a3a'), b: 0.015 }); const cols = ['#ff7aa8', '#ffd24d', '#ffffff', '#ff8c42', '#b78cff'];
    for (let i = 0; i < 9; i++) { ball(g, 0.075, cols[Math.floor(r() * cols.length)], [x - 0.55 + i * 0.137, 0.72 + r() * 0.08, d / 2 + 0.12 + r() * 0.1], { seg: 6, ink: false }); ball(g, 0.07, '#3f8f3a', [x - 0.55 + i * 0.137 + 0.03, 0.66, d / 2 + 0.2], { seg: 6, ink: false }); } }
  // lucarne
  if (dormer) for (const sx of [-1, 1]) { const dx = sx * w * 0.27, zz = d * 0.16, yy = H + rise - zz * tn - 0.35;
    box(g, 1.3, 1.25, 1.0, color, [dx, yy + 0.35, zz + 0.1], { mat: mat('plaster', color), b: 0.02 }); windowFrame(g, [dx, yy + 0.38, zz + 0.1 + 0.5 - 0.1], { w: 0.75, h: 0.75, trim, d: 0.2 });
    roof(g, [dx, yy + 1.0, zz + 0.12], { w: 1.3, d: 1.2, pitch: 32, color: roofColor, ov: 0.18, kind: 'gable' }); }
  // gouttières et descentes d'eau pluviales
  { const ey = H - ov * tn - 0.03, ez = d / 2 + ov + 0.04; for (const sz of [-1, 1]) cyl(g, 0.065, 0.065, w + 2 * ov, '#8d939c', [0, ey, sz * ez], { seg: 10, rot: [0, 0, Math.PI / 2] });
    for (const [sx, sz] of [[1, 1], [-1, -1]]) { const x = sx * (w / 2 + ov - 0.15), z = sz * ez; cyl(g, 0.05, 0.05, ey - 0.05, '#8d939c', [x, (ey - 0.05) / 2 + 0.05, z], { seg: 10 }); box(g, 0.12, 0.28, 0.12, '#7d838c', [x, 0.18, z], { b: 0.02 }); }
    A_.gutterEnd = [w / 2 + ov - 0.15, 0.02, ez]; A_.gutterTop = [w / 2 + ov - 0.15, ey, ez]; }
  A_.door = [0, 0, d / 2 + 1.9]; A_.roofTop = [0, H + rise, 0]; A_.eaveFront = [0, H, d / 2 + ov]; A_.size = { w, d, h: H, rise };
  return A(g, A_);
}
// Catalogue : PARTS[nom](parent, pos, options) ; listParts() renvoie la liste.
export const PARTS = { house, plank, beam, deck, slab, wall, windowFrame, door, roof, stairs, ladder, railing, bar, profile, plate, bracket, bolt, hinge, spring, gear, wheel, elbow, tee, flange, hose, tap, sprinkler, forestTree, gardenTree, hedge, log, stump, pottedPlant, mug, bottle, bucket, jerrycan, crate, cardboardBox, sack, table, chair, shelf, lamp, bulb, socket, cableReel, toolbox, hammer, wrench, screwdriver, drill, shovel, sign, arrow3D, screen };
export const listParts = () => Object.keys(PARTS).join(', ');
