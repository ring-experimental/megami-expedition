/**
 * 전투·필드 공용 이펙트. 파티클은 셰이더 안에서 모양을 그리고, 큰 획은 붓 자국처럼 먹 → 금 → 흰 순서로 겹친다.
 * 장면마다 하나씩 만들고(Effects), 새로 더한 이펙트는 Game.warmUp에서도 한 번 부른다.
 */
import * as THREE from 'three';
import type { Element } from '../data/types';
import { G, NOISE, glowMat } from '../gfx/ink';
import { TAU, clamp, ease, lerp, pick, rand } from '../gfx/util';
import { FakeLight, FakeLightSet } from './fakeLights';

type Color = THREE.ColorRepresentation;
const KIND = { soft: 0, spark: 1, puff: 2, star: 3, drop: 4, shard: 5, mote: 6 } as const;
type Kind = keyof typeof KIND;
type P = { p: THREE.Vector3; v: THREE.Vector3; c: THREE.Color; k: number; a: number; s: number; grow: number; t: number; life: number; grav: number; drag: number; rot: number; vr: number; kind: number; fade: number };

class Batch {
  list: P[] = [];
  mesh: THREE.Mesh;
  private attrs: THREE.InstancedBufferAttribute[] = [];
  private geo = new THREE.InstancedBufferGeometry();
  constructor(private max: number, additive: boolean) {
    const g = this.geo;
    const q = new THREE.PlaneGeometry(1, 1);
    g.index = q.index;
    g.attributes.position = q.attributes.position;
    g.attributes.uv = q.attributes.uv;
    for (const [name, n] of [['iPos', 3], ['iCol', 4], ['iInf', 3], ['iVel', 3]] as const) {
      const a = new THREE.InstancedBufferAttribute(new Float32Array(max * n), n);
      a.setUsage(THREE.DynamicDrawUsage);
      g.setAttribute(name, a);
      this.attrs.push(a);
    }
    g.instanceCount = 0;
    this.mesh = new THREE.Mesh(
      g,
      new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
        vertexShader: /* glsl */ `
          attribute vec3 iPos; attribute vec4 iCol; attribute vec3 iInf; attribute vec3 iVel; varying vec2 vU; varying vec2 vR; varying vec4 vC; varying float vK; varying float vS;
          void main(){ vU=uv*2.-1.; vR=vU; vC=iCol; vK=iInf.z; vS=iInf.y; vec4 mv=viewMatrix*vec4(iPos,1.); vec2 q=position.xy*iInf.x; float r=iInf.y;
            if(vK>.5&&vK<1.5){ vec2 d=(viewMatrix*vec4(iVel,0.)).xy; float l=length(d); d=l>.01?d/l:vec2(0.,1.); q=vec2(position.x*iInf.x*.16, position.y*iInf.x*(1.+min(l*.12,3.))); q=vec2(q.x*d.y+q.y*d.x, -q.x*d.x+q.y*d.y); }
            else { mat2 M=mat2(cos(r),-sin(r),sin(r),cos(r)); q=M*q; vR=M*vU; }
            mv.xy+=q; gl_Position=projectionMatrix*mv; }`,
        fragmentShader: /* glsl */ `
          varying vec2 vU; varying vec2 vR; varying vec4 vC; varying float vK; varying float vS; ${NOISE}
          // 뭉게구름: 덩이 여섯을 합친 실루엣. 옅어지는 대신 안에서부터 뜯겨 사라진다
          vec4 cloud(vec3 c){ float m=length(vU)-.5; for(int i=0;i<5;i++){ float n=float(i); float an=n*1.2566+vS*2.; m=min(m,length(vU-vec2(cos(an),sin(an))*.46)-(.3+.12*sin(vS*9.+n*2.4))); }
            m+=(vnoise(vU*5.+vS*3.)-.5)*.1; float er=clamp(1.-vC.a/.8,0.,1.); float n=vnoise(vU*2.4+vS*7.)*.65+vnoise(vU*6.+vS*3.)*.35; float h=n-er*1.1+.08;
            float a=(1.-smoothstep(-.03,.02,m))*smoothstep(0.,.05,h)*min(vC.a*1.6,.94); float li=dot(vR,vec2(.45,.8))+(vnoise(vU*3.+vS)-.5)*.9;
            c*=mix(vec3(.76,.70,.68),vec3(1.),smoothstep(-.32,-.2,li)); c*=mix(.93,1.05,smoothstep(.25,.4,li));
            float ink=max(smoothstep(-.09,-.045,m),(1.-smoothstep(.05,.1,h))*step(.02,er)*.6)*smoothstep(.55,-.35,dot(vR,vec2(.45,.8))); return vec4(mix(c,vec3(.13,.09,.06),ink*.72),a); }
          void main(){ float d=length(vU); vec3 c=vC.rgb; float a=0.;
            if(vK<.5){ a=pow(max(1.-d,0.),2.); }
            else if(vK<1.5){ a=smoothstep(1.,.2,abs(vU.x))*smoothstep(1.,.3,abs(vU.y)); c*=1.4; }
            else if(vK<2.5){ vec4 q=cloud(c); if(q.a<.01) discard; gl_FragColor=q; return; }
            else if(vK<3.5){ float s=max(1.-abs(vU.x*vU.y)*22.-d*.9,0.); a=smoothstep(0.,.35,s); c*=1.5; }
            else if(vK<4.5){ a=1.-smoothstep(.7,.78,d+(vnoise(vU*4.+vS*5.)-.5)*.35); }
            else if(vK<5.5){ a=step(abs(vU.x)*1.6+abs(vU.y),.95); c*=.7+.6*step(vU.x*.5,vU.y); }
            else { a=smoothstep(1.,.0,d); a*=a*a; c*=1.8; }
            a*=vC.a; if(a<.01) discard; gl_FragColor=vec4(c,a); }`,
      }),
    );
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = additive ? 20 : 15;
  }
  update(dt: number) {
    const L = this.list;
    for (let i = L.length - 1; i >= 0; i--) {
      const p = L[i];
      p.t += dt;
      if (p.t >= p.life) {
        L[i] = L[L.length - 1];
        L.pop();
        continue;
      }
      p.v.y -= p.grav * dt;
      p.v.multiplyScalar(Math.exp(-p.drag * dt));
      p.p.addScaledVector(p.v, dt);
      p.rot += p.vr * dt;
    }
    const [pos, col, inf, vel] = this.attrs;
    const n = Math.min(L.length, this.max);
    for (let i = 0; i < n; i++) {
      const p = L[i];
      const k = p.t / p.life;
      const a = p.a * (p.fade > 0 ? clamp(k / p.fade) : 1) * (1 - k ** 2.2);
      pos.setXYZ(i, p.p.x, p.p.y, p.p.z);
      col.setXYZW(i, p.c.r * p.k, p.c.g * p.k, p.c.b * p.k, a);
      inf.setXYZ(i, p.s * lerp(1, p.grow, k), p.rot, p.kind);
      vel.setXYZ(i, p.v.x, p.v.y, p.v.z);
    }
    this.geo.instanceCount = n;
    this.mesh.visible = n > 0;
    // 살아 있는 것만 올린다
    if (n) for (const b of this.attrs) {
      b.clearUpdateRanges();
      b.addUpdateRange(0, n * b.itemSize);
      b.needsUpdate = true;
    }
  }
}

