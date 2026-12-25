import night from './assets/night.json' with { type: 'json' };
import { CRASH, ROUND } from './clock.ts';
import { HOUSES } from './houses.ts';

const { half, gamma, exposure, knee, brightestLamp } = night.light;
const number = (value: number): string => value.toFixed(5);

/** Light in one byte per colour, as models/night-lanterns/pictures.py codes it, and the last curve from light to screen. */
const LIGHT = /* glsl */ `
uniform vec2 screen;
uniform vec2 plate;

/** Where this pixel lies on the pictures that were baked from the game's camera. */
vec2 onPlate() {
  return 0.5 + (gl_FragCoord.xy / screen - 0.5) * plate;
}

vec3 lightOf(vec3 code) {
  // smoothing of edges reads a corner's light a little outside its triangle, where it can fall below nothing
  vec3 p = pow(max(code, 0.0), vec3(${number(gamma)}));
  return ${number(half)} * p / max(1.0 - p, 0.08);
}

vec3 shoulder(vec3 x) {
  const float room = ${number(1 - knee)};
  return mix(x, ${number(knee)} + room * (1.0 - exp((${number(knee)} - x) / (room * 1.7))), step(${number(knee)}, x));
}

/** looks/night-lanterns/develop.py does the same to the drawn picture. */
vec3 developed(vec3 rgb) {
  rgb = max(rgb, 0.0) * ${number(exposure)};
  float dark = exp(-dot(rgb, vec3(0.2126, 0.7152, 0.0722)) * 14.0);
  rgb = rgb * (1.0 + dark * vec3(-0.08, 0.0, 0.12)) + dark * vec3(0.0, 0.0006, 0.0030);
  vec2 off = abs(gl_FragCoord.xy / screen * 2.0 - 1.0);
  rgb *= 1.0 - 0.13 * dot(off * off * off, vec2(1.0));
  float top = max(max(rgb.r, rgb.g), max(rgb.b, 1e-5));
  rgb = 0.72 * rgb * (shoulder(vec3(top)).r / top) + 0.28 * shoulder(rgb);
  rgb = mix(rgb * 12.92, 1.055 * pow(max(rgb, 1e-5), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, rgb));
  float grain = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  return rgb + (grain - 0.5) / 255.0;
}
`;

/** After a crash the town burns lower everywhere but there. */
const HUSH = /* glsl */ `
/** Where it crashed, on the ground, and how much of the light is gone. */
uniform vec3 hush;

float hushed(vec3 at) {
  // the dial and the screw stand further out than the town
  float town = step(-0.34, at.y) * step(at.x, 6.1);
  return 1.0 - hush.z * town * smoothstep(1.3, 3.8, distance(vec2(at.x, -at.z), hush.xy));
}
`;

/** The light that the moving pieces throw on a place, and how much of the still light they leave there. */
const THROWN = /* glsl */ `
uniform vec4 spark;
uniform vec4 cold;

uniform sampler2D plan;
uniform vec4 field;

vec4 thrownOn(vec3 at, vec3 normal) {
  vec2 under = vec2(at.x, -at.z) + vec2(normal.x, -normal.z) * 0.30;
  vec4 seen = texture2D(plan, (under - field.xy) / field.zw);
  float high = max(at.y, 0.0);
  // the quay's edge keeps the light of the street off its own wall
  float falls = exp(-high * 1.3 + min(at.y, 0.0) * 9.0 * (1.0 - abs(normal.y))) * mix(0.75, 1.0, abs(normal.y));
  return vec4(seen.rgb * falls, mix(1.0, seen.a, exp(-high * 5.0) * max(normal.y, 0.0)));
}

vec3 bulb(vec4 lamp, vec3 rgb, float fades, vec3 at, vec3 normal) {
  vec3 way = lamp.xyz - at;
  float far2 = dot(way, way);
  return rgb * lamp.w * max(dot(normal, way * inversesqrt(far2 + 1e-4)), 0.0) / (far2 + 0.05) * exp(-far2 * fades);
}

/** The flash of a crash, and the cold light of the screw. */
vec3 suddenOn(vec3 at, vec3 normal) {
  return bulb(spark, vec3(1.0, 0.70, 0.36), 0.0, at, normal) + bulb(cold, vec3(0.42, 0.68, 1.0), 1.2, at, normal);
}
`;

