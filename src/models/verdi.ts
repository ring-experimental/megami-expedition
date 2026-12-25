/**
 * 베르디: 녹청 연대의 사자. 램프 위스프와 같은 등롱(wisp.glb)이지만 놋쇠에 녹청이 앉았고, 창백한 초록 불꽃이 엄한 얼굴을 하고 있다.
 * 한쪽 날개는 부러져 톱니만 남았고, 손잡이 고리에는 전신 키를 사슬로 매달았다. 모양과 자리는 초상(portraits/verdi.webp)에서 재었다.
 */
import * as THREE from 'three';
import type { LampLook } from '../gfx/flame';
import { C, Geo, inkMesh } from '../gfx/geo';
import { Detail, pare } from '../gfx/heroes';
import { Wisp, type WispLook } from './creatures';

const LAMP: LampLook = {
  fire: [[[0.44, 0.67, 0.44], [0.05, 0.17, 0.11]], [[0.61, 0.79, 0.53], [0.1, 0.36, 0.2]], [[0.75, 0.87, 0.64], [0.24, 0.6, 0.3]], [[0.86, 0.94, 0.76], [0.56, 0.87, 0.44]]],
  line: [[0.16, 0.27, 0.15], [0.02, 0.07, 0.04]], halo: [[0.5, 0.86, 0.46], [0.2, 0.62, 0.32]],
  ink: [[0.12, 0.17, 0.09], [0.02, 0.05, 0.03]], glint: [0.93, 0.99, 0.84], glare: [0.9, 1.5, 0.6], mouth: [0.12, 0.17, 0.09],
  back: [[0.25, 0.265, 0.18], [0.13, 0.14, 0.1], [0.5, 0.7, 0.34]], front: [[0.88, 1, 0.86], [0.12, 0.128, 0.098]],
  stern: true, split: true, tall: 0.78, lift: 0.1, crack: [0.72, 0.76, 0.64],
};
const RUST = '#9cb48b';
const VERDIGRIS: WispLook = { lamp: LAMP, light: '#a4e08f', lit: '#b9d98a', patina: { c: RUST, k: 0.6 } };

/** 부러진 날개에 남길 톱니의 반지름 */
const COG = 0.0635;
/** 성한 날개의 깃에서 뜯겨 나간 자리: 톱니 축에서 본 [가로, 높이, 반지름] */
const TORN = [[0.143, 0.1935, 0.008], [0.17, 0.216, 0.005], [0.1875, 0.209, 0.0065], [0.174, 0.178, 0.008], [0.16, 0.163, 0.005], [0.153, 0.139, 0.0065], [0.1725, 0.145, 0.005], [0.181, 0.123, 0.0065], [0.156, 0.105, 0.007], [0.15, 0.0825, 0.0065], [0.17, 0.072, 0.0055], [0.143, 0.055, 0.0065], [0.118, 0.044, 0.006], [0.134, 0.021, 0.0055], [0.093, 0.01, 0.005]];
/** 사슬 고리의 한가운데: 손잡이 고리에서 바깥으로 휘어 내려간다. [가로, 높이] */
const LINKS = [[0.0488, 0.9536], [0.0714, 0.938], [0.0914, 0.9295], [0.1091, 0.9207], [0.1238, 0.9075], [0.1335, 0.8913], [0.1423, 0.8734], [0.1523, 0.8566]];
/** 열 배로 짓고 줄여 쓴다. 외곽선용 법선을 0.5mm 칸으로 모으기 때문이다 (gfx/geo.ts) */
const X = 10;
const shapes: Record<string, THREE.BufferGeometry> = {};
/** 등롱의 조각에서 면을 골라 남긴다. 한 번 고른 것은 다시 쓴다 */
function trim(n: THREE.Object3D, name: string, keep: (x: number, y: number) => boolean) {
  for (const m of n.children as THREE.Mesh[]) m.geometry = shapes[name] ??= pare(m.geometry, (p) => keep(p.x * m.scale.x, p.y * m.scale.x));
}

