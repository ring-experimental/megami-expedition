import * as THREE from 'three';
import { clamp, damp, ease, lerp } from '../gfx/util';
import { inkMat, type InkMat, type InkOpts } from '../gfx/ink';
import type { Detail } from '../gfx/heroes';

/** 표정. blink는 눈을 깜빡이는 순간 */
export type Expr = 'normal' | 'blink' | 'fight' | 'happy' | 'hurt' | 'sad' | 'closed' | 'open' | 'wide';

/** 모든 캐릭터·몬스터의 공통 뼈대. 앞 = +Z. 게임이 자리와 크기를 정한 틀(core/assets.ts) 안에 들어가므로, 자리를 물을 때는 세계 행렬로 답한다 */
export abstract class Actor {
  root = new THREE.Group();
  /** 연출용 안쪽 그룹(흔들림·기울기) */
  body = new THREE.Group();
  mats: InkMat[] = [];
  height = 1.6;
  radius = 0.5;
  hover = 0;
  t = 0;
  state = 'idle';
  st = 0;
  /** 상태별 진행값(0..1). windup 등에서 외부가 직접 준다 */
  k = 0;
  /** 필드 이동 속도(걷기/달리기 표현) */
  speed = 0;
  /** 이 기령이 내는 빛(세계 좌표). 장면이 fx.lights에 올려 따라다니게 한다 */
  light?: { c: string; r: number; k: number; p: THREE.Vector3 };
  /** 증기가 새는 자리 (fx/effects.ts의 SteamVent) */
  vent?: THREE.Object3D;
  /** 쏘는 것이 떠나는 자리. 없으면 몸 한가운데 */
  muzzle?: THREE.Object3D;
  protected flashK = 0;
  protected detail?: Detail;
  /** 이제 쓸 기술을 미리 듣고 몸짓을 고른다 (모양만 달라지고 때리는 순간은 같다) */
  aim?(m: { id: string; kind: string; hits: number[]; allTargets?: boolean }): void;

  constructor() {
    this.root.add(this.body);
  }
  protected mat(o: InkOpts = {}) {
    const m = inkMat(o);
    this.mats.push(m);
    return m;
  }
  /** 동작의 한 순간을 보인다. st: 동작을 시작하고 지난 시간(windup은 당긴 정도 0..1) */
  show(s: string, st: number) {
    this.state = s;
    this.st = st;
    this.k = s === 'windup' ? st : 0;
  }
  /** 맞았을 때의 섬광 0..1 */
  flash(k: number, c = '#fff3d0') {
    this.flashK = k * 0.85;
    for (const m of this.mats) m.flash(this.flashK, c);
  }
  dissolve(k: number) {
    for (const m of this.mats) m.dissolve(k);
    this.root.visible = k < 1;
  }
  tint(c: string, k: number) {
    for (const m of this.mats) m.tint(c, k);
  }
  chest(o = new THREE.Vector3()) {
    this.root.getWorldPosition(o).y += (this.hover + this.height * 0.55) * this.size();
    return o;
  }
  /** 세계에서의 배율 */
  size() {
    return this.root.matrixWorld.getMaxScaleOnAxis();
  }
  update(dt: number) {
    this.t += dt;
    this.st += dt;
    this.animate(dt);
    this.mark();
  }
  /** 다음에 그릴 때 카메라에 맞춰 면을 고르게 한다. 움직이지 않는 석상은 이것만 부른다 */
  mark() {
    this.detail?.mark();
  }
  protected abstract animate(dt: number): void;
}

// ───────────────────────── 인간형 리그 ─────────────────────────
const KEYS = ['x', 'y', 'z', 'rx', 'ry', 'rz', 'sx', 'sy', 'sz', 'hx', 'hy', 'hz', 'arx', 'ary', 'arz', 'er', 'alx', 'aly', 'alz', 'el', 'lrx', 'lrz', 'kr', 'llx', 'llz', 'kl', 'wx', 'wy', 'wz'] as const;
type Key = (typeof KEYS)[number];
export type Pose = Partial<Record<Key, number>>;
export type Clip = { dur: number; loop?: boolean; keys: [number, Pose, ((t: number) => number)?][] };
export const mixPose = (a: Pose, b: Pose, t: number): Pose => {
  const o: Pose = {};
  for (const k of KEYS) {
    const x = a[k] ?? 0;
    const y = b[k] ?? 0;
    if (x || y) o[k] = lerp(x, y, t);
  }
  return o;
};
const evalClip = (c: Clip, t: number): Pose => {
  const T = c.loop ? t % c.dur : Math.min(t, c.dur);
  const ks = c.keys;
  for (let i = ks.length - 1; i >= 0; i--) {
    if (T >= ks[i][0]) {
      const n = ks[i + 1];
      if (!n) return ks[i][1];
      return mixPose(ks[i][1], n[1], (n[2] ?? ease.io)((T - ks[i][0]) / (n[0] - ks[i][0])));
    }
  }
  return ks[0][1];
};

