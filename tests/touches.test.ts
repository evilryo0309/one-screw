import assert from 'node:assert/strict';
import { test } from 'node:test';
import { DIAL, near, Player, SCREW } from './player.ts';

/** A player who has seen the first crash. */
const ready = (): Player => {
  const player = new Player();
  player.rest();
  return player;
};
const nowhere = [20, 700] as const;

test('a touch on the dial during the opening turns time from where it is', () => {
  const player = new Player().wait(1);
  const id = player.down(...player.onFace(3));
  assert.equal(player.state, 'turning');
  player.move(id, ...player.onFace(2)).up(id);
  near(player.seconds, 9.22, 0.1);
  assert.deepEqual(player.now.marks, {}, 'nobody has seen the crash yet');
});

test('any other touch during the opening goes to the crash', () => {
  const player = new Player().wait(1);
  player.tap(...nowhere);
  assert.deepEqual([player.state, player.seconds, player.line], ['resting', 12.72, 'turn']);
});

test('a straight drag through the middle of the dial never turns time by more than half a second at once', () => {
  const player = ready();
  const id = player.down(DIAL.x - 80, DIAL.y - 4);
  let before = player.seconds;
  for (let x = -80; x <= 80; x += 4) {
    player.move(id, DIAL.x + x, DIAL.y - 4);
    assert.ok(Math.abs(player.seconds - before) <= 0.5, `${player.seconds - before} s at ${x}`);
    before = player.seconds;
  }
});

test('time stops hard at both ends, and comes back at once', () => {
  const player = ready();
  const id = player.down(...player.onFace(3));
  for (let s = 3; s > -12; s -= 0.5) player.move(id, ...player.onFace(s));
  assert.equal(player.seconds, 0);
  player.move(id, ...player.onFace(-11)).up(id);
  near(player.seconds, 0.5);
});

test('a tap on the hub runs the town and stops it, and at the last moment starts it again from 0', () => {
  const player = ready().hub();
  assert.equal(player.state, 'running');
  player.wait(1);
  near(player.seconds, 1, 0.1);
  player.hub();
  assert.equal(player.state, 'resting');
  player.hub().wait(1).hub();
  near(player.seconds, 2, 0.15);
});

test('a finger that slides out of the hub turns the dial', () => {
  const player = ready();
  const id = player.down(DIAL.x, DIAL.y);
  player.move(id, ...player.onFace(5));
  assert.equal(player.state, 'turning');
  near(player.seconds, 12.72);
  player.move(id, ...player.onFace(4)).up(id);
  near(player.seconds, 11.72);
});

test('sliding changes the lit part, and sliding off puts nothing in', () => {
  const player = ready().turnTo(6.5);
  const [mill, bakeryCart] = [player.spot('mill'), player.spot('flour')];
  const id = player.down(mill.x, mill.y);
  assert.equal(player.now.lit, 'mill');
  player.move(id, bakeryCart.x, bakeryCart.y);
  assert.equal(player.now.lit, 'flour');
  player.move(id, ...nowhere);
  assert.equal(player.now.lit, undefined);
  player.up(id);
  assert.deepEqual([player.state, player.now.screw, player.now.holes], ['resting', { on: 'table' }, true]);
});

test('a mouse carries the screw at its pointer', () => {
  const player = ready().turnTo(6.5);
  const id = player.down(SCREW.x, SCREW.y, true);
  const { x, y } = player.spot('bridge');
  player.move(id, x, y, true);
  assert.deepEqual(player.now.screw, { on: 'finger', x, y });
  player.up(id);
  assert.equal(player.state, 'driving');
});

test('a screw that has not left its place goes into nothing, also when a part stands right above it', () => {
  const player = ready().turnTo(6.5);
  const { x, y } = player.spot('tram');
  const home = { x, y: y + 56, reach: 44 };
  const { places } = player.look;
  player.look.places = () => ({ ...places(), screw: home });
  player.tap(home.x + 12, home.y);
  assert.deepEqual([player.state, player.now.screw, player.line], ['resting', { on: 'table' }, 'use']);

  const back = player.down(home.x, home.y);
  player.move(back, home.x + 90, home.y).move(back, home.x, home.y);
  assert.equal(player.now.lit, undefined);
  player.up(back);
  assert.equal(player.state, 'resting');

  const away = player.down(home.x, home.y);
  player.move(away, home.x + 20, home.y);
  assert.equal(player.now.lit, 'tram');
  player.up(away);
  assert.equal(player.state, 'driving');
});

test('at the crash it is too late: the hand shows the way back, and nothing goes in', () => {
  for (const touch of ['part', 'screw'] as const) {
    const player = ready();
    if (touch === 'part') player.press('tram');
    else player.tap(SCREW.x, SCREW.y);
    assert.deepEqual([player.state, player.line], ['swinging', 'late'], touch);
    assert.equal(player.heard.at(-1), 'tink');
    player.rest();
    near(player.seconds, 12.72);
    assert.deepEqual([player.line, player.now.screw], ['late', { on: 'table' }]);
    player.turnTo(12);
    assert.equal(player.line, 'pick');
  }
});

test('the dial takes over while the hand shows the way', () => {
  const player = ready().press('tram').wait(0.2);
  const id = player.down(...player.onFace(3));
  assert.equal(player.state, 'turning');
  player.move(id, ...player.onFace(1)).up(id);
  assert.ok(player.seconds < 10.8);
});

