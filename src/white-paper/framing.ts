import { spotsOf } from '../../town/holes.ts';
import type { Layout, View } from '../../town/layout.ts';
import { type Moment, type Standing, standingAt } from '../../town/moment.ts';
import { LEAST_TAP, project, rayAt } from '../../town/tap.ts';
import type { Look, Spot } from '../play/look.ts';
import type { PartId, Point } from '../rules/town.ts';
import { RIM } from './fan.ts';
import { besideFan, type FanPlan, handAt, LEANS, secondAt } from './sun.ts';
import own from './views.json' with { type: 'json' };

const DEGREE = Math.PI / 180;
/** A wide window lower than this is a phone on its side. */
const LOW = 500;
/** The card lies on the page, and a finger touches the top of the folds. In metres and in fan radii. */
const LIES = 0.02;
const FACE = 0.05;
/** So far beside the open fan a finger still holds it, in fan radii. The screw's head begins above that. */
const HOLDS = 0.18;
/** The play code takes a finger for one on the dial up to 1.3 radii from its middle. */
const OFF_THE_DIAL = 1.3;
/** The screw's length in fan radii. */
export const SCREW = 0.6;
/** The hole in the cap of the mill is higher on the screen than anything else that takes the screw. */
const MILL_HOLE = 2.94;
/** How far a screw that is home stands out above its hole, in pixels, with a little air. */
const HEAD_ROOM = 26;
/** The page writes its words in the top of a tall window. In a wide one they are beside the town. */
const WORDS = 64;
/** The tram drives past above the screw. A finger that misses its hole by 16 px must not take the screw. */
const AWAY = LEAST_TAP + 16;
/** Between the card below the fan and the end of a tall window. */
const EDGE = 8;
/** Carts stand on the rails. */
export const RAIL = 0.07;

interface Pinned {
  /** The pin of the fan and half the width of its card, in pixels of the view it was laid out for. */
  readonly at: readonly [x: number, y: number];
  readonly rim: number;
  readonly start: number;
  readonly sweep: number;
}
const PHONE: Pinned = { at: [195, 681], rim: 183, start: -13, sweep: 154 };
const DESKTOP: Pinned = { at: [1172, 520], rim: 236, start: -74, sweep: 104 };
/** On its side a phone has little room, so this is counted from the bottom right corner. */
const SIDEWAYS: Pinned = { at: [-121, -98], rim: 111, start: -13, sweep: 154 };

export interface Fan {
  readonly at: Point;
  readonly plan: FanPlan;
  /** Its radius, in metres and in pixels. */
  readonly size: number;
  readonly pixels: number;
}

export interface Frame {
  readonly view: View;
  readonly fan: Fan;
  /** The pixel that shows a second of the fan, at a distance from its pin in radii. */
  onFan(second: number, far: number): readonly [x: number, y: number];
}

/** The place at a height that a pixel shows. */
export function onPage(view: View, px: number, py: number, z: number): Point {
  const [dx, dy, dz] = rayAt(view, px, py);
  const far = (z - view.at[2]) / dz;
  return [view.at[0] + dx * far, view.at[1] + dy * far, z];
}

/** How many metres one pixel is, at a place in the town. */
export function metresPerPixel({ at, lookAt, fov, screen }: View, [x, y, z]: Point): number {
  const ahead = [lookAt[0] - at[0], lookAt[1] - at[1], lookAt[2] - at[2]] as const;
  const away = (x - at[0]) * ahead[0] + (y - at[1]) * ahead[1] + (z - at[2]) * ahead[2];
  return (2 * (away / Math.hypot(...ahead)) * Math.tan((fov / 2) * DEGREE)) / screen[1];
}

/** The same view from a little farther up the page, so that the screw in the mill has room above it. */
function withRoom(view: View, [x, y]: Point, words: number): { view: View; moved: (place: Point) => Point } {
  const [px, py] = project(view, [x, y, MILL_HOLE]);
  const [toX, toY] = onPage(view, px, Math.max(py, words + HEAD_ROOM), MILL_HOLE);
  const moved = (place: Point): Point => [place[0] + x - toX, place[1] + y - toY, place[2]];
  return { view: { ...view, at: moved(view.at), lookAt: moved(view.lookAt) }, moved };
}

interface Laid {
  readonly at: Point;
  readonly size: number;
  /** Which way right on the screen is in the layout, in degrees. */
  readonly right: number;
}

/** The place that is so many fan radii from the pin, up the page and up in the air. */
const fromPin = ({ at: [x, y, z], size, right }: Laid, back: number, up: number): Point => [
  x + Math.cos((right + 90) * DEGREE) * back * size,
  y + Math.sin((right + 90) * DEGREE) * back * size,
  z + up * size,
];
const screwHead = (fan: Laid): Point => fromPin(fan, Math.sin(LEANS) * SCREW, Math.cos(LEANS) * SCREW);

const tramHole = (tram: Standing): Point => on(tram, 0, RAIL + 0.91);

/** Where the four things stand that share the height of a tall window. */
function heightsIn(view: View, { mill, movers }: Layout, fan: Laid) {
  const y = (at: Point): number => project(view, at)[1];
  const [route] = movers.tram.routes;
  if (!route) throw new Error('the tram has no way');
  return {
    mill: y([mill.at[0], mill.at[1], MILL_HOLE]),
    tram: y(tramHole(standingAt(route.path, 0))),
    head: y(screwHead(fan)),
    front: y(fromPin(fan, -RIM, 0)),
  };
}

