import type { Path, Point } from '../src/rules/town.ts';

export interface Corner {
  readonly x: number;
  readonly y: number;
  /** The radius of the curve that rounds this corner. Without one the corner is sharp. */
  readonly r?: number;
}

type Spot = readonly [x: number, y: number];

interface Piece {
  readonly length: number;
  at(s: number): Spot;
}

const SPACING = 0.1;

/** To a tenth of a millimetre, so the file is the same on every machine. */
export const round = (value: number): number => Math.round(value * 1e4) / 1e4 || 0;

const line = (from: Spot, to: Spot): Piece => {
  const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
  const at = (s: number): Spot => {
    const f = length === 0 ? 0 : s / length;
    return [from[0] + (to[0] - from[0]) * f, from[1] + (to[1] - from[1]) * f];
  };
  return { length, at };
};

const curve = (from: Spot, heading: number, turn: number, r: number): Piece => {
  const side = Math.sign(turn);
  const middle: Spot = [from[0] - Math.sin(heading) * r * side, from[1] + Math.cos(heading) * r * side];
  const at = (s: number): Spot => {
    const now = heading + (s / r) * side;
    return [middle[0] + Math.sin(now) * r * side, middle[1] - Math.cos(now) * r * side];
  };
  return { length: r * Math.abs(turn), at };
};

function piecesOf(corners: readonly Corner[]): Piece[] {
  const [first, ...rest] = corners;
  if (!first || rest.length === 0) throw new Error('a path needs two corners');
  const pieces: Piece[] = [];
  let pen: Spot = [first.x, first.y];
  for (const [i, { x, y, r = 0 }] of rest.entries()) {
    const after = rest[i + 1] ?? { x, y };
    const heading = Math.atan2(y - pen[1], x - pen[0]);
    const leaving = rest[i + 1] ? Math.atan2(after.y - y, after.x - x) : heading;
    const turn = Math.atan2(Math.sin(leaving - heading), Math.cos(leaving - heading));
    const cut = r * Math.tan(Math.abs(turn) / 2);
    const enter: Spot = [x - Math.cos(heading) * cut, y - Math.sin(heading) * cut];
    pieces.push(line(pen, enter));
    if (cut > 0) pieces.push(curve(enter, heading, turn, r));
    pen = [x + Math.cos(leaving) * cut, y + Math.sin(leaving) * cut];
  }
  return pieces;
}

export function layPath(corners: readonly Corner[], z = 0): Path {
  const pieces = piecesOf(corners);
  const length = pieces.reduce((sum, piece) => sum + piece.length, 0);
  const steps = Math.max(1, Math.round(length / SPACING));
  const spot = (s: number): Spot => {
    let left = s;
    for (const piece of pieces) {
      if (left <= piece.length) return piece.at(left);
      left -= piece.length;
    }
    return pieces.at(-1)?.at(pieces.at(-1)?.length ?? 0) ?? [0, 0];
  };
  const points = Array.from({ length: steps + 1 }, (_, i): Point => {
    const [x, y] = spot((length * i) / steps);
    return [round(x), round(y), z];
  });
  return { length: round(length), points };
}
