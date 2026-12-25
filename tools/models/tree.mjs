/**
 * 잎이 수만 장인 나무를 가볍게 굽는다.
 * 가까운 잎끼리 묶어 원본 잎을 그대로 렌더링한 "잎 뭉치 그림"을 만들고, 그 그림을 붙인 판을 원래 자리에 세운다.
 */
import sharp from 'sharp';
import { pieces } from './mesh.mjs';

const rng = (a) => () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const norm = (v) => { const l = Math.hypot(...v) || 1; return v.map((x) => x / l); };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

/** 색과 투명도를 읽는다 */
export async function leafTex(diff, alpha, size = 1024) {
  const c = await sharp(diff).resize(size, size).removeAlpha().raw().toBuffer();
  const a = alpha ? await sharp(alpha).resize(size, size).toColourspace('b-w').extractChannel(0).raw().toBuffer() : Buffer.alloc(size * size, 255);
  return { c, a, s: size };
}
/** 점들을 k개로 묶는다(k-평균) */
export function kmeans(P, k, seed = 1, it = 14) {
  const r = rng(seed), C = [P[Math.floor(r() * P.length)]];
  const D = new Float64Array(P.length).fill(1e9);
  while (C.length < k) { // 가장 먼 점부터 고른다
    const c = C[C.length - 1];
    let b = 0, bi = 0;
    P.forEach((p, i) => { const d = (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 + (p[2] - c[2]) ** 2; if (d < D[i]) D[i] = d; const w = D[i] * (0.5 + r() * 0.5); if (w > b) { b = w; bi = i; } });
    C.push(P[bi]);
  }
  let id = new Int32Array(P.length);
  for (let n = 0; n < it; n++) {
    const s = C.map(() => [0, 0, 0, 0]);
    P.forEach((p, i) => { let b = 1e9; C.forEach((c, j) => { const d = (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 + (p[2] - c[2]) ** 2; if (d < b) { b = d; id[i] = j; } }); const q = s[id[i]]; q[0] += p[0]; q[1] += p[1]; q[2] += p[2]; q[3]++; });
    s.forEach((q, j) => q[3] && (C[j] = [q[0] / q[3], q[1] / q[3], q[2] / q[3]]));
  }
  return { C, id };
}

/** 삼각형들을 정사영으로 그린다. layers: [{ m, tri, tex, id }] */
function render(layers, { mid, R, U, F, half, S, light = [0.25, 0.75, 0.6], ink = 0.7 }) {
  const col = new Float32Array(S * S * 3), al = new Float32Array(S * S), z = new Float32Array(S * S).fill(-1e9), who = new Int32Array(S * S).fill(-1);
  const L = norm(light);
  for (const { m, tri, tex, id, tint = [1, 1, 1] } of layers) for (const t of tri) {
    const V = [0, 1, 2].map((k) => { const i = m.idx[t * 3 + k], d = [0, 1, 2].map((c) => m.pos[i * 3 + c] - mid[c]); return { x: (dot(d, R) / half * 0.5 + 0.5) * S, y: (0.5 - dot(d, U) / half * 0.5) * S, z: dot(d, F) / half, u: m.uv[i * 2], v: m.uv[i * 2 + 1], n: [m.nor[i * 3], m.nor[i * 3 + 1], m.nor[i * 3 + 2]] }; });
    const [a, b, c] = V, ar = (b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y);
    if (Math.abs(ar) < 1e-6) continue;
    const x0 = Math.max(0, Math.floor(Math.min(a.x, b.x, c.x))), x1 = Math.min(S - 1, Math.ceil(Math.max(a.x, b.x, c.x))), y0 = Math.max(0, Math.floor(Math.min(a.y, b.y, c.y))), y1 = Math.min(S - 1, Math.ceil(Math.max(a.y, b.y, c.y)));
    let nn = norm([0, 1, 2].map((k) => a.n[k] + b.n[k] + c.n[k]));
    if (dot(nn, F) < 0) nn = nn.map((v) => -v);
    const N = [dot(nn, R), dot(nn, U), dot(nn, F)];
    const li = 0.72 + 0.42 * Math.max(0, dot(N, L));
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      const px = x + 0.5, py = y + 0.5;
      const w1 = ((px - a.x) * (c.y - a.y) - (c.x - a.x) * (py - a.y)) / ar, w2 = ((b.x - a.x) * (py - a.y) - (px - a.x) * (b.y - a.y)) / ar, w0 = 1 - w1 - w2;
      if (w0 < 0 || w1 < 0 || w2 < 0) continue;
      const i = y * S + x, zz = w0 * a.z + w1 * b.z + w2 * c.z;
      if (zz <= z[i]) continue;
      const fr = (v) => v - Math.floor(v);
      const tx = Math.min(tex.s - 1, Math.floor(fr(w0 * a.u + w1 * b.u + w2 * c.u) * tex.s)), ty = Math.min(tex.s - 1, Math.floor(fr(w0 * a.v + w1 * b.v + w2 * c.v) * tex.s)), q = ty * tex.s + tx;
      if (tex.a[q] < 110) continue;
      z[i] = zz; al[i] = 1; who[i] = id;
      const k = li * (0.62 + 0.4 * Math.min(1, Math.max(0, zz * 0.55 + 0.5)));
      for (let e = 0; e < 3; e++) col[i * 3 + e] = (tex.c[q * 3 + e] / 255) * k * tint[e];
    }
  }
  // 펜 선: 잎끼리 겹치는 가장자리와 바깥 윤곽
  const o = col.slice(), oa = al.slice(), W = Math.max(1, Math.round(S / 420));
  if (ink > 0) for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const i = y * S + x;
    let e = 0, near = 0;
    for (let dy = -W; dy <= W; dy++) for (let dx = -W; dx <= W; dx++) {
      if (dx * dx + dy * dy > W * W + 0.5) continue;
      const X = x + dx, Y = y + dy;
      if (X < 0 || Y < 0 || X >= S || Y >= S) continue;
      const j = Y * S + X;
      if (al[i]) { if (al[j] && who[j] !== who[i] && z[j] > z[i] + 0.012) e = 1; } else if (al[j]) near = 1;
    }
    if (al[i] && e) for (let k = 0; k < 3; k++) o[i * 3 + k] *= 1 - ink;
    else if (!al[i] && near) { oa[i] = 1; o.set([0.045, 0.05, 0.03], i * 3); }
  }
  return { c: o, a: oa, S };
}

