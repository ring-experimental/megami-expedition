/**
 * 인물 모델. public/heroes의 GLB는 tools/heroes가 설정화를 보고 만든다(뼈대 포함, docs/ASSETS.md).
 * 재질 하나에 그림 세 장을 쓴다: 색(알파는 금속도), 그늘·해칭·발광, 표정 여덟 칸.
 */
import * as THREE from 'three';
import { G, inkMat, type InkMat, type Patina } from './ink';
import { loadGltf } from './load';

export type Spring = {
  nodes: string[]; tip: number; kind: 'skirt' | 'tail' | 'hair'; stiff: number; drag: number; grav: number; wind?: number; r: number; hit?: string[];
  /** 만든 모양이 곧 늘어진 모양인 것: 어미 뼈가 기운 만큼 세상의 아래로 되돌아가는 정도(0~1)와 최대각 */ hang?: number; lim?: number;
  /** 치마 기둥의 방위 (정면 0, 왼쪽 +) */ ang?: number; /** 쉬는 모양에서 한 마디가 벗어날 수 있는 각 (없으면 제한 없음) */ bend?: number;
};
export type HeroInfo = {
  height: number; dims: { hip: number; spine: number; neck: number; shX: number; shY: number; shZ: number; arm: number; legX: number; leg: number };
  /** 발목 높이 */ foot: number; /** 얼굴 그림이 덮는 상자 */ face?: number[]; /** 얼굴 가운데 높이 */ faceY: number; springs: Spring[]; quant: number;
  /** 카이의 다리를 1로 본 다리의 굵기 */ legR?: number;
  /** 몸을 어림하는 캡슐: 관절, 거기서 본 점, 관절, 점, 굵기 */ caps?: Record<string, [string, number[], string, number[], number]>;
  /** 팔을 따라 반쯤 도는 뼈: 관절, 묶는 자세에서 팔이 벌어진 각, 따르는 정도 */ helpers?: Record<string, [string, number, number]>;
  /** 따로 움직이는 조각의 자리와 방향(세 축) */ nodes?: Record<string, { p: number[]; m: number[] }>;
};
type Tex = { map: THREE.Texture; aux: THREE.Texture; face: THREE.Texture | null };
export type HeroModel = { info: HeroInfo; body: THREE.SkinnedMesh; /** 눈꺼풀·눈·눈썹 (표정 변형이 달렸다) */ face?: THREE.SkinnedMesh; /** 벗었다 입었다 하는 조각 */ extra: Record<string, THREE.SkinnedMesh>; tex: Tex; bones: { name: string; parent: string | null; m: THREE.Matrix4 }[] };
/** 뼈대 없는 물건 (검, 지팡이). 지팡이의 톱니처럼 따로 움직이는 조각은 나눠 담겨 있다 */
type Prop = { info: HeroInfo; parts: THREE.Mesh[]; tex: Tex };
const lib = new Map<string, HeroModel>(), props = new Map<string, Prop>();
export const HEROES = ['kai', 'kai_sword', 'lyra', 'lyra_staff', 'tick', 'bail', 'knight', 'knight_axe', 'wisp', 'marta', 'poppy', 'keeper', 'tortoise', 'slime', 'beetle', 'carillon', 'moth', 'golem', 'toad', 'pippe'] as const;

const _c = new THREE.Vector3(), _p = new THREE.Vector3(), _q = new THREE.Vector3(), _m = new THREE.Matrix4();
/** 멀리서 그릴 성긴 면. 정점은 함께 쓴다 */
const lods = new WeakMap<THREE.BufferGeometry, THREE.BufferGeometry>();
/** 면 가운데 keep이 참인 것만 남긴 사본(성긴 면도 함께). p는 면의 한가운데이고, 정점은 원본과 함께 쓴다 */
export function pare(g: THREE.BufferGeometry, keep: (p: THREE.Vector3) => boolean): THREE.BufferGeometry {
  const o = new THREE.BufferGeometry(), at = g.attributes.position, ix = g.index!, left: number[] = [], far = lods.get(g);
  for (const k of Object.keys(g.attributes)) o.setAttribute(k, g.attributes[k]);
  for (let i = 0; i < ix.count; i += 3) {
    const t = [ix.getX(i), ix.getX(i + 1), ix.getX(i + 2)];
    _q.set(0, 0, 0);
    for (const v of t) _q.add(_p.fromBufferAttribute(at, v));
    if (keep(_q.divideScalar(3))) left.push(...t);
  }
  o.setIndex(left);
  if (far) lods.set(o, pare(far, keep));
  return o;
}
/**
 * 화면에 작게 보이는 인물은 성긴 면으로 그린다. 얼굴이 크게 잡히면 언제나 촘촘하다.
 * 렌즈가 몸에 닿으면 망점으로 비운다. 몸속을 지나는 동안 외곽선의 안쪽이 화면을 덮지 않게 한다
 */
