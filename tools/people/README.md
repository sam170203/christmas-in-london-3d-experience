# People pack

Nineteen dressed Londoners, ten hand props and 23 animation clips, packed for one instanced renderer.
Output: `public/models/people/` · runtime: `src/systems/crowd/` · everything here is offline tooling.

## Who is in it

| index | id | what |
|---|---|---|
| 0 | `player` | the visitor: burgundy belted coat, cream scarf, bobble hat |
| 1–7 | `w1`…`w7` | women: camel coat · mustard puffer and backpack · green coat, tartan scarf, silver hair · long grey coat and hijab · navy duffle, tartan skirt, beret · trench coat, hair in a bun · olive parka, red hair |
| 8–14 | `m1`…`m7` | men: navy overcoat · black puffer, beanie · tweed, flat cap, white beard · khaki parka, backpack · camel duffle · charcoal overcoat · pea coat, curls |
| 15, 16 | `c1`, `c2` | children of about eight: red duffle coat · blue puffer |
| 17 | `choir` | carol band: navy tunic, brass buttons, peaked cap |
| 18 | `busker` | waxed jacket, teal scarf, trilby, fingerless gloves |

Three archetypes (`woman`, `man`, `child`) share one 35-bone skeleton. `choir` moves as a woman, `busker` as a man.
Everyone is fully dressed for winter; the bodies only exist under the clothes and are not in the pack.

## Runtime API

```ts
import { CrowdPack, CrowdRenderer, CLIPS } from '@/systems/crowd'
const pack = await CrowdPack.load(base + 'models/people/', (f) => progress(f))
const crowd = new CrowdRenderer(pack, { max: 400, patch: (m) => patchMaterial(m, { key: 'crowd' }), layers: { main: 1, mirror: 2 } })
scene.add(crowd.group)                                   // leave the group at the origin
const i = crowd.allocate('w1')                           // id or index; -1 when full
const s = {}                                             // reuse one object, nothing is allocated
crowd.set(i, { x, y, z, yaw, clip: 'walk_f', time, clipB: 'idle_a', timeB, blend, propL: 'bag_red', tints: { coat: [r, g, b] } })
crowd.commit(camera)                                     // once per frame, after the set()s
```

- `yaw` 0 faces +Z. `time` is in seconds and wraps. `blend` 0 = only `clip`, 1 = only `clipB`. Fields left out keep their value.
- To keep the feet planted: `time += metresWalked / (pack.clipInfo(who, clip).speed * scale)`.
- `tints` are linear RGB for `coat, scarf, trousers, hair, skin`. Only slots in `character.recolour` take a new colour well;
  the others carry a pattern (tartan). `skin` multiplies the painted skin.
- `lod: -1` picks the level by distance (`lodDistances`), 0–2 fixes it. `release(i)`, `recast(i, who)`, `setCount(0)`, `lodFor(d)`, `stats`, `dispose()`.
- With `layers.mirror` set, a lighter copy (one level down) is drawn on that layer for the wet-road pass.
- `clips.ts` is written by `pack.py`: duration, speed, stride per cycle and props of every clip.
- Clips an archetype lacks fall back: `walk_m walk_bags → walk_f`, `violin sax → idle_a`, `drive → sit`, `phone → idle_b`, `sell → talk_b`.

Notes: seat height is 0.45 m (origin on the floor, under the hips). `walk_couple` reaches out with the right hand, `walk_couple_b` with the
left; stand them 0.62 m apart, same `time`. Do not seat `w4` (ankle-length coat). Held props belong to these clips:
`photo`/`phone` → `propR: 'phone'`, `drink` → `propR: 'cup'`, `sing` → `propL: 'songbook'`, `violin` → `propL: 'violin', propR: 'bow'`, `sax` → `propR: 'sax'`.
`bag_red bag_kraft present umbrella` hang from either hand in every other clip.

## Rebuild

