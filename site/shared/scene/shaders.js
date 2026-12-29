// Every surface in the scene. Shared: sky, haze, tone. Colors that change with the time of day arrive from skies.js as uniforms.
// Colors leave the shaders as display values. On a half-float target lit windows and glints may go over 1, which is what the glow is made of.
export const U = .01; // 1 scene unit = 100 m
export const COMMON = /* glsl */`
  precision highp float; precision highp sampler2DShadow; precision highp sampler2DArray;
  uniform vec3 uSun, uLight, uLow, uMid, uHigh, uGlow, uTint, uSunC, uAmbC, uCloudLit, uCloudDark; uniform float uSky, uGlowAmount, uHazeM, uSize, uStars; uniform sampler2D uNoise, uCloudMap, uEnv;
  uniform sampler2DShadow uShadeNear, uShadeAll; uniform mat4 uToNear, uToAll; uniform vec2 uShadeOn;
  vec3 skyAt(vec3 d) {
    float y = max(d.y, 0.);
    vec3 c = mix(uLow, uMid, smoothstep(0., .16, y));
    c = mix(c, uHigh, smoothstep(.10, .62, y));
    vec2 a = normalize(d.xz + 1e-5), s = normalize(uSun.xz + 1e-5);
    float toward = max(dot(a, s), 0.);
    return mix(c, uGlow, pow(toward, 3.) * exp(-y * 5.) * uGlowAmount);
  }
  vec2 onMap(vec3 d) { return vec2(atan(d.x, d.z) / 6.2831853 + .5, sqrt(clamp(asin(clamp(d.y, 0., 1.)) / 1.5707963, 0., 1.))); }
  /** The sky with its clouds. soft: how blurred, in steps of the cloud picture. */
  vec3 cloudy(vec3 d, float soft) {
    vec3 c = skyAt(d); if (d.y <= 0.) return c;
    vec3 k = textureLod(uCloudMap, onMap(d), soft).rgb; vec3 s = normalize(uSun + vec3(0., 1e-4, 0.)); float near = max(dot(d, s), 0.);
    vec3 lit = mix(uCloudDark, uCloudLit, k.g) + uGlow * uGlowAmount * k.b * pow(near, 6.) * .3;      // thin edges shine toward the sun
    return mix(c, mix(lit, c, .55 * smoothstep(.10, .0, d.y)), k.r * smoothstep(.0, .035, d.y));
  }
  vec3 room(vec3 d) { float g = exp(-abs(d.y + .52) * 3.2); return mix(vec3(.034, .042, .056), vec3(.135, .112, .092), g); }  // dark gallery light around the block
  vec3 haze(vec3 c, vec3 rel) { float m = length(rel) * 100.; vec3 d = normalize(rel); return mix(c, skyAt(vec3(d.x, .05, d.z)) * uTint, uSky * (1. - exp(-m / uHazeM)) * .80); }
  vec3 tone(vec3 c) { c = c / (1. + c * .28); return pow(clamp(c, 0., 1.), vec3(1. / 2.2)); }
  vec3 straight(vec3 c) { return c * c * (.2 + .8 * c); }
  /** What a surface sees in the direction d, in linear light. rough 0 is a mirror, 1 a matte wall. */
  vec3 around(vec3 d, float rough) { return straight(textureLod(uEnv, vec2(atan(d.x, d.z) / 6.2831853 + .5, asin(clamp(d.y, -1., 1.)) / 3.1415927 + .5), rough * 6.).rgb); }
  float lookup(sampler2DShadow map, vec3 p, float px) { vec2 e = vec2(px, -px) * .7; return (texture(map, p + vec3(e.xx, 0.)) + texture(map, p + vec3(e.xy, 0.)) + texture(map, p + vec3(e.yx, 0.)) + texture(map, p + vec3(e.yy, 0.))) * .25; }
  /** 1 in the sun, 0 in the shade. m: metres in the scene, before the overview stretches it. */
  float sunny(vec3 m, vec3 N) {
    vec3 a = (uToAll * vec4(m + N * 6., 1.)).xyz, n = (uToNear * vec4(m + N * .9, 1.)).xyz; vec2 e = min(n.xy, 1. - n.xy); float close = uShadeOn.x * smoothstep(0., .06, min(e.x, e.y));
    float far = uShadeOn.y > 0. ? lookup(uShadeAll, a, 1. / uShadeOn.y) : 1.; if (max(abs(a.x - .5), abs(a.y - .5)) > .5) far = 1.;
    return close > 0. ? mix(far, lookup(uShadeNear, n, 1. / uShadeOn.y), close) : far;
  }
`;
const POINT = `vec4(vec3(position.x, position.y * uEx, position.z) * ${U}, 1.)`;
export const VERT = /* glsl */`
  uniform float uEx; out vec3 vM; out vec3 vRel;
  void main() { vM = position; vec4 w = ${POINT}; vRel = w.xyz - cameraPosition; gl_Position = projectionMatrix * viewMatrix * w; }
`;
const FULL = `out vec2 vU; void main() { vU = uv; gl_Position = vec4(position.xy, 0., 1.); }`;

/** Painted once a place: heaped clouds in a flat layer and thin streaks above it, over the upper half of the sky. r cover, g light, b how thin. */
export const clouds = {
  vertexShader: FULL,
  fragmentShader: /* glsl */`in vec2 vU; uniform float uHeap, uThin; uniform int uSteps;
    /** Noise in three dimensions, from slices of the flat picture. About one lump for every unit. */
    float n3(vec3 p) { float i = floor(p.z), f = p.z - i; f = f * f * (3. - 2. * f); return mix(textureLod(uNoise, p.xy / 8. + i * vec2(.37, .71), 0.).r, textureLod(uNoise, p.xy / 8. + (i + 1.) * vec2(.37, .71), 0.).r, f); }
    /** How tall the heap over a point is, 0 to 1. */
    float heap(vec2 p) { float n = textureLod(uNoise, p * .045 + .21, 0.).r * .62 + textureLod(uNoise, p * .11 + .7, 0.).r * .38; return smoothstep(0., .34, n - (.80 - uHeap * .62)); }
    /** How thick the cloud is at p, h of the way up. Round lumps, smaller ones on larger. */
    float dense(vec2 p, float h, int fine) {
      float top = heap(p); if (top <= 0.) return 0.; vec3 q = vec3(p, h * 1.25) * 1.7; float e = 0., a = .5;
      for (int i = 0; i < fine; i++) { e += a * abs(n3(q) * 2. - 1.) * 1.5; q = q * 2.13 + 3.7; a *= .5; }
      return clamp((top * 1.15 - h - .55 + e * .95) * smoothstep(0., .10, h + .02) * 4.5, 0., 1.);
    }
    void main() {
      float az = (vU.x - .5) * 6.2831853, el = vU.y * vU.y * 1.5707963; vec3 d = vec3(sin(az) * cos(el), sin(el), cos(az) * cos(el)), s = normalize(vec3(uSun.x, max(uSun.y, .10), uSun.z));
      float up = d.y + .045, base = 3.2, thick = 1.25, j = fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584))));
      float cover = 0., light = 0., t0 = base / up, dt = thick / up / float(uSteps);
      if (uHeap > 0.) for (int i = 0; i < uSteps && cover < .985; i++) {
        float t = t0 + dt * (float(i) + j), h = (t * up - base) / thick; vec2 p = d.xz * t; float k = dense(p, h, 4); if (k <= 0.) continue;
        float a = 1. - exp(-k * dt * 9.), block = 0.; for (int m = 1; m <= 4; m++) { float q = float(m) * .17; block += dense(p + s.xz * q, h + s.y * q / thick, 2); }
        float l = exp(-block * .75) * .80 + .20 * h + .06; light += (1. - cover) * a * l; cover += (1. - cover) * a;
      }
      light = cover > 0. ? light / cover : 0.;
      vec2 q = d.xz / (d.y + .11) * 1.1; q = mat2(.86, .5, -.5, .86) * q; vec2 bend = vec2(textureLod(uNoise, q * .02, 0.).g, textureLod(uNoise, q * .02 + .4, 0.).g) * 1.6;
      float streak = textureLod(uNoise, q * vec2(.030, .09) + bend * .22, 0.).g * .55 + textureLod(uNoise, q * vec2(.09, .24) + bend * .3, 0.).b * .30 + textureLod(uNoise, q * vec2(.24, .5) + bend * .4, 0.).b * .15;
      float thin = smoothstep(.44, .80, streak) * smoothstep(.34, .62, textureLod(uNoise, q * .021 + .13, 0.).r) * uThin; // in patches, not everywhere
      float a = cover + (1. - cover) * thin; light = a > 0. ? (light * cover + (1. - cover) * thin * .86) / a : 0.;
      outC = vec4(a, clamp(light, 0., 1.), 1. - smoothstep(.2, .95, a), 1.); }`,
};
/** Smooths out the grain the cloud painting leaves. */
export const settle = { vertexShader: FULL, fragmentShader: `precision highp float; in vec2 vU; out vec4 outC; uniform sampler2D uT; void main() { ivec2 n = textureSize(uT, 0), p = ivec2(gl_FragCoord.xy); vec4 c = vec4(0.); for (int y = -1; y <= 2; y++) for (int x = -1; x <= 2; x++) c += texelFetch(uT, ivec2((p.x + x + n.x) % n.x, clamp(p.y + y, 0, n.y - 1)), 0); outC = c / 16.; }` };
/** Painted once a place: all directions in one small picture whose shrunken copies serve as blurred reflections and sky light. */
export const env = { vertexShader: FULL, fragmentShader: /* glsl */`in vec2 vU; uniform vec3 uLand; void main() { float az = (vU.x - .5) * 6.2831853, el = (vU.y - .5) * 3.1415927; vec3 d = vec3(sin(az) * cos(el), sin(el), cos(az) * cos(el));
    outC = vec4(mix(uLand, cloudy(d, 3.), smoothstep(-.02, .02, d.y)), 1.); }` };

