# Landmarks

Every landmark is modelled in Python: a small geometry library writes the mesh, Embree computes ambient occlusion and the
floodlighting, and gltf-transform with meshopt packs the result into `public/models/landmarks/`.

## Rebuild

```sh
pip install bpy embreex mapbox_earcut numpy scipy scikit-image pillow
export LM_SCRATCH=/some/empty/folder          # caches, textures, preview pictures
mkdir -p $LM_SCRATCH/gt && (cd $LM_SCRATCH/gt && npm init -y && npm i @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer sharp)
cd tools/landmarks
python3 nelson.py fast        # quick daylight preview, nothing is delivered
python3 nelson.py all         # full and distant version with light, then night previews in $LM_SCRATCH/work
python3 nelson.py 0           # the full version only (1 = the distant one only)
python3 skyline.py 0 shard    # skyline.py holds several: st_pauls shard city_cluster tower_of_london royal_festival_hall hungerford actors_church
```

| Variable | Use |
| --- | --- |
| `LM_SCRATCH` | working folder, never inside the repository |
| `LM_THREADS` | processor threads for the light, 2 by default |
| `LM_MPFB` | `src/mpfb/data` of an MPFB2 checkout, only for the statues (`nelson`, `eros`, `fountain`) |
| `LM_NODE_MODULES` | where Playwright is installed, only for the previews (`test/view.mjs`) |

A full build takes from half a minute (small models) to about four minutes (Covent Garden Market, the Palace of Westminster).

## Files

| File | Content |
| --- | --- |
| `lib/core.py` | mesh parts, sweeps, prisms, lathes, lofts, materials |
| `lib/classical.py`, `lib/gothic.py` | orders, cornices, sashes, balustrades; tracery, buttresses, turrets, spires |
| `lib/ornament.py`, `lib/decor.py`, `lib/text.py` | carving, garlands, baubles, signs, lettering |
| `lib/human.py`, `lib/sdf.py`, `lion.py` | statues |
| `lib/bakelm.py` | light baker: every floodlight with soft shadows, plus bounces |
| `lib/pipe.py`, `lib/pack.mjs` | model → light → GLB → compression, and `landmarks.json` |
| `test/view.mjs` | headless three.js previews |

## Conventions

- Metres, Y up, origin on the ground at the centre of the plan, front towards +Z, road at y = 0, river at y = −5.
- `<name>.glb` is the full version, `<name>.lod1.glb` the distant one. Kits (`street_kit`, `market_kit`) hold one named node per item.
- `COLOR_0` is ambient occlusion. Tinted materials multiply it with their colour, so that many paints share one draw call.
- `<name>.light.webp` belongs to `TEXCOORD_1`. Linear light = decoded picture × `lightScale` from `landmarks.json`.
- `_LIGHT` on `market_kit` is the light of each stall's own lamps per vertex (`vertexLight: true` in the scene's material helper).
- Material names carry their meaning: `emit_*` glows, `glass_*`, `metal_*`, `gold_*`, `paint_*`, and `tri_*` takes a triplanar surface.
- `landmarks.json` holds position, yaw, bounds, collision outlines, good viewpoints and the notes for moving parts (clock hands, wheel, capsules, signs, walkable decks).
- Entries with `skyline: true` have no `position`, because the eastern district stands closer to the west than in reality. Use `fromWest` or `fromEast`, depending on where the walker is.

## Sources and licences

| Source | Used for | Licence |
| --- | --- | --- |
| OpenStreetMap contributors, through Overture Maps | footprints, heights, positions | ODbL 1.0, credit "© OpenStreetMap contributors" |
| MakeHuman base mesh and targets, from MPFB2 | the bodies under the statues' drapery | CC0 1.0 |
| Liberation fonts | lettering | SIL OFL 1.1 |
| Carlito | shop signs | SIL OFL 1.1 |
| DejaVu fonts | lettering | Bitstream Vera licence, free to use and embed |

The fonts only appear as shapes or pictures of words. All geometry, carving, patterns and pictures are original work of this
project. Proportions follow published dimensions and general knowledge of the buildings; no photograph, scan or existing 3D model is included.
Shop names are invented.