/** 부러진 날개의 밑동: 꺾인 뼈와 뜯기고 남은 깃 */
function stub() {
  const p = (q: [number, number][]) => q.map(([x, y]): [number, number] => [x * X, y * X]);
  return new Geo()
    .poly(p([[0.012, 0.046], [0.0195, 0.0605], [0.0225, 0.0755], [0.026, 0.066], [0.0284, 0.0705], [0.0292, 0.0505], [0.024, 0.042]]), 0.01 * X, { c: C.brass, m: 1, p: [0, 0, -0.002 * X] }, 0.001 * X)
    .poly(p([[0.0275, 0.048], [0.0298, 0.0672], [0.0335, 0.0645], [0.0364, 0.0692], [0.0402, 0.0595], [0.038, 0.0515], [0.033, 0.0445]]), 0.005 * X, { c: C.copper, m: 1, p: [0, 0, 0.004 * X] }, 0.0008 * X)
    .tor(0.003 * X, 0.001 * X, { c: C.brassHi, m: 1, p: [0.0338 * X, 0.0585 * X, 0.0075 * X] }, Math.PI * 2, 14)
    .build();
}
/** 매달린 자리에서 본 사슬 */
function chain() {
  const b = new Geo(), [x0, y0] = LINKS[0], q = new THREE.Quaternion(), roll = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), to = new THREE.Vector3();
  LINKS.forEach(([x, y], i) => {
    const a = LINKS[Math.max(0, i - 1)], c = LINKS[Math.min(LINKS.length - 1, i + 1)];
    q.setFromUnitVectors(Y, to.set(c[0] - a[0], c[1] - a[1], 0).normalize()).multiply(roll.setFromAxisAngle(Y, i % 2 ? 0.35 : 1.75));
    b.add(new THREE.TorusGeometry(0.0078 * X, 0.0026 * X, 8, 18), { c: C.brass, m: 1, p: [(x - x0) * X, (y - y0) * X, 0], q, s: [1, 1.55, 1] });
  });
  return b.build();
}
/** 전신 키. 받침판이 -Y로 늘어지고 +X가 손잡이 쪽이다 */
function key() {
  const m = 1, R: [number, number, number] = [0, 0, -Math.PI / 2], at = (x: number, y: number, z = 0): [number, number, number] => [x * X, y * X, z * X], k = (v: number) => v * X;
  const b = new Geo().rbox(k(0.009), k(0.1), k(0.036), { c: C.brass, m, p: at(0, -0.05) }, 0.12);
  // 지렛대를 받치는 두 뺨과 축
  for (const s of [1, -1]) b.rbox(k(0.024), k(0.024), k(0.005), { c: C.brass, m, p: at(0.0155, -0.034, s * 0.0105) }, 0.2).cyl(k(0.005), k(0.005), k(0.004), { c: C.brassHi, m, p: at(0.021, -0.034, s * 0.0145), r: [Math.PI / 2, 0, 0] }, 12);
  b.cyl(k(0.003), k(0.003), k(0.028), { c: C.brassDk, m, p: at(0.021, -0.034), r: [Math.PI / 2, 0, 0] }, 8);
  // 지렛대, 접점 나사 둘, 손가락 단추, 용수철
  b.tube([at(0.029, 0.018), at(0.029, -0.012), at(0.026, -0.036), at(0.03, -0.062), at(0.034, -0.084), at(0.037, -0.104)], k(0.0048), { c: C.brass, m }, 24);
  const knob = (x0: number, x1: number, y: number, r: number, head: number, h: number) => b.cyl(k(r), k(r), k(x1 - x0), { c: C.brassDk, m, p: at((x0 + x1) / 2, y), r: R }, 10).cyl(k(head), k(head * 0.9), k(h), { c: C.brassHi, m, p: at(x1, y), r: R }, 18);
  knob(0.03, 0.05, 0.006, 0.0036, 0.0088, 0.0065);
  knob(0.028, 0.042, -0.02, 0.0026, 0.0052, 0.004);
  knob(0.036, 0.056, -0.096, 0.004, 0.0145, 0.0068);
  b.cyl(k(0.0034), k(0.0034), k(0.024), { c: C.brassDk, m, p: at(0.016, -0.068), r: R }, 8);
  b.tube(Array.from({ length: 41 }, (_, i) => at(0.0055 + (i / 40) * 0.021, -0.068 + Math.cos((i / 8) * Math.PI * 2) * 0.0085, Math.sin((i / 8) * Math.PI * 2) * 0.0085)), k(0.0016), { c: C.brassHi, m }, 90);
  return b.tor(k(0.0062), k(0.0022), { c: C.brass, m, p: at(0.004, 0.004), r: [0, Math.PI / 2, 0] }, Math.PI * 2, 16).build();
}

