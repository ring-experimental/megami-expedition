/**
 * 배경 모델의 원본을 받는다. 게임은 이 원본을 읽지 않고, tools/process-models.mjs가 가볍게 바꾼 public/models만 읽는다.
 * 원본은 크고(약 290MB) 언제든 다시 받을 수 있어서 node_modules/.cache에 둔다.
 *   node tools/fetch-models.mjs            목록 전체
 *   node tools/fetch-models.mjs boulder_01 이름을 적은 것만 (Poly Pizza는 pp:이름, 텍스처만 받으려면 tex:이름)
 */
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';

export const CACHE = 'node_modules/.cache/models-src';
/** 게임에 쓰는 원본. 모두 CC0이고, 어디에 쓰는지와 만든 사람은 docs/ASSETS.md에 있다 */
const SOURCES = [
  // Poly Haven 모델
  'street_lamp_01', 'Lantern_01', 'stone_fire_pit', 'treasure_chest', 'wooden_crate_01', 'wooden_crate_02', 'wine_barrel_01',
  'modular_wooden_pier', 'modular_industrial_pipes_01', 'pocket_watch', 'vintage_pocket_watch', 'rock_moss_set_01',
  'island_tree_01', 'island_tree_02', 'tree_small_02', 'modular_fort_01', 'modular_factory_facade', 'modular_fire_escape', 'large_castle_door',
  // Poly Haven 텍스처
  'tex:large_sandstone_blocks_01', 'tex:roof_slates_03', 'tex:metal_plate_02',
  // Poly Pizza의 결정(iPoly3D)
  'pp:nyCeR6poJX', 'pp:WzWPKHFMkL', 'pp:dxCmHfpqc5', 'pp:3saqXqoOti', 'pp:Wj8Qjq38T8',
];
const UA = { 'User-Agent': 'asset-fetch/1.0' };
const get = async (url, tries = 3) => {
  for (let i = 1; ; i++) {
    try {
      const r = await fetch(url, { headers: UA, signal: AbortSignal.timeout(180000) });
      if (!r.ok) throw new Error(`${r.status} ${url}`);
      return Buffer.from(await r.arrayBuffer());
    } catch (e) {
      if (i >= tries) throw e;
    }
  }
};
const md5 = (b) => createHash('md5').update(b).digest('hex');
async function save(file, url, sum) {
  if (existsSync(file) && (!sum || md5(readFileSync(file)) === sum)) return 0;
  const b = await get(url);
  if (sum && md5(b) !== sum) throw new Error('받은 파일이 원본과 다릅니다: ' + url);
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, b);
  return b.length;
}

/** Poly Haven: glTF 한 벌(1k 텍스처)과 잎의 투명 마스크 */
export async function polyhaven(id, res = '1k') {
  const dir = join(CACHE, id);
  const j = JSON.parse((await get(`https://api.polyhaven.com/files/${id}`)).toString());
  const g = j.gltf[res].gltf;
  const jobs = [[join(dir, id + '.gltf'), g.url, g.md5], ...Object.entries(g.include).filter(([n]) => !/_(nor_dx|disp)_/.test(n)).map(([n, v]) => [join(dir, n), v.url, v.md5])];
  for (const k of Object.keys(j)) if (/alpha/i.test(k)) {
    const f = j[k][res];
    const e = f.png ?? f.jpg;
    jobs.push([join(dir, 'textures', `${id}_${k}.${f.png ? 'png' : 'jpg'}`), e.url, e.md5]);
  }
  return (await Promise.all(jobs.map((a) => save(...a)))).reduce((x, y) => x + y, 0);
}
/** Poly Haven의 타일 텍스처 한 벌(색, 노멀, ARM) */
export async function polytex(id, res = '1k') {
  const j = JSON.parse((await get(`https://api.polyhaven.com/files/${id}`)).toString());
  const jobs = [['Diffuse', 'diff'], ['nor_gl', 'nor_gl'], ['arm', 'arm']].filter(([k]) => j[k]).map(([k, n]) => [join(CACHE, 'tex_' + id, 'textures', `${id}_${n}_${res}.jpg`), j[k][res].jpg.url, j[k][res].jpg.md5]);
  return (await Promise.all(jobs.map((a) => save(...a)))).reduce((x, y) => x + y, 0);
}
/** Poly Pizza: 모델 페이지에 적힌 GLB 하나 */
export async function polypizza(id) {
  const page = (await get(`https://poly.pizza/m/${id}`)).toString();
  const u = page.match(/https:(?:\\u002F|\/){2}static\.poly\.pizza(?:\\u002F|\/)[0-9a-f-]+\.glb/i)?.[0]?.replaceAll('\\u002F', '/');
  if (!u) throw new Error('GLB 주소를 찾지 못했습니다: ' + id);
  if (!/CC0/.test(page)) throw new Error('CC0가 아닙니다: ' + id);
  return save(join(CACHE, 'pp_' + id, id + '.glb'), u);
}

export async function fetchAll(list) {
  let k = 0, bytes = 0;
  const bad = [];
  await Promise.all(Array.from({ length: 6 }, async () => {
    while (k < list.length) {
      const id = list[k++];
      try {
        const n = await (id.startsWith('pp:') ? polypizza(id.slice(3)) : id.startsWith('tex:') ? polytex(id.slice(4)) : polyhaven(id));
        bytes = bytes + n;
        console.log(`${id}${n ? ` ${(n / 1e6).toFixed(1)}MB` : ' (있음)'}`);
      } catch (e) {
        bad.push(id);
        console.log(`실패 ${id}: ${e.message}`);
      }
    }
  }));
  console.log(`받은 양 ${(bytes / 1e6).toFixed(1)}MB${bad.length ? `, 실패 ${bad.join(' ')}` : ''}`);
  return bad;
}

if (process.argv[1]?.endsWith('fetch-models.mjs')) {
  const ids = process.argv.slice(2);
  if ((await fetchAll(ids.length ? ids : SOURCES)).length) process.exitCode = 1;
}
