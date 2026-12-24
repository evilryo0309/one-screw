import { layout } from '../../town/layout.ts';
import { blend, momentOf } from '../../town/moment.ts';
import { atEnd, type Game, screwIsIn, takesScrew } from './game.ts';
import type { Shown } from './look.ts';
import { strainsAt, wayAt } from './signs.ts';
import type { Line } from './words.ts';

const TICKS = layout.clock.ticksPerSecond;
/** The ring and the jump of a crash are over after this many real seconds. */
const SETTLES = 1.5;
const TAKE_HINT = 4;
const ALL_SAVED = 3;

function marksOf(game: Game): Shown['marks'] {
  const { alone, film, reached, seen } = game;
  const newCrash = film.ending.crash && reached === film.last;
  const crash = newCrash ? film.last : seen && reached < alone.last ? alone.last : undefined;
  const screw =
    film.screw && !(game.doing.is === 'swinging' && game.doing.takesOut) ? film.screw.tick : undefined;
  return {
    ...(crash !== undefined && { crash: crash / TICKS }),
    ...(screw !== undefined && { screw: screw / TICKS }),
  };
}

function screwOf(game: Game): Shown['screw'] {
  const { doing, film } = game;
  if (doing.is === 'aiming' && doing.tip) return { on: 'finger', ...doing.tip };
  if (!film.screw || !screwIsIn(game)) return { on: 'table' };
  return { on: 'part', part: film.screw.part, turned: doing.is === 'driving' ? doing.age * 2 : 1 };
}

function endOf(game: Game): Shown['end'] {
  if (!atEnd(game)) return undefined;
  const { crash, missing } = game.film.ending;
  return {
    age: game.calm ? SETTLES : Math.min(game.ended, SETTLES),
    ...(crash && { crash }),
    ...(missing && { missing }),
  };
}

/** Everything that a look has to draw. */
export function shownOf(game: Game): Shown {
  const { film, hand, doing } = game;
  const tick = Math.floor(hand);
  const [a, b] = [film.states[tick], film.states[Math.min(tick + 1, film.last)]];
  if (!a || !b) throw new Error(`the run has no tick ${tick}`);
  const moment = (state: typeof a) => momentOf(layout, film.accident, state);
  const lit = doing.is === 'aiming' ? doing.part : takesScrew(game) ? (game.hover ?? game.focus) : undefined;
  const way = wayAt(film, tick);
  const end = endOf(game);
  const still = doing.is === 'resting' || doing.is === 'aiming';
  return {
    moment: hand === tick ? moment(a) : blend(moment(a), moment(b), hand - tick),
    seconds: hand / TICKS,
    marks: marksOf(game),
    screw: screwOf(game),
    holes: still && takesScrew(game),
    ...(lit && { lit }),
    ...(way && { way }),
    strains: strainsAt(film, tick),
    served: { tram: a.movers.tram.jobDone, flour: a.movers.flour.jobDone, boat: a.movers.boat.jobDone },
    ...(end && { end }),
    calm: game.calm,
  };
}

/** The one line of words that belongs to this moment. */
export function lineOf(game: Game): Line | undefined {
  const { film, told, ended } = game;
  const { result, line } = film.ending;
  const isNew = game.saved.length === 0;
  if (game.late) return { key: 'late' };
  if (film.screw) {
    if (!atEnd(game)) return undefined;
    if (game.crowned && ended >= ALL_SAVED) return { key: 'all' };
    if (isNew && !told.takenOut && result !== 'saved' && ended >= TAKE_HINT) return { key: 'take' };
    return { key: line, part: film.screw.part };
  }
  if (!isNew) return undefined;
  if (told.rested && !told.placed) return { key: 'pick' };
  if (game.seen && !told.turned) return { key: 'turn' };
  return game.doing.is === 'opening' && !told.name ? { key: 'name' } : undefined;
}

/** Whether anything still changes by itself. When not, the page may stop its clock. */
export const restless = (game: Game): boolean =>
  !['resting', 'aiming', 'turning'].includes(game.doing.is) || (atEnd(game) && game.ended < TAKE_HINT);
