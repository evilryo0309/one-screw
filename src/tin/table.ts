import type { Layout, View } from '../../town/layout.ts';
import { LEAST_TAP, project } from '../../town/tap.ts';
import type { Spot } from '../play/look.ts';
import type { Point } from '../rules/town.ts';
import { onTable } from './framing.ts';

const DEGREE = Math.PI / 180;
/** The dial goes round once in as many seconds as the town runs. */
const ROUND = 20;
/** The model's rim, in radii of its face. */
export const RIM = 1.15;
/** How high the dial's face lies over the table, in dial radii. */
export const FACE = 0.27;

interface Plan {
  readonly dial: { readonly at: readonly [x: number, y: number]; readonly rim: number };
  readonly screw: {
    readonly at: readonly [x: number, y: number];
    readonly size: number;
    readonly turn: number;
  };
}

/** Where the two things on the table lie, in pixels of the view they were laid out for. */
const PHONE: Plan = { dial: { at: [232, 738], rim: 98 }, screw: { at: [72, 738], size: 1.35, turn: 62 } };
const DESKTOP: Plan = { dial: { at: [1156, 640], rim: 98 }, screw: { at: [1148, 424], size: 1.2, turn: 20 } };
/** On its side a phone has little room, so these are pixels of the window, from its bottom right corner. */
const SIDEWAYS: Plan = {
  dial: { at: [-111, -88], rim: 84 },
  screw: { at: [-116, -230], size: 0.92, turn: 20 },
};

export interface Laid {
  readonly dial: {
    readonly at: Point;
    /** Of its face, in metres and in pixels. */
    readonly radius: number;
    readonly pixels: number;
    /** Where twelve o'clock points, in degrees. */
    readonly faces: number;
  };
  readonly screw: { readonly at: Point; readonly size: number; readonly faces: number };
}

export function layTable({ tray, views }: Layout, plan: View, view: View): Laid {
  const z = tray.z[0];
  const low = plan === views.sideways;
  const { dial, screw } = low ? SIDEWAYS : plan === views.phone ? PHONE : DESKTOP;
  const under = ([x, y]: readonly [number, number], dx = 0, dy = 0): Point =>
    low
      ? onTable(view, view.screen[0] + x + dx, view.screen[1] + y + dy, z)
      : onTable(plan, x + dx, y + dy, z);
  const at = under(dial.at);
  const right = under(dial.at, dial.rim);
  const up = under(dial.at, 0, -40);
  const [middle, edge] = [project(view, at), project(view, right)];
  const faces = Math.atan2(up[1] - at[1], up[0] - at[0]) / DEGREE;
  return {
    dial: {
      at,
      radius: Math.hypot(right[0] - at[0], right[1] - at[1]) / RIM,
      pixels: (edge[0] - middle[0]) / RIM,
      faces,
    },
    screw: { at: under(screw.at), size: screw.size, faces: faces - 90 + screw.turn },
  };
}

/** Where the hand points at a second, in degrees counter-clockwise from the right, as the layout counts. */
export const handAt = (seconds: number): number => 90 - (seconds / ROUND) * 360;

/** The second under a pixel, and its distance from the middle of the dial in radii. */
export function onDial(view: View, { dial }: Laid, px: number, py: number): { second: number; far: number } {
  const [x, y, z] = dial.at;
  const [hx, hy] = onTable(view, px, py, z + FACE * dial.radius);
  const clockwise = dial.faces - Math.atan2(hy - y, hx - x) / DEGREE;
  const turns = clockwise / 360;
  return { second: (turns - Math.floor(turns)) * ROUND, far: Math.hypot(hx - x, hy - y) / dial.radius };
}

/** Where a finger finds the screw on the table. */
export function screwSpot(view: View, { screw }: Laid): Spot {
  const [x, y] = project(view, screw.at);
  return { x, y, reach: LEAST_TAP };
}

export function dialSpot(view: View, { dial }: Laid): Spot {
  const [x, y] = project(view, [dial.at[0], dial.at[1], dial.at[2] + FACE * dial.radius]);
  return { x, y, reach: dial.pixels };
}
