/** 전투 무대. 싸움이 난 자리에 맞춰 하나씩 보인다. 시작할 때 모두 만들어 두므로 전투에 들어갈 때 멈추지 않는다. */
import * as THREE from 'three';
import { getProp } from '../core/assets';
import { roomMesh, tuft } from '../field/terrain';
import type { Effects } from '../fx/effects';
import { FakeLight } from '../fx/fakeLights';
import { C, Geo, inkInstances, type Spot } from '../gfx/geo';
import { G, SHADE, glowMat } from '../gfx/ink';
import { mix, model, part, partNames, scatter } from '../gfx/models';
import { artTex } from '../gfx/sky';
import { TAU, fbm, mulberry, noise2, smooth } from '../gfx/util';
import { brassMat, crystalGeo, crystalMat, farTower, propMat, type CrystalKind } from '../models/props';

/** 평원, 결정 숲, 잿빛 굴뚝, 탑의 기관실, 탑 꼭대기의 종루 */
export type StageId = 'plain' | 'crystal' | 'works' | 'engine' | 'belfry';
const IDS: StageId[] = ['plain', 'crystal', 'works', 'engine', 'belfry'];

const hgt = (x: number, z: number) => {
  const r = Math.hypot(x, z);
  return smooth(13, 30, r) * (fbm(x * 0.06 + 5, z * 0.06 + 3) - 0.4) * 5 + smooth(30, 70, r) * (4 + 15 * noise2(x * 0.05 + 30, z * 0.05 + 12));
};
/** 전투 카메라가 서거나 지나가는 자리. 나무와 바위를 두지 않는다 */
const onCamera = (x: number, z: number) => (z > 2 && Math.hypot(x, z) < 31) || (Math.abs(z) < 7 && Math.abs(x) < 15);
/** 품질 단계마다 심는 풀 포기 */
const TUFTS = [1700, 3400, 5600];
/** 결정은 색마다 생김새가 다르다 */
const SHAPE = { aether: [2, 4], frost: [3], amber: [5] } as const;

export class Stage {
  root = new THREE.Group();
  cur: StageId = 'plain';
  private sets = new Map<StageId, THREE.Group>();
  private lights = new Map<StageId, FakeLight[]>();
  private spin: { o: THREE.Object3D; v: number }[] = [];
  private grass: THREE.InstancedBufferGeometry[] = [];
  /** 굴뚝 끝 */
  private vents: THREE.Vector3[] = [];
  private t = 0;
  private ventT = 0;

  constructor(private fx: Effects) {
    this.root.name = 'stage';
  }
  /** 모든 무대를 만든다. 모델을 다 받은 뒤에 한 번 부른다 */
  build() {
    this.sets.set('plain', this.plain(false)).set('crystal', this.plain(true)).set('works', this.works()).set('engine', this.engine()).set('belfry', this.belfry());
    for (const s of this.sets.values()) this.root.add(s);
    this.show('plain');
  }
  show(id: StageId) {
    this.cur = id;
    for (const [k, s] of this.sets) s.visible = k === id;
    for (const [k, ls] of this.lights) for (const l of ls) {
      this.fx.lights.remove(l);
      if (k === id) this.fx.lights.add(l);
    }
  }
  /** 셰이더를 미리 만들 때 한꺼번에 켠다 */
  showAll() {
    for (const s of this.sets.values()) s.visible = true;
  }
  static readonly IDS = IDS;

  update(dt: number, motes: string[]) {
    const { fx, cur } = this;
    for (const g of this.grass) g.instanceCount = TUFTS[G.uQ.value];
    for (const s of this.spin) s.o.rotation.z += dt * s.v;
    this.t -= dt;
    if (this.t < 0) {
      this.t = 0.14;
      const a = Math.random() * TAU, d = 2 + Math.random() * 11;
      fx.burst(new THREE.Vector3(Math.cos(a) * d, 0.2 + Math.random() * 2.6, Math.sin(a) * d), { n: 1, kind: 'mote', c: cur === 'crystal' ? ['#c3adff', '#9ae0f0'] : motes, s: [0.05, 0.13], v: 0.3, up: 0.18, life: [2, 4], drag: 0.2, fade: 0.35, k: 1.1 });
    }
    if (cur !== 'works') return;
    this.ventT -= dt;
    if (this.ventT < 0) {
      this.ventT = 0.3;
      for (const v of this.vents) fx.burst(v, { n: 1, kind: 'puff', c: ['#d9cfc0', '#b9ada0', '#8f867c'], a: 0.9, s: [1.1, 1.7], grow: 3, life: [3, 4.4], v: 0.4, up: 1.6, r: 0.3, drag: 0.4 });
    }
  }

