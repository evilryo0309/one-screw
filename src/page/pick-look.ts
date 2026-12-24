import type { Layout } from '../../town/layout.ts';
import type { Look } from '../play/look.ts';

interface LookFile {
  openLook(canvas: HTMLCanvasElement, layout: Layout): Promise<Look>;
}

/** Every folder beside play/ with a look.ts in it is a look, and ?look= names it. */
const looks = import.meta.glob<LookFile>(['../*/look.ts', '!../play/look.ts']);

export async function openLook(canvas: HTMLCanvasElement, layout: Layout): Promise<Look> {
  const wanted = looks[`../${new URLSearchParams(location.search).get('look')}/look.ts`];
  const file = await (wanted ?? looks['../tin/look.ts'])?.();
  if (!file) throw new Error('there is no look to open');
  return file.openLook(canvas, layout);
}
