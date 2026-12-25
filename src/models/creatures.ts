/** 기령(몬스터) 7종. 몸짓은 공용 수치(crouch·lunge·limb)로 표현하고, 각 종이 그 수치를 자기 몸으로 해석한다. */
import * as THREE from 'three';
import { C, Geo } from '../gfx/geo';
import { Detail, heroMat, heroModel } from '../gfx/heroes';
import { G, NOISE, glassMat, glowMat, type InkMat } from '../gfx/ink';
import { artTex } from '../gfx/sky';
import { clamp, damp, ease, lerp } from '../gfx/util';
import { Actor, Biped, type Pose } from './actor';
import { buildRig } from './hero';
import type { SpringChain } from './springs';

/** a: 공격 부위(-1 당김 … +1 내지름), sq: 눌림 */
type CP = { x: number; y: number; z: number; rx: number; ry: number; rz: number; sq: number; a: number; b: number };
const ZERO: CP = { x: 0, y: 0, z: 0, rx: 0, ry: 0, rz: 0, sq: 1, a: 0, b: 0 };

export abstract class Creature extends Actor {
  p: CP = { ...ZERO };
  protected hopA = 0.1;
  protected hopF = 7;
  /** strike가 닿기까지의 시간. 게임이 타격 0.08초 전에 휘두르기를 시작한다 (battle.ts, anim/actorAnim.ts) */
  lead = 0.08;
  eye?: { uniforms: Record<string, THREE.IUniform> };
  protected eyeC = new THREE.Color('#ff4a2a');
  hushed = false;
  protected targets(): Partial<CP> {
    const t = this.t;
    const s = this.st;
    const k = this.k;
    switch (this.state) {
      case 'windup':
        return { z: -0.22 * k, rx: -0.26 * k, sq: 1 - 0.16 * k, a: -k, b: k, x: k > 0.6 ? Math.sin(t * 60) * 0.012 : 0 };
      case 'strike': {
        const go = this.lead - 0.075;
        if (s < go) return { z: -0.26, rx: -0.3, sq: 0.84, a: -1.15, b: 1 };
        if (s < this.lead + 0.1) return { z: 0.55, rx: 0.34, sq: 1.16, a: 1, b: 0.4 };
        return { z: 0.12, rx: 0.06, sq: 1, a: 0.2, b: 0 };
      }
      case 'hurt':
        return { z: -0.3 * (1 - clamp(s / 0.35)), rx: -0.35 * (1 - clamp(s / 0.35)), sq: 0.86, a: 0.3 };
      case 'stun':
        return { y: -0.04, rx: 0.24, rz: Math.sin(t * 3.2) * 0.16, sq: 0.9, a: 0.45, b: -1 };
      case 'down':
        return { y: -0.12, rx: 0.5, rz: 0.55, sq: 0.7, a: 0.6, b: -1 };
      case 'happy':
        return { y: Math.abs(Math.sin(t * 8)) * 0.22, rz: Math.sin(t * 8) * 0.1, sq: 1 + Math.sin(t * 16) * 0.06, a: -0.5 };
      case 'cower':
        return { rx: 0.2, sq: 0.82 + Math.sin(t * 34) * 0.015, x: Math.sin(t * 41) * 0.012, a: -0.7, b: -0.5 };
      case 'cast':
        return { y: 0.12, rx: -0.16, sq: 1.1, a: -0.8, b: 1 };
      case 'talk':
        return { y: Math.abs(Math.sin(t * 5)) * 0.05, rx: Math.sin(t * 5) * 0.07, rz: Math.sin(t * 2.6) * 0.06, sq: 1 + Math.sin(t * 10) * 0.03 };
      case 'guard':
        return { z: -0.16, rx: -0.12, ry: 0.35, sq: 0.9, a: -0.6, b: 0.5 };
      case 'evade':
        return s < 0.26 ? { y: 0.26, z: -0.85, rx: -0.16, sq: 1.08, a: -0.3, b: 0.4 } : { sq: 0.9 };
      case 'walk': {
        const f = t * this.hopF;
        return { y: Math.abs(Math.sin(f)) * this.hopA, rx: 0.08, rz: Math.sin(f) * 0.05, sq: 1 + Math.cos(f * 2) * 0.05, b: 0.3 };
      }
      default:
        return { sq: 1 + Math.sin(t * 2.4) * 0.022 };
    }
  }
  protected animate(dt: number) {
    const T = { ...ZERO, ...this.targets() };
    const rate = this.state === 'strike' ? 38 : this.state === 'windup' ? 16 : 14;
    for (const k in T) this.p[k as keyof CP] = damp(this.p[k as keyof CP], T[k as keyof CP], rate, dt);
    const p = this.p;
    this.body.position.set(p.x, this.hover + p.y, p.z);
    this.body.rotation.set(p.rx, p.ry, p.rz);
    this.body.scale.set(1 / Math.sqrt(p.sq), p.sq, 1 / Math.sqrt(p.sq));
    if (this.eye) {
      const off = this.hushed || this.state === 'down' || this.state === 'asleep';
      const w = this.state === 'windup' || this.state === 'strike' ? 2.4 : this.state === 'stun' ? 0.4 : 1.5;
      this.eye.uniforms.uK.value = damp(this.eye.uniforms.uK.value, off ? 0.04 : w, 10, dt);
    }
    this.limbs(p, dt);
  }
  protected abstract limbs(p: CP, dt: number): void;
}

function key(m: ReturnType<typeof Object>, s = 1) {
  return new Geo()
    .cyl(0.018 * s, 0.018 * s, 0.16 * s, { c: C.brassDk, m: 1, p: [0, 0, -0.08 * s], r: [Math.PI / 2, 0, 0] }, 8)
    .tor(0.06 * s, 0.018 * s, { c: C.brassHi, m: 1, p: [-0.065 * s, 0, -0.18 * s] }, Math.PI * 2, 16)
    .tor(0.06 * s, 0.018 * s, { c: C.brassHi, m: 1, p: [0.065 * s, 0, -0.18 * s] }, Math.PI * 2, 16)
    .mesh(m as any);
}

// ───────────────────────── 태엽 톱니쥐 ─────────────────────────
/** 관절의 굽힘(라디안). h 머리, a 위팔, f 아래팔, p 손목 (x 앞으로 드는 쪽이 -, y는 안으로 모으는 쪽이 +), c 발가락 오므림,
 *  up·low 위아래 눈꺼풀이 감긴 정도(0~1), tilt 눈꺼풀의 기울기(+ 안쪽이 내려온 성난 눈), ear 귀가 처진 정도, back 귀를 뒤로 젖힌 정도 */
