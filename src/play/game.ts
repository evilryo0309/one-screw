import { accidents } from '../../town/accidents.ts';
import { layout } from '../../town/layout.ts';
import { MOVERS, pose } from '../rules/state.ts';
import type { MoverId, PartId } from '../rules/town.ts';
import { HUB, type OnDial, turned } from './dial.ts';
import { type Film, filmOf } from './film.ts';
import type { Look } from './look.ts';
import { paceAt, speedUp } from './pace.ts';
import { pick, reaches } from './pick.ts';
import { screwAt } from './screw.ts';
import { strainsAt } from './signs.ts';
import type { Sound } from './sounds.ts';

type Places = ReturnType<Look['places']>;

/** A finger or a pressed mouse, and what the look says about the place where it is. */
export interface Touch {
  readonly id: number;
  readonly x: number;
  readonly y: number;
  readonly mouse: boolean;
  readonly dial: OnDial;
  readonly places: Places;
}

export type Event =
  | { readonly is: 'pass'; readonly seconds: number }
  | { readonly is: 'down' | 'move'; readonly touch: Touch }
  | { readonly is: 'up' | 'broken'; readonly id: number }
  | { readonly is: 'hover'; readonly x: number; readonly y: number; readonly places: Places }
  | { readonly is: 'away' }
  | { readonly is: 'focus'; readonly part?: PartId }
  | { readonly is: 'nudge'; readonly seconds: number }
  | { readonly is: 'first' | 'last' | 'run' | 'take out' }
  | { readonly is: 'place'; readonly part: PartId }
  | { readonly is: 'choose'; readonly accident: number }
  | { readonly is: 'calm'; readonly calm: boolean };

export type Doing =
  | { readonly is: 'opening' | 'running'; readonly speed: number }
  | { readonly is: 'resting' }
  | { readonly is: 'turning'; readonly at: OnDial }
  | {
      readonly is: 'aiming';
      readonly part?: PartId;
      /** Where the screw's tip is, when the finger carries it. */
      readonly tip?: { readonly x: number; readonly y: number };
      /** Whether that screw is still, or again, over its own place. */
      readonly home?: boolean;
    }
  | { readonly is: 'driving'; readonly from: number; readonly age: number }
  | {
      readonly is: 'swinging';
      /** The hand goes from one stop to the next. */
      readonly stops: readonly number[];
      /** Real seconds since it began. Below zero it still waits. */
      readonly age: number;
      /** Whether the screw is on its way out of the town. */
      readonly takesOut: boolean;
    };

/** What a finger came down on, as long as it has not slid away from there. */
type Tap = 'hub' | 'town' | 'screw';

/** What a player has been shown or has done, so that no hint comes twice. */
interface Told {
  readonly name: boolean;
  readonly swing: boolean;
  readonly turned: boolean;
  readonly rested: boolean;
  readonly placed: boolean;
  readonly takenOut: boolean;
}

export interface Kept {
  readonly saved: readonly string[];
  /** Reduced motion: nothing moves by itself but the run after a screw. */
  readonly calm: boolean;
}

export interface Game extends Kept {
  readonly accident: number;
  readonly alone: Film;
  /** The run that the dial moves through: the accident left alone, or the player's own. */
  readonly film: Film;
  /** Where the hand is, in ticks. It stands between two ticks only while it moves. */
  readonly hand: number;
  readonly doing: Doing;
  /** The one finger that counts. A tap does its work when the finger lifts. */
  readonly finger?: {
    readonly id: number;
    readonly x: number;
    readonly y: number;
    readonly tap?: Tap;
  };
  readonly hover?: PartId;
  readonly focus?: PartId;
  /** How far the hand has ever been in this film. */
  readonly reached: number;
  /** Whether the player has seen the accident's own crash. */
  readonly seen: boolean;
  /** Real seconds that the hand has stood where it is, at rest or at the last moment of the film. */
  readonly stood: number;
  /** What the last touch asks the words to say, until time moves or the screw goes in. */
  readonly answer: 'late' | 'use' | 'miss' | undefined;
  /** Whether this ending is the one that saved the last accident. */
  readonly crowned: boolean;
  readonly told: Told;
  /** What is heard at the latest event. */
  readonly sounds: readonly Sound[];
}

