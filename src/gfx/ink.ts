/**
 * 「황동과 잉크」 셰이딩.
 * 초상 일러스트(붓펜 외곽선 + 평면 채색 + 황동 림라이트)와 3D 장면이 한 그림처럼 보이도록,
 * 명암 경계에 펜 해칭을 넣고 금속은 띠 모양 반사로 칠한다. 외곽선은 뒤집힌 껍질(inverted hull)로 그린다.
 */
import * as THREE from 'three';
import { JELLY_F, JELLY_V, jellyUniforms, type JellyUniforms } from './jelly';

export const MAX_LIGHTS = 10;
/** 모든 잉크 재질이 공유하는 장면 유니폼 */
export const G = {
  uTime: { value: 0 },
  uSun: { value: new THREE.Vector3(0.5, 0.62, 0.38).normalize() },
  uSunCol: { value: new THREE.Color('#ffe0ad') },
  uAmb: { value: new THREE.Color('#7f86ab') },
  uGnd: { value: new THREE.Color('#5a4a40') },
  uFogCol: { value: new THREE.Color('#c8b49a') },
  uFogSun: { value: new THREE.Color('#ffd9a0') },
  uFogD: { value: 0.0065 },
  uRes: { value: new THREE.Vector2(1600, 900) },
  uLP: { value: Array.from({ length: MAX_LIGHTS }, () => new THREE.Vector4(0, -999, 0, 1)) },
  uLC: { value: Array.from({ length: MAX_LIGHTS }, () => new THREE.Vector3()) },
  uHero: { value: new THREE.Vector3(0, -99, 0) },
  /** 가리는 소품을 비워 보일 자리(주인공의 가슴)와 세기 0..1. 필드에서만 켠다 */
  uSee: { value: new THREE.Vector4() },
  uWind: { value: 1 },
  uLine: { value: 1 },
  uCloud: { value: 0.5 },
  /** 0 낮음 · 1 보통 · 2 높음. 셰이더 안에서 갈라져 재컴파일이 없다 */
  uQ: { value: 2 },
  /** 지금 켜진 가짜 조명 수 */
  uNL: { value: MAX_LIGHTS },
};

export const NOISE = /* glsl */ `
float h21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float vnoise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x), mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x), f.y); }
float vfbm(vec2 p){ return vnoise(p)*.55 + vnoise(p*2.1+7.3)*.3 + vnoise(p*4.3+3.1)*.15; }
`;

const SCENE = /* glsl */ `
uniform float uTime; uniform vec3 uSun; uniform vec3 uSunCol; uniform vec3 uAmb; uniform vec3 uGnd;
uniform vec3 uFogCol; uniform vec3 uFogSun; uniform float uFogD; uniform float uCloud;
uniform vec4 uLP[${MAX_LIGHTS}]; uniform vec3 uLC[${MAX_LIGHTS}]; uniform float uQ; uniform int uNL;
`;

