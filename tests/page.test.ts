import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

const page = readFileSync(new URL('../index.html', import.meta.url), 'utf8');

test('the description is one tag on one line, so that a site that hosts the game finds it and adds no second one', () => {
  const tags = page.match(/<meta name="description"[^>\n]*>/g) ?? [];
  assert.equal(tags.length, 1);
  assert.equal(page.match(/name="description"/g)?.length, 1);
  assert.doesNotMatch(tags[0] ?? '', /tin/i, 'a visitor sees a paper town first');
});

test('the page has a link to the licences of the code by others', () => {
  assert.match(page, /<a id="notices" href="\.\/notices\.html"/);
});
