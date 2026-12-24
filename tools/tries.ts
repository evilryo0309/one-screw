import type { PartId } from '../src/rules/town.ts';

export interface Try {
  readonly part: PartId;
  /** Where the hand of the dial stands when the screw goes in. */
  readonly seconds: number;
}

/** For each accident some screws that do not help, each with its own ending, and then the one that saves the town. */
export const TRIES: readonly (readonly Try[])[] = [
  [
    { part: 'signal', seconds: 9 },
    { part: 'tram', seconds: 5 },
    { part: 'boat', seconds: 4 },
    { part: 'bridge', seconds: 6.5 },
  ],
  [
    { part: 'crane', seconds: 5 },
    { part: 'flour', seconds: 8.3 },
    { part: 'bridge', seconds: 5 },
    { part: 'flour', seconds: 5.5 },
  ],
  [
    { part: 'mill', seconds: 3 },
    { part: 'crane', seconds: 7.2 },
    { part: 'flour', seconds: 3 },
    { part: 'signal', seconds: 2.6 },
  ],
];
