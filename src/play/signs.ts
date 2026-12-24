import { layout } from '../../town/layout.ts';
import { MOVERS, pose, routeOf, type State } from '../rules/state.ts';
import type { MoverId, PartId } from '../rules/town.ts';
import type { Film } from './film.ts';

const holds = (film: Film, part: PartId, tick: number): boolean =>
  film.screw?.part === part && tick >= film.screw.tick;

/** Whether a cart stands before a machine that is not ready for it. */
function waits({ accident }: Film, state: State, id: MoverId): boolean {
  const cart = state.movers[id];
  const stop = routeOf(layout.movers[id], cart).stops[cart.nextStop];
  if (!stop || cart.s < stop.at || !('now' in stop.until)) return false;
  return pose(layout, accident, state, stop.until.now) !== stop.until.pose;
}

/** Whether the crane's cam stands still from this tick to the next. */
function craneHeld({ states }: Film, tick: number): boolean {
  const from = Math.min(tick, states.length - 2);
  return states[from]?.cams.crane === states[from + 1]?.cams.crane;
}

/** Parts that want to go and are held by another part. */
export function strainsAt(film: Film, tick: number): PartId[] {
  const state = film.states[tick];
  if (!state) return [];
  const held: PartId[] = MOVERS.filter((id) => waits(film, state, id));
  if (craneHeld(film, tick)) held.push('crane');
  return held.filter((part) => !holds(film, part, tick));
}

/** The way that the flour cart would take now, until it leaves. */
export function wayAt(film: Film, tick: number): 'quay' | 'west' | undefined {
  const state = film.states[tick];
  if (!state || state.movers.flour.nextStop > 0 || holds(film, 'flour', tick)) return undefined;
  return Math.round(pose(layout, film.accident, state, 'signal')) === 1 ? 'west' : 'quay';
}
