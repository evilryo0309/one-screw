import type { Point, Route, Stop } from '../src/rules/town.ts';
import { type Corner, layPath, round } from './lay-path.ts';
import type { Layout } from './layout.ts';

const degrees = (value: number): number => (value * Math.PI) / 180;

/** The four lines that everything else hangs on, in metres. */
const WEST = -4.4;
const QUAY = -1.1;
const NORTH = 1.3;
const SOUTH = -2.7;
const TRAM_LINE = -0.8;
const CURVE = 1;

const canalMiddle = 1.3;
const boatStart: Corner = { x: canalMiddle, y: 2.1 };
const water = -0.35;
const canal = {
  x: [0.55, 2.05],
  y: [-3.5, 3.4],
  water,
  floor: -0.8,
  boatAt: [boatStart.x, boatStart.y, water],
} as const;
const bakeryY = -1;

const spur: Corner = { x: WEST, y: 2.5 };
const northWest: Corner = { x: WEST, y: NORTH, r: CURVE };
const northEast: Corner = { x: QUAY, y: NORTH, r: CURVE };
const southEast: Corner = { x: QUAY, y: SOUTH, r: CURVE };
const southWest: Corner = { x: WEST, y: SOUTH, r: CURVE };

/** Where along a path a corner list ends, so a stop can be named by a place. */
const reach = (...corners: Corner[]): number => layPath(corners).length;

const route = (corners: readonly Corner[], stops: (length: number) => Stop[], z = 0): Route => {
  const path = layPath(corners, z);
  return { path, stops: stops(path.length) };
};

const sack: Stop = { name: 'mill', at: 0, until: { once: 'mill' } };
const bakery = (at: number): Stop => ({ name: 'bakery', at, until: { seconds: 0.5 }, job: true });

const tramStart: Corner = { x: 4.2, y: 2.1 };
const tramCorner: Corner = { x: 4.2, y: TRAM_LINE, r: CURVE };

/** The crane stands behind the rails and the quay, where it hides nothing from any of the cameras. */
const pivot = { x: -1.4, y: 2.9 };
const hold = { x: canalMiddle, y: 2.54 };
const reachOut = Math.hypot(hold.x - pivot.x, hold.y - pivot.y);
const angleOf = (across: number): number => round((Math.acos(across / reachOut) * -180) / Math.PI);
const swingFrom = angleOf(-0.8);
const swingTo = angleOf(hold.x - pivot.x);

const CARRIED_LOW = 0.15;
const OVER_THE_CABIN = 0.98;
const eased = (f: number): number => {
  const u = Math.min(Math.max(f, 0), 1);
  return u * u * (3 - 2 * u);
};
/** Low over the rails, up before the boat, and down into its hold. */
const crateHeight = (f: number): number =>
  f < 0.9
    ? CARRIED_LOW + (OVER_THE_CABIN - CARRIED_LOW) * eased((f - 0.45) / 0.35)
    : OVER_THE_CABIN * eased((1 - f) / 0.1);

const SWING_STEPS = 60;
const swing = Array.from({ length: SWING_STEPS + 1 }, (_, i): Point => {
  const f = i / SWING_STEPS;
  const angle = degrees(swingFrom + (swingTo - swingFrom) * f);
  return [
    round(pivot.x + Math.cos(angle) * reachOut),
    round(pivot.y + Math.sin(angle) * reachOut),
    round(crateHeight(f)),
  ];
});

/** Where the crate's way crosses the quay rails. */
const plateY = round(pivot.y - Math.sqrt(reachOut ** 2 - (QUAY - pivot.x) ** 2));

