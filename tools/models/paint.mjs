/**
 * 사진 텍스처를 게임 그림체로 바꾼다.
 * 쿠와하라 필터로 붓결을 만들고, 노멀맵에서 뽑은 굴곡으로 모서리는 밝게, 틈은 펜 선으로 어둡게 칠한다.
 */
import sharp from 'sharp';

const lin = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
const clamp = (v, a = 0, b = 1) => (v < a ? a : v > b ? b : v);
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };

/** 0..1 실수 채널 셋으로 읽는다 */
export async function read(file, size) {
  const { data, info } = await sharp(file).resize(size, size, { fit: 'fill', kernel: 'lanczos3' }).toColourspace('srgb').removeAlpha().raw().toBuffer({ resolveWithObject: true });
  const n = info.width * info.height, c = info.channels;
  const o = [new Float32Array(n), new Float32Array(n), new Float32Array(n)];
  for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) o[k][i] = data[i * c + Math.min(k, c - 1)] / 255;
  return { w: info.width, h: info.height, c: o };
}

/** 가장자리를 이어 붙인(타일) 누적합 */
function integral(src, w, h, r) {
  const W = w + 2 * r + 1, H = h + 2 * r + 1;
  const s = new Float64Array((W + 1) * (H + 1));
  for (let y = 0; y < H; y++) {
    let row = 0;
    const sy = (((y - r) % h) + h) % h;
    for (let x = 0; x < W; x++) {
      row += src[sy * w + ((((x - r) % w) + w) % w)];
      s[(y + 1) * (W + 1) + x + 1] = s[y * (W + 1) + x + 1] + row;
    }
  }
  return (x0, y0, x1, y1) => s[(y1 + r + 1) * (W + 1) + x1 + r + 1] - s[(y0 + r) * (W + 1) + x1 + r + 1] - s[(y1 + r + 1) * (W + 1) + x0 + r] + s[(y0 + r) * (W + 1) + x0 + r];
}
/** 쿠와하라: 네 방향 창 가운데 가장 고른 쪽의 평균을 쓴다 → 물감을 얹은 듯한 면 */
export function kuwahara(im, r) {
  if (r < 1) return im;
  const { w, h, c } = im;
  const lum = new Float32Array(w * h), sq = new Float32Array(w * h);
  for (let i = 0; i < lum.length; i++) { lum[i] = c[0][i] * 0.3 + c[1][i] * 0.59 + c[2][i] * 0.11; sq[i] = lum[i] ** 2; }
  const I = c.map((k) => integral(k, w, h, r)), L = integral(lum, w, h, r), Q = integral(sq, w, h, r);
  const n = (r + 1) ** 2;
  const o = [new Float32Array(w * h), new Float32Array(w * h), new Float32Array(w * h)];
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      // 네 창을 고르기에 반비례하는 무게로 섞어 계단을 없앤다
      let ws = 0, a = 0, b = 0, d = 0;
      for (let q = 0; q < 4; q++) {
        const x0 = q & 1 ? x : x - r, y0 = q & 2 ? y : y - r, x1 = x0 + r, y1 = y0 + r;
        const m = L(x0, y0, x1, y1) / n;
        const v = Math.max(Q(x0, y0, x1, y1) / n - m * m, 0);
        const k = 1 / (1e-6 + v * v * 900 + v * 0.02);
        ws += k;
        a += k * I[0](x0, y0, x1, y1); b += k * I[1](x0, y0, x1, y1); d += k * I[2](x0, y0, x1, y1);
      }
      const i = y * w + x;
      o[0][i] = a / ws / n; o[1][i] = b / ws / n; o[2][i] = d / ws / n;
    }
  return { w, h, c: o };
}
export function blur(src, w, h, r) {
  const I = integral(src, w, h, r), n = (2 * r + 1) ** 2, o = new Float32Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) o[y * w + x] = I(x - r, y - r, x + r, y + r) / n;
  return o;
}
/** 노멀맵의 발산: 볼록한 모서리는 +, 패인 틈은 - */
function curvature(nor, step) {
  const { w, h, c } = nor;
  const o = new Float32Array(w * h);
  const X = (x) => ((x % w) + w) % w, Y = (y) => ((y % h) + h) % h;
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) o[y * w + x] = c[0][y * w + X(x + step)] - c[0][y * w + X(x - step)] - (c[1][Y(y + step) * w + x] - c[1][Y(y - step) * w + x]);
  return o;
}

