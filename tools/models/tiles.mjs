/** 재료 그림 일곱 장을 세로로 이어 public/models/tiles.webp로 묶는다. node tools/models/tiles.mjs (Blender의 파이썬으로 그린다) */
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import sharp from 'sharp';

const dir = path.resolve('node_modules/.cache/tiles'), S = 1024;
const blender = process.env.BLENDER ?? 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe';
fs.rmSync(dir, { recursive: true, force: true });
fs.mkdirSync(dir, { recursive: true });
const r = spawnSync(blender, ['-b', '--factory-startup', '-P', 'tools/models/tiles.py', '--', dir.replaceAll('\\', '/')], { encoding: 'utf8' });
console.log(r.stdout.split('\n').filter((l) => /mean|Error|error/.test(l)).join('\n'));
const f = fs.readdirSync(dir).filter((x) => x.endsWith('.png')).sort();
if (!f.length) throw new Error('그림이 만들어지지 않았습니다\n' + r.stdout.slice(-1500) + r.stderr.slice(-1500));
await sharp({ create: { width: S, height: S * f.length, channels: 3, background: '#808080' } })
  .composite(f.map((x, i) => ({ input: path.join(dir, x), left: 0, top: S * i }))).webp({ quality: 80, effort: 5 }).toFile('public/models/tiles.webp');
console.log('public/models/tiles.webp', (fs.statSync('public/models/tiles.webp').size / 1e6).toFixed(2) + 'MB', f.join(' '));
