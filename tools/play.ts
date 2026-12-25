// Plays the built page in a hidden browser and says what does not hold. The numbers are the checks in docs/PLAY.md.
// node tools/play.ts [folder for the pictures] [look=<name>] [--only loading,first,through,dial,words,sound,calm,pinch,looks,hosted,language,fail,weight] [--quick]
import assert from 'node:assert/strict';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import type { Browser, CDPSession, Page } from 'playwright-core';
import { filmOf } from '../src/play/film.ts';
import { LINES, PART_NAMES, phrases, say } from '../src/play/words.ts';
import { PARTS } from '../src/rules/answers.ts';
import { accidents } from '../town/accidents.ts';
import { hidden, type Opened, openPage, serve, WINDOWS, type WindowName } from './browser.ts';
import { BrowserPlayer, type With } from './browser-player.ts';
import { TRIES } from './tries.ts';

const { positionals, values } = parseArgs({
  allowPositionals: true,
  options: { only: { type: 'string' }, quick: { type: 'boolean' } },
});
const LOOK = 'look=';
const look = positionals.find((word) => word.startsWith(LOOK))?.slice(LOOK.length);
assert.ok(
  !look || existsSync(new URL(`../src/${look}/look.ts`, import.meta.url)),
  `there is no look ${look}`,
);
const query = look ? `?look=${look}` : '';
/** The look that a visitor sees first. */
const FIRST_LOOK = 'white-paper';
/** docs/PLAY.md, "Looks": the names that a player reads, in the order of the page. */
const LOOKS = [
  { zh: '白紙', en: 'White paper' },
  { zh: '夜燈', en: 'Night lanterns' },
] as const;
const out =
  positionals.find((word) => !word.startsWith(LOOK)) ??
  fileURLToPath(new URL('../pictures/', import.meta.url));
mkdirSync(out, { recursive: true });

const NAMES = Object.keys(WINDOWS) as WindowName[];
const TICKS = 50;
/** The name of the look on the page. A look that only its address opens has none, and its row begins at the first. */
const LOOK_NOW = '#looks :is([aria-pressed="true"], button:first-child:not(:has(~ [aria-pressed="true"])))';
const handOf = (name: WindowName): With => (name === 'desktop' ? 'mouse' : 'touch');

const PER_SECOND = (10 * 1000 * 1000) / 8;
/** The phone network that docs/PLAY.md counts with. */
async function onPhoneNetwork(page: Page): Promise<CDPSession> {
  const session = await page.context().newCDPSession(page);
  await session.send('Network.enable');
  await session.send('Network.emulateNetworkConditions', {
    offline: false,
    latency: 40,
    downloadThroughput: PER_SECOND,
    uploadThroughput: PER_SECOND,
  });
  return session;
}

const site = await serve();
const browser: Browser = await hidden();
const opened: { readonly what: string; readonly page: Opened }[] = [];

async function open(what: string, name: WindowName, ...more: unknown[]): Promise<Opened> {
  const [options, before] = more as [object?, ((page: Page) => Promise<unknown>)?];
  const page = await openPage(browser, site.address, { ...WINDOWS[name], ...options }, before, query);
  opened.push({ what, page });
  return page;
}

async function picture(page: Page, name: string): Promise<void> {
  await page.screenshot({ path: join(out, `${name}.jpg`), type: 'jpeg', quality: 88 });
}

/** 12, 13 and 19: every accident, first some endings that are not good, then the save, then a reload. */
async function playThrough(name: WindowName, how: With): Promise<void> {
  const who = how === 'keys' ? 'keys' : name;
  const { page } = await open(`through ${who}`, name);
  const player = new BrowserPlayer(page, how);
  await player.untilLine('turn');
  await player.until('resting');
  for (const [accident, tries] of TRIES.entries()) {
    const found = accidents[accident];
    assert.ok(found);
    const alone = filmOf(found);
    assert.equal((await player.seen()).accident, `${accident + 1}`);
    if (accident) {
      await player.until('opening');
      if (!values.quick) await picture(page, `${who}-${accident + 1}-0-opening`);
      await player.until('resting');
    }
    for (const [i, { part, seconds }] of tries.entries()) {
      if (i) await player.takeOut();
      await player.turnTo(seconds);
      const at = (await player.seen()).seconds;
      assert.ok(Math.abs(at - seconds) < 0.03, `${who}: the hand stands on ${at}, not on ${seconds}`);
      const want = filmOf(found, { part, tick: Math.round(at * TICKS) }, alone);
      await player.place(part);
      await player.until('resting');
      const { line, last, words } = await player.seen();
      assert.deepEqual(
        [line, last, words],
        [want.ending.line, want.last / TICKS, say({ key: want.ending.line, part }, 'en')],
        `${who}: accident ${accident + 1}, ${part} at ${at}`,
      );
      const saved = i === tries.length - 1;
      assert.equal(want.ending.result === 'saved', saved);
      if (!values.quick) {
        await player.frames(100);
        await player.sharp();
      }
      await picture(page, `${who}-${accident + 1}-${i + 1}-${line}`);
      console.log(`  ${who}: accident ${accident + 1}, ${part} at ${at.toFixed(2)}: ${words}`);
      if (saved && accident < 2) await player.press('#next');
    }
  }
  assert.equal(await page.locator('#next').isVisible(), false);
  await player.untilLine('all');
  await picture(page, `${who}-4-all-saved`);

  await player.press('#language');
  await player.press('#sound');
  await page.reload();
  await page.waitForSelector(':root[data-state]', { state: 'attached' });
  assert.deepEqual(
    await page.evaluate(() => ({
      saved: document.querySelectorAll('#accidents .saved').length,
      language: document.documentElement.lang,
      sound: document.getElementById('sound')?.ariaPressed,
    })),
    { saved: 3, language: 'zh-Hant', sound: 'false' },
  );
}

