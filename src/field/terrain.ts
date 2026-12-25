import * as THREE from 'three';
import { clamp } from '../core/utils';
import type { Circle, TerrainDef } from '../data/zones';
import { G, SHADE } from '../gfx/ink';
import { artTex } from '../gfx/sky';
import { TAU, mulberry, noise2 } from '../gfx/util';

/** The current zone's terrain (roads get flattened and painted as dirt, plazas paved). Set by Ground. */
let T: TerrainDef;
function segDist(px: number, pz: number, ax: number, az: number, bx: number, bz: number) {
  const dx = bx - ax, dz = bz - az;
  const t = clamp(((px - ax) * dx + (pz - az) * dz) / (dx * dx + dz * dz), 0, 1);
  const x = ax + dx * t - px, z = az + dz * t - pz;
  return Math.sqrt(x * x + z * z);
}

export function roadDist(x: number, z: number) {
  let d = Infinity;
  for (const r of T.roads) for (let i = 0; i < r.length - 1; i++) d = Math.min(d, segDist(x, z, r[i][0], r[i][1], r[i + 1][0], r[i + 1][1]));
  return d;
}

const ss = (e0: number, e1: number, x: number) => {
  const t = clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
};

export function plazaMask(x: number, z: number) {
  let m = 0;
  for (const p of T.plazas) m = Math.max(m, 1 - ss(p.r - 3, p.r + 2, Math.hypot(x - p.x, z - p.z)));
  return m;
}
export function roadMask(x: number, z: number) {
  return 1 - ss(2.2, 4.2, roadDist(x, z));
}

function edgeFactor(x: number, z: number) {
  return ss(T.edge[0], T.edge[1], Math.hypot(x, z));
}

export function heightAt(x: number, z: number) {
  if (T.rooms) return 0.05; // interiors: flat floors, the walls stand on their own
  const k = T.seed * 0.37;
  let h = T.hills * (
    1.3 * Math.sin(x * 0.045 + 1.3 + k) * Math.cos(z * 0.05 - 0.7) +
    0.6 * Math.sin(x * 0.11 + z * 0.07 + k) +
    0.3 * Math.sin(z * 0.19 - x * 0.05) +
    0.15 * Math.sin(x * 0.37) * Math.sin(z * 0.29));
  const rm = roadMask(x, z);
  const pm = plazaMask(x, z);
  h = h * (1 - rm * 0.7);
  h = h * (1 - pm) + 0.05 * pm;
  for (const f of T.flat ?? []) {
    const m = 1 - ss(f.r, f.r + 7, Math.hypot(x - f.x, z - f.z));
    h = h * (1 - m) + 0.05 * m;
  }
  const e = edgeFactor(x, z);
  // rolling hills close the horizon
  if (e > 0) h += e ** 1.3 * (9 + 12 * noise2(x * 0.045 + T.seed, z * 0.045 + 9));
  return h;
}

/** 땅의 한 변(m)과 1m 격자의 점 수 */
const SIZE = 240, N = SIZE + 1;
/** 땅 무늬 그림의 한 변(화소). 한 화소가 0.5m */
const MASK = SIZE * 2;
const lit = () => ({ ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...G });

