// Every surface in the scene. Shared: sky, haze, tone. Colors that change with the time of day arrive from skies.js as uniforms.
// Colors leave the shaders as display values. On a half-float target lit windows and glints may go over 1, which is what the glow is made of.
export const U = .01; // 1 scene unit = 100 m
const DEVELOP = /* glsl */`/** From light to a picture, with a camera's long shoulder: bright things keep their color for a while, then pale (AgX by T. Sobotka, in the short form by B. Wrensch). */
    vec3 develop(vec3 c) {
      c = mat3(.842479062, .042328242, .042375655, .0784336, .878468636, .0784336, .079223745, .079166127, .879142974) * c;
      vec3 x = (clamp(log2(max(c, 1e-6)), -12.47393, 4.026069) + 12.47393) / 16.5, y = x * x, z = y * y;
      c = 15.5 * z * y - 40.14 * z * x + 31.96 * z - 6.868 * y * x + .4298 * y + .1191 * x - .00232;
      c = pow(max(c, 0.), vec3(1.30)); float l = dot(c, vec3(.2126, .7152, .0722)); c = l + (c - l) * 1.48;
      return clamp(mat3(1.196879005, -.052896852, -.052971636, -.098020881, 1.15190313, -.09804345, -.099029744, -.098961177, 1.151073673) * c, 0., 1.);
    }`;
export const COMMON = /* glsl */`
  precision highp float; precision highp sampler2DShadow; precision highp sampler2DArray;
  uniform vec3 uSun, uLight, uLow, uMid, uHigh, uGlow, uTint, uSunC, uAmbC, uCloudLit, uCloudDark, uAir; uniform float uSky, uGlowAmount, uHazeM, uSize, uStars, uCam, uCrisp, uDomes, uAbove; uniform sampler2D uNoise, uCloudMap, uCloudMap2, uEnv;
  uniform sampler2DShadow uShadeNear, uShadeAll; uniform mat4 uToNear, uToAll; uniform vec2 uShadeOn;
  vec2 onMap(vec3 d) { return vec2(atan(d.x, d.z) / 6.2831853 + .5, sqrt(clamp(asin(clamp(d.y, 0., 1.)) / 1.5707963, 0., 1.))); }
  /** uCam 1: the sky is a photograph, see dev/skies.py, and shaders write light instead of display values, as its root of 2.2. The last pass develops it as a camera would. */
  /** A photographed sky without the squares its compression leaves in clear blue: only neighbors of nearly the same color are mixed in, so clouds keep their edges. */
  vec3 clean(sampler2D sky, vec2 at, float soft) { vec3 a = textureLod(sky, at, soft).rgb; if (soft > .5) return a; vec2 o = 11. / vec2(textureSize(sky, 0)); vec3 s = a * .08; float n = .08;
    for (int i = 0; i < 6; i++) { float w = float(i) * 1.0472 + .3; vec3 b = textureLod(sky, at + vec2(cos(w), sin(w)) * o * (i % 2 == 0 ? 1. : .55), 2.5).rgb, e = abs(a - b); w = 1. - smoothstep(.010, .034, max(e.r, max(e.g, e.b))); s += b * w; n += w; }
    return s / n; }
  ${DEVELOP}
  vec3 dome(vec3 d, float soft) { vec3 c = pow(clean(uCloudMap, onMap(d), soft), vec3(1.0909)); if (uDomes > 0.) c = mix(c, pow(clean(uCloudMap2, onMap(d), soft), vec3(1.0909)), uDomes); c *= 2.2579 * uAir; return uAbove > 0. ? mix(c, develop(pow(c, vec3(2.2)) * 2.05), uAbove) : c; }      // two skies on the way between hours
  vec3 skyAt(vec3 d) {
    if (uCam > .5) return dome(normalize(vec3(d.x, max(d.y, .02), d.z)), 5.);
    float y = max(d.y, 0.);
    vec3 c = mix(uLow, uMid, smoothstep(0., .16, y));
    c = mix(c, uHigh, smoothstep(.10, .62, y));
    vec2 a = normalize(d.xz + 1e-5), s = normalize(uSun.xz + 1e-5);
    float toward = max(dot(a, s), 0.);
    return mix(c, uGlow, pow(toward, 3.) * exp(-y * 5.) * uGlowAmount);
  }
  /** The sky with its clouds. soft: how blurred, in steps of the cloud picture. */
  vec3 cloudy(vec3 d, float soft) {
    if (uCam > .5) return dome(d, soft);
    vec3 c = skyAt(d); if (d.y <= 0.) return c;
    vec3 k = textureLod(uCloudMap, onMap(d), soft).rgb; vec3 s = normalize(uSun + vec3(0., 1e-4, 0.)); float near = max(dot(d, s), 0.);
    vec3 lit = mix(uCloudDark, uCloudLit, k.g) + uGlow * uGlowAmount * k.b * pow(near, 6.) * .3;      // thin edges shine toward the sun
    return mix(c, mix(lit, c, .55 * smoothstep(.10, .0, d.y)), k.r * smoothstep(.0, .035, d.y));
  }
  vec3 room(vec3 d) { float g = exp(-abs(d.y + .52) * 3.2); return mix(vec3(.034, .042, .056), vec3(.135, .112, .092), g); }  // dark gallery light around the block
  vec3 haze(vec3 c, vec3 rel) { float m = length(rel) * 100.; vec3 d = normalize(rel); return mix(c, skyAt(vec3(d.x, .05, d.z)) * uTint, uSky * (1. - exp(-m / uHazeM)) * .80); }
  vec3 tone(vec3 c) { if (uCam > .5) return pow(max(c, 0.), vec3(1. / 2.2)); c = c / (1. + c * .28); return pow(clamp(c, 0., 1.), vec3(1. / 2.2)); }
  vec3 straight(vec3 c) { if (uCam > .5) return pow(c * 2., vec3(2.2)); return c * c * (.2 + .8 * c); }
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
    outC = vec4(mix(uLand, cloudy(d, 3.), smoothstep(-.02, .02, d.y)) * (uCam > .5 ? .5 : 1.), 1.); }` };

/** Painted once a spot: the same from four views of the scene around it, which stand side by side: north, east, south and west. */
export const probe = { vertexShader: FULL, fragmentShader: /* glsl */`in vec2 vU; uniform vec3 uLand; uniform sampler2D uFaces; void main() { float az = (vU.x - .5) * 6.2831853, el = (vU.y - .5) * 3.1415927; vec3 d = vec3(sin(az) * cos(el), sin(el), cos(az) * cos(el)); // north is -z
    vec3 c = mix(uLand * .8, cloudy(d, 3.), smoothstep(-.02, .02, d.y)); bool ns = abs(d.z) > abs(d.x); float ahead = ns ? abs(d.z) : abs(d.x), side = ns ? (d.z < 0. ? d.x : -d.x) : (d.x > 0. ? d.z : -d.z), face = ns ? (d.z < 0. ? 0. : 2.) : (d.x > 0. ? 1. : 3.); vec2 q = vec2(side, d.y) / ahead;
    vec3 k = textureLod(uFaces, vec2((face + clamp(.5 + .5 * q.x, .01, .99)) / 4., clamp(.5 + .5 * q.y, .01, .99)), .5).rgb; outC = vec4(mix(c, k, smoothstep(1., .8, abs(q.y))) * .5, 1.); }` };

export const sky = {
  vertexShader: `out vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.); }`,
  fragmentShader: /* glsl */`in vec3 vD; uniform vec3 uGlint; void main() { vec3 d = normalize(vD), c = room(d);
    if (uSky > 0.) {
      vec3 w = cloudy(d, 0.); float k = uCam > .5 ? 1. : d.y > 0. ? textureLod(uCloudMap, onMap(d), 1.).r : 0.;
      float s = dot(d, uSun); w += uGlint * (smoothstep(.99988, .99997, s) * 3. + pow(max(s, 0.), 900.) * .35) * (1. - k) * (1. - k) * step(0., uSun.y);
      if (uStars > 0. && d.y > 0.) {
        vec3 g = d * 170., id = floor(g); vec3 h = fract(sin(vec3(dot(id, vec3(127.1, 311.7, 74.7)), dot(id, vec3(269.5, 183.3, 246.1)), dot(id, vec3(113.5, 271.9, 124.6)))) * 43758.5453);
        if (h.x > .985) w += uStars * (1. - k) * smoothstep(.05, .35, d.y) * (.25 + .75 * h.y) * smoothstep(.34, .0, length(fract(g) - .5 - (h - .5) * .3));
      }
      if (uCam > .5) w *= 1. + (fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584)))) - .5) * .02; // so that its slow shades show no steps
      c = mix(c, w, uSky);
    }
    outC = vec4(c, 1.); }`,
};

/** Water seen from above or from its edge. on: how much of the real reflection there is; the rest is the sky alone. */
const WATER = /* glsl */`uniform vec3 uDeep, uDeep2, uBank, uShallow, uGlint, uWater; uniform float uLow01, uStreak, uWaves; uniform sampler2D uMirror; uniform vec2 uRes, uZoom;
  vec3 waves(vec2 m, float d) {
    vec2 r = (texture(uNoise, m / vec2(260., 150.)).rg - .5) * .5 + (texture(uNoise, m / vec2(58., 34.) + .37).gb - .5) + (texture(uNoise, m / vec2(17., 11.)).ba - .5) * .7 + (texture(uNoise, m / vec2(5.1, 3.7) + .11).ba - .5) * .45 * smoothstep(260., 40., d);
    float calm = mix(1., .25, smoothstep(300., 5000., d)) * (.55 + .9 * texture(uNoise, m / 940. + .6).r); // smooth lanes between rougher ones
    if (uCam > .5) { r = (texture(uNoise, m / vec2(58., 34.) + .37).gb - .5) * .16 + (texture(uNoise, m / vec2(17., 11.)).ba - .5) * .30 + (texture(uNoise, m / vec2(5.1, 3.7) + .11).ba - .5) * .42 * smoothstep(400., 60., d) + (texture(uNoise, mat2(.8, .6, -.6, .8) * m / vec2(1.9, 1.3)).ba - .5) * .34 * smoothstep(90., 10., d); calm *= .62; }
    calm *= uWaves; return normalize(vec3(r.x * .055 * calm, 1., r.y * .055 * calm));
  }
  vec3 waterAt(vec2 m, vec3 rel, float s, float on) {
    float d = length(rel) * 100.; vec3 v = normalize(rel), n = waves(m, d), R = reflect(v, n); R.y = abs(R.y);
    float f = .025 + .975 * pow(1. - clamp(dot(-v, n), 0., 1.), 5.);
    vec3 sk = cloudy(R, 1.5); sk = mix(sk, uBank, (1. - on) * smoothstep(.13, .03, R.y) * mix(.72, .12, smoothstep(700., 2400., d)) * mix(1., smoothstep(56., 8., s), uLow01)); // without the real reflection, hint at the far shore
    if (on > 0.) { // the mirrored scene, bent by the slope of the water and drawn out toward the eye
      vec3 F = normalize(vec3(v.x, 0., v.z)); float push = uZoom.y * .5; vec2 at = gl_FragCoord.xy / uRes, off = vec2((n.x * -F.z + n.z * F.x) * uZoom.x * .55, (n.x * F.x + n.z * F.z) * push * 1.5); at.y = 1. - at.y;
      float soft = clamp(length(off) * 26., 0., 2.2); vec3 a = vec3(0.); for (int i = -1; i <= 1; i++) a += textureLod(uMirror, clamp(at + off + vec2(0., float(i) * .006 * push), .002, .998), soft).rgb * (i == 0 ? .5 : .25);
      if (uStreak > 0.) { vec3 b = vec3(0.); vec2 q = vec2(gl_FragCoord.x / uRes.y * 9., log(max(d, 1.)) * 60.); float w = texture(uNoise, q * vec2(.35, .11)).a * .6 + texture(uNoise, q * vec2(.9, .31)).a * .4, start = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); // lamps far away over dark water, seen from high up: each is drawn out into a long broken streak
        for (int i = 0; i < 24; i++) { float k = (float(i) + start) / 24.; b += clamp(textureLod(uMirror, clamp(at + vec2((w - .5) * .005, -k * uStreak), .002, .998), 1.).rgb - vec3(.08, .09, .26), 0., 4.) * (1. - k); }
        a = a * .8 + b * .55 * smoothstep(.34, .62, w); }
      sk = mix(sk, a, on);
    }
    sk *= mix(uWater, vec3(1.), smoothstep(1900., 3900., d) * .8); // the reflected sky, deeper near by
    vec3 deep = mix(uDeep, uDeep2, texture(uNoise, m / 2600.).r); deep = mix(deep, uShallow, .75 * exp(-max(s, 0.) / 9.));
    vec3 c = mix(deep, sk, min(1., f * mix(.75, 1.05, uSky)));
    vec2 q = (texture(uNoise, m / 2.3).ab - .5) + (texture(uNoise, mat2(.8, .6, -.6, .8) * m / 7.9).ba - .5); vec3 g = normalize(vec3(n.x + q.x * .085, 1., n.z + q.y * .085)); // sparks where a small wave happens to face the sun
    float far = smoothstep(60., 1500., d), spark = pow(max(dot(reflect(v, g), normalize(uSun + vec3(0., .02, 0.))), 0.), mix(1400., 260., far));
    c += uGlint * (spark * mix(5., .9, far) + pow(max(dot(R, uSun), 0.), 180.) * .5) * step(-.05, uSun.y) * min(1., f * 9.);
    if (uWaves > 1.) { float a = texture(uNoise, m / vec2(1.7, .9)).a * .5 + texture(uNoise, m.yx / vec2(.71, 1.3) + .3).b * .5, lane_ = texture(uNoise, m / vec2(90., 37.)).r; c += uGlint * .55 * smoothstep(.54, .63, a) * smoothstep(.36, .56, lane_) * smoothstep(3., 14., d) * smoothstep(900., 120., d); } // small bright faces of the ripples, in drifting lanes
    return c;
  }`;
/** Swell and breaking waves off an open beach. The sea stays one flat plate: the view ray is followed from above the highest crest down to the wave it meets, so crests stand up, hide what lies behind them and carry their foam.
 *  uSurf: a point on the edge of the water, and the way out to sea. uSurfAt: height of a breaker, how far out the last bar lies, and where along the beach it is (metres to the right of the point, looking out), and the length of that bar. */
const SURF = /* glsl */`uniform vec4 uSurf, uSurfAt; const float ROW = 31.;
  float grain(vec2 p) { return textureLod(uNoise, p, 0.).a; }
  vec2 onBeach(vec2 m) { vec2 q = m - uSurf.xy; return vec2(dot(q, uSurf.zw), dot(q, vec2(-uSurf.w, uSurf.z))); }      // metres out to sea, metres along
  vec3 breaker(vec2 q) { // the row a point belongs to, how far it lies behind the crest, and how high that crest is here
    float wob = sin(q.y * .021 + 1.3) * 5. + sin(q.y * .057 + .4) * 1.7 + sin(q.y * .19) * .45 + sin(q.y * .43 + 2.) * .16, u = q.x + wob, k = floor(u / ROW), a = .5 + .24 * sin(q.y * .043 + k * 2.4) + .17 * sin(q.y * .101 + k * 4.1) + .07 * sin(q.y * .31 + k), bar = uSurfAt.y / ROW - .5 - k;
    float beach = smoothstep(3.6, .6, k) * step(-.5, k) * smoothstep(75., 45., q.y - q.x * .1) * smoothstep(-900., -600., q.y), out_ = exp(-bar * bar * 1.6) * smoothstep(uSurfAt.w, uSurfAt.w * .45, abs(q.y - uSurfAt.z));
    return vec3(k, u - k * ROW, (.16 + max(beach * .75, out_)) * smoothstep(.12, .78, a + .14 * max(beach, out_))); }
  float swell(vec2 m) { // height of the water in metres
    vec2 q = onBeach(m); vec3 w = breaker(q); float x = w.y - 6.; float crest = x < 0. ? smoothstep(-3.3, .2, x) : exp(-x / 5.2); crest *= smoothstep(ROW, ROW * .72, w.y);
    vec2 y = q.yx, o = mat2(.94, .34, -.34, .94) * y; float low = (textureLod(uNoise, y / vec2(210., 104.), 0.).r - .5) * .74 + (textureLod(uNoise, o / vec2(150., 70.) + .3, 0.).g - .5) * .50 + (textureLod(uNoise, o / vec2(230., 118.) + .6, 0.).b - .5) * .26 + (textureLod(uNoise, y / vec2(150., 86.) + .1, 0.).a - .5) * .085;
    float torn = textureLod(uNoise, y / 74., 0.).b * .65 + textureLod(uNoise, y / 52., 0.).a * .35 - .5; return crest * w.z * uSurfAt.x * (1. + torn * 1.1 * smoothstep(.45, .8, w.z)) + low * smoothstep(-2., 24., q.x); }
  /** The sea near the visitor: where the ray meets it, its slope, and how much foam lies there. */
  vec4 surfAt(inout vec2 m, vec3 rel, float d, out float fine) {
    vec2 back = vec2(-rel.x, rel.z) * 100.; float eye = max(-rel.y * 100. / uEx, .5), top = min(uSurfAt.x + .35, eye * .9), low = -.45, z0 = top; vec2 at = m + back * (top / eye);
    for (int i = 1; i <= 26; i++) { float z = mix(top, low, float(i) / 26.); vec2 p = m + back * (z / eye); float h = swell(p);
      if (h >= z) { float up = z0, down = z; for (int j = 0; j < 5; j++) { float mid = (up + down) * .5; if (swell(m + back * (mid / eye)) >= mid) down = mid; else up = mid; } at = m + back * (down / eye); break; } z0 = z; at = p; }
    fine = smoothstep(520., 160., d); m = mix(m, at, fine);
    float e = .16 + d * .005; vec2 g = vec2(swell(m + vec2(e, 0.)) - swell(m - vec2(e, 0.)), swell(m + vec2(0., e)) - swell(m - vec2(0., e))) / (2. * e) * fine;
    vec2 q = onBeach(m); vec3 w = breaker(q); float x = w.y - 6., broke = smoothstep(.42, .78, w.z);
    float up = swell(m); vec2 y = vec2(q.y, q.x * .8 + up * 1.5); float a = texture(uNoise, y / 61.).b, b = texture(uNoise, mat2(.8, .6, -.6, .8) * y / 47.).a, c = texture(uNoise, mat2(.6, .8, -.8, .6) * y / 17.).a, lump = clamp((a * .40 + b * .36 + c * .24 - .5) * 1.9 + .5, 0., 1.);
    float run = (a - .5) * 6. + (b - .5) * 3.2, roll = smoothstep(-4.2, -2.2, x + run * .55) * smoothstep(2.6, .3, x + run * .5), white = smoothstep(.34, .62, roll * (.35 + .65 * broke) * (.62 + .62 * lump)) * smoothstep(.18, .42, w.z);      // the crest that spills down its front
    float cells = abs(texture(uNoise, m / 88. + .2).b - .5) + abs(texture(uNoise, m.yx / 64.).a - .5) * .55, net = smoothstep(.13, .015, cells) * (.35 + 1.1 * b);      // the thin net of old foam that a wave leaves behind it
    float left = smoothstep(.25, .75, w.z) * smoothstep(-1., 1.5, x) * smoothstep(17., 3., x), ahead = smoothstep(1.6, .2, w.x) * step(-.5, w.x) * .5 * smoothstep(70., 40., q.y) * smoothstep(-900., -600., q.y);
    white = max(white, net * clamp(max(left, ahead), 0., 1.) * .85); return vec4(g, clamp(white, 0., 1.), lump); }`;
