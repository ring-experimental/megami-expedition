import * as THREE from 'three';
import { G, NOISE } from './ink';

/** 장면의 빛과 하늘. 지역(data/zones)과 전투 무대가 이름으로 고른다 */
export type LookKey = 'dawn' | 'noon' | 'dusk' | 'night' | 'storm' | 'works' | 'tower' | 'belfry';
type Look = {
  top: string; hor: string; fog: string; fogSun: string; sun: string; amb: string; gnd: string;
  /** 해가 있는 쪽. 그림자도 이 방향을 따른다 */ dir: [number, number, number]; fogD: number; /** 구름 그림자 */ cloud: number; tex: string;
  /** 하늘 그림의 밝기 */ dim?: number; /** 떠다니는 입자의 색 */ motes: string[];
};
const LOOK: Record<LookKey, Look> = {
  dawn: { top: '#4f78b0', hor: '#f0c48a', fog: '#cdb79c', fogSun: '#ffd79a', sun: '#ffdca4', amb: '#7d86b0', gnd: '#5c4c44', dir: [0.62, 0.5, 0.42], fogD: 0.0062, cloud: 0.45, tex: 'sky_dawn', motes: ['#ffe6b0', '#fff6de'] },
  noon: { top: '#5d97d8', hor: '#e8e2c4', fog: '#cfd6d0', fogSun: '#fff0cc', sun: '#fff0d2', amb: '#90a3c4', gnd: '#6b6350', dir: [0.35, 0.86, 0.3], fogD: 0.0048, cloud: 0.3, tex: 'sky_noon', motes: ['#ffe6b0', '#fff6de'] },
  dusk: { top: '#6a88b0', hor: '#f2b872', fog: '#cda67e', fogSun: '#ffd08a', sun: '#ffd092', amb: '#857f9e', gnd: '#5e4a3c', dir: [0.6, 0.46, 0.5], fogD: 0.0068, cloud: 0.3, tex: 'sky_dawn', motes: ['#ffd9a8', '#fff6de'] },
  night: { top: '#141a2e', hor: '#3c3550', fog: '#2a2633', fogSun: '#4a4058', sun: '#8f9bd0', amb: '#3c4468', gnd: '#2a2230', dir: [-0.4, 0.7, 0.3], fogD: 0.007, cloud: 0, tex: 'sky_storm', dim: 0.45, motes: ['#ffcf7a', '#8a90a8'] },
  storm: { top: '#2a3448', hor: '#d8b46a', fog: '#6a5a4a', fogSun: '#e0b265', sun: '#ffce86', amb: '#5b6485', gnd: '#4a3a30', dir: [-0.55, 0.42, 0.6], fogD: 0.008, cloud: 0, tex: 'sky_storm', motes: ['#ffce86', '#8a90a8'] },
  works: { top: '#4a4f58', hor: '#b9a07a', fog: '#857a6c', fogSun: '#cfb68c', sun: '#f2d6a8', amb: '#6c6e82', gnd: '#423a34', dir: [0.42, 0.56, 0.5], fogD: 0.0098, cloud: 0, tex: 'sky_storm', dim: 0.85, motes: ['#e8d0a0', '#b8a890'] },
  tower: { top: '#1a1612', hor: '#4a3a28', fog: '#2a2422', fogSun: '#6a5030', sun: '#ffe0b4', amb: '#5e6280', gnd: '#3e3026', dir: [0.3, 0.84, 0.42], fogD: 0.0115, cloud: 0, tex: 'sky_storm', dim: 0.3, motes: ['#ffd9a8', '#8a90a8'] },
  belfry: { top: '#7ba6d0', hor: '#d8b46a', fog: '#6e5c46', fogSun: '#e8c484', sun: '#ffe2b0', amb: '#7a7f98', gnd: '#4e3f32', dir: [0.35, 0.86, 0.3], fogD: 0.0085, cloud: 0, tex: 'sky_noon', dim: 0.9, motes: ['#ffd9a8', '#fff6de'] },
};

