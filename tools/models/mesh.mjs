/** 모델 조각을 읽고, 옮기고, 줄이고, GLB로 쓰는 도구 */
import { Document, Logger, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, EXTTextureWebP } from '@gltf-transform/extensions';
import { quantize } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { existsSync, readdirSync } from 'node:fs';
import { CACHE } from '../fetch-models.mjs';

await Promise.all([MeshoptSimplifier.ready, MeshoptEncoder.ready]);
MeshoptSimplifier.useExperimentalFeatures = true;
export const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });

/** 원본 하나의 조각들을 월드 좌표로 펼친다: { name, mat, pos, nor, uv, idx } */
const docs = new Map();
export async function load(id) {
  if (docs.has(id)) return docs.get(id);
  const dir = `${CACHE}/${id}`;
  const f = existsSync(`${dir}/${id}.gltf`) ? `${dir}/${id}.gltf` : `${dir}/${readdirSync(dir).find((x) => x.endsWith('.glb'))}`;
  const d = await io.read(f);
  const out = [];
  for (const n of d.getRoot().listNodes()) {
    if (!n.getMesh()) continue;
    const W = n.getWorldMatrix();
    for (const p of n.getMesh().listPrimitives()) {
      const P = p.getAttribute('POSITION'), N = p.getAttribute('NORMAL'), U = p.getAttribute('TEXCOORD_0');
      const c = P.getCount();
      const m = { name: n.getName(), mat: p.getMaterial()?.getName() ?? '', color: p.getMaterial()?.getBaseColorFactor().slice(0, 3), pos: new Float32Array(c * 3), nor: new Float32Array(c * 3), uv: new Float32Array(c * 2), idx: null };
      const v = [];
      for (let i = 0; i < c; i++) { P.getElement(i, v); m.pos.set(v, i * 3); if (N) { N.getElement(i, v); m.nor.set(v.slice(0, 3), i * 3); } if (U) { U.getElement(i, v); m.uv.set(v.slice(0, 2), i * 2); } }
      m.idx = p.getIndices() ? Uint32Array.from(p.getIndices().getArray()) : Uint32Array.from({ length: c }, (_, i) => i);
      if (!N) normals(m, 180);
      out.push(apply(m, W));
    }
  }
  docs.set(id, out);
  return out;
}