/**
 * 원본에 적힌 글자를 지운다. [x0,y0,x1,y1](0..1)을 네 변의 색으로 메우거나, [.., dx, dy]만큼 떨어진 곳의 무늬로 덮는다.
 * dy 자리에 'mirror'를 쓰면 x = dx를 거울 삼아 맞은편을 옮겨 온다
 */
function erase(im, list) {
  const { w, h, c } = im;
  for (const [a, b, e, f, dx, dy] of list) {
    const [x0, y0, x1, y1] = [a * w, b * h, e * w, f * h].map(Math.round);
    for (const k of c) {
      const s = k.slice();
      const at = (x, y) => s[Math.min(h - 1, Math.max(0, y)) * w + Math.min(w - 1, Math.max(0, x))];
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
        const u = (x - x0) / (x1 - x0), v = (y - y0) / (y1 - y0), q = clamp(Math.min(u, v, 1 - u, 1 - v) * 8);
        const n = dx === undefined
          ? at(x0, y) * (1 - u) + at(x1, y) * u + at(x, y0) * (1 - v) + at(x, y1) * v - (at(x0, y0) * (1 - u) * (1 - v) + at(x1, y0) * u * (1 - v) + at(x0, y1) * (1 - u) * v + at(x1, y1) * u * v)
          : dy === 'mirror' ? at(Math.round(2 * dx * w) - x, y) : at(x + Math.round(dx * w), y + Math.round(dy * h));
        k[y * w + x] = s[y * w + x] * (1 - q) + n * q;
      }
    }
  }
}

/**
 * 원 [x,y,반지름](0..1) 안의 그늘을 고르게 편다. 바늘 그림자처럼 번진 얼룩은 지우고 글자처럼 가는 선은 남긴다.
 * 밝은 쪽으로 th만큼 넓혀 가는 선을 없앤 것을 바탕의 밝기로 보고 나눈다
 */
function flatten({ w, h, c }, [cx, cy, r], th = 0.0025) {
  const R = Math.round(th * w), a = Float32Array.from(c[0], (v, i) => (c.length > 1 ? v * 0.3 + c[1][i] * 0.59 + c[2][i] * 0.11 : v));
  const max = (s, dx, dy) => { const o = new Float32Array(s.length); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let m = 0; for (let k = -R; k <= R; k++) { const X = Math.min(w - 1, Math.max(0, x + dx * k)), Y = Math.min(h - 1, Math.max(0, y + dy * k)); m = Math.max(m, s[Y * w + X]); } o[y * w + x] = m; } return o; };
  const bg = blur(max(max(a, 1, 0), 0, 1), w, h, R), inn = [];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (Math.hypot(x / w - cx, y / h - cy) < r) inn.push(y * w + x);
  const to = Float32Array.from(inn, (i) => bg[i]).sort()[Math.floor(inn.length * 0.7)];
  for (const i of inn) {
    const q = clamp((r - Math.hypot((i % w) / w - cx, Math.floor(i / w) / h - cy)) * 60);
    for (const k of c) k[i] *= 1 + (to / Math.max(bg[i], 0.05) - 1) * q;
  }
}

