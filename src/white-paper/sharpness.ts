/** The most pixels for each css pixel. More cost a phone more than the eye gets. */
const STEPS = [2, 1.5, 1.2] as const;
/** Pictures that are looked at together, and the milliseconds from one to the next that are too long. */
const PICTURES = 40;
const SLOW = 22;
/** After a pause this long the town was standing still. */
const PAUSE = 250;
/** Fewer pixels have to make the pictures this much quicker, or they are not what holds the phone up. */
const HELPS = 0.85;

/** Finds how many pixels this phone can draw in time. */
export class Sharpness {
  #step = 0;
  #last = Number.NEGATIVE_INFINITY;
  #gaps: number[] = [];
  /** How long a picture took before the last step, while it is not known whether that step helped. */
  #before: number | undefined;
  #settled = false;

  ratio(device: number): number {
    return Math.min(device, STEPS[this.#step] ?? 1);
  }

  /** Takes note of a picture drawn at this time. True when the next ones get another number of pixels. */
  changesAt(now: number): boolean {
    const gap = now - this.#last;
    this.#last = now;
    if (this.#settled || gap > PAUSE) return false;
    this.#gaps.push(gap);
    if (this.#gaps.length < PICTURES) return false;
    const middle = this.#gaps.sort((a, b) => a - b)[PICTURES / 2] ?? 0;
    this.#gaps = [];
    if (this.#before !== undefined && middle > this.#before * HELPS) {
      this.#settled = true;
      this.#step--;
      return true;
    }
    this.#before = undefined;
    if (middle <= SLOW || this.#step === STEPS.length - 1) return false;
    this.#before = middle;
    this.#step++;
    return true;
  }
}