/** 22: until the first picture the page has the colours of the look, and asks only for what that look needs. */
async function firstColours(): Promise<void> {
  const file = new URL(`../src/${look ?? FIRST_LOOK}/first.json`, import.meta.url);
  const wanted = JSON.parse(readFileSync(file, 'utf8'));
  const context = await browser.newContext(WINDOWS.phone);
  const page = await context.newPage();
  const models: string[] = [];
  await page.route('**/*.{glb,js}', (route) => {
    if (route.request().url().endsWith('.glb')) models.push(route.request().url());
    return route.abort();
  });
  await page.goto(site.address + query);
  const { colour, theme, ink } = await page.evaluate(() => ({
    colour: getComputedStyle(document.documentElement).backgroundColor,
    theme: document.querySelector<HTMLMetaElement>('meta[name="theme-color"]')?.content,
    ink: document.documentElement.dataset.ink,
  }));
  const channels = [1, 3, 5].map((i) => Number.parseInt(wanted.colour.slice(i, i + 2), 16));
  assert.deepEqual(
    { colour, theme, ink },
    { colour: `rgb(${channels.join(', ')})`, theme: wanted.colour, ink: wanted.ink },
  );
  const early: string[] = wanted.early ?? [];
  assert.equal(models.length, early.length, 'files that are asked for before any code runs');
  await context.close();
  if (!early.length) return;

  const { page: started } = await open('first', 'phone', {}, (page: Page) =>
    page.addInitScript(() => {
      const order: string[] = [];
      Object.assign(window, { order });
      const { fetch } = window;
      window.fetch = (...what) => {
        order.push('file');
        return fetch(...what);
      };
      const { getContext } = HTMLCanvasElement.prototype;
      HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, ...what: [string]) {
        order.push('drawing');
        return getContext.apply(this, what);
      } as typeof getContext;
    }),
  );
  const order = await started.evaluate(() => (window as unknown as { order: string[] }).order);
  assert.equal(order[0], 'file', 'the look takes its early files before it does anything slow');
}

/** 23: the bar follows the files as they arrive, and goes when the town is there. */
async function bar(): Promise<void> {
  const filled: number[] = [];
  const slow = await open('loading', 'phone', {}, async (page: Page) => {
    await onPhoneNetwork(page);
    await page.exposeFunction('filled', (value: number) => filled.push(value));
    await page.addInitScript(() => {
      addEventListener('DOMContentLoaded', () => {
        const bar = document.querySelector('progress');
        if (!bar) return;
        const tell = (window as unknown as { filled(value: number): void }).filled;
        tell(bar.value);
        new MutationObserver(() => tell(bar.value)).observe(bar, { attributeFilter: ['value'] });
      });
    });
  });
  assert.equal(filled[0], 0, 'the bar starts empty');
  assert.ok(filled.length >= 5, `the bar moved ${filled.length} times`);
  assert.deepEqual(
    filled,
    filled.toSorted((a, b) => a - b),
    'the bar never goes back',
  );
  assert.ok((filled.at(-1) ?? 0) > 0.75, `the bar stopped at ${filled.at(-1)}`);
  await slow.page.waitForFunction(
    () => getComputedStyle(document.querySelector('progress') as Element).opacity === '0',
  );
  await slow.page.context().close();
}

/** 14: what a newcomer meets who touches nothing, and then presses a part at once. */
async function firstMinute(): Promise<void> {
  const { page } = await open('first minute', 'phone');
  const player = new BrowserPlayer(page, 'touch');
  assert.equal((await player.seen()).line, 'name');
  await page.waitForTimeout(600);
  await picture(page, 'first-1-opening');
  await player.untilLine('turn', 6);
  await page.waitForTimeout(250);
  await picture(page, 'first-2-crash');
  await player.until('resting');
  await player.place('mill');
  assert.equal((await player.seen()).line, 'late');
  await picture(page, 'first-3-late');
  await player.until('resting');
  assert.equal((await player.seen()).seconds, 12.72);
}

/** 15: the dial under a finger, and what a tap on its middle, on the screw and on a hole does. */
async function dial(name: WindowName): Promise<void> {
  const { page } = await open(`dial ${name}`, name);
  const player = new BrowserPlayer(page, handOf(name));
  await player.untilLine('turn');
  await player.until('resting');
  await player.turnTo(8);
  const { x, y, r } = await player.middleOf('#dial');
  let before = (await player.seen()).seconds;
  await player.finger('down', x - r * 0.9, y + 2);
  let most = 0;
  for (let far = -0.9; far <= 0.9; far += 0.05) {
    await player.finger('move', x + r * far, y + 2);
    await player.frames();
    const { seconds } = await player.seen();
    most = Math.max(most, Math.abs(seconds - before));
    before = seconds;
  }
  await player.finger('up', x + r * 0.9, y + 2);
  assert.ok(most <= 0.5, `${name}: a drag through the middle moved time by ${most} s in one step`);

  await player.turnTo(2);
  await player.tap(x, y);
  assert.equal((await player.seen()).state, 'running', 'a tap on the hub runs the town');
  await player.frames(20);
  await player.tap(x, y);
  assert.equal((await player.seen()).state, 'resting', 'and stops it');

  await player.turnTo(6.5);
  await player.place('bridge');
  await player.until('running');
  await player.frames(10);
  const { x: hx, y: hy } = await player.part('bridge');
  await player.tap(hx, hy);
  await player.until('resting');
  const back = await player.seen();
  assert.ok(Math.abs(back.seconds - 6.5) < 0.03, 'the screw comes out while the town runs');
  assert.equal(back.line, '');

  const screw = await player.screw();
  const crane = await player.part('crane');
  await player.finger('down', screw.x, screw.y);
  await player.finger('move', crane.x, crane.y + (handOf(name) === 'mouse' ? 0 : 56));
  await player.frames(4);
  assert.equal((await page.locator('#name').textContent())?.trim(), 'crane');
  await picture(page, `${name}-carried`);
  await player.finger('move', screw.x, screw.y);
  await player.frames();
  await player.finger('up', screw.x, screw.y);
  await player.frames();
  const { state, line } = await player.seen();
  assert.deepEqual(
    [state, line],
    ['resting', ''],
    'a screw that is put back changes nothing and says nothing',
  );

  await missedDrop(player, name);
  await player.place('bridge');
  assert.notEqual((await player.seen()).line, 'miss', 'a good drop says nothing of a miss');
}

