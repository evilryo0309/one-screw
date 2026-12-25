import { COLOURS, CUT, PAPERS } from './papers.ts';
import { HIGH, LOW } from './shadow-map.ts';
import { LEVEL_BELOW } from './tear.ts';

const CREAM = PAPERS.indexOf('cream');
const DARK = PAPERS.indexOf('dark');
const PAGE = PAPERS.indexOf('page');
const BLUE = PAPERS.indexOf('blue');
const GLASS = PAPERS.indexOf('glass');
const RULED = PAPERS.indexOf('ruled');
const SQUARED = PAPERS.indexOf('squared');
const PRINT = PAPERS.indexOf('print');
const TRACING = PAPERS.indexOf('tracing');
/** Whether a lamp behind this paper is seen through it. */
const GLOWS = `(vPaper == ${GLASS} || vPaper == ${TRACING})`;
const f = (value: number): string => value.toFixed(5);

/** Where the thread of the screw ends and its head begins. */
const HEAD_FROM = 0.84;
/** In metres. */
const LINES = { every: 0.095, wide: 0.012 };
/** How often each place looks around itself for what takes its sky away. */
const NEARBY = 14;

/** Where a height lies between the lowest and the highest that the look knows. */
const HEIGHTS = /* glsl */ `
float asShare(float z) { return (z - ${f(LOW)}) / ${f(HIGH - LOW)}; }
float asHeight(float share) { return ${f(LOW)} + share * ${f(HIGH - LOW)}; }`;

/** Each corner knows its thing and its paper. Cream is the card of what moves: it becomes what the thing is cut from. */
export const VERTEX = /* glsl */ `
attribute float thing;
attribute float paper;
uniform mat4 places[THINGS];
uniform int cards[THINGS];
uniform bool holes;
uniform vec3 lamps[THINGS];
uniform vec3 palette[${CUT * 2}];
uniform mat4 shadowMatrix;
varying vec3 vAt;
varying vec3 vOwn;
flat varying int vPaper;
flat varying vec3 vCard;
/** Whether it is cut from the card of the movers, which has fibres in it. */
flat varying float vFibres;
/** The light of the lamp inside this thing. */
flat varying vec3 vLamp;
#ifdef ROUND
  varying vec3 vNormal;
#endif
void main() {
  int number = int(thing + 0.5);
  mat4 place = places[number];
  vec4 at = place * vec4(position, 1.0);
  vAt = at.xyz;
  vOwn = position;
  int whole = int(paper + 0.5);
  int cut = whole >= ${CUT} ? ${CUT} : 0;
  vPaper = whole - cut;
  vFibres = vPaper == ${CREAM} ? 1.0 : 0.0;
  if (vPaper == ${CREAM} || (vPaper == ${DARK} && !holes)) vPaper = cards[number];
  vPaper += cut;
  vCard = palette[vPaper];
  vLamp = lamps[number];
  #ifdef ROUND
    vNormal = mat3(place) * normal;
  #endif
  #ifdef SEEN_BY_SUN
    gl_Position = shadowMatrix * at;
  #else
    gl_Position = projectionMatrix * viewMatrix * at;
  #endif
}`;

/** The page is torn where the mask is white. The mask lies on the page with the crash in its middle. */
const TORN = /* glsl */ `
#ifdef TEARS
  uniform sampler2D tearMask;
  /** Where the crash is, how high the page lies there, and how far the tear is open. */
  uniform vec4 tear;
  uniform float tearReach;
  float torn(vec3 at) {
    if (tear.w <= 0.0 || at.z < tear.z - ${f(LEVEL_BELOW - 0.005)} || at.z > tear.z + 0.15) return 0.0;
    vec2 uv = (at.xy - tear.xy) / (tear.w * tearReach * 2.0) + 0.5;
    if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) return 0.0;
    return textureLod(tearMask, uv, 0.0).r;
  }
#endif
#ifdef INSIDE
  /** The red below and the lips stay on the ground that tears: west, south, east and north. */
  uniform vec4 inside;
#endif
#ifdef ROUND
  /** What is lower than this is inside the thing that the screw is in. */
  uniform float sunk;
#endif
/** Drops what is torn away, and says how much of the paper is left in this pixel. */
float cutAway(vec3 at) {
  float left = 1.0;
  #ifdef TEARS
    float gone = torn(at);
    left = clamp((0.5 - gone) / max(fwidth(gone), 1e-3) + 0.5, 0.0, 1.0);
    if (left < 0.02) discard;
  #endif
  #ifdef ROUND
    if (at.z < sunk) discard;
  #endif
  #ifdef INSIDE
    if (at.x < inside.x || at.y < inside.y || at.x > inside.z || at.y > inside.w) discard;
  #endif
  return left;
}`;

