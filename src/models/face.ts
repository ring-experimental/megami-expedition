/** 머리에 붙는 손그림 얼굴과, 가마에서 결을 따라 뻗는 머리 뭉치 */
import * as THREE from 'three';
import type { Geo } from '../gfx/geo';
import { G, SHADE } from '../gfx/ink';
import { mulberry } from '../gfx/util';

export type Expr = 'normal' | 'blink' | 'fight' | 'happy' | 'hurt' | 'sad' | 'closed' | 'open' | 'wide';
type Look = { iris: [string, string]; brow: string; skinLine: string; lash?: boolean; stern?: boolean };
const W = 704;
const H = 512;

export class Face {
  mesh: THREE.Mesh;
  mat: THREE.ShaderMaterial;
  private cur = '';
  private x: CanvasRenderingContext2D;
  private tex: THREE.CanvasTexture;
  constructor(R: number, private o: Look) {
    const cv = document.createElement('canvas');
    cv.width = W;
    cv.height = H;
    this.x = cv.getContext('2d')!;
    this.tex = new THREE.CanvasTexture(cv);
    this.tex.colorSpace = THREE.SRGBColorSpace;
    this.tex.anisotropy = 8;
    const a = 0.95;
    this.mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
      uniforms: { ...G, t: { value: this.tex }, uFlashK: { value: 0 }, uFlash: { value: new THREE.Color('#fff3d0') } },
      vertexShader: `varying vec2 vU; varying vec3 vN; varying vec3 vP; void main(){ vU=uv; vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`,
      fragmentShader: `varying vec2 vU; varying vec3 vN; varying vec3 vP; uniform sampler2D t; uniform float uFlashK; uniform vec3 uFlash; ${SHADE}
        void main(){ vec4 c=texture2D(t,vU); if(c.a<.01) discard; vec3 b=c.rgb/max(c.a,.001)*1.; vec3 N=normalize(vN); float l=smoothstep(.0,.1,dot(N,uSun)); vec3 amb=mix(uGnd,uAmb,N.y*.5+.5);
          vec3 o=b*mix(amb*1.12,uSunCol*.98,l)+fakeLights(b,N,vP); gl_FragColor=vec4(mix(o,uFlash,uFlashK),c.a); }`,
    });
    this.tex.premultiplyAlpha = true;
    this.mesh = new THREE.Mesh(new THREE.SphereGeometry(R * 1.012, 28, 20, Math.PI / 2 - a, a * 2, Math.PI / 2 - 0.62, 1.38), this.mat);
    this.mesh.scale.set(1, 0.98, 0.97);
    this.mesh.renderOrder = 2;
    this.draw('normal');
  }
  draw(e: Expr) {
    if (e === this.cur) return;
    this.cur = e;
    const x = this.x;
    const o = this.o;
    x.clearRect(0, 0, W, H);
    x.lineCap = 'round';
    x.lineJoin = 'round';
    const INK = '#1b1210';
    // 홍조: 펜 빗금
    x.strokeStyle = 'rgba(214,92,70,.5)';
    x.lineWidth = 5;
    for (const s of [-1, 1]) for (let i = 0; i < 3; i++) {
      x.beginPath();
      x.moveTo(W / 2 + s * 190 + i * 13 - 13, 330);
      x.lineTo(W / 2 + s * 190 + i * 13 - 23, 348);
      x.stroke();
    }
    for (const s of [-1, 1]) {
      x.save();
      x.translate(W / 2 + s * 134, 240);
      x.scale(s * 1.24, 1.24);
      this.eye(x, e, INK, s);
      this.brow(x, e);
      x.restore();
    }
    // 코
    x.strokeStyle = o.skinLine;
    x.lineWidth = 5;
    x.beginPath();
    x.moveTo(W / 2 + 3, 306);
    x.lineTo(W / 2 + 9, 318);
    x.lineTo(W / 2 - 1, 320);
    x.stroke();
    // 입
    x.strokeStyle = INK;
    x.fillStyle = '#7b2a24';
    x.lineWidth = 6;
    const cx = W / 2;
    x.beginPath();
    if (e === 'happy' || e === 'open') {
      x.moveTo(cx - 34, 366);
      x.quadraticCurveTo(cx, 374, cx + 34, 366);
      x.quadraticCurveTo(cx + 22, e === 'open' ? 418 : 412, cx, e === 'open' ? 418 : 412);
      x.quadraticCurveTo(cx - 22, 412, cx - 34, 366);
      x.fill();
      x.stroke();
      x.fillStyle = '#f4ead8';
      x.fillRect(cx - 24, 370, 48, 9);
    } else if (e === 'hurt') {
      x.moveTo(cx - 26, 384);
      x.quadraticCurveTo(cx - 12, 366, cx, 382);
      x.quadraticCurveTo(cx + 12, 398, cx + 26, 380);
      x.stroke();
    } else if (e === 'wide') {
      x.ellipse(cx, 384, 13, 17, 0, 0, 7);
      x.fill();
      x.stroke();
    } else if (e === 'fight') {
      x.moveTo(cx - 24, 380);
      x.quadraticCurveTo(cx, 372, cx + 26, 384);
      x.stroke();
    } else if (e === 'sad') {
      x.moveTo(cx - 20, 386);
      x.quadraticCurveTo(cx, 372, cx + 20, 386);
      x.stroke();
    } else {
      const k = o.stern ? 0 : 10;
      x.moveTo(cx - 24, 376);
      x.quadraticCurveTo(cx, 376 + k, cx + 24, 374);
      x.stroke();
    }
    this.tex.needsUpdate = true;
  }
  /** 바깥쪽이 +x */
  private eye(x: CanvasRenderingContext2D, e: Expr, INK: string, s: number) {
    const o = this.o;
    x.strokeStyle = INK;
    if (e === 'blink' || e === 'closed') {
      x.lineWidth = 10;
      x.beginPath();
      x.moveTo(-46, 6);
      x.quadraticCurveTo(0, 34, 50, 2);
      x.stroke();
      if (o.lash) {
        x.lineWidth = 6;
        x.beginPath();
        x.moveTo(46, 6);
        x.lineTo(62, 16);
        x.stroke();
      }
      return;
    }
    if (e === 'happy') {
      x.lineWidth = 11;
      x.beginPath();
      x.moveTo(-46, 24);
      x.quadraticCurveTo(0, -34, 50, 22);
      x.stroke();
      return;
    }
    if (e === 'hurt') {
      x.lineWidth = 11;
      x.beginPath();
      x.moveTo(44, -28);
      x.lineTo(-28, 4);
      x.lineTo(44, 34);
      x.stroke();
      return;
    }
    const top = e === 'fight' || o.stern ? -44 : e === 'wide' ? -70 : -60;
    const inn = e === 'fight' ? -18 : -30;
    const shape = () => {
      x.beginPath();
      x.moveTo(-46, 12);
      x.bezierCurveTo(-46, inn, -20, top, 10, top);
      x.bezierCurveTo(40, top, 56, e === 'fight' ? -40 : -30, 56, -8);
      x.bezierCurveTo(56, 40, 34, 58, 4, 58);
      x.bezierCurveTo(-24, 58, -44, 44, -46, 12);
    };
    x.save();
    shape();
    x.clip();
    x.fillStyle = '#fbf6ec';
    x.fillRect(-80, -90, 160, 180);
    x.fillStyle = 'rgba(120,110,140,.45)';
    x.fillRect(-80, -90, 160, 90 + top + 18);
    // 홍채 (좌우 반전된 좌표계라 하이라이트 위치만 되돌린다)
    const ix = 4;
    const g = x.createLinearGradient(0, -52, 0, 54);
    g.addColorStop(0, o.iris[0]);
    g.addColorStop(0.5, o.iris[0]);
    g.addColorStop(1, o.iris[1]);
    x.fillStyle = g;
    const k = e === 'wide' ? 0.78 : 1;
    x.beginPath();
    x.ellipse(ix, 4, 37 * k, 52 * k, 0, 0, 7);
    x.fill();
    x.lineWidth = 6;
    x.strokeStyle = 'rgba(20,12,10,.85)';
    x.stroke();
    x.fillStyle = '#120c0b';
    x.beginPath();
    x.ellipse(ix, 0, 16 * k, 25 * k, 0, 0, 7);
    x.fill();
    x.fillStyle = '#fffdf6';
    x.beginPath();
    x.ellipse(ix - s * 14, -22, 11, 14, 0, 0, 7);
    x.fill();
    x.globalAlpha = 0.75;
    x.beginPath();
    x.ellipse(ix + s * 13, 27, 7, 8, 0, 0, 7);
    x.fill();
    x.restore();
    // 윗눈꺼풀: 바깥으로 갈수록 굵은 붓 선
    x.fillStyle = INK;
    x.beginPath();
    x.moveTo(-50, 14);
    x.bezierCurveTo(-50, inn - 4, -22, top - 7, 10, top - 7);
    x.bezierCurveTo(44, top - 7, 62, -38, 64, -10);
    x.lineTo(o.lash ? 76 : 68, o.lash ? -22 : -8);
    x.lineTo(60, 8);
    x.bezierCurveTo(54, -20, 40, top + 13, 10, top + 9);
    x.bezierCurveTo(-18, top + 9, -38, inn + 8, -44, 14);
    x.closePath();
    x.fill();
    if (o.lash) {
      x.beginPath();
      x.moveTo(50, -40);
      x.lineTo(80, -48);
      x.lineTo(60, -20);
      x.fill();
    }
    x.lineWidth = 4;
    x.beginPath();
    x.moveTo(-26, 56);
    x.quadraticCurveTo(6, 66, 36, 50);
    x.stroke();
  }
  private brow(x: CanvasRenderingContext2D, e: Expr) {
    const o = this.o;
    const [a, b] = ({ fight: [-62, -102], sad: [-112, -82], hurt: [-60, -84], happy: [-104, -98], wide: [-116, -112] } as Record<string, [number, number]>)[e] ?? (o.stern ? [-74, -90] : [-88, -94]);
    x.fillStyle = o.brow;
    x.beginPath();
    x.moveTo(-50, a + 7);
    x.quadraticCurveTo(0, (a + b) / 2 - 16, 58, b + 6);
    x.quadraticCurveTo(0, (a + b) / 2 + 5, -48, a + (o.lash ? 13 : 20));
    x.closePath();
    x.fill();
  }
}

