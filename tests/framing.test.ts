import assert from 'node:assert/strict';
import { test } from 'node:test';
import { HUB } from '../src/play/dial.ts';
import { frame, onTable } from '../src/tin/framing.ts';
import { type Laid, layTable, onDial, screwSpot } from '../src/tin/table.ts';
import type { View } from '../town/layout.ts';
import { layout } from '../town/layout.ts';
import { project } from '../town/tap.ts';

const { phone, sideways, desktop } = layout.views;
const open = (width: number, height: number): { view: View; laid: Laid } => {
  const { plan, view } = frame(layout.views, width, height);
  return { view, laid: layTable(layout, plan, view) };
};

test('a tall window, a phone on its side and a desktop each get their own view', () => {
  assert.equal(frame(layout.views, 390, 844).plan, phone);
  assert.equal(frame(layout.views, 390, 664).plan, phone);
  assert.equal(frame(layout.views, 844, 390).plan, sideways);
  assert.equal(frame(layout.views, 667, 375).plan, sideways);
  assert.equal(frame(layout.views, 1280, 800).plan, desktop);
  assert.equal(frame(layout.views, 1024, 500).plan, desktop);
});

test('the window it was drawn for keeps the angle of the plan', () => {
  assert.equal(frame(layout.views, 390, 844).view.fov.toFixed(6), '24.000000');
  assert.equal(frame(layout.views, 844, 390).view.fov.toFixed(6), '20.000000');
});

test('a wider window shows more table at the sides', () => {
  assert.equal(frame(layout.views, 1920, 800).view.fov.toFixed(6), '24.000000');
});

test('a narrower window steps back, so nothing is cut off at the sides', () => {
  // tan(12 degrees) times 1280/800 over 1024/800 is 0.265696, the tangent of 14.8795 degrees
  assert.equal(frame(layout.views, 1024, 800).view.fov.toFixed(3), '29.759');
});

test('a place on the table lies under the pixel that asked for it', () => {
  const [x, y] = project(phone, onTable(phone, 232, 740, -0.9));
  assert.deepEqual([x.toFixed(3), y.toFixed(3)], ['232.000', '740.000']);
});

const WINDOWS = [
  [390, 844],
  [390, 664],
  [360, 640],
  [844, 390],
  [667, 375],
  [1280, 800],
  [1920, 1080],
  [1024, 768],
] as const;

for (const [width, height] of WINDOWS)
  test(`at ${width} x ${height} the dial and the screw lie on the table, whole and clear of the words`, () => {
    const { view, laid } = open(width, height);
    const [x, y] = project(view, laid.dial.at);
    const rim = 1.15 * laid.dial.pixels;
    assert.ok(laid.dial.pixels * HUB * 2 >= 44, `the hub is ${laid.dial.pixels * HUB * 2} px wide`);
    const screw = screwSpot(view, laid);
    const free = height > width ? { left: 0, bottom: 64 } : { left: width - 234, bottom: 100 };
    for (const spot of [
      { x, y, size: rim * 0.93 },
      { ...screw, size: 44 },
    ]) {
      assert.ok(spot.x - spot.size >= 0 && spot.x + spot.size <= width, `${spot.x} and ${spot.size} across`);
      assert.ok(spot.y + spot.size <= height, `${spot.y} and ${spot.size} down`);
      assert.ok(spot.x + spot.size < free.left || spot.y - spot.size >= free.bottom, 'under the words');
    }
    assert.ok(Math.hypot(screw.x - x, screw.y - y) > 1.3 * laid.dial.pixels, 'a finger tells them apart');
  });

test('the second under a point of the dial goes round clockwise from the top', () => {
  for (const [width, height] of WINDOWS) {
    const { view, laid } = open(width, height);
    const face = layout.tray.z[0] + 0.27 * laid.dial.radius;
    const middle = project(view, [laid.dial.at[0], laid.dial.at[1], face]);
    const r = laid.dial.pixels * 0.8;
    const at = (dx: number, dy: number) => onDial(view, laid, middle[0] + dx * r, middle[1] + dy * r);
    const near = (got: number, want: number) =>
      assert.ok(Math.abs(((got - want + 30) % 20) - 10) < 0.8, `${got} is not ${want} at ${width}`);
    near(at(0, -1).second, 0);
    near(at(1, 0).second, 5);
    near(at(0, 1).second, 10);
    near(at(-1, 0).second, 15);
    assert.ok(at(0, 0).far < 0.01);
    assert.ok(at(1, 0).far > 0.7 && at(1, 0).far < 1);
  }
});
