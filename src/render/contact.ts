import * as THREE from 'three'
import { G } from './globals'
import { LAYER } from './pipeline'
/** Soft dark patches where something stands on the ground. In a street lit from everywhere this is the shadow the eye looks for. */
export class ContactShadows {
  readonly mesh: THREE.Mesh; private a: Float32Array; private b: Float32Array; private ba: THREE.InstancedBufferAttribute; private bb: THREE.InstancedBufferAttribute; private g = new THREE.InstancedBufferGeometry(); private n = 0
  constructor(private max = 480) {
    this.a = new Float32Array(max * 4); this.b = new Float32Array(max * 4); this.ba = new THREE.InstancedBufferAttribute(this.a, 4).setUsage(THREE.DynamicDrawUsage); this.bb = new THREE.InstancedBufferAttribute(this.b, 4).setUsage(THREE.DynamicDrawUsage)
    this.g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1], 3)); this.g.setIndex([0, 2, 1, 0, 3, 2]); this.g.setAttribute('aPos', this.ba); this.g.setAttribute('aBox', this.bb)
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4, uniforms: { uFar: { value: 70 }, uWet: G.uWet },
      vertexShader: `attribute vec4 aPos; attribute vec4 aBox; varying vec2 vP; varying vec4 vB; varying float vK; void main(){ vec2 e=aBox.xy+aBox.z*1.6; vec2 q=position.xz*e; vP=q; vB=aBox; float s=sin(aPos.w), c=cos(aPos.w); vec3 w=vec3(aPos.x+q.x*c-q.y*s, aPos.y+0.012, aPos.z+q.x*s+q.y*c); vec4 v=viewMatrix*vec4(w,1.0); vK=aBox.w*(1.0-smoothstep(45.0,80.0,-v.z)); gl_Position=projectionMatrix*v; }`,
      fragmentShader: `varying vec2 vP; varying vec4 vB; varying float vK; void main(){ vec2 d=abs(vP)-vB.xy; float s=length(max(d,0.0))+min(max(d.x,d.y),0.0); float a=1.0-smoothstep(-vB.z*0.55,vB.z*1.5,s); if(a<0.004) discard; gl_FragColor=vec4(0.0,0.0,0.0,a*a*(3.0-2.0*a)*vK); }` })
    this.mesh = new THREE.Mesh(this.g, m); this.mesh.frustumCulled = false; this.mesh.renderOrder = 1; this.mesh.layers.set(LAYER.NO_MIRROR); this.mesh.name = 'contact shadows'
  }
  begin() { this.n = 0 }
  /** half width, half length, softness (m), strength 0-1; heading as everywhere: 0 north, clockwise */
  add(x: number, y: number, z: number, heading: number, hw: number, hl: number, soft: number, k: number) { if (this.n >= this.max) return; const i = this.n++ * 4; this.a[i] = x; this.a[i + 1] = y; this.a[i + 2] = z; this.a[i + 3] = heading; this.b[i] = hw; this.b[i + 1] = hl; this.b[i + 2] = soft; this.b[i + 3] = k }
  end() { this.g.instanceCount = this.n; this.mesh.visible = this.n > 0; for (const b of [this.ba, this.bb]) { b.clearUpdateRanges(); b.addUpdateRange(0, this.n * 4); b.needsUpdate = true } }
}
