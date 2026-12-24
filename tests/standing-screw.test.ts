import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BoxGeometry, Mesh, MeshStandardMaterial, type Vector3 } from 'three';
import { inScene } from '../src/tin/framing.ts';
import { StandingScrew } from '../src/tin/screw.ts';
import type { View } from '../town/layout.ts';

const VIEW: View = {
  screen: [390, 844],
  at: [0, -10, 12],
  lookAt: [0, 0, 0],
  fov: 40,
  town: { x: [0, 390], y: [0, 844] },
};

/** A box that stands on the ground in the middle of the town. */
function box(high: number, wide: number): Mesh<BoxGeometry, MeshStandardMaterial> {
  const mesh = new Mesh(new BoxGeometry(wide, high, wide), new MeshStandardMaterial());
  mesh.position.y = high / 2;
  mesh.updateMatrixWorld(true);
  return mesh;
}

test('a load that comes onto a cart does not hide the screw in it', () => {
  const screw = new StandingScrew(box(1, 0.3));
  const fromEye = (): Vector3 => screw.position.clone().sub(inScene(VIEW.at));
  const [cart, load] = [box(0.5, 2), box(1.4, 1.6)];
  screw.drive(VIEW, [0, 0, 0.5], [cart], 1);
  const before = fromEye();
  screw.drive(VIEW, [0, 0, 0.5], [cart, load], 1);
  const after = fromEye();
  assert.ok(after.length() < before.length() - 0.5, `${after.length()} from the eye, not ${before.length()}`);
  assert.ok(after.angleTo(before) < 0.03, 'it left its place on the screen');
});
