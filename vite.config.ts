import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { defineConfig, type Plugin } from 'vite';
import { LINES } from './src/play/words.ts';

/** src/<look>/first.json: the page until the first picture, before any code is there. */
interface First {
  /** Its place in the row of looks. 1 is for a new visitor. A look without one opens only by its address. */
  readonly place?: number;
  /** The page and the bars of the browser. */
  readonly colour?: string;
  readonly ink?: 'dark' | 'light';
  /** Large files of the look that it always needs. The browser fetches them beside the code. */
  readonly early?: readonly string[];
}

/** Every look is in the table, so that one without a first.json does not get the files of another. */
function firsts(): Record<string, First> {
  const looks = readdirSync('src').filter((name) => name !== 'play' && existsSync(`src/${name}/look.ts`));
  return Object.fromEntries(
    looks.map((name) => {
      const file = `src/${name}/first.json`;
      return [name, existsSync(file) ? (JSON.parse(readFileSync(file, 'utf8')) as First) : {}];
    }),
  );
}

/** Writes that table, and the words for a page whose code does not arrive, into the short script in index.html. */
const firstLooks: Plugin = {
  name: 'first-looks',
  transformIndexHtml: {
    order: 'post',
    handler(html, { bundle }) {
      const built = new Map(
        Object.values(bundle ?? {}).flatMap((file) =>
          file.type === 'asset' ? file.originalFileNames.map((from) => [from, `./${file.fileName}`]) : [],
        ),
      );
      const addressOf = (file: string): string => {
        const address = bundle ? built.get(file) : `/${file}`;
        if (!address) throw new Error(`${file} is not in the built page`);
        return address;
      };
      const table = Object.fromEntries(
        Object.entries(firsts())
          .sort(
            ([, a], [, b]) => (a.place ?? Number.POSITIVE_INFINITY) - (b.place ?? Number.POSITIVE_INFINITY),
          )
          .map(([name, { early = [], colour, ink, place }]) => [
            name,
            { place, colour, ink, early: early.map((file) => addressOf(`src/${name}/${file}`)) },
          ]),
      );
      const { lost, again } = LINES;
      return html
        .replace("'%FIRST LOOKS%'", () => JSON.stringify(table))
        .replace("'%LOST WORDS%'", () => JSON.stringify({ lost, again }));
    },
  },
};

const escaped = (text: string): string => text.replaceAll('&', '&amp;').replaceAll('<', '&lt;');

/** The notices as a page, because a phone may offer NOTICES.md as a download. Tables lose what only lines them up. */
const notices: Plugin = {
  name: 'notices',
  generateBundle() {
    const text = readFileSync('public/NOTICES.md', 'utf8')
      .replace(/^\| -.*\n/gm, '')
      .replace(/^\|.*$/gm, (row) => row.replace(/ {2,}/g, ' '));
    this.emitFile({
      type: 'asset',
      fileName: 'notices.html',
      source: `<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Notices | One Screw</title>
    <link rel="icon" href="data:," />
    <style>
      pre { max-width: 80ch; margin: 24px auto; padding: 0 16px; font: 14px/1.5 system-ui, sans-serif; white-space: pre-wrap; overflow-wrap: anywhere; }
    </style>
  </head>
  <body>
    <pre>${escaped(text)}</pre>
  </body>
</html>
`,
    });
  },
};

export default defineConfig({
  base: './',
  build: { target: 'es2024', assetsInlineLimit: 0 },
  plugins: [firstLooks, notices],
});
