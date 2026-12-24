import { hasArrived } from './cam.ts';
import { pointAt } from './path.ts';
import { camSeconds, MOVERS, pose, routeOf, type State } from './state.ts';
import type { Accident, MoverId, PartId, Point, Town } from './town.ts';

export interface Crash {
  readonly parts: readonly [PartId, PartId];
  readonly at: readonly [x: number, y: number];
}

interface Bumper {
  readonly at: Point;
  readonly radius: number;
}

export function bumpersOf(town: Town, state: State, id: MoverId): Bumper[] {
  const mover = town.movers[id];
  const { s } = state.movers[id];
  const { path } = routeOf(mover, state.movers[id]);
  return mover.bumpers.along.map((d) => ({ at: pointAt(path, s + d), radius: mover.bumpers.radius }));
}

const touch = (a: Bumper, b: Bumper): boolean =>
  (a.at[0] - b.at[0]) ** 2 + (a.at[1] - b.at[1]) ** 2 < (a.radius + b.radius) ** 2;

const between = (a: Bumper, b: Bumper): Crash['at'] => [(a.at[0] + b.at[0]) / 2, (a.at[1] + b.at[1]) / 2];

const nearest = (value: number, [low, high]: readonly [number, number]): number =>
  Math.min(Math.max(value, low), high);

const railMovers = (town: Town): MoverId[] => MOVERS.filter((id) => town.movers[id].lane === 'rail');

function railCrash(town: Town, state: State): Crash | undefined {
  const rail = railMovers(town);
  for (const [i, one] of rail.entries())
    for (const other of rail.slice(i + 1))
      for (const a of bumpersOf(town, state, one))
        for (const b of bumpersOf(town, state, other))
          if (touch(a, b)) return { parts: [one, other], at: between(a, b) };
  return undefined;
}

/** A boat needs the bridge clear, and a cart needs it flat. */
function bridgeCrash(town: Town, accident: Accident, state: State): Crash | undefined {
  const { deck, clearAt } = town.bridge;
  const lift = pose(town, accident, state, 'bridge');
  for (const id of MOVERS) {
    if (town.movers[id].lane === 'water' ? lift >= clearAt : lift === 0) continue;
    for (const bumper of bumpersOf(town, state, id)) {
      const edge: Bumper = {
        at: [nearest(bumper.at[0], deck.x), nearest(bumper.at[1], deck.y), 0],
        radius: 0,
      };
      if (touch(bumper, edge)) return { parts: [id, 'bridge'], at: [edge.at[0], edge.at[1]] };
    }
  }
  return undefined;
}

/** The crate hangs low until it lands in the boat. After that the hook is up, out of everyone's way. */
function crateCrash(town: Town, accident: Accident, state: State): Crash | undefined {
  if (hasArrived(accident.cams.crane, camSeconds(town, state, 'crane'))) return undefined;
  const { swing, crateRadius } = town.crane;
  const crate: Bumper = {
    at: pointAt(swing, pose(town, accident, state, 'crane') * swing.length),
    radius: crateRadius,
  };
  for (const id of railMovers(town))
    for (const bumper of bumpersOf(town, state, id))
      if (touch(bumper, crate)) return { parts: [id, 'crane'], at: between(bumper, crate) };
  return undefined;
}

export const crashIn = (town: Town, accident: Accident, state: State): Crash | undefined =>
  railCrash(town, state) ?? bridgeCrash(town, accident, state) ?? crateCrash(town, accident, state);

export const cartOnPlate = (town: Town, state: State): boolean =>
  railMovers(town).some((id) => bumpersOf(town, state, id).some((bumper) => touch(bumper, town.crane.plate)));
