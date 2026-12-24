import type { Layout } from './layout.ts';

/** JSON with one point, size or range to a line, so a diff shows what moved. */
export const layoutText = (layout: Layout): string =>
  `${JSON.stringify(layout, null, 2).replace(/\[\s+(-?[\d.]+(?:,\s+-?[\d.]+)*)\s+\]/g, (_, list: string) => `[${list.replace(/\s+/g, ' ')}]`)}\n`;
