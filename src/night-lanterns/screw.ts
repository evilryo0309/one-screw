import { Matrix4, Quaternion, Vector3 } from 'three';
import type { View } from '../../town/layout.ts';
import { rayAt } from '../../town/tap.ts';
import type { Shown } from '../play/look.ts';
import type { PartId, Point } from '../rules/town.ts';
import { inScene } from './placing.ts';

/** harbour.screw: how far the tip is under the head, and how wide the head is, in the model's own metres. */
const LONG = 0.94;
const HEAD = 0.62;
/** Where the screw stands on its post, as bake.py says. */
export interface Post {
  readonly at: Point;
  readonly faces: number;
  readonly size: number;
}

const DOWN = new Vector3(0, -1, 0);
const TURNS = 5;
/** The head on the screen, in pixels: carried, and at least when it is home. */
const SEEN = { carried: 34, home: 28 };
/** The head of a screw that is home, in the town's metres. */
const HOME = 0.42;
/**
 * A screw that is carried or in a part is drawn on the same pixels, but this much of the way from the eye to its place
 * and smaller by as much. So no roof, sack or jib hides it.
 */
const CLOSE = 0.5;

const matrix = (at: Vector3, turn: Quaternion, size: number, long = 1): Matrix4 =>
  new Matrix4().compose(at, turn, new Vector3(size, size * long, size));

/** How the screw stands in one picture. Its thread is as long as what still looks out of the part. */
export function screwIn(
  view: View,
  post: Post,
  screw: Shown['screw'],
  holeOf: (part: PartId) => Point,
): { readonly head: Matrix4; readonly thread: Matrix4 } {
  if (screw.on === 'table') {
    const turn = new Quaternion().setFromAxisAngle(DOWN, (-post.faces * Math.PI) / 180);
    const head = matrix(inScene(post.at), turn, post.size);
    return { head, thread: head };
  }
  const eye = inScene(view.at);
  const ahead = inScene(view.lookAt).sub(eye);
  const place =
    screw.on === 'finger'
      ? inScene(rayAt(view, screw.x, screw.y)).setLength(ahead.length() * CLOSE)
      : inScene(holeOf(screw.part)).sub(eye).multiplyScalar(CLOSE);
  ahead.normalize();
  const metresPerPixel = (2 * Math.tan((view.fov * Math.PI) / 360) * place.dot(ahead)) / view.screen[1];
  const down = ahead.addScaledVector(DOWN, 0.7).normalize();
  const turned = screw.on === 'finger' ? 0 : screw.turned;
  const wide =
    screw.on === 'finger'
      ? SEEN.carried * metresPerPixel
      : Math.max(SEEN.home * metresPerPixel, HOME * CLOSE);
  const size = wide / HEAD;
  const turn = new Quaternion()
    .setFromUnitVectors(DOWN, down)
    .multiply(new Quaternion().setFromAxisAngle(DOWN, turned * TURNS * 2 * Math.PI));
  const left = Math.max(1 - turned, 0.001);
  const at = place.add(eye).addScaledVector(down, -LONG * left * size);
  return { head: matrix(at, turn, size), thread: matrix(at, turn, size, left) };
}
