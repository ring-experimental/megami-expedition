/** 등불 요정의 얼굴 있는 불꽃과 그을린 등롱 유리 */
import * as THREE from 'three';
import { DOTS, G, NOISE } from './ink';

/** 화면에 보일 값으로 적은 색 */
type RGB = readonly [number, number, number];
/** [평소, 성났을 때] */
type Mood = readonly [RGB, RGB];
/** 등롱 하나의 빛깔. 셰이더에 상수로 적어 넣는다 */
export type LampLook = {
  /** 불꽃의 겉에서 속으로 네 겹 */ fire: readonly [Mood, Mood, Mood, Mood]; /** 불꽃의 외곽선 */ line: Mood; /** 둘레로 번지는 빛 */ halo: Mood;
  /** 얼굴을 그리는 먹 */ ink: Mood; /** 눈에 맺힌 빛 */ glint: RGB; /** 성난 눈의 빛 */ glare: RGB; /** 벌린 입속 */ mouth: RGB;
  /** 뒤 유리: 맑은 곳, 그을린 곳, 번진 불빛 */ back: readonly [RGB, RGB, RGB]; /** 앞 유리: 빛줄기, 그을음 */ front: readonly [RGB, RGB];
  /** 평소에도 눈꺼풀을 눌러 내리고 입을 다문 엄한 얼굴 */ stern?: boolean; /** 여러 갈래로 갈라진 불꽃 */ split?: boolean; /** 불꽃 혀의 높이 배율 */ tall?: number; /** 불꽃이 심지에서 떠오른 높이(m) */ lift?: number;
  /** 정면을 뺀 유리에 간 금의 색. 그 유리는 더 짙게 그을린다 */ crack?: RGB;
};
/** 야생 램프 위스프의 등황색 불꽃 */
export const EMBER: LampLook = {
  fire: [[[0.93, 0.29, 0.09], [0.27, 0.05, 0.05]], [[1, 0.55, 0.15], [0.55, 0.09, 0.07]], [[1, 0.82, 0.32], [0.8, 0.2, 0.1]], [[1, 0.95, 0.68], [0.93, 0.33, 0.13]]],
  line: [[0.42, 0.1, 0.02], [0.08, 0.01, 0.01]], halo: [[1, 0.52, 0.16], [0.75, 0.12, 0.05]],
  ink: [[0.21, 0.06, 0.03], [0.07, 0.01, 0.01]], glint: [1, 0.97, 0.86], glare: [1.5, 0.92, 0.3], mouth: [0.86, 0.25, 0.14],
  back: [[0.2, 0.115, 0.07], [0.105, 0.062, 0.045], [1, 0.42, 0.1]], front: [[1, 0.93, 0.78], [0.15, 0.092, 0.06]],
};
const rgb = (c: RGB) => `vec3(${c.map((x) => x.toFixed(3)).join()})`;
const mood = ([a, b]: Mood) => `mix(${rgb(a)},${rgb(b)},uMad)`;

/** 코 쪽으로 눌러 내린 무거운 눈꺼풀, 그 아래 반달 눈, 눈 밑의 주름, 처진 입과 그 밑의 짧은 선 */
const STERN = (glint: string) => /* glsl */ `
  vec2 w=vec2(abs(q.x)-.0375,q.y); float ly=.0045+.25*w.x-.0105*uShut, wx=(w.x-.0046)/.0340;
  float brow=max(abs(w.y-ly)-.0023*(1.-wx*wx),abs(w.x-.0046)-.0270), hook=max(abs(w.x+.0214+.0097*sqrt(clamp((w.y-ly+.0012)/.0155,0.,1.)))-.0012,abs(w.y-ly-.0066)-.0078);
  float moon=max((length(w/vec2(.0190,.0140))-1.)*.014,w.y-ly), bag=max(abs(length((w-vec2(0.,.0030))/vec2(.0225,.0205))-1.)*.0205-.0007,w.y+.0105);
  c=mix(c,ink,max(max(cov(brow),cov(hook)),max(cov(moon),cov(bag)*.5))*see*calm); c=mix(c,${glint},cov((length((w-vec2(0.,-.0032))/vec2(.0038,.0030))-1.)*.003)*see*calm*step(uShut,.4));
  float lx=q.x/.0235, ry=-.0373-.0062*lx*lx, lip=min(max(abs(q.y-ry)-.0018,abs(q.x)-.0235),max(abs(q.y+.0485)-.0009,abs(q.x)-.0080)), maw=max(q.y-ry,ry-.0130*uOpen*(1.-lx*lx*1.5)-q.y);`;