export const clone = (m) => ({ ...m, pos: m.pos.slice(), nor: m.nor.slice(), uv: m.uv.slice(), idx: m.idx.slice(), col: m.col?.slice() });
/** 4x4 열 우선 행렬을 적용(법선은 역전치) */
export function apply(m, M) {
  const a = M, det3 = (i, j, k, l) => a[i] * a[l] - a[j] * a[k];
  const n = [det3(5, 6, 9, 10), -det3(4, 6, 8, 10), det3(4, 5, 8, 9), -det3(1, 2, 9, 10), det3(0, 2, 8, 10), -det3(0, 1, 8, 9), det3(1, 2, 5, 6), -det3(0, 2, 4, 6), det3(0, 1, 4, 5)];
  const det = a[0] * n[0] + a[1] * n[1] + a[2] * n[2], sg = det < 0 ? -1 : 1;
  for (let i = 0; i < m.pos.length; i += 3) {
    const [x, y, z] = [m.pos[i], m.pos[i + 1], m.pos[i + 2]], [u, v, w] = [m.nor[i], m.nor[i + 1], m.nor[i + 2]];
    m.pos[i] = a[0] * x + a[4] * y + a[8] * z + a[12]; m.pos[i + 1] = a[1] * x + a[5] * y + a[9] * z + a[13]; m.pos[i + 2] = a[2] * x + a[6] * y + a[10] * z + a[14];
    const p = n[0] * u + n[3] * v + n[6] * w, q = n[1] * u + n[4] * v + n[7] * w, r = n[2] * u + n[5] * v + n[8] * w, l = sg / (Math.hypot(p, q, r) || 1);
    m.nor[i] = p * l; m.nor[i + 1] = q * l; m.nor[i + 2] = r * l;
  }
  if (det < 0) for (let i = 0; i < m.idx.length; i += 3) [m.idx[i], m.idx[i + 1]] = [m.idx[i + 1], m.idx[i]];
  return m;
}
/** 이동 t, 회전 r(도, Y→X→Z 차례), 크기 s */
export function trs({ t = [0, 0, 0], r = [0, 0, 0], s = 1 } = {}) {
  const [x, y, z] = r.map((d) => (d * Math.PI) / 180), S = typeof s === 'number' ? [s, s, s] : s;
  const [cx, sx, cy, sy, cz, sz] = [Math.cos(x), Math.sin(x), Math.cos(y), Math.sin(y), Math.cos(z), Math.sin(z)];
  // R = Ry * Rx * Rz
  const R = [cy * cz + sy * sx * sz, cx * sz, -sy * cz + cy * sx * sz, -cy * sz + sy * sx * cz, cx * cz, sy * sz + cy * sx * cz, sy * cx, -sx, cy * cx];
  return [R[0] * S[0], R[1] * S[0], R[2] * S[0], 0, R[3] * S[1], R[4] * S[1], R[5] * S[1], 0, R[6] * S[2], R[7] * S[2], R[8] * S[2], 0, ...t, 1];
}
export const move = (m, o) => apply(clone(m), trs(o));
export function box(list) {
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
  for (const m of [list].flat()) for (const i of m.idx) for (let k = 0; k < 3; k++) { const v = m.pos[i * 3 + k]; if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v; }
  return { lo, hi, size: hi.map((v, k) => v - lo[k]), mid: hi.map((v, k) => (v + lo[k]) / 2) };
}
export const tris = (l) => [l].flat().reduce((a, m) => a + m.idx.length / 3, 0);
export function merge(list) {
  const n = list.reduce((a, m) => a + m.pos.length / 3, 0), k = list.reduce((a, m) => a + m.idx.length, 0), hc = list.some((m) => m.col);
  const o = { ...list[0], pos: new Float32Array(n * 3), nor: new Float32Array(n * 3), uv: new Float32Array(n * 2), idx: new Uint32Array(k) };
  if (hc) o.col = new Float32Array(n * 3).fill(1);
  let v = 0, i = 0;
  for (const m of list) {
    o.pos.set(m.pos, v * 3); o.nor.set(m.nor, v * 3); o.uv.set(m.uv, v * 2);
    if (m.col) o.col.set(m.col, v * 3);
    for (const q of m.idx) o.idx[i++] = q + v;
    v += m.pos.length / 3;
  }
  return o;
}
/** 쓰지 않는 점을 버린다 */
export function compact(m) {
  const map = new Map(), keep = [];
  const idx = m.idx.map((i) => { let k = map.get(i); if (k === undefined) { k = keep.length; map.set(i, k); keep.push(i); } return k; });
  const pick = (a, s) => { const o = new Float32Array(keep.length * s); keep.forEach((i, k) => { for (let c = 0; c < s; c++) o[k * s + c] = a[i * s + c]; }); return o; };
  return { ...m, pos: pick(m.pos, 3), nor: pick(m.nor, 3), uv: pick(m.uv, 2), col: m.col && pick(m.col, 3), idx };
}
/** 같은 점을 합친다(법선·UV까지 거의 같을 때) */
export function weld(m, { nor = 0.02, uv = 1e-4, pos = 1e-5 } = {}) {
  const H = new Map(), to = new Uint32Array(m.pos.length / 3);
  const q = (v, e) => Math.round(v / e);
  for (let i = 0; i < to.length; i++) {
    const k = [0, 1, 2].map((c) => q(m.pos[i * 3 + c], pos)).join() + '|' + (nor ? [0, 1, 2].map((c) => q(m.nor[i * 3 + c], nor)).join() : '') + '|' + (uv ? [0, 1].map((c) => q(m.uv[i * 2 + c], uv)).join() : '');
    const h = H.get(k);
    if (h === undefined) { H.set(k, i); to[i] = i; } else to[i] = h;
  }
  const idx = [];
  for (let i = 0; i < m.idx.length; i += 3) { const a = to[m.idx[i]], b = to[m.idx[i + 1]], c = to[m.idx[i + 2]]; if (a !== b && b !== c && a !== c) idx.push(a, b, c); }
  return compact({ ...m, idx: Uint32Array.from(idx) });
}
/** 삼각형을 target개까지 줄인다. 모양이 err(비율)보다 어긋나면 그 전에 멈춘다 */
export function simplify(m, target, { err = 0.05, nw = 0.4, uw = 0.6, permissive = true, prune = true } = {}) {
  if (m.idx.length / 3 <= target) return m;
  const w = weld(m);
  const n = w.pos.length / 3, at = new Float32Array(n * 5);
  for (let i = 0; i < n; i++) at.set([w.nor[i * 3], w.nor[i * 3 + 1], w.nor[i * 3 + 2], w.uv[i * 2], w.uv[i * 2 + 1]], i * 5);
  const flags = [...(prune ? ['Prune'] : []), ...(permissive ? ['Permissive'] : [])];
  const [idx] = MeshoptSimplifier.simplifyWithAttributes(w.idx, w.pos, 3, at, 5, [nw, nw, nw, uw, uw], null, Math.round(target) * 3, err, flags);
  return compact({ ...w, idx });
}
/** 각도(도)보다 완만한 면끼리만 부드럽게 잇는 법선을 다시 만든다 */
export function normals(m, deg = 40) {
  const cos = Math.cos((deg * Math.PI) / 180), F = m.idx.length / 3, fn = new Float32Array(F * 3), at = new Map();
  const key = (i) => `${Math.round(m.pos[i * 3] * 1e4)},${Math.round(m.pos[i * 3 + 1] * 1e4)},${Math.round(m.pos[i * 3 + 2] * 1e4)}`;
  for (let f = 0; f < F; f++) {
    const [a, b, c] = [0, 1, 2].map((k) => m.idx[f * 3 + k] * 3), p = m.pos;
    const u = [p[b] - p[a], p[b + 1] - p[a + 1], p[b + 2] - p[a + 2]], v = [p[c] - p[a], p[c + 1] - p[a + 1], p[c + 2] - p[a + 2]];
    const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    fn.set(n, f * 3); // 넓이를 무게로 쓴다
    for (let k = 0; k < 3; k++) { const q = key(m.idx[f * 3 + k]); (at.get(q) ?? at.set(q, []).get(q)).push(f); }
  }
  const N = F * 3, o = { ...m, pos: new Float32Array(N * 3), nor: new Float32Array(N * 3), uv: new Float32Array(N * 2), col: m.col && new Float32Array(N * 3), idx: Uint32Array.from({ length: N }, (_, i) => i) };
  for (let f = 0; f < F; f++) {
    const a = fn.subarray(f * 3, f * 3 + 3), la = Math.hypot(...a) || 1;
    for (let k = 0; k < 3; k++) {
      const i = m.idx[f * 3 + k], s = [0, 0, 0], d = f * 3 + k;
      for (const g of at.get(key(i))) { const b = fn.subarray(g * 3, g * 3 + 3), lb = Math.hypot(...b) || 1; if ((a[0] * b[0] + a[1] * b[1] + a[2] * b[2]) / la / lb >= cos) for (let c = 0; c < 3; c++) s[c] += b[c]; }
      const l = Math.hypot(...s) || 1;
      for (let c = 0; c < 3; c++) { o.pos[d * 3 + c] = m.pos[i * 3 + c]; o.nor[d * 3 + c] = s[c] / l; if (o.col) o.col[d * 3 + c] = m.col[i * 3 + c]; }
      o.uv[d * 2] = m.uv[i * 2]; o.uv[d * 2 + 1] = m.uv[i * 2 + 1];
    }
  }
  const w = weld(o);
  Object.assign(m, w);
  return m;
}
/** 이어진 덩어리로 나눈다 → [{ tri: [면 번호…], lo, hi, mid, size }] */
export function pieces(m) {
  const N = m.pos.length / 3, par = new Int32Array(N);
  for (let i = 0; i < N; i++) par[i] = i;
  const f = (a) => { while (par[a] !== a) a = par[a] = par[par[a]]; return a; };
  const H = new Map();
  for (let i = 0; i < N; i++) { const k = `${Math.round(m.pos[i * 3] * 1e4)},${Math.round(m.pos[i * 3 + 1] * 1e4)},${Math.round(m.pos[i * 3 + 2] * 1e4)}`, h = H.get(k); if (h === undefined) H.set(k, i); else par[f(i)] = f(h); }
  for (let i = 0; i < m.idx.length; i += 3) { par[f(m.idx[i])] = f(m.idx[i + 1]); par[f(m.idx[i + 1])] = f(m.idx[i + 2]); }
  const C = new Map();
  for (let t = 0; t < m.idx.length / 3; t++) {
    const r = f(m.idx[t * 3]);
    let c = C.get(r);
    if (!c) C.set(r, (c = { tri: [], lo: [1e9, 1e9, 1e9], hi: [-1e9, -1e9, -1e9] }));
    c.tri.push(t);
    for (let k = 0; k < 3; k++) for (let a = 0; a < 3; a++) { const v = m.pos[m.idx[t * 3 + k] * 3 + a]; if (v < c.lo[a]) c.lo[a] = v; if (v > c.hi[a]) c.hi[a] = v; }
  }
  return [...C.values()].map((c) => ({ ...c, mid: c.lo.map((v, a) => (v + c.hi[a]) / 2), size: Math.hypot(...c.lo.map((v, a) => c.hi[a] - v)) }));
}
export const subset = (m, faces) => { const idx = new Uint32Array(faces.length * 3); faces.forEach((t, i) => { for (let k = 0; k < 3; k++) idx[i * 3 + k] = m.idx[t * 3 + k]; }); return compact({ ...m, idx }); };

