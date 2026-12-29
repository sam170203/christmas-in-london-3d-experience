# A Christmas in London

*A little journey through the city of Christmas.*

A walk through central London on a cold, damp December evening, in the browser. Real streets, wet roads that mirror the lights,
angels over Regent Street, a red bus you can ride upstairs, carols by the tree in Trafalgar Square. No goals and no score: just wander.

Step in from the cold: ride the carousel in Leicester Square, hear the choir under the glass roof of Covent Garden, sit by the fire
in a café, cross the river on foot, or take the bus to Tower Bridge. Something is waiting for you by the river.

## Run it

You need [Node.js](https://nodejs.org) 22 or newer.

```bash
npm install
npm run dev
```

Open the address it prints (usually http://localhost:5173). It has been tested in Chromium so far, so Chrome or Edge is the safest choice. Headphones are lovely.

## Controls

| On foot | |
|---|---|
| `W A S D` or arrows | walk |
| Mouse | look around |
| `Shift` | run |
| `Space` | jump |
| `E` | do what the prompt says: sit, look, listen, buy, get in |
| `C` | first or third person |
| `M` | map |
| `P` | take a photograph (it becomes a postcard) |
| `Esc` | pause, settings |

| Driving (bus, black cab, little green car) | |
|---|---|
| `W A S D` or arrows | go, brake, steer |
| `Space` | handbrake |
| `C` | change seat or camera |
| `R` | let a driver take you round |
| `H` | bell or horn |
| `E` | get out |

On a phone or tablet, the controls appear on screen.

## Make it yours

- **The message**: edit `src/config/wish.ts`. Each string is one line on screen. `dedication` is shown first, for a name.
- **Who waits by the river**: `companion` in the same file. `'m1'` to `'m7'` are men, `'w1'` to `'w7'` women, `null` for nobody.
- **Places, cards and landmarks**: `src/config/places.ts`
- **Photo spots and views**: `src/config/viewpoints.ts`
- **Graphics presets**: `src/config/quality.ts`

## Put it online

```bash
npm run build
```

This makes a `dist` folder of plain files. Any static host will do: Vercel, Netlify, Cloudflare Pages, GitHub Pages.
The build command is `npm run build`, the output folder is `dist`, and there is no server or secret to set up.

## How it is built

React, TypeScript, Vite, Three.js with React Three Fiber, Zustand and Tailwind.

| Folder | What it does |
|---|---|
| `src/world` | the real street plan, streaming of buildings, collisions, walking routes |
| `src/render` | light, wet reflections, mist, materials |
| `src/environments` | decorations, trees, monuments, markets, screens |
| `src/vehicles` | traffic, signals, driving |
| `src/player` | walking and cameras |
| `src/systems` | crowds, weather, interactions, the frame loop |
| `src/audio` | music and the sound of the city |
| `src/ui` | title, map, settings, pause, postcards |
| `src/config` | everything you may want to edit |
| `public` | models, textures, sound and map data |
| `tools` | the scripts that made them |

Light from thousands of lamps cannot be worked out live, so it is added up beforehand into a 3D light map that every surface and person samples.
More in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

```bash
npm test            # unit tests
npm run typecheck   # types
```

## Status

Everything can be reached on foot, by bus, by cab, or from the map: Regent Street, Oxford Street, Carnaby Street, Piccadilly Circus,
Leicester Square, Chinatown, Seven Dials, Covent Garden, Trafalgar Square, the Embankment, the South Bank, the London Eye,
the view of Big Ben, and Tower Bridge.

- Tested in Chromium only, including at phone and tablet sizes. Firefox, Safari and real phones have not been tried.
- When Vercel builds the site it adds Vercel Web Analytics, which counts visits by country, device and referring site. It sets no
  cookies and does not say who anyone is. Builds made anywhere else count nothing.
- Frame rate has not been measured on a real graphics card: development used software rendering. If it feels slow, choose a lower
  quality in Settings; on Automatic it lowers itself.
- Tower Bridge stands closer than in real life, so that the walk along the river is a stroll. A driver will take you there, but the
  one-way streets do not lead back: drive back yourself, walk, or use the map.
- The first visit downloads about 35 MB; more arrives as you explore.

## Credits

Map data © OpenStreetMap contributors and Overture Maps Foundation (ODbL). Music, sound and all other sources: [public/CREDITS.md](public/CREDITS.md).