/** 26: a screw that is dropped beside every hole goes back with a word. */
async function missedDrop(player: BrowserPlayer, name: WindowName): Promise<void> {
  const { page } = player;
  const floats = player.with === 'mouse' ? 0 : 56;
  const screw = await player.screw();
  const { wide, high, holes } = await page.evaluate(() => ({
    wide: innerWidth,
    high: innerHeight,
    holes: [...document.querySelectorAll('#parts button')].map((hole) => {
      const { x, y, width, height } = hole.getBoundingClientRect();
      return { x: x + width / 2, y: y + height / 2 };
    }),
  }));
  const free = [];
  for (let x = 20; x < wide; x += 20)
    for (let y = 120; y < high - floats; y += 20) {
      const near = [...holes, screw].map((at) => Math.hypot(at.x - x, at.y - y));
      free.push({ x, y, far: Math.min(...near) });
    }
  const [spot] = free.sort((a, b) => b.far - a.far);
  assert.ok(spot);
  await player.finger('down', screw.x, screw.y);
  await player.finger('move', spot.x, spot.y + floats);
  await player.frames(4);
  assert.equal(await page.locator('#name').textContent(), '', `${name}: no part is lit there`);
  await player.finger('up', spot.x, spot.y + floats);
  await player.frames();
  const { state, line, words } = await player.seen();
  assert.deepEqual([state, line, words], ['resting', 'miss', LINES.miss.en], name);
  await picture(page, `${name}-missed`);
}

/** 16: every line and every name in both languages, and the size and the place of the buttons. */
async function words(name: WindowName): Promise<void> {
  const { page } = await open(`words ${name}`, name);
  const player = new BrowserPlayer(page, handOf(name));
  await player.untilLine('turn');
  await player.until('resting');
  await player.turnTo(6);
  for (const language of ['en', 'zh'] as const) {
    if (language === 'zh') await player.press('#language');
    const all = [
      ...Object.keys(LINES)
        .filter((key) => !['next', 'again'].includes(key) && key !== 'same.never')
        .map((key) => say({ key: key as keyof typeof LINES }, language)),
      ...PARTS.map((part) => say({ key: 'same.never', part }, language)),
    ].map(phrases);
    const wrong = await page.evaluate((lines) => {
      const line = document.getElementById('line') as HTMLElement;
      const tall = innerHeight > innerWidth;
      return lines.flatMap((pieces) => {
        line.replaceChildren(
          ...pieces.map((piece) => Object.assign(document.createElement('span'), { textContent: piece })),
        );
        const range = document.createRange();
        range.selectNodeContents(line);
        const { left, right } = range.getBoundingClientRect();
        const rows = new Set([...range.getClientRects()].map(({ top }) => Math.round(top))).size;
        const fits = tall
          ? left >= 8 && right <= innerWidth - 8 && rows === 1
          : left >= innerWidth - 234 && right <= innerWidth - 4 && rows <= 2;
        return fits ? [] : [`${pieces.join('')} ${[left, right].map(Math.round)}, ${rows} rows`];
      });
    }, all);
    assert.deepEqual(wrong, [], `${name}: lines that do not fit`);
    const { x, y } = await player.part('flour');
    await player.finger('down', x, y);
    await player.frames();
    assert.equal(await page.locator('#name').textContent(), PART_NAMES.flour[language]);
    await player.finger('up', x, y);
    await player.until('resting');
    await player.takeOut();
  }
  await buttonsFit(player, name);
  for (const language of ['zh', 'en'] as const) {
    if (language === 'en') await player.press('#language');
    await player.press('#look');
    assert.deepEqual(
      await page.locator('#looks button').allTextContents(),
      LOOKS.map((names) => names[language]),
    );
    await picture(page, `${name}-looks-${language}`);
    await buttonsFit(player, name);
    // A finger of that check may have closed the row already. The name of the look on the page closes it too.
    if (await page.locator('#looks').isVisible()) await player.press(LOOK_NOW);
  }
}