export const sky = {
  vertexShader: `out vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.); }`,
  fragmentShader: /* glsl */`in vec3 vD; uniform vec3 uGlint; void main() { vec3 d = normalize(vD), c = room(d);
    if (uSky > 0.) {
      vec3 w = cloudy(d, 0.); float k = d.y > 0. ? textureLod(uCloudMap, onMap(d), 1.).r : 0.;
      float s = dot(d, uSun); w += uGlint * (smoothstep(.99988, .99997, s) * 3. + pow(max(s, 0.), 900.) * .35) * (1. - k) * (1. - k) * step(0., uSun.y);
      if (uStars > 0. && d.y > 0.) {
        vec3 g = d * 170., id = floor(g); vec3 h = fract(sin(vec3(dot(id, vec3(127.1, 311.7, 74.7)), dot(id, vec3(269.5, 183.3, 246.1)), dot(id, vec3(113.5, 271.9, 124.6)))) * 43758.5453);
        if (h.x > .985) w += uStars * (1. - k) * smoothstep(.05, .35, d.y) * (.25 + .75 * h.y) * smoothstep(.34, .0, length(fract(g) - .5 - (h - .5) * .3));
      }
      c = mix(c, w, uSky);
    }
    outC = vec4(c, 1.); }`,
};

/** Water seen from above or from its edge. on: how much of the real reflection there is; the rest is the sky alone. */
const WATER = /* glsl */`uniform vec3 uDeep, uDeep2, uBank, uShallow, uGlint; uniform float uLow01; uniform sampler2D uMirror; uniform vec2 uRes, uZoom;
  vec3 waves(vec2 m, float d) {
    vec2 r = (texture(uNoise, m / vec2(260., 150.)).rg - .5) * .5 + (texture(uNoise, m / vec2(58., 34.) + .37).gb - .5) + (texture(uNoise, m / vec2(17., 11.)).ba - .5) * .7 + (texture(uNoise, m / vec2(5.1, 3.7) + .11).ba - .5) * .45 * smoothstep(260., 40., d);
    float calm = mix(1., .25, smoothstep(300., 5000., d)) * (.55 + .9 * texture(uNoise, m / 940. + .6).r); // smooth lanes between rougher ones
    return normalize(vec3(r.x * .055 * calm, 1., r.y * .055 * calm));
  }
  vec3 waterAt(vec2 m, vec3 rel, float s, float on) {
    float d = length(rel) * 100.; vec3 v = normalize(rel), n = waves(m, d), R = reflect(v, n); R.y = abs(R.y);
    float f = .025 + .975 * pow(1. - max(dot(-v, n), 0.), 5.);
    vec3 sk = cloudy(R, 1.5); sk = mix(sk, uBank, (1. - on) * smoothstep(.13, .03, R.y) * mix(.72, .12, smoothstep(700., 2400., d)) * mix(1., smoothstep(56., 8., s), uLow01)); // without the real reflection, hint at the far shore
    if (on > 0.) { // the mirrored scene, bent by the slope of the water and drawn out toward the eye
      vec3 F = normalize(vec3(v.x, 0., v.z)); float push = uZoom.y * .5; vec2 at = gl_FragCoord.xy / uRes, off = vec2((n.x * -F.z + n.z * F.x) * uZoom.x * .55, (n.x * F.x + n.z * F.z) * push * 1.5); at.y = 1. - at.y;
      float soft = clamp(length(off) * 26., 0., 2.2); vec3 a = vec3(0.); for (int i = -1; i <= 1; i++) a += textureLod(uMirror, clamp(at + off + vec2(0., float(i) * .006 * push), .002, .998), soft).rgb * (i == 0 ? .5 : .25);
      sk = mix(sk, a, on);
    }
    vec3 deep = mix(uDeep, uDeep2, texture(uNoise, m / 2600.).r); deep = mix(deep, uShallow, .75 * exp(-max(s, 0.) / 9.));
    vec3 c = mix(deep, sk, min(1., f * mix(.75, 1.05, uSky)));
    vec2 q = (texture(uNoise, m / 2.3).ab - .5) + (texture(uNoise, mat2(.8, .6, -.6, .8) * m / 7.9).ba - .5); vec3 g = normalize(vec3(n.x + q.x * .085, 1., n.z + q.y * .085)); // sparks where a small wave happens to face the sun
    float far = smoothstep(60., 1500., d), spark = pow(max(dot(reflect(v, g), normalize(uSun + vec3(0., .02, 0.))), 0.), mix(1400., 260., far));
    c += uGlint * (spark * mix(5., .9, far) + pow(max(dot(R, uSun), 0.), 180.) * .5) * step(-.05, uSun.y) * min(1., f * 9.);
    return c;
  }`;
export const water = /* glsl */`in vec3 vM; in vec3 vRel; uniform sampler2D uMask; uniform vec2 uMirrorOn; ${WATER}
  void main() { vec2 m = vec2(vM.x, -vM.z); float s = (texture(uMask, m / uSize + .5).r * 255. - 128.) / 2.2 + (texture(uNoise, m / 9.).a - .5) * .9; if (s < -2.) discard;
    vec3 c = waterAt(m, vRel, s, uMirrorOn.x);
    outC = vec4(haze(c, vRel), smoothstep(-.8, .4, s) * mix(.62, 1., smoothstep(0., 9., s))); }`;
export const pools = /* glsl */`in vec3 vM; in vec3 vRel; uniform vec2 uMirrorOn; ${WATER}
  void main() { vec3 c = waterAt(vec2(vM.x, -vM.z), vRel, 14., uMirrorOn.x * smoothstep(1.2, .4, abs(vM.y - uMirrorOn.y))); outC = vec4(haze(c, vRel), 1.); }`;

export const far = /* glsl */`in vec3 vM; in vec3 vRel; uniform sampler2D uMap; uniform float uFarSize, uOpen; uniform vec3 uDeep, uDeep2;
  void main() { vec3 c = texture(uMap, vec2(vM.x, -vM.z) / uFarSize + .5).rgb;
    if (uOpen > 0. && vM.y < -1.) { // a sea or great lake carries on past the block
      vec3 v = normalize(vRel), sk = cloudy(vec3(v.x, abs(v.y), v.z), 3.); c = mix(c, mix(mix(uDeep, uDeep2, .5), sk, min(1., (.025 + .975 * pow(1. - abs(v.y), 5.)) * 1.05)), smoothstep(-1., -2., vM.y));
    }
    outC = vec4(haze(c, vRel), smoothstep(.35, .9, uSky)); }`;

/** Lawn as it looks from close by. Shared by the ground and the blades that stand on it, so that they have one color. */
const LAWN = /* glsl */`vec3 lawnAt(vec2 m, float hue) { float wear = textureLod(uNoise, m / 140., 0.).b * .5 + textureLod(uNoise, m / 31. + .3, 0.).b * .35 + textureLod(uNoise, m / 3.7, 1.).a * .15; return mix(vec3(.088, .132, .034), vec3(.190, .205, .072), smoothstep(.25, .8, wear * .7 + hue * .3)); }`;

