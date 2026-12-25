/**
 * Gemini에서 받은 원화 PNG(art-src/)를 자르고 줄여 public/art의 webp로 바꾼다.
 *   npm run art                          (또는 node tools/process-art.mjs <원화 폴더>)
 * 원화는 저장소에 없다(약 170MB). 프롬프트와 다시 만드는 법은 docs/ART_PROMPTS.md에 있다.
 */
import sharp from 'sharp';
import fs from 'node:fs';
import path from 'node:path';

const SRC = process.argv[2] ?? 'art-src';
const OUT = path.resolve('public/art');
/** 원화 이름 → public/art 안의 자리. 여기 없는 것은 앞글자로 정한다 */
const NAME = { cut_kai: 'portraits/cutin_kai', cut_lyra: 'portraits/cutin_lyra', ui_band: 'ui/ink_band', ui_splat: 'ui/ink_splat', ui_feather: 'ui/feather', key_art: 'ui/key_art' };
/** 원화를 그릴 때 부르던 기령의 이름 → 게임의 id */
const KIND = { jelly: 'slime', moth: 'prism_moth', carillon: 'grand_carillon', toad: 'bellows_toad', tortoise: 'strongbox_tortoise' };
const PHYS = ['phys', 'fire', 'frost', 'volt', 'aether'];
function place(n) {
  if (NAME[n]) return NAME[n];
  const [a, ...r] = n.split('_'), rest = r.join('_');
  if (a === 'ic') return `icons/${PHYS.includes(rest) ? 'el' : 'cmd'}_${rest}`;
  if (a === 'it') return `icons/item_${rest}`;
  if (a === 'st') return `icons/${n}`;
  if (a === 'still') return `stills/${rest}`;
  if (['sky', 'tex', 'dec'].includes(a)) return `scene/${n}`;
  return `portraits/${[KIND[a] ?? a, ...r].join('_')}`;
}
for (const d of ['portraits', 'icons', 'ui', 'stills', 'scene']) fs.mkdirSync(path.join(OUT, d), { recursive: true });
if (!fs.existsSync(SRC)) {
  console.error(`원본 폴더가 없습니다: ${SRC}`);
  process.exit(1);
}
const has = (n) => fs.existsSync(path.join(SRC, n + '.png'));
const src = (n) => sharp(path.join(SRC, n + '.png'));
const save = (img, n, q = 86) => img.webp({ quality: q, alphaQuality: 92 }).toFile(path.join(OUT, place(n) + '.webp'));

/** 비율로 자르기 (x,y,w,h = 0..1) */
async function crop(n, x, y, w, h, outW, as = n) {
  const m = await src(n).metadata();
  await save(src(n).extract({ left: Math.round(x * m.width), top: Math.round(y * m.height), width: Math.round(w * m.width), height: Math.round(h * m.height) }).resize({ width: outW }), as);
}
const lin = (v) => (v / 255) ** 2.2, gam = (v) => Math.round(255 * Math.min(1, Math.max(0, v)) ** (1 / 2.2));
/** 평균 색을 to로 옮긴다. 셰이더가 재질 색에 곱하므로, 무늬만 남기고 밝기는 재질 색을 따르게 하려는 것. sat은 무늬 색을 남기는 정도 */
function level(b, to, sat = 1) {
  const n = b.length / 3, avg = [0, 0, 0], T = to.map(lin);
  for (let i = 0; i < b.length; i++) avg[i % 3] += lin(b[i]) / n;
  const lum = (r, g, bl) => r * 0.3 + g * 0.59 + bl * 0.11, L = lum(...avg);
  for (let i = 0; i < b.length; i += 3) {
    const c = [lin(b[i]), lin(b[i + 1]), lin(b[i + 2])], l = lum(...c) / L;
    for (let j = 0; j < 3; j++) b[i + j] = gam(T[j] * (l * (1 - sat) + (c[j] / avg[j]) * sat));
  }
}
/** 가장자리를 서로 섞어 이어지는 타일로. 줄눈이 있는 그림은 S를 무늬의 주기에 맞춰야 줄이 겹쳐 보이지 않는다 */
async function tile(n, S = 748, O = 120, size = 1024, tone) {
  const R = S + O;
  const { data } = await src(n).extract({ left: 0, top: 0, width: R, height: R }).removeAlpha().raw().toBuffer({ resolveWithObject: true });
  const at = (x, y, c) => data[(y * R + x) * 3 + c];
  const out = Buffer.alloc(S * S * 3);
  const sm = (t) => t * t * (3 - 2 * t);
  for (let y = 0; y < S; y++)
    for (let x = 0; x < S; x++)
      for (let c = 0; c < 3; c++) {
        const row = (yy) => (x < O ? at(S + x, yy, c) * (1 - sm(x / O)) + at(x, yy, c) * sm(x / O) : at(x, yy, c));
        out[(y * S + x) * 3 + c] = y < O ? row(S + y) * (1 - sm(y / O)) + row(y) * sm(y / O) : row(y);
      }
  if (tone) level(out, ...tone);
  await save(sharp(out, { raw: { width: S, height: S, channels: 3 } }).resize(size, size), n, 88);
}
/** 원 바깥을 투명하게 */
async function disc(n) {
  const S = 1024;
  const mask = Buffer.from(`<svg width="${S}" height="${S}"><circle cx="${S / 2}" cy="${S / 2}" r="${S / 2 - 6}" fill="#fff"/></svg>`);
  await save(sharp(await src(n).resize(S, S).ensureAlpha().toBuffer()).composite([{ input: mask, blend: 'dest-in' }]), n, 88);
}

