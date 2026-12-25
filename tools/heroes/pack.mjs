/**
 * Blender에서 내보낸 중간 파일(정점 배열과 그림)을 게임이 읽는 GLB로 묶는다.
 *   node tools/heroes/pack.mjs <중간 폴더> <이름> [--tris 90000] [--far 26000] [--tex 2048]   (비우면 아래 SPEC을 따른다)
 * 눈에 띄지 않는 만큼만 면을 줄이고(--tris, 표정이 움직이는 얼굴은 그대로), 정점을 양자화해 meshopt로 압축한다. 그림은 WebP로 넣는다.
 * --far는 멀리 있을 때 쓸 성긴 면이다. 정점은 함께 쓰고 면의 차례만 따로 담는다(이름__far).
 */
import { existsSync, mkdirSync, readFileSync, statSync } from 'node:fs';
import { Document, NodeIO } from '@gltf-transform/core';
import { EXTMeshoptCompression, EXTTextureWebP, KHRMeshQuantization } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';

const [dir, name, ...rest] = process.argv.slice(2);
/** 이름마다의 면 수: 가까이, 멀리 */
const SPEC = { kai: [120000, 28000], lyra: [120000, 30000], tick: [64000, 28000], bail: [120000, 28000], marta: [120000, 28000], poppy: [110000, 28000], keeper: [110000, 28000], kai_sword: [0, 9000], lyra_staff: [0, 8000],
  knight: [90000, 22000], knight_axe: [26000, 7000], carillon: [110000, 30000], beetle: [80000, 20000], slime: [46000, 11000], wisp: [50000, 14000], moth: [50000, 14000], tortoise: [85000, 21000], toad: [70000, 18000], golem: [110000, 28000], pippe: [90000, 22000] };
const opt = (k, d) => (rest.includes('--' + k) ? Number(rest[rest.indexOf('--' + k) + 1]) : SPEC[name]?.[['tris', 'far'].indexOf(k)] ?? d);
const OUT = 'public/heroes';
mkdirSync(OUT, { recursive: true });
await MeshoptEncoder.ready;
await MeshoptSimplifier.ready;

const H = JSON.parse(readFileSync(`${dir}/${name}.json`, 'utf8'));
const bin = readFileSync(`${dir}/${name}.bin`);
const TY = { f4: Float32Array, u2: Uint16Array, u4: Uint32Array };
const arr = ([off, n, , t]) => new TY[t](bin.buffer.slice(bin.byteOffset + off, bin.byteOffset + off + n * TY[t].BYTES_PER_ELEMENT));

/** 겉모습(법선·UV·선 굵기)까지 재면서 면을 줄인다. 표정이 움직이는 눈 둘레(lock)는 벌어지지 않게, 티크의 얇은 눈꺼풀은 눈알에 파묻히지 않게 그대로 둔다 */
const lids = H.bones.map((b) => /^(lid|low)[LR]$/.test(b.name));
function simplify(m, target) {
  const n = m.pos.length / 3;
  const lock = m.lock || lids.includes(true) ? Uint8Array.from({ length: n }, (_, i) => +(m.lock?.[i] > 0 || [0, 1, 2, 3].some((k) => m.w[i * 4 + k] > 0.5 && lids[m.j[i * 4 + k]]))) : null;
  const A = new Float32Array(n * 6);
  for (let i = 0; i < n; i++) A.set([m.nrm[i * 3], m.nrm[i * 3 + 1], m.nrm[i * 3 + 2], m.uv[i * 2] * 8, m.uv[i * 2 + 1] * 8, m.on[i * 4 + 3]], i * 6);
  const [idx, e] = MeshoptSimplifier.simplifyWithAttributes(m.idx, m.pos, 3, A, 6, [0.35, 0.35, 0.35, 0.6, 0.6, 0.2], lock, Math.min(target * 3, m.idx.length), 0.02, []);
  console.log(`  면 ${m.idx.length / 3} → ${idx.length / 3} (오차 ${(e * 1000).toFixed(2)}‰)`);
  return idx;
}
const morphs = (m) => Object.keys(m).filter((k) => k.startsWith('m_'));
function compact(m, idx) {
  // 캐시에 맞게 차례를 바꾸고 안 쓰는 정점을 버린다
  const [remap, unique] = MeshoptEncoder.reorderMesh(idx, true, true);
  const pick = (a, c) => {
    const r = new a.constructor(unique * c);
    for (let i = 0; i < remap.length; i++) if (remap[i] !== 0xffffffff) for (let k = 0; k < c; k++) r[remap[i] * c + k] = a[i * c + k];
    return r;
  };
  const o = { idx };
  for (const [k, c] of [['pos', 3], ['nrm', 3], ['uv', 2], ['on', 4], ['j', 4], ['w', 4], ['lock', 1], ...morphs(m).map((k) => [k, 3])]) if (m[k]) o[k] = pick(m[k], c);
  return o;
}

