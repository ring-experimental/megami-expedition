import type * as THREE from 'three';
import type { Actor } from '../models/actor';
import { Biped } from '../models/actor';
import { Carillon } from '../models/creatures';
import { Kai, Lyra } from '../models/heroes';
import { damp } from '../gfx/util';
import { Animator, type Archetype } from './rig';

/**
 * 게임이 인물과 기령을 움직이는 창구. 옛 GLB는 Animator(rig.ts), 새 모델은 ActorAnim이 받는다.
 * 게임은 이름으로 동작을 부르고(play), 걸리는 시간과 타격 순간은 둘이 같다. 그래서 판정과 연출의 시각은 모델이 바뀌어도 그대로다.
 */
export interface Anim {
  model: THREE.Object3D;
  rig: { get(name: string): THREE.Object3D | undefined };
  /** 이동 속도(m/s). 주인이 매 프레임 적는다 */
  speed: number;
  /** 재생 중인 동작. null을 넣으면 그 자리에서 끊는다 */
  action: object | null;
  stunned: boolean;
  ko: boolean;
  stance: 'idle' | 'ready';
  play(name: string, speed?: number): Promise<void>;
  /** 이제 쓸 기술을 알린다. 새 모델만 듣는다 */
  aim?: Actor['aim'];
  release(): void;
  update(dt: number): void;
}

/** 원본 동작의 길이와, [원본의 시각, 새 동작, 새 동작의 시각]을 이은 것. 휘두르는 순간은 새 동작의 빠르기 그대로 두고 앞의 준비만 늘린다 */
interface Track { dur: number; hold?: boolean; keys: [number, string, number][]; /** 새 동작이 끝나는 시각. 게임의 동작이 끝난 뒤에도 여기까지는 마저 움직인다 */ end?: number }
type Tracks = Record<string, Track>;

const common: Tracks = {
  hit: { dur: 0.35, keys: [[0, 'hurt', 0]] },
  stagger: { dur: 0.5, keys: [[0, 'hurt', 0]] },
  parry: { dur: 0.3, keys: [[0, 'parry', 0]] },
  dodge: { dur: 0.45, keys: [[0, 'evade', 0]] },
  sidestep: { dur: 0.4, keys: [[0, 'evade', 0], [0.4, 'evade', 0.5]] },
  victory: { dur: 1.2, hold: true, keys: [[0, 'victory', 0], [0.9, 'victory', 0.9]] },
  ko: { dur: 0.8, hold: true, keys: [[0, 'down', 0], [0.7, 'down', 0.7]] },
  talk: { dur: 1, keys: [[0, 'talk', 0]] },
  item: { dur: 0.7, keys: [[0, 'item', 0]] },
};
const KAI: Tracks = {
  ...common,
  slash1: { dur: 0.42, keys: [[0, 'atk1', 0], [0.12, 'atk1', 0.07], [0.2, 'atk1', 0.15]] },
  slash2: { dur: 0.42, keys: [[0, 'atk2', 0], [0.12, 'atk2', 0.07], [0.2, 'atk2', 0.15]] },
  slash3: { dur: 0.55, keys: [[0, 'atk3', 0], [0.17, 'atk3', 0.13], [0.27, 'atk3', 0.23]] },
  heavy: { dur: 0.95, keys: [[0, 'heavy', 0], [0.38, 'heavy', 0.26], [0.5, 'heavy', 0.38], [0.95, 'heavy', 0.72]] },
  thrust: { dur: 0.6, keys: [[0, 'thrust', 0]] },
  // 검을 치켜들어 모았다가 내리그으며 놓는다
  cast: { dur: 0.8, keys: [[0, 'cast', 0], [0.34, 'cast', 0.4], [0.34, 'atk3', 0.12], [0.45, 'atk3', 0.23]] },
  castup: { dur: 0.8, hold: true, keys: [[0, 'cast', 0], [0.6, 'cast', 0.6]] },
  charge: { dur: 0.6, hold: true, keys: [[0, 'heavy', 0], [0.45, 'heavy', 0.26]] },
  dodge: { dur: 0.45, keys: [[0, 'roll', 0], [0.45, 'roll', 0.42]] },
};
const LYRA: Tracks = {
  ...common,
  slash1: { dur: 0.42, keys: [[0, 'atk1', 0.08], [0.1, 'atk1', 0.2], [0.2, 'atk1', 0.32]] },
  heavy: { dur: 0.95, keys: [[0, 'atk1', 0], [0.36, 'atk1', 0.2], [0.5, 'atk1', 0.32]] },
  thrust: { dur: 0.6, keys: [[0, 'atk1', 0]] },
  cast: { dur: 0.8, keys: [[0, 'cast', 0], [0.31, 'cast', 0.36], [0.31, 'release', 0], [0.45, 'release', 0.14]] },
  castup: { dur: 0.8, hold: true, keys: [[0, 'cast', 0], [0.7, 'cast', 0.8]] },
  charge: { dur: 0.6, hold: true, keys: [[0, 'cast', 0], [0.6, 'cast', 0.6]] },
};
LYRA.slash2 = LYRA.slash1;
LYRA.slash3 = { dur: 0.55, keys: [[0, 'atk1', 0.04], [0.15, 'atk1', 0.2], [0.27, 'atk1', 0.32]] };