export const water = /* glsl */`in vec3 vM; in vec3 vRel; uniform sampler2D uMask; uniform vec2 uMirrorOn; uniform float uEx; ${WATER} ${SURF}
  void main() { vec2 m = vec2(vM.x, -vM.z); float s = (texture(uMask, m / uSize + .5).r * 255. - 128.) / 2.2 + (texture(uNoise, m / 9.).a - .5) * .9; if (s < -2.) discard;
    float d = length(vRel) * 100.; vec3 c;
    if (uSurfAt.x > 0. && d < 1500. && distance(m, uSurf.xy) < 2600.) { // the lagoons behind the beach stay calm
      float fine; vec2 p = m; vec4 f = surfAt(p, vRel, d, fine); vec3 n = normalize(vec3(-f.x, 1., f.y)), v = normalize(vRel);
      c = waterAt(p, vRel, s, uMirrorOn.x); float near_ = 1.7 * smoothstep(260., 20., d); vec3 r = waves(p, d); r = normalize(vec3(n.x + r.x * near_, 1., n.z + r.z * near_)); float facing = clamp(dot(-v, r), 0., 1.), fr = .02 + .98 * pow(1. - facing, 5.); vec3 R = reflect(v, r); R.y = abs(R.y) + .09;
      vec3 deep = mix(uDeep, uDeep2, .5) * (.75 + .5 * smoothstep(-.3, 1.2, swell(p))), open_ = mix(deep, cloudy(R, 3.) * mix(uWater, vec3(1.), .35), min(1., fr * .95)); c = mix(c, open_, fine * .94);
      float bump = texture(uNoise, p / 30. + vec2(.004, 0.)).a - texture(uNoise, p / 30. - vec2(.004, 0.)).a; vec3 L = normalize(uLight + vec3(0., .25, 0.)), N = normalize(n + vec3(bump * 1.6, 0., (f.w - .5) * 1.4)); float lit = clamp(dot(N, L), 0., 1.) * .8 + .2 * clamp(dot(v, L), 0., 1.);
      vec3 foam = vec3(.82, .87, .90) * (uAmbC * 1.55 + uSunC * lit * .55) * (.30 + 1.25 * f.w);
      float edge = smoothstep(3.2, .4, abs(s - .4 - (f.w - .5) * 3.)) * smoothstep(900., 200., d); c = mix(c, foam, max(f.z, edge * smoothstep(.40, .62, f.w)) * smoothstep(1500., 500., d) * .94);
    } else c = waterAt(m, vRel, s, uMirrorOn.x);
    outC = vec4(haze(c, vRel), smoothstep(-.8, .4, s) * mix(.62, 1., smoothstep(0., 9., s))); }`;
export const pools = /* glsl */`in vec3 vM; in vec3 vRel; uniform vec2 uMirrorOn; ${WATER}
  void main() { vec3 c = waterAt(vec2(vM.x, -vM.z), vRel, 14., uMirrorOn.x * smoothstep(1.2, .4, abs(vM.y - uMirrorOn.y))); outC = vec4(haze(c, vRel), 1.); }`;

/** Woods too far away for single trees, from the picture from the air: crowns, and the colors of this fall by height and drift. */
const CANOPY = /* glsl */`uniform vec4 uForest; uniform vec3 uFall, uWas[4];
  /** The photo from the air in the colors of this place, and from high up in the calm colors it had before. */
  vec3 asWas(vec3 c) { return uAbove > 0. ? mix(c * uPhoto, max(vec3(dot(uWas[0], c), dot(uWas[1], c), dot(uWas[2], c)) + uWas[3], 0.), uAbove) : c * uPhoto; }
  /** A wood from above, crown by crown (country 3): each a dome with its own color, dark where it meets the next, and even where a pixel holds several. */
  vec3 crowns(vec2 m) { vec2 p = m / 9., e = max(abs(dFdx(p)), abs(dFdy(p))); p += (vec2(texture(uNoise, m / 21.).a, texture(uNoise, m / 21. + .43).a) - .5) * 1.1 + (vec2(texture(uNoise, m / 6.3 + .2).a, texture(uNoise, m / 6.3 + .7).a) - .5) * .75; vec2 i = floor(p), f = p - i, to = vec2(0.); float near = 9., one = 0., two = 0.; // bent by the noise, so that no crown is a neat egg
    for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) { vec2 o = vec2(float(x), float(y)), q = i + o; vec3 h = fract(vec3(q.xyx) * vec3(.1031, .1030, .0973)); h += dot(h, h.yxz + 33.33); h = fract((h.xxy + h.yzz) * h.zyx); float r = length(o + 1. * h.xy - f) / (.65 + .5 * h.z); if (r < near) { near = r; one = h.z; two = h.x; to = f - o - h.xy; } }
    vec3 leaf = mix(mix(vec3(.30, .52, .60), vec3(1.02, .95, 1.08), smoothstep(.12, .24, one)), mix(vec3(1.45, .95, .55), vec3(2.3, 1.35, .40), smoothstep(.86, .95, one)), smoothstep(.62, .76, one)); float even = smoothstep(.25, 1.1, max(e.x, e.y)), a = texture(uNoise, m / 260.).a, clump = texture(uNoise, m / 4.7).a * .6 + texture(uNoise, m / 1.9 + .3).a * .4, lit = clamp(dot(to, vec2(uSun.x, -uSun.z)) * .8, -.45, .45); // its boughs, and the side toward the sun
    return mix(leaf * (.65 + .6 * two) * (.45 + 1.1 * clump) * (1. + lit) * mix(1.15, .34, smoothstep(.25, 1.05, near + .9 * (clump - .5))), vec3(.80, .74, .62) * (.62 + .5 * smoothstep(.3, .7, a)), even); }
  vec3 canopy(vec3 c, vec2 m, float d) { if (uForest.x < .5 || uFall.x <= 0. || uAbove >= 1.) return c; if (uForest.z > 1.5) { float f = texture(uNoise, m / 7.7).a, g = texture(uNoise, m / .61).a, q = texture(uNoise, m / 2.9 + .3).a; vec3 leaves = mix(vec3(.050, .030, .017), vec3(.170, .090, .040), f * .5 + q * .5) * (.45 + 1.1 * g) * mix(1., 1.6, smoothstep(.5, .68, texture(uNoise, m / 1.3).a)); c = mix(c, tone(leaves * (uSunC * .36 + uAmbC * .5)), smoothstep(700., 200., d)); } float l = dot(c, vec3(.3, .6, .1)), wood = smoothstep(.56, .42, l) * smoothstep(200., 800., d), a = texture(uNoise, m / 830.).a, b = texture(uNoise, m / 410. + .3).a, e = texture(uNoise, m / 2600.).b, side = .6 * smoothstep(.42, .08, abs(vRel.y) / length(vRel)); // from the side the crowns close up, and gaps between them do not show
    vec3 t = uFall * mix(vec3(.62, .84, .9), vec3(1.30, 1.05, .8), smoothstep(.3, .7, e * .5 + a * .5)) * mix(mix(.10 + 1.9 * smoothstep(.34, .72, a) * (.4 + b), .78, mix(.55, .85, smoothstep(1500., 5000., d)) * step(1.5, uForest.z)), .95, side); if (uForest.z > 2.5) t = uFall * crowns(m) * mix(vec3(.80, .92, .98), vec3(1.15, 1.02, .88), smoothstep(.3, .7, e)); return mix(c, tone(t * (uSunC * .42 * mix(smoothstep(.10, .42, l), .72, side) + uAmbC * .55)) * mix(vec3(1.), uPhoto, .5) * mix(vec3(.62, .72, .95), vec3(1.), smoothstep(.15, .9, uSunC.x)), wood * .9 * (1. - uAbove)); }`;

export const far = /* glsl */`in vec3 vM; in vec3 vRel; uniform sampler2D uMap; uniform vec3 uPhoto; ${CANOPY} uniform float uFarSize, uOpen; uniform vec3 uDeep, uDeep2;
  void main() { vec3 c = canopy(asWas(texture(uMap, vec2(vM.x, -vM.z) / uFarSize + .5).rgb), vec2(vM.x, -vM.z), length(vRel) * 100.);
    if (uOpen > 0. && vM.y < -1.) { // a sea or great lake carries on past the block
      vec3 v = normalize(vRel), sk = cloudy(vec3(v.x, abs(v.y), v.z), 3.); c = mix(c, mix(mix(uDeep, uDeep2, .5), sk, min(1., (.025 + .975 * pow(1. - min(abs(v.y), 1.), 5.)) * 1.05)), smoothstep(-1., -2., vM.y));
    }
    outC = vec4(haze(c, vRel), smoothstep(.35, .9, uSky)); }`;

/** Light after dark, see night.js. uNightBox: where its map lies; no width, no such light. */
const NIGHT = /* glsl */`uniform sampler2DArray uNight; uniform vec4 uNightBox; uniform float uDusk; // uDusk: the dusk of the hour, or how many windows are lit when it names none, so lamps go on with them
  vec3 nightAt(vec2 m) { return vec3((m - uNightBox.xy) / max(uNightBox.zw, vec2(1.)), 0.); }
  float inNight(vec2 u) { vec2 e = min(u, 1. - u); return step(.001, min(e.x, e.y)); }
  /** Lamp light on a surface that faces N, a height above the ground. */
  vec3 lamps(vec2 m, float up, vec3 N) { vec3 u = nightAt(m); if (uNightBox.z < .5 || inNight(u.xy) < .5) return vec3(0.); vec4 a = textureLod(uNight, u, 0.), b = textureLod(uNight, vec3(u.xy, 1.), 0.); a.rgb *= a.rgb * 12.; float wall = b.a * b.a * 12., high = b.b * 25., off = (up - high * .6) / (high * .75 + 1.5);
    vec3 hue = a.rgb / max(max(a.r, max(a.g, a.b)), 1e-3); vec2 to = (b.rg - .5) * 2.; float toward = max(dot(N, vec3(to.x, 0., -to.y)), 0.) + .22 * (1. - min(length(to), 1.)) + .05;
    return smoothstep(.1, .35, uDusk) * (a.rgb * max(N.y, 0.) * smoothstep(high * 1.1 + 1., high * .5, up) + hue * wall * toward * (1. - abs(N.y) * .8)) / (1. + off * off); }`;

/** Lawn as it looks from close by. Shared by the ground and the blades that stand on it, so that they have one color. */
const LAWN = /* glsl */`vec3 lawnAt(vec2 m, float hue) { float wear = textureLod(uNoise, m / 140., 0.).b * .5 + textureLod(uNoise, m / 31. + .3, 0.).b * .35 + textureLod(uNoise, m / 3.7, 1.).a * .15; return mix(vec3(.088, .132, .034), vec3(.190, .205, .072), smoothstep(.25, .8, wear * .7 + hue * .3)) * mix(vec3(1.), vec3(.58, .60, .68), uCrisp); }`;

