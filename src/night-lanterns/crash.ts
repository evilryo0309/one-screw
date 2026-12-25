import type { Point } from '../rules/town.ts';

export interface Glow {
  readonly place: Point;
  /** Half its width and height, in metres. */
  readonly size: readonly [number, number];
  readonly turn: number;
  readonly streak: boolean;
  readonly rgb: readonly [number, number, number];
  readonly strength: number;
  /** How far it is drawn nearer to the eye, in metres. */
  readonly off?: number;
}

const HIGH = 0.62;
const SPARKS = 30;
const GOLDEN = 2.399963;

/** The first spark, small enough to see both things that touched. `flash` is its light on the stones round them. */
export function crashOf(
  [x, y]: readonly [number, number],
  age: number,
): { readonly flash: number; readonly glows: readonly Glow[] } {
  const burst = 1 + 2.2 * Math.exp(-age * 7);
  const flown = 1 - Math.exp(-(age + 0.06) * 6);
  const middle: Point = [x, y, HIGH];
  const star = { place: middle, rgb: [1, 0.7, 0.34], strength: 14 * burst, off: 2.6 } as const;
  const glows: Glow[] = [
    { ...star, size: [0.42, 0.13], turn: 0.35, streak: true },
    { ...star, size: [0.28, 0.13], turn: 0.35 + Math.PI / 2, streak: true },
    { place: middle, size: [0.28, 0.28], turn: 0, streak: false, rgb: [1, 0.57, 0.18], strength: 3 * burst },
  ];
  for (let i = 0; i < SPARKS; i++) {
    const up = ((i * 7) % SPARKS) / SPARKS;
    const flat = Math.sqrt(1 - up * up);
    const far = (0.35 + (0.65 * ((i * 11) % SPARKS)) / SPARKS) * flown;
    glows.push({
      place: [
        x + Math.cos(i * GOLDEN) * flat * far,
        y + Math.sin(i * GOLDEN) * flat * far,
        HIGH + up * far - 0.2 * flown * flown,
      ],
      size: [0.05, 0.05],
      turn: 0,
      streak: false,
      rgb: [1, 0.55, 0.16],
      strength: 9,
    });
  }
  return { flash: burst, glows };
}
