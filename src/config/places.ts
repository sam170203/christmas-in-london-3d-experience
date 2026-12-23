/** Everything the guide knows: districts, landmarks, and where they are (metres, origin = Eros; x east, z south). */
export type MusicMood = 'street' | 'market' | 'square' | 'river' | 'bridge'
export interface Place { id: string; name: string; title: string; body: string; x: number; z: number; r: number; mood: MusicMood; /** arrival point for journeys: x, z, heading in degrees */ arrive: [number, number, number]; map?: 'major' | 'minor' }
export const PLACES: Place[] = [
  { id: 'regent', name: 'Regent Street', title: 'Welcome to Regent Street', body: 'Angels of light have watched over this street every winter since the first lights were hung here in 1954. The great curve was laid out by John Nash, two centuries ago.', x: -340, z: -210, r: 170, mood: 'street', arrive: [-306, -152, -22], map: 'major' },
  { id: 'oxford', name: 'Oxford Street', title: 'Welcome to Oxford Street', body: 'Two kilometres of shop windows under a sky of falling stars. In December, everyone in London seems to be here, carrying something wrapped.', x: -330, z: -600, r: 230, mood: 'street', arrive: [-470, -585, 82], map: 'major' },
  { id: 'carnaby', name: 'Carnaby Street', title: 'Carnaby Street', body: 'A narrow lane with a loud heart. Swinging London was born here; every Christmas it still dresses up in colour.', x: -284, z: -346, r: 95, mood: 'street', arrive: [-248, -291, -38], map: 'minor' },
  { id: 'piccadilly', name: 'Piccadilly Circus', title: 'Welcome to Piccadilly Circus', body: 'Where the great streets meet. People have arranged to find each other beneath the winged archer since 1893.', x: 0, z: 0, r: 75, mood: 'street', arrive: [-14, 24, 20], map: 'major' },
  { id: 'leicester', name: 'Leicester Square', title: 'Welcome to Leicester Square', body: 'Wooden stalls, cinnamon in the air, and film premieres next door. The Christmas market fills the garden until the New Year.', x: 320, z: -38, r: 85, mood: 'market', arrive: [300.5, 7, 8], map: 'major' },
  { id: 'chinatown', name: 'Chinatown', title: 'Chinatown', body: 'Red lanterns all year round. Steam on the windows, roast duck behind them.', x: 246, z: -190, r: 72, mood: 'street', arrive: [294, -219, -62], map: 'minor' },
  { id: 'sevendials', name: 'Seven Dials', title: 'Seven Dials', body: 'Seven narrow streets meet at a sundial with only six faces. The seventh, they say, is the column itself.', x: 527, z: -417, r: 60, mood: 'street', arrive: [545, -395, -40], map: 'minor' },
  { id: 'covent', name: 'Covent Garden', title: 'Welcome to Covent Garden', body: "One of London's most beloved Christmas destinations. Every winter, the market transforms into a festive spectacle of lights, decorations and seasonal celebrations.", x: 825, z: -212, r: 95, mood: 'market', arrive: [799, -163, -20], map: 'major' },
  { id: 'trafalgar', name: 'Trafalgar Square', title: 'Welcome to Trafalgar Square', body: 'The spruce is a gift. Oslo has sent one every year since 1947, to say thank you. It is hung the Norwegian way, with straight strings of white light.', x: 462, z: 220, r: 95, mood: 'square', arrive: [425, 258, 32], map: 'major' },
  { id: 'embankment', name: 'Victoria Embankment', title: 'Victoria Embankment', body: 'Dolphins curl around the lamp posts, and the whole of the South Bank glows across the water.', x: 850, z: 330, r: 160, mood: 'river', arrive: [868, 348, 140], map: 'minor' },
  { id: 'southbank', name: 'South Bank', title: 'Welcome to the South Bank', body: 'The best walk in London: wooden chalets, hot chocolate, second-hand books under a bridge, and the river beside you all the way.', x: 1130, z: 560, r: 230, mood: 'river', arrive: [1118, 560, -150], map: 'major' },
  { id: 'eye', name: 'London Eye', title: 'The London Eye', body: 'One slow turn takes half an hour. On a clear evening you can see forty kilometres of lights.', x: 1040, z: 745, r: 95, mood: 'river', arrive: [1072, 690, -160], map: 'major' },
  { id: 'towerbridge', name: 'Tower Bridge', title: 'Welcome to Tower Bridge', body: 'Finished in 1894, and still the one everyone pictures. It opens for ships some eight hundred times a year; the ships have right of way.', x: 2162, z: 215, r: 220, mood: 'bridge', arrive: [2030, 322, 50], map: 'major' },
]
/** Small landmarks with a line or two of story, found by walking up to them. */
export interface Landmark { id: string; name: string; body: string; x: number; z: number; r: number }
export const LANDMARKS: Landmark[] = [
  { id: 'eros', name: 'Eros', body: 'He is really Anteros, the god of love returned. London decided long ago that it preferred his brother.', x: 0, z: 0, r: 11 },
  { id: 'nelson', name: "Nelson's Column", body: 'Fifty-two metres of granite. The four bronze lions were cast by Landseer; children have climbed them ever since.', x: 469, z: 255, r: 20 },
  { id: 'gallery', name: 'The National Gallery', body: 'Two thousand paintings behind that portico, and it costs nothing to come in out of the cold and look at them.', x: 443, z: 176, r: 26 },
  { id: 'stmartin', name: 'St Martin-in-the-Fields', body: 'When it was built, these really were fields. On December evenings there are carols by candlelight.', x: 526, z: 142, r: 20 },
  { id: 'market', name: 'The Market Building', body: 'Flowers and fruit were sold here for three hundred years. Now it is chocolate, soap, and someone singing Puccini downstairs.', x: 802, z: -205, r: 14 },
  { id: 'stpaul', name: "The Actors' Church", body: "St Paul's, Covent Garden. The first Punch and Judy show anyone wrote down was performed under this portico in 1662.", x: 789, z: -178, r: 10 },
  { id: 'liberty', name: 'Liberty', body: 'The timbers came from two old warships. Inside, everything smells of scarves.', x: -329, z: -417, r: 24 },
  { id: 'bigben', name: 'Elizabeth Tower', body: 'Big Ben is the bell, not the tower. If you hear it across the water, you are allowed one wish.', x: 1040, z: 868, r: 30 },
]
export const placeAt = (x: number, z: number): Place | null => { let b: Place | null = null, m = 1; for (const p of PLACES) { const d = Math.hypot(x - p.x, z - p.z) / p.r; if (d < m) { m = d; b = p } } return b }
