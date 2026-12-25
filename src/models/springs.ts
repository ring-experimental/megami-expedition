/**
 * 옷자락·스카프·긴 머리의 흔들림. 마디 끝점을 세계 좌표에서 관성으로 움직이고, 쉬는 모양으로 되돌리는 힘과 중력·바람을 더한 뒤
 * 다리나 몸통에 파고들면 밀어낸다. 뼈의 -Y가 다음 마디를 본다. 인물이 크기를 바꾼 틀 안에 들어가도 같게 흔들리도록 길이와 힘에 세계 배율을 곱한다.
 */
import * as THREE from 'three';
import type { Spring } from '../gfx/heroes';
import { clamp, damp } from '../gfx/util';

/** 몸을 어림하는 캡슐: 두 점과 굵기 */
export type Capsule = { a: THREE.Object3D; pa: THREE.Vector3; b: THREE.Object3D; pb: THREE.Vector3; r: number };
type Node = { o: THREE.Object3D; q: THREE.Quaternion; len: number; cur: THREE.Vector3; prev: THREE.Vector3; axis: THREE.Vector3; /** 어미 뼈에서 본, 묶는 자세의 위쪽 */ up: THREE.Vector3 };
const STEP = 1 / 60;
const v0 = new THREE.Vector3(), v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), rest = new THREE.Vector3(), head = new THREE.Vector3(), ca = new THREE.Vector3(), cb = new THREE.Vector3(), up = new THREE.Vector3(), scl = new THREE.Vector3(), side = new THREE.Vector3();
const pq = new THREE.Quaternion(), wq = new THREE.Quaternion(), dq = new THREE.Quaternion(), qI = new THREE.Quaternion();

