import assert from 'node:assert/strict';
import { type Event, type Game, type Kept, next, start, type Touch } from '../src/play/game.ts';
import type { Look, Shown } from '../src/play/look.ts';
import { lineOf, shownOf } from '../src/play/shown.ts';
import type { Sound } from '../src/play/sounds.ts';
import type { PartId } from '../src/rules/town.ts';
import { spotsOf } from '../town/holes.ts';
import { layout, type View } from '../town/layout.ts';

export const DIAL = { x: 232, y: 738, radius: 85 };
export const SCREW = { x: 72, y: 738 };

/** A look without any drawing: it only says where things would be on an upright phone. */
export function emptyLook(): Look {
  let view: View = layout.views.phone;
  let shown: Shown | undefined;
  return {
    ink: 'dark',
    fit: (width, height) => {
      view = { ...layout.views.phone, screen: [width, height] };
    },
    draw: (given) => {
      shown = given;
    },
    rest: () => true,
    places: () => {
      assert.ok(shown, 'nothing drawn yet');
      const dial = { x: DIAL.x, y: DIAL.y, reach: DIAL.radius };
      return { dial, screw: { ...SCREW, reach: 44 }, parts: spotsOf(layout, view, shown.moment) };
    },
    onDial: (x, y) => {
      const [dx, dy] = [(x - DIAL.x) / DIAL.radius, (DIAL.y - y) / DIAL.radius];
      const turns = Math.atan2(dx, dy) / (2 * Math.PI);
      return { second: 20 * (turns < 0 ? turns + 1 : turns), far: Math.hypot(dx, dy) };
    },
  };
}

/** Plays the game the way the page does, one event at a time. */
export class Player {
  readonly look = emptyLook();
  readonly shown: Shown[] = [];
  readonly heard: Sound[] = [];
  game: Game;
  #touches = 0;

  constructor(kept: Partial<Kept> = {}) {
    this.game = start({ saved: [], calm: false, ...kept });
    this.look.fit(390, 844);
    this.#draw();
  }

  #draw(): void {
    const shown = shownOf(this.game);
    this.shown.push(shown);
    this.look.draw(shown);
  }

  do(event: Event): this {
    this.game = next(this.game, event);
    this.heard.push(...this.game.sounds);
    this.#draw();
    return this;
  }

  get now(): Shown {
    return shownOf(this.game);
  }

  get seconds(): number {
    return this.now.seconds;
  }

  get state(): string {
    return this.game.doing.is;
  }

  get line(): string | undefined {
    return lineOf(this.game)?.key;
  }

  at(id: number, x: number, y: number, mouse = false): Touch {
    return { id, x, y, mouse, dial: this.look.onDial(x, y), places: this.look.places() };
  }

  wait(seconds: number): this {
    for (let i = 0; i < Math.round(seconds * 60); i++) this.do({ is: 'pass', seconds: 1 / 60 });
    return this;
  }

  /** Lets time pass until the game rests, and returns the real seconds that took. */
  rest(frame = 1 / 60): number {
    let real = 0;
    while (this.state !== 'resting') {
      this.do({ is: 'pass', seconds: frame });
      real += frame;
      assert.ok(real < 30, `still ${this.state} after 30 s`);
    }
    return real;
  }

  down(x: number, y: number, mouse = false): number {
    const id = ++this.#touches;
    this.do({ is: 'down', touch: this.at(id, x, y, mouse) });
    return id;
  }

  move(id: number, x: number, y: number, mouse = false): this {
    return this.do({ is: 'move', touch: this.at(id, x, y, mouse) });
  }

  up(id: number): this {
    return this.do({ is: 'up', id });
  }

  tap(x: number, y: number): this {
    return this.up(this.down(x, y));
  }

  spot(part: PartId): { x: number; y: number } {
    return this.look.places().parts[part];
  }

  press(part: PartId): this {
    const { x, y } = this.spot(part);
    return this.tap(x, y);
  }

  /** Where a second stands on the dial, at a share of its radius. */
  onFace(second: number, far = 0.8): readonly [number, number] {
    const angle = (second / 20) * 2 * Math.PI;
    return [DIAL.x + Math.sin(angle) * far * DIAL.radius, DIAL.y - Math.cos(angle) * far * DIAL.radius];
  }

  /** Goes round the dial with one finger until the hand is there, and lifts. */
  turnTo(seconds: number): this {
    const from = this.seconds;
    const id = this.down(...this.onFace(3));
    const steps = Math.ceil(Math.abs(seconds - from) * 4);
    for (let i = 1; i <= steps; i++) this.move(id, ...this.onFace(3 + ((seconds - from) * i) / steps));
    return this.up(id);
  }

  hub(): this {
    return this.tap(DIAL.x, DIAL.y);
  }
}

export const near = (got: number, want: number, by = 0.011): void =>
  assert.ok(Math.abs(got - want) <= by, `${got} is not ${want}`);