/** The buttons on the page are large enough, on the page, and lie on no hole, on no dial and on no word. */
async function buttonsFit(player: BrowserPlayer, name: WindowName): Promise<void> {
  const { page } = player;
  const { wrong, near } = await page.evaluate(() => {
    const next = document.getElementById('next') as HTMLElement;
    next.hidden = false;
    const boxOf = (node: Element) => node.getBoundingClientRect();
    const holes = [...document.querySelectorAll('#parts button')].map(boxOf);
    const buttons = [...document.querySelectorAll<HTMLElement>('header button, header a, #next')].filter(
      (button) => button.checkVisibility(),
    );
    const words = boxOf(document.getElementById('line') as HTMLElement);
    const wrong = buttons.flatMap((button) => {
      const { left, right, top, bottom, width, height } = boxOf(button);
      const inside = (x: number, y: number) => x > left && x < right && y > top && y < bottom;
      const covers = holes.some((hole) => inside(hole.x + hole.width / 2, hole.y + hole.height / 2));
      const off = left < 0 || top < 0 || right > innerWidth || bottom > innerHeight;
      const onWords = right > words.left && left < words.right && bottom > words.top && top < words.bottom;
      // scrollWidth is a whole number, and the width of English letters is not.
      const spills = button.scrollWidth > Math.ceil(width);
      return width < 44 || height < 44 || covers || off || onWords || spills
        ? [`${button.id || button.textContent}`]
        : [];
    });
    const dial = boxOf(document.getElementById('dial') as HTMLElement);
    const [middleX, middleY] = [dial.x + dial.width / 2, dial.y + dial.height / 2];
    const near = buttons.flatMap((button) => {
      const { left, right, top, bottom } = boxOf(button);
      const spots: [x: number, y: number][] = [
        [Math.min(Math.max(middleX, left), right), Math.min(Math.max(middleY, top), bottom)],
        ...[left, right].flatMap((x) => [top, bottom].map((y): [number, number] => [x, y])),
      ];
      return spots
        .filter(([x, y]) => Math.hypot(x - middleX, y - middleY) < dial.width / 2)
        .map(([x, y]) => ({ name: button.id || button.textContent, x, y }));
    });
    for (const button of buttons) button.style.visibility = 'hidden';
    return { wrong, near };
  });
  assert.deepEqual(wrong, [], `${name}: buttons that are too small, off the page, or over a hole`);
  // A look may draw only a part of the round, so inside it a finger has to say whether the dial is there.
  for (const { name: button, x, y } of near) {
    await player.finger('down', x, y);
    await player.frames();
    const { state } = await player.seen();
    await player.finger('move', x, 4);
    await player.frames();
    await player.finger('up', x, 4);
    await player.frames();
    assert.notEqual(state, 'turning', `${name}: ${button} lies on the dial`);
  }
  await page.evaluate(() => {
    for (const button of document.querySelectorAll<HTMLElement>('header button, header a, #next'))
      button.style.visibility = '';
    (document.getElementById('next') as HTMLElement).hidden = true;
  });
}

/** 25: a player changes the look in the middle of a try, and the try, the choice and the line stay as they are. */
async function looks(): Promise<void> {
  const asked: string[] = [];
  const chinese = { ...WINDOWS.phone, locale: 'zh-TW' };
  const visit = await openPage(browser, site.address, chinese, async (page) => {
    page.on('request', (request) => asked.push(request.url()));
  });
  opened.push({ what: 'looks', page: visit });
  const { page } = visit;
  const player = new BrowserPlayer(page, 'touch');
  const openAt = async (address: string): Promise<void> => {
    await page.goto(address);
    await page.waitForSelector(':root[data-state]', { state: 'attached' });
  };
  const shown = () => page.evaluate(() => document.documentElement.dataset.look);
  const chip = (id: string) => `#looks [value="${id}"]`;
  const choose = async (id: string): Promise<void> => {
    await player.press('#look');
    await player.press(chip(id));
  };
  const arrives = (id: string) =>
    page.waitForFunction(
      (id) =>
        document.documentElement.dataset.look === id && document.querySelectorAll('canvas').length === 1,
      id,
      { timeout: 60_000 },
    );
  const tryOf = async () => {
    const { accident, seconds, last, state } = await player.seen();
    return { accident, seconds, last, state };
  };

  assert.equal(await shown(), FIRST_LOOK, 'what a visitor sees first');
  await player.untilLine('turn');
  await player.until('resting');
  await player.turnTo(4);
  await player.place('mill');
  await player.until('resting');
  await player.turnTo(8);
  const before = await tryOf();
  assert.ok(Math.abs(before.seconds - 8) < 0.03);
  assert.ok(before.last > 12.72, 'the screw is in the mill');

  const first = asked.length;
  await player.press('#look');
  await page.waitForTimeout(500);
  assert.equal(asked.length, first, 'to see the names of the looks downloads nothing');
  assert.equal(asked.filter((url) => url.endsWith('.glb')).length, 1, 'a visit brings one town');
  assert.deepEqual(
    await page.locator('#looks button').allTextContents(),
    LOOKS.map(({ zh }) => zh),
  );
  assert.deepEqual(
    await page.locator('#looks button').evaluateAll((all) => all.map((one) => one.ariaPressed)),
    ['true', 'false'],
  );
  await player.press(chip('night-lanterns'));
  await arrives('night-lanterns');
  assert.deepEqual(await tryOf(), before, 'the try goes on in the new look');
  const { ink, theme } = await page.evaluate(() => ({
    ink: document.documentElement.dataset.ink,
    theme: document.querySelector<HTMLMetaElement>('meta[name="theme-color"]')?.content,
  }));
  assert.deepEqual([ink, theme], ['light', '#0b1836']);
  await player.sharp();
  await picture(page, 'looks-1-night');
  await player.takeOut();
  assert.ok(Math.abs((await player.seen()).seconds - 4) < 0.03, 'a tap on the new town takes the screw back');
  await player.turnTo(6.5);
  await player.place('bridge');
  await player.until('resting');
  assert.equal((await player.seen()).line, 'saved.bridge');

  await page.reload();
  await page.waitForSelector(':root[data-state]', { state: 'attached' });
  assert.equal(await shown(), 'night-lanterns', 'the choice is kept');
  await openAt(`${site.address}?look=white-paper`);
  assert.equal(await shown(), 'white-paper', 'the address goes before the choice');
  await player.until('resting');

  // A finger that holds the dial keeps it until it lifts.
  const { x, y, r } = await player.middleOf('#dial');
  const down = Promise.withResolvers<void>();
  await page.route('**/*.glb', async (route) => {
    await down.promise;
    await route.continue();
  });
  await choose('night-lanterns');
  await player.finger('down', x + r * 0.7, y);
  down.resolve();
  await page.waitForFunction(() => document.documentElement.dataset.coming === 'ready', null, {
    timeout: 60_000,
  });
  await player.finger('move', x, y + r * 0.7);
  await player.frames();
  const { state, seconds } = await player.seen();
  assert.deepEqual(
    [state, await shown()],
    ['turning', 'white-paper'],
    'the look does not change under a finger',
  );
  await player.finger('up', x, y + r * 0.7);
  await arrives('night-lanterns');
  assert.equal((await player.seen()).seconds, seconds);
  await page.unroute('**/*.glb');
  await page.reload();
  await page.waitForSelector(':root[data-state]', { state: 'attached' });
  assert.equal(await shown(), 'night-lanterns', 'the choice goes before the old address');

  // The game had a tin toy once. A visit that kept it gets the first look.
  await page.evaluate(() => {
    const kept = JSON.parse(localStorage.getItem('one-screw') ?? '{}');
    localStorage.setItem('one-screw', JSON.stringify({ ...kept, look: 'tin' }));
  });
  await openAt(site.address);
  assert.equal(await shown(), FIRST_LOOK, 'a look that is gone is not kept');

  // The last wish counts, and what is no longer wanted leaves nothing behind.
  for (const [from, to] of [
    ['night-lanterns', 'white-paper'],
    ['white-paper', 'night-lanterns'],
  ] as const) {
    await openAt(`${site.address}?look=${from}`);
    await player.until('resting');
    // The town of the first wish is kept back, so that it is still on its way when the second wish comes.
    const kept = Promise.withResolvers<void>();
    await page.route('**/*.glb', async (route) => {
      await kept.promise;
      await route.continue();
    });
    await choose(to);
    await choose(from);
    kept.resolve();
    await arrives(from);
    assert.equal(await page.evaluate(() => document.documentElement.dataset.coming), '');
    await page.unroute('**/*.glb');
  }

  // By keys: Escape closes the row and leaves the screw where it is.
  await player.place('mill');
  await player.until('resting');
  const { last } = await player.seen();
  await page.locator('#look').focus();
  await page.keyboard.press('Enter');
  await page.keyboard.press('Escape');
  await player.frames();
  assert.equal(await page.evaluate(() => document.activeElement?.id), 'look');
  assert.deepEqual([(await player.seen()).last, await page.locator('#looks').isVisible()], [last, false]);
  await player.press('#language');
  await player.press('#look');
  assert.deepEqual(
    await page.locator('#looks button').allTextContents(),
    LOOKS.map(({ en }) => en),
  );
  await page.context().close();
}