export const ground = /* glsl */`in vec3 vM; in vec3 vRel; uniform sampler2D uMap, uNear, uKind; uniform sampler2DArray uDetail; uniform vec3 uBox; uniform vec2 uReach; uniform float uGrow, uCrown, uEdge, uLow01, uFine, uRich, uShore; uniform vec3 uGrade; uniform sampler2D uPaths, uMask;
  vec3 picture(vec2 m, float soft) {
    vec3 c = texture(uMap, m / uSize + .5, soft).rgb;
    vec2 n = vec2(m.x - uBox.x, m.y - (uBox.y - uBox.z)) / max(uBox.z, 1.), e = min(n, 1. - n); vec3 close = texture(uNear, clamp(n, 0., 1.), soft).rgb;
    return uBox.z > 0. ? mix(c, close, smoothstep(0., .06, min(e.x, e.y))) : c;
  }
  /** Which material lies here, 1 to 7. The map's edges are broken up with noise so its pixels never show. */
  int kindAt(vec2 m, vec3 c) {
    vec2 w = (vec2(texture(uNoise, m / 23.).a, texture(uNoise, m / 23. + .37).a) - .5) * 7. + (vec2(texture(uNoise, m / 4.7).a, texture(uNoise, m / 4.7 + .5).a) - .5) * 2.5, n = vec2(m.x + w.x - uBox.x, m.y + w.y - (uBox.y - uBox.z)) / max(uBox.z, 1.);
    int k = uBox.z > 0. && min(min(n.x, n.y), min(1. - n.x, 1. - n.y)) > 0. ? int(texture(uKind, n).r * 255. + .5) : 0;
    if (k < 1 || k > 7) { float hi = max(c.r, max(c.g, c.b)), sat = (hi - min(c.r, min(c.g, c.b))) / (hi + .01); k = c.g > max(c.r * .98, c.b * 1.06) ? hi < .3 ? 2 : 1 : sat < .14 ? 6 : 4; }
    return k;
  }
  /** A material without a visible repeat: two shifted copies, mixed in soft patches. */
  vec4 loose(vec2 p, float layer, vec2 m) { float k = texture(uNoise, m / 90.).b * 9., i = floor(k), f = smoothstep(.25, .75, k - i); vec2 x = dFdx(p), y = dFdy(p);
    return mix(textureGrad(uDetail, vec3(p + sin(vec2(3., 7.) * i) * 5., layer), x, y), textureGrad(uDetail, vec3(p + sin(vec2(3., 7.) * (i + 1.)) * 5., layer), x, y), f); }
  /** Roads and paths from the map, for places with a rich part: metres inside a road (x) and inside a path or square (y), negative outside. */
  vec2 ways(vec2 m) { return (texture(uPaths, vec2(m.x - uBox.x, m.y - (uBox.y - uBox.z)) / uBox.z).rg * 255. - 128.) / 20.; }
  float band(float x, float at, float half_, float w) { return smoothstep(half_ + w, half_, abs(x - at)) * min(1., half_ * 3. / w); }
  ${LAWN}
  /** Clean lawn, asphalt, paving and shore in place of the aerial photo, lit by this scene's own sun and shadows. Returns display colors; k becomes the material it is made of. on: how much of it to use. */
  vec3 built(vec2 m, vec3 photo, float d, inout int k, out float on) {
    vec2 n = vec2(m.x - uBox.x, m.y - (uBox.y - uBox.z)) / uBox.z, e = min(n, 1. - n); on = smoothstep(0., .03, min(e.x, e.y)) * mix(.94, .45, smoothstep(700., 4200., d)); if (on <= 0.) return photo;
    vec3 soft = picture(m, 3.5); float wob = (texture(uNoise, m / 6.1).a - .5) * .22, px = fwidth(m.x) + fwidth(m.y); vec2 w = ways(m) + wob * vec2(.3, 1.); float aa = max(px * .6, .06);
    float road = smoothstep(-aa, aa, w.x), walk = smoothstep(-aa, aa, w.y) * (1. - road), shore = smoothstep(7., 2., -(texture(uMask, m / uSize + .5).r * 255. - 128.) / 2.2 + wob * 14.) * uShore;
    float big = texture(uNoise, m / 140.).b, mid = texture(uNoise, m / 31. + .3).b, small = texture(uNoise, m / 3.7).a, wear = big * .5 + mid * .35 + small * .15;
    float hue = clamp(dot(soft, vec3(.4, .5, .1)) * 1.6, .0, 1.);
    vec3 lawn = lawnAt(m, hue), c = lawn;
    if (k == 2) c = mix(vec3(.060, .066, .028), vec3(.110, .100, .052), wear);                                         // leaf litter under the trees
    else if (k >= 3) { float l = dot(soft, vec3(.3, .6, .1)); c = mix(vec3(.17, .16, .145), soft * soft * .9 + .05, .5) * (.75 + .5 * wear); } // yards, building sites, gravel
    c = mix(c, vec3(.15, .135, .115) * (.5 + small + .4 * mid), shore * (1. - walk) * (1. - road));                                    // broken stone along the water
    vec3 stone = mix(vec3(.36, .325, .275), vec3(.47, .44, .39), mid) * (.86 + .28 * small);
    float wide = smoothstep(2.4, 3.4, w.y); stone *= 1. - .30 * max(band(fract(m.x / 1.5) * 1.5, .75, .012, px), band(fract(m.y / 1.5) * 1.5, .75, .012, px)) * mix(.4, 1., wide); // joints between slabs
    stone *= mix(1., .80, band(w.y, .16, .16, aa));                                                                      // the darker border course
    c = mix(c, stone, walk);
    vec2 g = vec2(ways(m + vec2(2., 0.)).x - ways(m - vec2(2., 0.)).x, ways(m + vec2(0., 2.)).x - ways(m - vec2(0., 2.)).x); g = normalize(g + 1e-4); float along = dot(m, vec2(-g.y, g.x));
    vec3 tar = vec3(.062, .062, .066) * (.72 + .5 * mid + .22 * small) * (1. - .22 * band(fract(w.x / 3.6) * 3.6, 1.8, .5, px + .4)); // darker where the tires do not run
    float clear = smoothstep(.45, .12, px); tar = mix(tar, vec3(.50, .49, .45), clear * .8 * max(band(w.x, .42, .07, px * .5), band(w.x, 3.9, .07, px * .5) * step(.62, fract(along / 9.)) ) * smoothstep(.15, .5, small + .1)); // painted lines, worn
    c = mix(c, tar, road); c = mix(c, vec3(.40, .385, .355), band(w.x, -.12, .13, aa) * smoothstep(.9, .3, px) * (1. - walk * .5));                   // the curb
    float shade = sunny(vM, vec3(0., 1., 0.)), under = 1. - .28 * smoothstep(.9, .2, shade) * step(float(k), 2.5); on = max(on, 0.);
    if (road > .5) k = 6; else if (walk > .5) k = 6; else if (shore > .5) k = 5;
    return tone(c * (uSunC * (max(uLight.y, 0.) * 1.35 + .10) * mix(.25, 1., shade) + uAmbC * 1.25) * under);
  }
  /** The picture has a pixel for every half metre or two. Closer than that, the real material takes over the detail and the picture keeps the color. */
  vec3 underfoot(vec2 m, vec3 plain, float d) {
    int made = 0; float on = 0.; if (uRich > .5 && uBox.z > 0.) { made = kindAt(m, picture(m, 3.)); vec3 b = built(m, plain, d, made, on); plain = mix(plain, b, on); if (on < .05) made = 0; }
    float near = smoothstep(uReach.y, uReach.x, d); if (near <= 0.) return plain;
    float low = uLow01 * smoothstep(420., 40., d);
    vec2 wob = (texture(uNoise, m / 21.).ba - .5) * 3. + (texture(uNoise, m / 5.3 + .2).ba - .5) * 1.2;
    vec3 c = made > 0 ? plain : mix(plain, picture(m + wob * uFine, 0.), low), soft = picture(m, 3.); if (made == 0) c = max(c + (c - soft) * .22 * near, c * .75);
    int k = made > 0 ? made : kindAt(m, soft); float layer = float(k - 1), rough = k == 1 ? 1. : k == 2 ? 1.15 : k == 5 ? 1.2 : k == 6 ? mix(.55, .32, step(1., float(made))) : k == 3 ? .8 : .9;
    vec4 a = loose(m / 2.9, layer, m), b = loose(mat2(.6, .8, -.8, .6) * m / 11.3, layer, m + 31.), e = texture(uDetail, vec3(mat2(.8, -.6, .6, .8) * m / 41., layer)); // each size fades by itself once its grains are smaller than a pixel
    float l = (a.r - .5) * 1.15 + (b.r - .5) * .6 + (e.r - .5) * .45, tint = (a.g - .5) * .45 + (b.g - .5) * .4 + (e.g - .5) * .3;
    vec2 slope = (a.ba - .5) * 1.1 + (mat2(.6, -.8, .8, .6) * (b.ba - .5)) * .8; vec2 s = normalize(vec2(uLight.x, -uLight.z) + 1e-5);
    float patchy = texture(uNoise, m / 47.).b * .6 + texture(uNoise, m / 13. + .3).b * .4;
    c *= max(.25, 1. + near * rough * (l + dot(slope, s) * .55 + (patchy - .5) * .28)); c *= 1. + near * vec3(.55, -.3, -.1) * tint * rough;
    if (k == 1) c = mix(c, c * vec3(1.10, 1.03, .74), near * smoothstep(.5, .72, patchy) * .5);              // drier grass
    if (k == 7) { vec3 v = normalize(vRel); c = mix(c * .74, skyAt(vec3(v.x, abs(v.y), v.z)), near * .55 * pow(1. - abs(v.y), 4.)); } // wet, so it shines at a low angle
    return c;
  }
  void main() { vec2 m = vec2(vM.x, -vM.z); vec3 c = picture(m, 0.);
    float d = length(vRel) * 100.; c = underfoot(m, c, d) * mix(vec3(1.), uGrade, uSky * (1. - .8 * uRich));
    float crown = texture(uNoise, m / 820.).b * .55 + texture(uNoise, m / 1050. + .4).a * .45; c *= mix(1., .62 + crown * .76, uCrown * smoothstep(9000., 2500., d)); c = mix(c, c * vec3(.66, .56, .50), uCrown * uGrow * smoothstep(3600., 1200., d)); // crown-sized shading; darker under the trees once they stand
    c = haze(c, vRel);
    if (uEdge > 0.) { vec3 v = normalize(vRel); c = mix(c, skyAt(vec3(v.x, 0., v.z)), uSky * smoothstep(uSize * .36, uSize * .495, max(abs(m.x), abs(m.y)))); } // no land beyond the block: melt into the horizon
    outC = vec4(c, 1.); }`;

