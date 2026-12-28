// The four skies. Colors are display values, except the light on trees and buildings (sun, ambient), which is linear.
// "golden" is the Cave Run pilot's evening. Ground pictures arrive with their light already baked in.
export const SKIES = {
  day: {
    low: [.82, .88, .93], mid: [.53, .72, .91], high: [.17, .42, .77], glow: [1, .98, .93], glowAmount: .35, tint: [.90, .95, 1], hazeKm: 14,
    cloud: [.97, .98, 1], clouds: .34, stars: 0,
    sun: [2.5, 2.35, 2.1], ambient: [.48, .55, .66], leaf: [1, 1, .92],
    deep: [.035, .12, .20], deep2: [.05, .18, .29], bank: [.10, .13, .10], shallow: [.16, .20, .19], glint: [1, .96, .88], windows: 0,
  },
  golden: {
    low: [.80, .84, .88], mid: [.50, .68, .90], high: [.17, .43, .80], glow: [1, .86, .68], glowAmount: .75, tint: [.80, .88, .98], hazeKm: 9.5,
    cloud: [.93, .92, .93], clouds: .28, stars: 0,
    sun: [5, 3.6, 2.1], ambient: [.336, .36, .456], leaf: [1.06, .96, .80],
    deep: [.035, .10, .19], deep2: [.05, .15, .27], bank: [.15, .11, .07], shallow: [.13, .15, .15], glint: [1, .78, .5], windows: 0,
  },
  dusk: {
    low: [.72, .52, .47], mid: [.40, .38, .54], high: [.11, .15, .31], glow: [1, .56, .31], glowAmount: .85, tint: [.72, .72, .86], hazeKm: 9,
    cloud: [.86, .52, .48], clouds: .40, stars: .15,
    sun: [1.1, .50, .30], ambient: [.26, .26, .38], leaf: [.95, .90, .95],
    deep: [.03, .06, .13], deep2: [.05, .09, .18], bank: [.06, .05, .07], shallow: [.09, .09, .12], glint: [1, .58, .34], windows: .38,
  },
  night: {
    low: [.135, .130, .165], mid: [.050, .064, .115], high: [.014, .020, .048], glow: [.26, .20, .17], glowAmount: .40, tint: [.62, .66, .85], hazeKm: 11,
    cloud: [.12, .12, .16], clouds: .25, stars: .85,
    sun: [.05, .06, .09], ambient: [.050, .060, .100], leaf: [.90, .95, 1],
    deep: [.008, .014, .030], deep2: [.012, .022, .044], bank: [.012, .013, .018], shallow: [.025, .028, .038], glint: [.55, .60, .75], windows: .60,
  },
};
