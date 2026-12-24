import type { View } from '../../town/layout.ts';

const DEGREE = Math.PI / 180;

export interface Frame {
  /** The game's camera in this window. */
  readonly view: View;
  /** The share of the baked picture's width and height that this window shows, round its middle. */
  readonly plate: readonly [across: number, high: number];
}

/** The camera never moves, so a window of another shape shows the largest part of the baked picture that fills it. */
export function frame(plan: View, width: number, height: number): Frame {
  const wider = width / height / (plan.screen[0] / plan.screen[1]);
  const high = Math.min(1 / wider, 1);
  const fov = (Math.atan(Math.tan((plan.fov / 2) * DEGREE) * high) / DEGREE) * 2;
  return { view: { ...plan, screen: [width, height], fov }, plate: [Math.min(wider, 1), high] };
}
