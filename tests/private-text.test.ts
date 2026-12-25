import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { privateText } from '../tools/private-text.ts';

const bytes = (text: string, code: BufferEncoding = 'utf8'): Buffer => Buffer.from(text, code);

test('no tracked file holds a path of one computer or a line that a tool left behind', () => {
  const files = execFileSync('git', ['ls-files', '-z'], { encoding: 'utf8' }).split('\0').filter(Boolean);
  assert.ok(files.includes('package.json'));
  const found = files.flatMap((file) => privateText(readFileSync(file)).map((what) => `${file}: ${what}`));
  assert.deepEqual(found, []);
});

// Each example is in two pieces, so that this file passes the test above.
for (const [what, text] of [
  ['a folder of Windows', `open('C:${'/'}Users/somebody/tools/a.json')`],
  ['the same with backslashes', `C:${'\\'}Users\\somebody`],
  ['the same inside a string of code', `C:${'\\\\'}Users\\\\somebody`],
  ['the same as an address', `file:///C:${'/'}Users/somebody/a.png`],
  ['the same in a shell', `cd /c${'/'}Users/somebody/tools`],
  ['a folder of macOS', `"${'/'}Users/somebody/game"`],
  ['a folder of Linux', `PATH=${'/'}home/somebody/bin`],
  ['a co-author line', `Fix it\n\nCo-authored${'-'}by: A Helper <helper@example.com>`],
  ['a line of the tool that wrote it', `Generated ${'with'} [A Helper](https://example.com)`],
  ['the address of a session', `https://example.com/code/session${'_'}01AbCdEfGhIjKl`],
] as const)
  test(`the check finds ${what}`, () => {
    assert.equal(privateText(bytes(text)).length, 1);
    assert.equal(privateText(bytes(text, 'utf16le')).length, 1, 'also as a picture may hold it');
  });

test('the check leaves alone what only looks like it', () => {
  for (const text of [
    'https://example.com/users/somebody',
    'https://example.com/home/page.html',
    'src/home/page.ts',
    'the session_storage of a browser',
    'made in Blender 5.3',
  ])
    assert.deepEqual(privateText(bytes(text)), [], text);
});

test('the check finds a name by its hash, in any case and inside a path', () => {
  const names = new Set([createHash('sha256').update('red-barn').digest('hex')]);
  for (const text of ['red-barn', 'Red-Barn', 'see ../red-barn/x.md', 'the-red-barn-door'])
    assert.equal(privateText(bytes(text), names).length, 1, text);
  assert.deepEqual(privateText(bytes('a red barn, bored-barn, red-barns'), names), []);
});
