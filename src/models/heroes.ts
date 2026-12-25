import * as THREE from 'three';
import { C, Geo } from '../gfx/geo';
import { heroProp } from '../gfx/heroes';
import { ease } from '../gfx/util';
import { Biped, type Pose } from './actor';
import { Face, hairClumps } from './face';
import { Hero } from './hero';
import { SpringChain } from './springs';

const READY: Pose = { y: -0.03, ry: -0.35, sx: 0.14, sy: -0.15, hy: 0.42, hx: -0.02, arx: 0.35, arz: -0.45, er: -0.75, wx: 0.55, alx: -0.7, alz: 0.35, el: -0.9, lrx: 0.38, kr: 0.45, llx: -0.42, kl: 0.42, llz: 0.06 };

/** 두 발 캐릭터 공용 동작 */
function commonClips(b: Biped, ready: Pose) {
  const R = ready;
  // 이야기용 동작에서는 무기 든 오른팔을 쉬는 자세 그대로 둔다
  const rs = (b as any).rest as Pose;
  const H: Pose = { arx: rs.arx, arz: rs.arz, er: rs.er, wx: rs.wx, wy: rs.wy };
  Object.assign(b.clips, {
    hurt: { dur: 0.42, keys: [[0, { ...R, sx: -0.5, hx: -0.35, z: -0.18, arx: 0.6, alx: 0.5, alz: 0.9, arz: -0.9, llx: -0.5, kl: 0.4, lrx: 0.5, kr: 0.6 }], [0.12, { ...R, sx: -0.42, hx: -0.2, z: -0.24, arz: -0.8, alz: 0.8 }], [0.42, R]] },
    down: { dur: 0.7, keys: [[0, { sx: -0.4, hx: -0.4, lrx: 0.3, kr: 0.6 }], [0.35, { y: -0.1, sx: 0.5, hx: 0.5, lrx: -0.7, kr: 1.9, llx: -0.6, kl: 1.8, arx: -0.3, alx: -0.3 }], [0.7, { y: -0.02, sx: 0.75, hx: 0.6, lrx: -0.55, kr: 2.1, llx: -0.45, kl: 2.1, arx: -0.75, alx: -0.75, arz: -0.2, alz: 0.2, wx: 1.2 }]] },
    evade: { dur: 0.5, keys: [[0, R], [0.1, { ...R, y: 0.16, z: -0.55, sx: 0.35, llx: -0.8, kl: 0.9, lrx: -0.3, kr: 1.1, alz: 0.9, arz: -0.9 }, ease.out], [0.24, { ...R, z: -0.7, y: 0, sx: 0.5, lrx: 0.7, kr: 0.9, llx: -0.9, kl: 1 }], [0.5, R]] },
    leap: { dur: 0.72, keys: [[0, { ...R, y: -0.1, sx: 0.5, lrx: -0.6, kr: 1.3, llx: -0.6, kl: 1.3 }], [0.22, { ...R, y: 1.05, sx: 0.1, hx: 0.3, lrx: -1.1, kr: 1.7, llx: -0.8, kl: 1.4, alz: 1.5, arz: -1.5 }, ease.out], [0.46, { ...R, y: 0.95, sx: 0.2, lrx: -0.8, kr: 1.3, llx: -0.6, kl: 1.1, alz: 1.4, arz: -1.4 }], [0.62, { ...R, y: -0.12, sx: 0.5, lrx: -0.5, kr: 1.2, llx: -0.7, kl: 1.3 }, ease.in], [0.72, R]] },
    victory: { dur: 0.9, keys: [[0, R], [0.3, { y: -0.05, sx: 0.3, sy: -0.5, arx: -0.3, er: -1.2, lrx: -0.2, kr: 0.4 }], [0.6, { y: 0.03, sx: -0.12, hx: -0.08, hy: 0.15, arx: -2.75, arz: -0.25, er: -0.15, wx: 1.3, alz: 0.35, alx: 0.15, el: -1.25, llx: -0.1, lrx: 0.06, llz: 0.1 }, ease.back], [0.9, { sx: -0.1, hx: -0.05, hy: 0.15, arx: -2.7, arz: -0.25, er: -0.18, wx: 1.3, alz: 0.4, alx: 0.15, el: -1.25, llz: 0.1 }]] },
    talk: { dur: 2.4, loop: true, keys: [[0, { ...H, alz: 0.14, el: -0.3 }], [0.6, { alx: -0.55, alz: 0.3, el: -1.1, hx: 0.06, hy: 0.08, ...H }], [1.3, { alx: -0.45, alz: 0.42, el: -1.2, hx: -0.03, hy: -0.06, ...H }], [2.4, { ...H, alz: 0.14, el: -0.3 }]] },
    touch: { dur: 0.8, keys: [[0, H], [0.5, { alx: -0.75, alz: -0.35, aly: -0.5, el: -1.55, hx: 0.25, sx: 0.08, ...H }], [0.8, { alx: -0.75, alz: -0.35, aly: -0.5, el: -1.55, hx: 0.28, sx: 0.08, ...H }]] },
    point: { dur: 0.5, keys: [[0, H], [0.3, { alx: -1.5, alz: 0.1, el: -0.05, sy: -0.2, hy: -0.05, ...H }, ease.back], [0.5, { alx: -1.5, alz: 0.1, el: -0.05, sy: -0.2, ...H }]] },
    kneel: { dur: 0.6, keys: [[0, H], [0.6, { sx: 0.35, hx: 0.05, llx: -1.45, kl: 1.55, lrx: 0.15, kr: 1.75, alx: -1.05, el: -0.35, ...H }]] },
    // 왼손에 쥔 물약을 들어 올려 마신다
    item: { dur: 0.7, keys: [[0, R], [0.2, { ...R, alx: -1.35, aly: -0.55, alz: 0.35, el: -1.95, hx: -0.12, hy: 0 }, ease.out], [0.46, { ...R, alx: -1.6, aly: -0.6, alz: 0.4, el: -2.0, hx: -0.34, sx: -0.06, hy: 0 }], [0.7, R]] },
    raise: { dur: 0.7, keys: [[0, {}], [0.4, { arx: -2.6, arz: -0.15, er: -0.3, wx: 1.3, hx: -0.3, sx: -0.1, alz: 0.3 }, ease.back], [0.7, { arx: -2.6, arz: -0.15, er: -0.3, wx: 1.3, hx: -0.3, sx: -0.1, alz: 0.3 }]] },
  });
}

