// Relief-marched window dioramas. GLSL ES 3.00 reference, verified at 0 / 30 / 60 degrees (see README).
//
// colorMap  sRGB webp, mipmapped, trilinear. Decode to linear, then multiply by `gain` from windows.json.
// backMap   same encoding, half size: the empty set (walls, floor, prop shadows) for whatever a prop was hiding.
// depthMap  lossless webp, NOT sRGB, no mipmaps, CLAMP_TO_EDGE, NEAREST (LINEAR also works):
//             R depth / `depth` (0 = glass)   G prop thickness / 0.5 m (1.0 = wall or floor)   B sqrt(free-cone ratio / 2)
// Window space: x right, y up, z out of the shop; uv (0,0) = bottom-left of the opening.
//
//   uv      where the eye ray crosses the glass (clamp to 0..1 yourself if you overdraw)
//   rd      eye-ray direction in window space, camera -> fragment (rd.z < 0 seen from the street)
//   size    authored opening in metres: (3.2, 2.6) windows, (1.2, 2.0) rooms. For a stretched quad scale rd.xy by
//           size / quadSize and keep the authored size here.
//   box     (depth, back wall depth, side taper, floor rake)   windows (2.4, 2.36, 0.16, 0.28)   rooms (3.0, 2.95, 0.14, 0.06)
//   drop    ceiling drop at the back wall                       windows 0.10                      rooms 0.30
//   jitter  0..1 per-pixel noise (interleaved gradient noise), 0.5 = off
// Returns linear colour (before gain). hit = metres behind the glass.
//
// Typical cost 10-20 depth fetches: cones skip empty air, so thin things are not stepped over as with fixed steps.
// Mid distance: RELIEF_STEPS 16. Beyond ~35 m, or when -rd.z < 0.12, just sample colorMap at uv.

#ifndef RELIEF_STEPS
#define RELIEF_STEPS 44
#endif
#define RELIEF_BINARY 5
// The game packs the sets as layers of texture arrays, first row = top of the picture. Define RELIEF_ARRAY before including
// this file and set `reliefLayer` (the `layer` in windows.json / rooms.json) before the call.
#ifdef RELIEF_ARRAY
  float reliefLayer = 0.0;
  #define RELIEF_MAP highp sampler2DArray
  #define RELIEF_LOD(m, q) textureLod(m, vec3((q).x, 1.0 - (q).y, reliefLayer), 0.0)
  #define RELIEF_SOFT(m, q, l) textureLod(m, vec3((q).x, 1.0 - (q).y, reliefLayer), l)
  #define RELIEF_GRAD(m, q, gx, gy) textureGrad(m, vec3((q).x, 1.0 - (q).y, reliefLayer), (gx) * vec2(1, -1), (gy) * vec2(1, -1))
#else
  #define RELIEF_MAP sampler2D
  #define RELIEF_LOD(m, q) textureLod(m, q, 0.0)
  #define RELIEF_SOFT(m, q, l) textureLod(m, q, l)
  #define RELIEF_GRAD(m, q, gx, gy) textureGrad(m, q, gx, gy)
#endif

vec3 reliefWindow(RELIEF_MAP colorMap, RELIEF_MAP backMap, RELIEF_MAP depthMap, vec2 uv, vec3 rd, vec2 size, vec4 box, float drop,
                  float jitter, out float hit) {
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
  vec2 inset = vec2(0.0);
  for (int i = 0; i < RELIEF_STEPS; i++) {
    dzMin *= 1.045;                                       // always reaches the back wall before the steps run out
    t = RELIEF_LOD(depthMap, uv + duv * z).rgb;
    float h = t.r * box.x, gap = z - h;
    if (gap >= 0.0 && t.g < 0.99) {
      if (!behind) {
        // refine the crossing, then ask whether it is a surface or just the edge of something in front of the ray
        float a = zp, b = z;
        for (int j = 0; j < RELIEF_BINARY; j++) {
          float m = 0.5 * (a + b);
          vec3 u = RELIEF_LOD(depthMap, uv + duv * m).rgb;
          if (m >= u.r * box.x && u.g < 0.99) b = m; else a = m;
        }
        t = RELIEF_LOD(depthMap, uv + duv * b).rgb;
        z = b;
        if (b - t.r * box.x <= max(t.g * 0.5, 0.012)) {
          // side of a thing: the texel on its outline is half background, so read the colour two texels further in
          inset = b - t.r * box.x > 0.015 ? normalize(s) * size.x * 2.0 / (size.x > 2.0 ? 768.0 : 384.0) / size : vec2(0.0);
          found = true;
          break;
        }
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
  vec2 gx = dFdx(uv), gy = dFdy(uv);
  if (!found) {
    // reached the walls: use the photographed wall if it was visible from the front, else the empty set
    z = zb;
    vec2 q = clamp(uv + duv * zb, vec2(0.001), vec2(0.999));
    float h = RELIEF_LOD(depthMap, q).r * box.x;
    if (zb > B - 0.02) {
      col = mix(RELIEF_GRAD(backMap, q, gx, gy).rgb, RELIEF_GRAD(colorMap, q, gx, gy).rgb, smoothstep(0.16, 0.07, zb - h));
    } else {
      // sides, floor, ceiling are only a few texels wide in the picture and would streak: take their soft colour instead
      col = RELIEF_SOFT(backMap, q, mix(4.5, 1.0, smoothstep(0.75, 1.0, zb / B))).rgb;
    }
  } else {
    col = RELIEF_GRAD(colorMap, clamp(uv + duv * z + inset, vec2(0.001), vec2(0.999)), gx, gy).rgb;
  }
  hit = z;
  return col * mix(0.75, 1.0, smoothstep(0.10, 0.55, -rd.z));   // plate glass passes less light at a glance
}

// Fresnel weight for the street reflected in the pane, laid over the diorama.
float glassFresnel(vec3 rd) {
  float f = 1.0 - clamp(-rd.z, 0.0, 1.0);
  return 0.045 + 0.955 * f * f * f * f * f;
}
