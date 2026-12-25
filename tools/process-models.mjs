/**
 * 받아 둔 원본(tools/fetch-models.mjs)을 게임용으로 바꾼다.
 * 모양을 줄이고, 텍스처를 그림체에 맞춰 다시 칠하고, 조각을 조립해 public/models/*.glb로 묶는다.
 *   node tools/process-models.mjs             전부
 *   node tools/process-models.mjs lamp rocks  이름을 적은 것만
 * 출처와 라이선스는 docs/ASSETS.md에 있다.
 */
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, statSync, writeFileSync } from 'node:fs';
import { CACHE } from './fetch-models.mjs';
import sharp from 'sharp';
import { apply, box, clone, load, merge, move, normals, pieces, simplify, subset, tris, trs, writeGlb } from './models/mesh.mjs';
import { paint, uvMask } from './models/paint.mjs';
import { bakeFoliage, leafTex } from './models/tree.mjs';

const OUT = 'public/models';
/** 원본 텍스처 한 벌의 경로. base는 파일 이름의 앞부분 */
const src = (id, base = id) => {
  const f = (k) => [`${CACHE}/${id}/textures/${base}_${k}_1k.jpg`].find((p) => existsSync(p)) ?? null;
  return { diff: f('diff'), nor: f('nor_gl'), arm: f('arm') };
};
const tex = (id, base, o) => paint({ ...src(id, base), ...o });
/** 원본에서 이름(그리고 재질)이 맞는 조각을 꺼낸다 */
const get = async (id, name = '', mat = '') => {
  const r = (await load(id)).filter((m) => new RegExp(name).test(m.name) && new RegExp(mat).test(m.mat));
  if (!r.length) throw new Error(`조각이 없습니다: ${id} ${name} ${mat}`);
  return r.map(clone);
};
/** 바닥 가운데가 원점이 되게 옮긴다 */
const ground = (list, o = {}) => {
  const b = box(o.by ?? list), t = [-b.mid[0], -b.lo[1], -b.mid[2]];
  return list.map((m) => apply(apply(m, trs({ t })), trs({ r: o.r, s: o.s, t: o.t })));
};
/** 점마다 자리를 바꾼다 */
const bend = (m, f) => {
  for (let i = 0; i < m.pos.length; i += 3) m.pos.set(f(m.pos[i], m.pos[i + 1], m.pos[i + 2]), i);
  return m;
};
const cut = (m, keep) => {
  const f = [];
  for (let t = 0; t < m.idx.length / 3; t++) {
    const c = [0, 0, 0];
    for (let k = 0; k < 3; k++) for (let a = 0; a < 3; a++) c[a] += m.pos[m.idx[t * 3 + k] * 3 + a] / 3;
    if (keep(...c)) f.push(t);
  }
  return subset(m, f);
};

// ───────── 배관 조립 ─────────
/** 모듈의 들머리와 날머리: [자리, 흐르는 방향] */
const PORT = {
  '01': [[0.4, -0.954, -0.025], [0, 1, 0], [0.4, -0.096, -0.025], [0, 1, 0]],
  '02': [[-0.6, -1.002, -0.025], [0, 1, 0], [-0.6, 0.952, -0.025], [0, 1, 0]],
  '03': [[-0.012, -0.995, -0.025], [0, 1, 0], [-0.404, 0.319, -0.025], [0, 1, 0]],
  '04': [[-0.397, 0.588, -0.025], [1, 0, 0], [-0.076, 0.929, -0.025], [0, 1, 0]],
  '06': [[0.4, -0.004, -0.025], [0, 1, 0], [0.4, 0.354, -0.025], [0, 1, 0]],
  '08': [[-0.3, -0.914, -0.025], [0, 1, 0], [-0.3, -0.535, -0.025], [0, 1, 0]],
};
const X = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
/**
 * 흐르는 방향을 따라 모듈을 이어 붙인다.
 * steps: [모듈, 돌리기(도), 길이 배율]. 돌리기는 흐르는 축 둘레의 회전으로, 굽은 관이 꺾이는 쪽을 정한다
 */
async function pipeline(p, d, n, s, steps) {
  const out = [];
  for (const [id, roll = 0, len = 1] of steps) {
    const [m] = await get('modular_industrial_pipes_01', `pipe${id}$`);
    const [a, ad, b, bd] = PORT[id].map((v) => [...v]);
    if (len !== 1) { bend(m, (x, y, z) => [x, a[1] + (y - a[1]) * len, z]); b[1] = a[1] + (b[1] - a[1]) * len; }
    const r = (roll * Math.PI) / 180, side = X(d, n);
    n = n.map((v, k) => v * Math.cos(r) + side[k] * Math.sin(r));
    // 모듈의 (흐름, z, 흐름×z) 축을 세계의 (d, n, d×n)으로 옮긴다
    const L = [ad, [0, 0, 1], X(ad, [0, 0, 1])], W = [d, n, X(d, n)];
    const R = (v) => [0, 1, 2].map((i) => [0, 1, 2].reduce((q, k) => q + W[k][i] * (L[k][0] * v[0] + L[k][1] * v[1] + L[k][2] * v[2]), 0));
    const c = [R([1, 0, 0]), R([0, 1, 0]), R([0, 0, 1])].map((v) => v.map((q) => q * s)), o = R(a).map((v, i) => p[i] - v * s);
    out.push(apply(m, [...c[0], 0, ...c[1], 0, ...c[2], 0, ...o, 1]));
    p = R(b).map((v, i) => v * s + o[i]);
    d = R(bd);
  }
  return out;
}