type Row = { /** 가마에서의 각도 */ a: number; n: number; from: number; to: number; len: number; w: number; /** 바깥으로 뜨는 정도 */ out: number; bend?: number; g?: number; jit?: number; sweep?: number };
/** 가마(crown)를 중심으로 줄지어 머리 뭉치를 심는다. from/to는 도(0 = 정면, + = 왼쪽) */
export function hairClumps(geo: Geo, R: number, rows: Row[], c: string, crown = new THREE.Vector3(0, 0.95, -0.3), seed = 3) {
  const rnd = mulberry(seed);
  const A = crown.clone().normalize();
  const B = new THREE.Vector3(0, 0, 1).addScaledVector(A, -A.z).normalize();
  const S = new THREE.Vector3().crossVectors(A, B);
  for (const r of rows)
    for (let i = 0; i < r.n; i++) {
      const j = r.jit ?? 0.12;
      const ph = THREE.MathUtils.degToRad(r.n === 1 ? r.from : r.from + ((r.to - r.from) * i) / (r.n - (Math.abs(r.to - r.from) >= 359 ? 0 : 1))) + (rnd() - 0.5) * j;
      const a = r.a + (rnd() - 0.5) * j;
      const ring = B.clone().multiplyScalar(Math.cos(ph)).addScaledVector(S, Math.sin(ph));
      const nrm = A.clone().multiplyScalar(Math.cos(a)).addScaledVector(ring, Math.sin(a));
      const tan = A.clone().multiplyScalar(-Math.sin(a)).addScaledVector(ring, Math.cos(a));
      const d = tan.multiplyScalar(1 - r.out).addScaledVector(nrm, r.out);
      d.y -= r.g ?? 0;
      d.addScaledVector(new THREE.Vector3().crossVectors(nrm, d), r.sweep ?? 0).normalize();
      const L = r.len * (0.86 + rnd() * 0.3);
      const w = r.w * (0.9 + rnd() * 0.25);
      const prof = [[0, 0], [w * 0.75, 0], [w, L * 0.22], [w * 0.78, L * 0.52], [w * 0.36, L * 0.8], [0, L]].map(([x, y]) => new THREE.Vector2(x, y));
      const g = new THREE.LatheGeometry(prof, 7);
      const p = g.attributes.position as THREE.BufferAttribute;
      for (let k = 0; k < p.count; k++) {
        const u = p.getY(k) / L;
        p.setZ(k, p.getZ(k) * 0.5 + (r.bend ?? 0) * L * u * u);
      }
      g.computeVertexNormals();
      const X = new THREE.Vector3().crossVectors(d, nrm).normalize();
      const Z = new THREE.Vector3().crossVectors(X, d).normalize();
      const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, d, Z));
      const at = nrm.clone().multiplyScalar(R * 0.99).addScaledVector(d, -L * 0.12);
      geo.add(g, { c, p: [at.x, at.y, at.z], q });
    }
  return geo;
}
