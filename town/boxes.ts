import type { PartId, Point } from '../src/rules/town.ts';
import type { Layout, Range } from './layout.ts';
import type { Moment } from './moment.ts';
import { type Place, placesOf } from './placing.ts';

/** One plain box: its ranges are measured from where it stands, before it is turned. */
export interface Box extends Omit<Place, 'length'> {
  readonly piece: string;
  /** Missing on everything that never moves. */
  readonly part?: PartId;
  readonly x: Range;
  readonly y: Range;
  readonly z: Range;
}

const mid = (size: number): Range => [-size / 2, size / 2];
const stand = (at: Point, faces = 0): Place => ({ at, faces, lift: 0, roll: 0 });

/** All that stands in the town at one moment, as plain boxes. The plan is judged by these, on the screen and in Blender. */
export function boxesOf(layout: Layout, moment: Moment): Box[] {
  const { bridge, buildings, crane, key, mill, movers, signal } = layout;
  const places = placesOf(layout, moment);
  const boxes: Box[] = [];
  const add = (piece: string, part: PartId | undefined, place: Place, x: Range, y: Range, z: Range): void => {
    const { at, faces, lift, roll } = place;
    boxes.push({ piece, ...(part && { part }), x, y, z, at, faces, lift, roll });
  };

  for (const { id, at, size, faces } of buildings) {
    const [long, wide, high] = size;
    add(id, undefined, stand(at, faces), mid(long), mid(wide), [0, high]);
    add(`${id} roof`, undefined, stand(at, faces), mid(long * 1.15), mid(wide * 1.15), [high, high + 0.2]);
  }
  add('key', undefined, stand(key.at, key.faces), [0, key.size[0]], mid(key.size[1]), mid(key.size[2]));

  for (const part of ['tram', 'flour', 'boat'] as const) {
    const [long, wide, high] = movers[part].size;
    add(part, part, places[part], mid(long), mid(wide), [0, high * 0.6]);
    add(`${part} top`, part, places[part], mid(long * 0.7), mid(wide * 0.8), [high * 0.6, high]);
  }

  const { deck, frame, hinge } = bridge;
  add('leaf', 'bridge', places.leaf, [0, deck.x[1] - deck.x[0]], mid(deck.y[1] - deck.y[0]), [-0.06, 0.03]);
  for (const side of [-1, 1]) {
    const y = (side * frame[1]) / 2;
    add('post', 'bridge', stand(hinge), mid(frame[0]), [y - 0.07, y + 0.07], [0, frame[2]]);
  }
  add('beam', 'bridge', stand(hinge), mid(frame[0] * 0.9), mid(frame[1]), [frame[2] - 0.16, frame[2] - 0.01]);

  const { base, crate, height } = crane;
  const [x = 0, y = 0] = crane.swing.points[0] ?? [];
  const reach = Math.hypot(x - crane.at[0], y - crane.at[1]);
  add('mast', 'crane', stand(crane.at), mid(base / 2), mid(base / 2), [0, height]);
  add('cab', 'crane', stand(crane.at), mid(base), mid(base), [0, 0.8]);
  add('jib', 'crane', places.crane, [-0.6, reach + 0.1], mid(0.2), [height - 0.19, height + 0.01]);
  add('crate', 'crane', places.crate, mid(crate.size[0]), mid(crate.size[1]), [0, crate.size[2]]);
  if (moment.crane.crate[2] > crate.landsAt)
    add('rope', 'crane', places.crate, mid(0.04), mid(0.04), [
      crate.size[2],
      height - 0.2 - moment.crane.crate[2],
    ]);

  add('tower', 'mill', stand(mill.at, mill.faces), mid(mill.base), mid(mill.base), [0, mill.height]);
  add('cap', 'mill', stand(mill.at, mill.faces), mid(1.1), mid(1.1), [mill.height, mill.height + 0.5]);
  for (const quarter of [0, 90, 180, 270]) {
    const turned = { ...places.sails, roll: places.sails.roll + quarter };
    add('sail', 'mill', turned, mid(0.05), [0.15, mill.sails], [0, 0.35]);
  }

  add('signal post', 'signal', stand(signal.at, signal.faces), mid(0.16), mid(0.16), [0, signal.height]);
  add('arm', 'signal', places.arm, [0, signal.arm], mid(0.06), mid(0.25));
  return boxes;
}