const px = async (img) => {
  const { data, info } = await img.removeAlpha().raw().toBuffer({ resolveWithObject: true });
  return { d: data, w: info.width, h: info.height };
};
/** 붓 획과 얼룩의 색. UI가 마스크가 아니라 그림으로 깔기 때문에 먹색으로 칠해 둔다 */
const INK = [11, 9, 7];
const inked = (b) => {
  for (let i = 0; i < b.length; i++) if (i % 4 < 3) b[i] = INK[i % 4];
  return b;
};
const rgba = (b, w, h) => sharp(b, { raw: { width: w, height: h, channels: 4 } });
const smooth = (a, b, x) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
/** 검은 바탕의 흰 그림: 밝기를 투명도로 바꾼다(칼획, 얼룩, 명령 아이콘) */
async function lumAlpha(img, lo = 24, hi = 200) {
  const { d, w, h } = await px(img);
  const o = Buffer.alloc(w * h * 4, 255);
  for (let i = 0; i < w * h; i++) o[i * 4 + 3] = Math.round(255 * smooth(lo, hi, Math.max(d[i * 3], d[i * 3 + 1], d[i * 3 + 2])));
  return { o, w, h };
}
/** 검은 바탕의 색 그림: 테두리에서 이어진 어두운 곳만 투명하게 하고, 안쪽의 검은 선은 남긴다 */
async function keyBlack(img, lo = 16, hi = 74, grey = false) {
  const { d, w, h } = await px(img);
  // grey: 색이 없는 어두운 회색도 바탕으로 본다
  const L = (i) => {
    const a = Math.max(d[i * 3], d[i * 3 + 1], d[i * 3 + 2]);
    return grey && a < 100 && a - Math.min(d[i * 3], d[i * 3 + 1], d[i * 3 + 2]) < 7 ? 0 : a;
  };
  const out = new Uint8Array(w * h);
  const st = [];
  const go = (i) => {
    if (!out[i] && L(i) < hi) {
      out[i] = 1;
      st.push(i);
    }
  };
  for (let x = 0; x < w; x++) go(x), go((h - 1) * w + x);
  for (let y = 0; y < h; y++) go(y * w), go(y * w + w - 1);
  while (st.length) {
    const i = st.pop(), x = i % w;
    if (x) go(i - 1);
    if (x < w - 1) go(i + 1);
    if (i >= w) go(i - w);
    if (i < w * (h - 1)) go(i + w);
  }
  const o = Buffer.alloc(w * h * 4);
  for (let i = 0; i < w * h; i++) {
    const a = out[i] ? smooth(lo, hi, L(i)) : 1;
    for (let c = 0; c < 3; c++) o[i * 4 + c] = a > 0.02 ? Math.min(255, d[i * 3 + c] / a) : 0;
    o[i * 4 + 3] = Math.round(a * 255);
  }
  return { o, w, h };
}
/** 가장 큰 덩어리 하나만 남긴다 */
function biggest({ o, w, h }) {
  const id = new Int32Array(w * h), size = [0];
  for (let s = 0; s < w * h; s++) {
    if (id[s] || o[s * 4 + 3] < 20) continue;
    const n = size.push(0) - 1, st = [s];
    id[s] = n;
    while (st.length) {
      const i = st.pop(), x = i % w;
      size[n]++;
      for (const j of [x ? i - 1 : -1, x < w - 1 ? i + 1 : -1, i - w, i + w]) if (j >= 0 && j < w * h && !id[j] && o[j * 4 + 3] >= 20) (id[j] = n), st.push(j);
    }
  }
  const top = size.indexOf(Math.max(...size));
  for (let i = 0; i < w * h; i++) if (id[i] !== top) o[i * 4 + 3] = 0;
  return { o, w, h };
}
/** 투명하지 않은 부분의 범위 */
function bounds({ o, w, h }, x0 = 0, y0 = 0, x1 = w, y1 = h, min = 60) {
  let l = x1, t = y1, r = x0, b = y0;
  for (let y = y0; y < y1; y++)
    for (let x = x0; x < x1; x++)
      if (o[(y * w + x) * 4 + 3] > min) {
        if (x < l) l = x;
        if (x > r) r = x;
        if (y < t) t = y;
        if (y > b) b = y;
      }
  return { l, t, w: r - l + 1, h: b - t + 1 };
}
/** 오른쪽 아래 구석에 찍힌 Gemini 표식(✦)을 지운다. 그림은 그 자리까지 오지 않아야 한다 */
function unmark(im) {
  for (let y = Math.round(im.h * 0.87); y < im.h; y++) for (let x = Math.round(im.w * 0.93); x < im.w; x++) im.o[(y * im.w + x) * 4 + 3] = 0;
  return im;
}
const SHEET = { kernel: 'lanczos3' };
/** 아이콘 판을 칸마다 한 장으로 나눈다. 칸 안에서 그림을 찾아 가운데에 맞춘다 */
async function sheet(n, names, f, cols = 3, size = 160) {
  const im = await f(src(n));
  const cw = im.w / cols, ch = im.h / 2;
  await Promise.all(
    names.map(async (id, i) => {
      if (!id) return;
      const x = Math.round((i % cols) * cw), y = Math.round(Math.floor(i / cols) * ch);
      const b = bounds(im, x, y, Math.min(im.w, Math.round(x + cw)), Math.min(im.h, Math.round(y + ch)));
      const S = Math.max(b.w, b.h), pad = Math.round(S * 0.03);
      const one = await rgba(im.o, im.w, im.h).extract({ left: b.l, top: b.t, width: b.w, height: b.h })
        .extend({ left: Math.floor((S - b.w) / 2) + pad, right: Math.ceil((S - b.w) / 2) + pad, top: Math.floor((S - b.h) / 2) + pad, bottom: Math.ceil((S - b.h) / 2) + pad, background: { r: 0, g: 0, b: 0, alpha: 0 } })
        .png().toBuffer();
      await save(sharp(one).resize(size, size, SHEET), id, 90);
    }),
  );
}
/** 붓 칼획. 휘어진 획을 중심선을 따라 곧게 펴고, 글자가 얹히는 가운데가 두툼하도록 가로를 다시 나눈다 */
async function stroke(n, W = 1600, H = 420) {
  const { o, w, h } = await lumAlpha(src(n));
  // 열마다 무게중심을 구해 3차 곡선으로 맞춘다
  const A = Array.from({ length: 4 }, () => Array(5).fill(0));
  let x0 = w, x1 = 0;
  for (let x = 0; x < w; x++) {
    let s = 0, m = 0;
    for (let y = 0; y < h * 0.76; y++) {
      const a = o[(y * w + x) * 4 + 3];
      if (a > 128) (s += a), (m += a * y);
    }
    if (s < 255 * 3) continue;
    x0 = Math.min(x0, x);
    x1 = Math.max(x1, x);
    const u = x / w, c = m / s;
    for (let i = 0; i < 4; i++) {
      for (let j = 0; j < 4; j++) A[i][j] += s * u ** (i + j);
      A[i][4] += s * c * u ** i;
    }
  }
  for (let i = 0; i < 4; i++) {
    for (let k = i + 1; k < 4; k++) {
      const f = A[k][i] / A[i][i];
      for (let j = i; j < 5; j++) A[k][j] -= f * A[i][j];
    }
  }
  const q = [0, 0, 0, 0];
  for (let i = 3; i >= 0; i--) q[i] = (A[i][4] - [1, 2, 3].reduce((t, j) => t + (i + j < 4 ? A[i][i + j] * q[i + j] : 0), 0)) / A[i][i];
  const mid = (x) => q.reduce((t, v, i) => t + v * (x / w) ** i, 0);
  const half = h * 0.205;
  const out = Buffer.alloc(W * H * 4, 255);
  const at = (x, y) => (x < 0 || y < 0 || x >= w || y >= h ? 0 : o[(y * w + x) * 4 + 3]);
  for (let X = 0; X < W; X++) {
    const x = x0 + (x1 - x0) * (X / W) ** 1.45, c = mid(x), xi = Math.floor(x), fx = x - xi;
    for (let Y = 0; Y < H; Y++) {
      const y = c + (Y / H - 0.5) * 2 * half, yi = Math.floor(y), fy = y - yi;
      out[(Y * W + X) * 4 + 3] = (at(xi, yi) * (1 - fx) + at(xi + 1, yi) * fx) * (1 - fy) + (at(xi, yi + 1) * (1 - fx) + at(xi + 1, yi + 1) * fx) * fy;
    }
  }
  await save(rgba(inked(out), W, H), n, 90);
}
/** 먹 얼룩. 빽빽한 가운데가 크게 보이도록 S×S로 자르고, 바깥으로 뻗은 획은 잘린 자국 대신 가늘어지며 끝나게 한다 */
async function splat(n, cx, cy, S, size = 768) {
  const { d, w } = await px(src(n));
  const o = Buffer.alloc(S * S * 4, 255);
  for (let y = 0; y < S; y++)
    for (let x = 0; x < S; x++) {
      const i = ((y + cy - S / 2) * w + x + cx - S / 2) * 3, r = Math.hypot(x - S / 2, y - S / 2) / S;
      o[(y * S + x) * 4 + 3] = Math.round(255 * smooth(96, 190, Math.max(d[i], d[i + 1], d[i + 2]) * (1 - smooth(0.4, 0.53, r))));
    }
  await save(rgba(inked(o), S, S).resize(size, size), n, 90);
}
/** 투명한 여백을 잘라 낸 한 장 */
async function trim(n, im, box, as = n) {
  const b = bounds(im);
  const one = await rgba(im.o, im.w, im.h).extract({ left: b.l, top: b.t, width: b.w, height: b.h }).png().toBuffer();
  await save(sharp(one).resize(box), as, 90);
}

