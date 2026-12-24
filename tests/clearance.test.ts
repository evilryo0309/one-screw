import assert from 'node:assert/strict';
import { test } from 'node:test';
import { play } from '../src/rules/play.ts';
import type { Point } from '../src/rules/town.ts';
import { boxesOf } from '../town/boxes.ts';
import { layout } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';
import { quiet } from './small-town.ts';

type Block = { id: string; at: Point; size: readonly number[]; faces: number };

/** How far a spot is from the footprint of a block, zero inside it. */
const gap = (block: Block, [x, y]: readonly number[]): number => {
  const turn = (-block.faces * Math.PI) / 180;
  const [dx, dy] = [(x ?? 0) - block.at[0], (y ?? 0) - block.at[1]];
  const along = Math.abs(dx * Math.cos(turn) - dy * Math.sin(turn)) - (block.size[0] ?? 0) / 2;
  const across = Math.abs(dx * Math.sin(turn) + dy * Math.cos(turn)) - (block.size[1] ?? 0) / 2;
  return Math.hypot(Math.max(along, 0), Math.max(across, 0));
};

const { bridge, crane, mill, signal, movers } = layout;
const square = (size: number) => [size, size];
const blocks: Block[] = [
  ...layout.buildings,
  { id: 'mill', at: mill.at, size: square(mill.base), faces: 0 },
  { id: 'crane', at: crane.at, size: square(crane.base), faces: 0 },
  { id: 'signal', at: signal.at, size: square(0.2), faces: 0 },
];

test('no cart brushes against anything that stands in the town', () => {
  const ways = Object.values(movers).flatMap(({ routes }) => routes.map(({ path }) => path.points));
  const close = blocks.flatMap((block) => {
    const nearest = Math.min(...ways.flat().map((point) => gap(block, point)));
    return nearest < 0.55 ? [`${block.id}: ${nearest.toFixed(2)} m from the middle of a track`] : [];
  });
  assert.deepEqual(close, []);
});

test('the crate swings over open ground', () => {
  const inTheWay = blocks
    .filter(({ id }) => id !== 'crane')
    .filter((block) => crane.swing.points.some((point) => gap(block, point) < crane.crateRadius + 0.1))
    .map(({ id }) => id);
  assert.deepEqual(inTheWay, []);
});

test('the crate goes over the front of the waiting boat, and comes down behind its middle', () => {
  const [start] = play(layout, quiet()).states;
  assert.ok(start);
  const boat = boxesOf(layout, momentOf(layout, quiet(), start)).filter(({ part }) => part === 'boat');
  const reach = crane.crate.size[0] / 2;
  // The boat points to the front rail, so its own length runs along y and its width along x.
  const hits = crane.swing.points
    .filter(([, y]) => y < layout.canal.boatAt[1])
    .filter(([x, y, z]) =>
      boat.some(
        ({ at, x: along, y: across, z: high }) =>
          x + reach > at[0] + across[0] && y + reach > at[1] - along[1] && z < at[2] + high[1],
      ),
    );
  assert.equal(boat.length, 2);
  assert.deepEqual(hits, []);
});

test('nothing hangs over the edge of the tray, and nothing stands in the canal', () => {
  const { tray, canal } = layout;
  const corners = ({ at, size, faces }: Block) => {
    const turn = (faces * Math.PI) / 180;
    return [-1, 1].flatMap((a) =>
      [-1, 1].map((c) => {
        const [x, y] = [(a * (size[0] ?? 0)) / 2, (c * (size[1] ?? 0)) / 2];
        return [
          at[0] + x * Math.cos(turn) - y * Math.sin(turn),
          at[1] + x * Math.sin(turn) + y * Math.cos(turn),
        ] as const;
      }),
    );
  };
  const outside = blocks.filter((block) =>
    corners(block).some(
      ([x, y]) =>
        x < tray.x[0] ||
        x > tray.x[1] ||
        y < tray.y[0] ||
        y > tray.y[1] ||
        (x > canal.x[0] && x < canal.x[1]),
    ),
  );
  assert.deepEqual(
    outside.map(({ id }) => id),
    [],
  );
  assert.ok(bridge.deck.x[0] === canal.x[0] && bridge.deck.x[1] === canal.x[1]);
});