export const cut = {
  vertexShader: `in vec3 aN; in vec2 aTop; uniform float uEx; out vec3 vM; out vec3 vN; out vec2 vTop; void main() { vM = position; vN = aN; vTop = aTop; gl_Position = projectionMatrix * viewMatrix * ${POINT}; }`,
  fragmentShader: /* glsl */`in vec3 vM; in vec3 vN; in vec2 vTop; uniform float uScale;
    void main() { if (uSky > .5) discard; float d = (vTop.x - vM.y) / uScale, a = (vM.x + vM.z) / uScale;
      float bend = texture(uNoise, vec2(a / 5200., .3)).r * 46. + texture(uNoise, vec2(a / 1300., .7)).g * 12.;
      float layer = texture(uNoise, vec2(.13, (d + bend) / 420.)).b, fine = texture(uNoise, vec2(a / 900., (d + bend) / 90.)).b;
      vec3 c = mix(vec3(.25, .17, .12), vec3(.56, .43, .31), smoothstep(.25, .75, layer)) * (.72 + .5 * fine);
      c = mix(vec3(.12, .085, .055), c, smoothstep(6., 26., d));                       // soil on top
      c = mix(c, vec3(.07, .17, .27), vTop.y * smoothstep(34., 26., d));               // water, cut through
      float l = .42 + .75 * max(dot(vN, normalize(vec3(uSun.x, 0., uSun.z) + 1e-5)), 0.);
      outC = vec4(c * l * vec3(1.05, .97, .88) * (1. - smoothstep(80., 620., d) * .75), 1.); }`,
};