/** 땅: 풀과 흙은 그린 무늬를 섞고, 광장과 포장된 마을에는 먹선으로 나눈 판석을 깐다. 실내는 바닥도 벽도 돌이다 */
const newGround = () => new THREE.ShaderMaterial({
  lights: true,
  uniforms: {
    ...lit(), tG: { value: artTex('tex_grass', { repeat: true }) }, tD: { value: artTex('tex_dirt', { repeat: true }) }, /* r 길, g 결정, b 판석, a 풀이 없는 곳 */ tM: { value: null },
    /* 광장마다 가운데 x·z, 반지름 */ uPl: { value: [0, 1, 2].map(() => new THREE.Vector3()) }, /* 황동 고리 둘의 반지름, 방이라면 벽까지의 거리 */ uRg: { value: [0, 1, 2].map(() => new THREE.Vector3()) },
    uTG: { value: new THREE.Color() }, uTD: { value: new THREE.Color() }, uTS: { value: new THREE.Color() }, uTT: { value: new THREE.Color() }, uIn: { value: 0 }, uAsh: { value: 0 },
  },
  vertexShader: /* glsl */ `varying vec3 vP; varying vec3 vN;
    #include <common>
    #include <shadowmap_pars_vertex>
    void main(){ vec4 worldPosition=modelMatrix*vec4(position,1.); vP=worldPosition.xyz; vN=normal; vec3 transformedNormal=normalize(normalMatrix*normal); vec4 mvPosition=viewMatrix*worldPosition; gl_Position=projectionMatrix*mvPosition;
    #include <shadowmap_vertex>
    }`,
  fragmentShader: /* glsl */ `varying vec3 vP; varying vec3 vN; uniform sampler2D tG,tD,tM; uniform vec3 uPl[3]; uniform vec3 uRg[3]; uniform vec3 uTG,uTD,uTS,uTT; uniform float uIn,uAsh;
    #include <common>
    #include <packing>
    #include <lights_pars_begin>
    #include <shadowmap_pars_fragment>
    #include <shadowmask_pars_fragment>
    ${SHADE}
    // 판석 한 장: x 틈의 먹, y 돌마다 다른 밝기. e는 가까운 두 틈까지의 거리(m)
    vec2 slab(vec2 p, vec2 id, vec2 e, float fw){ float d=min(e.x,e.y)+(vnoise(p*2.3+id*7.)-.5)*.08; return vec2((1.-smoothstep(.02,.055+fw,d))*(1.-smoothstep(.12,.5,fw)), h21(id+3.7)); }
    vec2 rows(vec2 p, vec2 s, float fw){ vec2 q=p/s; q.x+=.5*mod(floor(q.y),2.)+h21(vec2(floor(q.y),1.))*.3; vec2 f=fract(q); return slab(p,floor(q),min(f,1.-f)*s,fw); }
    vec2 rings(vec2 p, float fw){ float r=length(p), w=1.65, b=floor(r/w), f=fract(r/w), n=max(floor(6.2832*(b+.5)*w/2.3),1.); float a=(atan(p.y,p.x)/6.2832+.5)*n+h21(vec2(b,5.)), t=fract(a); return slab(p,vec2(b,mod(floor(a),n)),vec2(min(f,1.-f)*w,min(t,1.-t)/n*6.2832*r),fw); }
    void main(){ vec3 N=normalize(vN); vec3 V=normalize(cameraPosition-vP); float fw=length(fwidth(vP))*.6;
      vec4 k=texture2D(tM,vP.xz/${SIZE}.+.5), m=vec4(0.,0.,.55,0.);
      vec3 g=texture2D(tG,vP.xz*.105).rgb; if(uQ>.5) g=mix(g,texture2D(tG,vP.zx*.031+.3).rgb,.35);
      float big=uQ>.5 ? vfbm(vP.xz*.035+4.) : vnoise(vP.xz*.04+4.);
      g*=mix(vec3(.96,1.0,.86),vec3(1.32,1.18,.72),smoothstep(.35,.7,big)); g*=1.12*uTG;
      vec3 d=texture2D(tD,vP.xz*.12).rgb; if(uQ>.5) d=mix(d,texture2D(tD,vP.zx*.037).rgb,.35); d*=vec3(1.16,1.1,1.02);
      float grain=dot(d,vec3(.4)); d*=uTD;
      g=mix(g,vec3(dot(g,vec3(.35,.5,.15))),uAsh); d=mix(d,vec3(dot(d,vec3(.4,.45,.15))),uAsh);
      float e=(vnoise(vP.xz*1.7)-.5)*.42; if(uQ>.5) e+=(vnoise(vP.xz*6.)-.5)*.2;
      float pm=smoothstep(.4,.52,k.r+e);
      vec3 b=mix(g,d,pm);
      // 길 가장자리의 붓 선
      float ed=smoothstep(.34,.42,k.r+e)*(1.-smoothstep(.42,.5,k.r+e)); b*=1.-ed*.32;
      float cm=smoothstep(.3,.62,k.g+e*.7); float l=dot(b,vec3(.33)); b=mix(b,vec3(.52,.48,.74)*(l*1.5+.12),cm*.78);
      float slope=smoothstep(.93,.8,N.y); vec3 cl=mix(texture2D(tD,vP.xy*.1).rgb,texture2D(tD,vP.zy*.1).rgb,smoothstep(.35,.65,abs(N.x)/(abs(N.x)+abs(N.z)+1e-4)))*vec3(.95,.9,.86)*uTD; cl=mix(cl,vec3(dot(cl,vec3(.4,.45,.15))),uAsh); b=mix(b,cl,slope*.75);
      float st=max(uIn,smoothstep(.46,.52,k.b+e*.3));
      if(st>.001){
        vec2 c=vP.xz, rg=vec2(0.); float R=0., round=0., rm=1e3, brim=9., wall=step(N.y,.5);
        for(int i=0;i<3;i++){ vec2 q=vP.xz-uPl[i].xy; float l=length(q); if(uPl[i].z>0.) brim=min(brim,abs(l-uPl[i].z-2.8)); if(uPl[i].z>0.&&l<uPl[i].z+2.8){ c=q; R=l; rg=uRg[i].xy; rm=uRg[i].z; round=1.; } }
        vec2 s=wall>.5 ? rows(vec2(atan(c.y,c.x)*R,vP.y),vec2(1.9,.82),fw) : round>.5 ? rings(c,fw) : rows(vP.xz,vec2(2.3,1.5),fw);
        // 바닥의 황동 고리와 벽을 두른 황동 띠
        float t=wall>.5 ? min(abs(vP.y-3.6),abs(vP.y-9.4)) : min(rg.x>0.?abs(R-rg.x):9.,rg.y>0.?abs(R-rg.y):9.);
        float br=1.-smoothstep(.25,.27+fw,t), ln=smoothstep(.2,.26,t)*(1.-smoothstep(.32,.36+fw,t));
        // 벽 아래의 굽도리와 벽과 바닥이 만나는 그늘
        float foot=wall*(1.-smoothstep(.62,.64+fw,vP.y)), corner=wall>.5 ? 1.-smoothstep(.05,2.2,vP.y) : uIn*smoothstep(rm-2.6,rm,R);
        ln=max(ln,wall>.5 ? 1.-smoothstep(.03,.06+fw,abs(vP.y-.64)) : 1.-smoothstep(.05,.09+fw,brim)); s.x*=1.-foot;
        // 둥근 벽은 해를 등진 쪽도 위에서 드는 빛을 받는다
        if(wall>.5) N=normalize(N+vec3(0.,1.5,0.));
        vec3 sc=mix(uTS*(.72+.42*s.y*(1.-foot))*(.5+1.15*grain)*(1.-foot*.3),uTT,br)*(1.-.38*corner*corner); float ink=max(s.x*(1.-br),ln);
        b=mix(b*(1.-.4*smoothstep(.36,.46,k.b+e*.3)),sc*(1.-ink*.82),st); m=mix(m,vec4(br*.9,0.,.75,0.),st);
      }
      float sh=getShadowMask()*cloudShade(vP);
      gl_FragColor=vec4(inkFog(inkShade(b,N,V,vP,vP,m,sh,2.1),vP,cameraPosition),1.); }`,
});
let _gm: THREE.ShaderMaterial | undefined;
const groundMat = () => (_gm ??= newGround());
function dress(m: THREE.ShaderMaterial, tint: TerrainDef['tint'], plazas: TerrainDef['plazas'], rooms: Circle[] = []) {
  const u = m.uniforms;
  u.uTG.value.set(tint.grass);
  u.uTD.value.set(tint.dirt);
  u.uTS.value.set(tint.stone);
  u.uTT.value.set(tint.trim);
  u.uIn.value = rooms.length ? 1 : 0;
  u.uAsh.value = tint.ash ?? 0;
  for (let i = 0; i < 3; i++) {
    const p = plazas[i];
    u.uPl.value[i].set(p?.x ?? 0, p?.z ?? 0, p?.r ?? 0);
    u.uRg.value[i].set(p?.rings?.[0] ?? 0, p?.rings?.[1] ?? 0, rooms[i]?.r ?? 1e3);
  }
}
/** 둥근 방의 바닥과 벽. 벽은 안쪽에서만 보여서, 카메라가 벽 너머로 물러나도 방 안을 가리지 않는다 */
function roomGeos(r: Circle) {
  const floor = new THREE.CircleGeometry(r.r + 0.4, 64).rotateX(-Math.PI / 2).translate(r.x, 0.05, r.z);
  const wall = new THREE.CylinderGeometry(r.r + 0.3, r.r + 0.3, 17, 96, 1, true).translate(r.x, 8.4, r.z);
  wall.index!.array.reverse();
  const n = wall.attributes.normal;
  for (let i = 0; i < n.count; i++) n.setXYZ(i, -n.getX(i), 0, -n.getZ(i));
  return [floor, wall];
}
/** 전투 무대로 쓰는 둥근 방 (battle/stage.ts) */
export function roomMesh(r: Circle, tint: TerrainDef['tint'], rings: number[]) {
  const g = new THREE.Group(), m = newGround();
  dress(m, tint, [{ ...r, rings }], [r]);
  for (const geo of roomGeos(r)) {
    const mesh = new THREE.Mesh(geo, m);
    mesh.receiveShadow = true;
    g.add(mesh);
  }
  g.position.y = -0.05; // 싸우는 이들이 서는 높이가 0이다
  return g;
}

