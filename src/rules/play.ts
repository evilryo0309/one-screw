import { hasArrived } from './cam.ts';
import { type Crash, cartOnPlate, crashIn } from './crash.ts';
import { camSeconds, MOVERS, type MoverState, pose, routeOf, type State, start } from './state.ts';
import type { Accident, MachineId, MoverId, PartId, Town, Until } from './town.ts';

export interface Screw {
  readonly part: PartId;
  readonly tick: number;
}

export interface Run {
  readonly end: 'crash' | 'home' | 'unfinished';
  /** One state per tick, from the start of the run. A crash is in the last one. */
  readonly states: readonly State[];
  readonly crash?: Crash;
}

/** Adding 0.1 a hundred times falls just short of 10, and a cart must still arrive. */
const ROUNDING = 1e-9;

function released(town: Town, accident: Accident, state: State, id: MoverId, until: Until): boolean {
  const { ticksPerSecond } = town.clock;
  if ('now' in until) return pose(town, accident, state, until.now) === until.pose;
  if ('once' in until) return hasArrived(accident.cams[until.once], camSeconds(town, state, until.once));
  if ('departure' in until) return state.tick >= (accident.departures[id] ?? 0) * ticksPerSecond;
  return state.movers[id].waited >= until.seconds * ticksPerSecond;
}

function advance(town: Town, accident: Accident, state: State, id: MoverId): MoverState {
  const mover = town.movers[id];
  let next = state.movers[id];
  const stop = routeOf(mover, next).stops[next.nextStop];
  if (stop && next.s >= stop.at) {
    if (!released(town, accident, state, id, stop.until)) return { ...next, waited: next.waited + 1 };
    const fork = next.s === 0 && mover.routes.length > 1;
    next = {
      ...next,
      route: fork ? Math.round(pose(town, accident, state, 'signal')) : next.route,
      nextStop: next.nextStop + 1,
      waited: 0,
      jobDone: next.jobDone || stop.job === true,
    };
  }
  const route = routeOf(mover, next);
  const limit = route.stops[next.nextStop]?.at ?? route.path.length;
  const s = next.s + mover.speed / town.clock.ticksPerSecond;
  return { ...next, s: s > limit - ROUNDING ? limit : s };
}

const craneIsHeld = (town: Town, accident: Accident, state: State): boolean =>
  accident.cams.crane.moves.some(
    ({ at }) => Math.round(at * town.clock.ticksPerSecond) === state.cams.crane,
  ) && cartOnPlate(town, state);

export function step(town: Town, accident: Accident, state: State, screwed?: PartId): State {
  const turn = (id: MachineId) =>
    state.cams[id] + (id === screwed || (id === 'crane' && craneIsHeld(town, accident, state)) ? 0 : 1);
  const go = (id: MoverId) => (id === screwed ? state.movers[id] : advance(town, accident, state, id));
  return {
    tick: state.tick + 1,
    cams: { bridge: turn('bridge'), crane: turn('crane'), mill: turn('mill'), signal: turn('signal') },
    movers: { tram: go('tram'), flour: go('flour'), boat: go('boat') },
  };
}

export function play(town: Town, accident: Accident, screw?: Screw, from: State = start()): Run {
  const ticks = town.clock.seconds * town.clock.ticksPerSecond;
  let state = from;
  const states = [state];
  while (state.tick < ticks) {
    state = step(town, accident, state, screw && state.tick >= screw.tick ? screw.part : undefined);
    states.push(state);
    const crash = crashIn(town, accident, state);
    if (crash) return { end: 'crash', states, crash };
  }
  return { end: MOVERS.every((id) => state.movers[id].jobDone) ? 'home' : 'unfinished', states };
}
