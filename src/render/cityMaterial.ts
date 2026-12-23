import * as THREE from 'three'
import { HASH_GLSL } from '../world/random'
import { patchMaterial } from './globals'
import { RELIEF_GLSL } from './relief'

export const cityUniforms = { /** shopfronts taken away while one sits behind them: x, z, radius */ uHole: { value: new THREE.Vector3() },
  uSurfA: { value: null as THREE.DataArrayTexture | null }, uSurfB: { value: null as THREE.DataArrayTexture | null },
  uWinA: { value: null as THREE.DataArrayTexture | null }, uWinD: { value: null as THREE.DataArrayTexture | null }, uWinB: { value: null as THREE.DataArrayTexture | null },
  /** by window number: layer in the array (-1 = not there), brightness */
  uWinGain: { value: Array.from({ length: 40 }, () => new THREE.Vector2(-1, 1)) }, uRoomGain: { value: new Float32Array(16).fill(1) }, uReliefSteps: { value: 40 },
  uRoomA: { value: null as THREE.DataArrayTexture | null }, uRoomD: { value: null as THREE.DataArrayTexture | null }, uRoomB: { value: null as THREE.DataArrayTexture | null },
  uSigns: { value: null as THREE.Texture | null }, uHasWin: { value: 0 }, uHasRoom: { value: 0 }, uHasSigns: { value: 0 }, uSignGrid: { value: new THREE.Vector2(4, 12) },
  uFarP: { value: null as THREE.DataTexture | null }, uTiles: { value: null as THREE.DataTexture | null },
}
const COMMON = /* glsl */ `
uniform highp sampler2DArray uSurfA; uniform highp sampler2DArray uSurfB; uniform highp sampler2DArray uWinA; uniform highp sampler2DArray uWinD; uniform highp sampler2DArray uWinB; uniform highp sampler2DArray uRoomA; uniform highp sampler2DArray uRoomD; uniform highp sampler2DArray uRoomB; uniform sampler2D uSigns; uniform vec2 uWinGain[40]; uniform float uRoomGain[16]; uniform int uReliefSteps; uniform float uHasWin,uHasRoom,uHasSigns; uniform vec2 uSignGrid;
${HASH_GLSL}
float h11(float p){ return fract(sin(p*127.1)*43758.5453); }
float h21(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
const float SZ[12]=float[12](2.0,1.35,1.35,2.0,0.6,0.6,2.0,2.0,2.0,1.0,2.0,0.5);
vec3 gEmit, gAlb; float gRough,gMetal,gAO; vec3 gNT; vec3 gT; vec3 gB; vec3 gN;
/** procedural lit room behind glass (used when no baked room exists): box interior with lamp, walls, floor, furniture hints */
vec3 roomColor(vec2 uv, vec2 dim, vec3 vt, float seed, float lit){
  vec3 p=vec3((uv-0.5)*dim,0.0); p.y+=0.15; vec3 R=vec3(3.2+h11(seed)*1.6,2.9,3.4+2.0*h11(seed+3.0)); float ox=(h11(seed+5.0)-0.5)*1.2; p.x+=ox;
  vec3 v=vec3(vt.xy,max(vt.z,0.05)); vec3 lo=vec3(-R.x*0.5,-1.5,0.0), hi=vec3(R.x*0.5,1.45,R.z);
  vec3 t=(mix(lo,hi,step(0.0,v))-p)/v; float tm=min(t.x,min(t.y,t.z)); vec3 q=p+v*tm;
  vec3 wall=mix(vec3(0.62,0.5,0.36),mix(vec3(0.3,0.36,0.32),vec3(0.55,0.28,0.22),h11(seed+9.0)),step(0.5,h11(seed+7.0)));
  vec3 a; float s=1.0;
  if(tm==t.y) a=v.y>0.0?vec3(0.85,0.8,0.7):vec3(0.22,0.13,0.08);
  else { a=wall; float wx=tm==t.z?q.x:q.z; float pic=step(abs(fract(wx*0.55+0.2)-0.5),0.24)*step(abs(q.y-0.15),0.42); a=mix(a,vec3(0.1,0.08,0.07)+0.35*h21(vec2(floor(wx*0.55+0.2),seed)),pic*step(0.3,h11(seed+2.0))); float sh=step(0.55,h11(seed+4.0))*step(q.y,0.9)*step(0.2,fract(q.y*2.6)); vec2 bk=vec2(floor(wx*16.0),floor(q.y*2.6)); a=mix(a,mix(vec3(0.35,0.12,0.08),vec3(0.12,0.2,0.24),h21(bk))*(0.4+0.8*h21(bk+3.0)),sh*step(0.25,h21(bk+7.0))); }
  vec3 lamp=vec3((h11(seed+6.0)-0.5)*1.4,0.95,R.z*0.45); float d=length(q-lamp); vec3 col=mix(vec3(1.0,0.62,0.3),vec3(1.0,0.82,0.6),h11(seed+8.0));
  vec3 e=a*col*(1.6/(0.5+d*d)+0.16);
  vec3 lp=lamp-p; float along=dot(lp,normalize(v)); float ld=length(lp-normalize(v)*along); e+=col*smoothstep(0.17,0.13,ld)*step(along,tm*length(v))*3.2;
  // curtains
  float cu=h11(seed+1.0); float edge=0.5-abs(uv.x-0.5); float cw=cu<0.55?0.10+0.16*cu:0.0; float fold=0.6+0.4*sin(uv.x*70.0+sin(uv.y*5.0)); float cm=smoothstep(cw+0.012,cw,edge)*step(0.01,cw);
  vec3 cc=mix(vec3(0.7,0.55,0.38),vec3(0.42,0.12,0.1),step(0.35,cu)); e=mix(e,cc*fold*col*0.55,cm);
  if(cu>0.84){ float bl=smoothstep(0.2,0.8,fract(uv.y*26.0)); e=mix(e*0.3,vec3(0.9,0.7,0.45)*0.5,bl*step(0.25*h11(seed+12.0),uv.y)); }
  return e*lit;
}
${RELIEF_GLSL}
/** near: marched, so that things in the window shift as one walks past; far: the flat picture */
vec3 scene(highp sampler2DArray C, highp sampler2DArray B, highp sampler2DArray D, float ly, vec2 uv, vec2 gx, vec2 gy, vec3 vt, vec2 size, vec4 box, float drop, float far){
  float d=distance(vWP,cameraPosition), k=smoothstep(far*0.7,far,d); vec3 c=vec3(0.0); if(k>0.0) c=textureGrad(C,vec3(uv.x,1.0-uv.y,ly),gx*vec2(1.0,-1.0),gy*vec2(1.0,-1.0)).rgb*0.9;
  if(k<1.0){ float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(0.06711056,0.00583715)))); c=mix(reliefWindow(C,B,D,ly,uv,gx,gy,vec3(vt.xy,-vt.z),size,box,drop,j),c,k); } return c; }
/** through the door of a shop: shelves of things down both sides, lamps in the ceiling, the back of the window's own set */
vec3 shopInside(vec2 uv, vec3 vt, float seed, float win){
  vec3 p=vec3((uv.x-0.5)*1.9,uv.y*2.9,0.0), v=vec3(vt.xy,max(vt.z,0.05)), W=vec3(2.6,3.3,5.4);
  vec3 t=(mix(vec3(-W.x,0.0,0.0),W,step(0.0,v))-p)/v; float m=min(t.x,min(t.y,t.z)); vec3 q=p+v*m, a, warm=vec3(1.0,0.80,0.55), e=vec3(0.0); float near=smoothstep(34.0,10.0,distance(vWP,cameraPosition));
  float pool=0.30+0.85*exp(-pow((fract(q.z*0.55)-0.5)*2.6,2.0))*(0.5+0.5*smoothstep(3.2,0.6,abs(q.x)*0.6));
  if(m==t.y){ if(v.y>0.0){ a=vec3(0.40,0.36,0.30); vec2 g=fract(vec2(q.x*0.5+0.5,q.z*0.55))-0.5; e+=warm*7.0*smoothstep(0.075,0.05,length(g*vec2(1.0,0.9))); } else { float b=h11(floor(q.x*7.0)); a=mix(vec3(0.26,0.145,0.075),vec3(0.36,0.21,0.11),b)*1.1; } }
  else { bool back=m==t.z; float x=back?q.x:q.z; vec3 wall=mix(vec3(0.16,0.20,0.17),mix(vec3(0.34,0.24,0.16),vec3(0.30,0.12,0.11),step(0.5,h11(seed+3.0))),step(0.35,h11(seed+1.0)));
    vec2 c=vec2(x*8.0,q.y*2.1), id=floor(c), f=fract(c); float h=h21(id+seed), on=step(f.y,0.30+0.55*h)*step(0.06,f.x)*step(f.x,0.72+0.25*h)*step(0.08,f.y)*step(0.3,q.y)*step(q.y,2.4)*step(0.12,h);
    vec3 g=h<0.35?vec3(0.55,0.10,0.10):h<0.5?vec3(0.72,0.55,0.24):h<0.68?vec3(0.12,0.28,0.20):h<0.84?vec3(0.70,0.64,0.54):vec3(0.14,0.18,0.32);
    a=mix(wall,vec3(0.36,0.23,0.13),step(f.y,0.08)*step(q.y,2.5)*near); a=mix(a,g,on*0.9*near); a+=vec3(0.10,0.07,0.04)*(1.0-near); pool*=1.25;
    if(back&&uHasWin>0.5&&win>0.5&&uWinGain[int(win+0.5)].x>-0.5){ vec2 w=uWinGain[int(win+0.5)]; e+=textureLod(uWinB,vec3(q.x/(2.0*W.x)+0.5,1.0-clamp(q.y/W.y,0.0,1.0),w.x),0.5).rgb*w.y*1.1; a*=0.0; } }
  return (e+a*warm*pool*0.95)*(0.75+0.5*h11(seed+5.0))*mix(1.0,0.5,smoothstep(2.35,2.6,p.y));
}
void ashlar(vec2 w, float bh, float bw, float groove, inout vec3 alb, inout vec3 nt, inout float ao){
  float r=floor(w.y/bh); vec2 f=vec2(w.x/bw+mod(r,2.0)*0.5,w.y/bh); vec2 id=floor(f); f-=id; vec2 e=min(f,1.0-f)*vec2(bw,bh); float px=max(fwidth(w.x)+fwidth(w.y),1e-4);
  float vis=clamp(1.4-px/groove*0.5,0.0,1.0); float jx=smoothstep(groove,groove*0.35,e.x), jy=smoothstep(groove,groove*0.35,e.y), j=max(jx,jy)*vis;
  alb*=1.0+(h21(id)-0.5)*0.15; alb*=1.0-0.52*j; ao*=1.0-0.4*j;
  nt.xy+=vec2(sign(f.x-0.5)*smoothstep(groove*1.6,0.0,e.x),sign(f.y-0.5)*smoothstep(groove*1.6,0.0,e.y))*vis*0.45*step(0.012,groove);
}
void surfaceBase(int sid, vec2 w, vec3 tint, bool tinted, float tone){
  int ly=sid; float joint=0.0;
  if(sid==12){ ly=0; joint=0.007; } else if(sid==13){ ly=0; joint=0.028; }
  vec2 t=w/SZ[ly]; vec4 a=texture(uSurfA,vec3(t.x,-t.y,float(ly))), b=texture(uSurfB,vec3(t.x,-t.y,float(ly)));
  vec3 alb=a.rgb*(tinted?tint:vec3(tone)); gNT=vec3((b.xy*2.0-1.0)*1.0,1.0); gAO=b.z; gRough=a.a; gMetal=0.0;
  if(joint>0.0) ashlar(w,sid==13?0.52:0.41,sid==13?1.25:0.93,joint,alb,gNT,gAO);
  if(ly==0||ly==3||ly==8||ly==1||ly==2){ vec4 n=texture(uNoise,w*vec2(0.021,0.013)), s=texture(uNoise,vec2(w.x*0.19,w.y*0.017)); alb*=0.80+0.42*n.r; alb*=mix(1.0,0.62,smoothstep(0.52,0.78,s.g)*0.6); }
  if(sid==12||sid==13||sid==0) alb*=vec3(1.24,1.22,1.18);
  if(ly==7||ly==6) gRough*=0.8;
  gAlb=alb;
}`
const CITY_VERT_PARS = /* glsl */ `uniform vec3 uHole;
attribute float surf; attribute vec4 iPos; attribute vec4 iScl; attribute vec4 iData; attribute vec3 iTint; varying float vSurf; varying vec4 vData; varying vec3 vTint; varying vec2 vUvw; varying vec3 vLP; varying vec3 vLN; varying vec2 vDim;`
const CITY_VERT = /* glsl */ `
vSurf=surf; vUvw=uv;
#ifdef CITY_UNIT
 vData=iData; vTint=iTint; vec3 sc=iScl.xyz; vLP=position*sc+vec3(iData.x*7.0,iPos.y,iData.x*3.0); vLN=normal; vDim=sc.xy;
#else
 vData=vec4(0.0,0.0,0.0,1.0); vTint=vec3(1.0); vLP=vWP; vLN=normal; vDim=vec2(1.0);
#endif`
const CITY_SURFACE = /* glsl */ `
{ int sid=int(vSurf+0.5); bool tinted=sid>=100; if(tinted) sid-=100;
  vec3 ln=normalize(vLN); bool flat_=abs(ln.y)>0.78; vec3 lt=flat_?vec3(1.0,0.0,0.0):normalize(vec3(ln.z,0.0,-ln.x)); vec2 w=vec2(dot(vLP,lt),flat_?vLP.z:vLP.y);
  gN=inverseTransformDirection(normalize(vNormal),viewMatrix); gT=abs(gN.y)>0.78?vec3(1.0,0.0,0.0):normalize(vec3(gN.z,0.0,-gN.x)); gB=normalize(cross(gN,gT)); if(gB.y<0.0) gB=-gB;
  gEmit=vec3(0.0); gRough=0.7; gMetal=0.0; gAO=1.0; gNT=vec3(0.0,0.0,1.0); vec3 V=normalize(vWP-cameraPosition); vec3 vt=vec3(dot(V,gT),dot(V,gB),-dot(V,gN)); vec2 gx=dFdx(vUvw), gy=dFdy(vUvw);
  if(sid<=13) { surfaceBase(sid,w,vTint,tinted,vData.w); diffuseColor.rgb=gAlb*vColor.rgb*1.275; }
  else if(sid==20||sid==24){ float s=floor(vData.x*997.0)+floor(vUvw.x-1e-4)*17.0; vec2 uv=vec2(fract(vUvw.x-1e-4),vUvw.y); diffuseColor.rgb=vec3(0.012); gRough=0.06; vec3 c;
    float lit=vData.y; vec2 dim=sid==24?vec2(1.6,2.9):vec2(1.25,2.05);
    if(lit>0.01){ if(sid==20&&vData.z>0.5) c=shopInside(uv,vt,floor(vData.x*997.0),vData.z)*min(lit,1.3); else if(uHasRoom>0.5&&sid==20){ float ly=floor(h11(s)*uHasRoom); c=scene(uRoomA,uRoomB,uRoomD,ly,uv,gx,gy,vt,vec2(1.2,2.0),vec4(3.0,2.95,0.14,0.06),0.3,26.0)*uRoomGain[int(ly)]*lit*1.9; } else c=roomColor(uv,dim,vt,s,lit)*(sid==24?1.1:1.15); } else c=vec3(0.010,0.009,0.008)*(0.5+uv.y);
    gEmit=c*uLamps; }
  else if(sid==21){ diffuseColor.rgb=vec3(0.01); gRough=0.04; float ly=vData.z; vec2 uv=vUvw; vec3 c;
    if(ly<-0.5) c=shopInside(uv,vt,floor(vData.x*997.0),0.0)*0.6;
    else if(uHasWin>0.5&&uWinGain[int(ly+0.5)].x>-0.5){ vec2 w=uWinGain[int(ly+0.5)]; c=scene(uWinA,uWinB,uWinD,w.x,uv,gx,gy,vt,vec2(3.2,2.6),vec4(2.4,2.36,0.16,0.28),0.1,48.0)*w.y*vData.y*1.9; }
    else c=shopInside(uv,vt,floor(vData.x*997.0),0.0)*1.1;
    gEmit=c*uLamps; }
  else if(sid==22){ float tw=0.8+0.2*sin(uTime*(1.0+3.0*h21(vLP.xy))+h21(vLP.yz)*40.0); diffuseColor.rgb=vec3(0.02); gEmit=vColor.rgb*1.275*(vData.y>0.0?14.0:0.3)*tw*uLamps; }
  else if(sid==23){ float m=0.0; if(uHasSigns>0.5){ vec2 c=vec2(mod(vData.z,uSignGrid.x),floor(vData.z/uSignGrid.x)); vec2 q=(c+vec2(vUvw.x,1.0-vUvw.y))/uSignGrid; m=texture(uSigns,q).r; } if(m<0.35) discard; diffuseColor.rgb=vec3(0.9,0.66,0.3); gMetal=1.0; gRough=0.3; gEmit=vec3(1.0,0.74,0.42)*vData.y*0.85*smoothstep(0.35,0.6,m)*uLamps; }
  else if(sid==25){ diffuseColor.rgb=vColor.rgb*1.275*vec3(0.95,0.72,0.35); gMetal=1.0; gRough=0.24; }
  else if(sid==26){ { surfaceBase(4,w,vec3(0.085,0.062,0.044),true,1.0); diffuseColor.rgb=gAlb*vColor.rgb*1.275; } gMetal=0.75; gRough=0.36; }
  else if(sid==27){ float n=h21(floor(vLP.xy*60.0)); diffuseColor.rgb=mix(vec3(0.018,0.045,0.02),vec3(0.045,0.085,0.035),n)*vColor.rgb*1.275; gRough=0.62; }
  else { diffuseColor.rgb=vec3(0.012,0.014,0.018); gRough=0.08; }
}`
const NORMAL_FROM_TANGENT = /* glsl */ `
{ vec3 wn=normalize(gT*gNT.x+gB*gNT.y+gN*max(gNT.z,0.2)); normal=normalize((viewMatrix*vec4(wn,0.0)).xyz); }`