export type Burst = {
  n?: number; kind?: Kind; c?: Color | Color[]; /** 밝기 */ k?: number; a?: number; /** 크기(m) */ s?: number | [number, number]; /** 사라질 때의 크기 배율 */ grow?: number; life?: number | [number, number];
  v?: number | [number, number]; dir?: THREE.Vector3; spread?: number; grav?: number; drag?: number; /** 흩어져 태어나는 반경 */ r?: number; up?: number; glow?: boolean; /** 나타나는 데 쓰는 수명의 비율 */ fade?: number; spin?: number;
};

/** 여러 이펙트가 함께 쓰는 형상. 맞을 때마다 새로 올리면 끊긴다 */
const shared = <T extends THREE.BufferGeometry>(g: T) => { g.userData.shared = true; return g; };
const QUAD = shared(new THREE.PlaneGeometry(2, 2));
const ORB = shared(new THREE.IcosahedronGeometry(1, 1));
const TUBE = shared(new THREE.CylinderGeometry(1, 1, 1, 32, 1, true).translate(0, 0.5, 0));
/** 초승달 한 겹: 안팎 반지름과 도는 각 */
const crescents = new Map<string, THREE.BufferGeometry>();
function crescent(r0: number, r1: number, arc: number) {
  const key = `${r0}|${r1}|${arc}`;
  let geo = crescents.get(key);
  if (geo) return geo;
  const seg = 40;
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  for (let i = 0; i <= seg; i++) {
    const u = i / seg;
    const a = -Math.PI / 2 - arc / 2 + arc * u;
    const mid = (r0 + r1) / 2;
    const hw = ((r1 - r0) / 2) * Math.sin(Math.PI * Math.min(1, u * 1.04)) ** 0.8;
    for (const [r, v] of [[mid - hw, 0], [mid + hw, 1]]) {
      pos.push(Math.cos(a) * r, Math.sin(a) * r, 0);
      uv.push(u, v);
    }
    if (i < seg) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
  }
  geo = shared(new THREE.BufferGeometry());
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geo.setIndex(idx);
  crescents.set(key, geo);
  return geo;
}
const FLAT_V = /* glsl */ `varying vec2 vU; void main(){ vU=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`;
const flat = (add: boolean, uniforms: Record<string, THREE.IUniform>, frag: string) =>
  new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending, uniforms, vertexShader: FLAT_V, fragmentShader: /* glsl */ `varying vec2 vU; ${NOISE}\n${frag}` });