const RECIPE = {
  /** 가스등: 몸체와 불이 켜지는 유리 */
  async lamp() {
    const [body] = await get('street_lamp_01', '', '^street_lamp_01$'), [glass] = await get('street_lamp_01', '', '_glass$');
    const brass = pieces(body).filter((p) => (p.lo[1] > 3.0 && !(p.lo[1] > 3.5 && p.hi[1] < 3.68)) || (p.size < 0.3 && p.lo[1] > 2.5));
    const on = uvMask(subset(body, brass.flatMap((p) => p.tri)), 1024);
    // 가로대와 기둥 고리도 황동으로
    const ring = uvMask(cut(body, (x, y) => (y > 2.6 && y < 2.82 && Math.abs(x) > 0.07) || (y > 2.92 && y < 3.02) || (y > 0.7 && y < 0.8)), 1024);
    return [
      { name: 'body', geo: simplify(body, 2300, { err: 0.02 }), tex: await tex('street_lamp_01', undefined, { size: 512, use: body, mean: [64, 62, 68], con: 0.7, metal: 0.55, brush: 2, zones: [{ w: on.map((v, i) => Math.max(v, ring[i])), to: [196, 146, 60], con: 0.6, metal: 0.95 }] }) },
      { name: 'glow', geo: simplify(glass, 60, { err: 0.05 }) },
    ];
  },
  /** 배관: 굽은 큰 관(a), 바닥에 누운 관(b), 탑을 타고 오르는 관(c) */
  async pipes() {
    const all = await get('modular_industrial_pipes_01');
    const t = await tex('modular_industrial_pipes_01', 'modular_industrial_pipes_01_group02', {
      size: 1024, use: all, metal: true, mean: [126, 88, 54], con: 0.62, ao: 0.4, ink: 0.45,
      zones: [{ w: (r, g, b) => (b - r) * 9 + 0.35, to: [168, 118, 62], con: 0.75, metal: 0.85 }, { w: (r, g, b) => (r - g - 0.2) * 12, to: [158, 56, 42], metal: 0.25 }],
    });
    const wood = await woodParts();
    const sleeper = (x, w) => move(wood.plank(0), { s: [w / 2.24, 4.2, 1.7], t: [x, 0.1, 0], r: [0, 90, 0] });
    const a = merge(await pipeline([-3.5, -0.5, 0], [0, 1, 0], [0, 0, -1], 3.9, [['01', 0, 0.3], ['04'], ['01', 0, 0.75], ['04', 180], ['08'], ['04', 180], ['01', 0, 0.8]]));
    const b = merge(await pipeline([-2.8, 0.5, 0], [1, 0, 0], [0, 0, 1], 3.4, [['01', 0, 0.75], ['08', -90], ['01', 0, 0.75]]));
    const c = merge(await pipeline([0, 0, 0], [0, 1, 0], [0, 0, 1], 2.5, [['02'], ['02'], ['08'], ['02'], ['01', 0, 0.55]]));
    return [
      { name: 'a', mat: 'pipe', geo: simplify(a, 3000, { err: 0.01 }), tex: t },
      { name: 'b', mat: 'pipe', geo: simplify(b, 2000, { err: 0.01 }), tex: t },
      { name: 'c', mat: 'pipe', geo: simplify(c, 2600, { err: 0.006 }), tex: t },
      { name: 'sleeper', mat: 'plank', geo: simplify(merge([sleeper(-1.7, 1.3), sleeper(1.7, 1.3)]), 260), tex: wood.planks },
    ];
  },
  /** 울타리와 이정표: 나무 부두의 기둥과 널을 잘라 쓴다 */
  async wood() {
    const w = await woodParts();
    const post = (i, x, h = 1.25, y = 0, s = 1.05) => move(w.pole(i, h + 0.4), { s: [s, 1, s], t: [x, h + y, 0] });
    const rail = (i, y, z, r, l = 2.85) => move(w.plank(i), { s: [l / 2.4, 1.5, 0.75], r: [90, 0, 0], t: [0, y, z] }) && bend(move(w.plank(i), { s: [l / 2.4, 1.5, 0.75], r: [90, 0, 0] }), (x, a, b) => [x, a + y + x * r, b + z]);
    const fence = { pole: merge([post(1, -1.3), post(2, 1.3, 1.18)]), plank: merge([rail(1, 0.86, 0.15, 0.02), rail(3, 0.44, 0.15, -0.025)]) };
    // 널의 한쪽 끝을 뾰족하게 모아 화살표로 만든다
    const arrow = (i, len, y, s, tilt, z) => bend(move(w.plank(i), { s: [len / 2.4, 1.6, 1.35], r: [90, 0, 0] }), (x, a, b) => {
      const e = len / 2, k = Math.min(1, Math.max(0, (x - (e - 0.24)) / 0.22));
      const v = a * (1 - k * 0.93), u = x + 0.32;
      return [s * (u * Math.cos(tilt) - v * Math.sin(tilt)), y + u * Math.sin(tilt) + v * Math.cos(tilt), b + z];
    });
    const flip = (m) => { for (let i = 0; i < m.idx.length; i += 3) [m.idx[i], m.idx[i + 1]] = [m.idx[i + 1], m.idx[i]]; for (let i = 0; i < m.nor.length; i++) if (i % 3 === 0) m.nor[i] *= -1; return m; };
    const sign = { pole: post(0, 0, 2.25, 0, 0.95), plank: merge([normals(arrow(4, 1.75, 1.95, 1, 0.04, 0.14), 45), normals(flip(arrow(5, 1.55, 1.48, -1, 0.05, 0.14)), 45)]) };
    return [
      { name: 'fence_post', mat: 'pole', geo: simplify(fence.pole, 420), tex: w.poles },
      { name: 'fence_rail', mat: 'plank', geo: simplify(fence.plank, 420), tex: w.planks },
      { name: 'sign_post', mat: 'pole', geo: simplify(sign.pole, 260), tex: w.poles },
      { name: 'sign_board', mat: 'plank', geo: simplify(sign.plank, 460), tex: w.planks },
    ];
  },
  /** 나무 상자 두 가지와 술통 */
  async crates() {
    const a = await get('wooden_crate_01'), b = await get('wooden_crate_02');
    const A = merge(a), B = merge(b);
    const [ba] = [await get('wine_barrel_01')], C = merge(ba);
    const wood = { mean: [150, 100, 56], con: 0.95, sat: 0.95 };
    return [
      { name: 'crate_a', mat: 'crate_a', geo: simplify(ground([A], { s: 1.5 })[0], 1000, { err: 0.02 }), tex: await tex('wooden_crate_01', undefined, { size: 512, use: A, ...wood }) },
      { name: 'crate_b', mat: 'crate_b', geo: simplify(ground([B], { s: 1.25, r: [0, 90, 0] })[0], 1200, { err: 0.02 }), tex: await tex('wooden_crate_02', undefined, { size: 512, use: B, ...wood, mean: [138, 90, 50], erase: [[0.015, 0.71, 0.15, 0.84, 0, -0.13], [0.235, 0.71, 0.37, 0.84, 0, -0.13]] }) },
      { name: 'barrel', mat: 'barrel', geo: simplify(ground([C], { s: 1.06 })[0], 1100, { err: 0.12 }), tex: await tex('wine_barrel_01', undefined, { size: 512, use: C, metal: true, mean: [136, 90, 52] }) },
    ];
  },
  /** 보물상자: 몸통과 여닫는 뚜껑(경첩이 원점) */
  async chest() {
    const s = 1.1, all = await get('treasure_chest');
    const low = merge([await get('treasure_chest', 'bottom'), await get('treasure_chest', 'handle')].flat()), lid = merge(await get('treasure_chest', 'lid|lock'));
    const t = await tex('treasure_chest', undefined, { size: 1024, use: all, metal: true, mean: [128, 82, 50], con: 0.9, zones: [{ w: (r, g, b, m) => m, to: [198, 150, 66], con: 0.75, metal: 0.95 }] });
    return [
      { name: 'base', mat: 'chest', geo: simplify(move(low, { s }), 2400, { err: 0.02 }), tex: t },
      { name: 'lid', mat: 'chest', geo: simplify(move(move(lid, { t: [0, -0.42, 0.25] }), { s }), 2200, { err: 0.02 }), tex: t },
    ];
  },
  /** 이끼 낀 바위 여섯 가지. 지름이 약 1.6m가 되게 맞춘다 */
  async rocks() {
    const all = await get('rock_moss_set_01');
    const t = await tex('rock_moss_set_01', undefined, { size: 1024, use: all, mean: [150, 138, 112], con: 1.15, sat: 0.7, brush: 3, ink: 0.5, edge: 0.7 });
    return all.map((m, i) => {
      const b = box(m), s = 1.7 / Math.max(b.size[0], b.size[2]);
      return { name: `r${i + 1}`, mat: 'rock', geo: simplify(ground([m], { s, t: [0, -0.16, 0] })[0], 460, { err: 0.06, uw: 0.3 }), tex: t, ex: { dens: 4, line: 3 } };
    });
  },
  /** 반쯤 묻힌 거대한 회중시계 두 점. 가운데 높이 1.5m, 반지름 2.7m. 이야기에 맞춰 모두 11시 47분에 멈춰 있다 */
  async watch() {
    const out = [];
    const brass = { w: (r, g, bb, m) => m, to: [186, 138, 66], con: 0.8, metal: 0.95 };
    for (const [name, id, use, body, hands, look, n] of [
      ['a', 'pocket_watch', '^pocket_watch$', '_frame', '_hand', { mean: [222, 208, 174], con: 0.9, ink: 0.4, erase: [[0.2, 0.125, 0.3, 0.178]], flat: [0.248, 0.25, 0.2] }, 2400],
      ['b', 'vintage_pocket_watch', 'watch(_hands)?$', '^vintage_pocket_watch$', '_hand$', { mean: [214, 200, 168], con: 0.9, ink: 0.7, edge: 0.8, erase: [[0.632, 0.63, 0.683, 0.775, 0.694, 'mirror'], [0.16, 0.14, 0.43, 0.46]] }, 2800],
    ]) {
      const all = await get(id, '', use), c = box(all.filter((m) => new RegExp(body).test(m.name)));
      const mid = [c.mid[0], c.lo[1] + c.size[0] / 2, c.mid[2]], s = 2.7 / (c.size[0] / 2);
      const parts = all.map((m) => {
        if (!new RegExp(hands).test(m.name)) return m;
        // 바늘은 색만 있는 재질이라 그림의 짙은 띠에 붙인다
        if (/_hands$/.test(m.mat)) for (let i = 0; i < m.uv.length; i += 2) m.uv.set([0.862, 0.2], i);
        // 축에서 가장 먼 점이 바늘 끝이다. 거기서 지금 각도를 재고 알맞은 시각까지 돌린다
        let far = 0, now = 0;
        for (let i = 0; i < m.pos.length; i += 3) { const x = m.pos[i] - mid[0], y = m.pos[i + 1] - mid[1], d = Math.hypot(x, y); if (d > far) { far = d; now = (Math.atan2(x, y) * 180) / Math.PI; } }
        const to = /hour/.test(m.name) ? 353.5 : /minute/.test(m.name) ? 282 : 48;
        return move(move(m, { t: mid.map((v) => -v) }), { r: [0, 0, now - to], t: mid });
      });
      const geo = merge(parts.map((m) => move(move(m, { t: mid.map((v) => -v) }), { s, t: [0, 1.5, 0] })));
      out.push({ name, mat: 'watch_' + name, geo: simplify(geo, n, { err: 0.01 }), tex: await tex(id, undefined, { size: 1024, use: geo, brush: 1.2, metal: true, zones: [brass], ...look }), ex: { dens: 3, line: 3 } });
    }
    return out;
  },
  /** 쉼표 등의 돌 받침과 매달린 등(고리가 원점), 등유리 */
  async rest() {
    const pit = ground(await get('stone_fire_pit'), { s: 1.22 })[0], [lan] = await get('Lantern_01', '', '_brass$'), [gl] = await get('Lantern_01', '', '_glass$');
    const up = { t: [0, -0.288, 0] }, s = 2.1;
    return [
      { name: 'pit', geo: simplify(pit, 1100, { err: 0.03 }), tex: await tex('stone_fire_pit', undefined, { size: 512, use: pit, mean: [150, 140, 122], con: 1.1, sat: 0.6 }) },
      { name: 'lantern', geo: simplify(move(move(lan, up), { s }), 1700, { err: 0.03 }), tex: await tex('Lantern_01', 'Lantern_01_brass', { size: 512, use: lan, mean: [176, 130, 62], con: 0.7, metal: 0.9, ink: 0.5 }) },
      { name: 'glow', geo: simplify(move(move(gl, up), { s }), 160, { err: 0.05 }) },
    ];
  },
  /** 결정 무리 다섯 가지. 색은 게임에서 입힌다. 높이 2.9m */
  async crystals() {
    const ids = ['nyCeR6poJX', 'WzWPKHFMkL', 'dxCmHfpqc5', '3saqXqoOti', 'Wj8Qjq38T8'];
    return Promise.all(ids.map(async (id, i) => {
      const m = merge(await get('pp_' + id)), b = box(m), s = 2.9 / b.size[1];
      return { name: `c${i + 1}`, mat: 'crystal', geo: move(m, { s, t: [-b.mid[0] * s, -0.1, -b.mid[2] * s] }), ex: { hatch: 0.6, metal: 0.35, glow: 0.3 } };
    }));
  },
  /** 나무 세 그루: 줄기는 줄이고, 잎은 뭉치째 구운 그림을 붙인 판으로 바꾼다 */
  tree_a: () => tree('island_tree_01', 'branches', { k: 230, scale: 1.05, mean: [110, 132, 62], bark: [140, 114, 84], seed: 3 }),
  tree_b: () => tree('island_tree_02', 'branches', { k: 190, scale: 1.4, mean: [126, 138, 60], bark: [146, 118, 86], seed: 5 }),
  tree_c: () => tree('tree_small_02', 'branch', { k: 150, scale: 1, mean: [96, 126, 72], bark: [148, 122, 94], seed: 9 }),
  /**
   * 시계탑. 기단과 정문은 성채 조각, 몸통과 종루는 공장 벽의 아치창, 비계는 비상계단을 조립하고 지붕에는 슬레이트를 얹는다.
   * 정문은 +z. 문자판(높이 27.7m, 앞면 5.42m)과 바늘, 톱니는 게임에서 붙인다
   */
  async tower() {
    const bag = {};
    const key = (m) => (/wall_1/.test(m) ? 'wall' : /fort_01_trim/.test(m) ? 'trim' : /brick/.test(m) ? 'block' : /facade_trim/.test(m) ? 'mould' : /glass/.test(m) ? 'dark' : /windows/.test(m) ? 'bars' : m);
    const add = (l, k) => { for (const m of [l].flat()) (bag[k ?? key(m.mat)] ??= []).push(m); };
    const place = (l, o) => l.map((m) => move(m, o));
    // 기단: 모서리 넷, 옆과 뒤의 성벽, 앞의 아치문
    const S = 0.75, W = 13.57 / 2, lite = (l, n) => l.map((m) => simplify(m, n, { err: 0.01 }));
    const corner = lite(await fort('wall_thin_corner_02', { s: S }), 330), wall = lite(await fort('wall_thin_straight_04', { s: S }), 330), gate = lite(await fort('wall_thin_gate_01', { s: S }), 620);
    for (let k = 0; k < 4; k++) {
      const r = [0, 90 * k, 0];
      add(place(place(corner, { t: [-(W - 2.0), 0, W - 2.0] }), { r }));
      add(place(place(k === 1 ? gate : wall, { t: [-(W - 0.956), 0, 0] }), { r }));
    }
    add(slab(W - 0.9, 5.24, true, 4), 'wall');
    // 몸통: 한 면에 두 칸씩 네 층. 둘째와 넷째 층에 아치창
    const H = 4.3, q = H / 3, plain = lite(await facade(['wall_standard_standard_01']), 2), arch = lite(await facade(['wall_window_tall_small_05', 'window_tall_small_05']), 200), pier = lite(await facade(['wall_pier_standard_01']), 24);
    const big = lite(await facade(['wall_window_tall_large_04']), 260);
    const face = (l, o) => { for (let k = 0; k < 4; k++) add(place(place(l, o), { r: [0, 90 * k, 0] })); };
    for (let f = 0; f < 4; f++) {
      const y = 5.2 + f * H;
      for (const x of [-H / 2, H / 2]) face(f % 2 ? arch : plain, { s: q, t: [x, y, H] });
      for (const x of [-1, 1]) face(pier, { s: [1.45 / 0.3, q, 0.35 / 0.08], t: [x * (H + 0.35 - 0.725), y, H] });
    }
    // 가로 띠: 바깥으로 갈수록 넓어지게 밀어 네 모서리를 맞물린다
    const band = async (name, half, y, h, d, n = 40) => {
      const l = await facade([name]), b = box(l);
      face(l.map((m) => {
        for (let i = 0; i < m.uv.length; i += 2) m.uv[i] *= half / 2.6;
        return simplify(normals(bend(m, (x, v, z) => { const k = (z - b.lo[2]) / b.size[2]; return [(x / b.size[0]) * 2 * (half + k * d), y + ((v - b.lo[1]) / b.size[1]) * h, half + k * d]; }), 30), n, { err: 0.02 });
      }), {});
    };
    await band('cornice01_standard_standard_01', H, 13.6, 0.55, 0.6);
    await band('crown_standard_standard_01', H - 0.02, 21.5, 1.5, 1.25);
    add(slab(5.52, 23.0, false), 'mould');
    // 시계층
    for (const x of [-2.65, 2.65]) for (const y of [23, 27.65]) face(plain, { s: [5.3 / 3, 4.65 / 3, 1], t: [x, y, 5.3] });
    await band('crown_standard_standard_01', 5.28, 31.5, 1.5, 0.85);
    add(slab(6.1, 32.98, true), 'mould');
    // 종루: 한 면에 아치 둘. 안쪽 면도 세운다
    const B = 5.0, inner = big.map((m) => move(m, { s: [1, 1, -1] }));
    for (const x of [-B / 2, B / 2]) {
      face(big, { s: B / 3, t: [x, 33, B] });
      face(inner, { s: [B / 3, B / 3, 0.05], t: [x, 33, B - 0.5] });
    }
    for (const x of [-1, 1]) face(pier, { s: [1.0 / 0.3, B / 3, 0.25 / 0.08], t: [x * (B + 0.25 - 0.5), 33, B] });
    add(slab(B, 38, false), 'mould');
    await band('crown_standard_standard_01', B - 0.02, 37.7, 1.5, 1.0);
    // 지붕과 네 귀의 작은 뾰족지붕
    add(slab(6.35, 39.15, false), 'mould');
    add(skirt([[6.35, 39.15], [5.4, 40.1], [0.12, 48.8]], 3.2), 'slate');
    for (const [x, z] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
      add(place(skirt([[0.95, 39.1], [0.95, 40.6]], 3), { t: [x * 5.3, 0, z * 5.3] }), 'block');
      add(place(skirt([[1.2, 40.6], [0.03, 43.6]], 3.2), { t: [x * 5.3, 0, z * 5.3] }), 'slate');
      add(place([slab(1.2, 40.6, false)], { t: [x * 5.3, 0, z * 5.3] }), 'mould');
    }
    // 오른쪽 벽의 철제 비계: 발판 셋, 난간, 계단, 사다리
    const esc = async (n, t) => simplify(merge(await get('modular_fire_escape', n)), t, { err: 0.006, permissive: true });
    const plat = await esc('platform_middle', 420), rail = await esc('railing_middle', 420), step = await esc('_stairs', 900), lad = await esc('ladder_bottom', 330);
    const iron = (m, y) => { const c = move(m, { s: 1.1, t: [0, y, 0] }); return apply(c, trs({ r: [0, 90, 0], t: [H + 0.9, 0, 0] })); };
    for (const [i, y] of [11.3, 15.71, 20.12].entries()) {
      add(iron(plat, y - 4.12 * 1.1), 'iron_b');
      add(iron(rail, y - 5.12 * 1.1), 'iron_a');
      if (i) add(iron(step, y - 4.41 + 0.9 * 1.1), 'iron_a');
    }
    add(apply(move(lad, { s: 1.1, t: [-3.87 * 1.1, 5.24 + 2.14 * 1.1, -0.6 * 1.1] }), trs({ r: [0, 90, 0], t: [H + 1.62, 0, 1.2] })), 'iron_a');
    // 문 뒤의 어둠
    add(quad([[-1.6, 0, 4.95], [1.6, 0, 4.95], [1.6, 4.4, 4.95], [-1.6, 4.4, 4.95]]), 'dark');
    for (const m of bag.dark) m.col = new Float32Array(m.pos.length).map((_, i) => [0.012, 0.012, 0.018][i % 3]);
    // 문: 틀과 경첩이 원점인 문짝 둘
    const D = 1.36, dt = await tex('large_castle_door', undefined, { size: 512, use: await get('large_castle_door'), mean: [122, 86, 56], con: 0.95, sat: 0.9, metal: true });
    const leaf = async (n, x) => simplify(move(move(merge(await get('large_castle_door', n)), { t: [x, 0, 0] }), { s: D }), 1000, { err: 0.02 });
    const stone = { size: 1024, brush: 3, sat: 0.75, ink: 0.7 };
    const T = {
      wall: await tex(FORT, `${FORT}_wall`, { ...stone, mean: [166, 148, 116], con: 1.05 }),
      trim: await tex(FORT, `${FORT}_trim`, { ...stone, mean: [176, 160, 128], con: 1.0 }),
      block: await tex('tex_large_sandstone_blocks_01', 'large_sandstone_blocks_01', { ...stone, mean: [206, 186, 148], con: 0.62, ao: 0.5 }),
      mould: await tex(FAC, `${FAC}_trim_01`, { size: 512, mean: [170, 152, 120], sat: 0.6, con: 1.1 }),
      bars: await tex(FAC, `${FAC}_windows`, { size: 512, use: bag.bars, mean: [152, 116, 64], con: 0.6, metal: 0.8 }),
      slate: await tex('tex_roof_slates_03', 'roof_slates_03', { size: 512, mean: [92, 124, 112], con: 1.15, sat: 0.6 }),
      iron_a: await tex('modular_fire_escape', 'modular_fire_escape_01', { size: 256, mean: [84, 80, 84], con: 0.7, metal: 0.5 }),
      iron_b: await tex('modular_fire_escape', 'modular_fire_escape_02', { size: 256, mean: [84, 80, 84], con: 0.7, metal: 0.5 }),
    };
    const ex = { wall: { dens: 1.8, line: 3 }, trim: { dens: 1.8, line: 3 }, block: { dens: 1.5, line: 3 }, mould: { dens: 1.8, line: 3 }, bars: { line: 0 }, slate: { dens: 2, line: 3 }, dark: { line: 0, hatch: 0, metal: 0 }, iron_a: { line: 1.4 }, iron_b: { line: 1.4 } };
    return [
      ...Object.entries(bag).map(([k, l]) => ({ name: k, geo: merge(l), tex: T[k], ex: ex[k] })),
      { name: 'door_frame', mat: 'door', geo: simplify(move(move(merge(await get('large_castle_door', 'frame')), { t: [0.045, 0, 0] }), { s: D }), 300, { err: 0.02 }), tex: dt },
      { name: 'door_l', mat: 'door', geo: await leaf('left', 0.93), tex: dt },
      { name: 'door_r', mat: 'door', geo: await leaf('right', -0.84), tex: dt },
    ];
  },
  /** 종루 무대: 둥근 탑의 꼭대기(가운데 기둥은 빼고 카메라 쪽 이빨은 낮춘다. 빈 가운데는 게임의 바닥 문양이 덮는다), 돌기둥, 종틀의 통나무 */
  async belfry() {
    const s = 2.1, all = ground(await get(FORT, 'tower_round$')), top = 11.485;
    const at = (m) => move(m, { t: [0, -top, 0] });
    const parts = all.map((m) => bend(cut(at(m), (x, y, z) => Math.hypot(x, z) > 2), (x, y, z) => [x * s, y > 0.02 && z * s > 3 ? 0.02 + (y - 0.02) * 0.12 : y > 0 ? y * 1.35 : y * 1.6, z * s]));
    const wall = parts.find((m) => /wall_1/.test(m.mat)), trim = parts.find((m) => /trim/.test(m.mat));
    const block = await fort('wall_walkway_corner_02', { s: [0.62, 1.04, 0.62] });
    const [pole] = await get('modular_wooden_pier', 'section_05', 'poles'), P = pieces(pole).filter((p) => p.size > 2).sort((a, b) => b.size - a.size).map((p) => subset(pole, p.tri));
    // 세운 통나무를 x축으로 눕히고 길이와 굵기를 맞춘다(축을 맞바꾸면 면이 뒤집히므로 하나를 거꾸로 잡는다)
    const log = (i, len, r) => {
      const b = box(P[i]), k = Math.max(...b.size), a = b.size.indexOf(k), [p, q] = [0, 1, 2].filter((c) => c !== a), f = a === 1 ? -1 : 1;
      return simplify(normals(bend(clone(P[i]), (...v) => { v = v.map((c, n) => c - b.mid[n]); return [(v[a] / k) * len, v[p] * (r / 0.11), v[q] * (r / 0.11) * f]; }), 60), 260);
    };
    const st = { size: 1024, brush: 3, sat: 0.75, ink: 0.7 };
    const tw = await tex(FORT, `${FORT}_wall`, { ...st, mean: [166, 148, 116] }), tt = await tex(FORT, `${FORT}_trim`, { ...st, mean: [176, 160, 128] }), lt = await tex('modular_wooden_pier', 'modular_wooden_pier_poles', { size: 512, mean: [138, 106, 70], sat: 0.7, con: 0.9 });
    const e = { dens: 1.8, line: 3 };
    return [
      { name: 'wall', mat: 'wall', geo: simplify(normals(wall, 40), 700, { err: 0.01 }), tex: tw, ex: e },
      { name: 'top', mat: 'trim', geo: simplify(normals(trim, 35), 2600, { err: 0.004 }), tex: tt, ex: e },
      { name: 'pillar_wall', mat: 'wall', geo: simplify(block.find((m) => /wall_1/.test(m.mat)), 60), tex: tw, ex: e },
      { name: 'pillar_top', mat: 'trim', geo: simplify(block.find((m) => /trim/.test(m.mat)), 160), tex: tt, ex: e },
      { name: 'beam_a', mat: 'log', geo: log(0, 24, 0.62), tex: lt, ex: { dens: 3, line: 3 } },
      { name: 'beam_b', mat: 'log', geo: log(1, 14, 0.6), tex: lt, ex: { dens: 3, line: 3 } },
    ];
  },
  /** 톱니와 큰 황동 판에 삼면으로 입히는 금속 무늬. GLB가 아니라 그림 한 장이다 */
  async metal() {
    const b = await paint({ ...src('tex_metal_plate_02', 'metal_plate_02'), size: 1024, mean: [150, 146, 140], con: 0.9, sat: 0, ink: 0.6, edge: 0.7, ao: 0.4 });
    writeFileSync(`${OUT}/metal.webp`, await sharp(b).removeAlpha().webp({ quality: 84 }).toBuffer());
    return null;
  },
};

