// Everything about cost and feel that a real-phone test may change, in one place.
export const PHONE = {
  dpr: 1.5,            // highest pixel density drawn
  anisotropy: 4,       // texture sharpness at low angles
  gridStep: 2,         // use every nth terrain line
  nearTreesFull: 6000, // baked trees kept in full, closest to the photo spots first...
  nearTreesStep: 2,    // ...then every nth one...
  nearTreesGrow: 1.2,  // ...drawn this much larger to fill the gaps
  farTrees: 34000,     // most trees on the slopes further out
  farTreeStep: 18,     // metres between them
  farTreeSize: 10.5,
  buildings: 9000,     // most buildings, keeping the tall ones and those closest to the photo spots
};
export const COMPUTER = {
  dpr: 1.75, anisotropy: 8, gridStep: 1, nearTreesFull: Infinity, nearTreesStep: 1, nearTreesGrow: 1,
  farTrees: 90000, farTreeStep: 12.5, farTreeSize: 8, buildings: 40000,
};
export const LOOK = {
  blurMax: .085,       // speed blur at its strongest, as a share of the screen; 0 turns it off
  holdBlur: 3.6,       // how soft the scene goes behind a photo
  holdLight: .26,      // how much light is left behind a photo
  minLens: 30,         // degrees: behind the later photos the scene never zooms in tighter than this
  swingIn: -56.55,     // degrees: how far round the block the opening view sits from the first photo's direction
  swingOut: 50.09,     // the same for the closing view and the last photo
  spin: 1.3,           // degrees a second the overview turns
  warmSun: [1.163, 1.131, 1.039],   // light on trees and buildings against the light baked into the ground
  warmShade: [.933, .758, .633],
  relief: 1.7,         // height exaggeration in the overview
  reliefCity: 1.25,    // the same where there are buildings, which look wrong stretched
};
export const SLOW = {
  frame: .042,         // seconds: a frame longer than this is slow (30 a second is fine, phones saving power run at that)
  patience: 45,        // slow frames in a row before quality drops
  dprStep: .75, dprFloor: .8, // each drop, and where the scene gives up and the still version takes over
};
export const isPhone = () => matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 700;
