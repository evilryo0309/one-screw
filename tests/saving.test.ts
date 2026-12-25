import assert from 'node:assert/strict';
import { test } from 'node:test';
import { type Entry, keep, kept, type Store } from '../src/page/saving.ts';

const EMPTY: Entry = { saved: [], sound: true };

/** What a browser keeps, or a browser that refuses to. */
function storeOf(text: string | null): Store & { text: string | null; key?: string } {
  return {
    text,
    getItem(key) {
      this.key = key;
      return this.text;
    },
    setItem(key, value) {
      this.key = key;
      this.text = value;
    },
  };
}
const refuses: Store = {
  getItem: () => {
    throw new Error('refused');
  },
  setItem: () => {
    throw new Error('full');
  },
};

test('what was kept comes back, under one key', () => {
  const store = storeOf(null);
  const entry: Entry = { saved: ['the second lift'], language: 'zh', sound: false };
  keep(store, entry);
  assert.equal(store.key, 'one-screw');
  assert.equal(store.text, '{"saved":["the second lift"],"language":"zh","sound":false}');
  assert.deepEqual(kept(store), entry);
});

test('the look that the player chose comes back, and nothing stands there until one is chosen', () => {
  const store = storeOf(null);
  keep(store, { ...EMPTY, look: 'night-lanterns' });
  assert.equal(store.text, '{"saved":[],"sound":true,"look":"night-lanterns"}');
  assert.deepEqual(kept(store), { ...EMPTY, look: 'night-lanterns' });
  assert.deepEqual(kept(storeOf('{"look":7}')), EMPTY);
});

test('a missing or a broken entry counts as empty', () => {
  for (const text of [null, '', '{', 'null', '7', '"zh"', '[]', '{"saved":7,"language":"fr","sound":"yes"}'])
    assert.deepEqual(kept(storeOf(text)), EMPTY, `${text}`);
});

test('an accident that the game does not know, or one twice, is left out', () => {
  const text = '{"saved":["the flood","the late boat",3,"the late boat"],"language":"en","sound":true}';
  assert.deepEqual(kept(storeOf(text)), { saved: ['the late boat'], language: 'en', sound: true });
});

test('a browser that keeps nothing does not stop the game', () => {
  assert.deepEqual(kept(refuses), EMPTY);
  keep(refuses, EMPTY);
  assert.deepEqual(kept(undefined), EMPTY);
  keep(undefined, EMPTY);
});
