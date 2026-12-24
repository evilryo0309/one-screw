import assert from 'node:assert/strict';
import { test } from 'node:test';
import { handAt, turned } from '../src/page/dial.ts';

test('the hand starts at the top and goes round clockwise once in 20 seconds', () => {
  assert.deepEqual([0, 5, 10, 15].map(handAt), [90, 0, -90, -180]);
});

test('a quarter turn clockwise winds time on by five seconds', () => {
  assert.equal(turned(3, 90, 0, 12.72), 8);
});

test('a quarter turn the other way takes time back', () => {
  assert.equal(turned(8, 0, 90, 12.72), 3);
});

test('a finger that passes the left side of the dial goes on without a jump', () => {
  assert.equal(turned(10, 170, -170, 12.72).toFixed(4), '8.8889');
});

test('time stops at the start and at the crash, however far the finger goes', () => {
  assert.equal(turned(1, 0, 90, 12.72), 0);
  assert.equal(turned(12, 90, 0, 12.72), 12.72);
});
