/** 증기 골렘: 폐공장의 용광로가 깨어난 거인. 모델과 뼈대는 tools/heroes/golem.py·golem_rig.py가 만든다. 느리고 무겁다 */
import * as THREE from 'three';
import { clamp, damp, ease } from '../gfx/util';
import type { Clip, Pose } from './actor';
import { Hero, type Grip } from './hero';

/** 왼쪽과 오른쪽을 바꾼 자세 */
const flip = (p: Pose): Pose => {
  const o: Pose = {}, SW: Record<string, string> = { arx: 'alx', ary: 'aly', arz: 'alz', er: 'el', lrx: 'llx', lrz: 'llz', kr: 'kl' };
  for (const [a, b] of Object.entries(SW)) SW[b] = a;
  for (const [k, v] of Object.entries(p)) o[(SW[k] ?? k) as keyof Pose] = /^(x|.*[yz])$/.test(k) && k !== 'y' && k !== 'z' ? -v : v;
  return o;
};
/** 다리를 벌려 낮게 앉고 두 주먹을 앞에 든다 */
const GR: Pose = { sx: 0.16, hx: -0.1, arx: -0.42, arz: -0.4, er: -0.85, alx: -0.42, alz: 0.4, el: -0.85, lrx: -0.42, kr: 0.74, llx: -0.42, kl: 0.74, lrz: -0.17, llz: 0.17 };
/** 두 팔로 가슴을 가린다. 힘을 모으는 첫 순간이자 막는 자세 */
const GUARD: Pose = { ...GR, sx: 0.26, hx: 0.05, arx: -1.05, arz: 0.12, er: -1.15, alx: -1.05, alz: -0.12, el: -1.15, lrx: -0.62, kr: 1.1, llx: -0.62, kl: 1.1 };
// 두 주먹을 머리 위로 들었다가 땅을 내려친다
const UP2: Pose = { ...GR, sx: -0.18, hx: 0.12, arx: -2.3, arz: 0.3, er: -0.8, alx: -2.3, alz: -0.3, el: -0.8, lrx: -0.2, kr: 0.35, llx: -0.2, kl: 0.35, z: -0.06 };
const DOWN2: Pose = { ...GR, sx: 0.98, hx: -0.5, arx: -1.32, arz: 0.3, er: -0.1, alx: -1.32, alz: -0.3, el: -0.1, lrx: -1.1, kr: 1.5, llx: -1.1, kl: 1.5, z: 0.06 };
// 오른 주먹을 뒤로 당겼다가 내지른다
const BACK1: Pose = { ...GR, ry: -0.55, sy: -0.5, sx: 0.1, hy: 0.85, arx: 0.55, arz: -0.4, er: -1.3, alx: -1.0, alz: 0.1, el: -0.75, lrx: -0.2, kr: 0.8, llx: -0.6, kl: 0.75, z: -0.08 };
const PUNCH: Pose = { ...GR, ry: 0.35, sy: 0.5, sx: 0.3, hx: -0.15, hy: -0.7, arx: -1.55, ary: -0.62, er: -0.1, alx: 0.35, alz: 0.45, el: -1.2, lrx: 0.35, kr: 0.35, llx: -0.78, kl: 0.9, z: 0.2 };
// 한 팔씩 내려치는 망치
const UP1: Pose = { ...GR, ry: -0.2, sy: -0.35, sx: -0.06, hy: 0.45, arx: -2.7, arz: -0.05, er: -0.75, alx: -0.7, alz: 0.4, el: -0.9 };
const DOWN1: Pose = { ...GR, ry: 0.15, sy: 0.35, sx: 0.6, hx: -0.35, hy: -0.4, arx: -0.95, arz: 0.12, er: -0.15, alx: 0.3, alz: 0.55, el: -0.9, lrx: -0.74, kr: 1.28, llx: -0.86, kl: 1.2, z: 0.12 };
// 화로를 활짝 연다
const OPEN: Pose = { ...GR, sx: -0.2, hx: -0.22, arx: 0.25, arz: -0.85, er: -1.0, alx: 0.25, alz: 0.85, el: -1.0 };
const BLAST: Pose = { ...GR, sx: 0.3, hx: -0.3, arx: 0.5, arz: -0.7, er: -0.45, alx: 0.5, alz: 0.7, el: -0.45, lrx: -0.6, kr: 1.05, llx: -0.6, kl: 1.05, z: 0.1 };
const STUN: Pose = { sx: 0.5, hx: 0.42, arx: -0.5, arz: -0.22, er: -0.2, alx: -0.5, alz: 0.22, el: -0.2, lrx: -0.7, kr: 1.2, llx: -0.7, kl: 1.2, lrz: -0.16, llz: 0.16 };
const KNEEL: Pose = { sx: 0.92, hx: 0.45, arx: -1.08, arz: -0.2, er: -0.19, alx: -1.08, alz: 0.2, el: -0.19, lrx: -0.35, kr: 1.85, llx: -0.35, kl: 1.85, lrz: -0.12, llz: 0.12, y: 0.088 };

