import { Card, type Outline, type Spot2 } from './card.ts';
import { PAPERS } from './papers.ts';

/** The page is open this many real seconds after the crash. */
const OPENS_IN = 0.18;
/** How deep the red lies under the torn page. */
export const LEVEL_BELOW = 0.05;
/** No crack comes farther than this from the crash. */
export const REACH = 2.6;
/** A crack ends this far before the edge of the ground, and one shorter than the least is left out. */
const BEFORE = 0.2;
const LEAST = 0.3;
/** A crack turns up to this many degrees to stay on its ground before it gets shorter. */
const TURNS = [0, 3, -3, 6, -6, 9, -9, 12, -12, 15, -15] as const;

/** Way against the way the thing drove, length, width and bend, as they were drawn for the first accident. */
const CRACKS = [
  [24, 2.3, 0.36, 0.07],
  [56, 1.75, 0.3, -0.06],
  [82, 2.0, 0.32, 0.06],
  [-144, 2.1, 0.34, -0.07],
  [-118, 1.6, 0.26, 0.05],
  [-4, 2.0, 0.24, 0.06],
] as const;

export interface Tear {
  /** What is missing from the page, seen from above, with the crash at zero. */
  readonly cracks: readonly Outline[];
  /** The red below and the lips that stand up, with the page at height zero. */
  readonly card: Card;
}

/** The ground around the crash, seen from the crash: west, south, east and north. */
export type Room = readonly [west: number, south: number, east: number, north: number];
const ENDLESS: Room = [-99, -99, 99, 99];

/** A row of numbers from 0 to 1 that is the same every time. */
function shaken(seed: number): () => number {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
}

export function tearAt(faces: number, [west, south, east, north]: Room = ENDLESS): Tear {
  const card = new Card();
  const next = shaken(7);
  const between = (low: number, high: number) => low + (high - low) * next();

  const lip = (side: Outline, out: Outline): void => {
    const rows = side.map(([x, y], i) => {
      const [tx, ty] = out[i] ?? [x, y];
      const [ox, oy] = [x - tx, y - ty];
      const size = Math.hypot(ox, oy);
      const up = Math.min(0.11, 0.4 * size) * between(0.75, 1.15);
      const by = size > 1e-6 ? up / size : 0;
      return [
        [x, y, 0],
        [x + ox * by * 0.5, y + oy * by * 0.5, up * 0.75],
        [x + ox * by * 1.2, y + oy * by * 1.2, up * 0.95],
      ] as const;
    });
    for (const [i, row] of rows.entries()) {
      const last = rows[i - 1];
      if (!last) continue;
      card.quad(last[0], row[0], row[1], last[1], 0);
      card.quad(last[1], row[1], row[2], last[2], 0);
    }
  };

  const cracks = CRACKS.flatMap(([way, drawn, broad, bend]) => {
    const tries = TURNS.map((turn) => {
      const angle = ((way + turn + faces) * Math.PI) / 180;
      const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
      const edge = Math.min((cos > 0 ? east : west) / cos, (sin > 0 ? north : south) / sin);
      return { cos, sin, long: Math.min(drawn, edge - BEFORE) };
    });
    const { cos, sin, long } = tries.reduce((best, one) => (one.long > best.long ? one : best));
    if (long < LEAST) return [];
    const wide = broad * Math.sqrt(long / drawn);
    const steps = Math.max(4, Math.round(long / 0.13));
    const [left, right]: [Spot2[], Spot2[]] = [[], []];
    const [under, below]: [Spot2[], Spot2[]] = [[], []];
    for (let i = 0; i <= steps; i++) {
      const t = i / steps;
      const far = 0.1 + t * long;
      const off = bend * Math.sin(Math.PI * t) + (i % 2 ? 0.022 : -0.022) * (1 - t);
      const half = (wide / 2) * (1 - t) ** 0.75 * between(0.8, 1.2);
      const beside = (by: number): Spot2 => [far * cos - (off + by) * sin, far * sin + (off + by) * cos];
      left.push(beside(half));
      right.push(beside(-half));
      under.push(beside(half + 0.06));
      below.push(beside(-half - 0.06));
    }
    const outline = [...left, ...right.slice(0, -1).reverse()];
    // the red goes on under the page, so that no gap shows at the torn edge
    card.sheet([...under, ...below.reverse()], [], -LEVEL_BELOW, -LEVEL_BELOW, 'red');
    for (const [i, a] of outline.entries()) {
      const b = outline[(i + 1) % outline.length] ?? a;
      card.quad([...a, -LEVEL_BELOW], [...b, -LEVEL_BELOW], [...b, 0], [...a, 0], PAPERS.indexOf('page'));
    }
    lip(left, right);
    lip(right, left);
    return [outline];
  });
  return { cracks, card };
}

/** How far the tear is open, from 0 to 1, this many real seconds after the crash. */
export function openAfter(age: number, calm: boolean): number {
  return calm ? 1 : Math.min(0.35 + (0.65 * age) / OPENS_IN, 1);
}