type RatPose = { hx: number; hz: number; ax: number; ay: number; fx: number; fy: number; px: number; c: number; up: number; low: number; tilt: number; ear: number; back: number };
const REST: RatPose = { hx: 0, hz: 0, ax: 0, ay: 0, fx: 0, fy: 0, px: 0, c: 0, up: 0, low: 0, tilt: 0, ear: 0, back: 0 };
const RAT: Record<string, Partial<RatPose>> = {
  walk: { ax: -0.3, fx: -0.2, c: 0.25 },
  talk: { ax: -0.5, ay: 0.1, fx: -0.15, px: -0.5, c: -0.2 },
  windup: { hx: 0.12, ax: -0.69, ay: 0.05, fx: -0.31, fy: -0.16, px: -0.1, c: -0.5, up: 0.5, low: 0.18, tilt: 0.5, ear: -0.1, back: 0.55 },
  strike: { hx: -0.2, ax: -1.21, ay: 1.05, fx: 0.6, fy: -0.48, px: -0.15, c: -0.65, up: 0.46, low: 0.18, tilt: 0.5, ear: 0.1, back: 0.7 },
  hurt: { hx: -0.3, hz: 0.14, ax: -0.9, ay: 0.31, fx: -0.05, fy: -0.26, px: -1.1, c: 0.2, up: 0.62, low: 0.42, tilt: 0.2, ear: 0.45, back: 0.4 },
  stun: { hx: 0.28, ax: 0.12, fx: 0.15, c: 0.2, up: 0.5, tilt: -0.3, ear: 0.9 },
  down: { hx: 0.62, hz: 0.12, ax: -0.3, fx: 0.35, c: 0.3, up: 0.86, low: 0.12, ear: 1.05 },
  happy: { hx: -0.12, ax: -0.64, ay: -0.1, fx: -0.12, fy: -0.22, px: -0.95, c: -0.4, low: 0.72, up: 0.16, ear: -0.12 },
  cower: { hx: 0.24, ax: -0.96, ay: 1.33, fx: 0.42, fy: -0.62, px: -0.44, c: 0.35, up: 0.42, tilt: -0.5, ear: 0.95 },
  cast: { hx: -0.2, ax: -1.17, ay: 0.09, fx: -0.69, fy: -0.7, px: -0.15, c: -0.5, ear: -0.15, back: -0.15 },
  asleep: { hx: 0.45, ax: -0.1, c: 0.3, up: 1, ear: 0.7 },
};
/** 앞발을 모아 수염을 닦는다 */
const WASH: Partial<RatPose> = { hx: 0.12, ax: -1.27, ay: 1.26, fx: 0.33, fy: -0.87, px: -0.55, c: 0.35, up: 0.55, low: 0.3 };
const q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion(), e0 = new THREE.Euler(), m0 = new THREE.Matrix4();
const hip = new THREE.Vector3(), knee = new THREE.Vector3(), ank = new THREE.Vector3(), dir = new THREE.Vector3(), side = new THREE.Vector3(), vy = new THREE.Vector3(), vz = new THREE.Vector3();
/** 뼈가 a에서 b를 향하고 다리가 놓인 평면의 법선이 n일 때의 방향 */
const limbQ = (o: THREE.Quaternion, a: THREE.Vector3, b: THREE.Vector3, n: THREE.Vector3) => o.setFromRotationMatrix(m0.makeBasis(n, vy.copy(a).sub(b).normalize(), vz.crossVectors(n, vy)));
/** 다리: 묶는 자세의 엉덩이·무릎·발목, 두 뼈의 길이, 무릎이 굽는 쪽, 묶는 자세에서의 두 뼈의 방향(역) */
class RatLeg {
  private a: number;
  private b: number;
  private p: THREE.Vector3;
  private i1 = new THREE.Quaternion();
  private i2 = new THREE.Quaternion();
  constructor(readonly s: number, private leg: THREE.Object3D, private shin: THREE.Object3D, private foot: THREE.Object3D, private h0: THREE.Vector3, k0: THREE.Vector3, private a0: THREE.Vector3) {
    this.a = h0.distanceTo(k0);
    this.b = k0.distanceTo(a0);
    dir.copy(a0).sub(h0).normalize();
    this.p = k0.clone().sub(h0);
    this.p.addScaledVector(dir, -this.p.dot(dir)).normalize();
    side.crossVectors(this.p, dir);
    limbQ(this.i1, h0, k0, side).invert();
    limbQ(this.i2, k0, a0, side).invert();
  }
  /** 발이 옮겨 디딘 만큼 */
  private at = new THREE.Vector2();
  private lift = 0;
  /** 몸을 따라간 엉덩이에서 발까지를 푼다. y·z: 발걸음, pitch: 발끝이 처지는 각. 엉덩이가 발에서 멀어지면 발이 짧게 뛰어 따라간다 */
  solve(body: THREE.Matrix4, y: number, z: number, pitch: number, dt: number) {
    hip.copy(this.h0).applyMatrix4(body);
    const over = (d: number) => Math.sign(d) * Math.max(0, Math.abs(d) - 0.04), sx = over(hip.x - this.h0.x), sz = over(hip.z - this.h0.z);
    const v = Math.hypot(sx - this.at.x, sz - this.at.y) / Math.max(dt, 1e-3);
    this.lift = damp(this.lift, Math.min(0.045, v * 0.03), 22, dt);
    this.at.set(sx, sz);
    dir.set(this.a0.x + sx, Math.max(this.a0.y + y + this.lift, 0.03), this.a0.z + sz + z).sub(hip);
    // 몸이 낮아지면 발을 옆으로 벌린다. 다리를 너무 접으면 넓적다리가 뒤집힌다
    const far = 0.0098 - dir.lengthSq();
    if (far > 0) dir.x += this.s * (Math.sqrt(dir.x * dir.x + far) - dir.x * this.s);
    const d = clamp(dir.length(), 0.06, this.a + this.b - 0.004);
    dir.normalize();
    ank.copy(hip).addScaledVector(dir, d);
    const u = (this.a ** 2 - this.b ** 2 + d * d) / (2 * d);
    knee.copy(this.p).addScaledVector(dir, -this.p.dot(dir)).normalize();
    knee.multiplyScalar(Math.sqrt(Math.max(this.a ** 2 - u * u, 0))).addScaledVector(dir, u).add(hip);
    side.copy(this.p).cross(dir).normalize();
    limbQ(q0, hip, knee, side).multiply(this.i1);
    limbQ(q1, knee, ank, side).multiply(this.i2);
    this.leg.position.copy(hip);
    this.leg.quaternion.copy(q0);
    this.shin.quaternion.copy(q0.invert()).multiply(q1);
    this.foot.quaternion.copy(q1.invert()).multiply(q0.setFromEuler(e0.set(pitch, 0, 0)));
  }
}
/**
 * 구리 톱니쥐. 모델은 public/heroes/tick.glb 하나를 함께 쓰고, 티크만 목도리를 두른다.
 * 몸통은 다른 기령처럼 눌리고 기울지만, 뒷다리는 몸이 아니라 땅에 딸려 있어 발을 디딘 채 무릎이 굽는다.
 */
export class CogRat extends Creature {
  /** 티크의 표식: 카이가 묶어 준 빨간 목도리 */
  scarf = new THREE.Group();
  private ink: InkMat;
  private detail = new Detail(this.root, 0.92);
  private b: Record<string, THREE.Object3D>;
  private springs: SpringChain[];
  private legs: RatLeg[];
  private r = { ...REST };
  private spin = 0;
  private noseY: number;
  private sway = { x: 0, y: 0, z: 0 };
  /** 다음 깜박임, 다음 세수까지 */
  private wink = 1 + Math.random() * 3;
  private wash = 5 + Math.random() * 9;
  private was = new THREE.Vector3(1e9, 0, 0);
  constructor() {
    super();
    this.height = 0.92;
    this.radius = 0.45;
    this.hopA = 0.13;
    this.hopF = 9;
    const h = heroModel('tick'), at = (n: string) => new THREE.Vector3().setFromMatrixPosition(h.bones.find((b) => b.name === n)!.m);
    this.ink = heroMat(h, 2.2);
    this.mats.push(this.ink);
    const g = buildRig(h, (n) => (n === 'root' ? this.root : n === 'body' ? this.body : undefined));
    this.b = g.bone;
    this.springs = g.springs;
    this.noseY = this.b.nose.position.y;
    for (const [to, src] of [[this.root, h.body], [this.scarf, h.extra.scarf]] as const) {
      const s = g.skin(src, this.ink.body);
      s.castShadow = s.receiveShadow = true;
      to.add(s, g.skin(src, this.ink.line, 'line'));
    }
    this.scarf.visible = false;
    this.root.add(this.scarf);
    this.detail.add(this.root);
    this.legs = (['L', 'R'] as const).map((k) => new RatLeg(k === 'L' ? 1 : -1, this.b['leg' + k], this.b['shin' + k], this.b['foot' + k], at('leg' + k), at('shin' + k), at('foot' + k)));
    this.eye = { uniforms: { uK: { value: 1.5 } } };
  }
  private turn(n: string, x: number, y = 0, z = 0) {
    const o = this.b[n];
    o.quaternion.copy(o.userData.q).multiply(q0.setFromEuler(e0.set(x, y, z)));
  }
  protected targets() {
    const s = this.st, t = this.t;
    // 태엽이 풀리듯 앞으로 고꾸라져 멈춘다
    if (this.state === 'down') return { rx: 0.4 + Math.exp(-s * 5) * Math.sin(s * 18) * 0.1, rz: 0.1, sq: 0.86, y: -0.015, a: 0.6, b: -1 };
    if (this.state === 'windup') return { ...super.targets(), rx: -0.2 * this.k, sq: 1 - 0.1 * this.k };
    if (this.state === 'stun') return { y: -0.01, rx: 0.16 + Math.sin(t * 2.3) * 0.04, rz: Math.sin(t * 3.2) * 0.12, sq: 0.93, a: 0.45, b: -1 };
    return super.targets();
  }
  protected limbs(p: CP, dt: number) {
    const t = this.t, st = this.state, r = this.r, mv = st === 'walk', f = t * this.hopF, step = Math.sin(f);
    // ── 자세: 상태마다 정해 둔 굽힘으로 옮겨 간다. 치켜들고 내지르는 것은 몸의 수치(p.a)를 따라 섞는다
    const to: RatPose = { ...REST, ...RAT[st] };
    if (st === 'strike') {
      const k = clamp(p.a * 0.5 + 0.5), a = { ...REST, ...RAT.windup };
      for (const n in to) to[n as keyof RatPose] = lerp(a[n as keyof RatPose], to[n as keyof RatPose], k);
    }
    let rub = 0;
    if (st === 'idle') {
      // 가끔 앞발을 모아 수염을 닦는다
      if ((this.wash -= dt) < -1.9) this.wash = 7 + Math.random() * 11;
      if (this.wash < 0) (rub = clamp(-this.wash * 5) * clamp((this.wash + 1.9) * 5)), Object.assign(to, WASH);
    }
    const rate = st === 'strike' ? 34 : st === 'windup' || st === 'hurt' ? 18 : 11;
    for (const n in r) r[n as keyof RatPose] = damp(r[n as keyof RatPose], to[n as keyof RatPose], rate, dt);
    // ── 머리·귀·눈꺼풀·코
    const rubs = Math.sin(t * 21) * rub;
    this.turn('head', r.hx - p.rx * 0.55 + (mv ? Math.cos(f * 2) * 0.05 : Math.sin(t * 2.4 + 0.6) * 0.018), Math.sin(t * 1.3) * (st === 'windup' || st === 'strike' || st === 'down' ? 0.02 : 0.12) + rubs * 0.05, r.hz + Math.sin(t * 0.9) * 0.025 - p.rz * 0.5);
    const sniff = Math.max(0, Math.sin(t * 0.7)) ** 4 * Math.sin(t * 26);
    this.b.nose.position.y = this.noseY + sniff * 0.0016;
    if ((this.wink -= dt) < -0.13) this.wink = 1.4 + Math.random() * 3.8;
    const lid = this.wink < 0 ? 1 : 0;
    this.legs.forEach(({ s }, i) => {
      const k = i ? 'R' : 'L';
      this.turn('ear' + k, -r.back * 0.25 + (mv ? Math.cos(f * 2) * 0.07 : 0), s * r.back, -s * (r.ear + Math.sin(t * 5 + i) * 0.035 + (mv ? step * step * 0.12 : 0) + (st === 'down' ? 0 : p.b * 0.12)));
      this.turn('lid' + k, 0, 0, s * r.tilt);
      this.b['lid' + k].quaternion.multiply(q0.setFromEuler(e0.set(Math.max(r.up, lid) * 2.35, 0, 0)));
      this.turn('low' + k, 0, 0, 0);
      this.b['low' + k].quaternion.multiply(q0.setFromEuler(e0.set(-(lid ? Math.max(r.low, 0.35) : r.low) * 2.0, 0, 0)));
      this.turn('wh' + k, sniff * 0.05, s * (Math.sin(t * 1.9 + i) * 0.03 - r.back * 0.12), s * (Math.sin(t * 2.7) * 0.03 + sniff * 0.05 - r.ear * 0.16));
      // ── 앞발
      const sw = mv ? s * step * 0.32 : Math.sin(t * 2.4 + i * 1.7) * 0.03;
      this.turn('arm' + k, r.ax + sw + rubs * 0.05 * s, -s * r.ay, 0);
      this.turn('fore' + k, r.fx - (mv ? Math.abs(step) * 0.12 : 0) + rubs * 0.22 * s + (st === 'talk' ? Math.sin(t * 4.6 + i * 1.9) * 0.16 : 0), -s * r.fy, 0);
      this.turn('paw' + k, r.px + rubs * 0.2, 0, 0);
      this.turn('fing' + k, r.c + Math.sin(t * 3.1 + i * 2) * 0.05, 0, 0);
    });
    // ── 뒷발: 걸을 때는 번갈아 내딛고, 뛰어오르면 몸을 따라 떠서 뒤로 처진다
    this.body.updateMatrix();
    const fly = clamp((p.z - 0.1) / 0.3), up = Math.max(0, p.y - 0.05);
    for (const l of this.legs) {
      const c = Math.cos(f) * l.s, lift = mv ? Math.max(0, c) * 0.06 + up * 0.8 : up * 0.85;
      l.solve(this.body.matrix, lift + fly * 0.09, (mv ? step * l.s * 0.085 : 0) - fly * 0.06, mv ? Math.max(0, -c) * 0.25 + up * 2.2 : fly * 0.7 + up * 1.6, dt);
    }
    // ── 태엽과 꼬리, 목도리
    this.spin += dt * (st === 'stun' || st === 'down' || st === 'asleep' ? 0 : 1.4 + Math.max(0, p.b) * 6);
    this.turn('key', 0, 0, this.spin);
    const wag = st === 'happy' ? Math.sin(t * 12) * 0.5 : mv ? Math.sin(f) * 0.16 : st === 'windup' ? Math.sin(t * 24) * 0.1 : Math.sin(t * 1.6) * 0.2, lie = st === 'down' || st === 'stun' ? 1 : st === 'cower' || st === 'asleep' ? 0.6 : 0, w = this.sway;
    w.x = damp(w.x, st === 'windup' ? 0.25 : mv ? 0.2 : lie ? -0.35 - p.rx : 0, 9, dt);
    w.y = damp(w.y, lie ? 0 : wag, 14, dt);
    w.z = damp(w.z, -1.4 * lie, 7, dt);
    this.turn('tailb', w.x, w.y, w.z);
    // ── 눈빛
    const k = this.eye!.uniforms.uK.value as number, u = this.ink.body.uniforms;
    u.uGlow.value = k * 0.4;
    u.uOut.value = 1 - clamp((k - 0.06) / 0.4);
    this.root.parent?.updateWorldMatrix(true, false);
    this.root.updateMatrixWorld(true);
    const at = hip.setFromMatrixPosition(this.root.matrixWorld), floor = at.y;
    if (at.distanceToSquared(this.was) > 1.2) for (const s of this.springs) s.reset();
    this.was.copy(at);
    this.detail.mark();
    for (const s of this.springs) {
      s.floor = floor;
      s.update(dt, t, lerp(0.5, 1.4, clamp(this.speed / 6)));
    }
  }
}