export const STILL_VERTEX = /* glsl */ `
varying vec3 at;
varying vec3 up;
void main() {
  vec4 place = modelMatrix * vec4(position, 1.0);
  at = place.xyz;
  up = normalize(mat3(modelMatrix) * normal);
  gl_Position = projectionMatrix * viewMatrix * place;
}
`;

export const STILL_FRAGMENT = /* glsl */ `
/** What still water and wet stone give back at the angle of this camera. */
const float WATER = 0.14;
const float WET_STONE = 0.05;
/** The sea past the edge of the baked picture. */
const vec3 FAR_SEA = vec3(0.0016, 0.0050, 0.0170);
varying vec3 at;
varying vec3 up;
uniform sampler2D still;
uniform sampler2D paint;
uniform sampler2D wet;
uniform sampler2D sea;
uniform sampler2D veil;
uniform sampler2D houseLight[${HOUSES.length}];
uniform vec4 houseRect[${HOUSES.length}];
uniform float burns[${HOUSES.length}];
uniform sampler2D mirror;
uniform sampler2D ripple;
uniform float seconds;
uniform float seaShift;
/** The camera's way over the ground, as three.js counts x and z. */
uniform vec2 ahead;
${LIGHT}
${HUSH}
${THROWN}

vec3 houseAt(sampler2D light, vec4 rect, vec2 uv, float burn) {
  vec2 own = (vec2(uv.x, 1.0 - uv.y) - rect.xy) / (rect.zw - rect.xy);
  // the picture ends where the light is nearly gone, and a beam's last glimmer must not end in a straight line
  vec2 inside = smoothstep(0.0, 0.08, own) * smoothstep(0.0, 0.08, 1.0 - own);
  return lightOf(texture2D(light, vec2(own.x, 1.0 - own.y)).rgb) * (inside.x * inside.y * burn);
}

void main() {
  vec2 uv = gl_FragCoord.xy / screen;
  vec2 baked = onPlate();
  vec4 skin = texture2D(wet, baked);
  // sideways a wave bends what it mirrors by the same part of a metre in every window
  vec2 bends = vec2(screen.y / screen.x, 1.0);
  vec2 right = vec2(-ahead.y, ahead.x);
  vec2 edge = min(baked, 1.0 - baked);
  float onPicture = smoothstep(0.0, 0.05, min(edge.x, edge.y));
  vec3 houses = houseAt(houseLight[0], houseRect[0], baked, burns[0])
    + houseAt(houseLight[1], houseRect[1], baked, burns[1])
    + houseAt(houseLight[2], houseRect[2], baked, burns[2]);

  if (skin.a < 0.5) {
    // long across the view and short along it, as small waves look from here
    vec2 on = vec2(dot(at.xz, right) * 0.75, dot(at.xz, ahead) * 1.5);
    vec2 wave = (texture2D(ripple, on * 0.31 + seconds * vec2(0.010, 0.017)).rg - 0.5) * 0.4
      + (texture2D(ripple, on * 1.7 - seconds * vec2(0.021, 0.013)).rg - 0.5) * 0.9
      + (texture2D(ripple, on * 4.7 + seconds * vec2(0.031, 0.022)).rg - 0.5) * 1.3;
    vec2 bent = wave * vec2(0.0065, 0.026) * bends;
    vec3 water = lightOf(texture2D(sea, baked + bent * plate).rgb) + lightOf(texture2D(veil, baked).rgb) + houses;
    water = mix(FAR_SEA, water, onPicture);
    vec4 seen = texture2D(mirror, uv + bent + vec2(0.0, seaShift));
    gl_FragColor = vec4(developed(mix(water, seen.rgb * 0.48, seen.a * 0.8)), 1.0);
    return;
  }

  vec3 light = mix(FAR_SEA, lightOf(texture2D(still, baked).rgb) + houses, onPicture) * hushed(at);
  vec3 paints = texture2D(paint, baked).rgb;
  vec4 thrown = thrownOn(at, up);
  light = light * thrown.a + paints * paints * (thrown.rgb + suddenOn(at, up));
  if (up.y > 0.9 && abs(at.y) < 0.05) {
    // a puddle mirrors sharply, and a wet stone only smears what stands behind it
    float puddle = smoothstep(0.25, 0.75, skin.r);
    vec2 tilt = skin.gb * 2.0 - 1.0;
    vec2 leans = vec2(tilt.x * right.x - tilt.y * right.y, tilt.y * ahead.y - tilt.x * ahead.x);
    vec4 seen = texture2D(mirror, uv + leans * vec2(0.014, 0.09) * bends, mix(4.2, 0.0, puddle));
    light = light * (1.0 - seen.a * mix(0.05, 0.45, puddle)) + seen.rgb * mix(WET_STONE, WATER, puddle);
  }
  gl_FragColor = vec4(developed(light), 1.0);
}
`;

