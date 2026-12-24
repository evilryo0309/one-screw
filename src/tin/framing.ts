import { Vector3 } from 'three';
import type { Layout, View } from '../../town/layout.ts';
import { rayAt } from '../../town/tap.ts';
import type { Point } from '../rules/town.ts';

const DEGREE = Math.PI / 180;
/** A wide window lower than this is a phone on its side. */
const LOW = 500;

/** The layout has z up, and three.js has y up. */
export const inScene = ([x, y, z]: Point): Vector3 => new Vector3(x, z, -y);

export interface Frame {
  /** The view that the plan was drawn for. */
  readonly plan: View;
  /** The same camera in this window. */
  readonly view: View;
}

/** The camera for a window: all that the view was drawn to show stays in sight, whatever the window's shape. */
export function frame(views: Layout['views'], width: number, height: number): Frame {
  const plan = width < height ? views.phone : height < LOW ? views.sideways : views.desktop;
  const narrower = Math.max(plan.screen[0] / plan.screen[1] / (width / height), 1);
  const fov = (Math.atan(Math.tan((plan.fov / 2) * DEGREE) * narrower) / DEGREE) * 2;
  return { plan, view: { ...plan, screen: [width, height], fov } };
}

/** The place at a height that lies under one pixel of the view's screen. */
export function onTable(view: View, px: number, py: number, z: number): Point {
  const [dx, dy, dz] = rayAt(view, px, py);
  const far = (z - view.at[2]) / dz;
  return [view.at[0] + dx * far, view.at[1] + dy * far, z];
}
