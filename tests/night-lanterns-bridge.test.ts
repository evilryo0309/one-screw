import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { BufferGeometry, Mesh, Raycaster, Vector3 } from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import night from '../src/night-lanterns/assets/night.json' with { type: 'json' };
import { frame, viewFor } from '../src/night-lanterns/framing.ts';
import { inScene, matrixOf } from '../src/night-lanterns/placing.ts';
import { planOf } from '../src/night-lanterns/plans.ts';
import { filmOf } from '../src/play/film.ts';
import { accidents } from '../town/accidents.ts';
import { layout } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';
import { placesOf } from '../town/placing.ts';
import { project } from '../town/tap.ts';

const file = readFileSync(new URL('../src/night-lanterns/assets/town.glb', import.meta.url));
const { scene } = await new GLTFLoader()
  .setMeshoptDecoder(MeshoptDecoder)
  .parseAsync(file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer, '');
scene.updateMatrixWorld();

type Face = readonly [Vector3, Vector3, Vector3];

/** The leaf of the bridge as triangles in its own metres: its lamps, and all that may stand in front of them. */
function leafOf(): { lamps: Face[]; whole: Mesh } {
  const { geometry, matrixWorld } = scene.getObjectByName('pieces') as Mesh;
  const { position, _kind: kind } = geometry.attributes;
  const corners = geometry.index;
  assert.ok(position && kind && corners);
  const leaf = night.pieces.indexOf('leaf');
  const lamps: Face[] = [];
  const all: Vector3[] = [];
  for (let i = 0; i < corners.count; i += 3) {
    const three = [corners.getX(i), corners.getX(i + 1), corners.getX(i + 2)] as const;
    if (Math.round(kind.getX(three[0]) * 255) !== leaf) continue;
    const point = (v: number): Vector3 =>
      new Vector3().fromBufferAttribute(position, v).applyMatrix4(matrixWorld);
    const face: Face = [point(three[0]), point(three[1]), point(three[2])];
    all.push(...face);
    if (kind.getW(three[0]) > 0.5) lamps.push(face);
  }
  return { lamps, whole: new Mesh(new BufferGeometry().setFromPoints(all)) };
}
const { lamps, whole } = leafOf();
const [accident] = accidents;
assert.ok(accident);
const [state] = filmOf(accident).states;
assert.ok(state);
const moment = momentOf(layout, accident, state);

/** How many pixels of the page the leaf's lamps cover, as far as the leaf itself does not hide them. */
function litPixels(width: number, height: number, lift: number): number {
  const plan = planOf(layout, viewFor(width, height));
  const { view } = frame(plan.view, plan.plate, width, height);
  const stands = matrixOf(placesOf(layout, { ...moment, bridge: lift }).leaf);
  const eye = inScene(view.at).applyMatrix4(stands.clone().invert());
  let sum = 0;
  for (const [a, b, c] of lamps) {
    const out = b.clone().sub(a).cross(c.clone().sub(a));
    const toEye = eye.clone().sub(a).normalize();
    if (out.dot(toEye) <= 0) continue;
    const middle = a.clone().add(b).add(c).divideScalar(3).addScaledVector(out.normalize(), 0.002);
    if (new Raycaster(middle, toEye).intersectObject(whole).length) continue;
    const [p, q, r] = [a, b, c].map((point) => {
      const { x, y, z } = point.clone().applyMatrix4(stands);
      return project(view, [x, -z, y]);
    });
    assert.ok(p && q && r);
    sum += Math.abs((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])) / 2;
  }
  return sum;
}

for (const [width, height] of [
  [390, 844],
  [390, 664],
  [844, 390],
  [1280, 800],
] as const)
  test(`a bridge that is up shows a bright edge that a flat one hides, at ${width} x ${height}`, () => {
    const [up, flat] = [litPixels(width, height, layout.bridge.opensTo), litPixels(width, height, 0)];
    assert.ok(up >= 100, `${up.toFixed(0)} px of light when it is up`);
    assert.ok(up >= 3 * flat, `${up.toFixed(0)} px up and ${flat.toFixed(0)} px flat`);
  });
