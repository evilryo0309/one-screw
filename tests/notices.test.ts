import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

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
