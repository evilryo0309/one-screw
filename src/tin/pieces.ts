import type { Layout } from '../../town/layout.ts';
import type { Moment } from '../../town/moment.ts';
import { type Piece, type Place, placesOf } from '../../town/placing.ts';
import type { Shown } from '../play/look.ts';
import type { PartId, Point } from '../rules/town.ts';

const HOP = { high: 0.32, lasts: 0.3 };
const LEANS = 7;
const SHAKES = { wide: 0.022, perSecond: 9 };

/** The models that make up one moving part now. A sack on the cart is the cart's, and a crate on the boat the boat's. */
export function piecesOf({ mill, crane }: Moment, part: PartId): Piece[] {
  const onCart = mill.sack === 1;
  const onBoat = crane.crate[2] <= 0;
  switch (part) {
    case 'tram':
      return ['tram'];
    case 'flour':
      return onCart ? ['flour', 'sack'] : ['flour'];
    case 'boat':
      return onBoat ? ['boat', 'crate'] : ['boat'];
    case 'bridge':
      return ['leaf', 'chain left', 'chain right'];
    case 'crane':
      return onBoat ? ['crane', 'rope', 'hook'] : ['crane', 'rope', 'hook', 'crate'];
    case 'mill':
      return onCart ? ['sails'] : ['sails', 'sack'];
    case 'signal':
      return ['arm'];
  }
}

const moved = (place: Place, [x, y, z]: Point): Place => ({
  ...place,
  at: [place.at[0] + x, place.at[1] + y, place.at[2] + z],
});

/** How high a toy is off the ground after a crash: one hop, and one small one after it. */
function hop(age: number): number {
  const { high, lasts } = HOP;
  if (age < lasts) return high * Math.sin((age / lasts) * Math.PI);
  const again = (age - lasts) / (lasts * 0.6);
  return again < 1 ? high * 0.25 * Math.sin(again * Math.PI) : 0;
}

/** Where every model stands in one picture. */
export function piecesAt(
  layout: Layout,
  { moment, seconds, strains, end, calm }: Shown,
): Record<Piece, Place> {
  const places = placesOf(layout, moment);
  const move = (part: PartId, by: Point): void => {
    for (const piece of piecesOf(moment, part)) places[piece] = moved(places[piece], by);
  };
  if (!calm)
    for (const part of strains) {
      const phase = 2 * Math.PI * SHAKES.perSecond * seconds;
      move(part, [SHAKES.wide * Math.sin(phase), SHAKES.wide * Math.cos(phase * 1.31), 0]);
    }
  if (end?.crash)
    for (const [i, part] of end.crash.parts.entries()) {
      if (part !== 'tram' && part !== 'flour' && part !== 'boat') continue;
      move(part, [0, 0, hop(end.age)]);
      const lean = LEANS * Math.min(end.age / HOP.lasts, 1) * (i ? -1 : 1);
      places[part] = { ...places[part], roll: lean };
    }
  return places;
}
