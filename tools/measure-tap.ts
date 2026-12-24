import { answers, PARTS } from '../src/rules/answers.ts';
import { play } from '../src/rules/play.ts';
import type { State } from '../src/rules/state.ts';
import type { Accident, PartId, Point } from '../src/rules/town.ts';
import { accidents } from '../town/accidents.ts';
import { layout, type View } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';
import { project, tapSize } from '../town/tap.ts';

const raise = ([x, y, z]: Point, by: number): Point => [x, y, z + by];

function middles(accident: Accident, state: State): Record<PartId, Point> {
  const { tram, flour, boat } = momentOf(layout, accident, state);
  const { movers, bridge, crane, mill, signal } = layout;
  return {
    tram: raise(tram.at, movers.tram.size[2] / 2),
    flour: raise(flour.at, movers.flour.size[2] / 2),
    boat: raise(boat.at, movers.boat.size[2] / 2),
    bridge: raise(bridge.hinge, bridge.frame[2] / 2),
    crane: raise(crane.at, crane.height / 2),
    mill: raise(mill.at, mill.height / 2),
    signal: raise(signal.at, signal.height / 2),
  };
}

/** Pixels from the middle of a part to the middle of the part nearest to it on the screen. */
function room(view: View, accident: Accident, state: State, part: PartId): number {
  const spots = middles(accident, state);
  const [x, y] = project(view, spots[part]);
  return Math.min(
    ...PARTS.filter((other) => other !== part).map((other) => {
      const [ox, oy] = project(view, spots[other]);
      return Math.hypot(ox - x, oy - y);
    }),
  );
}

for (const [name, view] of Object.entries(layout.views)) {
  console.log(`\n${name} ${view.screen.join(' x ')}`);
  for (const part of PARTS)
    console.log(`  ${part.padEnd(7)} smallest side ${tapSize(layout, view, part).toFixed(0)} px`);
  for (const accident of accidents) {
    const { states } = play(layout, accident);
    for (const { part, from, to } of answers(layout, accident)) {
      const least = Math.min(...states.slice(from, to + 1).map((state) => room(view, accident, state, part)));
      console.log(
        `  ${accident.id}: while ${part} is the answer, the nearest other part is ${least.toFixed(0)} px away`,
      );
    }
  }
}