interface Live { obj: THREE.Object3D | null; light?: FakeLight; t: number; dur: number; update: (k: number) => void; done?: () => void }

export class Effects {
  /** Fake (shader-array) lights of this scene: flashes, projectiles, lamps — see fx/fakeLights.ts. */
  lights = new FakeLightSet();
  private live: Live[] = [];
  private add = new Batch(1500, true);
  private nor = new Batch(900, false);
  constructor(public scene: THREE.Scene, private camera: THREE.Camera) {
    scene.add(this.add.mesh, this.nor.mesh);
  }

  update(dt: number) {
    this.add.update(dt);
    this.nor.update(dt);
    for (let i = this.live.length - 1; i >= 0; i--) {
      const l = this.live[i];
      l.t += dt;
      const k = Math.min(1, l.t / l.dur);
      l.update(k);
      if (k >= 1) {
        this.kill(l);
        this.live.splice(i, 1);
        l.done?.();
      }
    }
  }
  clear() {
    for (const l of this.live) this.kill(l);
    this.live = [];
    this.add.list.length = this.nor.list.length = 0;
  }
  private kill(l: Live) {
    if (l.light) this.lights.remove(l.light);
    if (!l.obj) return;
    this.scene.remove(l.obj);
    // Materials are deliberately NOT disposed: dispose() releases the shader program once no
    // material uses it, so the next hit of the same kind recompiled it (100–300 ms hitches). The
    // material objects themselves are garbage-collected; the few programs stay cached.
    l.obj.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.geometry && !m.geometry.userData.shared) m.geometry.dispose();
    });
  }
  private play(obj: THREE.Object3D | null, dur: number, update: Live['update'], done?: () => void, light?: FakeLight) {
    if (obj) this.scene.add(obj);
    this.live.push({ obj, light, t: 0, dur, update, done });
    update(0);
  }
  /** A fake point light owned by an effect (removed with it). */
  private addLight(at: THREE.Vector3, color: Color, intensity: number, dist: number) {
    const l = this.lights.add(new FakeLight(color, intensity, dist));
    l.priority = 1; // short-lived hit lights beat ambient lamps for the limited slots
    l.position.copy(at);
    return l;
  }

  burst(at: THREE.Vector3, o: Burst) {
    const n = o.n ?? 10;
    const kind = o.kind ?? 'soft';
    const b = o.glow === false || (o.glow !== true && (kind === 'puff' || kind === 'drop' || kind === 'shard')) ? this.nor : this.add;
    const rng = (x: number | [number, number] | undefined, d: number) => (x === undefined ? d : typeof x === 'number' ? x : rand(x[0], x[1]));
    for (let i = 0; i < n; i++) {
      const v = new THREE.Vector3(rand(-1, 1), rand(-1, 1), rand(-1, 1)).normalize();
      if (o.dir) v.multiplyScalar(o.spread ?? 0.4).add(o.dir).normalize();
      v.multiplyScalar(rng(o.v, 3));
      v.y += o.up ?? 0;
      const r = o.r ?? 0.1;
      b.list.push({
        p: at.clone().add(new THREE.Vector3(rand(-r, r), rand(-r, r), rand(-r, r))), v, c: new THREE.Color(Array.isArray(o.c) ? pick(o.c) : (o.c ?? '#ffd98a')),
        k: o.k ?? (b === this.nor ? 1 : 1.4), a: o.a ?? 1, s: rng(o.s, 0.3), grow: o.grow ?? 0.4, t: 0, life: rng(o.life, 0.6), grav: o.grav ?? 0, drag: o.drag ?? 2, rot: rand(TAU), vr: rand(-1, 1) * (o.spin ?? 2), kind: KIND[kind], fade: o.fade ?? 0,
      });
    }
  }
  steam(at: THREE.Vector3, n = 6, s = 0.5, dir?: THREE.Vector3) {
    this.burst(at, { n, kind: 'puff', c: ['#fbf3e2', '#efe2c8'], a: 0.92, s: [s * 0.6, s * 1.2], grow: 1.9, life: [0.5, 1], v: [0.6, 1.8], up: 1.1, drag: 1.8, dir, spread: 0.5, r: s * 0.3 });
  }
  dust(at: THREE.Vector3, n = 5, s = 0.4) {
    this.burst(at, { n, kind: 'puff', c: ['#cbb08a', '#b89a70'], a: 0.8, s: [s * 0.5, s], grow: 1.8, life: [0.3, 0.6], v: [0.6, 1.8], up: 0.5, drag: 3, r: 0.2 });
  }
  /** 떠오르는 빛 알갱이: 회복, 축복, 작별 */
  motes(at: THREE.Vector3, c: Color = '#ffd98a', n = 16, r = 0.5) {
    this.burst(at, { n, kind: 'mote', c: [c, '#fff6de'], s: [0.12, 0.34], up: 1.8, r, life: [0.5, 1.1], v: 0.6 });
  }
  /** 타격 불꽃 + 먹 방울 */
  spark(at: THREE.Vector3, c: Color = '#ffd98a', big = 1) {
    this.burst(at, { n: Math.round(12 * big), kind: 'spark', c: [c, '#fff6de'], k: 2.2, s: [0.25 * big, 0.6 * big], grow: 0.3, life: [0.16, 0.38], v: [4 * big, 11 * big], drag: 4, grav: 6 });
    this.burst(at, { n: Math.round(5 * big), kind: 'drop', c: '#0b0907', s: [0.06, 0.18 * big], grow: 0.5, life: [0.2, 0.45], v: [2, 6 * big], drag: 2.5, grav: 12 });
    this.star(at, 1.5 * big, 0.16);
  }
  /** 번뜩이는 별 하나 */
  star(at: THREE.Vector3, s = 1.3, life = 0.2, c: Color = '#fff6de') {
    this.burst(at, { n: 1, kind: 'star', c, k: 2.2, s, grow: 0.2, life, v: 0, r: 0 });
  }
  /** 깨진 황동 조각: 브레이크, 부서지는 갑옷 */
  scrap(at: THREE.Vector3, n = 20, big = 1) {
    this.burst(at, { n, kind: 'shard', c: ['#d4a83a', '#6b5420', '#f2c94c'], s: [0.09, 0.26 * big], v: [3 * big, 9 * big], grav: 13, life: [0.5, 1] });
  }
  /** 속성이 터지는 순간 */
  impact(e: Element, at: THREE.Vector3, k = 1) {
    if (e === 'fire') {
      this.burst(at, { n: Math.round(20 * k), kind: 'soft', c: ['#ff7a2c', '#ffb347', '#ffd98a'], s: [0.4 * k, 1.1 * k], up: 2.2, v: [1, 4 * k], r: 0.3 * k, life: [0.3, 0.7], k: 1.7, grow: 1.4 });
      this.burst(at, { n: Math.round(6 * k), kind: 'puff', c: ['#3a2c20', '#5a4230'], a: 0.8, s: [0.4 * k, 0.9 * k], up: 1.8, v: [0.5, 2], r: 0.3, life: [0.5, 0.9], grow: 1.7 });
      this.flash(at, '#ff8a3c', 40 * k, 8, 0.4);
    } else if (e === 'frost') {
      this.burst(at, { n: Math.round(18 * k), kind: 'shard', c: ['#8fe0f5', '#d8f6ff', '#5bb8d8'], k: 1.5, s: [0.12, 0.42 * k], v: [2, 6 * k], grav: 9, life: [0.35, 0.8], glow: true });
      this.burst(at, { n: Math.round(6 * k), kind: 'puff', c: ['#dff6ff', '#b8e4f2'], a: 0.75, s: [0.4, 0.9 * k], v: [0.5, 2.2], life: [0.4, 0.8], grow: 1.6, r: 0.3 });
      this.ring(at, { r: 2.1 * k, c: '#8fe0f5', face: true, life: 0.4 });
      this.flash(at, '#8fe0f5', 25 * k, 8, 0.35);
    } else if (e === 'volt') {
      this.bolt(at.clone().add(new THREE.Vector3(rand(-0.8, 0.8), 6.5, rand(-0.8, 0.4))), at, '#ffe27a', 0.26);
      this.burst(at, { n: Math.round(16 * k), kind: 'spark', c: ['#ffe27a', '#fffbe8'], k: 2.4, s: [0.3, 0.8 * k], v: [4, 12 * k], drag: 5, life: [0.12, 0.35] });
      this.flash(at, '#ffe27a', 60 * k, 10, 0.25);
    } else if (e === 'aether') {
      this.burst(at, { n: Math.round(18 * k), kind: 'mote', c: ['#b48aff', '#e6d4ff'], s: [0.2, 0.6 * k], v: [1, 5 * k], life: [0.3, 0.8] });
      this.ring(at, { r: 2.2 * k, c: '#b48aff', face: true, life: 0.42 });
      this.flash(at, '#b48aff', 32 * k, 8, 0.35);
    }
  }

  /** 초승달 베기. yaw: 바라보는 방향, tilt: 기울기 */
  slash(at: THREE.Vector3, o: { yaw?: number; tilt?: number; size?: number; c?: Color; life?: number; rev?: boolean; arc?: number } = {}) {
    const g = new THREE.Group();
    g.position.copy(at);
    g.rotation.y = o.yaw ?? 0;
    const tilt = new THREE.Group();
    tilt.rotation.z = o.tilt ?? 0;
    const inner = new THREE.Group();
    inner.rotation.x = -Math.PI / 2 + 0.12;
    inner.scale.setScalar(o.size ?? 1.5);
    tilt.add(inner);
    g.add(tilt);
    const uK = { value: 0 }, uRev = { value: o.rev ? 1 : 0 };
    const layer = (r0: number, r1: number, col: Color, k: number, add: boolean, order: number) => {
      const m = new THREE.Mesh(crescent(r0, r1, o.arc ?? 2.7), flat(add, { uK, uC: { value: new THREE.Color(col) }, uG: { value: k }, uRev }, /* glsl */ `
        uniform float uK,uG,uRev; uniform vec3 uC;
        void main(){ float u=mix(vU.x,1.-vU.x,uRev); float head=uK*1.5; float n=vnoise(vec2(u*7.,vU.y*16.));
          float a=smoothstep(head,head-.06,u)*smoothstep(head-.95,head-.25,u+n*.25); a*=smoothstep(0.,.2,vU.y+n*.2)*smoothstep(1.,.85,vU.y-n*.1);
          a*=1.-smoothstep(.55,1.,uK+n*.2-.1); if(a<.02) discard; gl_FragColor=vec4(uC*uG,a); }`));
      m.renderOrder = order;
      m.frustumCulled = false;
      inner.add(m);
    };
    layer(0.42, 1.12, '#0b0907', 1, false, 16);
    layer(0.56, 1.06, o.c ?? '#f2c94c', 1.7, false, 17);
    layer(0.78, 1.0, '#fff6de', 2.6, true, 18);
    this.play(g, o.life ?? 0.3, (k) => (uK.value = k));
  }
  /** 바닥(기본)·허공(face)의 충격 고리 */
  ring(at: THREE.Vector3, o: { r?: number; c?: Color; life?: number; /** 두께 */ w?: number; k?: number; from?: number; /** 카메라를 향한다 */ face?: boolean } = {}) {
    const uK = { value: 0 };
    const m = new THREE.Mesh(QUAD, flat(true, { uK, uC: { value: new THREE.Color(o.c ?? '#ffd98a') }, uW: { value: o.w ?? 0.16 }, uG: { value: o.k ?? 1.8 } }, /* glsl */ `
      uniform float uK,uW,uG; uniform vec3 uC;
      void main(){ vec2 q=vU*2.-1.; float d=length(q); float w=uW*(1.-uK*.7); float n=vnoise(vec2(atan(q.y,q.x)*5.,uK*3.))*.05; float a=smoothstep(1.-w-n,1.-w*.4,d)*smoothstep(1.,1.-w*.3,d)*(1.-uK*uK); if(a<.01) discard; gl_FragColor=vec4(uC*uG,a); }`));
    m.position.copy(at);
    if (o.face) m.quaternion.copy(this.camera.quaternion);
    else m.rotation.x = -Math.PI / 2;
    m.renderOrder = 16;
    const R = o.r ?? 2;
    this.play(m, o.life ?? 0.45, (k) => {
      m.scale.setScalar(lerp(o.from ?? 0.1, 1, ease.out(k)) * R);
      uK.value = k;
    });
  }
  /** 지그재그 번개 */
  bolt(a: THREE.Vector3, b: THREE.Vector3, c = '#ffe27a', life = 0.28) {
    const g = new THREE.Group();
    const core = glowMat('#fffbe8', 3.4), side = glowMat(c, 3.4);
    const build = () => {
      for (const m of g.children) (m as THREE.Mesh).geometry.dispose();
      g.clear();
      for (let s = 0; s < 3; s++) {
        const n = 9;
        const j = 0.3 + s * 0.12;
        const pts = Array.from({ length: n + 1 }, (_, i) => a.clone().lerp(b, i / n).add(i % n ? new THREE.Vector3(rand(-j, j), rand(-j, j) * 0.5, rand(-j, j)) : new THREE.Vector3()));
        const path = new THREE.CurvePath<THREE.Vector3>();
        for (let i = 0; i < n; i++) path.add(new THREE.LineCurve3(pts[i], pts[i + 1]));
        g.add(new THREE.Mesh(new THREE.TubeGeometry(path as unknown as THREE.Curve<THREE.Vector3>, 40, s ? 0.018 : 0.045, 4), s ? side : core));
      }
    };
    let n = -1;
    this.play(g, life, (k) => {
      const i = Math.floor(k * 5);
      if (i !== n && k < 1) {
        n = i;
        build();
      }
      g.visible = Math.floor(k * 11) % 3 !== 2;
    });
  }
  /** 회로 문양(땅에 그려지는 마법진) */
  glyph(at: THREE.Vector3, o: { c?: Color; r?: number; life?: number } = {}) {
    const uK = { value: 0 };
    const m = new THREE.Mesh(QUAD, flat(true, { t: { value: circuitTex() }, uC: { value: new THREE.Color(o.c ?? '#b48aff') }, uK }, /* glsl */ `
      uniform sampler2D t; uniform vec3 uC; uniform float uK; void main(){ vec2 q=vU-.5; float an=atan(q.y,q.x)/6.2831853+.5; float a=texture2D(t,vU).r*smoothstep(uK*2.6,uK*2.6-.12,an)*(1.-smoothstep(.72,1.,uK)); if(a<.01) discard; gl_FragColor=vec4(uC*2.3,a); }`));
    m.position.copy(at);
    m.position.y += 0.07;
    m.rotation.x = -Math.PI / 2;
    m.renderOrder = 14;
    const R = o.r ?? 1.4;
    this.play(m, o.life ?? 1, (k) => {
      m.scale.setScalar(R * lerp(0.7, 1, ease.out(clamp(k * 3))));
      m.rotation.z = k * 1.6;
      uK.value = k;
    });
  }
  /** 땅의 문양에서 솟는 빛: 회복, 강화, 영입, 휴식 */
  pillar(at: THREE.Vector3, c: Color, height = 3, radius = 0.8, dur = 0.9) {
    this.glyph(at, { c, r: radius + 0.65, life: dur * 1.25 });
    this.motes(at.clone().setY(at.y + 0.5), c, Math.round(6 + height * 3), radius);
    const uK = { value: 0 };
    const m = new THREE.Mesh(TUBE, flat(true, { uC: { value: new THREE.Color(c) }, uK }, /* glsl */ `
      uniform vec3 uC; uniform float uK;
      void main(){ float s=vnoise(vec2(vU.x*30.,vU.y*1.4-uK*3.))*.7+vnoise(vec2(vU.x*70.,vU.y*2.-uK*4.))*.3; float a=smoothstep(.42,.72,s)*(1.-vU.y)*smoothstep(0.,.05,vU.y)*sin(uK*3.14159)*.5; if(a<.01) discard; gl_FragColor=vec4(uC*1.6,a); }`));
    m.position.copy(at);
    m.renderOrder = 17;
    this.play(m, dur, (k) => {
      uK.value = k;
      const r = radius * (1.1 - k * 0.35);
      m.scale.set(r, height * lerp(0.4, 1, ease.out(k)), r);
    });
  }
  /** 날아가는 빛. 도착하면 풀린다 */
  shot(a: THREE.Vector3, b: THREE.Vector3, o: { c?: Color; dur?: number; size?: number; arc?: number; kind?: Kind } = {}): Promise<void> {
    const c = o.c ?? '#b48aff';
    const m = new THREE.Mesh(ORB, glowMat(`#${new THREE.Color(c).getHexString()}`, 2.6));
    const L = this.addLight(a, c, 13, 5);
    const size = o.size ?? 0.16;
    return new Promise((resolve) => {
      this.play(m, o.dur ?? 0.35, (k) => {
        m.position.lerpVectors(a, b, k);
        m.position.y += Math.sin(k * Math.PI) * (o.arc ?? 0.4);
        m.scale.setScalar(size * (0.7 + k * 0.6));
        L.position.copy(m.position);
        this.burst(m.position, { n: 2, kind: o.kind ?? 'mote', c: [c, '#ffffff'], s: [size, size * 2.5], life: [0.15, 0.35], v: 0.5, k: 1.4 });
      }, resolve, L);
    });
  }
  /** 잠깐 번쩍이는 국소 조명 */
  flash(at: THREE.Vector3, c: Color, intensity = 30, dist = 8, dur = 0.25) {
    const l = this.addLight(at, c, intensity, dist);
    this.play(null, dur, (k) => (l.intensity = intensity * (1 - k) ** 2), undefined, l);
  }

  /** 땅에 붉은 붓으로 칠하는 공격 예고(필드의 적). 칠이 끝까지 차면 덮친다 */
  telegraph(parent: THREE.Object3D, length: number, width: number, color: Color = '#c8283a') {
    const uK = { value: 0 };
    const m = new THREE.Mesh(QUAD, flat(false, { uK, uC: { value: new THREE.Color(color) }, uS: { value: new THREE.Vector2(width, length) }, uTime: G.uTime }, /* glsl */ `
      uniform float uK,uTime; uniform vec3 uC; uniform vec2 uS;
      void main(){ vec2 m=vec2(vU.x,1.-vU.y)*uS; float n=vnoise(m*5.)*.09; float e=min(min(m.x,uS.x-m.x),min(m.y,uS.y-m.y))-n;
        float full=smoothstep(.02,-.02,m.y/uS.y-uK-(vnoise(vec2(m.x*7.,uK*4.))-.5)*.12);
        float st=smoothstep(.42,.58,abs(fract((m.x-m.y)*1.6+uTime*.6)-.5)*2.);
        float line=(1.-smoothstep(.05,.085,e)); float a=smoothstep(0.,.025,e)*max(line*.92,mix(.16+.12*st,.62,full));
        if(a<.01) discard; gl_FragColor=vec4(mix(uC*(.8+.5*full),vec3(.045,.03,.025),line),a); }`));
    Object.assign(m.material as THREE.Material, { polygonOffset: true, polygonOffsetFactor: -2 });
    m.scale.set(width / 2, length / 2, 1);
    m.rotation.x = -Math.PI / 2;
    m.position.set(0, 0.12, length / 2);
    m.renderOrder = 5;
    parent.add(m);
    return {
      set: (k: number) => void (uK.value = k),
      remove: () => void parent.remove(m),
    };
  }
}