const FLAME = (o: LampLook) => /* glsl */ `
varying vec2 vP; varying vec3 vF; uniform float uTime,uMad,uJoy,uShut,uOpen,uDizzy,uK;
${NOISE}
${DOTS}
/** 둥근 밑에서 뾰족하게 솟아 흔들리는 혀 */
float tongue(vec2 p, vec2 c, float r, float h, float ph){
  float y=clamp((p.y-c.y)/h,0.,1.); float s=(sin(uTime*4.3+ph-p.y*17.)*.020+sin(uTime*7.9+ph*2.-p.y*31.)*.008)*y;
  float w=r*pow(1.-y,.78)*(1.+.20*sin(p.y*52.-uTime*10.+ph)*y);
  return p.y<c.y ? length(p-c)-r : max(abs(p.x-c.x-s)-w, p.y-c.y-h); }
float shape(vec2 p, float ph){
  float k=${(o.tall ?? 1).toFixed(3)}*(1.+.25*uMad), d=tongue(p,vec2(0.,.108),.101,(.27+.025*sin(uTime*6.1+ph))*k,ph);
  d=min(d,tongue(p,vec2(-.054,.128),.049,(.165+.035*sin(uTime*5.3+2.+ph))*k,ph+2.));
  ${o.split ? `d=min(d,min(tongue(p,vec2(-.080,.116),.027,(.150+.040*sin(uTime*6.3+5.+ph))*k,ph+5.),tongue(p,vec2(.084,.118),.025,(.125+.040*sin(uTime*5.7+1.+ph))*k,ph+7.)));` : ''}
  return min(d,tongue(p,vec2(.057,.132),.046,(.135+.040*sin(uTime*7.1+4.+ph))*k,ph+4.)); }
float cov(float d){ return clamp(.5-d/max(fwidth(d),1e-5),0.,1.); }
void main(){
  dots(uVeil);
  vec2 p=vP; float d=shape(p,0.); vec2 b=vec2(0.,.060);
  // 떨어져 오르는 불티
  for(int i=0;i<3;i++){ float f=fract(uTime*.55+float(i)*.37), x=(float(i)-1.)*.055+sin(uTime*3.+float(i)*2.)*.012; d=min(d,length((p-vec2(x,.27+f*.17))*vec2(1.,.72))-.0095*(1.-f)); }
  vec3 c=${mood(o.fire[0])};
  float d1=shape((p-b)*1.27+b,.6), d2=shape((p-b)*1.72+b,1.1);
  c=mix(c,${mood(o.fire[1])},cov(d1));
  c=mix(c,${mood(o.fire[2])},cov(d2));
  c=mix(c,${mood(o.fire[3])},cov(length((p-vec2(0.,.098))*vec2(1.,1.12))-.060));
  // 먹선. 갈라진 불꽃은 얼굴 위쪽의 속혀에도 가는 선을 긋는다
  c=mix(c,${mood(o.line)},${o.split ? 'max(1.-cov(d+.0052),max(cov(abs(d1)-.0008)*.5,cov(abs(d2)-.0010)*.7)*smoothstep(.155,.190,p.y))' : '1.-cov(d+.0052)'});
  // 얼굴: 등롱이 도는 쪽으로 밀려간다
  float see=smoothstep(.02,.30,vF.z); vec2 q=p-vec2(vF.x*.072,.112+.003*sin(uTime*2.3)); q.x/=max(.42,sqrt(1.-vF.x*vF.x));
  vec2 e=vec2(abs(q.x)-.0415,q.y); vec3 ink=${mood(o.ink)}; float sx=sign(q.x);
  float round_=length(e/vec2(.0185,.0235*max(.10,1.-uShut)))-1.; round_*=.0185;
  float arc=max(abs(length(e+vec2(0.,.0085))-.0165)-.0036,-e.y-.0070);
  float cross_=max(abs(abs(e.x)-abs(e.y))-.0042,max(abs(e.x),abs(e.y))-.0150);
  float lid=e.y*.90-e.x*.52-.0045, slit=max(length(e/vec2(.0225,.0190))*.019-.019,lid);
  float calm=(1.-uMad)*(1.-uJoy)*(1.-uDizzy);
  ${o.stern ? STERN(rgb(o.glint)) : `c=mix(c,ink,cov(round_)*see*calm); float hl=max(cov(length(q-vec2(sx*.0415-.0055,.0085))-.0064),cov(length(q-vec2(sx*.0415+.0060,-.0085))-.0030)); c=mix(c,${rgb(o.glint)},hl*see*calm*step(uShut,.4));`}
  c=mix(c,ink,cov(arc)*see*uJoy); c=mix(c,ink,cov(cross_)*see*uDizzy);
  c=mix(c,ink,cov(slit-.0050)*see*uMad); c=mix(c,${rgb(o.glare)},cov(slit)*see*uMad);
  // 입: 웃음, 벌린 입, 찌푸린 입
  vec2 m=q-vec2(0.,-.0300); float smile=max(abs(length(m-vec2(0.,.0150))-.0165)-.0026,m.y-.0040), frown=max(abs(length(m+vec2(0.,.0170))-.0165)-.0026,-m.y-.0060), gap=max(length((m-vec2(0.,.0030))/vec2(.0150,.0190))*.015-.015,m.y-.0030);
  ${o.stern
    ? `c=mix(c,ink,mix(mix(cov(lip),cov(smile),uJoy)*(1.-uOpen)+max(cov(lip),cov(maw))*uOpen,cov(frown),max(uMad,uDizzy))*see);`
    : `c=mix(c,ink,mix(mix(cov(smile),cov(gap),uOpen),cov(frown),max(uMad,uDizzy))*see);
  c=mix(c,${rgb(o.mouth)},cov(max(gap+.0035,length(m-vec2(0.,-.0150))-.0085))*uOpen*(1.-uMad)*see);`}
  float a=cov(d), g=exp(-max(d,0.)*13.)*smoothstep(1.,.35,length((p-vec2(0.,.17))/vec2(.26,.31)));
  vec3 halo=${mood(o.halo)}*g*.30;
  // 색은 화면에 보일 값으로 적었으니 빛의 세기로 바꾼다
  gl_FragColor=vec4((pow(c,vec3(2.2))*1.12*a+halo*(1.-a))*uK,a*uK); }`;