export const ground = /* glsl */`in vec3 vM; in vec3 vRel; uniform sampler2D uMap, uNear, uKind; uniform sampler2DArray uDetail; uniform vec3 uBox; uniform vec2 uReach; uniform float uGrow, uCrown, uEdge, uLow01, uFine, uRich, uShore, uWild, uScrub; uniform vec3 uGrade, uPhoto, uRock, uApron; ${CANOPY} uniform sampler2D uPaths, uMask; uniform vec4 uWays, uField, uRun[3], uSharp[4]; uniform vec2 uSharpAt[4], uSheet, uRes; uniform vec3 uWet; uniform sampler2D uMirror; uniform vec4 uShineAt[6]; uniform vec3 uShine[6]; ${NIGHT}
  vec3 picture(vec2 m, float soft) {
    vec3 c = texture(uMap, m / uSize + .5, soft).rgb;
    vec2 n = vec2(m.x - uBox.x, m.y - (uBox.y - uBox.z)) / max(uBox.z, 1.), e = min(n, 1. - n); vec3 close = texture(uNear, clamp(n, 0., 1.), soft).rgb;
    return uBox.z > 0. ? mix(c, close, smoothstep(0., .06, min(e.x, e.y))) : c;
  }
  /** Which material lies here, 1 to 7. The map's edges are broken up with noise so its pixels never show. */
  int kindAt(vec2 m, vec3 c) {
    vec2 w = (vec2(texture(uNoise, m / 23.).a, texture(uNoise, m / 23. + .37).a) - .5) * 7. + (vec2(texture(uNoise, m / 4.7).a, texture(uNoise, m / 4.7 + .5).a) - .5) * 2.5, n = vec2(m.x + w.x - uBox.x, m.y + w.y - (uBox.y - uBox.z)) / max(uBox.z, 1.);
    int k = uBox.z > 0. && min(min(n.x, n.y), min(1. - n.x, 1. - n.y)) > 0. ? int(texture(uKind, n).r * 255. + .5) : 0;
    if (k < 1 || k > 7) { float hi = max(c.r, max(c.g, c.b)), sat = (hi - min(c.r, min(c.g, c.b))) / (hi + .01); k = c.g > max(c.r * .98, c.b * 1.06) ? hi < .3 ? 2 : 1 : sat < .14 ? 6 : 4; if (uForest.z > 1.5) k = 2; }
    return k;
  }
  /** A material without a visible repeat: two shifted copies, mixed in soft patches. */
  vec4 loose(vec2 p, float layer, vec2 m) { float k = texture(uNoise, m / 90.).b * 9., i = floor(k), f = smoothstep(.25, .75, k - i); vec2 x = dFdx(p), y = dFdy(p);
    return mix(textureGrad(uDetail, vec3(p + sin(vec2(3., 7.) * i) * 5., layer), x, y), textureGrad(uDetail, vec3(p + sin(vec2(3., 7.) * (i + 1.)) * 5., layer), x, y), f); }
  /** Roads and paths from the map, for places with a rich part: metres inside a road (x) and inside a path or square (y), negative outside. */
  vec2 ways(vec2 m) { vec2 q = m; if (uSheet.y > 0.) for (int i = 0; i < 4; i++) { vec2 o = m - uSharp[i].xy; if (min(o.x, -o.y) > 1. && o.x < uSharp[i].z - 1. && -o.y < uSharp[i].w - 1.) q = uSharpAt[i] + o * uSheet.y; } // where people walk past, the same picture holds a larger drawing
    return (textureLod(uPaths, (q - uWays.xy + vec2(0., uSheet.x)) / vec2(uWays.z, uSheet.x), 0.).rg * 255. - 128.) / 20.; }
  float band(float x, float at, float half_, float w) { return smoothstep(half_ + w, half_, abs(x - at)) * min(1., half_ * 3. / w); }
  ${LAWN}
  /** Clean lawn, asphalt, paving and shore in place of the aerial photo, lit by this scene's own sun and shadows. Returns display colors; k becomes the material it is made of. on: how much of it to use. */
  /** Leaves on the ground, one by one, and tufts of dry grass between them. */
  vec3 fallen(vec2 m) { float a = texture(uNoise, m / .37).a, b = texture(uNoise, m.yx / .53 + .3).a, g = texture(uNoise, m / 5.3).a * .6 + texture(uNoise, m / 1.7 + .2).a * .4; return mix(vec3(.45), mix(vec3(3.2, 2.5, 1.3), vec3(2.7, 1.5, .9), b), smoothstep(.44, .58, a)) * mix(vec3(1.), vec3(2.7, 2.9, 2.1), smoothstep(.46, .62, g)); }
  vec3 built(vec2 m, vec3 photo, float d, inout int k, out float on) {
    vec2 e = min(m - uWays.xy + vec2(0., uWays.w), uWays.xy + vec2(uWays.z, 0.) - m); on = smoothstep(0., 130., min(e.x, e.y)) * mix(.96, .62, smoothstep(900., 4600., d)); if (on <= 0.) return photo;
    vec3 soft = picture(m, 3.5); float wob = (texture(uNoise, m / 6.1).a - .5) * .12, px = fwidth(m.x) + fwidth(m.y); vec2 w = ways(m) + wob * vec2(.3, 1.); float aa = max(px * .6, .06);
    float road = smoothstep(-aa, aa, w.x), walk = smoothstep(-aa, aa, w.y) * (1. - road), off_ = -(texture(uMask, m / uSize + .5).r * 255. - 128.) / 2.2, shore = uForest.y > 0. ? smoothstep(uForest.y, uForest.y * .55, off_ + (texture(uNoise, m / 37.).b - .5) * uForest.y * 1.3 + wob * 20.) * uShore : smoothstep(7., 2., off_ + wob * 14.) * uShore;
    float big = texture(uNoise, m / 140.).b, mid = texture(uNoise, m / 31. + .3).b, small = texture(uNoise, m / 3.7).a, wear = big * .5 + mid * .35 + small * .15;
    float hue = clamp(dot(soft, vec3(.4, .5, .1)) * 1.6, .0, 1.);
    float tuft = texture(uNoise, m / 9.3 + .7).a * .30 + texture(uNoise, m / 2.3).a * .34 + texture(uNoise, m / .87 + .2).a * .36;
    vec3 lawn = lawnAt(m, hue), c = lawn; float under_ = k == 2 ? 1. : 0., yard = k >= 3 ? 1. : 0.;
    if (uBox.z > 0. && k != 7) { vec2 q = (vec2(m.x - uBox.x, m.y - (uBox.y - uBox.z)) / uBox.z) * vec2(textureSize(uKind, 0)) + (vec2(texture(uNoise, m / 31.).a, texture(uNoise, m / 31. + .37).a) - .5) * 1.4 + (tuft - .5) * .12 - .5; ivec2 i = ivec2(floor(q)); vec2 f = q - floor(q); f = f * f * (3. - 2. * f); // how far under the trees, and how far onto a yard: soft, where the map has square corners
      vec2 all_ = vec2(textureSize(uKind, 0)); bool known = q.x > 0. && q.y > 0. && q.x < all_.x - 1. && q.y < all_.y - 1.; float u_ = 0., y_ = 0.; if (known) for (int j = 0; j < 4; j++) { ivec2 o = ivec2(j & 1, j >> 1); float v = texelFetch(uKind, i + o, 0).r * 255., part = (o.x > 0 ? f.x : 1. - f.x) * (o.y > 0 ? f.y : 1. - f.y); known = known && v > .5; u_ += abs(v - 2.) < .5 ? part : 0.; y_ += v > 2.5 ? part : 0.; }
      if (known) { under_ = u_; yard = smoothstep(.22, .78, y_); } k = !known ? k : yard > .5 ? max(k, 3) : under_ > .5 ? 2 : 1; }
    bool field = m.x > uField.x && m.y > uField.y && m.x < uField.z && m.y < uField.w; float verge = max(w.x, w.y);
    if (field && k > 2) { k = 1; c = lawnAt(m, .5) * mix(vec3(1.02, 1., .95), vec3(.70, 1., .95), smoothstep(.4, .6, uLight.y)); }
    { c *= .52 + .96 * tuft; c = mix(c, vec3(.175, .165, .072) * mix(1., .72, uCrisp) * (.7 + .6 * tuft), smoothstep(.56, .70, texture(uNoise, m / 17. + .15).b * .6 + tuft * .4) * .55); if (uForest.z > .5) { c *= vec3(.80, .88, .46); c = mix(vec3(dot(c, vec3(.3, .6, .1))) * vec3(.72, .70, .50), c, smoothstep(.15, .9, uSunC.x)); } // tufts, and drier grass in patches
      c *= 1. + .07 * smoothstep(-.25, .25, sin(dot(m, field ? vec2(.99, .08) : vec2(.34, .94)) * 1.55)) * smoothstep(-1.8, -3.8, verge) * smoothstep(1.2, .3, px);                             // the lanes of the mower
      c = mix(c, vec3(.155, .125, .085) * (.7 + .6 * small), smoothstep(-1.5, -.1, verge + (tuft - .5) * 2.6) * .7 * (1. - .6 * float(field))); }                                       // earth where people cut the corner
    if (field) c *= mix(vec3(1.), vec3(.80, 1., .92), smoothstep(.4, .6, uLight.y)); // mown grass is green by day
    if (!field) { vec3 floor_ = mix(vec3(.060, .066, .028), vec3(.110, .100, .052), wear); if (uForest.x > .5) floor_ = mix(floor_, mix(vec3(.050, .030, .017), vec3(.150, .080, .036), wear * .5 + tuft * .5) * (.6 + .8 * texture(uNoise, m / .61).a) * mix(vec3(1.), fallen(m), smoothstep(260., 60., d)) * mix(vec3(.55, .80, 1.15), vec3(1.), smoothstep(.15, .9, uSunC.x)), uForest.w); c = mix(c, floor_, smoothstep(.15, .95, under_ + (tuft - .5) * .5) * step(.001, under_)); }   // leaf litter under the trees
    if (yard > 0. && !field) { vec3 bare = mix(vec3(.17, .16, .145), soft * soft * .9 + .05, .5) * (.75 + .5 * wear);                        // yards, building sites, gravel
      if (k == 3 && uForest.z > .5) bare = mix(vec3(.150, .146, .140), vec3(.225, .218, .205), wear) * (.72 + .5 * small);                          // an old parking lot
      else if (k == 6 && uForest.x > .5) bare = mix(vec3(.060, .072, .092), vec3(.125, .142, .170), wear * .6 + small * .4) * (.40 + 1.2 * texture(uNoise, m / 2.3).a) * (.62 + .75 * texture(uNoise, m / 7.7 + .4).a) * mix(1., .55 + .9 * texture(uNoise, m / .83).a, smoothstep(1.2, .3, px)); // gray stone on the face of a dam
      c = mix(c, bare, yard); }
    c = mix(c, uForest.y > 0. ? uRock * (.35 + .9 * small + .5 * mid) * (1. - .55 * smoothstep(1.6, .2, off_)) * (.75 + .5 * texture(uNoise, vec2(vM.y * .9, dot(m, vec2(.012))) + mid * .1).a) : vec3(.15, .135, .115) * (.5 + small + .4 * mid), shore * (1. - walk) * (1. - road));                                    // broken stone along the water
    vec3 stone = mix(vec3(.36, .325, .275), vec3(.47, .44, .39), mid) * (.80 + .40 * small); vec4 grit = texture(uDetail, vec3(m / 2.7, 5.)), grit2 = texture(uDetail, vec3(m.yx / 13.1 + .4, 5.));
    float wide = smoothstep(2.4, 3.4, w.y), size = field ? 7.6 : 1.5; vec2 slab = floor(m / size), gap = abs(fract(m / size) - .5) * size - size * .5, thin = fwidth(m);                        // gap: 0 at a joint
    float seam = max(smoothstep(thin.x + .015, 0., -gap.x) * min(1., .05 / thin.x), smoothstep(thin.y + .015, 0., -gap.y) * min(1., .05 / thin.y)), one = texture(uNoise, (slab + .5) * vec2(.137, .291)).a;
    stone *= (1. - .50 * seam * mix(.5, 1., wide)) * (1. + (one - .5) * .55 * smoothstep(size, size * .2, max(thin.x, thin.y)) * wide);                                                     // slabs, each a little different, and the joints between them
    vec3 cool = field ? mix(vec3(1.), uApron, smoothstep(.4, .6, uLight.y)) : vec3(1.); // by day the concrete and asphalt of an airfield are gray
    if (field) { stone *= .74 * cool; stone *= 1. - mix(.45, .24, uCrisp) * smoothstep(mix(.50, .42, uCrisp), mix(.74, .80, uCrisp), mix(texture(uNoise, m / vec2(37., 11.)).b * .55 + small * .45, texture(uNoise, m / vec2(37., 11.)).b * .75 + small * .25, uCrisp)); }                                                    // fuel and rubber on an apron
    stone *= 1. + (grit.r - .5) * .55 + (grit2.r - .5) * .45; stone *= mix(1., .80, band(w.y, .16, .16, aa) * float(!field));                                                              // the darker border course
    if (uForest.z > .5) stone = mix(vec3(.235, .195, .145), vec3(.36, .31, .24), mid * .6 + small * .4) * (.62 + .5 * grit.r + .35 * grit2.r); // gravel and dirt
    if (uForest.z > .5 && (k == 3 || k == 6)) walk = 0.;
    c = mix(c, stone, walk);
    vec2 g = vec2(ways(m + vec2(2., 0.)).x - ways(m - vec2(2., 0.)).x, ways(m + vec2(0., 2.)).x - ways(m - vec2(0., 2.)).x); float mid_ = length(g) * .5; g = normalize(g + 1e-4); float along = dot(m, vec2(-g.y, g.x)), lw = fwidth(w.x) * .7 + .01, la = fwidth(along) + .02;
    float lane = abs(fract(w.x / 3.4) - .5) * 3.4, patch_ = texture(uNoise, floor(vec2(w.x / 3.4, along / 11.)) * vec2(.37, .173) + .05).a, vein = abs(texture(uNoise, m / 13.).a + texture(uNoise, m / 3.1 + .6).a * .5 - .75); // a repaired stretch of one lane; where the surface has cracked
    vec3 tar = mix(vec3(.070, .068, .066), vec3(.112, .108, .101), wear) * (.70 + .6 * small) * (1. + (grit.r - .5) * .9 + (grit2.r - .5) * .7) * (1. - .20 * smoothstep(.55, .1, abs(lane - .85)));                        // darker where the tires run
    tar *= cool; tar *= mix(1., .60, smoothstep(.62, .66, patch_) * smoothstep(5., 1., px) * mix(1., field ? 0. : smoothstep(6.2, 5.4, w.x), uCrisp)); tar *= 1. - .55 * smoothstep(.022, .004, vein) * smoothstep(mix(.5, .10, uCrisp), mix(.1, .03, uCrisp), px); tar *= 1. - .35 * smoothstep(.62, .8, texture(uNoise, m / 1.9 + .3).a) * smoothstep(.45, .1, abs(lane - 1.7) - .1);
    if (uForest.z > .5) { float half_ = w.x + mid_, two = smoothstep(2.9, 3.1, half_) * smoothstep(5.6, 5.4, half_) * smoothstep(1.7, 1.4, mid_), wl = max(fwidth(mid_) * .7, .012); tar *= 1.75; tar = mix(tar, vec3(.55, .36, .06) * (.8 + .4 * small), two * .9 * band(mid_, .15, .055, wl)); tar = mix(tar, vec3(.55, .54, .50) * (.8 + .4 * small), smoothstep(2.9, 3.1, half_) * .85 * band(w.x, .34, .06, lw)); } // a country road: a double yellow line in the middle, white at the edges
    else if (!field && uNightBox.z < .5) { float worn_ = smoothstep(.18, .5, small + .1), dash = smoothstep(.62 - la / 9., .62, fract(along / 9.)) * (1. - smoothstep(1. - la / 9., 1., fract(along / 9.))); tar = mix(tar, vec3(.52, .51, .47), worn_ * .85 * max(band(w.x, .42, .07, lw), band(w.x, 3.75, .07, lw) * dash)); } // painted lines, worn
    float brick = 0.; if (uNightBox.z > .5) { vec3 u = nightAt(m); brick = inNight(u.xy) * smoothstep(.35, .65, textureLod(uNight, u, 0.).a); walk = max(walk, brick * (1. - road)); }
    if (brick > .01) { // clay pavers in a running bond, with bands of pale stone along the curb and across the street
      vec2 q = m / vec2(.21, .105), i_; q.x += .5 * mod(floor(q.y), 2.); i_ = floor(q); vec2 e_ = (.5 - abs(fract(q) - .5)) * vec2(.21, .105); float fine_ = smoothstep(.16, .03, px), one_ = texture(uNoise, (i_ + .5) * vec2(.0371, .0893)).a, two_ = texture(uNoise, (i_ + .5) * vec2(.0713, .0297) + .4).b, joint = smoothstep(.009 + px * .5, .003, min(e_.x, e_.y)) * fine_;
      vec3 clay = mix(vec3(.175, .068, .044), vec3(.265, .115, .070), mix(.5, one_, fine_)) * mix(1., .70 + .6 * two_, fine_); clay = mix(clay, vec3(.105, .060, .052), smoothstep(.62, .74, two_) * fine_ * .7); clay *= (.30 + .5 * wear + .5 * small * small + .26 * texture(uNoise, m / vec2(1.7, 1.1)).a) * (1. + (grit.r - .5) * .9) * (1. - .30 * smoothstep(.55, .75, texture(uNoise, m / 7.3 + .6).a)); clay = mix(clay, vec3(.075, .066, .058), joint * .75);
      vec3 pale = vec3(.30, .285, .26) * (.75 + .5 * small) * (1. + (grit.r - .5) * .6); vec2 f_ = abs(fract(m / vec2(5.4, 4.6)) - .5) * vec2(5.4, 4.6), a_ = fwidth(m) + .01; float bands = max(smoothstep(.17 + a_.x, .17, f_.x) * min(1., .34 / a_.x), smoothstep(.17 + a_.y, .17, f_.y) * min(1., .34 / a_.y)) * (1. - road) * .85; clay = mix(clay, pale, bands); tar = mix(tar, clay * vec3(.30, .36, .42), brick); c = mix(c, clay, walk * (1. - road) * brick); }
    c = mix(c, tar, road); if (!field && uForest.z < .5) { c = mix(c, vec3(.42, .405, .375) * (.8 + .4 * small), band(w.x, -.12, .14, lw) * (1. - walk * .5) * (1. - brick)); c *= 1. - .45 * band(w.x, .10, .09, lw) * (1. - brick); } // the curb, and the gutter in its shade
    if (field) for (int i = 0; i < 3; i++) { vec2 o = uRun[i].xy, q = uRun[i].zw - o; float L = length(q); if (L < 1.) continue; q /= L; vec2 r = m - o; float t = dot(r, q), s = dot(r, vec2(-q.y, q.x)), near_ = min(t, L - t), ws = fwidth(s) * .7 + .02, wt = fwidth(t) * .7 + .02, as = abs(s);
      if (as > 26. || near_ < -2.) continue; float in_ = smoothstep(22.9 + ws, 22.9, as); vec3 r_ = tar * 1.12; r_ *= 1. - .62 * smoothstep(60., 260., near_) * smoothstep(900., 420., near_) * smoothstep(9., 3., as) * (.45 + .9 * texture(uNoise, vec2(s / 2.3, t / 210.)).a); // rubber where the wheels touch down
      r_ *= 1. - .16 * smoothstep(ws + .05, 0., abs(fract(s / 7.6) - .5) * 7.6 - .02) * min(1., .2 / ws);
      float mark = band(as, 21.4, .45, ws); mark = max(mark, band(s, 0., .45, ws) * smoothstep(0., wt, fract(t / 61.) * 61.) * smoothstep(36.6 + wt, 36.6, fract(t / 61.) * 61.) * step(70., near_));                    // the edges and the middle
      mark = max(mark, smoothstep(6. - wt, 6., near_) * smoothstep(51. + wt, 51., near_) * smoothstep(1.2, 1.2 + ws, as) * smoothstep(20.6 + ws, 20.6, as) * smoothstep(.25 + ws / 3.5, .25 - ws / 3.5, abs(fract(as / 3.5 - .3) - .5)));                         // the piano keys at each end
      mark = max(mark, band(as, 9., 3., ws) * band(near_, 330., 23., wt)); for (int j = 1; j < 4; j++) mark = max(mark, smoothstep(.25 + ws / 3., .25 - ws / 3., abs(fract((as - 5.) / 3.) - .5)) * step(5., as) * step(as, 5. + 3. * float(4 - j)) * band(near_, 152. * float(j) + (j > 1 ? 152. : 0.), 11., wt));
      c = mix(c, mix(r_, vec3(.60, .59, .56), mark * (.62 + .3 * small)), in_); road = max(road, in_); walk *= 1. - in_; }
    float shade = sunny(vM, vec3(0., 1., 0.)), under = 1. - .28 * smoothstep(.9, .2, shade) * (1. - max(yard, max(road, walk))); on = max(on, 0.);
    on *= 1. - uWild * (k == 2 ? 1. : k == 1 ? (uForest.x > .5 && (m.x < uBox.x || m.x > uBox.x + uBox.z || m.y > uBox.y || m.y < uBox.y - uBox.z) ? 1. : .45) : .75) * (1. - max(road, walk)); // seen from high above, the aerial photo keeps its woods and fields
    if (road > .5) k = 6; else if (walk > .5) k = 6; else if (shore > .5) k = 5;
    vec3 own_ = c; c *= (uSunC * (max(uLight.y, 0.) * 1.35 + .10) * mix(.25, 1., shade) + uAmbC * 1.25) * under;
    if (uCam > .5) { vec3 v = normalize(vRel), R = reflect(v, normalize(vec3((small - .5) * .16, 1., (mid - .5) * .16))); float hard = max(road, walk * .8), fr = pow(1. - min(abs(v.y), 1.), 5.); c += mix(around(R, .5), pow(skyAt(vec3(R.x, .3, R.z)), vec3(2.2)), smoothstep(40., 160., d)) * vec3(1.06, 1., .90) * (.012 + .11 * fr) * hard * (.30 + 1.3 * small * small) * mix(.55, 1., shade); } // stone and asphalt shine when seen at a low angle
    if (uNightBox.z > .5) { // under street lamps: pools of light, and their shine on whatever is hard
      vec3 u = nightAt(m); if (inNight(u.xy) > .5) c += own_ * lamps(m, 0., vec3(0., 1., 0.));
      float hard = max(road, walk); if (hard > .01) { vec3 v = -normalize(vRel), n = normalize(vec3((small - .5) * .10 + (grit.b - .5) * .22, 1., (mid - .5) * .05 + (grit.a - .5) * .22)); for (int i = 0; i < 6; i++) { if (uShineAt[i].w <= 0.) continue; vec3 l = uShineAt[i].xyz - vM; float far_ = length(l); l /= far_; float h_ = clamp(dot(normalize(l + v), n), 0., 1.), graze = 1. - clamp(v.y, 0., 1.);
        c += uShine[i] * uShineAt[i].w * hard * exp2((h_ - 1.) * 150.) * (.03 + .55 * graze * graze * graze * graze) * (.35 + 1.3 * small * grit.r) * 14. / (14. + far_); } } }
    if (uWet.x > 0. && max(road, walk) > .01) { // a wet street: what stands on it, upside down, broken up by the grain of the asphalt and drawn out toward the eye
      vec3 v = -normalize(vRel); float hard = max(road, walk * .7), graze = 1. - clamp(v.y, 0., 1.), pool_ = smoothstep(.40, .62, texture(uNoise, m / 17. + .2).b * .6 + texture(uNoise, m / 4.1).a * .4 + .10 * smoothstep(1.6, .2, w.x)) * uWet.z, fr = .075 + .72 * graze * graze * graze * graze, lift = clamp(1. - abs(vM.y - uWet.y) / 5., 0., 1.); vec2 at = gl_FragCoord.xy / uRes; at.y = 1. - at.y;
      vec2 n = vec2(small - .5 + (grit.b - .5) * .8, mid - .5 + (grit.a - .5) * .8) * mix(1., .30, pool_); float start = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))), reach = mix(mix(.24, .15, uWet.z), .035, pool_); vec3 b = vec3(0.); float sum = 0.;
      for (int i = 0; i < 10; i++) { float k = (float(i) + start) / 10. * 2. - 1., g_ = exp(-k * k * 3.); vec2 q = at + vec2(n.x * .016 + k * n.y * .006, k * reach + n.y * .012); b += pow(clamp(textureLod(uMirror, clamp(q, .002, .998), mix(2., .8, pool_)).rgb, 0., 3.), vec3(2.2)) * g_; sum += g_; }
      c = mix(c, c * mix(mix(.85, .62, uWet.z), .40, pool_), hard * uWet.x); c += b / sum * fr * mix(.55, 1.25, pool_) * hard * uWet.x * lift; }
    return tone(c);
  }
  /** The picture has a pixel for every half metre or two. Closer than that, the real material takes over the detail and the picture keeps the color. */
  float on_(vec2 m) { vec2 e = min(m - uWays.xy + vec2(0., uWays.w), uWays.xy + vec2(uWays.z, 0.) - m); return smoothstep(0., 130., min(e.x, e.y)); }
  vec3 underfoot(vec2 m, vec3 plain, float d) {
    int made = 0; float on = 0.; plain = asWas(plain);
    if (uScrub > 0.) { float clump = smoothstep(.40, .60, texture(uNoise, m / 173.).a * .55 + texture(uNoise, m / 61. + .3).a * .45), bush = smoothstep(.44, .60, texture(uNoise, m / 47. + .7).a * .6 + texture(uNoise, m / 13. + .1).a * .4), leaf = texture(uNoise, m / 5.1).a; // palmetto and low oaks where the aerial photo is too coarse: dark clumps with crisp edges on paler grass. The small ones fade by themselves with distance
      float green = smoothstep(.0, .05, plain.g - plain.b); plain *= mix(vec3(1.), mix(vec3(1.26, 1.20, 1.10), vec3(.50, .56, .50), bush * (.45 + .55 * clump)) * (.62 + .76 * leaf), uScrub * green * smoothstep(3500., 900., d) * (1. - uAbove)); }
    if (uRich > .5 && uBox.z > 0. && uAbove < 1.) { made = kindAt(m, picture(m, 3.)); vec3 w = made == 2 || on_(m) < .5 ? mix(plain, canopy(plain, m, d), mix(1., uGrow, uWild)) : plain; vec3 b = built(m, plain, d, made, on); plain = mix(w, b, made == 2 && uForest.x > .5 && uFall.x > 0. ? on * smoothstep(1100., 550., d) * (1. - uAbove) : on * (1. - uAbove)); if (on < .05) made = 0; if (made == 0 && uForest.z > 1.5) return plain; }
    float near = smoothstep(uReach.y, uReach.x, d); if (near <= 0.) return plain;
    float low = uLow01 * smoothstep(420., 40., d);
    vec2 wob = (texture(uNoise, m / 21.).ba - .5) * 3. + (texture(uNoise, m / 5.3 + .2).ba - .5) * 1.2;
    vec3 c = made > 0 ? plain : mix(plain, picture(m + wob * uFine, 0.) * uPhoto, low), soft_ = picture(m, 3.), soft = soft_ * uPhoto; if (made == 0) c = max(c + (c - soft) * .22 * near, c * .75);
    int k = made > 0 ? made : kindAt(m, soft_); float layer = float(k - 1), rough = k == 1 ? 1. : k == 2 ? 1.15 : k == 5 ? 1.2 : k == 6 ? mix(.55, .45, step(1., float(made))) : k == 3 ? .8 : .9;
    vec4 a = loose(m / 2.9, layer, m), b = loose(mat2(.6, .8, -.8, .6) * m / 11.3, layer, m + 31.), e = texture(uDetail, vec3(mat2(.8, -.6, .6, .8) * m / 41., layer)); // each size fades by itself once its grains are smaller than a pixel
    float l = (a.r - .5) * 1.15 + (b.r - .5) * .6 + (e.r - .5) * .45, tint = (a.g - .5) * .45 + (b.g - .5) * .4 + (e.g - .5) * .3;
    vec2 slope = (a.ba - .5) * 1.1 + (mat2(.6, -.8, .8, .6) * (b.ba - .5)) * .8; vec2 s = normalize(vec2(uLight.x, -uLight.z) + 1e-5);
    float patchy = texture(uNoise, m / 47.).b * .6 + texture(uNoise, m / 13. + .3).b * .4;
    c *= max(.25, 1. + near * rough * (l + dot(slope, s) * .55 + (patchy - .5) * .28)); c *= 1. + near * vec3(.55, -.3, -.1) * tint * rough;
    if (k == 1) c = mix(c, c * vec3(1.10, 1.03, .74), near * smoothstep(.5, .72, patchy) * .5);              // drier grass
    if (k == 7) { vec3 v = normalize(vRel); c = mix(c * .74, skyAt(vec3(v.x, abs(v.y), v.z)), near * .55 * pow(1. - min(abs(v.y), 1.), 4.)); } // wet, so it shines at a low angle
    return c;
  }
  void main() { vec2 m = vec2(vM.x, -vM.z); vec3 c = picture(m, 0.);
    float d = length(vRel) * 100.; c = underfoot(m, c, d) * mix(vec3(1.), uGrade, uSky * (1. - .8 * uRich));
    if (uForest.x < .5) { float crown = texture(uNoise, m / 820.).b * .55 + texture(uNoise, m / 1050. + .4).a * .45; c *= mix(1., .62 + crown * .76, uCrown * smoothstep(9000., 2500., d)); c = mix(c, c * vec3(.66, .56, .50), uCrown * uGrow * smoothstep(3600., 1200., d)); } // crown-sized shading; darker under the trees once they stand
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

/** Walls, roofs and landmarks. Surfaces by number: 0 plain, 1 brick, 2 stone, 3 concrete, 4 glass, 5 metal, 6 painted wood, 10 roof, 11 marble or cut stone, 12 glass, 13 metal, 14 paint, 15 a lamp, 16 bronze, 17 polished granite, 18 dull steel, 22 a walk of granite blocks, 23 honed granite. */
export const solid = {
  vertexShader: /* glsl */`in float aFoot; in vec4 aN, aC, aFace, aInfo; uniform float uEx, uSky, uSize; out vec3 vM, vRel, vN; out float vUp, vOpen; flat out vec4 vC, vFace, vInfo; flat out vec3 vStart;
    void main() { vM = vStart = position; vN = aN.xyz; vFace = aFace; vOpen = aFace.w; vC = aC; vInfo = aInfo; vUp = position.y - aFoot; vec4 w = ${POINT}; if (uSky < .4 && max(abs(position.x), abs(position.z)) > uSize * .502) w.xyz = vec3(clamp(position.xz, -uSize * .5, uSize * .5), 0.).xzy * ${U}; vRel = w.xyz - cameraPosition; gl_Position = projectionMatrix * viewMatrix * w; } // while the block stands alone, nothing floats beside it`,
  fragmentShader: /* glsl */`in vec3 vM, vRel, vN; in float vUp, vOpen; flat in vec4 vC, vFace, vInfo; flat in vec3 vStart; uniform float uWindows, uRich, uGlass; uniform sampler2DArray uScan; uniform sampler2D uMirror; uniform vec4 uWall, uMural, uFlood[6], uFloodLow[6]; uniform vec3 uFloodHigh[6]; uniform vec4 uPitch[4], uPitchSize[4]; uniform vec2 uRes; ${NIGHT}
    /** A photo scan laid around a shape from three sides. x: light and dark, y: worn. bump: which way its grain leans. */
    vec2 wrap(vec3 m, vec3 N, float size, float layer, out vec3 bump) { vec3 w = pow(abs(N), vec3(5.)); w /= w.x + w.y + w.z; vec4 x = texture(uScan, vec3(m.zy / size, layer)), y = texture(uScan, vec3(m.xz / size + .37, layer)), z = texture(uScan, vec3(m.xy / size + .71, layer)); x.zw -= .5; y.zw -= .5; z.zw -= .5;
      bump = (vec3(0., x.w, x.z) * w.x + vec3(y.z, 0., -y.w) * w.y + vec3(z.z, z.w, 0.) * w.z) * 2.; return x.xy * w.x + y.xy * w.y + z.xy * w.z; }
    ${LAWN}
    float hash(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
    float line(float x, float every, float wide) { float f = abs(fract(x / every + .5) - .5) * every, w = fwidth(x) + 1e-4; return smoothstep(wide + w, wide, f) * smoothstep(every * .55, every * .18, w); } // a joint, gone before it would flicker
    void main() {
      int kind = int(vC.a + .5), flags = int(vInfo.z + .5); vec3 V = normalize(vRel), N = normalize(vN), base = vC.rgb / 255.; base *= base; bool turf = kind == 38; if (turf) { kind = 0; vec2 m = vec2(vM.x, -vM.z); float tuft = texture(uNoise, m / 9.3 + .7).a * .30 + texture(uNoise, m / 2.3).a * .34 + texture(uNoise, m / .87 + .2).a * .36; base = lawnAt(m, .5) * (.52 + .96 * tuft); base = mix(base, vec3(.175, .165, .072) * (.7 + .6 * tuft), smoothstep(.56, .70, texture(uNoise, m / 17. + .15).b * .6 + tuft * .4) * .55); } vec3 grown = base;
      bool painted = kind > 49, astro = kind == 39; float gloss = float(kind - 50) / 13.; if (painted || astro) kind = 14; bool room = kind == 41, neon = kind == 40 || room, statue = kind == 37, lamplit = kind == 35 || statue, spray = kind == 36; if (statue) kind = 14; else if (lamplit) kind = 11; else if (spray) kind = 14; else if (neon) kind = 15; vec3 hue = base;
      bool wall = kind < 10 && vFace.z > 0.; vec3 flat_ = N; vec2 face = vFace.xy / 32767.;
      if (kind == 10 && vInfo.w > .5) { vec3 g = normalize(cross(dFdx(vM), dFdy(vM))); if (abs(g.y) < .5) { N = vec3(face.x, 0., face.y); kind = 3; } }                       // the inside of a raised roof edge
      else if (wall && (flags & 4) == 0) N = normalize(vec3(face.x, vN.y / max(length(vN.xz), .01), face.y));                                                             // walls use their stored direction, which stays steady through a long lens
      if (dot(N, V) > 0. && !wall) N = -N; flat_ = N;
      float d = length(vRel) * 100., low = smoothstep(0., 24., vUp), seed = vInfo.x, rough = .9, shine = .04, glass = 0., lampOn = 0., foot = 1., open_ = !wall && kind > 10 && vOpen > 0. ? vOpen / 32767. : 1.; open_ *= open_ * .35 + .65; vec3 glow = vec3(0.);
      vec2 T = wall ? vec2(-face.y, face.x) : normalize(vec2(-N.z, N.x) + 1e-5); float along = wall ? dot(vM.xz - vStart.xz, T) : dot(vM.xz, T), shade = sunny(vM, N);
      along = abs(along); vec2 g = vec2(along, vUp);
      float grime = texture(uNoise, vec2(along, vUp * .35) / 61. + seed * .13).b, fine = texture(uNoise, g / 7.3 + seed * .31).a;
      float close = uRich > .5 ? smoothstep(900., 60., d) : 0.; vec3 bump = vec3(0.); vec2 worn = vec2(.5);
      if (uRich > .5 && (wall ? kind < 4 : kind == 1 && abs(N.y) < .5)) { // a wall of brick, stone or concrete as a camera saw one
        vec4 a = texture(uScan, vec3(g / (kind == 1 ? wall ? 2.2 : 1.3 : 3.4) + seed * .37, kind == 1 ? 3. : kind == 3 ? 1. : 0.)), b = texture(uScan, vec3(g.yx / 13.7 + seed * .13, 0.)); base *= 1. + close * ((a.r - .5) * (kind == 1 ? 1.5 : 1.1) + (b.r - .5) * .7); base *= mix(vec3(1.), vec3(.86, .80, .72), clamp((b.g - .5) * 2.4, 0., 1.) * .6); N = normalize(N + (vec3(T.x, 0., T.y) * (a.b - .5) + vec3(0., 1., 0.) * (a.a - .5)) * 1.5 * close); rough = .85; }
      if (kind == 1 && uRich > .5) {} else if (kind == 1) { float course = line(g.y, .32, .03), row = floor(g.y / .32), joint = line(g.x + mod(row, 2.) * .42, .84, .03); base *= (.84 + .32 * mix(.5, hash(vec3(floor((g.x + mod(row, 2.) * .42) / .84), row, seed)), smoothstep(.4, .1, fwidth(g.y)))) * (1. - .22 * max(course, joint)); }
      else if (kind == 2) { float row = floor(g.y / .9), j = max(line(g.y, .9, .025), line(g.x + mod(row, 2.) * .8, 1.6, .025)); base *= (.965 + .07 * hash(vec3(floor((g.x + mod(row, 2.) * .8) / 1.6), row, seed)) * smoothstep(.6, .15, fwidth(g.y))) * (1. - .13 * j); rough = .75; }
      else if (kind == 3) { base *= 1. - .22 * max(line(g.y, vInfo.y * .1, .04), line(g.x, 6., .03)); rough = .8; }
      else if (kind == 5) { base *= .88 + .24 * smoothstep(-1., 1., sin(g.x * 15.7)) * smoothstep(.25, .08, fwidth(g.x)); rough = .38; shine = .35; }
      else if (kind == 6) { base *= 1. - .28 * line(g.y, .2, .02); rough = .7; }
      else if (kind == 10) { float pitched = step(1.5, vInfo.y); vec2 t = vec2(dot(vM.xz, normalize(vec2(-N.z, N.x) + 1e-4)), vM.y / max(sqrt(1. - N.y * N.y), .05)), f = vM.xz;
        if (pitched > .5 && vInfo.y < 4.5) { float course = floor(t.y / .17), at = t.x / .26 + mod(course, 2.) * .5, fw = max(fwidth(t.y), fwidth(t.x)), clear = smoothstep(.16, .03, fw), one = hash(vec3(floor(at), course, seed)); if (uRich < .5) base *= (.80 + .4 * hash(vec3(floor(t.x / .5 + mod(floor(t.y / .3), 2.) * .5), floor(t.y / .3), seed)) * smoothstep(.4, .1, fwidth(t.y))) * (1. - .25 * line(t.y, .3, .03)); else { // slates: thin courses, each lying over the one below
            float edge = fract(t.y / .17), streak = texture(uNoise, vec2(t.x / 1.3, t.y / 9.)).a, moss = texture(uNoise, f / 5.3 + .3).b; base *= mix(1., (.80 + .40 * one) * mix(.52, 1., smoothstep(0., .16, edge)) * (1. - .45 * line(at * .26, .26, .006)), clear) * (.72 + .56 * streak) * (.86 + .28 * moss); base = mix(base, base * vec3(.92, 1.02, .80), smoothstep(.5, .75, moss)); vec2 s1 = wrap(vM, N, 1.1, 0., bump); base *= 1. + (s1.x - .5) * 1.1 * close; N = normalize(N + bump * .5 * close); rough = .7; } }
        else if (pitched < .5) base *= (.72 + .56 * texture(uNoise, f / 43. + seed * .1).b) * (1. - .16 * max(line(f.x, 7., .06), line(f.y, 11., .06))) * (.92 + .16 * texture(uNoise, f / 3.1).a);                    // gravel and seams
        grime = .5; low = 1.; }
      else if (kind == 11 && uRich > .5) { // cut stone: courses of blocks that differ a little, rain streaks under every edge, soot where little sky is seen
        float row = floor(g.y / .61), bl = g.x + mod(row, 2.) * .6; bool up = abs(N.y) > .7; vec2 f = up ? vM.xz : g; if (up) { row = floor(f.y / 1.5); bl = f.x + mod(row, 2.) * .75; }
        float joint = up ? max(line(f.y, 1.5, .012), line(bl, 1.5, .012)) : max(line(g.y, .61, .010), line(bl, 1.2, .010)), near = smoothstep(.35, .06, fwidth(f.y)), one = hash(vec3(floor(bl / (up ? 1.5 : 1.2)), row, seed));
        float streak = texture(uNoise, vec2(g.x / 5.1, g.y / 90.)).a * .55 + texture(uNoise, vec2(g.x / 1.7, g.y / 37.) + .4).a * .45, blotch = texture(uNoise, f / 19. + .2).a, vein = texture(uNoise, f / 2.3).a;
        base *= (1. + (one - .5) * .08 * near) * (1. - .14 * joint * near) * (up ? 1. : .80 + .36 * smoothstep(.2, .72, streak)) * (.88 + .22 * blotch) * (.95 + .1 * vein); base *= mix(vec3(.80, .76, .70), vec3(1.), smoothstep(.10, .72, open_)); rough = .62; shine = .04;
        vec2 s1 = wrap(vM, N, 2.6, 0., bump); vec3 far_; vec2 s2 = wrap(vM + 7.3, N, 17., 0., far_); float stain = smoothstep(.52, .80, s2.y * .6 + s1.y * .4 + (1. - open_) * .08); base *= 1. + (s1.x - .5) * .80 * close + (s2.x - .5) * .75; base = mix(base, base * vec3(.62, .57, .50), stain * .75); // weather: pits, soot and rain marks
        N = normalize(N + (bump * .85 * close + far_ * .25)); }
      else if (kind == 16 || kind == 18) { vec2 q = vec2(vM.x + vM.z, vM.y * .55); vec3 fold = vec3(texture(uNoise, q * .11).g, texture(uNoise, q.yx * .17 + .3).g, texture(uNoise, q * .23 + vM.z * .1).g) - .5; N = normalize(N + fold * vec3(.7, .4, .7)); base *= kind == 16 ? mix(vec3(.85, .85, .85), vec3(1.05, 1.2, 1.05), texture(uNoise, q * .13).g) : vec3(.85 + .3 * texture(uNoise, q * .15).g); if (uCam < .5) base += around(reflect(V, N), .35) * .05; rough = kind == 16 ? .46 : .5; shine = kind == 16 ? .30 : .34;
        if (uRich > .5) { vec2 s1 = wrap(vM, N, kind == 16 ? 1.5 : 1.9, 2., bump), s2; vec3 b2; s2 = wrap(vM, N, .55, 0., b2); float held = smoothstep(.30, .85, open_), pat = smoothstep(.34, .62, s1.y * .55 + (1. - held) * .26 + max(N.y, 0.) * .12); // bronze goes green in folds and where rain runs, and stays brown where it is worn
          vec3 metal = kind == 16 ? vec3(.160, .112, .066) : vec3(.47, .48, .46), aged = kind == 16 ? vec3(.125, .160, .105) : vec3(.29, .30, .27); base = mix(metal, aged, pat) * (.80 + .7 * (s1.x - .5) + .6 * (s2.x - .5)) * mix(.62, 1.1, held); if (uCam > .5) { base *= kind == 18 ? vec3(.60, .61, .56) : vec3(.63, .73, .74); base *= .50 + 1.1 * smoothstep(.25, .75, s1.x * .6 + s2.x * .4); base *= mix(vec3(1.), kind == 16 ? vec3(.68, .84, .66) : vec3(.62, .60, .50), smoothstep(.45, .75, s1.y * .7 + (1. - held) * .35)); } rough = mix(kind == 18 ? .52 : .42, .76, pat); shine = mix(.22, .06, pat); N = normalize(normalize(vN) * (dot(normalize(vN), V) > 0. ? -1. : 1.) + (bump * .30 + b2 * .45) * close); } } // cast bronze and steel, worked by hand
      else if (kind == 17 || kind == 25 || kind == 26) { rough = .06; shine = .10; bool faces = kind == 25, plain = kind == 26; kind = 17; if (uRich > .5) { vec2 s1 = wrap(vM, N, .8, 4., bump); base *= 1. + (s1.x - .5) * 1.6 * close;
          if (faces) { float u = dot(vM.xz - vec2(uMural.x, -uMural.y), vec2(1., 0.)), top = uMural.z + uMural.w * u - vM.y; vec2 t = vec2(u / 5.1, top / 2.45 + .02); t.x = N.z > 0. ? -t.x : t.x; // soldiers etched into the polish, five metres of them and then again
            vec2 half_ = vec2(fract(t.x) * 2., t.y), x = dFdx(t) * vec2(2., 1.), y = dFdy(t) * vec2(2., 1.); vec4 q = textureGrad(uScan, vec3(fract(half_.x), half_.y, 6.), x, y); float etched = half_.x < 1. ? q.r : q.g, joint = smoothstep(.010, .004, abs(fract(u / 1.224 + .5) - .5) * 1.224);
            base += vec3(.088, .088, .086) * smoothstep(.10, .95, etched) * smoothstep(.0, .5, top) * smoothstep(2.45, 1.7, top) * smoothstep(80., 25., d); base *= 1. - .7 * joint; rough = mix(rough, .30, etched); foot = smoothstep(2.47, 2.36, top); }
          else if (!plain && abs(N.y) < .3 && vM.y > -50. && vUp > -90.) { float row = vM.y / .062, line_ = floor(row), across = dot(vM.xz, T) / .021, word = hash(vec3(floor(across / 13.), line_, 3.)); float px = fwidth(row); // the names: rows of small cut letters, not readable, five to a line
            float letter = step(.18, hash(vec3(floor(across), line_, 9.))) * step(.12, word) * smoothstep(.12, .3, fract(row)) * smoothstep(.88, .7, fract(row)), stroke = .55 + .45 * step(.5, hash(vec3(floor(across * 2.), floor(row * 4.), 5.))); float part = smoothstep(.0, .04, abs(fract(dot(vM.xz, T) / 1.02) - .5) - .035); base += vec3(.16, .155, .145) * mix(.30, letter * stroke, smoothstep(1.1, .25, px)) * part * smoothstep(.04, .10, open_) * smoothstep(60., 14., d); } } } // polished black granite
      else if (kind == 11) { base *= 1. - .10 * line(g.y, 1.2, .02); rough = .45; shine = .05; } else if (kind == 12) { rough = .03; glass = 1.; } else if (kind == 24) { // glass from floor to ceiling, in a frame of white steel
        float fw = max(fwidth(g.x), fwidth(vUp)), frame = max(line(g.x, 1.55, .045), max(line(vUp - .9, 2.05, .045), line(g.x, 6.2, .10))), one = hash(vec3(floor(g.x / 1.55 + .5), floor((vUp - .9) / 2.05 + .5), 3.)); frame = max(frame, .10); kind = frame > .5 ? 14 : 12; base = mix(base * (.6 + .8 * one * smoothstep(.8, .1, fw)), vec3(.66, .65, .62), frame); rough = mix(.03, .4, frame); glass = 1. - frame; } else if (kind == 13) { rough = .25; shine = .6; } else if (kind == 14) { rough = .35; if (painted) { rough = mix(.92, .14, gloss); shine = mix(.02, .06, gloss); vec2 s1 = wrap(vM, N, 1.7, 0., bump); base *= 1. + (s1.x - .5) * mix(.9, .25, gloss) * close; } if (astro) { rough = .95; shine = .01; vec2 m = vM.xz, q0 = vec2(vM.x, -vM.z), qx = dFdx(q0), qy = dFdy(q0); float tuft = texture(uNoise, m / 1.1).a * .5 + texture(uNoise, m / .37 + .3).a * .5, pass = texture(uNoise, m / 47.).b, worn_ = texture(uNoise, m / 13. + .6).a, chalk = 0., px = max(length(qx), length(qy)); vec2 way = uPitchSize[0].x > 0. ? uPitch[0].zw : vec2(1., 0.);
        float roll = dot(q0 - uPitch[0].xy, way), rw = length(vec2(dot(qx, way), dot(qy, way))) + 1e-4, seam = 0.; vec3 dry = vec3(1.18, 1.10, 1.30);
        for (int i = 0; i < 4; i++) { if (uPitchSize[i].x <= 0.) continue; vec2 u = uPitch[i].zw, v = vec2(-u.y, u.x), o = q0 - uPitch[i].xy, q = vec2(dot(o, u), dot(o, v)); vec4 z_ = uPitchSize[i]; vec2 w = vec2(length(vec2(dot(qx, u), dot(qy, u))), length(vec2(dot(qx, v), dot(qy, v)))) + 1e-4, thick = max(vec2(.055), w * .55); // painted lines: never thinner than the picture can show, only paler
          vec2 in_ = step(-thick, q) * step(q, z_.xy + thick), edge = min(abs(q), abs(q - z_.xy)); float cross_ = q.x > z_.w - .5 && q.x < z_.x - z_.w + .5 ? abs(fract((q.x - z_.w) / z_.z + .5) - .5) * z_.z : 1e3; edge.x = min(edge.x, cross_); vec2 on = clamp((thick - edge) / w + .5, 0., 1.) * mix(vec2(.50), vec2(1.), vec2(.055) / thick); chalk = max(chalk, in_.x * in_.y * max(on.x, on.y)); if (in_.x * in_.y > .5) { roll = q.x - z_.w; rw = w.x; } }
        float band = clamp(.5 + (abs(fract(roll / 9.144) - .5) - .25) * 9.144 / max(rw, .12), 0., 1.); seam = clamp(1. - abs(fract(roll / 4.572) - .5) * 4.572 / max(.018, rw * .6), 0., 1.) * min(1., .03 / rw);
        base *= (.62 + .76 * mix(.5, tuft, smoothstep(140., 20., d))) * (.90 + .20 * pass) * mix(vec3(.80, .86, .84), dry, band * .75 + .1 * worn_); base *= 1. - .5 * seam; base = mix(base, vec3(.60, .60, .57) * (.80 + .35 * tuft), chalk * .92);
        vec2 grain = m / .007; float crumb = hash(vec3(floor(grain), 4.)), blade = hash(vec3(floor(m / vec2(.004, .022)), 8.)), fine_ = smoothstep(.0075, .002, px); base *= mix(1., mix(.72, 1.34, blade), fine_ * .8); base = mix(base, vec3(.012, .012, .012), step(.84 - .10 * worn_, crumb) * fine_ * .7); // blades of plastic with black rubber between them
        vec2 turn_ = vec2(m.x * .8 - m.y * .6, m.x * .6 + m.y * .8); float clump = texture(uNoise, turn_ / .53).a * .55 + texture(uNoise, m / .31 + .17).a * .45, much = smoothstep(.075, .010, sqrt(length(qx) * length(qy))), low_ = smoothstep(.62, .22, uLight.y) * smoothstep(.4, 2., uSunC.r); clump = smoothstep(.30, .70, clump); base *= mix(1., .50 + 1. * clump, much * .85); // tufts and the rubber between them, seen from standing height
        base *= 1. + low_ * (vec3(.95, .62, .10) * mix(.40, smoothstep(.55, 1., clump), much) - vec3(.14, .14, .16)); // a low sun catches only the tips
        N = normalize(N + vec3(tuft - .5, 0., .5 - tuft) * .25 * smoothstep(40., 6., d)); } }
      if (uRich > .5 && wall && vFace.w > 40.) { // what gives a plain wall its scale: a cornice, a base of heavier stone, and bands between floors
        float under = vFace.w * .1 - vUp, px = fwidth(vUp) + .02, storey = vInfo.y * .1, keep = smoothstep(1.6, .3, px); float lip = smoothstep(1.0 + px, 1.0, under), gap = smoothstep(1.0, 1.0 + px, under) * smoothstep(1.7 + px, 1.5, under), belt = smoothstep(.22 + px, .22, abs(vUp - storey * 1.35)), shadowed = smoothstep(.22, .22 + px, storey * 1.35 - vUp) * smoothstep(.75 + px, .6, storey * 1.35 - vUp);
        if (kind != 4 && kind != 5) { base *= 1. + keep * (.16 * lip - .42 * gap + .14 * belt - .26 * shadowed); if (vUp < storey * 1.3) base *= 1. - .16 * keep * max(line(vUp, .75, .05), 0.); }
        base *= .90 + .2 * smoothstep(.3, .7, texture(uNoise, vec2(along / 4.3, vUp / 60.) + seed * .17).a); }
      if (uRich > .5 && (kind == 3 && !wall || kind == 20)) { vec2 s1 = wrap(vM, N, 3.4, 1., bump); base *= 1. + (s1.x - .5) * 1.2 * close; N = normalize(N + bump * .8 * close); }
      if (kind == 42) { // broken stone, as under rails: every stone a cell with its own tone, tilt and shadow, in two sizes
        vec2 m = vM.xz; float px = max(fwidth(m.x), fwidth(m.y)), tone_ = 0., gap = 0.; vec3 tilt = vec3(0.);
        for (int k = 0; k < 2; k++) { float size = k == 0 ? .062 : .19, there = smoothstep(size * .9, size * .22, px) * (k == 0 ? 1. : .55); if (there <= 0.) continue; vec2 q = m / size + float(k) * 7.3, o = floor(q), who = o; float a = 9., b = 9.;
          for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 c = o + vec2(x, y); vec2 h = vec2(hash(vec3(c, 1.)), hash(vec3(c, 2.))); float r = length((q - c - h) * vec2(1., .8 + .4 * h.x)); if (r < a) { b = a; a = r; who = c; } else b = min(b, r); }
          vec3 h = vec3(hash(vec3(who, 3.)), hash(vec3(who, 4.)), hash(vec3(who, 5.))); tone_ += (h.x * h.x * 1.5 - .5) * there; gap = max(gap, there * smoothstep(.16, .0, b - a)); tilt += vec3(h.y - .5, 0., h.z - .5) * there * 1.7; }
        float drift = texture(uNoise, m / 3.1).a * .5 + texture(uNoise, m / 13.).b * .5; base *= max(.12, (1. + tone_ * .95) * (1. - gap * .78)) * (.62 + .76 * drift) * mix(vec3(1.), vec3(1.10, .98, .84), smoothstep(.45, .7, texture(uNoise, m / 7.).a)); N = normalize(N + tilt); rough = .9; shine = .05; }
      else if (kind > 21) { // paving, laid the way its model is turned: blocks in rows across the walk, or slabs with thin joints
        vec2 way = normalize(face + 1e-5), p = vec2(dot(vM.xz, way), dot(vM.xz, vec2(-way.y, way.x))); vec2 s = texture(uScan, vec3(p / .47, 4.)).xy - .5, w = texture(uScan, vec3(p.yx / 7.3, 0.)).xy - .5; float near = smoothstep(30., 5., d);
        if (kind == 22) { vec2 t = p.yx / 2.1, x = dFdx(t), y = dFdy(t); float row = floor(t.y * 10. + .05); t.x += hash(vec3(row, 3., 7.)); if (mod(row, 10.) > 8.5) t.y -= .3; vec4 q = textureGrad(uScan, vec3(t, 5.), x, y); q.zw -= .5; // every row is slid along by its own amount, so the scan never shows twice
          float joint = 1. - smoothstep(.22, .55, q.y), stone = hash(vec3(row, floor(t.x * 10. + .5), 1.)), tone_ = hash(vec3(row, floor(t.x * 10. + .5), 5.)); base *= 1. + (q.x - .5) * 2.2 + s.x * 2.4 * near + w.x * .8 + (stone - .5) * .62; base *= mix(vec3(.96, .99, 1.04), vec3(1.05, 1., .93), tone_);
          base = mix(max(base, .012), vec3(.34, .31, .255) * (1. + s.x * 1.4 * near), joint * .8); base *= mix(1., .62, smoothstep(.25, .48, q.y) * smoothstep(.75, .5, q.y)); // sand between them, and a dark line where each block drops to it
          bump = vec3(-way.y * q.z - way.x * q.w, 0., way.x * q.z - way.y * q.w); N = normalize(N + bump * 2.6); rough = .97; shine = .02; }
        else { float up = step(.7, abs(N.y)), slab = floor(p.x / .92 + .5), joint = up * line(p.x + .46, .92, .005), one = hash(vec3(slab, 4., 2.)); base *= (1. + s.x * 2.4 * near + w.x * 1.2 + (one - .5) * .35 * up) * (1. - .7 * joint); vec3 b = vec3(0.); wrap(vM, N, .47, 4., b); N = normalize(N + b * .5 * near); rough = .8; shine = .04; } }
      if (kind > 10) { grime = mix(.5, grime, .15); fine = mix(.5, fine, .3); }
      base *= (.82 + .36 * grime) * (.93 + .14 * fine);

      vec3 sun = uSunC, sky = uCam > .5 ? mix(uAmbC * (.62 + .38 * N.y), around(normalize(N + vec3(0., .15, 0.)), .92), .6) : mix(uAmbC * (.62 + .38 * N.y), around(normalize(N + vec3(0., .15, 0.)), 1.) * dot(uAmbC, vec3(.8)), .35); float lit = max(dot(N, uLight), 0.) * shade, open = wall || kind > 10 ? .40 + .60 * low : 1.;
      if (uRich > .5 && !wall && kind > 10) open = .82 + .18 * low; open *= open_; vec3 c = base * (sun * lit * mix(open_, 1., .55) + sky * open + (uRich > .5 && !wall ? uSunC * .16 * open_ * (.6 - .4 * N.y) : vec3(0.)) + uSunC * max(uLight.y, 0.) * .07 * (1. - low) * float(wall)); // a little light comes back up from the street

      if ((flags & 1) == 1 && wall) { // windows, evenly spaced along each wall and set back into it
        float len = vFace.z / 10., tall = vFace.w / 10., storey = vInfo.y / 10.; bool curtain = kind == 4;
        float bays = max(1., floor(len / (curtain ? 1.7 : kind == 6 ? 3.6 : 2.9))), floors = max(1., floor(tall / storey)); vec2 cell = vec2(len / bays, tall / floors), p = g / cell, id = floor(p), f = fract(p) - .5, w = fwidth(p);
        vec2 half_ = curtain ? vec2(.47, .44) : kind == 3 ? vec2(.38, .27) : kind == 6 ? vec2(.17, .22) : vec2(.24, .29); if (uRich > .5 && !curtain && kind != 6) { float way = mod(seed, 5.); half_ = way < 1. ? vec2(.19, .33) : way < 2. ? vec2(.30, .27) : way < 3. ? vec2(.22, .38) : way < 4. ? vec2(.40, .25) : half_; } if (id.y < .5 && !curtain && floors > 2.) half_ = vec2(.40, .34);
        if (len < 1.6) half_ = vec2(0.);
        float clear = 1. - smoothstep(.22, .6, max(w.x, w.y)), deep = curtain ? .06 : .28;
        // where the line of sight meets the pane behind the opening, and whether the sun gets there past the edge
        vec3 NW = uRich > .5 ? flat_ : N; vec2 view = vec2(dot(V.xz, T), V.y) / max(-dot(V, NW), .12) * deep / cell, back = f + view * smoothstep(.3, .05, max(w.x, w.y)); vec2 ray = vec2(dot(uLight.xz, T), uLight.y) / max(dot(uLight, NW), .08) * deep / cell;
        vec2 aa = w * .6 + .004, o2 = smoothstep(half_ + aa, half_ - aa, abs(f)), i2 = smoothstep(half_ + aa, half_ - aa, abs(back)), s2 = smoothstep(half_ + aa, half_ - aa, abs(back + ray)); float hole = o2.x * o2.y, pane = hole * i2.x * i2.y, sunIn = s2.x * s2.y;
        float r1 = hash(vec3(id, seed)), r2 = hash(vec3(id.yx, seed + 9.)); glass = mix(half_.x * half_.y * 4. * .92, pane, clear);
        if (uRich > .5 && !curtain) { vec2 trim = smoothstep(half_ + .16 / cell + aa, half_ + .16 / cell - aa, abs(f)); float frame = trim.x * trim.y * (1. - hole) * clear, sill = step(f.y, -half_.y) ; c *= 1. + frame * .22; c *= 1. - .22 * clear * smoothstep(half_.x + .02, half_.x - .02, abs(f.x)) * smoothstep(half_.y + .5, half_.y + .16, -f.y) * step(half_.y, -f.y); }
        c = mix(c, c * mix(.42, .9, sunIn), (hole - pane) * clear);                                                              // the reveal
        float bar = curtain ? 0. : uRich > .5 ? max(max(smoothstep(.022 + aa.x, .022, abs(back.x)) * step(1., mod(seed, 4.)), smoothstep(.020 + aa.y, .020, abs(back.y - .06)) * step(1., mod(seed, 3.))), max(smoothstep(half_.x - .022 - aa.x, half_.x - .022, abs(back.x)), smoothstep(half_.y - .022 - aa.y, half_.y - .022, abs(back.y)))) * clear : max(smoothstep(.02 + aa.x, .02, abs(back.x)), smoothstep(.016 + aa.y, .016, abs(back.y - .06))) * clear; // the frame's cross bars
        vec3 room_ = mix(vec3(.018, .021, .026), vec3(.24, .22, .19), step(.62, r1) * smoothstep(half_.y * (r2 * 2. - 1.), half_.y * (r2 * 2. - 1.) + .03, back.y)) * (sky * 1.2 + sun * lit * sunIn * .35); // some blinds are half down
        vec3 M = normalize(NW + (vec3(r1, r2, hash(vec3(id, seed + 3.))) - .5) * (curtain ? mix(.035, .012, uGlass) : .02) * clear); vec3 R = reflect(V, M); float f0 = curtain ? uRich > .5 ? mix(.30, .50, uGlass) : .16 : mix(.07, .20, uGlass), fr = f0 + (1. - f0) * pow(1. - clamp(-dot(V, M), 0., 1.), 5.);
        vec3 seen = around(R, .12); seen = mix(seen, seen * mix(vec3(.32, .33, .36), vec3(.55, .56, .58), curtain ? uGlass : 0.), smoothstep(.12, -.06, R.y - .25 * (1. - low))); if (uGlass > 0.) { float g1 = dot(seen, vec3(.3, .6, .1)); seen = mix(seen, max(mix(vec3(g1), seen, .6) * 1.25, sky * (.20 + .42 * smoothstep(-.1, .6, R.y))), uGlass); }       // streets and other buildings near the horizon are darker than sky
        if (curtain) room_ = base * .16 * (sky + sun * lit * .3); float inside = 1., spandrel = 0.;
        if (uRich > .5) { // what is behind the glass: a room with its walls, floor and ceiling lamps, where the eye is near enough
          float in_ = clear * smoothstep(420., 220., d), tone_ = mix(hash(vec3(id, seed + 5.)), .5, curtain ? uGlass * .75 : 0.); vec3 to = vec3(dot(V.xz, T), V.y, max(-dot(V, NW), .05)), size = vec3(cell * (curtain ? vec2(2., 1.) : vec2(1.)), 4.5); vec2 at = back * cell; vec3 t3 = vec3((sign(to.x) * size.x * .5 - at.x) / (abs(to.x) < 1e-3 ? 1e-3 : to.x), (sign(to.y) * size.y * .5 - at.y) / (abs(to.y) < 1e-3 ? 1e-3 : to.y), size.z / to.z); float t = max(min(t3.x, min(t3.y, t3.z)), 0.); vec3 hit = vec3(at, 0.) + to * t;
          bool over = t3.y <= min(t3.x, t3.z), rear = t3.z < min(t3.x, t3.y); float lamp = over && to.y > 0. ? smoothstep(.10, .04, abs(fract(hit.z / 2.2) - .5)) * smoothstep(size.x * .42, size.x * .36, abs(hit.x)) : 0., deepness = hit.z / size.z;
          vec3 paint = mix(vec3(.50, .47, .42), vec3(.34, .36, .38), tone_) * (over ? to.y > 0. ? 1.25 : .42 : rear ? .9 : .72); float things = rear || !over ? smoothstep(-.10, -.16, hit.y / size.y + .24 * step(.35, hash(vec3(floor(hit.x * 1.3 + hit.z * 1.1), id.x, seed)))) : 0.; paint *= 1. - .6 * things;
          float blind = step(.55, r1) * smoothstep(-.01, .01, back.y / half_.y - (r2 * 1.7 - .9)) * (curtain ? 1. - .84 * uGlass : 1.); vec3 slat = vec3(.55, .52, .47) * (.80 + .2 * step(.5, fract(back.y * cell.y / .10))); vec3 day = paint * sky * (.34 * exp(-deepness * 2.2) + .03) + paint * lamp * .25; day = mix(day, slat * (sky * .62 + sun * lit * sunIn * .5), blind);
          room_ = mix(room_, day, in_); inside = mix(1., mix(dot(paint, vec3(.8)) * (.55 + .75 * smoothstep(-.5, .5, hit.y / size.y)) + lamp * 2.2, .55 + .15 * step(.5, fract(back.y * cell.y / .10)), blind), in_); inside *= .30 + .70 * tone_;
          if (curtain) { spandrel = smoothstep(.27 + aa.y, .27, f.y + .5) * step(.35, fract(seed * .37)); vec3 tint = mod(seed, 3.) < 1. ? vec3(.80, .95, 1.05) : mod(seed, 3.) < 2. ? vec3(1.) : vec3(1.08, 1., .88); seen *= tint * (.88 + .24 * tone_); room_ = mix(room_, base * (sky + sun * lit * .5) * .8, spandrel); }
        }
        vec3 g_ = mix(room_, seen, fr) ; g_ = mix(g_, (uRich > .5 ? mod(seed, 7.) < 3. ? vec3(.50, .49, .46) : mod(seed, 7.) < 5. ? vec3(.045, .045, .05) : vec3(.16, .12, .09) : base) * (sky + sun * lit * sunIn) * 1.1, bar * .8); c = mix(c, g_, glass);
        if (curtain && uGlass > 0.) { // slim fins stand out between the panes, wider the more they are seen from the side, and in some towers a pale edge of concrete at every floor
          float side_ = abs(dot(V.xz, T)) / max(-dot(V, NW), .12), fat = min(.045 + .055 * side_, .30), fin = max(smoothstep(fat + aa.x, fat, .5 + f.x), smoothstep(fat * .4 + aa.x, fat * .4, .5 - f.x)) * mix(1., .55, smoothstep(.2, .9, w.x)), way = mod(seed, 4.); vec3 lit_ = sky + sun * lit * .8, metal_ = way < 1. ? vec3(.30, .27, .23) : way < 2. ? vec3(.10, .105, .115) : way < 3. ? vec3(.24, .25, .26) : vec3(.15, .12, .095);
          float slab = way < 1. || way >= 2. && way < 3. ? smoothstep(.13 + aa.y, .13, .5 + f.y) : .6 * smoothstep(.08 + aa.y, .08, .5 + f.y); c = mix(c, metal_ * lit_, fin * .85 * uGlass); c = mix(c, vec3(.44, .425, .395) * lit_, slab * uGlass); glass *= 1. - max(fin * .85, slab) * uGlass; }
        vec3 S = reflect(V, M); c += sun * shade * glass * smoothstep(.9985, .9998, dot(S, uLight)) * 6.;
        float on = step(1. - uWindows * (uRich > .5 && curtain ? .45 : 1.), r1) * (.45 + .55 * r2); lampOn = glass * (1. - bar) * mix(uWindows * .72, on, clear); glow = mix(vec3(1., .66, .33), vec3(.95, .88, .74), step(.72, hash(vec3(seed, id.y, 7.))));
        glow *= mix(1., .55 + .7 * smoothstep(-half_.y, half_.y, back.y), clear);                                                 // brighter toward the ceiling lamps
        if (uRich > .5) { glow *= inside * .8; lampOn *= 1. - spandrel; }
      } else if (uCam > .5 && (kind >= 10 || kind == 5)) { // what it reflects, by how a real surface of its kind does: metals in their own color, the rest more the flatter you look at them
        vec3 R = reflect(V, N); if (R.y < 0. && kind != 17) R.y *= .7; float face_ = max(-dot(V, N), 0.), fr = pow(1. - face_, 5.) * (1. - rough * .85), hidden = smoothstep(.05, .75, open_ + (1. - rough) * .15); vec3 seen = around(R, rough) * mix(hidden, 1., kind == 12 ? 1. : .12);
        if (kind == 16 || kind == 18 || kind == 13 || kind == 5) { vec3 own = kind == 13 || kind == 5 ? base * 1.3 : base * (kind == 16 ? 2.6 : 1.25); c = c * (kind == 13 ? .35 : .62) + seen * mix(own, vec3(1.), fr) * (kind == 18 ? .55 : .85); }
        else if (kind == 12) { vec3 in_ = base * .2;
          if (abs(N.y) < .35 && d < 320.) { // a window of a drawn building: a room behind it, some with blinds, some with their lamps on
            vec2 cell = vec2(3.4, 3.6), p = vec2(dot(vM.xz, T), vUp) / cell, id = floor(p), at = (p - id - .5) * cell; vec3 key = vec3(id, floor(dot(vM.xz, N.xz) / 5.)); float r1 = hash(key), r2 = hash(key.yzx + 7.), r3 = hash(key.zxy + 3.), near = smoothstep(320., 180., d);
            vec3 to = vec3(dot(V.xz, T), V.y, max(-dot(V, N), .06)); to.xy += vec2(lessThan(abs(to.xy), vec2(1e-3))) * 2e-3; vec3 t3 = vec3((sign(to.xy) * cell * .5 - at) / to.xy, 5. / to.z); float t = max(min(t3.x, min(t3.y, t3.z)), 0.); vec3 hit = vec3(at, 0.) + to * t; bool over = t3.y <= min(t3.x, t3.z), rear = t3.z < min(t3.x, t3.y);
            float lamp = over && to.y > 0. ? smoothstep(.12, .05, abs(fract(hit.z / 2.4) - .5)) * step(abs(hit.x), 1.2) : 0., things = over ? 0. : smoothstep(-.7, -.9, hit.y + .8 * step(.4, hash(vec3(floor(hit.x * 1.3 + hit.z * 1.1), id)))), blind = step(.62, r1) * smoothstep(-.02, .02, at.y - cell.y * (r2 * .8 - .35));
            vec3 paint = mix(vec3(.50, .47, .42), vec3(.34, .36, .38), r3) * (over ? to.y > 0. ? 1.25 : .42 : rear ? .9 : .72) * (1. - .6 * things), day = paint * sky * (.30 * exp(-hit.z * .45) + .03) + paint * lamp * .25; vec3 slat = vec3(.52, .49, .44) * (.80 + .2 * step(.5, fract(at.y / .10)));
            in_ = mix(in_, mix(day, slat * (sky * .5 + sun * lit * .35), blind), near * step(dot(base, vec3(1.)), .5)); float on = step(1. - uWindows, r2); lampOn = on * near * (1. - fr) * .8; glow = vec3(1., .74, .44) * mix(dot(paint, vec3(.8)) * (.55 + .2 * hit.y) + lamp * 2.2, .6 * (.8 + .2 * step(.5, fract(at.y / .10))), blind) * (.3 + .7 * r3);
            seen = mix(seen, around(reflect(V, normalize(N + (vec3(r1, r2, r3) - .5) * .03)), .06), near); }
          c = mix(in_, seen, .08 + .92 * fr); }
        else if (kind == 17) { float on = uWall.w * step(abs(dot(vM.xz, uWall.xy) - uWall.z), .12); fr = .06 + .94 * pow(1. - face_, 4.); // black granite, polished until it is a mirror
          if (on > 0.) { vec2 at = gl_FragCoord.xy / uRes, off = (vec2(texture(uNoise, g / 1.9).a, texture(uNoise, g / 1.7 + .4).a) - .5) * .004; at.x = 1. - at.x; vec3 m = vec3(0.); for (int i = 0; i < 4; i++) m += textureLod(uMirror, clamp(at + off + vec2(float(i & 1) - .5, float(i >> 1) - .5) * .0022, .001, .999), 1.).rgb; seen = mix(seen, pow(m * .25, vec3(2.2)), on); }
          c = c * (1. - fr * .8) + seen * fr; c = mix(base * .5, c, foot); } // the dark joint where a wall meets the paving
        else c = c * (1. - (shine + fr) * .5) + seen * (shine + fr) * .8;
        vec3 H = normalize(uLight - V); float p = exp2(9. * (1. - rough)); c += sun * lit * pow(max(dot(N, H), 0.), p) * shine * p * .06;
      } else if (kind >= 10 || kind == 5) { vec3 R = reflect(V, N); float fr = shine + (1. - shine) * pow(1. - clamp(-dot(V, N), 0., 1.), 5.) * (1. - rough * .7); vec3 seen = around(R, rough); if (kind == 12) c = mix(base * .2, seen, .12 + .88 * fr); else if (kind == 13 || kind == 5) c = mix(c, seen * mix(vec3(1.), base * 1.6, .7), fr * .8); else c = mix(c, seen, fr * .35);
        vec3 H = normalize(uLight - V); float p = exp2(9. * (1. - rough)); c += sun * lit * pow(max(dot(N, H), 0.), p) * shine * p * .06; }
      float dark = smoothstep(.0, .3, uWindows), flood = smoothstep(.05, .75, uWindows) * (.62 + .22 * N.x + .16 * N.z) * clamp(1.15 - N.y, .12, 1.); if (uRich > .5) flood *= kind > 15 ? .3 : .62;
      float thrown = 0.; vec3 lamp_ = vec3(0.); if (uRich > .5) { // colored floodlights around a building, and the lamps in the street
        for (int i = 0; i < 6; i++) { if (uFlood[i].w <= 0.) continue; vec2 o = vM.xz - uFlood[i].xy; float r = length(o), t = (vM.y - uFloodLow[i].w) / max(uFlood[i].z, .1), w_ = smoothstep(uFlood[i].w, uFlood[i].w * .85, r) * smoothstep(1.12, 1., t); if (w_ <= 0.) continue;
          vec2 out_ = o / max(r, .01); lamp_ += mix(uFloodLow[i].rgb, uFloodHigh[i], smoothstep(.1, .9, t)) * w_ * open_ * clamp(.26 + .74 * max(dot(N.xz, out_), 0.) - .30 * N.y, .04, 1.2); thrown = max(thrown, w_); }
        if (uNightBox.z > .5) { vec2 m = vec2(vM.x, -vM.z); if (inNight(nightAt(m).xy) > .5) { thrown = 1.; lamp_ += lamps(m, vUp, N) * (.35 + .65 * open_); } } c += base * lamp_ * (1. - glass * .85); }
      if ((flags & 2) == 2 && kind != 15) c += (1. - thrown) * base * vec3(1., .80, .56) * flood * (.95 * exp(-vUp / 45.) + .25) * (wall || kind > 10 ? 1. : .6) * (.75 + .25 * grime); // lamps at its foot after dark
      if (kind == 18 && uCam > .5) c += base * vec3(1., .74, .44) * 3.6 * dark * exp(-max(vUp, 0.) / .5) * (.55 + .45 * abs(N.z)) * (.6 - .4 * N.y); // the small lights at the feet of the soldiers
      if (turf) c = grown * (uSunC * (max(uLight.y, 0.) * 1.35 + .10) * mix(.25, 1., shade) + uAmbC * 1.25) * (1. - .28 * smoothstep(.9, .2, shade)); // the same grass as around it
      if (statue) { float o = clamp(vOpen / 32767. * 2.3, 0., 1.); c = base * (.10 + .90 * o) * (sky * .4 + vec3(1., .84, .66) * dark * (.10 + .95 * max(dot(N, normalize(vec3(.62, .66, .25))), 0.) + .25 * max(N.y, 0.))); } else if (lamplit) c += base * vec3(1., .74, .50) * .8 * dark * open_ * (.45 + .55 * max(N.y, 0.) + .25 * abs(N.x)); else if (spray) c = base * (sky * .9 + sun * .35);
      c = tone(c) + glow * lampOn * dark * (uCam > .5 ? 2.5 : 1.55); if (kind == 15) c = mix(tone(base), vec3(1.6, 1.25, .8), dark) * (uCam > .5 ? 1.9 : 1.); if (neon) { float strong = uCam > .5 ? 1.75 : 1.25;
        if (room) { vec2 t_ = vec2(dot(vM.xz, normalize(vec2(-N.z, N.x) + 1e-5)), vM.y), one = floor(t_ / vec2(2.9, 3.7)); float tone_ = hash(vec3(one, 3.)), blind = step(.55, hash(vec3(one, 9.))), px = fwidth(t_.y) + 1e-4; // somebody's window: brighter or darker, warm or cool, with blinds or things on the sill
          hue *= mix(vec3(1.12, .92, .68), vec3(.92, 1., 1.06), smoothstep(.55, .8, hash(vec3(one, 5.)))) * (.22 + .78 * tone_) * (.72 + .56 * texture(uNoise, t_ / vec2(5.1, 7.3)).a) * (1. - blind * .30 * step(.5, fract(t_.y / .11)) * smoothstep(.09, .03, px)); strong = 1.02; }
        c = mix(tone(hue * .5), pow(hue, vec3(1. / 2.2)) * strong, dark); }
      outC = vec4(haze(c, vRel), 1.); }`,
};