export const SHADE = /* glsl */ `
${SCENE}
${NOISE}
// 지배 축 기준 평면 좌표 (물체에 붙어 움직인다)
vec2 domUV(vec3 p, vec3 n){ vec3 a=abs(n); return a.y>max(a.x,a.z) ? p.xz : (a.x>a.z ? p.zy : p.xy); }
// 펜 해칭: 어두울수록 선이 굵어진다
float hatch(vec2 uv, float dens, float dark){
  float d = (uv.x*.82 + uv.y)*dens; if(uQ>.5) d += (vnoise(uv*dens*.22)-.5)*1.3;
  float fw = fwidth(d);
  float l = abs(fract(d)-.5)*2.;
  float w = mix(.98,.36,dark);
  float s = smoothstep(w-fw*1.4, w+fw*1.4, l);
  return s * (1.-smoothstep(.28,.62,fw));
}
float cloudShade(vec3 p){ if(uCloud<.01) return 1.; vec2 q=p.xz*.018 + vec2(uTime*.012, uTime*.006); return 1. - uCloud*smoothstep(.5,.68, uQ>.5 ? vfbm(q) : vnoise(q)*.8+.1); }
// step: 빛이 계단처럼 끊어지는 정도
vec3 fakeLights2(vec3 base, vec3 N, vec3 P, float step){
  vec3 s = vec3(0.);
  for(int i=0;i<${MAX_LIGHTS};i++){
    if(i>=uNL) break;
    vec3 d = uLP[i].xyz - P; float l = length(d);
    float a = clamp(1.-l/uLP[i].w, 0., 1.); if(a<=0.) continue; a*=a;
    float nl = max(dot(N, d/max(l,.001)),0.)*.75+.25;
    float v = a*nl; float q = floor(v*5.+.5)/5.;
    s += uLC[i]*mix(v,q,step);
  }
  return base*s;
}
vec3 fakeLights(vec3 base, vec3 N, vec3 P){ return fakeLights2(base, N, P, .55); }
// NO: 무늬를 붙일 면을 고르는 법선, bias: 빛을 덜 받는 자리(음수)
float gSpec = .9;   // 금속에 맺히는 해의 세기 (인물 재질은 uSpec으로 정한다)
vec3 inkShade2(vec3 base, vec3 N, vec3 V, vec3 P, vec3 O, vec3 NO, vec4 mat, float shadow, float dens, float bias){
  float metal = mat.x, glow = mat.y, ha = mat.z;
  float ndl = dot(N, uSun) + bias;
  float aa = fwidth(ndl)*.7 + .012;
  float lit = smoothstep(.06-aa, .06+aa, ndl) * shadow;
  vec2 uv = domUV(O, NO);
  // 붓결: 아주 옅은 명도 흔들림
  float brush = uQ>.5 ? vnoise(vec2(uv.x*1.7+uv.y*.6, uv.y*9.))*.6 + vnoise(uv*3.1)*.4 : .5;
  base *= .9 + .2*brush;
  vec3 amb = mix(uGnd, uAmb, N.y*.5+.5);
  vec3 sh = base*amb;
  vec3 li = base*uSunCol*(.94+.12*smoothstep(.45,.75,ndl));
  vec3 col = mix(sh, li, lit);
  // 해칭: 명암 경계에서 시작해 그늘로 들어가며 촘촘해진다
  float dark = clamp(.25 - ndl*.75 + (1.-shadow)*.25, 0., 1.);
  float hz = hatch(uv, dens, dark)*(1.-lit)*ha;
  col = mix(col, sh*.42, hz*.62);
  // 금속: 화면 공간 띠 반사
  if(metal>.01){
    vec3 Nv = normalize((viewMatrix*vec4(N,0.)).xyz); vec3 Vv = normalize((viewMatrix*vec4(V,0.)).xyz);
    vec3 x = normalize(vec3(Vv.z,0.,-Vv.x)); vec3 y = cross(Vv,x);
    float q = dot(y,Nv)*.42 + dot(x,Nv)*.16 + .5 + (brush-.5)*.05;
    float e = fwidth(q)+.006;
    float b1 = smoothstep(.60-e,.60+e,q)-smoothstep(.73-e,.73+e,q);
    float b2 = smoothstep(.80-e,.80+e,q)-smoothstep(.85-e,.85+e,q);
    float d1 = smoothstep(.27-e,.27+e,q)-smoothstep(.41-e,.41+e,q);
    vec3 env = mix(amb*1.15, uSunCol, .35+.65*lit);
    vec3 m = base*env*(.74 + .62*b1 + .95*b2 - .34*d1);
    vec3 H = normalize(uSun+V);
    float sp = pow(max(dot(N,H),0.), 70.);
    m += uSunCol*smoothstep(.45,.55,sp)*lit*gSpec;
    m = mix(m, sh*.4, hz*.35);
    col = mix(col, m, metal);
  }
  // 황동빛 림
  float f = 1.-max(dot(N,V),0.);
  float rim = smoothstep(.6,.68,f)*smoothstep(-.25,.35,dot(N,normalize(uSun+vec3(0.,.35,0.))));
  float steps = .55;
  #ifdef HERO
    float cloth = smoothstep(0.,.4,ha); rim *= mix(.3,1.,cloth); steps *= cloth;   // 얼굴 살갗에는 띠가 지지 않게 옅게
  #endif
  col += (base*.55+.08)*uSunCol*rim*(.35+.4*lit)*(1.-glow);
  col += fakeLights2(base, N, P, steps);
  col = mix(col, base*(1.4+glow*2.2), clamp(glow,0.,1.));
  return col;
}
vec3 inkShade(vec3 base, vec3 N, vec3 V, vec3 P, vec3 O, vec4 mat, float shadow, float dens){ return inkShade2(base, N, V, P, O, N, mat, shadow, dens, 0.); }
vec3 inkFog(vec3 col, vec3 P, vec3 cam){
  vec3 d = P-cam; float l = length(d); d/=max(l,.001);
  float f = 1.-exp(-pow(l*uFogD,1.45));
  f *= 1.-smoothstep(12.,60.,P.y)*.55;
  float s = pow(max(dot(d,uSun),0.),6.);
  return mix(col, mix(uFogCol,uFogSun,s*.8), clamp(f,0.,1.));
}
`;