/** 메시가 텍스처에서 실제로 쓰는 곳(1)을 칠한 마스크. 이음새가 비치지 않게 grow픽셀만큼 넓힌다 */
export function uvMask(meshes, W, keep = () => true, grow = 3) {
  const o = new Float32Array(W * W);
  for (const m of [meshes].flat())
    for (let t = 0; t < m.idx.length; t += 3) {
      const I = [m.idx[t], m.idx[t + 1], m.idx[t + 2]];
      if (!keep(m, I)) continue;
      const P = I.map((i) => [m.uv[i * 2] * W, m.uv[i * 2 + 1] * W]);
      const [a, b, c] = P, ar = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]);
      if (Math.abs(ar) < 1e-9) continue;
      const x0 = Math.floor(Math.min(a[0], b[0], c[0])), x1 = Math.ceil(Math.max(a[0], b[0], c[0])), y0 = Math.floor(Math.min(a[1], b[1], c[1])), y1 = Math.ceil(Math.max(a[1], b[1], c[1]));
      if (x1 - x0 > W * 2 || y1 - y0 > W * 2) return o.fill(1); // 타일로 까는 텍스처
      for (let y = y0; y <= y1; y++)
        for (let x = x0; x <= x1; x++) {
          const px = x + 0.5, py = y + 0.5, u = ((px - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (py - a[1])) / ar, v = ((b[0] - a[0]) * (py - a[1]) - (px - a[0]) * (b[1] - a[1])) / ar;
          if (u >= -0.01 && v >= -0.01 && u + v <= 1.01) o[(((y % W) + W) % W) * W + (((x % W) + W) % W)] = 1;
        }
    }
  for (let g = 0; g < grow; g++) {
    const s = o.slice();
    for (let y = 1; y < W - 1; y++) for (let x = 1; x < W - 1; x++) { const i = y * W + x; if (!s[i] && (s[i - 1] || s[i + 1] || s[i - W] || s[i + W])) o[i] = 1; }
  }
  return o;
}

/**
 * @param o.diff o.nor o.arm 파일 경로
 * @param o.size 결과 크기, o.brush 붓 크기(결과 픽셀), o.ink 틈의 펜 선 0..1, o.edge 모서리 밝기 0..1, o.ao 그늘 0..1
 * @param o.mean 맞출 평균색 [r,g,b] 0..255, o.keep 원래 색차를 남기는 정도, o.sat 채도, o.con 대비, o.metal 금속 비율(숫자) 또는 true(ARM의 B)
 * @param o.erase 글자를 지울 자리(erase 참고), o.flat 구워진 그림자를 펼 원(flatten 참고)
 * @param o.use 이 텍스처를 쓰는 메시들. 주면 실제로 쓰는 곳만 평균색에 넣는다
 * @param o.zones [{ w: (r,g,b,금속,i) => 0..1 또는 마스크 배열, to: [r,g,b], con, metal }] 골라서 다른 색으로 칠할 곳
 * @param o.map 마지막 색 함수 (rgb 0..1, 좌표) => rgb
 */
