import { poseAt } from './cam.ts';
import type { Accident, MachineId, Mover, MoverId, Route, Town } from './town.ts';

export interface MoverState {
  readonly s: number;
  readonly route: number;
  readonly nextStop: number;
  readonly waited: number;
  readonly jobDone: boolean;
}

export interface State {
  readonly tick: number;
  /** Ticks each machine's cam has turned. It stops turning when the screw goes in. */
  readonly cams: Readonly<Record<MachineId, number>>;
  readonly movers: Readonly<Record<MoverId, MoverState>>;
}

export const MOVERS = ['tram', 'flour', 'boat'] as const satisfies readonly MoverId[];

const parked: MoverState = { s: 0, route: 0, nextStop: 0, waited: 0, jobDone: false };

export const start = (): State => ({
  tick: 0,
  cams: { bridge: 0, crane: 0, mill: 0, signal: 0 },
  movers: { tram: parked, flour: parked, boat: parked },
});

export const camSeconds = (town: Town, state: State, id: MachineId): number =>
  state.cams[id] / town.clock.ticksPerSecond;

export const pose = (town: Town, accident: Accident, state: State, id: MachineId): number =>
  poseAt(accident.cams[id], camSeconds(town, state, id));

export function routeOf(mover: Mover, state: MoverState): Route {
  const route = mover.routes[state.route];
  if (!route) throw new Error(`no route ${state.route}`);
  return route;
}
