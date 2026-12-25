# A Christmas in London: architecture

## 1. Idea
Real central-London street plan (Overture Maps / OpenStreetMap, ODbL), dressed for a cold, damp
December evening at 17:30. Offline tools turn map data into compact tiles; the browser streams them.
No objectives, no score. Believable London, not a fantasy village.

## 2. Space
- Units: metres. Right-handed, **Y up**. `x = east`, `z = south` (so north is `-z`). Origin = Eros, Piccadilly Circus.
- Road surface `y = 0`; pavement top `y = 0.12`; river surface `y = -5.0`. Bridges are at street level.
- World is flat on purpose: one mirror plane gives true wet-road reflections of the whole city.
- Tower Bridge and its banks are moved ~2.2 km upstream so the river walk is a stroll, not a hike.

## 3. Light
Thousands of lamps, shop windows and fairy lights cannot be real-time lights. So:
- `tools/city` sums every light, with building occlusion, into a **light volume**
  (scalar fluence RGB + dominant direction, ~3 m cells x 10 heights). Every material samples it, moving things too.
- The order in which the map is made, and what to run again after a change: `tools/city/README.md`.
- Landmarks carry a Cycles-baked lightmap (UV1).
- A mirror pass gives the wet-road reflections; volumetric mist marches through the same light volume.
- Post: bloom, AgX/ACES tone map, grain, vignette, SMAA, optional AO.

## 4. Asset contracts
### 4.1 GLB models (vehicles, landmarks, interiors)
- glTF 2.0 `.glb`, Y up, metres, origin at ground centre, **front faces +Z**. Apply transforms.
- Only metallic-roughness materials. Runtime patches every `MeshStandardMaterial` with the light volume.
- `COLOR_0` = baked ambient occlusion (greyscale, multiplies base colour).
- Material names carry meaning:
  - `emit_*`  glowing things. Emissive colour + strength is kept as is. (`emit_head`, `emit_tail`, `emit_brake`,
    `emit_indicator`, `emit_interior`, `emit_sign` are toggled at runtime on vehicles.)
  - `glass_*` transparent glazing (alpha blend, low roughness).
  - `tri_portland`, `tri_granite`, `tri_brick`, `tri_brickred`, `tri_stucco`, `tri_lead`, `tri_slate`, `tri_cobble`, `tri_wood`
    get tiling world-space detail textures at runtime, so they need no UV0. Base colour factor still tints.
  - `paint_*` glossy coated paint. `metal_*` metals. `gold_*` gilding.
- Optional lightmap: UV1 (`TEXCOORD_1`) + `<name>.light.webp`, sRGB-encoded, linear value = decoded * `lightScale` in `<name>.json`.
- Compress with `@gltf-transform/cli` (meshopt + quantise + webp textures).
### 4.2 People pack   -> see `tools/people/README.md`
### 4.3 Window dioramas -> see `tools/interiors/README.md`
### 4.4 Audio          -> see `tools/audio/README.md`

## 5. Runtime layout
`src/world` streaming, city tiles, light volume, ground, sky · `src/environments` district dressing ·
`src/vehicles` traffic and driving · `src/player` controllers and cameras · `src/systems` time, weather, quality, crowd,
interaction · `src/audio` sound · `src/ui` React interface · `src/config` everything a person may want to edit
(including the wish message).

## 6. Performance
Target 60 fps on a normal laptop. Instanced facade modules with 3 LODs chosen per building; one instanced mesh per module;
CPU culling per building; mirror pass at half size with low LODs; adaptive pixel ratio; presets Low/Medium/High/Ultra.
Budget at High: < 350 draw calls, < 1.5 M triangles, < 60 MB first load.
