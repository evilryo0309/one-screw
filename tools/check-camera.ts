import { readFileSync } from 'node:fs';
import { answers, PARTS } from '../src/rules/answers.ts';
import { accidents } from '../town/accidents.ts';
import {
  crashSeen,
  isPlain,
  LEAST_SHARE,
  LEAST_SIDE,
  leastSeen,
  OPEN_AT_LEAST,
  outside,
  WALL,
} from '../town/judge-view.ts';
import { layout, type View } from '../town/layout.ts';
import { LEAST_TAP, tapSize } from '../town/tap.ts';

const own: Readonly<Record<string, View>> = layout.views;
const found = accidents.map((accident) => answers(layout, accident));
const NEEDS = ['screen', 'at', 'lookAt', 'fov', 'town'] as const;

/** The proposed cameras. What a proposal for a known screen leaves out, it takes from the plan's own view. */
function proposed(file: string | undefined): [name: string, view: View][] {
  if (!file) return Object.entries(own);
  const proposals = JSON.parse(readFileSync(file, 'utf8')) as Record<string, Partial<View>>;
  return Object.entries(proposals).map(([name, proposal]) => {
    const view = { ...own[name], ...proposal };
    const missing = NEEDS.filter((key) => view[key] === undefined);
    if (missing.length) {
      console.error(
        `${name} has no ${missing.join(', ')}. Only ${Object.keys(own).join(', ')} may leave some out.`,
      );
      process.exit(2);
    }
    return [name, view as View];
  });
}

const percent = (share: number): string => `${Math.round(share * 100)}%`;

/** One line per question, each with whether it holds. */
function* judge(view: View): Generator<[holds: boolean, line: string]> {
  const out = outside(layout, accidents, view);
  const cut = out.filter((piece) => piece !== WALL);
  yield [cut.length === 0, `leaves its part of the screen: ${cut.join(', ') || 'nothing'}`];
  for (const accident of accidents)
    for (const look of crashSeen(layout, accident, view))
      yield [
        isPlain(look),
        `${look.accident.padEnd(16)}${look.part.padEnd(7)}${percent(look.share).padStart(4)} open at ${look.at.toFixed(2)} s, ${Math.floor(look.side)} px or more`,
      ];
  const runs = accidents.flatMap((accident, i) => leastSeen(layout, accident, view, found[i]));
  for (const part of PARTS) {
    const tap = tapSize(layout, view, part);
    const least = runs.filter((look) => look.part === part).reduce((a, b) => (b.share < a.share ? b : a));
    yield [
      tap >= LEAST_TAP && least.share >= OPEN_AT_LEAST,
      `${part.padEnd(7)} tap ${String(Math.floor(tap)).padStart(3)} px, never less than ${percent(least.share)} open (${least.accident}, ${least.at.toFixed(1)} s)`,
    ];
  }
  if (out.includes(WALL)) yield [true, `the ${WALL} runs off the screen, which is allowed`];
}

console.log(
  `Two seconds before a crash until it, both things: ${percent(LEAST_SHARE)} open, ${LEAST_SIDE} px.`,
);
console.log(`Every part, always: tap ${LEAST_TAP} px, ${percent(OPEN_AT_LEAST)} open.`);
for (const [name, view] of proposed(process.argv[2])) {
  const lines = [...judge(view)];
  const holds = lines.every(([ok]) => ok);
  if (!holds) process.exitCode = 1;
  console.log(`\n${name} ${view.screen.join(' x ')}: ${holds ? 'holds' : 'does not hold'}`);
  for (const [ok, line] of lines) console.log(`  ${ok ? 'ok   ' : 'FAILS'} ${line}`);
}
