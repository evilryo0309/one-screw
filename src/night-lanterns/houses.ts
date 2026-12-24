import type { Shown } from '../play/look.ts';
import type { MoverId } from '../rules/town.ts';

/** The houses that wait for a cart, in the order of the channels that hold their light. */
export const HOUSES = ['bakery', 'station', 'harbour light'] as const;
export type House = (typeof HOUSES)[number];

const WAITS_FOR: Readonly<Record<House, MoverId>> = {
  station: 'tram',
  bakery: 'flour',
  'harbour light': 'boat',
};
/** harbour.LOW in looks/night-lanterns/harbour.py. */
const LOW = 0.18;
const BLINK = { seconds: 0.5, bright: 0.9 };
const STILL_SIGN = 0.5;

/** How bright each house burns: low until its cart has come. */
export function burning({
  served,
  end,
  calm,
}: Pick<Shown, 'served' | 'end' | 'calm'>): Record<House, number> {
  const one = (house: House): number => {
    const cart = WAITS_FOR[house];
    if (served[cart]) return 1;
    if (end?.missing !== cart) return LOW;
    if (calm) return STILL_SIGN;
    return LOW + (BLINK.bright - LOW) * Math.max(0, Math.sin((2 * Math.PI * end.age) / BLINK.seconds));
  };
  return { bakery: one('bakery'), station: one('station'), 'harbour light': one('harbour light') };
}