// ───────────────────────── 보일러 젤리 ─────────────────────────
export class Jelly extends Creature {
  private gel: THREE.Mesh;
  private gelMat: THREE.ShaderMaterial;
  private core: THREE.Mesh;
  private coreMat: THREE.ShaderMaterial;
  private top = new THREE.Group();
  private valve = new THREE.Group();
  private needles: THREE.Object3D[] = [];
  private gauges: THREE.Group[] = [];
  private bubbles: THREE.Mesh[] = [];
  vent = new THREE.Object3D();
  constructor() {
    super();
    this.height = 1.05;
    this.radius = 0.62;
    this.hopA = 0.22;
    this.hopF = 5;
    const m = this.mat({ dens: 13 });
    this.gelMat = glassMat('#3fc7b4', { alpha: 0.72, glow: 0.22, rim: '#d8fff2' });
    // 흐르는 치마 모양
    const pts: [number, number][] = [[0.0, 0.98], [0.2, 0.95], [0.36, 0.83], [0.45, 0.62], [0.49, 0.38], [0.56, 0.18], [0.66, 0.06], [0.64, 0.0], [0.0, 0.0]];
    pts.reverse();
    const lathe = new THREE.LatheGeometry(new THREE.SplineCurve(pts.map(([x, y]) => new THREE.Vector2(x, y))).getPoints(34), 44);
    const pos = lathe.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
      const k = 1 + Math.cos(Math.atan2(z, x) * 7) * 0.075 * clamp(1 - y * 1.8);
      pos.setXYZ(i, x * k, y, z * k);
    }
    lathe.computeVertexNormals();
    this.gel = new THREE.Mesh(lathe, this.gelMat);
    this.gel.castShadow = true;
    this.gel.renderOrder = 3;
    this.body.add(this.gel);
    // 외곽선 껍질
    const g2 = new Geo().add(lathe, { c: '#1c6f66' }).build();
    const line = new THREE.Mesh(g2, m.line);
    this.gel.add(line);
    this.coreMat = glowMat('#8ff5e4', 1.4);
    this.core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.16, 1), this.coreMat);
    this.core.position.set(0, 0.3, 0);
    this.body.add(this.core);
    const bm = glowMat('#d9fff6', 1.1, { alpha: 0.75 });
    for (let i = 0; i < 6; i++) {
      const b = new THREE.Mesh(new THREE.SphereGeometry(0.028 + (i % 3) * 0.012, 10, 8), bm);
      this.body.add(b);
      this.bubbles.push(b);
    }
    // 압력계 눈
    for (const s of [-1, 1]) {
      const g = new THREE.Group();
      g.position.set(s * 0.17, 0.66, 0.37);
      g.rotation.set(-0.16, s * 0.36, 0);
      g.add(new Geo().cyl(0.108, 0.118, 0.06, { c: C.brass, m: 1, r: [Math.PI / 2, 0, 0] }, 22).tor(0.106, 0.016, { c: C.brassHi, m: 1, p: [0, 0, 0.03] }, Math.PI * 2, 24).cyl(0.092, 0.092, 0.01, { c: C.bone, g: 0.35, h: 0, p: [0, 0, 0.032], r: [Math.PI / 2, 0, 0] }, 22).mesh(m, { shadow: false }));
      const tk = new Geo();
      for (let i = 0; i < 9; i++) {
        const a = Math.PI * (1.2 - (i / 8) * 1.4);
        tk.box(0.006, 0.02, 0.004, { c: C.ink, h: 0, p: [Math.cos(a) * 0.075, Math.sin(a) * 0.075, 0.039], r: [0, 0, a - Math.PI / 2] });
      }
      g.add(tk.mesh(m, { line: false, shadow: false }));
      const nd = new THREE.Group();
      nd.add(new Geo().box(0.012, 0.075, 0.006, { c: '#14110d', h: 0, p: [0, 0.03, 0.043] }).cyl(0.016, 0.016, 0.014, { c: '#14110d', h: 0, p: [0, 0, 0.043], r: [Math.PI / 2, 0, 0] }, 10).mesh(m, { line: false, shadow: false }));
      g.add(nd);
      this.needles.push(nd);
      this.body.add(g);
      this.gauges.push(g);
    }
    // 입
    this.body.add(new Geo().tor(0.12, 0.012, { c: '#14443f', h: 0, p: [0, 0.505, 0.435], r: [0.1, 0, Math.PI + 0.35] }, Math.PI - 0.7, 14).mesh(m, { line: false, shadow: false }));
    // 굴뚝과 밸브
    this.top.position.set(0, 0.95, 0);
    this.top.add(new Geo().cyl(0.065, 0.085, 0.12, { c: C.brass, m: 1, p: [-0.12, 0.02, 0] }, 16).tor(0.066, 0.014, { c: C.brassHi, m: 1, p: [-0.12, 0.08, 0], r: [Math.PI / 2, 0, 0] }).cyl(0.03, 0.035, 0.12, { c: C.brassDk, m: 1, p: [0.1, 0.02, 0] }, 12).mesh(m));
    this.valve.position.set(0.1, 0.09, 0);
    this.valve.add(new Geo().tor(0.075, 0.018, { c: '#a8432e', p: [0, 0, 0], r: [Math.PI / 2, 0, 0] }, Math.PI * 2, 18).box(0.14, 0.014, 0.018, { c: '#a8432e' }).box(0.018, 0.014, 0.14, { c: '#a8432e' }).ball(0.022, { c: C.brassHi, m: 1 }, 8).mesh(m));
    this.top.add(this.valve);
    this.vent.position.set(-0.12, 0.14, 0);
    this.vent.userData.vent = 'kettle';
    this.top.add(this.vent);
    this.body.add(this.top);
  }
  flash(k: number, c?: string) {
    super.flash(k, c);
    this.gelMat.uniforms.uFlashK.value = k * 0.8;
  }
  dissolve(k: number) {
    super.dissolve(k);
    this.gelMat.uniforms.uA.value = 0.72 * (1 - k);
    this.core.visible = k < 0.4;
  }
  protected limbs(p: CP, dt: number) {
    const t = this.t;
    const mad = this.state === 'windup' || this.state === 'strike' ? 1 : 0;
    this.coreMat.uniforms.uC.value.lerp(new THREE.Color(mad ? '#ff7a3a' : '#8ff5e4'), 1 - Math.exp(-6 * dt));
    this.gelMat.uniforms.uC.value.lerp(new THREE.Color(mad ? '#4fae9c' : '#3fc7b4'), 1 - Math.exp(-6 * dt));
    this.core.scale.setScalar(1 + Math.sin(t * 4) * 0.1 + mad * 0.35);
    this.core.rotation.y += dt;
    this.gel.rotation.y = Math.sin(t * 0.7) * 0.1;
    this.bubbles.forEach((b, i) => {
      const u = (t * (0.18 + i * 0.03) + i * 0.37) % 1;
      b.position.set(Math.sin(i * 2.4 + t * 0.6) * 0.24 * (1 - u * 0.5), 0.1 + u * 0.72, Math.cos(i * 1.7 + t * 0.5) * 0.2);
      b.scale.setScalar(Math.sin(u * Math.PI));
    });
    const stun = this.state === 'stun' || this.state === 'down';
    this.needles.forEach((n, i) => (n.rotation.z = stun ? t * 9 * (i ? 1 : -1) : lerp(n.rotation.z, -mad * 1.9 + 0.7 + Math.sin(t * 9 + i) * 0.09 + Math.sin(t * 1.1) * 0.25, 0.2)));
    this.gauges.forEach((g, i) => (g.rotation.z = mad * (i ? 0.25 : -0.25)));
    this.valve.rotation.y += dt * (0.5 + mad * 9);
    this.top.scale.y = 1 + mad * 0.1 * Math.sin(t * 40);
    void p;
  }
}