export class SpringChain {
  private n: Node[] = [];
  private left = 0;
  private fresh = true;
  /** 바닥의 높이(세계 좌표). 마디가 이 아래로 내려가지 않는다 */
  floor = -Infinity;
  /** 치마 기둥: 다리가 밀어 올린 각, 닿은 자리까지의 거리, 돌리는 축, 허리에서 본 쉬는 옆모습 [거리, 각] */
  private lean = 0;
  private knee = 0;
  private leanAt = new THREE.Vector3();
  private prof: [number, number][] = [];
  /** bind: 묶는 자세에서 어미 뼈의 세계 방향 */
  constructor(readonly o: Spring, nodes: THREE.Object3D[], private caps: Capsule[], bind = new THREE.Quaternion()) {
    const b = bind.clone();
    nodes.forEach((x, i) => {
      const last = i === nodes.length - 1;
      this.n.push({
        o: x, q: x.quaternion.clone(), len: last ? o.tip : nodes[i + 1].position.length(), cur: new THREE.Vector3(), prev: new THREE.Vector3(),
        axis: last ? new THREE.Vector3(0, -1, 0) : nodes[i + 1].position.clone().normalize(), up: new THREE.Vector3(0, 1, 0).applyQuaternion(b.clone().invert()),
      });
      b.multiply(x.quaternion);
    });
    if (o.ang === undefined) return;
    this.leanAt.set(-Math.cos(o.ang), 0, Math.sin(o.ang));
    const p = new THREE.Vector3(), q = new THREE.Quaternion();
    for (const n of this.n) {
      p.add(v0.copy(n.axis).multiplyScalar(n.len).applyQuaternion(q.multiply(n.q)));
      this.prof.push([Math.hypot(p.x, p.y, p.z), Math.atan2(p.x * Math.sin(o.ang) + p.z * Math.cos(o.ang), -p.y)]);
    }
  }
  reset() {
    this.fresh = true;
  }
  /** 다리가 닿을 자리의 치마를 미리 든다. legs: 골반에서 본 다리의 점들과 굵기 */
  drape(dt: number, legs: { p: THREE.Vector3; r: number }[]) {
    const a = this.o.ang!, s = Math.sin(a), c = Math.cos(a), at = this.n[0].o.position, side = this.prof, end = side[side.length - 1][0];
    let to = 0, knee = 0;
    for (const { p, r } of legs) {
      v0.copy(p).sub(at);
      const u = v0.x * s + v0.z * c, w = Math.abs(v0.x * c - v0.z * s), d = Math.hypot(u, v0.y);
      if (u <= 0 || w > 0.24 || d < 0.06 || d > end + 0.05) continue;
      let i = 0;
      while (i < side.length - 2 && side[i + 1][0] < d) i++;
      const [d0, a0] = side[i], [d1, a1] = side[i + 1], have = a0 + (a1 - a0) * clamp((d - d0) / (d1 - d0));
      const near = clamp((0.24 - w) / 0.11), x = (Math.atan2(u, -v0.y) + Math.asin(Math.min(1, r / d)) - have) * near * near * (3 - 2 * near) * clamp((end + 0.05 - d) / 0.1);
      if (x > to) (to = x), (knee = d);
    }
    to = Math.min(to, 1.45);
    this.lean = this.fresh ? to : damp(this.lean, to, to > this.lean ? 40 : 14, dt);
    if (to > 0.05) this.knee = knee;
  }
  /** 어미 뼈들의 세계 행렬이 최신이어야 한다 */
  update(dt: number, t: number, wind: number) {
    this.left = Math.min(this.left + dt, STEP * 3);
    let k = this.fresh ? 1 : 0;
    while (this.left >= STEP) (this.left -= STEP), k++;
    const o = this.o;
    this.n[0].o.parent!.matrixWorld.decompose(v0, pq, scl);
    const S = scl.y, r = o.r * S;
    // 치마는 다리에 밀려도 옆으로 미끄러지지 않는다
    const out = o.ang === undefined ? undefined : side.copy(this.leanAt).applyQuaternion(pq);
    for (const [i, n] of this.n.entries()) {
      const par = n.o.parent!, len = n.len * S;
      head.copy(n.o.position).applyMatrix4(par.matrixWorld);
      wq.copy(pq);
      if (!i && this.lean > 1e-3) wq.multiply(dq.setFromAxisAngle(this.leanAt, this.lean));
      wq.multiply(n.q);
      if (o.hang) {
        // 어미가 기운 만큼 되돌려, 똑바로 서 있을 때의 모양으로 늘어뜨린다
        up.copy(n.up).applyQuaternion(pq);
        // 무릎에 얹힌 치마는 무릎까지는 곧게, 그 너머만 늘어진다
        const a = i && this.lean > 0.05 && this.prof[i - 1][0] < this.knee ? 0 : Math.acos(clamp(up.y, -1, 1));
        if (a > 1e-3) wq.premultiply(dq.setFromAxisAngle(v0.set(-up.z, 0, up.x).normalize(), Math.min(a * o.hang, o.lim ?? 3)));
      }
      rest.copy(n.axis).applyQuaternion(wq);
      if (this.fresh || head.distanceToSquared(n.cur) > (len + 0.9) ** 2) {
        n.cur.copy(head).addScaledVector(rest, len);
        n.prev.copy(n.cur);
      }
      for (let s = 0; s < k; s++) {
        v0.copy(n.cur).sub(n.prev).multiplyScalar(1 - o.drag);
        n.prev.copy(n.cur);
        n.cur.add(v0).addScaledVector(v1.copy(head).addScaledVector(rest, len).sub(n.cur), o.stiff);
        if (!o.hang) n.cur.y -= o.grav * 0.0012 * S;
        if (o.wind) {
          const w = o.wind * wind * 0.0009 * S;
          n.cur.x += Math.sin(t * 1.7 + i * 0.8 + head.z * 0.6) * w + Math.sin(t * 4.1 - i * 1.3) * w * 0.7;
          n.cur.z += Math.cos(t * 1.3 + i * 0.7 + head.x * 0.6) * w - w * 0.6;
          n.cur.y += Math.sin(t * 3.3 - i * 1.1) * w * 0.6;
        }
        for (const c of this.caps) push(n.cur, c, S, r, out);
        n.cur.y = Math.max(n.cur.y, this.floor + r);
        n.cur.sub(head).setLength(len).add(head);
      }
      v2.copy(n.cur).sub(head).normalize();
      if (o.bend) {
        // 한 마디만 크게 꺾이지 않게, 쉬는 모양에서 벗어난 각을 부드럽게 누른다
        const a = Math.acos(clamp(v2.dot(rest), -1, 1));
        if (a > 0.02) n.cur.copy(v2.applyQuaternion(dq.setFromUnitVectors(v2, rest).slerp(qI, (o.bend * Math.tanh(a / o.bend)) / a))).multiplyScalar(len).add(head);
      }
      wq.premultiply(dq.setFromUnitVectors(rest, v2));
      n.o.quaternion.copy(pq).invert().multiply(wq);
      n.o.updateMatrix();
      n.o.matrixWorld.multiplyMatrices(par.matrixWorld, n.o.matrix);
      pq.copy(wq);
    }
    this.fresh = false;
  }
}
/** 캡슐 밖으로 밀어낸다. S: 세계 배율, not: 밀지 않을 방향 */
function push(p: THREE.Vector3, c: Capsule, S: number, r: number, not?: THREE.Vector3) {
  ca.copy(c.pa).applyMatrix4(c.a.matrixWorld);
  cb.copy(c.pb).applyMatrix4(c.b.matrixWorld);
  v1.copy(cb).sub(ca);
  const h = Math.min(1, Math.max(0, v2.copy(p).sub(ca).dot(v1) / Math.max(v1.lengthSq(), 1e-9)));
  v1.multiplyScalar(h).add(ca);
  v2.copy(p).sub(v1);
  const d = v2.length(), R = c.r * S + r;
  if (d >= R || d < 1e-5) return;
  v2.multiplyScalar((R - d) / d);
  if (not) v2.addScaledVector(not, -v2.dot(not));
  p.add(v2);
}
