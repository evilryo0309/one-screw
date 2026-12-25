import { accidents } from '../../town/accidents.ts';
import { type Game, type Event as GameEvent, nextOf } from '../play/game.ts';
import type { Look, Shown } from '../play/look.ts';
import { lineOf } from '../play/shown.ts';
import { type Language, LINES, type Line, PART_NAMES, phrases, say } from '../play/words.ts';
import { PARTS } from '../rules/answers.ts';
import { label } from './labels.ts';

/** How far over a finger, over a mouse or a hole, and over the tip of a carried screw a name stands, in pixels. */
const OVER = { finger: 62, spot: 34, tip: 74 };
const EDGE = 8;

export interface Pointer {
  readonly x: number;
  readonly y: number;
  readonly mouse: boolean;
}

export interface Panel {
  write(line: Line): void;
  show(game: Game, shown: Shown, places: ReturnType<Look['places']>, pointer: Pointer): void;
  speak(language: Language): void;
  hear(sound: boolean): void;
}

const byId = <T extends HTMLElement>(id: string): T => {
  const found = document.getElementById(id);
  if (!found) throw new Error(`the page has no #${id}`);
  return found as T;
};
const button = (parent: HTMLElement): HTMLButtonElement => {
  const made = document.createElement('button');
  made.type = 'button';
  parent.append(made);
  return made;
};
const middle = (node: HTMLElement, x: number, y: number): void => {
  node.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, -50%)`;
};
/** Writes only what is new, because a browser works for every write. */
const put = <T extends object, K extends keyof T>(node: T, key: K, value: T[K]): void => {
  if (node[key] !== value) node[key] = value;
};

/** All that lies over the canvas: the line of words, the buttons, and what a screen reader and the keys need. */
export function openPanel(send: (event: GameEvent) => void): Panel {
  const root = document.documentElement;
  const [dial, line, name] = [byId('dial'), byId('line'), byId('name')];
  const next = byId<HTMLButtonElement>('next');
  const parts = PARTS.map((part) => {
    const made = button(byId('parts'));
    made.addEventListener('focus', () => send({ is: 'focus', part }));
    made.addEventListener('blur', () => send({ is: 'focus' }));
    made.addEventListener('click', () => send({ is: 'place', part }));
    return { part, made };
  });
  const choices = accidents.map(({ id }, accident) => {
    const made = button(byId('accidents'));
    made.textContent = `${accident + 1}`;
    made.addEventListener('click', () => send({ is: 'choose', accident }));
    return { id, made };
  });
  let offered: number | undefined;
  next.addEventListener('click', () => {
    if (offered !== undefined) send({ is: 'choose', accident: offered });
  });
  let language: Language = 'en';

  let written = '';
  const write = (now: Line | undefined): void => {
    root.dataset.line = now?.key ?? '';
    const words = now ? say(now, language) : '';
    if (words === written) return;
    written = words;
    line.replaceChildren(
      ...phrases(words).map((phrase) => {
        const made = document.createElement('span');
        made.textContent = phrase;
        return made;
      }),
    );
  };

  const nameLit = (
    game: Game,
    lit: Shown['lit'],
    places: ReturnType<Look['places']>,
    pointer: Pointer,
  ): void => {
    put(name, 'textContent', lit ? PART_NAMES[lit][language] : '');
    if (!lit) return;
    const { doing } = game;
    const spot = places.parts[lit];
    const [x, y] =
      doing.is !== 'aiming'
        ? [spot.x, spot.y - OVER.spot]
        : doing.tip
          ? [doing.tip.x, doing.tip.y - OVER.tip]
          : [pointer.x, pointer.y - (pointer.mouse ? OVER.spot : OVER.finger)];
    const [wide, high] = [name.offsetWidth / 2 + EDGE, name.offsetHeight / 2 + EDGE];
    middle(
      name,
      Math.min(Math.max(x, wide), root.clientWidth - wide),
      Math.min(Math.max(y, high), root.clientHeight - name.offsetTop - high),
    );
  };

  return {
    write,
    show(game, { seconds, lit }, places, pointer) {
      root.dataset.state = game.doing.is;
      root.dataset.accident = `${game.accident + 1}`;
      write(lineOf(game));

      put(dial, 'ariaValueNow', seconds.toFixed(2));
      put(dial, 'ariaValueMax', (game.film.last / 50).toFixed(2));
      put(dial, 'ariaValueText', label('seconds', language, seconds.toFixed(1)));
      put(dial.style, 'width', `${2 * places.dial.reach}px`);
      put(dial.style, 'height', `${2 * places.dial.reach}px`);
      middle(dial, places.dial.x, places.dial.y);

      for (const { part, made } of parts) middle(made, places.parts[part].x, places.parts[part].y);
      for (const [i, { id, made }] of choices.entries()) {
        const saved = game.saved.includes(id);
        put(made, 'className', saved ? 'saved' : '');
        put(made, 'ariaPressed', `${i === game.accident}`);
        put(made, 'ariaLabel', label(saved ? 'saved' : 'accident', language, i + 1));
      }
      offered = nextOf(game);
      put(next, 'hidden', offered === undefined);
      middle(next, places.screw.x, places.screw.y);
      nameLit(game, lit, places, pointer);
    },
    speak(to) {
      language = to;
      root.lang = to === 'zh' ? 'zh-Hant' : 'en';
      byId('loading').ariaLabel = label('loading', to);
      dial.ariaLabel = label('dial', to);
      next.textContent = LINES.next[to];
      byId('again').textContent = LINES.again[to];
      byId('language').textContent = to === 'zh' ? 'EN' : '中';
      byId('language').lang = to === 'zh' ? 'en' : 'zh-Hant';
      byId('language').ariaLabel = to === 'zh' ? 'English' : '中文';
      byId('notices').textContent = to === 'zh' ? '授權' : 'Notices';
      byId('sound').ariaLabel = label('sound', to);
      for (const { part, made } of parts) made.ariaLabel = PART_NAMES[part][to];
      for (const [id, key] of [
        ['parts', 'parts'],
        ['accidents', 'accidents'],
      ] as const) {
        byId(id).role = 'group';
        byId(id).ariaLabel = label(key, to);
      }
    },
    hear: (sound) => put(byId('sound'), 'ariaPressed', `${sound}`),
  };
}
