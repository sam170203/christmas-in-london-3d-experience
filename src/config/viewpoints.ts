/** Places to stop. `photo` turns the camera round and makes a postcard; `gaze` drifts across the view. Metres: x east, y up, z south. */
type V = [number, number, number]
export type Viewpoint = { id: string; x: number; z: number; r?: number; text: string } & ({ kind: 'photo'; view: V } | { kind: 'gaze'; from: V; to: V; look: V; lookTo?: V; fov?: number; seconds?: number })
export const VIEWPOINTS: Viewpoint[] = [
  { id: 'angels', kind: 'photo', x: -309.5, z: -160.5, text: 'Take a photo with the angels', view: [-346, 13, -236] },
  { id: 'angels2', kind: 'photo', x: -262, z: -58, text: 'Take a photo with the angels', view: [-296, 13, -132] },
  { id: 'lights', kind: 'photo', x: 14, z: 5, text: 'Take a photo with the lights', view: [8, 14, -21] },
  { id: 'trafalgartree', kind: 'photo', x: 462, z: 243, text: 'Take a photo with the tree', view: [456, 11, 221] },
  { id: 'coventtree', kind: 'photo', x: 779, z: -181, text: 'Take a photo with the tree', view: [788, 8, -193] },
  { id: 'leicestertree', kind: 'photo', x: 311, z: -52, text: 'Take a photo with the tree', view: [318, 6, -66] },
  { id: 'eye', kind: 'photo', x: 1066, z: 668, text: 'Take a photo with the wheel', view: [1040, 66, 745] },
  { id: 'bigben', kind: 'gaze', x: 1033.6, z: 868, r: 3.5, text: 'Look across at Big Ben', from: [1033.2, 1.75, 866.5], to: [1031.6, 1.8, 873.5], look: [716, 40, 1110], lookTo: [702, 48, 1052], fov: 24, seconds: 24 },
  // on the footbridge, 6.6 m over the water
  { id: 'footbridge', kind: 'gaze', x: 969.4, z: 441.8, r: 3, text: 'Look upriver to Big Ben', from: [968.4, 8.2, 442.3], to: [971.6, 8.25, 443.9], look: [712, 48, 1100], lookTo: [722, 46, 1060], fov: 26, seconds: 24 },
  { id: 'footbridge_eye', kind: 'photo', x: 1024.4, z: 469.6, text: 'Take a photo above the river', view: [1040, 66, 745] },
  { id: 'footbridge_city', kind: 'gaze', x: 1002, z: 402.4, r: 3, text: "Look downriver to St Paul's", from: [1002.4, 8.25, 401.6], to: [1005.4, 8.2, 403.1], look: [2521.3, 60, -415.6], lookTo: [2540, 64, -330], fov: 15, seconds: 24 },
  { id: 'towerbridge', kind: 'photo', x: 2047, z: 316, text: 'Take a photo with Tower Bridge', view: [2150, 30, 222] },
  { id: 'river', kind: 'gaze', x: 2022, z: 307, r: 4, text: 'Look across the river', from: [2019.5, 1.8, 306.5], to: [2024.6, 1.7, 304.9], look: [2130, 16, 216], lookTo: [2162, 24, 226], fov: 44, seconds: 26 },
]
