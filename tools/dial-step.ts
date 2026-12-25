/** One move goes no further than this, in radians, because a longer one would pass through the middle of the dial. */
const LONGEST = 0.5;
/**
 * Where the finger comes down, in radians clockwise from the top. A look may draw only a part of the round and put
 * something else beside it. Down and to the left of the middle every look has its dial.
 */
export const TOUCHES_DOWN = 3.6;
/** Seconds. The hand is there: the page shows hundredths, and a tick of the town is two of them. */
export const THERE = 0.011;
/** Seconds. A smaller move says little, because the page rounds what it shows. */
const TELLS = 0.03;

/**
 * Says how far a finger goes round a dial, in radians, to turn its hand by some seconds. A look may show its 20 s on
 * any part of the round, so what each move did decides how far the next one goes.
 */
export function learnDial(): (seconds: number) => number {
  let perRadian = 20 / (2 * Math.PI);
  let last: { readonly seconds: number; readonly by: number } | undefined;
  return (seconds) => {
    const went = last ? last.seconds - seconds : 0;
    if (last && Math.abs(went) >= TELLS && went / last.by > 0) perRadian = went / last.by;
    const by = Math.max(Math.min(seconds / perRadian, LONGEST), -LONGEST);
    last = { seconds, by };
    return by;
  };
}
