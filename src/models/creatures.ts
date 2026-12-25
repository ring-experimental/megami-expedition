/** 기령(몬스터) 7종. 몸짓은 공용 수치(crouch·lunge·limb)로 표현하고, 각 종이 그 수치를 자기 몸으로 해석한다. */
import * as THREE from 'three';
import { Detail, heroMat, heroModel, heroProp } from '../gfx/heroes';
import { EMBER, flameMat, sootGlass, type LampLook } from '../gfx/flame';
import { DOTS, G, inkMat, type InkMat, type Patina } from '../gfx/ink';
import { BOIL, BUBBLES, CALM, type JellyUniforms } from '../gfx/jelly';
import { artTex } from '../gfx/sky';
import { clamp, damp, ease, lerp } from '../gfx/util';
import { Actor, type Pose } from './actor';
import { Hero, buildRig } from './hero';
import type { SpringChain } from './springs';

/** a: 공격 부위(-1 당김 … +1 내지름), sq: 눌림 */
type CP = { x: number; y: number; z: number; rx: number; ry: number; rz: number; sq: number; a: number; b: number };
const _c = new THREE.Vector3(), _v = new THREE.Vector3(), _z = new THREE.Vector3(0, 0, 1), _q = new THREE.Quaternion();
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
  protected detail = new Detail(this.root, 0.92);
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
    for (const s of this.springs) {
      s.floor = floor;
      s.update(dt, t, lerp(0.5, 1.4, clamp(this.speed / 6)));
    }
  }
}

