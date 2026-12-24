import type { Point } from '../rules/town.ts';

export interface Lamp {
  readonly piece: string;
  /** In the piece's own metres. */
  readonly at: Point;
  readonly rgb: readonly [number, number, number];
  readonly watts: number;
  /** Only a spot has these. */
  readonly to?: Point;
  readonly angle?: number;
  readonly blend?: number;
}

const mean = (a: Lamp, b: Lamp, of: 'at' | 'rgb'): Point =>
  [0, 1, 2].map(
    (i) => ((a[of][i] ?? 0) * a.watts + (b[of][i] ?? 0) * b.watts) / (a.watts + b.watts),
  ) as unknown as Point;

/** A pixel can add up only a few lamps. Each spot stays, and the soft lamps of a piece become one with all their light. */
export function fewLamps(all: readonly Lamp[]): Lamp[] {
  const soft = new Map<string, Lamp>();
  for (const lamp of all.filter(({ to }) => !to)) {
    const { piece, watts } = lamp;
    const have = soft.get(piece);
    soft.set(
      piece,
      have
        ? { piece, at: mean(have, lamp, 'at'), rgb: mean(have, lamp, 'rgb'), watts: have.watts + watts }
        : lamp,
    );
  }
  return [...all.filter(({ to }) => to), ...soft.values()];
}