/** The sun's picture: the depth, and beside it the height of whatever stops the light. */
export const SUN_SEES = /* glsl */ `
varying vec3 vAt;
${HEIGHTS}
${TORN}
void main() {
  cutAway(vAt);
  gl_FragColor = vec4(asShare(vAt.z), 0.0, 0.0, 1.0);
}`;

const LIGHT = /* glsl */ `
precision highp sampler2DShadow;
uniform sampler2DShadow shadowDepth;
uniform sampler2D shadowHeight;
uniform mat4 shadowMatrix;
uniform vec3 shadowAlong;
uniform vec3 shadowAcross;
uniform float shadowRise;
uniform vec2 shadowTexels;
uniform vec3 toSun;
/** How far on the page the sun's own width reaches for each metre up: away from it, and across. */
uniform vec2 sunReach;
uniform vec3 sunLight;
varying vec3 vAt;
varying vec3 vOwn;
flat varying int vPaper;
flat varying float vFibres;
flat varying vec3 vCard;
flat varying vec3 vLamp;
#ifdef ROUND
  varying vec3 vNormal;
#endif
${HEIGHTS}
${TORN}

vec3 facing() {
  #ifdef ROUND
    vec3 n = normalize(vNormal);
  #else
    vec3 n = normalize(cross(dFdx(vAt), dFdy(vAt)));
  #endif
  return n;
}
vec3 inShadowMap(vec3 at) {
  vec4 p = shadowMatrix * vec4(at, 1.0);
  return p.xyz / p.w * 0.5 + 0.5;
}`;

/** A small, blurred picture of the sunlit paper, and of how high it stands. It is the light that paper throws on paper. */
export const GLOW = /* glsl */ `
${LIGHT}
void main() {
  cutAway(vAt);
  vec3 n = facing();
  float facesSun = dot(n, toSun);
  float open = facesSun > 0.0 ? textureLod(shadowDepth, inShadowMap(vAt + n * 0.03), 0.0) : 0.0;
  vec3 light = vCard * sunLight * max(facesSun, 0.0) * open;
  if (${GLOWS}) light += vLamp;
  gl_FragColor = vec4(light, asShare(vAt.z));
}`;

/** Which way each place faces, and how high it is. */
export const SHAPE = /* glsl */ `
${LIGHT}
void main() {
  cutAway(vAt);
  gl_FragColor = vec4(facing(), asShare(vAt.z));
}`;

/** How much sky each place sees past what stands near it. The camera never moves, so the pattern of the looks never swims. */
export const OPEN = /* glsl */ `
uniform sampler2D shape;
uniform mat4 fromScreen;
uniform vec3 eye;
/** How many pictures wide and high a metre is. */
uniform vec2 metre;
varying vec2 vUv;
${HEIGHTS}
vec3 placeAt(vec2 uv, float z) {
  vec4 far = fromScreen * vec4(uv * 2.0 - 1.0, 1.0, 1.0);
  vec3 ray = far.xyz / far.w - eye;
  return eye + ray * ((z - eye.z) / ray.z);
}
void main() {
  vec4 here = textureLod(shape, vUv, 0.0);
  float high = asHeight(here.a);
  vec3 at = placeAt(vUv, high);
  ivec2 cell = ivec2(gl_FragCoord.xy) & 3;
  float turn = float((cell.x * 5 + cell.y * 11 + (cell.x ^ cell.y) * 3) & 15) / 16.0;
  float shut = 0.0;
  for (int i = 0; i < ${NEARBY}; i++) {
    float ring = (float(i) + turn) / ${f(NEARBY)};
    float far = mix(0.04, 0.75, ring * ring);
    float angle = (float(i) + turn) * 2.399963;
    vec2 uv = vUv + vec2(cos(angle), sin(angle)) * far * metre;
    vec3 to = placeAt(uv, asHeight(textureLod(shape, uv, 0.0).a)) - at;
    float away = length(to);
    shut += max(dot(to, here.xyz) / (away + 0.012) - 0.12, 0.0) * (1.0 - smoothstep(far * 0.9, far * 2.6 + 0.05, away));
  }
  gl_FragColor = vec4(1.0 - min(shut * 2.1 / ${f(NEARBY)}, 0.92), here.a, 0.0, 1.0);
}`;