/** 25 too: an address with a look that the game does not have, or no longer has, opens the first one. */
async function goneLook(): Promise<void> {
  for (const name of ['tin', 'nowhere', '']) {
    const visit = await openPage(browser, site.address, WINDOWS.phone, undefined, `?look=${name}`);
    opened.push({ what: `?look=${name}`, page: visit });
    const player = new BrowserPlayer(visit.page, 'touch');
    await player.untilLine('turn');
    const shown = await visit.page.evaluate(() => document.documentElement.dataset.look);
    assert.equal(shown, FIRST_LOOK, `?look=${name}`);
  }
}

/** 25 too: a look that does not arrive leaves the player with the one on the page, and with the names to choose again. */
async function lostLook(): Promise<void> {
  // This page has a failed file, so the check for errors does not count it.
  const { page } = await openPage(browser, site.address, WINDOWS.phone);
  const player = new BrowserPlayer(page, 'touch');
  await player.untilLine('turn');
  await player.until('resting');
  await page.route('**/*.glb', (route) => route.abort());
  await player.press('#look');
  await player.press('#looks [value="night-lanterns"]');
  await page.waitForSelector('#looks:not([hidden])');
  assert.equal(await page.evaluate(() => document.documentElement.dataset.look), FIRST_LOOK);
  await player.turnTo(3);
  assert.ok(Math.abs((await player.seen()).seconds - 3) < 0.03, 'the town still follows the finger');
  assert.equal(
    await page.locator('#looks').isVisible(),
    false,
    'a touch on the town closes the row of names',
  );
  assert.equal(await page.locator('canvas').count(), 1);
  await page.context().close();
}

/**
 * 17: nothing sounds before the first touch, and the button turns the sound off. What makes the sound is there before,
 * because to open the loudspeaker stops the page for up to 0.2 s, and in the middle of a touch everybody sees that.
 */
async function sound(): Promise<void> {
  const { page } = await open('sound', 'phone', {}, (page: Page) =>
    page.addInitScript(() => {
      const heard = { contexts: [] as AudioContext[], started: 0 };
      Object.assign(window, { heard });
      const Real = AudioContext;
      window.AudioContext = class extends Real {
        constructor(options?: AudioContextOptions) {
          super(options);
          heard.contexts.push(this);
        }
      };
      const start = OscillatorNode.prototype.start;
      OscillatorNode.prototype.start = function (this: OscillatorNode, when?: number) {
        heard.started++;
        start.call(this, when);
      };
    }),
  );
  const heard = () =>
    page.evaluate(() => {
      const { contexts, started } = (
        window as unknown as { heard: { contexts: AudioContext[]; started: number } }
      ).heard;
      return { contexts: contexts.map(({ state }) => state), started };
    });
  const player = new BrowserPlayer(page, 'touch');
  await player.untilLine('turn');
  await player.until('resting');
  assert.deepEqual(await heard(), { contexts: ['suspended'], started: 0 });
  await player.turnTo(9);
  await page.waitForTimeout(200);
  const touched = await heard();
  assert.deepEqual(touched.contexts, ['running'], 'a browser allows sound at the end of the first touch');
  // One move ticks once at most, and on a short dial two moves go from 9 to 5.
  for (const second of [5, 9, 5]) await player.turnTo(second);
  assert.ok((await heard()).started > touched.started + 2, 'the dial ticks');
  await player.press('#sound');
  await page.waitForTimeout(200);
  const off = await heard();
  assert.deepEqual(off.contexts, ['suspended']);
  await player.turnTo(9);
  assert.equal((await heard()).started, off.started, 'nothing sounds when the sound is off');
}