/** 카메라와 주인공 사이를 가리거나 렌즈에 바짝 붙은 소품을 만화 망점처럼 비운다 */
const SEE = /* glsl */ `
#ifdef SEE
uniform vec4 uSee; uniform vec2 uRes;
void seeThrough(vec3 P){
  if(uSee.w<=0.) return;
  vec3 a = uSee.xyz-cameraPosition, q = P-cameraPosition; float L = length(a); a /= L;
  float t = dot(q,a); if(t>L-.7) return;
  float R = mix(.6,1.2,clamp(t/L,0.,1.));
  float k = max(1.-smoothstep(R*.5,R,length(q-a*t)), 1.-smoothstep(.9,2.,length(q)))*uSee.w;
  vec2 g = fract(mat2(.7071,-.7071,.7071,.7071)*gl_FragCoord.xy*190./uRes.y)-.5;
  if(length(g)<k*.72) discard;
}
#endif
`;

const VERT = /* glsl */ `
#ifdef UMAT
uniform vec4 uMat;
#else
attribute vec4 aMat;
#endif
#ifdef MAP
varying vec2 vUv;
#endif
#ifdef TILES
attribute vec4 aTex; varying vec4 vTex;
#endif
#ifdef HERO
attribute vec4 aON; varying vec3 vNO; varying vec3 vFace; uniform vec4 uFBox; uniform float uPS;
#endif
#ifdef JELLY
varying vec3 vEye;
${JELLY_V}
#endif
varying vec3 vCol; varying vec4 vMat; varying vec3 vN; varying vec3 vP; varying vec3 vO;
uniform float uTime; uniform float uWind; uniform float uSway;
#include <common>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
void main(){
  vec3 pos = position; vec3 objectNormal = normal;
  #ifdef JELLY
    pos = wobble(position*uPS)/uPS; vEye = (inverse(modelMatrix)*vec4(cameraPosition,1.)).xyz*uPS;
  #endif
  #ifdef USE_SKINNING
    vec3 transformed = pos;
    #include <morphtarget_vertex>
    #include <skinbase_vertex>
    #include <skinnormal_vertex>
    #include <skinning_vertex>
    pos = transformed;
  #endif
  mat4 M = modelMatrix;
  #ifdef USE_INSTANCING
    M = modelMatrix*instanceMatrix;
    mat3 im = mat3(instanceMatrix);
    objectNormal /= vec3(dot(im[0],im[0]),dot(im[1],im[1]),dot(im[2],im[2]));
    objectNormal = im*objectNormal;
  #endif
  vec4 worldPosition = M*vec4(pos,1.);
  if(uSway>0.){ float k = uSway*max(pos.y-1.2,0.)*uWind;
    worldPosition.x += sin(uTime*1.3+worldPosition.x*.35+worldPosition.z*.2)*k; worldPosition.z += cos(uTime*1.05+worldPosition.z*.3)*k*.6; }
  vec3 transformedNormal = normalize(normalMatrix*objectNormal);
  vN = normalize((vec4(transformedNormal,0.)*viewMatrix).xyz);
  vP = worldPosition.xyz;
  #ifdef HERO
    // 무늬와 얼굴 그림은 묶는 자세의 자리에 붙인다
    vO = position*uPS; vNO = normal;
    vFace = vec3((vO.xy-uFBox.xy)/(uFBox.zw-uFBox.xy), aON.w<0. ? smoothstep(.02,.05,vO.z) : 0.);
  #else
  vO = position*vec3(length(M[0].xyz),length(M[1].xyz),length(M[2].xyz)); // 뼈로 움직여도 무늬가 미끄러지지 않게 묶는 자세의 자리
  #endif
  #ifdef UMAT
    vMat = uMat;
  #else
    vMat = aMat;
  #endif
  #ifdef MAP
    vUv = uv;
  #endif
  #ifdef TILES
    vTex = aTex;
  #endif
  #ifdef USE_COLOR
    vCol = color;
  #else
    vCol = vec3(1.);
  #endif
  #ifdef USE_INSTANCING_COLOR
    vCol *= instanceColor;
  #endif
  vec4 mvPosition = viewMatrix*worldPosition;
  gl_Position = projectionMatrix*mvPosition;
  #include <shadowmap_vertex>
}`;