// ───────────────────────── 램프 위스프 ─────────────────────────
export class Wisp extends Creature {
  private rings: THREE.Object3D[] = [];
  private wings: THREE.Group[] = [];
  private flame: THREE.Mesh;
  private flameMat: THREE.ShaderMaterial;
  light = { c: '#ff9a3a', r: 5, k: 0.9, p: new THREE.Vector3(0, -99, 0) };
  constructor() {
    super();
    this.height = 1.0;
    this.radius = 0.5;
    this.hover = 0.75;
    this.hopA = 0.08;
    this.hopF = 3;
    const m = this.mat({ dens: 13 });
    const g = new Geo();
    // 육각 등롱
    g.cyl(0.24, 0.17, 0.05, { c: C.brass, m: 1, p: [0, 0.12, 0] }, 6).cyl(0.17, 0.06, 0.1, { c: C.brassDk, m: 1, p: [0, 0.045, 0] }, 6).ball(0.045, { c: C.brassHi, m: 1, p: [0, -0.02, 0] }, 10)
      .cyl(0.29, 0.3, 0.045, { c: C.brass, m: 1, p: [0, 0.58, 0] }, 6).cyl(0.1, 0.28, 0.13, { c: C.brass, m: 1, p: [0, 0.665, 0] }, 6).cyl(0.085, 0.085, 0.07, { c: C.brassDk, m: 1, p: [0, 0.76, 0] }, 10).dome(0.09, 0.5, { c: C.brassHi, m: 1, p: [0, 0.795, 0] }).tor(0.055, 0.013, { c: C.brassHi, m: 1, p: [0, 0.93, 0] }, Math.PI * 2, 18);
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2 + Math.PI / 6 * 0;
      const x = Math.sin(a), z = Math.cos(a);
      g.tube([[x * 0.225, 0.13, z * 0.225], [x * 0.262, 0.35, z * 0.262], [x * 0.285, 0.57, z * 0.285]], 0.018, { c: C.brassHi, m: 1 }, 6);
    }
    this.body.add(g.mesh(m));
    const glass = new THREE.Mesh(new THREE.CylinderGeometry(0.265, 0.215, 0.43, 6, 1, true), glassMat('#ffcf86', { alpha: 0.12, glow: 0.35, rim: '#ffe6b0' }));
    glass.position.y = 0.355;
    glass.renderOrder = 4;
    this.body.add(glass);
    this.flameMat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      uniforms: { uTime: G.uTime, uMad: { value: 0 }, uK: { value: 1 } },
      vertexShader: `varying vec2 vU; void main(){ vU=uv; vec4 mv=modelViewMatrix*vec4(0.,position.y,0.,1.); mv.x+=position.x; gl_Position=projectionMatrix*mv; }`,
      fragmentShader: `varying vec2 vU; uniform float uTime,uMad,uK; ${NOISE}
        void main(){ vec2 q=vec2((vU.x-.5)*2.,vU.y); float n=vnoise(vec2(q.x*3.,q.y*4.-uTime*5.))*.5+vnoise(vec2(q.x*7.,q.y*8.-uTime*8.))*.25;
          float w=.62*pow(1.-q.y,.75)*smoothstep(-.02,.22,q.y); float d=abs(q.x+(n-.38)*.55*q.y)/max(w,.01);
          float a=smoothstep(1.,.75,d); float core=smoothstep(.62,.3,d+q.y*.5);
          vec3 c=mix(mix(vec3(1.,.36,.06),vec3(1.,.12,.05),uMad),vec3(1.,.86,.42),core)*(1.5+core);
          float ex=.13; vec2 e=vec2(abs(q.x)-.19,(q.y-.3)*1.5); float eye=smoothstep(ex,ex*.72,length(e*vec2(1.2,1.))); c=mix(c,vec3(.06,.02,.0),eye*a*.95);
          a*=uK; if(a<.02) discard; gl_FragColor=vec4(c*a,a); }`,
    });
    this.flame = new THREE.Mesh(new THREE.PlaneGeometry(0.42, 0.5), this.flameMat);
    this.flame.position.y = 0.37;
    this.flame.renderOrder = 5;
    this.body.add(this.flame);
    for (let i = 0; i < 2; i++) {
      const r = new Geo().tor(0.5, 0.012, { c: C.brassHi, m: 1 }, Math.PI * 2, 44).ball(0.035, { c: C.copper, m: 1, p: [0.5, 0, 0] }, 10).gear(0.05, 8, 0.02, { c: C.brass, m: 1, p: [-0.5, 0, 0] }).mesh(m);
      const h = new THREE.Group();
      h.position.y = 0.36;
      h.add(r);
      this.body.add(h);
      this.rings.push(h);
    }
    for (const s of [-1, 1]) {
      const w = new THREE.Group();
      w.position.set(s * 0.29, 0.4, -0.04);
      const wg = new Geo();
      for (let i = 0; i < 4; i++) wg.poly([[0, -0.028], [s * (0.36 - i * 0.055), 0.03], [s * (0.33 - i * 0.055), 0.065], [0, 0.03]], 0.014, { c: i % 2 ? '#c98a5a' : C.copper, m: 0.8, p: [0, 0.07 - i * 0.055, 0], r: [0, 0, s * (0.5 - i * 0.26)] });
      wg.gear(0.06, 9, 0.03, { c: C.brass, m: 1 }, 0.3);
      w.add(wg.mesh(m));
      this.body.add(w);
      this.wings.push(w);
    }
  }
  dissolve(k: number) {
    super.dissolve(k);
    this.flameMat.uniforms.uK.value = 1 - k;
  }
  protected limbs(p: CP, dt: number) {
    const t = this.t;
    this.body.position.y += Math.sin(t * 2) * 0.07;
    const mad = this.state === 'windup' || this.state === 'strike' || this.state === 'cast';
    this.flameMat.uniforms.uMad.value = damp(this.flameMat.uniforms.uMad.value, mad ? 1 : 0, 9, dt);
    const s = this.state === 'stun' || this.state === 'down' ? 0.55 : mad ? 1.35 : 1;
    this.flame.scale.setScalar(damp(this.flame.scale.x, s, 8, dt));
    this.rings[0].rotation.set(0.5, t * 0.9, 0.9 + p.a * 0.4);
    this.rings[1].rotation.set(-0.4, -t * 1.2, -0.7 - p.a * 0.4);
    this.wings.forEach((w, i) => (w.rotation.z = (i ? 1 : -1) * (Math.sin(t * (mad ? 26 : 13)) * 0.35 + 0.15)));
    this.body.getWorldPosition(this.light.p).y += 0.4;
    this.light.k = 0.9 * s * (1 + Math.sin(t * 17) * 0.08 + Math.sin(t * 7.3) * 0.06);
  }
}

