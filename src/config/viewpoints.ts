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
  { id: 'towerbridge', kind: 'photo', x: 2047, z: 316, text: 'Take a photo with Tower Bridge', view: [2150, 30, 222] },
  { id: 'river', kind: 'gaze', x: 2022, z: 307, r: 4, text: 'Look across the river', from: [2019.5, 1.8, 306.5], to: [2024.6, 1.7, 304.9], look: [2130, 16, 216], lookTo: [2162, 24, 226], fov: 44, seconds: 26 },
]
