import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { posix } from 'node:path';
import { test } from 'node:test';

/** What each folder may import, besides itself. docs/PLAY.md, "Where the code goes". */
const MAY_IMPORT: Readonly<Record<string, readonly string[]>> = {
  'src/rules': [],
  'src/play': ['src/rules', 'town'],
  'src/tin': ['src/play/look.ts', 'src/rules/town.ts', 'town', 'models/light.json', 'three'],
  'src/white-paper': ['src/play/look.ts', 'src/rules/town.ts', 'town', 'three'],
  'src/night-lanterns': ['src/play/look.ts', 'src/rules/town.ts', 'town', 'three'],
  town: ['src/rules', 'node:fs'],
};
const OUTSIDE_WORLD =
  /\b(window|document|navigator|localStorage|globalThis|Date|performance|setTimeout|requestAnimationFrame)\b|Math\.random/;

const filesIn = (folder: string): string[] =>
  readdirSync(folder, { recursive: true, encoding: 'utf8' })
    .filter((name) => name.endsWith('.ts'))
    .map((name) => posix.join(folder, name.replaceAll('\\', '/')));

const withoutComments = (code: string): string => code.replace(/\/\*[\s\S]*?\*\/|\/\/.*/g, '');

function importsOf(file: string): string[] {
  const code = withoutComments(readFileSync(file, 'utf8'));
  return [...code.matchAll(/(?:from|import)\s*\(?\s*'([^']+)'/g)].map(([, path = '']) =>
    path.startsWith('.') ? posix.join(posix.dirname(file), path) : path,
  );
}

for (const [folder, allowed] of Object.entries(MAY_IMPORT))
  test(`${folder} imports only what it may`, () => {
    const files = filesIn(folder);
    assert.ok(files.length > 0);
    const wrong = files.flatMap((file) =>
      importsOf(file)
        .filter((path) => ![folder, ...allowed].some((ok) => path === ok || path.startsWith(`${ok}/`)))
        .map((path) => `${file} imports ${path}`),
    );
    assert.deepEqual(wrong, []);
  });

test('the rules and the play know nothing of the browser, the time or chance', () => {
  const wrong = ['src/rules', 'src/play', 'town']
    .flatMap(filesIn)
    .filter((file) => OUTSIDE_WORLD.test(withoutComments(readFileSync(file, 'utf8'))));
  assert.deepEqual(wrong, []);
});