/** Grass around a photo spot: blades that bend, lighter toward their tips, gone where they would be finer than a pixel. */
export const grass = {
  vertexShader: /* glsl */`precision highp float; precision highp sampler2DShadow; precision highp sampler2DArray; in vec4 aG; uniform float uSize, uCrisp; uniform sampler2D uNoise; uniform sampler2DShadow uShadeNear; uniform mat4 uToNear; uniform vec2 uShadeOn; uniform vec4 uHero; uniform vec3 uLight; out vec3 vRel, vC, vN; out float vT, vSun; out vec3 vLamp; ${LAWN} ${NIGHT}
    float h1(float x) { return fract(sin(x * 91.17) * 4753.5453); }
    void main() {
      float bush = step(1., aG.w), one = fract(aG.w), k = position.z, a = h1(one * 13.1 + k * 1.7) * 6.2831853, r = h1(one * 7.7 + k * 3.1); vec3 foot = aG.xyz * ${U}; float d = distance(foot, cameraPosition) * 100.;
      float tall = mix(mix(.055, .125, h1(one + .37)) * (.7 + .6 * h1(k + one * 5.)), mix(.08, .20, h1(one + k * .7)), bush) * smoothstep(46., 26., d), wide = mix(max(.0042, d * .00062), max(.016, d * .0011), bush), t = position.y;
      vec2 way = vec2(cos(a), sin(a)), side = normalize(vec2(-(foot.z - cameraPosition.z), foot.x - cameraPosition.x) + 1e-6); side = normalize(mix(vec2(-way.y, way.x), side, .6)); float lean = mix(.55, .9, bush) * tall * (.3 + r);
      vec3 w = aG.xyz + vec3(way.x, 0., way.y) * (mix(.10, .20, bush) * sqrt(r) + lean * t * t) + vec3(side.x, 0., side.y) * position.x * wide + vec3(0., tall * t * (1. - .25 * t * r), 0.);
      vec3 s = (uToNear * vec4(aG.xyz + vec3(0., .4, 0.), 1.)).xyz; vSun = uShadeOn.x > 0. && min(min(s.x, s.y), min(1. - s.x, 1. - s.y)) > .02 ? texture(uShadeNear, s) : 1.;
      vec2 m = vec2(aG.x, -aG.z); vC = mix(lawnAt(m, .5) * (.75 + .6 * h1(one * 3. + k)), mix(vec3(.030, .062, .022), vec3(.075, .118, .034), h1(one * 3. + k)), bush); vC = mix(vC, vC * vec3(1.55, 1.25, .75), step(.9, h1(one * 9. + k * 2.)) * (1. - bush)); // some dry blades
      vLamp = uNightBox.z > .5 ? lamps(m, .1, vec3(0., 1., 0.)) : vec3(0.); vT = t; vN = normalize(vec3(way.x * .5, 1., way.y * .5)); vRel = w * ${U} - cameraPosition; gl_Position = projectionMatrix * viewMatrix * vec4(w * ${U}, 1.); }`,
  fragmentShader: /* glsl */`in vec3 vRel, vC, vN; in vec3 vLamp; in float vT, vSun; void main() { float through = pow(max(dot(normalize(vRel), uLight), 0.), 3.); vec3 c = vC * (uSunC * (max(dot(normalize(vN), uLight), 0.) * 1.25 + through * 1.4 * vT) * mix(.10, 1., vSun) + uAmbC * 1.2 + vLamp * .9) * mix(.42, 1.35, vT); outC = vec4(haze(tone(c), vRel), 1.); }`,
};

