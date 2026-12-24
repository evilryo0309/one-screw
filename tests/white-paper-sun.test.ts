import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Matrix4, PerspectiveCamera, Vector3, Vector4 } from 'three';
import type { Colour } from '../src/white-paper/papers.ts';
import { lightMap, pageMap } from '../src/white-paper/shadow-map.ts';
import { type FanPlan, handAt, screwTip, secondAt, sunlight, towardSun } from '../src/white-paper/sun.ts';

/** Opens downwards on an upright phone, where right on the screen is +y in the layout. */
const fan: FanPlan = { right: 90, start: -13, sweep: 154 };
const near = (a: number, b: number, by = 1e-6) => assert.ok(Math.abs(a - b) < by, `${a} is not ${b}`);
const every = (count: number, last: number) =>
  Array.from({ length: count + 1 }, (_, i) => (i / count) * last);

test('the hand starts at the right end of the fan and comes to its left end after 20 s', () => {
  near(handAt(fan, 0), -13);
  near(handAt(fan, 10), -90);
  near(handAt(fan, 20), -167);
});

test('the second under a point of the fan is the one that brings the hand there', () => {
  near(secondAt(fan, -13), 0);
  near(secondAt(fan, -90), 10);
  near(secondAt(fan, -167), 20);
});

test('behind the pin the seconds run on past both ends, and meet two whole rounds of the play code apart', () => {
  near(secondAt(fan, -13 + 102.9), -10, 0.02);
  near(secondAt(fan, -13 + 103.1), 30, 0.02);
  near(secondAt(fan, -13 + 51.5), -5);
  near(secondAt(fan, -167 - 51.5), 25);
});

test('the shadow of the leaning screw lies along the hand at every second', () => {
  for (const seconds of every(40, 20)) {
    const sun = towardSun(fan, seconds);
    const tip = screwTip(fan);
    const far = tip.z / sun.z;
    const [x, y] = [tip.x - sun.x * far, tip.y - sun.y * far];
    const hand = (Math.atan2(y, x) * 180) / Math.PI - fan.right;
    near(((hand - handAt(fan, seconds) + 540) % 360) - 180, 0, 1e-6);
  }
});

test('the sun stands 27 degrees high and never comes to the side of the viewer', () => {
  for (const seconds of every(40, 20)) {
    const sun = towardSun(fan, seconds);
    near(sun.length(), 1);
    near(sun.z, 0.4539905);
    // the phone looks along -x, so the viewer is on the +x side
    assert.ok(sun.x < 0, `at ${seconds} s the sun shines from the viewer`);
  }
});

test('the light turns from fresh to golden with the seconds, and never gets darker or brighter to the eye', () => {
  const eye = ([red, green, blue]: Colour) => 0.2126 * red + 0.7152 * green + 0.0722 * blue;
  const golden = every(20, 20).map((seconds) => sunlight(seconds)[0] / sunlight(seconds)[2]);
  assert.deepEqual(
    golden,
    [...golden].sort((a, b) => a - b),
  );
  near(golden.at(0) ?? 0, 1.2, 0.1);
  near(golden.at(-1) ?? 0, 1.7, 0.1);
  for (const seconds of every(20, 20)) near(eye(sunlight(seconds)), 1.3, 0.03);
});

const camera = new PerspectiveCamera(8, 390 / 844, 60, 180);
camera.up.set(0, 0, 1);
camera.position.set(68.672, -0.05, 96.501);
camera.lookAt(1.101, -0.05, 0);
camera.updateMatrixWorld();
const onScreen = new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);

const seen = (matrix: Matrix4, at: Vector3) => {
  const { x, y, z, w } = new Vector4(at.x, at.y, at.z, 1).applyMatrix4(matrix);
  return new Vector3(x / w, y / w, z / w);
};
const suns = every(8, 20).map((seconds) => towardSun(fan, seconds));

test('in a map on the page, a place on the page keeps its place on the screen, whatever the sun does', () => {
  for (const sun of suns)
    for (const [x, y] of [
      [0, 0],
      [-6, 3],
      [5, -2.5],
    ] as const) {
      const at = new Vector3(x, y, 0);
      const [map, screen] = [seen(pageMap(onScreen, sun, [1, 1]).matrix, at), seen(onScreen, at)];
      near(map.x, screen.x);
      near(map.y, screen.y);
    }
});

test('a map on the page can be wider than the screen', () => {
  const at = new Vector3(5, -2.5, 0);
  const [wide, screen] = [
    seen(pageMap(onScreen, suns[2] as Vector3, [1.5, 1.25]).matrix, at),
    seen(onScreen, at),
  ];
  near(wide.x, screen.x / 1.5);
  near(wide.y, screen.y / 1.25);
});

for (const [name, mapOf] of [
  ['on the page', (sun: Vector3) => pageMap(onScreen, sun, [1.5, 1.25])],
  ['turning with the sun', (sun: Vector3) => lightMap(sun, [-7, 6, -4, 4])],
] as const) {
  test(`in a map ${name}, all that is on one ray is in one place, and the nearest to the sun is in front`, () => {
    for (const sun of suns) {
      const { matrix } = mapOf(sun);
      const foot = new Vector3(1, 0.5, -0.35);
      const [low, high] = [0.4, 3].map((up) => foot.clone().addScaledVector(sun, up / sun.z));
      const [a, b, c] = [foot, low as Vector3, high as Vector3].map((at) => seen(matrix, at));
      if (!a || !b || !c) throw new Error('three places');
      near(a.x, c.x, 1e-6);
      near(a.y, c.y, 1e-6);
      assert.ok(-1 < c.z && c.z < b.z && b.z < a.z && a.z < 1, `${c.z} ${b.z} ${a.z}`);
    }
  });

  test(`in a map ${name}, a metre up along a ray brings a place nearer by a known amount`, () => {
    for (const sun of suns) {
      const { matrix, rise } = mapOf(sun);
      const foot = new Vector3(1, 0.5, -0.35);
      const high = foot.clone().addScaledVector(sun, 1 / sun.z);
      near((seen(matrix, high).z - seen(matrix, foot).z) / 2, rise, 1e-3);
    }
  });

  test(`in a map ${name}, a blocker 1 m up softens the edge by the width of the sun`, () => {
    for (const sun of suns) {
      const { matrix, along, across } = mapOf(sun);
      const flat = Math.hypot(sun.x, sun.y);
      // half of 0.9 degrees, seen from 1 m up under a sun 27 degrees high
      const half = (0.45 * Math.PI) / 180;
      const place = (x: number, y: number) => seen(matrix, new Vector3(x, y, 0)).multiplyScalar(0.5);
      const middle = place(0, 0);
      const [ux, uy] = [sun.x / flat, sun.y / flat];
      const far = half / 0.4539905 ** 2;
      const wide = half / 0.4539905;
      const [a, b] = [place(ux * far, uy * far).sub(middle), place(-uy * wide, ux * wide).sub(middle)];
      near(a.distanceTo(along), 0, 2e-5);
      near(b.distanceTo(across), 0, 2e-5);
    }
  });
}

test('a map that turns with the sun holds the whole town from the ground to the sails', () => {
  for (const sun of suns) {
    const { matrix } = lightMap(sun, [-7, 6, -4, 4]);
    for (const x of [-7, 6])
      for (const y of [-4, 4])
        for (const z of [-0.5, 3.8]) {
          const at = seen(matrix, new Vector3(x, y, z));
          for (const value of [at.x, at.y, at.z]) assert.ok(Math.abs(value) <= 1.000001, `${value}`);
        }
  }
});
