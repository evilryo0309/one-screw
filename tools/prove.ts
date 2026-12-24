import { answers, faults, roomOf } from '../src/rules/answers.ts';
import { play } from '../src/rules/play.ts';
import { accidents } from '../town/accidents.ts';
import { layout } from '../town/layout.ts';

const seconds = (tick: number): string => (tick / layout.clock.ticksPerSecond).toFixed(2);

let unfair = 0;
for (const accident of accidents) {
  const run = play(layout, accident);
  const found = answers(layout, accident);
  const wrong = faults(layout, accident, found);
  unfair += wrong.length;
  console.log(`\n${accident.id}`);
  console.log(
    run.crash
      ? `  left alone: ${run.crash.parts.join(' and ')} crash at ${seconds(run.states.length - 1)} s`
      : `  left alone: ${run.end}`,
  );
  for (const answer of found)
    console.log(
      `  answer: ${answer.part} from ${seconds(answer.from)} to ${seconds(answer.to)} s, room ${roomOf(layout, answer)} s`,
    );
  console.log(wrong.length === 0 ? '  fair' : wrong.map((line) => `  NOT FAIR: ${line}`).join('\n'));
}
process.exitCode = unfair === 0 ? 0 : 1;
