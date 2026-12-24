import type { Accident } from '../src/rules/town.ts';

export const accidents = [
  {
    id: 'the second lift',
    departures: { tram: 5.3 },
    cams: {
      crane: { starts: 0, moves: [{ at: 0.3, to: 1, takes: 1.6 }] },
      bridge: {
        starts: 0,
        moves: [
          { at: 1.9, to: 1, takes: 0.8 },
          { at: 5.2, to: 0, takes: 0.8 },
          { at: 7.6, to: 1, takes: 0.8 },
          { at: 9.9, to: 0, takes: 0.8 },
        ],
      },
      mill: { starts: 0, moves: [{ at: 8.5, to: 1, takes: 0.5 }] },
      signal: { starts: 0, moves: [{ at: 11, to: 1, takes: 0.6 }] },
    },
  },
  {
    id: 'the late boat',
    departures: { tram: 10 },
    cams: {
      mill: { starts: 0, moves: [{ at: 0, to: 1, takes: 0.5 }] },
      signal: { starts: 1, moves: [{ at: 3, to: 0, takes: 0.6 }] },
      crane: { starts: 0, moves: [{ at: 9.9, to: 1, takes: 1.6 }] },
      bridge: {
        starts: 0,
        moves: [
          { at: 11.6, to: 1, takes: 0.8 },
          { at: 14.8, to: 0, takes: 0.8 },
        ],
      },
    },
  },
  {
    id: 'the low crate',
    departures: { tram: 0.5 },
    cams: {
      signal: {
        starts: 0,
        moves: [
          { at: 1, to: 1, takes: 0.6 },
          { at: 3.6, to: 0, takes: 0.6 },
        ],
      },
      mill: { starts: 0, moves: [{ at: 4.1, to: 1, takes: 0.5 }] },
      crane: { starts: 0, moves: [{ at: 5.5, to: 1, takes: 2 }] },
      bridge: {
        starts: 0,
        moves: [
          { at: 7.5, to: 1, takes: 0.8 },
          { at: 11, to: 0, takes: 0.8 },
        ],
      },
    },
  },
] as const satisfies readonly Accident[];