/** The same view from as far away as it takes: in a tall window all things stand below each other. */
function farther(view: View, layout: Layout, fan: Laid): View {
  const { mill, tram, head, front } = heightsIn(view, layout, fan);
  const room = view.screen[1] - WORDS - HEAD_ROOM - AWAY - EDGE;
  const by = Math.max((tram - mill + front - head) / room, 1);
  return { ...view, fov: widened(view.fov, by) };
}

const widened = (fov: number, by: number): number =>
  (Math.atan(Math.tan((fov / 2) * DEGREE) * by) / DEGREE) * 2;

/** The fan so far down the page that the screw's head keeps away from the tram. */
function lowered(view: View, layout: Layout, fan: Laid): Laid {
  const { tram, head } = heightsIn(view, layout, fan);
  const [x, y] = project(view, fan.at);
  return { ...fan, at: onPage(view, x, y + Math.max(tram + AWAY - head, 0), LIES) };
}

/** The camera for a window: all that a view was drawn to show stays in sight, whatever the window's shape. */
export function frameFor(layout: Layout, width: number, height: number): Frame {
  const tall = width < height;
  const low = height < LOW && !tall;
  const plan = (tall ? own.phone : low ? layout.views.sideways : own.desktop) as unknown as View;
  const pinned = tall ? PHONE : low ? SIDEWAYS : DESKTOP;
  const narrower = Math.max(plan.screen[0] / plan.screen[1] / (width / height), 1);
  const drawn: View = { ...plan, screen: [width, height], fov: widened(plan.fov, narrower) };

  const [x, y] = low ? [width + pinned.at[0], height + pinned.at[1]] : pinned.at;
  const laid = low ? drawn : plan;
  const pin = onPage(laid, x, y, LIES);
  const edge = onPage(laid, x + pinned.rim, y, LIES);
  const [dx, dy] = [edge[0] - pin[0], edge[1] - pin[1]];
  const fan: Laid = { at: pin, size: Math.hypot(dx, dy) / RIM, right: Math.atan2(dy, dx) / DEGREE };

  const { view, moved } = withRoom(
    tall ? farther(drawn, layout, fan) : drawn,
    layout.mill.at,
    tall ? WORDS : 0,
  );
  const follows = { ...fan, at: moved(pin) };
  const { at, size, right } = tall ? lowered(view, layout, follows) : follows;
  const sheet: FanPlan = { right, start: pinned.start, sweep: pinned.sweep };
  const [left] = project(view, at);
  const [end] = project(view, [at[0] + dx, at[1] + dy, at[2]]);
  return {
    view,
    fan: { at, plan: sheet, size, pixels: (end - left) / RIM },
    onFan(second, far) {
      const angle = (handAt(sheet, second) + right) * DEGREE;
      const reach = far * size;
      return project(view, [
        at[0] + Math.cos(angle) * reach,
        at[1] + Math.sin(angle) * reach,
        at[2] + FACE * size,
      ]);
    },
  };
}

/** The second under a pixel, and its distance from the pin in fan radii. Beside the fan the page is no dial. */
export function onDial({ view, fan }: Frame, px: number, py: number): { second: number; far: number } {
  const [x, y] = onPage(view, px, py, fan.at[2] + FACE * fan.size);
  const [dx, dy] = [x - fan.at[0], y - fan.at[1]];
  const angle = Math.atan2(dy, dx) / DEGREE - fan.plan.right;
  const far = Math.hypot(dx, dy) / fan.size;
  return {
    second: secondAt(fan.plan, angle),
    far: besideFan(fan.plan, angle, far) > HOLDS ? far + OFF_THE_DIAL : far,
  };
}

const on = ({ at, faces }: Standing, along: number, z: number): Point => [
  at[0] + along * Math.cos(faces * DEGREE),
  at[1] + along * Math.sin(faces * DEGREE),
  at[2] + z,
];

/** A place at a height, so far from where a part stands. */
const beside = (at: Point, faces: number, along: number, z: number): Point => on({ at, faces }, along, z);

/** The black hole that looks/white-paper/town.py punches into each part, in the layout's metres. */
export function holesOn(layout: Layout, moment: Moment): Record<PartId, Point> {
  const { bridge, crane, mill, signal } = layout;
  const [hx, hy] = bridge.hinge;
  return {
    tram: tramHole(moment.tram),
    flour: on(moment.flour, 0.36, RAIL + 0.53),
    boat: on(moment.boat, 0.36, 1.08),
    bridge: [hx, hy + 0.65, 1.28],
    crane: beside(crane.at, 30, 0.62, 0.47),
    mill: [mill.at[0], mill.at[1], MILL_HOLE],
    signal: beside(signal.at, 11, 0.7, 1.06),
  };
}

/** Where a finger finds things in one picture. */
export function spotsIn(layout: Layout, { view, fan }: Frame, moment: Moment): ReturnType<Look['places']> {
  const spot = (at: Point, reach: number): Spot => {
    const [x, y] = project(view, at);
    return { x, y, reach };
  };
  const reaches = spotsOf(layout, view, moment);
  const holes = holesOn(layout, moment);
  const [x, y, z] = fan.at;
  const part = (id: PartId): Spot => spot(holes[id], reaches[id].reach);
  return {
    dial: spot([x, y, z + FACE * fan.size], fan.pixels),
    screw: spot(screwHead({ ...fan, right: fan.plan.right }), LEAST_TAP),
    parts: {
      tram: part('tram'),
      flour: part('flour'),
      boat: part('boat'),
      bridge: part('bridge'),
      crane: part('crane'),
      mill: part('mill'),
      signal: part('signal'),
    },
  };
}