// ───────────────────────── 놋쇠 딱정벌레 ─────────────────────────
export class Beetle extends Creature {
  private headG = new THREE.Group();
  private legs: THREE.Group[] = [];
  private shells: THREE.Group[] = [];
  constructor() {
    super();
    this.height = 1.15;
    this.radius = 0.85;
    this.hopA = 0.05;
    this.hopF = 9;
    const m = this.mat({ dens: 10 });
    this.body.add(new Geo().ball(0.56, { c: C.ironDk, m: 0.5, p: [0, 0.48, -0.1], s: [1, 0.62, 1.24] }, 24).ball(0.36, { c: C.iron, m: 0.6, p: [0, 0.5, 0.5], s: [1.15, 0.8, 0.8] }, 18).mesh(m));
    // 등딱지 두 장
    for (const s of [-1, 1]) {
      const g = new THREE.Group();
      g.position.set(s * 0.05, 0.62, 0.36);
      const sh = new Geo();
      sh.add(new THREE.SphereGeometry(0.66, 26, 16, s > 0 ? -Math.PI / 2 : Math.PI / 2, Math.PI, 0, Math.PI * 0.53), { c: C.brass, m: 1, p: [0, -0.06, -0.52], s: [0.98, 0.8, 1.26] });
      sh.tube([[s * 0.01, 0.4, 0.0], [s * 0.01, 0.47, -0.4], [s * 0.01, 0.33, -1.0], [s * 0.01, 0.02, -1.3]], 0.022, { c: C.brassHi, m: 1 });
      sh.tube([[s * 0.32, 0.26, 0.12], [s * 0.44, 0.33, -0.45], [s * 0.3, 0.16, -1.08]], 0.016, { c: C.brassDk, m: 1 });
      for (let i = 0; i < 5; i++) sh.ball(0.028, { c: C.brassHi, m: 1, p: [s * (0.17 + Math.sin(i * 0.8 + 0.4) * 0.05), 0.42 - i * 0.045, -0.05 - i * 0.24] }, 8);
      g.add(sh.mesh(m));
      this.body.add(g);
      this.shells.push(g);
    }
    // 머리와 뿔
    this.headG.position.set(0, 0.52, 0.78);
    this.body.add(this.headG);
    this.headG.add(
      new Geo()
        .ball(0.25, { c: C.brass, m: 1, s: [1.15, 0.8, 0.95] }, 20)
        .tube([[0, 0.1, 0.1], [0, 0.36, 0.34], [0, 0.72, 0.42], [0, 1.0, 0.28]], 0.075, { c: C.brass, m: 1 }, 22)
        .cone(0.072, 0.4, { c: '#d9dee6', m: 1, p: [0, 1.13, 0.17], r: [-0.62, 0, 0] }, 12)
        .tor(0.082, 0.018, { c: C.copper, m: 1, p: [0, 0.98, 0.29], r: [Math.PI / 2 - 0.55, 0, 0] })
        .cone(0.05, 0.28, { c: '#d9dee6', m: 1, p: [0.2, 0.1, 0.28], r: [1.1, 0, -0.55] }, 8).cone(0.05, 0.28, { c: '#d9dee6', m: 1, p: [-0.2, 0.1, 0.28], r: [1.1, 0, 0.55] }, 8)
        .cyl(0.075, 0.08, 0.05, { c: C.brassDk, m: 1, p: [0.17, 0.05, 0.16], r: [Math.PI / 2, 0, -0.75] }, 14).cyl(0.075, 0.08, 0.05, { c: C.brassDk, m: 1, p: [-0.17, 0.05, 0.16], r: [Math.PI / 2, 0, 0.75] }, 14)
        .tube([[0.12, -0.12, 0.2], [0.22, -0.16, 0.36], [0.06, -0.15, 0.45]], 0.03, { c: C.iron, m: 0.8 }).tube([[-0.12, -0.12, 0.2], [-0.22, -0.16, 0.36], [-0.06, -0.15, 0.45]], 0.03, { c: C.iron, m: 0.8 })
        .mesh(m),
    );
    const eye = (this.eye = glowMat('#58e08a', 1.4));
    for (const s of [-1, 1]) {
      const e = new THREE.Mesh(new THREE.SphereGeometry(0.06, 12, 10), eye);
      e.position.set(s * 0.185, 0.052, 0.178);
      this.headG.add(e);
    }
    for (let i = 0; i < 6; i++) {
      const s = i < 3 ? -1 : 1;
      const z = 0.42 - (i % 3) * 0.42;
      const l = new THREE.Group();
      l.position.set(s * 0.42, 0.42, z);
      l.rotation.y = s * (0.35 - (i % 3) * 0.35) * -1;
      l.add(new Geo().ball(0.07, { c: C.brass, m: 1 }, 10).tube([[0, 0, 0], [s * 0.24, 0.13, 0], [s * 0.36, 0.02, 0]], 0.045, { c: C.brassDk, m: 1 }, 10).ball(0.055, { c: C.brassHi, m: 1, p: [s * 0.36, 0.02, 0] }, 10).tube([[s * 0.36, 0.02, 0], [s * 0.47, -0.2, 0], [s * 0.45, -0.41, 0]], 0.032, { c: C.iron, m: 0.7 }, 10).mesh(m));
      this.root.add(l);
      this.legs.push(l);
    }
  }
  protected limbs(p: CP, dt: number) {
    const t = this.t;
    this.headG.rotation.x = -p.a * 0.7 + 0.1 + Math.sin(t * 2) * 0.03;
    const open = this.state === 'windup' ? this.k * 0.55 : this.state === 'happy' ? 0.5 : this.state === 'stun' ? 0.25 : 0;
    this.shells.forEach((s, i) => {
      const d = i ? 1 : -1;
      s.rotation.y = damp(s.rotation.y, d * open, 14, dt);
      s.rotation.z = damp(s.rotation.z, d * -open * 0.7, 14, dt);
    });
    const w = this.state === 'walk' ? 1 : 0;
    this.legs.forEach((l, i) => {
      const ph = t * this.hopF + (i % 2) * Math.PI;
      l.rotation.z = Math.max(0, Math.sin(ph)) * 0.35 * w * (i < 3 ? -1 : 1);
      l.position.z = 0.42 - (i % 3) * 0.42 + Math.cos(ph) * 0.09 * w;
    });
  }
}

