import assert from 'node:assert/strict';
import { test } from 'node:test';
import { type Event, type Game, screwIsIn } from '../src/play/game.ts';
import { lineOf } from '../src/play/shown.ts';
import { PARTS } from '../src/rules/answers.ts';
import { chance } from './chance.ts';
import { DIAL, Player, SCREW } from './player.ts';

const LISTS = 10_000;
const EVENTS = 20;

const PLACES = [
  () => [DIAL.x, DIAL.y],
  () => [SCREW.x, SCREW.y],
  (random: () => number) => [random() * 390, random() * 844],
  (random: () => number) => [random() * 390, 80 + random() * 520],
  (random: () => number) => {
    const angle = random() * 2 * Math.PI;
    return [DIAL.x + 70 * Math.sin(angle), DIAL.y - 70 * Math.cos(angle)];
  },
] as const;

/** Any touch, key or moment of waiting, whatever the game is doing. */
function anyEvent(player: Player, random: () => number): Event {
  const of = <T>(list: readonly T[]): T => list[Math.floor(random() * list.length)] as T;
  const [x = 0, y = 0] = of(PLACES)(random);
  const id = random() < 0.9 ? 1 : 2;
  const part = of(PARTS);
  return of<() => Event>([
    () => ({ is: 'pass', seconds: random() * 0.12 }),
    () => ({ is: 'pass', seconds: 5 }),
    () => ({ is: 'down', touch: player.at(id, x, y, random() < 0.3) }),
    () => ({ is: 'down', touch: player.at(id, x, y) }),
    () => ({ is: 'move', touch: player.at(id, x, y) }),
    () => ({ is: 'move', touch: player.at(id, x, y) }),
    () => ({ is: 'up', id }),
    () => ({ is: 'up', id }),
    () => ({ is: 'broken', id }),
    () => ({ is: 'hover', x, y, places: player.look.places() }),
    () => ({ is: 'away' }),
    () => (random() < 0.5 ? { is: 'focus', part } : { is: 'focus' }),
    () => ({ is: 'nudge', seconds: of([-1, -0.1, 0.1, 1]) }),
    () => ({ is: of(['first', 'last', 'run', 'take out'] as const) }),
    () => ({ is: 'place', part }),
    () => ({ is: 'choose', accident: Math.floor(random() * 3) }),
    () => ({ is: 'calm', calm: random() < 0.5 }),
  ])();
}

function assertWhole(game: Game, player: Player): void {
  const { film, alone, hand, doing } = game;
  const { now } = player;
  assert.ok(hand >= 0 && hand <= film.last, `the hand stands at ${hand} of ${film.last}`);
  assert.equal(film.screw === undefined, film === alone);
  if (doing.is === 'resting' || doing.is === 'aiming') assert.equal(hand, Math.round(hand));
  if (film.screw && doing.is !== 'running' && !(doing.is === 'driving'))
    assert.ok(hand >= film.screw.tick, `${doing.is} before the screw`);
  if (now.holes) assert.ok(now.screw.on !== 'part' && !now.end);
  if (now.screw.on === 'part') assert.ok(screwIsIn(game) && film.screw?.part === now.screw.part);
  assert.ok(game.told.name || game.accident === 0 || game.saved.length);
  lineOf(game);
}

test('no list of touches breaks the game, and every state can be left', () => {
  const states = new Set<string>();
  for (let seed = 0; seed < LISTS; seed++) {
    const random = chance(seed);
    const player = new Player(random() < 0.2 ? { calm: true } : {});
    let last: Event | undefined;
    try {
      for (let i = 0; i < EVENTS; i++) {
        last = anyEvent(player, random);
        player.do(last);
        states.add(player.state);
        assertWhole(player.game, player);
      }
      for (const id of [1, 2]) player.do({ is: 'broken', id });
      player.rest(0.1);
      player.do({ is: 'take out' }).rest(0.1);
      player.do({ is: 'nudge', seconds: -1 }).do({ is: 'place', part: 'tram' });
      assert.equal(player.now.screw.on, 'part');
    } catch (error) {
      throw new Error(`list ${seed}, at ${JSON.stringify(last)?.slice(0, 200)}`, { cause: error });
    }
  }
  assert.deepEqual([...states].sort(), [
    'aiming',
    'driving',
    'opening',
    'resting',
    'running',
    'swinging',
    'turning',
  ]);
});

test('the same touches give the same game', () => {
  for (let seed = 0; seed < 50; seed++) {
    const random = chance(seed);
    const first = new Player();
    const events: Event[] = [];
    for (let i = 0; i < 60; i++) {
      const event = anyEvent(first, random);
      events.push(event);
      first.do(event);
    }
    const second = new Player();
    for (const event of events) second.do(event);
    assert.deepEqual(second.shown, first.shown);
    assert.deepEqual(second.heard, first.heard);
  }
});