/** Takes the pattern of the looks out again, but not across an edge. */
export const EVEN = /* glsl */ `
uniform sampler2D open;
varying vec2 vUv;
void main() {
  ivec2 at = ivec2(gl_FragCoord.xy);
  ivec2 last = textureSize(open, 0) - 1;
  float high = texelFetch(open, at, 0).g;
  vec2 all = vec2(0.0);
  for (int y = -1; y < 3; y++) for (int x = -1; x < 3; x++) {
    vec2 one = texelFetch(open, clamp(at + ivec2(x, y), ivec2(0), last), 0).rg;
    all += vec2(one.r, 1.0) * (abs(one.g - high) < 0.012 ? 1.0 : 0.02);
  }
  gl_FragColor = vec4(all.x / all.y, high, 0.0, 1.0);
}`;

export const SCREEN = /* glsl */ `
varying vec2 vUv;
void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

export const BLUR = /* glsl */ `
uniform sampler2D picture;
uniform vec2 way;
varying vec2 vUv;
void main() {
  vec4 all = texture2D(picture, vUv) * 0.1633;
  all += (texture2D(picture, vUv + way * 1.4584) + texture2D(picture, vUv - way * 1.4584)) * 0.2773;
  all += (texture2D(picture, vUv + way * 3.4039) + texture2D(picture, vUv - way * 3.4039)) * 0.1167;
  all += (texture2D(picture, vUv + way * 5.3517) + texture2D(picture, vUv - way * 5.3517)) * 0.0244;
  gl_FragColor = all;
}`;

/** The places around a point where the sun is asked, evenly spread over a disc. */
const spread = (count: number, ask: string): string[] =>
  Array.from({ length: count }, (_, i) => {
    const [far, angle] = [Math.sqrt((i + 0.5) / count), i * 2.399963];
    return `${ask}(vec2(${f(far * Math.cos(angle))}, ${f(far * Math.sin(angle))}));`;
  });
const LOOKS = 8;
const TAPS = 20;
/** The outermost taps go first. */
const RIM = 5;

export const PAPER = /* glsl */ `
${LIGHT}
uniform vec3 skyLight;
uniform sampler2D near;
uniform sampler2D wide;
uniform sampler2D tooth;
uniform sampler2D open;
uniform vec2 screen;
uniform vec4 creases;
uniform vec3 eye;

// written out one by one, because Windows warns about looking at a shadow map in a loop
#define LOOK(disc) { \\
  vec2 go = disc * most; \\
  float blocker = asHeight(textureLod(shadowHeight, p.xy + shadowAlong.xy * go.x + shadowAcross.xy * go.y, 0.0).r); \\
  if (blocker - at.z > dot(climb, go) + 0.05) { up += blocker - at.z; found += 1.0; } \\
}
#define TAP(disc) { \\
  vec2 go = disc * soft; \\
  float rises = clamp(dot(climb, go), -0.25, 0.25); \\
  light += textureLod(shadowDepth, p + shadowAlong * go.x + shadowAcross * go.y + vec3(0.0, 0.0, rises * shadowRise), 0.0); \\
}

/** How much of the sun is seen from here. Its edge is as soft as the blocker is far, and never harder than a pixel. */
float sunAt(vec3 at, vec3 n) {
  vec3 p = inShadowMap(at + n * 0.014);
  p.z += shadowRise * 0.006;
  if (any(lessThan(p.xy, vec2(0.0))) || any(greaterThan(p.xy, vec2(1.0)))) return 1.0;

  // on a slanted card a step along the page is also a step up or down
  vec2 away = normalize(toSun.xy);
  vec2 climb = -vec2(dot(n.xy, away) * sunReach.x, dot(n.xy, vec2(-away.y, away.x)) * sunReach.y)
    * toSun.z / max(dot(n, toSun), 0.12);

  float most = max(${f(HIGH)} - at.z, 0.0);
  float up = 0.0, found = 0.0;
  ${spread(LOOKS, 'LOOK').join('\n  ')}
  vec2 least = 1.1 / vec2(length(shadowAlong.xy * shadowTexels), length(shadowAcross.xy * shadowTexels));
  vec2 soft = max(vec2(found > 0.0 ? up / found : 0.0), least);
  float light = 0.0;
  ${spread(TAPS, 'TAP').slice(-RIM).join('\n  ')}
  // most places lie wholly in the sun or wholly in the shade, and five taps tell
  if (found == 0.0 && light > ${f(RIM - 0.001)}) return 1.0;
  if ((found == 0.0 || found == ${f(LOOKS)}) && light == 0.0) return 0.0;
  ${spread(TAPS, 'TAP').slice(0, -RIM).join('\n  ')}
  return light / float(${TAPS});
}

