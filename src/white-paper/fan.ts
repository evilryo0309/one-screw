import { Card, type Outline, type Spot2 } from './card.ts';
import { type FanPlan, handAt } from './sun.ts';

const DEGREE = Math.PI / 180;
const SECONDS = 20;
/** Two folds for each second. */
export const FOLDS = SECONDS * 2;
const INNER = 0.13;
const OUTER = 0.985;
/** The amber knob that the folds are held in, and the hole that the screw leaves in it. */
const HUB = { radius: 0.15, hole: 0.066 };
/** The scale's inner and outer edge, and the edge of the card that all lies on. All in fan radii. */
const SCALE = { from: 1.015, to: 1.355 };
export const RIM = 1.375;
const NUMBERS = { every: 5, last: 15, at: 1.235, high: 0.165 };
/** The table is seen from 55 degrees up, so what lies on it looks this much shorter. */
const LEANS_BACK = Math.sin(55 * DEGREE);
/** The teeth of a torn end, in degrees. */
const TEETH = 3.2;
/** How far the two ends of a torn scale stand apart, in degrees. */
const GAP = 5;
/** Half the flag, and how far the card goes on before 0 s, in degrees. */
const FLAG = 1.6;
const EDGE = 4.6;
/** How far a number may move away from its second, the shortest way first. */
const NEAREST = Array.from({ length: 61 }, (_, i) => ((i % 2 ? -1 : 1) * Math.ceil(i / 2)) / 2);

const spot = (far: number, angle: number): Spot2 => [
  far * Math.cos(angle * DEGREE),
  far * Math.sin(angle * DEGREE),
];

const disc = (radius: number): Outline => Array.from({ length: 33 }, (_, i) => spot(radius, (i / 33) * 360));

/** The folded amber paper from the first second to the hand. Two places for each fold, inside and outside. */
export function fanPlaces(fan: FanPlan, seconds: number): Float32Array {
  const places = new Float32Array((FOLDS + 1) * 6);
  for (let i = 0; i <= FOLDS; i++) {
    const angle = handAt(fan, Math.min(i / 2, seconds));
    const z = i % 2 ? 0.105 : 0.035;
    places.set([...spot(INNER, angle), 0.05 + (z - 0.05) * 0.2, ...spot(OUTER, angle), z], i * 6);
  }
  return places;
}

/** A line drawn with a broad pen: its outline. */
function stroke(path: readonly Spot2[], wide: number): Outline {
  const sides = path.map(([x, y], i): [Spot2, Spot2] => {
    const [ax, ay] = path[i - 1] ?? [x, y];
    const [bx, by] = path[i + 1] ?? [x, y];
    const unit = (dx: number, dy: number): Spot2 => {
      const long = Math.hypot(dx, dy);
      return long ? [dx / long, dy / long] : [0, 0];
    };
    const [ux, uy] = unit(x - ax, y - ay);
    const [vx, vy] = unit(bx - x, by - y);
    const [tx, ty] = unit(ux + vx, uy + vy);
    const straight = path[i - 1] && path[i + 1] ? Math.max(tx * ux + ty * uy, 0.4) : 1;
    const by2 = wide / 2 / straight;
    return [
      [x - ty * by2, y + tx * by2],
      [x + ty * by2, y - tx * by2],
    ];
  });
  return [...sides.map(([left]) => left), ...sides.map(([, right]) => right).reverse()];
}

const PEN = 0.17;
const oval = (rx: number, ry: number): Outline =>
  Array.from({ length: 28 }, (_, i): Spot2 => {
    const [c, s] = [Math.cos((i / 28) * 2 * Math.PI), Math.sin((i / 28) * 2 * Math.PI)];
    const round = (v: number) => Math.sign(v) * Math.abs(v) ** 0.8;
    return [0.33 + rx * round(c), 0.5 + ry * round(s)];
  });
const bowl = Array.from({ length: 13 }, (_, i): Spot2 => {
  const angle = (128 - i * 22.5) * DEGREE;
  return [0.29 + 0.255 * Math.cos(angle), 0.335 + 0.25 * Math.sin(angle)];
});

