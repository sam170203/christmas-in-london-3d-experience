/** Little stage sets behind glass: a ray is marched through a picture and its depth. The reference version, with notes, is tools/interiors/relief.glsl. */
export const RELIEF_GLSL = /* glsl */ `
#define R0(m,q) textureLod(m,vec3((q).x,1.0-(q).y,ly),0.0)
#define RS(m,q,l) textureLod(m,vec3((q).x,1.0-(q).y,ly),l)
#define RG(m,q,a,b) textureGrad(m,vec3((q).x,1.0-(q).y,ly),(a)*vec2(1.0,-1.0),(b)*vec2(1.0,-1.0))
vec3 reliefWindow(highp sampler2DArray colorMap, highp sampler2DArray backMap, highp sampler2DArray depthMap, float ly, vec2 uv, vec2 gx, vec2 gy, vec3 rd, vec2 size, vec4 box, float drop,
                  float jitter) {
  vec2 s = rd.xy / max(-rd.z, 0.17);                    // metres sideways per metre of depth; stops shearing past ~80 deg
  vec2 p0 = (uv - vec2(0.5, 0.0)) * size;
  // Where the ray leaves the empty (tapered) set.
  float B = box.y, k = box.z / B, r = box.w / B, c = drop / B, w = 0.5 * size.x;
  float zb = B;
  float d = abs(s.x) + k;                 zb = min(zb, (w - p0.x * (s.x < 0.0 ? -1.0 : 1.0)) / max(d, 1e-4));
  d = r - s.y;            if (d > 1e-4)   zb = min(zb, p0.y / d);
  d = s.y + c;            if (d > 1e-4)   zb = min(zb, (size.y - p0.y) / d);
  zb = max(zb, 0.0);

  vec2 duv = s / size;
  float sl = length(s);
  float dzMin = clamp(0.034 / max(sl, 1e-3), box.x / 110.0, box.x / 30.0);   // smallest stride near silhouettes
  float z = 0.0, zp = 0.0;
  bool found = false, behind = false;
  vec3 t;
  for (int i = 0; i < uReliefSteps; i++) {
    dzMin *= 1.045;                                       // always reaches the back wall before the steps run out
    t = R0(depthMap, uv + duv * z).rgb;
    float h = t.r * box.x, gap = z - h;
    if (gap >= 0.0 && t.g < 0.99) {
      if (!behind) {
        // refine the crossing, then ask whether it is a surface or just the edge of something in front of the ray
        float a = zp, b = z;
        for (int j = 0; j < 5; j++) {
          float m = 0.5 * (a + b);
          vec3 u = R0(depthMap, uv + duv * m).rgb;
          if (m >= u.r * box.x && u.g < 0.99) b = m; else a = m;
        }
        t = R0(depthMap, uv + duv * b).rgb;
        z = b;
        if (b - t.r * box.x <= max(t.g * 0.5, 0.012)) { found = true; break; }
        behind = true;
      }
      zp = z;
      z += clamp(0.11 / max(sl, 1e-3), dzMin, 0.11) * (0.75 + 0.5 * jitter);
    } else {
      behind = false;
      zp = z;
      float cone = t.b * t.b * 2.0;
      float apex = t.g > 0.99 ? box.x : h;               // over bare wall the cone stands on the far plane
      z += max(cone * (apex - z) / (sl + cone), dzMin * (0.75 + 0.5 * jitter));
    }
    if (z >= zb) break;
  }
  vec3 col;
  if (!found) {
    // reached the walls: use the photographed wall if it was visible from the front, else the empty set
    z = zb;
    vec2 q = clamp(uv + duv * zb, vec2(0.001), vec2(0.999));
    float h = R0(depthMap, q).r * box.x;
    if (zb > B - 0.02) {
      col = mix(RG(backMap, q, gx, gy).rgb, RG(colorMap, q, gx, gy).rgb, smoothstep(0.16, 0.07, zb - h));
    } else {
      // sides, floor, ceiling are only a few texels wide in the picture and would streak: take their soft colour instead
      col = RS(backMap, q, mix(4.5, 1.0, smoothstep(0.75, 1.0, zb / B))).rgb;
    }
  } else {
    col = RG(colorMap, clamp(uv + duv * z, vec2(0.001), vec2(0.999)), gx, gy).rgb;
  }
  return col * mix(0.75, 1.0, smoothstep(0.10, 0.55, -rd.z));   // plate glass passes less light at a glance
}
`