/** 종루 바닥. 한가운데 구멍에는 시계판 중심의 톱니 격자를 어둡게 얹는다 */
async function belfry() {
  const S = 1024, R = 146, D = R * 2;
  const floor = await src('dec_belfry').resize(S, S).ensureAlpha().toBuffer();
  const mask = Buffer.from(`<svg width="${S}" height="${S}"><circle cx="${S / 2}" cy="${S / 2}" r="${S / 2 - 6}" fill="#fff"/></svg>`);
  const over = [];
  if (has('dec_clock')) {
    const { d } = await px(sharp(await src('dec_clock').resize(S, S).extract({ left: 250, top: 250, width: 524, height: 524 }).toBuffer()).resize(D, D));
    const o = Buffer.alloc(D * D * 4);
    for (let y = 0; y < D; y++)
      for (let x = 0; x < D; x++) {
        const i = y * D + x, c = [d[i * 3], d[i * 3 + 1], d[i * 3 + 2]];
        const hi = Math.max(...c), sat = (hi - Math.min(...c)) / (hi || 1), r = Math.hypot(x - R + 0.5, y - R + 0.5);
        // 상아색 바탕은 깊은 구멍으로, 황동 살은 조금 어둡게
        const gap = smooth(0.55, 0.8, hi / 255) * (1 - smooth(0.26, 0.42, sat));
        const k = 0.8 * (1 - 0.35 * smooth(R * 0.72, R, r));
        [17, 14, 10].forEach((v, j) => (o[i * 4 + j] = c[j] * k * (1 - gap) + v * gap));
        o[i * 4 + 3] = 255 * (1 - smooth(R - 3, R, r));
      }
    over.push({ input: await rgba(o, D, D).png().toBuffer(), left: S / 2 - R, top: S / 2 - R });
  }
  await save(sharp(await sharp(floor).composite(over).png().toBuffer()).composite([{ input: mask, blend: 'dest-in' }]), 'dec_belfry', 88);
}

