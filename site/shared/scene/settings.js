// Everything about cost and feel that a real-phone test may change, in one place.
export const PHONE = {
  dpr: 1.5,            // highest pixel density drawn
  quick: 1,            // the share of that kept while the camera moves fast; a picture that stands still is always drawn in full
  anisotropy: 4,       // texture sharpness at low angles
  hd: false,           // the 4096 px ground pictures
  gridStep: 2,         // use every nth terrain line
  farStep: 2,          // and of the land beyond the block
  trees: 26000,        // baked trees, most important first
  farTrees: 22000,     // most trees filled in on the slopes further out
  farTreeStep: 20,     // metres between them
  farTreeSize: 17,     // how tall
  buildings: 5000,     // blocks, most visible first
  roofGear: 1200,      // boxes on flat roofs, in places with a rich part
  grass: 5000,         // tufts of grass around each photo spot, in places with a rich part
  hero: 0,             // whole trees with leaves around each photo spot, the same
  crown: 0,            // how many of the leaves of such a tree
  nooks: false,        // soft shade where things touch, in places with a rich part
  shadow: 1024,        // shadow map size
  clouds: 3072,        // width of the cloud picture, painted once a place
  mirror: { scale: 1 / 3, step: 4, buildings: .25, trees: 0 }, // the reflection in water: its size, how coarse its land is, what share of the buildings and trees it shows
};
export const COMPUTER = {
  dpr: 1.75, quick: .8, anisotropy: 8, hd: true, gridStep: 1, farStep: 1, trees: 60000, farTrees: 40000, farTreeStep: 13, farTreeSize: 15, buildings: 13000, roofGear: 9000, grass: 16000, hero: 16, crown: .42, nooks: true,
  shadow: 2048, clouds: 4096, mirror: { scale: 1 / 2, step: 4, buildings: .3, trees: .35 },
};
export const LOOK = {
  blurMax: .03,        // speed blur at its strongest, as a share of the screen; 0 turns it off
  blurFrom: 12, blurFull: 50, // the speeds where it starts and is strongest, in camera heights a second: a normal scroll stays under 12, a flick passes 50
  holdBlur: 3.6,       // how soft the scene goes behind a photo
  holdLight: .26,      // how much light is left behind a photo
  minLens: 30,         // degrees: behind the later photos the scene never zooms in tighter than this
  turnRise: 14, turnLens: .42, // in a wide turn between two photos: metres the camera rises, and how far its lens opens on top of its own (the tangent of half the angle)
  swingIn: -56.55,     // degrees: how far round the block the opening view sits from the first photo's direction
  swingOut: 50.09,     // the same for the closing view and the last photo
  spin: 1.3,           // degrees a second the overview turns
  warmSun: [1.163, 1.131, 1.039],   // light on trees and buildings against the light baked into the ground
  warmShade: [.933, .758, .633],
  mirrorBelow: [110, 150], // metres over the water: the real reflection fades to plain sky between these
  heroReach: 48,       // metres around a photo spot where trees are whole instead of flat pictures
  grassReach: 46,      // and where grass has blades
  detail: [120, 650],  // metres: ground materials are full up to the first and gone by the second
  glow: .55,           // the soft light around lit windows and sun glints
  relief: 1.7,         // height exaggeration in the overview
  reliefCity: 1.25,    // the same where there are buildings, which look wrong stretched
};
export const SLOW = {
  frame: .042,         // seconds: a frame longer than this is slow (30 a second is fine, phones saving power run at that)
  patience: 45,        // slow frames in a row before something is given up: the glow, the reflection, the filled-in trees, then sharpness
  late: .022, cost: 14, // a frame later than this counts too, twice, when drawing it took the graphics card longer than `cost` milliseconds
  first: 18, tries: 24, // before a place is shown it is drawn up to this many times out of sight, giving things up until a picture takes less than `first` milliseconds
  hopeless: 200,       // and when it takes longer than this, giving things up would not save it
  heavy: 11, heat: 12, quick: .6, // on a computer, moving pictures that cost more than `heavy` milliseconds for `heat` seconds in all go down to this share of the sharpness, before the fans start
  dprStep: .75, dprFloor: .8, // each drop, and where the scene gives up and the still version takes over
};
/** How often a picture is drawn, so that a laptop stays cool. Nothing is drawn while nothing moves. */
export const PACE = {
  moving: 10,          // milliseconds that must pass between two pictures: 60 a second on a 60 or 120 Hz screen, never less than the screen shows at 90 Hz
  idle: 28,            // the same while only the overview turns: 30 a second
  spin: 20,            // seconds the overview turns after the last scroll, then it comes to rest
  quickFrom: 1.5,      // the speed from which a moving picture is drawn with less sharpness, in camera heights a second, see `quick`
};
export const isPhone = () => matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 700;
