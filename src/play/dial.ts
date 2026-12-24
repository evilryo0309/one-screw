/** The dial goes round once in as many seconds as the town runs. */
const ROUND = 20;
/** The middle of the dial, in dial radii. The angle is too wild there to count. */
export const HUB = 0.35;

/** Where a finger is on the dial. */
export interface OnDial {
  readonly second: number;
  /** Its distance from the middle, in dial radii. */
  readonly far: number;
}

const place = ({ second, far }: OnDial): readonly [number, number] => {
  const angle = (second / ROUND) * 2 * Math.PI;
  return [Math.sin(angle) * far, Math.cos(angle) * far];
};

/** How near a finger comes to the middle on its straight way from one place to the next. */
function nearest(from: OnDial, to: OnDial): number {
  const [[x, y], [tx, ty]] = [place(from), place(to)];
  const [dx, dy] = [tx - x, ty - y];
  const long = dx * dx + dy * dy;
  const f = long ? Math.min(Math.max(-(x * dx + y * dy) / long, 0), 1) : 0;
  return Math.hypot(x + dx * f, y + dy * f);
}

/** The seconds that a finger winds on or back between two places. */
export function turned(from: OnDial, to: OnDial): number {
  if (nearest(from, to) < HUB) return 0;
  const by = to.second - from.second;
  return by - ROUND * Math.round(by / ROUND);
}