/** 언제나 카메라를 보는 판에 그린 불꽃. 판의 y=0이 불꽃의 밑 */
export function flameMat(look = EMBER) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    uniforms: { uTime: G.uTime, uMad: { value: 0 }, uJoy: { value: 0 }, uShut: { value: 0 }, uOpen: { value: 0 }, uDizzy: { value: 0 }, uK: { value: 1 }, uRes: G.uRes, uVeil: { value: 0 } },
    vertexShader: /* glsl */ `varying vec2 vP; varying vec3 vF; void main(){ vP=position.xy; vF=normalize((modelViewMatrix*vec4(0.,0.,1.,0.)).xyz);
      vec4 mv=modelViewMatrix*vec4(0.,position.y,0.,1.); mv.x+=position.x*length(modelMatrix[0].xyz); gl_Position=projectionMatrix*mv; }`,
    fragmentShader: FLAME(look),
  });
}

/** 위에서 아래로 갈라지는 금과 곁가지. q: 유리면의 (가로, 높이), i: 몇째 유리 */
const CRACK = (c: string) => /* glsl */ `
        float cs=.034, ck=floor(y/cs), cf=y/cs-ck, ca=(h21(vec2(ck,i+3.))-.5)*.040, cb=(h21(vec2(ck+1.,i+3.))-.5)*.040, side=h21(vec2(ck,i+9.))-.5, lo=mix(-.16,.02,h21(vec2(i,5.)));
        float cd=abs(u-mix(ca,cb,cf)-y*.16*sign(h21(vec2(i,2.))-.5))*.70+step(y,lo)+step(lo+.17,y), cv=abs(u-ca-sign(side)*cf*.045-y*.1)*.60+step(abs(side),.30)+step(y,lo)+step(lo+.17,y); cd=min(cd,cv);
        float cw=max(length(vec2(dFdx(u),dFdy(u))),.0004), cr=(1.-smoothstep(.0005,.0005+cw,cd))*step(.004,e)*aside;
        c=mix(c,${c},cr); a=max(a,cr*.55);`;

/** 여섯 모 등롱의 유리. back은 불꽃 뒤의 유리(그을려 어둡고 불빛이 번진다), 앞 유리는 모서리만 그을고 빛줄기가 비친다 */
export function sootGlass(back: boolean, look = EMBER) {
  const [clear, soot, glow] = look.back.map(rgb), [shine, smoke] = look.front.map(rgb), at = `vec2(u,y+${(0.08 - (look.lift ?? 0)).toFixed(3)})`;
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
        ${look.crack ? 'float aside=step(.5,abs(i+1.)); soot=max(soot,aside*(.66+.34*smoothstep(.40,.60,vfbm(q*vec2(23.,9.)+4.))));' : ''}
        ${back
          ? `float g=exp(-dot(${at},${at})*17.)*uLit; vec3 c=mix(${clear},${soot},soot)+${glow}*g*mix(.52,.30,soot); gl_FragColor=vec4(pow(c,vec3(2.2)),mix(.74,.90,soot)*uK);`
          : `float r=u*.55+y, st=(smoothstep(.0,.008,sin(r*21.+i*2.1)-.80)+smoothstep(.0,.008,sin(r*21.+i*2.1+.9)-.965))*step(.02,e), k=smoothstep(.45,.85,f); soot*=${look.crack ? 'max(aside,smoothstep(.062,.018,e))' : 'smoothstep(.062,.018,e)'};
             vec3 c=mix(${shine},${smoke},max(soot*.9,k*.7)); float a=max(max(st*.17*(1.-k),soot*${look.crack ? 'mix(.46,.86,aside)' : '.46'}),k*.50); ${look.crack ? CRACK(rgb(look.crack)) : ''} gl_FragColor=vec4(pow(c,vec3(2.2)),a*uK);`}
      }`,
  });
}
