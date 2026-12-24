import night from './assets/night.json' with { type: 'json' };
import { HOUSES } from './houses.ts';

const { half, gamma, exposure, knee, brightestLamp } = night.light;
const number = (value: number): string => value.toFixed(5);

/** Light in one byte per colour, as models/night-lanterns/pictures.py codes it, and the last curve from light to screen. */
const LIGHT = /* glsl */ `
uniform vec2 screen;
uniform vec2 plate;
uniform float dimmed;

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

/** The light that the moving pieces throw on a place, and how much of the still light they leave there. */
const THROWN = /* glsl */ `
uniform vec3 crash;

#ifdef PLAN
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
#endif

#ifdef LAMPS
uniform vec4 lampAt[LAMPS];
uniform vec4 lampTo[LAMPS];
uniform vec3 lampRgb[LAMPS];
uniform vec4 boxes[BOXES];
uniform vec2 boxSizes[BOXES];

vec4 thrownOn(vec3 at, vec3 normal) {
  vec3 sum = vec3(0.0);
  for (int i = 0; i < LAMPS; i++) {
    vec3 way = lampAt[i].xyz - at;
    float far2 = dot(way, way) + 0.01;
    vec3 to = way * inversesqrt(far2);
    float cone = lampTo[i].w > 1.0 ? 1.0 : smoothstep(lampTo[i].w, lampAt[i].w, -dot(to, lampTo[i].xyz));
    sum += lampRgb[i] * (max(dot(normal, to), 0.0) * cone / far2);
  }
  float left = 1.0;
  if (at.y < 0.05) {
    vec2 flat2 = vec2(at.x, -at.z);
    for (int i = 0; i < BOXES; i++) {
      vec2 off = flat2 - boxes[i].xy;
      vec2 cs = boxes[i].zw;
      vec2 own = abs(vec2(dot(off, cs), dot(off, vec2(-cs.y, cs.x)))) - boxSizes[i];
      left *= mix(0.15, 1.0, smoothstep(-0.10, 0.45, length(max(own, 0.0)) + min(max(own.x, own.y), 0.0)));
    }
  }
  return vec4(sum, left);
}
#endif