const TICKS = layout.clock.ticksPerSecond;
const OPENS_BEFORE = 3.5 * TICKS;
/** How far out a finger still turns the dial, in dial radii. */
const RIM = 1.3;
const FLOATS = 56;
const DRIVES = 0.5;
const SWINGS = 0.3;
const HINT = TICKS;
/** How long the first crash stands still before the hand swings. */
const TAKES_IN = 0.7;
/** A tap that slides further than this, in pixels, is none. */
const SLIDES = 16;
/** How near a tap has to come to the screw while the town runs, in pixels. */
const ON_SCREW = 30;
const HALF_SECOND = TICKS / 2;
const STRAIN_EVERY = TICKS / 5;
/** One frame counts for this much at most, so a page that was hidden goes on where it stopped. */
const LONGEST_FRAME = 0.1;
const BELLS: Readonly<Record<MoverId, Sound>> = { tram: 'station', flour: 'bakery', boat: 'light' };

export const atEnd = ({ hand, film }: Game): boolean => hand === film.last;

/** Whether the screw is in the town now. In a run played again it still lies on the table before its moment. */
export const screwIsIn = ({ film, hand, doing }: Game): boolean =>
  film.screw !== undefined && hand >= film.screw.tick && !(doing.is === 'swinging' && doing.takesOut);

/** Whether a part could take the screw at this moment. */
export const takesScrew = (game: Game): boolean =>
  !game.film.screw && !atEnd(game) && ['resting', 'running', 'aiming'].includes(game.doing.is);

const LEFT_ALONE = accidents.map((accident) => filmOf(accident));

const firstOpen = (saved: readonly string[]): number => accidents.findIndex(({ id }) => !saved.includes(id));

/** The accident that the button after a save opens. */
export function nextOf(game: Game): number | undefined {
  const next = firstOpen(game.saved);
  return atEnd(game) && game.film.ending.result === 'saved' && next >= 0 ? next : undefined;
}

export const start = (kept: Kept): Game =>
  open(kept, Math.max(firstOpen(kept.saved), 0), {
    name: false,
    swing: false,
    turned: false,
    rested: false,
    placed: false,
    takenOut: false,
  });

function open({ saved, calm }: Kept, accident: number, told: Told): Game {
  const alone = LEFT_ALONE[accident];
  if (!alone) throw new Error(`no accident ${accident}`);
  const hand = alone.last - OPENS_BEFORE;
  const game: Game = {
    saved,
    calm,
    accident,
    alone,
    film: alone,
    hand,
    doing: { is: 'opening', speed: 1 },
    reached: hand,
    seen: false,
    stood: 0,
    answer: undefined,
    crowned: false,
    told,
    sounds: [],
  };
  return calm ? toCrash(game) : game;
}

const toCrash = (game: Game): Game => ({
  ...game,
  hand: game.alone.last,
  reached: game.alone.last,
  seen: true,
  doing: { is: 'resting' },
});

const hear = (game: Game, ...sounds: Sound[]): Game => ({ ...game, sounds: [...game.sounds, ...sounds] });

/** The accident left alone again, with the hand where it is. */
const withoutScrew = (game: Game): Game => ({
  ...game,
  film: game.alone,
  reached: game.seen ? game.alone.last : game.hand,
});

/** Time stands still, on a whole tick. */
function rest(game: Game): Game {
  const hand = Math.round(game.hand);
  const still: Game = { ...game, hand, doing: { is: 'resting' } };
  const kept = still.film.screw && hand < still.film.screw.tick ? withoutScrew(still) : still;
  if (kept.film.screw || atEnd(kept)) return kept;
  return { ...kept, told: { ...kept.told, rested: true } };
}

type How = 'turns' | 'runs' | 'swings';