/** 18: a page for somebody who asks for less motion stands still, and can still be played. */
async function calm(): Promise<void> {
  const { page } = await open('calm', 'phone', { reducedMotion: 'reduce' });
  const player = new BrowserPlayer(page, 'touch');
  const { state, line, seconds } = await player.seen();
  assert.deepEqual([state, line, seconds], ['resting', 'turn', 12.72]);
  await player.sharp();
  const one = await page.screenshot();
  await page.waitForTimeout(1000);
  const other = await page.screenshot();
  if (!one.equals(other)) {
    writeFileSync(join(out, 'calm-1.png'), one);
    writeFileSync(join(out, 'calm-2.png'), other);
  }
  assert.ok(one.equals(other), 'the opened page moves, see calm-1.png and calm-2.png');
  await player.turnTo(6.5);
  await player.place('bridge');
  await player.until('resting');
  assert.equal((await player.seen()).line, 'saved.bridge');
}

/** 24: two fingers make the page larger and smaller again anywhere, but not while one of them holds the dial or the screw. */
async function pinch(): Promise<void> {
  const { page } = await open('pinch', 'phone');
  const player = new BrowserPlayer(page, 'touch');
  await player.untilLine('turn');
  await player.until('resting');
  const session = await page.context().newCDPSession(page);
  type Spot = readonly [x: number, y: number];
  const touch = (type: 'touchStart' | 'touchMove' | 'touchEnd', spots: readonly Spot[]) =>
    session.send('Input.dispatchTouchEvent', {
      type,
      touchPoints: spots.map(([x, y], id) => ({ x, y, id })),
    });
  /** The first finger stands still. The second one goes from one place to another. */
  const twoFingers = async (still: Spot, from: Spot, to: Spot): Promise<string> => {
    await touch('touchStart', [still]);
    await player.frames(2);
    await touch('touchStart', [still, from]);
    for (let i = 1; i <= 12; i++) {
      const at = (axis: 0 | 1): number => from[axis] + ((to[axis] - from[axis]) * i) / 12;
      await touch('touchMove', [still, [at(0), at(1)]]);
      await player.frames();
    }
    const { state } = await player.seen();
    await touch('touchEnd', []);
    await player.frames(4);
    return state ?? '';
  };
  const scale = (): Promise<number> => page.evaluate(() => visualViewport?.scale ?? 1);

  await player.turnTo(6);
  const before = (await player.seen()).seconds;
  await twoFingers([110, 22], [310, 22], [370, 22]);
  assert.ok((await scale()) > 1.2, 'a pinch from the buttons makes the page larger');
  await twoFingers([40, 200], [260, 420], [70, 230]);
  assert.equal(await scale(), 1, 'a pinch on the town makes it as small as before');
  await twoFingers([100, 300], [150, 350], [300, 600]);
  assert.ok((await scale()) > 1.5, 'a pinch on the town makes the page larger');
  await twoFingers([40, 200], [260, 420], [70, 230]);
  const { state, seconds, line } = await player.seen();
  assert.deepEqual([await scale(), state, seconds, line], [1, 'resting', before, 'pick'], 'no screw goes in');

  const { x, y, r } = await player.middleOf('#dial');
  const onDial: Spot = [x + r * 0.7, y];
  const held = await twoFingers(onDial, [150, 500], [150, 200]);
  assert.deepEqual([held, await scale()], ['turning', 1], 'a second finger leaves the dial alone');
  const fromButton = await twoFingers([324, 22], onDial, [x, y + r * 0.7]);
  assert.deepEqual([fromButton, await scale()], ['turning', 1], 'a thumb on a button leaves the dial alone');
  await player.turnTo(6);
  const screw = await player.screw();
  const carried = await twoFingers([screw.x, screw.y], [150, 500], [150, 200]);
  assert.deepEqual([carried, await scale()], ['aiming', 1], 'a second finger leaves the screw alone');
}

/** The time between each two frames while something is played, in milliseconds, from the shortest to the longest. */
async function framesOf(page: Page, play: () => Promise<unknown>): Promise<number[]> {
  await page.evaluate(() => {
    const seen: number[] = [];
    let last = 0;
    const step = (now: number): void => {
      if (last) seen.push(now - last);
      last = now;
      if (Object.hasOwn(window, 'seenFrames')) requestAnimationFrame(step);
    };
    Object.assign(window, { seenFrames: seen });
    requestAnimationFrame(step);
  });
  await play();
  const seen = await page.evaluate(() => {
    const { seenFrames } = window as unknown as { seenFrames: number[] };
    Reflect.deleteProperty(window, 'seenFrames');
    return seenFrames;
  });
  return seen.sort((a, b) => a - b);
}
const share = (times: readonly number[], part: number): number =>
  times[Math.floor((times.length - 1) * part)] ?? Number.POSITIVE_INFINITY;

/** 60 frames a second, and a little for the clock that measures them. Every touch of the dial shakes that clock. */
const EVEN = { runs: 17.5, turns: 25 };
const JUMP = 50;
const isEven = (times: readonly number[], how: keyof typeof EVEN): boolean =>
  share(times, 0.95) <= EVEN[how] && share(times, 1) <= JUMP;
const FRESH_PAGES = 3;
const RUNS = 6;

