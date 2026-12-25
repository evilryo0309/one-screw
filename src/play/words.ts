import type { PartId } from '../rules/town.ts';
import type { EndingLine } from './film.ts';

export type Language = 'zh' | 'en';
type Words = Readonly<Record<Language, string>>;

export type LineKey =
  | 'name'
  | 'turn'
  | 'pick'
  | 'use'
  | 'miss'
  | 'late'
  | 'take'
  | 'all'
  | 'next'
  | 'lost'
  | 'again'
  | 'fail'
  | EndingLine;

export interface Line {
  readonly key: LineKey;
  /** The part that the line talks about, if it names one. */
  readonly part?: PartId;
}

export const PART_NAMES: Readonly<Record<PartId, Words>> = {
  tram: { zh: '電車', en: 'tram' },
  flour: { zh: '麵粉車', en: 'flour cart' },
  boat: { zh: '小船', en: 'boat' },
  bridge: { zh: '橋', en: 'bridge' },
  crane: { zh: '吊車', en: 'crane' },
  mill: { zh: '風車', en: 'mill' },
  signal: { zh: '號誌', en: 'signal' },
};

export const LINES: Readonly<Record<LineKey, Words>> = {
  name: { zh: '一根螺絲', en: 'One Screw' },
  turn: { zh: '把時間轉回去', en: 'Turn time back' },
  pick: { zh: '鎖住一個零件，讓大家都到', en: 'Stop one part. Everyone must arrive.' },
  use: { zh: '拖到零件上，或直接點零件', en: 'Drag it onto a part, or tap the part.' },
  miss: { zh: '沒對準零件，再試一次', en: 'It missed every part. Try again.' },
  late: { zh: '太晚了，再往回轉', en: 'Too late. Turn back.' },
  take: { zh: '點一下小鎮，拿回螺絲', en: 'Tap the town to take the screw back' },
  all: { zh: '三場都救回來了', en: 'All three saved' },
  next: { zh: '下一場', en: 'Next' },
  lost: { zh: '小鎮沒有送到', en: 'The town did not arrive' },
  again: { zh: '再試一次', en: 'Try again' },
  fail: { zh: '這個瀏覽器畫不出小鎮', en: 'This browser could not draw the town' },
  'tram.tram': { zh: '沒撞，可是電車到不了站', en: 'No crash, but the tram never came.' },
  'tram.crash': { zh: '太晚了，麵粉車撞上來', en: 'Too late. The flour cart hit it.' },
  'flour.flour': { zh: '沒撞，可是今天沒麵包', en: 'No crash, but no bread today.' },
  'flour.crash': { zh: '停在電車的路上，被撞了', en: "It stopped in the tram's way." },
  'flour.boat': { zh: '麵粉車擋著，吊車不敢動', en: "The cart stood in the crane's way." },
  'boat.boat': { zh: '沒撞，可是燈塔等不到木箱', en: 'No crash, but the crate never came.' },
  'boat.crash': { zh: '橋放下來，壓到船了', en: 'The bridge came down on the boat.' },
  'bridge.tram': { zh: '橋沒放平，電車還在等', en: 'The bridge is not flat. The tram waits.' },
  'bridge.crash': { zh: '橋不夠高，船撞上去了', en: 'The bridge was too low for the boat.' },
  'crane.boat': { zh: '木箱沒放下，船還在等', en: 'The crate never landed. The boat waits.' },
  'crane.crash': { zh: '麵粉車撞上吊著的木箱', en: 'The cart hit the hanging crate.' },
  'mill.flour': { zh: '麵粉沒掉下來，車還在等', en: 'No flour fell. The cart still waits.' },
  'same.never': { zh: '跟{part}沒關係', en: 'The {part} had nothing to do with it.' },
  'same.moment': { zh: '這一刻沒用，照樣撞', en: 'Not at this moment. Same crash.' },
  'saved.bridge': { zh: '橋不再升起，大家都到了', en: 'The bridge stayed flat. Everyone arrived.' },
  'saved.flour': { zh: '它的事做完了，大家都到了', en: 'Its job was done. Everyone arrived.' },
  'saved.signal': { zh: '先去麵包店，大家都到了', en: 'Bakery first. Everyone arrived.' },
};

export const say = ({ key, part }: Line, language: Language): string =>
  LINES[key][language].replace('{part}', part ? PART_NAMES[part][language] : '');

/** The language for a browser that asks for this one. */
export const languageFor = (asked: string): Language => (/^zh\b/i.test(asked) ? 'zh' : 'en');

/** The language that an address asks for, if the game has it. */
export function languageIn(asked: string | null): Language | undefined {
  const [found] = /^(?:zh|en)\b/i.exec(asked ?? '') ?? [];
  return found?.toLowerCase() as Language | undefined;
}

/** The pieces that a line should break between, when it has to break. */
export const phrases = (words: string): string[] => words.match(/[^.，]+[.，]?\s*/g) ?? [];