function heardBetween(film: Film, from: number, to: number, how: How): Sound[] {
  const heard: Sound[] = [];
  const crosses = (every: number): boolean => Math.floor(from / every) !== Math.floor(to / every);
  if (how !== 'runs' && crosses(HALF_SECOND)) heard.push(to > from ? 'tick' : 'tock');
  const [before, after] = [film.states[Math.floor(from)], film.states[Math.floor(to)]];
  if (!before || !after) return heard;
  const west = (state: typeof before): boolean => pose(layout, film.accident, state, 'signal') >= 0.5;
  if (west(before) !== west(after)) heard.push('clack');
  if (crosses(STRAIN_EVERY) && strainsAt(film, Math.floor(to)).length) heard.push('strain');
  if (how !== 'runs') return heard;
  if (film.screw && from < film.screw.tick && to >= film.screw.tick) heard.push('drive');
  for (const id of MOVERS) if (after.movers[id].jobDone && !before.movers[id].jobDone) heard.push(BELLS[id]);
  return heard;
}

/** Moves the hand, and whatever hangs on its place. */
function moved(game: Game, wanted: number, how: How): Game {
  const hand = Math.min(Math.max(wanted, 0), game.film.last);
  if (hand === game.hand) return game;
  let next = hear(game, ...heardBetween(game.film, game.hand, hand, how));
  if (how === 'turns') {
    next = { ...next, answer: undefined, told: { ...next.told, turned: true } };
    if (next.film.screw && hand < next.film.screw.tick)
      next = hear({ ...withoutScrew(next), told: { ...next.told, takenOut: true } }, 'out');
  }
  const old = next.alone.last;
  const passesOldCrash = how === 'runs' && next.film.screw && game.hand < old && hand >= old;
  next = { ...next, hand, reached: Math.max(next.reached, hand), stood: 0, crowned: false };
  if (atEnd(next)) return arrived(next, how);
  return passesOldCrash ? hear(next, 'past') : next;
}

/** The hand has come to the last moment of its film. */
function arrived(game: Game, how: How): Game {
  const { ending, accident, screw } = game.film;
  let next = game;
  if (how !== 'turns') next = hear(next, ending.crash ? 'crash' : 'end');
  if (!screw) return { ...next, seen: true };
  if (ending.result !== 'saved' || next.saved.includes(accident.id)) return next;
  const saved = [...next.saved, accident.id];
  return { ...next, saved, crowned: saved.length === accidents.length };
}

const swing = (game: Game, stops: readonly number[], age = 0): Game => ({
  ...game,
  doing: { is: 'swinging', stops, age, takesOut: false },
});

/** The hand shows the way: a second back, and on again. */
const showBack = (game: Game, age?: number): Game =>
  swing(game, [game.hand, game.hand - HINT, game.hand], age);

function tooLate(game: Game): Game {
  const late = hear({ ...rest(game), answer: 'late' }, 'tink');
  return late.calm ? late : showBack(late);
}

function drive(game: Game, part: PartId): Game {
  const still = rest(game);
  if (still.film.screw) return game;
  if (atEnd(still)) return tooLate(still);
  const { alone } = still;
  const screw = screwAt(alone, part, still.hand);
  const next: Game = hear(
    {
      ...still,
      film: filmOf(alone.accident, screw, alone),
      reached: screw.tick,
      stood: 0,
      answer: undefined,
      told: { ...still.told, placed: true },
      doing: { is: 'driving', from: still.hand, age: 0 },
    },
    'drive',
  );
  return next.calm ? { ...next, hand: screw.tick, doing: { is: 'running', speed: 0 } } : next;
}

function takeOut(game: Game): Game {
  const { screw } = game.film;
  if (!screw || !screwIsIn(game) || game.doing.is === 'driving') return game;
  const out = hear({ ...game, told: { ...game.told, takenOut: true } }, 'out');
  if (game.calm) return rest(withoutScrew({ ...out, hand: screw.tick }));
  return { ...out, doing: { is: 'swinging', stops: [game.hand, screw.tick], age: 0, takesOut: true } };
}

function run(game: Game): Game {
  const { is } = game.doing;
  if (is === 'running' || is === 'opening') return rest(game);
  if (is !== 'resting') return game;
  const from = atEnd(game) ? { ...game, hand: 0, stood: 0, crowned: false } : game;
  return { ...from, answer: undefined, doing: { is: 'running', speed: 0 } };
}