interface Glyph {
  readonly outline: Outline;
  readonly holes: readonly Outline[];
}

/** A figure cut from card, one high and standing on zero. */
export function numeral(text: string): Glyph[] {
  if (text === '0') return [{ outline: oval(0.31, 0.5), holes: [oval(0.31 - PEN, 0.5 - PEN * 0.9)] }];
  if (text === '1')
    return [
      {
        outline: [
          [0.23, 0],
          [0.42, 0],
          [0.42, 1],
          [0.27, 1],
          [0.04, 0.82],
          [0.04, 0.63],
          [0.23, 0.76],
        ],
        holes: [],
      },
    ];
  const top = 1 - PEN / 2;
  return [{ outline: stroke([[0.55, top], [0.15, top], [0.1, 0.47], ...bowl.slice(1)], PEN), holes: [] }];
}

export interface Scale {
  /** The ring with its slits, in one piece or in two when a crash tore it. */
  readonly pieces: readonly {
    readonly outline: Outline;
    readonly slits: readonly Outline[];
    readonly loose: boolean;
  }[];
  /** Where the ring is torn away and the red shows. */
  readonly red?: Outline;
  readonly numbers: readonly Written[];
}

interface Written {
  readonly text: string;
  readonly glyphs: readonly Glyph[];
  readonly corners: Outline;
}

/** A number on the scale, upright for the reader wherever it stands. */
function written(text: string, angle: number): Written {
  const [cx, cy] = spot(NUMBERS.at, angle);
  const wide = 0.62 * text.length + 0.1 * (text.length - 1);
  const place =
    (nth: number) =>
    ([x, y]: Spot2): Spot2 => [
      cx + (x + nth * 0.72 - wide / 2 - 0.02) * NUMBERS.high * LEANS_BACK,
      cy + (y - 0.5) * NUMBERS.high,
    ];
  const glyphs = [...text].flatMap((digit, nth) =>
    numeral(digit).map(({ outline, holes }) => ({
      outline: outline.map(place(nth)),
      holes: holes.map((hole) => hole.map(place(nth))),
    })),
  );
  return { text, glyphs, corners: glyphs.flatMap(({ outline }) => outline) };
}

/** A piece of the scale between two angles. */
type Arc = readonly [from: number, to: number];

/** Where a number stands, counted from an angle of the scale. */
function arcOf(corners: Outline, from: number): Arc {
  const past = corners.map(([x, y]) => {
    const by = Math.atan2(y, x) / DEGREE - from;
    return by - 360 * Math.round(by / 360);
  });
  return [from + Math.min(...past), from + Math.max(...past)];
}

/** A strip of a ring between two angles, with teeth where it was torn. */
function band(from: number, to: number, a0: number, a1: number, torn: readonly [boolean, boolean]): Outline {
  const round = (far: number, a: number, b: number) =>
    Array.from({ length: 61 }, (_, i) => spot(far, a + ((b - a) * i) / 60));
  const teeth = (at: number, is: boolean) =>
    [1, 2, 3, 4, 5, 6, 7].map((i) =>
      spot(from + ((to - from) * i) / 8, at + (is ? (i % 2 ? TEETH : -TEETH) / 2 : 0)),
    );
  return [
    ...round(to, a0, a1),
    ...teeth(a1, torn[1]).reverse(),
    ...round(from, a1, a0),
    ...teeth(a0, torn[0]),
  ];
}

function slit(angle: number, long: boolean): Outline {
  const [from, to, half] = long ? [1.03, 1.105, 0.012] : [1.045, 1.09, 0.007];
  const [[u, v], corners] = [
    spot(1, angle),
    [
      [from, -half],
      [to, -half],
      [to, half],
      [from, half],
    ] as const,
  ];
  return corners.map(([r, q]): Spot2 => [r * u - q * v, r * v + q * u]);
}

