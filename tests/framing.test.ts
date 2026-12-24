import assert from 'node:assert/strict';
import { test } from 'node:test';
import { frame, onTable } from '../src/page/framing.ts';
import { layout } from '../town/layout.ts';
import { project } from '../town/tap.ts';

const { phone, desktop } = layout.views;

test('a tall window gets the phone view and a wide one the desktop view', () => {
  assert.equal(frame(layout.views, 390, 844).view, phone);
  assert.equal(frame(layout.views, 1280, 800).view, desktop);
});

test('the window it was drawn for keeps the angle of the plan', () => {
  assert.equal(frame(layout.views, 390, 844).fov.toFixed(6), '24.000000');
});

test('a wider window shows more table at the sides', () => {
  assert.equal(frame(layout.views, 1920, 800).fov.toFixed(6), '24.000000');
});

test('a narrower window steps back, so nothing is cut off at the sides', () => {
  // tan(12 degrees) times 1280/800 over 1024/800 is 0.265696, the tangent of 14.8795 degrees
  assert.equal(frame(layout.views, 1024, 800).fov.toFixed(3), '29.759');
});

test('a place on the table lies under the pixel that asked for it', () => {
  const [x, y] = project(phone, onTable(phone, 232, 740, -0.9));
  assert.deepEqual([x.toFixed(3), y.toFixed(3)], ['232.000', '740.000']);
});
