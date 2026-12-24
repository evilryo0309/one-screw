import { play } from '../src/rules/play.ts';
import { accidents } from '../town/accidents.ts';
import { boxesOf } from '../town/boxes.ts';
import { layout } from '../town/layout.ts';
import { momentOf } from '../town/moment.ts';

const [id, seconds] = process.argv.slice(2);
const accident = accidents.find((each) => each.id === id);
if (!accident)
  throw new Error(
    `usage: print-moment.ts <accident> <seconds>. Known: ${accidents.map((a) => a.id).join(', ')}`,
  );
const states = play(layout, accident).states;
const state = states[Math.min(Math.round(Number(seconds) * layout.clock.ticksPerSecond), states.length - 1)];
if (state) {
  const moment = momentOf(layout, accident, state);
  console.log(JSON.stringify({ ...moment, boxes: boxesOf(layout, moment) }));
}