/** A paper flag over the scale, which marks the moment of the screw. */
const flag = (angle: number): Outline =>
  [
    [1.0, -0.028],
    [1.4, -0.028],
    [1.35, 0],
    [1.4, 0.028],
    [1.0, 0.028],
  ].map(([r = 0, q = 0]): Spot2 => {
    const [u, v] = spot(1, angle);
    return [r * u - q * v, r * v + q * u];
  });

/** The ring outside the fan: a slit for each second, a tear at the crash, and a number at every fifth that makes room for the tear and the flag. */
export function scaleOf(fan: FanPlan, crash?: number, screw?: number): Scale {
  const [first, last] = [fan.start + 3, handAt(fan, SECONDS) - 3];
  const torn = crash === undefined ? undefined : handAt(fan, crash);
  const parts: [number, number, [boolean, boolean]][] =
    torn === undefined
      ? [[first, last, [false, false]]]
      : [
          [first, torn, [false, true]],
          [torn - GAP, last, [true, false]],
        ];
  const taken: Arc[] = [];
  if (torn !== undefined) taken.push([torn - GAP - TEETH / 2, torn + TEETH / 2]);
  if (screw !== undefined) taken.push([handAt(fan, screw) - FLAG, handAt(fan, screw) + FLAG]);
  const seconds = Array.from({ length: SECONDS + 1 }, (_, i) => i);
  const numbers = seconds
    .filter((second) => second % NUMBERS.every === 0 && second <= NUMBERS.last)
    .map((second) => {
      const text = `${second}`;
      const own = handAt(fan, second);
      const isFree = ({ corners }: Written): boolean => {
        const [low, high] = arcOf(corners, own);
        return high < fan.start + EDGE && taken.every(([from, to]) => high < from || low > to);
      };
      return NEAREST.map((by) => written(text, own + by)).find(isFree) ?? written(text, own);
    });
  return {
    pieces: parts.map(([a0, a1, ends], i) => ({
      outline: band(SCALE.from, SCALE.to, a0, a1, ends),
      slits: seconds
        .filter((second) => {
          const angle = handAt(fan, second);
          return angle < a0 - (ends[0] ? 2 : 0) && angle > a1 + (ends[1] ? 2 : 0);
        })
        .map((second) => slit(handAt(fan, second), second % NUMBERS.every === 0)),
      loose: i === 1,
    })),
    ...(torn !== undefined && {
      red: band(SCALE.from + 0.005, SCALE.to - 0.005, torn + 3, torn - 12, [false, false]),
    }),
    numbers,
  };
}

/** The scale, its numbers and the card below it. */
export function scaleCard(
  fan: FanPlan,
  { crash, screw }: { readonly crash?: number; readonly screw?: number },
): Card {
  const card = new Card();
  const [from, to] = [fan.start + 5, handAt(fan, SECONDS) - 5];
  const rim = Array.from({ length: 71 }, (_, i) => spot(RIM, from + ((to - from) * i) / 70));
  const [a0, a1] = [from + 90, to - 90];
  const knob = Array.from({ length: 31 }, (_, i) => spot(0.24, a1 - ((a1 + 360 - a0) * i) / 30));
  card.sheet([...rim, ...knob], [], 0, 0.022, 'white');
  const { pieces, red, numbers } = scaleOf(fan, crash, screw);
  for (const { outline, slits, loose } of pieces) {
    const up = loose ? 0.008 : 0;
    card.sheet(outline, slits, 0.022 + up, 0.05 + up, 'white');
  }
  if (red) card.sheet(red, [], 0.022, 0.03, 'red');
  for (const { glyphs } of numbers)
    for (const { outline, holes } of glyphs) card.sheet(outline, holes, 0.05, 0.064, 'shade');
  card.sheet(disc(HUB.radius), [], 0.05, 0.15, 'amber');
  card.sheet(disc(HUB.hole), [], 0.15, 0.152, 'shade');
  if (screw !== undefined) card.sheet(flag(handAt(fan, screw)), [], 0.05, 0.075, 'blue');
  return card;
}