const FRAG = /* glsl */ `
varying vec3 vCol; varying vec4 vMat; varying vec3 vN; varying vec3 vP; varying vec3 vO;
uniform vec3 uFlash; uniform float uFlashK; uniform float uDis; uniform vec3 uTint; uniform float uTintK; uniform float uDens; uniform float uLit;
#ifdef TRI
uniform sampler2D uTri; uniform float uTriS; uniform float uTriK;
#endif
#ifdef TILES
uniform highp sampler2DArray uTile; varying vec4 vTex;
vec3 tile(vec2 q, float k){ vec3 t = texture(uTile, vec3(q,k)).rgb; return t*t*3.; }
#endif
#ifdef MAP
uniform sampler2D uMap; varying vec2 vUv;
#endif
#ifdef HERO
uniform sampler2D uAux; uniform sampler2D uFace; uniform vec2 uFace2; uniform float uGlow; uniform float uOut; uniform float uSpec; uniform vec4 uHot; varying vec3 vNO; varying vec3 vFace;
#endif
#include <common>
#include <packing>
#include <lights_pars_begin>
#include <shadowmap_pars_fragment>
#include <shadowmask_pars_fragment>
${SHADE}
${SEE}
#ifdef JELLY
${JELLY_F}
#endif
void main(){
  #ifdef SEE
    seeThrough(vP);
  #endif
  float al = 1.; vec4 m = vMat;
  #ifdef MAP
    vec4 tx = texture2D(uMap, vUv);
    #ifdef CUT
      // 잎: 멀어질수록 성겨 보이지 않게 투명도를 밉 단계만큼 키우고, 가장자리는 한 픽셀 폭으로 자른다
      vec2 tq = vUv*vec2(textureSize(uMap,0)); vec2 dx = dFdx(tq), dy = dFdy(tq);
      al = tx.a*(1.+.28*max(0., .5*log2(max(dot(dx,dx),dot(dy,dy)))));
      al = (al-.45)/max(fwidth(al),.001)+.5;
      if(al < (uQ>1.5 ? .02 : .5)) discard;
      al = min(al,1.);
    #else
      m.x *= max(0., tx.a-.1)/.9; // 불투명한 그림의 알파는 금속도
    #endif
  #endif
  vec3 N = normalize(vN);
  #ifndef CUT
  if(!gl_FrontFacing) N=-N;
  #endif
  vec3 V = normalize(cameraPosition-vP);
  float dn = 1.;
  if(uDis>0.){ dn = vfbm(domUV(vO,N)*5.+vO.y*2.); if(dn<uDis) discard; }
  vec3 base = vCol;
  #ifdef MAP
    base *= tx.rgb;
  #endif
  #ifdef TILES
    // 재료 그림 (gfx/tiles.ts): 면에 펴 붙였거나 세 방향에서 비춘다
    // 번호와 방법은 삼각형마다 하나라 갈라 읽어도 밉 단계가 어긋나지 않는다
    float tk = floor(vTex.z+.5)-1.;
    if(tk>-.5){
      if(vTex.w>.5){
        vec3 tw = pow(abs(N),vec3(4.)), to = vO*vTex.x; tw/=tw.x+tw.y+tw.z;
        base *= tile(to.zy,tk)*tw.x + tile(to.xz,tk)*tw.y + tile(to.xy,tk)*tw.z;
      } else base *= tile(vTex.xy,tk);
    } else {
  #endif
  #ifdef TRI
    vec3 w = pow(abs(N),vec3(4.)); w/=w.x+w.y+w.z;
    vec3 t = texture2D(uTri,vO.zy*uTriS).rgb*w.x + texture2D(uTri,vO.xz*uTriS).rgb*w.y + texture2D(uTri,vO.xy*uTriS).rgb*w.z;
    #ifdef TRIM
    base = mix(base, base*t*2.6, uTriK*step(.5,vMat.w));
    #else
    base = mix(base, base*t*2.6, uTriK*(1.-vMat.y)*step(.5,vMat.w));
    #endif
  #endif
  #ifdef TILES
    }
  #endif
  float sh = getShadowMask()*cloudShade(vP);
  m.y *= uLit;
  #ifdef HERO
    // 그늘 자리·해칭·발광 그림과, 얼굴에 붙이는 입 그림(표정마다 한 칸)
    vec3 ax = texture2D(uAux, vUv).rgb; float bias = (ax.r-1.)*1.15, gl = ax.b*uGlow; m.z *= ax.g; m.y += gl; gSpec = uSpec;
    base = mix(base, uHot.rgb, uHot.a*clamp(gl,0.,1.)); base *= 1.-uOut*.9*smoothstep(.02,.16,ax.b);
    if(vFace.z>0. && vFace.x>0. && vFace.x<1. && vFace.y>0. && vFace.y<1.){
      vec4 f = texture2D(uFace, (uFace2+vec2(clamp(vFace.x,.004,.996), 1.-clamp(vFace.y,.004,.996)))*vec2(.25,.5));
      base = mix(base, f.rgb, f.a*vFace.z); bias = mix(bias, 0., f.a*vFace.z*.6);
    }
    #ifdef JELLY
      jelly(base, m.y, bias, m.z);
    #endif
    vec3 col = inkShade2(base, N, V, vP, vO, normalize(vNO), m, sh, uDens, bias);
    #ifdef JELLY
      col += uSunCol*smoothstep(.45,.55,pow(max(dot(N,normalize(uSun+V)),0.),90.))*smoothstep(.42,.58,vO.y)*sh*uSpec;
    #endif
  #else
    vec3 col = inkShade(base, N, V, vP, vO, m, sh, uDens);
  #endif
  col = mix(col, uTint*(.35+dot(col,vec3(.35))), uTintK);
  if(uDis>0.) col += vec3(3.,1.7,.5)*(1.-smoothstep(uDis,uDis+.07,dn));
  col = mix(col, uFlash, uFlashK);
  gl_FragColor = vec4(inkFog(col, vP, cameraPosition), al);
}`;