// ───────────────────────── 카이 ─────────────────────────
export class Kai extends Hero {
  vent = new THREE.Object3D();
  heat = 0;
  private sword!: Record<string, THREE.IUniform>;
  /** 가슴의 기계 심장 */
  core = new THREE.Object3D();
  constructor() {
    super('kai');
    const J = this.j;
    this.core.position.set(0, 0.308, 0.14);
    J.spine.add(this.core);
    this.vent.position.set(0, 0.26, -0.051);
    this.bone.pack.add(this.vent);
    J.weapon.position.set(0.027, -0.052, 0.012);
    // 증기검: 칼날은 +Z
    const sw = heroProp('kai_sword');
    this.sword = sw.mat.body.uniforms;
    this.sword.uHot.value.set(1, 0.36, 0.08, 1);
    this.mats.push(sw.mat);
    J.weapon.add(sw.g);
    this.detail.add(sw.g);

    this.ready = READY;
    commonClips(this, READY);
    // 왼손으로 가슴의 심장을 누른다
    const HEART: Pose = { arx: this.rest.arx, arz: this.rest.arz, er: this.rest.er, alx: -0.01, aly: -1.13, alz: 0.96, el: -1.88, hx: 0.25, sx: 0.08 };
    this.wristL = { touch: [0.09, 0.81, -0.31], kneel: [0.43, -0.91, 0.37], reach: [0.35, -0.83, 1], palm: [0.28, 1.08, -0.15] };
    this.clips.touch = { dur: 0.8, keys: [[0, { ...HEART, alx: 0, aly: 0, alz: 0.14, el: -0.3, hx: 0, sx: 0 }], [0.5, HEART], [0.8, { ...HEART, hx: 0.28 }]] };
    // 앞에 있는 것에 왼손을 댄다 / 손바닥을 위로 해서 받는다
    this.clips.reach = { dur: 0.5, keys: [[0, this.rest], [0.32, { ...this.rest, alx: -0.79, aly: -1.1, alz: 1.08, el: -0.77, sx: 0.05 }, ease.out], [0.5, { ...this.rest, alx: -0.79, aly: -1.1, alz: 1.08, el: -0.77, sx: 0.06 }]] };
    this.clips.palm = { dur: 0.6, keys: [[0, this.rest], [0.6, { ...this.rest, alx: -0.74, aly: -0.47, alz: 0.27, el: -0.69, hx: 0.2, hy: 0.12 }]] };
    // 한쪽 무릎을 땅에 대고, 왼손은 세운 무릎에 얹는다
    this.clips.kneel = { dur: 0.6, keys: [[0, this.rest], [0.6, { ...this.rest, sx: 0.3, hx: 0.05, llx: -1.63, kl: 1.73, lrx: 0.12, kr: 1.765, alx: -0.22, aly: -0.73, alz: 0.4, el: -1.11 }]] };
    const W: Pose = { ...READY, ry: -0.75, sx: 0.18, sy: -0.55, hy: 1.0, arx: -0.55, arz: -1.35, er: -0.5, wx: 0.1, wy: 0.7, alx: -0.5, alz: 0.5, el: -1.1 };
    Object.assign(this.clips, {
      atk1: { dur: 0.36, keys: [[0, READY], [0.07, W, ease.out], [0.15, { ...READY, ry: 0.65, sx: 0.3, sy: 0.7, hy: -0.7, arx: -1.35, arz: 0.75, er: -0.25, wx: 1.25, wy: -0.35, alx: 0.5, alz: 0.6, llx: -0.75, kl: 0.6, lrx: 0.75, kr: 0.35, z: 0.12 }, ease.out], [0.36, { ...READY, ry: 0.4, sy: 0.45, hy: -0.4, arx: -1.0, arz: 0.4, er: -0.5, alz: 0.4 }]] },
      atk2: { dur: 0.36, keys: [[0, { ...READY, ry: 0.5, sy: 0.6, arx: -1.2, arz: 0.6 }], [0.07, { ...READY, ry: 0.8, sy: 0.8, hy: -0.9, arx: -1.2, arz: 0.9, er: -0.8, wy: -0.9, wx: 0.4 }], [0.15, { ...READY, ry: -0.6, sx: 0.12, sy: -0.75, hy: 0.7, arx: -1.6, arz: -1.1, er: -0.1, wx: 1.4, wy: 0.4, z: 0.12, lrx: -0.6, kr: 0.6, llx: 0.6, kl: 0.4 }, ease.out], [0.36, { ...READY, ry: -0.45, sy: -0.3, arx: -0.9, arz: -0.9 }]] },
      atk3: { dur: 0.55, keys: [[0, READY], [0.13, { ...READY, y: 0.12, sx: -0.35, hx: 0.2, arx: -3.0, arz: -0.15, er: -0.7, wx: 1.45, alx: -2.6, alz: 0.1, el: -0.9 }, ease.out], [0.23, { ...READY, y: -0.08, z: 0.22, sx: 0.75, hx: -0.45, arx: -0.75, arz: 0.12, er: -0.05, wx: 0.65, alx: -0.7, alz: -0.1, el: -0.2, llx: -1.05, kl: 1.0, lrx: 0.75, kr: 0.45 }, ease.in], [0.38, { ...READY, y: -0.08, z: 0.2, sx: 0.7, hx: -0.4, arx: -0.7, arz: 0.1, wx: 0.65, alx: -0.6, llx: -1.0, kl: 1.0, lrx: 0.75, kr: 0.45 }], [0.55, READY]] },
      heavy: { dur: 0.72, keys: [[0, READY], [0.26, { ...READY, ry: -1.25, sy: -0.9, sx: 0.05, hy: 1.6, arx: 0.55, arz: -1.1, er: -0.3, wx: -0.3, wy: 0.3, y: -0.06, alx: -0.9, alz: 0.1, el: -0.8, lrx: 0.5, kr: 0.8, llx: -0.6, kl: 0.8 }, ease.out], [0.38, { ...READY, ry: 1.05, sy: 0.95, sx: 0.35, hy: -1.1, arx: -1.5, arz: 0.55, er: 0, wx: 1.15, wy: -0.3, z: 0.35, alx: 0.7, alz: 0.9, llx: -0.95, kl: 0.8, lrx: 0.85, kr: 0.3 }, ease.out], [0.72, READY]] },
      // 팔꿈치를 뒤로 뺐다가 칼끝을 앞으로 곧게 내지른다
      thrust: { dur: 0.6, keys: [[0, READY], [0.2, { ...READY, y: -0.08, z: -0.12, ry: -0.85, sx: 0.1, sy: -0.5, hy: 1.1, arx: 0.35, arz: -0.5, er: -1.75, wx: 1.35, alx: -1.2, alz: 0.1, el: -0.3, lrx: 0.45, kr: 0.8, llx: -0.6, kl: 0.8 }, ease.out], [0.32, { ...READY, y: -0.1, z: 0.42, ry: 0.35, sx: 0.42, sy: 0.35, hx: -0.3, hy: -0.4, arx: -1.72, arz: 0.12, er: -0.04, wx: 1.36, alx: 0.6, alz: 0.7, el: -0.4, llx: -1.1, kl: 0.95, lrx: 0.9, kr: 0.25 }, ease.in], [0.42, { ...READY, y: -0.1, z: 0.4, ry: 0.35, sx: 0.4, sy: 0.35, hx: -0.28, hy: -0.4, arx: -1.7, arz: 0.12, er: -0.06, wx: 1.36, alx: 0.55, alz: 0.7, el: -0.4, llx: -1.08, kl: 0.95, lrx: 0.88, kr: 0.27 }], [0.6, READY]] },
      parry: { dur: 0.34, keys: [[0, { ...READY, sx: 0.05, sy: 0.15, arx: -1.45, arz: 0.45, er: -0.95, wx: 0.65, wy: 1.33, alx: -1.3, alz: 0.0, el: -1.2, hy: 0.1 }], [0.07, { ...READY, sx: -0.12, sy: 0.55, z: -0.08, arx: -1.7, arz: -0.4, er: -0.5, wx: 1.14, wy: -0.89, alx: -0.6, alz: 0.9, hy: -0.2 }, ease.out], [0.34, READY]] },
      dash: { dur: 0.25, keys: [[0, READY], [0.25, { sx: 0.75, hx: -0.55, arx: 0.95, arz: -0.45, er: -0.2, wx: 0.2, alx: 0.7, alz: 0.4, el: -0.5, llx: -0.95, kl: 1.1, lrx: 0.9, kr: 0.6, y: -0.06 }]] },
      cast: { dur: 0.6, keys: [[0, READY], [0.25, { ...READY, sx: -0.15, arx: -2.3, arz: -0.3, er: -0.5, wx: 1.15, alx: -0.4, alz: 0.5 }], [0.6, { ...READY, sx: -0.12, arx: -2.3, arz: -0.3, er: -0.5, wx: 1.15 }]] },
      roll: { dur: 0.42, keys: [[0, { y: -0.12, sx: 0.8, rx: 0.4, lrx: -1.2, kr: 2, llx: -1.2, kl: 2, arx: -1, alx: -1, er: -1.4, el: -1.4 }], [0.3, { y: -0.1, sx: 0.9, rx: 5.4, lrx: -1.3, kr: 2, llx: -1.3, kl: 2, arx: -1, alx: -1, er: -1.4, el: -1.4 }, (t: number) => t], [0.42, { sx: 0.4, rx: 6.283, lrx: -0.6, kr: 1.1, llx: -0.8, kl: 0.9 }]] },
    });
    // 구르기 끝에서 한 바퀴가 되감기지 않도록 마지막 회전은 0과 같다
  }
  protected animate(dt: number) {
    super.animate(dt);
    if (this.state !== 'roll' && this.body.rotation.x > 3.2) (this as any).cur.rx -= Math.PI * 2;
    // 열압이 오르면 칼날의 홈과 증기 구멍이 달아오른다
    this.sword.uGlow.value = (this.heat / 100) ** 1.5 * (0.9 + 0.25 * Math.sin(this.t * 17));
    // 심장 박동: 열압이 오를수록 빠르고 밝다
    this.ink.body.uniforms.uGlow.value = 0.75 + Math.max(0, Math.sin(this.t * (3 + this.heat * 0.05))) ** 6 * (0.9 + this.heat * 0.012);
  }
}