type Mode = 'slam' | 'punch' | 'twin' | 'blast';
const hit = (w: Pose, s: Pose, back: Pose = GR): Clip => ({ dur: 0.75, keys: [[0, w], [0.105, w], [0.19, s, ease.in], [0.42, s], [0.75, back, ease.sine]] });
const wind = (w: Pose): Clip => ({ dur: 1, keys: [[0, GR], [0.32, GUARD, ease.sine], [1, w, ease.out]] });
/** 투구의 가운데(목 관절에서 본 자리) */
const HELM = new THREE.Vector3(0, 0, 0.108), v0 = new THREE.Vector3(), q0 = new THREE.Quaternion(), e0 = new THREE.Euler();

export class Golem extends Hero {
  protected holdR = false;
  private glow = 1.7;
  private step = 0.3;
  private fire = 1;
  private mode: Mode = 'slam';
  /** 다음에 내려칠 팔 (망치), 이어 칠 횟수 */
  private side = 1;
  private left = 1;
  /** 도면에서 팔뚝에 대해 안으로 돌아간 손의 각 */
  private twist: Record<'L' | 'R', THREE.Quaternion>;
  hushed = false;
  vent = new THREE.Object3D();
  muzzle: THREE.Object3D;
  /** 화로 바로 앞. 빛은 여기서 난다 */
  private door = new THREE.Object3D();
  light = { c: '#ff8a3c', r: 7, k: 1, p: new THREE.Vector3(0, -99, 0) };

