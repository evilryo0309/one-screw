import { layout } from '../../town/layout.ts';
import { type Event as GameEvent, next, start } from '../play/game.ts';
import type { Look } from '../play/look.ts';
import { restless, shownOf } from '../play/shown.ts';
import { type Language, languageFor, languageIn } from '../play/words.ts';
import { openChooser } from './chooser.ts';
import { guardZoom, watchFingers } from './fingers.ts';
import { eventOf } from './keys.ts';
import { openPanel } from './panel.ts';
import { CHOICES, openLook } from './pick-look.ts';
import { keep, kept, type Store } from './saving.ts';
import { Speaker } from './sound.ts';
import { fillWhile } from './waiting.ts';

/** A clock that starts again after a rest has no last picture to count from. */
const FIRST_FRAME = 1 / 60;
/** The old look is gone from the page after so many milliseconds. page.css fades the new one in. */
const FADES = 450;

const root = document.documentElement;
// index.html has said so already, and a game without its stylesheet would write over those words.
if (root.dataset.line === 'lost') throw new Error('the page did not arrive whole');
let canvas = document.querySelector('canvas') as HTMLCanvasElement;
const store = ((): Store | undefined => {
  try {
    return localStorage;
  } catch {
    return undefined;
  }
})();

const last = kept(store);
let language: Language =
  languageIn(new URLSearchParams(location.search).get('lang')) ??
  last.language ??
  languageFor(navigator.language);
const speaker = new Speaker(last.sound);
const calm = matchMedia('(prefers-reduced-motion: reduce)');
let game = start({ saved: last.saved, calm: calm.matches });

/** Whether this browser draws at all. The canvas of a look that failed may be used up, so this asks a new one. */
const canDraw = (): boolean => document.createElement('canvas').getContext('webgl2') !== null;
/** Writes a choice into the address, so that a reload, or a copy of the address, opens what is on the page. */
const writeAddress = (name: string, value: string): void => {
  const address = new URL(location.href);
  address.searchParams.set(name, value);
  history.replaceState(history.state, '', address);
};

const panel = openPanel((event) => send(event));
const chooser = openChooser(CHOICES, (id) => void fetchLook(id));
chooser.mark(root.dataset.look ?? '');
panel.speak(language);
chooser.speak(language);
panel.hear(speaker.on);
panel.write({ key: 'name' });
const bar = document.querySelector('progress') as HTMLProgressElement;
// The files of the look are asked for first, so that they arrive meanwhile.
setTimeout(() => speaker.open());
let onPage = root.dataset.look ?? '';
let look = await fillWhile(bar, () => openLook(onPage, canvas, layout)).catch((error: unknown) => {
  panel.write({ key: canDraw() ? 'lost' : 'fail' });
  throw error;
});
root.dataset.ink = look.ink;

let asked = false;
let before: number | undefined;
let drawn = '';

let { look: chosen } = last;
const save = (): void =>
  keep(store, { saved: game.saved, language, sound: speaker.on, ...(chosen && { look: chosen }) });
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
  if (coming?.look && !game.finger) changeLook(coming.id, coming.canvas, coming.look);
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

/** The look that the player has chosen, until it is on the page. It has its own canvas, over the one in use. */
let coming: { readonly id: string; readonly canvas: HTMLCanvasElement; look?: Look } | undefined;

/** Phones allow only a few canvases that draw, so one that is done gives its memory back at once. */
const discard = (done: HTMLCanvasElement): void => {
  done.remove();
  done.getContext('webgl2')?.getExtension('WEBGL_lose_context')?.loseContext();
};
/** A look that is still being built needs its canvas until it is done. fetchLook takes that one away. */
const forget = (): void => {
  if (coming?.look) discard(coming.canvas);
  coming = undefined;
  root.dataset.coming = '';
};

/** Gets another look ready while the game goes on in the one on the page. */
async function fetchLook(id: string): Promise<void> {
  forget();
  if (id === onPage) return;
  const over = canvas.cloneNode() as HTMLCanvasElement;
  over.className = 'coming';
  canvas.after(over);
  const wish: typeof coming = { id, canvas: over };
  coming = wish;
  root.dataset.coming = 'loading';
  try {
    const ready = await openLook(id, over, layout);
    if (coming !== wish) return discard(over);
    wish.look = ready;
    root.dataset.coming = 'ready';
    ask();
  } catch (error) {
    console.info(`the look ${id} did not open`, error);
    discard(over);
    if (coming !== wish) return;
    forget();
    chooser.open();
  }
}

/** The new look draws the very moment that the old one shows, so a try goes on as if nothing had happened. */
function changeLook(id: string, to: HTMLCanvasElement, ready: Look): void {
  const old = canvas;
  setTimeout(() => discard(old), FADES);
  [canvas, look, onPage, chosen, drawn, coming] = [to, ready, id, id, '', undefined];
  canvas.className = '';
  watchCanvas();
  const colour = CHOICES.find((choice) => choice.id === id)?.colour ?? '';
  Object.assign(root.dataset, { look: id, ink: look.ink, coming: '' });
  root.style.background = colour;
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', colour);
  chooser.mark(id);
  if (new URLSearchParams(location.search).has('look')) writeAddress('look', id);
  save();
}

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
  chooser.speak(language);
  writeAddress('lang', language);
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
guardZoom(() => game);

const resized = new ResizeObserver(() => {
  look.fit(canvas.clientWidth, canvas.clientHeight);
  drawn = '';
  ask();
});
let pointer: ReturnType<typeof watchFingers>;
function watchCanvas(): void {
  pointer = watchFingers(canvas, look, send);
  canvas.addEventListener('webglcontextrestored', () => location.reload());
  resized.disconnect();
  resized.observe(canvas);
}
watchCanvas();
