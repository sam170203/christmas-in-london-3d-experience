import * as THREE from 'three'
import { G, patchMaterial } from './globals'

export const groundUniforms = {
  uAsphA: { value: null as THREE.Texture | null }, uAsphB: { value: null as THREE.Texture | null }, uSlabA: { value: null as THREE.Texture | null }, uSlabB: { value: null as THREE.Texture | null },
  uSettA: { value: null as THREE.Texture | null }, uSettB: { value: null as THREE.Texture | null }, uMarks: { value: null as THREE.Texture | null },
}
/** Mirror lookup shared by ground and river: true planar reflection, blurred along the view like a wet road. */
export const MIRROR_PARS = /* glsl */ `
uniform sampler2D uMirror; uniform mat4 uMirrorMat; uniform float uMirrorOn; uniform float uMirrorY; uniform vec2 uResolution;
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(0.06711056,0.00583715)))); }
vec3 mirrorLookup(vec3 P, vec3 N, float rough, float wobble){
  vec3 V=normalize(P-cameraPosition); vec3 R=vec3(V.x,-V.y,V.z); vec3 X=P+R*(abs(P.y-uMirrorY)>0.03?5.0:0.0);
  vec4 c=uMirrorMat*vec4(X,1.0); vec2 uv=c.xy/c.w; uv+=N.xz*vec2(wobble,wobble*1.6);
  float j=ign(gl_FragCoord.xy), s=rough*0.30, lod=clamp(rough*7.5,0.0,4.6); vec3 a=vec3(0.0); float w=0.0;
  for(int i=0;i<9;i++){ float t=(float(i)+j)/9.0*2.0-1.0; float g=exp(-t*t*2.2); vec2 q=uv+vec2(t*s*0.05*(fract(j*7.0+float(i)*0.618)-0.5),t*s); a+=textureLod(uMirror,clamp(q,vec2(0.002),vec2(0.998)),lod).rgb*g; w+=g; }
  return a/w*uMirrorOn;
}
float fresnelWater(float c){ return 0.02+0.98*pow(1.0-clamp(c,0.0,1.0),5.0); }`