/** Walls, roofs and landmarks. Surfaces by number: 0 plain, 1 brick, 2 stone, 3 concrete, 4 glass, 5 metal, 6 painted wood, 10 roof, 11 marble or cut stone, 12 glass, 13 metal, 14 paint, 15 a lamp. */
export const solid = {
  vertexShader: /* glsl */`in float aFoot; in vec4 aN, aC, aFace, aInfo; uniform float uEx; out vec3 vM, vRel, vN; out float vUp, vOpen; flat out vec4 vC, vFace, vInfo; flat out vec3 vStart;
    void main() { vM = vStart = position; vN = aN.xyz; vFace = aFace; vOpen = aFace.w; vC = aC; vInfo = aInfo; vUp = position.y - aFoot; vec4 w = ${POINT}; vRel = w.xyz - cameraPosition; gl_Position = projectionMatrix * viewMatrix * w; }`,
  fragmentShader: /* glsl */`in vec3 vM, vRel, vN; in float vUp, vOpen; flat in vec4 vC, vFace, vInfo; flat in vec3 vStart; uniform float uWindows, uRich; uniform sampler2DArray uScan; uniform vec2 uMirrorOn;
    /** A photo scan laid around a shape from three sides. x: light and dark, y: worn. bump: which way its grain leans. */
    vec2 wrap(vec3 m, vec3 N, float size, float layer, out vec3 bump) { vec3 w = pow(abs(N), vec3(5.)); w /= w.x + w.y + w.z; vec4 x = texture(uScan, vec3(m.zy / size, layer)), y = texture(uScan, vec3(m.xz / size + .37, layer)), z = texture(uScan, vec3(m.xy / size + .71, layer)); x.zw -= .5; y.zw -= .5; z.zw -= .5;
      bump = (vec3(0., x.w, x.z) * w.x + vec3(y.z, 0., -y.w) * w.y + vec3(z.z, z.w, 0.) * w.z) * 2.; return x.xy * w.x + y.xy * w.y + z.xy * w.z; }
    float hash(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
    float line(float x, float every, float wide) { float f = abs(fract(x / every + .5) - .5) * every, w = fwidth(x) + 1e-4; return smoothstep(wide + w, wide, f) * smoothstep(every * .55, every * .18, w); } // a joint, gone before it would flicker
    void main() {
      int kind = int(vC.a + .5), flags = int(vInfo.z + .5); vec3 V = normalize(vRel), N = normalize(vN), base = vC.rgb / 255.; base *= base;
      bool wall = kind < 10 && vFace.z > 0.; vec2 face = vFace.xy / 32767.;
      if (kind == 10 && vInfo.w > .5) { vec3 g = normalize(cross(dFdx(vM), dFdy(vM))); if (abs(g.y) < .5) { N = vec3(face.x, 0., face.y); kind = 3; } }                       // the inside of a raised roof edge
      else if (wall && (flags & 4) == 0) N = normalize(vec3(face.x, vN.y / max(length(vN.xz), .01), face.y));                                                             // walls use their stored direction, which stays steady through a long lens
      if (dot(N, V) > 0. && !wall) N = -N;
      float d = length(vRel) * 100., low = smoothstep(0., 24., vUp), seed = vInfo.x, rough = .9, shine = .04, glass = 0., lampOn = 0., open_ = !wall && kind > 10 && vOpen > 0. ? vOpen / 32767. : 1.; open_ *= open_ * .35 + .65; vec3 glow = vec3(0.);
      vec2 T = wall ? vec2(-face.y, face.x) : normalize(vec2(-N.z, N.x) + 1e-5); float along = wall ? dot(vM.xz - vStart.xz, T) : dot(vM.xz, T), shade = sunny(vM, N);
      along = abs(along); vec2 g = vec2(along, vUp);
      float grime = texture(uNoise, vec2(along, vUp * .35) / 61. + seed * .13).b, fine = texture(uNoise, g / 7.3 + seed * .31).a;
      float close = uRich > .5 ? smoothstep(900., 60., d) : 0.; vec3 bump = vec3(0.); vec2 worn = vec2(.5);
      if (uRich > .5 && wall && kind < 4) { // a wall of brick, stone or concrete as a camera saw one
        vec4 a = texture(uScan, vec3(g / (kind == 1 ? 2.2 : 3.4) + seed * .37, kind == 1 ? 3. : kind == 3 ? 1. : 0.)), b = texture(uScan, vec3(g.yx / 13.7 + seed * .13, 0.)); base *= 1. + close * ((a.r - .5) * (kind == 1 ? 1.5 : 1.1) + (b.r - .5) * .7); base *= mix(vec3(1.), vec3(.86, .80, .72), clamp((b.g - .5) * 2.4, 0., 1.) * .6); N = normalize(N + (vec3(T.x, 0., T.y) * (a.b - .5) + vec3(0., 1., 0.) * (a.a - .5)) * 1.5 * close); rough = .85; }
      if (kind == 1 && uRich > .5) {} else if (kind == 1) { float course = line(g.y, .32, .03), row = floor(g.y / .32), joint = line(g.x + mod(row, 2.) * .42, .84, .03); base *= (.84 + .32 * mix(.5, hash(vec3(floor((g.x + mod(row, 2.) * .42) / .84), row, seed)), smoothstep(.4, .1, fwidth(g.y)))) * (1. - .22 * max(course, joint)); }
      else if (kind == 2) { float row = floor(g.y / .9), j = max(line(g.y, .9, .025), line(g.x + mod(row, 2.) * .8, 1.6, .025)); base *= (.965 + .07 * hash(vec3(floor((g.x + mod(row, 2.) * .8) / 1.6), row, seed)) * smoothstep(.6, .15, fwidth(g.y))) * (1. - .13 * j); rough = .75; }
      else if (kind == 3) { base *= 1. - .22 * max(line(g.y, vInfo.y * .1, .04), line(g.x, 6., .03)); rough = .8; }
      else if (kind == 5) { base *= .88 + .24 * smoothstep(-1., 1., sin(g.x * 15.7)) * smoothstep(.25, .08, fwidth(g.x)); rough = .38; shine = .35; }
      else if (kind == 6) { base *= 1. - .28 * line(g.y, .2, .02); rough = .7; }
      else if (kind == 10) { float pitched = step(1.5, vInfo.y); vec2 t = vec2(dot(vM.xz, normalize(vec2(-N.z, N.x) + 1e-4)), vM.y / max(sqrt(1. - N.y * N.y), .05)), f = vM.xz;
        if (pitched > .5 && vInfo.y < 4.5) base *= (.80 + .4 * hash(vec3(floor(t.x / .5 + mod(floor(t.y / .3), 2.) * .5), floor(t.y / .3), seed)) * smoothstep(.4, .1, fwidth(t.y))) * (1. - .25 * line(t.y, .3, .03)); // shingles
        else if (pitched < .5) base *= (.72 + .56 * texture(uNoise, f / 43. + seed * .1).b) * (1. - .16 * max(line(f.x, 7., .06), line(f.y, 11., .06))) * (.92 + .16 * texture(uNoise, f / 3.1).a);                    // gravel and seams
        grime = .5; low = 1.; }
      else if (kind == 11 && uRich > .5) { // cut stone: courses of blocks that differ a little, rain streaks under every edge, soot where little sky is seen
        float row = floor(g.y / .61), bl = g.x + mod(row, 2.) * .6; bool up = abs(N.y) > .7; vec2 f = up ? vM.xz : g; if (up) { row = floor(f.y / 1.5); bl = f.x + mod(row, 2.) * .75; }
        float joint = up ? max(line(f.y, 1.5, .012), line(bl, 1.5, .012)) : max(line(g.y, .61, .010), line(bl, 1.2, .010)), near = smoothstep(.35, .06, fwidth(f.y)), one = hash(vec3(floor(bl / (up ? 1.5 : 1.2)), row, seed));
        float streak = texture(uNoise, vec2(g.x / 5.1, g.y / 90.)).a * .55 + texture(uNoise, vec2(g.x / 1.7, g.y / 37.) + .4).a * .45, blotch = texture(uNoise, f / 19. + .2).a, vein = texture(uNoise, f / 2.3).a;
        base *= (1. + (one - .5) * .08 * near) * (1. - .14 * joint * near) * (up ? 1. : .80 + .36 * smoothstep(.2, .72, streak)) * (.88 + .22 * blotch) * (.95 + .1 * vein); base *= mix(vec3(.80, .76, .70), vec3(1.), smoothstep(.10, .72, open_)); rough = .62; shine = .04;
        vec2 s1 = wrap(vM, N, 2.6, 0., bump); vec3 far_; vec2 s2 = wrap(vM + 7.3, N, 17., 0., far_); float stain = smoothstep(.52, .80, s2.y * .6 + s1.y * .4 + (1. - open_) * .08); base *= 1. + (s1.x - .5) * .80 * close + (s2.x - .5) * .75; base = mix(base, base * vec3(.62, .57, .50), stain * .75); // weather: pits, soot and rain marks
        N = normalize(N + (bump * .85 * close + far_ * .25)); }
      else if (kind == 16 || kind == 21) { vec2 q = vec2(vM.x + vM.z, vM.y * .55); vec3 fold = vec3(texture(uNoise, q * .11).g, texture(uNoise, q.yx * .17 + .3).g, texture(uNoise, q * .23 + vM.z * .1).g) - .5; N = normalize(N + fold * vec3(.7, .4, .7)); base *= kind == 16 ? mix(vec3(.85, .85, .85), vec3(1.05, 1.2, 1.05), texture(uNoise, q * .13).g) : vec3(.85 + .3 * texture(uNoise, q * .15).g); vec3 V2 = reflect(V, N); base += around(V2, .35) * .05; rough = kind == 16 ? .46 : .5; shine = kind == 16 ? .30 : .34;
        if (uRich > .5) { vec2 s1 = wrap(vM, N, kind == 16 ? 1.5 : 1.9, 2., bump), s2; vec3 b2; s2 = wrap(vM, N, .55, 0., b2); float held = smoothstep(.30, .85, open_), pat = smoothstep(.34, .62, s1.y * .55 + (1. - held) * .26 + max(N.y, 0.) * .12); // bronze goes green in folds and where rain runs, and stays brown where it is worn
          vec3 metal = kind == 16 ? vec3(.160, .112, .066) : vec3(.47, .48, .46), aged = kind == 16 ? vec3(.125, .160, .105) : vec3(.29, .30, .27); base = mix(metal, aged, pat) * (.80 + .7 * (s1.x - .5) + .6 * (s2.x - .5)) * mix(.62, 1.1, held); rough = mix(.40, .72, pat); shine = mix(.22, .06, pat); N = normalize(normalize(vN) * (dot(normalize(vN), V) > 0. ? -1. : 1.) + (bump * .30 + b2 * .45) * close); } } // cast bronze and steel, worked by hand
      else if (kind == 17) { rough = .06; shine = .10; if (uRich > .5) { vec2 s1 = wrap(vM, N, .8, 4., bump); base *= 1. + (s1.x - .5) * 1.6 * close;
          if (abs(N.y) < .3 && vM.y > -50. && vUp > -90.) { float row = vM.y / .062, line_ = floor(row), across = dot(vM.xz, T) / .021, word = hash(vec3(floor(across / 13.), line_, 3.)); float px = fwidth(row); // the names: rows of small cut letters, not readable, five to a line
            float letter = step(.18, hash(vec3(floor(across), line_, 9.))) * step(.12, word) * smoothstep(.12, .3, fract(row)) * smoothstep(.88, .7, fract(row)), stroke = .55 + .45 * step(.5, hash(vec3(floor(across * 2.), floor(row * 4.), 5.))); float part = smoothstep(.0, .04, abs(fract(dot(vM.xz, T) / 1.02) - .5) - .035); base += vec3(.16, .155, .145) * mix(.30, letter * stroke, smoothstep(1.1, .25, px)) * part * smoothstep(.04, .10, open_) * smoothstep(60., 14., d); } } } // polished black granite
      else if (kind == 11) { base *= 1. - .10 * line(g.y, 1.2, .02); rough = .45; shine = .05; } else if (kind == 12) { rough = .03; glass = 1.; } else if (kind == 13) { rough = .25; shine = .6; } else if (kind == 14) { rough = .35; }
      if (uRich > .5 && wall && vFace.w > 40.) { // what gives a plain wall its scale: a cornice, a base of heavier stone, and bands between floors
        float under = vFace.w * .1 - vUp, px = fwidth(vUp) + .02, storey = vInfo.y * .1, keep = smoothstep(1.6, .3, px); float lip = smoothstep(1.0 + px, 1.0, under), gap = smoothstep(1.0, 1.0 + px, under) * smoothstep(1.7 + px, 1.5, under), belt = smoothstep(.22 + px, .22, abs(vUp - storey * 1.35)), shadowed = smoothstep(.22, .22 + px, storey * 1.35 - vUp) * smoothstep(.75 + px, .6, storey * 1.35 - vUp);
        if (kind != 4 && kind != 5) { base *= 1. + keep * (.16 * lip - .42 * gap + .14 * belt - .26 * shadowed); if (vUp < storey * 1.3) base *= 1. - .16 * keep * max(line(vUp, .75, .05), 0.); }
        base *= .90 + .2 * smoothstep(.3, .7, texture(uNoise, vec2(along / 4.3, vUp / 60.) + seed * .17).a); }
      if (uRich > .5 && (kind == 3 && !wall || kind == 20)) { vec2 s1 = wrap(vM, N, 3.4, 1., bump); base *= 1. + (s1.x - .5) * 1.2 * close; N = normalize(N + bump * .8 * close); }
      if (kind > 10) { grime = mix(.5, grime, .15); fine = mix(.5, fine, .3); }
      base *= (.82 + .36 * grime) * (.93 + .14 * fine);

      vec3 sun = uSunC, sky = mix(uAmbC * (.62 + .38 * N.y), around(normalize(N + vec3(0., .15, 0.)), 1.) * dot(uAmbC, vec3(.8)), .35); float lit = max(dot(N, uLight), 0.) * shade, open = wall || kind > 10 ? .40 + .60 * low : 1.;
      if (uRich > .5 && !wall && kind > 10) open = .82 + .18 * low; open *= open_; vec3 c = base * (sun * lit * mix(open_, 1., .55) + sky * open + (uRich > .5 && !wall ? uSunC * .16 * open_ * (.6 - .4 * N.y) : vec3(0.)) + uSunC * max(uLight.y, 0.) * .07 * (1. - low) * float(wall)); // a little light comes back up from the street

      if ((flags & 1) == 1 && wall) { // windows, evenly spaced along each wall and set back into it
        float len = vFace.z / 10., tall = vFace.w / 10., storey = vInfo.y / 10.; bool curtain = kind == 4;
        float bays = max(1., floor(len / (curtain ? 1.7 : kind == 6 ? 3.6 : 2.9))), floors = max(1., floor(tall / storey)); vec2 cell = vec2(len / bays, tall / floors), p = g / cell, id = floor(p), f = fract(p) - .5, w = fwidth(p);
        vec2 half_ = curtain ? vec2(.47, .44) : kind == 3 ? vec2(.38, .27) : kind == 6 ? vec2(.17, .22) : vec2(.24, .29); if (uRich > .5 && !curtain && kind != 6) { float way = mod(seed, 5.); half_ = way < 1. ? vec2(.19, .33) : way < 2. ? vec2(.30, .27) : way < 3. ? vec2(.22, .38) : way < 4. ? vec2(.40, .25) : half_; } if (id.y < .5 && !curtain && floors > 2.) half_ = vec2(.40, .34);
        if (len < 1.6) half_ = vec2(0.);
        float clear = 1. - smoothstep(.22, .6, max(w.x, w.y)), deep = curtain ? .06 : .28;
        // where the line of sight meets the pane behind the opening, and whether the sun gets there past the edge
        vec2 view = vec2(dot(V.xz, T), V.y) / max(-dot(V, N), .12) * deep / cell, back = f + view * smoothstep(.3, .05, max(w.x, w.y)); vec2 ray = vec2(dot(uLight.xz, T), uLight.y) / max(dot(uLight, N), .08) * deep / cell;
        vec2 aa = w * .6 + .004, o2 = smoothstep(half_ + aa, half_ - aa, abs(f)), i2 = smoothstep(half_ + aa, half_ - aa, abs(back)), s2 = smoothstep(half_ + aa, half_ - aa, abs(back + ray)); float hole = o2.x * o2.y, pane = hole * i2.x * i2.y, sunIn = s2.x * s2.y;
        float r1 = hash(vec3(id, seed)), r2 = hash(vec3(id.yx, seed + 9.)); glass = mix(half_.x * half_.y * 4. * .92, pane, clear);
        if (uRich > .5 && !curtain) { vec2 trim = smoothstep(half_ + .16 / cell + aa, half_ + .16 / cell - aa, abs(f)); float frame = trim.x * trim.y * (1. - hole) * clear, sill = step(f.y, -half_.y) ; c *= 1. + frame * .22; c *= 1. - .22 * clear * smoothstep(half_.x + .02, half_.x - .02, abs(f.x)) * smoothstep(half_.y + .5, half_.y + .16, -f.y) * step(half_.y, -f.y); }
        c = mix(c, c * mix(.42, .9, sunIn), (hole - pane) * clear);                                                              // the reveal
        float bar = curtain ? 0. : max(smoothstep(.02 + aa.x, .02, abs(back.x)), smoothstep(.016 + aa.y, .016, abs(back.y - .06))) * clear; // the frame's cross bars
        vec3 room_ = mix(vec3(.018, .021, .026), vec3(.24, .22, .19), step(.62, r1) * smoothstep(half_.y * (r2 * 2. - 1.), half_.y * (r2 * 2. - 1.) + .03, back.y)) * (sky * 1.2 + sun * lit * sunIn * .35); // some blinds are half down
        vec3 M = normalize(N + (vec3(r1, r2, hash(vec3(id, seed + 3.))) - .5) * (curtain ? .035 : .02) * clear); vec3 R = reflect(V, M); float f0 = curtain ? .16 : .07, fr = f0 + (1. - f0) * pow(1. - max(-dot(V, M), 0.), 5.);
        vec3 seen = around(R, .12); seen = mix(seen, seen * vec3(.32, .33, .36), smoothstep(.12, -.06, R.y - .25 * (1. - low)));       // streets and other buildings near the horizon are darker than sky
        if (curtain) room_ = base * .16 * (sky + sun * lit * .3);
        vec3 g_ = mix(room_, seen, fr) ; g_ = mix(g_, base * (sky + sun * lit * sunIn) * 1.1, bar * .8); c = mix(c, g_, glass);
        vec3 S = reflect(V, M); c += sun * shade * glass * smoothstep(.9985, .9998, dot(S, uLight)) * 6.;
        float on = step(1. - uWindows * (uRich > .5 && curtain ? .45 : 1.), r1) * (.45 + .55 * r2); lampOn = glass * (1. - bar) * mix(uWindows * .72, on, clear); glow = mix(vec3(1., .66, .33), vec3(.95, .88, .74), step(.72, hash(vec3(seed, id.y, 7.))));
        glow *= mix(1., .55 + .7 * smoothstep(-half_.y, half_.y, back.y), clear);                                                 // brighter toward the ceiling lamps
      } else if (kind >= 10 || kind == 5) { vec3 R = reflect(V, N); float fr = shine + (1. - shine) * pow(1. - max(-dot(V, N), 0.), 5.) * (1. - rough * .7); vec3 seen = around(R, rough); if (kind == 12) c = mix(base * .2, seen, .12 + .88 * fr); else if (kind == 13 || kind == 5) c = mix(c, seen * mix(vec3(1.), base * 1.6, .7), fr * .8); else c = mix(c, seen, fr * .35);
        vec3 H = normalize(uLight - V); float p = exp2(9. * (1. - rough)); c += sun * lit * pow(max(dot(N, H), 0.), p) * shine * p * .06; }
      float dark = smoothstep(.0, .3, uWindows), flood = smoothstep(.05, .75, uWindows) * (.62 + .22 * N.x + .16 * N.z) * clamp(1.15 - N.y, .12, 1.); if (uRich > .5) flood *= kind > 15 ? .3 : .62;
      if ((flags & 2) == 2 && kind != 15) c += base * vec3(1., .80, .56) * flood * (.95 * exp(-vUp / 45.) + .25) * (wall || kind > 10 ? 1. : .6) * (.75 + .25 * grime); // lamps at its foot after dark
      c = tone(c) + glow * lampOn * dark * 1.55; if (kind == 15) c = mix(tone(base), vec3(1.6, 1.25, .8), dark);
      outC = vec4(haze(c, vRel), 1.); }`,
};

