import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const tool = fileURLToPath(new URL('../tools/check-camera.ts', import.meta.url));

/** What the tool says about a file of proposed cameras. */
function check(proposal: unknown): { status: number | null; said: string } {
  const folder = mkdtempSync(join(tmpdir(), 'one-screw-camera-'));
  try {
    const file = join(folder, 'views.json');
    writeFileSync(file, JSON.stringify(proposal));
    const { status, stdout, stderr } = spawnSync(process.execPath, [tool, file], {
      encoding: 'utf8',
      windowsHide: true,
      timeout: 60_000,
    });
    return { status, said: stdout + stderr };
  } finally {
    rmSync(folder, { recursive: true });
  }
}

test('a camera that shows it all holds, and a look only has to say what it changes', () => {
  const { status, said } = check({ phone: { at: [28.6, -3.9, 32.8] } });
  assert.equal(status, 0, said);
  assert.match(said, /^phone 390 x 844: holds$/m);
  assert.doesNotMatch(said, /FAILS/);
});

test('a low camera from the mill side is turned down, and the lines say what it hides', () => {
  const { status, said } = check({ phone: { at: [-30, 0, 14], lookAt: [0, 0, 0] } });
  assert.equal(status, 1);
  assert.match(said, /^phone 390 x 844: does not hold$/m);
  assert.match(said, /FAILS +the low crate +flour +\d+% open/);
});

test('a view of a new shape has to bring its own screen', () => {
  const { status, said } = check({ tablet: { at: [28.5, -3.87, 32.71] } });
  assert.equal(status, 2);
  assert.match(said, /tablet has no screen, lookAt, fov, town/);
});

test('a camera down in the street, with half the town behind it, is turned down too', () => {
  const { status, said } = check({ phone: { at: [3, -0.8, 0.5], lookAt: [-6, -0.8, 0.5], fov: 60 } });
  assert.equal(status, 1);
  assert.match(said, /FAILS leaves its part of the screen: ground, .*boat house/);
});