// ───────────────────────── 리라 ─────────────────────────
const UPRIGHT = new THREE.Vector3();
export class Lyra extends Hero {
  /** 지팡이 끝의 수정과 그 둘레의 톱니 */
  crystal: THREE.Object3D;
  private gear: THREE.Object3D;
  private staff: THREE.ShaderMaterial;
  charge = 0;
  constructor() {
    super('lyra');
    const J = this.j;
    // 지팡이: +Z가 머리 쪽
    const st = heroProp('lyra_staff');
    this.staff = st.mat.body;
    this.mats.push(st.mat);
    J.weapon.position.set(0.022, -0.05, 0.012);
    J.weapon.add(st.g);
    this.detail.add(st.g);
    this.gear = st.nodes.stgear;
    this.crystal = st.nodes.stcrystal;
    for (const n of ['stchA', 'stchB']) if (st.nodes[n]) this.springs.push(new SpringChain({ nodes: [], tip: 0.07, kind: 'tail', stiff: 0.02, drag: 0.03, grav: 2.3, r: 0 }, [st.nodes[n]], []));

    this.rest = { arz: -0.5, arx: -0.28, er: -0.95, wx: -0.3, wy: -0.75, alz: 0.16, el: -0.35 };
    this.wristL = { kneel: [0.22, -0.37, 0.45], reach: [0.23, -0.73, 1.01] };
    const RD: Pose = { y: -0.02, ry: 0.25, sx: 0.05, sy: 0.1, hy: -0.3, arx: -0.75, arz: -0.45, er: -0.75, wx: -0.25, wy: -0.7, alx: -0.4, alz: 0.35, el: -1.2, lrx: 0.2, kr: 0.2, llx: -0.2, kl: 0.2 };
    this.ready = RD;
    commonClips(this, RD);
    const LENS: Pose = { ...this.rest, alx: -0.8, aly: -0.965, alz: 1.04, el: -1.9, hx: 0.05 };
    const UP: Pose = { ...RD, sx: -0.16, hx: -0.12, arx: -2.35, arz: -0.25, er: -0.35, wx: 1.05, alx: -1.2, alz: 0.55, el: -0.6 };
    Object.assign(this.clips, {
      atk1: { dur: 0.6, keys: [[0, RD], [0.2, UP, ease.out], [0.32, { ...RD, sx: 0.28, arx: -1.35, arz: 0.05, er: -0.15, wx: 1.3, wy: -0.1, alx: 0.3, alz: 0.6, llx: -0.45, kl: 0.35, lrx: 0.4 }, ease.in], [0.6, RD]] },
      cast: { dur: 0.8, keys: [[0, RD], [0.35, UP, ease.out], [0.8, { ...UP, y: 0.05 }]] },
      release: { dur: 0.6, keys: [[0, UP], [0.14, { ...RD, sx: 0.32, arx: -1.45, arz: 0.05, er: -0.05, wx: 1.25, wy: -0.1, alx: -1.3, alz: 0.7, el: -0.1, llx: -0.5, kl: 0.4, lrx: 0.45 }, ease.in], [0.6, RD]] },
      parry: { dur: 0.36, keys: [[0, { ...RD, arx: -1.35, arz: 0.3, er: -0.8, wx: 0.5, wy: 0.35, alx: -1.2, el: -0.9 }], [0.08, { ...RD, z: -0.08, sx: -0.12, sy: 0.4, arx: -1.6, arz: -0.5, er: -0.4, wx: 0.5, wy: -0.5, alx: -1.1, alz: 0.7 }, ease.out], [0.36, RD]] },
      dash: { dur: 0.3, keys: [[0, RD], [0.3, { sx: 0.5, arx: 0.4, er: -0.8, alx: 0.4, llx: -0.7, kl: 0.9, lrx: 0.7, kr: 0.5 }]] },
      // 지팡이를 짚고 한쪽 무릎을 꿇는다
      kneel: { dur: 0.6, keys: [[0, this.rest], [0.6, { sx: 0.2, hx: 0.05, llx: -1.65, kl: 1.75, lrx: 0.12, kr: 1.705, arx: -0.66, ary: -0.72, arz: 0.22, er: -1.83, wx: -0.3, wy: -0.75, alx: -0.13, aly: -1.18, alz: 0.77, el: -0.64 }]] },
      reach: { dur: 0.5, keys: [[0, this.rest], [0.32, { ...this.rest, alx: -0.56, aly: -1.53, alz: 1.47, el: -0.28 }, ease.out], [0.5, { ...this.rest, alx: -0.56, aly: -1.53, alz: 1.47, el: -0.28, hx: 0.06 }]] },
      // 두 손가락으로 외알안경의 테를 톡 친다
      touch: { dur: 0.95, keys: [[0, this.rest], [0.36, LENS, ease.out], [0.5, { ...LENS, el: -1.72, alx: -0.76 }], [0.6, LENS, ease.in], [0.95, { ...LENS, hx: 0.02 }]] },
    });
  }
  /** 걷고 뛸 때는 지팡이를 세워 들고 오른팔을 조금만 흔든다 */
  protected pose(): Pose {
    const p = super.pose(), r = this.rest, go = this.state === 'run';
    this.hold = go ? UPRIGHT.set(-0.2, 1, 0.06 + (p.arx ?? 0) * 0.12) : this.state === 'kneel' ? UPRIGHT.set(0.02, 1, 0.02) : undefined;
    return go ? { ...p, arx: (r.arx ?? 0) + (p.arx ?? 0) * 0.22, arz: r.arz, er: (r.er ?? 0) - 0.1, wx: r.wx, wy: r.wy } : p;
  }
  protected gripOf(side: 'L' | 'R') {
    return side === 'L' && this.state === 'touch' ? 'lens' : super.gripOf(side);
  }
  staffTip() {
    return this.crystal.getWorldPosition(new THREE.Vector3());
  }
  protected animate(dt: number) {
    this.gear.rotation.z += dt * (0.8 + this.charge * 9);
    this.crystal.rotation.z += dt * 1.4;
    super.animate(dt);
    this.staff.uniforms.uGlow.value = 0.9 + Math.sin(this.t * 2.6) * 0.15 + this.charge * 1.5;
  }
}

