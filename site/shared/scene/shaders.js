// Every surface in the scene. Shared: sky, haze, tone. Colors that change with the time of day arrive from skies.js as uniforms.
export const U = .01; // 1 scene unit = 100 m
export const COMMON = /* glsl */`
  precision highp float;
  uniform vec3 uSun, uLight, uLow, uMid, uHigh, uGlow, uTint, uSunC, uAmbC; uniform float uSky, uGlowAmount, uHazeM, uSize; uniform sampler2D uNoise;
  vec3 skyAt(vec3 d) {
    float y = max(d.y, 0.);
    vec3 c = mix(uLow, uMid, smoothstep(0., .16, y));
    c = mix(c, uHigh, smoothstep(.10, .62, y));
    vec2 a = normalize(d.xz + 1e-5), s = normalize(uSun.xz + 1e-5);
    float toward = max(dot(a, s), 0.);
    return mix(c, uGlow, pow(toward, 3.) * exp(-y * 5.) * uGlowAmount);
  }
  vec3 room(vec3 d) { float g = exp(-abs(d.y + .52) * 3.2); return mix(vec3(.034, .042, .056), vec3(.135, .112, .092), g); }  // dark gallery light around the block
  vec3 backdrop(vec3 d) { return mix(room(d), skyAt(d), uSky); }
  vec3 haze(vec3 c, vec3 rel) { float m = length(rel) * 100.; vec3 d = normalize(rel); return mix(c, skyAt(vec3(d.x, .05, d.z)) * uTint, uSky * (1. - exp(-m / uHazeM)) * .80); }
  vec3 tone(vec3 c) { c = c / (1. + c * .28); return pow(clamp(c, 0., 1.), vec3(1. / 2.2)); }
`;
const POINT = `vec4(vec3(position.x, position.y * uEx, position.z) * ${U}, 1.)`;
export const VERT = /* glsl */`
  uniform float uEx; out vec3 vM; out vec3 vRel;
  void main() { vM = position; vec4 w = ${POINT}; vRel = w.xyz - cameraPosition; gl_Position = projectionMatrix * viewMatrix * w; }
`;

export const sky = {
  vertexShader: `out vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.); }`,
  fragmentShader: /* glsl */`in vec3 vD; uniform vec3 uCloud; uniform float uClouds, uStars; void main() { vec3 d = normalize(vD); vec3 c = backdrop(d);
    float cl = texture(uNoise, vec2(atan(d.x, d.z) * .9, d.y * 9.)).r * texture(uNoise, vec2(atan(d.x, d.z) * 2.3, d.y * 31.)).g; // thin cloud streaks low in the sky
    c = mix(c, uCloud, uSky * smoothstep(.30, .62, cl) * smoothstep(.03, .10, d.y) * smoothstep(.30, .15, d.y) * uClouds);
    if (uStars > 0. && d.y > 0.) {
      vec3 g = d * 170., id = floor(g); vec3 h = fract(sin(vec3(dot(id, vec3(127.1, 311.7, 74.7)), dot(id, vec3(269.5, 183.3, 246.1)), dot(id, vec3(113.5, 271.9, 124.6)))) * 43758.5453);
      if (h.x > .985) c += uSky * uStars * smoothstep(.05, .35, d.y) * (.25 + .75 * h.y) * smoothstep(.34, .0, length(fract(g) - .5 - (h - .5) * .3));
    }
    outC = vec4(c, 1.); }`,
};

export const far = /* glsl */`in vec3 vM; in vec3 vRel; uniform sampler2D uMap; uniform float uFarSize, uOpen; uniform vec3 uDeep, uDeep2;
  void main() { vec3 c = texture(uMap, vec2(vM.x, -vM.z) / uFarSize + .5).rgb;
    if (uOpen > 0. && vM.y < -1.) { // a sea or great lake carries on past the block
      vec3 v = normalize(vRel), sk = skyAt(vec3(v.x, abs(v.y), v.z)); c = mix(c, mix(mix(uDeep, uDeep2, .5), sk, (.03 + .97 * pow(1. - abs(v.y), 5.)) * .9), smoothstep(-1., -2., vM.y));
    }
    outC = vec4(haze(c, vRel), smoothstep(.35, .9, uSky)); }`;

