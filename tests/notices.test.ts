import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { noticesPage } from '../tools/notices-page.ts';

const read = (path: string): string => readFileSync(new URL(`../${path}`, import.meta.url), 'utf8');
const three = 'node_modules/three';

/** The copyright line of everything in the built page that others wrote, read from where npm put it. */
const OWNERS: Readonly<Record<string, string>> = {
  'three.js': `${three}/LICENSE`,
  meshoptimizer: 'node_modules/meshoptimizer/LICENSE.md',
  Vite: 'node_modules/vite/LICENSE.md',
};

for (const [name, file] of Object.entries(OWNERS))
  test(`the page brings the notice of ${name}`, () => {
    const [owner] = /^Copyright.*$/m.exec(read(file)) ?? [];
    assert.ok(owner);
    assert.ok(read('public/NOTICES.md').includes(`${name}: ${owner.trim()}`));
  });

test('the notices name the versions that the page is built with', () => {
  const notices = read('public/NOTICES.md');
  const versionOf = (folder: string): string => JSON.parse(read(`${folder}/package.json`)).version;
  const [, earcut] = /earcut version ([\d.]+)/.exec(read(`${three}/src/extras/lib/earcut.js`)) ?? [];
  const [, decoder] =
    /Built from meshoptimizer ([\d.]+)/.exec(read(`${three}/examples/jsm/libs/meshopt_decoder.module.js`)) ??
    [];
  for (const part of [
    `[three.js](https://threejs.org/) ${versionOf(three)} `,
    `[Vite](https://vite.dev/) ${versionOf('node_modules/vite')} `,
    `[Earcut](https://github.com/mapbox/earcut) ${earcut},`,
    `[meshoptimizer](https://github.com/zeux/meshoptimizer) ${decoder},`,
  ])
    assert.ok(notices.includes(part), part);
});

const source = read('public/NOTICES.md');
const page = noticesPage(source);
const shown = page.slice(page.indexOf('<main'), page.indexOf('</main>'));
const textOf = (html: string): string =>
  html
    .replace(/<[^>]+>/g, ' ')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&amp;/g, '&');
const wordsOf = (text: string): string[] => text.match(/[\p{L}\d]+/gu) ?? [];

test('the notices page says every word of NOTICES.md, in its order and nothing between', () => {
  // What only shapes the text is not a word of it: the address of a link and the kind of a block.
  const plain = source.replace(/\]\([^)]*\)/g, ']').replace(/^```\w+$/gm, '');
  assert.ok(wordsOf(plain).length > 2000);
  assert.deepEqual(wordsOf(textOf(shown)), wordsOf(plain));
});

test('the notices page shows no marks of Markdown', () => {
  assert.doesNotMatch(textOf(shown), /\]\(|```|^\s*#|\|/m);
  assert.equal(shown.match(/<tr>/g)?.length, 13, 'a head and 12 parts by others');
  assert.equal(shown.match(/<h2/g)?.length, 6);
});

test('the notices page keeps every link, and every licence text as it was written', () => {
  const wanted = [...source.matchAll(/\]\((https:[^)]*)\)/g)].map(([, href]) => href);
  assert.equal(wanted.length, 11);
  const links = [...shown.matchAll(/<a href="([^"]*)"/g)].map(([, href]) => href);
  for (const href of wanted) assert.ok(links.includes(href), href);
  const texts = [...source.matchAll(/^```text\n([\s\S]*?)^```/gm)].map(([, text = '']) => text.trim());
  assert.equal(texts.length, 5);
  for (const text of texts) assert.ok(textOf(shown).includes(text), text.slice(0, 40));
});

test('the notices page greets a player in Chinese and in English, and asks for no file', () => {
  assert.match(page, /<title>授權 Notices \| 一根螺絲 One Screw<\/title>/);
  const top = page.slice(page.indexOf('<body'), page.indexOf('<main'));
  assert.match(top, /lang="zh-Hant"[^>]*>[^<]*授權/);
  assert.match(top, /Notices/);
  assert.doesNotMatch(page, /<script|\bsrc=|@import|url\(|<link(?![^>]*href="data:,")/);
});
