import * as THREE from 'three';
import { Detail, heroProp } from '../gfx/heroes';
import type { InkMat } from '../gfx/ink';
import { clamp, damp } from '../gfx/util';
import { Creature } from './creatures';

type Leg = { up: THREE.Group; foot: THREE.Group; back: boolean; hip: THREE.Vector3; low: THREE.Vector3; rest: THREE.Vector3 };
/** 압력계 눈: 눈꺼풀과 바늘, 그 쉬는 방향, 눈꺼풀이 감긴 각(- 치켜뜸)과 안쪽이 처진 각(+ 성난 눈), 바늘이 돌아간 각 */
type Gauge = { s: number; lid: THREE.Group; lidQ: THREE.Quaternion; pin: THREE.Group; pinQ: THREE.Quaternion; shut: number; tilt: number; load: number };
const _h = new THREE.Vector3(), _d = new THREE.Vector3(), _q = new THREE.Quaternion(), X = new THREE.Vector3(1, 0, 0), Z = new THREE.Vector3(0, 0, 1);

/** 풀무 두꺼비: 가죽 풀무가 허파다. 들이마시면 부풀어 오르고, 칠 때는 납작해지며 포신으로 내뿜는다. 눈은 압력계라 바늘이 숨의 세기를 가리킨다 */
export class Toad extends Creature {
  private n: Record<string, THREE.Group>;
  private ink: InkMat;
  private legs: Leg[] = [];
  private eyes: Gauge[] = [];
  /** 풀무의 아랫모서리에서 본 윗모서리, 포신과 마개의 쉬는 자리, 밸브가 쉬는 방향 */
  private rim: THREE.Vector3;
  private mouth: THREE.Vector3;
  private plug: THREE.Vector3;
  private valve: THREE.Quaternion;
  /** 뛰어오른 몸을 따르는 정도, 솟고 내려앉는 기세, 공용 몸짓의 기울기를 받는 정도, 두리번거리는 각 */
  private fly = 0;
  private kick = 0;
  private lean = 0.3;
  private look = 0;
  /** 풀무의 키(1 = 만든 모양), 머리판이 숙은 각과 기운 각 */
  private air = 1;
  private nod = 0;
  private sway = 0;
  /** 포신이 나온 길이, 마개가 들린 높이, 밸브가 돈 각, 몸이 내려앉은 깊이 */
  private push = 0;
  private pop = 0;
  private spin = 0;
  private sink = 0;
  private blink = 2;
  private glow = 0.2;
  private detail = new Detail(this.root, 0.98);
  vent = new THREE.Object3D();
  muzzle = new THREE.Object3D();
  constructor() {
    super();
    this.height = 1.0;
    this.radius = 0.6;
    this.hopA = 0.2;
    this.hopF = 5.5;
    const P = heroProp('toad'), N = (this.n = P.nodes), top = N.top.position.clone();
    this.ink = P.mat;
    P.mat.body.uniforms.uSpec.value = 0.4;
    this.mats.push(P.mat);
    // 머리판에 달린 것은 모두 풀무의 윗모서리를 따라 오르내린다
    for (const k of ['barrel', 'cap', 'wheel', 'eyeL', 'eyeR', 'lidL', 'lidR', 'needleL', 'needleR']) {
      N[k].position.sub(top);
      N.top.add(N[k]);
    }
    this.rim = top.clone().sub(N.bellows.position);
    this.mouth = N.barrel.position.clone();
    this.plug = N.cap.position.clone();
    this.valve = N.wheel.quaternion.clone();
    for (const k of ['L', 'R']) {
      const lid = N['lid' + k], pin = N['needle' + k];
      this.eyes.push({ s: k === 'L' ? 1 : -1, lid, lidQ: lid.quaternion.clone(), pin, pinQ: pin.quaternion.clone(), shut: 0, tilt: 0, load: 0.25 });
    }
    this.vent.position.set(0.187, 0.95, -0.21).sub(top);
    this.vent.userData.vent = 'kettle';
    N.top.add(this.vent);
    // 포신의 끝
    this.muzzle.position.z = 0.24;
    N.barrel.add(this.muzzle);
    this.body.add(N.toad, N.bellows, N.top);
    // 다리는 몸에 달리지만 발은 땅에 남는다
    for (const i of [0, 1]) for (const k of ['L', 'R']) {
      const up = N[`leg${i}${k}`], foot = N[`foot${i}${k}`], hip = up.position.clone(), low = foot.position.clone();
      this.body.add(up);
      this.root.add(foot);
      this.legs.push({ up, foot, back: i > 0, hip, low, rest: low.clone().sub(hip) });
    }
    this.detail.add(this.root);
  }
  protected limbs(p: Creature['p'], dt: number) {
    const t = this.t, S = this.state, k = this.k, st = this.st, N = this.n, to = (v: number, x: number, r = 9) => damp(v, x, r, dt);
    const off = S === 'down' || S === 'asleep', mad = S === 'windup' || S === 'strike' || S === 'cast', joy = S === 'happy', hop = joy || S === 'walk', quiet = !this.hushed && S === 'idle';
    // 폴짝폴짝: c는 뛴 높이(0~1), v는 솟는 중이면 +, 내려앉는 중이면 -
    const f = t * (joy ? 8 : this.hopF), c = hop ? Math.abs(Math.sin(f)) : 0, v = (this.kick = to(this.kick, hop ? Math.cos(f) * Math.sign(Math.sin(f)) * Math.min(1, c * 3) : 0, 34));
    // 풀무가 납작해지는 순간과, 되돌아오며 출렁이는 정도
    const late = st - this.lead - 0.1, hit = S === 'strike' && late < 0, back = S === 'strike' && !hit ? Math.exp(-6 * late) * Math.cos(17 * late) : 0;
    /** 가만히 있을 때 이따금 목을 부풀린다 */
    const croak = quiet ? clamp((Math.sin(t * 0.83) - 0.88) * 9) : 0;
    const air = S === 'windup' ? 1 + 0.36 * k + (k > 0.6 ? Math.sin(t * 60) * 0.012 : 0) : S === 'strike' ? (st < this.lead - 0.075 ? 1.36 : hit ? 0.5 : 1 - 0.42 * back) : S === 'cast' ? 1.2 + Math.sin(t * 9) * 0.07
      : S === 'hurt' ? 0.74 : S === 'guard' ? 0.76 : S === 'cower' ? 0.72 + Math.sin(t * 34) * 0.012 : S === 'stun' ? 0.86 + Math.sin(t * 3.2) * 0.05 : S === 'down' ? 0.56 : S === 'asleep' ? 0.82 + Math.sin(t * 1.2) * 0.05
      : S === 'evade' ? 1.14 : S === 'talk' ? 1 + Math.sin(t * 10) * 0.05 : hop ? 0.8 + c * 0.36 : 1 + Math.sin(t * 1.9) * (this.hushed ? 0.015 : 0.035) + croak * 0.12;
    this.air = to(this.air, air, S === 'strike' ? 40 : S === 'down' ? 3.5 : S === 'windup' || S === 'hurt' || S === 'guard' ? 22 : 14);
    this.nod = to(this.nod, S === 'windup' ? -0.045 * k : hit ? 0.02 : S === 'cast' ? -0.06 : S === 'hurt' ? -0.05 : S === 'down' ? 0.08 : S === 'asleep' ? 0.05 : S === 'stun' ? 0.05 + Math.sin(t * 2.1) * 0.05 : S === 'talk' ? Math.sin(t * 5) * 0.05 : -0.07 * v, hit ? 40 : S === 'down' ? 4 : 11);
    this.sway = to(this.sway, S === 'stun' ? Math.sin(t * 3.2) * 0.09 : S === 'down' ? 0.06 : S === 'talk' ? Math.sin(t * 2.6) * 0.03 : joy ? Math.sin(f) * 0.05 : 0, S === 'down' ? 4 : 11);
    // 머리판은 풀무의 윗모서리에 얹혀 간다. 이음매가 벌어지지 않게 기울기를 풀무와 반씩 나누고, 눌려서 눕는 윗모서리의 비탈은 풀무를 숙여 맞춘다
    const fat = 1 + Math.abs(1 - this.air) * 0.075;
    N.bellows.scale.set(fat, this.air, fat);
    N.bellows.rotation.set(this.nod * 0.5 + Math.max(0, 1 - this.air) * 0.1, 0, this.sway * 0.5);
    N.top.rotation.set(this.nod, 0, this.sway);
    N.top.scale.setScalar(fat);
    N.top.position.set(0, this.rim.y * this.air, this.rim.z).applyQuaternion(N.bellows.quaternion).add(N.bellows.position);
    // 몸: 눌리고 늘어나는 것은 풀무의 몫이라 그릇과 다리는 제 모양을 지킨다
    this.sink = to(this.sink, S === 'down' ? 0.045 : hit ? 0.04 : S === 'guard' || S === 'cower' ? 0.03 : hop ? 0.04 * (1 - c) ** 3 : S === 'stun' || S === 'asleep' ? 0.02 : S === 'windup' ? -0.015 * k : 0, hit || hop ? 30 : 10);
    this.fly = to(this.fly, hop ? 1 : S === 'evade' ? 0.7 : 0, 24);
    this.lean = to(this.lean, S === 'down' ? 0.08 : S === 'strike' ? 0.16 : 0.3, 20);
    this.look = to(this.look, quiet ? Math.sin(t * 0.47) * 0.05 : 0, 5);
    const up = Math.max(0, p.y) * this.fly;
    this.body.position.set(p.x * 0.6, up - this.sink, p.z * 0.8);
    this.body.rotation.set(p.rx * this.lean - 0.13 * v, p.ry * 0.4 + this.look, p.rz * this.lean * 1.3);
    this.body.scale.setScalar(1);
    // 포신은 힘을 모을 때 움츠렸다가 앞으로 튀어나간다. 풀무가 납작해지면 불룩해진 배에 밀려 나온다
    this.push = to(this.push, Math.max(0, 1 - this.air) * 0.14 + (S === 'windup' ? -0.015 * k : hit ? 0.012 : S === 'talk' ? Math.sin(t * 10) * 0.014 : croak * 0.02), S === 'strike' ? 42 : 24);
    N.barrel.position.copy(this.mouth);
    N.barrel.position.z += this.push;
    N.barrel.rotation.x = to(N.barrel.rotation.x, S === 'talk' ? Math.sin(t * 5 + 1) * 0.05 : S === 'cast' ? -0.05 : off ? 0.06 : 0);
    // 마개는 숨이 넘치면 달싹이고, 다 내뿜으면 튀어 오른다
    this.pop = to(this.pop, S === 'windup' ? (k > 0.6 ? Math.abs(Math.sin(t * 38)) * 0.016 : 0) : S === 'strike' ? (hit ? 0 : Math.max(0, back) * 0.06) : S === 'cast' ? 0.012 + Math.abs(Math.sin(t * 21)) * 0.02 : S === 'talk' ? Math.max(0, Math.sin(t * 10)) * 0.03 : joy ? (1 - c) * 0.04 : croak * 0.035, 32);
    N.cap.position.copy(this.plug);
    N.cap.position.y += this.pop;
    N.cap.rotation.z = to(N.cap.rotation.z, S === 'stun' || S === 'down' ? 0.12 : 0);
    this.spin += dt * (S === 'windup' ? 1 + k * 8 : S === 'cast' ? 9 : S === 'strike' ? -15 * Math.exp(-6 * st) : S === 'stun' ? Math.sin(t * 2.3) * 4 : joy ? 5 : croak * 3);
    N.wheel.quaternion.copy(this.valve).multiply(_q.setFromAxisAngle(Z, this.spin));
    // 눈꺼풀: 성나면 반쯤 내려오고 기쁘면 치켜 올라간다. 바늘은 숨의 세기를 따라 붉은 띠로 넘어가고, 기절하면 헛돈다
    this.blink -= dt;
    if (this.blink < 0) this.blink = 1.8 + Math.random() * 3.6;
    const wink = this.blink < 0.12 && (quiet || S === 'talk' || S === 'walk');
    const lid = off ? 1.3 : S === 'hurt' ? 1.05 : wink ? 1.25 : S === 'cast' ? -0.4 : mad ? 0.04 : this.hushed ? 0.85 : S === 'guard' ? 0.3 : joy ? -0.5 : S === 'cower' ? -0.3 : S === 'talk' ? -0.22 : -0.05 - croak * 0.25;
    const tilt = S === 'windup' || S === 'strike' ? 0.42 : S === 'guard' ? 0.3 : S === 'cower' ? -0.35 : S === 'hurt' ? 0.2 : 0;
    const load = off || this.hushed ? 2.05 : clamp(0.25 + (this.air - 1) * 2.3, 0, 1.15) + Math.sin(t * 27) * (mad ? 0.05 : 0.018) + (S === 'hurt' || S === 'cower' ? Math.sin(t * 43) * 0.14 : 0);
    for (const E of this.eyes) {
      E.shut = to(E.shut, S === 'stun' ? (E.s > 0 ? 1.2 : -0.35) : lid, wink || S === 'hurt' ? 40 : off ? 6 : 18);
      E.tilt = to(E.tilt, tilt, 16);
      E.lid.quaternion.copy(E.lidQ).multiply(_q.setFromAxisAngle(Z, E.s * E.tilt)).multiply(_q.setFromAxisAngle(X, E.shut));
      E.load = S === 'stun' ? E.load + dt * (8 + E.s * 2.5) : to(Math.atan2(Math.sin(E.load), Math.cos(E.load)), load, mad ? 24 : off ? 5 : 13);
      E.pin.quaternion.copy(E.pinQ).multiply(_q.setFromAxisAngle(Z, -E.s * E.load));
    }
    // 발은 땅을 딛고, 다리는 엉덩이에서 발목까지 기운다. 정강이는 발목 고리 속으로 미끄러지고, 그래도 모자라면 엉덩이가 밀린다
    this.body.updateMatrix();
    for (const L of this.legs) {
      L.foot.position.set(L.low.x, L.low.y + Math.max(0, up - 0.035 * v), L.low.z - v * (L.back ? 0.07 : 0.04) + this.body.position.z * 0.86);
      // 발끝은 뜬 만큼만 처진다
      L.foot.rotation.x = v * Math.min(0.45, Math.max(0, L.foot.position.y - L.low.y) * (v > 0 ? 3.6 : 5));
      _h.copy(L.hip).applyMatrix4(this.body.matrix);
      _d.copy(L.foot.position).sub(_h);
      const far = _d.length() - L.rest.length(), more = clamp(far - clamp(far, -0.02, 0.035), -0.04, 0.04);
      _d.normalize();
      L.up.quaternion.copy(this.body.quaternion).invert();
      L.up.position.copy(_h.copy(_d).applyQuaternion(L.up.quaternion)).multiplyScalar(more).add(L.hip);
      L.up.quaternion.multiply(_q.setFromUnitVectors(_h.copy(L.rest).normalize(), _d));
    }
    // 눈빛: 문자판이 은은하게 비친다
    this.glow = to(this.glow, this.hushed || off ? 0 : S === 'stun' ? 0.14 : mad ? 0.5 : 0.2 + Math.sin(t * 2) * 0.03);
    const u = this.ink.body.uniforms;
    u.uGlow.value = this.glow;
    u.uOut.value = 1 - clamp(this.glow / 0.12);
    this.detail.mark();
  }
}
