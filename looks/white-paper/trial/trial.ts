import { type Film, filmOf } from '../../../src/play/film.ts';
import type { Look, Shown } from '../../../src/play/look.ts';
import { strainsAt, wayAt } from '../../../src/play/signs.ts';
import type { PartId } from '../../../src/rules/town.ts';
import { openLook } from '../../../src/white-paper/look.ts';
import { accidents } from '../../../town/accidents.ts';
import { layout } from '../../../town/layout.ts';
import { momentOf } from '../../../town/moment.ts';

const TICKS = layout.clock.ticksPerSecond;

/** Any moment of any accident, without playing up to it. */
export interface Asked {
  readonly accident: number;
  readonly seconds: number;
  /** The screw that saves the town: the bridge at 6.8 s. */
  readonly saved?: boolean;
  /** Another try: the screw goes into this part at the given second. */
  readonly screw?: { readonly part: PartId; readonly at: number };
  readonly more?: Partial<Shown>;
}

const SAVES = { part: 'bridge', at: 6.8 } as const;

const films = new Map<string, Film>();
function filmFor({ accident: which, saved, screw = saved ? SAVES : undefined }: Asked): Film {
  const key = JSON.stringify([which, screw]);
  const known = films.get(key);
  if (known) return known;
  const accident = accidents[which];
  if (!accident) throw new Error(`there is no accident ${which}`);
  const alone = filmOf(accident);
  const film = screw
    ? filmOf(accident, { part: screw.part, tick: Math.round(screw.at * TICKS) }, alone)
    : alone;
  films.set(key, film);
  return film;
}

export function shownAt(asked: Asked): Shown {
  const film = filmFor(asked);
  const tick = Math.min(Math.round(asked.seconds * TICKS), film.last);
  const state = film.states[tick];
  if (!state) throw new Error(`the run has no tick ${tick}`);
  const { movers } = state;
  const { crash, missing } = film.ending;
  const way = wayAt(film, tick);
  const over = tick === film.last;
  return {
    moment: momentOf(layout, film.accident, state),
    seconds: tick / TICKS,
    marks: {
      ...(over && crash && { crash: tick / TICKS }),
      ...(film.screw && { screw: film.screw.tick / TICKS }),
    },
    screw:
      film.screw && tick >= film.screw.tick
        ? { on: 'part', part: film.screw.part, turned: 1 }
        : { on: 'table' },
    holes: true,
    strains: strainsAt(film, tick),
    ...(way && { way }),
    served: { tram: movers.tram.jobDone, flour: movers.flour.jobDone, boat: movers.boat.jobDone },
    ...(over && { end: { age: 1.5, ...(crash && { crash }), ...(missing && { missing }) } }),
    calm: true,
    ...asked.more,
  };
}

declare global {
  interface Window {
    trial: { readonly look: Look; show(asked: Asked): void };
  }
}

const canvas = document.querySelector('canvas') as HTMLCanvasElement;
const look = await openLook(canvas, layout);
window.trial = { look, show: (asked) => look.draw(shownAt(asked)) };