const loader = new THREE.TextureLoader();
const cache = new Map<string, THREE.Texture>();
/** 아직 받는 중인 파일이 있는지, 그것을 기다리는 쪽 */
let busy = false;
const waiting: (() => void)[] = [];
THREE.DefaultLoadingManager.onStart = () => void (busy = true);
THREE.DefaultLoadingManager.onLoad = () => {
  busy = false;
  for (const done of waiting.splice(0)) done();
};
/** 부탁해 둔 그림을 모두 받을 때까지 기다린다 */
export const texturesReady = () => new Promise<void>((done) => (busy ? void waiting.push(done) : done()));
/** 장면에 쓰는 그림 (public/art/scene) */
export function artTex(name: string, o: { repeat?: boolean; mirror?: boolean; srgb?: boolean } = {}) {
  const key = name + JSON.stringify(o);
  const hit = cache.get(key);
  if (hit) return hit;
  const t = loader.load(`./art/scene/${name}.webp`);
  t.colorSpace = o.srgb === false ? THREE.NoColorSpace : THREE.SRGBColorSpace;
  if (o.repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  if (o.mirror) t.wrapS = THREE.MirroredRepeatWrapping;
  t.anisotropy = 8;
  cache.set(key, t);
  return t;
}

const _r = new THREE.Vector3();
/** 장면의 하늘과 해. 하늘은 그린 파노라마를 거울 반복으로 감은 돔이고, 해는 그림자를 드리우는 단 하나의 조명이다 */
export class Sky {
  mesh: THREE.Mesh;
  /** 잉크 재질은 해의 색과 방향을 G에서 읽고, 이 조명에서는 그림자만 쓴다 */
  sun = new THREE.DirectionalLight('#ffffff', 1);
  look!: Look;
  key!: LookKey;
  private u = {
    t: { value: null as THREE.Texture | null }, uTop: { value: new THREE.Color() }, uHor: { value: new THREE.Color() }, uDim: { value: 1 }, uRidge: { value: 0 },
    uFogCol: G.uFogCol, uTime: G.uTime, uSun: G.uSun, uSunCol: G.uSunCol,
  };
  /** half: 그림자를 드리우는 땅의 반폭(m) */
  constructor(scene: THREE.Scene, k: LookKey, private half = 30) {
    this.mesh = new THREE.Mesh(
      new THREE.SphereGeometry(700, 48, 32),
      new THREE.ShaderMaterial({
        side: THREE.BackSide, depthWrite: false, uniforms: this.u,
        vertexShader: `varying vec3 vD; void main(){ vD=position; vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.); gl_Position=p.xyww; }`,
        fragmentShader: /* glsl */ `
          varying vec3 vD; uniform sampler2D t; uniform float uTime,uDim,uRidge; uniform vec3 uTop,uHor,uFogCol,uSun,uSunCol;
          ${NOISE}
          void main(){ vec3 d=normalize(vD);
            float el=asin(clamp(d.y,-1.,1.)); float az=atan(d.x,-d.z)/6.2831853+.5;
            vec2 uv=vec2(az*2.+.5+uTime*.0006, (el+.06)/1.02);
            vec3 c=mix(texture2D(t,vec2(uv.x,clamp(uv.y,.02,.985))).rgb, mix(uHor,uTop,smoothstep(0.,.75,d.y)), smoothstep(.62,1.,uv.y));
            c=mix(uFogCol,c*uDim,smoothstep(-.02,.13,d.y)*.85+.15*step(0.,d.y));
            if(uRidge>.5){ // 높은 곳에서 내려다보는 먼 능선 세 겹
              vec2 r=normalize(d.xz+1e-5); float fw=fwidth(d.y)+1e-5;
              for(int i=0;i<3;i++){ float k=float(i);
                float y=.012-.05*k+(vfbm(r*(5.+k*2.)+k*9.)-.5)*(.07+.03*k), e=d.y-y;
                vec3 rc=mix(uFogCol*(1.12-.2*k),uHor*uDim,.3-.12*k)*(1.-smoothstep(0.,.12,-e)*.25);
                c=mix(c,rc,smoothstep(fw,-fw,e)); c=mix(c,rc*.55,(1.-smoothstep(fw,fw*2.5,abs(e)))*(.35+.2*k)); }
            }
            float s=max(dot(d,normalize(uSun*vec3(1.,.55,1.))),0.); c+=uSunCol*(pow(s,24.)*.22+pow(s,400.)*.5)*uDim;
            gl_FragColor=vec4(c,1.); }`,
      }),
    );
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = -10;
    const s = this.sun.shadow;
    s.camera.left = s.camera.bottom = -half;
    s.camera.right = s.camera.top = half;
    s.camera.near = 1;
    s.camera.far = 160;
    s.bias = -0.0006;
    s.normalBias = 0.05;
    s.radius = 1.4;
    this.sun.castShadow = true;
    scene.add(this.mesh, this.sun, this.sun.target);
    this.set(k);
  }
  shadowSize(px: number) {
    const s = this.sun.shadow;
    if (s.mapSize.x === px) return;
    s.mapSize.set(px, px);
    s.map?.dispose();
    s.map = null; // 다음에 그림자를 그릴 때 새 크기로 만든다
  }
  /** 그림자가 덮을 자리를 옮긴다. 화소 몇 칸 단위로 움직여 가장자리가 떨리지 않는다 */
  focus(p: THREE.Vector3) {
    const snap = ((this.half * 2) / this.sun.shadow.mapSize.x) * 4;
    this.sun.target.position.set(Math.round(p.x / snap) * snap, 0, Math.round(p.z / snap) * snap);
    this.sun.position.copy(this.sun.target.position).addScaledVector(_r.set(...this.look.dir).normalize(), 80);
    this.sun.target.updateMatrixWorld();
  }
  /** ridge: 지평선이 드러나는 높은 무대(종루)에서 먼 능선을 그린다 */
  set(k: LookKey, ridge = false) {
    this.u.uRidge.value = ridge ? 1 : 0;
    const L = (this.look = LOOK[k]);
    this.key = k;
    this.u.t.value = artTex(L.tex, { mirror: true });
    this.u.uTop.value.set(L.top);
    this.u.uHor.value.set(L.hor);
    this.u.uDim.value = L.dim ?? 1;
  }
  /** 이 하늘의 빛과 안개를 모든 잉크 재질이 함께 쓰는 유니폼에 옮긴다. 한 번에 한 장면만 그리므로 그리기 직전에 부른다(Game.draw) */
  apply() {
    const L = this.look;
    G.uFogCol.value.set(L.fog);
    G.uFogSun.value.set(L.fogSun);
    G.uSunCol.value.set(L.sun);
    G.uAmb.value.set(L.amb);
    G.uGnd.value.set(L.gnd);
    G.uFogD.value = L.fogD;
    G.uCloud.value = L.cloud;
    G.uSun.value.set(...L.dir).normalize();
  }
}
/** 게임을 시작하기 전에 하늘 그림을 모두 받아 둔다 */
export const skyTextures = () => [...new Set(Object.values(LOOK).map((l) => l.tex))].map((t) => artTex(t, { mirror: true }));
