import { layout } from '../../town/layout.ts';
import type { Screw } from '../rules/play.ts';
import { pose } from '../rules/state.ts';
import type { PartId } from '../rules/town.ts';
import type { Film } from './film.ts';

/** Below this the bridge looks flat, and yet a tram would wait in front of it for good. */
const LOOKS_FLAT = 0.05;

/** The screw for a part when the hand stands at a tick of the accident left alone. */
export function screwAt(alone: Film, part: PartId, tick: number): Screw {
  const lift = (at: number): number => {
    const state = alone.states[at];
    return state ? pose(layout, alone.accident, state, 'bridge') : 1;
  };
  if (part !== 'bridge' || lift(tick) >= LOOKS_FLAT) return { part, tick };
  let away = 0;
  while (lift(tick - away) !== 0 && lift(tick + away) !== 0) away++;
  return { part, tick: lift(tick - away) === 0 ? tick - away : tick + away };
}