const PIECES = night.pieces.length + 1;
const isScrew = ['screw', 'thread'].map((name) => `piece == ${night.pieces.indexOf(name)}`).join(' || ');

export const PIECE_VERTEX = /* glsl */ `
attribute vec4 _paint;
attribute vec4 _light;
attribute vec4 _kind;
uniform mat4 pieces[${PIECES}];
uniform float flip;
varying vec3 at;
varying vec3 up;
varying vec4 paint;
varying vec4 own;
varying vec3 kind;
/** From the middle of the screw to here, and the way the screw points. Nothing for every other piece. */
varying vec3 fromAxis;
varying vec3 axis;
void main() {
  int piece = int(_kind.x * 255.0 + 0.5);
  vec4 place = pieces[piece] * modelMatrix * vec4(position, 1.0);
  at = place.xyz;
  fromAxis = (${isScrew}) ? at - pieces[piece][3].xyz : vec3(0.0);
  axis = pieces[piece][1].xyz;
  up = mat3(pieces[piece]) * mat3(modelMatrix) * normal;
  place.y *= flip;
  paint = _paint;
  own = _light;
  kind = _kind.yzw;
  gl_Position = projectionMatrix * viewMatrix * place;
}
`;

export const PIECE_FRAGMENT = /* glsl */ `
varying vec3 at;
varying vec3 up;
varying vec4 paint;
varying vec4 own;
varying vec3 kind;
varying vec3 fromAxis;
varying vec3 axis;
uniform sampler2D lamplight;
uniform sampler2D houseField;
uniform sampler2D around;
uniform vec4 lampField;
uniform float burns[${HOUSES.length}];
${LIGHT}
${HUSH}
${THROWN}

/** A side that faces a lamp gets less than the ground under it. */
const float OTHERS = 0.6;
const vec3 SKY = vec3(0.020, 0.075, 0.250);
/** What all the lamps together send up from the streets, to things that hang too high for any one of them. */
const vec3 STREETS = vec3(0.34, 0.17, 0.10);
const vec3 MOONLIGHT = vec3(0.052, 0.076, 0.115);
const vec3 MOON = normalize(vec3(-0.62, 0.72, -0.52));

vec3 reflected(vec3 way) {
  vec2 uv = vec2(0.5 + atan(way.z, way.x) / 6.2831853, 1.0 - acos(clamp(way.y, -1.0, 1.0)) / 3.14159265);
  return lightOf(texture2D(around, uv).rgb);
}

/** Steel from a lathe, under a strip lamp at its left, a lit town at its right and a black sky over it. */
vec3 steel(vec3 n, vec3 eye, vec3 between) {
  vec3 up = normalize(axis);
  float high = dot(fromAxis, up);
  // fine rings round the axis draw the light on the flat out into a bow tie
  vec3 lamp = cross(up, normalize(cross(eye, up) + 0.5 * between));
  float along = dot(normalize(cross(up, fromAxis)), normalize(lamp));
  float top = 0.26 + 1.15 * pow(along * along, 4.0);
  // a thread is a stack of thin discs, but shines like the rod that it was cut from
  vec3 faces = high < 0.0 ? normalize(fromAxis - up * high) : n;
  float across = dot(faces, normalize(cross(eye, up)));
  float strip = exp(-pow((across + 0.52) / 0.20, 2.0)) + 0.28 * exp(-pow((across - 0.30) / 0.16, 2.0));
  vec3 town = vec3(1.0, 0.45, 0.12) * 0.34 * exp(-pow((across - 0.78) / 0.16, 2.0));
  float over = dot(n, up);
  vec3 sides = (vec3(0.05 + strip) + town) * smoothstep(-0.9, 0.6, over);
  return mix(sides, vec3(top), high < 0.0 ? 0.0 : smoothstep(0.80, 0.95, over));
}

void main() {
  vec3 colour = paint.rgb * paint.rgb;
  float shines = kind.x * kind.x * ${number(brightestLamp)};
  vec3 light = colour * shines;
#ifdef MIRRORED
  // the boat's keel, and a screw that is drawn close to the eye
  if (at.y < -0.36 || at.y > 4.5) discard;
  // what hangs high would lie on the stones as brightly as a thing that stands there
  light *= mix(1.0, 2.4, kind.z) * exp(-max(at.y - 1.3, 0.0) * 1.8);
#endif
  if (kind.z < 0.5) {
#ifdef MIRRORED
    vec3 n = normalize(up);
#else
    vec3 n = normalize(gl_FrontFacing ? up : -up);
#endif
    vec2 on = (vec2(at.x, -at.z) + vec2(n.x, -n.z) * 0.25 - lampField.xy) / lampField.zw;
    vec3 houses = texture2D(houseField, on).rgb;
    vec3 near = lightOf(texture2D(lamplight, on).rgb);
    near += vec3(1.0, 0.46, 0.13) * dot(lightOf(houses), vec3(burns[0], burns[1], burns[2]));
    near *= exp(-max(at.y - 0.5, 0.0) * 0.9) * (0.62 + 0.38 * n.y);
    vec3 falls = lightOf(own.rgb) + near + SKY * own.a * (0.6 + 0.4 * n.y) + MOONLIGHT * max(dot(n, MOON), 0.0) * own.a;
    falls += STREETS * smoothstep(0.7, 1.8, at.y) * (0.75 - 0.25 * n.y);
    falls += suddenOn(at, n);
#ifndef MIRRORED
    vec4 thrown = thrownOn(at, n);
    falls += thrown.rgb * thrown.a * OTHERS;
    near += thrown.rgb * thrown.a * OTHERS;
#endif
    vec3 eye = normalize(at - cameraPosition);
    float edge = pow(1.0 - max(dot(n, -eye), 0.0), 5.0);
    vec3 seen = reflected(reflect(eye, n));
    // bare metal shines with the lamps that hang on it, most of all where it leans back to the eye
    vec3 between = normalize(vec3(0.0, 1.0, 0.0) - eye);
    vec3 shine = vec3(0.12 + 1.1 * pow(max(dot(n, between), 0.0), 8.0));
    if (dot(fromAxis, fromAxis) > 0.0) {
      shine = steel(n, eye, between);
      seen *= 0.4;
      near = vec3(0.0);
    }
    light += colour * lightOf(own.rgb) * paint.a * shine;
    // worn metal takes the light of the lamps round it, and not only their picture
    light += colour * near * paint.a * 1.8;
    light += colour * falls * (1.0 - paint.a) + seen * mix(vec3(kind.y * (0.04 + 0.5 * edge)), colour, paint.a);
  }
  light *= hushed(at);
#ifdef MIRRORED
  gl_FragColor = vec4(light, 1.0);
#else
  gl_FragColor = vec4(developed(light), 1.0);
#endif
}
`;

