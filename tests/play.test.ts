import assert from 'node:assert/strict';
import { test } from 'node:test';
import { play } from '../src/rules/play.ts';
import { quiet, smallTown, straight, withRoute, withStops } from './small-town.ts';

test('a cart that covers ten metres at one metre a second gets home', () => {
  const run = play(smallTown(), quiet());
  assert.equal(run.end, 'home');
  assert.equal(run.states[50]?.movers.tram.s.toFixed(6), '5.000000');
  assert.equal(run.states[99]?.movers.tram.jobDone, false);
  assert.equal(run.states[101]?.movers.tram.jobDone, true);
});

test('a part with the screw in it stops for good, and the others go on', () => {
  const run = play(smallTown(), quiet(), { part: 'tram', tick: 30 });
  assert.equal(run.states[30]?.movers.tram.s.toFixed(6), '3.000000');
  assert.equal(run.states[200]?.movers.tram.s.toFixed(6), '3.000000');
  assert.equal(run.states[200]?.movers.flour.jobDone, true);
  assert.equal(run.end, 'unfinished');
});

test('a cart waits at the bridge until the bridge is fully down', () => {
  const town = withStops(smallTown(), 'tram', [
    { name: 'bridge', at: 4, until: { now: 'bridge', pose: 0 } },
    { name: 'home', at: 10, until: { seconds: 0 }, job: true },
  ]);
  const cams = {
    bridge: [
      { at: 1, to: 1, takes: 1 },
      { at: 6, to: 0, takes: 1 },
    ],
  } as const;
  const run = play(town, quiet(cams));
  assert.equal(run.states[69]?.movers.tram.s, 4);
  assert.equal(run.states[75]?.movers.tram.s.toFixed(6), '4.500000');
  const held = play(town, quiet(cams), { part: 'bridge', tick: 30 });
  assert.equal(held.states[200]?.movers.tram.s, 4);
  const early = play(town, quiet(cams), { part: 'bridge', tick: 5 });
  assert.equal(early.states[75]?.movers.tram.s.toFixed(6), '7.500000');
});

test('the flour cart leaves when the sack lands, on the way the signal shows at that moment', () => {
  const line = smallTown().movers.flour.routes[0];
  assert.ok(line);
  const town = smallTown();
  const wait = { name: 'sack', at: 0, until: { once: 'mill' } } as const;
  const forked = {
    ...town,
    movers: {
      ...town.movers,
      flour: {
        ...town.movers.flour,
        routes: [
          { ...line, stops: [wait, { name: 'bakery', at: 3, until: { seconds: 1 }, job: true } as const] },
          { ...line, stops: [wait, { name: 'bakery', at: 6, until: { seconds: 1 }, job: true } as const] },
        ],
      },
    },
  };
  const cams = {
    mill: [{ at: 4, to: 1, takes: 1 }],
    signal: [
      { at: 1, to: 1, takes: 1 },
      { at: 3, to: 0, takes: 1 },
    ],
  } as const;
  const doneAt = (screw?: Parameters<typeof play>[2]) =>
    play(forked, quiet(cams), screw).states.findIndex((state) => state.movers.flour.jobDone);
  assert.equal(doneAt(), 91);
  assert.equal(doneAt({ part: 'signal', tick: 25 }), 121);
  assert.equal(doneAt({ part: 'mill', tick: 49 }), -1);
});

test('two carts crash where their lines cross, at the tick their bumpers touch', () => {
  const across = straight([5, -5, 0], [5, 5, 0], []);
  const run = play(withRoute(smallTown(), 'flour', across), quiet());
  assert.equal(run.end, 'crash');
  assert.deepEqual(run.crash?.parts, ['tram', 'flour']);
  // Both close in on (5, 0) at 1 m/s, so they stand 1 m apart when each has 0.7071 m to go.
  assert.equal(run.states.length - 1, 43);
});

const bridgeAcross = { deck: { x: [4.05, 6], y: [199, 201] }, clearAt: 0.9 } as const;

