import * as THREE from 'three'
/** centre of the room one is in (x, z on the map) and how brightly its lamps fall on the people there */
export const roomLight = { value: new THREE.Vector3(0, 0, 0) }
/** a soft light by the camera when a portrait is taken, where it is dark */
export const portraitLight = { value: 0 }
export const ROOM_LIGHT_GLSL = 'if(uFill>0.0){ vec3 fn=normal; outgoingLight+=diffuseColor.rgb*vec3(1.0,0.86,0.70)*uFill*(0.25+0.75*max(0.0,dot(fn,normalize(vec3(0.35,0.35,1.0)))))*exp(-5.0*dot(lPhi,vec3(0.33)))*smoothstep(6.5,2.5,length(vViewPosition)); }' +
  'if(uRoom.z>0.0){ vec3 rn=inverseTransformDirection(normal,viewMatrix); outgoingLight+=diffuseColor.rgb*vec3(1.0,0.70,0.42)*(0.30+0.22*rn.y+0.10*sin(rn.x*2.0+1.0))*uRoom.z*smoothstep(7.4,5.4,distance(vWP.xz,uRoom.xy)); }'
