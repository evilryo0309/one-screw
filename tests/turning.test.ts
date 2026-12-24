import assert from 'node:assert/strict';
import { test } from 'node:test';
import { HUB, turned } from '../src/play/dial.ts';

const at = (second: number, far = 0.8) => ({ second, far });

test('the hand follows how far the finger goes round, not where it is', () => {
  assert.equal(turned(at(3), at(5)), 2);
  assert.equal(turned(at(15), at(14.5)), -0.5);
});

test('a finger that passes the top of the dial goes on without a jump', () => {
  assert.equal(turned(at(19.5), at(0.5)), 1);
  assert.equal(turned(at(0.5), at(19)), -1.5);
});

test('inside the middle nothing counts, and outside it starts anew', () => {
  assert.equal(turned(at(3), at(5, HUB - 0.01)), 0);
  assert.equal(turned(at(3, HUB - 0.01), at(8)), 0);
});

test('a finger so fast that it jumps over the middle does not turn time', () => {
  assert.equal(turned(at(0), at(10)), 0);
  assert.equal(turned(at(0), at(9)), 0);
});

test('a finger that goes round in big steps still turns time', () => {
  assert.equal(turned(at(0), at(4)), 4);
});