// ───────────────────────── 바일 ─────────────────────────
export class Bail extends Biped {
  constructor() {
    super();
    this.height = 1.72;
    this.root.scale.setScalar(1.08);
    this.joints();
    const J = this.j;
    const m = this.mat();
    const coat = '#8d929c';
    const dk = '#3b3d45';
    J.hips.add(new Geo().rbox(0.26, 0.13, 0.19, { c: dk }, 0.3).tor(0.135, 0.02, { c: '#26262b', p: [0, 0.055, 0], r: [Math.PI / 2, 0, 0], s: [1, 0.76, 1] }).lathe([[0.14, 0.06], [0.165, -0.1], [0.215, -0.36], [0.225, -0.37], [0.2, -0.36], [0.13, 0]], { c: coat, s: [1, 1, 0.8] }, 24).box(0.03, 0.4, 0.02, { c: dk, p: [0, -0.15, 0.158], r: [-0.12, 0, 0] }).mesh(m));
    J.spine.add(new Geo().lathe([[0, 0], [0.135, 0], [0.15, 0.1], [0.172, 0.24], [0.165, 0.33], [0.1, 0.4], [0, 0.42]], { c: coat, s: [1, 1, 0.78] }).cyl(0.1, 0.12, 0.1, { c: coat, p: [0, 0.42, -0.005] }, 16, true).box(0.028, 0.3, 0.02, { c: dk, p: [0, 0.18, 0.13] }).ball(0.013, { c: C.steel, m: 1, p: [0.06, 0.24, 0.128] }, 8).ball(0.013, { c: C.steel, m: 1, p: [0.06, 0.15, 0.125] }, 8).ball(0.013, { c: C.steel, m: 1, p: [-0.06, 0.24, 0.128] }, 8).ball(0.013, { c: C.steel, m: 1, p: [-0.06, 0.15, 0.125] }, 8).mesh(m));
    J.armR.add(new Geo().cap(0.056, 0.13, { c: coat, p: [0, -0.09, 0] }).mesh(m));
    J.foreR.add(new Geo().cap(0.05, 0.08, { c: coat, p: [0, -0.055, 0] }).ball(0.048, { c: '#26262b', p: [0, -0.17, 0] }, 12).mesh(m));
    // 정숙 침 사출 건틀릿
    J.armL.add(new Geo().ball(0.09, { c: C.iron, m: 0.7 }, 14).cap(0.066, 0.12, { c: C.iron, m: 0.7, p: [0, -0.09, 0] }).tor(0.07, 0.012, { c: C.steel, m: 1, p: [0, -0.14, 0], r: [Math.PI / 2, 0, 0] }).mesh(m));
    const gt = new Geo().cyl(0.075, 0.09, 0.2, { c: C.iron, m: 0.7, p: [0, -0.09, 0] }, 12).cyl(0.03, 0.03, 0.26, { c: C.ironDk, m: 0.6, p: [0.07, -0.1, 0] }, 10).ball(0.062, { c: C.ironDk, m: 0.6, p: [0, -0.21, 0] }, 12);
    for (let i = 0; i < 4; i++) gt.cyl(0.004, 0.009, 0.32, { c: '#0e0d10', p: [0.05 + (i % 2) * 0.03, -0.14, -0.04 + i * 0.025], r: [0.08 * (i - 1.5), 0, 0.12] }, 6);
    J.foreL.add(gt.mesh(m));
    for (const [l, s] of [[J.legR, J.shinR], [J.legL, J.shinL]] as const) {
      l.add(new Geo().cap(0.064, 0.14, { c: dk, p: [0, -0.1, 0] }).mesh(m));
      s.add(new Geo().cyl(0.064, 0.056, 0.18, { c: '#1e1d22', p: [0, -0.1, 0] }, 12).rbox(0.1, 0.07, 0.19, { c: '#1e1d22', p: [0, -0.228, 0.03] }, 0.35).mesh(m));
    }
    const R = 0.215;
    const cen = new THREE.Group();
    cen.position.y = 0.21;
    J.head.add(cen);
    const hair = '#c9ccd8';
    cen.add(new Geo().ball(R, { c: '#eec7a8', s: [0.96, 1, 0.96], h: 0.35 }, 28).cyl(0.06, 0.07, 0.08, { c: '#eec7a8', p: [0, -0.21, -0.01] }, 12).mesh(m));
    this.faceD = new Face(R, { iris: ['#3d4258', '#9aa3c0'], brow: '#8d90a4', skinLine: '#b8866a', stern: true });
    cen.add(this.faceD.mesh);
    const hg = new Geo().add(new THREE.SphereGeometry(R * 1.04, 24, 16, 0, Math.PI * 2, 0, Math.PI * 0.55), { c: hair, p: [0, 0.008, -0.016], r: [-0.5, 0, 0] });
    hairClumps(hg, R * 1.02, [
      { a: 0.15, n: 6, from: 0, to: 360, len: 0.15, w: 0.055, out: 0.3, jit: 0.4 },
      { a: 0.55, n: 10, from: 0, to: 360, len: 0.16, w: 0.058, out: 0.24, jit: 0.25 },
      { a: 1.0, n: 9, from: 66, to: 294, len: 0.14, w: 0.055, out: 0.14, jit: 0.15 },
      { a: 1.5, n: 8, from: 88, to: 272, len: 0.12, w: 0.05, out: 0.08 },
      { a: 0.9, n: 6, from: -48, to: 44, len: 0.15, w: 0.044, out: 0.24, bend: -0.25, g: 0.18, sweep: 0.5 },
    ], hair, undefined, 9);
    cen.add(hg.mesh(m));
    this.rest = { arz: -0.1, alz: 0.16, er: -0.15, el: -0.2 };
    commonClips(this, this.rest);
    Object.assign(this.clips, { aim: { dur: 0.7, keys: [[0, this.rest], [0.5, { alx: -1.55, alz: 0.05, el: -0.05, sy: -0.35, hy: 0.2, arz: -0.2 }, ease.out], [0.7, { alx: -1.55, alz: 0.05, el: -0.05, sy: -0.35, hy: 0.2, arz: -0.2 }]] } });
  }
}
