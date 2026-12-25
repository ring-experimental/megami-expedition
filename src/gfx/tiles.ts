/**
 * 재료 그림: 벽돌, 나뭇결, 너와, 회벽, 돌, 이끼, 천 (tools/models/tiles.py가 그린다).
 * 원본에서 가져온 소품은 재질마다 색 하나뿐이라, 재질의 이름을 보고 맞는 그림을 골라 바탕색에 곱한다.
 */
import * as THREE from 'three';
import { retry } from './load';

const N = 7, S = 1024;
let tex: THREE.DataArrayTexture;
export const tileTex = () => tex;
export async function loadTiles(renderer: THREE.WebGLRenderer) {
  const img = await retry(async () => {
    const r = await fetch('./models/tiles.webp');
    if (!r.ok) throw new Error(`재료 그림을 받지 못했습니다 (${r.status})`);
    return createImageBitmap(await r.blob());
  });
  const c = document.createElement('canvas'), x = c.getContext('2d', { willReadFrequently: true })!;
  c.width = S;
  c.height = S * N;
  x.drawImage(img, 0, 0);
  img.close();
  tex = new THREE.DataArrayTexture(new Uint8Array(x.getImageData(0, 0, S, S * N).data.buffer), S, S, N);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  tex.anisotropy = 8;
  tex.needsUpdate = true;
  renderer.initTexture(tex);
}

/** flat 면마다 똑바로, round 세로 기둥을 감아서, grain 조각의 긴 쪽을 따라, slate 지붕의 너와 한 장씩, tri 세 방향에서 비춰 */
type How = 'flat' | 'round' | 'grain' | 'slate' | 'tri';
/** 재질의 이름 → 그림 번호, 붙이는 방법, 그림 한 장의 크기(m) */
const TILE: Record<string, [number, How, number]> = {
  twn_brick: [0, 'flat', 2], twn_soot_brick: [0, 'round', 2],
  wood: [1, 'grain', 1.2], wood_dark: [1, 'grain', 1.2], twn_wood: [1, 'grain', 1.2], twn_board: [1, 'grain', 1.2], twn_sleeper: [1, 'grain', 1.2],
  twn_slate: [2, 'slate', 1], twn_plaster: [3, 'flat', 2],
  stone: [4, 'flat', 1.3], stone_dark: [4, 'flat', 1.3], twn_stone: [4, 'flat', 1.3], twn_coal: [4, 'tri', 0.7],
  moss: [5, 'tri', 1], stm_moss_dark: [5, 'tri', 1], air_canvas_red: [6, 'tri', 2], air_canvas_cream: [6, 'tri', 2],
};
/** 옛 집의 치수 (tools/blender/props_town.py): 첫 벽돌 줄의 높이, 너와 한 장의 너비, 처마의 x, 한 줄이 물러나는 만큼 */
const COURSE = 0.35, SLATE = 0.4071, EAVE = 3.5, ROW = 0.2897;

/** 이어진 조각의 번호. 모서리에서 갈라진 정점도 같은 자리면 이어진 것으로 본다 */
function islands(p: Float32Array, idx: ArrayLike<number>) {
  const n = p.length / 3, up = Int32Array.from({ length: n }, (_, i) => i), at = new Map<string, number>();
  const find = (i: number) => {
    while (up[i] !== i) i = up[i] = up[up[i]];
    return i;
  };
  for (let i = 0; i < n; i++) {
    const k = `${Math.round(p[i * 3] * 2000)},${Math.round(p[i * 3 + 1] * 2000)},${Math.round(p[i * 3 + 2] * 2000)}`, j = at.get(k);
    if (j === undefined) at.set(k, i);
    else up[find(i)] = find(j);
  }
  for (let i = 0; i < idx.length; i += 3) for (const j of [1, 2]) up[find(idx[i + j])] = find(idx[i]);
  const id = new Int32Array(n), no = new Map<number, number>();
  for (let i = 0; i < n; i++) {
    const r = find(i);
    if (!no.has(r)) no.set(r, no.size);
    id[i] = no.get(r)!;
  }
  return { id, count: no.size };
}
/** 점들이 가장 길게 뻗은 방향 */
function longest(p: Float32Array, list: number[], c: THREE.Vector3) {
  let xx = 0, xy = 0, xz = 0, yy = 0, yz = 0, zz = 0;
  for (const i of list) {
    const x = p[i * 3] - c.x, y = p[i * 3 + 1] - c.y, z = p[i * 3 + 2] - c.z;
    xx += x * x; xy += x * y; xz += x * z; yy += y * y; yz += y * z; zz += z * z;
  }
  const v = xx >= yy && xx >= zz ? new THREE.Vector3(1, 0.01, 0.02) : yy >= zz ? new THREE.Vector3(0.01, 1, 0.02) : new THREE.Vector3(0.02, 0.01, 1);
  for (let k = 0; k < 24; k++) v.set(xx * v.x + xy * v.y + xz * v.z, xy * v.x + yy * v.y + yz * v.z, xz * v.x + yz * v.y + zz * v.z).normalize();
  return v;
}
/** 삼각형마다의 법선 (세 꼭짓점에 같은 값) */
function faces(p: Float32Array) {
  const m = new Float32Array(p.length), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (let i = 0; i < p.length; i += 9) {
    a.fromArray(p, i);
    b.fromArray(p, i + 3).sub(a);
    c.fromArray(p, i + 6).sub(a);
    b.cross(c).normalize();
    for (const k of [0, 3, 6]) b.toArray(m, i + k);
  }
  return m;
}
const hash = (i: number) => {
  const s = Math.sin(i * 127.1 + 3.7) * 43758.5453;
  return s - Math.floor(s);
};
/**
 * 조각 하나에 재료 그림을 펼친다. 정점 속성 aTex: 그림 속 자리 둘, 그림 번호 + 1(0이면 없음), 1이면 세 방향에서 비춘다(첫 값은 1m에 그림이 몇 장인지).
 * 면마다 펴는 것은 삼각형이 제 방향대로 갈라져야 해서 색인을 푼다. 돌려준 형상을 쓴다
 */
