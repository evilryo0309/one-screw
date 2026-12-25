import { accidents } from '../../town/accidents.ts';
import type { Language } from '../play/words.ts';

const KEY = 'one-screw';

export type Store = Pick<Storage, 'getItem' | 'setItem'>;

export interface Entry {
  readonly saved: readonly string[];
  /** Missing until the player has chosen one. */
  readonly language?: Language;
  readonly sound: boolean;
  /** Missing until the player has chosen one. The script in index.html reads it before any code is there. */
  readonly look?: string;
}

function parsed(store: Store | undefined): Record<string, unknown> {
  try {
    const entry: unknown = JSON.parse(store?.getItem(KEY) ?? '{}');
    return typeof entry === 'object' && entry !== null ? { ...entry } : {};
  } catch {
    return {};
  }
}

/** What the last visit left. Whatever is missing or makes no sense counts as empty. */
export function kept(store: Store | undefined): Entry {
  const { saved, language, sound, look } = parsed(store);
  const list: readonly unknown[] = Array.isArray(saved) ? saved : [];
  return {
    saved: accidents.map(({ id }) => id).filter((id) => list.includes(id)),
    ...((language === 'zh' || language === 'en') && { language }),
    sound: sound !== false,
    ...(typeof look === 'string' && { look }),
  };
}

/** A browser may refuse to keep anything, in a private window or when it is full. The game goes on without it. */
export function keep(store: Store | undefined, entry: Entry): void {
  try {
    store?.setItem(KEY, JSON.stringify(entry));
  } catch {}
}