// ───────────────────────── 보일러 젤리 ─────────────────────────
export class Jelly extends Creature {
  protected detail = new Detail(this.root, 1.17);
  private jelly: JellyUniforms;
  private n: Record<string, THREE.Group>;
  /** 조각의 쉬는 자리와 방향 */
  private rest: Record<string, { p: THREE.Vector3; q: THREE.Quaternion }> = {};
  /** 출렁임: x·z는 휜 정도, y는 늘어난 정도 */
  private sway = new THREE.Vector3();
  private swayV = new THREE.Vector3();
  private was = new THREE.Vector3(1e9, 0, 0);
  private vel = new THREE.Vector3();
  /** 끓는 정도, 눈두덩(+ 성남, - 걱정), 심장의 밝기 */
  private boil = 0;
  private brow = 0;
  private needles = [0, 1.2];
  /** 거품: 방위, 가운데에서 떨어진 정도, 빠르기, 크기, 오른 정도 */
  private bubbles = Array.from({ length: BUBBLES }, (_, i) => ({ a: i * 2.4, r: 0.1 + ((i * 7) % 5) * 0.045, v: 0.11 + (i % 4) * 0.028, s: 0.0105 + ((i * 5) % 4) * 0.0045, y: (i * 0.37) % 1 }));
  vent = new THREE.Object3D();
  muzzle = this.vent;
  constructor() {
    super();
    this.height = 1.05;
    this.radius = 0.62;
    this.hopA = 0.22;
    this.hopF = 5;
    const P = heroProp('slime'), U = P.mat.body.uniforms, tex = { map: U.uMap.value, plain: true, mat: [0, 0, 1] as [number, number, number], dens: 30, line: 2.6, ink: '#0d2f2c', hero: { aux: U.uAux.value, ps: U.uPS.value } };
    const gel = inkMat({ ...tex, jelly: true }), lid = inkMat(tex);
    this.jelly = gel.jelly!;
    this.n = P.nodes;
    U.uSpec.value = 0.6;
    this.mats.push(P.mat, gel, lid);
    for (const [k, g] of Object.entries(P.nodes)) {
      const m = k === 'slime' ? gel : k.startsWith('brow') ? lid : null;
      if (m) for (const o of g.children as THREE.Mesh[]) o.material = o.name === 'line' ? m.line : m.body;
      // 눈두덩은 멀찍이 두고 구웠다. 눈의 자리로 옮긴다
      const at = k.startsWith('brow') ? P.nodes['eye' + k.at(-1)] : g;
      this.rest[k] = { p: at.position.clone(), q: at.quaternion.clone() };
      g.position.copy(at.position);
      this.body.add(g);
    }
    this.vent.position.set(-0.151, 0.119, -0.01);
    this.vent.rotation.z = 0.23;
    this.vent.userData.vent = 'kettle';
    this.n.top.add(this.vent);
    this.detail.add(this.body);
  }
  protected targets(): Partial<CP> {
    const s = this.st, k = this.k, t = this.t;
    switch (this.state) {
      case 'windup':
        return { z: -0.2 * k, rx: -0.12 * k, sq: 1 - 0.3 * k, a: -k, x: k > 0.6 ? Math.sin(t * 60) * 0.01 : 0 };
      case 'strike':
        if (s < this.lead - 0.075) return { z: -0.24, rx: -0.14, sq: 0.68, a: -1 };
        if (s < this.lead + 0.1) return { z: 0.55, y: 0.06, rx: 0.32, sq: 1.26, a: 1 };
        return { z: 0.12, rx: 0.06, sq: 0.9, a: 0.2 };
      case 'cast':
        return { y: 0.02, sq: 1.2, a: -0.6 };
      case 'stun':
        return { rx: 0.1, rz: Math.sin(t * 3.2) * 0.12, sq: 0.84 };
      case 'down':
        // 녹아내려 웅덩이가 된다
        return { sq: 0.4 };
      case 'guard':
        return { z: -0.14, sq: 0.78 };
      case 'cower':
        return { sq: 0.76 + Math.sin(t * 34) * 0.015, x: Math.sin(t * 41) * 0.01 };
      case 'asleep':
        return { sq: 0.8 + Math.sin(t * 1.3) * 0.02 };
      default:
        return super.targets();
    }
  }
  /** 몸이 휜 만큼 얹힌 조각을 옮긴다. 휘는 식은 gfx/jelly.ts의 wobble과 같다 */
  private ride(k: string) {
    const g = this.n[k], r = this.rest[k], y = r.p.y, w = this.jelly.uWob.value;
    g.position.set(r.p.x + w.x * y * y, y, r.p.z + w.y * y * y);
    g.quaternion.setFromEuler(e0.set(2 * y * w.y, 0, -2 * y * w.x)).multiply(r.q);
    // 놋쇠와 눈두덩은 몸이 눌리거나 늘어나도 제 모양을 지킨다
    g.scale.set(1 / this.body.scale.x, 1 / this.body.scale.y, 1 / this.body.scale.z);
    return g;
  }
  protected limbs(p: CP, dt: number) {
    const t = this.t, S = this.state, J = this.jelly, off = this.hushed || S === 'asleep' || S === 'down';
    const mad = S === 'windup' || S === 'strike' || S === 'cast', sad = S === 'hurt' || S === 'cower' || S === 'stun' || S === 'down', glad = S === 'happy';
    // 몸이 움직인 가속도로 출렁인다. 세상의 움직임을 몸의 방향으로 돌려 잰다
    this.root.updateWorldMatrix(true, false);
    _c.set(p.x, 0, p.z).applyMatrix4(this.root.matrixWorld);
    _c.y = p.y;
    if (dt > 0) {
      const v = _v.copy(_c).sub(this.was).divideScalar(dt);
      if (v.lengthSq() > 900) v.set(0, 0, 0);
      const y = v.y;
      v.y = 0;
      v.applyQuaternion(this.root.getWorldQuaternion(_q).invert());
      v.y = y;
      const h = Math.min(dt, 0.033);
      for (const a of ['x', 'y', 'z'] as const) {
        const acc = clamp((v[a] - this.vel[a]) / Math.max(dt, 0.008), -160, 160);
        this.swayV[a] += (-this.sway[a] * 210 - this.swayV[a] * 7.5 - acc * (a === 'y' ? 0.1 : 0.26)) * h;
        this.sway[a] = clamp(this.sway[a] + this.swayV[a] * h, -0.2, 0.2);
      }
      this.vel.copy(v);
    }
    this.was.copy(_c);
    const w = J.uWob.value;
    w.x = this.sway.x + Math.sin(t * 1.3) * 0.012;
    w.y = this.sway.z + Math.sin(t * 1.7 + 1) * 0.01;
    w.z += dt * (2.1 + Math.min(this.speed, 4) * 1.6 + this.boil * 5);
    w.w = damp(w.w, off ? 0.006 : 0.016 + Math.min(this.speed, 3) * 0.006 + this.boil * 0.012, 5, dt);
    this.body.scale.y *= 1 + this.sway.y;
    this.body.scale.x *= 1 - this.sway.y * 0.5;
    this.body.scale.z *= 1 - this.sway.y * 0.5;
    // 심장: 성나면 끓고, 기절하거나 침묵하면 잦아든다
    this.boil = damp(this.boil, mad ? 1 : 0, mad ? 9 : 4, dt);
    J.uCoreK.value = damp(J.uCoreK.value, off ? 0.06 : S === 'stun' ? 0.45 : 1, 6, dt);
    J.uCoreC.value.forEach((c, i) => c.copy(CALM[i]).lerp(BOIL[i], this.boil));
    J.uCore.value.set(Math.sin(t * 0.8) * 0.012, 0.19 + Math.sin(t * 1.6) * 0.008 + this.boil * 0.02, 0.11, 0.105 * (1 + Math.sin(t * (2.6 + this.boil * 9)) * 0.05 + this.boil * 0.28 + (glad ? 0.15 : 0)));
    this.bubbles.forEach((b, i) => {
      b.y += dt * b.v * (1 + this.boil * 2.6) * (off ? 0.25 : 1);
      if (b.y > 1) b.y -= 1;
      const r = b.r * (1 - b.y * 0.35), a = b.a + t * 0.12;
      J.uBub.value[i].set(Math.sin(a) * r + Math.sin(t * 2.2 + i) * 0.008, 0.1 + b.y * 0.74, Math.cos(a) * r, b.s * Math.min(1, b.y * 8, (1 - b.y) * 7));
    });
    // 입
    const m = J.uMouth.value;
    const [smile, open, wave] = mad ? [-0.62, S === 'strike' ? 0.75 : 0.12, 0.15] : glad ? [1.25, 0.95, 0] : S === 'hurt' ? [-0.25, 0.7, 0.8] : S === 'stun' ? [-0.12, 0.12, 1] : S === 'down' ? [-0.5, 0.05, 0.3] : S === 'cower' ? [-0.45, 0.1, 0.9] : S === 'guard' ? [-0.2, 0, 0.2] : off ? [0.1, 0, 0]
      : S === 'talk' ? [0.8, 0.45 + 0.42 * Math.sin(t * 13) * Math.sin(t * 5.3), 0] : [0.95, 0.34 + Math.sin(t * 0.9) * 0.08, 0];
    m.x = damp(m.x, smile, 13, dt);
    m.y = damp(m.y, open, S === 'talk' ? 30 : 15, dt);
    m.z = damp(m.z, wave, 10, dt);
    m.w = damp(m.w, mad ? 0.17 : S === 'stun' || S === 'hurt' ? 0.13 : 0.205, 10, dt);
    // 조각들
    const top = this.ride('top');
    if (mad) top.position.x += Math.sin(t * 57) * 0.0035;
    // 몸이 납작해지면 그만큼 파묻힌다
    const sink = (0.055 * Math.max(0, 1 - this.body.scale.y)) / this.body.scale.y;
    top.position.y -= sink;
    const wheel = this.ride('wheel');
    wheel.position.y -= sink - (this.rest.wheel.p.y - this.rest.top.p.y) * (1 / this.body.scale.y - 1);
    wheel.rotateY((this.turn += dt * (off ? 0 : mad ? 9 : glad ? 5 : 0.6)));
    this.brow = damp(this.brow, mad ? 1 : S === 'down' ? 0 : sad ? -1 : 0, 12, dt);
    'LR'.split('').forEach((c, i) => {
      const s = i ? -1 : 1, f = Math.abs(this.brow);
      this.ride('eye' + c);
      const b = this.ride('brow' + c);
      b.visible = f > 0.03;
      b.translateZ(lerp(-0.075, 0.034, f)).translateY(lerp(0, -0.034, f)).rotateZ(s * this.brow * 0.36);
      // 바늘: 평소에는 두 눈이 딴청을 부리고, 성나면 붉은 눈금으로 넘어간다
      const to = mad ? 2.05 + Math.sin(t * 47 + i) * 0.1 : S === 'hurt' ? -1.6 : off ? -2.3 : glad ? Math.sin(t * 9) * 0.7 : (i ? 0.02 : 1.15) + Math.sin(t * 1.1 + i * 2) * 0.22 + Math.sin(t * 8.3 + i) * 0.035;
      this.needles[i] = S === 'stun' ? this.needles[i] + dt * 11 : damp(this.needles[i] - Math.round((this.needles[i] - to) / 6.2832) * 6.2832, to, 9, dt);
      this.ride('needle' + c).rotateZ(-s * this.needles[i]);
    });
  }
  private turn = 0;
}

