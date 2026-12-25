/** 등불 요정의 얼굴 있는 불꽃과 그을린 등롱 유리 */
import * as THREE from 'three';
import { DOTS, G, NOISE } from './ink';

const FLAME = /* glsl */ `
varying vec2 vP; varying vec3 vF; uniform float uTime,uMad,uJoy,uShut,uOpen,uDizzy,uK;
${NOISE}
${DOTS}
/** 둥근 밑에서 뾰족하게 솟아 흔들리는 혀 */
float tongue(vec2 p, vec2 c, float r, float h, float ph){
  float y=clamp((p.y-c.y)/h,0.,1.); float s=(sin(uTime*4.3+ph-p.y*17.)*.020+sin(uTime*7.9+ph*2.-p.y*31.)*.008)*y;
  float w=r*pow(1.-y,.78)*(1.+.20*sin(p.y*52.-uTime*10.+ph)*y);
  return p.y<c.y ? length(p-c)-r : max(abs(p.x-c.x-s)-w, p.y-c.y-h); }
float shape(vec2 p, float ph){
  float k=1.+.25*uMad, d=tongue(p,vec2(0.,.108),.101,(.27+.025*sin(uTime*6.1+ph))*k,ph);
  d=min(d,tongue(p,vec2(-.054,.128),.049,(.165+.035*sin(uTime*5.3+2.+ph))*k,ph+2.));
  return min(d,tongue(p,vec2(.057,.132),.046,(.135+.040*sin(uTime*7.1+4.+ph))*k,ph+4.)); }
float cov(float d){ return clamp(.5-d/max(fwidth(d),1e-5),0.,1.); }
void main(){
  dots(uVeil);
  vec2 p=vP; float d=shape(p,0.); vec2 b=vec2(0.,.060);
  // 떨어져 오르는 불티
  for(int i=0;i<3;i++){ float f=fract(uTime*.55+float(i)*.37), x=(float(i)-1.)*.055+sin(uTime*3.+float(i)*2.)*.012; d=min(d,length((p-vec2(x,.27+f*.17))*vec2(1.,.72))-.0095*(1.-f)); }
  vec3 c=mix(vec3(.93,.29,.09),vec3(.27,.05,.05),uMad);
  c=mix(c,mix(vec3(1.,.55,.15),vec3(.55,.09,.07),uMad),cov(shape((p-b)*1.27+b,.6)));
  c=mix(c,mix(vec3(1.,.82,.32),vec3(.80,.20,.10),uMad),cov(shape((p-b)*1.72+b,1.1)));
  c=mix(c,mix(vec3(1.,.95,.68),vec3(.93,.33,.13),uMad),cov(length((p-vec2(0.,.098))*vec2(1.,1.12))-.060));
  // 먹선
  c=mix(c,mix(vec3(.42,.10,.02),vec3(.08,.01,.01),uMad),1.-cov(d+.0052));
  // 얼굴: 등롱이 도는 쪽으로 밀려간다
  float see=smoothstep(.02,.30,vF.z); vec2 q=p-vec2(vF.x*.072,.112+.003*sin(uTime*2.3)); q.x/=max(.42,sqrt(1.-vF.x*vF.x));
  vec2 e=vec2(abs(q.x)-.0415,q.y); vec3 ink=mix(vec3(.21,.06,.03),vec3(.07,.01,.01),uMad); float sx=sign(q.x);
  float round_=length(e/vec2(.0185,.0235*max(.10,1.-uShut)))-1.; round_*=.0185;
  float arc=max(abs(length(e+vec2(0.,.0085))-.0165)-.0036,-e.y-.0070);
  float cross_=max(abs(abs(e.x)-abs(e.y))-.0042,max(abs(e.x),abs(e.y))-.0150);
  float lid=e.y*.90-e.x*.52-.0045, slit=max(length(e/vec2(.0225,.0190))*.019-.019,lid);
  float calm=(1.-uMad)*(1.-uJoy)*(1.-uDizzy);
  c=mix(c,ink,cov(round_)*see*calm); float hl=max(cov(length(q-vec2(sx*.0415-.0055,.0085))-.0064),cov(length(q-vec2(sx*.0415+.0060,-.0085))-.0030)); c=mix(c,vec3(1.,.97,.86),hl*see*calm*step(uShut,.4));
  c=mix(c,ink,cov(arc)*see*uJoy); c=mix(c,ink,cov(cross_)*see*uDizzy);
  c=mix(c,ink,cov(slit-.0050)*see*uMad); c=mix(c,vec3(1.5,.92,.30),cov(slit)*see*uMad);
  // 입: 웃음, 벌린 입, 찌푸린 입
  vec2 m=q-vec2(0.,-.0300); float smile=max(abs(length(m-vec2(0.,.0150))-.0165)-.0026,m.y-.0040), frown=max(abs(length(m+vec2(0.,.0170))-.0165)-.0026,-m.y-.0060), gap=max(length((m-vec2(0.,.0030))/vec2(.0150,.0190))*.015-.015,m.y-.0030);
  c=mix(c,ink,mix(mix(cov(smile),cov(gap),uOpen),cov(frown),max(uMad,uDizzy))*see);
  c=mix(c,vec3(.86,.25,.14),cov(max(gap+.0035,length(m-vec2(0.,-.0150))-.0085))*uOpen*(1.-uMad)*see);
  float a=cov(d), g=exp(-max(d,0.)*13.)*smoothstep(1.,.35,length((p-vec2(0.,.17))/vec2(.26,.31)));
  vec3 halo=mix(vec3(1.,.52,.16),vec3(.75,.12,.05),uMad)*g*.30;
  // 색은 화면에 보일 값으로 적었으니 빛의 세기로 바꾼다
  gl_FragColor=vec4((pow(c,vec3(2.2))*1.12*a+halo*(1.-a))*uK,a*uK); }`;

