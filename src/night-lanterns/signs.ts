import { holesOf } from '../../town/holes.ts';
import type { Layout } from '../../town/layout.ts';
import { type Standing, standingAt } from '../../town/moment.ts';
import type { Shown } from '../play/look.ts';
import type { PartId, Point } from '../rules/town.ts';

/** A mark over the picture that is not a thing in the town. */
export interface Sign {
  readonly kind: 'hole' | 'strain';
  readonly at: Point;
  /** How wide it is, in pixels of the plan's window. */
  readonly size: number;
}
/** One for the hole and one for the strain of each of the seven parts. */
export const MOST_SIGNS = 14;

const HOLE = { usual: 20, lit: 28 };
const STRAIN = 44;
/** Metres along the way that its lamps cover. */
const WAY = [1.35, 1.95, 2.55, 3.15, 3.75];

export function signsOf(
  layout: Layout,
  { moment, holes, lit, strains }: Pick<Shown, 'moment' | 'holes' | 'lit' | 'strains'>,
): Sign[] {
  const at = holesOf(layout, moment);
  const open = holes ? (Object.keys(at) as PartId[]) : [];
  return [
    ...strains.map((part): Sign => ({ kind: 'strain', at: at[part], size: STRAIN })),
    ...open.map((part): Sign => ({ kind: 'hole', at: at[part], size: part === lit ? HOLE.lit : HOLE.usual })),
  ];
}

/** Where the lamps between the rails stand that show which way the flour cart would take. */
export function wayLamps(layout: Layout, way: 'quay' | 'west'): Standing[] {
  const route = layout.movers.flour.routes[way === 'quay' ? 0 : 1];
  if (!route) throw new Error(`the flour cart has no ${way} way`);
  return WAY.map((s) => standingAt(route.path, s));
}
