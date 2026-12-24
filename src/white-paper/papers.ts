/** The papers of the look, by the numbers that looks/white-paper/live.py writes into the models. */
export const PAPERS = [
  'white',
  'cream',
  'red',
  'amber',
  'dark',
  'shade',
  'lacquer',
  'page',
  'blue',
  'glass',
  'ink',
] as const;
export type Paper = (typeof PAPERS)[number];
/** Added to a paper's number where the knife went through and the core of the card shows. */
export const CUT = 16;

export type Colour = readonly [r: number, g: number, b: number];

/** How much light each paper throws back, not how it looks on a screen. */
export const COLOURS: Readonly<Record<Paper, Colour>> = {
  white: [0.87, 0.86, 0.84],
  cream: [0.885, 0.765, 0.53],
  red: [0.82, 0.045, 0.008],
  amber: [0.98, 0.33, 0.008],
  dark: [0.012, 0.012, 0.014],
  shade: [0.2, 0.2, 0.205],
  lacquer: [1, 0.36, 0.02],
  page: [0.87, 0.86, 0.84],
  blue: [0.03, 0.13, 0.62],
  glass: [0.26, 0.26, 0.27],
  ink: [0.05, 0.05, 0.06],
};
/** White card has a core of brown board. It draws a thin line round everything that was cut. */
const CORE: Colour = [0.66, 0.56, 0.43];

const mixed = (a: Colour, b: Colour, f: number): Colour => [
  a[0] + (b[0] - a[0]) * f,
  a[1] + (b[1] - a[1]) * f,
  a[2] + (b[2] - a[2]) * f,
];

export const cutOf = (paper: Paper): Colour =>
  paper === 'white' || paper === 'page'
    ? CORE
    : paper === 'dark'
      ? COLOURS.dark
      : mixed(COLOURS[paper], CORE, 0.12);
