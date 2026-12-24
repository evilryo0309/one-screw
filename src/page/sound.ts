import type { Sound } from '../play/sounds.ts';
import { MOVERS } from '../rules/state.ts';
import type { MoverId } from '../rules/town.ts';

/** One bell for each job. Together they make a chord, and a job undone leaves a hole in it. */
const BELLS: Readonly<Record<MoverId, number>> = { tram: 784, flour: 988, boat: 1175 };
const BELL = [
  { times: 1, loud: 1, rings: 1.3 },
  { times: 2.01, loud: 0.35, rings: 0.8 },
  { times: 2.76, loud: 0.4, rings: 0.45 },
  { times: 5.4, loud: 0.18, rings: 0.2 },
];
/** A dropped tin lid: tones that do not belong together. */
const TIN = [
  { times: 1, loud: 0.8, rings: 0.5 },
  { times: 1.51, loud: 0.7, rings: 0.75 },
  { times: 2.27, loud: 0.7, rings: 0.9 },
  { times: 3.42, loud: 0.5, rings: 0.6 },
  { times: 4.93, loud: 0.45, rings: 0.4 },
  { times: 7.7, loud: 0.3, rings: 0.25 },
];

/** What every sound is made of. Pitches in Hz, times in seconds. */
interface Kit {
  readonly click: (pitch: number, loud: number, after?: number) => void;
  readonly ring: (pitch: number, tones: typeof BELL, loud: number, after?: number) => void;
  readonly thud: (after?: number) => void;
  readonly hiss: (loud: number, lasts: number) => void;
}

const SOUNDS: Readonly<Record<Sound, (kit: Kit, missing?: MoverId) => void>> = {
  tick: ({ click }) => click(2600, 0.22),
  tock: ({ click }) => click(1750, 0.22),
  past: ({ click }) => click(1200, 0.4),
  strain: ({ click }) => click(620, 0.35),
  clack: ({ click }) => {
    click(900, 0.7);
    click(1500, 0.5, 0.045);
  },
  drive: ({ click, thud }) => {
    click(1500, 0.6);
    click(1350, 0.6, 0.13);
    click(1200, 0.6, 0.26);
    thud(0.42);
  },
  out: ({ click }) => {
    click(1200, 0.6);
    click(1500, 0.6, 0.09);
    click(1900, 0.6, 0.18);
  },
  tink: ({ ring }) => ring(2637, [{ times: 1, loud: 1, rings: 0.9 }], 0.22),
  crash: ({ ring, thud, hiss }) => {
    hiss(0.36, 0.35);
    ring(311, TIN, 0.35);
    ring(392, TIN, 0.16, 0.13);
    thud();
  },
  station: ({ ring }) => ring(BELLS.tram, BELL, 0.26),
  bakery: ({ ring }) => ring(BELLS.flour, BELL, 0.26),
  light: ({ ring }) => ring(BELLS.boat, BELL, 0.26),
  end: ({ ring }, missing) => {
    for (const [i, id] of MOVERS.entries())
      if (id !== missing) ring(BELLS[id], BELL, 0.2, missing ? i * 0.22 : 0.35);
  },
};

const LOUDNESS = 0.55;
/** Teeth of the clockwork that pass in one second of the town. */
const TEETH = 11;
const PURRS = 0.1;

/**
 * Makes every sound of the game by code. No browser lets it sound before the first touch, but it is made with the page:
 * to open the loudspeaker stops the page for up to 0.2 s, and while the town loads nobody sees that.
 */
export class Speaker {
  #on: boolean;
  #woken = false;
  #context?: AudioContext;
  #out?: AudioNode;
  #hiss?: AudioBuffer;
  #purr?: { readonly wheel: AudioBufferSourceNode; readonly loud: GainNode };

  constructor(on: boolean) {
    this.#on = on;
    try {
      this.#open();
    } catch (error) {
      console.info('this browser makes no sound', error);
    }
  }

  get on(): boolean {
    return this.#on;
  }