const PORTRAITS = ['kai', 'kai_serious', 'lyra', 'lyra_worried', 'bail', 'marta', 'poppy', 'shopkeeper', 'pippe', 'verdi', 'system',
  ...['cograt', 'jelly', 'wisp', 'beetle', 'moth', 'knight', 'carillon', 'golem', 'toad', 'tortoise'].flatMap((m) => [m, m + '_happy', m + '_angry'])];
const jobs = [];
for (const n of PORTRAITS) if (has(n)) jobs.push(crop(n, 0.066, 0, 0.868, 0.868, 600));
if (has('cut_kai')) jobs.push(crop('cut_kai', 0.06, 0, 0.8, 0.8, 1200));
else if (has('kai_serious')) jobs.push(crop('kai_serious', 0.2, 0.19, 0.62, 0.2, 1200, 'cut_kai'));
if (has('cut_lyra')) jobs.push(crop('cut_lyra', 0.06, 0, 0.8, 0.8, 1200));
if (has('still_accident')) jobs.push(crop('still_accident', 0.01, 0.11, 0.88, 0.88, 1600));
if (has('still_silent')) jobs.push(crop('still_silent', 0.01, 0.085, 0.88, 0.88, 1600));
// 아래쪽에 인물이 있는 장면은 바닥까지 남긴다
for (const n of ['still_noon', 'still_canal']) if (has(n)) jobs.push(crop(n, 0, 0.115, 0.885, 0.885, 1600));
for (const n of ['sky_dawn', 'sky_noon', 'sky_storm']) if (has(n)) jobs.push(crop(n, 0, 0.0, 0.893, 1, 1800));
for (const n of ['tex_grass', 'tex_dirt']) if (has(n)) jobs.push(tile(n));
for (const n of ['dec_floor', 'dec_clock']) if (has(n)) jobs.push(disc(n));
if (has('dec_belfry')) jobs.push(belfry());
// 발과 태엽쥐가 잘리지 않게 높이는 그대로 둔다
if (has('key_art')) jobs.push(crop('key_art', 0, 0, 0.889, 1, 1600));
// 납선이 어두워서 바탕(0~5)과 가까운 값까지만 지운다
if (has('dec_wing')) jobs.push(keyBlack(src('dec_wing'), 4, 14).then((im) => trim('dec_wing', biggest(im), { width: 768, height: 768, fit: 'fill' })));
if (has('ui_feather')) jobs.push(keyBlack(src('ui_feather'), 40, 130).then((im) => trim('ui_feather', biggest(im), { height: 640 })));
if (has('ui_band')) jobs.push(stroke('ui_band'));
if (has('ui_splat')) jobs.push(splat('ui_splat', 516, 512, 800));
if (has('ui_icons_cmd')) jobs.push(sheet('ui_icons_cmd', ['ic_attack', 'ic_skill', 'ic_talk', 'ic_item', 'ic_flee', 'ic_link'], (im) => lumAlpha(im, 40, 190)));
if (has('ui_icons_el')) jobs.push(sheet('ui_icons_el', ['ic_phys', 'ic_fire', 'ic_frost', 'ic_volt', 'ic_aether', ''], (im) => keyBlack(im, 16, 74, true)));
if (has('ui_icons_item')) jobs.push(sheet('ui_icons_item', ['it_tonic', 'it_hi_tonic', 'it_capsule', 'it_heart', 'it_crystal', 'it_gears'], (im) => keyBlack(im, 16, 74, true)));
if (has('ui_icons_st')) jobs.push(sheet('ui_icons_st', ['atkUp', 'defUp', 'haste', 'guard', 'burn', 'atkDown', 'enraged', 'overheat'].map((id) => 'st_' + id), async (im) => unmark(await keyBlack(im, 16, 74, true)), 4));
const made = (await Promise.all(jobs)).length;
const files = fs.readdirSync(OUT, { recursive: true }).filter((f) => f.endsWith('.webp'));
console.log(`원화 ${made}장 처리, webp ${files.length}개, ${(files.reduce((s, f) => s + fs.statSync(path.join(OUT, f)).size, 0) / 1e6).toFixed(1)}MB`);
