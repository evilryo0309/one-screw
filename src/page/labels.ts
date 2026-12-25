import type { Language } from '../play/words.ts';

/** Words that nobody sees and a screen reader says. */
export const LABELS = {
  loading: { zh: '載入中', en: 'Loading' },
  dial: { zh: '時間轉盤', en: 'Time dial' },
  seconds: { zh: '{n} 秒', en: '{n} seconds' },
  parts: { zh: '把螺絲鎖進哪個零件', en: 'Put the screw into' },
  accidents: { zh: '意外', en: 'Accidents' },
  accident: { zh: '第 {n} 場', en: 'Accident {n}' },
  saved: { zh: '第 {n} 場，已救回', en: 'Accident {n}, saved' },
  look: { zh: '換外觀', en: 'Change the look' },
  sound: { zh: '聲音', en: 'Sound' },
} as const satisfies Record<string, Readonly<Record<Language, string>>>;

export const label = (key: keyof typeof LABELS, language: Language, n: string | number = ''): string =>
  LABELS[key][language].replace('{n}', `${n}`);
