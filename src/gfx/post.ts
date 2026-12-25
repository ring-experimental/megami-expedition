/** 마지막 화면 처리: 빛 번짐, 그리고 톤·황동빛 그늘·종이 결·가장자리 어둠. sRGB 변환도 여기서 한다(렌더러는 선형 값을 그대로 낸다). */
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { G, NOISE } from './ink';

const finalMat = () => new THREE.ShaderMaterial({
  uniforms: { tDiffuse: { value: null }, uRes: G.uRes, uQ: G.uQ },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: /* glsl */ `
    varying vec2 vUv; uniform sampler2D tDiffuse; uniform float uQ; uniform vec2 uRes;
    ${NOISE}
    vec3 tone(vec3 c){ c*=1.06; vec3 a=vec3(.7); vec3 s=a+(1.-a)*(1.-exp(-(c-a)/(1.-a))); return mix(c,s,step(a,c)); }
    void main(){
      vec2 q=vUv-.5; vec3 c=tone(max(texture2D(tDiffuse,vUv).rgb,0.));
      float l=dot(c,vec3(.3,.59,.11));
      c=mix(vec3(l),c,1.1);                                     // 채도 살짝
      c=mix(c, c*vec3(1.05,.99,.9)+vec3(.012,.006,.0), .7);      // 황동빛 그늘
      vec2 px=gl_FragCoord.xy*(1080./uRes.y);
      float g=uQ>.5 ? vnoise(px*.9)*.6+vnoise(px*.13)*.4 : vnoise(px*.7); c*=.955+.08*g;  // 종이 결
      float r=length(q*vec2(1.05,1.18)); float v=smoothstep(.42,.86,uQ>.5 ? r+(vnoise(px*.02)-.5)*.09 : r);
      c=mix(c, c*vec3(.2,.17,.15), v*.72);
      c=mix(c*12.92, 1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055, step(.0031308,c));
      gl_FragColor=vec4(c,1.);
    }`,
});

export function createPost(renderer: THREE.WebGLRenderer) {
  const composer = new EffectComposer(renderer);
  const renderPass = new RenderPass(new THREE.Scene(), new THREE.PerspectiveCamera());
  const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.42, 0.62, 1.0);
  composer.addPass(renderPass);
  composer.addPass(bloom);
  composer.addPass(new ShaderPass(finalMat()));
  return { composer, renderPass, bloom };
}