/** A whole tree close to the spot: see scannedTree() in near.js. Squares that face the eye show sprays of leaves from the last row of tex/trees-real.webp. */
export const hero = {
  vertexShader: /* glsl */`precision highp float; precision highp sampler2DShadow; in vec4 aP, aS, aC, aK; in vec3 aN; in vec2 aQ; uniform vec3 uLight; uniform sampler2DShadow uShadeNear; uniform mat4 uToNear; uniform vec2 uShadeOn; out vec3 vRel, vN, vO; out vec2 vQ; out float vSun, vDeep; flat out vec4 vK, vC; flat out vec3 vA, vB;
    void main() { float c = cos(aS.y), s = sin(aS.y); mat3 turn = mat3(c, 0., -s, 0., 1., 0., s, 0., c); vec3 big = vec3(aS.x, aP.w, aS.x), at = turn * (position * big); vec3 w = aP.xyz + at; w.y -= .04 * aP.w; vN = turn * (aN / (aK.x < .5 ? big : vec3(1.))); vQ = aQ; vK = aK; vC = aC; vO = position * big; float size = clamp(aK.w, .016, .030) * sqrt(aS.x * aP.w) * 2.3; vA = vB = vec3(0.);
      if (aK.x > .5) { vec3 F = normalize(cameraPosition - w * ${U}), tilt = vec3(fract(aK.y * 57.), fract(aK.y * 131.), fract(aK.y * 271.)) - .5; F = normalize(F + tilt * .9); vec3 R = normalize(cross(vec3(0., 1., 0.), F)), Up = cross(F, R); float a = (fract(aK.y * 17.) - .5) * 2.6; vA = R * cos(a) + Up * sin(a); vB = Up * cos(a) - R * sin(a); w += (vA * aQ.x + vB * aQ.y) * size * (.8 + .5 * fract(aK.y * 7.)); }
      vec3 q0 = (position - vec3(0., .60, 0.)) / vec3(.50, .40, .50), l0 = vec3(uLight.x * c - uLight.z * s, uLight.y, uLight.x * s + uLight.z * c) / vec3(.50, .40 * aP.w / aS.x, .50); // how much of its own crown the sun has to come through
      float A = dot(l0, l0), B = dot(q0, l0), C = dot(q0, q0) - 1., D = B * B - A * C; vDeep = D > 0. ? max(0., (-B + sqrt(D)) / A) * length(l0) : 0.;
      vec3 q = (uToNear * vec4(aP.xyz + at + uLight * aS.x * .75, 1.)).xyz; vSun = uShadeOn.x > 0. && min(min(q.x, q.y), min(1. - q.x, 1. - q.y)) > .02 ? texture(uShadeNear, q) : 1.;
      vRel = w * ${U} - cameraPosition; gl_Position = projectionMatrix * viewMatrix * vec4(w * ${U}, 1.); }`,
  fragmentShader: /* glsl */`in vec3 vRel, vN, vO; in vec2 vQ; in float vSun, vDeep; flat in vec4 vK, vC; flat in vec3 vA, vB; uniform vec3 uLeaf; uniform vec4 uHero, uForest; uniform sampler2D uTrees; uniform sampler2DArray uScan;
    float grain(vec2 p) { return fract(52.98 * fract(dot(p, vec2(.0671, .00584)))); }
    void main() { if (grain(gl_FragCoord.xy) > uHero.w * 1.02) discard; vec3 V = normalize(vRel), N = normalize(vN), c; float own = exp(-vDeep * .8), sun = vC.a * mix(.15, 1., vSun) * own;
      if (vK.x < .5) { if (dot(N, V) > 0.) N = -N; vec2 u = abs(N.x) > abs(N.z) ? vO.zy : vO.xy; vec4 b = texture(uScan, vec3(u / vec2(.55, 2.6), 0.)), e = texture(uScan, vec3(u.yx / vec2(3.1, 1.3) + .4, 0.)); N = normalize(N + vec3(b.b - .5, 0., b.b - .5) * 1.6);
        c = vec3(.215, .165, .112) * clamp(.35 + 1.9 * (b.r - .28) + .8 * (e.r - .5), .12, 1.7); c = tone(c * (uSunC * max(dot(N, uLight), 0.) * mix(sun, vC.a * vSun, smoothstep(.4, .25, vO.y / 14.)) + uAmbC * (.42 + .30 * N.y))); outC = vec4(haze(c, vRel), 1.); return; }
      vec2 at = (vec2(floor(fract(vK.y * 23.) * 4.), 0.) + vQ * .485 + .5) / (uForest.x > .5 ? vec2(8., 4.) : vec2(4.)); vec4 t = texture(uTrees, at, -.6); float a = clamp((t.a * 1.25 - .5) / max(fwidth(t.a), .10) + .5, 0., 1.); if (a < .05) discard;
      vec2 n = t.gb * 2. - 1.; vec3 M = normalize(vA * n.x + vB * n.y + cross(vA, vB) * sqrt(max(.05, 1. - dot(n, n)))); if (dot(M, V) > 0.) M = -M; vec3 L = normalize(M + N * .55);
      float leaf = smoothstep(.22, .32, t.r), shade = clamp((t.r - .30) / .70, 0., 1.); shade = shade * shade * 2.1; float hull = clamp(vK.z, 0., 1.), lit = max(dot(L, uLight) * .8 + .2, 0.), through = (pow(max(dot(V, uLight), 0.), 3.) * .8 + .22) * max(0., .5 - dot(M, uLight) * .5);
      vec3 own_ = vC.rgb * uLeaf; own_ = mix(own_, vec3(dot(own_, vec3(.3, .6, .1))), uForest.x > .5 ? 0. : .22) * 1.35; vec3 base = mix(vec3(.10, .08, .06), own_ * (.80 + .35 * fract(vK.y * 91.)) * mix(vec3(1.), vec3(1.16, 1.06, .78), smoothstep(.8, 1., fract(vK.y * 37.))), leaf); float ao = mix(.35, 1.1, hull) * (.22 + 1.1 * shade); if (uCrisp > 0.) { float leaves = texture(uNoise, vQ * .9 + fract(vK.yy * vec2(13., 29.))).a, dark = smoothstep(.32, .62, leaves); ao *= mix(1., mix(.40, 1.25, dark) * mix(.55, 1.1, hull), uCrisp * leaf); base *= mix(vec3(1.), mix(vec3(.60, .70, .72), vec3(1.08, 1.02, .82), dark), uCrisp * leaf); base *= mix(vec3(1.), vec3(.60, .66, .85), uCrisp * leaf * smoothstep(1.05, 1.25, base.g / max(base.r, .001))); sun *= mix(1., mix(.45, 1.12, dark), uCrisp * leaf); }
      vec3 H = normalize(uLight - V); c = base * (uSunC * (lit * (.35 + 1.05 * shade) + through * vec3(1.15, 1.25, .5) * leaf * 1.3) * sun + uAmbC * (.66 + .34 * L.y) * ao); c += uSunC * sun * leaf * pow(max(dot(L, H), 0.), 24.) * .05 * shade; c += uAmbC * leaf * ao * (.018 + .10 * pow(1. - clamp(-dot(M, V), 0., 1.), 3.)); /* and the sky shines on them */ c = tone(c); outC = vec4(haze(c, vRel), a); }`,
};