test('a tap beside everything does nothing at the crash', () => {
  const player = ready().tap(...nowhere);
  assert.deepEqual([player.state, player.line], ['resting', 'turn']);
});

test('while the own run plays a tap on the town does nothing, and a tap on the screw takes it out', () => {
  const player = ready().turnTo(6.5).press('bridge').wait(1.5);
  player.press('mill');
  assert.equal(player.state, 'running');
  player.press('bridge');
  assert.equal(player.state, 'swinging');
  player.rest();
  near(player.seconds, 6.5);
});

test('while the screw goes in or out nothing else can be done', () => {
  const player = ready().turnTo(6.5).press('bridge');
  player
    .tap(...player.onFace(3))
    .press('mill')
    .hub();
  player.do({ is: 'nudge', seconds: -1 }).do({ is: 'take out' }).do({ is: 'run' });
  assert.equal(player.state, 'driving');
  player.rest();
  player
    .press('mill')
    .tap(...player.onFace(3))
    .do({ is: 'nudge', seconds: -1 });
  assert.equal(player.state, 'swinging');
});

test('turning back past the moment of the screw takes it out on the way', () => {
  const player = ready().turnTo(6.5).press('bridge');
  player.rest();
  const id = player.down(...player.onFace(3));
  for (let s = 0; s <= 12.6; s += 0.5) player.move(id, ...player.onFace(3 - s));
  near(player.seconds, 6.6, 0.3);
  assert.equal(player.now.screw.on, 'part');
  player.move(id, ...player.onFace(3 - 13.5));
  assert.deepEqual(
    [player.state, player.now.screw, player.heard.at(-1)],
    ['turning', { on: 'table' }, 'out'],
  );
  player.up(id);
  assert.equal(player.now.holes, true);
});

test('a second finger does nothing until the first has lifted', () => {
  const player = ready();
  const first = player.down(...player.onFace(3));
  const second = player.down(...player.onFace(8));
  player.move(second, ...player.onFace(2)).up(second);
  assert.deepEqual([player.state, player.seconds], ['turning', 12.72]);
  player.move(first, ...player.onFace(2));
  near(player.seconds, 11.72);
});

test('a touch that the phone breaks off counts as lifted on nothing', () => {
  const player = ready().turnTo(6.5);
  const { x, y } = player.spot('bridge');
  const id = player.down(x, y);
  player.do({ is: 'broken', id });
  assert.deepEqual([player.state, player.now.screw], ['resting', { on: 'table' }]);
});

test('a finger that slides off the town takes no screw out', () => {
  const player = ready().turnTo(5).press('tram');
  player.rest();
  const id = player.down(200, 300);
  player.move(id, 200, 340).move(id, 200, 300).up(id);
  assert.equal(player.state, 'resting');
  assert.equal(player.now.screw.on, 'part');
});

test('a run played again from 0 lets the screw go in at its moment', () => {
  const player = ready().turnTo(6.5).press('bridge');
  player.rest();
  player.hub().wait(1);
  assert.deepEqual([player.state, player.now.screw], ['running', { on: 'table' }]);
  near(player.now.marks.screw ?? 0, 6.5);
  const heard = player.heard.length;
  player.rest();
  assert.equal(player.line, 'saved.bridge');
  assert.equal(player.heard.slice(heard).filter((sound) => sound === 'drive').length, 1);
});

test('a run played again and stopped before its screw is the accident left alone', () => {
  const player = ready().turnTo(6.5).press('bridge');
  player.rest();
  player.hub().wait(1).hub();
  assert.deepEqual([player.now.holes, player.now.marks], [true, { crash: 12.72 }]);
  player.do({ is: 'last' });
  near(player.seconds, 12.72);
});

test('the red mark goes out when the old crash is passed safely, and a new crash gets its own', () => {
  const player = ready().turnTo(6.5).press('bridge').wait(1);
  assert.deepEqual(player.now.marks, { crash: 12.72, screw: 6.5 });
  player.rest();
  assert.deepEqual(player.now.marks, { screw: 6.5 });
  assert.equal(player.heard.filter((sound) => sound === 'past').length, 1);
  const early = ready().turnTo(1).press('bridge').wait(0.8);
  assert.deepEqual(early.now.marks, { crash: 12.72, screw: 1 });
  early.rest();
  assert.deepEqual([early.line, early.now.marks], ['bridge.crash', { crash: 2.92, screw: 1 }]);
});

test('a nearly flat bridge takes the screw at the moment when it is flat', () => {
  const player = ready().turnTo(5.92).press('bridge');
  near(player.now.marks.screw ?? 0, 6);
  player.rest();
  assert.equal(player.line, 'saved.bridge');
});

test('a mouse lights a part by standing on it, and leaves it dark when the screw could not go in', () => {
  const player = ready();
  const over = () => {
    const { x, y } = player.spot('mill');
    player.do({ is: 'hover', x, y, places: player.look.places() });
  };
  over();
  assert.equal(player.now.lit, undefined);
  player.turnTo(6);
  over();
  assert.equal(player.now.lit, 'mill');
  player.do({ is: 'away' });
  assert.equal(player.now.lit, undefined);
});
