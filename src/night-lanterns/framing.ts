import type { View } from '../../town/layout.ts';

const DEGREE = Math.PI / 180;

/** The three cameras. Each has baked pictures of its own. */
export type ViewName = 'phone' | 'sideways' | 'desktop';

/** docs/PLAY.md, "Where things sit on the page". */
export function viewFor(width: number, height: number): ViewName {
  if (height > width) return 'phone';
  return height < 500 ? 'sideways' : 'desktop';
}

export interface Frame {
  /** The game's camera in this window. */
  readonly view: View;
  /** The share of the baked picture's width and height that this window shows, round its middle. Above 1 it looks past it. */
  readonly plate: readonly [across: number, high: number];
}

/**
 * The camera never moves. A window wider than the plan's shows more at its sides, and a narrower one more above and
 * below. The baked picture, `plate`, is larger than the plan's screen by as much as that takes.
 */
export function frame(plan: View, plate: readonly [number, number], width: number, height: number): Frame {
  const [across, high] = plan.screen;
  const narrower = Math.max(across / high / (width / height), 1);
  const fov = (Math.atan(Math.tan((plan.fov / 2) * DEGREE) * narrower) / DEGREE) * 2;
  return {
    view: { ...plan, screen: [width, height], fov },
    plate: [(narrower * high * (width / height)) / plate[0], (narrower * high) / plate[1]],
  };
}
