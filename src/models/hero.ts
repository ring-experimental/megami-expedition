/** 만든 모델(gfx/heroes.ts)을 쓰는 두 발 캐릭터. 관절은 actor.ts의 Biped가 움직이고, 여기서는 손가락·발목·어깨·옷자락을 보탠다 */
import * as THREE from 'three';
import { Detail, heroMat, heroModel, type HeroModel } from '../gfx/heroes';
import type { InkMat } from '../gfx/ink';
import { clamp, damp, lerp } from '../gfx/util';
import { Biped, type Expr, type Joints } from './actor';
import { SpringChain, type Capsule } from './springs';

export type Grip = 'relax' | 'fist' | 'open' | 'point' | 'hold' | 'lens';
/** 손가락 마디마다의 굽힘(라디안): 검지 → 새끼, 마지막은 엄지 [앞으로 모으기, 굽히기, 끝마디] */
const GRIP: Record<Grip, [number, number, number][]> = {
  relax: [[0.22, 0.38, 0.2], [0.32, 0.46, 0.24], [0.4, 0.52, 0.28], [0.46, 0.56, 0.3], [0.25, 0.1, 0.25]],
  open: [[0.02, 0.08, 0.04], [0.0, 0.06, 0.04], [0.05, 0.1, 0.05], [0.12, 0.14, 0.08], [-0.05, -0.05, 0.05]],
  fist: [[1.25, 1.6, 0.95], [1.3, 1.62, 0.95], [1.32, 1.62, 0.95], [1.34, 1.6, 0.95], [0.95, 0.35, 0.75]],
  point: [[0.02, 0.05, 0.03], [1.25, 1.6, 0.95], [1.3, 1.6, 0.95], [1.32, 1.6, 0.95], [0.9, 0.3, 0.7]],
  // 안경테를 밀어 올리는 두 손가락
  lens: [[0.12, 0.2, 0.1], [0.2, 0.32, 0.16], [0.85, 1.15, 0.7], [1.0, 1.25, 0.8], [0.35, 0.1, 0.3]],
  hold: [[0.95, 1.28, 0.8], [1.0, 1.3, 0.82], [1.02, 1.3, 0.82], [1.02, 1.28, 0.82], [0.85, 0.3, 0.6]],
};
const FING = ['index', 'middle', 'ring', 'pinky', 'thumb'];
/** 표정: 눈 모양과 눈썹의 변형 이름, 입 그림의 칸 (4칸 × 2줄) */
const FACE: Record<Expr, [string, string, number]> = {
  normal: ['', '', 0], blink: ['blink', '', 0], fight: ['fight', 'b_fight', 1], happy: ['happy', 'b_happy', 2], closed: ['blink', 'b_closed', 3],
  hurt: ['hurt', 'b_hurt', 4], sad: ['sad', 'b_sad', 5], open: ['', '', 6], wide: ['wide', 'b_wide', 7],
};
const ALIAS: Partial<Record<string, keyof Joints>> = { handR: 'hand' };
const q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion(), e0 = new THREE.Euler(), v0 = new THREE.Vector3(), v1 = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0);

/** 모델의 뼈대를 세운다. have가 돌려주는 뼈는 이미 있는 관절을 그대로 쓴다. skin은 이 뼈대에 묶은 겉모습을 만든다 */
export function buildRig(h: HeroModel, have: (name: string) => THREE.Object3D | undefined) {
  const bone: Record<string, THREE.Object3D> = {}, W = new Map(h.bones.map((b) => [b.name, b.m]));
  for (const b of h.bones) {
    const j = have(b.name);
    if (j) {
      bone[b.name] = j;
      continue;
    }
    const o = new THREE.Object3D();
    W.get(b.parent!)!.clone().invert().multiply(b.m).decompose(o.position, o.quaternion, o.scale);
    o.userData.q = o.quaternion.clone();
    bone[b.parent!].add(o);
    bone[b.name] = o;
  }
  const sk = new THREE.Skeleton(h.bones.map((b) => bone[b.name]) as unknown as THREE.Bone[], h.body.skeleton.boneInverses);
  const skin = (src: THREE.SkinnedMesh, m: THREE.Material, name = '') => {
    const s = new THREE.SkinnedMesh(src.geometry, m);
    s.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, h.info.height * 0.5, 0), h.info.height * 1.1);
    // 묶는 자세의 상자 (자리는 양자화해 담겨 있다)
    const { min, max } = src.geometry.boundingBox!;
    s.boundingBox = new THREE.Box3(min.clone().multiplyScalar(h.info.quant), max.clone().multiplyScalar(h.info.quant));
    s.bind(sk, new THREE.Matrix4());
    s.name = name;
    return s;
  };
  // 흔들리는 것들과 부딪치는 몸
  const cap: Record<string, Capsule> = {};
  for (const [n, [a, pa, b, pb, r]] of Object.entries(h.info.caps ?? {})) cap[n] = { a: bone[a], pa: new THREE.Vector3(...pa), b: bone[b], pb: new THREE.Vector3(...pb), r };
  const springs = h.info.springs.map((s) => {
    const bind = new THREE.Quaternion().setFromRotationMatrix(W.get(h.bones.find((b) => b.name === s.nodes[0])!.parent!)!);
    return new SpringChain(s, s.nodes.map((n) => bone[n]), (s.hit ?? []).map((k) => cap[k]), bind);
  });
  return { bone, skin, springs };
}

