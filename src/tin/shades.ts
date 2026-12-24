import type { Layout } from '../../town/layout.ts';
import type { Moment } from '../../town/moment.ts';
import type { Shade } from './surfaces.ts';
import type { Laid } from './table.ts';
import { RIM } from './table.ts';

const DEGREE = Math.PI / 180;

export function movingShades(layout: Layout, moment: Moment): Shade[] {
  const { bridge, crane, movers } = layout;
  const cart = (id: 'tram' | 'flour' | 'boat', gap: number, high: number): Shade => {
    const { at, faces } = moment[id];
    const [long, wide] = movers[id].size;
    return {
      x: at[0],
      y: at[1],
      turn: faces * DEGREE,
      halfLong: long / 2 - 0.06,
      halfWide: wide / 2 - 0.06,
      corner: 0.2,
      bottom: at[2] + gap,
      top: at[2] + high,
    };
  };
  const [cx, cy, cz] = moment.crane.crate;
  const half = crane.crate.size[0] / 2;
  const lifted = moment.bridge * DEGREE;
  const span = (bridge.deck.x[1] - bridge.deck.x[0]) * Math.cos(lifted);
  const wide = bridge.deck.y[1] - bridge.deck.y[0];
  const box = { turn: 0, corner: 0.03 };
  return [
    cart('tram', 0.1, 0.8),
    cart('flour', 0.12, 0.6),
    cart('boat', 0, 0.45),
    { ...box, x: cx, y: cy, halfLong: half, halfWide: half, bottom: cz, top: cz + 0.5 },
    {
      ...box,
      x: bridge.hinge[0] + span / 2,
      y: bridge.hinge[1],
      halfLong: span / 2,
      halfWide: wide / 2,
      bottom: -0.08,
      top: Math.max(Math.sin(lifted), 0) * 1.2,
    },
  ];
}

/** The dial always lies on the table, and the screw only when nobody has it. */
export function tableShades({ dial, screw }: Laid, screwLies: boolean): Shade[] {
  const [x, y, z] = dial.at;
  const wide = dial.radius * RIM;
  const face = { x, y, turn: 0, halfLong: wide, halfWide: wide, corner: wide };
  const shades: Shade[] = [{ ...face, bottom: z, top: z + 0.3 * dial.radius }];
  if (!screwLies) return shades;
  const { at, size } = screw;
  const turn = screw.faces * DEGREE;
  shades.push({
    x: at[0] + Math.cos(turn) * 0.2 * size,
    y: at[1] + Math.sin(turn) * 0.2 * size,
    turn,
    halfLong: 0.72 * size,
    halfWide: 0.19 * size,
    corner: 0.15 * size,
    bottom: z + 0.05,
    top: z + 0.42 * size,
  });
  return shades;
}