export type Joints = Record<'hips' | 'spine' | 'head' | 'armR' | 'foreR' | 'armL' | 'foreL' | 'legR' | 'shinR' | 'legL' | 'shinL' | 'hand' | 'weapon' | 'handL', THREE.Group>;

export class Biped extends Actor {
  j = {} as Joints;
  clips: Record<string, Clip> = {};
  /** 걸음의 위상. 빠르기가 바뀌어도 발이 튀지 않게 쌓아 간다 */
  private gait = 0;
  protected ready: Pose = {};
  protected rest: Pose = { arz: -0.14, alz: 0.14, er: -0.25, el: -0.25 };
  protected cur: Pose = {};
  chains: Chain[] = [];
  /** 이야기 연출이 지정하는 표정. 비어 있으면 동작에 맞춰 고른다 */
  expr?: Expr;
  private blink = 2;
  dims: { hip: number; spine: number; neck: number; shX: number; shY: number; shZ?: number; arm: number; legX: number; leg: number } = { hip: 0.52, spine: 0.03, neck: 0.44, shX: 0.2, shY: 0.33, arm: 0.21, legX: 0.095, leg: 0.24 };

  protected joints() {
    const d = this.dims;
    const mk = (n: keyof Joints, p: THREE.Object3D, x: number, y: number, z = 0) => {
      const g = new THREE.Group();
      g.position.set(x, y, z);
      g.rotation.order = 'YXZ';
      p.add(g);
      this.j[n] = g;
      return g;
    };
    const hips = mk('hips', this.body, 0, d.hip);
    const spine = mk('spine', hips, 0, d.spine);
    mk('head', spine, 0, d.neck);
    const ar = mk('armR', spine, -d.shX, d.shY, d.shZ);
    const fr = mk('foreR', ar, 0, -d.arm);
    const hand = mk('hand', fr, 0, -d.arm * 0.95);
    mk('weapon', hand, 0, 0);
    const al = mk('armL', spine, d.shX, d.shY, d.shZ);
    const fl = mk('foreL', al, 0, -d.arm);
    mk('handL', fl, 0, -d.arm * 0.95);
    const lr = mk('legR', hips, -d.legX, 0);
    mk('shinR', lr, 0, -d.leg);
    const ll = mk('legL', hips, d.legX, 0);
    mk('shinL', ll, 0, -d.leg);
  }
  protected pose(): Pose {
    const t = this.t;
    const c = this.clips[this.state];
    if (c) return evalClip(c, this.k > 0 ? this.k * c.dur : this.st);
    const br = Math.sin(t * 2.2);
    switch (this.state) {
      case 'run': {
        const run = clamp((this.speed - 2.5) / 4);
        const f = this.gait;
        const a = lerp(0.3, lerp(0.55, 1.05, run), clamp(this.speed / 2.2));
        const s = Math.sin(f);
        return {
          y: Math.abs(Math.cos(f)) * lerp(0.025, 0.07, run) - 0.02, sx: lerp(0.06, 0.32, run), sy: s * 0.16, sz: 0, hx: -lerp(0, 0.2, run),
          lrx: s * a, kr: Math.max(0, -Math.cos(f)) * lerp(0.7, 1.5, run) + 0.1, llx: -s * a, kl: Math.max(0, Math.cos(f)) * lerp(0.7, 1.5, run) + 0.1,
          arx: -s * a * 0.8, arz: -0.2, er: -lerp(0.4, 1.3, run), alx: s * a * 0.8, alz: 0.2, el: -lerp(0.4, 1.3, run), wx: 0.5 * run,
        };
      }
      case 'ready':
        return { ...this.ready, y: (this.ready.y ?? 0) + br * 0.008, sx: (this.ready.sx ?? 0) + br * 0.025, arx: (this.ready.arx ?? 0) + br * 0.03, alx: (this.ready.alx ?? 0) - br * 0.03 };
      default:
        return { ...this.rest, y: br * 0.006, sx: (this.rest.sx ?? 0) + br * 0.02, hx: (this.rest.hx ?? 0) + Math.sin(t * 0.9) * 0.03, hy: Math.sin(t * 0.55) * 0.16, arz: (this.rest.arz ?? 0) - br * 0.02, alz: (this.rest.alz ?? 0) + br * 0.02 };
    }
  }
  protected animate(dt: number) {
    this.gait += dt * lerp(6, lerp(8.5, 13, clamp((this.speed - 2.5) / 4)), clamp(this.speed / 2.2));
    const target = this.pose();
    const c2 = !!this.clips[this.state];
    const fast = c2;
    const rate = fast ? 34 : 14;
    for (const k of KEYS) this.cur[k] = damp(this.cur[k] ?? 0, target[k] ?? 0, rate, dt);
    const p = this.cur as Record<Key, number>;
    const J = this.j;
    // 앞뒤 회전(구르기)은 발밑이 아니라 몸 가운데를 축으로 돈다
    const pv = this.height * 0.32;
    this.body.position.set(p.x, p.y + pv * (1 - Math.cos(p.rx)), p.z - pv * Math.sin(p.rx));
    this.body.rotation.set(p.rx, p.ry, p.rz);
    J.spine.rotation.set(p.sx, p.sy, p.sz);
    J.head.rotation.set(p.hx, p.hy, p.hz);
    J.armR.rotation.set(p.arx, p.ary, p.arz);
    J.foreR.rotation.x = p.er;
    J.armL.rotation.set(p.alx, p.aly, p.alz);
    J.foreL.rotation.x = p.el;
    J.legR.rotation.set(p.lrx, 0, p.lrz);
    J.shinR.rotation.x = p.kr;
    J.legL.rotation.set(p.llx, 0, p.llz);
    J.shinL.rotation.x = p.kl;
    J.weapon.rotation.set(p.wx, p.wy, p.wz);
    // 무릎을 굽힌 만큼 골반이 내려간다
    const drop = Math.min(this.dims.leg * (2 - Math.cos(p.lrx) - Math.cos(p.lrx + p.kr)), this.dims.leg * (2 - Math.cos(p.llx) - Math.cos(p.llx + p.kl)));
    J.hips.position.y = this.dims.hip - drop;
    this.blink -= dt;
    if (this.blink < 0) this.blink = 1.6 + Math.random() * 3.4;
    const st = this.state;
    const auto: Expr = st === 'hurt' ? 'hurt' : st === 'down' ? 'closed' : st === 'victory' ? 'happy' : c2 || st === 'ready' ? (['talk', 'touch', 'kneel', 'point', 'reach', 'palm'].includes(st) ? 'normal' : 'fight') : 'normal';
    const e = this.expr ?? auto;
    this.emote(e, this.blink < 0.11 && (e === 'normal' || e === 'fight' || e === 'sad'));
    const wv = this.speed;
    for (const ch of this.chains) ch.update(dt, wv, this.t);
  }
  /** 표정을 얼굴에 그린다 (hero.ts) */
  protected emote(_e: Expr, _blink: boolean) {}
}