/** The plan was folded to fit an envelope: each panel leans a little, and each fold catches the light. */
vec2 folds(vec2 at, out float line) {
  vec2 panels = (at - creases.yw) / creases.xz;
  vec2 side = mod(floor(panels), 2.0) * 2.0 - 1.0;
  vec2 far = (0.5 - abs(fract(panels) - 0.5)) * creases.xz;
  vec2 pixel = fwidth(at) * 0.75;
  vec2 lines = 1.0 - smoothstep(pixel, pixel * 2.2, far);
  line = max(lines.x, lines.y);
  return side * (0.018 + 0.06 * exp(-far / 0.26));
}

/** The lines of a writing pad, or of squared paper. A line is never thinner than a pixel, only paler. */
float lined(vec2 at, bool squared) {
  vec2 pixel = max(fwidth(at), vec2(1e-5));
  vec2 far = (0.5 - abs(fract(at / ${f(LINES.every)}) - 0.5)) * ${f(LINES.every)};
  vec2 wide = max(vec2(${f(LINES.wide)}), pixel);
  vec2 line = clamp((wide * 0.5 - far) / pixel + 0.5, 0.0, 1.0) * (${f(LINES.wide)} / wide);
  return squared ? max(line.x, line.y) : line.y;
}

/** How much sky this place sees, from the small picture, without a bright line along the edge of what stands before it. */
float skyAt(vec2 uv, float share) {
  vec2 size = vec2(textureSize(open, 0));
  vec2 at = uv * size - 0.5;
  vec2 part = fract(at);
  ivec2 first = ivec2(floor(at));
  vec2 all = vec2(0.0);
  for (int i = 0; i < 4; i++) {
    ivec2 step = ivec2(i & 1, i >> 1);
    vec2 one = texelFetch(open, clamp(first + step, ivec2(0), ivec2(size) - 1), 0).rg;
    vec2 near = mix(1.0 - part, part, vec2(step));
    all += vec2(one.r, 1.0) * (near.x * near.y + 1e-3) / (0.004 + abs(one.g - share));
  }
  return all.x / all.y;
}

vec3 onScreen(vec3 light) {
  // the brightest tones bend instead of breaking off, so sunlit paper keeps its tooth
  vec3 over = max(light - 0.8, 0.0);
  vec3 c = min(light, 0.8) + 0.2 * (1.0 - exp(-over / 0.2));
  return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
}

