import { Euler, Matrix4, Quaternion, Vector3 } from 'three';
import type { Layout } from '../../town/layout.ts';
import type { Moment, Standing } from '../../town/moment.ts';
import { type Place, placesOf } from '../../town/placing.ts';
import type { Shown } from '../play/look.ts';
import type { PartId } from '../rules/town.ts';
import { RAIL } from './framing.ts';
import type { Paper } from './papers.ts';

const DEGREE = Math.PI / 180;

const PARTS = {
  tram: ['tram'],
  flour: ['flour'],
  boat: ['boat'],
  bridge: ['bridge', 'leaf'],
  crane: ['crane', 'jib'],
  mill: ['mill', 'sails'],
  signal: ['signal', 'arm'],
} as const satisfies Record<PartId, readonly string[]>;

/** The shapes of looks/white-paper/live.py, by their names in the file. */
export const PIECES = [
  'ground',
  'houses',
  'station',
  'bakery',
  'light',
  'sack',
  'crate',
  ...Object.values(PARTS).flat(),
] as const;
export type PieceName = (typeof PIECES)[number];

const SHAKES = { wide: 0.03, perSecond: 9 };
/** How the two things stand once they have run into each other, in degrees about the point where they touch. */
const KNOCKED = [
  new Euler(0, 4 * DEGREE, 5 * DEGREE),
  new Euler(-9 * DEGREE, 7 * DEGREE, 13 * DEGREE),
] as const;
const KNOCK_LASTS = 0.22;
/** The middle of the paper sack, seen from where the simulation holds its sack. */
const SACK = { along: 0.19, up: RAIL - 0.27 };

const stands = (x: number, y: number, z: number, faces = 0, lift = 0, roll = 0): Matrix4 =>
  new Matrix4().compose(
    new Vector3(x, y, z),
    new Quaternion().setFromEuler(new Euler(roll * DEGREE, -lift * DEGREE, faces * DEGREE, 'ZYX')),
    new Vector3(1, 1, 1),
  );
const placed = ({ at, faces, lift, roll }: Place): Matrix4 => stands(...at, faces, lift, roll);
const onRails = ({ at, faces }: Standing): Matrix4 => stands(at[0], at[1], RAIL, faces);

/** Quick at first, a little too far, and back. */
const knock = (age: number): number => {
  const f = Math.min(age / KNOCK_LASTS, 1);
  return 1 + 2.2 * (f - 1) ** 3 + 1.2 * (f - 1) ** 2;
};

const about = (at: Vector3, turn: Euler, share: number): Matrix4 =>
  new Matrix4()
    .makeTranslation(at)
    .multiply(new Matrix4().makeRotationFromEuler(new Euler(turn.x * share, turn.y * share, turn.z * share)))
    .multiply(new Matrix4().makeTranslation(at.clone().negate()));

/** How far a crash has moved the carts that ran into each other. */
export function knocksOf({ end, moment, calm }: Shown): Partial<Record<PartId, Matrix4>> {
  if (!end?.crash) return {};
  const { parts, at } = end.crash;
  const share = calm ? 1 : knock(end.age);
  return Object.fromEntries(
    parts.flatMap((part, i) => {
      if (part !== 'tram' && part !== 'flour' && part !== 'boat') return [];
      const [, , z] = moment[part].at;
      return [[part, about(new Vector3(...at, z + 0.1), KNOCKED[i ? 1 : 0], share)]];
    }),
  );
}

const landed = ({ crane }: Moment): boolean => crane.crate[2] <= 0;

/** The pieces of one moving part now. A sack on the cart is the cart's, and a crate on the boat the boat's. */
function piecesOf(moment: Moment, part: PartId): readonly PieceName[] {
  if (part === 'flour' && moment.mill.sack === 1) return ['flour', 'sack'];
  return part === (landed(moment) ? 'boat' : 'crane') ? [...PARTS[part], 'crate'] : PARTS[part];
}

/** Where every piece stands in one picture, in the layout's axes. */
export function placedPieces(layout: Layout, shown: Shown): Record<PieceName, Matrix4> {
  const { moment } = shown;
  const { crane, sails, leaf, crate, arm, sack } = placesOf(layout, moment);
  const { boat } = moment;
  const all: Record<PieceName, Matrix4> = {
    ground: new Matrix4(),
    houses: new Matrix4(),
    station: new Matrix4(),
    bakery: new Matrix4(),
    light: new Matrix4(),
    mill: new Matrix4(),
    crane: new Matrix4(),
    signal: new Matrix4(),
    bridge: new Matrix4(),
    tram: onRails(moment.tram),
    flour: onRails(moment.flour),
    boat: stands(...boat.at, boat.faces),
    sack: placed(sack).multiply(stands(SACK.along, 0, SACK.up)),
    crate: placed(crate),
    leaf: placed(leaf),
    jib: placed(crane),
    sails: placed(sails),
    arm: placed(arm),
  };
  if (!shown.calm)
    for (const part of shown.strains) {
      const phase = 2 * Math.PI * SHAKES.perSecond * shown.seconds;
      const shaken = stands(SHAKES.wide * Math.sin(phase), SHAKES.wide * Math.cos(phase * 1.31), 0);
      for (const piece of piecesOf(moment, part)) all[piece].premultiply(shaken);
    }
  for (const [part, push] of Object.entries(knocksOf(shown)) as [PartId, Matrix4][])
    for (const piece of piecesOf(moment, part)) all[piece].premultiply(push);
  return all;
}

/** The card each piece is cut from now. The town is white, what moves is cream, and a colour always means something. */
export function papersOf({ end, lit, moment }: Shown): Record<PieceName, Paper> {
  const papers = Object.fromEntries(PIECES.map((piece) => [piece, 'cream'])) as Record<PieceName, Paper>;
  if (lit) for (const piece of piecesOf(moment, lit)) papers[piece] = 'amber';
  for (const [i, part] of end?.crash?.parts.entries() ?? [])
    for (const piece of part === 'crane' ? (['crate'] as const) : piecesOf(moment, part))
      papers[piece] = i ? 'red' : 'amber';
  // An amber boat under an amber crate is one lump.
  if (landed(moment)) papers.crate = 'cream';
  return papers;
}