/** 스카프·머리카락·꼬리: 마디마다 한 박자씩 늦게 따라온다 */
export class Chain {
  nodes: THREE.Object3D[] = [];
  private vx: number[] = [];
  private prev = new THREE.Vector3();
  private pv = 0;
  constructor(private o: { base?: number; wave?: number; freq?: number; lift?: number; side?: number; max?: number } = {}) {}
  add(n: THREE.Object3D) {
    this.nodes.push(n);
    this.vx.push(0);
    return this;
  }
  update(dt: number, speed: number, t: number) {
    if (!this.nodes.length) return;
    const wp = this.nodes[0].getWorldPosition(new THREE.Vector3());
    const v = dt > 0 ? clamp(wp.distanceTo(this.prev) / Math.max(dt, 1e-3), 0, 14) : 0;
    this.prev.copy(wp);
    this.pv = damp(this.pv, Math.max(speed, v), 6, dt);
    const o = this.o;
    const lift = clamp(this.pv * (o.lift ?? 0.1), 0, o.max ?? 1.2);
    this.nodes.forEach((n, i) => {
      const w = Math.sin(t * (o.freq ?? 3) + this.pv * 0.4 * t * 0.2 - i * 0.9) * (o.wave ?? 0.1) * (1 + this.pv * 0.12);
      const target = (i === 0 ? (o.base ?? 0.2) + lift : lift * 0.12) + w;
      this.vx[i] = damp(this.vx[i], target, 12 - i * 1.6, dt);
      n.rotation.x = this.vx[i];
      n.rotation.z = Math.sin(t * (o.freq ?? 3) * 0.7 - i * 0.8) * (o.side ?? 0.08);
    });
  }
}
