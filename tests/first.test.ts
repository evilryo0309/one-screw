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

test('the player can tell the looks apart in both languages, and white paper is the one a visitor sees first', () => {
  const shown = looks
    .map((name) => ({ id: name, ...JSON.parse(readFileSync(`src/${name}/first.json`, 'utf8')) }))
    .filter(({ place }) => place !== undefined)
    .sort((a, b) => a.place - b.place);
  assert.deepEqual(
    shown.map(({ id, place, name }) => [place, id, name?.zh, name?.en]),
    [
      [1, 'white-paper', '白紙', 'White paper'],
      [2, 'night-lanterns', '夜燈', 'Night lanterns'],
    ],
  );
});

test('the tin toy asks for its town at once, because that file is most of what it waits for', () => {
  const { early } = JSON.parse(readFileSync('src/tin/first.json', 'utf8'));
  assert.deepEqual(early, ['assets/town.glb']);
});