// ───────── 건물 조립 ─────────
/** 네모 판. p는 네 꼭짓점(바깥에서 보아 반시계), 무늬 한 장이 u미터 */
function quad(p, u = 3) {
  const e = (a, b) => [0, 1, 2].map((k) => p[b][k] - p[a][k]), n = X(e(0, 1), e(0, 3)), l = Math.hypot(...n);
  const w = Math.hypot(...e(0, 1)) / u, w2 = Math.hypot(...[0, 1, 2].map((k) => p[2][k] - p[3][k])) / u, h = Math.hypot(...e(0, 3)) / u;
  return { name: 'quad', mat: '', pos: Float32Array.from(p.flat()), nor: Float32Array.from([0, 1, 2, 3].flatMap(() => n.map((v) => v / l))), uv: Float32Array.from([-w / 2, h, w / 2, h, w2 / 2, 0, -w2 / 2, 0]), idx: Uint32Array.from([0, 1, 2, 0, 2, 3]) };
}
/** 수평 판(up이면 위를 본다) */
const slab = (h, y, up, u) => quad(up ? [[-h, y, h], [h, y, h], [h, y, -h], [-h, y, -h]] : [[-h, y, -h], [h, y, -h], [h, y, h], [-h, y, h]], u);
/** 네 면이 같은 띠(몰딩·지붕). prof는 [중심에서의 거리, 높이]를 아래에서 위로 */
const skirt = (prof, u) => [0, 90, 180, 270].flatMap((r) => prof.slice(1).map(([b, y1], i) => {
  const [a, y0] = prof[i];
  return apply(quad([[-a, y0, a], [a, y0, a], [b, y1, b], [-b, y1, b]], u), trs({ r: [0, r, 0] }));
}));
const FORT = 'modular_fort_01', FAC = 'modular_factory_facade';
/** 성채 조각을 바닥 가운데 기준으로. 바깥면은 -x */
const fort = async (name, o = {}) => { const l = await get(FORT, `_${name}$`); return ground(l, { ...o, by: l.filter((m) => /wall_1/.test(m.mat)) }); };
/** 벽 한 칸(3×3m)과 거기 끼우는 창. 칸의 아래 가운데가 원점, 바깥은 +z */
async function facade(names) {
  const l = (await Promise.all(names.map((n) => get(FAC, `^${n}$`)))).flat(), b = box(l.filter((m) => m.name === names[0]));
  return l.map((m) => apply(m, trs({ t: [-b.mid[0], -b.lo[1], 0] })));
}