/** 언제나 카메라를 보는 판에 그린 불꽃. 판의 y=0이 불꽃의 밑 */
export function flameMat() {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    uniforms: { uTime: G.uTime, uMad: { value: 0 }, uJoy: { value: 0 }, uShut: { value: 0 }, uOpen: { value: 0 }, uDizzy: { value: 0 }, uK: { value: 1 }, uRes: G.uRes, uVeil: { value: 0 } },
    vertexShader: /* glsl */ `varying vec2 vP; varying vec3 vF; void main(){ vP=position.xy; vF=normalize((modelViewMatrix*vec4(0.,0.,1.,0.)).xyz);
      vec4 mv=modelViewMatrix*vec4(0.,position.y,0.,1.); mv.x+=position.x*length(modelMatrix[0].xyz); gl_Position=projectionMatrix*mv; }`,
    fragmentShader: FLAME,
  });
}

/** 여섯 모 등롱의 유리. back은 불꽃 뒤의 유리(그을려 어둡고 불빛이 번진다), 앞 유리는 모서리만 그을고 빛줄기가 비친다 */
export function sootGlass(back: boolean) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: back ? THREE.BackSide : THREE.FrontSide,
    uniforms: { uSun: G.uSun, uLit: { value: 1 }, uK: { value: 1 }, uRes: G.uRes, uVeil: { value: 0 } },
    vertexShader: /* glsl */ `varying vec3 vO; varying vec3 vP; void main(){ vO=position; vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: /* glsl */ `varying vec3 vO; varying vec3 vP; uniform vec3 uSun; uniform float uLit,uK;
      ${NOISE}
      ${DOTS}
      void main(){
        dots(uVeil);
        float s=1.0471976, i=floor(atan(vO.x,vO.z)/s), ac=(i+.5)*s, u=vO.x*cos(ac)-vO.z*sin(ac), y=vO.y; vec2 q=vec2(u+i*1.7,y);
        vec3 N=normalize(cross(dFdx(vP),dFdy(vP))), V=normalize(cameraPosition-vP); float f=1.-abs(dot(N,V));
        float e=min(.112-abs(u),.21-abs(y+.01)), soot=smoothstep(.50,.62,vfbm(q*vec2(17.,11.))+.34*smoothstep(.055,.0,e)+.16*smoothstep(.0,-.2,y));
        ${back
          ? `float g=exp(-dot(vec2(u,y+.08),vec2(u,y+.08))*17.)*uLit; vec3 c=mix(vec3(.20,.115,.070),vec3(.105,.062,.045),soot)+vec3(1.,.42,.10)*g*mix(.52,.30,soot); gl_FragColor=vec4(pow(c,vec3(2.2)),mix(.74,.90,soot)*uK);`
          : `float r=u*.55+y, st=(smoothstep(.0,.008,sin(r*21.+i*2.1)-.80)+smoothstep(.0,.008,sin(r*21.+i*2.1+.9)-.965))*step(.02,e), k=smoothstep(.45,.85,f); soot*=smoothstep(.062,.018,e);
             vec3 c=mix(vec3(1.,.93,.78),vec3(.15,.092,.060),max(soot*.9,k*.7)); float a=max(max(st*.17*(1.-k),soot*.46),k*.50); gl_FragColor=vec4(pow(c,vec3(2.2)),a*uK);`}
      }`,
  });
}