  /** Called inside a touch or a key press, where a browser allows sound. */
  wake(): void {
    if (!this.#on || !this.#context) return;
    if (!this.#woken) this.#purr?.wheel.start();
    this.#woken = true;
    if (this.#context.state === 'suspended') void this.#context.resume();
  }

  turn(on: boolean): void {
    this.#on = on;
    if (on) this.wake();
    else void this.#context?.suspend();
  }

  /** A page that nobody sees makes no sound. */
  hush(hidden: boolean): void {
    if (hidden) void this.#context?.suspend();
    else if (this.#on && this.#woken) void this.#context?.resume();
  }

  /** The clockwork, at a number of town seconds per second. */
  purr(speed: number): void {
    if (!this.#context || !this.#purr) return;
    const now = this.#context.currentTime;
    const { wheel, loud } = this.#purr;
    if (speed > 0) wheel.playbackRate.setTargetAtTime(0.6 + 0.4 * speed, now, 0.03);
    loud.gain.setTargetAtTime(speed > 0 ? PURRS : 0, now, 0.02);
  }

  /** Makes one sound. `missing` is the cart whose job stays undone at an ending. */
  play(sound: Sound, missing?: MoverId): void {
    if (this.#on && this.#context?.state === 'running') SOUNDS[sound](this.#kit, missing);
  }

  #open(): void {
    const context = new AudioContext({ latencyHint: 'interactive' });
    const loud = new GainNode(context, { gain: LOUDNESS });
    loud
      .connect(new DynamicsCompressorNode(context, { threshold: -14, ratio: 6 }))
      .connect(context.destination);
    this.#context = context;
    this.#out = loud;
    this.#hiss = this.#paint(1, () => Math.random() * 2 - 1);
    this.#windPurr(context, loud);
  }

  get #ready(): AudioContext {
    if (!this.#context) throw new Error('this browser makes no sound');
    return this.#context;
  }

  #paint(seconds: number, wave: (second: number) => number): AudioBuffer {
    const context = this.#ready;
    const buffer = context.createBuffer(1, Math.ceil(seconds * context.sampleRate), context.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = wave(i / context.sampleRate);
    return buffer;
  }

  #windPurr(context: AudioContext, out: AudioNode): void {
    // Every second tooth is a little lower, as in a wind-up toy.
    const buffer = this.#paint(4 / TEETH, (second) => {
      const tooth = Math.floor(second * TEETH);
      const since = second - tooth / TEETH;
      const pitch = tooth % 2 ? 1450 : 1900;
      return Math.sin(2 * Math.PI * pitch * since) * Math.exp(-since * 260) * (tooth === 0 ? 1 : 0.75);
    });
    const wheel = new AudioBufferSourceNode(context, { buffer, loop: true });
    const loud = new GainNode(context, { gain: 0 });
    wheel.connect(loud).connect(out);
    this.#purr = { wheel, loud };
  }

  /** Something that is loud at once and dies away. */
  #fading(from: AudioScheduledSourceNode, loud: number, rings: number, after: number): void {
    const context = this.#ready;
    const at = context.currentTime + after;
    const gain = new GainNode(context, { gain: 0 });
    gain.gain.setValueAtTime(0, at);
    gain.gain.linearRampToValueAtTime(loud, at + 0.002);
    gain.gain.exponentialRampToValueAtTime(0.0001, at + rings);
    from.connect(gain).connect(this.#out as AudioNode);
    from.start(at);
    from.stop(at + rings + 0.02);
  }

  readonly #kit: Kit = {
    click: (pitch, loud, after = 0) =>
      this.#fading(
        new OscillatorNode(this.#ready, { type: 'triangle', frequency: pitch }),
        loud,
        0.035,
        after,
      ),
    ring: (pitch, tones, loud, after = 0) => {
      for (const tone of tones)
        this.#fading(
          new OscillatorNode(this.#ready, { frequency: pitch * tone.times }),
          tone.loud * loud,
          tone.rings,
          after,
        );
    },
    thud: (after = 0) => {
      const low = new OscillatorNode(this.#ready, { frequency: 150 });
      low.frequency.setTargetAtTime(55, this.#ready.currentTime + after, 0.04);
      this.#fading(low, 0.8, 0.18, after);
    },
    hiss: (loud, lasts) =>
      this.#fading(new AudioBufferSourceNode(this.#ready, { buffer: this.#hiss ?? null }), loud, lasts, 0),
  };
}
