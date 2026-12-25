/**
 * 원본의 GLB(그림 없는 PBR 단색 재질)를 새 그림체로 옮겨 칠한다. 짝이 되는 새 모델이 없는 것들이 이 길로 들어온다.
 * 재질마다 나뉘어 있던 조각을 마디 하나에 한 덩어리로 합치고, 재질의 이름을 보고 색·금속·발광을 정점 속성에 적는다.
 * 마디의 이름은 그대로라 뼈대 동작(anim/rig.ts)과 자리 표시(steam_point 등)는 변함없이 쓸 수 있다.
 */
import * as THREE from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { C } from './geo';
import type { InkMat } from './ink';
import { layTiles } from './tiles';

/** 새 모델과 나란히 섰을 때 같은 재료로 보이게 바꿔 칠하는 색 */
const PALETTE: Record<string, string> = {
  brass: C.brass, brass_dark: C.brassDk, copper: C.copper, iron: C.iron, steel: C.steel, black: C.ink, leather: C.leather, cloth_cream: C.cream,
  stone: C.stone, stone_dark: '#756a58', wood: C.wood, patina: C.patina, glass: '#9fc3c8', twn_loco: '#383a41', twn_black_iron: '#3a393f', twn_iron: '#46423f',
};
/** 빛나는 정도. 이름의 앞부분으로 찾는다 */
const GLOW: [string, number][] = [['glow_twn_window', 0.42], ['glow_', 0.8], ['jelly_', 0.3], ['glass', 0.12]];

const _c = new THREE.Color();
/** 조각 하나의 정점 속성을 잉크 재질이 읽는 꼴로 적는다 */
function paint(src: THREE.BufferGeometry, m: THREE.MeshStandardMaterial, tiles: boolean) {
  const g = new THREE.BufferGeometry(), n = src.attributes.position.count, a = src.attributes;
  const copy = (k: string, size: number, arr: Float32Array | Uint16Array) => {
    if (!a[k]) return;
    for (let i = 0; i < n; i++) for (let c = 0; c < size; c++) arr[i * size + c] = a[k].getComponent(i, c);
    g.setAttribute(k, new THREE.BufferAttribute(arr, size));
  };
  copy('position', 3, new Float32Array(n * 3));
  copy('normal', 3, new Float32Array(n * 3));
  copy('skinIndex', 4, new Uint16Array(n * 4));
  copy('skinWeight', 4, new Float32Array(n * 4));
  g.setIndex(src.index ? Array.from(src.index.array) : Array.from({ length: n }, (_, i) => i));
  const name = m.name, metal = m.metalness >= 0.3 ? 0.9 : 0, glow = GLOW.find(([k]) => name.startsWith(k))?.[1] ?? 0;
  _c.copy(m.color);
  if (PALETTE[name]) _c.set(PALETTE[name]);
  const col = new Float32Array(n * 3), mat = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) {
    // 정점 색에는 구석의 그늘이 구워져 있다. 셀 음영과 겹치면 탁해져서 반만 쓴다
    const ao = a.color && !glow ? 0.5 + 0.5 * Math.min(1, a.color.getX(i)) : 1;
    col.set([_c.r * ao, _c.g * ao, _c.b * ao], i * 3);
    mat.set([metal, glow, glow ? 0 : name.startsWith('skin') ? 0.25 : 1, metal ? 1 : 0], i * 4);
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.setAttribute('aMat', new THREE.BufferAttribute(mat, 4));
  return tiles ? layTiles(g, name) : g;
}
/** 외곽선용 법선: 같은 자리의 법선을 평균 내어 모서리가 벌어지지 않게 한다 */
function outline(g: THREE.BufferGeometry) {
  const p = g.attributes.position, n = g.attributes.normal, sum = new Map<string, [number, number, number]>();
  const key = (i: number) => `${Math.round(p.getX(i) * 2000)},${Math.round(p.getY(i) * 2000)},${Math.round(p.getZ(i) * 2000)}`;
  const at = Array.from({ length: p.count }, (_, i) => {
    const k = key(i), s = sum.get(k) ?? [0, 0, 0];
    s[0] += n.getX(i);
    s[1] += n.getY(i);
    s[2] += n.getZ(i);
    sum.set(k, s);
    return s;
  });
  const on = new Float32Array(p.count * 3);
  at.forEach((s, i) => {
    const l = Math.hypot(...s) || 1;
    on.set([s[0] / l, s[1] / l, s[2] / l], i * 3);
  });
  g.setAttribute('aON', new THREE.BufferAttribute(on, 3));
}

const isId = (o: THREE.Object3D) => o.position.lengthSq() === 0 && o.quaternion.w === 1 && o.scale.x === 1 && o.scale.y === 1 && o.scale.z === 1;
/** 장면 하나를 통째로 바꾼다. 재질은 비워 두고(dress가 입힌다) 형상만 만든다. tiles면 재료 그림도 편다 */
export function inkScene({ scene, parser }: GLTF, tiles = false) {
  const groups = new Map<string, THREE.Mesh[]>();
  scene.traverse((o) => {
    if (!(o instanceof THREE.Mesh)) return;
    // 한 메시의 조각들은 로더가 마디 아래에 제자리로 놓는다
    const id = (parser.associations.get(o) as { meshes?: number } | undefined)?.meshes;
    const key = id !== undefined && o.parent && isId(o) ? `${o.parent.uuid}|${id}|${o instanceof THREE.SkinnedMesh ? o.skeleton.uuid : ''}` : o.uuid;
    groups.set(key, [...(groups.get(key) ?? []), o]);
  });
  for (const list of groups.values()) {
    const g = list.length > 1 ? mergeGeometries(list.map((m) => paint(m.geometry, m.material as THREE.MeshStandardMaterial, tiles)))! : paint(list[0].geometry, list[0].material as THREE.MeshStandardMaterial, tiles);
    outline(g);
    g.computeBoundingSphere();
    const [first, ...rest] = list;
    for (const m of list) m.geometry.dispose();
    for (const m of rest) m.removeFromParent();
    first.geometry = g;
    first.castShadow = first.receiveShadow = true;
    let line: THREE.Mesh;
    if (first instanceof THREE.SkinnedMesh) {
      line = new THREE.SkinnedMesh(g);
      // 뼈로 움직이면 묶는 자세의 상자를 벗어난다. 넉넉한 구를 한 번만 정해 화면 밖에서는 그리지 않게 한다
      first.boundingSphere = g.boundingSphere!.clone();
      first.boundingSphere.radius = first.boundingSphere.radius * 1.5 + 0.6;
      (line as THREE.SkinnedMesh).bind(first.skeleton, first.bindMatrix);
      (line as THREE.SkinnedMesh).boundingSphere = first.boundingSphere;
      // 뼈가 달린 메시는 자식으로 두면 변환이 두 번 걸린다
      first.parent!.add(line);
      line.position.copy(first.position);
      line.quaternion.copy(first.quaternion);
      line.scale.copy(first.scale);
    } else {
      line = new THREE.Mesh(g);
      first.add(line);
    }
    line.name = 'line';
  }
  return scene;
}
/** 바꾼 장면(또는 그 사본)에 재질을 입힌다 */
export function dress(root: THREE.Object3D, mat: InkMat) {
  root.traverse((o) => {
    if (o instanceof THREE.Mesh) o.material = o.name === 'line' ? mat.line : mat.body;
  });
  return root;
}
