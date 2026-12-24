import { answers, PARTS } from '../src/rules/answers.ts';
import { play, type Screw } from '../src/rules/play.ts';
import type { Accident, PartId, Point } from '../src/rules/town.ts';
import { type Box, boxesOf } from './boxes.ts';
import type { Layout, View } from './layout.ts';
import { momentOf } from './moment.ts';
import { cornersOf, seen } from './sight.ts';
import { project } from './tap.ts';

/** A crash is shown when both things in it are this open, and this large in pixels, all the way up to it. */
export const LEAST_SHARE = 0.7;
export const LEAST_SIDE = 20;
/** Away from the crash things may pass in front of each other, but no part may be lost. */
export const OPEN_AT_LEAST = 0.25;

const SECONDS_BEFORE = 2;
const LOOKS_PER_SECOND = 10;
/** One pixel in so many, each way. */
const CRASH_STEP = 2;
const RUN_STEP = 3;

/** The worst that a view shows of one part during an accident. */
export interface Worst {
  readonly accident: string;
  readonly part: PartId;
  readonly share: number;
  /** When it is hidden most, in seconds of the run. */
  readonly at: number;
  readonly side: number;
}

/** Of a crane only the crate can crash, and of a bridge only its leaf. */
const inCrash = (part: PartId): ((box: Box) => boolean) => {
  if (part === 'crane') return ({ piece }) => piece === 'crate';
  if (part === 'bridge') return ({ piece }) => piece === 'leaf';
  return (box) => box.part === part;
};

interface Look {
  readonly at: number;
  readonly boxes: readonly Box[];
}

/** The boxes at so many moments a second, counted back from the end, so the last one is always there. */
function momentsOf(layout: Layout, accident: Accident, perSecond: number, screw?: Screw): Look[] {
  const { ticksPerSecond } = layout.clock;
  return play(layout, accident, screw)
    .states.toReversed()
    .filter((_, i) => i % (ticksPerSecond / perSecond) === 0)
    .map((state) => ({
      at: state.tick / ticksPerSecond,
      boxes: boxesOf(layout, momentOf(layout, accident, state)),
    }));
}

function worst(view: View, looks: readonly Look[], isIt: (box: Box) => boolean, step: number) {
  const all = looks.map(({ at, boxes }) => ({ at, ...seen(view, boxes, isIt, step) }));
  const least = all.reduce((a, b) => (b.share < a.share ? b : a));
  return { ...least, side: Math.min(...all.map(({ side }) => side)) };
}

/** How well a view shows the two things that crash, from two seconds before until they touch. */
export function crashSeen(layout: Layout, accident: Accident, view: View): Worst[] {
  const looks = momentsOf(layout, accident, LOOKS_PER_SECOND).slice(0, SECONDS_BEFORE * LOOKS_PER_SECOND + 1);
  return (play(layout, accident).crash?.parts ?? []).map((part) => ({
    accident: accident.id,
    part,
    ...worst(view, looks, inCrash(part), CRASH_STEP),
  }));
}

export const isPlain = ({ share, side }: Worst): boolean => share >= LEAST_SHARE && side >= LEAST_SIDE;

/** How well a view shows each part over two whole runs, looking twice a second: left alone, and saved. */
export function leastSeen(
  layout: Layout,
  accident: Accident,
  view: View,
  found = answers(layout, accident),
): Worst[] {
  const saves = found.map(({ part, from, to }) => ({
    name: `${accident.id}, saved`,
    screw: { part, tick: Math.round((from + to) / 2) },
  }));
  return [{ name: accident.id, screw: undefined }, ...saves].flatMap(({ name, screw }) => {
    const looks = momentsOf(layout, accident, 2, screw);
    return PARTS.map((part) => ({
      accident: name,
      part,
      ...worst(view, looks, (box) => box.part === part, RUN_STEP),
    }));
  });
}

/** The foot of the tray's front wall. Nothing happens there, so a tight view may let it run off the screen. */
export const WALL = 'wall of the tray';
const EDGE_POINTS = 72;

function edgeOf({ tray }: Layout, z: number): Point[] {
  const { corner, x, y } = tray;
  return Array.from({ length: EDGE_POINTS }, (_, i) => (i * 2 * Math.PI) / EDGE_POINTS).map((angle) => {
    const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
    return [
      (cos > 0 ? x[1] - corner : x[0] + corner) + cos * corner,
      (sin > 0 ? y[1] - corner : y[0] + corner) + sin * corner,
      z,
    ];
  });
}

/** What leaves the part of the screen that a view keeps for the town, at any moment of the runs. */
export function outside(layout: Layout, accidents: readonly Accident[], view: View): string[] {
  const { x: across, y: down } = view.town;
  const isOut = (point: Point): boolean => {
    const [x, y] = project(view, point).map(Math.round) as [number, number];
    return x < across[0] || x > across[1] || y < down[0] || y > down[1];
  };
  const out = new Set<string>();
  if (edgeOf(layout, layout.tray.z[1]).some(isOut)) out.add('ground');
  if (edgeOf(layout, layout.tray.z[0]).some(isOut)) out.add(WALL);
  for (const accident of accidents)
    for (const { boxes } of momentsOf(layout, accident, LOOKS_PER_SECOND / 2))
      for (const box of boxes) if (cornersOf(box).some(isOut)) out.add(box.piece);
  return [...out];
}
