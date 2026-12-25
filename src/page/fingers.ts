import type { Game, Event as GameEvent, Touch } from '../play/game.ts';
import type { Look } from '../play/look.ts';
import type { Pointer } from './panel.ts';

/** How far out the dial shows that it can be grabbed, in dial radii. */
const GRABS = 1.15;

/**
 * Two fingers may zoom the page anywhere, for who needs it larger. But a second finger does nothing while the first
 * moves the dial or the screw. On a page that is large already they always may, or the dial could fill it for good.
 */
const zooms = ({ doing }: Game): boolean =>
  (visualViewport?.scale ?? 1) > 1 ||
  !(doing.is === 'turning' || (doing.is === 'aiming' && doing.tip !== undefined));

/** Keeps the page from zooming at the wrong moment. */
export function guardZoom(now: () => Game): void {
  for (const type of ['touchstart', 'touchmove'] as const)
    addEventListener(
      type,
      (event) => {
        if (event.touches.length > 1 && event.cancelable && !zooms(now())) event.preventDefault();
      },
      { capture: true, passive: false },
    );
}

/** Turns fingers and the mouse on the canvas into events of the game. Returns where the last one was. */
export function watchFingers(
  canvas: HTMLCanvasElement,
  look: Look,
  send: (event: GameEvent) => void,
): () => Pointer {
  let last: Pointer = { x: 0, y: 0, mouse: true };
  const touch = (event: PointerEvent): Touch => {
    // The page may have something above the game, and a look counts from the corner of its canvas.
    const { left, top } = canvas.getBoundingClientRect();
    const { pointerId: id } = event;
    const [x, y] = [event.clientX - left, event.clientY - top];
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