async function tree(id, twig, o) {
  const [trunk] = await get(id, '', `^${id}(_trunk|_bark)?$`), [leaves] = await get(id, '', '_leaves$'), [br] = await get(id, '', '_branch(es)?$');
  const T = `${CACHE}/${id}/textures/${id}_`;
  const f = await bakeFoliage({
    leaves, twigs: br, tex: await leafTex(`${T}leaves_diff_1k.jpg`, `${T}leaves_alpha.png`), twigTex: await leafTex(`${T}${twig}_diff_1k.jpg`),
    k: o.k, seed: o.seed, mean: o.mean, tiles: 4, tile: 512, quads: 2, size: 1.25, con: 0.9,
  });
  // 굵은 가지는 줄기와 함께 남긴다
  const thick = pieces(br).filter((p) => p.size > 0.55).flatMap((p) => p.tri);
  const b = box(trunk), at = { t: [-b.mid[0], -b.lo[1] - 0.05, -b.mid[2]] }, s = { s: o.scale };
  const bark = await tex(id, undefined, { size: 512, mean: o.bark, con: 0.9, sat: 0.7, ink: 0.6 }), bt = await tex(id, `${id}_${twig}`, { size: 256, mean: o.bark, sat: 0.7 });
  const g = [
    { name: 'trunk', geo: simplify(move(move(trunk, at), s), 1100, { err: 0.02 }), tex: bark, ex: { dens: 4, line: 2.6, sway: 0.02 } },
    { name: 'leaf', geo: move(move(f.geo, at), s), tex: f.tex, ex: { cut: true, metal: 0, hatch: 0, dens: 3.2, sway: 0.024 } },
  ];
  if (thick.length) g.splice(1, 0, { name: 'branch', geo: simplify(move(move(subset(br, thick), at), s), 500, { err: 0.03 }), tex: bt, ex: { dens: 4, line: 2, sway: 0.02 } });
  const all = box(g.map((p) => p.geo));
  console.log(`${id}: 크기 ${all.size.map((v) => v.toFixed(1)).join('×')}m, 잎 뭉치 ${f.clusters}, 그림이 찬 비율 ${f.cover.toFixed(2)}`);
  return g;
}