// ───────────────────────── 프리즘 나방 ─────────────────────────
const wingMat = () =>
  new THREE.ShaderMaterial({
    transparent: true, side: THREE.DoubleSide, depthWrite: true,
    uniforms: { t: { value: artTex('dec_wing') }, uK: { value: 1 }, uFlashK: { value: 0 }, uSun: G.uSun },
    vertexShader: `varying vec2 vU; varying vec3 vN; varying vec3 vP; void main(){ vU=uv; vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: `varying vec2 vU; varying vec3 vN; varying vec3 vP; uniform sampler2D t; uniform float uK,uFlashK; uniform vec3 uSun;
      void main(){ vec4 c=texture2D(t,vU); if(c.a<.5) discard; vec3 V=normalize(cameraPosition-vP); float f=pow(1.-abs(dot(normalize(vN),V)),2.);
        float l=dot(c.rgb,vec3(.33)); vec3 o=c.rgb*(.75+.45*abs(dot(normalize(vN),uSun)))+c.rgb*l*.7*uK+vec3(.5,.6,.7)*f*l*.6; o=mix(o,vec3(1.,.95,.8),uFlashK); gl_FragColor=vec4(o,1.); }`,
  });
export class Moth extends Creature {
  private wings: THREE.Group[] = [];
  private wm = wingMat();
  constructor() {
    super();
    this.height = 1.0;
    this.radius = 0.55;
    this.hover = 0.85;
    this.hopA = 0.12;
    this.hopF = 4;
    const m = this.mat({ dens: 13 });
    const g = new Geo();
    g.ball(0.15, { c: C.brass, m: 1, p: [0, 0.42, 0], s: [1, 1.1, 1] }, 18).ball(0.17, { c: C.bone, p: [0, 0.5, -0.02], s: [1.05, 0.55, 1] }, 16);
    for (let i = 0; i < 5; i++) g.ball(0.13 - i * 0.017, { c: i % 2 ? C.brassDk : C.brass, m: 1, p: [0, 0.29 - i * 0.075, -0.035 - i * 0.04], s: [1, 0.62, 1] }, 14);
    g.ball(0.155, { c: C.bone, m: 0.2, p: [0, 0.66, 0.05] }, 20).cyl(0.075, 0.08, 0.05, { c: C.brass, m: 1, p: [0.095, 0.675, 0.14], r: [Math.PI / 2, 0, -0.55] }, 16).cyl(0.075, 0.08, 0.05, { c: C.brass, m: 1, p: [-0.095, 0.675, 0.14], r: [Math.PI / 2, 0, 0.55] }, 16);
    g.tube([[0.05, 0.79, 0.08], [0.13, 0.95, 0.12], [0.25, 1.06, 0.1]], 0.008, { c: C.ink, h: 0 }).tube([[-0.05, 0.79, 0.08], [-0.13, 0.95, 0.12], [-0.25, 1.06, 0.1]], 0.008, { c: C.ink, h: 0 });
    g.poly([[-0.018, 0], [0, 0.11], [0.018, 0], [0, -0.04]], 0.01, { c: C.ink, p: [0.26, 1.07, 0.1], r: [0, 0, -0.9] }).poly([[-0.018, 0], [0, 0.11], [0.018, 0], [0, -0.04]], 0.01, { c: C.ink, p: [-0.26, 1.07, 0.1], r: [0, 0, 0.9] });
    for (const s of [-1, 1]) for (let i = 0; i < 2; i++) g.tube([[s * 0.09, 0.36 - i * 0.07, 0.08], [s * 0.17, 0.28 - i * 0.07, 0.18], [s * 0.13, 0.17 - i * 0.07, 0.22]], 0.014, { c: C.brassDk, m: 1 }, 8);
    this.body.add(g.mesh(m));
    const eye = (this.eye = glowMat('#2a1a12', 1));
    for (const s of [-1, 1]) {
      const e = new THREE.Mesh(new THREE.SphereGeometry(0.066, 14, 12), eye);
      e.position.set(s * 0.105, 0.68, 0.158);
      e.scale.z = 0.6;
      this.body.add(e);
      const hl = new THREE.Mesh(new THREE.SphereGeometry(0.017, 8, 8), glowMat('#ffffff', 1.3));
      hl.position.set(s * 0.105 - 0.02, 0.71, 0.198);
      this.body.add(hl);
    }
    const gem = new THREE.Mesh(new THREE.OctahedronGeometry(0.055), glowMat('#a98bff', 2));
    gem.position.set(0, 0.42, 0.155);
    this.body.add(gem);
    for (const s of [-1, 1])
      for (const low of [0, 1]) {
        const w = new THREE.Group();
        w.position.set(s * 0.07, low ? 0.38 : 0.46, -0.08);
        const S = low ? 0.62 : 0.95;
        const pg = new THREE.PlaneGeometry(S, S);
        // 뿌리(왼쪽 아래)를 원점으로
        pg.translate(S * 0.42, S * (low ? 0.36 : 0.42), 0);
        const w2 = new THREE.Mesh(pg, this.wm);
        w2.castShadow = true;
        w2.rotation.z = low ? -1.35 : -0.05;
        const flip = new THREE.Group();
        flip.scale.x = s;
        flip.add(w2);
        w.add(flip);
        w.userData = { s, low };
        this.body.add(w);
        this.wings.push(w);
      }
  }
  flash(k: number, c?: string) {
    super.flash(k, c);
    this.wm.uniforms.uFlashK.value = k * 0.8;
  }
  dissolve(k: number) {
    super.dissolve(k);
    this.wings.forEach((w) => (w.scale.setScalar(Math.max(0.001, 1 - k))));
  }
  protected limbs(p: CP, dt: number) {
    const t = this.t;
    const mad = this.state === 'windup' || this.state === 'cast' ? 1 : 0;
    this.wm.uniforms.uK.value = damp(this.wm.uniforms.uK.value, 1 + mad * 3, 8, dt);
    this.body.position.y += Math.sin(t * 2.6) * 0.09;
    const f = this.state === 'stun' || this.state === 'down' ? 0.15 : 1;
    for (const w of this.wings) {
      const { s, low } = w.userData as { s: number; low: number };
      const a = Math.sin(t * 9 * f - low * 0.6) * 0.5 * f + (mad ? -0.5 : 0.1) + (1 - f) * 0.9;
      w.rotation.y = s * a;
    }
    void p;
  }
}

// ───────────────────────── 태엽 기사 ─────────────────────────
const KR: Pose = { y: -0.02, ry: -0.3, sx: 0.1, sy: -0.1, hy: 0.35, arx: -0.75, arz: -0.3, er: -0.7, wx: -0.95, alx: -0.35, alz: 0.4, el: -1.0, lrx: 0.3, kr: 0.35, llx: -0.32, kl: 0.32 };
export class Knight extends Biped {
  private eye = glowMat('#ff5a2a', 1.8);
  private keyG = new THREE.Group();
  hushed = false;
  constructor() {
    super();
    this.height = 1.66;
    this.radius = 0.7;
    this.root.scale.setScalar(1.34);
    this.dims = { hip: 0.6, spine: 0.04, neck: 0.5, shX: 0.29, shY: 0.37, arm: 0.26, legX: 0.13, leg: 0.28 };
    this.joints();
    const J = this.j;
    const m = this.mat({ dens: 8 });
    const ir = '#4a4a54';
    J.hips.add(new Geo().rbox(0.38, 0.18, 0.27, { c: ir, m: 0.9 }, 0.3).tor(0.195, 0.03, { c: C.brassDk, m: 1, p: [0, 0.08, 0], r: [Math.PI / 2, 0, 0], s: [1, 0.74, 1] }).poly([[-0.13, 0.08], [0.13, 0.08], [0.15, -0.3], [0.05, -0.37], [-0.02, -0.28], [-0.09, -0.4], [-0.15, -0.3]], 0.02, { c: '#7c2226', p: [0, 0, 0.16], r: [-0.08, 0, 0] }).poly([[-0.13, 0.08], [0.13, 0.08], [0.14, -0.32], [-0.14, -0.28]], 0.02, { c: '#7c2226', p: [0, 0, -0.16], r: [0.08, 0, 0] }).mesh(m));
    J.spine.add(
      new Geo()
        .lathe([[0, 0], [0.18, 0.0], [0.2, 0.1], [0.26, 0.24], [0.27, 0.34], [0.17, 0.46], [0, 0.48]], { c: ir, m: 0.9, s: [1, 1, 0.78] }, 26)
        .poly([[-0.15, 0.02], [0.15, 0.02], [0.18, 0.36], [0.08, 0.42], [-0.08, 0.42], [-0.18, 0.36]], 0.03, { c: '#7c2226', p: [0, 0, 0.19], r: [-0.1, 0, 0] })
        .gear(0.095, 10, 0.03, { c: C.brass, m: 1, p: [0, 0.23, 0.222], r: [-0.1, 0, 0] }, 0.4)
        .tor(0.15, 0.05, { c: C.brassDk, m: 1, p: [0, 0.45, 0], r: [Math.PI / 2, 0, 0], s: [1, 0.85, 1] }).mesh(m),
    );
    this.keyG.position.set(0, 0.26, -0.21);
    this.keyG.add(key(m, 2.1));
    J.spine.add(this.keyG);
    // 투구
    const hd = new Geo()
      .cyl(0.16, 0.175, 0.25, { c: ir, m: 0.9, p: [0, 0.15, 0] }, 20).dome(0.162, 0.5, { c: ir, m: 0.9, p: [0, 0.272, 0], s: [1, 0.85, 1] })
      .tor(0.17, 0.02, { c: C.brass, m: 1, p: [0, 0.03, 0], r: [Math.PI / 2, 0, 0] }).box(0.024, 0.3, 0.05, { c: C.brass, m: 1, p: [0, 0.24, 0.152] })
      .poly([[-0.17, 0], [0.17, 0], [0.1, -0.13], [0, -0.17], [-0.1, -0.13]], 0.04, { c: '#5a5a66', m: 0.9, p: [0, 0.165, 0.15], r: [-0.12, 0, 0] })
      .box(0.31, 0.012, 0.02, { c: C.brassHi, m: 1, p: [0, 0.252, 0.158] })
      .tube([[0, 0.4, 0.05], [0, 0.5, -0.06], [0, 0.46, -0.2], [0, 0.32, -0.27]], 0.034, { c: '#8c262a' });
    for (let i = 0; i < 4; i++) for (const s of [-1, 1]) hd.box(0.01, 0.06, 0.012, { c: '#0e0d10', h: 0, p: [s * (0.03 + i * 0.026), 0.075, 0.178 - i * 0.008], r: [-0.12, 0, 0] });
    J.head.add(hd.mesh(m));
    for (const s of [-1, 1]) {
      const e = new THREE.Mesh(new THREE.BoxGeometry(0.085, 0.024, 0.02), this.eye);
      e.position.set(s * 0.07, 0.212, 0.156);
      e.rotation.set(0, s * 0.42, s * 0.12);
      J.head.add(e);
    }
    for (const [a, f, s] of [[J.armR, J.foreR, -1], [J.armL, J.foreL, 1]] as const) {
      a.add(new Geo().dome(0.17, 0.55, { c: C.brass, m: 1, p: [s * 0.02, -0.02, 0], r: [0, 0, s * -0.35] }).dome(0.18, 0.55, { c: ir, m: 0.9, p: [s * 0.04, -0.085, 0], r: [0, 0, s * -0.45] }).tor(0.165, 0.014, { c: C.brassHi, m: 1, p: [s * 0.03, -0.04, 0], r: [Math.PI / 2, s * 0.35, 0] }).cap(0.07, 0.15, { c: C.ironDk, m: 0.6, p: [0, -0.13, 0] }).mesh(m));
      f.add(new Geo().ball(0.078, { c: C.brass, m: 1 }, 12).cyl(0.075, 0.098, 0.2, { c: ir, m: 0.9, p: [0, -0.12, 0] }, 14).tor(0.098, 0.014, { c: C.brass, m: 1, p: [0, -0.21, 0], r: [Math.PI / 2, 0, 0] }).ball(0.075, { c: C.ironDk, m: 0.6, p: [0, -0.265, 0] }, 12).mesh(m));
    }
    for (const [l, k] of [[J.legR, J.shinR], [J.legL, J.shinL]] as const) {
      l.add(new Geo().cap(0.1, 0.16, { c: ir, m: 0.9, p: [0, -0.13, 0] }).mesh(m));
      k.add(new Geo().ball(0.095, { c: C.brass, m: 1, p: [0, 0, 0.02] }, 12).cyl(0.085, 0.1, 0.22, { c: ir, m: 0.9, p: [0, -0.14, 0] }, 14).rbox(0.16, 0.1, 0.28, { c: ir, m: 0.9, p: [0, -0.265, 0.045] }, 0.3).rbox(0.165, 0.03, 0.12, { c: C.brass, m: 1, p: [0, -0.24, 0.13] }, 0.3).mesh(m));
    }
    // 할버드 (+Z가 날 쪽)
    J.weapon.add(
      new Geo()
        .cyl(0.024, 0.024, 1.75, { c: C.wood, p: [0, 0, 0.05], r: [Math.PI / 2, 0, 0] }, 10).cyl(0.034, 0.034, 0.12, { c: C.brass, m: 1, p: [0, 0, 0.72], r: [Math.PI / 2, 0, 0] }, 12).cone(0.04, 0.12, { c: C.brass, m: 1, p: [0, 0, -0.88], r: [-Math.PI / 2, 0, 0] }, 10)
        .cone(0.045, 0.34, { c: '#c4ccd6', m: 1, p: [0, 0, 1.1], r: [Math.PI / 2, 0, 0], s: [0.5, 1, 1] }, 8)
        .poly([[0.62, 0], [0.55, -0.3], [0.68, -0.4], [0.86, -0.42], [1.02, -0.33], [0.9, -0.1], [0.88, 0]], 0.03, { c: '#c4ccd6', m: 1, r: [0, -Math.PI / 2, 0] }, 0.01)
        .poly([[0.68, 0], [0.72, 0.2], [0.8, 0.02]], 0.03, { c: '#c4ccd6', m: 1, r: [0, -Math.PI / 2, 0] }, 0.008)
        .mesh(m),
    );
    this.rest = { ...KR, sx: 0.02, wx: -1.15, er: -0.55 };
    this.ready = KR;
    const W: Pose = { ...KR, ry: -0.8, sy: -0.7, sx: -0.12, hy: 1.1, arx: -2.35, arz: -0.75, er: -0.6, wx: -0.2, alx: -1.6, alz: 0.1, el: -0.9, y: 0.04 };
    const S: Pose = { ...KR, ry: 0.5, sy: 0.6, sx: 0.55, hx: -0.35, hy: -0.7, arx: -0.95, arz: 0.3, er: -0.05, wx: 0.42, alx: -0.4, alz: 0.2, z: 0.25, llx: -0.9, kl: 0.8, lrx: 0.7, kr: 0.3 };
    Object.assign(this.clips, {
      windup: { dur: 1, keys: [[0, KR], [1, W, ease.out]] },
      strike: { dur: 0.75, keys: [[0, W], [0.105, W], [0.19, S, ease.in], [0.38, S], [0.75, KR]] },
      hurt: { dur: 0.4, keys: [[0, { ...KR, sx: -0.32, hx: -0.3, z: -0.15, alz: 0.9 }], [0.4, KR]] },
      stun: { dur: 1.6, loop: true, keys: [[0, { sx: 0.6, hx: 0.5, arx: -0.5, alx: -0.6, wx: 0.6, lrx: -0.4, kr: 1, llx: -0.5, kl: 1, sz: 0.08 }], [0.8, { sx: 0.68, hx: 0.55, arx: -0.55, alx: -0.65, wx: 0.6, lrx: -0.4, kr: 1, llx: -0.5, kl: 1, sz: -0.08 }], [1.6, { sx: 0.6, hx: 0.5, arx: -0.5, alx: -0.6, wx: 0.6, lrx: -0.4, kr: 1, llx: -0.5, kl: 1, sz: 0.08 }]] },
      down: { dur: 0.8, keys: [[0, { sx: 0.3, hx: 0.3 }], [0.8, { sx: 0.95, hx: 0.6, lrx: -0.55, kr: 2.1, llx: -0.45, kl: 2.1, arx: -0.95, alx: -0.95, wx: 1.1 }, ease.in]] },
      cast: { dur: 0.6, keys: [[0, KR], [0.6, { ...KR, arx: -2.7, er: -0.2, wx: 1.4, sx: -0.1, alz: 0.7 }, ease.back]] },
      evade: { dur: 0.5, keys: [[0, KR], [0.1, { ...KR, y: 0.1, z: -0.5, sx: 0.3, llx: -0.7, kl: 0.8, lrx: -0.2, kr: 0.9, alz: 0.8 }, ease.out], [0.24, { ...KR, z: -0.65, sx: 0.4, lrx: 0.6, kr: 0.8, llx: -0.8, kl: 0.9 }], [0.5, KR]] },
      talk: { dur: 1.6, keys: [[0, KR], [0.3, { ...KR, sx: 0.24, hx: 0.3 }], [0.65, { ...KR, sx: 0.12, hx: 0.02, hy: 0.5 }], [1.05, { ...KR, sx: 0.22, hx: 0.24, hy: 0.25 }], [1.6, KR]] },
      happy: { dur: 1, keys: [[0, KR], [0.5, { sx: 0.35, hx: 0.35, llx: -1.45, kl: 1.55, lrx: 0.15, kr: 1.75, arx: -0.9, er: -0.6, wx: -0.4, alx: -0.9, alz: -0.4, el: -1.4 }, ease.out], [1, { sx: 0.35, hx: 0.35, llx: -1.45, kl: 1.55, lrx: 0.15, kr: 1.75, arx: -0.9, er: -0.6, wx: -0.4, alx: -0.9, alz: -0.4, el: -1.4 }]] },
    });
  }
  protected animate(dt: number) {
    super.animate(dt);
    const off = this.hushed || this.state === 'down' || this.state === 'asleep';
    this.eye.uniforms.uK.value = damp(this.eye.uniforms.uK.value, off ? 0.05 : this.state === 'windup' ? 3 : 1.7, 8, dt);
    this.keyG.rotation.z += dt * (off || this.state === 'stun' ? 0 : 1.1);
  }
}

// ───────────────────────── 그란 카리용 ─────────────────────────
export class Carillon extends Creature {
  private arms: { up: THREE.Group; fore: THREE.Group }[] = [];
  private crown = new THREE.Group();
  private pend = new THREE.Group();
  private dial: THREE.Group;
  private hands: THREE.Object3D[] = [];
  private bell = new THREE.Group();
  private faceMat: THREE.ShaderMaterial;
  needle = new THREE.Group();
  /** 어느 팔로 치는가 */
  side = 1;
  mode: 'one' | 'both' | 'sweep' | 'wave' = 'one';
  /** 침이 뽑히면 1 → 밝은 얼굴 */
  freed = 0;
  light = { c: '#ffd98a', r: 7, k: 0.7, p: new THREE.Vector3(0, -99, 0) };
  constructor() {
    super();
    this.height = 4.4;
    this.radius = 1.9;
    this.hover = 0.55;
    const m = this.mat({ dens: 4.2, line: 3.4 });
    const br = '#a3843f';
    this.body.add(this.bell);
    const prof: [number, number][] = [[0.0, 2.95], [0.5, 2.92], [0.78, 2.72], [0.86, 2.4], [0.92, 1.9], [1.05, 1.35], [1.3, 0.85], [1.62, 0.5], [1.7, 0.36], [1.62, 0.3], [1.4, 0.42], [1.1, 0.75], [0.8, 1.2], [0, 1.5]];
    const b = new Geo().lathe(prof, { c: br, m: 1 }, 48);
    for (const [y, r, w, c] of [[2.42, 0.885, 0.05, C.brassHi], [2.28, 0.9, 0.028, C.patina],  [0.5, 1.63, 0.07, C.brassHi]] as const) b.tor(r, w, { c, m: 1, p: [0, y, 0], r: [Math.PI / 2, 0, 0] }, Math.PI * 2, 48);
    // 명문
    for (let i = 0; i < 26; i++) {
      const a = (i / 26) * Math.PI * 2;
      b.box(0.05 + (i % 3) * 0.03, 0.13, 0.04, { c: C.patina, m: 0.8, p: [Math.sin(a) * 0.945, 1.72 + (i % 2) * 0.03, Math.cos(a) * 0.945], r: [0, a, 0] });
    }
    for (let i = 0; i < 9; i++) {
      const a = i * 0.7 + 0.35;
      const y = 0.75 + (i % 3) * 0.55;
      const r = lerp(1.32, 0.93, clamp((y - 0.8) / 1.1));
      b.ball(0.26, { c: C.patina, m: 0.5, p: [Math.sin(a) * r, y, Math.cos(a) * r], r: [0, a, 0], s: [1.1, 0.8 + (i % 2) * 0.7, 0.12] }, 12);
    }
    this.bell.add(b.mesh(m));
    // 왕관: 톱니와 고리
    this.crown.position.y = 3.05;
    this.bell.add(this.crown);
    this.crown.add(new Geo().cyl(0.36, 0.46, 0.2, { c: C.brassDk, m: 1 }, 20).tube([[-0.34, 0.05, 0], [-0.3, 0.5, 0], [0, 0.68, 0], [0.3, 0.5, 0], [0.34, 0.05, 0]], 0.085, { c: C.iron, m: 0.8 }, 20).tube([[0, 0.05, -0.34], [0, 0.45, -0.3], [0, 0.62, 0], [0, 0.45, 0.3], [0, 0.05, 0.34]], 0.07, { c: C.iron, m: 0.8 }, 20).mesh(m));
    const cg: THREE.Mesh[] = [];
    for (const [x, y, z, r, n, c] of [[-0.42, 0.42, -0.1, 0.42, 14, C.brass], [0.4, 0.34, -0.14, 0.34, 11, C.copper], [0.05, 0.82, -0.18, 0.3, 10, C.brassHi]] as const) {
      const w = new Geo().gear(r, n, 0.1, { c, m: 1 }, 0.55).box(r * 1.5, 0.05, 0.06, { c, m: 1 }).box(0.05, r * 1.5, 0.06, { c, m: 1 }).mesh(m);
      w.position.set(x, y, z);
      this.crown.add(w);
      cg.push(w);
    }
    this.crown.userData.g = cg;
    // 검은 정숙 침
    this.needle.position.set(0.12, 3.35, 0.18);
    this.needle.rotation.set(0.35, 0, -0.42);
    this.needle.add(new Geo().cyl(0.05, 0.004, 1.5, { c: '#141416', m: 0.9, p: [0, 0.1, 0] }, 10).cyl(0.085, 0.05, 0.12, { c: '#1a1a1c', m: 0.9, p: [0, 0.88, 0] }, 10).tor(0.1, 0.022, { c: '#2a2a30', m: 1, p: [0, 0.98, 0], r: [Math.PI / 2, 0, 0] }).ball(0.13, { c: '#0a090b', p: [0, -0.5, 0], s: [1.3, 0.55, 1.3], h: 0 }, 12).tube([[0.05, -0.5, 0.1], [0.12, -0.7, 0.35], [0.08, -1.1, 0.62], [0.06, -1.5, 0.74]], 0.05, { c: '#0a090b', h: 0 }).tube([[-0.08, -0.5, 0.1], [-0.16, -0.75, 0.4], [-0.2, -1.0, 0.62]], 0.036, { c: '#0a090b', h: 0 }).mesh(m));
    this.bell.add(this.needle);
    // 문자판 얼굴
    this.dial = new THREE.Group();
    this.dial.position.set(0, 1.42, 1.0);
    this.dial.rotation.x = 0.04;
    this.bell.add(this.dial);
    this.dial.add(new Geo().cyl(0.7, 0.74, 0.2, { c: C.brass, m: 1, p: [0, 0, -0.08], r: [Math.PI / 2, 0, 0] }, 40).tor(0.7, 0.07, { c: C.brassHi, m: 1 }, Math.PI * 2, 44).mesh(m));
    this.faceMat = new THREE.ShaderMaterial({
      uniforms: { uK: { value: 0.8 }, uC: { value: new THREE.Color('#ffe2a0') }, uFlashK: { value: 0 } },
      vertexShader: `varying vec2 vU; void main(){ vU=uv*2.-1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
      fragmentShader: `varying vec2 vU; uniform float uK,uFlashK; uniform vec3 uC; void main(){ float d=length(vU); float a=atan(vU.x,vU.y); float t=abs(fract(a/6.2831853*12.+.5)-.5)*2.; float big=step(.8,1.-t*d*1.1)*step(.7,d)*step(d,.92);
        vec3 c=mix(uC*(.95-.35*d),uC*1.35,smoothstep(.5,.0,d))*uK*1.25; c=mix(c,vec3(.05,.04,.03),big*.9); c=mix(c,vec3(.05,.04,.03),smoothstep(.93,.97,d)*.9); c=mix(c,vec3(.05,.04,.03),(smoothstep(.63,.645,d)-smoothstep(.66,.675,d))*.6); gl_FragColor=vec4(mix(c,vec3(1.,.95,.85),uFlashK),1.); }`,
    });
    const disc = new THREE.Mesh(new THREE.CircleGeometry(0.66, 44), this.faceMat);
    disc.position.z = 0.04;
    this.dial.add(disc);
    // 눈: 태엽 구멍 두 개, 눈썹: 시침·분침
    const eyes = new Geo();
    for (const s of [-1, 1]) eyes.cyl(0.075, 0.075, 0.03, { c: C.ink, h: 0, p: [s * 0.23, 0.02, 0.06], r: [Math.PI / 2, 0, 0] }, 16).box(0.045, 0.13, 0.03, { c: C.ink, h: 0, p: [s * 0.23, -0.06, 0.06] });
    this.dial.add(eyes.mesh(m, { line: false, shadow: false }));
    for (const s of [-1, 1]) {
      const h = new THREE.Group();
      h.position.set(s * 0.05, 0.2, 0.08);
      h.add(new Geo().poly([[0, -0.028], [s * (s > 0 ? 0.46 : 0.36), -0.014], [s * (s > 0 ? 0.52 : 0.42), 0], [s * (s > 0 ? 0.46 : 0.36), 0.014], [0, 0.028]], 0.03, { c: C.ink, h: 0 }).mesh(m, { line: false, shadow: false }));
      this.dial.add(h);
      this.hands.push(h);
    }
    this.dial.add(new Geo().cyl(0.045, 0.045, 0.06, { c: C.brassHi, m: 1, p: [0, 0.2, 0.09], r: [Math.PI / 2, 0, 0] }, 14).mesh(m));
    // 등 뒤 장식 해머 4개
    const back = new Geo();
    for (const [a, l] of [[0.95, 1.5], [0.5, 1.75], [-0.5, 1.75], [-0.95, 1.5]] as const) {
      const x = Math.sin(a), y = Math.cos(a);
      back.cyl(0.06, 0.06, l, { c: C.iron, m: 0.8, p: [x * (0.7 + l / 2) , 2.2 + y * (0.5 + l / 2), -0.55], r: [0, 0, -a] }, 10);
      back.cyl(0.16, 0.16, 0.5, { c: C.brassDk, m: 1, p: [x * (0.7 + l), 2.2 + y * (0.5 + l), -0.55], r: [0, 0, -a + Math.PI / 2] }, 14).tor(0.165, 0.025, { c: C.brassHi, m: 1, p: [x * (0.7 + l) + y * 0.2, 2.2 + y * (0.5 + l) - x * 0.2, -0.55], r: [0, Math.PI / 2, 0] });
    }
    this.bell.add(back.mesh(m));
    // 타종 팔
    for (const s of [-1, 1]) {
      const up = new THREE.Group();
      up.position.set(s * 1.02, 2.2, 0.05);
      up.rotation.order = 'YXZ';
      up.add(new Geo().ball(0.34, { c: C.brass, m: 1 }, 20).cyl(0.13, 0.16, 1.15, { c: '#2f2e34', m: 0.8, p: [s * 0.08, -0.6, 0] }, 14).tor(0.17, 0.03, { c: C.brassHi, m: 1, p: [s * 0.08, -0.35, 0], r: [Math.PI / 2, 0, 0] }).mesh(m));
      this.bell.add(up);
      const fore = new THREE.Group();
      fore.position.set(s * 0.08, -1.2, 0);
      fore.add(new Geo().ball(0.24, { c: C.brassDk, m: 1 }, 16).cyl(0.12, 0.13, 1.0, { c: '#2f2e34', m: 0.8, p: [0, -0.5, 0] }, 14).cyl(0.42, 0.42, 1.05, { c: '#35343b', m: 0.85, p: [0, -1.1, 0.05], r: [Math.PI / 2, 0, 0] }, 20).tor(0.43, 0.05, { c: C.brass, m: 1, p: [0, -1.1, 0.42] }, Math.PI * 2, 26).tor(0.43, 0.05, { c: C.brass, m: 1, p: [0, -1.1, -0.32] }, Math.PI * 2, 26).cyl(0.3, 0.3, 0.06, { c: C.brassDk, m: 1, p: [0, -1.1, 0.59], r: [Math.PI / 2, 0, 0] }, 20).mesh(m));
      up.add(fore);
      this.arms.push({ up, fore });
    }
    // 진자 꼬리
    this.pend.position.set(0, 1.1, -0.2);
    this.pend.add(new Geo().cyl(0.04, 0.04, 1.2, { c: C.brass, m: 1, p: [0, -0.6, 0] }, 10).cyl(0.36, 0.36, 0.1, { c: C.brass, m: 1, p: [0, -1.3, 0], r: [Math.PI / 2, 0, 0] }, 28).gear(0.2, 12, 0.14, { c: C.brassHi, m: 1, p: [0, -1.3, 0] }, 0.5).mesh(m));
    this.bell.add(this.pend);
  }
  protected limbs(p: CP, dt: number) {
    const t = this.t;
    this.body.position.y += Math.sin(t * 1.3) * 0.09;
    // 큰 몸은 덜 눌린다
    this.body.scale.set(1, 1, 1);
    this.body.rotation.set(p.rx * 0.45, p.ry, p.rz * 0.5);
    const sad = this.state === 'stun' || this.state === 'asleep' || this.state === 'down';
    const swing = this.freed ? Math.sin(t * 2.6) * 0.16 * this.freed : 0;
    this.bell.rotation.z = damp(this.bell.rotation.z, swing + (this.state === 'windup' && this.mode === 'one' ? -this.side * 0.12 : 0), 8, dt);
    const g = this.crown.userData.g as THREE.Object3D[];
    const spd = this.state === 'stun' ? 0.1 : 0.6 + Math.abs(p.a) * 2;
    g[0].rotation.z += dt * spd;
    g[1].rotation.z -= dt * spd * 1.25;
    g[2].rotation.z += dt * spd * 1.5;
    this.arms.forEach((A, i) => {
      const s = i ? 1 : -1;
      const act = this.mode === 'both' || this.mode === 'wave' || s === this.side ? 1 : 0.18;
      const a = p.a * act;
      let ux = 0.25 + Math.sin(t * 1.3 + i) * 0.05;
      let uz = s * 0.35;
      let uy = 0;
      let f = -0.5;
      if (this.mode === 'sweep') {
        uy = s === this.side ? s * -a * 1.35 : 0;
        ux = lerp(ux, -1.25, Math.abs(a));
        f = lerp(f, -0.1, Math.abs(a));
      } else if (a < 0) {
        ux = lerp(ux, this.mode === 'wave' ? -1.2 : -2.75, -a);
        uz = lerp(uz, s * (this.mode === 'wave' ? 1.1 : 0.25), -a);
        f = lerp(f, -0.75, -a);
      } else {
        ux = lerp(ux, -0.72, a);
        uz = lerp(uz, s * -0.1, a);
        f = lerp(f, -0.32, a);
      }
      if (sad) {
        ux = 0.1;
        uz = s * 0.1;
        f = -0.12;
      }
      A.up.rotation.set(ux, uy, uz);
      A.fore.rotation.x = f;
    });
    this.pend.rotation.z = Math.sin(t * 2.6) * (sad ? 0.12 : 0.42);
    const mad = this.state === 'windup' || this.state === 'strike' || this.state === 'cast' ? 1 : 0;
    const brow = this.freed > 0.5 ? 0.42 : sad ? 0.4 : mad ? -0.42 : -0.12;
    this.hands.forEach((h, i) => (h.rotation.z = damp(h.rotation.z, (i ? 1 : -1) * -brow + 0, 9, dt)));
    const u = this.faceMat.uniforms;
    u.uK.value = damp(u.uK.value, sad ? 0.42 : mad ? 1.25 : 0.85 + this.freed * 0.4, 6, dt);
    u.uC.value.lerp(new THREE.Color(mad ? '#ff9a5a' : '#ffe2a0'), 1 - Math.exp(-5 * dt));
    this.dial.localToWorld(this.light.p.set(0, 0, 0.8));
    this.light.k = u.uK.value * 0.8;
  }
  faceMode(k: number) {
    this.freed = k;
  }
}