/**
 * 모델의 증기 구멍에서 새는 김. pack: 카이의 증기 배낭, chimney: 굴뚝과 골렘, kettle: 주전자 젤리.
 * 마디의 userData.vent가 있으면 그쪽을 따른다.
 */
export class SteamVent {
  private t = rand(0.4);
  private p = new THREE.Vector3();
  constructor(public node: THREE.Object3D, private style: 'pack' | 'chimney' | 'kettle', private scale = 1) {
    this.style = (node.userData.vent as 'kettle') ?? style;
  }
  /** busy: 뛰거나 싸우는 중이면 잦아진다 */
  update(dt: number, fx: Effects, busy = false) {
    this.t -= dt;
    if (this.t > 0) return;
    this.node.getWorldPosition(this.p);
    const s = this.scale;
    if (this.style === 'pack') {
      this.t = busy ? rand(0.12, 0.2) : rand(2.4, 3.6);
      fx.burst(this.p, { n: 1, kind: 'puff', c: ['#fbf3e2', '#efe2c8'], a: 0.85, s: busy ? [0.12, 0.2] : [0.07, 0.11], grow: 2.2, life: [0.5, 0.9], v: 0.3, up: 0.95, r: 0.03, drag: 1.2 });
    } else if (this.style === 'kettle') {
      this.t = busy ? 0.35 : rand(0.9, 1.4);
      fx.burst(this.p, { n: 2, kind: 'puff', c: '#fbf3e2', a: 0.85, s: [0.1 * s, 0.2 * s], grow: 2.2, life: [0.5, 0.9], v: 0.25, up: 0.9 * s, r: 0.02 });
    } else {
      this.t = busy ? 0.12 : rand(0.28, 0.42);
      fx.burst(this.p, { n: 1, kind: 'puff', c: ['#e9dcc4', '#cbbda6', '#8f867c'], a: 0.9, s: [0.3 * s, 0.5 * s], grow: 2.4, life: [1.1, 1.7], v: 0.3 * s, up: 1.6 * s, r: 0.05 * s, drag: 0.7 });
    }
  }
}

