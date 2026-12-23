# A Christmas in London

*A little journey through the city of Christmas.*

A walk through central London on a cold, damp December evening, in the browser. Real streets, wet roads that mirror the lights,
angels over Regent Street, a red bus you can ride upstairs, carols by the tree in Trafalgar Square. No goals and no score: just wander.

> **Work in progress.** What is in place and what is still to come is listed under [Status](#status).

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

- **The message**: edit `src/config/wish.ts`. Each string is one line on screen.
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

In place: the street plan, Regent Street and its angels, walking, crowds, traffic, driving and riding, weather, music and sound,
title, pause, interactive map, postcards, National Gallery, Nelson's Column, Eros, St Martin-in-the-Fields.

Not yet measured: frame rate on real graphics hardware (development so far used software rendering).

Still to come: market stalls, detailed shop windows, a café interior, Tower Bridge, the London Eye, Covent Garden market building,
more kinds of car, and a final polish of light and speed.

## Credits

Map data © OpenStreetMap contributors and Overture Maps Foundation (ODbL). Music, sound and all other sources: [public/CREDITS.md](public/CREDITS.md).
