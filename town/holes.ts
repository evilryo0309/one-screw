import type { PartId, Point } from '../src/rules/town.ts';
import { type Box, boxesOf } from './boxes.ts';
import type { Layout, View } from './layout.ts';
import type { Moment } from './moment.ts';
import { LEAST_TAP, project } from './tap.ts';

const DEGREE = Math.PI / 180;

/** How high up each part its screw hole sits. docs/PLAY.md tells why the crane's is low and the signal's half way.
 * The bridge has it in one of its two posts. */
const UP: Readonly<Record<PartId, number>> = {
  tram: 0.6,
  flour: 0.5,
  boat: 0.5,
  bridge: 0.85,
  crane: 0.45,
  mill: 1.3,
  signal: 1,
};

/** What swings far out does not count when a finger looks for the part. */
const REACHES_OUT = ['jib', 'crate', 'rope', 'sail'];

const up = ([x, y, z]: Point, by: number): Point => [x, y, z + by];

/** The screw hole of every part, in the layout's metres. */
export function holesOf(layout: Layout, moment: Moment): Record<PartId, Point> {
  const { bridge, crane, mill, signal } = layout;
  const [hx, hy, hz] = bridge.hinge;
  return {
    tram: up(moment.tram.at, UP.tram),
    flour: up(moment.flour.at, UP.flour),
    boat: up(moment.boat.at, UP.boat),
    bridge: up([hx, hy + bridge.frame[1] / 2, hz], UP.bridge),
    crane: up(crane.at, UP.crane),
    mill: up(mill.at, UP.mill),
    signal: up(signal.at, UP.signal),
  };
}

/** The corners of a plain box where it stands. Only a bridge lifts, so the roll of the sails does not matter here. */
function cornersOf({ at, faces, lift, x, y, z }: Box): Point[] {
  const [cos, sin] = [Math.cos(faces * DEGREE), Math.sin(faces * DEGREE)];
  const [flat, steep] = [Math.cos(lift * DEGREE), Math.sin(lift * DEGREE)];
  return x.flatMap((a) =>
    y.flatMap((b) =>
      z.map((c): Point => {
        const along = a * flat - c * steep;
        return [at[0] + along * cos - b * sin, at[1] + along * sin + b * cos, at[2] + a * steep + c * flat];
      }),
    ),
  );
}

export interface HoleSpot {
  readonly x: number;
  readonly y: number;
  readonly reach: number;
}

/** Where a finger finds each part: its hole on the screen, and half the longer side of what is seen of it. */
export function spotsOf(layout: Layout, view: View, moment: Moment): Record<PartId, HoleSpot> {
  const holes = holesOf(layout, moment);
  const boxes = boxesOf(layout, moment).filter(({ piece }) => !REACHES_OUT.includes(piece));
  const spot = (part: PartId): HoleSpot => {
    const [x, y] = project(view, holes[part]);
    const seen = boxes
      .filter((box) => box.part === part)
      .flatMap(cornersOf)
      .map((corner) => project(view, corner));
    const side = (i: 0 | 1): number => {
      const all = seen.map((point) => point[i]);
      return Math.max(...all) - Math.min(...all);
    };
    return { x, y, reach: Math.max(Math.max(side(0), side(1)) / 2, LEAST_TAP) };
  };
  return {
    tram: spot('tram'),
    flour: spot('flour'),
    boat: spot('boat'),
    bridge: spot('bridge'),
    crane: spot('crane'),
    mill: spot('mill'),
    signal: spot('signal'),
  };
}
