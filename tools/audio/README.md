# Sound

Everything heard in the experience is made by the scripts in this folder and written to `public/audio` (mp3 + `manifest.json`).
`src/audio` plays it. No recording of a song is used: the music is arranged and performed here, note by note, from carols in the public domain.

## Rebuild

```sh
export AUDIO_WORK=/some/scratch/dir      # downloads, caches and full-quality WAVs live here, never in the repository
sh setup.sh                              # tools and source recordings, about 6 GB
sh build.sh                              # render, encode, check
```

One thing at a time: `$AUDIO_WORK/venv/bin/python music/jazz.py kings`, then `encode.py` (encodes only what changed) and `qc.py`.

| Script | Makes |
|---|---|
| `music/jazz.py`, `peaceful.py`, `orchestral.py` | the three programmes, four pieces each |
| `music/wish.py` | Silent Night for the finale |
| `music/street.py` | street musicians and the carol choir (mono, dry) |
| `ambience.py`, `walla.py` | the eight ambience beds; the small voices in the crowds |
| `voices.py` | remarks of passers-by, each one checked with speech recognition (`SKIP` lists the ones that failed) |
| `oneshots.py`, `bells.py` | footsteps, bells, doors, cups, camera, interface, chestnut brazier |
| `vehicles.py` | engine and tyre loops |
| `encode.py` | mp3 files and `manifest.json`; titles, levels and loop rules are set here |
| `qc.py` | decodes the shipped files: loudness, clipping, holes, loop seams |
| `check_scores.py` | compares melodies with the source tunes and lists semitone clashes |
| `lib/` | sampler, players, mixing, mastering, choir, score notation, chord theory |

`carols.json` holds the four-part settings; `make_carols.py` made it from the LilyPond files named below.

## Files and manifest

mp3 at 44.1 kHz, because every browser decodes it (AAC is missing from some Chromium and Linux Firefox builds).
Music is stereo VBR at about 130 kbit/s and -16 LUFS; beds are stereo 96k; musicians, engines, voices and one-shots are mono 64-96k.

```jsonc
{
  "music":   { "jazz": [{ "id", "file", "title", "composer", "seconds", "lufs" }], "peaceful": [], "orchestral": [] },
  "wish":    { /* one track */ },
  "loops":   { "amb_city": { "file", "seconds", "channels", "gain", "loop": { "mode": "overlap", "overlap": 3, "curve": "power" }, "musical"? } },
  "shots":   { "step_stone": { "files": ["shots/step_stone_1.mp3"], "gain" } },
  "voices":  [{ "file", "seconds", "text", "gain" }],
  "engines": { "bus": { "idle", "drive", "idleRate": [min, max], "driveRate": [min, max], "gain" } }
}
```

Loop modes: `overlap` folds the last seconds over the start when the file is loaded; `periodic` loops between two exact times;
`repeat` plays a performance to its end, rests for a random time within `gap`, and plays again.

## Using it

```ts
import { audio } from '@/audio'
await audio.unlock()                                   // first click or key press
audio.setProgramme('jazz')                             // 'peaceful' | 'orchestral' | 'none'
audio.addEmitter({ id: 'choir', sound: 'carol_choir', x, y, z, radius: 40 })
audio.play('camera'); audio.play('bus_bell', { x, y, z })
audio.update(dt, listener, state)                      // every frame
```

Emitter sounds: `carol_choir` `busker_violin` `busker_sax` `carousel_organ` `handbells` `brass_band` `chestnuts` (any other loop id works too).
One-shots: `bus_bell` `taxi_horn` `car_door` `brake_squeal` `air_hiss` `shop_bell` `boat_horn` `applause` `church_bells` `clock_quarter` `clock_hour`
`cup_clink` `camera` `ui_tick` `ui_paper` `ui_open` `ui_close` `discover` `sleigh_bells` `step_stone` `step_cobble` `step_wood`.
Footsteps, passers-by, distant bells, doors and brakes are triggered by the engine itself. A missing file is silent and never throws.

## Music

All composers died more than 70 years ago and all melodies were published before 1929. The arrangements are original.