const LINE_V = /* glsl */ `
#ifdef HERO
attribute vec4 aON;
#else
attribute vec3 aON;
#endif
#ifdef JELLY
uniform float uPS;
${JELLY_V}
#endif
#include <common>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
uniform float uW; uniform vec2 uRes; uniform float uLine; uniform vec3 uSun; uniform float uTime; uniform float uWind; uniform float uSway;
varying vec3 vP; varying vec3 vO;
void main(){
  vec3 n = aON.xyz; mat4 M = modelMatrix; vec3 transformed = position; float lw = 1.;
  #ifdef JELLY
    transformed = wobble(position*uPS)/uPS;
  #endif
  #ifdef HERO
    lw = abs(aON.w);
  #endif
  #ifdef USE_SKINNING
    vec3 objectNormal = n;
    #include <morphtarget_vertex>
    #include <skinbase_vertex>
    #include <skinnormal_vertex>
    #include <skinning_vertex>
    n = objectNormal;
  #endif
  #ifdef USE_INSTANCING
    M = modelMatrix*instanceMatrix; n = mat3(instanceMatrix)*n;
  #endif
  vec4 wp = M*vec4(transformed,1.);
  if(uSway>0.){ float k = uSway*max(position.y-1.2,0.)*uWind;
    wp.x += sin(uTime*1.3+wp.x*.35+wp.z*.2)*k; wp.z += cos(uTime*1.05+wp.z*.3)*k*.6; }
  vP = wp.xyz; vO = position;
  vec3 wn = normalize(mat3(modelMatrix)*n);
  vec4 mv = viewMatrix*wp;
  vec4 clip = projectionMatrix*mv;
  vec2 dir = (projectionMatrix*vec4((viewMatrix*vec4(wn,0.)).xyz,0.)).xy;
  dir = normalize(dir*vec2(uRes.x/uRes.y,1.)+1e-5);
  // 붓펜: 그늘 쪽 선이 굵고, 위치에 따라 살짝 떨린다
  float brush = mix(1.25,.7,dot(wn,uSun)*.5+.5) * (.85+.3*sin(position.x*9.+position.y*13.+position.z*7.));
  float px = uW*uLine*lw*brush*clamp(10./max(clip.w,.1),.32,1.7)*(uRes.y/1080.);
  #ifdef HERO
    // 카메라를 마주 보는 면은 밀지 않는다. 촘촘한 면이 뒤집혀 입가나 주름에 잔선이 비치는 것을 막는다
    vec3 vn = normalize((viewMatrix*vec4(wn,0.)).xyz); float fc = dot(vn, normalize(-mv.xyz)); px *= smoothstep(.10,.60,sqrt(max(1.-fc*fc,0.)));
  #endif
  clip.xy += dir*px*2./uRes*clip.w;
  clip.z += .00012*clip.w;
  gl_Position = clip;
}`;
const LINE_F = /* glsl */ `
varying vec3 vP; varying vec3 vO;
uniform vec3 uInk; uniform float uDis;
${SCENE}
${SEE}
void main(){
  if(uDis>0.) discard;
  #ifdef SEE
    seeThrough(vP);
  #endif
  vec3 d = vP-cameraPosition; float l=length(d);
  float f = 1.-exp(-pow(l*uFogD*1.15,1.45));
  gl_FragColor = vec4(mix(uInk,uFogCol,clamp(f,0.,1.)*.92),1.);
}`;