/** `unit`: compact instancing. iPos = xyz + facing cosine, iScl = scale xyz + facing sine (tangent = (cos, 0, sin)). */
export function makeCityMaterial(unit = false, doubleSide = false): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, envMapIntensity: 1, side: doubleSide ? THREE.DoubleSide : THREE.FrontSide })
  if (unit) m.defines = { ...m.defines, CITY_UNIT: '' }
  return patchMaterial(m, {
    key: 'city' + unit + doubleSide, begin: unit ? 'transformed=iPos.xyz+vec3(iPos.w,0.0,iScl.w)*(position.x*iScl.x)+vec3(0.0,position.y*iScl.y,0.0)+vec3(-iScl.w,0.0,iPos.w)*(position.z*iScl.z); if(uHole.z>0.0&&iPos.y<1.0&&distance(iPos.xz,uHole.xy)<uHole.z) transformed=vec3(0.0,-90.0,0.0);' : undefined,
    beginNormal: unit ? '{ vec3 q=normal/iScl.xyz; objectNormal=normalize(vec3(iPos.w,0.0,iScl.w)*q.x+vec3(0.0,q.y,0.0)+vec3(-iScl.w,0.0,iPos.w)*q.z); }' : undefined, uniforms: cityUniforms, vertexPars: CITY_VERT_PARS, vertexMain: CITY_VERT,
    fragmentPars: 'varying float vSurf; varying vec4 vData; varying vec3 vTint; varying vec2 vUvw; varying vec3 vLP; varying vec3 vLN; varying vec2 vDim;\n' + COMMON,
    surface: 'diffuseColor.rgb=vec3(0.5);' + CITY_SURFACE.replace(/;\n\s*$/, ''),
    rough: 'roughnessFactor=clamp(gRough,0.03,1.0); metalnessFactor=gMetal;', normal: NORMAL_FROM_TANGENT, emissive: 'totalEmissiveRadiance=gEmit;',
    final: 'outgoingLight=reflectedLight.indirectDiffuse*gAO+reflectedLight.directDiffuse+totalSpecular*mix(1.0,gAO,0.7)+totalEmissiveRadiance;',
  })
}