/**
 * @param o.leaves 잎 메시, o.tex 잎 텍스처, o.twigs/o.twigTex 잔가지(선택)
 * @param o.k 뭉치 수, o.tiles 그림 칸 수(4 또는 9), o.tile 칸 크기(픽셀), o.size 판 크기 배율, o.quads 뭉치마다 판 수
 * @param o.mean 잎의 평균색(0..255), o.min 이보다 잎이 적은 뭉치는 버린다
 */
export async function bakeFoliage(o) {
  const r = rng(o.seed ?? 7);
  const lp = pieces(o.leaves), tp = o.twigs ? pieces(o.twigs).filter((p) => p.size < 1.2) : [];
  const { C, id } = kmeans(lp.map((p) => p.mid), o.k, o.seed ?? 7);
  const G = C.map((mid) => ({ mid, leaf: [], twig: [], r: 0 }));
  lp.forEach((p, i) => { const g = G[id[i]]; g.leaf.push(p); });
  for (const g of G) { const d = g.leaf.map((p) => Math.hypot(...p.mid.map((v, a) => v - g.mid[a]))).sort((a, b) => a - b); g.r = d.length ? d[Math.floor(d.length * 0.9)] + 0.03 : 0; }
  for (const p of tp) { let b = 1e9, bg = null; for (const g of G) { const d = Math.hypot(...p.mid.map((v, a) => v - g.mid[a])); if (d < b) { b = d; bg = g; } } if (bg && b < bg.r) bg.twig.push(p); }
  const ok = G.filter((g) => g.leaf.length >= (o.min ?? 12));
  const lo = [0, 1, 2].map((a) => Math.min(...ok.map((g) => g.mid[a]))), hi = [0, 1, 2].map((a) => Math.max(...ok.map((g) => g.mid[a]))), cen = lo.map((v, a) => (v + hi[a]) / 2);
  cen[1] = lo[1] + (hi[1] - lo[1]) * 0.35;
  // 그림으로 쓸 뭉치: 잎이 넉넉한 것 가운데 서로 다른 것
  const n = o.tiles ?? 4, side = Math.sqrt(n), T = o.tile ?? 512, S = T * 2;
  const med = ok.map((g) => g.leaf.length / g.r ** 2).sort((a, b) => a - b)[Math.floor(ok.length * 0.72)];
  const pick = [...ok].sort((a, b) => Math.abs(a.leaf.length / a.r ** 2 - med) - Math.abs(b.leaf.length / b.r ** 2 - med)).slice(0, n * 3).filter((_, i) => i % 3 === 0);
  const atlas = Buffer.alloc((T * side) ** 2 * 4);
  let sum = [0, 0, 0], cnt = 0;
  const shots = pick.map((g) => {
    const F = norm([g.mid[0] - cen[0], (g.mid[1] - cen[1]) * 0.4, g.mid[2] - cen[2]]), R = norm(cross([0, 1, 0], F)), U = cross(F, R);
    // 곁의 뭉치까지 함께 그려 판 전체를 고르게 채운다
    const half = g.r * (o.fill ?? 1.0);
    const inn = (p) => { const d = p.mid.map((v, a) => v - g.mid[a]); return Math.hypot(dot(d, R), dot(d, U)) < half * 0.93 && Math.abs(dot(d, F)) < half * 1.1; };
    const L = lp.filter(inn), W = tp.filter(inn);
    const im = render([...W.map((p, i) => ({ m: o.twigs, tri: p.tri, tex: o.twigTex, id: 1e6 + i, tint: [0.75, 0.68, 0.6] })), ...L.map((p, i) => ({ m: o.leaves, tri: p.tri, tex: o.tex, id: i }))], { mid: g.mid, R, U, F, half: half * 1.04, S, ink: o.ink ?? 0.6 });
    for (let i = 0; i < S * S; i++) if (im.a[i]) { cnt++; for (let k = 0; k < 3; k++) sum[k] += im.c[i * 3 + k]; }
    return im;
  });
  const mean = sum.map((v) => v / cnt), to = (o.mean ?? mean.map((v) => v * 255)).map((v) => v / 255);
  let cover = 0;
  for (const [q, im] of shots.entries()) {
    // 투명한 곳의 색은 평균색으로 채워 줄일 때 검은 테가 생기지 않게 한다
    const raw = Buffer.alloc(S * S * 4);
    for (let i = 0; i < S * S; i++) {
      const y = 1 - Math.floor(i / S) / S;
      const g = 0.86 + 0.26 * y;
      for (let k = 0; k < 3; k++) { const v = im.a[i] ? (im.c[i * 3 + k] / mean[k]) ** (o.con ?? 1) * to[k] * g : to[k] * 0.55; raw[i * 4 + k] = Math.min(255, Math.round(v * 255)); }
      raw[i * 4 + 3] = im.a[i] ? 255 : 0;
      cover += im.a[i];
    }
    const c = await sharp(raw, { raw: { width: S, height: S, channels: 4 } }).removeAlpha().resize(T, T, { kernel: 'cubic' }).raw().toBuffer();
    const a = await sharp(raw, { raw: { width: S, height: S, channels: 4 } }).extractChannel(3).resize(T, T, { kernel: 'cubic' }).raw().toBuffer();
    const ox = (q % side) * T, oy = Math.floor(q / side) * T;
    for (let y = 0; y < T; y++) for (let x = 0; x < T; x++) { const d = ((oy + y) * T * side + ox + x) * 4, s = y * T + x; atlas[d] = c[s * 3]; atlas[d + 1] = c[s * 3 + 1]; atlas[d + 2] = c[s * 3 + 2]; atlas[d + 3] = a[s]; }
  }
  const tex = await sharp(atlas, { raw: { width: T * side, height: T * side, channels: 4 } }).webp({ quality: o.q ?? 80, alphaQuality: 90, effort: 5 }).toBuffer();
  // 판 세우기
  const pos = [], nor = [], uv = [], col = [], idx = [];
  const R0 = Math.max(...ok.map((g) => Math.hypot(...g.mid.map((v, a) => (v - cen[a]) * (a === 1 ? 1.2 : 1)))));
  for (const g of ok) {
    const out = g.mid.map((v, a) => v - cen[a]);
    const depth = Math.hypot(out[0], out[1] * 1.2, out[2]) / R0; // 0 속, 1 겉
    const h = (g.mid[1] - lo[1]) / Math.max(hi[1] - lo[1], 0.01);
    const ao = Math.min(1.08, 0.55 + 0.32 * depth + 0.24 * h);
    const f0 = norm([out[0], out[1] * 0.35, out[2]].map((v) => v + (r() - 0.5) * 0.5));
    for (let q = 0; q < (o.quads ?? 2); q++) {
      const a = q * (Math.PI / (o.quads ?? 2)) + (r() - 0.5) * 0.5;
      const F = norm([f0[0] * Math.cos(a) - f0[2] * Math.sin(a), f0[1] + (r() - 0.5) * 0.3, f0[0] * Math.sin(a) + f0[2] * Math.cos(a)]);
      let R = norm(cross([0, 1, 0], F)), U = cross(F, R);
      const roll = (r() - 0.5) * 0.9, [cr, sr] = [Math.cos(roll), Math.sin(roll)];
      [R, U] = [R.map((v, k) => v * cr + U[k] * sr), U.map((v, k) => v * cr - R[k] * sr)];
      const s = Math.min(Math.max(g.r, o.rmin ?? 0.2), o.rmax ?? 9) * (o.size ?? 1.15) * (0.92 + r() * 0.22), t = Math.floor(r() * pick.length), fl = r() < 0.5;
      const b = pos.length / 3, u0 = (t % side) / side, v0 = Math.floor(t / side) / side, e = 1 / side;
      for (const [x, y] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
        const p = g.mid.map((v, k) => v + (R[k] * x + U[k] * y) * s);
        // 법선은 나무 가운데에서 바깥으로: 잎 하나하나가 아니라 덩어리로 빛을 받는다
        const nn = norm(p.map((v, k) => (v - cen[k]) * (k === 1 ? 1.1 : 1)));
        pos.push(...p); nor.push(...norm([nn[0], nn[1] + 0.25, nn[2]])); col.push(ao, ao, ao);
        uv.push(u0 + (((fl ? -x : x) * 0.5 + 0.5) * 0.985 + 0.0075) * e, v0 + ((0.5 - y * 0.5) * 0.985 + 0.0075) * e);
      }
      idx.push(b, b + 1, b + 2, b, b + 2, b + 3);
    }
  }
  return { geo: { name: 'leaf', mat: 'leaf', pos: Float32Array.from(pos), nor: Float32Array.from(nor), uv: Float32Array.from(uv), col: Float32Array.from(col), idx: Uint32Array.from(idx) }, tex, cover: cover / (S * S * shots.length), clusters: ok.length };
}
