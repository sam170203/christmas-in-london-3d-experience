# Shop windows, rooms, cafe, screens and signs

Everything here is modelled and lit by script in Blender (`bpy` 5.3, Cycles, CPU) or drawn with PIL. No scans, photographs or
real brands. All shop, product and theatre names are invented.

## Rebuild
```
pip install bpy numpy pillow scipy scikit-image opencv-python-headless fonttools brotli xatlas
export INTERIORS_SCRATCH=/tmp/christmas-in-london/interiors      # caches, never in the repository
#   $INTERIORS_SCRATCH/fonts_npm : npm install of the @fontsource packages listed below
python3 render.py win_01                       # quick preview -> $INTERIORS_SCRATCH/prev
python3 render.py --final win_01 --scale .75 --samples 40     # linear render, empty set, depth -> .../final
python3 pack.py                                # grade + write public/textures/windows (windows.* and rooms.*)
node view.mjs $MODULES windows 0,3,7 out.png   # look at the strips at 0, 30, 60 degrees (MODULES: folder with playwright)
python3 screens.py --samples 40                # public/textures/screens
python3 signs.py                               # public/textures/signs.webp + signs.json
python3 cafe.py build && python3 cafe.py look && python3 cafe.py bake 48 && python3 cafe.py export
node compress.mjs $MODULES $INTERIORS_SCRATCH/cafe/raw.glb public/models/interiors/cafe.glb   # @gltf-transform/{core,extensions,functions}, sharp, meshoptimizer
```
`lib/` holds the prop library (`lib/props`), materials (`mats.py`), clothed figures (`figure.py`), depth packing and grading
(`post.py`). A set is one function in `sets/` with an `@window` or `@room` line above it. To add one, copy a function, give it
the next id, render and pack.

## Window and room format
Each set is a small stage seen straight on: 3.2 x 2.6 m and 2.4 m deep for windows, 1.2 x 2.0 m and 3.0 m deep for rooms.
Floor, sides and ceiling taper by fixed amounts (`box`, `drop` in the json) so that they are visible from the front.

`windows.json` / `rooms.json`: `layer` = [width, height] of one layer, `files` = strips with `first` and `count`,
`items[]` = `id`, `layer` (index over all strips), `theme`, `tags`, `gain`, `avg`, and for windows `names` and `fascia`.
Layers are stacked top to bottom, at most 13 to a file so that no image is taller than 8192.
`files[].lo` names the same strips at half size.

| file | content |
|---|---|
| `*.N.webp` | colour, sRGB. Radiance = linear(texel) x `gain`. `avg` = mean linear colour before `gain`, for the light on the pavement |
| `*.N.d.webp` | lossless, read as plain numbers, no mip-maps, nearest or linear. R = depth / `depth` (0 = glass). G = thickness of the thing / 0.5 m, 255 = wall or floor. B = sqrt(free-cone ratio / 2) |
| `*.N.b.webp` | colour of the empty set at half size: what a prop was hiding |

`relief.glsl` is the matching shader function; its header explains every argument. With `RELIEF_ARRAY` defined it takes
texture arrays and the variable `reliefLayer`. A simpler march that uses only the red channel also works, but shows smears
beside props at an angle.

## Cafe
`cafe.glb`: 8 x 11 x 3.4 m, threshold at the origin, street on +Z, room to z = -11. UV1 (`TEXCOORD_1`) is the light map
`cafe.light.webp`; white-surface radiance = linear(texel) x `lightScale`, so in three.js `lightMapIntensity = lightScale * PI`.
`cafe.json` lists the empties: `seat_1..6` (yaw = direction faced), `view_window` (eye point at the window bar), `counter`.

## External inputs
| input | author | licence | used for |
|---|---|---|---|
| MakeHuman base mesh and morph targets (`makehumancommunity/mpfb2`, `src/mpfb/data`) | MakeHuman community | CC0 1.0 | body forms of the shop mannequins |

Fonts, all from the npm packages `@fontsource/<name>`; only rendered lettering is shipped, not the font files.

| font | author | licence |
|---|---|---|
| abril-fatface | TypeTogether | OFL-1.1 |
| almendra-sc | Ana Sanfelippo | OFL-1.1 |
| amatic-sc | Amatic SC Project Authors | OFL-1.1 |
| archivo-black | Archivo Black Project Authors | OFL-1.1 |
| bodoni-moda | Bodoni Moda Project Authors | OFL-1.1 |
| cinzel | Cinzel Project Authors | OFL-1.1 |
| cinzel-decorative | Natanael Gama | OFL-1.1 |
| cormorant-garamond | Cormorant Project Authors | OFL-1.1 |
| cormorant-sc | Cormorant Project Authors | OFL-1.1 |
| dm-serif-display | Adobe; Google LLC (DM Serif) | OFL-1.1 |
| forum | Denis Masharov | OFL-1.1 |
| gilda-display | Gilda Display Project Authors | OFL-1.1 |
| gloock | Gloock Project Authors | OFL-1.1 |
| great-vibes | Great Vibes Pro Project Authors | OFL-1.1 |
| im-fell-english-sc | Igino Marini | OFL-1.1 |
| italiana | Santiago Orozco | OFL-1.1 |
| josefin-sans | Josefin Sans Project Authors | OFL-1.1 |
| jost | Jost Project Authors | OFL-1.1 |
| kaushan-script | Pablo Impallari | OFL-1.1 |
| libre-caslon-display | Libre Caslon Display Authors | OFL-1.1 |
| libre-caslon-text | Libre Caslon Text Project Authors | OFL-1.1 |
| limelight | Sorkin Type Co | OFL-1.1 |
| lobster-two | Pablo Impallari | OFL-1.1 |
| marcellus-sc | Brian J. Bonislawsky (Astigmatic) | OFL-1.1 |
| monsieur-la-doulaise | Alejandro Paul | OFL-1.1 |
| montserrat | Montserrat Project Authors | OFL-1.1 |
| old-standard-tt | Old Standard Project Authors | OFL-1.1 |
| outfit | Outfit Project Authors | OFL-1.1 |
| pacifico | Pacifico Project Authors | OFL-1.1 |
| parisienne | Brian J. Bonislawsky (Astigmatic) | OFL-1.1 |
| petit-formal-script | Pablo Impallari | OFL-1.1 |
| pinyon-script | PinyonScript Project Authors | OFL-1.1 |
| playfair-display | Playfair Display Project Authors | OFL-1.1 |
| poiret-one | Poiret One Project Authors | OFL-1.1 |
| rye | Sorkin Type Co | OFL-1.1 |
| sorts-mill-goudy | Barry Schwartz | OFL-1.1 |
| syncopate | Astigmatic | Apache-2.0 |
| tangerine | Toshi Omagari | OFL-1.1 |
| unifrakturcook | j. "mach" wust, Peter Wiegel | OFL-1.1 |

No other models, textures, photographs or sounds were used.