const doc = new Document();
doc.createExtension(KHRMeshQuantization).setRequired(true);
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
const webp = doc.createExtension(EXTTextureWebP).setRequired(true);
const buf = doc.createBuffer();
const scene = doc.createScene(name).setExtras({ ...H.info, springs: H.springs, quant: 2 });

const mat = doc.createMaterial(name).setRoughnessFactor(1).setMetallicFactor(0);
const T = opt('tex', 2048);
for (const [file, size, q, set] of [['map', T, 88, 'setBaseColorTexture'], ['aux', T / 2, 82, 'setOcclusionTexture'], ['face', 0, 90, 'setEmissiveTexture']]) {
  const p = `${dir}/${name}_${file}.png`;
  if (!existsSync(p)) {
    if (file === 'face' && !H.meshes.some((m) => m.name === 'face')) continue;
    throw new Error(`그림이 없습니다: ${p}`);
  }
  let s = sharp(p, { limitInputPixels: false });
  // 원본보다 키우지는 않는다
  const { width } = await s.metadata(), to = Math.min(size, width / (file === 'aux' ? 2 : 1));
  if (size) s = s.resize(to, to, { kernel: 'lanczos3', fit: 'fill' });
  const b = await s.webp({ quality: q, alphaQuality: 92, smartSubsample: true, effort: 5 }).toBuffer();
  mat[set](doc.createTexture(file).setImage(new Uint8Array(b)).setMimeType('image/webp'));
  console.log(`  ${file} ${(b.length / 1024).toFixed(0)}KB`);
}

