// Prints where every moving piece stands at one moment, for build.py.
// node looks/night-lanterns/print-places.ts <accident> <seconds> [part@seconds]
import { play } from '../../src/rules/play.ts';
import type { PartId } from '../../src/rules/town.ts';
import { accidents } from '../../town/accidents.ts';
import { layout } from '../../town/layout.ts';
import { momentOf } from '../../town/moment.ts';
import { placesOf } from '../../town/placing.ts';

const [id, seconds, screw] = process.argv.slice(2);
const accident = accidents.find((each) => each.id === id);
if (!accident) throw new Error(`no accident ${id}. Known: ${accidents.map((a) => a.id).join(', ')}`);
const { ticksPerSecond } = layout.clock;
const [part, from] = screw?.split('@') ?? [];
const run = play(
  layout,
  accident,
  part ? { part: part as PartId, tick: Math.round(Number(from) * ticksPerSecond) } : undefined,
);
const tick = Math.min(Math.round(Number(seconds) * ticksPerSecond), run.states.length - 1);
const state = run.states[tick];
if (!state) throw new Error(`no moment at ${seconds} s`);
const { tram, flour, boat } = state.movers;
console.log(
  JSON.stringify({
    seconds: tick / ticksPerSecond,
    places: placesOf(layout, momentOf(layout, accident, state)),
    served: [
      ...(tram.jobDone ? ['station'] : []),
      ...(flour.jobDone ? ['bakery'] : []),
      ...(boat.jobDone ? ['harbour light'] : []),
    ],
    ...(run.crash && { crashSeconds: (run.states.length - 1) / ticksPerSecond }),
    ...(run.crash && tick === run.states.length - 1 && { crash: run.crash }),
  }),
);
