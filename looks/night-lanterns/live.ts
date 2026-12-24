// Plays the built page to the four trial moments and saves what the canvas shows, without the page's words.
// npx vite build && node looks/night-lanterns/live.ts <folder> [plan|lamps]
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { hidden, openPage, serve, WINDOWS } from '../../tools/browser.ts';
import { BrowserPlayer } from '../../tools/browser-player.ts';

const [out = '.', way = 'plan'] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const site = await serve();
const browser = await hidden();
try {
  const address = `${site.address}?look=night-lanterns&light=${way}`;
  const opened = await openPage(browser, address, { ...WINDOWS.phone, deviceScaleFactor: 2 });
  const { page, problems } = opened;
  const player = new BrowserPlayer(page, 'touch');
  const only = await page.addStyleTag({ content: 'body > :not(canvas) { opacity: 0 !important }' });
  const shoot = async (name: string): Promise<void> => {
    await player.frames(3);
    console.log(name, await player.seen().then(({ state, seconds }) => `${state} ${seconds}`));
    await page.screenshot({ path: join(out, `${way}-${name}.png`) });
  };
  await player.untilLine('turn');
  await player.until('resting');
  for (const seconds of [2, 7.3]) {
    await player.turnTo(seconds);
    await shoot(`${seconds}`);
  }
  await player.turnTo(20);
  await page.waitForTimeout(1700);
  await shoot('12.7');
  await player.turnTo(6.8);
  await player.place('bridge');
  await player.until('running');
  await player.until('resting');
  await player.turnTo(19);
  await shoot('19');
  await player.turnTo(2);
  await shoot('2-again');
  await only.evaluate((style) => (style as HTMLStyleElement).remove());
  await shoot('page');
  const real = problems.filter((each) => !each.startsWith(`asked for ${site.address}`));
  console.log(real.join('\n') || 'no problems', `${(opened.bytes() / 1024).toFixed(0)} KB`);
} finally {
  await browser.close();
  site.close();
}
