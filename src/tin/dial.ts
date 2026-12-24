/** The dial goes round once in as many seconds as the town runs. */
const ROUND = 20;

/** Where the hand points at a second, in degrees counter-clockwise from the right, as the layout counts. */
export const handAt = (seconds: number): number => 90 - (seconds / ROUND) * 360;

/** The time after a finger has gone round the dial from one angle to another. */
export function turned(seconds: number, from: number, to: number, end: number): number {
  const clockwise = from - to - 360 * Math.round((from - to) / 360);
  return Math.min(Math.max(seconds + (clockwise / 360) * ROUND, 0), end);
}
