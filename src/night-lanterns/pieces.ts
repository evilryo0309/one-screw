import type { Layout } from '../../town/layout.ts';
import type { Moment } from '../../town/moment.ts';
import { type Piece, type Place, placesOf } from '../../town/placing.ts';
import type { Shown } from '../play/look.ts';
import type { PartId, Point } from '../rules/town.ts';

const KNOCK = { high: 0.16, seconds: 0.22, leans: 6 };
const SHAKES = { wide: 0.022, perSecond: 9 };
/** Only a cart is thrown by a crash. */
const CARTS: readonly string[] = ['tram', 'flour', 'boat'];

/** The pieces that make up one part now. A sack on the cart is the cart's, and a crate on the boat the boat's. */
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

/** Where every piece stands in one picture: in its place, but a held part shakes and a crash throws its carts. */
export function placesIn(
  layout: Layout,
  { moment, seconds, strains, end, calm }: Shown,
): Record<Piece, Place> {
  const places = placesOf(layout, moment);
  const move = (part: PartId, [dx, dy, dz]: Point): void => {
    for (const piece of piecesOf(moment, part)) {
      const [x, y, z] = places[piece].at;
      places[piece] = { ...places[piece], at: [x + dx, y + dy, z + dz] };
    }
  };
  if (!calm)
    for (const part of strains) {
      const phase = 2 * Math.PI * SHAKES.perSecond * seconds;
      move(part, [SHAKES.wide * Math.sin(phase), SHAKES.wide * Math.cos(phase * 1.31), 0]);
    }
  end?.crash?.parts.forEach((part, i) => {
    if (!CARTS.includes(part)) return;
    const done = Math.min(end.age / KNOCK.seconds, 1);
    move(part, [0, 0, done < 1 ? KNOCK.high * Math.sin(done * Math.PI) : 0]);
    const cart = part as Piece;
    places[cart] = { ...places[cart], roll: KNOCK.leans * done * (i ? -1 : 1) };
  });
  return places;
}
