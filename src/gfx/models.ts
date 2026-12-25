/**
 * 배경 모델의 조각들. public/models의 GLB를 시작할 때 한 번 받아 두고 이름으로 꺼내 쓴다.
 * 원본은 Poly Haven과 Poly Pizza의 CC0 모델이고(docs/ASSETS.md), tools/process-models.mjs가 가볍게 바꾸고 그림체에 맞춰 다시 칠한다.
 * 재질은 모두 inkMat이라 손으로 만든 인물·소품과 같은 방식으로 그려진다.
 */
import * as THREE from 'three';
import { inkInstances, inkMesh, type Spot } from './geo';
import { inkMat, type InkMat } from './ink';
import { loadGltf } from './load';

/** CC0 모델에서 만든 배경 GLB. 인물과 나머지 소품은 core/assets.ts가 읽는다 */
export const PART_FILES = ['belfry', 'chest', 'crates', 'crystals', 'lamp', 'pipes', 'rest', 'rocks', 'tower', 'tree_a', 'tree_b', 'tree_c', 'watch', 'wood'] as const;
export type Part = { geo: THREE.BufferGeometry; mat: InkMat; line: boolean; depth?: THREE.Material };
const lib = new Map<string, Map<string, Part>>();
/** GLB 재질의 extras. 없는 값은 기본값을 쓴다 */
type Extra = { dens?: number; line?: number; sway?: number; cut?: boolean; metal?: number; glow?: number; hatch?: number; side?: 2 };
/** 키가 커서 주인공을 가릴 수 있는 것들 */
const TALL = /^(tree|rocks|watch|pipes|tower)/;

/** 압축된 속성을 실수로 풀고 노드의 변환을 적용한다. 같은 자리의 법선을 모아 외곽선용 법선(aON)도 만든다 */
function bake(src: THREE.BufferGeometry, M: THREE.Matrix4, line: boolean) {
  const g = new THREE.BufferGeometry();
  for (const [k, size] of [['position', 3], ['normal', 3], ['uv', 2], ['color', 3]] as const) {
    const a = src.attributes[k];
    if (!a) continue;
    const f = new Float32Array(a.count * size);
    for (let i = 0; i < a.count; i++) for (let c = 0; c < size; c++) f[i * size + c] = a.getComponent(i, c);
    g.setAttribute(k, new THREE.BufferAttribute(f, size));
  }
  g.setIndex(src.index);
  g.applyMatrix4(M);
  if (line) {
    const p = g.attributes.position.array, n = g.attributes.normal.array;
    const on = new Float32Array(p.length), at = new Map<number, number>(), sum: number[] = [], to = new Int32Array(p.length / 3);
    for (let i = 0; i < to.length; i++) {
      const [x, y, z] = [0, 1, 2].map((c) => Math.round(p[i * 3 + c] * 1000) + 100000);
      const key = (x * 200000 + y) * 200000 + z;
      let k = at.get(key);
      if (k === undefined) {
        at.set(key, (k = sum.length));
        sum.push(0, 0, 0);
      }
      to[i] = k;
      for (let c = 0; c < 3; c++) sum[k + c] += n[i * 3 + c];
    }
    for (let i = 0; i < to.length; i++) {
      const k = to[i], l = Math.hypot(sum[k], sum[k + 1], sum[k + 2]) || 1;
      for (let c = 0; c < 3; c++) on[i * 3 + c] = sum[k + c] / l;
    }
    g.setAttribute('aON', new THREE.BufferAttribute(on, 3));
  }
  g.computeBoundingSphere();
  return g;
}

export async function loadParts(renderer: THREE.WebGLRenderer, step: () => void) {
  await Promise.all(PART_FILES.map(async (f) => {
    const { scene } = await loadGltf(`./models/${f}.glb`);
    scene.updateMatrixWorld(true);
    const parts = new Map<string, Part>();
    const mats = new Map<THREE.Material, Pick<Part, 'mat' | 'depth' | 'line'>>();
    scene.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      const m = o.material as THREE.MeshStandardMaterial;
      const e = m.userData as Extra;
      const plain = !o.geometry.attributes.color;
      let k = mats.get(m);
      if (!k) {
        const map = m.map ?? undefined;
        if (map) {
          map.anisotropy = 4;
          renderer.initTexture(map); // 처음 보이는 순간에 멈칫하지 않게 미리 올린다
        }
        const mat = inkMat({ map, plain, cut: e.cut, dens: e.dens ?? 6, line: e.line ?? 2.2, sway: e.sway, side: e.side, see: TALL.test(f), mat: [e.metal ?? 1, e.glow ?? 0, e.hatch ?? 1] });
        k = { mat, line: !e.cut && e.line !== 0, depth: e.cut ? new THREE.MeshDepthMaterial({ map: map ?? null, alphaTest: 0.4, side: THREE.DoubleSide }) : undefined };
        mats.set(m, k);
      }
      parts.set(o.name, { geo: bake(o.geometry, o.matrixWorld, k.line), ...k });
    });
    lib.set(f, parts);
    step();
  }));
}

export function part(id: string, name: string): Part {
  const p = lib.get(id)?.get(name);
  if (!p) throw new Error(`모델이 없습니다: ${id}/${name}`);
  return p;
}
export const partNames = (id: string) => [...(lib.get(id)?.keys() ?? [])];

/** 조각들을 한 벌로 세운다 */
export function model(id: string, names: string[], o: { shadow?: boolean; line?: boolean; recv?: boolean } = {}) {
  const g = new THREE.Group();
  for (const n of names) {
    const p = part(id, n);
    g.add(inkMesh(p.geo, p.mat, { ...o, line: (o.line ?? true) && p.line, depth: p.depth }));
  }
  return g;
}
/** 톱니처럼 게임에서 만드는 황동에 입히는 금속 무늬 */
let _metal: THREE.Texture | undefined;
export function metalTex() {
  if (!_metal) {
    _metal = new THREE.TextureLoader().load('./models/metal.webp');
    _metal.colorSpace = THREE.SRGBColorSpace;
    _metal.wrapS = _metal.wrapT = THREE.RepeatWrapping;
    _metal.anisotropy = 8;
  }
  return _metal;
}
/** 조각들을 한 벌로 묶어 여러 곳에 놓는다 */
export function scatter(id: string, names: string[], xf: Spot[], o: { shadow?: boolean; line?: boolean } = {}) {
  const g = new THREE.Group();
  if (xf.length) for (const n of names) {
    const p = part(id, n);
    g.add(inkInstances(p.geo, p.mat, xf, { ...o, line: (o.line ?? true) && p.line, depth: p.depth }));
  }
  return g;
}
/** 생김새가 다른 조각을 번갈아 놓는다 */
export function mix(id: string, names: string[], xf: Spot[], o: { shadow?: boolean; line?: boolean } = {}) {
  const g = new THREE.Group();
  names.forEach((n, k) => g.add(scatter(id, [n], xf.filter((_, i) => i % names.length === k), o)));
  return g;
}