void main() {
  float left = cutAway(vAt);
  vec3 flatly = facing();
  vec3 n = flatly;
  vec3 paper = vCard;
  bool plain = vPaper < ${DARK} || vPaper == ${PAGE} || vPaper == ${BLUE} || (vPaper >= ${RULED} && vPaper < ${TRACING});
  float fold = 0.0;
  if (plain) {
    bool lies = abs(n.z) > 0.6;
    vec3 across = lies ? vec3(1.0, 0.0, 0.0) : normalize(vec3(-n.y, n.x, 0.0));
    vec3 upward = lies ? vec3(0.0, 1.0, 0.0) : vec3(0.0, 0.0, 1.0);
    vec2 sheet = lies ? vOwn.xy : vec2(dot(vOwn, across), vOwn.z);
    if (vPaper == ${RULED} || vPaper == ${SQUARED}) paper *= mix(vec3(1.0), vec3(0.58, 0.69, 0.84), lined(sheet, vPaper == ${SQUARED}));
    vec3 card = texture(tooth, sheet * 0.8).rgb;
    paper *= mix(vec3(1.0), vec3(0.78, 0.7, 0.6), card.b * vFibres);
    vec2 bumps = card.rg * 2.0 - 1.0;
    if ((vPaper == ${PAGE} || vPaper == ${PRINT}) && lies) bumps += folds(vAt.xy, fold) / 0.09;
    n = normalize(n + (across * bumps.x + upward * bumps.y) * 0.09);
  }

  vec3 look = normalize(eye - vAt);
  // the cut edge of a sheet that lies on the page is thinner than a pixel when it is seen from its end, and would break into dashes
  if (vPaper == ${CUT} || vPaper == ${PAGE + CUT}) paper = mix(vec3(${COLOURS.page.map(f).join(', ')}), paper, smoothstep(0.06, 0.34, abs(dot(flatly, look))));

  float facesSun = dot(flatly, toSun);
  float shaded = 0.0;
  vec3 through = vec3(0.0);
  if (facesSun > 0.0) shaded = sunAt(vAt, flatly);
  #ifndef ROUND
    // card is thin, so a sheet with the sun behind it glows a little
    else if (plain) through = vec3(1.0, 0.8, 0.54) * 0.34 * -facesSun * sunAt(vAt + toSun * 0.075, -flatly);
  #endif

  vec2 uv = gl_FragCoord.xy / screen;
  vec4 close = texture2D(near, uv);
  vec4 around = texture2D(wide, uv);
  // what stands higher all around takes sky away
  float hidden = clamp((asHeight(close.a) - vAt.z) * 0.7, 0.0, 0.32) + clamp((asHeight(around.a) - vAt.z) * 0.25, 0.0, 0.16);
  vec3 sky = skyLight * (0.55 + 0.45 * n.z) * (1.0 - hidden);
  vec3 bounce = around.rgb * (0.1 + 0.8 * (1.0 - n.z)) + close.rgb * 0.08;
  // red and amber things are folded and hollow, so they light themselves
  if (vPaper == 2 || vPaper == 3) bounce += paper * sunLight * (0.3 - 0.12 * n.z);
  if (vPaper == 1) bounce += paper * sunLight * 0.09;

  // paper throws light into its own corners, so they are warm and never black
  vec3 seen = pow(vec3(skyAt(uv, asShare(vAt.z))), vec3(0.85, 1.0, 1.15));
  // a lamp shines through the paper walls around it
  bounce += vLamp * (${GLOWS} ? 0.0 : 0.16 * (1.0 - 0.7 * abs(n.z)));

  // the edge of a shadow is warm, because the sunlight that gets there last is red
  vec3 sun = max(dot(n, toSun), 0.0) * pow(vec3(shaded), vec3(0.88, 1.0, 1.12));
  vec3 light = paper * (sunLight * (sun + through) + (sky + bounce) * seen);
  if (${GLOWS}) light += vLamp;
  #ifdef ROUND
    // the one polished thing: it mirrors a bright sky, a dark horizon and the page
    vec3 mirrored = reflect(-look, n);
    float up = mirrored.z;
    bool head = vOwn.z > ${f(HEAD_FROM)};
    vec3 room = mix(around.rgb * 1.25 + 0.12, head ? vec3(0.1, 0.05, 0.03) : vec3(0.42, 0.27, 0.17), smoothstep(-0.45, 0.02, up));
    room = mix(room, vec3(1.25, 1.2, 1.1), smoothstep(0.05, 0.5, up));
    // the head was turned on a lathe, so its light lies in two fans
    if (vOwn.z > ${f(1.03)}) {
      float turned = atan(vOwn.y, vOwn.x) - atan(toSun.y, toSun.x);
      float fans = pow(abs(cos(turned)), 5.0);
      float rings = 0.5 + 0.5 * sin(length(vOwn.xy) * 260.0);
      room = mix(vec3(0.62, 0.55, 0.5), vec3(1.45, 1.36, 1.2), fans) * (0.94 + 0.06 * rings);
    }
    float shine = pow(max(dot(mirrored, toSun), 0.0), 60.0) * shaded;
    light = paper * (sunLight * sun * 0.45 + room * mix(vec3(1.0), seen, 0.6)) + vec3(1.0, 0.8, 0.5) * shine * 1.8;
  #endif
  light *= 1.0 - fold * 0.16;
  float grain = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  gl_FragColor = vec4(onScreen(light) + (grain - 0.5) / 255.0, left);
}`;