export function layTiles(g: THREE.BufferGeometry, name: string): THREE.BufferGeometry {
  const T = TILE[name];
  if (!T) {
    g.setAttribute('aTex', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 4), 4));
    return g;
  }
  const [layer, how, size] = T;
  const cut = how === 'flat' || how === 'grain' || how === 'round';
  if (cut) {
    g = g.toNonIndexed();
    g.setIndex(Array.from({ length: g.attributes.position.count }, (_, i) => i));
  }
  const p = g.attributes.position.array as Float32Array, n = p.length / 3, m = cut ? faces(p) : (g.attributes.normal.array as Float32Array), t = new Float32Array(n * 4), idx = g.index!.array;
  const { id, count } = islands(p, idx), part: number[][] = Array.from({ length: count }, () => []);
  for (let i = 0; i < n; i++) part[id[i]].push(i);
  const P = new THREE.Vector3(), O = new THREE.Vector3(), A = new THREE.Vector3(), B = new THREE.Vector3(), box = new THREE.Box3(), c = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0);
  part.forEach((list, k) => {
    box.makeEmpty();
    for (const i of list) box.expandByPoint(P.fromArray(p, i * 3));
    box.getCenter(c);
    // 따로 튀어나온 벽돌 한 장에는 벽돌 여러 장을 그리지 않는다
    const one = layer === 0 && box.getSize(O).length() < 1.1, L = one ? 4 : layer, S = one ? 1.3 : size, H: How = one ? 'flat' : how;
    // 돌과 나무는 조각마다 그림의 다른 자리를 쓴다
    const ou = L === 0 || H === 'slate' ? 0 : hash(k), ov = L === 0 || H === 'slate' ? 0 : hash(k + 91), axis = H === 'grain' ? longest(p, list, c) : Y;
    const lo = Math.min(Math.abs(box.min.x), Math.abs(box.max.x)), hi = Math.max(Math.abs(box.min.x), Math.abs(box.max.x)), ridge = box.min.x < 0 && box.max.x > 0, row = Math.round((EAVE - hi) / ROW);
    for (const i of list) {
      P.fromArray(p, i * 3);
      O.fromArray(m, i * 3);
      let u: number, v: number;
      if (H === 'tri') [u, v] = [1 / S, 0];
      else if (H === 'round') [u, v] = [(Math.atan2(P.x, P.z) / (Math.PI * 2)) * 10 / S, P.y / S];
      else if (H === 'slate') [u, v] = [((ridge ? 0 : (row % 2) * 0.5) - P.z / SLATE + row * 3) / 8, ridge ? 0.12 : (((row % 4) + 4) % 4 + Math.min(0.985, Math.max(0.015, (hi - Math.abs(P.x)) / Math.max(hi - lo, 0.01)))) / 4];
      else {
        // 면에 놓인 두 축: 세로는 위쪽(나무는 긴 쪽)
        A.copy(axis).addScaledVector(O, -axis.dot(O));
        if (A.lengthSq() < 0.08) A.set(0, 0, 1).addScaledVector(O, -O.z);
        if (A.lengthSq() < 0.08) A.set(1, 0, 0);
        A.normalize();
        B.crossVectors(A, O);
        [u, v] = [P.dot(B) / S + ou, (P.dot(A) - (L === 0 ? COURSE : 0)) / S + ov];
      }
      t.set([u, v, L + 1, H === 'tri' ? 1 : 0], i * 4);
    }
  });
  if (how === 'round')
    // 이음매를 넘는 삼각형은 한쪽으로 몰아 편다
    for (let i = 0; i < n; i += 3) for (const j of [1, 2]) {
      const w = 10 / size;
      if (t[i * 4 + 2] !== 1) continue;
      t[(i + j) * 4] += Math.round((t[i * 4] - t[(i + j) * 4]) / w) * w;
    }
  g.setAttribute('aTex', new THREE.BufferAttribute(t, 4));
  return g;
}
