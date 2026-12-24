import type { Event as GameEvent, Touch } from '../play/game.ts';
import type { Look } from '../play/look.ts';
import type { Pointer } from './panel.ts';

/** How far out the dial shows that it can be grabbed, in dial radii. */
const GRABS = 1.15;

/** Turns fingers and the mouse on the canvas into events of the game. Returns where the last one was. */
export function watchFingers(
  canvas: HTMLCanvasElement,
  look: Look,
  send: (event: GameEvent) => void,
): () => Pointer {
  let last: Pointer = { x: 0, y: 0, mouse: true };
  const touch = (event: PointerEvent): Touch => {
    const { pointerId: id, clientX: x, clientY: y } = event;
    last = { x, y, mouse: event.pointerType === 'mouse' };
    return { id, ...last, dial: look.onDial(x, y), places: look.places() };
  };
  const held = new Set<number>();

  canvas.addEventListener('pointerdown', (event) => {
    if (event.button !== 0) return;
    held.add(event.pointerId);
    canvas.setPointerCapture(event.pointerId);
    send({ is: 'down', touch: touch(event) });
  });
  canvas.addEventListener('pointermove', (event) => {
    if (held.has(event.pointerId)) return send({ is: 'move', touch: touch(event) });
    if (event.pointerType !== 'mouse') return;
    const { x, y, dial, places } = touch(event);
    canvas.style.cursor = dial.far <= GRABS ? 'grab' : '';
    send({ is: 'hover', x, y, places });
  });
  const over = (is: 'up' | 'broken') => (event: PointerEvent) => {
    if (held.delete(event.pointerId)) send({ is, id: event.pointerId });
  };
  canvas.addEventListener('pointerup', over('up'));
  canvas.addEventListener('pointercancel', over('broken'));
  canvas.addEventListener('pointerleave', () => send({ is: 'away' }));
  canvas.addEventListener('contextmenu', (event) => event.preventDefault());
  return () => last;
}
