import { type MeshStandardMaterial, type Texture, Vector4 } from 'three';
import light from '../../models/light.json' with { type: 'json' };

const SHADES = 8;
const azimuth = (light.sun.azimuth * Math.PI) / 180;
const toward = [Math.cos(azimuth), Math.sin(azimuth)];

/** The boxes that darken what lies under and beside them, because the baked light does not know that they are there. */
export interface Shade {
  /** Middle and heading. */
  readonly x: number;
  readonly y: number;
  readonly turn: number;
  readonly halfLong: number;
  readonly halfWide: number;
  readonly corner: number;
  readonly bottom: number;
  readonly top: number;
}

const blank = () => Array.from({ length: SHADES }, () => new Vector4());
export const shades = {
  shadeCount: { value: 0 },
  shadeAt: { value: blank() },
  shadeSize: { value: blank() },
  shadeTurn: { value: blank() },
};

export function setShades(boxes: readonly Shade[]): void {
  shades.shadeCount.value = boxes.length;
  for (const [i, box] of boxes.entries()) {
    shades.shadeAt.value[i]?.set(box.x, box.y, box.bottom, box.top);
    shades.shadeSize.value[i]?.set(box.halfLong - box.corner, box.halfWide - box.corner, box.corner, 0);
    shades.shadeTurn.value[i]?.set(Math.cos(box.turn), Math.sin(box.turn), 0, 0);
  }
}

const PARS = /* glsl */ `
uniform int shadeCount;
uniform vec4 shadeAt[${SHADES}], shadeSize[${SHADES}], shadeTurn[${SHADES}];

vec3 townPosition() {
  vec3 p = cameraPosition - vViewPosition * mat3(viewMatrix);
  return vec3(p.x, -p.z, p.y);
}

// How much of the sky a place keeps when the boxes stand on or hang over it.
float shaded(vec3 p) {
  float open = 1.0;
  for (int i = 0; i < shadeCount; i++) {
    vec2 to = p.xy - shadeAt[i].xy;
    vec2 cs = shadeTurn[i].xy;
    vec2 q = abs(vec2(dot(to, cs), dot(to, vec2(-cs.y, cs.x)))) - shadeSize[i].xy;
    float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - shadeSize[i].z;
    float gap = max(shadeAt[i].z - p.z, 0.02);
    float high = shadeAt[i].w - p.z;
    if (high <= 0.0) continue;
    float beside = 0.5 * (1.0 - d / sqrt(d * d + high * high));
    float under = 1.0 - 0.5 * (1.0 + d / sqrt(d * d + gap * gap));
    open *= 1.0 - 0.92 * (d > 0.0 ? min(beside, 0.5) * d / (d + gap) + under * gap / (d + gap) : under);
  }
  return open;
}
`;

/** Baked light takes the place of the room's even light, and pressed shapes still catch it from their own side. */
const INDIRECT = (baked: string, keeps: string) => /* glsl */ `
  vec3 openLight = getIBLIrradiance(nonPerturbedNormal);
  vec3 bakedLight = ${baked};
  bakedLight *= bakedLight * float(${light.brightest}) * PI * ${keeps};
  vec3 bent = clamp(getIBLIrradiance(geometryNormal) / max(openLight, 0.001), 0.5, 1.7);
  irradiance += bakedLight * bent;
  radiance += getIBLRadiance(geometryViewDir, geometryNormal, material.roughness);
  const vec3 GREY = vec3(0.2126, 0.7152, 0.0722);
  float openness = clamp(dot(bakedLight, GREY) / max(dot(openLight, GREY), 0.001), 0.0, 1.0);
`;

const OCCLUDE = /* glsl */ `
  reflectedLight.indirectSpecular *=
    computeSpecularOcclusion(saturate(dot(geometryNormal, geometryViewDir)), openness, material.roughness);
`;

type Patch = (shader: { uniforms: Record<string, unknown>; fragmentShader: string }) => void;

function patch(material: MeshStandardMaterial, name: string, change: Patch): void {
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, shades);
    change(shader);
  };
  material.customProgramCacheKey = () => name;
}

/** For what the bake covered: the occlusion slot of its material holds the light that falls on it. */
export function litByBake(material: MeshStandardMaterial, stands: boolean): void {
  patch(material, stands ? 'standing' : 'moving', (shader) => {
    const keeps = stands ? 'mix(1.0, shaded(townPosition()), clamp(openUp, 0.0, 1.0))' : '1.0';
    shader.fragmentShader = shader.fragmentShader
      .replace('void main() {', `${stands ? PARS : ''}\nvoid main() {`)
      .replace(
        '#include <lights_fragment_maps>',
        `float openUp = (vec4(nonPerturbedNormal, 0.0) * viewMatrix).y;\n${INDIRECT('texture2D(aoMap, vAoMapUv).rgb', keeps)}`,
      )
      .replace('#include <aomap_fragment>', OCCLUDE);
  });
}

/**
 * The window's frame, as the sun throws it on the table: one soft bar on either side, clear of the town, the dial and
 * the screw.
 */
const WINDOW = /* glsl */ `
float window(vec2 p) {
  const vec2 toward = vec2(${toward.map((v) => v.toFixed(4)).join()});
  float d = abs(dot(p, vec2(-toward.y, toward.x)) - 0.3) - 10.6;
  return 1.0 - 0.8 * smoothstep(-0.7, 0.7, d) * (1.0 - smoothstep(1.3, 2.7, d));
}
`;

/** Three printed boards, laid side by side over the whole table, each starting at its own place in the log. */
export function asTable(material: MeshStandardMaterial, wood: Texture, tableLight: Texture): void {
  const { from, size } = light.table;
  patch(material, 'table', (shader) => {
    Object.assign(shader.uniforms, { wood: { value: wood }, tableLight: { value: tableLight } });
    shader.fragmentShader = shader.fragmentShader
      .replace(
        'void main() {',
        `uniform sampler2D wood, tableLight;\n${PARS}${WINDOW}\nvoid main() {\n  vec3 here = townPosition();`,
      )
      .replace(
        '#include <map_fragment>',
        /* glsl */ `
  vec2 board = mat2(0.9781, 0.2079, -0.2079, 0.9781) * here.xy / vec2(14.0, 2.4);
  float row = floor(board.y);
  float lot = fract(sin(row * 78.233) * 43758.5453);
  vec2 slope = vec2(1.0, 1.0 / 3.0);
  vec2 inBoard = vec2(board.x + lot, (floor(lot * 2.999) + clamp(fract(board.y), 0.004, 0.996)) / 3.0);
  vec3 grain = textureGrad(wood, inBoard, dFdx(board) * slope, dFdy(board) * slope).rgb;
  float seam = abs(fract(board.y) - 0.5) * 2.4;
  float wide = fwidth(board.y) * 2.4;
  grain *= mix(0.35, 1.0, 1.0 - smoothstep(1.2 - 0.014 - wide, 1.2 - 0.006, seam));
  diffuseColor.rgb = grain * (0.96 + 0.08 * fract(lot * 7.0));
`,
      )
      .replace(
        '#include <lights_fragment_maps>',
        `float sunny = window(here.xy);
  reflectedLight.directDiffuse *= sunny;
  reflectedLight.directSpecular *= sunny;
` +
          INDIRECT(
            `texture2D(tableLight, (here.xy - vec2(${from.map((v) => v.toFixed(2)).join()})) / ${size.toFixed(1)}).rgb`,
            'shaded(here)',
          ),
      )
      .replace('#include <aomap_fragment>', OCCLUDE);
  });
}
