import assert from 'node:assert/strict';
import { test } from 'node:test';
import { type Matrix4, Vector3 } from 'three';
import { filmOf } from '../src/play/film.ts';
import type { Shown } from '../src/play/look.ts';
import { PARTS } from '../src/rules/answers.ts';
import { frameFor, holesOn, spotsIn } from '../src/white-paper/framing.ts';
import { HEAD, screwPlace } from '../src/white-paper/screw.ts';
import { accidents } from '../town/accidents.ts';
import { layout } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';
import { project } from '../town/tap.ts';

const WINDOWS = [
  [390, 844],
  [390, 664],
  [360, 640],
  [820, 1180],
  [844, 390],
  [1280, 800],
] as const;
const [accident] = accidents;
if (!accident) throw new Error('no accident');
const state = filmOf(accident).states[300];
if (!state) throw new Error('no state');
const moment = momentOf(layout, accident, state);
const shown = (screw: Shown['screw']): Shown => ({
  moment,
  seconds: 6,
  marks: {},
  screw,
  holes: true,
  strains: [],
  served: { tram: false, flour: false, boat: false },
  calm: false,
});
/** Every second of every accident. */
const films = accidents.flatMap((accident) => {
  const { states } = filmOf(accident);
  const { ticksPerSecond } = layout.clock;
  return states
    .filter((_, tick) => tick % ticksPerSecond === 0)
    .map((state, seconds) => ({
      ...shown({ on: 'table' }),
      moment: momentOf(layout, accident, state),
      seconds,
    }));
});
const TIP = new Vector3(0, 0, 0);
const TOP = new Vector3(0, 0, HEAD.top);

for (const [width, height] of WINDOWS) {
  const frame = frameFor(layout, width, height);
  const seen = (place: Matrix4, at: Vector3) => {
    const { x, y, z } = at.clone().applyMatrix4(place);
    return project(frame.view, [x, y, z]);
  };
  const wide = (place: Matrix4) => {
    const [ax, ay] = seen(place, new Vector3(-HEAD.radius, 0, HEAD.top));
    const [bx, by] = seen(place, new Vector3(HEAD.radius, 0, HEAD.top));
    const [cx, cy] = seen(place, new Vector3(0, -HEAD.radius, HEAD.top));
    const [dx, dy] = seen(place, new Vector3(0, HEAD.radius, HEAD.top));
    return Math.max(Math.hypot(ax - bx, ay - by), Math.hypot(cx - dx, cy - dy));
  };
  const name = `${width} x ${height}`;

  test(`${name}: on the table the screw stands in the fan, with its head where a finger looks for it`, () => {
    const { place } = screwPlace(layout, frame, shown({ on: 'table' }));
    const { screw } = spotsIn(layout, frame, moment);
    const [x, y] = seen(place, TOP);
    assert.ok(Math.hypot(x - screw.x, y - screw.y) < 12, `${x}, ${y} is not ${screw.x}, ${screw.y}`);
  });

  test(`${name}: a carried screw has its tip where the page says, and its head above`, () => {
    for (const [x, y] of [
      [width / 2, height / 2],
      [30, 80],
      [width - 30, height - 30],
    ] as const) {
      const { place } = screwPlace(layout, frame, shown({ on: 'finger', x, y }));
      const [tx, ty] = seen(place, TIP);
      assert.ok(Math.hypot(tx - x, ty - y) < 0.5, `the tip is at ${tx}, ${ty}, not at ${x}, ${y}`);
      const [, head] = seen(place, TOP);
      assert.ok(y - head > 20 && wide(place) >= 24, `the head is ${y - head} px up, ${wide(place)} px wide`);
      const { z } = TIP.clone().applyMatrix4(place);
      assert.ok(z > 3, 'a roof would hide it');
    }
  });

  test(`${name}: in a part the screw goes from its tip on the hole to its head on the hole`, () => {
    for (const part of PARTS) {
      const [x, y, z] = holesOn(layout, moment)[part];
      const at = (turned: number) => screwPlace(layout, frame, shown({ on: 'part', part, turned }));
      const tip = TIP.clone().applyMatrix4(at(0).place);
      assert.ok(tip.distanceTo(new Vector3(x, y, z)) < 0.02, `${part}: the tip starts off its hole`);
      const high = (turned: number) => TOP.clone().applyMatrix4(at(turned).place).z - z;
      const [start, home] = [high(0), high(1)] as const;
      assert.ok(home > 0.05 && home < start * 0.45, `${part}: the head goes from ${start} to ${home} m`);
      assert.equal(at(1).sunk, z, `${part}: what is below the hole cannot be seen`);
      assert.ok(wide(at(1).place) >= 24, `${part}: the head is ${wide(at(1).place)} px wide`);
    }
  });

  test(`${name}: a screw that is home is whole on the screen, and clear of the page's words`, () => {
    for (const run of films)
      for (const part of PARTS) {
        const { place } = screwPlace(layout, frame, { ...run, screw: { on: 'part', part, turned: 1 } });
        for (let i = 0; i < 12; i++) {
          const [cos, sin] = [Math.cos((i * Math.PI) / 6), Math.sin((i * Math.PI) / 6)];
          const [x, y] = seen(place, new Vector3(HEAD.radius * cos, HEAD.radius * sin, HEAD.top));
          const words = width < height ? y < 64 : x > width - 234 && y < 100;
          const where = `${part} at ${run.seconds} s: ${x.toFixed()}, ${y.toFixed()}`;
          assert.ok(!words && x >= 2 && x <= width - 2 && y >= 2 && y <= height - 2, where);
        }
      }
  });
}
