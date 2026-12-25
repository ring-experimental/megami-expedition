/**
 * 필드 소품. 모양은 public/models의 조각에서 꺼내 쓴다. 이름은 원본의 props.glb와 같아서(prop_lamp 등) 지역 데이터는 그대로다.
 * 방향과 크기는 지역 데이터의 충돌 원에 맞춘다. 움직이는 조각에는 이름을 붙여 둔다(lid, lantern).
 */
import * as THREE from 'three';
import { C, Geo, inkMesh } from '../gfx/geo';
import { G, glowMat, inkMat, type InkMat } from '../gfx/ink';
import { metalTex, model, part, partNames } from '../gfx/models';
import { artTex } from '../gfx/sky';
import { TAU, clamp } from '../gfx/util';
import { Pippe } from './pippe';

/** 게임에서 만드는 소품의 공용 재질(한 번만 만든다) */
let _pm: InkMat | undefined;
export const propMat = () => (_pm ??= inkMat({ dens: 6, line: 2.2 }));
/** 결정. 주인공을 가리면 비워 보인다 */
let _cm: InkMat | undefined;
export const crystalMat = () => (_cm ??= inkMat({ dens: 6, line: 2.2, see: true }));
/** 낡은 황동. 큰 톱니와 쉼표 등에 쓴다 */
let _bm: InkMat | undefined;
export const brassMat = () => (_bm ??= inkMat({ dens: 6, line: 2.2, tri: metalTex(), triS: 0.42, triK: 0.85, triM: true }));

// ───────── 빛나는 조각 ─────────
const LAMP = '#ffb657', REST = '#ffe2a0', OFF = '#5a5048';
let _lamp: THREE.ShaderMaterial | undefined, _rest: THREE.ShaderMaterial | undefined;
const lampGlow = () => (_lamp ??= glowMat(LAMP, 2.38));
const restGlow = () => (_rest ??= glowMat(REST, 2.2));
/** 이야기에 따라 켜지는 등: 이 등만의 재질을 붙이고, 켜고 끄는 함수를 돌려준다 */
export function ownGlow(o: THREE.Object3D) {
  const m = o.getObjectByName('glow') as THREE.Mesh, mat = glowMat(LAMP, 2.38);
  m.material = mat;
  return (on: boolean) => {
    mat.uniforms.uC.value.set(on ? LAMP : OFF);
    mat.uniforms.uK.value = on ? 2.38 : 0.08;
  };
}
const glowPart = (id: string, mat: THREE.Material) => {
  const g = new THREE.Mesh(part(id, 'glow').geo, mat);
  g.name = 'glow';
  return g;
};

function lamp() {
  const g = model('lamp', ['body']);
  g.add(glowPart('lamp', lampGlow()));
  return g;
}

/** 쉼표 등(휴식 지점): 돌을 두른 자리에 4분쉼표 모양의 등대를 세우고 등을 건다 */
let _restGeo: THREE.BufferGeometry | undefined;
function rest() {
  _restGeo ??= new Geo()
    .poly([[-0.28, 2.5], [0.2, 1.82], [-0.06, 1.42], [0.3, 0.92], [0.02, 0.98], [-0.16, 0.8], [-0.06, 0.44], [0.12, 0.1], [-0.3, 0.3], [-0.4, 0.86], [-0.2, 1.12], [0.0, 1.14], [-0.36, 1.6], [-0.14, 1.96], [-0.46, 2.34]], 0.16, { c: '#b98a3c', m: 0.85, t: true }, 0.03)
    .tube([[-0.36, 2.44, 0], [-0.46, 2.66, 0], [-0.2, 2.84, 0], [0.16, 2.8, 0], [0.27, 2.68, 0]], 0.03, { c: C.iron, m: 0.7 }, 18)
    .build();
  const g = new THREE.Group(), lan = model('rest', ['lantern']);
  lan.name = 'lantern';
  lan.add(glowPart('rest', restGlow()));
  lan.position.set(0.27, 2.69, 0);
  g.add(model('rest', ['pit']), inkMesh(_restGeo, brassMat()), lan);
  return g;
}

function chest() {
  const g = new THREE.Group(), lid = new THREE.Group();
  // 뚜껑의 원점은 뒤쪽 경첩이다
  lid.name = 'lid';
  lid.position.set(0, 0.462, -0.275);
  lid.add(model('chest', ['lid']));
  g.add(model('chest', ['base']), lid);
  return g;
}

