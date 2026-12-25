/** 기본 도형을 색·재질 속성과 함께 한 덩어리로 합치는 빌더. 관절 하나 = 메시 하나(+외곽선 하나). */
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import type { InkMat } from './ink';

type V3 = [number, number, number];
export type Prim = {
  /** 색 */ c: string; /** 금속 0..1 */ m?: number; /** 발광 0..1 */ g?: number; /** 해칭 0..1 */ h?: number; /** 텍스처 적용 */ t?: boolean;
  p?: V3; r?: V3; /** r 대신 쿼터니언 */ q?: THREE.Quaternion; s?: number | V3; flat?: boolean;
};
export const C = {
  brass: '#c9973a', brassHi: '#e6bd5c', brassDk: '#8a6326', copper: '#b8673a', iron: '#34333a', ironDk: '#1d1c21', steel: '#8f97a3', leather: '#5e3b22',
  bone: '#efe6d2', cream: '#e9dcc0', wood: '#6a4a30', stone: '#a4977f', red: '#b72c30', navy: '#263556', purple: '#5b3d8a', skin: '#f2c39c', patina: '#5e7a5a', ink: '#14110d',
};

const _m = new THREE.Matrix4();
const _q = new THREE.Quaternion();
const _e = new THREE.Euler();
const _c = new THREE.Color();

const ccw = (pts: [number, number][]) => {
  let a = 0;
  pts.forEach(([x, y], i) => {
    const [u, v] = pts[(i + 1) % pts.length];
    a += x * v - u * y;
  });
  return a < 0 ? [...pts].reverse() : pts;
};
export class Geo {
  private parts: THREE.BufferGeometry[] = [];
  add(g0: THREE.BufferGeometry, o: Prim) {
    let g = g0.index ? g0.toNonIndexed() : g0.clone();
    if (o.flat) g.computeVertexNormals();
    for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal') g.deleteAttribute(k);
    g.morphAttributes = {};
    // 외곽선용: 같은 위치의 법선을 평균내어 모서리가 벌어지지 않게
    const pos = g.attributes.position;
    const nor = g.attributes.normal;
    const acc = new Map<string, V3>();
    const key = (i: number) => `${Math.round(pos.getX(i) * 2000)},${Math.round(pos.getY(i) * 2000)},${Math.round(pos.getZ(i) * 2000)}`;
    for (let i = 0; i < pos.count; i++) {
      const k = key(i);
      const a = acc.get(k) ?? [0, 0, 0];
      a[0] += nor.getX(i);
      a[1] += nor.getY(i);
      a[2] += nor.getZ(i);
      acc.set(k, a);
    }
    const on = new Float32Array(pos.count * 3);
    const col = new Float32Array(pos.count * 3);
    const mat = new Float32Array(pos.count * 4);
    _c.set(o.c);
    for (let i = 0; i < pos.count; i++) {
      const a = acc.get(key(i))!;
      const l = Math.hypot(a[0], a[1], a[2]) || 1;
      on[i * 3] = a[0] / l;
      on[i * 3 + 1] = a[1] / l;
      on[i * 3 + 2] = a[2] / l;
      col[i * 3] = _c.r;
      col[i * 3 + 1] = _c.g;
      col[i * 3 + 2] = _c.b;
      mat[i * 4] = o.m ?? 0;
      mat[i * 4 + 1] = o.g ?? 0;
      mat[i * 4 + 2] = o.h ?? 1;
      mat[i * 4 + 3] = o.t ? 1 : 0;
    }
    g.setAttribute('aON', new THREE.BufferAttribute(on, 3));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    g.setAttribute('aMat', new THREE.BufferAttribute(mat, 4));
    const s = o.s ?? 1;
    _m.compose(
      new THREE.Vector3(...(o.p ?? [0, 0, 0])),
      o.q ?? _q.setFromEuler(_e.set(...(o.r ?? [0, 0, 0]), 'XYZ')),
      typeof s === 'number' ? new THREE.Vector3(s, s, s) : new THREE.Vector3(...s),
    );
    g.applyMatrix4(_m);
    // applyMatrix4는 aON을 모르므로 직접 회전
    const nm = new THREE.Matrix3().getNormalMatrix(_m);
    const v = new THREE.Vector3();
    for (let i = 0; i < pos.count; i++) {
      v.set(on[i * 3], on[i * 3 + 1], on[i * 3 + 2]).applyMatrix3(nm).normalize();
      on[i * 3] = v.x;
      on[i * 3 + 1] = v.y;
      on[i * 3 + 2] = v.z;
    }
    this.parts.push(g);
    return this;
  }
  box(w: number, h: number, d: number, o: Prim) { return this.add(new THREE.BoxGeometry(w, h, d), o); }
  /** 모서리를 살짝 굴린 상자 */
  rbox(w: number, h: number, d: number, o: Prim, b = 0.12) { return this.add(new RoundedBoxGeometry(w, h, d, 2, Math.min(w, h, d) * b * 2), o); }
  ball(r: number, o: Prim, seg = 20) { return this.add(new THREE.SphereGeometry(r, seg, Math.ceil(seg * 0.7)), o); }
  /** 위쪽만 남긴 반구 (a = 덮는 각도 비율 0..1) */
  dome(r: number, a: number, o: Prim, seg = 22) { return this.add(new THREE.SphereGeometry(r, seg, 12, 0, Math.PI * 2, 0, Math.PI * a), o); }
  cyl(rt: number, rb: number, h: number, o: Prim, seg = 18, open = false) { return this.add(new THREE.CylinderGeometry(rt, rb, h, seg, 1, open), o); }
  cone(r: number, h: number, o: Prim, seg = 10) { return this.add(new THREE.ConeGeometry(r, h, seg), o); }
  tor(R: number, r: number, o: Prim, arc = Math.PI * 2, seg = 26) { return this.add(new THREE.TorusGeometry(R, r, 8, seg, arc), o); }
  cap(r: number, len: number, o: Prim) { return this.add(new THREE.CapsuleGeometry(r, len, 5, 12), o); }
  /** 단면은 어느 방향으로 적어도 된다(바깥을 향하도록 자동으로 뒤집는다) */
  lathe(pts: [number, number][], o: Prim, seg = 28) { return this.add(new THREE.LatheGeometry(ccw(pts).map(([x, y]) => new THREE.Vector2(x, y)), seg), o); }
  tube(pts: V3[], r: number, o: Prim, seg = 20, closed = false) {
    return this.add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)), closed), seg, r, 8, closed), o);
  }
  poly(pts: [number, number][], depth: number, o: Prim, bevel = 0) {
    const s = new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x, y)));
    const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 1, curveSegments: 6 });
    g.translate(0, 0, -depth / 2);
    return this.add(g, o);
  }
  /** 톱니바퀴 (XY 평면) */
  gear(R: number, teeth: number, depth: number, o: Prim, hole = 0.4, tooth = 0.16) {
    const s = new THREE.Shape();
    const n = teeth * 4;
    for (let i = 0; i <= n; i++) {
      const a = (i / n) * Math.PI * 2;
      const r = i % 4 === 1 || i % 4 === 2 ? R : R * (1 - tooth);
      const w = i % 4 === 0 || i % 4 === 3 ? 0 : (i % 4 === 1 ? 0.05 : -0.05) / teeth;
      const x = Math.cos(a + w * 6) * r;
      const y = Math.sin(a + w * 6) * r;
      if (i) s.lineTo(x, y);
      else s.moveTo(x, y);
    }
    if (hole > 0) {
      const p = new THREE.Path();
      p.absarc(0, 0, R * hole, 0, Math.PI * 2, true);
      s.holes.push(p);
    }
    const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelSize: R * 0.02, bevelThickness: depth * 0.12, bevelSegments: 1, curveSegments: 20 });
    g.translate(0, 0, -depth / 2);
    return this.add(g, o);
  }
  build() {
    const g = mergeGeometries(this.parts, false)!;
    g.computeBoundingSphere();
    this.parts = [];
    return g;
  }
  mesh(mat: InkMat, o: { shadow?: boolean; line?: boolean; recv?: boolean } = {}) {
    return inkMesh(this.build(), mat, o);
  }
}