/** 20: how much comes over the line, how soon the game can be played, and how evenly it moves. */
async function weight(name: WindowName, slower: number): Promise<void> {
  const slowed = async (page: Page): Promise<void> => {
    const session = await onPhoneNetwork(page);
    if (slower > 1) await session.send('Emulation.setCPUThrottlingRate', { rate: slower });
  };
  // Other work on this PC only ever makes a page slower, so the best try is its own. What the page itself does slowly
  // comes back in every try.
  const starts: Opened[] = [];
  /** The first touch of a page is in here, and a page has only one, so each try needs a new page. */
  let turning: number[] = [];
  for (let i = 0; i < FRESH_PAGES; i++) {
    await starts.at(-1)?.page.context().close();
    const start = await open(`weight ${name}`, name, {}, slowed);
    starts.push(start);
    if (isEven(turning, 'turns')) continue;
    const player = new BrowserPlayer(start.page, handOf(name));
    await player.untilLine('turn', 60);
    await player.until('resting', 60);
    const times = await framesOf(start.page, async () => {
      for (const seconds of [2, 11, 6.5, 12, 1, 9]) await player.turnTo(seconds);
    });
    if (isEven(times, 'turns') || share(times, 1) < share(turning, 1)) turning = times;
  }
  const ready = Math.min(...starts.map((start) => start.ready));
  const { page, bytes } = starts.at(-1) as Opened;
  const player = new BrowserPlayer(page, handOf(name));
  await player.until('resting', 60);
  await player.turnTo(6.5);
  let running: number[] = [];
  for (let i = 0; i < RUNS && !isEven(running, 'runs'); i++) {
    if (i) await player.takeOut();
    const times = await framesOf(page, async () => {
      await player.place('bridge');
      await player.until('resting', 60);
    });
    if (isEven(times, 'runs') || share(times, 1) < share(running, 1)) running = times;
  }
  const megabytes = bytes() / 1024 / 1024;
  const say = (times: readonly number[]): string =>
    `${times.length} frames, half under ${share(times, 0.5).toFixed(1)} ms, ` +
    `95% under ${share(times, 0.95).toFixed(1)} ms, slowest ${share(times, 1).toFixed(1)} ms`;
  console.log(
    `  ${name}${slower > 1 ? `, processor ${slower} times slower` : ''}: ${megabytes.toFixed(2)} MB, ` +
      `ready after ${(ready / 1000).toFixed(1)} s at 10 Mbit/s\n` +
      `    the dial turns: ${say(turning)}\n    the town runs: ${say(running)}`,
  );
  assert.ok(megabytes <= 3);
  if (slower > 1) return;
  assert.ok(ready < 5000, `${name}: ready only after ${ready} ms`);
  assert.ok(isEven(turning, 'turns'), `${name}: frames are not even while the dial turns`);
  assert.ok(isEven(running, 'runs'), `${name}: frames are not even while the town runs`);
}

/** What a site that hosts the game puts on the page: a bar of 44 px, and a canvas that is so much shorter. */
const BAR = 44;
const HOST = {
  head: `<style>
    :root { --bar: ${BAR}px; }
    .bar { display: flex; height: var(--bar); background: #0f0915; }
    .bar a { flex: 1; color: #fff; }
    canvas { height: calc(100dvh - var(--bar)); }
    #loading { top: var(--bar); }
  </style>`,
  bar: '<nav class="bar"><a href="../1">1</a><a href="../2">2</a><a href="../3">3</a><a href="../4">4</a></nav>',
};
async function onHost(page: Page): Promise<void> {
  await page.route(
    ({ pathname }) => pathname === '/',
    async (route) => {
      const built = await (await route.fetch()).text();
      const body = built.replace('</head>', `${HOST.head}</head>`).replace('<body>', `<body>${HOST.bar}`);
      await route.fulfill({ contentType: 'text/html', body });
    },
  );
}

/** 27: on a page with a bar above the game the bar stays free, and the game has the rest and is won there by touch. */
async function hosted(name: WindowName): Promise<void> {
  const { page } = await open(`hosted ${name}`, name, {}, onHost);
  const player = new BrowserPlayer(page, handOf(name));
  await player.untilLine('turn');
  await player.until('resting');
  const { covered, canvas, high } = await page.evaluate(() => {
    const isHit = (node: Element) => {
      const { x, y, width, height } = node.getBoundingClientRect();
      return node.contains(document.elementFromPoint(x + width / 2, y + height / 2));
    };
    const { top, bottom } = (document.querySelector('canvas') as Element).getBoundingClientRect();
    return {
      covered: [...document.querySelectorAll('.bar a, header a, header button')]
        .filter((node) => node.checkVisibility() && !isHit(node))
        .map((node) => node.outerHTML.slice(0, 40)),
      canvas: { top, bottom },
      high: innerHeight,
    };
  });
  assert.deepEqual(covered, [], `${name}: what a finger cannot reach`);
  assert.deepEqual(canvas, { top: BAR, bottom: high }, `${name}: the canvas fills the rest of the window`);
  await player.turnTo(6.5);
  await buttonsFit(player, name);
  await missedDrop(player, name);
  const screw = await player.screw();
  const bridge = await player.part('bridge');
  await player.finger('down', screw.x, screw.y);
  await player.finger('move', bridge.x, bridge.y + (handOf(name) === 'mouse' ? 0 : 56));
  await player.frames(4);
  assert.equal(await page.locator('#name').textContent(), 'bridge', name);
  await picture(page, `hosted-${name}-carried`);
  await player.finger('up', bridge.x, bridge.y);
  await player.until('resting');
  assert.equal((await player.seen()).line, 'saved.bridge');
  await player.sharp();
  await picture(page, `hosted-${name}-saved`);
}

/** 28: the address says the language, before the choice of an earlier visit, and that before the browser. */
async function language(): Promise<void> {
  const shown = (page: Page) => page.evaluate(() => document.documentElement.lang);
  for (const [locale, asked, want] of [
    ['zh-TW', 'en', 'en'],
    ['en-US', 'zh', 'zh-Hant'],
    ['en-US', 'zh-TW', 'zh-Hant'],
  ] as const) {
    const context = await browser.newContext({ ...WINDOWS.phone, locale });
    const page = await context.newPage();
    const player = new BrowserPlayer(page, 'touch');
    const openAt = async (search: string): Promise<void> => {
      await page.goto(site.address + search);
      await page.waitForSelector(':root[data-state]', { state: 'attached' });
    };
    await openAt(`?lang=${asked}`);
    assert.equal(await shown(page), want, `?lang=${asked} in a ${locale} browser`);
    // The button changes the choice and the address, so a reload keeps it.
    const other = want === 'en' ? 'zh-Hant' : 'en';
    await player.press('#language');
    assert.equal(await shown(page), other);
    await page.reload();
    await page.waitForSelector(':root[data-state]', { state: 'attached' });
    assert.equal(await shown(page), other, 'a reload keeps the choice');
    await openAt('');
    assert.equal(await shown(page), other, 'without an address the choice counts');
    await openAt(`?lang=${asked}`);
    assert.equal(await shown(page), want, 'the address goes before the choice');
    await openAt('?lang=xx');
    assert.equal(await shown(page), other, 'a language that the game does not have is no wish');
    await context.close();
  }
}