// ───────────────────────── 램프 위스프 ─────────────────────────
/** 등롱의 빛깔: 불꽃과 유리, 둘레를 비추는 빛, 불빛이 닿은 안쪽, 놋쇠에 앉은 녹청 */
export type WispLook = { lamp: LampLook; light: string; lit?: string; patina?: Patina };
const WILD: WispLook = { lamp: EMBER, light: '#ff9a3a' };

export class Wisp extends Creature {
  protected rings: THREE.Object3D[] = [];
  protected wings: THREE.Group[] = [];
  private flame: THREE.Mesh;
  private fire: THREE.ShaderMaterial;
  private glass: THREE.ShaderMaterial[] = [];
  private brass: InkMat;
  protected detail = new Detail(this.root, 1.15);
  light = { c: '', r: 5, k: 0.9, p: new THREE.Vector3(0, -99, 0) };
  constructor(look = WILD) {
    super();
    this.light.c = look.light;
    this.height = 1.0;
    this.radius = 0.5;
    this.hover = 0.75;
    this.hopA = 0.08;
    this.hopF = 3;
    // 육각 등롱과 구리 깃 날개. 앞이 유리면이고, 고리는 하나를 둘로 쓴다
    const P = heroProp('wisp', 2.4, look.patina), N = P.nodes;
    this.brass = P.mat;
    this.mats.push(P.mat);
    if (look.lit) P.mat.body.uniforms.uHot.value.set(...new THREE.Color(look.lit).toArray(), 1.5);
    this.body.add(N.wisp, N.wingR, N.wingL);
    this.wings.push(N.wingR, N.wingL);
    for (const r of [N.ring, N.ring.clone()]) {
      const h = new THREE.Group();
      r.position.set(0, 0, 0);
      h.position.y = 0.36;
      h.add(r);
      this.body.add(h);
      this.rings.push(h);
    }
    // 불꽃 뒤의 그을린 유리, 불꽃, 앞 유리의 차례로 그린다
    const pane = new THREE.CylinderGeometry(0.236, 0.189, 0.48, 6, 1, true);
    for (const back of [true, false]) {
      const g = new THREE.Mesh(pane, sootGlass(back, look.lamp));
      g.position.y = 0.331;
      g.rotation.y = Math.PI / 6;
      g.renderOrder = back ? 3 : 5;
      this.glass.push(g.material);
      this.body.add(g);
    }
    this.fire = flameMat(look.lamp);
    this.flame = new THREE.Mesh(new THREE.PlaneGeometry(0.56, 0.62).translate(0, 0.24, 0), this.fire);
    this.flame.position.y = 0.105 + (look.lamp.lift ?? 0);
    this.flame.renderOrder = 4;
    this.body.add(this.flame);
    this.detail.add(this.body);
  }
  dissolve(k: number) {
    super.dissolve(k);
    for (const m of [this.fire, ...this.glass]) m.uniforms.uK.value = 1 - k;
  }
  protected limbs(p: CP, dt: number) {
    const t = this.t;
    this.body.position.y += Math.sin(t * 2) * 0.07;
    const mad = this.state === 'windup' || this.state === 'strike' || this.state === 'cast';
    // 불꽃의 표정: 성남, 웃음, 어지러움, 말하는 입, 깜빡임
    const u = this.fire.uniforms, to = (n: string, v: number, r = 14) => (u[n].value = damp(u[n].value, v, r, dt)), out = this.state === 'down' || this.state === 'asleep' || this.hushed;
    to('uMad', mad ? 1 : 0, 9);
    to('uJoy', this.state === 'happy' || this.state === 'hurt' ? 1 : 0);
    to('uDizzy', this.state === 'stun' ? 1 : 0);
    to('uOpen', this.state === 'happy' ? 1 : this.state === 'talk' ? Math.max(0, Math.sin(t * 11)) : 0, 30);
    to('uShut', out || (t + 1.3) % 3.4 < 0.13 ? 1 : 0, 45);
    const s = this.state === 'stun' ? 0.72 : this.state === 'down' ? 0.5 : mad ? 1.35 : 1;
    this.flame.scale.setScalar(damp(this.flame.scale.x, s, 8, dt));
    this.rings[0].rotation.set(0.5, t * 0.9, 0.9 + p.a * 0.4);
    this.rings[1].rotation.set(-0.4, -t * 1.2, -0.7 - p.a * 0.4);
    this.wings.forEach((w, i) => (w.rotation.z = (i ? 1 : -1) * (Math.sin(t * (mad ? 26 : 13)) * 0.35 + 0.15)));
    this.body.getWorldPosition(this.light.p).y += 0.4;
    this.light.k = 0.9 * s * (1 + Math.sin(t * 17) * 0.08 + Math.sin(t * 7.3) * 0.06);
    // 등롱 안쪽이 불꽃을 따라 밝아진다
    this.brass.body.uniforms.uGlow.value = this.glass[0].uniforms.uLit.value = this.light.k * 1.1;
  }
}