export class Hero extends Biped {
  protected mdl: HeroModel;
  protected detail: Detail;
  protected ink: InkMat;
  protected bone: Record<string, THREE.Object3D> = {};
  springs: SpringChain[] = [];
  private skirt: SpringChain[] = [];
  skin!: THREE.SkinnedMesh;
  /** 손 모양. 비워 두면 동작에 맞춰 고른다 */
  gripL?: Grip;
  protected holdR = true;
  private curl: Record<'L' | 'R', number[]> = { L: [], R: [] };
  private toe = 0.3;
  /** 표정 변형의 무게 (몸과 외곽선이 함께 쓴다) */
  private morph: number[] = [];
  private morphN: Record<string, number> = {};
  private e: Expr = 'normal';
  private lid = 0;
  /** 눈길: 목표와 지금 (좌우, 위아래 라디안) */
  look = { x: 0, y: 0 };
  private gz = { x: 0, y: 0, tx: 0, ty: 0, wait: 1 };
  private rootPrev = new THREE.Vector3(1e9, 0, 0);
  protected uFace: THREE.IUniform<THREE.Vector2>;

  constructor(id: string) {
    super();
    const h = (this.mdl = heroModel(id));
    this.height = h.info.height;
    this.dims = h.info.dims;
    this.joints();
    this.ink = heroMat(h);
    this.mats.push(this.ink);
    this.uFace = this.ink.body.uniforms.uFace2;
    this.rig();
    this.detail = new Detail(this.root, this.height);
    this.detail.add(this.root);
  }
  private rig() {
    const h = this.mdl, r = buildRig(h, (n) => this.j[(ALIAS[n] ?? n) as keyof Joints]);
    this.bone = r.bone;
    this.springs = r.springs;
    const s = (this.skin = r.skin(h.body, this.ink.body));
    s.castShadow = s.receiveShadow = true;
    this.root.add(s, r.skin(h.body, this.ink.line, 'line'));
    if (h.face) {
      const f = r.skin(h.face, this.ink.body), fl = r.skin(h.face, this.ink.line, 'line');
      f.receiveShadow = true;
      this.morphN = f.morphTargetDictionary = fl.morphTargetDictionary = h.face.morphTargetDictionary!;
      this.morph = f.morphTargetInfluences = fl.morphTargetInfluences = Object.keys(this.morphN).map(() => 0);
      this.root.add(f, fl);
    }
    this.skirt = this.springs.filter((s) => s.o.ang !== undefined);
    for (const l of this.legs) l.r *= h.info.legR ?? 1;
  }
  /** 쥐는 모양 */
  protected gripOf(side: 'L' | 'R'): Grip {
    if (side === 'R' && this.holdR) return 'hold';
    if (side === 'L' && this.gripL) return this.gripL;
    const st = this.state;
    if (st === 'point') return side === 'L' ? 'point' : 'relax';
    if (st === 'kneel' || st === 'palm') return 'relax';
    if (st === 'talk' || st === 'touch' || st === 'raise' || st === 'reach') return 'open';
    if (this.clips[st] || st === 'ready' || (st === 'run' && this.speed > 4)) return 'fist';
    return 'relax';
  }
  /** 동작에 따라 왼손목을 따로 꺾는 각 (YXZ). 손바닥을 가슴이나 무릎에 붙일 때 쓴다 */
  protected wristL: Partial<Record<string, [number, number, number]>> = {};
  private hands(dt: number) {
    const w = this.wristL[this.state];
    if (w) q0.setFromEuler(e0.set(w[0], w[1], w[2], 'YXZ'));
    else q0.identity();
    this.j.handL.quaternion.slerp(q0, 1 - Math.exp(-14 * dt));
    for (const s of ['L', 'R'] as const) {
      const g = GRIP[this.gripOf(s)], c = this.curl[s], sg = s === 'L' ? -1 : 1;
      for (let f = 0; f < 5; f++) for (let i = 0; i < 3; i++) {
        const k = f * 3 + i;
        c[k] = damp(c[k] ?? g[f][i], g[f][i], 16, dt);
        const b = this.bone[FING[f] + (f < 4 ? i : Math.max(0, i - 1)) + s];
        if (!b) continue;
        if (f < 4) b.quaternion.setFromAxisAngle(v0.set(0, 0, 1), sg * c[k]);
        else if (i === 1) b.quaternion.setFromEuler(e0.set(0.25 * c[12], sg * c[12], sg * c[13] * 0.6, 'YXZ'));
        else if (i === 2) b.quaternion.setFromEuler(e0.set(-0.3 * c[14], sg * c[14] * 0.9, sg * c[14] * 0.5, 'YXZ'));
      }
    }
  }
  /** 들고 있는 무기를 이 방향(몸에서 본)으로 세운다. 비우면 동작이 정한 대로 */
  protected hold?: THREE.Vector3;
  private holdK = 0;
  private holdD = new THREE.Vector3(0, 1, 0);
  /** 무기가 향한 쪽으로 손목을 함께 돌려, 주먹이 자루를 바로 쥔다 */
  private wrist(dt: number) {
    const { spine, armR, foreR, hand, weapon } = this.j, w = weapon.quaternion;
    if (!this.holdR) return void hand.quaternion.identity();
    this.holdK = damp(this.holdK, this.hold ? 1 : 0, 12, dt);
    if (this.hold) this.holdD.copy(this.hold).normalize();
    if (this.holdK > 0.01) {
      q0.copy(spine.quaternion).multiply(armR.quaternion).multiply(foreR.quaternion).invert();
      q1.setFromUnitVectors(v1.set(0, 0, 1).applyQuaternion(w), v0.copy(this.holdD).applyQuaternion(q0));
      w.premultiply(q0.identity().slerp(q1, this.holdK));
    }
    const a = 2 * Math.acos(Math.min(1, Math.abs(w.w)));
    hand.quaternion.identity().slerp(w, a < 1e-3 ? 0 : Math.min(a * 0.7, 0.85) / a);
    w.premultiply(q0.copy(hand.quaternion).invert());
  }
  /** 어깨가 팔을 따라 들리고, 팔꿈치·무릎의 도움뼈는 반만 돈다 */
  private helpers() {
    const J = this.j, b = this.bone, d = this.dims;
    for (const [s, sg] of [['L', 1], ['R', -1]] as const) {
      const arm = J[s === 'L' ? 'armL' : 'armR'], fore = J[s === 'L' ? 'foreL' : 'foreR'], sh = b['sh' + s];
      v0.set(0, -1, 0).applyQuaternion(arm.quaternion);
      const up = clamp((Math.acos(clamp(-v0.y, -1, 1)) - 0.55) / 2.2), out = v0.z;
      if (sh) {
        sh.quaternion.setFromEuler(e0.set(0, -sg * out * 0.16, sg * up * 0.42));
        const p = sh.position;
        arm.position.set(sg * d.shX, d.shY, d.shZ ?? 0).sub(p).applyQuaternion(sh.quaternion).add(p);
      }
      b['elb' + s]?.rotation.set(fore.rotation.x * 0.5, 0, 0);
      b['knee' + s]?.rotation.set(J[s === 'L' ? 'shinL' : 'shinR'].rotation.x * 0.5, 0, 0);
    }
    // 어깨에 얹힌 철판과 케이프
    for (const [n, [at, ang, k]] of Object.entries(this.mdl.info.helpers ?? {})) {
      const arm = this.bone[at];
      q0.setFromAxisAngle(v0.set(0, 0, 1), -ang).premultiply(arm.quaternion);
      b[n].quaternion.identity().slerp(q0, k);
      b[n].position.copy(arm.position);
    }
  }
  /** 골반에서 본 다리의 자리들. 치마가 미리 비켜 준다 */
  private legs = [0.074, 0.08, 0.07, 0.066, 0.074, 0.08, 0.07, 0.066].map((r) => ({ p: new THREE.Vector3(), r }));
  private drape(dt: number) {
    const J = this.j, L = this.dims.leg;
    for (const [i, leg, shin] of [[0, J.legL, J.shinL], [4, J.legR, J.shinR]] as const) {
      const [m, k, c, f] = this.legs.slice(i, i + 4).map((x) => x.p);
      k.set(0, -L, 0).applyQuaternion(leg.quaternion).add(leg.position);
      f.set(0, -L, 0).applyQuaternion(q0.copy(leg.quaternion).multiply(shin.quaternion)).add(k);
      m.lerpVectors(leg.position, k, 0.55);
      c.lerpVectors(k, f, 0.5);
    }
    for (const s of this.skirt) s.drape(dt, this.legs);
  }
  /** 발바닥이 땅과 나란하게. 다리를 크게 접었을 때는 정강이를 따라간다 */
  private feet(dt: number) {
    const J = this.j, mv = this.state === 'run';
    this.toe = damp(this.toe, mv ? 0.08 : 0.32, 8, dt);
    for (const [s, sg] of [['L', 1], ['R', -1]] as const) {
      const f = this.bone['foot' + s];
      if (!f) continue;
      const leg = J[s === 'L' ? 'legL' : 'legR'], shin = J[s === 'L' ? 'shinL' : 'shinR'];
      q0.copy(leg.quaternion).multiply(shin.quaternion).invert();
      const k = shin.rotation.x, bend = leg.rotation.x + k;
      // 디딘 발은 수평, 뒤로 차올린 발은 정강이에 붙어 발끝이 처진다
      const lv = 1 - 0.72 * clamp((bend - 0.35) / 0.9) * clamp((k - 0.3) / 0.6);
      q1.identity().slerp(q0, lv);
      f.quaternion.copy(q1).multiply(q0.setFromAxisAngle(Y, sg * this.toe));
      if (lv < 0.98) f.quaternion.multiply(q0.setFromAxisAngle(v0.set(1, 0, 0), (1 - lv) * 0.55));
    }
  }
  protected emote(e: Expr, blink: boolean) {
    if (this.e !== e) this.uFace.value.set(FACE[e][2] % 4, FACE[e][2] >> 2);
    this.e = e;
    this.lid = blink ? 1 : 0;
  }
  /** 눈꺼풀·눈썹을 표정으로 옮기고, 눈동자를 움직인다 */
  private eyes(dt: number) {
    const [eye, brow] = FACE[this.e], g = this.gz;
    // 눈길: 가만히 있을 때도 조금씩 옮겨 본다
    if ((g.wait -= dt) < 0) {
      const calm = this.state === 'idle' || this.state === 'talk';
      g.wait = 0.5 + Math.random() * (calm ? 2.6 : 1.4);
      g.tx = Math.random() < 0.45 ? 0 : (Math.random() - 0.5) * (calm ? 0.2 : 0.1);
      g.ty = Math.random() < 0.6 ? 0 : (Math.random() - 0.5) * 0.09;
    }
    const hy = this.j.head.rotation.y;
    g.x = damp(g.x, clamp(this.look.x + g.tx + hy * 0.18, -0.24, 0.24), 38, dt);
    g.y = damp(g.y, clamp(this.look.y + g.ty, -0.13, 0.13), 38, dt);
    for (const k of ['eyeL', 'eyeR']) this.bone[k]?.rotation.set(-g.y, g.x, 0);
    // 아래를 보면 윗눈꺼풀이 따라 내려온다
    const lid = Math.max(this.lid, clamp(-g.y * 1.6, 0, 0.2));
    for (const [n, i] of Object.entries(this.morphN)) {
      const to = n === 'blink' ? Math.max(lid, eye === n ? 1 : 0) : n === eye ? 1 - this.lid : n === brow ? 1 : 0;
      const x = damp(this.morph[i], to, n === 'blink' && this.lid ? 60 : n.startsWith('b_') ? 14 : 26, dt);
      this.morph[i] = x < 0.004 ? 0 : x;
    }
  }
  /** 얼굴 가운데의 자리 */
  eyesAt(o = new THREE.Vector3()) {
    this.root.getWorldPosition(o).y += this.mdl.info.faceY * this.size();
    return o;
  }
  protected animate(dt: number) {
    super.animate(dt);
    this.detail.mark();
    this.helpers();
    this.wrist(dt);
    this.hands(dt);
    this.feet(dt);
    this.eyes(dt);
    this.late(dt);
    // 멀리 옮겨 놓았으면 흔들림을 처음부터
    this.root.parent?.updateWorldMatrix(true, false);
    this.root.updateMatrixWorld(true);
    const p = v0.setFromMatrixPosition(this.root.matrixWorld);
    if (p.distanceToSquared(this.rootPrev) > 1.2) for (const s of this.springs) s.reset();
    this.rootPrev.copy(p);
    if (this.skirt.length) this.drape(dt);
    for (const s of this.springs) s.update(dt, this.t, lerp(0.5, 1.4, clamp(this.speed / 6)));
  }
  /** 흔들림을 셈하기 전에 끼어드는 자리 */
  protected late(_dt: number) {}
}