/** The words and the button are in the window, one below the other, and nothing covers them. */
async function wordsStand(page: Page, why: string): Promise<void> {
  const { spots, wide, high, canvas } = await page.evaluate(() => ({
    spots: ['line', 'again'].map((id) => {
      const node = document.getElementById(id) as HTMLElement;
      const range = document.createRange();
      range.selectNodeContents(node);
      const { left, right, top, bottom } = range.getBoundingClientRect();
      const hit = document.elementsFromPoint((left + right) / 2, (top + bottom) / 2);
      // The line lets a touch through, so it is not among what is hit.
      return { id, left, right, top, bottom, over: id === 'again' && hit[0] !== node };
    }),
    wide: innerWidth,
    high: innerHeight,
    canvas: [...document.querySelectorAll('canvas')].some((node) =>
      node.checkVisibility({ opacityProperty: true }),
    ),
  }));
  for (const { id, left, right, top, bottom, over } of spots)
    assert.ok(
      left >= 0 && right <= wide && top >= 0 && bottom <= high && right > left && !over,
      `${why}: #${id} from ${left}, ${top} to ${right}, ${bottom}`,
    );
  assert.ok((spots[0]?.bottom ?? 0) <= (spots[1]?.top ?? 0), `${why}: the button is not below the words`);
  assert.equal(canvas, false, `${why}: an empty canvas shows`);
}

/** 29: a town that does not arrive is told apart from a browser that cannot draw, and a button tries again. */
async function fail(): Promise<void> {
  const context = await browser.newContext({ ...WINDOWS.phone, locale: 'zh-TW' });
  const page = await context.newPage();
  await page.addInitScript(() => {
    HTMLCanvasElement.prototype.getContext = () => null;
  });
  await page.goto(site.address + query);
  await new BrowserPlayer(page, 'touch').untilLine('fail');
  assert.equal(await page.locator('#line').textContent(), LINES.fail.zh);
  assert.equal(await page.locator('#again').isVisible(), false, 'to try again would change nothing');
  await context.close();

  for (const [files, locale, tongue] of [
    ['**/*.glb', 'zh-TW', 'zh'],
    ['**/*.glb', 'en-US', 'en'],
    ['**/look-*.js', 'en-US', 'en'],
    ['**/*.js', 'zh-TW', 'zh'],
    ['**/*.js', 'en-US', 'en'],
    ['**/*.css', 'zh-TW', 'zh'],
    ['**/*.css', 'en-US', 'en'],
  ] as const) {
    const visit = await browser.newContext({ ...WINDOWS.phone, locale });
    const lost = await visit.newPage();
    const player = new BrowserPlayer(lost, 'touch');
    await lost.route(files, (route) => route.abort());
    await lost.goto(site.address + query);
    await player.untilLine('lost');
    assert.equal(await lost.locator('#line').textContent(), LINES.lost[tongue], files);
    assert.equal(await lost.locator('#again').textContent(), LINES.again[tongue], files);
    assert.equal(await lost.locator('#loading').isVisible(), false);
    await wordsStand(lost, files);
    const { width = 0, height = 0 } = (await lost.locator('#again').boundingBox()) ?? {};
    assert.ok(width >= 44 && height >= 44, `the button is ${width} x ${height}`);
    await picture(lost, `lost-${tongue}`);
    await lost.unroute(files);
    // The page goes away under the finger, so nothing may ask it anything after the tap.
    await lost.locator('#again').tap({ noWaitAfter: true });
    await lost.waitForSelector(':root[data-state]', { state: 'attached', timeout: 60_000 });
    await player.untilLine('turn');
    assert.equal(await lost.locator('#again').isVisible(), false);
    await visit.close();
  }
}

const CHECKS: Readonly<Record<string, () => Promise<unknown>>> = {
  weight: async () => {
    for (const name of ['phone', 'sideways', 'desktop'] as const) await weight(name, 1);
    await weight('phone', 4);
  },
  loading: async () => {
    await firstColours();
    await bar();
  },
  first: firstMinute,
  dial: () => Promise.all(NAMES.map(dial)),
  words: () => Promise.all(NAMES.map(words)),
  sound,
  calm,
  pinch,
  looks: async () => {
    await goneLook();
    await looks();
    await lostLook();
  },
  hosted: () => Promise.all(NAMES.map(hosted)),
  language,
  fail,
  through: async () => {
    await Promise.all([playThrough('phone', 'touch'), playThrough('desktop', 'keys')]);
    await Promise.all([playThrough('sideways', 'touch'), playThrough('desktop', 'mouse')]);
    await playThrough('short', 'touch');
  },
};

let failed = false;
const only = values.only?.split(',');
for (const [name, check] of Object.entries(CHECKS)) {
  if (only && !only.includes(name)) continue;
  try {
    await check();
    console.log(`ok   ${name}`);
  } catch (error) {
    failed = true;
    console.log(`FAIL ${name}: ${error instanceof Error ? error.message : error}`);
  }
}
const problems = opened.flatMap(({ what, page }) => page.problems.map((problem) => `${what}: ${problem}`));
console.log(problems.length ? `FAIL quiet:\n${problems.join('\n')}` : 'ok   quiet');
await browser.close();
site.close();
process.exitCode = failed || problems.length ? 1 : 0;