export const HALO_VERTEX = /* glsl */ `
attribute vec4 centre;
attribute vec4 tint;
attribute vec4 shape;
uniform mat4 pieces[${PIECES}];
varying vec2 uv2;
varying vec3 rgb;
varying float streak;
${HUSH}
void main() {
  vec4 place = pieces[int(centre.w + 0.5)] * vec4(centre.xyz, 1.0);
  rgb = tint.rgb * hushed(place.xyz);
  place.xyz += normalize(cameraPosition - place.xyz) * tint.a;
  vec4 seen = viewMatrix * place;
  float c = cos(shape.z);
  float s = sin(shape.z);
  vec2 off = position.xy * shape.xy;
  seen.xy += vec2(off.x * c - off.y * s, off.x * s + off.y * c);
  uv2 = position.xy;
  streak = shape.w;
  gl_Position = projectionMatrix * seen;
}
`;

export const HALO_FRAGMENT = /* glsl */ `
varying vec2 uv2;
varying vec3 rgb;
varying float streak;
${LIGHT}
void main() {
  float r = length(uv2);
  float soft = max(1.0 - r, 0.0);
  float amount = soft * soft * soft * (0.45 + 0.012 / (r * r + 0.02));
  float along = max(1.0 - abs(uv2.x), 0.0);
  // a ray is a thin blade: broad at its root and sharp at its end
  amount = mix(amount, exp(-uv2.y * uv2.y * 26.0 / (along * along + 0.004)) * along * along, streak);
  vec3 light = developed(rgb * amount) - developed(vec3(0.0));
  gl_FragColor = vec4(light, 1.0);
}
`;