type Kind = 'road' | 'pave' | 'setts' | 'grass' | 'kerb' | 'marks'
export function makeGroundMaterial(kind: Kind): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ envMapIntensity: 0.5 })
  if (kind === 'marks') { m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -2; m.vertexColors = true; m.transparent = true; m.depthWrite = false }
  const K = { road: 0, pave: 1, setts: 2, grass: 3, kerb: 4, marks: 5 }[kind]
  return patchMaterial(m, {
    key: 'ground' + kind, uniforms: groundUniforms, vertexPars: 'varying vec2 vUvg;', vertexMain: 'vUvg=uv;',
    fragmentPars: /* glsl */ `
#define KIND ${K}
varying vec2 vUvg; uniform sampler2D uAsphA,uAsphB,uSlabA,uSlabB,uSettA,uSettB,uMarks; float gRough,gPud,gAO; vec3 gN2; float gFilm;
${MIRROR_PARS}
vec2 rot2(vec2 p,float a){ float c=cos(a),s=sin(a); return vec2(c*p.x-s*p.y,s*p.x+c*p.y); }`,
    surface: /* glsl */ `{
  vec2 w=vWP.xz; vec4 nL=texture(uNoise,w*0.0131), nM=texture(uNoise,w*0.061+0.37), nS=texture(uNoise,w*0.23); vec4 a,b; gFilm=1.0; gAO=1.0;
  #if KIND==0 || KIND==5
    a=texture(uAsphA,w/2.4); b=texture(uAsphB,w/2.4); vec4 a2=texture(uAsphA,rot2(w,0.7)/3.7), b2=texture(uAsphB,rot2(w,0.7)/3.7); float mx=smoothstep(0.35,0.65,nM.r); a=mix(a,a2,mx); b=mix(b,b2,mx);
    float patchy=smoothstep(0.56,0.6,texture(uNoise,floor(w/vec2(5.0,3.0))*0.137).b)*0.16; a.rgb*=0.62*(0.8+0.5*nL.r)*(1.0-patchy);
    float pud=smoothstep(0.50,0.66,nL.r*0.62+nM.g*0.30+nS.r*0.16-(b.a-0.5)*0.12);
  #elif KIND==1 || KIND==4
    a=texture(uSlabA,w/3.6); b=texture(uSlabB,w/3.6); a.rgb*=0.80*(0.72+0.6*nM.r);
    float pud=smoothstep(0.60,0.72,nL.g*0.55+nM.r*0.42+nS.r*0.10-(b.a-0.5)*0.35);
    #if KIND==4
     a=texture(uAsphA,vUvg*vec2(0.5,1.0)); b=vec4(0.5,0.5,1.0,0.5); a.rgb=a.rgb*vec3(0.92,0.86,0.78)*(0.8+0.4*nM.r); float jt=abs(fract(vUvg.x/0.91)-0.5); a.rgb*=1.0-0.65*smoothstep(0.488,0.496,jt); pud*=0.6;
    #endif
  #elif KIND==2
    a=texture(uSettA,rot2(w,0.62)/2.4); b=texture(uSettB,rot2(w,0.62)/2.4); a.rgb*=0.75*(0.7+0.6*nM.r); float pud=smoothstep(0.52,0.66,nL.r*0.55+nM.g*0.35-(b.a-0.5)*0.55+0.05);
  #else
    a=vec4(mix(vec3(0.016,0.028,0.010),vec3(0.035,0.05,0.018),nS.r)*(0.6+0.8*nM.b),0.95); b=vec4(0.5,0.5,0.8,0.5); float pud=0.0; gFilm=0.12;
  #endif
  #if KIND==5
    float cov=1.0; vec3 col=vColor.rgb*vColor.rgb; if(vUvg.x>=0.0){ vec4 t=texture(uMarks,vUvg); cov=t.a; col=t.rgb*vColor.rgb; }
    float wear=smoothstep(0.30,0.62,nS.g*0.5+nM.r*0.35+b.a*0.35); cov*=vUvg.x>=0.0&&vColor.r==vColor.g&&vColor.r>0.95?1.0:mix(0.35,1.0,wear); if(cov<0.02) discard; a.rgb=mix(a.rgb,col*0.62,1.0); diffuseColor.a=cov;
  #endif
  gPud=pud*uWet; vec2 nn=(b.xy*2.0-1.0)*(1.0-gPud)*(1.0-0.25*uWet); float dist=length(vWP-cameraPosition); nn*=1.0/(1.0+dist*0.05);
  gN2=normalize(vec3(nn.x,1.0,-nn.y)); diffuseColor.rgb=a.rgb*mix(1.0,0.42+0.12*(1.0-gPud),uWet*gFilm); gAO=mix(b.z,1.0,gPud);
  gRough=mix(a.a,mix(KIND==1?0.36:0.27,0.035,gPud),uWet*gFilm);
}`,
    rough: 'roughnessFactor=clamp(gRough+0.12,0.05,1.0); metalnessFactor=0.0;',
    normal: kind === 'kerb' ? '' : 'normal=normalize((viewMatrix*vec4(gN2,0.0)).xyz);',
    emissive: /* glsl */ `{ vec3 V=normalize(cameraPosition-vWP); vec3 nUp=inverseTransformDirection(normal,viewMatrix); if(nUp.y>0.5){ vec3 R=mirrorLookup(vWP,gN2,gRough,0.055*(1.0-0.75*gPud)); float F=fresnelWater(dot(V,normalize(mix(gN2,vec3(0.0,1.0,0.0),0.5)))); float grain=mix(0.55+0.9*texture(uNoise,vWP.xz*1.7).g,1.0,gPud); totalEmissiveRadiance+=R*F*mix(0.62*grain,1.0,gPud)*uWet*gFilm*(KIND==1?0.85:KIND==4?0.45:1.0); } }`,
    final: 'outgoingLight=reflectedLight.indirectDiffuse*gAO+reflectedLight.directDiffuse+totalSpecular*(1.0-uMirrorOn*0.6)+totalEmissiveRadiance;',
  })
}
export function makeRiverMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    uniforms: { ...G }, vertexShader: 'varying vec3 vWP; void main(){ vec4 w=modelMatrix*vec4(position,1.0); vWP=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }',
    fragmentShader: /* glsl */ `varying vec3 vWP; uniform sampler2D uNoise; uniform float uTime; uniform vec3 uSky; uniform vec3 uSkyGlow; uniform highp sampler3D uVolA; uniform vec2 uVolMin,uVolInv; uniform float uVolGain,uLamps;
${MIRROR_PARS}
float hgt(vec2 p){ float t=uTime; return texture(uNoise,p*0.011+vec2(t*0.004,t*0.0021)).r*1.3+texture(uNoise,p*0.037+vec2(-t*0.007,t*0.006)).g*0.55+texture(uNoise,p*0.13+vec2(t*0.016,-t*0.011)).b*0.2; }
void main(){ vec2 p=vWP.xz; float d=length(vWP-cameraPosition), e=0.35+d*0.004; float h=hgt(p); vec3 N=normalize(vec3((h-hgt(p+vec2(e,0.0)))/e*0.5,1.0,(h-hgt(p+vec2(0.0,e)))/e*0.5)); vec3 V=normalize(cameraPosition-vWP);
 float att=1.0/(1.0+d*0.012); N=normalize(mix(vec3(0.0,1.0,0.0),N,att)); vec3 r=mirrorLookup(vWP,N,0.20+0.10*(1.0-att),0.55*att); vec3 sky=mix(uSkyGlow,uSky,0.6); if(uMirrorOn<0.5) r=sky*1.4;
 float F=fresnelWater(dot(V,N)); vec3 c=texture(uVolA,vec3((p-uVolMin)*uVolInv,0.05)).rgb; vec3 col=vec3(0.011,0.012,0.010)*(c*c*uVolGain*uLamps+sky*2.0)+r*(F*0.92+0.03); gl_FragColor=vec4(col,1.0); }`,
  })
}