export class Detail {
  private static live = new Set<Detail>();
  private list: { m: THREE.Mesh; near: THREE.BufferGeometry; far: THREE.BufferGeometry }[] = [];
  private far = false;
  private veils = new Set<THREE.IUniform<number>>();
  /** 쉬는 자세의 몸이 차는 상자와 그 기준. 손에 든 것은 치지 않는다 */
  private box = new THREE.Box3();
  private at?: THREE.Object3D;
  constructor(private root: THREE.Object3D, private height: number) {}
  /** 몸을 먼저, 손에 드는 것은 그다음에 더한다 */
  add(o: THREE.Object3D) {
    const body = !this.at;
    this.at ??= o;
    o.updateWorldMatrix(true, true);
    const inv = _m.copy(o.matrixWorld).invert(), b = new THREE.Box3();
    o.traverse((m) => {
      if (!(m instanceof THREE.Mesh)) return;
      const far = lods.get(m.geometry), v = (m.material as THREE.ShaderMaterial).uniforms?.uVeil;
      if (far) this.list.push({ m, near: m.geometry, far });
      if (v) this.veils.add(v);
      if (!body) return;
      if (!m.geometry.boundingBox) m.geometry.computeBoundingBox();
      this.box.union(b.copy((m as THREE.SkinnedMesh).boundingBox ?? m.geometry.boundingBox!).applyMatrix4(m.matrixWorld).applyMatrix4(inv));
    });
  }
  /** 다음에 그릴 때 다시 고른다 */
  mark() {
    Detail.live.add(this);
  }
  /** 카메라가 정해진 뒤, 그리기 바로 전에 (game.ts의 draw) */
  static pick(cam: THREE.PerspectiveCamera) {
    const c = cam.getWorldPosition(_c), K = G.uRes.value.y / (2 * Math.tan((cam.fov * Math.PI) / 360));
    for (const d of Detail.live) {
      d.at!.updateWorldMatrix(true, false);
      // 렌즈와 몸 사이 (m)
      const at = d.at!.matrixWorld, gap = d.box.distanceToPoint(_q.copy(c).applyMatrix4(_m.copy(at).invert())) * at.getMaxScaleOnAxis();
      for (const v of d.veils) v.value = 1 - THREE.MathUtils.smoothstep(gap, 0.1, 0.45);
      const p = _p.setFromMatrixPosition(d.root.matrixWorld), H = d.height * d.root.matrixWorld.getMaxScaleOnAxis();
      const dy = c.y - Math.min(Math.max(c.y, p.y), p.y + H);
      // 화면에 보이는 키(화소). 경계에서 오락가락하지 않게 지금 상태에 조금 더 머문다
      const far = (H * K) / Math.max(0.1, Math.hypot(c.x - p.x, dy, c.z - p.z)) < (d.far ? 680 : 600);
      if (far === d.far) continue;
      d.far = far;
      for (const x of d.list) x.m.geometry = far ? x.far : x.near;
    }
    Detail.live.clear();
  }
}

export async function loadHeroes(renderer: THREE.WebGLRenderer, step: () => void) {
  await Promise.all(HEROES.map(async (id) => {
    const { scene } = await loadGltf(`./heroes/${id}.glb`);
    scene.updateMatrixWorld(true);
    let body!: THREE.Mesh, face: THREE.SkinnedMesh | undefined;
    const parts: THREE.Mesh[] = [], far: Record<string, THREE.BufferGeometry> = {};
    scene.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      const g = o.geometry as THREE.BufferGeometry;
      g.setAttribute('aON', g.attributes._on);
      g.deleteAttribute('_on');
      // 이름이 같은 뼈가 있으면 로더가 이름을 바꾼다. 원래 이름으로 되돌린다
      o.name = o.userData.name ?? o.name;
      const [n, lv] = o.name.split('__');
      if (lv) far[n] = g;
      else if (o.name === 'face') face = o as THREE.SkinnedMesh;
      else parts.push(o);
    });
    for (const o of parts) if (far[o.name]) lods.set(o.geometry, far[o.name]);
    body = parts.find((o) => o.name === 'body') ?? parts[0];
    const m = body.material as THREE.MeshStandardMaterial, info = scene.userData as HeroInfo;
    const tex: Tex = { map: m.map!, aux: m.aoMap!, face: m.emissiveMap };
    for (const t of [tex.map, tex.aux, tex.face]) if (t) {
      t.anisotropy = 8;
      renderer.initTexture(t);
    }
    if (body instanceof THREE.SkinnedMesh)
      lib.set(id, { info, body, face, tex, extra: Object.fromEntries(parts.filter((o) => o !== body).map((o) => [o.name, o as THREE.SkinnedMesh])), bones: body.skeleton.bones.map((b) => ({ name: b.name, parent: b.parent instanceof THREE.Bone ? b.parent.name : null, m: b.matrixWorld.clone() })) });
    else props.set(id, { info, parts, tex });
    step();
  }));
}
export function heroModel(id: string) {
  const h = lib.get(id);
  if (!h) throw new Error(`인물 모델이 없습니다: ${id}`);
  return h;
}
export function heroMat(h: { info: HeroInfo; tex: Tex }, line = 2.4, patina?: Patina): InkMat {
  return inkMat({ map: h.tex.map, plain: true, mat: [1, 0, 0.8], dens: 34, line, patina, hero: { aux: h.tex.aux, face: h.tex.face, box: h.info.face, ps: h.info.quant } });
}
/** 물건 하나를 재질과 함께 만든다. nodes는 이름으로 찾는 조각들 */
export function heroProp(id: string, line = 2.4, patina?: Patina) {
  const h = props.get(id);
  if (!h) throw new Error(`물건 모델이 없습니다: ${id}`);
  const mat = heroMat(h, line, patina), g = new THREE.Group(), nodes: Record<string, THREE.Group> = {};
  for (const p of h.parts) {
    const n = (nodes[p.name] = new THREE.Group()), at = h.info.nodes?.[p.name];
    if (at) {
      n.position.fromArray(at.p);
      const [x, y, z] = [0, 3, 6].map((i) => new THREE.Vector3().fromArray(at.m, i));
      n.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
    }
    const s = new THREE.Mesh(p.geometry, mat.body), l = new THREE.Mesh(p.geometry, mat.line);
    s.scale.setScalar(h.info.quant);
    l.scale.setScalar(h.info.quant);
    s.castShadow = s.receiveShadow = true;
    l.name = 'line';
    n.add(s, l);
    g.add(n);
  }
  return { g, mat, nodes };
}
