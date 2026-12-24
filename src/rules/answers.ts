import { play } from './play.ts';
import { MOVERS, type State } from './state.ts';
import type { Accident, MoverId, PartId, Town } from './town.ts';

export interface Answer {
  readonly part: PartId;
  /** The first and the last tick at which the screw saves the town. */
  readonly from: number;
  readonly to: number;
}

export const PARTS: readonly PartId[] = [...MOVERS, 'bridge', 'crane', 'mill', 'signal'];

const isMover = (part: PartId): part is MoverId => MOVERS.some((id) => id === part);

/** A cart that stops before its job is done never does it, so there is no need to play on. */
const stopsShort = (part: PartId, state: State): boolean => isMover(part) && !state.movers[part].jobDone;

/** Tries every part at every tick before the accident. */
export function answers(town: Town, accident: Accident): Answer[] {
  const alone = play(town, accident);
  const open = alone.crash ? alone.states.slice(0, -1) : alone.states;
  const found: Answer[] = [];
  for (const part of PARTS) {
    let from: number | undefined;
    for (const state of [...open, undefined]) {
      const saves =
        state &&
        !stopsShort(part, state) &&
        play(town, accident, { part, tick: state.tick }, state).end === 'home';
      if (saves) from ??= state.tick;
      else if (from !== undefined) {
        found.push({ part, from, to: (state?.tick ?? open.length) - 1 });
        from = undefined;
      }
    }
  }
  return found;
}

export const LEAST_ROOM_SECONDS = 0.5;

export const roomOf = (town: Town, answer: Answer): number =>
  (answer.to - answer.from + 1) / town.clock.ticksPerSecond;

/** Why an accident is not a fair puzzle. An empty list means that it is one. */
export function faults(town: Town, accident: Accident, found = answers(town, accident)): string[] {
  const { crash } = play(town, accident);
  if (!crash) return ['nothing crashes'];
  if (found.length === 0) return ['nothing saves the town'];
  const obvious = crash.parts
    .filter((part) => found.some((answer) => answer.part === part))
    .map((part) => `stopping ${part} saves the town, and ${part} is in the crash`);
  const tight = found
    .filter((answer) => roomOf(town, answer) < LEAST_ROOM_SECONDS)
    .map((answer) => `${answer.part} leaves only ${roomOf(town, answer)} s`);
  return [...obvious, ...tight];
}
