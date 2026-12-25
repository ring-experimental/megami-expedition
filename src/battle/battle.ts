import * as THREE from 'three';
import { dissolveModel } from '../core/assets';
import { Sfx } from '../core/audio';
import { Input } from '../core/input';
import { Timeline } from '../core/timeline';
import { chance, clamp, easeInOutQuad, easeOutCubic, josa, rand } from '../core/utils';
import { Effects } from '../fx/effects';
import { FakeLight } from '../fx/fakeLights';
import { G } from '../gfx/ink';
import { Sky, type LookKey } from '../gfx/sky';
import { TAU, pick } from '../gfx/util';
import { BASIC_ATTACK, SIGIL_ELEMENTS, SKILLS, fuseSkill, tempoOf, type SkillDef } from '../data/skills';
import { ITEMS } from '../data/items';
import { SPECIES, type EnemyMove } from '../data/units';
import { BATTLE_SPEEDS, DIFFICULTY, ELEMENT_COLOR, ELEMENT_NAME, type Element } from '../data/types';
import { State } from '../game/state';
import type { Game } from '../game/game';
import type { FieldEnemy } from '../field/fieldEnemy';
import { BUnit } from './bunit';
import { Stage, type StageId } from './stage';
import { BattleUI, type MenuItem, type VictoryRow } from './battleUI';
import { DefenseSession, QTE_MULT, QteSession, spaceHits, type DefenseResult, type QteGrade } from './timing';
import { negotiate } from './negotiation';
import { CRYSTAL_NAME, crystalDrop } from '../data/parts';
import { TIPS, type TipId } from './tips';
import { gearIcon, icon } from '../ui/art';
import type { L } from '../story/story';

export interface BattleRequest {
  formation: string[];
  leaderHp: number;
  advantage: 'party' | 'enemy' | 'none';
  source: FieldEnemy | null;
  /** Story battle options (story/*.ts). */
  event?: BattleEvent;
}

/** Story-side tweaks for one battle. */
export interface BattleEvent {
  id: string;
  /** display names per formation slot (named individuals) */
  names?: (string | undefined)[];
  /** enemies start broken (a cowering creature) */
  broken?: boolean;
  /** hush-needled: no answer to talk */
  hushed?: boolean;
  /** scripted negotiation (tutorial) */
  scriptTalk?: 'tick';
  noFlee?: boolean;
  /** sq03: break the enemy with ≥3 parries and no items → it yields */
  duel?: boolean;
  /** lines the enemy speaks in battle: entering phase 2, all hits parried, cornered before a talk */
  lines?: { p2?: string; parried?: string; cornered?: L[] };
}

/** What happened, for the story (read after start() resolves). */
export interface BattleReport {
  recruited: string[];
  holdup: 'allout' | 'talk' | 'extort' | 'none' | null;
  parries: number;
  itemsUsed: number;
  duelWon: boolean;
}
export type BattleResult = 'victory' | 'fled' | 'defeat' | 'retry';

type Cmd =
  | { kind: 'attack'; target: BUnit }
  | { kind: 'skill'; skill: SkillDef; targets: BUnit[] }
  | { kind: 'item'; item: string; target: BUnit }
  | { kind: 'talk'; target: BUnit }
  | { kind: 'combo'; combo: Combo; target: BUnit }
  | { kind: 'flee' };

/** 연계기: two members strike together, paid from the 증기압 게이지. */
interface Combo { id: string; name: string; desc: string; cost: number; partner: string }

const ENEMY_Z = -4.4;
const PARTY_Z = 4.6;
const ORIGIN = new THREE.Vector3();

export class BattleMode {
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(50, 1, 0.1, 900);
  fx: Effects;
  sky: Sky;
  stage: Stage;
  tl = new Timeline();
  bui: BattleUI;
  units: BUnit[] = [];
  /** lamps carried by the creatures in this battle */
  private carried: { u: BUnit; l: FakeLight }[] = [];
  active = false;
  private req!: BattleRequest;
  private sessions: { update: (now: number) => void; dispose: () => void }[] = [];
  private camPos = new THREE.Vector3(0, 8, 16);
  private camLook = new THREE.Vector3(0, 1, 0);
  private wantPos = new THREE.Vector3(0, 8, 16);
  private wantLook = new THREE.Vector3(0, 1, 0);
  private camLambda = 4;
  private wantFov = 50;
  private shake = 0;
  private recruited: string[] = [];
  private lastCmd: Record<string, number> = {};
  private pendingTip: TipId | null = null;
  /** Turns taken so far; turn-order slot n carries `slotBonus.get(n)` (궤적-style AT bonus). */
  private turnNo = 0;
  private slotBonus = new Map<number, SlotBonus>();
  /** Multiplier on the acting unit's next turn interval, set by the action it took (CTB tempo). */
  private actionTempo = 1;
  /** a weakness hit this action already pulled the actor's next turn forward */
  private pulled = false;
  report: BattleReport = { recruited: [], holdup: null, parries: 0, itemsUsed: 0, duelWon: false };
  /** 증기압 게이지 (0–3 칸), shared by the party; spent on 연계기. */
  gauge = 0;
  private phase2Said = false;
  /** Hold-up already offered for the current all-broken state (re-arms once any enemy recovers). */
  private holdUpSpent = false;
  /** Feats tallied for the tactical bonus (victory EXP / 기어 multiplier). */
  private feats = { parries: 0, counters: 0, weak: 0, breaks: 0, dmgTaken: 0, partyTurns: 0 };

  constructor(private game: Game) {
    this.sky = new Sky(this.scene, 'dawn', 19);
    this.fx = new Effects(this.scene, this.camera);
    this.stage = new Stage(this.fx);
    this.stage.build();
    this.scene.add(this.stage.root);
    this.bui = new BattleUI(game.ui, this.tl);
  }

  get party() { return this.units.filter((u) => u.side === 'party'); }
  get enemies() { return this.units.filter((u) => u.side === 'enemy'); }
  get diff() { return State.current.difficulty; }

