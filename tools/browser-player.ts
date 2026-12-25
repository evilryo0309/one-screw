import type { Page } from 'playwright-core';
import type { PartId } from '../src/rules/town.ts';
import { learnDial, THERE, TOUCHES_DOWN } from './dial-step.ts';

export type With = 'touch' | 'mouse' | 'keys';

interface Seen {
  readonly state: string;
  readonly line: string;
  readonly words: string;
  readonly accident: string;
  readonly seconds: number;
  readonly last: number;
  readonly rests: boolean;
}

/** Plays the built page with one finger, the mouse or the keys, and reads only what the page shows. */
export class BrowserPlayer {
  readonly page: Page;
  readonly with: With;
  #session: ReturnType<ReturnType<Page['context']>['newCDPSession']> | undefined;

  constructor(page: Page, how: With) {
    this.page = page;
    this.with = how;
  }

  seen(): Promise<Seen> {
    return this.page.evaluate(() => {
      const { state = '', line = '', accident = '', rests } = document.documentElement.dataset;
      const dial = document.getElementById('dial');
      return {
        state,
        line,
        accident,
        rests: rests === 'true',
        words: document.getElementById('line')?.textContent ?? '',
        seconds: Number(dial?.ariaValueNow),
        last: Number(dial?.ariaValueMax),
      };
    });
  }

  /** Two frames: one hears of the touch, and the next one has drawn it. */
  async frames(count = 2): Promise<void> {
    await this.page.evaluate(
      (n) =>
        new Promise<void>((done) => {
          const step = (left: number) => (left ? requestAnimationFrame(() => step(left - 1)) : done());
          step(n);
        }),
      count,
    );
  }

  async until(state: string, seconds = 25): Promise<void> {
    await this.page.waitForFunction((s) => document.documentElement.dataset.state === s, state, {
      timeout: seconds * 1000,
    });
  }

  async untilLine(line: string, seconds = 25): Promise<void> {
    await this.page.waitForFunction((s) => document.documentElement.dataset.line === s, line, {
      timeout: seconds * 1000,
    });
  }

  /** Waits for the sharpest picture. */
  async sharp(): Promise<void> {
    await this.page.waitForFunction(() => document.documentElement.dataset.rests === 'true', null, {
      timeout: 60_000,
    });
  }

  async finger(type: 'down' | 'move' | 'up', x: number, y: number): Promise<void> {
    if (this.with === 'mouse') {
      if (type !== 'up') await this.page.mouse.move(x, y);
      if (type !== 'move') await this.page.mouse[type]();
      return;
    }
    this.#session ??= this.page.context().newCDPSession(this.page);
    const session = await this.#session;
    await session.send('Input.dispatchTouchEvent', {
      type: ({ down: 'touchStart', move: 'touchMove', up: 'touchEnd' } as const)[type],
      touchPoints: type === 'up' ? [] : [{ x, y, id: 1 }],
    });
  }

  async tap(x: number, y: number): Promise<void> {
    await this.finger('down', x, y);
    await this.frames(1);
    await this.finger('up', x, y);
    await this.frames();
  }

  async middleOf(selector: string): Promise<{ x: number; y: number; r: number }> {
    const box = await this.page.locator(selector).boundingBox();
    if (!box) throw new Error(`${selector} is not on the page`);
    return { x: box.x + box.width / 2, y: box.y + box.height / 2, r: box.width / 2 };
  }

  part(part: PartId): Promise<{ x: number; y: number; r: number }> {
    const order: readonly PartId[] = ['tram', 'flour', 'boat', 'bridge', 'crane', 'mill', 'signal'];
    return this.middleOf(`#parts button:nth-child(${order.indexOf(part) + 1})`);
  }

  /** The place of the screw on the table. The Next button takes it when the screw is in the town. */
  screw(): Promise<{ x: number; y: number }> {
    return this.page.evaluate(() => {
      const next = document.getElementById('next') as HTMLElement;
      const { hidden } = next;
      next.hidden = false;
      const { x, y, width, height } = next.getBoundingClientRect();
      next.hidden = hidden;
      return { x: x + width / 2, y: y + height / 2 };
    });
  }

  /** Goes round the dial until its hand is there, and lifts. */
  async turnTo(seconds: number): Promise<void> {
    if (this.with === 'keys') return this.#nudgeTo(seconds);
    const { x, y, r } = await this.middleOf('#dial');
    const step = learnDial();
    let angle = TOUCHES_DOWN;
    const at = (): [number, number] => [x + Math.sin(angle) * r * 0.75, y - Math.cos(angle) * r * 0.75];
    await this.finger('down', ...at());
    await this.frames();
    const { state } = await this.seen();
    if (state !== 'turning')
      throw new Error(`the look has no dial at ${at().map(Math.round)}: the page is ${state}`);
    for (let i = 0; i < 200; i++) {
      const gap = seconds - (await this.seen()).seconds;
      if (Math.abs(gap) < THERE) break;
      angle += step(gap);
      await this.finger('move', ...at());
      await this.frames();
    }
    await this.finger('up', ...at());
    await this.frames();
  }

  async #nudgeTo(seconds: number): Promise<void> {
    await this.page.keyboard.press('Home');
    for (let i = 0; i < Math.floor(seconds + 0.001); i++) await this.page.keyboard.press('Shift+ArrowRight');
    for (let i = 0; i < Math.round((seconds % 1) * 10); i++) await this.page.keyboard.press('ArrowRight');
    await this.frames();
  }

  /** Puts the screw into a part, and returns at once. */
  async place(part: PartId): Promise<void> {
    if (this.with !== 'keys') {
      const { x, y } = await this.part(part);
      return this.tap(x, y);
    }
    const order = ['tram', 'flour', 'boat', 'bridge', 'crane', 'mill', 'signal'];
    await this.page.locator('#dial').focus();
    for (let i = 0; i <= order.indexOf(part); i++) await this.page.keyboard.press('Tab');
    await this.page.keyboard.press('Enter');
    await this.frames();
  }

  /** One tap on the town, or one key, brings the screw back. */
  async takeOut(): Promise<void> {
    if (this.with === 'keys') {
      await this.page.keyboard.press('Backspace');
      await this.frames();
    } else {
      const { x, y } = await this.part('mill');
      await this.tap(x, y);
    }
    await this.until('resting');
    await this.frames();
  }

  async press(selector: string): Promise<void> {
    if (this.with === 'keys') {
      await this.page.locator(selector).focus();
      await this.page.keyboard.press('Enter');
    } else {
      const { x, y } = await this.middleOf(selector);
      await this.tap(x, y);
    }
    await this.frames();
  }
}
