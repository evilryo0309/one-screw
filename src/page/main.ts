import { layout } from '../../town/layout.ts';
import { type Event as GameEvent, next, start } from '../play/game.ts';
import { restless, shownOf } from '../play/shown.ts';
import { type Language, languageFor } from '../play/words.ts';
import { watchFingers } from './fingers.ts';
import { eventOf } from './keys.ts';
import { openPanel } from './panel.ts';
import { openLook } from './pick-look.ts';
import { keep, kept, type Store } from './saving.ts';
import { Speaker } from './sound.ts';
import { fillWhile } from './waiting.ts';

/** A clock that starts again after a rest has no last picture to count from. */
const FIRST_FRAME = 1 / 60;

const root = document.documentElement;
const canvas = document.querySelector('canvas') as HTMLCanvasElement;
const store = ((): Store | undefined => {
  try {
    return localStorage;
  } catch {
    return undefined;
  }
})();

const last = kept(store);
let language: Language = last.language ?? languageFor(navigator.language);
const speaker = new Speaker(last.sound);
const calm = matchMedia('(prefers-reduced-motion: reduce)');
let game = start({ saved: last.saved, calm: calm.matches });

const panel = openPanel((event) => send(event));
panel.speak(language);
panel.hear(speaker.on);
panel.write({ key: 'name' });
const bar = document.querySelector('progress') as HTMLProgressElement;
// The files of the look are asked for first, so that they arrive meanwhile.
setTimeout(() => speaker.open());
const look = await fillWhile(bar, () => openLook(canvas, layout)).catch((error: unknown) => {
  panel.write({ key: 'fail' });
  throw error;
});
root.dataset.ink = look.ink;

let asked = false;
let before: number | undefined;
let drawn = '';

const save = (): void => keep(store, { saved: game.saved, language, sound: speaker.on });
const send = (event: GameEvent): void => {
  const { saved } = game;
  game = next(game, event);
  for (const sound of game.sounds) speaker.play(sound, game.film.ending.missing);
  if (game.saved !== saved) save();
  ask();
};
const ask = (): void => {
  if (!asked) requestAnimationFrame(frame);
  asked = true;
};

function frame(now: number): void {
  asked = false;
  if (restless(game)) {
    send({ is: 'pass', seconds: before === undefined ? FIRST_FRAME : (now - before) / 1000 });
    before = now;
  } else before = undefined;
  const { doing } = game;
  speaker.purr(doing.is === 'running' || doing.is === 'opening' ? doing.speed : 0);

  const shown = shownOf(game);
  const wanted = JSON.stringify(shown);
  let rests = false;
  if (wanted !== drawn) {
    look.draw(shown);
    drawn = wanted;
  } else rests = look.rest();
  panel.show(game, shown, look.places(), pointer());
  root.dataset.rests = `${rests}`;
  if (!rests) ask();
}

const pointer = watchFingers(canvas, look, () => game, send);

addEventListener('keydown', (event) => {
  if (event.ctrlKey || event.altKey || event.metaKey) return;
  const meant = eventOf(event, event.target instanceof HTMLButtonElement);
  if (!meant) return;
  event.preventDefault();
  send(meant);
});
document.getElementById('language')?.addEventListener('click', () => {
  language = language === 'zh' ? 'en' : 'zh';
  panel.speak(language);
  save();
  ask();
});
document.getElementById('sound')?.addEventListener('click', () => {
  speaker.turn(!speaker.on);
  panel.hear(speaker.on);
  save();
});
for (const type of ['pointerup', 'click', 'keydown']) addEventListener(type, () => speaker.wake(), true);
document.addEventListener('visibilitychange', () => speaker.hush(document.hidden));
calm.addEventListener('change', () => send({ is: 'calm', calm: calm.matches }));
canvas.addEventListener('webglcontextrestored', () => location.reload());

new ResizeObserver(() => {
  look.fit(canvas.clientWidth, canvas.clientHeight);
  drawn = '';
  ask();
}).observe(canvas);
