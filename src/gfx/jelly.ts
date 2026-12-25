/**
 * 슬라임의 젤리. 겉은 불투명하게 칠한 면이지만, 눈길이 겉면에서 꺾여 들어간 길을 따라 속의 심장과 물결, 거품을 찾아 그린다.
 * 그래서 투명한 물체를 겹쳐 그리는 비용이나 앞뒤 순서 문제가 없다. 입도 여기서 선으로 긋는다.
 * ink.ts의 인물 재질에 JELLY 갈래로 끼운다. 자리는 모두 모델 좌표(m)이고 모양은 tools/heroes/slime.py가 정한다.
 */
import * as THREE from 'three';

export const BUBBLES = 9;
const col = (c: string) => new THREE.Color(c);
/** 심장의 빛: 가운데, 둘레, 번지는 빛 */
export const CALM = [col('#dcfff8'), col('#74f3e2'), col('#3fd9c4')];
export const BOIL = [col('#fff0a8'), col('#ff9a35'), col('#ea4a26')];

export const jellyUniforms = () => ({
  /** 기울기 x·z(높이 1m에서), 치마 물결의 위상과 세기 */ uWob: { value: new THREE.Vector4(0, 0, 0, 0.015) },
  /** 거품: 자리, 반지름 */ uBub: { value: Array.from({ length: BUBBLES }, () => new THREE.Vector4(0, -9, 0, 0)) },
  /** 심장: 자리, 반지름 */ uCore: { value: new THREE.Vector4(0, 0.19, 0.11, 0.105) },
  uCoreK: { value: 1 }, uCoreC: { value: CALM.map((c) => c.clone()) },
  /** 입: 웃음(+)과 찌푸림(-), 벌린 정도, 떨림, 반너비 */ uMouth: { value: new THREE.Vector4(1, 0.3, 0, 0.205) },
  uMouthY: { value: 0.565 },
});
export type JellyUniforms = ReturnType<typeof jellyUniforms>;

/** 꼭짓점: 몸이 휘고 치마가 물결친다. 외곽선도 똑같이 움직인다 */
export const JELLY_V = /* glsl */ `
uniform vec4 uWob;
vec3 wobble(vec3 p){
  float s = clamp(1.-p.y/.5, 0., 1.), a = atan(p.x, p.z); s *= s;
  p.xz *= 1.+uWob.w*s*(sin(a*3.+uWob.z)+.6*sin(a*4.-uWob.z*1.3));
  p.xz += uWob.xy*p.y*p.y;
  return p;
}
`;