const knightHit: Track = { dur: 0.55, keys: [[0, 'windup', 0], [0.24, 'windup', 1], [0.24, 'strike', 0.1], [0.33, 'strike', 0.19]] };
const KNIGHT: Tracks = {
  ...common,
  windup: { dur: 0.5, hold: true, keys: [[0, 'windup', 0], [0.5, 'windup', 1]] },
  strike: { dur: 0.3, keys: [[0, 'strike', 0.11], [0.08, 'strike', 0.19]] },
  shoot: { dur: 0.7, keys: [[0, 'strike', 0.05], [0.14, 'strike', 0.19]] },
  attack: knightHit, slash1: knightHit, slash2: knightHit, slash3: knightHit, heavy: knightHit, thrust: knightHit,
  cast: { dur: 0.8, keys: [[0, 'cast', 0], [0.33, 'cast', 0.6], [0.33, 'strike', 0.07], [0.45, 'strike', 0.19]] },
  castup: { dur: 0.8, hold: true, keys: [[0, 'cast', 0], [0.6, 'cast', 0.6]] },
  charge: { dur: 0.6, hold: true, keys: [[0, 'windup', 0], [0.5, 'windup', 1]] },
  parry: { dur: 0.3, keys: [[0, 'windup', 0.45], [0.3, 'windup', 0.2]], end: 0.2 },
  victory: { dur: 1.2, hold: true, keys: [[0, 'happy', 0], [1, 'happy', 1]] },
  item: { dur: 0.7, keys: [[0, 'cast', 0], [0.4, 'cast', 0.6]], end: 0.6 },
};
const beastHit: Track = { dur: 0.55, keys: [[0, 'windup', 0], [0.25, 'windup', 1], [0.25, 'strike', 0]], end: 0.42 };
const BEAST: Tracks = {
  windup: { dur: 0.5, hold: true, keys: [[0, 'windup', 0], [0.5, 'windup', 1]] },
  strike: { dur: 0.3, keys: [[0, 'strike', 0]], end: 0.42 },
  shoot: { dur: 0.7, keys: [[0, 'windup', 1], [0.05, 'windup', 1], [0.05, 'strike', 0]], end: 0.45 },
  attack: beastHit, slash1: beastHit, slash2: beastHit, slash3: beastHit, heavy: beastHit, thrust: beastHit,
  cast: { dur: 0.7, keys: [[0, 'cast', 0], [0.34, 'cast', 0.34], [0.34, 'strike', 0]], end: 0.45 },
  castup: { dur: 0.7, hold: true, keys: [[0, 'cast', 0]] },
  charge: { dur: 0.6, hold: true, keys: [[0, 'windup', 0], [0.5, 'windup', 1]] },
  hit: { dur: 0.35, keys: [[0, 'hurt', 0]], end: 0.35 },
  stagger: { dur: 0.35, keys: [[0, 'hurt', 0]], end: 0.35 },
  parry: { dur: 0.3, keys: [[0, 'guard', 0]], end: 0.3 },
  dodge: { dur: 0.45, keys: [[0, 'evade', 0]], end: 0.45 },
  sidestep: { dur: 0.4, keys: [[0, 'evade', 0]], end: 0.4 },
  victory: { dur: 0.8, hold: true, keys: [[0, 'happy', 0], [60, 'happy', 60]] },
  ko: { dur: 0.8, hold: true, keys: [[0, 'down', 0], [60, 'down', 60]] },
  talk: { dur: 0.8, keys: [[0, 'talk', 0]], end: 1.8 },
  item: { dur: 0.5, keys: [[0, 'happy', 0]], end: 0.6 },
};