export type InkOpts = { sway?: number; dens?: number; line?: number; ink?: string; side?: THREE.Side; tri?: THREE.Texture; triS?: number; triK?: number; /** 금속에도 무늬를 입힌다 */ triM?: boolean; /** 재료 그림 묶음 (gfx/tiles.ts, 정점 속성 aTex) */ tiles?: THREE.DataArrayTexture;
  /** UV로 입히는 그림. 알파는 금속도, cut이면 투명도 */ map?: THREE.Texture; cut?: boolean; /** 정점 속성 대신 재질 하나로 정하는 [금속, 발광, 해칭] */ mat?: [number, number, number]; /** 정점 색이 없는 모델 */ plain?: boolean;
  /** 주인공을 가리면 망점으로 비운다 */ see?: boolean; /** 만든 인물(gfx/heroes.ts): 그늘·발광 그림과 표정 그림 */ hero?: HeroTex; /** 속이 비치는 젤리 (gfx/jelly.ts). 인물 그림이 있어야 한다 */ jelly?: boolean };
export type HeroTex = { aux: THREE.Texture; face?: THREE.Texture | null; /** 얼굴 그림이 덮는 상자 */ box?: number[]; /** 양자화한 자리의 배율 */ ps: number };
export type InkMat = {
  body: THREE.ShaderMaterial; line: THREE.ShaderMaterial; jelly?: JellyUniforms;
  /** 피격 섬광 0..1 */ flash(k: number, c?: string): void; dissolve(k: number): void; tint(c: string, k: number): void; lit(k: number): void;
};

