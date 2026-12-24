import assert from 'node:assert/strict';
import { test } from 'node:test';
import { eventOf } from '../src/page/keys.ts';

const press = (key: string, shiftKey = false, onButton = false) => eventOf({ key, shiftKey }, onButton);

test('the keys do what the plan says', () => {
  assert.deepEqual(press('ArrowLeft'), { is: 'nudge', seconds: -0.1 });
  assert.deepEqual(press('ArrowRight'), { is: 'nudge', seconds: 0.1 });
  assert.deepEqual(press('ArrowLeft', true), { is: 'nudge', seconds: -1 });
  assert.deepEqual(press('ArrowRight', true), { is: 'nudge', seconds: 1 });
  assert.deepEqual(press('Home'), { is: 'first' });
  assert.deepEqual(press('End'), { is: 'last' });
  assert.deepEqual(press(' '), { is: 'run' });
  assert.deepEqual(press('Backspace'), { is: 'take out' });
  assert.deepEqual(press('Escape'), { is: 'take out' });
});

test('up and down move the slider as well, as a slider does', () => {
  assert.deepEqual(press('ArrowDown'), { is: 'nudge', seconds: -0.1 });
  assert.deepEqual(press('ArrowUp'), { is: 'nudge', seconds: 0.1 });
  assert.deepEqual(press('PageDown'), { is: 'nudge', seconds: -1 });
  assert.deepEqual(press('PageUp'), { is: 'nudge', seconds: 1 });
});

test('Space on a button belongs to the button, and other keys belong to the browser', () => {
  assert.equal(press(' ', false, true), undefined);
  assert.deepEqual(press('ArrowLeft', false, true), { is: 'nudge', seconds: -0.1 });
  for (const key of ['Tab', 'Enter', 'a', 'F5']) assert.equal(press(key), undefined);
});
