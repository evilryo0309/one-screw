import assert from 'node:assert/strict';
import { test } from 'node:test';
import { handAt } from '../src/tin/table.ts';

test('the hand starts at the top and goes round clockwise once in 20 seconds', () => {
  assert.deepEqual([0, 5, 10, 15].map(handAt), [90, 0, -90, -180]);
});