/** 풀 한 포기(잎 6장). 필드와 전투 무대가 함께 쓴다 */
export function tuft() {
  const g = new THREE.InstancedBufferGeometry();
  const pos: number[] = [], idx: number[] = [];
  const r = mulberry(5);
  for (let b = 0; b < 6; b++) {
    const a = (b / 6) * TAU + r() * 0.7;
    const w = 0.028 + r() * 0.02;
    const h = 0.24 + r() * 0.24;
    const lean = 0.08 + r() * 0.15;
    const ox = Math.cos(a) * 0.09 * r() * 2, oz = Math.sin(a) * 0.09 * r() * 2;
    const dx = Math.cos(a), dz = Math.sin(a);
    const i0 = pos.length / 3;
    for (const [t, ww] of [[0, 1], [0.5, 0.8]] as const) for (const s of [-1, 1]) pos.push(ox + dx * lean * t * t - dz * w * ww * s, h * t, oz + dz * lean * t * t + dx * w * ww * s);
    pos.push(ox + dx * lean, h, oz + dz * lean);
    idx.push(i0, i0 + 1, i0 + 2, i0 + 1, i0 + 3, i0 + 2, i0 + 2, i0 + 3, i0 + 4);
  }
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  return { g, r };
}
/** 품질 단계마다 심는 풀 포기 */
const TUFTS = [8000, 18000, 30000];
/** 풀은 주인공을 따라다니는 이 폭(m)의 창 안에만 있다. 자리는 땅에 붙어 있어 움직임이 보이지 않는다 */
const WIN = 46;
let _grass: THREE.Mesh<THREE.InstancedBufferGeometry, THREE.ShaderMaterial> | undefined;
function grassMesh() {
  if (_grass) return _grass;
  const { g, r } = tuft(), n = TUFTS[2], o = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) o.set([r() * WIN, r() * WIN, r() * TAU, 0.7 + r() * 0.75], i * 4);
  g.setAttribute('iO', new THREE.InstancedBufferAttribute(o, 4));
  const m = new THREE.ShaderMaterial({
    lights: true, side: THREE.DoubleSide,
    uniforms: { ...lit(), uC: { value: new THREE.Vector3() }, tH: { value: null }, tM: { value: null }, tG: { value: artTex('tex_grass', { repeat: true }) }, uTG: { value: new THREE.Color() }, uAsh: { value: 0 }, uDn: { value: 1 }, uRad: { value: 76 } },
    vertexShader: /* glsl */ `attribute vec4 iO; uniform vec3 uC,uHero; uniform sampler2D tH,tM; uniform float uTime,uWind,uDn,uRad; varying vec3 vP; varying float vT; varying vec2 vW; varying float vR; varying float vK;
      #include <common>
      #include <shadowmap_pars_vertex>
      float h1(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
      float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y); }
      void main(){ vec2 w=mod(iO.xy-uC.xz+${WIN / 2}.,${WIN}.)-${WIN / 2}.+uC.xz;
        vec4 k=texture2D(tM,w/${SIZE}.+.5); float rn=h1(iO.xy); vR=rn; vK=k.g;
        float dens=smoothstep(.25,.6,vn(w*.13+9.)+.18);
        float keep=step(k.a*2.4+rn*.35,.42)*step(rn,dens*.95+.12)*step(h1(iO.yx),uDn)*step(length(w),uRad);
        float fade=1.-smoothstep(${(WIN * 0.32).toFixed(2)},${(WIN * 0.49).toFixed(2)},length(w-uC.xz));
        float s=iO.w*keep*fade*(1.-k.g*.35)*mix(.75,1.25,dens);
        float c=cos(iO.z),sn=sin(iO.z); vec3 p=position; p.xz=mat2(c,sn,-sn,c)*p.xz; p*=vec3(s,s*1.05,s);
        float y=position.y/.42; vT=y;
        float wd=vn(w*.16+vec2(uTime*1.1,uTime*.5)); float sw=(wd-.35)*.32*uWind+sin(uTime*2.6+w.x*1.7+w.y)*.03;
        p.x+=sw*y*y*s; p.z+=sw*.5*y*y*s;
        float h=texture2D(tH,(w+${SIZE / 2}.5)/${N}.).r;
        vec2 d=w-uHero.xz; float l=length(d); float push=smoothstep(1.05,.15,l)*step(0.,.5-abs(uHero.y-h)); p.xz+=normalize(d+1e-4)*push*y*.3; p.y*=1.-.55*push;
        vec4 worldPosition=vec4(p+vec3(w.x,h-.02,w.y),1.); vP=worldPosition.xyz; vW=w;
        vec3 transformedNormal=normalize((viewMatrix*vec4(0.,1.,0.,0.)).xyz); vec4 mvPosition=viewMatrix*worldPosition; gl_Position=projectionMatrix*mvPosition;
        if(s<.01) gl_Position=vec4(2.,2.,2.,1.);
        #include <shadowmap_vertex>
      }`,
    fragmentShader: /* glsl */ `varying vec3 vP; varying float vT; varying vec2 vW; varying float vR; varying float vK; uniform sampler2D tG; uniform vec3 uTG; uniform float uAsh;
      #include <common>
      #include <packing>
      #include <lights_pars_begin>
      #include <shadowmap_pars_fragment>
      #include <shadowmask_pars_fragment>
      ${SHADE}
      void main(){ vec3 g=texture2D(tG,vW*.105).rgb*uTG; float big=uQ>.5 ? vfbm(vW*.035+4.) : vnoise(vW*.04+4.);
        g*=mix(vec3(.96,1.0,.86),vec3(1.32,1.18,.72),smoothstep(.35,.7,big))*1.12; g=mix(g,vec3(dot(g,vec3(.35,.5,.15))),uAsh*.8);
        vec3 b=g*mix(.62,1.5,vT)*mix(vec3(1.),vec3(1.18,1.08,.72),step(.72,vR)*vT); b=mix(b,vec3(.55,.5,.8)*dot(b,vec3(.5)),smoothstep(.3,.7,vK)*.8);
        float sh=getShadowMask()*cloudShade(vP); vec3 amb=mix(uGnd,uAmb,.75);
        vec3 c=b*mix(amb,uSunCol,sh); float back=pow(max(dot(normalize(vP-cameraPosition),uSun),0.),3.); c+=b*uSunCol*back*vT*sh*.8;
        c+=fakeLights(b,vec3(0.,1.,0.),vP); gl_FragColor=vec4(inkFog(c,vP,cameraPosition),1.); }`,
  });
  _grass = new THREE.Mesh(g, m);
  _grass.frustumCulled = false;
  _grass.receiveShadow = true;
  return _grass;
}