/** 원본의 시각 t에 보일 동작과 그 동작의 시각 */
function sample(tr: Track, t: number): [string, number] {
  const ks = tr.keys;
  let i = 0;
  while (i < ks.length - 1 && ks[i + 1][0] <= t) i++;
  const [t0, s, a] = ks[i], n = ks[i + 1];
  if (n && n[1] === s) return [s, a + ((n[2] - a) * (t - t0)) / (n[0] - t0)];
  return [s, tr.hold && !n ? a : a + t - t0];
}

interface Playing { name: string; track: Track; t: number; speed: number; resolve?: () => void }

export class ActorAnim implements Anim {
  speed = 0;
  stunned = false;
  ko = false;
  stance: 'idle' | 'ready' = 'idle';
  private now: Playing | null = null;
  /** 게임의 동작이 끝난 뒤 마저 보이는 마무리 */
  private tail: { state: string; st: number; end: number } | null = null;
  private tracks: Tracks;
  private nodes: Record<string, THREE.Object3D | undefined>;
  rig = { get: (name: string) => this.nodes[name] };

  constructor(public model: THREE.Object3D, public actor: Actor) {
    this.tracks = actor instanceof Kai ? KAI : actor instanceof Lyra ? LYRA : actor instanceof Biped ? (actor.clips.windup ? KNIGHT : common) : BEAST;
    this.nodes = { steam_point: actor.vent, weapon: actor instanceof Biped ? actor.j.weapon : undefined, staff_tip: actor instanceof Lyra ? actor.crystal : actor.muzzle, flame: actor.light && !(actor instanceof Carillon) ? actor.body : undefined };
  }
  get action(): object | null {
    return this.now;
  }
  set action(v: object | null) {
    if (v) return;
    this.now?.resolve?.();
    this.now = this.tail = null;
  }

  aim(m: Parameters<NonNullable<Actor['aim']>>[0]) {
    this.actor.aim?.(m);
  }
  play(name: string, speed = 1): Promise<void> {
    // 손을 치켜든 채 QTE를 기다리는 느린 cast, 힘을 모은 뒤 곧바로 놓는 cast는 따로 정해 두었다
    const key = name === 'cast' ? (speed < 0.8 ? 'castup' : this.now?.name === 'windup' ? 'shoot' : name) : name;
    const track = this.tracks[key] ?? this.tracks[name];
    if (!track) return Promise.resolve();
    this.now?.resolve?.();
    this.tail = null;
    return new Promise((resolve) => (this.now = { name, track, t: 0, speed, resolve }));
  }
  release() {
    this.action = null;
  }

  update(dt: number) {
    const m = this.actor, a = this.now;
    let state: string, st = -1;
    if (a) {
      a.t += dt * a.speed;
      [state, st] = sample(a.track, a.t);
      if (a.t >= a.track.dur) {
        a.resolve?.();
        a.resolve = undefined;
        if (!a.track.hold) {
          this.tail = { state, st, end: a.track.end ?? (m as Biped).clips?.[state]?.dur ?? st };
          this.now = null;
        }
      }
    } else if (this.tail && !this.stunned && this.speed <= 0.1 && this.tail.st < this.tail.end) {
      ({ state } = this.tail);
      st = this.tail.st += dt;
    } else {
      this.tail = null;
      state = this.stunned ? 'stun' : this.speed > 0.1 ? this.gait() : this.stance === 'ready' && m instanceof Biped ? 'ready' : 'idle';
    }
    if (st >= 0) m.show(state, st - dt);
    else if (m.state !== state) m.show(state, 0);
    m.speed = this.speed / (m.size() || 1);
    if (m instanceof Lyra) m.charge = damp(m.charge, state === 'cast' ? 1 : 0, 6, dt);
    m.update(dt);
  }
  /** 전투에서 한달음에 다가갈 때는 뛰는 대신 몸을 날린다 */
  private gait() {
    const m = this.actor;
    return m instanceof Biped ? (this.speed > 8 && m.clips.dash ? 'dash' : 'run') : 'walk';
  }
}

export const makeAnim = (model: THREE.Object3D, archetype: Archetype): Anim =>
  model.userData.actor ? new ActorAnim(model, model.userData.actor as Actor) : new Animator(model, archetype);
