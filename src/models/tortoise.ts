import * as THREE from 'three';
import { Detail, heroProp } from '../gfx/heroes';
import type { InkMat } from '../gfx/ink';
import { clamp, damp } from '../gfx/util';
import { Creature } from './creatures';

type Leg = { up: THREE.Group; foot: THREE.Group; back: boolean; s: number; hip: THREE.Vector3; low: THREE.Vector3; rest: THREE.Vector3 };
const _h = new THREE.Vector3(), _d = new THREE.Vector3(), _q = new THREE.Quaternion(), Z = new THREE.Vector3(0, 0, 1);

/** 금고 거북: 등딱지가 금고이고 앞의 숫자판이 마음이다. 무거워서 뛰지 않고 디디며, 겁나거나 막을 때는 머리와 다리를 등딱지로 집어넣는다 */
export class Tortoise extends Creature {
  private n: Record<string, THREE.Group>;
  private ink: InkMat;
  private legs: Leg[] = [];
  /** 목이 나온 자리와 숫자판이 보는 쪽 */
  private neck: THREE.Vector3;
  private face: THREE.Quaternion;
  private turn = 0;
  /** 숨은 정도(-는 목을 뺀 것), 몸이 내려앉은 정도, 발이 몸을 따라 미끄러진 거리 */
  private tuck = 0;
  private low = 0;
  private slip = 0;
  /** 목이 처진 정도 */
  private hang = 0;
  private glow = 0.24;
  private detail = new Detail(this.root, 2.19);
  constructor() {
    super();
    this.height = 2.0;
    this.radius = 1.0;
    this.hopF = 6;
    const P = heroProp('tortoise'), N = (this.n = P.nodes);
    this.ink = P.mat;
    // 크고 둥근 등딱지에 해가 허옇게 맺히지 않게
    P.mat.body.uniforms.uSpec.value = 0.3;
    this.mats.push(P.mat);
    this.neck = N.head.position.clone();
    this.face = N.dial.quaternion.clone();
    this.muzzle = N.dial;
    N.jaw.position.sub(N.head.position);
    N.head.add(N.jaw);
    this.body.add(N.tortoise, N.dial, N.head, N.tail);
    // 다리는 몸에 달리지만 발은 땅에 남는다
    for (const i of [0, 1]) for (const k of ['L', 'R']) {
      const up = N[`leg${i}${k}`], foot = N[`foot${i}${k}`], hip = up.position.clone(), low = foot.position.clone();
      this.body.add(up);
      this.root.add(foot);
      this.legs.push({ up, foot, back: i > 0, s: k === 'L' ? 1 : -1, hip, low, rest: low.clone().sub(hip) });
    }
    this.detail.add(this.root);
  }
  protected limbs(p: Creature['p'], dt: number) {
    const t = this.t, S = this.state, k = this.k, N = this.n, to = (v: number, x: number, r = 9) => damp(v, x, r, dt);
    const mad = S === 'windup' || S === 'strike' || S === 'cast', sad = S === 'stun' || S === 'down' || S === 'asleep', hide = S === 'guard' ? 1 : S === 'cower' ? 0.85 : S === 'down' ? 0.25 : 0;
    const walk = S === 'walk', joy = S === 'happy', f = t * this.hopF;
    // 큰 몸은 거의 눌리지 않고 천천히 기운다
    this.low = to(this.low, S === 'down' ? 0.2 : hide ? 0.17 * hide : S === 'windup' ? 0.06 * k : S === 'stun' ? 0.05 : 0, S === 'guard' ? 26 : 9);
    this.body.position.set(p.x * 0.6 + (walk ? Math.sin(f) * 0.02 : 0), (joy ? p.y * 0.5 : S === 'evade' ? p.y * 0.35 : walk ? Math.abs(Math.cos(f)) * 0.025 : S === 'cast' ? p.y * 0.4 : 0) - this.low, p.z);
    this.body.rotation.set(p.rx * (S === 'down' ? 0.1 : 0.4), p.ry * 0.15, walk ? Math.sin(f) * 0.03 : p.rz * (S === 'down' ? 0.12 : 0.35));
    const sq = 1 + (p.sq - 1) * 0.22;
    this.body.scale.set(1 / Math.sqrt(sq), sq, 1 / Math.sqrt(sq));
    // 머리: 겁나거나 막을 때 쑥 들어가고, 칠 때 앞으로 뻗어 문다
    const bite = S === 'strike' && this.st < this.lead + 0.12;
    this.tuck = to(this.tuck, hide ? hide : S === 'hurt' ? 0.7 : S === 'windup' ? 0.45 * k : bite ? -0.4 : 0, S === 'strike' || S === 'hurt' || S === 'guard' ? 28 : 9);
    this.hang = to(this.hang, S === 'down' ? 0.06 : S === 'stun' ? 0.05 : 0, 8);
    N.head.position.set(this.neck.x, this.neck.y - Math.max(0, this.tuck) * 0.03 - this.hang, this.neck.z - this.tuck * 0.36);
    const nod = S === 'stun' ? 0.3 : S === 'down' ? 0.34 : S === 'asleep' ? 0.3 : bite ? -0.12 : walk ? Math.sin(f * 2) * 0.05 : S === 'talk' ? Math.sin(t * 5) * 0.08 : joy ? -0.22 + Math.sin(t * 9) * 0.1 : S === 'cast' ? -0.25 : Math.sin(t * 1.1) * 0.04;
    N.head.rotation.set(to(N.head.rotation.x, nod), to(N.head.rotation.y, mad || sad || hide ? 0 : Math.sin(t * 0.53) * 0.16), to(N.head.rotation.z, S === 'stun' ? Math.sin(t * 3.2) * 0.22 : 0));
    const open = S === 'windup' ? 0.3 * k : S === 'strike' ? (this.st < this.lead ? 0.45 : 0.02) : S === 'cast' ? 0.3 : S === 'talk' ? Math.max(0, Math.sin(t * 11)) * 0.2 : joy ? 0.22 : S === 'hurt' ? 0.25 : S === 'stun' ? 0.14 : 0;
    N.jaw.rotation.x = to(N.jaw.rotation.x, open, 26);
    // 숫자판: 힘을 모으면 드르륵 돌고, 기절하면 헛돌고, 평소에는 가끔 한 칸씩 돌아간다
    if (mad || S === 'stun' || joy) this.turn += dt * (S === 'windup' ? 2 + k * 9 : S === 'stun' ? Math.sin(t * 2.3) * 5 : joy ? 5 : 7);
    else if (!sad) this.turn = to(this.turn, Math.round((this.turn + Math.sin(t * 0.7) * 0.35) / 0.6283) * 0.6283, 7);
    N.dial.quaternion.copy(this.face).multiply(_q.setFromAxisAngle(Z, -this.turn));
    N.tail.rotation.set(sad ? 0.2 : 0, Math.sin(t * (joy ? 10 : walk ? this.hopF : 1.6)) * (joy ? 0.4 : sad ? 0.02 : 0.14), 0);
    // 발은 땅을 딛고, 다리는 몸에서 발까지 기운다. 몸이 내려앉으면 다리가 등딱지 안으로 들어간다
    this.slip = to(this.slip, S === 'strike' ? p.z * 0.75 : S === 'windup' ? p.z * 0.85 : S === 'hurt' || S === 'evade' || S === 'guard' ? p.z : 0, 30);
    this.body.updateMatrix();
    for (const L of this.legs) {
      const a = f + (L.back ? Math.PI : 0) + (L.s > 0 ? 0 : Math.PI), up = walk ? Math.max(0, Math.sin(a)) : 0;
      L.foot.position.set(L.low.x + (S === 'down' || S === 'stun' ? L.s * 0.05 : 0) - L.s * hide * 0.03, L.low.y + up * 0.09 + Math.max(0, this.body.position.y) * (joy || S === 'evade' ? 1 : 0), L.low.z + (walk ? -Math.cos(a) * 0.12 : 0) + this.slip);
      L.foot.rotation.x = up * 0.3;
      _h.copy(L.hip).applyMatrix4(this.body.matrix);
      _d.copy(L.foot.position).sub(_h);
      const over = clamp(L.rest.length() - _d.length(), -0.16, 0.3);
      L.up.quaternion.copy(this.body.quaternion).invert().multiply(_q.setFromUnitVectors(_h.copy(L.rest).normalize(), _d.normalize()));
      L.up.position.set(L.hip.x - L.s * Math.max(0, over) * 0.75, L.hip.y + over, L.hip.z);
    }
    // 눈빛
    this.glow = to(this.glow, this.hushed || S === 'down' || S === 'asleep' ? 0 : S === 'stun' ? 0.16 : mad ? 0.6 : 0.24 + Math.sin(t * 2) * 0.03);
    const u = this.ink.body.uniforms;
    u.uGlow.value = this.glow;
    u.uOut.value = 1 - clamp(this.glow / 0.14);
    this.detail.mark();
  }
}