/** 한 지역의 땅과 풀(실내라면 바닥과 벽). 지역을 옮길 때마다 새로 만들고 dispose로 치운다 */
export class Ground {
  root = new THREE.Group();
  private trash: { dispose(): void }[] = [];
  private grass = grassMesh();
  constructor(private def: TerrainDef, private radius: number) {
    T = def;
    dress(groundMat(), def.tint, def.plazas, def.rooms);
    if (def.rooms) for (const r of def.rooms) for (const g of roomGeos(r)) this.add(g);
    else {
      const g = new THREE.PlaneGeometry(SIZE, SIZE, N - 1, N - 1).rotateX(-Math.PI / 2), p = g.attributes.position;
      for (let i = 0; i < p.count; i++) p.setY(i, heightAt(p.getX(i), p.getZ(i)));
      g.computeVertexNormals();
      this.add(g);
      // 풀이 딛고 설 높이
      const hd = new Uint16Array(N * N);
      for (let i = 0; i < hd.length; i++) hd[i] = THREE.DataUtils.toHalfFloat(p.getY(i));
      const hTex = new THREE.DataTexture(hd, N, N, THREE.RedFormat, THREE.HalfFloatType);
      hTex.magFilter = hTex.minFilter = THREE.LinearFilter;
      hTex.needsUpdate = true;
      this.trash.push(hTex);
      this.grass.material.uniforms.tH.value = hTex;
    }
    if (def.grass > 0) this.root.add(this.grass);
  }
  private add(g: THREE.BufferGeometry) {
    const m = new THREE.Mesh(g, groundMat());
    m.receiveShadow = true;
    this.root.add(m);
    this.trash.push(g);
  }
  /** 소품을 다 놓은 뒤에 부른다. bare: 풀을 비울 자리(충돌 원), worn: 발길에 닳아 흙이 드러난 자리, crystals: 땅을 보랏빛으로 물들이는 결정 */
  paint(bare: Circle[], worn: Circle[], crystals: Circle[]) {
    const px = new Uint8Array(MASK * MASK * 4), paved = this.def.paved ?? 0;
    for (let j = 0, o = 0; j < MASK; j++) for (let i = 0; i < MASK; i++, o += 4) {
      const x = (i + 0.5) / 2 - SIZE / 2, z = (j + 0.5) / 2 - SIZE / 2;
      // 길 가장자리는 풀이 들쭉날쭉 파고든다
      const road = 1 - ss(1.5, 3.9, roadDist(x, z) + (noise2(x * 0.24 + 5, z * 0.24) - 0.5) * 2.4), stone = Math.max(plazaMask(x, z), paved ? 1 - ss(paved - 1, paved + 1, Math.hypot(x, z)) : 0);
      px[o] = road * 255;
      px[o + 2] = stone * 255;
      px[o + 3] = Math.max(road, stone) * 255;
    }
    const spot = (c: Circle, r0: number, r1: number, ch: number, v: number) => {
      const a = (w: number) => Math.round(clamp((w + SIZE / 2) * 2, 0, MASK));
      for (let j = a(c.z - r1); j < a(c.z + r1); j++) for (let i = a(c.x - r1); i < a(c.x + r1); i++) {
        const o = (j * MASK + i) * 4 + ch;
        px[o] = Math.max(px[o], v * 255 * (1 - ss(r0, r1, Math.hypot((i + 0.5) / 2 - SIZE / 2 - c.x, (j + 0.5) / 2 - SIZE / 2 - c.z))));
      }
    };
    for (const c of bare) spot(c, c.r + 0.1, c.r + 0.7, 3, 1);
    for (const c of worn) for (const ch of [0, 3]) spot(c, c.r * 0.5, c.r, ch, 1);
    for (const c of crystals) spot(c, c.r * 2.5, c.r * 11, 1, 0.95);
    const t = new THREE.DataTexture(px, MASK, MASK, THREE.RGBAFormat);
    t.magFilter = t.minFilter = THREE.LinearFilter;
    t.needsUpdate = true;
    this.trash.push(t);
    groundMat().uniforms.tM.value = t;
    const u = this.grass.material.uniforms;
    u.tM.value = t;
    u.uTG.value.set(this.def.tint.grass);
    u.uAsh.value = this.def.tint.ash ?? 0;
    u.uDn.value = this.def.grass;
    u.uRad.value = this.radius;
  }
  /** 풀이 난 창을 옮긴다 */
  update(p: THREE.Vector3) {
    this.grass.material.uniforms.uC.value.copy(p);
    this.grass.geometry.instanceCount = TUFTS[G.uQ.value];
  }
  dispose() {
    for (const t of this.trash) t.dispose();
  }
}
