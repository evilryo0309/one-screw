import assert from 'node:assert/strict';
import { test } from 'node:test';
import { nextOf } from '../src/play/game.ts';
import { restless } from '../src/play/shown.ts';
import { near, Player } from './player.ts';

const ready = (): Player => {
  const player = new Player();
  player.rest();
  return player;
};
const nudge = (player: Player, seconds: number): Player => player.do({ is: 'nudge', seconds });

test('keys play the whole first accident', () => {
  const player = new Player();
  nudge(player, -1);
  assert.equal(player.state, 'resting');
  player.do({ is: 'first' });
  assert.equal(player.seconds, 0);
  for (let i = 0; i < 6; i++) nudge(player, 1);
  for (let i = 0; i < 5; i++) nudge(player, 0.1);
  assert.equal(player.seconds, 6.5);
  player.do({ is: 'focus', part: 'bridge' });
  assert.equal(player.now.lit, 'bridge');
  player.do({ is: 'place', part: 'bridge' });
  assert.equal(player.state, 'driving');
  player.rest();
  assert.equal(player.line, 'saved.bridge');
  player.do({ is: 'take out' }).rest();
  assert.deepEqual([player.seconds, player.now.screw], [6.5, { on: 'table' }]);
});

test('a tenth of a second back and on again comes to the same place, and both ends hold', () => {
  const player = ready();
  for (let i = 0; i < 30; i++) nudge(player, -0.1);
  near(player.seconds, 9.72, 0.0001);
  for (let i = 0; i < 40; i++) nudge(player, 0.1);
  near(player.seconds, 12.72, 0.0001);
  for (let i = 0; i < 20; i++) nudge(player, -1);
  assert.equal(player.seconds, 0);
  player.do({ is: 'last' });
  near(player.seconds, 12.72, 0.0001);
});

test('a key press runs and stops the town', () => {
  const player = ready().turnTo(6).do({ is: 'run' });
  assert.equal(player.state, 'running');
  player.do({ is: 'run' });
  assert.equal(player.state, 'resting');
});

test('Enter on a part at the crash is too late as well', () => {
  const player = ready().do({ is: 'place', part: 'mill' });
  assert.deepEqual([player.state, player.line], ['swinging', 'late']);
});

test('taking the screw out does nothing while it lies on the table', () => {
  const player = ready().turnTo(6).do({ is: 'take out' });
  assert.deepEqual([player.state, player.now.holes], ['resting', true]);
});

test('a newcomer who fails is told once how to take the screw back', () => {
  const player = ready().turnTo(5).press('tram');
  player.rest();
  assert.equal(player.line, 'tram.tram');
  player.wait(4.1);
  assert.equal(player.line, 'take');
  player.press('mill').rest();
  assert.equal(player.line, undefined, 'the player has put a screw in before');
  player.press('tram').rest();
  player.wait(5);
  assert.equal(player.line, 'tram.tram');
});

test('a saved run is not told how to take the screw back', () => {
  const player = ready().turnTo(6.5).press('bridge');
  player.rest();
  assert.equal(player.wait(6).line, 'saved.bridge');
});

test('no newcomer line comes back once an accident is saved', () => {
  const player = new Player({ saved: ['the second lift'] });
  assert.deepEqual([player.game.accident, player.line], [1, undefined]);
  player.rest();
  assert.equal(player.line, undefined);
  assert.equal(player.heard.filter((sound) => sound === 'crash').length, 1, 'and the hand does not swing');
  player.turnTo(8);
  assert.equal(player.line, undefined);
});

test('the late line still comes for everyone', () => {
  const player = new Player({ saved: ['the second lift'] });
  player.rest();
  assert.equal(player.press('crane').line, 'late');
});

test('the next accident is the first that is not saved, and only a save offers it', () => {
  const player = new Player({ saved: ['the late boat'] });
  player.rest();
  assert.equal(nextOf(player.game), undefined);
  player.turnTo(5).press('tram').rest();
  assert.equal(nextOf(player.game), undefined);
  player.press('mill').rest();
  player.turnTo(6.5).press('bridge').rest();
  assert.equal(nextOf(player.game), 2);
  player.do({ is: 'choose', accident: 2 });
  assert.deepEqual([player.game.accident, player.state, player.now.screw], [2, 'opening', { on: 'table' }]);
  near(player.seconds, 7.32 - 3.5);
});

