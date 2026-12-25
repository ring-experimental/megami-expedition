import * as THREE from 'three';
import { Input } from '../core/input';
import { Sfx } from '../core/audio';
import { getModel, getProp, loadModels, MODEL_NAMES, propNames } from '../core/assets';
import type { Effects } from '../fx/effects';
import { uploadFakeLights } from '../fx/fakeLights';
import { Detail } from '../gfx/heroes';
import { G } from '../gfx/ink';
import { createPost } from '../gfx/post';
import { texturesReady, type Sky } from '../gfx/sky';
import { Graphics } from './graphics';
import { UI } from '../ui/ui';
import { artSrc } from '../ui/art';
import { Menus } from '../ui/menus';
import { padName } from '../ui/glyph';
import { battleCut } from '../ui/battleCut';
import { FieldMode } from '../field/field';
import { BattleMode, type BattleReport, type BattleRequest, type BattleResult } from '../battle/battle';
import { Backlog } from '../ui/backlog';
import { Story } from '../story/story';
import { GameState, State } from './state';
import { Save, SLOT_NAME, type SlotId } from './save';
import type { Difficulty } from '../data/types';

type Mode = 'loading' | 'title' | 'field' | 'battle' | 'transition';

/** Something `Game.draw` can put on screen: the field or a battle. */
export interface View {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  fx: Effects;
  sky: Sky;
  /** last touches before rendering (where shadows and grass follow, what is seen through) */
  prepare(): void;
}

export class Game {
  renderer: THREE.WebGLRenderer;
  post: ReturnType<typeof createPost>;
  ui: UI;
  menus!: Menus;
  field!: FieldMode;
  battle!: BattleMode;
  story!: Story;
  mode: Mode = 'loading';
  paused = false;
  private last = 0;
  private drawn: View | null = null;
  private frameNo = 0;
  private pauseOpenedAt = 0;
  private titleT = 0;
  /** Paused frames don't change: render one, then let the GPU idle (and the menu stay smooth). */
  private pauseRendered = false;
  private msaa = -1;