/** Grass around a photo spot: blades that bend, lighter toward their tips, gone where they would be finer than a pixel. */
export const grass = {
  vertexShader: /* glsl */`precision highp float; precision highp sampler2DShadow; in vec4 aG; uniform float uSize; uniform sampler2D uNoise; uniform sampler2DShadow uShadeNear; uniform mat4 uToNear; uniform vec2 uShadeOn; uniform vec4 uHero; uniform vec3 uLight; out vec3 vRel, vC, vN; out float vT, vSun; ${LAWN}
    float h1(float x) { return fract(sin(x * 91.17) * 4753.5453); }
    void main() {
      float bush = step(1., aG.w), one = fract(aG.w), k = position.z, a = h1(one * 13.1 + k * 1.7) * 6.2831853, r = h1(one * 7.7 + k * 3.1); vec3 foot = aG.xyz * ${U}; float d = distance(foot, cameraPosition) * 100.;
      float tall = mix(mix(.055, .125, h1(one + .37)) * (.7 + .6 * h1(k + one * 5.)), mix(.08, .20, h1(one + k * .7)), bush) * smoothstep(46., 26., d), wide = mix(max(.0042, d * .00062), max(.016, d * .0011), bush), t = position.y;
      vec2 way = vec2(cos(a), sin(a)), side = normalize(vec2(-(foot.z - cameraPosition.z), foot.x - cameraPosition.x) + 1e-6); side = normalize(mix(vec2(-way.y, way.x), side, .6)); float lean = mix(.55, .9, bush) * tall * (.3 + r);
      vec3 w = aG.xyz + vec3(way.x, 0., way.y) * (mix(.10, .20, bush) * sqrt(r) + lean * t * t) + vec3(side.x, 0., side.y) * position.x * wide + vec3(0., tall * t * (1. - .25 * t * r), 0.);
      vec3 s = (uToNear * vec4(aG.xyz + vec3(0., .4, 0.), 1.)).xyz; vSun = uShadeOn.x > 0. && min(min(s.x, s.y), min(1. - s.x, 1. - s.y)) > .02 ? texture(uShadeNear, s) : 1.;
      vec2 m = vec2(aG.x, -aG.z); vC = mix(lawnAt(m, .5) * (.75 + .6 * h1(one * 3. + k)), mix(vec3(.030, .062, .022), vec3(.075, .118, .034), h1(one * 3. + k)), bush); vC = mix(vC, vC * vec3(1.55, 1.25, .75), step(.9, h1(one * 9. + k * 2.)) * (1. - bush)); // some dry blades
      vT = t; vN = normalize(vec3(way.x * .5, 1., way.y * .5)); vRel = w * ${U} - cameraPosition; gl_Position = projectionMatrix * viewMatrix * vec4(w * ${U}, 1.); }`,
  fragmentShader: /* glsl */`in vec3 vRel, vC, vN; in float vT, vSun; void main() { float through = pow(max(dot(normalize(vRel), uLight), 0.), 3.); vec3 c = vC * (uSunC * (max(dot(normalize(vN), uLight), 0.) * 1.25 + through * 1.4 * vT) * mix(.10, 1., vSun) + uAmbC * 1.2) * mix(.42, 1.35, vT); outC = vec4(haze(tone(c), vRel), 1.); }`,
};

