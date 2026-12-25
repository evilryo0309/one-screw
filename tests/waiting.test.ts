import assert from 'node:assert/strict';
import { test } from 'node:test';
import { countArrivals } from '../src/page/waiting.ts';

/** A server that sends a file in pieces. */
const sends =
  (pieces: number[], headers: Record<string, string> = {}): typeof fetch =>
  async () =>
    new Response(
      new ReadableStream({
        async start(controller) {
          for (const piece of pieces) {
            controller.enqueue(new Uint8Array(piece));
            await new Promise((done) => setTimeout(done, 1));
          }
          controller.close();
        },
      }),
      { headers: { 'content-length': `${pieces.reduce((sum, piece) => sum + piece)}`, ...headers } },
    );
const settled = () => new Promise((done) => setTimeout(done, 40));

test('the share grows with each piece that arrives, and the caller still gets the whole file', async () => {
  const shares: number[] = [];
  const response = await countArrivals(sends([25, 50, 25]), (share) => shares.push(share))('town.glb');
  assert.equal((await response.arrayBuffer()).byteLength, 100);
  await settled();
  assert.deepEqual(shares, [0.25, 0.75, 1]);
});

test('the share never goes back when a second file starts later', async () => {
  const shares: number[] = [];
  const get = countArrivals(sends([50, 50]), (share) => shares.push(share));
  await (await get('one')).arrayBuffer();
  await settled();
  await (await get('two')).arrayBuffer();
  await settled();
  assert.deepEqual(shares, [0.5, 1]);
});

test('a file whose true size nobody knows is not counted', async () => {
  const shares: number[] = [];
  const get = countArrivals(sends([50, 50], { 'content-encoding': 'gzip' }), (share) => shares.push(share));
  assert.equal((await (await get('town.glb')).arrayBuffer()).byteLength, 100);
  await settled();
  assert.deepEqual(shares, []);
});

test('a file that breaks off does not stop the page by its count', async () => {
  const broken: typeof fetch = async () =>
    new Response(new ReadableStream({ start: (controller) => controller.error(new Error('gone')) }), {
      headers: { 'content-length': '10' },
    });
  const response = await countArrivals(broken, () => {})('town.glb');
  await assert.rejects(response.arrayBuffer(), /gone/);
  await settled();
});
