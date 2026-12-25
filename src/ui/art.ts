/**
 * 2D art drop-in hooks. Files placed in public/art/ are picked up automatically
 * (see docs/2D_ASSET_PROMPTS.md for the full list); missing files fall back to
 * letters / emoji so the game always renders.
 */
import files from 'virtual:art-manifest';

/** lower-cased path → actual file path (lookups are case-insensitive) */
const available = new Map(files.map((f) => [f.toLowerCase(), f]));

const find = (base: string) => {
  for (const ext of ['.png', '.webp']) {
    const hit = available.get((base + ext).toLowerCase());
    if (hit) return hit;
  }
  return null;
};

export type Expression = 'happy' | 'angry' | 'serious' | 'worried';

/**
 * Ink portraits (opaque 3:4 pictures): where the face sits in the picture (x, y) and how many
 * frame widths the picture spans at --k 1. The frames' CSS places the face with these
 * (.pimg.face in style.css). Portraits not listed are transparent busts that just cover the frame.
 */
const FACE: Record<string, [x: number, y: number, zoom: number]> = {
  kai: [0.53, 0.4, 2.3], lyra: [0.57, 0.44, 2.2], bail: [0.46, 0.35, 2.4], marta: [0.57, 0.4, 2.3],
  poppy: [0.57, 0.46, 1.9], shopkeeper: [0.55, 0.37, 2.3], verdi: [0.5, 0.55, 1.35], system: [0.5, 0.52, 1.2],
  pippe: [0.57, 0.43, 1.8], // a little above her eyes: the fan of pipes stays in view
  cograt: [0.6, 0.5, 1.7], slime: [0.53, 0.56, 1.35], wisp: [0.5, 0.62, 1.35], beetle: [0.62, 0.42, 1.6],
  knight: [0.52, 0.44, 1.9], prism_moth: [0.62, 0.42, 1.6], grand_carillon: [0.55, 0.62, 1.35],
  // small heads: between the head and what the creature is known by (furnace, dial)
  golem: [0.64, 0.43, 1.8], bellows_toad: [0.65, 0.46, 1.6], strongbox_tortoise: [0.72, 0.53, 2],
  // pictures whose pose moves the face
  beetle_angry: [0.62, 0.61, 1.6], grand_carillon_angry: [0.56, 0.7, 1.35], strongbox_tortoise_angry: [0.74, 0.58, 2],
};

/** Portrait content for a frame: art/portraits/<id>[_expr] or the name's first letter. */
export function portraitInner(id: string, name: string, expr?: Expression) {
  const src = (expr && find(`art/portraits/${id}_${expr}`)) || find(`art/portraits/${id}`);
  if (!src) return `<span>${name[0] ?? ''}</span>`;
  const f = FACE[`${id}_${expr}`] ?? FACE[id];
  return f ? `<img class="pimg face" style="--fx:${f[0]};--fy:${f[1]};--fz:${f[2]}" src="${src}" alt="">` : `<img class="pimg" src="${src}" alt="">`;
}

/**
 * Picture of the cut-in band: Kai and Lyra have one drawn for it (eyes across the band) and ink
 * portraits use their angry face. Without a FACE entry it is the transparent bust art/portraits/cutin_<id>.
 */
export function cutinInner(id: string, name: string) {
  const own = find(`art/portraits/cutin_${id}`);
  if (own && (id === 'kai' || id === 'lyra')) return `<img class="ci-wide ${id}" src="${own}" alt="">`;
  if (FACE[id] || !own) return portraitInner(id, name, 'angry');
  return `<img class="pimg" src="${own}" alt="">`;
}

export type IconKind = 'cmd' | 'el' | 'item' | 'st';

/**
 * Inline icon: art/icons/<kind>_<id>, or the fallback text (emoji) when absent. Command icons are
 * white shapes stamped in the current text colour, so they invert with the selected blade.
 */
export function icon(kind: IconKind, id: string, fallback = '') {
  const src = find(`art/icons/${kind}_${id}`);
  if (!src) return fallback;
  if (kind === 'cmd') return `<i class="ico ico-cmd" style="-webkit-mask-image:url('${src}');mask-image:url('${src}')"></i>`;
  return `<img class="ico ico-${kind}" src="${src}" alt="">`;
}

/** Money (기어): the pile of cogs, or the plain sign when the picture is missing. */
export const gearIcon = () => icon('item', 'gears', '⚙');

export function logoSrc() {
  return find('art/ui/logo');
}

/** Path of an optional art file (e.g. 'ui/gear_ring', no extension), or null when absent. */
export function artSrc(path: string) {
  return find('art/' + path);
}

/**
 * An art file as a CSS custom property's value. It has to be absolute: a stylesheet that uses the
 * property looks for a relative path next to itself, which in a build is assets/ (404).
 */
export const cssUrl = (src: string) => `url("${new URL(src, document.baseURI).href}")`;