export const JELLY_F = /* glsl */ `
uniform vec4 uBub[${BUBBLES}]; uniform vec4 uCore; uniform float uCoreK; uniform vec3 uCoreC[3]; uniform vec4 uMouth; uniform float uMouthY; varying vec3 vEye;
// 가는 선 하나: d 거리, w 반너비, px 화소 하나의 크기
float jline(float d, float w, float px){ return smoothstep(w+px, max(w-px,0.), abs(d)); }
void jelly(inout vec3 base, inout float glow, inout float bias, inout float ha){
  vec3 n = normalize(vNO), e = vO-vEye; float l = length(e), px = l*.0011; e /= l;
  float fr = 1.-max(dot(n,-e),0.), boil = smoothstep(.2,.8,uCoreC[1].r-uCoreC[1].b);
  // 주름마다 따로 꺾이면 속의 빛이 조각난다. 몸 전체의 둥근 모양을 섞어 부드럽게 꺾는다
  vec3 rd = refract(e, normalize(mix(n, normalize(vec3(vO.x,.1,vO.z)), .62)), .80), light = vec3(.42,.86,.66), ink = vec3(.010,.052,.047), deep = vec3(.030,.22,.21);
  // 제 빛깔이 비쳐 나온다. 노란 햇빛에서도 청록으로 남는다
  base *= vec3(.86,1.,1.18); glow += .20;
  // 바닥의 물결. 끓으면 불빛으로 물든다
  float y0 = uCore.y-.066;
  if(rd.y<-.03 && vO.y>y0+.006){
    vec3 w = vO+rd*((y0-vO.y)/rd.y); float r = length(w.xz-uCore.xz), a = atan(w.x-uCore.x, w.z-uCore.z);
    float g = sin(r*58.-uTime*mix(1.2,5.,boil)+vnoise(vec2(a*1.7+9., r*5.))*3.4), br = smoothstep(.34,.52, vnoise(vec2(a*2.3+r*7., 4.)));
    float k = smoothstep(.09,.15,r)*smoothstep(.40,.26,r)*mix(.35,1.,uCoreK);
    base = mix(base, mix(deep, uCoreC[2]*.45, boil), smoothstep(.09,.15,r)*smoothstep(.36,.20,r)*.42*uCoreK);
    base = mix(base, mix(light*1.1, uCoreC[1], boil), smoothstep(.60,.78,g)*k*br*.80); base = mix(base, mix(deep*.6, uCoreC[2]*.25, boil), smoothstep(-.72,-.88,g)*k*br*.62);
  }
  // 심장: 가운데는 희고, 둘레로 두 번 끊어지며 번진다. 끓으면 불꽃처럼 일렁인다
  vec3 o = vO-uCore.xyz, h = o+rd*max(-dot(o,rd),0.); vec2 q = vec2(h.x*rd.z-h.z*rd.x, h.y);
  float d = length(h*vec3(1.,mix(1.,.86,boil),1.))/uCore.w + (vnoise(q*vec2(30.,20.)+vec2(0.,-uTime*mix(.5,3.2,boil)))-.5)*mix(.10,.62,boil);
  float k3 = smoothstep(mix(2.9,4.2,boil),1.,d), k2 = smoothstep(1.52,1.36,d), k1 = smoothstep(.94,.74,d);
  base = mix(base, uCoreC[2], k3*k3*mix(.70,.85,boil)*uCoreK); base = mix(base, uCoreC[1], k2*.78*uCoreK); base = mix(base, uCoreC[0], k1*.90*uCoreK);
  glow += uCoreK*(k3*k3*.14+k2*.12+k1*.08);
  // 거품: 가는 테와 왼쪽 위의 반짝임
  vec3 rx = normalize(cross(rd, vec3(0.,1.,.001))), ry = cross(rx, rd);
  for(int i=0;i<${BUBBLES};i++){
    if(uQ<.5 && i>4) break;
    vec4 b = uBub[i]; if(b.w<=0.) continue;
    vec3 c = vO-b.xyz; float t = -dot(c,rd); if(t<0.) continue;
    c += rd*t; float r = length(c), f = smoothstep(b.w+px,b.w-px,r); if(r>b.w+.004) continue;
    vec2 v = vec2(dot(c,rx),dot(c,ry))/b.w;
    base = mix(base, light, f*(.20+.55*smoothstep(.62,.86,r/b.w))); base = mix(base, ink, jline(r-b.w,.0009,px)*.55);
    base = mix(base, vec3(.93,1.,.95), smoothstep(.27,.19,length(v-vec2(-.34,.38)))*f*.9);
  }
  // 가장자리: 얇아서 빛이 비치는 밝은 띠
  float rim = smoothstep(.50,.66,fr); base = mix(base, light*1.12, rim*.72); glow += rim*.12;
  // 입: 윗선은 포물선, 벌리면 아랫선과의 사이가 짙다. 입꼬리는 볼을 짧게 누른다
  if(n.z>0.){
    float w = uMouth.w, u = vO.x/w, s = sign(u), m = 1.-u*u, inx = step(0.,m), sm = uMouth.x*.088;
    float up = uMouthY-sm*m+.010*u*m+uMouth.z*sin(u*7.+uTime*9.)*.010*m, gap = uMouth.y*.078*pow(max(m,0.),.8)*(1.-.50*u), lo = up-gap;
    float sl = inversesqrt(1.+pow(2.*sm*u/w,2.)), th = .0016+.0044*max(m,0.);
    float a = max(jline((vO.y-up)*sl, th, px), jline((vO.y-lo)*sl, th*.8, px))*inx;
    vec2 c = vO.xy-vec2(s*(w-.022), uMouthY+.002); a = max(a, jline(length(c)-.025, .0022, px)*step(.010,c.x*s)*smoothstep(.024,.016,abs(c.y)));
    float fill = smoothstep(-px,px,up-vO.y)*smoothstep(-px,px,vO.y-lo)*inx*step(.002,gap);
    base = mix(base, light, jline((vO.y-lo+.0125)*sl,.0028,px)*inx*smoothstep(.25,.6,m)*.55);
    base = mix(base, vec3(.014,.095,.085), fill); base = mix(base, ink, a); float k = max(fill,a); glow *= 1.-k; bias *= 1.-k; ha *= 1.-k;
  }
}
`;
