import * as THREE from 'three';
import { dress, inkScene } from '../gfx/convert';
import { HEROES, loadHeroes } from '../gfx/heroes';
import { inkMat } from '../gfx/ink';
import { loadGltf } from '../gfx/load';
import { PART_FILES, loadParts, metalTex } from '../gfx/models';
import { skyTextures } from '../gfx/sky';
import { loadTiles, tileTex } from '../gfx/tiles';
import type { Actor } from '../models/actor';
import { Beetle, Carillon, CogRat, Jelly, Knight, Moth, Wisp } from '../models/creatures';
import { Golem } from '../models/golem';
import { Bail, KEEPER, Kai, Lyra, MARTA, POPPY, Villager } from '../models/heroes';
import { PROP_NAMES, hasProp, makeProp } from '../models/props';
import { Toad } from '../models/toad';
import { Tortoise } from '../models/tortoise';
import { Verdi } from '../models/verdi';

/** Everything that stands in a scene as a unit or an NPC. */
export const MODEL_NAMES = ['kai', 'lyra', 'knight', 'cograt', 'slime', 'beetle', 'wisp', 'golem',
  'prism_moth', 'bellows_toad', 'strongbox_tortoise', 'grand_carillon', 'npc_marta', 'npc_bail', 'npc_poppy', 'npc_shopkeeper', 'npc_verdi'] as const;
export type ModelName = (typeof MODEL_NAMES)[number];

/**
 * Every model moves by itself (src/models: rig, poses and springs in code; meshes in public/heroes).
 * `scale` brings it to the size the battle layout, colliders and UI anchors were made for
 * (SPECIES height at scale 1; Kai and Lyra keep their proportion to each other).
 */
const ACTORS: Record<ModelName, { make: () => Actor; scale: number }> = {
  kai: { make: () => new Kai(), scale: 1.09 },
  lyra: { make: () => new Lyra(), scale: 1.09 },
  knight: { make: () => new Knight(), scale: 1 },
  cograt: { make: () => new CogRat(), scale: 0.65 },
  slime: { make: () => new Jelly(), scale: 0.81 },
  beetle: { make: () => new Beetle(), scale: 0.78 },
  wisp: { make: () => new Wisp(), scale: 1.05 },
  prism_moth: { make: () => new Moth(), scale: 0.95 },
  bellows_toad: { make: () => new Toad(), scale: 1 },
  strongbox_tortoise: { make: () => new Tortoise(), scale: 1 },
  golem: { make: () => new Golem(), scale: 1 },
  grand_carillon: { make: () => new Carillon(), scale: 0.95 },
  npc_bail: { make: () => new Bail(), scale: 1.09 },
  npc_marta: { make: () => new Villager('marta', MARTA), scale: 1.12 },
  npc_poppy: { make: () => new Villager('poppy', POPPY), scale: 0.804 },
  npc_shopkeeper: { make: () => new Villager('keeper', KEEPER), scale: 1.24 },
  npc_verdi: { make: () => new Verdi(), scale: 1.05 },
};
/** The first version's props that have no new counterpart, repainted in ink on load (gfx/convert.ts). */
const KEPT = ['props', 'props2'] as const;
const kept = new Map<string, THREE.Object3D>();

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
      kept.set(name, inkScene(await loadGltf(`./models/${name}.glb`)));
      step();
    }),
  ]);
  // worn brass and iron, hand-drawn brick, wood and slate; they open up when they hide the player
  const mat = inkMat({ dens: 6, line: 2.2, tri: metalTex(), triS: 0.42, triK: 0.85, triM: true, side: THREE.DoubleSide, see: true, tiles: tileTex() });
  for (const o of kept.values()) dress(o, mat);
}

/** Unit / NPC instance with its own materials (so hit flashes don't leak between instances); `userData.actor` moves it. */
export function getModel(name: ModelName): THREE.Object3D {
  const { make, scale } = ACTORS[name], holder = new THREE.Group(), actor = make();
  actor.root.scale.multiplyScalar(scale);
  holder.add(actor.root);
  holder.userData.actor = actor;
  return holder;
}

const actorOf = (m: THREE.Object3D) => m.userData.actor as Actor;
/** White-hot hit flash, 0..1. */
export const flashModel = (m: THREE.Object3D, k: number) => actorOf(m).flash(k);
/** Burn away like paper, 0..1 (a beaten creature). */
export const dissolveModel = (m: THREE.Object3D, k: number) => actorOf(m).dissolve(k);

/** Every prop name the zones can use. */
export const propNames = () => [...PROP_NAMES, ...KEPT.flatMap((f) => kept.get(f)!.children.map((c) => c.name).filter((n) => !hasProp(n)))];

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
