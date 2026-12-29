// The five skies. Colors are display values, except the light on trees and buildings (sun, ambient), which is linear.
// Ground pictures arrive with their light already baked in. land, when given: a grade over the ground picture. clouds: how much of the sky the heaped ones fill, thin: the same for the high streaks.
export const SKIES = {
  day: {
    low: [.80, .87, .93], mid: [.50, .70, .91], high: [.15, .38, .74], glow: [1, .98, .93], glowAmount: .35, tint: [.90, .95, 1], hazeKm: 14,
    clouds: .46, thin: .35, cloudLit: [1, .995, .98], cloudDark: [.64, .71, .81], stars: 0,
    sun: [2.5, 2.35, 2.1], ambient: [.48, .55, .66], leaf: [1, 1, .92],
    deep: [.035, .12, .20], deep2: [.05, .18, .29], bank: [.10, .13, .10], shallow: [.20, .33, .34], glint: [1, .96, .88], windows: 0,
  },
  golden: {
    low: [.86, .80, .74], mid: [.52, .67, .86], high: [.16, .38, .72], glow: [1, .82, .56], glowAmount: .85, tint: [.86, .88, .94], hazeKm: 9.5,
    clouds: .40, thin: .55, cloudLit: [1, .90, .74], cloudDark: [.52, .52, .62], stars: 0,
    sun: [5, 3.6, 2.1], ambient: [.336, .36, .456], leaf: [1.06, .96, .80],
    deep: [.03, .085, .15], deep2: [.045, .13, .21], bank: [.15, .11, .07], shallow: [.17, .18, .15], glint: [1, .78, .5], windows: .04,
  },
  dusk: {
    low: [.80, .50, .40], mid: [.42, .37, .54], high: [.10, .14, .31], glow: [1, .54, .27], glowAmount: .9, tint: [.72, .72, .86], hazeKm: 9,
    clouds: .38, thin: .60, cloudLit: [.93, .59, .49], cloudDark: [.31, .27, .39], stars: .15,
    land: [1.16, .97, .90], sun: [1.1, .50, .30], ambient: [.26, .26, .38], leaf: [.95, .90, .95],
    deep: [.03, .06, .13], deep2: [.05, .09, .18], bank: [.06, .05, .07], shallow: [.09, .09, .12], glint: [1, .58, .34], windows: .38,
  },
  night: {
    low: [.135, .130, .165], mid: [.050, .064, .115], high: [.014, .020, .048], glow: [.26, .20, .17], glowAmount: .40, tint: [.62, .66, .85], hazeKm: 11,
    clouds: .30, thin: .20, cloudLit: [.13, .125, .15], cloudDark: [.045, .05, .08], stars: .85,
    sun: [.05, .06, .09], ambient: [.050, .060, .100], leaf: [.90, .95, 1],
    deep: [.008, .014, .030], deep2: [.012, .022, .044], bank: [.012, .013, .018], shallow: [.025, .028, .038], glint: [.55, .60, .75], windows: .60,
  },
  overcast: {
    low: [.80, .82, .84], mid: [.66, .69, .73], high: [.50, .54, .60], glow: [.90, .90, .89], glowAmount: .25, tint: [.94, .96, 1], hazeKm: 8,
    clouds: .92, thin: 0, cloudLit: [.86, .87, .88], cloudDark: [.54, .57, .62], stars: 0,
    sun: [.55, .55, .54], ambient: [.80, .85, .92], leaf: [1, 1, .96],
    deep: [.07, .11, .14], deep2: [.10, .15, .18], bank: [.10, .11, .10], shallow: [.20, .23, .22], glint: [.8, .82, .85], windows: .05,
  },
};
