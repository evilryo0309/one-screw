import type { Mover, MoverId, Path, Point, Town } from '../src/rules/town.ts';
import data from './layout.json' with { type: 'json' };

export type Range = readonly [low: number, high: number];
type Size = readonly [along: number, across: number, high: number];

export interface Building {
  readonly id: string;
  readonly at: Point;
  readonly size: Size;
  readonly faces: number;
}

export interface View {
  readonly screen: readonly [width: number, height: number];
  readonly at: Point;
  readonly lookAt: Point;
  /** The vertical angle of view, in degrees, as three.js wants it. */
  readonly fov: number;
  /** The part of the screen, in pixels from the top left, that the town has to itself. */
  readonly town: { readonly x: Range; readonly y: Range };
}

/** What town/layout.json holds. The rules read the Town in it, and Blender and the page read all of it. */
export interface Layout extends Town {
  readonly units: Readonly<Record<string, string>>;
  readonly tray: { readonly x: Range; readonly y: Range; readonly z: Range; readonly corner: number };
  readonly canal: {
    readonly x: Range;
    readonly y: Range;
    readonly water: number;
    readonly floor: number;
    readonly boatAt: Point;
  };
  readonly key: { readonly at: Point; readonly size: Size; readonly faces: number };
  readonly movers: Readonly<Record<MoverId, Mover & { readonly size: Size }>>;
  readonly bridge: Town['bridge'] & { readonly hinge: Point; readonly opensTo: number; readonly frame: Size };
  readonly crane: Town['crane'] & {
    readonly at: Point;
    readonly base: number;
    readonly height: number;
    readonly armFrom: number;
    readonly armTo: number;
    readonly crate: { readonly size: Size; readonly landsAt: number };
  };
  readonly mill: {
    readonly at: Point;
    readonly base: number;
    readonly height: number;
    readonly hub: Point;
    readonly faces: number;
    readonly sails: number;
    readonly secondsPerTurn: number;
  };
  readonly signal: {
    readonly at: Point;
    readonly height: number;
    readonly arm: number;
    readonly armFrom: number;
    readonly armTo: number;
    readonly faces: number;
  };
  readonly tracks: { readonly ring: Path; readonly tram: Path };
  readonly buildings: readonly Building[];
  readonly views: { readonly phone: View; readonly sideways: View; readonly desktop: View };
}

export const layout = data as unknown as Layout;