export const BEAM_VERTEX = /* glsl */ `
attribute vec4 start;
attribute vec4 way;
attribute vec4 shape;
attribute vec3 tint;
uniform mat4 pieces[${PIECES}];
varying vec3 at;
varying vec3 out2;
varying vec4 rgbAlong;
${HUSH}
void main() {
  mat4 piece = pieces[int(start.w + 0.5)];
  vec3 x = way.xyz;
  vec3 y = normalize(cross(vec3(0.0, abs(x.y) > 0.9 ? 0.0 : 1.0, abs(x.y) > 0.9 ? 1.0 : 0.0), x));
  vec3 z = cross(x, y);
  float wide = mix(shape.y, shape.z, position.x);
  vec3 round2 = y * position.y + z * position.z;
  vec4 place = piece * vec4(start.xyz + x * position.x * shape.x + round2 * wide, 1.0);
  at = place.xyz;
  out2 = mat3(piece) * round2;
  rgbAlong = vec4(tint * way.w * hushed(at), position.x);
  gl_Position = projectionMatrix * viewMatrix * place;
}
`;

export const BEAM_FRAGMENT = /* glsl */ `
varying vec3 at;
varying vec3 out2;
varying vec4 rgbAlong;
${LIGHT}
void main() {
  float u = rgbAlong.w;
  float middle = pow(abs(dot(normalize(out2), normalize(cameraPosition - at))), 2.6);
  float fade = pow(max(1.0 - u, 0.0), 2.4) / (1.0 + 3.0 * u) * smoothstep(0.0, 0.03, u);
  gl_FragColor = vec4(developed(rgbAlong.rgb * (middle * fade)) - developed(vec3(0.0)), 1.0);
}
`;

export const DIAL_VERTEX = /* glsl */ `
varying vec2 on;
void main() {
  on = position.xy;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

export const DIAL_FRAGMENT = /* glsl */ `
varying vec2 on;
uniform sampler2D still;
uniform float seconds;
uniform vec2 marks;
${LIGHT}
vec2 wayTo(float mark) {
  float a = mark / ${number(ROUND)} * 6.2831853;
  return vec2(sin(a), cos(a));
}

/** Four rays, the long two a little turned, as the spark in the town has them. */
float star(vec2 p) {
  const float TURN = 0.35;
  vec2 q = abs(mat2(cos(TURN), -sin(TURN), sin(TURN), cos(TURN)) * p);
  float ray = max(0.24 * max(1.0 - q.x / 0.78, 0.0) - q.y, 0.24 * max(1.0 - q.y / 0.62, 0.0) - q.x);
  return smoothstep(-0.02, 0.05, ray);
}