export async function paint(o) {
  const S = o.size ?? 512, W = S * 2;
  const src = await read(o.diff, W);
  const nor = o.nor ? await read(o.nor, W) : null;
  const arm = o.arm ? await read(o.arm, W) : null;
  const n = W * W;
  if (o.erase) for (const im of [src, nor, arm]) if (im) erase(im, o.erase);
  if (o.flat) { flatten(src, o.flat); if (arm) flatten({ ...arm, c: [arm.c[0]] }, o.flat); }
  const { c } = kuwahara(src, Math.round((o.brush ?? 2.5) * 2));
  // 평균색 맞추기(감마 공간): 밝기 무늬는 남기고 색만 옮긴다
  const use = o.use ? uvMask(o.use, W) : null;
  const met = (i) => (arm ? smooth(0.35, 0.75, arm.c[2][i]) : 0);
  const Z = (o.zones ?? []).map((z) => {
    const w = new Float32Array(n), m = [0, 0, 0];
    let s = 0;
    for (let i = 0; i < n; i++) {
      w[i] = typeof z.w === 'function' ? clamp(z.w(c[0][i], c[1][i], c[2][i], met(i), i)) : z.w[i];
      if (use && !use[i]) continue;
      s += w[i];
      for (let k = 0; k < 3; k++) m[k] += c[k][i] * w[i];
    }
    return { ...z, w, m: m.map((v) => v / (s || 1)), to: z.to.map((v) => v / 255) };
  });
  const mean = [0, 0, 0];
  let cnt = 0;
  for (let i = 0; i < n; i++) if (!use || use[i]) { const q = 1 - Z.reduce((a, z) => Math.max(a, z.w[i]), 0); cnt += q; for (let k = 0; k < 3; k++) mean[k] += c[k][i] * q; }
  for (let k = 0; k < 3; k++) mean[k] /= cnt || 1;
  const to = (o.mean ?? mean.map((v) => v * 255)).map((v) => v / 255);
  const keep = o.keep ?? 1, sat = o.sat ?? 1, con = o.con ?? 1;
  const cur = nor ? [curvature(nor, 1), curvature(nor, 3)] : null;
  const cs = cur ? blur(cur[1], W, W, 1) : null;
  const out = Buffer.alloc(n * 4);
  for (let i = 0; i < n; i++) {
    let p = [0, 1, 2].map((k) => {
      const r = c[k][i] / Math.max(mean[k], 0.01);
      return to[k] * r ** con;
    });
    if (keep < 1) { // 색차를 줄여 한 가지 색조로 모은다
      const l = p[0] * 0.3 + p[1] * 0.59 + p[2] * 0.11, t = to[0] * 0.3 + to[1] * 0.59 + to[2] * 0.11;
      p = p.map((v, k) => v * keep + ((to[k] * l) / Math.max(t, 0.01)) * (1 - keep));
    }
    if (sat !== 1) { const l = p[0] * 0.3 + p[1] * 0.59 + p[2] * 0.11; p = p.map((v) => l + (v - l) * sat); }
    let metal = o.metal === true ? met(i) : (o.metal ?? 0);
    for (const z of Z) if (z.w[i] > 0.004) {
      const L = z.m[0] * 0.3 + z.m[1] * 0.59 + z.m[2] * 0.11, l = c[0][i] * 0.3 + c[1][i] * 0.59 + c[2][i] * 0.11, r = (l / Math.max(L, 0.01)) ** (z.con ?? 1);
      p = p.map((v, k) => v + (z.to[k] * r - v) * z.w[i]);
      if (z.metal !== undefined) metal += (z.metal - metal) * z.w[i];
    }
    const ao = arm ? arm.c[0][i] : 1;
    let k = 1 - (o.ao ?? 0.6) * (1 - ao);
    if (cur) {
      const v = cur[0][i] * 0.5 + cs[i] * 0.8;
      k *= 1 + (o.edge ?? 0.5) * smooth(0.05, 0.6, v) * 0.55;
      k *= 1 - (o.ink ?? 0.6) * smooth(0.12, 0.62, -v) * 0.8;
    }
    p = p.map((v) => clamp(v * k));
    if (o.map) p = o.map(p, i % W, Math.floor(i / W), W);
    out[i * 4] = Math.round(clamp(p[0]) * 255); out[i * 4 + 1] = Math.round(clamp(p[1]) * 255); out[i * 4 + 2] = Math.round(clamp(p[2]) * 255);
    out[i * 4 + 3] = Math.round((0.1 + 0.9 * metal) * 255);
  }
  // 알파(금속)와 색을 따로 줄인다
  const rgb = await sharp(out, { raw: { width: W, height: W, channels: 4 } }).removeAlpha().resize(S, S, { kernel: 'lanczos3' }).sharpen({ sigma: 0.7 }).raw().toBuffer();
  const al = await sharp(out, { raw: { width: W, height: W, channels: 4 } }).extractChannel(3).resize(S, S, { kernel: 'cubic' }).raw().toBuffer();
  const fin = Buffer.alloc(S * S * 4);
  for (let i = 0; i < S * S; i++) { fin[i * 4] = rgb[i * 3]; fin[i * 4 + 1] = rgb[i * 3 + 1]; fin[i * 4 + 2] = rgb[i * 3 + 2]; fin[i * 4 + 3] = Math.max(al[i], 24); }
  return sharp(fin, { raw: { width: S, height: S, channels: 4 } }).webp({ quality: o.q ?? 84, alphaQuality: 80, effort: 5 }).toBuffer();
}
export { lin, clamp, smooth };