export function inkMat(o: InkOpts = {}): InkMat {
  const own = {
    uFlash: { value: new THREE.Color('#fff3d0') }, uFlashK: { value: 0 }, uDis: { value: 0 }, uTint: { value: new THREE.Color('#ffffff') }, uTintK: { value: 0 },
    uDens: { value: o.dens ?? 9 }, uSway: { value: o.sway ?? 0 }, uLit: { value: 1 },
    uTri: { value: o.tri ?? null }, uTriS: { value: o.triS ?? 0.2 }, uTriK: { value: o.triK ?? 1 },
    uMap: { value: o.map ?? null }, uTile: { value: o.tiles ?? null }, uMat: { value: new THREE.Vector4(...(o.mat ?? [0, 0, 1]), 0) },
  };
  const defines: Record<string, number> = {};
  if (o.tri) defines.TRI = 1;
  if (o.triM) defines.TRIM = 1;
  if (o.tiles) defines.TILES = 1;
  if (o.map) defines.MAP = 1;
  if (o.cut) defines.CUT = 1;
  if (o.mat) defines.UMAT = 1;
  if (o.see) defines.SEE = 1;
  if (o.hero) defines.HERO = 1;
  const jelly = o.jelly ? jellyUniforms() : undefined;
  if (jelly) defines.JELLY = 1;
  const hero = o.hero && { uAux: { value: o.hero.aux }, uFace: { value: o.hero.face ?? null }, uFBox: { value: new THREE.Vector4(...((o.hero.box ?? [9, 9, 10, 10]) as [number, number, number, number])) }, uPS: { value: o.hero.ps }, uFace2: { value: new THREE.Vector2() }, uGlow: { value: 1 }, /* 빛나던 곳이 꺼져 어두워진 정도 */ uOut: { value: 0 }, uSpec: { value: 0.9 }, /* 달아오르는 색(알파는 세기) */ uHot: { value: new THREE.Vector4(0, 0, 0, 0) } };
  const body = new THREE.ShaderMaterial({
    vertexShader: VERT, fragmentShader: FRAG, lights: true, vertexColors: !o.plain, side: o.side ?? (o.cut ? THREE.DoubleSide : THREE.FrontSide),
    defines, alphaToCoverage: !!o.cut,
    uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...G, ...own, ...hero, ...jelly },
  });
  const line = new THREE.ShaderMaterial({
    vertexShader: LINE_V, fragmentShader: LINE_F, side: THREE.BackSide, defines: { ...(o.see && { SEE: 1 }), ...(o.hero && { HERO: 1 }), ...(jelly && { JELLY: 1 }) },
    uniforms: { ...G, uW: { value: o.line ?? 2.4 }, uInk: { value: new THREE.Color(o.ink ?? '#0b0907') }, uDis: own.uDis, uSway: own.uSway, ...(jelly && { uWob: jelly.uWob, uPS: hero!.uPS }) },
  });
  return {
    body, line, jelly,
    flash: (k, c) => { own.uFlashK.value = k; if (c) own.uFlash.value.set(c); },
    dissolve: (k) => void (own.uDis.value = k),
    tint: (c, k) => { own.uTint.value.set(c); own.uTintK.value = k; },
    lit: (k) => void (own.uLit.value = k),
  };
}

/** 유리·젤리: 프레넬 알파 + 띠 명암 */
export function glassMat(color: string, o: { alpha?: number; glow?: number; rim?: string; side?: THREE.Side } = {}) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: o.side ?? THREE.FrontSide,
    uniforms: { ...G, uC: { value: new THREE.Color(color) }, uA: { value: o.alpha ?? 0.45 }, uGl: { value: o.glow ?? 0 }, uRim: { value: new THREE.Color(o.rim ?? '#ffffff') }, uFlashK: { value: 0 } },
    vertexShader: /* glsl */ `varying vec3 vN; varying vec3 vP; void main(){ vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: /* glsl */ `
      varying vec3 vN; varying vec3 vP; uniform vec3 uC; uniform float uA; uniform float uGl; uniform vec3 uRim; uniform float uFlashK;
      ${SCENE}
      void main(){ vec3 N=normalize(vN); if(!gl_FrontFacing) N=-N; vec3 V=normalize(cameraPosition-vP);
        float f=1.-max(dot(N,V),0.); float l=smoothstep(.0,.05,dot(N,uSun));
        vec3 c=uC*mix(.62,1.12,l)+uC*uGl; float rim=smoothstep(.62,.72,f);
        float sp=smoothstep(.5,.6,pow(max(dot(N,normalize(uSun+V)),0.),90.))*step(.25,N.y);
        c=mix(c,uRim*1.1,rim*.55)+sp*.55; c=mix(c,vec3(1.,.95,.8),uFlashK);
        gl_FragColor=vec4(c, clamp(uA+f*f*.6+sp+uFlashK,0.,1.)); }`,
  });
}

/** 스스로 빛나는 단색(블룸용) */
export function glowMat(color: string, k = 2.2, o: { additive?: boolean; alpha?: number } = {}) {
  return new THREE.ShaderMaterial({
    transparent: !!o.additive || (o.alpha ?? 1) < 1, depthWrite: !o.additive, blending: o.additive ? THREE.AdditiveBlending : THREE.NormalBlending,
    uniforms: { uC: { value: new THREE.Color(color) }, uK: { value: k }, uA: { value: o.alpha ?? 1 } },
    vertexShader: `void main(){ vec4 p=vec4(position,1.);
      #ifdef USE_INSTANCING
      p=instanceMatrix*p;
      #endif
      gl_Position=projectionMatrix*modelViewMatrix*p; }`,
    fragmentShader: `uniform vec3 uC; uniform float uK; uniform float uA; void main(){ gl_FragColor=vec4(uC*uK,uA); }`,
  });
}