  constructor() {
    super('golem');
    this.radius = 1.2;
    this.root.scale.setScalar(2.03);
    // 넓은 쇠판에 해가 허옇게 맺히지 않게
    this.ink.body.uniforms.uSpec.value = 0.32;
    const J = this.j, W = new Map(this.mdl.bones.map((b) => [b.name, b.m]));
    const turn = (s: string) => new THREE.Quaternion().setFromRotationMatrix(W.get('fore' + s)!.clone().invert().multiply(W.get('hand' + s)!));
    this.twist = { L: turn('L'), R: turn('R') };
    J.legL.position.z = J.legR.position.z = -0.015;
    this.vent.position.set(0.166, 1.145, -0.352);
    this.door.position.set(0, 0.385, 0.62);
    J.spine.add(this.vent, this.door);
    this.muzzle = this.door;
    this.rest = { sx: 0.03, arx: 0.02, arz: -0.18, er: -0.32, alx: 0.02, alz: 0.18, el: -0.32, lrx: -0.12, kr: 0.24, llx: -0.12, kl: 0.24, lrz: -0.07, llz: 0.07 };
    this.ready = GR;
    Object.assign(this.clips, {
      hurt: { dur: 0.4, keys: [[0, { ...GR, sx: -0.22, hx: -0.25, z: -0.12, arx: -0.15, arz: -0.75, er: -0.6, alx: -0.15, alz: 0.75, el: -0.6 }], [0.4, GR]] },
      stun: { dur: 1.6, loop: true, keys: [[0, { ...STUN, sz: 0.06, rz: 0.015 }], [0.8, { ...STUN, sx: 0.56, hx: 0.48, sz: -0.06, rz: -0.015 }], [1.6, { ...STUN, sz: 0.06, rz: 0.015 }]] },
      down: { dur: 0.8, keys: [[0, { ...STUN, sx: 0.25 }], [0.42, { ...KNEEL, sx: 0.35, arx: -0.3, alx: -0.3, hx: 0.2 }, ease.in], [0.8, KNEEL, ease.in]] },
      cast: { dur: 0.6, keys: [[0, GR], [0.22, { ...GUARD, arx: -0.8, alx: -0.8 }, ease.sine], [0.6, OPEN, ease.back]] },
      evade: { dur: 0.5, keys: [[0, GR], [0.12, { ...GR, y: 0.05, z: -0.3, sx: 0.3, sz: 0.12, arz: -0.7, alz: 0.7, llx: -0.8, kl: 1.0, lrx: -0.2, kr: 0.7 }, ease.out], [0.26, { ...GR, z: -0.42, sx: 0.36, lrx: -0.65, kr: 1.15, llx: -0.65, kl: 1.15 }], [0.5, GR]] },
      talk: { dur: 1.6, keys: [[0, GR], [0.35, { ...GR, sx: 0.24, hx: 0.22, arx: -0.7, er: -1.0, ary: 0.2 }], [0.75, { ...GR, sx: 0.08, hx: -0.12, hy: 0.35, arx: -0.8, arz: -0.55, er: -0.9 }], [1.15, { ...GR, sx: 0.2, hx: 0.2, hy: 0.15 }], [1.6, GR]] },
      happy: { dur: 1, keys: [[0, GR], [0.3, GUARD, ease.sine], [0.7, { ...GR, sx: -0.14, hx: -0.2, arx: -2.3, arz: -0.5, er: -0.9, alx: -2.3, alz: 0.5, el: -0.9, lrx: -0.15, kr: 0.3, llx: -0.15, kl: 0.3 }, ease.back], [1, { ...GR, sx: -0.1, hx: -0.2, arx: -2.2, arz: -0.5, er: -1.1, alx: -2.2, alz: 0.5, el: -1.1, lrx: -0.15, kr: 0.3, llx: -0.15, kl: 0.3 }]] },
    });
    this.set('slam');
  }
  /** 기술마다 다른 몸짓: 주먹 지르기, 번갈아 내려치는 망치, 두 주먹 강타, 화로를 여는 증기 */
  private set(m: Mode, s = 1, more = false) {
    this.mode = m;
    this.side = s;
    const f = (p: Pose) => (s > 0 ? p : flip(p)), C = this.clips;
    const [w, d] = m === 'punch' ? [BACK1, PUNCH] : m === 'twin' ? [f(UP1), f(DOWN1)] : m === 'blast' ? [OPEN, BLAST] : [UP2, DOWN2];
    C.windup = wind(w);
    // 망치가 이어지면 다른 팔을 바로 치켜든다
    C.strike = hit(w, d, more ? flip(w) : GR);
  }
  aim(m: { id: string; kind: string; hits: number[]; allTargets?: boolean }) {
    this.left = m.hits.length;
    this.set(m.kind !== 'melee' ? 'blast' : m.allTargets ? 'slam' : m.hits.length > 1 ? 'twin' : 'punch', 1, m.hits.length > 1);
  }
  show(s: string, st: number) {
    if (s === 'strike' && this.mode === 'twin' && (this.state !== 'strike' || st < this.st - 0.05)) this.set('twin', this.state === 'windup' ? 1 : -this.side, --this.left > 0);
    super.show(s, st);
  }
  protected gripOf(side: 'L' | 'R'): Grip {
    const s = this.state;
    if (s === 'stun') return 'relax';
    return s === 'talk' ? (side === 'R' ? 'open' : 'fist') : super.gripOf(side);
  }
  /** 걸을 때는 몸통째 좌우로 기우뚱거리며 쿵쿵 디딘다 */
  protected pose(): Pose {
    const p = super.pose();
    if (this.state !== 'run') return p;
    const s = (p.sy ?? 0) / 0.16, c = clamp(((p.kl ?? 0) - (p.kr ?? 0)) * 1.4, -1, 1), a = clamp(this.speed * 0.42, 0.18, 0.52);
    const R = Math.max(0, -c), L = Math.max(0, c);
    return {
      y: 0.022 * c * c - 0.004, sx: 0.1, sy: s * 0.13, sz: -c * 0.05, rz: c * 0.03, hx: -0.04, hy: -s * 0.1,
      lrx: s * a - 0.14 - R * 0.2, kr: 0.26 + R * 0.55, llx: -s * a - 0.14 - L * 0.2, kl: 0.26 + L * 0.55, lrz: -0.07, llz: 0.07,
      arx: -s * a * 0.75, arz: -0.24, er: -0.5, alx: s * a * 0.75, alz: 0.24, el: -0.5,
    };
  }
  protected late(dt: number) {
    const J = this.j, B = this.bone, S = this.state;
    // 무거운 발: 디딘 발바닥은 언제나 수평이고, 무릎을 꿇으면 발등이 눕는다
    this.step = damp(this.step, S === 'run' ? 0.1 : 0.3, 8, dt);
    for (const [leg, shin, f, sg] of [[J.legL, J.shinL, B.footL, 1], [J.legR, J.shinR, B.footR, -1]] as const) {
      const k = shin.rotation.x, lift = S === 'run' ? clamp(k - 0.35) * 0.4 : 0;
      f.quaternion.copy(leg.quaternion).multiply(shin.quaternion).invert().multiply(q0.setFromEuler(e0.set(lift, sg * this.step, 0)));
      f.quaternion.slerp(q0.setFromEuler(e0.set(1.1, sg * 0.17, 0)), clamp((k - 1.55) / 0.25));
    }
    // 짧은 허리: 숙이는 각을 골반과 나눠 갖고, 굽는 만큼 허리가 늘어나 배의 판이 겹치지 않는다
    const lean = J.spine.rotation.x, hp = clamp(lean, -0.1, 0.8) * 0.5, up = Math.max(0, lean - hp);
    J.spine.rotation.x = lean - hp;
    J.hips.rotation.x = hp;
    J.spine.position.set(0, this.dims.spine + up * 0.1, up * 0.08);
    q0.setFromAxisAngle(v0.set(1, 0, 0), -hp);
    for (const l of [J.legL, J.legR]) l.quaternion.premultiply(q0);
    // 투구는 목 한가운데를 축으로 돈다
    J.head.position.set(0, this.dims.neck, 0).add(HELM).sub(v0.copy(HELM).applyQuaternion(J.head.quaternion));
    // 어깨 지붕: 크게 휘두르면 팔과 함께 돌고, 옆으로는 덜 들린다
    for (const [s, sg] of [['L', 1], ['R', -1]] as const) {
      const r = J[s === 'L' ? 'armL' : 'armR'].rotation;
      B['plate' + s].quaternion.setFromEuler(e0.set(r.x - clamp(r.x, -0.6, 0.6) * 0.62, r.y * 0.7, (r.z - sg * 0.143) * 0.42, 'YXZ'));
      B['plate' + s].position.x = sg * (this.dims.shX + 0.028 * clamp(Math.abs(r.x) - 0.6));
      J[s === 'L' ? 'handL' : 'hand'].quaternion.copy(this.twist[s]);
    }
    // 화로
    const off = this.hushed || S === 'down' || S === 'asleep', t = this.t;
    this.glow = damp(this.glow, off ? 0.05 : S === 'stun' ? 0.32 : S === 'windup' || S === 'cast' ? 2.6 : 1.6, off ? 5 : 8, dt);
    this.fire = damp(this.fire, off ? 0.02 : S === 'stun' ? 0.36 : S === 'windup' || S === 'cast' ? 1.16 : 1, 6, dt);
    const fl = 1 + Math.sin(t * 17) * 0.06 + Math.sin(t * 7.3) * 0.05, u = this.ink.body.uniforms;
    u.uGlow.value = this.glow * 0.4 * (0.5 + fl * 0.5);
    u.uOut.value = 1 - clamp((this.glow - 0.06) / 0.4);
    for (let i = 0; i < 3; i++) {
      const b = B['fire' + i];
      b.scale.set(1, this.fire * (1 + Math.sin(t * (8.3 + i * 2.1) + i * 2) * 0.07 + Math.sin(t * (14.9 + i * 3.7) + i) * 0.05), 1);
      b.rotation.z = Math.sin(t * (5.1 + i * 1.3) + i * 1.7) * 0.05 * this.fire;
    }
    this.door.getWorldPosition(this.light.p);
    this.light.k = clamp(this.glow, 0.05, 2) * 0.6 * fl;
  }
}
