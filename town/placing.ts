import type { Point } from '../src/rules/town.ts';
import type { Layout } from './layout.ts';
import type { Moment } from './moment.ts';

/** Where one model stands: turned round its own long axis, then lifted at the nose, then turned on the ground. */
export interface Place {
  readonly at: Point;
  /** Degrees, counter-clockwise from +x, like everything in the layout. */
  readonly faces: number;
  readonly lift: number;
  readonly roll: number;
  /** Only a rope or a chain has one: its model is a metre long. */
  readonly length?: number;
}

export type Piece =
  | 'tram'
  | 'flour'
  | 'sack'
  | 'boat'
  | 'crate'
  | 'leaf'
  | 'chain left'
  | 'chain right'
  | 'crane'
  | 'rope'
  | 'hook'
  | 'sails'
  | 'arm';

const DEGREE = Math.PI / 180;
/** The middle of the open bed, seen from the middle of the cart. */
const BED = { back: 0.19, floor: 0.27 };
const LEDGE = { out: 0.74, high: 0.68 };
const HOOK = { above: 0.42, pulledUp: 1.95 };

const stand = (at: Point, faces: number, lift = 0, roll = 0): Place => ({ at, faces, lift, roll });

const from = ([x, y, z]: Point, faces: number, along: number, across: number, up: number): Point => {
  const [cos, sin] = [Math.cos(faces * DEGREE), Math.sin(faces * DEGREE)];
  return [x + along * cos - across * sin, y + along * sin + across * cos, z + up];
};

function strung(a: Point, b: Point): Place {
  const [dx, dy, dz] = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  const flat = Math.hypot(dx, dy);
  return {
    at: a,
    faces: flat ? Math.atan2(dy, dx) / DEGREE : 0,
    lift: Math.atan2(dz, flat) / DEGREE,
    roll: 0,
    length: Math.hypot(flat, dz),
  };
}

function sackPlace(layout: Layout, { flour, mill }: Moment): Place {
  const [mx, my] = layout.mill.at;
  const bed = from(flour.at, flour.faces, -BED.back, 0, BED.floor);
  const way = Math.hypot(bed[0] - mx, bed[1] - my);
  const ledge = [(bed[0] - mx) / way, (bed[1] - my) / way].map((v) => v * LEDGE.out);
  const start: Point = [mx + (ledge[0] ?? 0), my + (ledge[1] ?? 0), LEDGE.high];
  const f = mill.sack;
  const fallen = f * f;
  return stand(
    [
      start[0] + (bed[0] - start[0]) * f,
      start[1] + (bed[1] - start[1]) * f,
      start[2] + (bed[2] - start[2]) * fallen,
    ],
    flour.faces,
  );
}

function ropeAndHook(
  layout: Layout,
  { crane: { crate, faces } }: Moment,
): Pick<Record<Piece, Place>, 'rope' | 'hook'> {
  const { crane } = layout;
  const [x = 0, y = 0] = crane.swing.points[0] ?? [];
  const reach = Math.hypot(x - crane.at[0], y - crane.at[1]);
  const tip = from(crane.at, faces, reach, 0, crane.height - 0.2);
  const gone = Math.hypot(crate[0] - tip[0], crate[1] - tip[1]);
  const low = crate[2] + crane.crate.size[2] + HOOK.above;
  const hook = stand([tip[0], tip[1], Math.min(low + Math.max(gone - 0.2, 0) * 3, HOOK.pulledUp)], faces);
  return { hook, rope: { ...strung(tip, hook.at), lift: -90, faces: 0 } };
}

export function placesOf(layout: Layout, moment: Moment): Record<Piece, Place> {
  const { bridge, crane, mill, signal } = layout;
  const span = bridge.deck.x[1] - bridge.deck.x[0];
  const [low, high] = bridge.deck.y;
  const lifted = moment.bridge * DEGREE;
  const chain = (side: 1 | -1): Place => {
    const [frame, edge] = [bridge.frame[1] / 2 + 0.11, (high - low) / 2];
    return strung(
      from(bridge.hinge, 0, -0.02, side * frame, bridge.frame[2] - 0.12),
      from(bridge.hinge, 0, Math.cos(lifted) * span * 0.93, side * edge, Math.sin(lifted) * span * 0.93),
    );
  };
  return {
    tram: stand(moment.tram.at, moment.tram.faces),
    flour: stand(moment.flour.at, moment.flour.faces),
    sack: sackPlace(layout, moment),
    boat: stand(moment.boat.at, moment.boat.faces),
    crate: stand(moment.crane.crate, 0),
    leaf: stand(bridge.hinge, 0, moment.bridge),
    'chain left': chain(1),
    'chain right': chain(-1),
    crane: stand(crane.at, moment.crane.faces),
    ...ropeAndHook(layout, moment),
    sails: stand(mill.hub, mill.faces, 0, moment.mill.turned),
    arm: stand(from(signal.at, signal.faces, 0, -0.1, signal.height - 0.32), signal.faces, moment.signal),
  };
}
