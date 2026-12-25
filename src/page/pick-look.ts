import type { Layout } from '../../town/layout.ts';
import type { Look } from '../play/look.ts';
import type { Language } from '../play/words.ts';

interface LookFile {
  openLook(canvas: HTMLCanvasElement, layout: Layout): Promise<Look>;
}
interface First {
  /** Missing for a look that only its address opens. */
  readonly place?: number;
  readonly name: Readonly<Record<Language, string>>;
  readonly colour: string;
  readonly ink: Look['ink'];
}
export interface Choice extends First {
  readonly place: number;
  /** Its folder, which is also its name in the address. */
  readonly id: string;
}

/** Every folder beside play/ with a look.ts in it is a look. It comes over the line only when somebody wants it. */
const looks = import.meta.glob<LookFile>(['../*/look.ts', '!../play/look.ts']);

/** What a player can choose from, in the order of the page. index.html says which one opens first. */
export const CHOICES: readonly Choice[] = Object.entries(
  import.meta.glob<First>('../*/first.json', { eager: true, import: 'default' }),
)
  .flatMap(([file, { place, ...first }]) =>
    place === undefined ? [] : [{ ...first, place, id: file.split('/')[1] ?? '' }],
  )
  .sort((a, b) => a.place - b.place);

export async function openLook(id: string, canvas: HTMLCanvasElement, layout: Layout): Promise<Look> {
  const file = await looks[`../${id}/look.ts`]?.();
  if (!file) throw new Error(`there is no look ${id}`);
  return file.openLook(canvas, layout);
}