const i8 = (a) => Int8Array.from(a, (x) => Math.round(Math.max(-1, Math.min(1, x)) * 127));
const i16n = (a) => Int16Array.from(a, (x) => Math.round(Math.max(-1, Math.min(1, x)) * 32767));
const S = 2; // 자리 양자화의 폭: -2..2
// 뼈대: 묶는 자세 그대로의 마디와, 양자화를 푸는 배율까지 곱한 역행렬
const inv = (m) => {
  const r = [m[0], m[4], m[8], 0, m[1], m[5], m[9], 0, m[2], m[6], m[10], 0, 0, 0, 0, 1];
  for (let i = 0; i < 3; i++) r[12 + i] = -(r[i] * m[12] + r[4 + i] * m[13] + r[8 + i] * m[14]);
  return r;
};
const mul = (a, b) => Array.from({ length: 16 }, (_, i) => [0, 1, 2, 3].reduce((s, k) => s + a[k * 4 + (i % 4)] * b[(i >> 2) * 4 + k], 0));
const skin = H.bones.length ? doc.createSkin(name) : null;
if (skin) {
  const at = new Map(), ibm = [];
  for (const b of H.bones) {
    const n = doc.createNode(b.name).setMatrix(b.parent ? mul(inv(at.get(b.parent).m), b.m) : b.m);
    at.set(b.name, { n, m: b.m });
    if (b.parent) at.get(b.parent).n.addChild(n);
    else { scene.addChild(n); skin.setSkeleton(n); }
    skin.addJoint(n);
    ibm.push(...inv(b.m).map((x, i) => (i < 12 ? x * S : x)));
  }
  skin.setInverseBindMatrices(doc.createAccessor().setType('MAT4').setArray(new Float32Array(ibm)).setBuffer(buf));
}
const total = H.meshes.reduce((s, m) => s + (Object.keys(m.at).some((k) => k.startsWith('m_')) ? 0 : m.at.idx[1] / 3), 0);
for (const e of H.meshes) {
  const src = Object.fromEntries(Object.entries(e.at).map(([k, v]) => [k, arr(v)]));
  console.log(e.name);
  const goal = opt('tris', 0);
  const m = compact(src, goal && !morphs(src).length ? simplify(src, Math.round((goal * src.idx.length) / 3 / total)) : src.idx);
  const acc = (type, a, norm = false) => doc.createAccessor().setType(type).setArray(a).setNormalized(norm).setBuffer(buf);
  const p = doc.createPrimitive().setMaterial(mat)
    .setIndices(acc('SCALAR', m.pos.length / 3 > 65535 ? m.idx : Uint16Array.from(m.idx)))
    .setAttribute('POSITION', acc('VEC3', i16n(m.pos.map((x) => x / S)), true))
    .setAttribute('NORMAL', acc('VEC3', i8(m.nrm), true))
    .setAttribute('TEXCOORD_0', acc('VEC2', Uint16Array.from(m.uv, (x) => Math.round(Math.max(0, Math.min(1, x)) * 65535)), true))
    .setAttribute('_ON', acc('VEC4', i8(m.on), true));
  const node = doc.createNode(e.name);
  if (m.j) node.setSkin(skin);
  else node.setScale([S, S, S]);
  if (m.j) {
    // 무게의 합이 꼭 255가 되게 반올림한다
    const w = new Uint8Array(m.w.length);
    for (let i = 0; i < m.w.length; i += 4) {
      let sum = 0, big = i;
      for (let k = 0; k < 4; k++) {
        w[i + k] = Math.round(m.w[i + k] * 255);
        sum += w[i + k];
        if (m.w[i + k] > m.w[big]) big = i + k;
      }
      w[big] += 255 - sum;
    }
    p.setAttribute('JOINTS_0', acc('VEC4', Uint8Array.from(m.j))).setAttribute('WEIGHTS_0', acc('VEC4', w, true));
  }
  console.log(`  정점 ${m.pos.length / 3}, 면 ${m.idx.length / 3}`);
  // 표정: 기본 얼굴과의 차이
  const names = morphs(m);
  for (const k of names) p.addTarget(doc.createPrimitiveTarget(k.slice(2)).setAttribute('POSITION', acc('VEC3', i16n(m[k].map((x) => x / S)), true)));
  const mesh = doc.createMesh(e.name).addPrimitive(p);
  if (names.length) mesh.setExtras({ targetNames: names.map((k) => k.slice(2)) }).setWeights(names.map(() => 0));
  scene.addChild(node.setMesh(mesh));
  // 멀리서 쓸 성긴 면. 표정이 있는 얼굴은 줄이지 않는다
  const all = Math.min(goal || Infinity, total), n = names.length ? 0 : Math.round((opt('far', 0) * m.idx.length) / 3 / all);
  if (n) {
    const far = simplify(m, n);
    // 캐시에 맞게 면의 차례만 바꾸고, 정점 번호는 원래대로 되돌린다
    const [to] = MeshoptEncoder.reorderMesh(far, true, true), back = new Uint32Array(to.length);
    to.forEach((x, i) => x !== 0xffffffff && (back[x] = i));
    far.forEach((x, i) => (far[i] = back[x]));
    const q = doc.createPrimitive().setMaterial(mat).setIndices(acc('SCALAR', m.pos.length / 3 > 65535 ? far : Uint16Array.from(far)));
    for (const s of p.listSemantics()) q.setAttribute(s, p.getAttribute(s));
    const o = doc.createNode(`${e.name}__far`).setMesh(doc.createMesh(`${e.name}__far`).addPrimitive(q));
    if (m.j) o.setSkin(skin);
    scene.addChild(o);
  }
}
const io = new NodeIO().registerExtensions([EXTMeshoptCompression, EXTTextureWebP, KHRMeshQuantization]).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
await io.write(`${OUT}/${name}.glb`, doc);
console.log(`${OUT}/${name}.glb ${(statSync(`${OUT}/${name}.glb`).size / 1048576).toFixed(2)}MB`);