export class Verdi extends Wisp {
  private chain = new THREE.Group();
  private key = new THREE.Group();
  /** 둘레를 도는 두 고리의 기울기: 초상처럼 얼굴 아래에서 X자로 엇갈린다 */
  private tilt: THREE.Quaternion[] = [];
  constructor() {
    super(VERDIGRIS);
    const metal = (k: number) => this.mat({ dens: 34, line: 2, patina: { c: RUST, k } }), wing = this.wings[1], mat = metal(0.5), rim = metal(0.28);
    // 오른쪽(+X) 날개는 톱니만 남긴다
    trim(wing, 'cog', (x, y) => Math.hypot(x, y) < COG);
    trim(this.wings[0], 'wing', (x, y) => !TORN.some(([u, v, r]) => Math.hypot(-x - u, y - v) < r));
    const root = inkMesh((shapes.stub ??= stub()), mat);
    root.scale.setScalar(1 / X);
    wing.add(root);
    this.rings.forEach((r, i) => {
      const s = i ? -1 : 1, u = new THREE.Vector3(0.8 * s, 0.6, 0), w = new THREE.Vector3(0.162 * s, -0.216, 0.963).normalize();
      this.tilt.push(new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(u, w, u.clone().cross(w))));
      r.clear();
      r.add(inkMesh((shapes.hoop ??= new Geo().add(new THREE.TorusGeometry(0.5, 0.0108, 12, 96), { c: C.brass, m: 1 }).build()), rim));
      r.position.y = 0.4;
      r.scale.setScalar(0.88);
    });
    this.chain.position.set(LINKS[0][0], LINKS[0][1], 0);
    this.chain.add(inkMesh((shapes.chain ??= chain()), mat));
    const end = LINKS[LINKS.length - 1];
    this.key.position.set(end[0] - LINKS[0][0] - 0.004, end[1] - LINKS[0][1] + 0.002, 0);
    this.key.add(inkMesh((shapes.key ??= key()), mat));
    this.key.rotation.order = 'ZYX';
    for (const g of [this.chain, this.key]) g.children[0].scale.setScalar(1 / X);
    this.chain.add(this.key);
    this.body.add(this.chain);
    // 날개를 자르고 키를 단 다음에 다시 센다
    this.detail = new Detail(this.root, 1.15);
    this.detail.add(this.body);
  }
  protected limbs(p: Parameters<Wisp['limbs']>[0], dt: number) {
    super.limbs(p, dt);
    const t = this.t;
    this.rings.forEach((r, i) => r.quaternion.copy(this.tilt[i]).multiply(_q.setFromAxisAngle(_z, t * (i ? -0.5 : 0.4) + i * 2)));
    // 성한 날개는 무겁게 젓고, 톱니만 남은 쪽은 움찔거린다
    this.wings[0].rotation.z = -(Math.sin(t * 4.4) * 0.16 + 0.06);
    this.wings[1].rotation.z = Math.sin(t * 4.4 + 0.5) * 0.05 + Math.max(0, Math.sin(t * 0.9) - 0.9) * Math.sin(t * 40);
    // 사슬과 키는 몸이 기울어도 아래로 늘어지고, 키가 한 박자 늦게 따라온다
    this.chain.rotation.set(Math.sin(t * 1.3) * 0.08 - p.rx * 0.7, 0, Math.sin(t * 1.7) * 0.07 - p.rz * 0.7);
    this.key.rotation.set(Math.sin(t * 1.3 - 0.8) * 0.12, -0.7, 0.42 + Math.sin(t * 1.7 - 0.9) * 0.12);
  }
}
const _q = new THREE.Quaternion(), _z = new THREE.Vector3(0, 0, 1);