void main() {
  float far = length(on);
  float turn = fract(atan(on.x, on.y) / 6.2831853);
  vec3 light = lightOf(texture2D(still, onPlate()).rgb);
  vec3 glass = mix(vec3(0.62, 0.115, 0.004), vec3(1.42, 0.62, 0.075), 1.0 - smoothstep(0.0, 1.22, far * 1.16));
  float ink = clamp(light.r / glass.r, 0.0, 1.0);
  float band = step(0.80, far) * step(far, 0.985) * step(turn, seconds / ${number(ROUND)});
  vec3 done = mix(light, vec3(0.60, 0.030, 0.003) * ink, band);
  float seen = band;
  if (marks.x >= 0.0) {
    // the star of the crash on a red lamp, in a dark collar that parts it from the red band
    vec2 from = (on - ${number(CRASH.out)} * wayTo(marks.x)) / ${number(CRASH.reach)};
    float out2 = length(from);
    float soft = fwidth(out2);
    float glow = 0.75 * exp(-max(out2 - 1.0, 0.0) * 4.5) * (1.0 - smoothstep(1.5, 2.0, out2));
    done = mix(done, vec3(1.5, 0.05, 0.025), glow);
    seen = max(seen, glow);
    float lamp = 1.0 - smoothstep(0.80 - soft, 0.80 + soft, out2);
    vec3 red = vec3(1.7, 0.045, 0.030) * (1.15 - 0.5 * out2 * out2);
    red = mix(red, vec3(3.0, 2.4, 1.6), star(from));
    float collar = 1.0 - smoothstep(1.0 - soft, 1.0 + soft, out2);
    done = mix(done, mix(vec3(0.006, 0.004, 0.008), red, lamp), collar);
    seen = max(seen, collar);
  }
  if (marks.y >= 0.0) {
    float bead = 1.0 - smoothstep(0.052, 0.062, distance(on, 1.045 * wayTo(marks.y)));
    done = mix(done, vec3(0.7, 1.5, 2.6), bead);
    seen = max(seen, bead);
  }
  if (seen < 0.01) discard;
  gl_FragColor = vec4(developed(done), seen);
}
`;

/** One piece's light and shade, laid on the plan. Light adds up, and shade multiplies what is left in alpha. */
export const POOL_VERTEX = /* glsl */ `
attribute vec2 corner;
attribute vec4 sides;
attribute vec4 tile;
uniform vec4 field;
varying vec2 uv2;
varying vec2 power;
void main() {
  vec2 share = position.xy * 0.5 + 0.5;
  vec2 on = corner + sides.xy * share.x + sides.zw * share.y;
  uv2 = (tile.xy + share) / vec2(3.0, 2.0);
  power = tile.zw;
  gl_Position = vec4((on - field.xy) / field.zw * 2.0 - 1.0, 0.0, 1.0);
}
`;

export const POOL_FRAGMENT = /* glsl */ `
varying vec2 uv2;
varying vec2 power;
uniform sampler2D pools;
${LIGHT}
void main() {
  vec4 seen = texture2D(pools, uv2);
  gl_FragColor = vec4(lightOf(seen.rgb) * power.x, mix(1.0, seen.a, power.y));
}
`;

/** Every point of a piece, but only of those that are chosen. The feet of mill, signal and bridge follow the pieces. */
export const CHOSEN_VERTEX = /* glsl */ `
attribute vec4 _kind;
uniform mat4 pieces[${PIECES}];
uniform float chosen[${PIECES + night.feet.length}];
void main() {
  int which = int(_kind.x * 255.0 + 0.5);
  vec4 place = pieces[min(which, ${PIECES - 1})] * modelMatrix * vec4(position, 1.0);
  gl_Position = chosen[which] > 0.5 ? projectionMatrix * viewMatrix * place : vec4(2.0, 2.0, 2.0, 1.0);
}
`;

export const CHOSEN_FRAGMENT = /* glsl */ `
void main() {
  gl_FragColor = vec4(1.0);
}
`;

export const FLAT_VERTEX = /* glsl */ `
varying vec2 uv2;
void main() {
  uv2 = position.xy * 0.5 + 0.5;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}