/** 나무 부두에서 떼어 낸 기둥과 널. 여러 레시피가 함께 쓴다 */
let _wood;
async function woodParts() {
  if (_wood) return _wood;
  const [pm] = await get('modular_wooden_pier', 'pier_poles$'), [qm] = await get('modular_wooden_pier', 'pier_planks$');
  const each = (m) => pieces(m).filter((p) => p.size > 1).sort((a, b) => a.mid[2] - b.mid[2]).map((p) => subset(m, p.tri));
  const P = each(pm), Q = each(qm);
  _wood = {
    /** 윗부분만 h만큼 남긴 기둥. 꼭대기가 원점 */
    pole(i, h) {
      const m = clone(P[i % P.length]), b = box(m);
      return cut(apply(m, trs({ t: [-b.mid[0], -b.hi[1], -b.mid[2]] })), (x, y) => y > -h);
    },
    /** 가운데가 원점인 널. 길이는 x, 폭은 z */
    plank(i) {
      const m = clone(Q[i % Q.length]), b = box(m);
      return apply(m, trs({ t: b.mid.map((v) => -v) }));
    },
    poles: await tex('modular_wooden_pier', 'modular_wooden_pier_poles', { size: 512, mean: [122, 98, 68], sat: 0.7, ink: 0.5, con: 0.9 }),
    planks: await tex('modular_wooden_pier', 'modular_wooden_pier_planks', { size: 512, mean: [150, 116, 76], sat: 0.8, ink: 0.5, con: 0.8 }),
  };
  return _wood;
}

// ───────── 실행 ─────────
const names = process.argv.slice(2);
mkdirSync(OUT, { recursive: true });
if (names.length === 1) {
  const n = names[0], t0 = Date.now();
  const parts = await RECIPE[n]();
  if (parts) await writeGlb(`${OUT}/${n}.glb`, parts);
  console.log(!parts ? `${n} 그림` : `${n.padEnd(8)} ${(statSync(`${OUT}/${n}.glb`).size / 1024).toFixed(0).padStart(5)}KB  ${((Date.now() - t0) / 1000).toFixed(1)}초  ${parts.map((p) => `${p.name} ${tris(p.geo)}`).join(', ')}`);
} else {
  // 하나씩 따로 띄워 네 개까지 나란히 돌린다
  const q = names.length ? names : Object.keys(RECIPE);
  let bad = 0;
  await Promise.all(Array.from({ length: 4 }, async () => {
    while (q.length) await new Promise((r) => spawn(process.execPath, [process.argv[1], q.shift()], { stdio: 'inherit' }).on('exit', (c) => (c && bad++, r())));
  }));
  if (bad) process.exitCode = 1;
}
