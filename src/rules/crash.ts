import { hasArrived } from './cam.ts';
import { pointAt } from './path.ts';
import { camSeconds, MOVERS, pose, routeOf, type State } from './state.ts';
import type { Accident, PartId, Point, Town } from './town.ts';

export interface Crash {
  readonly parts: readonly [PartId, PartId];
  readonly at: readonly [x: number, y: number];
}

interface Bumper {
  readonly part: PartId;
  readonly at: Point;
  readonly radius: number;
}

function bumpersOn(town: Town, state: State, lane: 'rail' | 'water'): Bumper[] {
  const found: Bumper[] = [];
  for (const part of MOVERS) {
    const mover = town.movers[part];
    if (mover.lane !== lane) continue;
    const { path } = routeOf(mover, state.movers[part]);
    for (const along of mover.bumpers.along)
      found.push({ part, at: pointAt(path, state.movers[part].s + along), radius: mover.bumpers.radius });
  }
  return found;
}

const touch = (a: Omit<Bumper, 'part'>, b: Omit<Bumper, 'part'>): boolean => {
  const [dx, dy, reach] = [a.at[0] - b.at[0], a.at[1] - b.at[1], a.radius + b.radius];
  return dx * dx + dy * dy < reach * reach;
};

const crash = (a: Bumper, b: Bumper): Crash => ({
  parts: [a.part, b.part],
  at: [(a.at[0] + b.at[0]) / 2, (a.at[1] + b.at[1]) / 2],
});

const nearest = (value: number, [low, high]: readonly [number, number]): number =>
  Math.min(Math.max(value, low), high);

function cartsCrash(carts: readonly Bumper[]): Crash | undefined {
  for (const [i, one] of carts.entries())
    for (let j = i + 1; j < carts.length; j++) {
      const other = carts[j];
      if (other && other.part !== one.part && touch(one, other)) return crash(one, other);
    }
  return undefined;
}

/** A boat needs the bridge clear, and a cart needs it flat. */
function bridgeCrash(town: Town, lift: number, carts: readonly Bumper[], boats: readonly Bumper[]) {
  const { deck, clearAt } = town.bridge;
  const inDanger = [...(lift < clearAt ? boats : []), ...(lift > 0 ? carts : [])];
  for (const bumper of inDanger) {
    const at: Point = [nearest(bumper.at[0], deck.x), nearest(bumper.at[1], deck.y), 0];
    if (touch(bumper, { at, radius: 0 })) return crash(bumper, { part: 'bridge', at, radius: 0 });
  }
  return undefined;
}

/** The crate hangs low until it lands in the boat. After that the hook is up, out of everyone's way. */
function crateCrash(town: Town, accident: Accident, state: State, carts: readonly Bumper[]) {
  if (hasArrived(accident.cams.crane, camSeconds(town, state, 'crane'))) return undefined;
  const { swing, crateRadius } = town.crane;
  const at = pointAt(swing, pose(town, accident, state, 'crane') * swing.length);
  const crate: Bumper = { part: 'crane', at, radius: crateRadius };
  const hit = carts.find((bumper) => touch(bumper, crate));
  return hit && crash(hit, crate);
}

export function crashIn(town: Town, accident: Accident, state: State): Crash | undefined {
  const carts = bumpersOn(town, state, 'rail');
  return (
    cartsCrash(carts) ??
    bridgeCrash(town, pose(town, accident, state, 'bridge'), carts, bumpersOn(town, state, 'water')) ??
    crateCrash(town, accident, state, carts)
  );
}

export const cartOnPlate = (town: Town, state: State): boolean =>
  bumpersOn(town, state, 'rail').some((bumper) => touch(bumper, town.crane.plate));