`;

/** An edge of cold light round the part under the finger. */
export const EDGE_FRAGMENT = /* glsl */ `
varying vec2 uv2;
uniform sampler2D chosenMask;
uniform vec2 screen;
uniform float pixel;
void main() {
  float here = texture2D(chosenMask, uv2).r;
  float near = 0.0;
  float wide = 0.0;
  for (int i = 0; i < 12; i++) {
    float a = float(i) * 0.5235988;
    vec2 way = vec2(cos(a), sin(a)) * pixel / screen;
    near = max(near, texture2D(chosenMask, uv2 + way * 2.2).r);
    wide += texture2D(chosenMask, uv2 + way * 6.5).r / 12.0;
  }
  float edge = (1.0 - here) * (near * 0.95 + wide * 0.55) + here * 0.10;
  gl_FragColor = vec4(vec3(0.72, 0.88, 1.0) * min(edge, 1.0), 1.0);
}
`;

/** Marks over the picture: a screw hole, or the strokes over a part that is held. */
export const SIGN_VERTEX = /* glsl */ `
attribute vec4 centre;
attribute vec2 kind;
uniform vec2 screen;
uniform float pixel;
varying vec2 on;
varying float strain;
varying float wide;
void main() {
  on = position.xy * 1.5;
  strain = kind.x;
  wide = kind.y;
  // on the same pixels, but nearer than every roof and further off than the screw in the hand, see CLOSE in screw.ts
  vec3 seen = (viewMatrix * vec4(centre.xyz, 1.0)).xyz;
  gl_Position = projectionMatrix * vec4(seen * 0.65, 1.0);
  // the strokes stand over the hole and not on it
  vec2 off = on * wide * 0.5 + vec2(0.0, strain * wide * 0.62);
  gl_Position.xy += off * pixel * 2.0 / screen * gl_Position.w;
}
`;

export const SIGN_FRAGMENT = /* glsl */ `
varying vec2 on;
varying float strain;
varying float wide;

float stroke(vec2 p, float turn) {
  vec2 way = vec2(sin(turn), cos(turn));
  vec2 from = p - way * 0.18 + vec2(0.0, 0.55);
  return distance(from, way * clamp(dot(from, way), 0.25, 0.95));
}

void main() {
  float soft = 1.6 / wide;
  vec4 sign;
  if (strain > 0.5) {
    float far = min(stroke(on, 0.0), min(stroke(on, 0.62), stroke(on, -0.62)));
    float core = 1.0 - smoothstep(0.075, 0.075 + soft, far);
    float rim = 1.0 - smoothstep(0.15, 0.15 + soft * 2.0, far);
    sign = vec4(mix(vec3(0.05, 0.03, 0.05), vec3(1.0, 0.86, 0.52), core), rim * mix(0.75, 1.0, core));
  } else {
    float far = length(on);
    float ring = smoothstep(0.62 - soft, 0.62, far) * (1.0 - smoothstep(0.96, 0.96 + soft, far));
    float glow = exp(-max(far - 0.96, 0.0) * 5.5) * 0.45;
    float dark = 1.0 - smoothstep(0.64, 0.64 + soft, far);
    vec3 rgb = mix(vec3(0.35, 0.62, 1.0), vec3(0.93, 0.98, 1.0), ring);
    sign = vec4(mix(rgb, vec3(0.01, 0.02, 0.06), dark), max(max(ring, dark * 0.92), glow * step(0.96, far)));
  }
  sign.a *= 1.0 - smoothstep(1.35, 1.5, max(abs(on.x), abs(on.y)));
  if (sign.a < 0.004) discard;
  gl_FragColor = sign;
}
`;

/** Light that lies flat on the stones: the lamps of the flour cart's way, or the red ring round a crash. */
export const FLOOR_VERTEX = /* glsl */ `
varying vec2 on;
void main() {
  on = uv * 2.0 - 1.0;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

export const WAY_FRAGMENT = /* glsl */ `
varying vec2 on;
void main() {
  vec2 p = vec2(on.x, abs(on.y));
  // an arrow head of two strokes that meet at the front
  vec2 way = normalize(vec2(-0.62, 0.78));
  vec2 from = p - vec2(0.34, 0.0);
  float far = distance(from, way * clamp(dot(from, way), 0.0, 0.62));
  float core = 1.0 - smoothstep(0.085, 0.14, far);
  float glow = exp(-far * 7.0) * (1.0 - smoothstep(0.75, 1.0, length(on)));
  gl_FragColor = vec4(vec3(1.0, 0.24, 0.62) * (core * 0.95 + glow * 0.5) + vec3(0.25) * core, 1.0);
}
`;

export const RING_FRAGMENT = /* glsl */ `
varying vec2 on;
uniform float power;
void main() {
  float far = abs(length(on) - 0.74);
  float core = 1.0 - smoothstep(0.022, 0.036, far);
  float glow = exp(-far * 13.0) * (1.0 - smoothstep(0.86, 1.0, length(on)));
  vec3 light = vec3(1.0, 0.115, 0.075) * core + vec3(0.85, 0.05, 0.03) * glow * 0.55;
  gl_FragColor = vec4(light, core * 0.94) * power;
}
`;