  resize(w: number, h: number) {
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  /** The battle is fought in the surroundings it broke out in: which stage, under which sky. */
  private place(): [StageId, LookKey] {
    const f = this.game.field, { x, z } = f.player.pos, rung = !!State.current.flag('ch1_boss_done');
    if (f.zone.id === 'ashstack_works') return ['works', f.sky.key];
    // the tower's north room is the open belfry at the top
    if (f.zone.id === 'clocktower_interior') return z < -8 ? ['belfry', rung ? 'noon' : 'storm'] : ['engine', f.sky.key];
    const grove = f.zone.props.some((p) => p.name === 'prop_crystal' && Math.hypot(p.x - x, p.z - z) < 14);
    return [grove ? 'crystal' : 'plain', f.sky.key];
  }

  /** Right before rendering (Game.draw). */
  prepare() {
    this.sky.focus(ORIGIN);
    G.uSee.value.w = G.uInR.value.z = 0;
  }

  // =====================================================================
  // Setup
  // =====================================================================
  private setup(req: BattleRequest) {
    this.req = req;
    this.recruited = [];
    this.feats = { parries: 0, counters: 0, weak: 0, breaks: 0, dmgTaken: 0, partyTurns: 0 };
    this.report = { recruited: [], holdup: null, parries: 0, itemsUsed: 0, duelWon: false };
    this.gauge = 0;
    this.phase2Said = false;
    this.turnNo = 0;
    this.slotBonus.clear();
    this.holdUpSpent = false;
    for (const u of this.units) this.scene.remove(u.obj);
    this.units = [];
    this.fx.clear();
    this.tl.clear();
    const st = State.current;
    const members = st.activeMembers();
    const px = members.length === 1 ? [0] : members.length === 2 ? [-1.9, 1.9] : [-3.4, 0, 3.4];
    members.forEach((m, i) => {
      const u = new BUnit('party', { member: m });
      u.setHome(new THREE.Vector3(px[i], 0, PARTY_Z + (i === 1 ? 0.6 : 0)), Math.PI);
      if (u.hero) u.anim.stance = 'ready';
      u.ap = 1;
      this.units.push(u);
    });
    const n = req.formation.length;
    const ex = n === 1 ? [0] : n === 2 ? [-2.4, 2.4] : [-3.8, 0, 3.8];
    req.formation.forEach((id, i) => {
      const sp = SPECIES[id];
      const u = new BUnit('enemy', { species: sp, hpRatio: i === 0 ? req.leaderHp : 1 });
      const ev = req.event;
      if (ev?.names?.[i]) u.name = ev.names[i]!;
      if (ev?.hushed) u.hushed = true;
      if (ev?.broken) { u.broken = true; u.brk = u.brkMax; }
      u.setHome(new THREE.Vector3(ex[i] * (sp.radius * sp.battleScale > 1 ? 1.3 : 1), 0, ENEMY_Z - (i === 1 && n === 3 ? 0.9 : 0) - (sp.radius * sp.battleScale > 1.2 ? 0.8 : 0)), 0);
      st.bestiary[id].seen = true;
      this.units.push(u);
    });
    for (const u of this.units) this.scene.add(u.obj);
    const [stage, look] = this.place();
    this.stage.show(stage);
    this.sky.set(look, stage === 'belfry');
    for (const c of this.carried) this.fx.lights.remove(c.l);
    this.carried = this.units.filter((u) => u.lamp).map((u) => ({ u, l: this.fx.lights.add(new FakeLight()) }));
    // 부품 effects that act at the start
    if (this.party.some((p) => p.effects.has('startSteam'))) this.gauge = 0.5;

    // initial turn times (CTB)
    for (const u of this.units) u.ct = (100 / u.speed()) * rand(0.15, 0.9);
    if (req.advantage === 'party') {
      this.party.forEach((u, i) => (u.ct = i * 0.01));
      for (const e of this.enemies) { e.ct += 2; e.broken = true; e.brk = e.brkMax; }
    } else if (req.advantage === 'enemy') {
      this.enemies.forEach((u, i) => (u.ct = i * 0.01));
      for (const p of this.party) p.ct += 2;
    }
    this.bui.setUnits(this.units);
    this.bui.refresh();
  }

  // =====================================================================
  // Main flow
  // =====================================================================
  async start(req: BattleRequest): Promise<BattleResult> {
    this.setup(req);
    this.active = true;
    this.game.ui.camera = this.camera;
    this.bui.show(true);
    this.bui.setSpeed(st0().battleSpeed);
    this.bui.setGauge(this.gauge);
    this.updateOrder();

    // intro camera sweep
    this.setCam(new THREE.Vector3(14, 9, 18), new THREE.Vector3(0, 1, 0), 0, true);
    this.setCam(new THREE.Vector3(0, 6.5, 15), new THREE.Vector3(0, 1.2, -1), 2.2);
    await this.tl.wait(0.25);
    if (req.advantage === 'party') { this.game.ui.banner('선제 공격!', '적 전원 브레이크 · 아군 선행동', 'gold'); Sfx.play('advantage'); }
    else if (req.advantage === 'enemy') { this.game.ui.banner('기습당했다!', '적이 먼저 행동한다', 'red'); Sfx.play('ambush'); }
    else { this.game.ui.banner('BATTLE', '', ''); Sfx.play('battle_start'); }
    for (const e of this.enemies) if (e.broken) this.fx.ring(e.centerPos(), { r: 2, c: '#ffd98a', face: true, life: 0.6 });
    this.bui.refresh();
    await this.tl.wait(1.3);
    if (req.event?.duel) await this.tip('duel');

    let result: BattleResult | null = null;
    while (!result) {
      result = this.checkEnd();
      if (result) break;
      const u = this.nextActor();
      u.ct += 100 / u.speed();
      this.updateOrder();
      if (!(await this.turnStart(u))) { result = this.checkEnd(); continue; }
      if (u.side === 'party') {
        this.feats.partyTurns++;
        this.actionTempo = 1;
        this.pulled = false;
        const r = await this.partyTurn(u);
        if (r === 'fled') { result = 'fled'; break; }
        // heavy skills push the next turn back, quick actions and weakness hits pull it forward
        u.ct += (this.actionTempo - 1) * (100 / u.speed());
        const h = await this.maybeHoldUp();
        if (h === 'fled') { result = 'victory'; break; }
      } else {
        await this.enemyTurn(u);
      }
      this.turnEnd(u);
      this.bui.refresh();
      await this.tl.wait(0.15);
      result = this.checkEnd();
    }
    return this.finish(result);
  }

  /** sq03 duel still winnable: no item used yet, not yet won. */
  private get duelOn() { return !!this.req.event?.duel && this.report.itemsUsed === 0 && !this.report.duelWon; }

  /**
   * sq03: while the duel is on, the challenger stands its ground — HP never drops below 30%, so the
   * fight can't end before the third parry and the break. Using an item forfeits the duel and lifts this.
   */
  private duelGuard(u: BUnit) {
    // stays on after the win too: the challenger yields, it isn't knocked out by the rest of the combo
    if (u.side === 'enemy' && this.req.event?.duel && this.report.itemsUsed === 0) u.hp = Math.max(u.hp, Math.ceil(u.maxHp * 0.3));
  }

  private checkEnd(): BattleResult | null {
    if (this.report.duelWon) return 'victory';
    if (this.enemies.every((e) => !e.alive)) return 'victory';
    if (this.party.every((p) => p.ko)) return 'defeat';
    return null;
  }

  private nextActor() {
    let best: BUnit | null = null;
    for (const u of this.units) {
      if (u.removed || (u.side === 'enemy' && u.ko)) continue;
      if (u.side === 'party' && u.ko) continue;
      if (!best || u.ct < best.ct) best = u;
    }
    return best!;
  }

  private computeOrder(n: number, ctOverride?: Map<BUnit, number>) {
    const sim = this.units.filter((u) => u.alive).map((u) => ({ u, ct: ctOverride?.get(u) ?? u.ct, spd: u.speed() }));
    const out: BUnit[] = [];
    for (let i = 0; i < n && sim.length; i++) {
      sim.sort((a, b) => a.ct - b.ct);
      out.push(sim[0].u);
      sim[0].ct += 100 / sim[0].spd;
    }
    return out;
  }

  private current: BUnit | null = null;
  private updateOrder(ctOverride?: Map<BUnit, number>) {
    const list = this.computeOrder(8, ctOverride);
    // slot bonuses: the acting unit already took its slot (turnNo - 1); the rest are upcoming slots
    const cur = !!(this.current && this.current.alive);
    if (cur) list.unshift(this.current!);
    const shown = list.slice(0, 8);
    const bonuses = shown.map((_, i) => (cur && i === 0 ? null : this.bonusAt(this.turnNo + i - (cur ? 1 : 0))));
    this.bui.setOrder(shown, bonuses, !!ctOverride);
  }

  /** Bonus of turn slot n, rolled the first time the slot comes into view (none in the first 2). */
  private bonusAt(n: number): SlotBonus | null {
    if (!this.slotBonus.has(n)) {
      const roll = n < 2 ? null : chance(0.24) ? SLOT_BONUSES[Math.floor(Math.random() * SLOT_BONUSES.length)] : null;
      this.slotBonus.set(n, roll as SlotBonus);
    }
    return this.slotBonus.get(n) ?? null;
  }

  /**
   * FFX-style preview while choosing: the order as it would be after this action (own tempo,
   * plus a delay on the hovered target). Shows who would land on the bonus slots.
   */
  private previewOrder(u: BUnit, tempo: number, target?: BUnit, delay = 0) {
    const m = new Map<BUnit, number>();
    m.set(u, u.ct + (tempo - 1) * (100 / u.speed()));
    if (target && delay) m.set(target, target.ct + (delay / 100) * (100 / target.speed()));
    this.updateOrder(m);
  }

  /** Returns false if the unit cannot act this turn. */
  /** Show a tip the first time its concept comes up (the battle waits on it). */
  private async tip(id: TipId) {
    const seen = State.current.tipsSeen;
    if (seen.has(id)) return;
    seen.add(id);
    await this.bui.tip(TIPS[id]);
  }

  private async turnStart(u: BUnit) {
    // tips raised mid-action (break) wait for the next turn boundary
    if (this.pendingTip) { const t = this.pendingTip; this.pendingTip = null; await this.tip(t); }
    const slot = this.turnNo++;
    this.current = u;
    this.updateOrder();
    if ([...this.slotBonus.values()].some(Boolean)) await this.tip('bonus');
    this.bui.setActive(u);
    if (u.has('overheat')) {
      const d = Math.max(1, Math.round(u.maxHp * (u.effects.has('overheatLight') ? 0.03 : 0.05)));
      u.hp = Math.max(1, u.hp - d); // the boiler scalds but never knocks Kai out
      this.fx.steam(u.centerPos(), 14, 0.6);
      this.game.ui.popup(u.centerPos(), `${d}`, 'dmg burn');
      this.bui.refresh();
      await this.tl.wait(0.3);
    }
    if (u.has('burn')) {
      const d = Math.max(1, Math.round(u.maxHp * 0.06));
      u.hp = Math.max(0, u.hp - d);
      this.duelGuard(u);
      this.fx.impact('fire', u.centerPos(), 0.6);
      this.game.ui.popup(u.centerPos(), `${d}`, 'dmg burn');
      Sfx.play('fire');
      this.bui.refresh();
      if (u.hp <= 0) { await this.ko(u); return false; }
      await this.tl.wait(0.4);
    }
    if (u.broken) {
      this.holdUpSpent = false; // an enemy is getting up: the next full break can hold up again
      u.broken = false;
      u.brk = 0;
      this.setCam(u.centerPos().add(new THREE.Vector3(3, 2, 6)), u.centerPos(), 4);
      this.game.ui.popup(u.topPos(), '기절 중...', 'info');
      u.anim.stunned = true;
      await this.tl.wait(0.8);
      u.anim.stunned = false;
      this.game.ui.popup(u.topPos(), '브레이크 회복', 'info');
      this.bui.refresh();
      await this.tl.wait(0.3);
      return false;
    }
    if (u.side === 'party') u.ap = Math.min(9, u.ap + 1);
    const b = this.slotBonus.get(slot);
    if (b) await this.applySlotBonus(u, b);
    this.bui.refresh();
    return true;
  }

  private async applySlotBonus(u: BUnit, b: SlotBonus) {
    const party = u.side === 'party';
    const label = { heal: 'HP +15%', ap: party ? 'AP +2' : '방어↑', crit: 'CRITICAL', brk: party ? 'BREAK ×2' : '공격↑' }[b];
    this.game.ui.popup(u.topPos(), label, `bonus ${u.side}`, 1.1);
    Sfx.play(party ? 'buff' : 'ui_error');
    if (b === 'heal') this.heal(u, Math.round(u.maxHp * 0.15));
    else if (b === 'ap') { if (party) u.ap = Math.min(9, u.ap + 2); else u.addStatus('defUp', 2); }
    else if (b === 'crit') u.bonus = 'crit';
    else if (party) u.bonus = 'brk';
    else u.addStatus('atkUp', 2);
    this.fx.pillar(u.pos.clone(), party ? 0xffe9a0 : 0xff6a50, 3, u.radius + 0.3, 0.6);
    await this.tl.wait(0.35);
  }

  private turnEnd(u: BUnit) {
    u.bonus = null;
    for (const s of u.statuses) s.turns--;
    u.statuses = u.statuses.filter((s) => s.turns > 0);
    this.current = null;
    this.bui.setActive(null);
  }

  // =====================================================================
  // Party turn
  // =====================================================================
  private async partyTurn(u: BUnit): Promise<'done' | 'fled'> {
    for (;;) {
      this.camCommand(u);
      await this.tip('ap');
      const cmd = await this.chooseCommand(u);
      this.updateOrder(); // drop the hover preview
      if (cmd) this.bui.hideCommand();
      if (!cmd) continue;
      switch (cmd.kind) {
        case 'attack': await this.doAttack(u, cmd.target); return 'done';
        case 'skill': await this.doSkill(u, cmd.skill, cmd.targets); return 'done';
        case 'item': await this.doItem(u, cmd.item, cmd.target); return 'done';
        case 'combo': await this.doCombo(u, cmd.combo, cmd.target); return 'done';
        case 'talk': {
          const consumed = await this.doTalk(u, cmd.target);
          if (consumed) return 'done';
          continue;
        }
        case 'flee': {
          if (await this.doFlee()) return 'fled';
          return 'done';
        }
      }
    }
  }

  private async chooseCommand(u: BUnit): Promise<Cmd | null> {
    const st = State.current;
    const enemies = this.enemies.filter((e) => e.alive);
    const title = `<span style="color:${u.color}">${u.name}</span>의 턴 <span class="ap">AP ${u.ap}</span>`;
    const ev = this.req.event;
    // talking unlocks in the story (m03) — the tutorial talk itself is the exception
    const canTalk = !!st.flag('ch1_tick_recruited') || ev?.scriptTalk === 'tick';
    const combos = this.availableCombos(u);
    const cmds: MenuItem<string>[] = [
      { label: `${icon('cmd', 'attack')}공격`, right: 'AP +1', desc: u.hero?.basicMelee === false || u.species?.archetype === 'wisp' ? '원거리 기본 공격. AP +1' : '기본 공격. AP +1', value: 'attack' },
      { label: `${icon('cmd', 'skill')}스킬`, right: '▶', desc: 'AP를 소모하는 스킬. 사용 중 타이밍 입력(QTE)으로 위력 상승.', value: 'skill' },
      ...(combos.length ? [{ label: `${icon('cmd', 'link')}연계`, right: `${this.gauge.toFixed(1)}칸`, desc: '증기압을 써서 동료와 연계기를 쓴다.', value: 'combo', disabled: !combos.some((c) => c.cost <= this.gauge) }] : []),
      ...(canTalk ? [{ label: `${icon('cmd', 'talk')}대화`, right: '▶', desc: '적과 협상해 동료로 영입을 시도한다. (턴 소모)', value: 'talk' }] : []),
      { label: `${icon('cmd', 'item')}아이템`, right: '▶', desc: '소지품을 사용한다.', value: 'item' },
      { label: `${icon('cmd', 'flee')}도주`, desc: ev?.noFlee ? '이 전투에서는 도망칠 수 없다.' : '전투에서 벗어난다.', value: 'flee', disabled: !!ev?.noFlee },
    ];
    const top = await this.bui.menuSelect<string>(title, cmds, { cancellable: false, startIndex: Math.min(this.lastCmd[u.uid] ?? 0, cmds.length - 1), ring: u,
      onHover: (v) => this.previewOrder(u, v === 'attack' ? tempoOf(BASIC_ATTACK) : v === 'item' ? tempoOf(null) : 1) });
    this.lastCmd[u.uid] = cmds.findIndex((c) => c.value === top);
    const pickEnemy = async (sk: SkillDef = BASIC_ATTACK) => {
      const t = await this.bui.selectTarget(enemies, { camera: this.camera, onHover: (x) => {
        if (x === 'all') return;
        this.camTarget(u, x);
        this.previewOrder(u, tempoOf(sk), x, sk.delay ?? 0);
      } });
      return t === 'all' ? null : t;
    };
    if (top === 'combo') {
      const c = await this.bui.menuSelect<Combo>('연계기', combos.map((x) => ({ label: x.name, right: `${x.cost}칸`, desc: x.desc, disabled: x.cost > this.gauge, value: x })));
      if (!c) return null;
      const t = await pickEnemy();
      return t ? { kind: 'combo', combo: c, target: t } : null;
    }
    if (top === 'attack') {
      const t = await pickEnemy();
      return t ? { kind: 'attack', target: t } : null;
    }
    if (top === 'skill') {
      const items: MenuItem<SkillDef>[] = u.skills.map((id) => SKILLS[id]).filter(Boolean).map((base) => {
        // 회로 결합 shows the spell the stored sigils make; 방열 일섬 shows the heat it would vent
        const fused = base.fuse ? (u.sigils.length === 2 ? fuseSkill(u.sigils[0], u.sigils[1]) : null) : null;
        const sk = fused ?? base;
        const extra = base.fuse
          ? (fused ? ` <span class="kw">${u.sigils.map((e) => ELEMENT_NAME[e]).join('+')} → ${fused.name}</span>` : ' <span class="dim">(서로 다른 각인 2개 필요)</span>')
          : base.vent ? ` <span class="kw">열압 ${Math.round(u.heat)}%</span>` : '';
        const tempo = tempoOf(sk);
        const tags = [ELEMENT_NAME[sk.element], sk.qte ? `QTE ${sk.qte}회` : '', sk.delay ? '지연' : '', tempo > 1 ? '다음 턴 늦음' : ''].filter(Boolean).join(' · ');
        return {
          label: `${icon('el', sk.element)}${base.fuse && fused ? fused.name : sk.name}`,
          right: `${sk.ap} AP`,
          desc: `${sk.desc}${extra} <span class="dim">[${tags}]</span>`,
          disabled: sk.ap > u.ap || (base.fuse && !fused),
          value: sk,
        };
      });
      const sk = await this.bui.menuSelect<SkillDef>(`${u.name} · 스킬`, items, { onHover: (v) => this.previewOrder(u, tempoOf(v)) });
      if (!sk) { this.updateOrder(); return null; }
      if (sk.target === 'enemy') {
        const t = await pickEnemy(sk);
        return t ? { kind: 'skill', skill: sk, targets: [t] } : null;
      }
      if (sk.target === 'allEnemies') {
        const t = await this.bui.selectTarget(enemies, { all: true, camera: this.camera, onHover: () => this.camOverview() });
        return t ? { kind: 'skill', skill: sk, targets: enemies } : null;
      }
      if (sk.target === 'allAllies') {
        const allies = this.party.filter((p) => !p.ko);
        const t = await this.bui.selectTarget(allies, { all: true, camera: this.camera, onHover: () => this.camParty() });
        return t ? { kind: 'skill', skill: sk, targets: allies } : null;
      }
      if (sk.target === 'self') return { kind: 'skill', skill: sk, targets: [u] };
      const allies = this.party.filter((p) => !p.ko);
      const t = await this.bui.selectTarget(allies, { camera: this.camera, onHover: () => this.camParty() });
      return t && t !== 'all' ? { kind: 'skill', skill: sk, targets: [t] } : null;
    }
    if (top === 'talk') {
      const t = await pickEnemy();
      if (t?.hushed) { this.game.ui.toast(`${t.name}: …대답이 없다. (정숙 침이 꽂혀 있다)`, 'red'); return null; }
      return t ? { kind: 'talk', target: t } : null;
    }
    if (top === 'item') {
      const items = Object.entries(st.inventory).filter(([, n]) => n > 0).map(([id, n]) => ({
        label: `${icon('item', id, ITEMS[id].icon)} ${ITEMS[id].name}`, right: `×${n}`, desc: ITEMS[id].desc, value: id,
      }));
      if (!items.length) { this.game.ui.toast('사용할 아이템이 없다'); return null; }
      const id = await this.bui.menuSelect<string>('아이템', items);
      if (!id) return null;
      const def = ITEMS[id];
      const cands = this.party.filter((p) => (def.target === 'allyKO' ? p.ko : !p.ko));
      if (!cands.length) { this.game.ui.toast('대상이 없다'); return null; }
      const t = await this.bui.selectTarget(cands, { camera: this.camera, onHover: () => this.camParty() });
      return t && t !== 'all' ? { kind: 'item', item: id, target: t } : null;
    }
    if (top === 'flee') return { kind: 'flee' };
    return null;
  }

  // =====================================================================
  // Party actions
  // =====================================================================
  private isRanged(u: BUnit) {
    if (u.hero) return !u.hero.basicMelee;
    return u.species?.archetype === 'wisp';
  }

  private async doAttack(u: BUnit, target: BUnit) {
    this.actionTempo = tempoOf(BASIC_ATTACK);
    await this.performSkill(u, BASIC_ATTACK, [target], this.isRanged(u));
    u.ap = Math.min(9, u.ap + 1);
    await this.addHeat(u, 8);
    this.bui.refresh();
  }

  private async doSkill(u: BUnit, sk: SkillDef, targets: BUnit[]) {
    u.ap -= sk.ap;
    this.actionTempo = tempoOf(sk);
    this.bui.refresh();
    if (sk.qte > 0) await this.tip('qte');
    if (sk.vent) await this.tip('heat');
    await this.bui.cutIn({ unit: u, title: sk.name, sub: sk.fuse ? `${u.name} · 회로 결합` : u.name });
    const vented = sk.vent ? u.heat : 0;
    await this.performSkill(u, sk.vent ? { ...sk, power: sk.power + (vented / 100) * 2.6 } : sk, targets, !sk.melee);
    if (sk.vent) { u.heat = 0; if (vented >= 50) this.game.ui.popup(u.topPos(), `방열 ${Math.round(vented)}%`, 'buff'); }
    else if (sk.heat !== undefined && sk.heat < 0) { if (u.hero?.id === 'kai') { u.heat = Math.max(0, u.heat + sk.heat); this.game.ui.popup(u.topPos(), `열압 ${sk.heat}`, 'buff'); } }
    else await this.addHeat(u, sk.heat ?? sk.ap * 12);
    if (sk.fuse) u.sigils = [];
    else if (u.hero?.id === 'lyra' && sk.kind === 'magic' && SIGIL_ELEMENTS.includes(sk.element)) {
      const first = !u.sigils.length;
      u.sigils = [...u.sigils, sk.element].slice(-2);
      this.game.ui.popup(u.topPos(), `각인 · ${ELEMENT_NAME[sk.element]}`, 'buff');
      if (first) this.pendingTip ??= 'circuit';
    }
    this.bui.refresh();
  }

  // =====================================================================
  // 증기압 게이지 · 연계기
  // =====================================================================
  private addGauge(v: number) {
    if (!State.current.flag('ch1_gauge') || v <= 0) return;
    const k = this.party.some((p) => p.effects.has('gaugeGain')) ? 1.15 : 1;
    const before = Math.floor(this.gauge);
    this.gauge = Math.min(3, this.gauge + v * k);
    if (Math.floor(this.gauge) > before) Sfx.play('buff');
    this.bui.setGauge(this.gauge);
  }

  /** Combos `u` can start now (both members standing, unlocked in the story). */
  private availableCombos(u: BUnit): Combo[] {
    const st = State.current;
    if (!st.flag('ch1_gauge')) return [];
    const up = (id: string) => this.party.some((p) => p.pid === id && !p.ko);
    const out: Combo[] = [];
    if (up('kai') && up('lyra') && (u.pid === 'kai' || u.pid === 'lyra')) {
      out.push({ id: 'steam_circuit', name: '증기 회로참', cost: 2, partner: u.pid === 'kai' ? 'lyra' : 'kai',
        desc: '리라가 칼날에 회로를 새기고 카이가 벤다. 5연격. 리라의 각인 하나를 써서 그 속성으로 바뀐다.' });
    }
    if (st.flag('combo_gear_gust') && up('kai') && up('cograt') && (u.pid === 'kai' || u.pid === 'cograt')) {
      out.push({ id: 'gear_gust', name: '톱니 돌풍', cost: 1, partner: u.pid === 'kai' ? 'cograt' : 'kai',
        desc: '티크가 발밑을 돌며 물고 카이가 올려벤다. 4연격 + 지연.' });
    }
    return out;
  }

  private async doCombo(u: BUnit, c: Combo, target: BUnit) {
    this.gauge -= c.cost;
    this.bui.setGauge(this.gauge);
    this.actionTempo = 1;
    const kai = this.party.find((p) => p.pid === 'kai')!;
    const partner = this.party.find((p) => p.pid === (c.id === 'steam_circuit' ? 'lyra' : 'cograt'))!;
    await this.tip('combo');
    await this.bui.cutIn({ unit: partner, title: c.name, sub: `${partner.name} + ${kai.name}` }, 0.35);
    await this.bui.cutIn({ unit: kai, title: c.name, sub: '연계' }, 0.4);
    partner.anim.play(partner.hero ? 'cast' : 'attack', 1.2);
    let sk: SkillDef;
    if (c.id === 'steam_circuit') {
      // the first stored sigil re-elements the blade
      const el = partner.sigils.shift() ?? 'aether';
      sk = { id: 'combo_steam_circuit', name: c.name, desc: '', ap: 0, target: 'enemy', kind: 'phys', element: el, power: 0.6, hits: 5, qte: 3, breakPower: 40 / 5, anim: 'slash', melee: true };
    } else {
      sk = { id: 'combo_gear_gust', name: c.name, desc: '', ap: 0, target: 'enemy', kind: 'phys', element: 'phys', power: 0.5, hits: 4, qte: 2, breakPower: 6, anim: 'slash', melee: true, delay: 20 };
    }
    await this.performSkill(kai, sk, [target], false);
    this.bui.refresh();
  }

  /** Kai's 열압: at 100 the boiler overheats (공격 ×1.35, scalds 5% HP a turn, 2 turns), then resets. */
  private async addHeat(u: BUnit, v: number) {
    if (u.hero?.id !== 'kai' || u.has('overheat')) return;
    u.heat = Math.min(100, u.heat + v * (u.effects.has('heatGain') ? 1.2 : 1));
    if (u.heat < 100) return;
    u.heat = 0;
    u.addStatus('overheat', 3);
    Sfx.play('fire');
    this.fx.steam(u.centerPos(), 26, 0.8);
    await this.bui.cutIn({ unit: u, title: '과열', sub: '공격 ×1.35 · 매 턴 HP 5% 소모' }, 0.45);
    if (!State.current.tipsSeen.has('heat')) this.pendingTip ??= 'heat';
  }

  /** Shared choreography for attacks / skills with QTE. */
  private async performSkill(u: BUnit, sk: SkillDef, targets: BUnit[], ranged: boolean) {
    const alive = () => targets.filter((t) => t.alive || (sk.kind !== 'phys' && sk.kind !== 'magic' && !t.ko));
    const isOffense = sk.kind === 'phys' || sk.kind === 'magic';
    const main = targets[0];
    const element: Element = sk.id === 'attack' ? (u.hero?.basicElement ?? (u.species?.archetype === 'wisp' ? 'fire' : 'phys')) : sk.element;
    const kind = sk.id === 'attack' && this.isRanged(u) ? 'magic' : sk.kind;
    // approach
    if (isOffense && !ranged) {
      const dest = sk.target === 'allEnemies'
        ? new THREE.Vector3(0, 0, ENEMY_Z + 3.2)
        : main.home.clone().add(new THREE.Vector3(0, 0, 1.3 + main.radius + u.radius));
      this.camAction(u, main);
      await this.moveUnit(u, dest, 0.38, sk.target === 'allEnemies' ? new THREE.Vector3(0, 0, ENEMY_Z) : main.pos);
    } else {
      this.camAction(u, main);
      await this.tl.wait(0.2);
    }

    const qte = sk.qte > 0 ? new QteSession(this.tl, this.diff) : null;
    if (qte) this.sessions.push(qte);
    for (let h = 0; h < sk.hits; h++) {
      if (!alive().length && isOffense) break;
      let grade: QteGrade | null = null;
      if (qte && h < sk.qte) {
        const lead = h === 0 ? 0.8 : 0.55;
        const tEnd = this.tl.time + lead;
        const anchorUnit = isOffense ? alive()[0] ?? main : u;
        const ring = this.bui.ring(() => anchorUnit.centerPos(), tEnd, lead, 'qte');
        if (h === 0) u.anim.play(ranged || !isOffense ? 'cast' : 'charge', ranged || !isOffense ? 0.6 : 1.2);
        grade = await new Promise<QteGrade>((res) => qte.add(tEnd, res));
        ring.result(grade === 'perfect' ? 'PERFECT' : grade === 'good' ? 'GOOD' : 'MISS', grade);
        Sfx.play(grade === 'perfect' ? 'qte_perfect' : grade === 'good' ? 'qte_good' : 'qte_miss');
        if (grade === 'perfect') Input.rumble(0, 0.6, 70);
        this.addGauge(grade === 'perfect' ? 0.15 : grade === 'good' ? 0.05 : 0);
      }
      const mult = grade ? QTE_MULT[grade] : 1;
      // strike
      const clip = this.strikeClip(u, sk, h, ranged);
      u.anim.release();
      u.anim.play(clip.name, clip.speed);
      await this.tl.wait(clip.hitAt);
      if (ranged && isOffense) {
        const from = this.castPoint(u);
        const tgt = alive();
        Sfx.play('magic');
        await Promise.all(tgt.map((t) => this.fx.shot(from, t.centerPos(), { c: ELEMENT_COLOR[element], dur: 0.32, size: 0.22, arc: 0.8 })));
      } else if (!isOffense) {
        Sfx.play(sk.kind === 'heal' ? 'heal' : 'buff');
      } else {
        Sfx.play(sk.anim === 'heavy' || sk.anim === 'thrust' ? 'swing_heavy' : 'swing');
        const yaw = u.obj.rotation.y;
        const last = h === sk.hits - 1 && sk.hits > 1;
        // the blade's path: level for a heavy swing, an uppercut to end a string, crossing cuts before it
        const tilt = clip.name === 'heavy' ? 0.05 : clip.name === 'slash3' ? 1.45 : h % 2 ? -0.35 : 0.3;
        this.fx.slash(u.pos.clone().add(new THREE.Vector3(Math.sin(yaw) * 0.35, 0.95, Math.cos(yaw) * 0.35)), { yaw, tilt, size: last || clip.name === 'heavy' ? 2 : 1.6, rev: h % 2 === 1, c: ELEMENT_COLOR[element], life: 0.28 });
      }
      for (const t of alive()) {
        if (isOffense) {
          this.hitUnit(u, t, { kind: kind as 'phys' | 'magic', element, power: sk.power, mult, brk: sk.breakPower * (grade === 'perfect' ? 1.5 : 1) });
          // 분광 화살: the split light shows one weak spot
          if (sk.id === 'spectrum_dart' && t.species) {
            const b = State.current.bestiary[t.species.id];
            const hidden = (Object.keys(t.species.affinity) as Element[]).filter((k) => !b.known.includes(k));
            if (hidden.length) { b.known.push(hidden[0]); this.bui.refreshAffinity(); this.game.ui.popup(t.topPos(), `약점 발견 · ${ELEMENT_NAME[hidden[0]]}`, 'info'); }
          }
          if (sk.delay && h === 0 && t.alive) {
            t.ct += (sk.delay / 100) * (100 / t.speed());
            this.game.ui.popup(t.topPos().add(new THREE.Vector3(0, 0.4, 0)), 'DELAY', 'info');
            this.updateOrder();
          }
          if (sk.status && !sk.status.self && t.alive && chance(sk.status.chance)) {
            t.addStatus(sk.status.id, sk.status.turns);
            this.game.ui.popup(t.topPos(), sk.status.id === 'burn' ? '화상' : '상태 이상', 'info');
          }
        } else if (sk.kind === 'heal') {
          const amt = Math.round(u.stats.mag * sk.power * 2.4 * mult + 10);
          this.heal(t, amt);
        } else if (sk.kind === 'buff' && sk.status) {
          t.addStatus(sk.status.id, sk.status.turns + (grade === 'perfect' ? 1 : 0));
          if (sk.id === 'wind_up') t.addStatus('atkUp', sk.status.turns);
          if (sk.id === 'iron_shell') t.addStatus('defUp', sk.status.turns);
          this.fx.pillar(t.pos.clone(), sk.status.id === 'defUp' || sk.status.id === 'guard' ? 0x8fe8ff : 0xffc46b, 3, 0.7, 0.8);
          this.game.ui.popup(t.topPos(), `${statusLabel(sk.status.id)}`, 'buff');
        }
      }
      this.bui.refresh();
      await this.tl.wait(Math.max(0.12, clip.rest));
    }
    if (qte) { qte.dispose(); this.sessions = this.sessions.filter((s) => s !== qte); }
    if (sk.status?.self && sk.kind !== 'buff') u.addStatus(sk.status.id, sk.status.turns);
    await this.tl.wait(0.2);
    if (isOffense && !ranged) await this.returnHome(u);
    else this.faceHome(u);
  }

  private strikeClip(u: BUnit, sk: SkillDef, h: number, ranged: boolean) {
    if (ranged || sk.anim === 'cast' || sk.kind === 'heal' || sk.kind === 'buff') return { name: 'cast', speed: 1.3, hitAt: 0.34, rest: 0.25 };
    if (!u.hero) return { name: 'attack', speed: 1.1, hitAt: 0.3, rest: 0.25 };
    if (sk.anim === 'thrust') return { name: 'thrust', speed: 1, hitAt: 0.32, rest: 0.3 };
    if (sk.anim === 'heavy') return { name: 'heavy', speed: 1, hitAt: 0.5, rest: 0.35 };
    if (sk.anim === 'spin') return [{ name: 'heavy', speed: 1.2, hitAt: 0.42, rest: 0.2 }, { name: 'slash1', speed: 1, hitAt: 0.2, rest: 0.15 }, { name: 'slash2', speed: 1, hitAt: 0.2, rest: 0.2 }][h % 3];
    return [{ name: 'slash1', speed: 1, hitAt: 0.2, rest: 0.15 }, { name: 'slash2', speed: 1, hitAt: 0.2, rest: 0.15 }, { name: 'slash3', speed: 1, hitAt: 0.27, rest: 0.25 }][h % 3];
  }

  private castPoint(u: BUnit) {
    const tip = u.anim.rig.get('staff_tip') ?? u.anim.rig.get('flame') ?? u.anim.rig.get('weapon');
    const p = new THREE.Vector3();
    if (tip) tip.getWorldPosition(p);
    else p.copy(u.centerPos());
    return p;
  }

  private async doItem(u: BUnit, id: string, t: BUnit) {
    this.actionTempo = tempoOf(null);
    const def = ITEMS[id];
    if (!State.current.useItem(id)) return;
    this.report.itemsUsed++;
    if (this.req.event?.duel && this.report.itemsUsed === 1 && !this.report.duelWon) {
      const e = this.enemies.find((x) => x.alive);
      if (e) { await this.bui.say(e.name, '물약을 썼군. 이번 대결은 무효다 — 다음에 다시 와라.', e.color, e.pid); this.bui.closeDialog(); }
    }
    this.game.ui.moveName(`${icon('item', id, def.icon)} ${def.name}`);
    u.anim.play('item');
    await this.tl.wait(0.35);
    if (def.revive && t.ko) {
      t.hp = Math.round(t.maxHp * def.revive);
      t.anim.release();
      t.anim.action = null;
      t.anim.model.rotation.set(0, 0, 0);
      this.fx.pillar(t.pos.clone(), 0xffe9a0, 4, 0.9, 1.1);
      this.game.ui.popup(t.topPos(), '부활!', 'heal');
      Sfx.play('heal');
    }
    if (def.heal) this.heal(t, def.heal);
    if (def.ap) {
      t.ap = Math.min(9, t.ap + def.ap);
      this.fx.pillar(t.pos.clone(), 0xbff6ff, 3, 0.7, 0.8);
      this.game.ui.popup(t.topPos(), `AP +${def.ap}`, 'buff');
      Sfx.play('buff');
    }
    this.bui.refresh();
    await this.tl.wait(0.6);
  }

  private async doTalk(u: BUnit, e: BUnit, cornered = false): Promise<boolean> {
    // two-shot camera
    const mid = u.pos.clone().lerp(e.pos, 0.5);
    this.setCam(mid.clone().add(new THREE.Vector3(6.5, 2.4, 1.5)), mid.clone().add(new THREE.Vector3(0, 1.1, 0)), 4);
    u.anim.play('talk');
    e.anim.play('talk');
    await this.tip('talk');
    const allies = this.party.filter((p) => !p.ko && p !== u);
    const holdupBonus = cornered && this.party.some((p) => p.effects.has('holdupTalk')) ? 0.15 : 0;
    const res = await negotiate(this.bui, u, e, State.current.difficulty !== 'hard', { cornered, allies, bonus: holdupBonus, script: this.req.event?.scriptTalk });
    const st = State.current;
    switch (res.outcome) {
      case 'blocked':
        return false;
      case 'joined': {
        const sp = e.species!;
        const r = st.recruit(sp.id, e.level);
        this.recruited.push(sp.id);
        this.fx.pillar(e.pos.clone(), 0xb8ffef, 6, 1.3, 1.6);
        Sfx.play('recruit');
        if (r.absorbed) {
          this.game.ui.banner(`${josa(sp.name, '이', '가')} 동료에게 합류!`, `같은 종족 동료 흡수 · EXP +${r.xp}${r.levelUp ? ` · Lv${r.levelUp.from}→${r.levelUp.to}` : ''}`, 'cyan', 2000);
        } else {
          this.game.ui.banner(`${josa(sp.name, '이', '가')} 동료가 되었다!`, r.member && st.active.includes(sp.id) ? '파티에 합류했다 (다음 전투부터 참가)' : '대기 멤버로 합류했다 (메뉴에서 편성)', 'cyan', 2000);
        }
        await this.vanish(e);
        break;
      }
      case 'left':
        this.game.ui.banner(`${josa(e.name, '은', '는')} 떠나버렸다...`, '', '', 1400);
        await this.vanish(e);
        break;
      case 'angry':
        e.addStatus('enraged', 3);
        e.ct = Math.min(e.ct, this.nextActor().ct - 0.01);
        this.game.ui.popup(e.topPos(), '격노!', 'dmg');
        Sfx.play('talk_fail');
        break;
      case 'failed':
        break;
    }
    this.updateOrder();
    this.bui.refresh();
    return true;
  }

  private async vanish(e: BUnit) {
    const from = e.obj.scale.x;
    const p0 = e.pos.y;
    await this.tl.tween(0.9, (k) => {
      e.obj.scale.setScalar(from * (1 - k * 0.9));
      e.pos.y = p0 + k * 2;
    }, easeInOutQuad);
    e.removed = true;
    e.obj.visible = false;
    if (e.ui.plate) e.ui.plate.style.display = 'none';
  }

  // =====================================================================
  // Hold up (Persona-style): every enemy still standing is broken after a party action
  // =====================================================================
  private async maybeHoldUp(): Promise<'done' | 'fled' | null> {
    const foes = this.enemies.filter((e) => e.alive);
    // a first strike breaks everyone for free — the hold-up has to be earned by breaking someone here
    if (this.report.duelWon || !State.current.flag('ch1_holdup') || this.holdUpSpent || !foes.length || !foes.every((e) => e.broken) || this.feats.breaks === 0) return null;
    // a gated creature (the bell) only gives in once it's been worn down to half
    if (foes.some((e) => e.species!.talkGate === 'brokenOrHalf' && e.hp > e.maxHp * 0.5)) return null;
    this.holdUpSpent = true;
    const party = this.party.filter((p) => !p.ko);
    // the party closes in around the enemies
    this.camOverview();
    await Promise.all(party.map((p, i) => this.moveUnit(p, new THREE.Vector3((i - (party.length - 1) / 2) * 2.6, 0, ENEMY_Z + 3.4), 0.3, this.enemyCenter())));
    await this.tip('holdup');
    const cut = await this.bui.holdUp(party);
    const talkable = foes.filter((e) => !e.hushed);
    const loot = foes.reduce((s, e) => s + e.species!.money, 0);
    const choice = await this.bui.menuAt<string>('Hold Up', [
      { label: '총공격', right: '전원', desc: '파티 전원이 덤벼들어 적 전체에 큰 피해. 마지막에 타이밍을 맞추면 위력 상승.', value: 'allout' },
      { label: '포위 협상', right: '▶', desc: '도망칠 곳 없는 적과 협상한다. 영입 확률 +25%, 화를 내도 달아나거나 격노하지 않는다.', value: 'talk', disabled: !talkable.length },
      { label: '갈취', right: `${gearIcon()} ~${Math.round(loot * 1.5)}`, desc: '기어와 물건을 받아내고 놓아준다. 전투가 끝나지만 경험치는 없다.', value: 'extort' },
      { label: '그대로 계속', desc: '포위를 풀고 전투를 계속한다.', value: 'none' },
    ], 40, 0.55, { cancellable: false });
    await cut.close();
    this.report.holdup = choice as BattleReport['holdup'];
    if (choice === 'allout') await this.allOutAttack(party, foes);
    else if (choice === 'talk') {
      const target = talkable.length === 1 ? talkable[0] : await this.bui.selectTarget(talkable, { camera: this.camera, onHover: (x) => x !== 'all' && this.camTarget(party[0], x) });
      if (target && target !== 'all') {
        const talker = party.find((p) => p.hero?.id === 'kai') ?? party[0];
        for (const [who, text] of this.req.event?.lines?.cornered ?? []) {
          await this.bui.say(who, text, '', who === target.name ? target.pid : who === '카이' ? 'kai' : '');
        }
        this.bui.closeDialog();
        await this.doTalk(talker, target, true);
      }
    } else if (choice === 'extort') {
      await this.extort(foes);
      return 'fled';
    }
    for (const p of party) await this.returnHome(p);
    this.updateOrder();
    this.bui.refresh();
    return 'done';
  }

  private async allOutAttack(party: BUnit[], foes: BUnit[]) {
    Sfx.play('counter');
    const c = this.enemyCenter();
    this.setCam(c.clone().add(new THREE.Vector3(0, 6, 9)), c.clone().add(new THREE.Vector3(0, 1, 0)), 3);
    // a brawl cloud: everyone dashes through the pack, slashes everywhere
    for (let k = 0; k < 14; k++) {
      const p = party[k % party.length];
      const t = foes[k % foes.length];
      const yaw = rand(0, Math.PI * 2);
      p.pos.copy(t.pos).add(new THREE.Vector3(Math.sin(yaw) * (t.radius + 0.8), 0, Math.cos(yaw) * (t.radius + 0.8)));
      p.obj.rotation.y = yaw + Math.PI;
      p.anim.play(['slash1', 'slash2', 'slash3'][k % 3], 1.6);
      const at = t.centerPos();
      this.fx.slash(at, { yaw: rand(0, TAU), tilt: rand(-1.2, 1.2), size: rand(1.4, 2.4), c: pick(['#f2c94c', '#ffb060', '#fff0c0']), rev: k % 2 === 1, life: 0.24 });
      this.fx.burst(t.pos.clone().setY(0.5), { n: 7, kind: 'puff', c: ['#fbf3e2', '#d8c49a'], a: 0.92, s: [0.8, 1.7], grow: 1.7, life: [0.3, 0.6], v: [0.6, 2], r: 0.6 });
      this.fx.spark(at, '#ffe9b0', 0.8);
      Sfx.play(k % 3 === 2 ? 'hit_heavy' : 'hit');
      this.shake = 0.2;
      await this.tl.wait(0.08);
    }
    // finishing beat: one QTE for the final blow
    const qte = new QteSession(this.tl, this.diff);
    this.sessions.push(qte);
    const tEnd = this.tl.time + 0.8;
    const ring = this.bui.ring(() => c.clone().add(new THREE.Vector3(0, 1.2, 0)), tEnd, 0.8, 'qte');
    const grade = await new Promise<QteGrade>((res) => qte.add(tEnd, res));
    ring.result(grade === 'perfect' ? 'PERFECT' : grade === 'good' ? 'GOOD' : 'MISS', grade);
    qte.dispose();
    this.sessions = this.sessions.filter((x) => x !== qte);
    void this.bui.inkWord('Finish');
    this.game.ui.flash('#fff', 140);
    for (const t of foes) for (const p of party) {
      this.hitUnit(p, t, { kind: p.stats.mag > p.stats.atk ? 'magic' : 'phys', element: p.hero?.basicElement ?? 'phys', power: 1.5, mult: QTE_MULT[grade], brk: 0 });
    }
    await this.tl.wait(0.8);
  }

  private async extort(foes: BUnit[]) {
    const st = State.current;
    const money = Math.round(foes.reduce((s, e) => s + e.species!.money, 0) * rand(1.2, 1.5));
    const got: string[] = [];
    for (const e of foes) {
      const d = e.species!.drops[0];
      if (d) { st.addItem(d.item); got.push(`${icon('item', d.item, ITEMS[d.item].icon)} ${ITEMS[d.item].name}`); }
    }
    st.money += money;
    Sfx.play('chest');
    this.game.ui.banner('갈취 성공', `${gearIcon()} ${money} 기어${got.length ? ' · ' + got.join(' · ') : ''}`, 'gold', 2200);
    await Promise.all(foes.map((e) => this.vanish(e)));
  }

  private async doFlee(): Promise<boolean> {
    const elite = this.enemies.some((e) => e.alive && e.species?.tier === 'elite');
    const p = clamp(0.6 + (this.req.advantage === 'party' ? 0.2 : 0) - (elite ? 0.35 : 0), 0.1, 0.95);
    this.game.ui.moveName('도주');
    if (Math.random() < p) {
      Sfx.play('dodge');
      for (const u of this.party) if (!u.ko) { u.obj.rotation.y = 0; u.anim.speed = 6; }
      await this.tl.tween(0.6, (k) => { for (const u of this.party) if (!u.ko) u.pos.z = u.home.z + k * 6; });
      return true;
    }
    this.game.ui.banner('도주 실패!', '', 'red', 900);
    Sfx.play('ui_error');
    await this.tl.wait(0.8);
    return false;
  }

  // =====================================================================
  // Enemy turn
  // =====================================================================
  private chooseMove(e: BUnit): EnemyMove {
    const phase = e.hp > e.maxHp * 0.6 ? 1 : 2;
    const once = e.species!.moves.find((m) => m.onceBelow && e.hp < e.maxHp * m.onceBelow && !e.usedOnce.has(m.id));
    if (once) { e.usedOnce.add(once.id); return once; }
    const moves = e.species!.moves.filter((m) => {
      if (m.phase && m.phase !== phase) return false;
      if (m.onceBelow) return false;
      if (m.kind !== 'self') return true;
      if (m.heal) return e.hp < e.maxHp * 0.5;
      if (m.status) return !e.has(m.status.id);
      return true;
    });
    const total = moves.reduce((s, m) => s + m.weight, 0);
    let r = Math.random() * total;
    for (const m of moves) { r -= m.weight; if (r <= 0) return m; }
    return moves[0];
  }

  private pickTarget(): BUnit {
    const alive = this.party.filter((p) => !p.ko);
    const guard = alive.find((p) => p.has('guard'));
    if (guard && chance(0.8)) return guard;
    const w = alive.map((p) => 1 + (1 - p.hp / p.maxHp) * 1.2);
    let r = Math.random() * w.reduce((a, b) => a + b, 0);
    for (let i = 0; i < alive.length; i++) { r -= w[i]; if (r <= 0) return alive[i]; }
    return alive[0];
  }

  private async enemyTurn(e: BUnit) {
    const lines = this.req.event?.lines;
    if (lines?.p2 && !this.phase2Said && e.hp <= e.maxHp * 0.6) {
      this.phase2Said = true;
      await this.bui.say(e.name, lines.p2, e.color, e.pid);
      this.bui.closeDialog();
    }
    const mv = this.chooseMove(e);
    e.anim.aim?.(mv);
    if (mv.kind !== 'self') await this.tip('parry');
    if (mv.jump) await this.tip('jump');
    this.game.ui.moveName(`${e.name} · ${mv.name}${mv.jump ? ' <span class="jump-tag">JUMP</span>' : ''}`, 'enemy');
    if (mv.kind === 'self') {
      this.setCam(e.centerPos().add(new THREE.Vector3(2.5, 1.5, 5)), e.centerPos(), 4);
      await e.anim.play('cast');
      if (mv.heal) this.heal(e, Math.round(e.maxHp * mv.heal));
      if (mv.status) {
        e.addStatus(mv.status.id, mv.status.turns);
        this.fx.pillar(e.pos.clone(), mv.status.id === 'defUp' ? 0x8fe8ff : 0xff7a2a, 4, e.radius + 0.4, 0.9);
        this.game.ui.popup(e.topPos(), statusLabel(mv.status.id), 'buff');
        Sfx.play('buff');
      }
      this.bui.refresh();
      await this.tl.wait(0.5);
      return;
    }

    const alive = this.party.filter((p) => !p.ko);
    if (!alive.length) return;
    const main = mv.allTargets ? alive[Math.floor(alive.length / 2)] : this.pickTarget();
    const targets = mv.allTargets ? alive : [main];
    this.camDefend(mv.allTargets ? null : main, e);
    await this.tl.wait(0.45);

    if (mv.kind === 'melee') {
      const dest = mv.allTargets
        ? new THREE.Vector3(0, 0, PARTY_Z - 2.6 - e.radius)
        : main.home.clone().add(new THREE.Vector3(0, 0, -(1.2 + e.radius + main.radius)));
      await this.moveUnit(e, dest, 0.6, mv.allTargets ? new THREE.Vector3(0, 0, PARTY_Z) : main.pos);
      this.camDefend(mv.allTargets ? null : main, e);
    }

    // wind-up (randomized: read the tell!)
    const diff = DIFFICULTY[this.diff];
    const windup = rand(mv.windup[0], mv.windup[1]);
    e.anim.play('windup', 0.5 / windup);
    const t0 = this.tl.time + windup;
    const hitTimes = spaceHits(mv.hits).map((h) => t0 + h);
    const def = new DefenseSession(this.tl, this.diff, !!mv.jump);
    this.sessions.push(def);
    this.bui.showDefHint(true, !!mv.jump);
    def.onWhiff = (kind) => {
      for (const t of targets) {
        if (t.ko) continue;
        if (kind === 'jump') void this.hop(t, 0.5);
        else t.anim.play(kind === 'parry' ? 'parry' : 'sidestep', 1.4);
      }
    };
    const showRing = diff.showRing && State.current.showParryRing;
    const results: DefenseResult[] = [];
    const anchor = mv.allTargets ? () => new THREE.Vector3(0, 1.2, PARTY_Z) : () => main.centerPos();
    const rings = hitTimes.map((ht) => (showRing ? this.bui.ring(anchor, ht, 0.7, mv.jump ? 'jump' : 'parry') : null));

    hitTimes.forEach((ht, i) => {
      // strike visuals scheduled to land on time
      if (mv.kind === 'melee') {
        this.tl.wait(Math.max(0, ht - 0.08 - this.tl.time)).then(() => { e.anim.release(); e.anim.play('strike'); });
      } else {
        const travel = 0.38;
        this.tl.wait(Math.max(0, ht - travel - 0.1 - this.tl.time)).then(() => {
          e.anim.play(i === 0 ? 'cast' : 'strike', 1.4);
        });
        this.tl.wait(Math.max(0, ht - travel - this.tl.time)).then(() => {
          const from = this.castPoint(e);
          for (const t of targets) void this.fx.shot(from, t.centerPos(), { c: ELEMENT_COLOR[mv.element], dur: travel, size: 0.26, arc: 0.6 });
        });
      }
      // hard mode tell: a quick glint just before impact
      if (!showRing) {
        this.tl.wait(Math.max(0, ht - 0.32 - this.tl.time)).then(() => {
          this.fx.star(e.centerPos().add(new THREE.Vector3(0, 0.4, 0.4 + e.radius)), 1.3, 0.22);
          e.flashT = 0.1;
        });
      }
      // a ground shockwave rolls out under the party on impact
      if (mv.jump) {
        this.tl.wait(Math.max(0, ht - 0.05 - this.tl.time)).then(() => {
          this.fx.ring(new THREE.Vector3(0, 0.12, PARTY_Z - 1), { r: 6.5, c: '#ffb36a', life: 0.5, w: 0.12, from: 0.25, k: 2.4 });
          this.fx.ring(new THREE.Vector3(0, 0.1, PARTY_Z - 1), { r: 5, c: '#c8283a', life: 0.42, w: 0.2, from: 0.2 });
          this.fx.burst(new THREE.Vector3(0, 0.2, PARTY_Z - 1.5), { n: 16, kind: 'puff', c: ['#cbb08a', '#a88a60'], a: 0.9, s: [0.4, 1], v: [2, 6], up: 1, life: [0.3, 0.7], drag: 3, r: 0.8 });
          this.shake = Math.max(this.shake, 0.25);
        });
      }
      def.addHit(ht, (res) => {
        results[i] = res;
        rings[i]?.result(res === 'parry' ? 'PARRY' : res === 'dodge' ? 'DODGE' : res === 'jump' ? 'JUMP' : '', res);
        this.resolveEnemyHit(e, mv, targets, res);
      });
    });

    // wait until all hits resolved
    while (!def.done) await this.tl.wait(0.03);
    def.dispose();
    this.sessions = this.sessions.filter((s) => s !== def);
    this.bui.showDefHint(false);
    e.anim.release();
    await this.tl.wait(0.35);

    // perfect defense (every hit parried, or every shockwave jumped) → counter attack
    if (results.length && (results.every((r) => r === 'parry') || results.every((r) => r === 'jump')) && e.alive) {
      if (results.length >= 4 && this.req.event?.lines?.parried) { await this.bui.say(e.name, this.req.event.lines.parried, e.color, e.pid); this.bui.closeDialog(); }
      const counterer = targets.find((t) => !t.ko);
      if (counterer) await this.counter(counterer, e);
    }
    if (mv.kind === 'melee' && e.alive) await this.returnHome(e);
    this.bui.refresh();
  }

  private resolveEnemyHit(e: BUnit, mv: EnemyMove, targets: BUnit[], res: DefenseResult) {
    const live = targets.filter((t) => !t.ko);
    if (res === 'parry') {
      e.rapport++;
      this.feats.parries++;
      this.report.parries++;
      // sq03 duel: count the parries out loud
      if (this.duelOn && this.feats.parries <= 3) this.game.ui.popup(e.topPos(), this.feats.parries < 3 ? `패링 ${this.feats.parries}/3` : '패링 3/3 · 이제 브레이크', 'info', 1.6);
      Sfx.play('parry');
      Input.rumble(0.35, 0.8, 90);
      this.shake = 0.18;
      for (const t of live) {
        t.anim.play('parry', 1.2);
        t.ap = Math.min(9, t.ap + 1);
        const p = t.centerPos().lerp(e.centerPos(), 0.3);
        this.fx.spark(p, '#ffe9b0', 1.2);
        this.fx.ring(p, { r: 1.6, c: '#fff0c0', face: true, life: 0.32 });
        this.fx.flash(p, '#ffd98a', 25, 6, 0.22);
      }
      this.game.ui.popup(live[0]?.topPos() ?? e.topPos(), 'PARRY!', 'parry');
      if (!e.broken) this.addBreak(e, 5);
      // Kai vents boiler pressure into the parry
      for (const t of live) if (t.hero?.id === 'kai') t.heat = Math.max(0, t.heat - (t.effects.has('heatVent') ? 20 : 10));
      for (const t of live) if (t.effects.has('parryAp') && t.parryApTurn !== this.turnNo) { t.parryApTurn = this.turnNo; t.ap = Math.min(9, t.ap + 1); }
      this.addGauge(0.2);
    } else if (res === 'jump') {
      Sfx.play('dodge');
      for (const t of live) void this.hop(t);
      this.game.ui.popup(live[0]?.topPos() ?? e.topPos(), 'JUMP', 'dodge');
    } else if (res === 'dodge') {
      Sfx.play('dodge');
      for (const t of live) t.anim.play('sidestep', 1.1);
      this.game.ui.popup(live[0]?.topPos() ?? e.topPos(), 'DODGE', 'dodge');
    } else {
      for (const t of live) {
        this.hitUnit(e, t, { kind: mv.stat === 'mag' ? 'magic' : 'phys', element: mv.element, power: mv.power, mult: DIFFICULTY[this.diff].enemyDmg, brk: 0 });
        if (mv.status && !mv.status.self && t.alive && chance(mv.status.chance)) {
          t.addStatus(mv.status.id, mv.status.turns);
          this.game.ui.popup(t.topPos(), statusLabel(mv.status.id), 'info');
        }
      }
    }
    this.bui.refresh();
  }

  private async counter(u: BUnit, e: BUnit) {
    this.feats.counters++;
    await this.bui.cutIn({ unit: u, title: 'Counter', sub: u.name }, 0.35);
    Sfx.play('counter');
    const ranged = this.isRanged(u);
    this.camAction(u, e);
    if (ranged) {
      u.anim.play('cast', 1.5);
      await this.tl.wait(0.25);
      await this.fx.shot(this.castPoint(u), e.centerPos(), { c: ELEMENT_COLOR[u.hero?.basicElement ?? 'aether'], dur: 0.25, size: 0.3, arc: 0.3 });
    } else {
      const d = e.pos.clone().sub(u.pos).setY(0);
      const dest = e.pos.clone().sub(d.normalize().multiplyScalar(1.1 + e.radius));
      await this.moveUnit(u, dest, 0.18, e.pos);
      u.anim.play('slash3', 1.3);
      await this.tl.wait(0.2);
      this.fx.slash(u.pos.clone().add(new THREE.Vector3(0, 1, 0)), { yaw: u.obj.rotation.y, tilt: 1.45, size: 2.2, c: '#f2c94c', life: 0.3 });
    }
    this.hitUnit(u, e, { kind: ranged ? 'magic' : 'phys', element: u.hero?.basicElement ?? 'phys', power: 1.5, mult: 1, brk: 25 });
    this.addGauge(0.2);
    await this.tl.wait(0.4);
    if (!ranged) await this.returnHome(u);
  }

  // =====================================================================
  // Damage / heal / break
  // =====================================================================
  private hitUnit(att: BUnit, def: BUnit, o: { kind: 'phys' | 'magic'; element: Element; power: number; mult: number; brk: number }) {
    if (!def.alive) return;
    const atk = o.kind === 'magic' ? att.stats.mag : att.stats.atk;
    const dst = o.kind === 'magic' ? def.stats.res : def.stats.def;
    let dmg = atk * o.power * 2.2 * (60 / (60 + dst)) * att.atkMult() * def.defMult() * o.mult * rand(0.92, 1.08);
    const aff = def.species && def.side === 'enemy' ? def.species.affinity[o.element] ?? 1 : 1;
    dmg *= aff;
    if (def.broken) dmg *= 1.5;
    const crit = att.bonus === 'crit';
    if (crit) dmg *= 1.5;
    if (def.side === 'party' && def.effects.has('firstHitGuard') && !def.guardUsed) { def.guardUsed = true; dmg *= 0.7; }
    dmg = Math.max(1, Math.round(dmg));
    def.hp = Math.max(0, def.hp - dmg);
    this.duelGuard(def);
    if (def.side === 'party') this.feats.dmgTaken += dmg;
    else if (aff > 1) {
      this.feats.weak++;
      // press-turn flavour: exploiting a weakness brings the attacker's next turn sooner (once per action)
      if (att.side === 'party' && !this.pulled) { this.pulled = true; this.actionTempo -= 0.15; }
      if (att.side === 'party') this.addGauge(0.1);
    }
    def.flashT = 0.15;
    const p = def.centerPos();
    const col = ELEMENT_COLOR[o.element];
    this.elementFx(o.element, p);
    this.fx.spark(p, col, crit ? 1.3 : 1);
    this.game.ui.popup(p.clone().add(new THREE.Vector3(rand(-0.3, 0.3), 0.3, 0)), `${dmg}`, `dmg ${def.side}${aff > 1 ? ' weak' : aff < 1 ? ' resist' : ''}${def.broken || crit ? ' crit' : ''}`);
    if (aff !== 1) this.discoverAffinity(def, o.element);
    if (aff > 1) this.game.ui.popup(def.topPos(), 'WEAK', 'weak-tag', 0.9);
    else if (aff < 1) this.game.ui.popup(def.topPos(), 'RESIST', 'resist-tag', 0.9);
    Sfx.play(dmg > def.maxHp * 0.2 ? 'hit_heavy' : 'hit');
    this.shake = Math.max(this.shake, def.side === 'party' ? 0.25 : 0.12);
    if (def.side === 'party') Input.rumble(0.7, 0.4, 160);
    if (def.hp <= 0) { this.ko(def); return; }
    def.anim.play('hit');
    if (def.side === 'enemy' && o.brk > 0) this.addBreak(def, o.brk * (aff > 1 ? 1.3 : 1) * (att.bonus === 'brk' ? 2 : 1) * (att.effects.has('brkUp') ? 1.1 : 1));
  }

  private elementFx(el: Element, at: THREE.Vector3) {
    this.fx.impact(el, at);
    if (el === 'fire' || el === 'frost' || el === 'volt') Sfx.play(el);
  }

  /** First weak/resist hit on a species reveals that affinity (target panel + bestiary). */
  private discoverAffinity(def: BUnit, element: Element) {
    const b = State.current.bestiary[def.species!.id];
    if (b.known.includes(element)) return;
    b.known.push(element);
    this.bui.refreshAffinity();
  }

  private addBreak(e: BUnit, v: number) {
    if (e.broken || !e.alive) return;
    // sq03 duel: the gauge stops short of a break until the third parry
    const cap = this.duelOn && this.feats.parries < 3 ? e.brkMax * 0.9 : e.brkMax;
    if (e.brk < cap && e.brk + v >= cap && cap < e.brkMax) this.game.ui.popup(e.topPos(), `패링 ${this.feats.parries}/3 — 아직 무너지지 않는다`, 'info', 1.6);
    e.brk = Math.max(e.brk, Math.min(cap, e.brk + v));
    if (e.brk >= e.brkMax) {
      e.broken = true;
      this.feats.breaks++;
      this.addGauge(0.5);
      // sq03 duel: broken after 3+ parries without items → the challenger yields
      if (this.req.event?.duel && this.feats.parries >= 3 && this.report.itemsUsed === 0) this.report.duelWon = true;
      Sfx.play('break');
      Input.rumble(0.9, 0.5, 220);
      void this.bui.cutIn({ title: 'Break', sub: e.name });
      if (!State.current.tipsSeen.has('break')) this.pendingTip = 'break';
      this.fx.ring(e.centerPos(), { r: 3.4, c: '#ffd98a', face: true, life: 0.55 });
      this.fx.scrap(e.centerPos(), 26);
      this.shake = 0.4;
      this.updateOrder();
    }
  }

  private heal(t: BUnit, amt: number) {
    const before = t.hp;
    t.hp = Math.min(t.maxHp, t.hp + amt);
    this.fx.pillar(t.pos.clone(), 0x9dffb0, 3, 0.7, 0.9);
    this.game.ui.popup(t.centerPos(), `+${Math.round(t.hp - before)}`, 'heal');
  }

  private async ko(u: BUnit) {
    u.anim.stunned = false;
    u.anim.play('ko');
    Sfx.play('ko');
    this.game.ui.popup(u.topPos(), u.side === 'enemy' ? '격파' : '전투불능', 'info');
    if (u.side === 'enemy') {
      this.fx.steam(u.centerPos(), 14, 0.7);
      this.fx.motes(u.centerPos());
      // burns away like paper
      this.tl.wait(0.8).then(() => this.tl.tween(0.5, (k) => dissolveModel(u.model, k))).then(() => (u.obj.visible = false));
    }
    this.bui.refresh();
    this.updateOrder();
  }

  // =====================================================================
  // Movement helpers
  // =====================================================================
  private async moveUnit(u: BUnit, to: THREE.Vector3, dur: number, faceTo?: THREE.Vector3) {
    const from = u.pos.clone();
    const dest = to.clone().setY(0);
    const look = faceTo ?? dest;
    const yaw = Math.atan2(look.x - from.x, look.z - from.z);
    u.obj.rotation.y = yaw;
    u.anim.speed = Math.min(9, from.distanceTo(dest) / dur);
    await this.tl.tween(dur, (k) => u.pos.lerpVectors(from, dest, k), easeOutCubic);
    if (faceTo) u.obj.rotation.y = Math.atan2(faceTo.x - u.pos.x, faceTo.z - u.pos.z);
    u.anim.speed = 0;
  }

  /** Party jump over a shockwave (no clip for it: a quick arc on the root). */
  private async hop(u: BUnit, h = 1.1) {
    const y0 = u.home.y;
    await this.tl.tween(0.42, (k) => { u.pos.y = y0 + Math.sin(k * Math.PI) * h; });
    u.pos.y = y0;
  }

  private async returnHome(u: BUnit) {
    if (u.ko) { u.pos.copy(u.home); u.obj.rotation.y = u.homeYaw; return; }
    await this.moveUnit(u, u.home, 0.42);
    this.faceHome(u);
  }

  private faceHome(u: BUnit) {
    u.obj.rotation.y = u.homeYaw;
  }

  // =====================================================================
  // Camera
  // =====================================================================
  private setCam(pos: THREE.Vector3, look: THREE.Vector3, lambda = 4, snap = false) {
    this.wantPos.copy(pos);
    this.wantLook.copy(look);
    // the belfry stands inside a ring of pillars: keep the camera within them
    const d = Math.hypot(pos.x, pos.z), tight = this.stage.cur === 'belfry' && pos.z <= 6.4 && d > 8.3;
    if (tight) this.wantPos.set((pos.x / d) * 8.3, pos.y, (pos.z / d) * 8.3);
    this.wantFov = tight ? 54 : 50;
    this.camLambda = lambda;
    if (snap) { this.camPos.copy(pos); this.camLook.copy(look); }
  }
  private enemyCenter() {
    const es = this.enemies.filter((e) => e.alive);
    const c = new THREE.Vector3();
    for (const e of es) c.add(e.pos);
    return es.length ? c.divideScalar(es.length) : new THREE.Vector3(0, 0, ENEMY_Z);
  }
  private camCommand(u: BUnit) {
    const ec = this.enemyCenter();
    // over the outer shoulder so other party members don't block the view
    const side = u.home.x < -0.5 ? -1 : 1;
    this.setCam(u.home.clone().add(new THREE.Vector3(side * 1.5, 2.4, 4.0)), ec.clone().add(new THREE.Vector3(-side * 0.6, 1.0, 0)), 4);
  }
  private camTarget(u: BUnit, t: BUnit) {
    const dir = t.pos.clone().sub(u.home).setY(0).normalize();
    this.setCam(u.home.clone().addScaledVector(dir, -2.6).add(new THREE.Vector3(1.4, 2.1, 0)), t.centerPos(), 5);
  }
  private camOverview() {
    this.setCam(new THREE.Vector3(0, 7.5, 15), new THREE.Vector3(0, 1, -2), 4);
  }
  private camParty() {
    this.setCam(new THREE.Vector3(2, 4.5, PARTY_Z - 7.5), new THREE.Vector3(0, 1, PARTY_Z), 4);
  }
  private camAction(a: BUnit, b: BUnit) {
    const mid = a.pos.clone().lerp(b.pos, 0.5);
    const side = a.side === 'party' ? 1 : -1;
    this.setCam(mid.clone().add(new THREE.Vector3(8.5 * side, 3.2, 1.5)), mid.add(new THREE.Vector3(0, 1.1, 0)), 3.5);
  }
  private camDefend(t: BUnit | null, e: BUnit) {
    const tp = t ? t.home.clone() : new THREE.Vector3(0, 0, PARTY_Z);
    const dir = e.pos.clone().sub(tp).setY(0).normalize();
    const side = new THREE.Vector3(-dir.z, 0, dir.x);
    this.setCam(tp.clone().addScaledVector(dir, -4.6).addScaledVector(side, -2.2).add(new THREE.Vector3(0, 2.6, 0)), tp.clone().lerp(e.pos, 0.5).add(new THREE.Vector3(0, 1.2, 0)), 3.5);
  }

  // =====================================================================
  // Finish
  // =====================================================================
  private async finish(result: BattleResult): Promise<BattleResult> {
    const st = State.current;
    this.bui.hideCommand();
    if (result === 'victory') {
      Sfx.play('victory');
      // the party gathers around its first member in the free space under the EXP cards, facing the camera
      let side = -1;
      for (const [i, p] of this.party.filter((x) => !x.ko).entries()) {
        p.anim.stance = 'idle';
        p.anim.play('victory');
        const dx = i ? (0.95 + p.radius * 0.6) * (side = -side) : 0;
        p.pos.set(dx, 0, PARTY_Z + (i ? 0.45 : 0));
        p.obj.rotation.y = Math.atan2(1.5 - dx * 0.7, -5.3);
      }
      this.setCam(new THREE.Vector3(2.4, 1.35, PARTY_Z - 5.3), new THREE.Vector3(2, 2.1, PARTY_Z), 2.5);
      await this.tl.wait(1.0);
      for (const p of this.party) if (!p.ko && p.effects.has('winHeal')) p.hp = Math.min(p.maxHp, p.hp + p.maxHp * 0.05);
      // rewards (× tactical bonus)
      const defeated = this.enemies.filter((e) => e.ko && !e.removed);
      const bonuses = this.tacticalBonuses();
      const mult = 1 + bonuses.reduce((s, b) => s + b.pct, 0) / 100;
      const xp = Math.round(defeated.reduce((s, e) => s + e.species!.xp, 0) * mult);
      const money = Math.round(defeated.reduce((s, e) => s + e.species!.money, 0) * mult);
      st.money += money;
      const drops: string[] = [];
      for (const e of defeated) for (const d of e.species!.drops) if (chance(d.chance)) { st.addItem(d.item); drops.push(`${icon('item', d.item, ITEMS[d.item].icon)} ${ITEMS[d.item].name}`); }
      // 속성 결정: each defeated creature leaves crystals of its own element
      const cr: Partial<Record<Element, number>> = {};
      for (const e of defeated) { const [el, n] = crystalDrop(e.species!); cr[el] = (cr[el] ?? 0) + n; }
      st.addCrystals(cr);
      for (const [el, n] of Object.entries(cr)) drops.push(`${icon('el', el, '◆')} ${CRYSTAL_NAME[el as Element]} ×${n}`);
      this.syncHp();
      // active members first, then the reserve (half EXP)
      const rows: VictoryRow[] = [];
      const order = [...st.roster].sort((a, b) => Number(!st.active.includes(a.id)) - Number(!st.active.includes(b.id)));
      for (const m of order) {
        const isActive = st.active.includes(m.id);
        const gain = Math.round(xp * (isActive ? 1 : 0.5));
        if (!gain) continue;
        const fromLv = m.level, fromXp = m.xp;
        const up = st.giveXp(m, gain);
        rows.push({ pid: m.id, name: m.name, color: m.color, gain, reserve: !isActive, fromLv, fromXp, toLv: m.level, toXp: m.xp, newSkills: up ? up.newSkills.map((s) => SKILLS[s].name) : [] });
      }
      await this.bui.victoryScreen({ xp, money, drops, recruited: this.recruited.map((id) => SPECIES[id].name), rows, bonuses });
    } else if (result === 'fled') {
      this.syncHp();
      this.game.ui.toast('무사히 도망쳤다');
    } else if (result === 'defeat') {
      Sfx.play('defeat');
      this.setCam(new THREE.Vector3(0, 10, PARTY_Z + 6), new THREE.Vector3(0, 0, PARTY_Z), 1.5);
      await this.tl.wait(1.2);
      const choice = await this.bui.defeatScreen<string>([
        { label: '다시 도전', desc: '이 전투를 처음부터 다시 시작합니다.', value: 'retry' },
        { label: '에테르 샘에서 재시작', desc: 'HP를 회복하고 휴식 지점으로 돌아갑니다.', value: 'rest' },
      ]);
      if (choice === 'retry') result = 'retry';
    }
    this.report.recruited = [...this.recruited];
    this.end();
    return result;
  }

  /**
   * Tactical bonus (궤적-style): feats this battle add to the EXP / 기어 multiplier, capped at +100%.
   * Only counts when something was actually defeated (a pure recruit/flee run earns nothing extra).
   */
  private tacticalBonuses() {
    const f = this.feats;
    const out: { label: string; pct: number }[] = [];
    const add = (ok: boolean, label: string, pct: number) => { if (ok) out.push({ label, pct }); };
    add(this.req.advantage === 'party', '선제 공격', 10);
    add(f.parries >= 3, `패링 ${f.parries}회`, Math.min(30, f.parries * 5));
    add(f.counters > 0, `반격 ${f.counters}회`, Math.min(20, f.counters * 10));
    add(f.weak >= 2, '약점 공략', 10);
    add(f.breaks > 0, f.breaks > 1 ? `브레이크 ${f.breaks}회` : '브레이크', Math.min(20, f.breaks * 10));
    add(f.dmgTaken === 0, '무피해', 20);
    add(f.partyTurns <= 3, '속전속결', 10);
    add(this.party.some((p) => !p.ko && p.hp <= p.maxHp * 0.3), '위기 극복', 10);
    let total = 0;
    return out.filter((b) => { if (total >= 100) return false; b.pct = Math.min(b.pct, 100 - total); total += b.pct; return true; });
  }

  private cycleSpeed() {
    const st = State.current;
    st.battleSpeed = BATTLE_SPEEDS[(BATTLE_SPEEDS.indexOf(st.battleSpeed) + 1) % BATTLE_SPEEDS.length];
    this.bui.setSpeed(st.battleSpeed);
    Sfx.play('ui_move');
  }

  private syncHp() {
    for (const p of this.party) p.member!.hp = Math.max(1, p.hp);
  }

  private end() {
    this.active = false;
    for (const s of this.sessions) s.dispose();
    this.sessions = [];
    this.tl.clear();
    this.bui.show(false);
    this.game.ui.clearPopups();
  }

  // =====================================================================
  update(rawDt: number) {
    if (!this.active) return;
    // battle speed (settings / Tab · View): choreography only — parry, dodge and QTE windows always run at ×1
    if (Input.pressed('Tab', 'PadBack')) this.cycleSpeed();
    const dt = this.sessions.length ? rawDt : rawDt * State.current.battleSpeed;
    this.tl.update(dt);
    for (const s of this.sessions) s.update(this.tl.time);
    for (const u of this.units) {
      if (!u.obj.visible) continue;
      u.update(dt);
      if (u.alive) u.steam?.update(dt, this.fx, !!u.anim.action);
    }
    this.fx.update(dt);
    // camera
    const k = 1 - Math.exp(-this.camLambda * dt);
    this.camPos.lerp(this.wantPos, k);
    this.camLook.lerp(this.wantLook, k);
    this.camera.position.copy(this.camPos);
    if (this.shake > 0) {
      this.shake = Math.max(0, this.shake - dt * 2.2);
      const s = this.shake * 0.25;
      this.camera.position.add(new THREE.Vector3(rand(-s, s), rand(-s, s), rand(-s, s)));
    }
    this.camera.lookAt(this.camLook);
    if (Math.abs(this.wantFov - this.camera.fov) > 0.01) { this.camera.fov += (this.wantFov - this.camera.fov) * k; this.camera.updateProjectionMatrix(); }
    this.bui.update(dt, this.tl.time);
    this.stage.update(dt, this.sky.look.motes);
    for (const c of this.carried) c.l.follow(c.u.lamp!, c.u.obj.visible);
  }
}

const st0 = () => State.current;

/** Turn-order slot bonuses (궤적 AT bonus): heal / AP (+2, enemies: 방어↑) / crit ×1.5 / break ×2 (enemies: 공격↑). */
type SlotBonus = 'heal' | 'ap' | 'crit' | 'brk';
const SLOT_BONUSES: SlotBonus[] = ['heal', 'ap', 'crit', 'brk'];

function statusLabel(id: string) {
  const m: Record<string, string> = { atkUp: '공격↑', defUp: '방어↑', haste: '가속', guard: '도발', burn: '화상', atkDown: '공격↓', enraged: '격노' };
  return m[id] ?? id;
}

