import type { Language } from '../play/words.ts';
import { label } from './labels.ts';
import type { Choice } from './pick-look.ts';

export interface Chooser {
  open(): void;
  close(): void;
  /** Marks the look that is on the page. */
  mark(id: string): void;
  speak(language: Language): void;
}

/** One button that turns the row of buttons into the names of the looks, and back once a look is chosen. */
export function openChooser(choices: readonly Choice[], choose: (id: string) => void): Chooser {
  const header = document.querySelector('header') as HTMLElement;
  const row = document.getElementById('looks') as HTMLElement;
  row.role = 'group';
  const opener = document.getElementById('look') as HTMLButtonElement;
  const usual = [...header.children].filter((part): part is HTMLElement => part !== row);
  const names = choices.map(({ id, colour, ink, name }) => {
    const made = document.createElement('button');
    made.type = 'button';
    made.value = id;
    made.dataset.ink = ink;
    made.style.setProperty('--card', colour);
    made.addEventListener('click', () => {
      close();
      choose(id);
    });
    row.append(made);
    return { id, name, made };
  });

  const turn = (open: boolean): void => {
    row.hidden = !open;
    for (const part of usual) part.hidden = open;
  };
  const open = (): void => {
    turn(true);
    (names.find(({ made }) => made.ariaPressed === 'true') ?? names[0])?.made.focus();
  };
  const close = (): void => {
    if (row.hidden) return;
    const focused = row.contains(document.activeElement);
    turn(false);
    if (focused) opener.focus();
  };
  opener.addEventListener('click', open);
  row.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape') return;
    // Outside this row the same key takes the screw out.
    event.stopPropagation();
    close();
  });
  addEventListener(
    'pointerdown',
    ({ target }) => {
      if (!row.contains(target as Node)) close();
    },
    true,
  );

  return {
    open,
    close,
    mark(id) {
      for (const { id: own, made } of names) made.ariaPressed = `${own === id}`;
    },
    speak(language) {
      opener.ariaLabel = row.ariaLabel = label('look', language);
      for (const { name, made } of names) made.textContent = name[language];
    },
  };
}