test('the boat hits a bridge that is not clear, and passes under one that is', () => {
  const town = smallTown({ bridge: bridgeAcross });
  const down = play(town, quiet());
  assert.deepEqual(down.crash?.parts, ['boat', 'bridge']);
  assert.equal(down.states.length - 1, 36);
  assert.equal(play(town, quiet({ bridge: [{ at: 0, to: 1, takes: 1 }] })).end, 'home');
  const closing = play(
    town,
    quiet({
      bridge: [
        { at: 0, to: 1, takes: 1 },
        { at: 5, to: 0, takes: 1 },
      ],
    }),
  );
  assert.deepEqual(closing.crash?.parts, ['boat', 'bridge']);
  assert.equal(closing.states.length - 1, 52);
});

test('a cart that is on the bridge when it lifts crashes', () => {
  const town = smallTown({ bridge: { deck: { x: [4.05, 6], y: [-1, 1] }, clearAt: 0.9 } });
  const run = play(town, quiet({ bridge: [{ at: 4.6, to: 1, takes: 1 }] }));
  assert.deepEqual(run.crash?.parts, ['tram', 'bridge']);
  assert.equal(run.states.length - 1, 47);
});

const craneOver = (radius: number) =>
  smallTown({
    crane: {
      swing: straight([5, 4, 0], [5, -4, 0], []).path,
      crateRadius: 0.5,
      plate: { at: [5, 0, 0], radius },
    },
  });

test('a cart that meets the crate on its way over the rails crashes, and one that comes after does not', () => {
  const swing = (at: number) =>
    quiet({
      crane: [
        { at, to: 1, takes: 2 },
        { at: 9, to: 0, takes: 2 },
      ],
    });
  const run = play(craneOver(0.1), swing(4));
  assert.deepEqual(run.crash?.parts, ['tram', 'crane']);
  assert.equal(play(craneOver(0.1), swing(0)).end, 'home');
});

test('a crate that has landed is out of the way of the carts, even on the rails', () => {
  const town = smallTown({
    crane: {
      swing: straight([5, 8, 0], [5, 0, 0], []).path,
      crateRadius: 0.5,
      plate: { at: [5, 0, 0], radius: 0.1 },
    },
  });
  const landsAt = (seconds: number) => play(town, quiet({ crane: [{ at: seconds - 1, to: 1, takes: 1 }] }));
  assert.equal(landsAt(2).end, 'home');
  assert.deepEqual(landsAt(5).crash?.parts, ['tram', 'crane']);
});

test('a cart leaves at its departure time and not before', () => {
  const town = withStops(smallTown(), 'tram', [
    { name: 'beach', at: 0, until: { departure: true } },
    { name: 'home', at: 10, until: { seconds: 0 }, job: true },
  ]);
  const run = play(town, { ...quiet(), departures: { tram: 2 } });
  assert.equal(run.states[20]?.movers.tram.s, 0);
  assert.equal(run.states[21]?.movers.tram.s.toFixed(6), '0.100000');
});

test('the crane does not start to swing while a cart stands on its plate', () => {
  const swing = quiet({ crane: [{ at: 4, to: 1, takes: 2 }] });
  const town = withStops(craneOver(2.04), 'boat', [
    { name: 'crate', at: 0, until: { once: 'crane' } },
    { name: 'light', at: 10, until: { seconds: 0 }, job: true },
  ]);
  const boatLeaves = (run: ReturnType<typeof play>) =>
    run.states.findIndex((state) => state.movers.boat.s > 0);
  // The tram is on the plate while its middle is within 2.54 m of 5, so until 7.6 s.
  const run = play(town, swing);
  assert.equal(boatLeaves(run), 97);
  // With the tram stopped short of the plate, the crane swings on time.
  assert.equal(boatLeaves(play(town, swing, { part: 'tram', tick: 20 })), 61);
  // With the tram stopped on it, the crane never swings.
  assert.equal(boatLeaves(play(town, swing, { part: 'tram', tick: 50 })), -1);
});

test('a machine can start the day at the far end of its travel', () => {
  const town = smallTown({ bridge: bridgeAcross });
  assert.equal(play(town, quiet({ bridge: { starts: 1, moves: [] } })).end, 'home');
  const closes = play(town, quiet({ bridge: { starts: 1, moves: [{ at: 1, to: 0, takes: 1 }] } }));
  assert.deepEqual(closes.crash?.parts, ['boat', 'bridge']);
});
