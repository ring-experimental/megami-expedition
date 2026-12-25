/**
 * 설정화에서 인물 모델을 다시 만든다: Blender로 빚고 칠한 뒤(build.py) GLB로 묶는다(pack.mjs).
 *   npm run heroes                   전부
 *   npm run heroes -- tick           이름을 적은 것만 (아래 ALL)
 * Blender 5.2가 필요하다. 기본 자리에 없으면 환경 변수 BLENDER에 실행 파일의 경로를 넣는다.
 */
import { spawnSync } from 'node:child_process';
import { existsSync, readdirSync } from 'node:fs';

const ALL = ['kai', 'kai_sword', 'lyra', 'lyra_staff', 'tick', 'bail', 'marta', 'poppy', 'keeper', 'knight', 'knight_axe', 'carillon', 'beetle', 'slime', 'wisp', 'moth', 'tortoise', 'toad', 'golem', 'pippe'];
const names = process.argv.slice(2).length ? process.argv.slice(2) : ALL;
for (const n of names) if (!ALL.includes(n)) throw new Error(`모르는 이름입니다: ${n} (${ALL.join(', ')})`);
const OUT = 'node_modules/.cache/heroes';

function blender() {
  if (process.env.BLENDER) return process.env.BLENDER;
  const home = 'C:/Program Files/Blender Foundation';
  const v = existsSync(home) ? readdirSync(home).filter((d) => existsSync(`${home}/${d}/blender.exe`)).sort().pop() : undefined;
  return v ? `${home}/${v}/blender.exe` : 'blender';
}
const run = (cmd, args) => {
  const r = spawnSync(cmd, args, { stdio: ['ignore', 'inherit', 'inherit'] });
  if (r.error || r.status) throw new Error(`${cmd} 실패: ${r.error?.message ?? `종료 코드 ${r.status}`}`);
};
run(blender(), ['-b', '--factory-startup', '--python-exit-code', '1', '-P', 'tools/heroes/build.py', '--', OUT, ...names]);
for (const n of names) run(process.execPath, ['tools/heroes/pack.mjs', OUT, n]);