/** Nothing takes the hand away while the screw goes in or out. */
const busy = ({ doing }: Game): boolean =>
  doing.is === 'driving' || (doing.is === 'swinging' && doing.takesOut);

function down(game: Game, touch: Touch): Game {
  if (game.finger || busy(game)) return game;
  const { id, x, y, dial, places } = touch;
  const { hover: _, ...bare } = game;
  const on = (tap?: Tap): Game => ({ ...bare, finger: { id, x, y, ...(tap && { tap }) } });
  if (dial.far < HUB) return on('hub');
  if (dial.far <= RIM) return { ...rest(on()), doing: { is: 'turning', at: dial } };
  if (game.doing.is === 'opening') return toCrash(bare);
  if (game.doing.is === 'swinging') return game;
  const { screw } = game.film;
  if (screw) {
    if (game.doing.is === 'resting') return on('town');
    const hole = places.parts[screw.part];
    return screwIsIn(game) && Math.hypot(hole.x - x, hole.y - y) <= ON_SCREW ? on('town') : game;
  }
  const carries = reaches(places.screw, x, y);
  const part = pick(places.parts, x, y);
  if (!carries && !part && game.doing.is === 'running') return game;
  if (atEnd(game)) return carries || part ? tooLate(bare) : game;
  return aim({ ...rest(on(carries ? 'screw' : undefined)), answer: undefined }, touch, carries);
}

function aim(game: Game, { x, y, mouse, places }: Touch, carries: boolean): Game {
  const tip = { x, y: y - (carries && !mouse ? FLOATS : 0) };
  const lit = game.doing.is === 'aiming' ? game.doing.part : undefined;
  // A look may have a part right above the place of the screw. A tap there must not put the screw in.
  const { screw } = places;
  const home = game.finger?.tap === 'screw' || (carries && Math.hypot(screw.x - x, screw.y - y) <= SLIDES);
  const part = home ? undefined : pick(places.parts, tip.x, tip.y, lit);
  return { ...game, doing: { is: 'aiming', ...(part && { part }), ...(carries && { tip, home }) } };
}

function move(game: Game, touch: Touch): Game {
  const { finger, doing } = game;
  if (!finger || finger.id !== touch.id) return game;
  if (finger.tap === 'hub') {
    if (touch.dial.far < HUB || busy(game)) return game;
    const { tap: _, ...turning } = finger;
    return { ...rest({ ...game, finger: turning }), doing: { is: 'turning', at: touch.dial } };
  }
  if (finger.tap && Math.hypot(touch.x - finger.x, touch.y - finger.y) > SLIDES) {
    const { tap: _, ...slid } = finger;
    return move({ ...game, finger: slid }, touch);
  }
  if (doing.is === 'turning') {
    const by = turned(doing.at, touch.dial) * TICKS;
    return { ...moved(game, game.hand + by, 'turns'), doing: { is: 'turning', at: touch.dial } };
  }
  return doing.is === 'aiming' ? aim(game, touch, doing.tip !== undefined) : game;
}

function lift(game: Game, id: number, broken: boolean): Game {
  const { finger, ...bare } = game;
  if (finger?.id !== id) return game;
  const { doing } = game;
  if (doing.is === 'aiming' && doing.part && !broken) return drive(bare, doing.part);
  if (doing.is === 'aiming' && finger.tap && !broken) return { ...rest(bare), answer: 'use' };
  if (doing.is === 'aiming' && doing.tip && !doing.home && !broken)
    return hear({ ...rest(bare), answer: 'miss' }, 'tink');
  if (doing.is === 'aiming' || doing.is === 'turning') return rest(bare);
  if (broken || !finger.tap) return bare;
  return finger.tap === 'hub' ? run(bare) : takeOut(bare);
}

const eased = (f: number): number => f * f * (3 - 2 * f);

