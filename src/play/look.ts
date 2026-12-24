import type { Moment } from '../../town/moment.ts';
import type { MoverId, PartId } from '../rules/town.ts';

/*
 * All that a look has to offer. It draws and measures. It decides nothing, writes no words, makes no sound and keeps
 * no time. docs/PLAY.md tells what each thing has to look like.
 */

/** A place on the screen, in CSS pixels from the top left. */
export interface Spot {
  readonly x: number;
  readonly y: number;
  /** How far from here a finger still means this thing. 44 or more. */
  readonly reach: number;
}

export interface Look {
  /** Whether words over this look are dark or light. */
  readonly ink: 'dark' | 'light';
  /** Called at the start and whenever the window changes. */
  fit(width: number, height: number): void;
  /** Draws one frame. The same Shown always gives the same picture. */
  draw(shown: Shown): void;
  /** Called once per frame while nothing changes. True once the picture is as good as it gets. */
  rest(): boolean;
  /** Where things are in the last picture. A part's spot is its screw hole, and the reach of the dial is its radius. */
  places(): { readonly dial: Spot; readonly screw: Spot; readonly parts: Readonly<Record<PartId, Spot>> };
  /** The second under a point of the dial, and its distance from the middle in dial radii. */
  onDial(x: number, y: number): { readonly second: number; readonly far: number };
}

export interface Shown {
  /** Where every part is. */
  readonly moment: Moment;
  /** Where the hand of the dial is. */
  readonly seconds: number;
  /** Seconds on the dial: red for a crash, blue for the screw. */
  readonly marks: { readonly crash?: number; readonly screw?: number };
  readonly screw:
    | { readonly on: 'table' }
    | { readonly on: 'finger'; readonly x: number; readonly y: number }
    | { readonly on: 'part'; readonly part: PartId; readonly turned: number };
  readonly holes: boolean;
  /** The part under the finger, the mouse or the focus. */
  readonly lit?: PartId;
  /** The way the flour cart would take now, until it leaves. */
  readonly way?: 'quay' | 'west';
  /** Parts that want to go and are held. */
  readonly strains: readonly PartId[];
  /** Whose job is done: tram at the station, flour at the bakery, crate at the harbour light. */
  readonly served: Readonly<Record<MoverId, boolean>>;
  /** Only at the last moment of a run. */
  readonly end?: {
    /** Real seconds since the run ended. It stops at 1.5. */
    readonly age: number;
    /** Where the ring goes, in the layout's metres. */
    readonly crash?: { readonly parts: readonly [PartId, PartId]; readonly at: readonly [number, number] };
    readonly missing?: MoverId;
  };
  /** Reduced motion: nothing shakes and nothing blinks. */
  readonly calm: boolean;
}
