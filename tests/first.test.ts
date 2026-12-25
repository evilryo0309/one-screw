import assert from 'node:assert/strict';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';

const looks = readdirSync('src').filter((name) => name !== 'play' && existsSync(`src/${name}/look.ts`));

test('there is a look to test', () => assert.ok(looks.includes('tin')));

for (const name of looks)
  test(`${name} says in first.json how the page looks until its first picture`, () => {
    const { colour, ink, early = [] } = JSON.parse(readFileSync(`src/${name}/first.json`, 'utf8'));
    assert.match(colour, /^#[0-9a-f]{6}$/);
    assert.ok(ink === 'dark' || ink === 'light');
    for (const file of early) assert.ok(existsSync(`src/${name}/${file}`), `${file} is not there`);
  });