```sh
pip install numpy scipy numba trimesh embreex opencv-python-headless meshoptimizer pillow
git clone --filter=blob:limit=3m https://github.com/makehumancommunity/mpfb2          # data folder only is read
git clone https://github.com/una-dinosauria/cmu-mocap                                 # or a sparse checkout of the clips below
export PEOPLE_SCRATCH=/tmp/people MPFB_DATA=$PWD/mpfb2/src/mpfb/data CMU_BVH=$PWD/cmu-mocap/data
python3 build.py all --jobs 2       # dress and bake, about 40 s each on an idle core -> $PEOPLE_SCRATCH/cache
python3 build.py w1,m3              # only some
python3 pack.py                     # atlas, clips, quantise, check, copy to public/models/people, write clips.ts
python3 view.py sheet a.png w1,m3   # look: five body views (last two are LOD1, LOD2) and the face
python3 view.py clip a.png w1 walk_f,run 8 90
```

`pack.py` writes to `$PEOPLE_SCRATCH/staging`, reads the result back the way `CrowdPack` does, and only then replaces the live files.

| file | does |
|---|---|
| `mh.py` `body.py` | base mesh, body shapes, the skeleton and its weights |
| `garment.py` `wear.py` `legs.py` | cloth simulation (XPBD) for coats; collars, scarves, hats, bags; trousers, skirts, boots |
| `head.py` `hair.py` `detail.py` | skin, eyes, hands; hair shells and cards; tiling cloth, knit and leather detail |
| `characters.py` | the cast: one function per person. Change outfits here |
| `mocap.py` `clips.py` | retargeting, loops, foot planting, arm reach, coat panels; the clip list |
| `props.py` | bags, phone, cup, songbook, violin, bow, saxophone, present, umbrella |
| `bake.py` `assemble.py` `geom.py` | levels of detail, texture baking, ambient occlusion |
| `build.py` `pack.py` `view.py` `quick.py` | command lines and the preview renderer |

## Format

`people.json` describes everything; every array in `people.bin` is `{offset, length, type}`. The `.bin` is gzip inside and is unpacked in the browser.

- **Mesh** (per character or prop, up to 3 levels): `position` u16 inside `min..max`, `normal` i8, `uv` u16, `skinIndex` u8x4, `skinWeight` u8x4 (sums to 255),
  `tint` u8x4 (square root of linear colour, w = cloth fuzz), `aux` u8x4 = (ambient occlusion, slot | flags << 4, detail layer, detail repeats).
  Flags: 1 uses the colour atlas, 2 never flips its normal (hair cards, scarves), 4 alpha tested.
- **Animation** (per archetype): 30 fps, all clips one after another. Quaternions i16, channel by channel, stored as differences over time; world-space bone rotations,
  hip positions and prop positions as f32. `clips[name] = {start, frames, speed, skirt?}`; `skirt` shifts the six coat panels in seated clips.
  At load this becomes one half-float texture (three texels per bone, one row per frame, first row repeated at the end so the sampler can interpolate).
- **Textures**: `people_main.webp` is one grey image with four planes one below the other: normal x, normal y, square root of (luminance × occlusion), cut-out.
  `people_color.webp` (sRGB) covers the top half of the same layout, for faces, tartans and printed things. `people_detail.webp` holds 11 tiling layers side by side, same four planes
  (normal x, normal y, shade, roughness).

## Sources and licences

| what | from | licence |
|---|---|---|
| base mesh, body and face shapes, rig weights | MakeHuman team, read from `src/mpfb/data` of https://github.com/makehumancommunity/mpfb2 | CC0 1.0 (`LICENSE.ASSETS.md`) |
| motion capture, clips `16_35 18_08 19_08 35_01 69_01 111_28 113_21` | CMU Graphics Lab Motion Capture Database, BVH conversion by Bruce Hahne (cgspeed), mirror https://github.com/una-dinosauria/cmu-mocap | "free for use in research and commercial projects worldwide" |
| clothes, hair, skin, props, textures, all other motion | made by the scripts in this folder | original |

Requested credit: *The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.*

The MPFB add-on code is GPL. None of it is used or shipped; the scripts only read its CC0 data files with their own reader.
numpy, scipy, numba, trimesh, embreex, OpenCV, meshoptimizer and Pillow are build tools and are not shipped.
