export type MoverId = 'tram' | 'flour' | 'boat';
export type MachineId = 'bridge' | 'crane' | 'mill' | 'signal';
export type PartId = MoverId | MachineId;

export type Point = readonly [x: number, y: number, z: number];

export type Until =
  | { readonly now: MachineId; readonly pose: 0 | 1 }
  | { readonly once: MachineId }
  | { readonly seconds: number }
  | { readonly departure: true };

export interface Stop {
  readonly name: string;
  readonly at: number;
  readonly until: Until;
  readonly job?: true;
}

/** Points sit at equal distances along the path, first to last. */
export interface Path {
  readonly length: number;
  readonly points: readonly Point[];
}

export interface Route {
  readonly path: Path;
  readonly stops: readonly Stop[];
}

export interface Mover {
  readonly lane: 'rail' | 'water';
  readonly speed: number;
  readonly bumpers: { readonly along: readonly number[]; readonly radius: number };
  /** The pose of the signal picks the route when the mover first leaves. */
  readonly routes: readonly Route[];
}

export interface Town {
  readonly clock: { readonly seconds: number; readonly ticksPerSecond: number };
  readonly movers: Readonly<Record<MoverId, Mover>>;
  readonly bridge: {
    readonly deck: { readonly x: readonly [number, number]; readonly y: readonly [number, number] };
    readonly clearAt: number;
  };
  readonly crane: {
    readonly swing: Path;
    readonly crateRadius: number;
    readonly plate: { readonly at: Point; readonly radius: number };
  };
}

export interface Move {
  readonly at: number;
  readonly to: 0 | 1;
  readonly takes: number;
}

export interface Cam {
  readonly starts: 0 | 1;
  readonly moves: readonly Move[];
}

export interface Accident {
  readonly id: string;
  readonly departures: Readonly<Partial<Record<MoverId, number>>>;
  readonly cams: Readonly<Record<MachineId, Cam>>;
}