| Programme | Piece | Origin |
|---|---|---|
| Jazz | Jingle Bells | James Pierpont, 1857 |
| | God Rest You Merry, Gentlemen | English traditional |
| | We Three Kings | John Henry Hopkins Jr., 1857 |
| | O Christmas Tree | German traditional |
| Peaceful | In the Bleak Midwinter | Gustav Holst, 1906 |
| | Coventry Carol | English, 16th century |
| | O Holy Night | Adolphe Adam, 1847 |
| | Greensleeves | English, 16th century |
| Orchestral | Carol of the Bells | Mykola Leontovych, 1916 (instrumental; the later English words are not used) |
| | O Come, All Ye Faithful | attributed to John Francis Wade, 18th century |
| | Hark! The Herald Angels Sing | Felix Mendelssohn, 1840 |
| | The Holly and the Ivy | English traditional |
| Finale | Silent Night | Franz Xaver Gruber, 1818 |
| Street | Silent Night (choir; words J. F. Young, 1859), The First Nowell (violin), Greensleeves (saxophone), We Wish You a Merry Christmas (fairground organ), Joy to the World (handbells), Good King Wenceslas (brass) | public domain |

## Sources and licences

**Credit is required for three of these** (put it on the credits screen):
Salamander Grand Piano by Alexander Holm, CC BY 3.0 · VCTK corpus by Yamagishi, Veaux and MacDonald (University of Edinburgh), CC BY 4.0 ·
MuseScore_General by S. Christian Collins and Fluid (R3) by Frank Wen, MIT.

### Instruments