  // ───────── 땅과 풀 ─────────
  private floorGeo?: THREE.BufferGeometry;
  /** 바닥 원판과 언덕. 가운데에 낡은 문양을 그려 넣는다. grass·dirt는 무늬에 곱하는 색 */
  private floor(cry: number, grass = '#ffffff', dirt = '#ffffff', ash = 0) {
    if (!this.floorGeo) {
      const rings = 46, seg = 84, pos: number[] = [0, 0, 0], idx: number[] = [];
      for (let i = 1; i <= rings; i++) {
        const r = (i / rings) ** 1.7 * 82;
        for (let j = 0; j < seg; j++) {
          const a = (j / seg) * TAU, x = Math.cos(a) * r, z = Math.sin(a) * r;
          pos.push(x, hgt(x, z), z);
        }
      }
      for (let j = 0; j < seg; j++) idx.push(0, 1 + ((j + 1) % seg), 1 + j);
      for (let i = 0; i < rings - 1; i++) for (let j = 0; j < seg; j++) {
        const a = 1 + i * seg + j, b = 1 + i * seg + ((j + 1) % seg);
        idx.push(a, b, a + seg, b, b + seg, a + seg);
      }
      this.floorGeo = new THREE.BufferGeometry();
      this.floorGeo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      this.floorGeo.setIndex(idx);
      this.floorGeo.computeVertexNormals();
    }
    const m = new THREE.ShaderMaterial({
      lights: true,
      uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...G, tG: { value: artTex('tex_grass', { repeat: true }) }, tD: { value: artTex('tex_dirt', { repeat: true }) }, tF: { value: artTex('dec_floor') }, uCry: { value: cry }, uTG: { value: new THREE.Color(grass) }, uTD: { value: new THREE.Color(dirt) }, uAsh: { value: ash } },
      vertexShader: /* glsl */ `varying vec3 vP; varying vec3 vN;
        #include <common>
        #include <shadowmap_pars_vertex>
        void main(){ vec4 worldPosition=modelMatrix*vec4(position,1.); vP=worldPosition.xyz; vN=normal; vec3 transformedNormal=normalize(normalMatrix*normal); vec4 mvPosition=viewMatrix*worldPosition; gl_Position=projectionMatrix*mvPosition;
        #include <shadowmap_vertex>
        }`,
      fragmentShader: /* glsl */ `varying vec3 vP; varying vec3 vN; uniform sampler2D tG,tD,tF; uniform float uCry,uAsh; uniform vec3 uTG,uTD;
        #include <common>
        #include <packing>
        #include <lights_pars_begin>
        #include <shadowmap_pars_fragment>
        #include <shadowmask_pars_fragment>
        ${SHADE}
        void main(){ vec3 N=normalize(vN); vec3 V=normalize(cameraPosition-vP); vec2 p=vP.xz; float r=length(p);
          vec3 g=texture2D(tG,p*.105).rgb; float big=vnoise(p*.05+4.); g*=mix(vec3(.96,1.,.86),vec3(1.32,1.18,.72),smoothstep(.35,.7,big))*1.12*uTG;
          vec3 d=texture2D(tD,p*.12).rgb*vec3(1.16,1.1,1.02)*uTD;
          g=mix(g,vec3(dot(g,vec3(.35,.5,.15))),uAsh); d=mix(d,vec3(dot(d,vec3(.4,.45,.15))),uAsh);
          float e=(vnoise(p*1.1)-.5)*2.6+(vnoise(p*3.7)-.5)*.9;
          float pm=1.-smoothstep(9.2,9.9,r+e);
          vec3 b=mix(g,d,pm); float ed=smoothstep(10.4,9.9,r+e)*(1.-smoothstep(9.8,9.2,r+e)); b*=1.-ed*.35;
          b=mix(b,vec3(.52,.48,.74)*(dot(b,vec3(.33))*1.5+.12),uCry*.62*(1.-smoothstep(16.,34.,r)*.6));
          vec4 f=texture2D(tF,p/14.4+.5); float in1=step(r,7.15); float wear=smoothstep(.16,.42,vfbm(p*.8+2.)+.1*(1.-r/7.));
          b=mix(b,f.rgb*1.12*mix(vec3(1.),uTD,.5),f.a*in1*wear*.95);
          float hz=mix(.55,.3,in1*wear);
          float sh=getShadowMask()*cloudShade(vP);
          vec3 c=inkShade(b,N,V,vP,vP,vec4(0.,0.,hz,0.),sh,2.1);
          gl_FragColor=vec4(inkFog(c,vP,cameraPosition),1.); }`,
    });
    const mesh = new THREE.Mesh(this.floorGeo, m);
    mesh.receiveShadow = true;
    return mesh;
  }
  private tufts(cry: number, tint = '#ffffff', ash = 0, thin = 0) {
    const N = TUFTS[2], { g, r } = tuft(), o = new Float32Array(N * 4), y = new Float32Array(N);
    for (let i = 0; i < N; i++) {
      const a = r() * TAU, d = 9.6 + r() ** 1.5 * 26, x = Math.cos(a) * d, z = Math.sin(a) * d;
      const den = noise2(x * 0.18 + 9, z * 0.18 + 2);
      o.set([x, z, r() * TAU, (0.75 + r() * 0.75) * (den > 0.36 ? 1 : 0.35) * (d < 11 ? 0.7 : 1.1) * (r() < thin ? 0 : 1)], i * 4);
      y[i] = hgt(x, z);
    }
    g.setAttribute('iO', new THREE.InstancedBufferAttribute(o, 4));
    g.setAttribute('iY', new THREE.InstancedBufferAttribute(y, 1));
    g.instanceCount = N;
    this.grass.push(g);
    const m = new THREE.ShaderMaterial({
      side: THREE.DoubleSide,
      uniforms: { ...G, tG: { value: artTex('tex_grass', { repeat: true }) }, uCry: { value: cry }, uTG: { value: new THREE.Color(tint) }, uAsh: { value: ash } },
      vertexShader: /* glsl */ `attribute vec4 iO; attribute float iY; uniform float uTime,uWind; varying vec3 vP; varying float vT; varying vec2 vW; varying float vR;
        void main(){ float s=iO.w; float c=cos(iO.z),sn=sin(iO.z); vec3 p=position; p.xz=mat2(c,sn,-sn,c)*p.xz; p*=s; float y=position.y/.42; vT=y; vR=fract(iO.z*3.7);
          float sw=(sin(uTime*1.1+iO.x*.3)*.5+.3)*.16*uWind+sin(uTime*2.6+iO.x*1.7+iO.y)*.03; p.x+=sw*y*y*s; p.z+=sw*.5*y*y*s;
          vec4 w=modelMatrix*vec4(p+vec3(iO.x,iY-.02,iO.y),1.); vP=w.xyz; vW=iO.xy; gl_Position=projectionMatrix*viewMatrix*w; }`,
      fragmentShader: /* glsl */ `varying vec3 vP; varying float vT; varying vec2 vW; varying float vR; uniform sampler2D tG; uniform float uCry,uAsh; uniform vec3 uTG; ${SHADE}
        void main(){ vec3 g=texture2D(tG,vW*.105).rgb*uTG; float big=vnoise(vW*.05+4.); g*=mix(vec3(.96,1.,.86),vec3(1.32,1.18,.72),smoothstep(.35,.7,big))*1.12; g=mix(g,vec3(dot(g,vec3(.35,.5,.15))),uAsh);
          vec3 b=g*mix(.62,1.5,vT)*mix(vec3(1.),vec3(1.18,1.08,.72),step(.72,vR)*vT); b=mix(b,vec3(.55,.5,.8)*dot(b,vec3(.5)),uCry*.7);
          float sh=cloudShade(vP); vec3 c=b*mix(mix(uGnd,uAmb,.75),uSunCol,sh); float bk=pow(max(dot(normalize(vP-cameraPosition),uSun),0.),3.); c+=b*uSunCol*bk*vT*.8;
          c+=fakeLights(b,vec3(0.,1.,0.),vP); gl_FragColor=vec4(inkFog(c,vP,cameraPosition),1.); }`,
    });
    const mesh = new THREE.Mesh(g, m);
    mesh.frustumCulled = false;
    return mesh;
  }
  /** 무대를 두르는 자리 n곳. 서로 gap만큼 떨어지고 카메라 앞은 비운다 */
  private around(seed: number) {
    const r = mulberry(seed);
    return (n: number, a: number, b: number, gap: number) => {
      const xf: Spot[] = [];
      for (let t = 0; t < 900 && xf.length < n; t++) {
        const an = r() * TAU, d = a + r() * (b - a), x = Math.cos(an) * d, z = Math.sin(an) * d;
        if (onCamera(x, z) || xf.some((o) => Math.hypot(o.p[0] - x, o.p[2] - z) < gap)) continue;
        xf.push({ p: [x, hgt(x, z) - 0.12, z], ry: r() * TAU, s: 0.8 + r() * 0.8 });
      }
      return xf;
    };
  }
  private glow(x: number, y: number, z: number, c: string, reach: number, k: number) {
    const l = new FakeLight(c, (k / 0.6) ** 2, reach / 1.1);
    l.position.set(x, y, z);
    return l;
  }

  // ───────── 무대 ─────────
  private plain(cry: boolean) {
    const root = new THREE.Group(), ring = this.around(cry ? 31 : 12);
    root.add(this.floor(cry ? 1 : 0), this.tufts(cry ? 1 : 0));
    if (cry) {
      const grow = (kind: CrystalKind, xf: Spot[]) => SHAPE[kind].forEach((n, k, all) => root.add(inkInstances(crystalGeo(n, kind), crystalMat(), xf.filter((_, i) => i % all.length === k))));
      grow('aether', ring(16, 13, 40, 4));
      grow('frost', ring(9, 14, 36, 5));
      grow('amber', ring(5, 14, 34, 5));
      this.lights.set('crystal', [this.glow(-9, 2.6, -9, '#9a7bff', 14, 1), this.glow(10, 2.6, -8, '#7fd6e8', 12, 0.8)]);
    } else {
      const trees = [...ring(8, 17, 36, 6), ...ring(9, 18, 44, 6)];
      ['tree_a', 'tree_b', 'tree_c'].forEach((id, k, all) => root.add(scatter(id, partNames(id), trees.filter((_, i) => i % all.length === k))));
      root.add(scatter('watch', ['a'], [{ p: [-15, hgt(-15, -13) - 0.8, -13], ry: 0.5, s: 1.3 }]), scatter('watch', ['b'], [{ p: [19, hgt(19, -9) - 1, -9], ry: -0.8, s: 1.1, rx: -0.2 }]));
      root.add(scatter('pipes', ['a'], [{ p: [16, hgt(16, -20), -20], ry: 0.3, s: 0.8 }, { p: [-22, hgt(-22, -3), -3], ry: 1.7, s: 0.7 }]));
    }
    root.add(mix('rocks', partNames('rocks'), [...ring(12, 13, 34, 4), ...ring(9, 13, 34, 4)]));
    // 멀리 선 시계탑
    const tw = farTower();
    tw.position.set(cry ? -44 : -26, -3, -72);
    tw.rotation.y = 0.32;
    root.add(tw);
    return root;
  }
  /** 잿빛 굴뚝: 재가 쌓인 마당을 굴뚝과 배관이 둘러싼다 */
  private works() {
    const root = new THREE.Group(), ring = this.around(47);
    root.add(this.floor(0, '#d6cbbd', '#b0a69c', 0.86), this.tufts(0, '#d6cbbd', 0.7, 0.75));
    const put = (name: string, x: number, z: number, ry = 0, s = 1, kind = 0) => {
      const o = getProp(name, kind);
      o.position.set(x, hgt(x, z) - 0.05, z);
      o.rotation.y = ry;
      o.scale.multiplyScalar(s);
      root.add(o);
      return o;
    };
    for (const [x, z, s] of [[-15, -21, 1], [9, -25, 1.15], [27, -15, 0.95], [-31, -9, 1.05], [-4, -41, 1.3], [34, 9, 1]] as const) {
      const o = put('prop_chimney', x, z, x * 0.3, s);
      this.vents.push(o.position.clone().setY(o.position.y + 18.4 * s));
    }
    root.add(scatter('pipes', ['a'], [{ p: [17.5, hgt(17.5, -12), -12], ry: -0.7, s: 0.9 }, { p: [-20, hgt(-20, -13), -13], ry: 0.8, s: 0.85 }]));
    for (const [x, z, ry] of [[-11.5, -11.5, 0.5], [12.5, -14.5, -0.35], [-17, 1, 1.4]] as const) put('prop_pipe', x, z, ry);
    for (const [n, x, z, ry] of [['prop_crate', -8.4, -13.2, 0.4], ['prop_barrel', -6.9, -12.6, 0], ['prop_barrel', 8.6, -12.2, 0], ['prop_crate', 10.2, -11.6, -0.3], ['prop_barrel', 17.5, 0.6, 0]] as const) put(n, x, z, ry);
    for (const s of [-1, 1]) put('prop_lamp', s * 9.4, -8.8);
    root.add(mix('rocks', partNames('rocks'), ring(9, 15, 34, 5)));
    this.lights.set('works', [-1, 1].map((s) => this.glow(s * 9.4, 3.3, -8.8, '#ffb060', 11, 1.2)));
    return root;
  }
  /** 큰 톱니 */
  private cog(x: number, y: number, z: number, r: number, n: number, c: string, v: number) {
    const w = new Geo().gear(r, n, 0.5, { c, m: 0.9, t: true }, 0.62, 0.13).box(r * 1.5, 0.34, 0.3, { c, m: 0.9, t: true }).box(0.34, r * 1.5, 0.3, { c, m: 0.9, t: true }).cyl(r * 0.2, r * 0.2, 0.7, { c: C.brassHi, m: 1, r: [Math.PI / 2, 0, 0] }, 20).mesh(brassMat());
    w.position.set(x, y, z);
    this.spin.push({ o: w, v });
    return w;
  }
  /** 탑의 기관실: 벽돌을 두른 둥근 방, 벽에서 도는 큰 톱니와 배관 */
  private engine() {
    const root = new THREE.Group();
    root.add(roomMesh({ x: 0, z: 0, r: 20 }, { grass: '#ffffff', dirt: '#ffffff', stone: '#8e8a84', trim: '#a87f30' }, [7.2, 12.4]));
    // 벽을 따라 도는 톱니. a는 뒷벽 가운데에서 잰 각
    for (const [a, y, r, n, c, v] of [[-0.37, 6.2, 5, 26, C.brass, 0.1], [0.08, 9.9, 3.4, 18, C.copper, -0.144], [0.47, 5.8, 4.3, 22, C.brassDk, 0.118], [-0.78, 10.6, 2.9, 16, C.brassDk, -0.17]] as const) {
      const w = this.cog(Math.sin(a) * 18.9, y, -Math.cos(a) * 18.9, r, n, c, v);
      w.rotation.y = -a;
      root.add(w);
    }
    root.add(scatter('pipes', ['c'], [{ p: [14.6, 0, -12.2], ry: -0.9 }, { p: [-17.6, 0, -6.6], ry: 1.2 }, { p: [17.9, 0, -3.4], ry: -1.5 }]));
    const put = (name: string, x: number, z: number, ry = 0) => {
      const o = getProp(name);
      o.position.set(x, 0.05, z);
      o.rotation.y = ry;
      root.add(o);
    };
    for (const [n, x, z, ry] of [['prop_crate', -11.4, -11.4, 0.5], ['prop_barrel', -9.7, -12.2, 0], ['prop_barrel', 11.2, -11.2, 0], ['prop_pipe', 2.4, -15.6, 0]] as const) put(n, x, z, ry);
    for (const s of [-1, 1]) put('prop_lamp', s * 9.2, -9.4);
    this.lights.set('engine', [-1, 1].map((s) => this.glow(s * 9.2, 3.3, -9.4, '#ffb657', 13, 1.25)));
    return root;
  }
  private belfry() {
    const root = new THREE.Group();
    // 둥근 탑의 꼭대기. 인물이 서는 높이가 0이라 돌바닥은 문양보다 살짝 낮춘다
    const top = model('belfry', ['wall', 'top']);
    top.position.y = -0.04;
    root.add(top);
    const R = 6.8;
    const fl = new THREE.Mesh(
      new THREE.CircleGeometry(R, 72).rotateX(-Math.PI / 2),
      new THREE.ShaderMaterial({
        lights: true,
        uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...G, tF: { value: artTex('dec_belfry') } },
        vertexShader: /* glsl */ `varying vec3 vP;
          #include <common>
          #include <shadowmap_pars_vertex>
          void main(){ vec4 worldPosition=modelMatrix*vec4(position,1.); vP=worldPosition.xyz; vec3 transformedNormal=normalize(normalMatrix*normal); vec4 mvPosition=viewMatrix*worldPosition; gl_Position=projectionMatrix*mvPosition;
          #include <shadowmap_vertex>
          }`,
        fragmentShader: /* glsl */ `varying vec3 vP; uniform sampler2D tF;
          #include <common>
          #include <packing>
          #include <lights_pars_begin>
          #include <shadowmap_pars_fragment>
          #include <shadowmask_pars_fragment>
          ${SHADE}
          void main(){ vec3 V=normalize(cameraPosition-vP); vec4 f=texture2D(tF,vP.xz/${(R * 2.01).toFixed(2)}+.5); if(f.a<.5) discard;
            float sh=getShadowMask(); vec3 c=inkShade(f.rgb*1.35,vec3(0.,1.,0.),V,vP,vP,vec4(.35,0.,.4,0.),sh,1.7); gl_FragColor=vec4(inkFog(c,vP,cameraPosition),1.); }`,
      }),
    );
    fl.receiveShadow = true;
    root.add(fl);
    // 종틀: 흉벽에 박힌 돌기둥 위로 통나무를 걸쳤다. 카메라가 서는 앞쪽은 비운다
    const pillar: Spot[] = [];
    for (const s of [-1, 1]) pillar.push({ p: [s * 7.9, 0, -9.3], ry: s * 0.6 }, { p: [s * 11.9, 0, 2.4], ry: s * 1.4, s: [1, 1.14, 1] }, { p: [s * 12, 0, -3.4], ry: s * 1.1, s: [1, 0.5, 1] });
    pillar.push({ p: [0.6, 0, -12.1], ry: 0.2, s: [1, 0.62, 1] });
    root.add(scatter('belfry', ['pillar_wall', 'pillar_top'], pillar));
    root.add(scatter('belfry', ['beam_a'], [{ p: [0, 7.85, -9.4], rz: 0.012 }]));
    root.add(scatter('belfry', ['beam_b'], [-1, 1].map((s) => ({ p: [s * 9.9, 8.9, -3.4], ry: s * -1.24 }) as Spot)));
    // 끊어진 종의 사슬
    const b = new Geo();
    for (const [x, z, n] of [[-4.6, -9.4, 9], [4.9, -9.4, 13], [-9.7, -3.2, 7]] as const) for (let i = 0; i < n; i++) b.tor(0.15, 0.045, { c: C.iron, m: 0.8, p: [x + Math.sin(i * 0.5) * 0.03, (z < -9 ? 7.5 : 8.55) - i * 0.24, z], r: [0, i % 2 ? Math.PI / 2 : 0, 0], s: [0.75, 1.15, 1] }, TAU, 12);
    for (const [x, y, z, r, n, c, v] of [[-9.2, 4.6, -11.2, 4.2, 22, C.brass, 0.072], [-3.6, 8.2, -12, 2.6, 16, C.copper, -0.116], [9.6, 5.4, -11.4, 3.7, 20, C.brassDk, -0.084], [5.2, 9.2, -12.3, 2.2, 14, C.brass, 0.141]] as const) root.add(this.cog(x, y, z, r, n, c, v));
    // 아래로 멀리 보이는 언덕
    const hills = new Geo(), r = mulberry(8);
    for (let i = 0; i < 26; i++) {
      const a = (i / 26) * TAU + r() * 0.2, d = 95 + r() * 90;
      hills.ball(26 + r() * 26, { c: ['#6a7348', '#5d6844', '#756f4c'][i % 3], h: 0.6, p: [Math.cos(a) * d, -52 - r() * 10, Math.sin(a) * d], s: [1.5, 0.55, 1.2] }, 16);
    }
    root.add(hills.mesh(propMat(), { shadow: false, line: false }));
    // 대들보에 매단 등
    for (const s of [-1, 1]) {
      const l = model('rest', ['lantern']);
      l.add(new THREE.Mesh(part('rest', 'glow').geo, glowMat('#ffb657', 1.9)));
      l.scale.setScalar(2.1);
      l.position.set(s * 9.45, 4.5, -4.9);
      root.add(l);
      b.cyl(0.03, 0.03, 4.2, { c: C.iron, m: 0.6, p: [s * 9.45, 6.55, -4.9] }, 6);
    }
    root.add(b.mesh(propMat()));
    this.lights.set('belfry', [-1, 1].map((s) => this.glow(s * 9.1, 3.6, -4.6, '#ffb657', 11, 1.2)));
    return root;
  }
}
