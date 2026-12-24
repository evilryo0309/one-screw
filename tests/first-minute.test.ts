import assert from 'node:assert/strict';
import { test } from 'node:test';
import { near, Player, SCREW } from './player.ts';

test('the game opens running, 3.5 s before the crash, under its name', () => {
  const player = new Player();
  assert.deepEqual([player.state, player.line], ['opening', 'name']);
  near(player.seconds, 9.22);
  player.wait(1);
  near(player.seconds, 10.22, 0.1);
  assert.equal(player.now.holes, false);
  assert.deepEqual(player.now.marks, {});
});

test('it crashes, the hand goes back a second by itself, once, and it crashes again', () => {
  const player = new Player();
  const real = player.rest();
  assert.ok(real > 4 && real < 6, `at rest after ${real} s`);
  assert.equal(player.line, 'turn');
  near(player.seconds, 12.72);
  assert.deepEqual(player.now.marks, { crash: 12.72 });
  assert.deepEqual(player.now.end?.crash?.parts, ['tram', 'flour']);
  assert.equal(player.heard.filter((sound) => sound === 'crash').length, 2);
  const back = player.shown.slice(player.shown.findIndex(({ end }) => end)).map(({ seconds }) => seconds);
  near(Math.min(...back), 11.72, 0.06);
  player.wait(5);
  assert.equal(player.heard.filter((sound) => sound === 'crash').length, 2);
});

test('the crash stays in sight for a moment before the hand goes back', () => {
  const player = new Player();
  while (!player.now.end) player.wait(1 / 60);
  player.wait(0.5);
  near(player.seconds, 12.72);
  assert.equal(player.line, 'turn');
});

test('the dial turns the whole town back, and the holes show once the finger lifts', () => {
  const player = new Player();
  player.rest();
  const id = player.down(...player.onFace(3));
  player.move(id, ...player.onFace(1));
  assert.equal(player.state, 'turning');
  near(player.seconds, 10.72);
  assert.equal(player.now.holes, false);
  assert.equal(player.now.end, undefined);
  player.up(id);
  assert.deepEqual([player.state, player.line, player.now.holes], ['resting', 'pick', true]);
});

test('a part lights up under the finger, and the screw goes in when it lifts', () => {
  const player = new Player();
  player.rest();
  player.turnTo(6.5);
  const { x, y } = player.spot('bridge');
  const id = player.down(x, y);
  assert.deepEqual([player.state, player.now.lit], ['aiming', 'bridge']);
  assert.deepEqual(player.now.screw, { on: 'table' });
  player.up(id);
  assert.equal(player.state, 'driving');
  assert.deepEqual(player.now.screw, { on: 'part', part: 'bridge', turned: 0 });
  player.wait(0.25);
  const { screw } = player.now;
  assert.ok(screw.on === 'part' && screw.turned > 0.4 && screw.turned < 0.6);
  assert.equal(player.now.holes, false);
  player.wait(0.3);
  assert.equal(player.state, 'running');
  assert.deepEqual(player.now.screw, { on: 'part', part: 'bridge', turned: 1 });
  near(player.now.marks.screw ?? 0, 6.5);
});

test('the run ends by itself, everyone arrives, and the accident is saved', () => {
  const player = new Player();
  player.rest();
  player.turnTo(6.5).press('bridge');
  const real = player.rest();
  assert.ok(real > 5 && real < 12.5, `${real} s`);
  assert.equal(player.line, 'saved.bridge');
  assert.deepEqual(player.game.saved, ['the second lift']);
  assert.deepEqual(player.now.served, { tram: true, flour: true, boat: true });
  assert.deepEqual([player.now.end?.crash, player.now.end?.missing], [undefined, undefined]);
});

test('one tap on the town takes the screw back, and the hand returns to its moment', () => {
  const player = new Player();
  player.rest();
  player.turnTo(5).press('tram');
  player.rest();
  assert.equal(player.line, 'tram.tram');
  assert.equal(player.now.end?.missing, 'tram');
  player.press('mill');
  assert.equal(player.state, 'swinging');
  assert.deepEqual(player.now.screw, { on: 'table' });
  player.rest();
  near(player.seconds, 5);
  assert.deepEqual([player.now.holes, player.now.marks], [true, { crash: 12.72 }]);
  player.turnTo(6.5).press('bridge');
  player.rest();
  assert.equal(player.line, 'saved.bridge');
});

test('the screw can be carried from the table, and its tip does the picking', () => {
  const player = new Player();
  player.rest();
  player.turnTo(6.5);
  const id = player.down(SCREW.x, SCREW.y);
  assert.deepEqual(player.now.screw, { on: 'finger', x: SCREW.x, y: SCREW.y - 56 });
  const { x, y } = player.spot('bridge');
  player.move(id, x, y + 56);
  assert.equal(player.now.lit, 'bridge');
  player.up(id);
  assert.equal(player.state, 'driving');
});