export const ground = /* glsl */`in vec3 vM; in vec3 vRel; uniform sampler2D uMap, uNear; uniform vec3 uBox; uniform float uGrow, uCrown, uEdge, uLow01;
  vec3 picture(vec2 m, float soft) {
    vec3 c = texture(uMap, m / uSize + .5, soft).rgb;
    vec2 n = vec2(m.x - uBox.x, m.y - (uBox.y - uBox.z)) / max(uBox.z, 1.), e = min(n, 1. - n); vec3 close = texture(uNear, clamp(n, 0., 1.), soft).rgb;
    return uBox.z > 0. ? mix(c, close, smoothstep(0., .06, min(e.x, e.y))) : c;
  }
  /** Seen from standing height the picture runs out of detail, a pixel being a metre or two. Break up its soft edges, then add grass or grit by color. */
  vec3 underfoot(vec2 m, vec3 plain, float d) {
    float near = uLow01 * smoothstep(650., 60., d); if (near <= 0.) return plain;
    vec2 wob = (texture(uNoise, m / 21.).ba - .5) * 3.4 + (texture(uNoise, m / 5.3 + .2).ba - .5) * 1.3;
    vec3 c = picture(m + wob, 0.); c = max(c + (c - picture(m, 3.)) * .55, c * .6);
    float green = smoothstep(.0, .10, c.g - max(c.r, c.b) * .97);
    float patchy = texture(uNoise, m / 47.).b * .6 + texture(uNoise, m / 13. + .3).b * .4;
    float mid = texture(uNoise, m / 4.1 + .6).a, fine = texture(uNoise, mat2(.8, .6, -.6, .8) * m / 1.3).a;                    // each fades by itself as its grains drop below a pixel
    float grass = (patchy - .5) * .50 + (mid - .5) * .55 + (fine - .5) * .75, grit = (patchy - .5) * .22 + (mid - .5) * .16 + (fine - .5) * .30;
    c *= 1. + mix(grit, grass, green); c = mix(c, c * vec3(1.10, 1.04, .72), green * smoothstep(.5, .72, patchy) * .6);       // drier patches
    return mix(plain, c, near);
  }
  void main() { vec2 m = vec2(vM.x, -vM.z); vec3 c = picture(m, 0.);
    float d = length(vRel) * 100.; c = underfoot(m, c, d);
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

export const water = /* glsl */`in vec3 vM; in vec3 vRel; uniform sampler2D uMask; uniform vec3 uDeep, uDeep2, uBank, uShallow, uGlint; uniform float uLow01;
  void main() { vec2 m = vec2(vM.x, -vM.z); float s = (texture(uMask, m / uSize + .5).r * 255. - 128.) / 2.2; if (s < -2.) discard;
    float d = length(vRel) * 100.; vec3 v = normalize(vRel);
    vec2 r = (texture(uNoise, m / vec2(260., 150.)).rg - .5) * .5 + (texture(uNoise, m / vec2(58., 34.) + .37).gb - .5) + (texture(uNoise, m / vec2(17., 11.)).ba - .5) * .7;
    vec3 n = normalize(vec3(r.x * .05, 1., r.y * .05) * vec3(mix(1., .25, smoothstep(300., 5000., d)), 1., mix(1., .25, smoothstep(300., 5000., d))));
    vec3 R = reflect(v, n); R.y = abs(R.y); float f = .03 + .97 * pow(1. - max(dot(-v, n), 0.), 5.);
    vec3 sk = skyAt(R); sk = mix(sk, uBank, smoothstep(.13, .03, R.y) * mix(.72, .12, smoothstep(700., 2400., d)) * mix(1., smoothstep(56., 8., s), uLow01));            // the far shore mirrored
    vec3 deep = mix(uDeep, uDeep2, texture(uNoise, m / 2600.).r);
    vec3 c = mix(deep, sk, f * mix(.62, .9, uSky)); c += uGlint * pow(max(dot(R, uSun), 0.), 220.) * .5;
    c = mix(uShallow, c, smoothstep(-1., 5., s));
    outC = vec4(haze(c, vRel), smoothstep(-1., 1., s)); }`;

export const buildings = {
  vertexShader: /* glsl */`in float aFoot; in vec4 aC; in vec2 aFace; uniform float uEx; out vec3 vM; out vec3 vRel; out vec4 vC; out float vUp; flat out vec2 vFace;
    void main() { vM = position; vFace = aFace; vC = aC; vUp = position.y - aFoot; vec4 w = ${POINT}; vRel = w.xyz - cameraPosition; gl_Position = projectionMatrix * viewMatrix * w; }`,
  fragmentShader: /* glsl */`in vec3 vM; in vec3 vRel; in vec4 vC; in float vUp; flat in vec2 vFace; uniform float uWindows;
    float hash(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
    void main() {
      vec3 N = normalize(cross(dFdx(vM), dFdy(vM))); if (dot(N, vRel) > 0.) N = -N;
      if (N.y < .7) N = vec3(vFace.x * sqrt(1. - N.y * N.y), N.y, vFace.y * sqrt(1. - N.y * N.y)); // walls use their stored direction, which stays steady through a long lens
      float wall = 1. - smoothstep(.5, .8, abs(N.y)), d = length(vRel) * 100., low = smoothstep(0., 28., vUp);
      vec3 base = vC.rgb * vC.rgb;
      vec3 light = uSunC * max(dot(N, uLight), 0.) * mix(1., .35 + .65 * low, wall) + uAmbC * (.62 + .38 * N.y) * mix(1., .45 + .55 * low, wall);
      vec3 c, glow = vec3(0.);
      float seed = floor(vC.a * 255. + .5);
      vec2 g = vec2(dot(vM.xz, vec2(-vFace.y, vFace.x)) / 3.2, vUp / 3.6), w = fwidth(g), id = floor(g), f = abs(fract(g) - .5);
      float clear = 1. - smoothstep(.25, .7, max(w.x, w.y)), pane = smoothstep(.36, .30, f.x) * smoothstep(.34, .28, f.y), glass = wall * step(.5, seed) * step(1., id.y) * mix(.38, pane, clear);
      vec3 R = reflect(normalize(vRel), N); R.y = abs(R.y);
      c = tone(base * light);
      c = mix(c, c * .52 + skyAt(R) * .16, glass * .8);                                        // panes, evened out once too small to see
      float lit = step(1. - uWindows, hash(vec3(id, seed))) * (.45 + .55 * hash(vec3(id.yx, seed + 9.)));
      glow = mix(vec3(1., .74, .42), vec3(.92, .90, .82), step(.7, hash(vec3(seed, 4., 7.)))) * glass * mix(uWindows * 1.25, lit, clear);
      c += glow * uWindows * 1.5;
      outC = vec4(haze(c, vRel), 1.); }`,
};

export const trees = {
  vertexShader: /* glsl */`in vec4 aP; in vec4 aC; uniform float uEx, uGrow, uCity; out vec2 vQ; out vec4 vC; out vec3 vRel; out float vS; out float vTrunk;
    void main() { vQ = position.xy; vTrunk = 0.; vC = aC; vS = fract(aP.x * .137 + aP.z * .071);
      vec3 c = vec3(aP.x, (aP.y + (aC.a < 0. ? 5. : mix(10.5 + vS * 4., aP.w * 1.25, uCity))) * uEx, aP.z) * ${U}; float d = distance(c, cameraPosition) * 100.;
      float g = uGrow * smoothstep(6., 26., d) * smoothstep(4400., 3000., d); // never fills the lens
      vec3 rt = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]), up = normalize(mix(vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]), vec3(0., 1., 0.), .45));
      if (uCity > .5 && aC.a >= 0.) { // town trees stand clear of the ground: near ones reach down to it with a trunk, and they grow from the ground up
        c.y = (aP.y * uEx + aP.w * 1.25 * g) * ${U}; vTrunk = smoothstep(380., 260., d / projectionMatrix[1][1]); // judged by size on screen, so a long lens shows them too
       
        if (vQ.y < 0. && vTrunk > 0.) vQ.y = -min(1.3 / ((.80 + vS * .35) * max(up.y, .3)), 3.);
      }
      vec3 w = c + (rt * vQ.x * .72 + up * vQ.y * (.80 + vS * .35)) * aP.w * g * ${U}; vRel = w - cameraPosition; gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.); }`,
  fragmentShader: /* glsl */`in vec2 vQ; in vec4 vC; in vec3 vRel; in float vS; in float vTrunk; uniform vec3 uLeaf;
    void main() { vec2 t = vQ * .11 + vS * vec2(7.3, 3.1); vec4 n = texture(uNoise, t), n2 = texture(uNoise, mat2(.8, .6, -.6, .8) * t * 2.7);
      float r = length(vQ) + (n.b - .5) * .46 + (n2.a - .5) * .34 + smoothstep(-.2, -1., vQ.y) * .12, a = clamp((.84 - r) / max(fwidth(r), .001) + .5, 0., 1.);
      float wide = .055 + .03 * smoothstep(-.9, -1.5, vQ.y), bark = vTrunk * step(vQ.y, -.45) * clamp((wide - abs(vQ.x + (n.g - .5) * .05)) / max(fwidth(vQ.x), .001) + .5, 0., 1.); if (max(a, bark) < .02) discard;
      vec3 F = -normalize(vRel), Rt = normalize(cross(vec3(0., 1., 0.), F)), Up = cross(F, Rt); float leaf = texture(uNoise, mat2(.6, .8, -.8, .6) * t * 6.1).a;
      vec3 c;
      if (vC.a < 0.) c = vC.rgb * (.42 + .72 * smoothstep(-.9, .7, vQ.y + (n2.a - .5) * .6 + dot(Rt, uLight) * vQ.x * .5)) * (.74 + vS * .52);
      else {
        vec2 b = vQ + (vec2(n.b, n2.b) - .5) * 1.1; vec3 N = normalize(Rt * b.x + Up * b.y + F * sqrt(max(.12, 1. - dot(b, b))));
        float sunl = max(dot(N, uLight) + .18, 0.) / 1.18 * mix(.30, 1., vC.a) * smoothstep(-.9, .35, vQ.y + n.b * .4);
        c = tone(vC.rgb * uLeaf * (.34 + n2.a * .5 + leaf * .56) * (.70 + vS * .5) * (sunl * uSunC + (.5 + .5 * N.y) * smoothstep(-1., .5, vQ.y) * uAmbC));
      }
      if (bark > 0.) { // the trunk shows wherever the leaves do not cover it
        float side = clamp(vQ.x / wide, -1., 1.); vec3 N = Rt * side + F * sqrt(1. - side * side);
        c = mix(tone(vec3(.115, .088, .064) * (.75 + leaf * .5) * (max(dot(N, uLight), 0.) * uSunC + .6 * uAmbC)), c, a); a = max(a, bark);
      }
      outC = vec4(haze(c, vRel), a); }`,
};

export const dots = {
  vertexShader: `in float aS; uniform float uEx, uPx; void main() { gl_Position = projectionMatrix * viewMatrix * ${POINT}; gl_PointSize = aS * 2. * uPx; }`,
  fragmentShader: `uniform float uA; void main() { float r = length(gl_PointCoord - .5) * 2.; outC = vec4(1., .93, .80, uA * (smoothstep(.46, .36, r) + smoothstep(1., .3, r) * .35)); }`,
};
export const stems = `uniform float uA; void main() { outC = vec4(1., .93, .80, uA * .6); }`;

/** Last pass: speed blur, the soft dark state behind a photo, and the fade between places. */
export const post = {
  vertexShader: `out vec2 vU; void main() { vU = uv; gl_Position = vec4(position.xy, 0., 1.); }`,
  fragmentShader: /* glsl */`precision highp float; in vec2 vU; out vec4 outC; uniform sampler2D uT; uniform vec2 uC, uRes; uniform float uBlur, uSoft, uDim, uFade;
    void main() { float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); vec3 c = vec3(0.); vec2 to = (vU - uC) * uBlur;
      if (uBlur < .002 && uSoft < .02) c = texture(uT, vU).rgb;
      else { float r = exp2(uSoft) * 1.6; for (int i = 0; i < 16; i++) { float k = (float(i) + j) / 16., a = k * 40.2; vec2 disc = vec2(cos(a), sin(a)) * sqrt(k) * r * step(.02, uSoft) / uRes; c += textureLod(uT, vU - to * k + disc, uSoft).rgb; } c /= 16.; }
      float l = dot(c, vec3(.3, .6, .1)); c = mix(c, vec3(l), (1. - uDim) * .25) * uDim;
      vec2 q = vU - .5; c *= 1. - dot(q, q) * .55; c = mix(vec3(.035, .043, .055), c, uFade); outC = vec4(c + (j - .5) / 255., 1.); }`,
};