/** The flash on the stones round the two things that hit. */
vec3 flash(vec3 at, vec3 normal) {
  vec3 way = vec3(crash.x, 0.75, -crash.y) - at;
  float far2 = dot(way, way) + 0.05;
  return vec3(1.0, 0.70, 0.36) * crash.z * max(dot(normal, way * inversesqrt(far2)), 0.0) / far2;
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
${LIGHT}
${THROWN}

vec3 houseAt(sampler2D light, vec4 rect, vec2 uv, float burn) {
  vec2 own = (vec2(uv.x, 1.0 - uv.y) - rect.xy) / (rect.zw - rect.xy);
  vec2 inside = step(0.0, own) * step(own, vec2(1.0));
  return lightOf(texture2D(light, vec2(own.x, 1.0 - own.y)).rgb) * (inside.x * inside.y * burn);
}

void main() {
  vec2 uv = gl_FragCoord.xy / screen;
  vec2 baked = onPlate();
  vec4 skin = texture2D(wet, baked);
  vec3 houses = houseAt(houseLight[0], houseRect[0], baked, burns[0])
    + houseAt(houseLight[1], houseRect[1], baked, burns[1])
    + houseAt(houseLight[2], houseRect[2], baked, burns[2]);

  if (skin.a < 0.5) {
    // long across the view and short along it, as small waves look from here
    vec2 on = vec2(at.z * 0.55, at.x * 1.5);
    vec2 wave = (texture2D(ripple, on * 0.31 + seconds * vec2(0.010, 0.017)).rg - 0.5) * 0.35
      + (texture2D(ripple, on * 1.13 - seconds * vec2(0.021, 0.013)).rg - 0.5) * 0.9
      + (texture2D(ripple, on * 2.9 + seconds * vec2(0.031, 0.022)).rg - 0.5) * 0.9;
    vec2 bent = wave * vec2(0.014, 0.026);
    vec3 water = (lightOf(texture2D(sea, baked + bent).rgb) + lightOf(texture2D(veil, baked).rgb) + houses) * dimmed;
    vec4 seen = texture2D(mirror, uv + bent + vec2(0.0, seaShift));
    gl_FragColor = vec4(developed(mix(water, seen.rgb * 0.62, seen.a * 0.8)), 1.0);
    return;
  }

  vec3 light = (lightOf(texture2D(still, baked).rgb) + houses) * dimmed;
  vec3 paints = texture2D(paint, baked).rgb;
  vec4 thrown = thrownOn(at, up);
  light = light * thrown.a + paints * paints * (thrown.rgb + flash(at, up));
  if (up.y > 0.9 && abs(at.y) < 0.05) {
    // a puddle mirrors sharply, and a wet stone only smears what stands behind it
    float puddle = smoothstep(0.25, 0.75, skin.r);
    vec2 tilt = skin.gb * 2.0 - 1.0;
    vec4 seen = texture2D(mirror, uv + vec2(tilt.y, tilt.x) * vec2(0.03, 0.09), mix(4.2, 0.0, puddle));
    light = light * (1.0 - seen.a * mix(0.05, 0.45, puddle)) + seen.rgb * mix(WET_STONE, WATER, puddle);
  }
  gl_FragColor = vec4(developed(light), 1.0);
}
`;

const PIECES = night.pieces.length + 1;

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
void main() {
  int piece = int(_kind.x * 255.0 + 0.5);
  vec4 place = pieces[piece] * modelMatrix * vec4(position, 1.0);
  at = place.xyz;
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
uniform sampler2D lamplight;
uniform sampler2D houseField;
uniform sampler2D around;
uniform vec4 lampField;
uniform float burns[${HOUSES.length}];
${LIGHT}
${THROWN}

const vec3 SKY = vec3(0.020, 0.075, 0.250);
const vec3 MOONLIGHT = vec3(0.052, 0.076, 0.115);
const vec3 MOON = normalize(vec3(-0.62, 0.72, -0.52));

vec3 reflected(vec3 way) {
  vec2 uv = vec2(0.5 + atan(way.z, way.x) / 6.2831853, 1.0 - acos(clamp(way.y, -1.0, 1.0)) / 3.14159265);
  return lightOf(texture2D(around, uv).rgb);
}

void main() {
  vec3 colour = paint.rgb * paint.rgb;
  float shines = kind.x * kind.x * ${number(brightestLamp)};
  vec3 light = colour * shines;
#ifdef MIRRORED
  if (at.y < -0.36) discard;
  light *= mix(1.0, 3.2, kind.z);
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
    near *= exp(-max(at.y - 0.5, 0.0) * 0.9) * (0.62 + 0.38 * n.y) * dimmed;
    vec3 falls = lightOf(own.rgb) + near + SKY * own.a * (0.6 + 0.4 * n.y) + MOONLIGHT * max(dot(n, MOON), 0.0) * own.a;
    falls += flash(at, n);
#ifndef MIRRORED
    vec4 thrown = thrownOn(at, n);
    falls += thrown.rgb * thrown.a * OTHERS;
#endif
    vec3 eye = normalize(at - cameraPosition);
    float edge = pow(1.0 - max(dot(n, -eye), 0.0), 5.0);
    vec3 seen = reflected(reflect(eye, n));
    light += colour * falls * (1.0 - paint.a) + seen * mix(vec3(kind.y * (0.04 + 0.5 * edge)), colour, paint.a);
  }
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
void main() {
  vec4 place = pieces[int(centre.w + 0.5)] * vec4(centre.xyz, 1.0);
  place.xyz += normalize(cameraPosition - place.xyz) * (0.12 + shape.w * 2.5);
  vec4 seen = viewMatrix * place;
  float c = cos(shape.z);
  float s = sin(shape.z);
  vec2 off = position.xy * shape.xy;
  seen.xy += vec2(off.x * c - off.y * s, off.x * s + off.y * c);
  uv2 = position.xy;
  rgb = tint.rgb * tint.a;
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
  amount = mix(amount, exp(-uv2.y * uv2.y * 130.0) * along * along * along, streak);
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
  rgbAlong = vec4(tint * way.w, position.x);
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
void main() {
  float far = length(on);
  float turn = fract(atan(on.x, on.y) / 6.2831853);
  vec3 light = lightOf(texture2D(still, onPlate()).rgb);
  vec3 glass = mix(vec3(0.62, 0.115, 0.004), vec3(1.42, 0.62, 0.075), 1.0 - smoothstep(0.0, 1.22, far * 1.16));
  float ink = clamp(light.r / glass.r, 0.0, 1.0);
  float band = step(0.80, far) * step(far, 0.985) * step(turn, seconds / 20.0);
  vec3 done = mix(light, vec3(0.60, 0.030, 0.003) * ink, band);
  float seen = band;
  for (int i = 0; i < 2; i++) {
    float mark = i == 0 ? marks.x : marks.y;
    if (mark < 0.0) continue;
    float a = mark / 20.0 * 6.2831853;
    float bead = 1.0 - smoothstep(0.052, 0.062, distance(on, 1.045 * vec2(sin(a), cos(a))));
    done = mix(done, i == 0 ? vec3(2.7, 0.10, 0.05) : vec3(0.7, 1.5, 2.6), bead);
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
