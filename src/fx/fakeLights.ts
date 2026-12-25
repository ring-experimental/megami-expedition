import * as THREE from 'three';
import { G, MAX_LIGHTS } from '../gfx/ink';
import type { Actor } from '../models/actor';

/**
 * Cheap stand-in for THREE.PointLight (lamps, wisps, projectiles, hit flashes).
 *
 * Adding/removing a real point light changes `numPointLights` in three.js' program cache key, so
 * every lit material recompiles (measured 2.8 s freezes on ANGLE/D3D11). Fake lights live in the
 * fixed-size uniform array that every ink material shares (gfx/ink.ts `G.uLP/uLC`), so they can
 * appear and disappear freely. Only one scene renders per frame: its light set is uploaded right
 * before rendering (Game.draw).
 */
export class FakeLight {
  position = new THREE.Vector3();
  color = new THREE.Color();
  /** Same scale as PointLight.intensity; the ink shader gets its square root (see uploadFakeLights). */
  intensity = 0;
  /** Cutoff distance (like PointLight.distance). */
  distance = 8;
  /** Lights with higher priority win when more are in range than the shader has slots. */
  priority = 0;
  constructor(color: THREE.ColorRepresentation = 0xffffff, intensity = 0, distance = 8) {
    this.color.set(color);
    this.intensity = intensity;
    this.distance = distance;
  }
  /** Take over the lamp a creature carries (models/actor.ts). */
  follow(s: NonNullable<Actor['light']>, on = true) {
    this.position.copy(s.p);
    this.color.set(s.c);
    this.distance = s.r / REACH;
    this.intensity = on ? (s.k / GAIN) ** 2 : 0;
  }
}

/** Flat cel shading has no highlights to hold back, so light grows with the root of the intensity. */
const GAIN = 0.6;
/** Its falloff is also quicker at the rim than a point light's. */
const REACH = 1.1;

/** All fake lights of one scene. */
export class FakeLightSet {
  lights: FakeLight[] = [];
  add(l: FakeLight) {
    this.lights.push(l);
    return l;
  }
  remove(l: FakeLight) {
    const i = this.lights.indexOf(l);
    if (i >= 0) this.lights.splice(i, 1);
  }
}

const _pick: { l: FakeLight; score: number }[] = [];

/** Choose the most relevant lights for `camera` and upload them (call right before rendering). */
export function uploadFakeLights(set: FakeLightSet, camera: THREE.Camera, max = MAX_LIGHTS) {
  const cam = camera.position;
  _pick.length = 0;
  for (const l of set.lights) {
    if (l.intensity <= 0) continue;
    // lights whose sphere is far from the camera barely touch the screen
    const d = Math.max(0, l.position.distanceTo(cam) - l.distance);
    if (d < 90) _pick.push({ l, score: d - l.priority * 1000 });
  }
  if (_pick.length > max) _pick.sort((a, b) => a.score - b.score);
  const n = Math.min(_pick.length, max);
  for (let i = 0; i < n; i++) {
    const { l } = _pick[i];
    G.uLP.value[i].set(l.position.x, l.position.y, l.position.z, l.distance * REACH);
    G.uLC.value[i].set(l.color.r, l.color.g, l.color.b).multiplyScalar(GAIN * Math.sqrt(l.intensity));
  }
  G.uNL.value = n;
}