/** 조각 목록을 GLB로 쓴다. part: { name, mat?: 재질 이름(같으면 함께 쓴다), geo, tex?: webp Buffer, ex?: 재질에 붙일 값 } */
export async function writeGlb(file, parts) {
  const d = new Document().setLogger(new Logger(Logger.Verbosity.ERROR));
  d.createExtension(EXTTextureWebP).setRequired(true);
  const buf = d.createBuffer(), sc = d.createScene(), T = new Map(), M = new Map();
  for (const p of parts) {
    const [remap, uniq] = MeshoptEncoder.reorderMesh(p.geo.idx.slice(), true, true);
    const g = { idx: p.geo.idx.map((i) => remap[i]), pos: new Float32Array(uniq * 3), nor: new Float32Array(uniq * 3), uv: new Float32Array(uniq * 2), col: p.geo.col && new Float32Array(uniq * 3) };
    for (let i = 0; i < remap.length; i++) { const k = remap[i]; if (k === 0xffffffff) continue; g.pos.set(p.geo.pos.subarray(i * 3, i * 3 + 3), k * 3); g.nor.set(p.geo.nor.subarray(i * 3, i * 3 + 3), k * 3); g.uv.set(p.geo.uv.subarray(i * 2, i * 2 + 2), k * 2); if (g.col) g.col.set(p.geo.col.subarray(i * 3, i * 3 + 3), k * 3); }
    const acc = (a, t) => d.createAccessor().setType(t).setArray(a).setBuffer(buf);
    const pr = d.createPrimitive().setIndices(acc(uniq < 65536 ? Uint16Array.from(g.idx) : g.idx, 'SCALAR')).setAttribute('POSITION', acc(g.pos, 'VEC3')).setAttribute('NORMAL', acc(g.nor, 'VEC3'));
    if (p.tex) pr.setAttribute('TEXCOORD_0', acc(g.uv, 'VEC2'));
    if (g.col) pr.setAttribute('COLOR_0', acc(g.col, 'VEC3'));
    const mk = p.mat ?? p.name;
    let m = M.get(mk);
    if (!m) {
      m = d.createMaterial(mk).setExtras(p.ex ?? {});
      if (p.color) m.setBaseColorFactor([...p.color, 1]);
      if (p.tex) {
        let t = T.get(p.tex);
        if (!t) T.set(p.tex, (t = d.createTexture(mk).setImage(p.tex).setMimeType('image/webp')));
        m.setBaseColorTexture(t);
      }
      M.set(mk, m);
    }
    sc.addChild(d.createNode(p.name).setMesh(d.createMesh(p.name).addPrimitive(pr.setMaterial(m))));
  }
  // 점의 자릿수를 줄이고 압축한다(게임의 로더가 풀어 쓴다)
  await d.transform(quantize({ quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12, quantizeColor: 8 }));
  d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  await io.write(file, d);
}