// ───────────────────────── 놋쇠 딱정벌레 ─────────────────────────
export class Beetle extends Creature {
  private n: Record<string, THREE.Group>;
  private ink: InkMat;
  private legs: { g: THREE.Group; s: number; i: number; hip: THREE.Vector3 }[] = [];
  private open = 0;
  private flat = 0;
  protected detail = new Detail(this.root, 1.92);
  constructor() {
    super();
    this.height = 1.3;
    this.radius = 0.85;
    this.hopA = 0.05;
    this.hopF = 11;
    const P = heroProp('beetle'), N = (this.n = P.nodes);
    this.ink = P.mat;
    this.mats.push(P.mat);
    P.mat.body.uniforms.uSpec.value = 0.55;
    this.eye = { uniforms: { uK: { value: 1.5 } } };
    this.body.add(N.beetle, N.head, N.shellL, N.shellR);
    for (const i of [0, 1, 2]) for (const k of ['L', 'R']) {
      const g = N[`leg${i}${k}`];
      this.root.add(g);
      this.legs.push({ g, s: k === 'L' ? 1 : -1, i, hip: g.position.clone() });
    }
    this.detail.add(this.root);
  }
  protected limbs(p: CP, dt: number) {
    const t = this.t, S = this.state, N = this.n;
    // 뿔: 숙였다가 떠받는다
    N.head.rotation.x = (p.a < 0 ? -p.a * 0.62 : -p.a * 0.35) + 0.04 + Math.sin(t * 2) * 0.03;
    N.head.rotation.z = S === 'stun' ? Math.sin(t * 3.2) * 0.16 : 0;
    // 등딱지: 힘을 모으거나 신이 나면 벌어지고, 뛰어 비킬 때 활짝 편다
    this.open = damp(this.open, S === 'windup' ? this.k * 0.75 : S === 'cast' ? 0.9 : S === 'evade' && this.st < 0.3 ? 1.1 : S === 'happy' ? 0.7 + Math.sin(t * 34) * 0.12 : S === 'stun' || S === 'down' ? 0.3 : 0, 16, dt);
    const o = this.open * 0.42;
    N.shellL.rotation.set(o, -o * 1.07, o);
    N.shellR.rotation.set(o, o * 1.07, -o);
    // 쓰러지면 배를 깔고 납작해진다
    this.flat = damp(this.flat, S === 'down' ? 1 : 0, 9, dt);
    if (this.flat > 0.01) {
      this.body.position.y = lerp(this.body.position.y, -0.19, this.flat);
      this.body.rotation.set(lerp(p.rx, 0.05, this.flat), p.ry, lerp(p.rz, 0.07, this.flat));
    }
    // 다리는 몸을 따라다니고 발은 땅에 남는다: 몸이 나아간 만큼 뒤로 젖히고, 내려앉은 만큼 벌린다. 셋씩 번갈아 딛고, 뛰면 오므린다
    this.body.updateMatrix();
    const mv = S === 'walk' ? 1 : 0, fly = S === 'evade' || S === 'happy' ? clamp((this.body.position.y - 0.02) / 0.15) : 0;
    for (const { g, s, i, hip } of this.legs) {
      const ph = t * this.hopF + ((i + (s > 0 ? 0 : 1)) % 2) * Math.PI, twitch = mv || S === 'down' ? 0 : Math.max(0, Math.sin(t * 0.9 + i * 2.1 + s)) ** 12 * 0.1;
      const h = g.position.copy(hip).applyMatrix4(this.body.matrix), dy = clamp((hip.y - h.y) / 0.42, -0.5, 0.6), go = clamp((h.z - hip.z) / 0.5, -0.5, 0.75);
      g.rotation.z = s * (Math.max(0, Math.sin(ph)) * 0.32 * mv + lerp(dy, -0.35, fly) + twitch);
      g.rotation.y = s * (Math.cos(ph) * 0.26 * mv + lerp(S === 'evade' ? 0 : go, 0.25, fly));
    }
    const k = this.eye!.uniforms.uK.value as number, u = this.ink.body.uniforms;
    u.uGlow.value = k * 0.28;
    u.uOut.value = 1 - clamp((k - 0.06) / 0.4);
  }
}