/** A tree is one card showing a picture from tex/trees.webp: shade, two parts of the surface direction, and cover. */
const TREE = /* glsl */`in vec4 aP, aS, aC; uniform float uEx, uGrow; uniform vec4 uHero, uForest; uniform vec2 uHeroWay; out float vWhole; out vec2 vT, vP; flat out vec3 vEye; out vec4 vC; out vec3 vRel, vR, vF; flat out vec3 vUp; out float vV;`;
/** The picture of a tree: one of sixteen, or in a forest two heights of the eye mixed. vT is then a place within the picture. */
const PICTURE = /* glsl */`flat in vec3 vEye; uniform vec4 uForest; vec2 cell(float row) { return (vec2(vEye.x, 3. - row) + vT) / vec2(8., 4.); }
    vec4 tree(float sharp) { if (uForest.x < .5) return texture(uTrees, vT, sharp); vec4 a = texture(uTrees, cell(vEye.y), sharp), b = texture(uTrees, cell(vEye.y + 1.), sharp); return mix(a, b, vEye.z); }`;
const CARD = (scale, extra = '') => /* glsl */`
      vec3 foot = vec3(aP.x, aP.y * uEx, aP.z) * ${U}, F = normalize(cameraPosition - foot - vec3(0., aP.w * .5 * ${U}, 0.)); float d = distance(foot, cameraPosition) * 100.; ${extra}
      float g = ${scale}; vec3 R = normalize(vec3(F.z, 0., -F.x) + 1e-6), up = normalize(vec3(0., 1., 0.) - F * F.y * .62);
      vec3 w = foot + (R * position.x * aS.x * .515 + vec3(0., aP.w * .5, 0.) + up * (position.y - .5) * aP.w * 1.02) * g * ${U};
      vP = position.xy; vT = (vec2(mod(aS.y, 4.), 3. - floor(aS.y / 4.)) + vec2(position.x * aS.w * .488 + .5, position.y * .992 + .004)) / 4.; vC = aC; vV = aS.z / 31.; vR = R * aS.w; vF = F; vRel = w - cameraPosition; gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.);
      vEye = vec3(0.); vUp = up; if (uForest.x > .5) { // pictures from three heights of the eye, see dev/forest.py: the card stands square to the view, and is as tall as the tree looks from there
        float e = asin(clamp(F.y, 0., 1.)), tall = aP.w * cos(e) + aS.x * sin(e), row = clamp((degrees(e) + (fract(aS.z * .37) - .5) * 9. - 4.) / 38., 0., 1.999); vUp = normalize(cross(F, R)); vEye = vec3(mod(aS.y, 8.), floor(row), smoothstep(.30, .70, fract(row)));
        w = foot + (vec3(0., aP.w * .5, 0.) + R * position.x * aS.x * .515 + vUp * (position.y - .5) * tall * 1.02) * g * ${U}; vT = vec2(position.x * aS.w * .485 + .5, position.y * .97 + .015); vRel = w - cameraPosition; gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.); }
      vec2 to = aP.xz - uHero.xy; vWhole = uHero.w > 0. && aS.y < 6.5 && aP.w > 4. && length(to) < uHero.z && dot(to, uHeroWay) > length(to) * .42 ? uHero.w : 0.;`; // drawn whole instead, see near.js
