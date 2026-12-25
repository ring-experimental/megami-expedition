import * as THREE from 'three';
import { clone as skeletonClone } from 'three/addons/utils/SkeletonUtils.js';
import { dress, inkScene } from '../gfx/convert';
import { HEROES, loadHeroes } from '../gfx/heroes';
import { inkMat, type InkMat } from '../gfx/ink';
import { loadGltf } from '../gfx/load';
import { PART_FILES, loadParts, metalTex } from '../gfx/models';
import { skyTextures } from '../gfx/sky';
import { loadTiles, tileTex } from '../gfx/tiles';
import type { Actor } from '../models/actor';
import { Beetle, Carillon, CogRat, Jelly, Knight, Moth, Wisp } from '../models/creatures';
import { Bail, KEEPER, Kai, Lyra, MARTA, POPPY, Villager } from '../models/heroes';
import { PROP_NAMES, hasProp, makeProp } from '../models/props';
import { Tortoise } from '../models/tortoise';

/** Everything that stands in a scene as a unit or an NPC. */
export const MODEL_NAMES = ['kai', 'lyra', 'knight', 'cograt', 'slime', 'beetle', 'wisp', 'golem',
  'prism_moth', 'bellows_toad', 'strongbox_tortoise', 'grand_carillon', 'npc_marta', 'npc_bail', 'npc_poppy', 'npc_shopkeeper'] as const;
export type ModelName = (typeof MODEL_NAMES)[number];

/**
 * Models that move by themselves (src/models: rig, poses and springs in code, meshes in public/heroes
 * or built from primitives). `scale` brings them to the size the battle layout, colliders and UI
 * anchors were made for (SPECIES height at scale 1; Kai and Lyra keep their proportion to each other).
 */
const ACTORS: Partial<Record<ModelName, { make: () => Actor; scale: number }>> = {
  kai: { make: () => new Kai(), scale: 1.09 },
  lyra: { make: () => new Lyra(), scale: 1.09 },
  knight: { make: () => new Knight(), scale: 1 },
  cograt: { make: () => new CogRat(), scale: 0.65 },
  slime: { make: () => new Jelly(), scale: 0.81 },
  beetle: { make: () => new Beetle(), scale: 0.78 },
  wisp: { make: () => new Wisp(), scale: 1.05 },
  prism_moth: { make: () => new Moth(), scale: 0.95 },
  strongbox_tortoise: { make: () => new Tortoise(), scale: 1 },
  grand_carillon: { make: () => new Carillon(), scale: 0.95 },
  npc_bail: { make: () => new Bail(), scale: 1.09 },
  npc_marta: { make: () => new Villager('marta', MARTA), scale: 1.12 },
  npc_poppy: { make: () => new Villager('poppy', POPPY), scale: 0.804 },
  npc_shopkeeper: { make: () => new Villager('keeper', KEEPER), scale: 1.24 },
};
/** The first version's GLBs that have no new counterpart yet, repainted in ink on load (gfx/convert.ts). */
const KEPT = ['golem', 'bellows_toad', 'props', 'props2'] as const;
const kept = new Map<string, THREE.Object3D>();

/** Worn brass and iron over the repainted GLBs; `see` props open up when they hide the player. */
const keptMat = (o: { see?: boolean; line?: number; tiles?: THREE.DataArrayTexture }) => inkMat({ dens: 6, line: 2.2, tri: metalTex(), triS: 0.42, triK: 0.85, triM: true, side: THREE.DoubleSide, ...o });

export async function loadModels(renderer: THREE.WebGLRenderer, onProgress: (done: number, total: number) => void) {
  let done = 0;
  const total = KEPT.length + PART_FILES.length + HEROES.length + 1;
  const step = () => onProgress(++done, total);
  skyTextures();
  await Promise.all([
    loadParts(renderer, step),
    loadHeroes(renderer, step),
    loadTiles(renderer).then(step),
    ...KEPT.map(async (name) => {
      kept.set(name, inkScene(await loadGltf(`./models/${name}.glb`), name.startsWith('props')));
      step();
    }),
  ]);
  const props = keptMat({ see: true, tiles: tileTex() });
  for (const f of ['props', 'props2']) dress(kept.get(f)!, props);
  // Pippe is somebody to talk to, not scenery: no holes in the organ
  dress(kept.get('props2')!.getObjectByName('prop_organ')!, keptMat({ tiles: tileTex() }));
}

/**
 * Unit / NPC instance with its own materials (so hit flashes don't leak between instances).
 * `userData.actor` is set when the model moves by itself, `userData.ink` when it is a repainted GLB
 * driven by anim/rig.ts — anim/actorAnim.ts `makeAnim` picks the right driver.
 */
export function getModel(name: ModelName): THREE.Object3D {
  const a = ACTORS[name];
  if (a) {
    const holder = new THREE.Group(), actor = a.make();
    actor.root.scale.multiplyScalar(a.scale);
    holder.add(actor.root);
    holder.userData.actor = actor;
    return holder;
  }
  // SkeletonUtils.clone re-binds skinned meshes to the cloned bones (plain clone() would not)
  const m = skeletonClone(kept.get(name)!);
  m.userData.ink = keptMat({ line: 2.4 });
  dress(m, m.userData.ink as InkMat);
  // the outline of a skinned part follows the very same bones: share the skeleton (one bone texture)
  m.traverse((o) => {
    if (!(o instanceof THREE.SkinnedMesh) || o.name !== 'line') return;
    const body = o.parent!.children.find((x) => x instanceof THREE.SkinnedMesh && x !== o && x.geometry === o.geometry) as THREE.SkinnedMesh;
    o.skeleton = body.skeleton;
  });
  return m;
}

/** White-hot hit flash, 0..1. */
export function flashModel(m: THREE.Object3D, k: number) {
  if (m.userData.actor) (m.userData.actor as Actor).flash(k);
  else (m.userData.ink as InkMat | undefined)?.flash(k * 0.85);
}

/** Burn away like paper, 0..1 (a beaten creature). */
export function dissolveModel(m: THREE.Object3D, k: number) {
  if (m.userData.actor) (m.userData.actor as Actor).dissolve(k);
  else (m.userData.ink as InkMat | undefined)?.dissolve(k);
}

/** Every prop name the zones can use. */
export const propNames = () => [...PROP_NAMES, ...['props', 'props2'].flatMap((f) => kept.get(f)!.children.map((c) => c.name).filter((n) => !hasProp(n)))];

/** Single prop by name. Some have several shapes: `kind` picks one (see models/props.ts). */
export function getProp(name: string, kind = 0): THREE.Object3D {
  if (hasProp(name)) return makeProp(name, kind);
  const src = kept.get('props')!.getObjectByName(name) ?? kept.get('props2')!.getObjectByName(name);
  if (!src) throw new Error(`소품 모델이 없습니다: ${name}`);
  const c = src.clone(true);
  c.position.set(0, 0, 0);
  c.rotation.set(0, 0, 0);
  return c;
}