// ───────────────────────── 프리즘 나방 ─────────────────────────
const wingMat = () =>
  new THREE.ShaderMaterial({
    transparent: true, side: THREE.DoubleSide, depthWrite: true,
    uniforms: { t: { value: artTex('dec_wing') }, uK: { value: 1 }, uFlashK: { value: 0 }, uSun: G.uSun, uRes: G.uRes, uVeil: { value: 0 } },
    vertexShader: `varying vec2 vU; varying vec3 vN; varying vec3 vP; void main(){ vU=uv; vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: `varying vec2 vU; varying vec3 vN; varying vec3 vP; uniform sampler2D t; uniform float uK,uFlashK; uniform vec3 uSun;
      ${DOTS}
      void main(){ dots(uVeil); vec4 c=texture2D(t,vU); if(c.a<.5) discard; vec3 V=normalize(cameraPosition-vP); float f=pow(1.-abs(dot(normalize(vN),V)),2.);
        float l=dot(c.rgb,vec3(.33)); vec3 o=c.rgb*(.75+.45*abs(dot(normalize(vN),uSun)))+c.rgb*l*.7*uK+vec3(.5,.6,.7)*f*l*.6; o=mix(o,vec3(1.,.95,.8),uFlashK); gl_FragColor=vec4(o,1.); }`,
  });
export class Moth extends Creature {
  private n: Record<string, THREE.Group>;
  private ink: InkMat;
  private wings: THREE.Group[] = [];
  private wm = wingMat();
  private sunk = 0;
  protected detail = new Detail(this.root, 1.3);
  constructor() {
    super();
    this.height = 1.0;
    this.radius = 0.55;
    this.hover = 0.85;
    this.hopA = 0.12;
    this.hopF = 4;
    const P = heroProp('moth'), N = (this.n = P.nodes);
    this.ink = P.mat;
    this.mats.push(P.mat);
    P.mat.body.uniforms.uSpec.value = 0.55;
    for (const a of [N.antL, N.antR]) {
      a.position.sub(N.head.position);
      N.head.add(a);
    }
    this.body.add(N.moth, N.head, N.leg0L, N.leg0R, N.leg1L, N.leg1R, N.leg2L, N.leg2R);
    // 날개 넉 장은 등의 톱니 축에 꽂힌다
    for (const s of [-1, 1])
      for (const low of [0, 1]) {
        const w = new THREE.Group();
        w.position.set(s * 0.1, low ? 0.406 : 0.49, low ? -0.163 : -0.152);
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
    this.detail.add(this.body);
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
    const t = this.t, S = this.state, N = this.n, to = (v: number, x: number, r = 9) => damp(v, x, r, dt);
    const mad = S === 'windup' || S === 'cast' ? 1 : 0, limp = S === 'stun' || S === 'down' || S === 'asleep';
    this.wm.uniforms.uK.value = to(this.wm.uniforms.uK.value, 1 + mad * 3, 8);
    // 쓰러지면 바닥으로 내려앉는다
    this.sunk = to(this.sunk, S === 'down' ? 0.72 : S === 'stun' ? 0.18 : 0, 5);
    this.body.position.y += Math.sin(t * 2.6) * 0.09 * (S === 'down' ? 0 : 1) - this.sunk;
    const f = limp ? 0.15 : 1;
    for (const w of this.wings) {
      const { s, low } = w.userData as { s: number; low: number };
      const a = Math.sin(t * 9 * f - low * 0.6) * 0.5 * f + (mad ? -0.5 : 0.1) + (1 - f) * 0.9;
      w.rotation.y = s * a;
    }
    // 머리와 더듬이, 매달린 다리가 날갯짓을 따라 흔들린다
    N.head.rotation.set(to(N.head.rotation.x, limp ? 0.22 : p.a * 0.16 + Math.sin(t * 1.9) * 0.04), to(N.head.rotation.y, mad || limp ? 0 : Math.sin(t * 0.8) * 0.22), to(N.head.rotation.z, S === 'stun' ? Math.sin(t * 3.2) * 0.2 : Math.sin(t * 1.3) * 0.05));
    const joy = S === 'happy' ? Math.sin(t * 13) * 0.16 : 0;
    for (const s of [-1, 1]) {
      const k = s > 0 ? 'L' : 'R', w = Math.sin(t * 2.3 + s * 0.7);
      N['ant' + k].rotation.set(to(N['ant' + k].rotation.x, limp ? 0.75 : mad ? -0.3 : w * 0.07, 7), 0, s * (joy - (limp ? 0.25 : 0) + w * 0.04));
      for (const i of [0, 1, 2]) {
        const g = N[`leg${i}${k}`], back = i === 2 ? 1 : 0.5;
        g.rotation.x = to(g.rotation.x, (S === 'walk' || S === 'evade' ? 0.35 : S === 'strike' ? -0.55 : limp ? 0.18 : 0.04) * back + Math.sin(t * 2.6 - i * 0.7 + s * 0.4) * 0.07 * back, 10);
      }
    }
    // 배의 보석
    const u = this.ink.body.uniforms;
    u.uGlow.value = to(u.uGlow.value, this.hushed || S === 'down' || S === 'asleep' ? 0 : mad ? 1.1 : S === 'stun' ? 0.2 : 0.5 + Math.sin(t * 2.6) * 0.1, 8);
    u.uOut.value = 1 - clamp(u.uGlow.value / 0.2);
  }
}

// ───────────────────────── 태엽 기사 ─────────────────────────
const KR: Pose = { y: -0.02, ry: -0.3, sx: 0.1, sy: -0.1, hy: 0.35, arx: -0.75, arz: -0.3, er: -0.7, wx: -0.95, alx: -0.35, alz: 0.4, el: -1.0, lrx: 0.3, kr: 0.35, llx: -0.32, kl: 0.32 };
const UP = new THREE.Vector3(0, 1, 0), hm = new THREE.Matrix4(), hq = new THREE.Quaternion(), hr = new THREE.Quaternion(), hp = new THREE.Vector3(), hx = new THREE.Vector3(), hy = new THREE.Vector3(), hz = new THREE.Vector3(), rootQ = new THREE.Quaternion();
/** 할버드의 자루 끝, 창끝, 도끼날의 자리 (손에서 본 길이) */
const HB = { butt: -0.87, tip: 1.35, edge: 1.05, blade: 0.313 };
export class Knight extends Hero {
  private glow = 1.7;
  private slide = 0;
  private roll = 0;
  private axe: THREE.Group;
  hushed = false;
  constructor() {
    super('knight');
    this.radius = 0.7;
    this.root.scale.setScalar(1.34);
    // 할버드 (+Z가 창끝, -Y가 도끼날). 감은 가죽의 가운데를 쥔다
    const J = this.j, ax = heroProp('knight_axe');
    J.weapon.position.set(0.05, -0.081, 0.019);
    J.weapon.add((this.axe = ax.g));
    this.mats.push(ax.mat);
    this.detail.add(ax.g);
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
      happy: { dur: 1, keys: [[0, KR], [0.5, { sx: 0.35, hx: 0.35, llx: -1.45, kl: 1.55, lrx: 0.15, kr: 1.75, arx: -0.8, arz: -0.5, er: -0.6, wx: -0.4, alx: -0.9, alz: -0.4, el: -1.4 }, ease.out], [1, { sx: 0.35, hx: 0.35, llx: -1.45, kl: 1.55, lrx: 0.15, kr: 1.75, arx: -0.8, arz: -0.5, er: -0.6, wx: -0.4, alx: -0.9, alz: -0.4, el: -1.4 }]] },
    });
  }
  /** 걸을 때도 할버드는 어깨에 멘 채, 빈 팔만 젓는다 */
  protected pose(): Pose {
    const p = super.pose();
    return this.state === 'run' ? { ...p, arx: KR.arx! + (p.arx ?? 0) * 0.12, arz: KR.arz, er: KR.er, wx: KR.wx } : p;
  }
  protected animate(dt: number) {
    // 비틀거리거나 무릎을 꿇을 때는 할버드를 세워 짚는다
    this.hold = this.state === 'stun' || this.state === 'happy' ? UP : undefined;
    super.animate(dt);
  }
  /** 할버드가 바닥을 뚫지 않게, 닿는 만큼 자루를 손 안에서 밀고 그래도 모자라면 주먹째 든다 */
  private plant(dt: number) {
    const J = this.j;
    J.weapon.updateWorldMatrix(true, false);
    hm.copy(this.root.matrixWorld).invert().multiply(J.weapon.matrixWorld).decompose(hp, hq, hx);
    hz.set(0, 0, 1).applyQuaternion(hq);
    const y = hp.y - 0.02, d = hz.y, X = hx.set(1, 0, 0).applyQuaternion(hq).y, Y = hy.set(0, 1, 0).applyQuaternion(hq).y;
    const to = this.hold && d > 0.6 ? clamp(-HB.butt - y / d, -0.3, 0.5) : d > 0 ? clamp(-HB.butt - y / Math.max(d, 0.05), 0, 0.45) : -clamp(HB.tip - y / Math.max(-d, 0.05), 0, 0.35);
    this.slide = damp(this.slide, to, 16, dt);
    this.axe.position.z = this.slide;
    // 도끼날이 닿으면 자루를 굴려 날을 눕힌다
    const need = d > 0 ? Math.min(1, y / (-HB.butt - this.slide)) : -Math.min(1, y / (HB.tip + this.slide)), ok = d > 0 ? need >= d : need <= d;
    const p = ok ? d : need, a = Math.sqrt(1 - p * p), room = (y + p * (HB.edge + this.slide)) / HB.blade, turn = Math.acos(clamp(room / Math.max(a, 1e-3), -1, 1)), at = Math.atan2(X, Y);
    this.roll = damp(this.roll, a * Math.cos(at) > room ? (this.roll > 0.05 ? turn : -turn) - at : 0, 16, dt);
    this.axe.rotation.z = this.roll;
    if (ok) return;
    hx.crossVectors(hz, UP).normalize();
    hr.setFromAxisAngle(hx, Math.asin(need) - Math.asin(d));
    // 뿌리에서 본 회전을 팔뚝에서 본 회전으로 바꾼다
    J.foreR.getWorldQuaternion(hq).premultiply(this.root.getWorldQuaternion(rootQ).invert());
    J.hand.quaternion.premultiply(hr.premultiply(rootQ.copy(hq).invert()).multiply(hq));
  }
  protected late(dt: number) {
    this.plant(dt);
    const off = this.hushed || this.state === 'down' || this.state === 'asleep', u = this.ink.body.uniforms;
    this.glow = damp(this.glow, off ? 0.05 : this.state === 'windup' ? 3 : 1.7, 8, dt);
    u.uGlow.value = this.glow * 0.4;
    u.uOut.value = 1 - clamp((this.glow - 0.06) / 0.4);
    this.bone.key.rotation.z += dt * (off || this.state === 'stun' ? 0 : 1.1);
  }
}

// ───────────────────────── 그란 카리용 ─────────────────────────
export class Carillon extends Creature {
  private n: Record<string, THREE.Group>;
  private ink: InkMat;
  private arms: { up: THREE.Group; fore: THREE.Group; a: number }[] = [];
  private bell = new THREE.Group();
  /** 더 칠 횟수, 마지막으로 친 뒤의 시간 (아직 치지 않았으면 -1) */
  private left = 0;
  private since = -1;
  /** 문자판이 보는 쪽, 시침과 분침이 돌아간 각, 달아오른 정도 */
  private face: THREE.Quaternion;
  private hands = [0, 0];
  private hot = 0;
  private roll = 0;
  private sunk = 0;
  private pin: THREE.Vector3;
  protected detail = new Detail(this.root, 4.5);
  /** 어느 팔로 치는가 */
  side = 1;
  mode: 'one' | 'both' | 'sweep' | 'wave' | 'rewind' = 'one';
  /** 침이 뽑히면 1 → 밝은 얼굴 */
  freed = 0;
  light = { c: '#ffd98a', r: 7, k: 0.7, p: new THREE.Vector3(0, -99, 0) };
  constructor() {
    super();
    this.height = 4.4;
    this.radius = 1.9;
    this.hover = 0.55;
    const P = heroProp('carillon'), N = (this.n = P.nodes);
    this.ink = P.mat;
    this.mats.push(P.mat);
    P.mat.body.uniforms.uSpec.value = 0.4;
    P.mat.body.uniforms.uHot.value.set(...new THREE.Color('#f2442c').toArray(), 0);
    this.body.add(this.bell);
    this.face = N.minhand.quaternion.clone();
    this.pin = N.needle.position.clone();
    // 타종 팔: 팔꿈치 아래는 위팔에 매달린다
    for (const k of ['R', 'L']) {
      const up = N['arm' + k], fore = N['fore' + k];
      up.rotation.order = 'YXZ';
      fore.position.sub(up.position);
      up.add(fore);
      this.arms.push({ up, fore, a: 0 });
    }
    for (const [k, g] of Object.entries(N)) if (!k.startsWith('fore')) this.bell.add(g);
    this.detail.add(this.body);
  }
  /** 하나를 노리면 두 팔로 번갈아 치고, 모두를 노리면 함께 내려친다. 진자 베기는 휩쓸고, 되감을 때는 바늘이 거꾸로 돈다 */
  aim(m: { id: string; kind: string; hits: number[]; allTargets?: boolean }) {
    this.mode = m.id === 'pendulum_sweep' ? 'sweep' : m.kind === 'self' ? 'rewind' : m.kind !== 'melee' ? 'wave' : m.allTargets ? 'both' : 'one';
    this.left = m.hits.length;
    this.since = -1;
    this.side = -this.side;
  }
  show(s: string, st: number) {
    // 이어 치는 타격마다 팔을 바꾼다
    if (s === 'strike' && (this.state !== 'strike' || st < this.st - 0.05)) {
      if (this.since >= 0 && this.mode !== 'both') this.side = -this.side;
      this.left--;
      this.since = 0;
    }
    super.show(s, st);
  }
  protected limbs(p: CP, dt: number) {
    const t = this.t, S = this.state, N = this.n;
    this.body.position.y += Math.sin(t * 1.3) * 0.09;
    // 큰 몸은 덜 눌린다
    this.body.scale.set(1, 1, 1);
    this.body.rotation.set(p.rx * 0.45, p.ry, p.rz * 0.5);
    this.sunk = damp(this.sunk, S === 'down' ? 0.34 : 0, 6, dt);
    this.body.position.y -= this.sunk;
    // 더 칠 것이 남았으면 다음 팔을 치켜들어 둔다
    if (S === 'stun' || S === 'down') this.left = 0;
    else if (this.since >= 0) this.since += dt;
    const more = this.left > 0 && this.since > 0 && this.since < 1.4;
    const sad = S === 'stun' || S === 'asleep' || S === 'down', mad = S === 'windup' || S === 'strike' || S === 'cast' || more;
    const swing = this.freed ? Math.sin(t * 2.6) * 0.16 * this.freed : 0;
    this.bell.rotation.z = damp(this.bell.rotation.z, swing + (S === 'windup' && this.mode === 'one' ? -this.side * 0.12 : 0), 8, dt);
    // 맞물린 톱니 (이 20, 18, 18, 16개)
    const back = this.mode === 'rewind' && S === 'cast';
    this.roll += dt * (back ? -7 : S === 'stun' ? 0.1 : S === 'down' ? 0 : 0.6 + Math.abs(p.a) * 2);
    N.gearA.rotation.z = this.roll;
    N.gearB.rotation.z = N.gearC.rotation.z = (-this.roll * 20) / 18;
    N.gearD.rotation.z = (this.roll * 20) / 16;
    this.arms.forEach((A, i) => {
      const s = i ? 1 : -1;
      const both = this.mode === 'both' || this.mode === 'wave' || this.mode === 'rewind', act = both || s === this.side;
      const next = more && (both ? this.since > 0.24 : !act);
      const a = (A.a = damp(A.a, next ? -0.92 : act ? p.a : p.a * 0.18, next ? 13 : 60, dt));
      let ux = 0.25 + Math.sin(t * 1.3 + i) * 0.05;
      let uz = s * 0.35;
      let uy = 0;
      let f = -0.5;
      if (this.mode === 'sweep') {
        // 더 돌리면 팔이 종을 뚫는다
        uy = s === this.side ? s * -a * 0.8 : 0;
        ux = lerp(ux, -1.25, Math.abs(a));
        f = lerp(f, -0.1, Math.abs(a));
      } else if (a < 0) {
        ux = lerp(ux, this.mode === 'wave' || this.mode === 'rewind' ? -1.2 : -2.75, -a);
        uz = lerp(uz, s * (this.mode === 'wave' || this.mode === 'rewind' ? 1.1 : 0.25), -a);
        f = lerp(f, -0.75, -a);
      } else {
        ux = lerp(ux, -0.72, a);
        uz = lerp(uz, s * -0.1, a);
        f = lerp(f, -0.32, a);
      }
      if (sad) {
        // 쓰러지면 팔이 바닥에 늘어진다
        ux = S === 'down' ? -0.55 : 0.1;
        uz = s * (S === 'down' ? 0.3 : 0.1);
        f = S === 'down' ? -0.75 : -0.12;
      }
      // 이 모델의 팔은 처음부터 조금 벌어지고 굽어 있다
      A.up.rotation.set(ux - 0.15, uy, uz - s * 0.32 + (sad ? s * 0.22 : 0));
      A.fore.rotation.x = f + 0.38;
    });
    // 등 뒤의 작은 망치들: 힘을 모으면 들렸다가 함께 내려친다
    for (const i of [0, 1, 2]) {
      const lift = S === 'windup' ? 0.2 * this.k : S === 'strike' ? -0.16 : S === 'cast' ? Math.max(0, Math.sin(t * 13 - i * 1.6)) * 0.24 : sad ? -0.12 : this.freed ? Math.max(0, Math.sin(t * 5.2 - i * 0.9)) * 0.2 * this.freed : Math.sin(t * 1.3 - i * 0.8) * 0.025;
      N[`ham${i}L`].rotation.z = damp(N[`ham${i}L`].rotation.z, lift, 20, dt);
      N[`ham${i}R`].rotation.z = -N[`ham${i}L`].rotation.z;
    }
    N.pend.rotation.z = Math.sin(t * 2.6) * (sad ? 0.12 : 0.42);
    // 표정: 여느 때는 8시 20분으로 처지고, 성나면 10시 10분으로 치켜뜨고, 풀려나면 12시 5분이 된다
    const to = this.freed > 0.5 ? [2.09, -2.62] : sad ? [-0.78, 0.78] : mad ? [1.0, -1.0] : [0, 0];
    this.hands = this.hands.map((h, i) => (back ? h + dt * (i ? 14 : 1.2) : damp(h - Math.round((h - to[i]) / 6.2832) * 6.2832, to[i], S === 'stun' ? 3 : 9, dt)));
    N.hourhand.quaternion.copy(this.face).multiply(_q.setFromAxisAngle(_z, this.hands[0]));
    N.minhand.quaternion.copy(this.face).multiply(_q.setFromAxisAngle(_z, this.hands[1] + (S === 'stun' ? Math.sin(t * 5) * 0.25 : 0)));
    // 문자판의 빛
    const u = this.ink.body.uniforms;
    u.uGlow.value = damp(u.uGlow.value, this.hushed || S === 'down' ? 0.02 : sad ? 0.08 : mad ? 0.34 : 0.2 + this.freed * 0.12 + Math.sin(t * 1.3) * 0.02, 6, dt);
    this.hot = damp(this.hot, mad ? 1 : 0, mad ? 9 : 4, dt);
    u.uHot.value.w = this.hot * 2.2;
    this.light.c = this.hot > 0.5 ? '#ff6a48' : '#ffd98a';
    N.minhand.localToWorld(this.light.p.set(0, 0, 0.8));
    this.light.k = 0.25 + u.uGlow.value * 2.4;
  }
  faceMode(k: number) {
    this.freed = k;
    // 검은 정숙 침은 꽂힌 쪽으로 되짚어 뽑혀 나온다
    this.n.needle.position.copy(this.pin).addScaledVector(_c.set(0.497, 0.367, 0.786), k * 1.6);
    this.n.needle.visible = k < 0.98;
  }
}