let _circ: THREE.Texture | undefined;
function circuitTex() {
  if (_circ) return _circ;
  const c = document.createElement('canvas');
  c.width = c.height = 512;
  const x = c.getContext('2d')!;
  x.translate(256, 256);
  x.strokeStyle = x.fillStyle = '#fff';
  const circle = (r: number, w: number, cx = 0, cy = 0) => {
    x.lineWidth = w;
    x.beginPath();
    x.arc(cx, cy, r, 0, TAU);
    x.stroke();
  };
  circle(240, 6);
  circle(222, 2);
  circle(150, 4);
  circle(62, 5);
  for (let i = 0; i < 48; i++) {
    x.save();
    x.rotate((i / 48) * TAU);
    x.fillRect(-1.5, 222, 3, i % 4 ? 8 : 16);
    x.restore();
  }
  // 직각으로 꺾이는 회로선
  for (let i = 0; i < 12; i++) {
    const side = i % 2 ? 18 : -18;
    x.save();
    x.rotate((i / 12) * TAU);
    x.lineWidth = i % 3 ? 3 : 6;
    x.beginPath();
    x.moveTo(0, 62);
    x.lineTo(0, 96);
    x.lineTo(side, 114);
    x.lineTo(side, i % 3 ? 150 : 214);
    x.stroke();
    x.beginPath();
    x.arc(side, i % 3 ? 156 : 214, 6, 0, TAU);
    x.fill();
    x.restore();
  }
  for (const s of [0, Math.PI / 4]) {
    x.save();
    x.rotate(s);
    x.lineWidth = 3;
    x.strokeRect(-106, -106, 212, 212);
    x.restore();
  }
  _circ = new THREE.CanvasTexture(c);
  _circ.anisotropy = 4;
  return _circ;
}
