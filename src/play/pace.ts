import { layout } from '../../town/layout.ts';
import type { Film } from './film.ts';

const TICKS = layout.clock.ticksPerSecond;
const SLOW = 0.5;
const NORMAL = 1;
const FAST = 2.5;
/** Town seconds before and after a moment in which it is played slowly. */
const OLD_CRASH = { before: 0.4, after: 0.2 };
const BEAT = { before: 1.2, after: 0.8 };
/** How much the speed changes in one real second: from the fastest to the slowest in a fifth of it. */
const CHANGE = 10;

const near = (seconds: number, tick: number, { before, after }: typeof BEAT): boolean =>
  seconds >= tick / TICKS - before && seconds <= tick / TICKS + after;

/** Town seconds per real second, for a run that plays by itself. */
export function paceAt(film: Film, alone: Film, seconds: number): number {
  const { screw } = film;
  if (!screw) return NORMAL;
  if (near(seconds, alone.last, OLD_CRASH)) return SLOW;
  if (film.beats.some((tick) => near(seconds, tick, BEAT))) return NORMAL;
  return near(seconds, screw.tick - 1, { ...BEAT, after: 0 }) ? NORMAL : FAST;
}

/** The speed after some real seconds, on its way to the pace that is wanted. */
export const speedUp = (speed: number, wanted: number, real: number): number =>
  speed < wanted ? Math.min(speed + CHANGE * real, wanted) : Math.max(speed - CHANGE * real, wanted);