// texture, not textureLod: Direct3D has no textureLod for a shadow map outside a fragment shader, and Windows then loses the whole canvas (dev/direct3d.mjs)
export const trees = {
  vertexShader: /* glsl */`precision highp sampler2DShadow; ${TREE} uniform sampler2DShadow uShadeNear; uniform mat4 uToNear; uniform vec2 uShadeOn; uniform vec3 uLight; out float vSun;
    void main() { ${CARD('uGrow * (uForest.z > 2.5 ? smoothstep(12., 48., d) : smoothstep(5., 22., d)) * smoothstep(5200., 3800., d)')} // never fills the lens
      vec3 s = (uToNear * vec4(aP.x + R.x * position.x * aS.x * .4 + uLight.x * aS.x * .55, aP.y + (.25 + .7 * position.y) * aP.w + uLight.y * aS.x * .55, aP.z + R.z * position.x * aS.x * .4 + uLight.z * aS.x * .55, 1.)).xyz;
      vSun = uShadeOn.x > 0. && min(min(s.x, s.y), min(1. - s.x, 1. - s.y)) > .02 ? texture(uShadeNear, s) : 1.; }`,
  fragmentShader: /* glsl */`in vec2 vT, vP; in vec4 vC; in vec3 vRel, vR, vF; in float vV, vSun, vWhole; flat in vec3 vUp; uniform sampler2D uTrees; uniform vec3 uLeaf; ${PICTURE}
    void main() { if (vWhole > 0. && fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584)))) < vWhole * 1.02) discard; vec2 px = vT * float(textureSize(uTrees, 0).x) / (uForest.x > .5 ? 8. : 1.); float lod = max(0., .5 * log2(max(dot(dFdx(px), dFdx(px)), dot(dFdy(px), dFdy(px)))));
      vec4 t = tree(-.35); float a = t.a * (1. + lod * .22); a = clamp((a - .5) / max(fwidth(a), .08) + .5, 0., 1.); if (a < .03) discard;
      vec2 n = t.gb * 2. - 1.; vec3 F = normalize(vF), R = normalize(vR), Up = normalize(cross(F, R)); if (Up.y < 0.) Up = -Up; if (uForest.x > .5) Up = vUp; vec3 N = normalize(R * n.x + Up * n.y + F * sqrt(max(.05, 1. - dot(n, n))));
      float leaf = smoothstep(.25, .32, t.r), shade = clamp((t.r - .30) / .70, 0., 1.); if (uCam > .5) shade = mix(shade, shade * shade * 1.9, .7); float grain = texture(uNoise, vT * 9. + vV).a; vec3 c;
      if (vC.a < 0.) c = vC.rgb * mix(.5, .45 + 1.05 * shade * (.72 + .5 * dot(N, uLight)) + .2 * vP.y, leaf) * (.80 + vV * .42);              // color, with its light, from the picture of the ground
      else {
        float sun = vC.a * vSun, facing = max(dot(N, uLight), 0.), through = pow(max(dot(normalize(vRel), uLight), 0.), 3.) * .55 + .16;               // leaves glow when the sun is behind them
        vec3 base = mix(vec3(.13, .105, .082) * (t.r * 4.), vC.rgb * uLeaf * (.80 + vV * .45) * (.82 + .36 * grain), leaf); if (uForest.x > .5) { base *= .92; if (uForest.z > 2.5) base *= mix(clamp(.12 + 9. * dot(vC.rgb, vec3(.3, .6, .1)), 0., 1.), 1., leaf); /* no pale wood in a black spruce */ float turn = texture(uNoise, vT * 1.7 + vV * 3.).b - .5; base = mix(base, base * vec3(1. + turn * .7, 1. - turn * .35, 1.), leaf); sun *= mix(1., mix(.22, 1.1, smoothstep(.05, .62, vP.y)), 1. - vEye.y); } /* a wood is dark below its crowns */ else if (uCam > .5) base = mix(base, vec3(dot(base, vec3(.3, .6, .1))), .22) * 1.30;
        float ao = mix(.6, shade, leaf); if (uCrisp > 0. && uForest.x < .5) { float leaves = texture(uNoise, vT * vec2(19., 23.) + vV * 5.).a, twigs = texture(uNoise, vT * vec2(7., 8.) + vV * 2.).a, dark = smoothstep(.30, .62, leaves * .6 + twigs * .4); ao *= mix(1., mix(.30, 1.30, dark), uCrisp * leaf); base *= mix(vec3(1.), mix(vec3(.62, .70, .72), vec3(1.10, 1.04, .80), dark), uCrisp * leaf); base *= mix(vec3(1.), vec3(.60, .66, .85), uCrisp * leaf * smoothstep(1.05, 1.25, base.g / max(base.r, .001))); sun *= mix(1., mix(.45, 1.15, dark), uCrisp * leaf); } /* single leaves and the gaps between them */ c = tone(base * (uSunC * (facing * (.35 + ao) + through * leaf * (.3 + ao)) * mix(.16, 1., sun) + uAmbC * (.62 + .38 * N.y) * (.25 + 1.05 * ao) * (uForest.x > .5 ? 1.3 : 1.)));
        if (uForest.x > .5) c = max(mix(vec3(dot(c, vec3(.3, .6, .1))) * vec3(1.02, .99, 1.), c, mix(.42, 1.34, smoothstep(.15, .9, uSunC.x))), 0.); // colors fade once the sun is down
      }
      outC = vec4(haze(c, vRel), a); }`,
};

/** What casts shadows, seen from the sun. */
export const casters = {
  plain: { vertexShader: `void main() { gl_Position = projectionMatrix * viewMatrix * vec4(position * ${U}, 1.); }`, fragmentShader: 'void main() { outC = vec4(1.); }' },
  trees: { vertexShader: `${TREE.replace('uniform float uEx, uGrow;', 'const float uEx = 1.;')} void main() { ${CARD('1.')} }`, fragmentShader: `in vec2 vT; uniform sampler2D uTrees; ${PICTURE} void main() { if (tree(0.).a < .4) discard; outC = vec4(1.); }` },
};

/** Smoke or exhaust, there on the way in and gone before the photo opens. */
export const trail = {
  vertexShader: /* glsl */`in vec3 aDir, aSide; uniform float uEx, uJet; out vec3 vRel, vK; void main() { vec4 w = ${POINT}; vec3 v = w.xyz - cameraPosition; float age = 1. - aSide.y / aSide.z, wide = mix(5., 26., sqrt(uJet > .5 ? 1. - age : age)) + length(v) * 100. * .0011; w.xyz += normalize(cross(aDir, v)) * aSide.x * wide * ${U}; vRel = w.xyz - cameraPosition; vK = vec3(aSide.x, aSide.y, age); gl_Position = projectionMatrix * viewMatrix * w; }`,
  fragmentShader: /* glsl */`in vec3 vRel, vK; uniform float uTrailA, uJet; void main() { float n = texture(uNoise, vec2(vK.y / 420., vK.x * .09 + .3)).a * .6 + texture(uNoise, vec2(vK.y / 130., vK.x * .2)).a * .4, e = 1. - vK.x * vK.x; float a = smoothstep(.05, .9, e * (.55 + n)) * mix(1., .45, vK.z) * smoothstep(0., .04, vK.z) * uTrailA;
    vec3 c = tone(vec3(.82) * (uSunC * .32 + uAmbC) * (.75 + .5 * n)); if (uJet > .5) c = mix(c, vec3(1.7, 1.1, .5), smoothstep(.985, 1., 1. - vK.z)); outC = vec4(haze(c, vRel), a * .72); }`,
};