export const plan: Layout = {
  units: {
    length: 'metres in the model, 1 m stands for 5 cm of tin',
    axes: 'x runs from the mill to the sea side, y from the front rail to the back, z is up',
    three: 'three.js has y up, so [x, y, z] here is [x, z, -y] there',
    angles: 'degrees, counter-clockwise from +x seen from above',
    zero: 'z = 0 is the top of the tray and the bottom of every rail',
  },
  clock: { seconds: 20, ticksPerSecond: 50 },
  tray: { x: [-6.6, 5.2], y: [-3.5, 3.4], z: [-0.9, 0], corner: 0.8 },
  canal,
  key: { at: [5.2, -0.2, -0.45], size: [0.95, 1.5, 0.22], faces: 0 },
  movers: {
    tram: {
      lane: 'rail',
      speed: 1.5,
      size: [2, 1, 1.15],
      bumpers: { along: [-0.5, 0, 0.5], radius: 0.5 },
      routes: [
        route([tramStart, tramCorner, { x: -2.75, y: TRAM_LINE }], (end) => [
          { name: 'beach', at: 0, until: { departure: true } },
          {
            name: 'bridge',
            at: reach(tramStart, tramCorner, { x: canal.x[1] + 1.15, y: TRAM_LINE }),
            until: { now: 'bridge', pose: 0 },
          },
          { name: 'station', at: end, until: { seconds: 0 }, job: true },
        ]),
      ],
    },
    flour: {
      lane: 'rail',
      speed: 1.3,
      size: [1.6, 1, 1],
      bumpers: { along: [-0.3, 0.3], radius: 0.5 },
      routes: [
        route([spur, northWest, northEast, southEast, southWest, { x: WEST, y: bakeryY }], (end) => [
          sack,
          bakery(end),
        ]),
        route([spur, southWest, southEast, northEast, northWest, spur], () => [
          sack,
          bakery(round(spur.y - bakeryY)),
        ]),
      ],
    },
    boat: {
      lane: 'water',
      speed: 1.4,
      size: [1.8, 1, 1.1],
      bumpers: { along: [-0.4, 0, 0.4], radius: 0.5 },
      routes: [
        route(
          [boatStart, { x: canalMiddle, y: -2.4 }],
          (end) => [
            { name: 'quay', at: 0, until: { once: 'crane' } },
            { name: 'harbour light', at: end, until: { seconds: 0 }, job: true },
          ],
          canal.water,
        ),
      ],
    },
  },
  bridge: {
    deck: { x: [canal.x[0], canal.x[1]], y: [TRAM_LINE - 0.6, TRAM_LINE + 0.6] },
    hinge: [canal.x[0], TRAM_LINE, 0],
    opensTo: 75,
    frame: [0.2, 1.3, 1.7],
    clearAt: 0.9,
  },
  crane: {
    at: [pivot.x, pivot.y, 0],
    base: 0.9,
    height: 2.5,
    armFrom: swingFrom,
    armTo: swingTo,
    crate: { size: [0.6, 0.6, 0.5], landsAt: 0 },
    swing: { length: round(degrees(swingTo - swingFrom) * reachOut), points: swing },
    crateRadius: 0.35,
    plate: { at: [QUAY, plateY, 0], radius: 0.65 },
  },
  mill: {
    at: [-5.75, 2.2, 0],
    base: 1.5,
    height: 2.6,
    hub: [-5.02, 1.59, 2.45],
    faces: -40,
    sails: 1.35,
    secondsPerTurn: 6,
  },
  signal: { at: [-2.6, 2.4, 0], height: 2.2, arm: 1.1, armFrom: 0, armTo: 180, faces: 50 },
  tracks: {
    ring: layPath([
      { x: WEST, y: 3.35 },
      southWest,
      southEast,
      northEast,
      northWest,
      { x: WEST, y: NORTH + CURVE },
    ]),
    tram: layPath([{ x: 4.2, y: 3.15 }, tramCorner, { x: -3.75, y: TRAM_LINE }]),
  },
  buildings: [
    { id: 'bakery', at: [-5.75, -1, 0], size: [1.1, 1.7, 1.3], faces: 0 },
    { id: 'station', at: [-2.9, -1.75, 0], size: [0.7, 1, 0.85], faces: 90 },
    { id: 'boat house', at: [2.95, 2.95, 0], size: [0.8, 1, 0.8], faces: -90 },
    { id: 'harbour light', at: [0.1, -3, 0], size: [0.5, 0.5, 1.2], faces: 0 },
    { id: 'beach hotel', at: [4.2, -2.65, 0], size: [1.1, 1.2, 1], faces: 90 },
  ],
  views: {
    phone: {
      screen: [390, 844],
      at: [28.5, -3.87, 32.71],
      lookAt: [1.32, -0.05, 0],
      fov: 24,
      town: { x: [8, 382], y: [64, 640] },
    },
    sideways: {
      screen: [844, 390],
      at: [9.75, -17.22, 18.68],
      lookAt: [0.98, 1.58, 0],
      fov: 20,
      town: { x: [60, 610], y: [0, 390] },
    },
    desktop: {
      screen: [1280, 800],
      at: [8, -15.94, 17.51],
      lookAt: [0.63, 0.62, 0],
      fov: 24,
      town: { x: [24, 1044], y: [4, 776] },
    },
  },
};