/** A whole tree close to the spot: see grow() in near.js. Leaves are drawn in squares that face the eye, each with a handful of real leaf shapes. */
export const hero = {
  vertexShader: /* glsl */`precision highp float; precision highp sampler2DShadow; in vec4 aP, aS, aC, aK; in vec3 aN; in vec2 aQ; uniform vec3 uLight; uniform sampler2DShadow uShadeNear; uniform mat4 uToNear; uniform vec2 uShadeOn; out vec3 vRel, vN; out vec2 vQ; out float vSun; flat out vec4 vK, vC;
    void main() { float c = cos(aS.y), s = sin(aS.y); mat3 turn = mat3(c, 0., -s, 0., 1., 0., s, 0., c); vec3 big = vec3(aS.x, aP.w, aS.x), at = turn * (position * big); vec3 w = aP.xyz + at; vN = turn * aN; vQ = aQ; vK = aK; vC = aC; float size = aK.w * sqrt(aS.x * aP.w);
      if (aK.x > .5) { vec3 F = normalize(cameraPosition - w * ${U}), tilt = vec3(fract(aK.y * 57.), fract(aK.y * 131.), fract(aK.y * 271.)) - .5; F = normalize(F + tilt * 1.1); vec3 R = normalize(cross(vec3(0., 1., 0.), F)), Up = cross(F, R); float a = aK.y * 40.; w += ((R * cos(a) + Up * sin(a)) * aQ.x + (Up * cos(a) - R * sin(a)) * aQ.y) * size; }
      vec3 q = (uToNear * vec4(aP.xyz + at + uLight * aS.x * .42, 1.)).xyz; vSun = uShadeOn.x > 0. && min(min(q.x, q.y), min(1. - q.x, 1. - q.y)) > .02 ? texture(uShadeNear, q) : 1.;
      vRel = w * ${U} - cameraPosition; gl_Position = projectionMatrix * viewMatrix * vec4(w * ${U}, 1.); }`,
  fragmentShader: /* glsl */`in vec3 vRel, vN; in vec2 vQ; in float vSun; flat in vec4 vK, vC; uniform vec3 uLeaf; uniform vec4 uHero;
    float grain(vec2 p) { return fract(52.98 * fract(dot(p, vec2(.0671, .00584)))); }
    void main() { if (grain(gl_FragCoord.xy) > uHero.w * 1.02) discard; vec3 V = normalize(vRel), N = normalize(vN); float sun = vC.a * vSun; vec3 c;
      if (vK.x < .5) { vec4 b = texture(uNoise, vec2(vK.y * 3. + vC.r * 7., vK.z * 6.)); float ridge = texture(uNoise, vec2(vK.y * 9., vK.z * 1.7)).a; if (dot(N, V) > 0.) N = -N; c = vec3(.150, .125, .100) * (.35 + 1.0 * ridge + .35 * b.b); c = tone(c * (uSunC * max(dot(N, uLight), 0.) * mix(.12, 1., sun) + uAmbC * (.55 + .35 * N.y))); outC = vec4(haze(c, vRel), 1.); return; }
      // leaves on a wobbling grid of eight by eight: the nearest four are enough
      vec2 g = (vQ * .5 + .5) * 8., px = vec2(length(dFdx(g)), length(dFdy(g))); float aa = max(px.x, px.y), a = 0., tint = .5, rib = 0.;
      if (aa < .9) for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) {
        vec2 id = floor(g - .5) + vec2(i, j), h = fract(sin(vec2(dot(id, vec2(127.1, 311.7)), dot(id, vec2(269.5, 183.3))) + vK.y * 97.) * 43758.55), mid = id + .5 + (h - .5) * .7; vec2 rim = mid / 4. - 1.; if (dot(rim, rim) > .92 - .4 * h.x) continue;
        float t = (h.x + h.y * 3.) * 6.2831853; vec2 p = g - mid; p = vec2(p.x * cos(t) + p.y * sin(t), p.y * cos(t) - p.x * sin(t)) / vec2(.62, .30 + .1 * h.y); p.y /= max(.12, 1. - p.x * .35); float e = 1. - length(p), cover = smoothstep(-aa * 1.6, aa * 1.6, e); if (cover > a) { a = cover; tint = h.y; rib = smoothstep(.16, .0, abs(p.y)); }
      }
      else a = .5; if (aa > .45) a = mix(a, .62 * smoothstep(1.05, .5, length(vQ)), smoothstep(.45, .9, aa)); if (a < .25) discard;
      float out_ = dot(N, uLight), deep = clamp(vK.z, 0., 1.), lit = smoothstep(-.55, .75, out_) * mix(.45, 1., deep), through = pow(max(dot(V, uLight), 0.), 4.) * .9 * deep;
      vec3 base = vC.rgb * uLeaf * (.62 + .75 * tint) * mix(vec3(1.), vec3(1.25, 1.12, .7), step(.88, fract(vK.y * 7.))) * (1. + .18 * rib); float ao = mix(.40, 1.15, deep * deep);
      c = tone(base * (uSunC * (lit + through) * mix(.12, 1., sun) + uAmbC * (.62 + .38 * N.y) * ao * 1.15)); outC = vec4(haze(c, vRel), a); }`,
};

/** A tree is one card showing a picture from tex/trees.webp: shade, two parts of the surface direction, and cover. */
const TREE = /* glsl */`in vec4 aP, aS, aC; uniform float uEx, uGrow; uniform vec4 uHero; uniform vec2 uHeroWay; out float vWhole; out vec2 vT, vP; out vec4 vC; out vec3 vRel, vR, vF; out float vV;`;
const CARD = (scale, extra = '') => /* glsl */`
      vec3 foot = vec3(aP.x, aP.y * uEx, aP.z) * ${U}, F = normalize(cameraPosition - foot - vec3(0., aP.w * .5 * ${U}, 0.)); float d = distance(foot, cameraPosition) * 100.; ${extra}
      float g = ${scale}; vec3 R = normalize(vec3(F.z, 0., -F.x) + 1e-6), up = normalize(vec3(0., 1., 0.) - F * F.y * .62);
      vec3 w = foot + (R * position.x * aS.x * .515 + vec3(0., aP.w * .5, 0.) + up * (position.y - .5) * aP.w * 1.02) * g * ${U};
      vP = position.xy; vT = (vec2(mod(aS.y, 4.), 3. - floor(aS.y / 4.)) + vec2(position.x * aS.w * .488 + .5, position.y * .992 + .004)) / 4.; vC = aC; vV = aS.z / 31.; vR = R * aS.w; vF = F; vRel = w - cameraPosition; gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.);
      vec2 to = aP.xz - uHero.xy; vWhole = uHero.w > 0. && aS.y < 6.5 && aP.w > 4. && length(to) < uHero.z && dot(to, uHeroWay) > length(to) * .42 ? uHero.w : 0.;`; // drawn whole instead, see near.js
