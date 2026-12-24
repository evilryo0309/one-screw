import { hasArrived } from '../src/rules/cam.ts';
import { pointAt } from '../src/rules/path.ts';
import { camSeconds, pose, routeOf, type State } from '../src/rules/state.ts';
import type { Accident, MoverId, Path, Point } from '../src/rules/town.ts';
import type { Layout } from './layout.ts';

export interface Standing {
  readonly at: Point;
  /** Degrees, counter-clockwise from +x. */
  readonly faces: number;
}

/** Where every rigid part is at one tick, in the layout's own metres and degrees. */
export interface Moment extends Readonly<Record<MoverId, Standing>> {
  readonly bridge: number;
  readonly crane: { readonly faces: number; readonly crate: Point };
  readonly mill: { readonly turned: number; readonly sack: number };
  readonly signal: number;
}

/** Carts run on two bogies, so a cart in a curve stands along the line between them. */
const HALF_WHEELBASE = 0.3;

const between = (from: number, to: number, f: number): number => from * (1 - f) + to * f;

export function standingAt(path: Path, s: number): Standing {
  const [tail, nose] = [pointAt(path, s - HALF_WHEELBASE), pointAt(path, s + HALF_WHEELBASE)];
  const faces = (Math.atan2(nose[1] - tail[1], nose[0] - tail[0]) * 180) / Math.PI;
  return { at: pointAt(path, s), faces };
}

export function momentOf(layout: Layout, accident: Accident, state: State): Moment {
  const { bridge, canal, crane, mill, movers, signal } = layout;
  const stands = (id: MoverId): Standing =>
    standingAt(routeOf(movers[id], state.movers[id]).path, state.movers[id].s);
  const boat = stands('boat');
  const swung = pose(layout, accident, state, 'crane');
  const hook = pointAt(crane.swing, swung * crane.swing.length);
  const landed = hasArrived(accident.cams.crane, camSeconds(layout, state, 'crane'));
  const hold = pointAt(crane.swing, crane.swing.length);
  const quay = canal.boatAt;
  return {
    tram: stands('tram'),
    flour: stands('flour'),
    boat,
    bridge: bridge.opensTo * pose(layout, accident, state, 'bridge'),
    crane: {
      faces: between(crane.armFrom, crane.armTo, swung),
      crate: landed
        ? [hold[0] + boat.at[0] - quay[0], hold[1] + boat.at[1] - quay[1], crane.crate.landsAt]
        : [hook[0], hook[1], crane.crate.carriedAt],
    },
    mill: {
      turned: (360 * camSeconds(layout, state, 'mill')) / mill.secondsPerTurn,
      sack: pose(layout, accident, state, 'mill'),
    },
    signal: between(signal.armFrom, signal.armTo, pose(layout, accident, state, 'signal')),
  };
}

/** Where everything is between two ticks that follow each other, for a screen that draws more often than the rules run. */
export function blend(a: Moment, b: Moment, f: number): Moment {
  const point = (p: Point, q: Point): Point => [
    between(p[0], q[0], f),
    between(p[1], q[1], f),
    between(p[2], q[2], f),
  ];
  const stands = (id: MoverId): Standing => {
    const [from, to] = [a[id], b[id]];
    const turn = to.faces - from.faces;
    return { at: point(from.at, to.at), faces: from.faces + (turn - 360 * Math.round(turn / 360)) * f };
  };
  return {
    tram: stands('tram'),
    flour: stands('flour'),
    boat: stands('boat'),
    bridge: between(a.bridge, b.bridge, f),
    crane: { faces: between(a.crane.faces, b.crane.faces, f), crate: point(a.crane.crate, b.crane.crate) },
    mill: { turned: between(a.mill.turned, b.mill.turned, f), sack: between(a.mill.sack, b.mill.sack, f) },
    signal: between(a.signal, b.signal, f),
  };
}