/** Distant city: plain walls whose windows, shopfronts and roofs are painted by the shader with the same rules as the near geometry. */
export function makeFarMaterial(): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ envMapIntensity: 0.6 }), all = { value: 0 }
  m.userData.all = all
  return patchMaterial(m, {
    key: 'far', uniforms: { ...cityUniforms, uFarAll: all },
    vertexPars: 'attribute float run; uniform highp sampler2D uFarP; uniform highp sampler2D uTiles; uniform float uFarAll; flat varying float vRun; varying vec2 vUvw;',
    vertexMain: /* glsl */ `vRun=run; vUvw=uv; { int b=int(run+0.5)*4+1; vec4 p1=texelFetch(uFarP,ivec2(b&1023,b>>10),0); float near=p1.w<0.0||uFarAll>0.5?0.0:texelFetch(uTiles,ivec2(int(p1.w)&63,int(p1.w)>>6),0).r; if(near>0.5) gl_Position=vec4(2.0,2.0,2.0,1.0); }`,
    fragmentPars: 'uniform highp sampler2D uFarP; flat varying float vRun; varying vec2 vUvw;\n' + COMMON,
    surface: /* glsl */ `{ int b0=int(vRun+0.5)*4; ivec2 q=ivec2(b0&1023,b0>>10); vec4 P0=texelFetch(uFarP,q,0),P1=texelFetch(uFarP,q+ivec2(1,0),0),P2=texelFetch(uFarP,q+ivec2(2,0),0),P3=texelFetch(uFarP,q+ivec2(3,0),0);
      gN=inverseTransformDirection(normalize(vNormal),viewMatrix); gT=abs(gN.y)>0.78?vec3(1.0,0.0,0.0):normalize(vec3(gN.z,0.0,-gN.x)); gB=normalize(cross(gN,gT)); if(gB.y<0.0) gB=-gB; gEmit=vec3(0.0); gAO=1.0;
      int sty=int(P0.y+0.5), typ=int(P2.w+0.5); float y=vUvw.y; bool mas=sty!=5&&sty!=6; bool rear=typ==2||typ==3;
      if(typ==4){ { surfaceBase(7,vUvw,vec3(0.5),true,1.0); diffuseColor.rgb=gAlb; } } else if(typ==5){ { surfaceBase(6,vUvw,vec3(1.0),true,1.0); diffuseColor.rgb=gAlb; } }
      else { int sid=rear&&mas?1:(sty<2||sty==8?12:sty==2||sty==7?1:sty==3?2:sty==4?3:8); { surfaceBase(sid,vUvw,rear&&mas?vec3(0.62):P2.rgb,true,1.0); diffuseColor.rgb=gAlb; }
        float fx=vUvw.x/P1.y, bay=floor(fx), cx=(fx-bay-0.5)*P1.y; vec2 aa=max(fwidth(vUvw),vec2(1e-4)); float seed=P0.x;
        if(typ!=3){
        if(y>P0.z&&y<P1.z&&P1.x>0.5){ float fy=(y-P0.z)/P0.w, fl=floor(fy); vec2 o=vec2(P3.x,P3.y), c=vec2(cx,(fy-fl)*P0.w-P3.z-o.y*0.5); if(rear&&mas) o=vec2(1.02,1.3); if(sty==6){ o=vec2(P1.y-0.08,P0.w-0.75); c.y=(fy-fl)*P0.w-0.75-o.y*0.5; }
          vec2 e=(o*0.5-abs(c)); float in_=clamp(e.x/aa.x+0.5,0.0,1.0)*clamp(e.y/aa.y+0.5,0.0,1.0); vec2 sur=o*0.5+0.17-abs(c); float su=clamp(sur.x/aa.x+0.5,0.0,1.0)*clamp(sur.y/aa.y+0.5,0.0,1.0);
          if(mas&&!rear&&sty!=2&&sty!=7) diffuseColor.rgb=mix(diffuseColor.rgb,sty==3?vec3(0.55,0.53,0.48):diffuseColor.rgb*1.12,su);
          float hh=hash3(int(seed+0.5),int(bay),int(fl)+1), fr=mas?0.34:0.42, lit=hh<fr?0.35+0.65*hh/fr:0.0; vec2 g=abs(fract(c/vec2(o.x*0.5,o.y*0.25))-0.5); float bars=mas?1.0-0.35*smoothstep(0.44,0.49,max(g.x,g.y)):1.0;
          vec3 wc=mix(vec3(1.0,0.60,0.28),vec3(1.0,0.80,0.55),h21(vec2(bay,fl)+seed))*(0.12+0.5*smoothstep(-0.5,0.5,c.y/o.y))*lit*1.05*bars; float sill=smoothstep(0.0,0.12,e.y+0.02)*0.0; diffuseColor.rgb=mix(diffuseColor.rgb,vec3(0.02),in_); gRough=mix(gRough,0.12,in_); gEmit+=wc*in_*uLamps; }
        else if(y<P0.z&&typ==0&&P3.w>0.5){ float hb=hash3(int(seed+0.5),int(floor(fx/2.5)),5); vec2 o=vec2(P1.y*0.5-0.42,0.0); float ex=o.x-abs(cx), top=P0.z*0.72, ey=min(y-0.45,top-y); float in_=clamp(ex/aa.x+0.5,0.0,1.0)*clamp(ey/aa.y+0.5,0.0,1.0);
          vec3 wc=mix(vec3(1.0,0.62,0.30),vec3(1.0,0.86,0.64),hb)*(0.45+0.9*h21(floor(vec2(vUvw.x*2.2,y*2.0))+seed))*1.35; diffuseColor.rgb=mix(diffuseColor.rgb,vec3(0.02),in_); gEmit+=wc*in_*uLamps; float fs=smoothstep(0.3,0.0,abs(y-P0.z*0.85)-0.14)*smoothstep(P1.y*0.5,P1.y*0.3,abs(cx)); gEmit+=vec3(1.0,0.7,0.38)*fs*step(0.45,h21(floor(vec2(vUvw.x*4.0,1.0))))*0.4*uLamps; }
        if(mas&&!rear){ float c1=smoothstep(0.35,0.0,abs(y-P0.z-0.2)), c2=smoothstep(0.55,0.0,abs(y-P1.z-0.4)); diffuseColor.rgb*=1.0+0.12*(c1+c2); diffuseColor.rgb*=1.0-0.4*smoothstep(0.5,0.0,abs(y-P1.z+0.45))*0.8; } }
      } }`,
    rough: 'roughnessFactor=clamp(gRough,0.05,1.0); metalnessFactor=0.0;', normal: NORMAL_FROM_TANGENT, emissive: 'totalEmissiveRadiance=gEmit;',
  })
}