function pass(game: Game, real: number): Game {
  const { doing } = game;
  const stands = doing.is === 'resting' || atEnd(game);
  const later = stands ? { ...game, stood: game.stood + real } : game;
  switch (doing.is) {
    case 'opening':
    case 'running': {
      const wanted = doing.is === 'opening' ? 1 : paceAt(game.film, game.alone, game.hand / TICKS);
      const speed = speedUp(doing.speed, wanted, real);
      const next = moved(later, game.hand + speed * real * TICKS, 'runs');
      if (!atEnd(next)) return { ...next, doing: { is: doing.is, speed } };
      const shows = doing.is === 'opening' && !next.told.swing && !next.saved.length;
      const still: Game = { ...rest(next), told: { ...next.told, swing: true } };
      return shows ? showBack(still, -TAKES_IN) : still;
    }
    case 'driving': {
      const age = doing.age + real;
      const to = game.film.screw?.tick ?? game.hand;
      if (age >= DRIVES) return { ...later, hand: to, doing: { is: 'running', speed: 0 } };
      return { ...later, hand: doing.from + (to - doing.from) * (age / DRIVES), doing: { ...doing, age } };
    }
    case 'swinging': {
      const age = doing.age + real;
      const leg = Math.max(age, 0) / SWINGS;
      const [from, to] = [doing.stops[Math.floor(leg)], doing.stops[Math.floor(leg) + 1]];
      if (from !== undefined && to !== undefined)
        return { ...moved(later, from + (to - from) * eased(leg % 1), 'swings'), doing: { ...doing, age } };
      const there = moved(later, doing.stops.at(-1) ?? game.hand, 'swings');
      return rest(doing.takesOut ? withoutScrew(there) : there);
    }
    default:
      return later;
  }
}

/** The dial by keys. It works at any moment at which a finger on the dial would. */
function wind(game: Game, to: (hand: number) => number): Game {
  if (game.finger || busy(game)) return game;
  const still = rest(game);
  return rest(moved(still, Math.round(to(still.hand)), 'turns'));
}

function choose(game: Game, accident: number): Game {
  const next = open(game, accident, { ...game.told, name: true });
  return { ...next, ...(game.focus && { focus: game.focus }) };
}

/** Reduced motion was switched on or off while the page is open. */
function setCalm(game: Game, calm: boolean): Game {
  const { doing } = game;
  const next = { ...game, calm };
  if (!calm) return next;
  if (doing.is === 'opening') return toCrash(next);
  if (doing.is === 'driving') return pass(next, DRIVES);
  return doing.is === 'swinging' ? pass(next, SWINGS * doing.stops.length - doing.age) : next;
}

/** The whole game: what is, and what happens next, give what will be. */
export function next(before: Game, event: Event): Game {
  const game: Game = before.sounds.length ? { ...before, sounds: [] } : before;
  switch (event.is) {
    case 'pass':
      return pass(game, Math.min(event.seconds, LONGEST_FRAME));
    case 'down':
      return down(game, event.touch);
    case 'move':
      return move(game, event.touch);
    case 'up':
    case 'broken':
      return lift(game, event.id, event.is === 'broken');
    case 'hover': {
      const { hover, ...bare } = game;
      const part = game.finger ? undefined : pick(event.places.parts, event.x, event.y, hover);
      if (part === hover) return game;
      return part ? { ...bare, hover: part } : bare;
    }
    case 'away': {
      const { hover: _, ...bare } = game;
      return bare;
    }
    case 'focus': {
      const { focus: _, ...bare } = game;
      return event.part ? { ...bare, focus: event.part } : bare;
    }
    case 'nudge':
      return wind(game, (hand) => hand + event.seconds * TICKS);
    case 'first':
      return wind(game, () => 0);
    case 'last':
      return wind(game, () => game.film.last);
    case 'run':
      return game.finger ? game : run(game);
    case 'take out':
      return game.finger ? game : takeOut(game);
    case 'place':
      if (game.finger || busy(game) || game.doing.is === 'swinging') return game;
      return game.doing.is === 'opening' ? toCrash(game) : drive(game, event.part);
    case 'choose':
      return choose(game, event.accident);
    case 'calm':
      return setCalm(game, event.calm);
  }
}
