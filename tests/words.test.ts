import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { LINES, languageFor, languageIn, PART_NAMES, phrases, say } from '../src/play/words.ts';

const page = readFileSync(new URL('../docs/PLAY.md', import.meta.url), 'utf8');

/** The rows of the table under a heading, without the ticks round a key. */
const rowsUnder = (heading: string): string[][] =>
  (page.split(`${heading}\n`)[1]?.split(/\n##/)[0] ?? '')
    .split('\n')
    .filter((row) => row.startsWith('| ') && !row.startsWith('| -'))
    .slice(1)
    .map((row) =>
      row
        .split('|')
        .slice(1, -1)
        .map((cell) => cell.trim().replaceAll('`', '')),
    );

test('every line says what the page says, in both languages, and no line is left over', () => {
  const words = rowsUnder('## Words').map(([key, , zh, en]) => [key, { zh, en }]);
  const endings = rowsUnder('### Endings').map(([key, zh, en]) => [
    key,
    { zh: zh?.replace('{零件}', '{part}'), en },
  ]);
  assert.equal(words.length, 12);
  assert.equal(endings.length, 17);
  assert.deepEqual({ ...LINES }, Object.fromEntries([...words, ...endings]));
});

test('the parts are called what the page calls them', () => {
  const rows = rowsUnder('### Parts').map(([id, zh, en]) => [id, { zh, en }]);
  assert.equal(rows.length, 7);
  assert.deepEqual({ ...PART_NAMES }, Object.fromEntries(rows));
});

test('every ending that an accident can have has words, and all words are used', () => {
  const used = new Set(
    [1, 2, 3]
      .flatMap((n) =>
        rowsUnder(`### Accident ${n}, ${['', 'the second lift', 'the late boat', 'the low crate'][n]}`),
      )
      .map(([, , , line]) => line),
  );
  const endings = Object.keys(LINES).filter((key) => key.includes('.'));
  assert.deepEqual([...used].sort(), endings.sort());
});

test('a line about a bystander names it', () => {
  assert.equal(say({ key: 'same.never', part: 'mill' }, 'zh'), '跟風車沒關係');
  assert.equal(say({ key: 'same.never', part: 'flour' }, 'en'), 'The flour cart had nothing to do with it.');
  assert.equal(say({ key: 'turn' }, 'en'), 'Turn time back');
});

test('Chinese of any kind gets Chinese, and the rest gets English', () => {
  assert.deepEqual(['zh-TW', 'zh', 'ZH-Hans-CN', 'en-GB', 'ja', ''].map(languageFor), [
    'zh',
    'zh',
    'zh',
    'en',
    'en',
    'en',
  ]);
});

test('the address may name the language, as a site that hosts the game writes it', () => {
  assert.deepEqual(['zh-TW', 'zh', 'EN', 'en-US', 'english', 'ja', '', null].map(languageIn), [
    'zh',
    'zh',
    'en',
    'en',
    undefined,
    undefined,
    undefined,
    undefined,
  ]);
});

test('a line may break after a full stop or a Chinese comma, and nowhere else', () => {
  assert.deepEqual(phrases('Too late. The flour cart hit it.'), ['Too late. ', 'The flour cart hit it.']);
  assert.deepEqual(phrases('No crash, but no bread today.'), ['No crash, but no bread today.']);
  assert.deepEqual(phrases('橋不再升起，大家都到了'), ['橋不再升起，', '大家都到了']);
  assert.deepEqual(phrases('Next'), ['Next']);
});
