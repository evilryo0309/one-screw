import type { Event as GameEvent } from '../play/game.ts';

const back = (seconds: number): GameEvent => ({ is: 'nudge', seconds: -seconds });
const on = (seconds: number): GameEvent => ({ is: 'nudge', seconds });

/** What a key means to the game. Everything else belongs to the browser. */
export function eventOf(
  { key, shiftKey }: Pick<KeyboardEvent, 'key' | 'shiftKey'>,
  onButton: boolean,
): GameEvent | undefined {
  const step = shiftKey ? 1 : 0.1;
  switch (key) {
    case 'ArrowLeft':
    case 'ArrowDown':
      return back(step);
    case 'ArrowRight':
    case 'ArrowUp':
      return on(step);
    case 'PageDown':
      return back(1);
    case 'PageUp':
      return on(1);
    case 'Home':
      return { is: 'first' };
    case 'End':
      return { is: 'last' };
    case ' ':
      return onButton ? undefined : { is: 'run' };
    case 'Backspace':
    case 'Escape':
      return { is: 'take out' };
    default:
      return undefined;
  }
}
