import type {
  Accident,
  Cam,
  MachineId,
  Move,
  Mover,
  MoverId,
  Point,
  Route,
  Stop,
  Town,
} from '../src/rules/town.ts';

export const straight = (from: Point, to: Point, stops: Stop[]): Route => ({
  path: { length: Math.hypot(to[0] - from[0], to[1] - from[1]), points: [from, to] },
  stops,
});

const mover = (route: Route, lane: Mover['lane'] = 'rail'): Mover => ({
  lane,
  speed: 1,
  bumpers: { along: [0], radius: 0.5 },
  routes: [route],
});

const home = (at: number): Stop => ({ name: 'home', at, until: { seconds: 0 }, job: true });

/** Three lines 100 m apart, ten ticks a second, everything at 1 m/s. */
export const smallTown = (change: Partial<Town> = {}): Town => ({
  clock: { seconds: 20, ticksPerSecond: 10 },
  movers: {
    tram: mover(straight([0, 0, 0], [10, 0, 0], [home(10)])),
    flour: mover(straight([0, 100, 0], [10, 100, 0], [home(10)])),
    boat: mover(straight([0, 200, 0], [10, 200, 0], [home(10)]), 'water'),
  },
  bridge: { deck: { x: [50, 52], y: [49, 51] }, clearAt: 0.9 },
  crane: {
    swing: straight([70, 0, 0], [80, 0, 0], []).path,
    crateRadius: 0.5,
    plate: { at: [75, 0, 0], radius: 1 },
  },
  ...change,
});

const cam = (given: Cam | readonly Move[] = []): Cam =>
  'moves' in given ? given : { starts: 0, moves: given };

export const quiet = (cams: Partial<Record<MachineId, Cam | readonly Move[]>> = {}): Accident => ({
  id: 'test',
  departures: {},
  cams: { bridge: cam(cams.bridge), crane: cam(cams.crane), mill: cam(cams.mill), signal: cam(cams.signal) },
});

export const withStops = (town: Town, id: MoverId, ...stops: Stop[][]): Town => ({
  ...town,
  movers: {
    ...town.movers,
    [id]: {
      ...town.movers[id],
      routes: stops.map((list) => ({ ...town.movers[id].routes[0], stops: list })),
    },
  },
});

export const withRoute = (town: Town, id: MoverId, route: Route): Town => ({
  ...town,
  movers: { ...town.movers, [id]: { ...town.movers[id], routes: [route] } },
});