type PlaceOpts = { shadow?: boolean; line?: boolean; /** 그림자용 재질(잎처럼 구멍 뚫린 것) */ depth?: THREE.Material };
export function inkMesh(g: THREE.BufferGeometry, mat: InkMat, o: PlaceOpts & { recv?: boolean } = {}) {
  const m = new THREE.Mesh(g, mat.body);
  if (o.depth) m.customDepthMaterial = o.depth;
  m.castShadow = o.shadow ?? true;
  m.receiveShadow = o.recv ?? true;
  if (o.line !== false) {
    const l = new THREE.Mesh(g, mat.line);
    l.name = 'line';
    m.add(l);
  }
  return m;
}

export type Spot = { p: V3; ry?: number; s?: number | V3; rx?: number; rz?: number; /** 곱할 색 */ c?: string };
/** 같은 모양을 여러 개 배치 */
export function inkInstances(g: THREE.BufferGeometry, mat: InkMat, xf: Spot[], o: PlaceOpts = {}) {
  const grp = new THREE.Group();
  const mk = (material: THREE.Material) => {
    const im = new THREE.InstancedMesh(g, material, xf.length);
    xf.forEach((x, i) => {
      const s = x.s ?? 1;
      _m.compose(new THREE.Vector3(...x.p), _q.setFromEuler(_e.set(x.rx ?? 0, x.ry ?? 0, x.rz ?? 0, 'YXZ')), typeof s === 'number' ? new THREE.Vector3(s, s, s) : new THREE.Vector3(...s));
      im.setMatrixAt(i, _m);
    });
    im.instanceMatrix.needsUpdate = true;
    im.computeBoundingSphere();
    return im;
  };
  const body = mk(mat.body);
  if (xf.some((x) => x.c)) xf.forEach((x, i) => body.setColorAt(i, _c.set(x.c ?? '#ffffff')));
  body.castShadow = o.shadow ?? true;
  body.receiveShadow = true;
  if (o.depth) body.customDepthMaterial = o.depth;
  grp.add(body);
  if (o.line !== false) grp.add(mk(mat.line));
  return grp;
}