test('every accident is won, and the last one says so', () => {
  const player = ready().turnTo(6.5).press('bridge');
  player.rest();
  player.do({ is: 'choose', accident: 1 }).rest();
  player.turnTo(5).press('flour').rest();
  assert.equal(player.line, 'saved.flour');
  player.do({ is: 'choose', accident: 2 }).rest();
  player.turnTo(2.5).press('signal').rest();
  assert.equal(player.line, 'saved.signal');
  assert.equal(nextOf(player.game), undefined);
  assert.equal(player.wait(3.1).line, 'all');
  assert.deepEqual(player.game.saved, ['the second lift', 'the late boat', 'the low crate']);
  player.press('mill').rest();
  player.press('signal').rest();
  assert.equal(player.wait(4).line, 'saved.signal', 'the last save is told once');
});

test('with everything saved the game opens at the first accident', () => {
  assert.equal(new Player({ saved: ['the second lift', 'the late boat', 'the low crate'] }).game.accident, 0);
});

test('choosing an accident again starts it again, from any state', () => {
  const player = ready().turnTo(6.5).press('bridge').do({ is: 'choose', accident: 0 });
  assert.deepEqual([player.state, player.now.screw, player.now.marks], ['opening', { on: 'table' }, {}]);
});

test('with reduced motion the game opens at the crash and nothing moves by itself but a run', () => {
  const player = new Player({ calm: true });
  assert.deepEqual([player.state, player.line], ['resting', 'turn']);
  near(player.seconds, 12.72);
  assert.deepEqual(player.now.marks, { crash: 12.72 });
  assert.equal(player.now.end?.age, 1.5);
  const before = JSON.stringify(player.now);
  assert.equal(JSON.stringify(player.wait(3).now), before);
  player.press('tram');
  assert.deepEqual([player.state, player.line, player.seconds], ['resting', 'late', 12.72]);
  player.turnTo(6.5).press('bridge');
  assert.equal(player.state, 'running');
  assert.deepEqual(player.now.screw, { on: 'part', part: 'bridge', turned: 1 });
  player.rest();
  player.press('mill');
  assert.deepEqual([player.state, player.seconds, player.now.screw], ['resting', 6.5, { on: 'table' }]);
});

test('reduced motion can be switched on at any moment', () => {
  const calm = { is: 'calm', calm: true } as const;
  const opening = new Player().wait(1).do(calm);
  assert.deepEqual([opening.state, opening.seconds], ['resting', 12.72]);
  const swinging = ready().press('tram').do(calm);
  assert.deepEqual([swinging.state, swinging.seconds], ['resting', 12.72]);
  const driving = ready().turnTo(6.5).press('bridge').do(calm);
  assert.deepEqual(
    [driving.state, driving.now.screw],
    ['running', { on: 'part', part: 'bridge', turned: 1 }],
  );
  const out = driving.wait(1);
  out.press('bridge');
  assert.deepEqual([out.state, out.seconds], ['resting', 6.5]);
});

test('three bells ring as each job is done, and an ending rings them together', () => {
  const player = new Player().do({ is: 'choose', accident: 2 });
  player.rest();
  player.turnTo(2.5).press('signal');
  player.rest();
  const bells = player.heard.filter((sound) => ['station', 'bakery', 'light', 'end'].includes(sound));
  assert.deepEqual(bells, ['bakery', 'light', 'station', 'end']);
});

test('the dial ticks each half second, lower on the way back, and rings no bells', () => {
  const player = ready();
  const from = player.heard.length;
  player.turnTo(10.72);
  player.turnTo(12.7);
  const heard = player.heard.slice(from);
  assert.deepEqual(
    [heard.filter((s) => s === 'tock').length, heard.filter((s) => s === 'tick').length],
    [4, 4],
  );
  assert.deepEqual(
    heard.filter((s) => ['station', 'bakery', 'light', 'crash', 'end', 'past'].includes(s)),
    [],
  );
});

test('time only has to pass while something moves or a line is still to come', () => {
  const player = ready();
  assert.equal(restless(player.game), true, 'the ring still jumps');
  player.wait(4.1);
  assert.equal(restless(player.game), false);
  player.turnTo(6.5);
  assert.equal(restless(player.game), false);
  player.press('bridge');
  assert.equal(restless(player.game), true);
  player.rest();
  assert.equal(restless(player.game), true, 'a hint may follow');
});
