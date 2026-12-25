import { createHash } from 'node:crypto';

/** What must not leave the workshop, in a file or in a commit message. */
const PATTERNS: Readonly<Record<string, RegExp>> = {
  'a path of one computer':
    /(?:[a-z](?::|%3a)[\\/]+|(?<![\w.-])\/(?:mnt\/)?(?:[a-z]\/)?)(?:users|home)[\\/]+\w[^\s'"`<>)]*/gi,
  'a co-author': /^.*\bco-authored-by:.*$/gim,
  'a line of a tool': /\bgenerated with \[[^\]\n]*\]/gi,
  'the address of a session': /\/session_\w{8,}/gi,
};

/** The hash of a name that has to stay out. The name itself would be here for all to read. */
const NAMES: ReadonlySet<string> = new Set([
  '9c673157d3feffcf5aaee3fda9bc4859dc2b9f1e2ba7af495b19fe58bc93f689',
]);
const hashOf = (word: string): string => createHash('sha256').update(word.toLowerCase()).digest('hex');

/** All such text in a file of any kind, or in a commit message. */
export function privateText(content: Buffer, names = NAMES): string[] {
  // Pictures may hold text with two bytes for each letter.
  const text = content.toString('latin1').replaceAll('\0', '');
  const found = Object.entries(PATTERNS).flatMap(([what, pattern]) =>
    [...text.matchAll(pattern)].map(([hit]) => `${what}, ${hit}`),
  );
  for (const [, word = ''] of text.matchAll(/(?<![a-z\d])(?=([a-z]+-[a-z]+)(?![a-z\d]))/gi))
    if (names.has(hashOf(word))) found.push('a name that has to stay out');
  return found;
}
