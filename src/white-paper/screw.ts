import { Euler, Matrix4, Quaternion, Vector3 } from 'three';
import type { Layout } from '../../town/layout.ts';
import type { Shown } from '../play/look.ts';
import type { Point } from '../rules/town.ts';
import { type Frame, holesOn, metresPerPixel, onPage, SCREW } from './framing.ts';
import { LEANS } from './sun.ts';

/** The head of the screw in its model, whose tip is at zero. In the model's metres. */
export const HEAD = { top: 1.04, radius: 0.25 };
/** How much of the screw stands out of a part when it is home. */
const NECK = 0.34;
const TURNS = 4;
/** How wide the head is on the screen, in pixels: in the hand, and at least when it is home. */
const SEEN = { carried: 32, home: 27 };
const LEAST = 0.8;
/** Higher than every roof, so that nothing hides it. */
const CARRIED_AT = 3.4;
/** Nothing is so far down. */
const NOTHING_SUNK = -99;

export interface Placed {
  readonly place: Matrix4;
  /** The height below which the screw is inside something and cannot be seen. */
  readonly sunk: number;
}

/** A place that turns about its own upright axis, and before that leans back. */
export const upright = ([x, y, z]: Point, turn: number, size: number, tilt = 0): Matrix4 =>
  new Matrix4().compose(
    new Vector3(x, y, z),
    new Quaternion().setFromEuler(new Euler(tilt, 0, turn, 'ZYX')),
    new Vector3(size, size, size),
  );

/** The screw is the pin of the fan, or the player holds it, or it goes into a part. */
export function screwPlace(layout: Layout, { view, fan }: Frame, { screw, moment }: Shown): Placed {
  const turn = (fan.plan.right * Math.PI) / 180;
  const sized = (at: Point, pixels: number): number => (pixels * metresPerPixel(view, at)) / 2 / HEAD.radius;
  if (screw.on === 'table') {
    const [x, y, z] = fan.at;
    const foot: Point = [x, y, z + 0.08 * fan.size];
    return { place: upright(foot, turn, SCREW * fan.size, -LEANS), sunk: NOTHING_SUNK };
  }
  if (screw.on === 'finger') {
    const tip = onPage(view, screw.x, screw.y, CARRIED_AT);
    return { place: upright(tip, turn, sized(tip, SEEN.carried), -LEANS), sunk: NOTHING_SUNK };
  }
  const [x, y, z] = holesOn(layout, moment)[screw.part];
  const size = Math.max(sized([x, y, z], SEEN.home), LEAST);
  const inside = screw.turned * (HEAD.top - NECK) * size;
  return {
    place: upright([x, y, z - inside], turn - screw.turned * TURNS * 2 * Math.PI, size),
    sunk: z,
  };
}
