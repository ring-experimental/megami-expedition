/**
 * 피페: 정거장 한쪽에 앉아 합주를 해 주는 늙은 오르간. 건반이 이빨이고 건반 덮개가 윗입술이다.
 * 자리를 뜨지 않으므로 몸짓은 숨 쉬는 풀무, 울리는 파이프, 도는 톱니, 눈과 눈썹, 말할 때 여닫는 입뿐이다.
 * 조각의 축과 움직여도 되는 범위는 tools/heroes/pippe.py의 모양에 맞춘 것이다.
 */
import * as THREE from 'three';
import { Detail, heroProp } from '../gfx/heroes';
import { clamp, damp } from '../gfx/util';

const _v = new THREE.Vector3(), _q = new THREE.Quaternion(), _e = new THREE.Euler();

export class Pippe {
  root = new THREE.Group();
  private n: Record<string, THREE.Group>;
  private rest: Record<string, { p: THREE.Vector3; q: THREE.Quaternion }> = {};
  private detail = new Detail(this.root, 2.95);
  private eyes: THREE.IUniform;
  private t = 0;
  /** 입을 벌린 정도, 눈썹을 올린 정도, 눈이 향한 쪽 */
  private open = 0;
  private up = 0;
  private look = 0;
  constructor() {
    const P = heroProp('pippe');
    this.n = P.nodes;
    for (const [k, g] of Object.entries(P.nodes)) this.rest[k] = { p: g.position.clone(), q: g.quaternion.clone() };
    P.mat.body.uniforms.uSpec.value = 0.35;
    this.eyes = P.mat.body.uniforms.uGlow;
    this.root.add(P.g);
    this.root.userData.pippe = this;
    this.detail.add(this.root);
  }
  /** 쉬는 자세에서 제 축을 따라 돌리고 올린다 */
  private put(k: string, x: number, y: number, z: number, lift = 0) {
    const g = this.n[k], r = this.rest[k];
    g.quaternion.copy(r.q).multiply(_q.setFromEuler(_e.set(x, y, z)));
    g.position.copy(r.p);
    g.position.y += lift;
    return g;
  }
  /** talking: 피페의 대사가 찍히는 동안. who: 눈으로 좇을 사람의 자리 */
  update(dt: number, talking: boolean, who?: THREE.Vector3) {
    const t = (this.t += dt), breath = 0.5 - 0.5 * Math.cos(t * 1.55);
    // 말소리는 음절마다 여닫힌다. 다문 채로 있을 때는 숨에 맞춰 아주 조금 달싹인다
    const syl = Math.abs(Math.sin(t * 8.5)) * (0.72 + 0.28 * Math.sin(t * 3.1));
    this.open = damp(this.open, talking ? 0.08 + 0.92 * syl : breath * 0.05, talking ? 30 : 8, dt);
    let near = 0;
    if (who) {
      const p = this.root.worldToLocal(_v.copy(who)), d = Math.hypot(p.x, p.z);
      near = clamp((7 - d) / 3);
      this.look = damp(this.look, near * clamp(Math.atan2(p.x, Math.max(0.6, p.z)), -1, 1), 4, dt);
    }
    this.up = damp(this.up, talking ? 0.6 + 0.4 * Math.sin(t * 2.3) : near * 0.35, 6, dt);
    this.put('lid', -0.25 * this.open, 0, 0);
    this.put('keys', 0.21 * this.open, 0, 0);
    [['L', 1], ['R', -1]].forEach(([c, s]) => {
      const k = s as number;
      this.put('brow' + c, 0, 0, k * 0.13 * this.up, 0.018 * this.up + 0.003 * Math.sin(t * 1.55));
      this.put('eye' + c, 0, 0.07 * this.look, k * 0.16 * Math.sin(t * 0.43) + 0.14 * this.look);
    });
    this.eyes.value = 0.62 + 0.1 * Math.sin(t * 1.9) * Math.sin(t * 0.7) + 0.16 * this.open;
    // 숨: 풀무가 부풀고, 그 바람에 파이프가 차례로 운다
    const hum = (talking ? 1 : 0.45) * breath;
    this.put('bellows', 0, 0, 0.03 * breath).scale.y = 1 + 0.09 * breath;
    this.put('pipeM', 0, 0, 0.005 * Math.sin(t * 5.1) * hum, 0.012 * hum);
    this.put('pipeL', 0.006 * Math.sin(t * 5.7) * hum, 0, 0.012 * hum, 0.01 * hum);
    this.put('pipeR', 0.006 * Math.sin(t * 6.3) * hum, 0, -0.012 * hum, 0.01 * hum);
    this.put('cogB', 0, 0, -t * 0.7);
    this.detail.mark();
  }
}
