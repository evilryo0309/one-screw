import {
  BackSide,
  BufferAttribute,
  BufferGeometry,
  Color,
  type Group,
  Mesh,
  type MeshStandardMaterial,
  ShaderMaterial,
  Vector2,
} from 'three';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import type { BakedMesh } from './assets.ts';
import { EXPOSURE, plain } from './colours.ts';
import { litByBake } from './surfaces.ts';

/** How wide the light edge round a lit part is, in pixels. */
const WIDE = 3;

const EDGE = new ShaderMaterial({
  side: BackSide,
  uniforms: { colour: { value: plain('#fffdf2') }, wide: { value: new Vector2() } },
  vertexShader: /* glsl */ `
    uniform vec2 wide;
    void main() {
      mat4 seen = projectionMatrix * modelViewMatrix;
      gl_Position = seen * vec4(position, 1.0);
      vec2 out_ = (seen * vec4(normal, 0.0)).xy / wide;
      gl_Position.xy += out_ / max(length(out_), 1e-5) * wide * gl_Position.w;
    }`,
  fragmentShader: /* glsl */ `
    uniform vec3 colour;
    void main() {
      gl_FragColor = vec4(colour, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
});

export function fitEdge(width: number, height: number, grow: number): void {
  EDGE.uniforms.wide?.value.set((2 * WIDE * grow) / width, (2 * WIDE * grow) / height);
}

/** The same shape with round corners, so that its edge has no gaps. */
function roundShape({ geometry }: BakedMesh): BufferGeometry {
  const from = geometry.getAttribute('position');
  const points = new Float32Array(from.count * 3);
  for (let i = 0; i < from.count; i++) points.set([from.getX(i), from.getY(i), from.getZ(i)], i * 3);
  const shape = new BufferGeometry();
  shape.setAttribute('position', new BufferAttribute(points, 3));
  shape.setIndex(geometry.index);
  const round = mergeVertices(shape, 1e-4);
  round.computeVertexNormals();
  return round;
}

/** Lets one piece light up. Returns the switch. A thin rope gets no edge, because it would become a bar. */
export function lightable(holder: Group, edged: boolean): (on: boolean) => void {
  const mesh = holder.children[0] as BakedMesh;
  const usual = mesh.material;
  let parts: { readonly bright: MeshStandardMaterial; readonly edge?: Mesh } | undefined;
  const make = () => {
    const bright = usual.clone();
    bright.emissive = new Color('white');
    bright.emissiveMap = usual.map;
    bright.emissiveIntensity = 0.3 / EXPOSURE;
    litByBake(bright, false);
    if (!edged) return { bright };
    const edge = new Mesh(roundShape(mesh), EDGE);
    edge.position.copy(mesh.position);
    edge.quaternion.copy(mesh.quaternion);
    edge.scale.copy(mesh.scale);
    holder.add(edge);
    return { bright, edge };
  };
  return (on) => {
    if (!parts && !on) return;
    parts ??= make();
    mesh.material = on ? parts.bright : usual;
    if (parts.edge) parts.edge.visible = on;
  };
}
