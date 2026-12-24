import { layout } from '../../town/layout.ts';
import type { Crash } from '../rules/crash.ts';
import { play, type Screw } from '../rules/play.ts';
import { MOVERS, type State } from '../rules/state.ts';
import type { Accident, MoverId, PartId } from '../rules/town.ts';

export type Result = 'same' | 'crash' | 'undone' | 'saved';

export type EndingLine =
  | 'tram.tram'
  | 'tram.crash'
  | 'flour.flour'
  | 'flour.crash'
  | 'flour.boat'
  | 'boat.boat'
  | 'boat.crash'
  | 'bridge.tram'
  | 'bridge.crash'
  | 'crane.boat'
  | 'crane.crash'
  | 'mill.flour'
  | 'same.never'
  | 'same.moment'
  | 'saved.bridge'
  | 'saved.flour'
  | 'saved.signal';

export interface Ending {
  readonly result: Result;
  /** Which line of words tells what the screw did. */
  readonly line: EndingLine;
  readonly crash?: Crash;
  /** The cart whose job stays undone, when nothing crashes. */
  readonly missing?: MoverId;
}

/** One run of the town, from its first tick to its last. The hand of the dial moves through it. */
export interface Film {
  readonly accident: Accident;
  /** Missing in the accident left alone. */
  readonly screw?: Screw;
  readonly states: readonly State[];
  /** The last tick that the hand can reach. */
  readonly last: number;
  /** Ticks worth watching slowly: a crash, each job done, and where a cart stops for good. */
  readonly beats: readonly number[];
  readonly ending: Ending;
}

const TICKS = layout.clock.ticksPerSecond;
/** How long the town goes on after the last thing has happened. */
const AFTER = 0.5 * TICKS;

/** Parts that change nothing in an accident, whenever they stop. tests/endings.test.ts tries every moment. */
const BYSTANDERS: Readonly<Record<string, readonly PartId[]>> = {
  'the second lift': ['signal'],
  'the late boat': ['tram', 'signal'],
  'the low crate': ['tram', 'boat', 'bridge'],
};

function lastMove(states: readonly State[], id: MoverId): number {
  const at = states.at(-1)?.movers[id].s;
  let tick = states.length - 1;
  while (tick > 0 && states[tick - 1]?.movers[id].s === at) tick--;
  return tick;
}

const sameParts = (one: Crash, other = one): boolean => one.parts.every((part, i) => part === other.parts[i]);

/** Runs the accident, with the screw if there is one. `alone` is the same accident without it. */
export function filmOf(accident: Accident, screw?: Screw, alone?: Film): Film {
  const from = screw && alone?.states[screw.tick];
  const run = play(layout, accident, screw, from);
  const states = from && screw ? [...(alone?.states.slice(0, screw.tick) ?? []), ...run.states] : run.states;
  const final = states.length - 1;
  const done = MOVERS.map((id) => states.findIndex((state) => state.movers[id].jobDone));
  const { crash } = run;
  const missing = MOVERS[done.findIndex((tick) => tick < 0)];
  const beats = crash
    ? [...done.filter((tick) => tick > 0), final]
    : done.map((tick, i) => (tick > 0 ? tick : lastMove(states, MOVERS[i] as MoverId)));
  const old = alone?.last ?? final;
  const last = crash ? final : Math.min(Math.max(...beats, old) + AFTER, final);
  const film = { accident, ...(screw && { screw }), states, last, beats };
  if (!crash)
    return {
      ...film,
      ending: missing
        ? { result: 'undone', line: `${screw?.part}.${missing}` as EndingLine, missing }
        : { result: 'saved', line: `saved.${screw?.part}` as EndingLine },
    };
  if (final === old && sameParts(crash, alone?.ending.crash)) {
    const never = screw && BYSTANDERS[accident.id]?.includes(screw.part);
    return { ...film, ending: { result: 'same', line: never ? 'same.never' : 'same.moment', crash } };
  }
  return { ...film, ending: { result: 'crash', line: `${screw?.part}.crash` as EndingLine, crash } };
}