  constructor(canvas: HTMLCanvasElement, uiRoot: HTMLElement) {
    // no canvas MSAA: the scene is drawn into the composer's target, the canvas only gets the final
    // full-screen quad (antialiasing, when enabled, is MSAA on that target — see applyQuality)
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, stencil: false, powerPreference: 'high-performance' });
    Graphics.init(this.renderer.getContext());
    Graphics.onChange = () => this.applyQuality();
    // the ink shaders do their own shading; the last pass (gfx/post.ts) does tone and sRGB
    this.renderer.toneMapping = THREE.NoToneMapping;
    this.renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.shadowMap.autoUpdate = false; // see draw()
    this.post = createPost(this.renderer);
    this.ui = new UI(uiRoot);
    Input.init(canvas);
    window.addEventListener('resize', () => this.resize());
    canvas.addEventListener('click', () => {
      Sfx.unlock();
      if (this.mode === 'field' && !this.paused && this.field.controlsEnabled) Input.requestLock();
    });
    window.addEventListener('keydown', () => Sfx.unlock(), { once: true });
    let announced = '';
    Input.subscribe((s) => {
      // pad button labels (A / ✕ / B…) and the menu focus ring are styled from these
      document.body.classList.toggle('pad', s.device === 'pad');
      document.body.dataset.pad = s.padStyle;
      if (s.device !== 'pad' || !s.pad) return;
      Sfx.unlock();
      if (announced === s.pad.index + s.pad.id) return;
      announced = s.pad.index + s.pad.id;
      if (s.pad.mapping === 'standard') this.ui.toast(`🎮 게임패드 연결: ${padName(s.pad)}`, 'cyan');
      else this.ui.toast(`🎮 ${padName(s.pad)} — 브라우저가 표준 배치로 인식하지 못한 패드라 일부 버튼·오른쪽 스틱이 다르게 동작할 수 있습니다. <span class="dim">메뉴 → 설정 → 입력 장치에서 확인</span>`, 'red', 7000);
    });
    Input.onLockChange = (locked) => {
      // Esc while pointer-locked releases the lock without a keydown → open the pause menu
      if (!locked && this.mode === 'field' && !this.paused && this.field.controlsEnabled) this.openPause();
    };
  }

  async init() {
    const loading = this.ui.root.appendChild(document.createElement('div'));
    const key = artSrc('ui/key_art');
    loading.className = key ? 'loading art' : 'loading';
    loading.innerHTML = `${key ? `<img class="ld-art" src="${key}" alt="">` : ''}<div class="ld-title">MEGAMI EXPEDITION</div><div class="ld-bar"><div class="ld-fill"></div></div><div class="ld-text">에테르 압력 충전 중...</div>`;
    const fill = loading.querySelector('.ld-fill') as HTMLElement, text = loading.querySelector('.ld-text') as HTMLElement;
    try {
      await loadModels(this.renderer, (d, t) => (fill.style.width = `${(d / t) * 100}%`));
    } catch (e) {
      text.textContent = '모델을 내려받지 못했습니다. 인터넷 연결을 확인하고 새로고침해 주세요.';
      console.error(e);
      return;
    }
    await new Promise((r) => setTimeout(r, 50));
    this.story = new Story(this);
    this.field = new FieldMode(this);
    // backlog scenes are labelled with where they happened
    Backlog.place = () => `${this.field.zone?.name ?? ''}${this.mode === 'battle' ? ' · 전투' : ''}`;
    this.battle = new BattleMode(this);
    this.menus = new Menus(this);
    this.applyQuality();
    text.textContent = '셰이더 준비 중...';
    await this.warmUp();
    loading.classList.add('out');
    setTimeout(() => loading.remove(), 600);
    if (Graphics.integrated) {
      this.ui.toast(`⚠ 브라우저가 CPU 내장 그래픽(<b>${Graphics.gpu.replace(/^ANGLE \(|\)$/g, '')}</b>)으로 실행 중입니다. 외장 그래픽카드가 있다면 Windows 설정 → 시스템 → 디스플레이 → 그래픽에서 브라우저를 <b>고성능</b>으로 지정하거나 모니터를 그래픽카드에 연결하세요. <span class="dim">(그래픽 품질을 '낮음'으로 시작합니다 · 메뉴 → 설정)</span>`, 'red', 12000);
    }
    this.showTitle();
    this.lap();
    this.renderer.setAnimationLoop(() => this.frame());
  }

  /**
   * Compile every shader and upload every texture the game will need behind the loading screen,
   * including the shadow-depth variants (`compile()` skips those). Without this the first battle /
   * first effect of each kind froze the game while ANGLE compiled programs. Both scenes have the same
   * single light, so a material drawn in one is ready for the other.
   */
  private async warmUp() {
    const r = this.renderer, b = this.battle, f = this.field;
    const tmp: THREE.Object3D[] = [];
    // every creature, person and prop: chapter 1's other zones use ones the opening field doesn't show
    [...MODEL_NAMES.map((n) => getModel(n)), ...propNames().map((n) => getProp(n))].forEach((m, i) => {
      m.position.set(((i % 8) - 4) * 2.2, 0, Math.floor(i / 8) * 3 - 6); // inside the sun's shadow frustum
      b.scene.add(m);
      tmp.push(m);
    });
    f.scene.add(tmp[tmp.push(f.warmObject()) - 1]);
    b.stage.showAll();
    // one of every one-shot effect, in both scenes
    const views: View[] = [f, b];
    const teles = views.map(({ fx, scene }) => {
      const p = new THREE.Vector3(0, 1, 0), c = '#ffffff';
      fx.ring(p, { r: 1 }); fx.ring(p, { r: 1, face: true }); fx.slash(p, { yaw: 0 }); fx.flash(p, c); fx.pillar(p, c); fx.bolt(p, p.clone().setY(3)); fx.glyph(p, {});
      for (const el of ['phys', 'fire', 'frost', 'volt', 'aether'] as const) { fx.impact(el, p); void fx.shot(p, p.clone().setX(2), { c }); }
      fx.spark(p, c); fx.star(p); fx.scrap(p, 4); fx.steam(p, 2); fx.dust(p, 2); fx.motes(p);
      fx.update(0.01); // effects set their real scale/opacity on the first update
      const t = fx.telegraph(scene, 4, 1);
      t.set(0.5);
      return t;
    });
    // draw everything regardless of the camera: anything culled here would compile mid-game instead
    const culled: THREE.Object3D[] = [];
    for (const { scene } of views) scene.traverse((o) => { if (o.frustumCulled) { o.frustumCulled = false; culled.push(o); } });
    try {
      r.setRenderTarget(this.post.composer.renderTarget1);
      await Promise.all(views.map((v) => r.compileAsync(v.scene, v.camera)));
    } catch {
      /* compileAsync unsupported → the renders below still compile synchronously */
    } finally {
      r.setRenderTarget(null);
    }
    await texturesReady();
    // real frames: shadow-depth programs (incl. skinned) are only built while rendering shadows
    for (const v of views) this.draw(v, 0, true);
    for (const o of culled) o.frustumCulled = true;
    for (const o of tmp) o.removeFromParent();
    for (const t of teles) t.remove();
    b.stage.show('plain');
    b.fx.clear();
    f.fx.clear();
  }

  /**
   * The one place a frame is drawn. The ink shaders share one set of light, sky and fog values
   * (gfx/ink.ts `G`), so they are written here for the view about to be rendered.
   * `whole`: redraw the shadows even on presets that skip frames.
   */
  draw(view: View, dt = 0, whole = false) {
    const q = Graphics.preset, { composer, renderPass } = this.post;
    view.prepare();
    view.sky.apply();
    uploadFakeLights(view.fx.lights, view.camera, q.lights);
    Detail.pick(view.camera);
    this.renderer.shadowMap.needsUpdate = whole || view !== this.drawn || this.frameNo % q.shadowEvery === 0;
    this.frameNo++;
    this.drawn = view;
    renderPass.scene = view.scene;
    renderPass.camera = view.camera;
    composer.render(dt);
  }

  /** Apply the graphics preset + dynamic-resolution step (pixel budget, shadows, bloom, MSAA). */
  applyQuality() {
    const q = Graphics.preset, { composer, bloom } = this.post;
    if (q.msaa !== this.msaa) {
      this.msaa = q.msaa;
      // three only takes the sample count at creation → rebuild the composer's targets
      const size = this.renderer.getSize(new THREE.Vector2());
      const rt = new THREE.WebGLRenderTarget(Math.max(1, size.x), Math.max(1, size.y), { type: THREE.HalfFloatType, samples: q.msaa });
      composer.reset(rt);
    }
    bloom.enabled = q.bloom;
    G.uQ.value = q.level;
    for (const v of [this.field, this.battle]) v?.sky.shadowSize(q.shadowSize);
    this.drawn = null; // shadows are redrawn at the new size
    this.resize();
  }

  /** Drawing-buffer pixel ratio: device ratio, capped by the preset's megapixel budget, times the dynamic step. */
  private pixelRatio(w: number, h: number) {
    let pr = Math.min(window.devicePixelRatio || 1, 2);
    const budget = Graphics.preset.maxMP * 1e6;
    if (w * h * pr * pr > budget) pr = Math.sqrt(budget / (w * h));
    return pr * Graphics.scale;
  }

  resize() {
    const w = window.innerWidth, h = window.innerHeight;
    if (w < 2 || h < 2) return;
    const pr = this.pixelRatio(w, h);
    this.renderer.setPixelRatio(pr);
    this.renderer.setSize(w, h);
    this.post.composer.setPixelRatio(pr);
    this.post.composer.setSize(w, h);
    G.uRes.value.set(w * pr, h * pr);
    this.pauseRendered = false;
    this.ui.resize(w, h);
    this.field?.resize(w, h);
    this.battle?.resize(w, h);
  }

  /**
   * The one place screens open and close: leave the current mode, then enter the next. Mode
   * changes elsewhere must go through here, so no screen's UI outlives the mode that owns it.
   * Battle UI is the exception that proves it: `BattleMode.start()` shows it and its `end()` hides
   * it before the battle promise resolves, i.e. always within the 'battle' mode.
   */
  setMode(next: Mode) {
    const prev = this.mode;
    if (prev === next) return;
    switch (prev) {
      case 'title':
        this.menus.hideTitle();
        break;
      case 'field':
        if (this.paused) { this.paused = false; this.menus.hidePause(); }
        Input.exitLock();
        this.field.exit();
        // field damage numbers would otherwise drift on through the next screen's camera
        this.ui.clearPopups();
        break;
    }
    this.mode = next;
    switch (next) {
      case 'title':
        // the title backdrop is the plains' clock tower
        if (this.field.zone.id !== 'plains') this.field.loadZone('plains');
        this.titleT = 0;
        this.ui.camera = this.field.camera;
        this.menus.showTitle();
        break;
      case 'field':
        this.field.enter();
        break;
    }
  }

  showTitle() {
    this.setMode('title');
  }

  newGame(diff: Difficulty) {
    State.current = new GameState();
    Backlog.clear();
    State.current.difficulty = diff;
    this.ui.fadeOut(300).then(() => {
      this.field.syncFromState(); // fresh state: plains, story flags all unset
      this.menus.resetForState();
      this.story.reset();
      this.field.respawnPlayer(true);
      this.setMode('field');
      void this.field.cutscene(() => this.story.onNewGame());
    });
  }

  // ---------------------------------------------------------------------
  // Saving (game/save.ts) — only from the field: battles and cut-ins are never saved mid-way
  // ---------------------------------------------------------------------
  private canSave() {
    return this.mode === 'field' && this.field.controlsEnabled;
  }

  /** Write a slot from the field. `quiet` = autosave (indicator only, no toast). */
  saveTo(slot: SlotId, quiet = false) {
    if (this.mode !== 'field') return false;
    this.field.captureState();
    const ok = Save.write(slot, this.field.placeName());
    this.ui.saving(ok ? (slot === 'auto' ? '자동 저장' : `${SLOT_NAME[slot]} 저장됨`) : '저장 실패 — 브라우저 저장소를 쓸 수 없습니다', ok);
    if (!ok && !quiet) this.ui.toast('저장하지 못했습니다. 브라우저의 사이트 데이터 저장이 막혀 있거나 공간이 부족합니다.', 'red', 5000);
    return ok;
  }

  autosave() {
    if (this.mode === 'field') this.saveTo('auto', true);
  }

  /** Load a slot (from the title or the pause menu) and drop into the field. */
  async loadSlot(slot: SlotId) {
    if (!Save.header(slot)) { this.ui.toast(`${SLOT_NAME[slot]}: 저장된 데이터가 없습니다`, 'red'); return false; }
    await this.ui.fadeOut(300);
    if (!Save.load(slot)) {
      this.ui.fadeIn(200);
      this.ui.toast('저장 데이터를 읽지 못했습니다 (손상되었거나 더 새로운 버전).', 'red', 5000);
      return false;
    }
    Backlog.clear();
    this.menus.resetForState();
    this.field.syncFromState();
    this.story.reset();
    if (this.mode === 'field') {
      if (this.paused) { this.paused = false; this.menus.hidePause(); Input.consumePressed(); }
      this.field.enter();
    } else this.setMode('field');
    this.ui.fadeIn(500);
    this.ui.banner(this.field.placeName(), `${SLOT_NAME[slot]}에서 불러옴`, 'zone', 1800);
    return true;
  }

  private quickKeys() {
    if (!this.canSave()) return;
    if (Input.pressed('F5')) this.saveTo('quick');
    else if (Input.pressed('F9')) void this.loadSlot('quick');
  }

  /** Field → battle → field. Story battles await the result; field-spawn battles report to the story. */
  async startBattle(req: BattleRequest): Promise<{ result: BattleResult; report: BattleReport }> {
    if (this.mode !== 'field') return { result: 'fled', report: this.battle.report };
    // freeze the frame the contact happened on (the field stops updating while in 'transition')
    const shot = this.snapshot(this.field);
    const focus = req.source ? this.ui.project(req.source.pos.clone().lerp(req.source.topPos(), 0.5)) : null;
    this.setMode('transition');
    Sfx.play('battle_start');
    await battleCut(this.ui.root, shot, focus, req.advantage === 'party' ? 'advantage' : req.advantage === 'enemy' ? 'ambush' : 'neutral');
    this.setMode('battle');
    let result = await this.battle.start(req);
    while (result === 'retry') {
      // restore pre-battle HP (simple: full heal of active members to keep testing quick)
      for (const m of State.current.activeMembers()) m.hp = Math.max(m.hp, State.current.stats(m).hp);
      await this.ui.fadeOut(300);
      this.ui.fadeIn(300);
      result = await this.battle.start(req);
    }
    await this.ui.fadeOut(350);
    if (result === 'defeat') {
      State.current.healAll();
      this.field.respawnPlayer();
      this.ui.toast('에테르 샘에서 정신을 차렸다...', 'cyan');
    } else {
      this.field.afterBattle(result === 'victory' ? 'victory' : 'fled', req.source);
    }
    this.setMode('field');
    this.ui.fadeIn(400);
    const report = this.battle.report;
    if (req.source && result !== 'defeat') await this.field.cutscene(() => this.story.afterSpawnBattle(req.source!.spawn.id, result, report));
    else if (req.source) this.story.refresh();
    if (result === 'victory') this.autosave();
    return { result, report };
  }

  openPause() {
    if (this.paused || this.mode !== 'field') return;
    this.paused = true;
    this.pauseRendered = false;
    this.pauseOpenedAt = performance.now();
    Input.exitLock();
    this.menus.showPause();
  }

  closePause() {
    this.paused = false;
    this.menus.hidePause();
    // the button that closed the menu (A/B on a pad) must not also attack/dodge this frame
    Input.consumePressed();
    Input.requestLock();
  }

  /**
   * Render one frame of `view` and copy it to a 2D canvas (read right after rendering, so the
   * drawing buffer is still intact). Capped at 1920 px wide: it's only shown for a moment.
   */
  snapshot(view: View) {
    this.draw(view, 0, true);
    const src = this.renderer.domElement;
    const k = Math.min(1, 1920 / src.width);
    const c = document.createElement('canvas');
    c.width = Math.round(src.width * k);
    c.height = Math.round(src.height * k);
    c.getContext('2d')!.drawImage(src, 0, 0, c.width, c.height);
    return c;
  }

  /** Seconds since the last call. */
  private lap() {
    const now = performance.now(), dt = (now - this.last) / 1000;
    this.last = now;
    return dt;
  }

  private frame() {
    const real = this.lap();
    // dynamic resolution: only from real gameplay frames (menus/pauses idle the GPU)
    if ((this.mode === 'field' || this.mode === 'battle') && !this.paused && Graphics.sample(real)) this.resize();
    this.tick(Math.min(real, 1 / 20), true);
  }

  /**
   * Debug helper: advance the simulation with a fixed timestep even when the page is hidden
   * (rAF paused). Yields a macrotask between frames so async battle choreography can progress.
   */
  async debugAdvance(sec: number, render = true) {
    const steps = Math.max(1, Math.round(sec * 60));
    for (let i = 0; i < steps; i++) {
      this.tick(1 / 60, render && i === steps - 1);
      await yieldTask();
    }
    this.lap();
  }

  private tick(dt: number, render: boolean) {
    Input.pollGamepads();
    if (this.mode === 'field' && !this.paused && Input.pressed('Escape', 'PadStart') && this.field.controlsEnabled) this.openPause();
    // Esc / Start back out of a menu sub-state (e.g. a party swap) before closing the menu
    else if (this.paused && Input.pressed('Escape', 'PadStart') && performance.now() - this.pauseOpenedAt > 350) { if (!this.menus.back()) this.closePause(); }
    else if (this.mode === 'title' || this.paused) this.menus.padUpdate();

    if (this.mode === 'field' && !this.paused) this.quickKeys();
    if ((this.mode === 'field' || this.mode === 'battle') && !this.paused) State.current.playTime += dt;

    if (!this.paused) G.uTime.value += dt;
    let view: View = this.field;
    if (this.mode === 'battle') {
      this.battle.update(dt);
      view = this.battle;
    } else if (this.mode === 'title') {
      this.titleT += dt;
      this.field.update(dt);
      // a slow swing before the clock tower, which stands in the gap between the logo and the menu
      const a = Math.sin(this.titleT * 0.05) * 0.14 + 0.06, r = 56, left = 11;
      this.field.camera.position.set(Math.sin(a) * r, 4 + Math.sin(this.titleT * 0.13), -52 + Math.cos(a) * r);
      this.field.camera.lookAt(-Math.cos(a) * left, 19.5, -52 + Math.sin(a) * left);
    } else if (!this.paused && this.mode !== 'transition') this.field.update(dt);
    this.ui.update(dt);
    if (render && !(this.paused && this.pauseRendered)) {
      this.draw(view, dt);
      if (this.paused) this.pauseRendered = true;
    }
    Input.endFrame();
  }
}

const _chan = new MessageChannel();
const _queue: (() => void)[] = [];
_chan.port1.onmessage = () => _queue.shift()?.();
function yieldTask() {
  return new Promise<void>((r) => { _queue.push(r); _chan.port2.postMessage(0); });
}