/** An aircraft in the air: painted or coated skin, tinted glass, burnt metal. Its own metres in vM, nose toward +y. */
export const jets = {
  how: { side: 2 },
  vertexShader: /* glsl */`in vec4 aN, aC; out vec3 vM, vN, vL, vRel; out float vOpen; flat out vec4 vC; uniform vec4 uRotor; uniform float uTurn; void main() { vec3 at = position, n = aN.xyz; if (uRotor.w > 0. && at.z > uRotor.z && distance(at.xy, uRotor.xy) < uRotor.w) { mat2 r = mat2(cos(uTurn), sin(uTurn), -sin(uTurn), cos(uTurn)); at.xy = uRotor.xy + r * (at.xy - uRotor.xy); n.xy = r * n.xy; } vM = position; vL = aN.xyz; vOpen = aN.w; vC = aC; vN = mat3(modelMatrix) * n; vec4 w = modelMatrix * vec4(at, 1.); vRel = w.xyz - cameraPosition; gl_Position = projectionMatrix * viewMatrix * w; }`,
  fragmentShader: /* glsl */`in vec3 vM, vN, vL, vRel; in float vOpen; flat in vec4 vC; uniform sampler2D uSkin; uniform float uSkinned; uniform vec3 uGrade; uniform vec4 uPaint, uHull, uNumber, uPipe; uniform vec3 uTail;
    /** The painted skin at this point: four views under each other, see aircraft.py. */
    vec3 paintAt(vec3 L) {
      float s = uTail.x - vM.y, all = 4. * uHull.y + 2. * uHull.w + uTail.y; vec3 far = fwidth(vM); float lod = log2(max(max(far.x, max(far.y, far.z)) * float(textureSize(uSkin, 0).x) / uHull.x, 1e-4)) - .4; vec2 at; bool side = abs(L.x) > .72;
      if (side) { bool right_ = L.x > 0.; at = vec2(right_ ? uHull.x - s : s, 4. * uHull.y + (right_ ? uHull.w : 0.) + uHull.z - vM.z);
        if (uNumber.w > .5) { vec2 b = vec2(s - uNumber.x, uNumber.y - vM.z) / uNumber.z; b.x = right_ ? .5 - b.x : .5 + b.x; b.y += .5; if (b.x > 0. && b.x < 1. && b.y > 0. && b.y < 1.) at = vec2(uNumber.w - 1. + b.x, b.y) * uNumber.z + vec2(0., all - uTail.y); } }
      else at = vec2(s, L.z < 0. ? 3. * uHull.y + vM.x : uHull.y - vM.x);
      vec3 c = textureLod(uSkin, vec2(at.x / uHull.x, at.y / all), clamp(lod, 0., 8.)).rgb; return c * c; }
    void main() { vec3 N = normalize(vN), V = normalize(vRel), L = normalize(vL), base = vC.rgb * vC.rgb; if (dot(N, V) > 0.) N = -N; int kind = int(vC.a * 255. + .5); float rough = .34, shine = .05, open_ = .45 + .55 * vOpen; vec3 tint = vec3(1.), hot = vec3(0.); vec3 q = vM; float burn = 1.; if (uPaint.x > .5) { q = vec3(abs(vM.x) - uPipe.x, vM.y - uPipe.y - 7.3, vM.z - uPipe.z); q.xz *= .585 / uPipe.w; burn = uTail.z; }
      if (kind == 30 && uPaint.x > .5) { // glossy, dull or bare metal, as the aircraft is
        base = paintAt(L); float gray_ = 1. - smoothstep(.06, .22, (max(base.r, max(base.g, base.b)) - min(base.r, min(base.g, base.b))) / max(max(base.r, max(base.g, base.b)), .02)), metal = uPaint.z * gray_; rough = mix(mix(.62, .12, uPaint.y), .22, metal); shine = mix(mix(.035, .055, uPaint.y), .55, metal); tint = mix(vec3(1.), base * 1.5, metal); base *= 1. - .55 * metal; base *= .93 + .14 * texture(uNoise, vM.yx * .11 + vM.z * .07).a; }
      else if (kind == 31 && uPaint.x > .5 && uPaint.w < .5) { base = paintAt(L) * .55; rough = .04; shine = .075; } // clear glass over whoever sits inside
      else if (kind == 30 && uSkinned > .5) { // three views of the skin in one picture: from above, below and the side
        vec2 at = vec2((7.85 - vM.y) / 15.7, abs(vM.x) / 5.35 / 3.); if (abs(L.x) > .72) at.y = 2. / 3. + clamp(1.9 - vM.z, 0., 5.3) / 5.35 / 3.; else if (L.z < 0.) at.y += 1. / 3.; vec3 s = texture(uSkin, at).rgb; float tone_ = (s.r - .5) * 2.; base *= clamp(1. + tone_ * 2.6, .25, 1.9) * (1. - .55 * s.b); base = mix(base, base * vec3(1.10, 1., .86), s.b);
        rough = mix(.62, .30, s.g * 1.6) + s.b * .2; shine = .09; vec2 d = vec2(dFdx(s.r), dFdy(s.r)); N = normalize(N - (d.x * normalize(dFdx(vRel)) + d.y * normalize(dFdy(vRel))) * 1.4); }                    // coated, with worn edges and seams that catch the light
      else if (kind == 31) { rough = .05; shine = .22; tint = vec3(1., .82, .52); }
      else if (kind == 32) { float back = clamp((-5.85 - q.y) / 1.5, 0., 1.), a = atan(q.x, q.z) * 15. / 6.2831853, leaf_ = abs(fract(a) - .5) * 2.; base = mix(mix(vec3(.21, .20, .19), vec3(.30, .20, .10), smoothstep(.05, .45, back)), vec3(.13, .11, .19), smoothstep(.45, .85, back)) * (1. - .6 * smoothstep(.90, .98, leaf_)) * (.75 + .5 * texture(uNoise, vec2(a * .31, q.y * .5)).a); shine = .55; tint = base * 3.; rough = .36; hot = vec3(1., .22, .04) * .12 * smoothstep(.7, 1., back) * burn; }
      else if (kind == 33) { float deep = clamp((q.y + 7.3) / 1.2, 0., 1.), mid = 1. - smoothstep(0., .55, length(q.xz)); base = vec3(.02); shine = 0.; hot = mix(vec3(1.4, .36, .06), vec3(2.6, 1.7, .9), deep * .7 + mid * .5) * (.35 + .9 * deep) * burn; }
      else if (kind == 34) { shine = 0.; open_ = .2; }
      else if (kind == 13 || kind == 5) { shine = .5; tint = base * 1.5; rough = .3; } else if (kind == 14) shine = .06; else if (kind == 15) hot = vec3(2.2, 1.9, 1.4);
      float sun = max(dot(N, uLight), 0.), up_ = N.y * .5 + .5; vec3 below = uAmbC * vec3(.30, .31, .25) + uSunC * .03, c = base * (uSunC * sun * smoothstep(.2, .6, vOpen) + mix(below, uAmbC, up_) * open_);
      vec3 R = reflect(V, N); float fr = shine + (1. - shine) * pow(1. - clamp(-dot(V, N), 0., 1.), 5.) * (1. - rough * .8); vec3 seen = mix(below * .5, pow(dome(normalize(vec3(R.x, max(R.y, .02), R.z)), rough * 7.), vec3(2.2)), smoothstep(-.12, .10, R.y)); c = c * (1. - fr) + seen * tint * fr * open_;
      vec3 H = normalize(uLight - V); float e = exp2(9. * (1. - rough)); c += uSunC * tint * sun * pow(max(dot(N, H), 0.), e) * shine * e * .08; outC = vec4(haze(tone(c) + hot, vRel), 1.); }`,
};
/** What an aircraft leaves in the air and the lights on it. aK: across, along, kind (1 landing light, 2 wingtip vapor, 3 exhaust, 4 fire, 5 glow of the engine, 6 red, 7 green, 8 white flash,
    10 a turning propeller, 11 and a part of the noise it starts at: show smoke, 12 vapor over the wings, 13 a flare, 14 its smoke, 15 the flame of a rocket), strength. */
export const plumes = {
  how: { side: 2, transparent: true, depthWrite: false, premultipliedAlpha: true },
  vertexShader: /* glsl */`in vec4 aK; out vec4 vK; out vec3 vRel; void main() { vK = aK; vRel = position - cameraPosition; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }`,
  fragmentShader: /* glsl */`in vec4 vK; in vec3 vRel; uniform float uTime; void main() { int kind = int(vK.z + .5); float p = vK.w, back = clamp(vK.y, 0., 1.); vec3 c = vec3(0.); float a = 0.;    // at the edge of a strip vK can lie a little past its ends, and a root of less than nothing leaves black spots
      if (kind == 2 || kind == 3) { float n = texture(uNoise, vec2(vK.y * 2.6 - uTime * .05, vK.x * .16 + .3)).a * .6 + texture(uNoise, vec2(vK.y * 8., vK.x * .3 + uTime * .02)).a * .4, e = 1. - vK.x * vK.x; // vapor and exhaust thin out behind
        a = smoothstep(.1, 1., e * (.45 + n)) * p * pow(1. - back, kind == 2 ? .9 : 1.6) * smoothstep(0., kind == 2 ? .012 : .05, vK.y); c = kind == 2 ? tone(vec3(.80) * (uSunC * .30 + uAmbC * .9)) : tone(vec3(.17, .15, .14) * (uSunC * .3 + uAmbC)); if (kind == 3) a *= .42; c = haze(c, vRel) * a; }
      else if (kind == 4) { float e = max(1. - vK.x * vK.x, 0.), beads = .55 + .45 * cos(vK.y * 26. - .5); vec3 fire = mix(vec3(1.5, .95, .55), vec3(.75, .26, .10), smoothstep(0., .6, vK.y)); c = fire * e * e * beads * pow(1. - back, 1.5) * p * .8 * (.9 + .1 * sin(uTime * 40.)); }
      else if (kind == 10) { float d = length(vK.xy), t = atan(vK.y, vK.x), blade = pow(max(.5 + .5 * cos(t * p - uTime * 7.), 0.), 3.); a = smoothstep(1., .96, d) * smoothstep(.10, .20, d) * (.07 + .20 * blade * (1.2 - d)); vec3 paint = mix(vec3(.03), vec3(.75, .50, .03), smoothstep(.90, .93, d)); c = haze(tone(paint * (uSunC * .5 + uAmbC)), vRel) * a; }
      else if (kind == 11 || kind == 12 || kind == 14) { float along = kind == 11 ? back * 14. - (vK.z - 11.) * 2.5 : vK.y * 1.7 - uTime * .3, n = texture(uNoise, vec2(along, vK.x * .22 + .3)).a * .55 + texture(uNoise, vec2(along * 3., vK.x * .45 + .1)).a * .45, e = max(1. - vK.x * vK.x, 0.); // white smoke in the sun, lumpy at its edges
        float lit = clamp(.62 + .30 * vK.x * sign(uLight.y) + (n - .5) * 1.1, 0., 1.2); a = smoothstep(.10, .62, e * (.35 + 1.25 * n)) * p * (kind == 11 ? smoothstep(0., .006, back) * pow(max(1. - back, 0.), .8) * .92 : kind == 14 ? .62 * (1. - .5 * back) : .60 * smoothstep(0., .12, back) * pow(max(1. - back, 0.), 1.3)); c = haze(tone(vec3(.86) * (uSunC * .34 * lit + uAmbC * (.62 + .3 * lit))), vRel) * a; }
      else if (kind == 15) { float e = max(1. - vK.x * vK.x, 0.), n = texture(uNoise, vec2(vK.y * 3. - uTime * 1.3, vK.x * .3)).a, f = max(1. - back, 0.); c = mix(vec3(2.9, 1.5, .45), vec3(3.4, 2.9, 2.1), e * e * f) * pow(e, 1.4) * pow(f, .8) * (.65 + .7 * n) * p; a = clamp(e * f * .9, 0., 1.) * p; }
      else { float d = length(vK.xy), core = exp(-d * d * 26.), veil = pow(max(1. - d, 0.), 2.6); if (kind == 1) { float t = atan(vK.y, vK.x), star = pow(abs(cos(t * 4. + .3)), 60.) * max(1. - d, 0.) * .5 + pow(abs(cos(t * 7.)), 90.) * pow(max(1. - d, 0.), 2.) * .35; c = vec3(1.5, 1.25, .85) * (core * 2.6 + star * exp(-d * 2.) * 1.3 + veil * .20); }
        else c = (kind == 5 ? vec3(1.1, .42, .12) : kind == 6 ? vec3(1.6, .12, .06) : kind == 7 ? vec3(.10, 1.3, .45) : kind == 9 ? vec3(1.2) : kind == 13 ? vec3(3.2, 2.1, 1.1) : vec3(1.6)) * (core * (kind == 5 ? .7 : 1.8) + veil * (kind == 5 ? .34 : .25)); c *= p; }
      outC = vec4(max(c, 0.), a); }`,
};

export const dots = {
  vertexShader: `in float aS; uniform float uEx, uPx; void main() { gl_Position = projectionMatrix * viewMatrix * ${POINT}; gl_PointSize = aS * 2. * uPx; }`,
  fragmentShader: `uniform float uA; void main() { float r = length(gl_PointCoord - .5) * 2.; outC = vec4(1., .93, .80, uA * (smoothstep(.46, .36, r) + smoothstep(1., .3, r) * .35)); }`,
};
/** Bulbs on a string: a point with a soft halo and, when large enough to see it, the thin star a lens makes of a small light. */
export const bulbs = {
  vertexShader: /* glsl */`in vec4 aB; uniform float uEx, uPx, uDusk; uniform vec2 uRes, uZoom; out vec3 vB; out float vSize; void main() { vec4 w = ${POINT}; float d = distance(w.xyz, cameraPosition) * 100., full = .42 * aB.w * uZoom.y * uRes.y * .5 / max(d, 1.); gl_Position = projectionMatrix * viewMatrix * w; vSize = clamp(full, 2.2, 64.); gl_PointSize = vSize; vB = aB.rgb * pow(min(1., full / 2.2), 1.7) * exp(-d / 6000.) * smoothstep(.1, .35, uDusk); }`,
  fragmentShader: /* glsl */`in vec3 vB; in float vSize; void main() { vec2 q = gl_PointCoord * 2. - 1.; float r = length(q), big = smoothstep(5., 14., vSize), core = exp(-r * r * mix(3., 42., big)), veil = pow(max(1. - r, 0.), 2.5) * .16 * big, a = atan(q.y, q.x) + .35, star = pow(abs(cos(a * 3.)), 90.) * pow(max(1. - r, 0.), 2.2) * .55 * big;
    vec3 c = pow(vB, vec3(1. / 2.2)); outC = vec4((c * (veil + star) + mix(c, vec3(1.), .28 * big) * core * (uCam > .5 ? 1.5 : 1.1)) * uSky, 1.); }`,
};
export const stems = `uniform float uA; void main() { outC = vec4(1., .93, .80, uA * .6); }`;

/** Only what is brighter than a white page, for the glow. */
export const bright = { vertexShader: FULL, fragmentShader: /* glsl */`precision highp float; in vec2 vU; out vec4 outC; uniform sampler2D uT; uniform float uOver; void main() { vec3 c = textureLod(uT, vU, 1.).rgb; outC = vec4(min(max(c - uOver, 0.), 4.), 1.); }` };

/** Soft shade in corners and where things stand on the ground, worked out from the depth of the picture. */
export const nooks = { vertexShader: FULL, fragmentShader: /* glsl */`precision highp float; precision highp sampler2D; in vec2 vU; out vec4 outC; uniform sampler2D uD; uniform mat4 uBack; uniform vec4 uView; uniform vec2 uPart;
    vec3 at(vec2 u) { vec4 p = uBack * vec4(vec3(u, textureLod(uD, u, 0.).r) * 2. - 1., 1.); return p.xyz / p.w * 100.; } // metres before the eye
    void main() { vec2 px = 1. / uPart; if (textureLod(uD, vU, 0.).r > .999999) { outC = vec4(1.); return; } vec3 p = at(vU), a = at(vU + vec2(px.x, 0.)) - p, b = p - at(vU - vec2(px.x, 0.)), c = at(vU + vec2(0., px.y)) - p, e = p - at(vU - vec2(0., px.y)); // the smoother side, so that edges stay sharp
      vec3 N = normalize(cross(abs(a.z) < abs(b.z) ? a : b, abs(c.z) < abs(e.z) ? c : e)); float far = -p.z, dark = 0., turn = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) * 6.2831853; if (dot(N, p) > 0.) N = -N;
      for (int k = 0; k < 2; k++) { float reach = max(k == 0 ? .35 : 1.8, far * (k == 0 ? .012 : .035)); // small creases, and larger hollows
        for (int i = 0; i < 7; i++) { float r = (float(i) + .5) / 7., t = turn + float(i) * 2.39996 + float(k); vec2 off = vec2(cos(t), sin(t)) * sqrt(r) * reach / far * uView.xy * .5; off *= min(1., .22 / max(length(off), 1e-4)); vec3 v = at(vU + off) - p; float l = length(v); dark += max(0., dot(N, v) / (l + 1e-4) - .10) * smoothstep(reach * 1.6, reach * .3, l) * (k == 0 ? .8 : 1.1); } }
      outC = vec4(vec3(clamp(1. - dark / 14. * 1.9, 0., 1.) * 1.), 1.); }` };

/** Last pass: glow, speed blur, the soft dark state behind a photo, and the fade between places. */
export const post = {
  vertexShader: FULL,
  fragmentShader: /* glsl */`precision highp float; in vec2 vU; out vec4 outC; uniform sampler2D uT, uB, uN; uniform vec2 uC, uRes; uniform float uNooks, uBlur, uSoft, uDim, uFade, uGlowOn, uFilm, uExpose, uPunch, uCalm;
    ${DEVELOP}    void main() { float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); vec3 c = vec3(0.); vec2 to = (vU - uC) * uBlur;
      if (uBlur < .002 && uSoft < .02) c = texture(uT, vU).rgb;
      else { float r = exp2(uSoft) * 1.6; for (int i = 0; i < 16; i++) { float k = (float(i) + j) / 16., a = k * 40.2; vec2 disc = vec2(cos(a), sin(a)) * sqrt(k) * r * step(.02, uSoft) / uRes; c += textureLod(uT, vU - to * k + disc, uSoft).rgb; } c /= 16.; }
      if (uNooks > 0.) { vec2 p = 1.35 / uRes * 2.; float n = 0.; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) n += textureLod(uN, vU + vec2(x, y) * p, 0.).r; c *= mix(1., pow(n / 9., .62), uNooks); }
      if (uGlowOn > 0.) { vec3 g = vec3(0.); for (int l = 0; l < 5; l++) { float r = exp2(float(l)) * 4. * .8; for (int i = 0; i < 4; i++) { float a = (float(i) + j) * 1.5708; g += textureLod(uB, vU + vec2(cos(a), sin(a)) * r / uRes, float(l)).rgb * .25; } } c += g * uGlowOn; }
      vec3 raw = mix(c, 1. - exp(-(c - .8) * 5.) * .2, step(.8, c)); if (uFilm > .5) { c = develop(pow(max(c, 0.), vec3(2.2)) * uExpose * 2.05); // then the last step of a film: strong greens and oranges calmed, the shadows lifted a little and cooled
        float s = dot(c, vec3(.2126, .7152, .0722)), strong = smoothstep(.08, .55, max(c.r, c.g) - c.b); c = mix(c, vec3(s), (.10 + .26 * strong) * (1. - .55 * uPunch)); c += vec3(.020, .026, .034) * (1. - s) * (1. - s) * (1. - .75 * uPunch);
        if (uPunch > 0.) { vec3 k = clamp(c, 0., 1.), deep = k * k * (3. - 2. * k); k = mix(k, deep, .34); float t = dot(k, vec3(.2126, .7152, .0722)), blue = smoothstep(.0, .25, k.b - max(k.r, k.g)); k = max(t + (k - t) * (1.05 + .30 * blue), 0.); c = mix(c, k, uPunch); } } // the edit the photos got: firm blacks, clean whites, colors that carry
      else c = raw; c = mix(c, raw, uCalm);                                  // roll off softly into white
      float l = dot(c, vec3(.3, .6, .1)); c = mix(c, vec3(l), (1. - uDim) * .25) * uDim;
      vec2 q = vU - .5; c *= 1. - dot(q, q) * mix(.55, .24, uPunch); c = mix(vec3(.035, .043, .055), c, uFade); outC = vec4(c + (j - .5) / 255., 1.); }`,
};