// texture, not textureLod: Direct3D has no textureLod for a shadow map outside a fragment shader, and Windows then loses the whole canvas (dev/direct3d.mjs)
export const trees = {
  vertexShader: /* glsl */`precision highp sampler2DShadow; ${TREE} uniform sampler2DShadow uShadeNear; uniform mat4 uToNear; uniform vec2 uShadeOn; uniform vec3 uLight; out float vSun;
    void main() { ${CARD('uGrow * smoothstep(5., 22., d) * smoothstep(5200., 3800., d)')} // never fills the lens
      vec3 s = (uToNear * vec4(aP.x + R.x * position.x * aS.x * .4 + uLight.x * aS.x * .55, aP.y + (.25 + .7 * position.y) * aP.w + uLight.y * aS.x * .55, aP.z + R.z * position.x * aS.x * .4 + uLight.z * aS.x * .55, 1.)).xyz;
      vSun = uShadeOn.x > 0. && min(min(s.x, s.y), min(1. - s.x, 1. - s.y)) > .02 ? texture(uShadeNear, s) : 1.; }`,
  fragmentShader: /* glsl */`in vec2 vT, vP; in vec4 vC; in vec3 vRel, vR, vF; in float vV, vSun, vWhole; uniform sampler2D uTrees; uniform vec3 uLeaf;
    void main() { if (vWhole > 0. && fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584)))) < vWhole * 1.02) discard; vec2 px = vT * 1024.; float lod = max(0., .5 * log2(max(dot(dFdx(px), dFdx(px)), dot(dFdy(px), dFdy(px)))));
      vec4 t = texture(uTrees, vT, -.35); float a = t.a * (1. + lod * .22); a = clamp((a - .5) / max(fwidth(a), .08) + .5, 0., 1.); if (a < .03) discard;
      vec2 n = t.gb * 2. - 1.; vec3 F = normalize(vF), R = normalize(vR), Up = normalize(cross(F, R)); if (Up.y < 0.) Up = -Up; vec3 N = normalize(R * n.x + Up * n.y + F * sqrt(max(.05, 1. - dot(n, n))));
      float leaf = smoothstep(.25, .32, t.r), shade = clamp((t.r - .30) / .70, 0., 1.), grain = texture(uNoise, vT * 9. + vV).a; vec3 c;
      if (vC.a < 0.) c = vC.rgb * mix(.5, .45 + 1.05 * shade * (.72 + .5 * dot(N, uLight)) + .2 * vP.y, leaf) * (.80 + vV * .42);              // color, with its light, from the picture of the ground
      else {
        float sun = vC.a * vSun, facing = max(dot(N, uLight), 0.), through = pow(max(dot(normalize(vRel), uLight), 0.), 3.) * .55 + .16;               // leaves glow when the sun is behind them
        vec3 base = mix(vec3(.13, .105, .082) * (t.r * 4.), vC.rgb * uLeaf * (.80 + vV * .45) * (.82 + .36 * grain), leaf);
        float ao = mix(.6, shade, leaf); c = tone(base * (uSunC * (facing * (.35 + ao) + through * leaf * (.3 + ao)) * mix(.16, 1., sun) + uAmbC * (.62 + .38 * N.y) * (.25 + 1.05 * ao)));
      }
      outC = vec4(haze(c, vRel), a); }`,
};

/** What casts shadows, seen from the sun. */
export const casters = {
  plain: { vertexShader: `void main() { gl_Position = projectionMatrix * viewMatrix * vec4(position * ${U}, 1.); }`, fragmentShader: 'void main() { outC = vec4(1.); }' },
  trees: { vertexShader: `${TREE.replace('uniform float uEx, uGrow;', 'const float uEx = 1.;')} void main() { ${CARD('1.')} }`, fragmentShader: 'in vec2 vT; uniform sampler2D uTrees; void main() { if (texture(uTrees, vT).a < .4) discard; outC = vec4(1.); }' },
};

/** Smoke or exhaust, there on the way in and gone before the photo opens. */
export const trail = {
  vertexShader: /* glsl */`in vec3 aDir, aSide; uniform float uEx, uJet; out vec3 vRel, vK; void main() { vec4 w = ${POINT}; vec3 v = w.xyz - cameraPosition; float age = 1. - aSide.y / aSide.z, wide = mix(5., 26., sqrt(uJet > .5 ? 1. - age : age)) + length(v) * 100. * .0011; w.xyz += normalize(cross(aDir, v)) * aSide.x * wide * ${U}; vRel = w.xyz - cameraPosition; vK = vec3(aSide.x, aSide.y, age); gl_Position = projectionMatrix * viewMatrix * w; }`,
  fragmentShader: /* glsl */`in vec3 vRel, vK; uniform float uTrailA, uJet; void main() { float n = texture(uNoise, vec2(vK.y / 420., vK.x * .09 + .3)).a * .6 + texture(uNoise, vec2(vK.y / 130., vK.x * .2)).a * .4, e = 1. - vK.x * vK.x; float a = smoothstep(.05, .9, e * (.55 + n)) * mix(1., .45, vK.z) * smoothstep(0., .04, vK.z) * uTrailA;
    vec3 c = tone(vec3(.82) * (uSunC * .32 + uAmbC) * (.75 + .5 * n)); if (uJet > .5) c = mix(c, vec3(1.7, 1.1, .5), smoothstep(.985, 1., 1. - vK.z)); outC = vec4(haze(c, vRel), a * .72); }`,
};

export const dots = {
  vertexShader: `in float aS; uniform float uEx, uPx; void main() { gl_Position = projectionMatrix * viewMatrix * ${POINT}; gl_PointSize = aS * 2. * uPx; }`,
  fragmentShader: `uniform float uA; void main() { float r = length(gl_PointCoord - .5) * 2.; outC = vec4(1., .93, .80, uA * (smoothstep(.46, .36, r) + smoothstep(1., .3, r) * .35)); }`,
};
export const stems = `uniform float uA; void main() { outC = vec4(1., .93, .80, uA * .6); }`;

/** Only what is brighter than a white page, for the glow. */
export const bright = { vertexShader: FULL, fragmentShader: /* glsl */`precision highp float; in vec2 vU; out vec4 outC; uniform sampler2D uT; uniform float uOver; void main() { vec3 c = textureLod(uT, vU, 1.).rgb; outC = vec4(min(max(c - uOver, 0.), 4.), 1.); }` };

/** Last pass: glow, speed blur, the soft dark state behind a photo, and the fade between places. */
export const post = {
  vertexShader: FULL,
  fragmentShader: /* glsl */`precision highp float; in vec2 vU; out vec4 outC; uniform sampler2D uT, uB; uniform vec2 uC, uRes; uniform float uBlur, uSoft, uDim, uFade, uGlowOn, uFilm, uExpose;
    void main() { float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); vec3 c = vec3(0.); vec2 to = (vU - uC) * uBlur;
      if (uBlur < .002 && uSoft < .02) c = texture(uT, vU).rgb;
      else { float r = exp2(uSoft) * 1.6; for (int i = 0; i < 16; i++) { float k = (float(i) + j) / 16., a = k * 40.2; vec2 disc = vec2(cos(a), sin(a)) * sqrt(k) * r * step(.02, uSoft) / uRes; c += textureLod(uT, vU - to * k + disc, uSoft).rgb; } c /= 16.; }
      if (uGlowOn > 0.) { vec3 g = vec3(0.); for (int l = 0; l < 5; l++) { float r = exp2(float(l)) * 4. * .8; for (int i = 0; i < 4; i++) { float a = (float(i) + j) * 1.5708; g += textureLod(uB, vU + vec2(cos(a), sin(a)) * r / uRes, float(l)).rgb * .25; } } c += g * uGlowOn; }
      c = mix(c, 1. - exp(-(c - .8) * 5.) * .2, step(.8, c));                                       // roll off softly into white
      c *= uExpose; if (uFilm > 0.) { vec3 k = clamp(c, 0., 1.); c = mix(c, mix(c, k * k * (3. - 2. * k), .42) * 1.02, uFilm); float g = dot(c, vec3(.3, .6, .1)); c = max(vec3(0.), mix(vec3(g), c, 1.06)); } // deeper shade and clearer light, as on film
      float l = dot(c, vec3(.3, .6, .1)); c = mix(c, vec3(l), (1. - uDim) * .25) * uDim;
      vec2 q = vU - .5; c *= 1. - dot(q, q) * .55; c = mix(vec3(.035, .043, .055), c, uFade); outC = vec4(c + (j - .5) / 255., 1.); }`,
};