// ───────── 결정 ─────────
/** 결정 무리. 모양은 다섯 가지(높이 2.8m)이고 색은 뿌리에서 끝으로 갈수록 밝아진다 */
const CRY = { aether: ['#6f54cc', '#bda8ff'], frost: ['#4593ba', '#a6e6f5'], amber: ['#b0702a', '#ffd07a'] } as const;
export type CrystalKind = keyof typeof CRY;
const cryGeo = new Map<string, THREE.BufferGeometry>();
export function crystalGeo(shape: 1 | 2 | 3 | 4 | 5, kind: CrystalKind = 'aether') {
  const key = shape + kind, hit = cryGeo.get(key);
  if (hit) return hit;
  const { geo } = part('crystals', `c${shape}`), src = geo.attributes;
  const g = new THREE.BufferGeometry().setIndex(geo.index);
  for (const k of ['position', 'normal', 'aON']) g.setAttribute(k, src[k]);
  const n = src.position.count, col = new Float32Array(n * 3), mat = new Float32Array(n * 4);
  const lo = new THREE.Color(CRY[kind][0]), hi = new THREE.Color(CRY[kind][1]), c = new THREE.Color();
  for (let i = 0; i < n; i++) {
    const t = clamp(src.position.getY(i) / 2.5);
    // 면마다 밝기를 조금씩 달리해 깎인 느낌을 낸다
    const f = 0.9 + 0.2 * Math.abs(Math.sin(src.normal.getX(i) * 7 + src.normal.getY(i) * 3 + src.normal.getZ(i) * 11));
    c.lerpColors(lo, hi, t).multiplyScalar(f).toArray(col, i * 3);
    mat.set([0.35, 0.26 + 0.16 * t, 0.6, 0], i * 4);
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.setAttribute('aMat', new THREE.BufferAttribute(mat, 4));
  g.computeBoundingSphere();
  cryGeo.set(key, g);
  return g;
}
const crystal = (shape: 1 | 2 | 3 | 4 | 5, kind: CrystalKind = 'aether') => inkMesh(crystalGeo(shape, kind), crystalMat());

// ───────── 자연과 잡동사니 ─────────
/** 자리의 배율과 방향을 고친 한 벌 */
const at = (o: THREE.Object3D, s: number, ry = 0, x = 0, y = 0, z = 0) => {
  const g = new THREE.Group();
  o.scale.multiplyScalar(s);
  o.rotation.y += ry;
  o.position.set(x, y, z);
  g.add(o);
  return g;
};
const tree = (id: string) => model(id, partNames(id));
/** 덤불: 나무의 잎 판(판마다 삼각형 둘)을 몇 장에 한 장씩 골라, 땅에 붙은 둥근 더미로 옮겨 심는다 */
const bushGeo = new Map<string, THREE.BufferGeometry>();
function bush(id: string, w: number, h: number, every = 3) {
  const p = part(id, 'leaf');
  let g = bushGeo.get(id);
  if (!g) {
    g = p.geo.clone();
    const pos = g.attributes.position as THREE.BufferAttribute, ix = p.geo.index!, keep: number[] = [];
    const box = new THREE.Box3().setFromBufferAttribute(pos), mid = box.getCenter(new THREE.Vector3()), half = box.getSize(new THREE.Vector3()).multiplyScalar(0.5);
    const c = new THREE.Vector3(), v = new THREE.Vector3();
    for (let q = 0; q < ix.count / 6; q += every) {
      const ids = [0, 1, 2, 3, 4, 5].map((k) => ix.getX(q * 6 + k)), card = [...new Set(ids)];
      c.set(0, 0, 0);
      for (const i of card) c.addScaledVector(v.fromBufferAttribute(pos, i), 1 / card.length);
      const t = (c.y - box.min.y) / (half.y * 2), r = w * (1.2 - 0.6 * t);
      for (const i of card) {
        v.fromBufferAttribute(pos, i).sub(c).multiplyScalar(0.4);
        pos.setXYZ(i, v.x + ((c.x - mid.x) / half.x) * r, v.y + 0.04 + t * h, v.z + ((c.z - mid.z) / half.z) * r);
      }
      keep.push(...ids);
    }
    g.setIndex(keep);
    g.computeBoundingSphere();
    bushGeo.set(id, g);
  }
  return new THREE.Group().add(inkMesh(g, p.mat, { line: false, depth: p.depth }));
}
/** 큰 상자 위에 작은 상자. 윗면이 1m라 데이터에서 y=1로 쌓은 상자가 그 위에 얹힌다 */
function crate() {
  const g = new THREE.Group();
  g.add(at(model('crates', ['crate_a']), 0.98, 0.06), at(model('crates', ['crate_b']), 0.72, -0.22, -0.04, 0.51, 0.02));
  return g;
}
/** 침목에 걸친 증기 배관 (X 방향 6m) */
function pipe() {
  const g = new THREE.Group();
  g.add(at(model('pipes', ['b']), 1.04));
  for (const x of [-1.9, 1.9]) g.add(at(model('pipes', ['sleeper']), 0.5, Math.PI / 2, x));
  return g;
}

/** 이름마다 생김새 여러 가지. 흩뿌리는 것은 번갈아 심고, 데이터가 자리를 정한 것은 순서대로 고른다 */
const KINDS: Record<string, (() => THREE.Object3D)[]> = {
  prop_lamp: [lamp],
  prop_rest: [rest],
  prop_chest: [chest],
  prop_crate: [crate],
  prop_barrel: [() => model('crates', ['barrel'])],
  prop_fence: [() => at(model('wood', ['fence_post', 'fence_rail']), 0.86)],
  prop_signpost: [() => model('wood', ['sign_post', 'sign_board'])],
  prop_pipe: [pipe],
  prop_crystal: [() => crystal(1), () => crystal(2), () => crystal(4), () => crystal(3, 'frost'), () => crystal(5, 'amber')],
  prop_rock_a: [1, 3, 5].map((n) => () => at(model('rocks', [`r${n}`]), 1.9)),
  prop_rock_b: [2, 4, 6].map((n) => () => at(model('rocks', [`r${n}`]), 1.5)),
  prop_tree: [() => tree('tree_a'), () => tree('tree_b')],
  prop_tree_b: [() => tree('tree_c'), () => tree('tree_b')],
  prop_bush: [() => bush('tree_a', 0.72, 0.8), () => bush('tree_c', 0.6, 0.62, 2)],
  prop_clocktower: [() => new ClockTower().root],
  prop_organ: [() => new Pippe().root],
};
export const PROP_NAMES = Object.keys(KINDS);
export const hasProp = (name: string) => name in KINDS;
export const propKinds = (name: string) => KINDS[name]?.length ?? 0;
export const makeProp = (name: string, kind = 0) => KINDS[name][kind % KINDS[name].length]();

/** wall: 벽의 반너비·반깊이·높이. all: 처마와 간판까지 덮는 상자의 가운데 z, 반너비, 반깊이 (m) */
export interface Hollow { wall: [number, number, number]; all: [number, number, number] }
/** 뒤로 물러난 렌즈가 속으로 들어갈 수 있는 큰 소품. 필드가 그동안 걷어 내서 벽이 시야를 막지 않게 한다 */
export const HOLLOW: Record<string, Hollow | undefined> = {
  prop_clocktower: { wall: [6.8, 6.8, 40], all: [0, 7.2, 7.2] },
  prop_house: { wall: [3.4, 2.65, 6.5], all: [0.5, 3.7, 3.45] },
  prop_locomotive: { wall: [7, 1.45, 4.6], all: [0, 7.4, 1.7] },
  prop_chimney: { wall: [1.6, 1.6, 18], all: [0, 2.2, 2.2] },
};

// ───────── 시계탑 ─────────
/** 문자판 그림. 가까운 탑과 전투 무대의 먼 탑이 함께 쓴다 */
let _fm: THREE.ShaderMaterial | undefined;
const faceMat = () => (_fm ??= new THREE.ShaderMaterial({
  uniforms: { t: { value: artTex('dec_clock') }, uK: { value: 0.3 }, uSun: G.uSun, uSunCol: G.uSunCol, uAmb: G.uAmb, uFogCol: G.uFogCol, uFogD: G.uFogD },
  transparent: true,
  vertexShader: `varying vec2 vU; varying vec3 vN; varying vec3 vP; void main(){ vU=uv; vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`,
  fragmentShader: `varying vec2 vU; varying vec3 vN; varying vec3 vP; uniform sampler2D t; uniform float uK,uFogD; uniform vec3 uSun,uSunCol,uAmb,uFogCol; void main(){ vec4 c=texture2D(t,vU); if(c.a<.3) discard; vec3 o=c.rgb*mix(uAmb,uSunCol,smoothstep(0.,.1,dot(normalize(vN),uSun)))+c.rgb*vec3(1.,.8,.45)*uK; float f=1.-exp(-pow(distance(vP,cameraPosition)*uFogD,1.45)); gl_FragColor=vec4(mix(o,uFogCol,f*.55),1.); }`,
}));
/** 문자판 가운데의 높이와 문이 선 자리(탑 가운데에서 앞으로) */
export const FACE = 27.7, DOOR = 5.35;
function hands() {
  const hour = new THREE.Group(), minute = new THREE.Group(), pm = propMat();
  hour.position.set(0, FACE, 5.72);
  minute.position.set(0, FACE, 5.82);
  hour.add(new Geo().poly([[-0.16, -0.5], [0.16, -0.5], [0.24, 1.2], [0.42, 1.6], [0, 2.5], [-0.42, 1.6], [-0.24, 1.2]], 0.12, { c: C.ink }).mesh(pm, { shadow: false }));
  minute.add(new Geo().poly([[-0.12, -0.8], [0.12, -0.8], [0.14, 2.6], [0.28, 2.9], [0, 3.8], [-0.28, 2.9], [-0.14, 2.6]], 0.12, { c: C.ink }).cyl(0.3, 0.3, 0.24, { c: C.brassHi, m: 1, r: [Math.PI / 2, 0, 0] }, 16).mesh(pm, { shadow: false }));
  const time = (h: number, m: number) => {
    minute.rotation.z = (-m / 60) * TAU;
    hour.rotation.z = (-(h % 12) / 12 - m / 720) * TAU;
  };
  time(11, 47);
  return { hour, minute, time };
}
/** 돌벽·지붕·문자판까지의 탑. 정문은 +Z. far면 멀리서 안 보이는 창살과 비계를 뺀다 */
function towerShell(far = false) {
  const g = model('tower', partNames('tower').filter((n) => !n.startsWith('door') && !(far && /^(bars|iron)/.test(n))), { shadow: !far });
  g.add(new Geo().cyl(0.16, 0.22, 3.4, { c: C.brass, m: 1, p: [0, 49.4, 0] }, 8).ball(0.5, { c: C.brassHi, m: 1, p: [0, 48.6, 0] }, 14).poly([[0, 0.4], [2.2, 0], [0, -0.4], [0.4, 0]], 0.1, { c: C.brassHi, m: 1, p: [0.1, 50.5, 0] }).mesh(propMat(), { shadow: !far }));
  for (let i = 0; i < 4; i++) {
    const f = new THREE.Group();
    f.rotation.y = (i * Math.PI) / 2;
    const d = new THREE.Mesh(new THREE.PlaneGeometry(8.4, 8.4), faceMat());
    d.position.set(0, FACE, 5.42);
    f.add(d, new Geo().tor(4.15, 0.24, { c: C.brass, m: 1, p: [0, FACE, 5.36] }, TAU, 60).mesh(propMat(), { shadow: !far }));
    g.add(f);
  }
  return g;
}
/** 전투 무대 너머로 보이는 탑 */
export function farTower() {
  const g = towerShell(true), h = hands();
  g.add(h.hour, h.minute);
  return g;
}

export class ClockTower {
  root = new THREE.Group();
  private hands = hands();
  /** 정문의 정숙 봉인 */
  private seal: THREE.Mesh;
  private sealMat: THREE.ShaderMaterial;
  private doorL = new THREE.Group();
  private doorR = new THREE.Group();
  private gears: THREE.Object3D[] = [];
  /** 봉인이 풀린 뒤로는 톱니와 바늘이 돈다 */
  open = false;
  private breaking = -1;
  private clock = 0;
  constructor() {
    this.root.userData.tower = this;
    this.root.add(towerShell(), this.hands.hour, this.hands.minute);
    // 모서리를 타고 오르는 구리 배관
    for (const [px, pz, ry] of [[-3.95, 4.95, 0], [3.95, -4.95, Math.PI]]) {
      const p = model('pipes', ['c']);
      p.position.set(px, 5.2, pz);
      p.rotation.y = ry;
      this.root.add(p);
    }
    // 톱니
    for (const [gx, gy, gz, r, n, c] of [[-4.75, 24.7, 5.75, 1.9, 16, C.brass], [-2.7, 23.3, 5.62, 1.0, 10, C.copper], [4.95, 25.1, 5.75, 1.6, 14, C.brassDk], [-5.75, 26.2, 2.4, 2.1, 16, C.brass], [5.75, 25.4, 2.2, 1.8, 14, C.brassDk]] as const) {
      const w = new THREE.Group();
      w.position.set(gx, gy, gz);
      if (gz < 5) w.rotation.y = Math.PI / 2;
      const s = new Geo().gear(r, n, 0.36, { c, m: 0.95, t: true }, 0.5).box(r * 1.7, 0.2, 0.2, { c, m: 0.95, t: true }).box(0.2, r * 1.7, 0.2, { c, m: 0.95, t: true }).cyl(r * 0.18, r * 0.18, 0.5, { c: C.brassHi, m: 1, r: [Math.PI / 2, 0, 0] }, 14).mesh(brassMat());
      w.add(s);
      this.root.add(w);
      this.gears.push(s);
    }
    // 문: 아치 안쪽에 틀을 세우고 양쪽 경첩에 문짝을 단다
    const frame = model('tower', ['door_frame']);
    frame.position.z = DOOR;
    this.doorL.position.set(-1.204, 0, DOOR);
    this.doorR.position.set(1.204, 0, DOOR);
    this.doorL.add(model('tower', ['door_l']));
    this.doorR.add(model('tower', ['door_r']));
    this.root.add(frame, this.doorL, this.doorR);
    // 정숙 봉인
    this.sealMat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide,
      uniforms: { uTime: G.uTime, uK: { value: 1 }, uGo: { value: 0 } },
      vertexShader: `varying vec2 vU; void main(){ vU=uv*2.-1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
      fragmentShader: `varying vec2 vU; uniform float uTime,uK,uGo; float h(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5); }
        void main(){ float d=length(vU); float a=atan(vU.y,vU.x); float s=0.;
          s+=smoothstep(.02,.0,abs(d-.92)); s+=smoothstep(.014,.0,abs(d-.8)); s+=smoothstep(.018,.0,abs(d-.46));
          float r=a+uTime*.12; float n=abs(fract(r/6.2831853*12.)-.5)*2.; s+=step(.9,n)*step(.46,d)*step(d,.8);
          float r2=a-uTime*.2; float t=abs(fract(r2/6.2831853*36.)-.5)*2.; s+=step(.6,t)*step(.83,d)*step(d,.89);
          vec2 q=abs(vU); s+=smoothstep(.02,.0,abs(q.x+q.y-.44))*step(d,.46); s+=smoothstep(.018,.0,abs(vU.x))*step(d,.36)*step(.1,d); s+=smoothstep(.1,.08,d);
          float ash=h(floor(vU*46.)); float gone=smoothstep(ash*.8,ash*.8+.2,uGo*1.2-(1.-d)*.2);
          float al=clamp(s,0.,1.)*uK*(1.-gone); vec3 c=mix(vec3(.62,.66,.74)*1.6,vec3(1.,.55,.2)*2.4,smoothstep(0.,.3,uGo)*(1.-gone)); if(al<.02) discard; gl_FragColor=vec4(c,al*.9); }`,
    });
    this.seal = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 4.4), this.sealMat);
    this.seal.position.set(0, 2.7, 7.0);
    this.seal.renderOrder = 8;
    this.root.add(this.seal);
  }
  /** 봉인이 풀렸는지에 맞춘다. show면 봉인이 재처럼 흩어지고 문이 열리는 모습을 보여 준다 */
  setOpen(open: boolean, show = false) {
    this.open = open;
    this.breaking = open && show ? 0 : -1;
    this.pose(open && !show ? 1 : 0);
  }
  private pose(k: number) {
    this.sealMat.uniforms.uGo.value = clamp(k / 0.6);
    this.seal.visible = k < 0.6;
    const d = clamp((k - 0.4) / 0.6), e = d * d * (3 - 2 * d);
    this.doorL.rotation.y = -1.5 * e;
    this.doorR.rotation.y = 1.5 * e;
  }
  /** 봉인 문양의 진하기. 탑을 걷어 낼 때 함께 옅어진다 */
  veil(k: number) {
    this.sealMat.uniforms.uK.value = k;
  }
  /** 봉인의 빛 0..1 */
  get sealLight() {
    return this.open ? (this.breaking < 0 ? 0 : 1 - this.breaking) : 1;
  }
  update(dt: number) {
    if (this.breaking >= 0) {
      this.breaking += dt / 3;
      this.pose(Math.min(1, this.breaking));
      if (this.breaking >= 1) this.breaking = -1;
    }
    if (!this.open) return;
    this.clock += dt;
    this.gears.forEach((g, i) => (g.rotation.z += dt * (i % 2 ? -0.5 : 0.35)));
    // 멈췄던 11시 47분에서 이어 간다
    const m = 47 + Math.floor(this.clock) / 6;
    this.hands.time(11 + Math.floor(m / 60), m % 60);
  }
}
