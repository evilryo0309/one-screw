import { PARTS } from '../rules/answers.ts';
import type { PartId } from '../rules/town.ts';
import type { Spot } from './look.ts';

/** How much nearer another hole must be, in pixels, before it takes the light away. */
const STICKS = 8;

export const reaches = (spot: Spot, x: number, y: number): boolean =>
  Math.hypot(spot.x - x, spot.y - y) <= spot.reach;

/** The part that a finger means: the nearest hole within reach. The part that is lit now has a small lead. */
export function pick(
  spots: Readonly<Record<PartId, Spot>>,
  x: number,
  y: number,
  lit?: PartId,
): PartId | undefined {
  let best: { readonly part: PartId; readonly away: number } | undefined;
  for (const part of PARTS) {
    const spot = spots[part];
    if (!reaches(spot, x, y)) continue;
    const away = Math.hypot(spot.x - x, spot.y - y) - (part === lit ? STICKS : 0);
    if (!best || away < best.away) best = { part, away };
  }
  return best?.part;
}