| Source | Author | Licence | Used for |
|---|---|---|---|
| [VCSL](https://github.com/sgossner/VCSL) | Versilian Studios, Sam Gossner and contributors | CC0 1.0 | harp, vibraphone, glockenspiel, tubular bells, fairground organ, percussion, sleigh bells |
| [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) | Versilian Studios, Sam Gossner, Simon Dalzell | CC0 1.0 | strings, woodwind, brass |
| [Meatbass](https://github.com/sfzinstruments/karoryfer.meatbass), [Weresax](https://github.com/sfzinstruments/karoryfer.weresax), [Swirly Drums](https://github.com/sfzinstruments/karoryfer.swirly-drums) | Karoryfer Samples | CC0 1.0 | upright bass, alto saxophone, brushed kit |
| [Salamander Grand Piano](https://github.com/sfzinstruments/SalamanderGrandPiano) | Alexander Holm | CC BY 3.0 | every piano, felted by filtering in the peaceful pieces |
| MuseScore_General (Debian package `musescore-general-soundfont`) | S. Christian Collins; Fluid (R3) by Frank Wen, mono version Michael Cowgill | MIT | celesta |

Music box, handbells and tower bells are synthesised here.

### Voices

| Source | Author | Licence | Used for |
|---|---|---|---|
| [Kokoro-82M](https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models) (`kokoro-multi-lang-v1_0`, British voices) | hexgrad | Apache 2.0 | passers-by |
| Piper `en_GB-vctk-medium`, trained on the [VCTK corpus](https://datashare.ed.ac.uk/handle/10283/3443) | Piper: Michael Hansen; corpus: J. Yamagishi, C. Veaux, K. MacDonald | corpus CC BY 4.0 | crowd murmur, carol choir |
| Whisper base.en | OpenAI | MIT | checking only, nothing shipped |

No real person is imitated: the voices are generic readers.

### Notes

| Source | Author | Licence | Used for |
|---|---|---|---|
| [christmas-carols](https://github.com/bbloomf/christmas-carols) | Benjamin Bloomfield | dedicated to the public domain (LICENSE.md) | four-part settings in `carols.json` |

### Field recordings

Taken from three public repositories that record the origin and licence of each clip. The licences below are the ones stated there;
the original pages were not opened again from the build machine.

From [civitas](https://github.com/reneodlt/civitas) (`packages/client/src/audio/CREDITS.md`), originals on Freesound, all **CC0 1.0**:

| Freesound | Title | Author | Used in |
|---|---|---|---|
| [110309](https://freesound.org/s/110309/) | Traffic medium city dry road xy 120 degrees recording.wav | [nickpursehouse](https://freesound.org/people/nickpursehouse/) | city, street, river, snow |
| [451734](https://freesound.org/s/451734/) | Shopping Street Ambience | [florianreichelt](https://freesound.org/people/florianreichelt/) | city, crowd, market |
| [482990](https://freesound.org/s/482990/) | People talking at cafe ambience | [priesjensen](https://freesound.org/people/priesjensen/) | market, café |
| [256626](https://freesound.org/s/256626/) | EustonStation_ST.wav | [habbis92](https://freesound.org/people/habbis92/) | city |
| [376456](https://freesound.org/s/376456/) | Pub in Cambridge | [domasmo](https://freesound.org/people/domasmo/) | crowd, market, café |
| [260123](https://freesound.org/s/260123/) | Indoor adult murmur, large group.wav | [SpliceSound](https://freesound.org/people/SpliceSound/) | crowd, café |
| [190894](https://freesound.org/s/190894/) | children1.mp3 | [yacou](https://freesound.org/people/yacou/) | crowd |
| [528067](https://freesound.org/s/528067/) | Water lapping on lake Pukaki,South Island,New Zealand.mp3 | [laughatlantic](https://freesound.org/people/laughatlantic/) | river |
| [233465](https://freesound.org/s/233465/) | Car by Med Smart Car DonFX.wav | [Donmann](https://freesound.org/people/Donmann/) | city, street |
| [176215](https://freesound.org/s/176215/) | TRANSPORTATION CAR PASS BY 01.wav | [sengjinn](https://freesound.org/people/sengjinn/) | city, street |
| [128124](https://freesound.org/s/128124/) | Car_passing_by.wav | [Framefive](https://freesound.org/people/Framefive/) | city, street |
| [657457](https://freesound.org/s/657457/) | PassingBus1.wav | [PetKos](https://freesound.org/people/PetKos/) | city, street |
| [771307](https://freesound.org/s/771307/) | Bus_4 | [nhandnguyen](https://freesound.org/people/nhandnguyen/) | street |
| [264864](https://freesound.org/s/264864/) | Marine diesel engine | [AugustSandberg](https://freesound.org/people/AugustSandberg/) | bus and taxi engines |
| [131934](https://freesound.org/s/131934/) | Slips air release v1 | [mcpable](https://freesound.org/people/mcpable/) | air brakes |
| [379372](https://freesound.org/s/379372/) | bus_door_opening.wav | [13FPanska_Sychra_Petr](https://freesound.org/people/13FPanska_Sychra_Petr/) | bus doors |
| [611111](https://freesound.org/s/611111/) | bell ding 3.wav | [5ro4](https://freesound.org/people/5ro4/) | bus bell |
| [164627](https://freesound.org/s/164627/) | Car_horn_long.wav | [deleted_user_2104797](https://freesound.org/people/deleted_user_2104797/) | taxi horn |
| [556710](https://freesound.org/s/556710/) | Shop Bell | [NachtmahrTV](https://freesound.org/people/NachtmahrTV/) | shop bell |
| [261846](https://freesound.org/s/261846/) | Staten Island Ferry Horn.mp3 | [nathanvladimirovich](https://freesound.org/people/nathanvladimirovich/) | boat horn |
| [277020](https://freesound.org/s/277020/) | Applause 3.WAV | [Sandermotions](https://freesound.org/people/Sandermotions/) | applause |
| [554653](https://freesound.org/s/554653/) | bec bells pealing cropped.wav | [HMTSCCSound](https://freesound.org/people/HMTSCCSound/) | church bells |
| [80289](https://freesound.org/s/80289/) | Hourlychimebeg.mp3 | [hyderpotter](https://freesound.org/people/hyderpotter/) | quarter chime |
| [520684](https://freesound.org/s/520684/) | Contarex camera shutter.wav | [Tonik1105](https://freesound.org/people/Tonik1105/) | camera |

From [card-crafter](https://github.com/pegross/card-crafter) (`demos/audio_source_library/README.md`), all **CC0 1.0**:

| Pack | Author | Used in |
|---|---|---|
| [Impact Sounds](https://kenney.nl/assets/impact-sounds), [RPG Audio](https://kenney.nl/assets/rpg-audio) | Kenney | footsteps, car door, coins, pans, interface |
| [100 CC0 SFX #2](https://opengameart.org/content/100-cc0-sfx-2) | rubberduck | wet, gritty and wooden steps |
| [202 More Sound Effects](https://opengameart.org/content/202-more-sound-effects) | OwlishMedia | cups, camera, paper, coins |

From [Blanket](https://github.com/rafaelmardojai/blanket) (`SOUNDS_LICENSING.md`):

| Sound | Author | Licence | Used in |
|---|---|---|---|
| [Boat](https://freesound.org/people/Falcet/sounds/439365/) | Falcet | CC0 | river |
| [Wind](https://freesound.org/people/felix.blume/sounds/217506/) | felix.blume | CC0 | wind |
| [Fireplace](https://soundbible.com/1543-Fireplace.html) | ezwa | public domain | chestnut brazier, market |
