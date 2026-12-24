// Prints every litho sheet to models/out/sheets/*.png. node models/print/draw.mjs [name ...]
// What stands still is printed quiet. What moves has a strong colour that nothing else has.
import { mkdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';
import { bricks, C, dice, door, head, pane, Sheet, sun, tiles, wheat } from './press.mjs';

const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const town = JSON.parse(readFileSync(here('../../town/layout.json'), 'utf8'));
const sheets = [];
const sheet = (...args) => {
  const s = new Sheet(...args);
  sheets.push(s);
  return s;
};

const DIGITS = {
  0: 'M.5 .02C.16 .02 .06 .27 .06 .5S.16 .98 .5 .98 .94 .73 .94 .5 .84 .02 .5 .02z',
  1: 'M.18 .24L.56 .02V.98',
  5: 'M.84 .03H.22L.14 .46C.34 .34 .9 .3 .9 .65 .9 1.06 .3 1.05 .1 .84',
};
/** Numerals drawn with one even pen. */
function number(s, text, x, y, h, colour, wide) {
  const w = h * 0.6;
  const chars = [...String(text)];
  const widths = chars.map((ch) => (ch === '1' ? w * 0.72 : w));
  const gap = h * 0.2;
  let ox = x - (widths.reduce((a, b) => a + b, 0) + gap * (chars.length - 1)) / 2;
  for (const [i, ch] of chars.entries()) {
    const d = DIGITS[ch].replace(/([MLCSHV]?)([^MLCSHVz]*)(z?)/g, (_, cmd, rest, close) => {
      if (!cmd) return rest + close;
      const nums = (rest.match(/-?\d*\.?\d+/g) ?? []).map(Number);
      const put =
        cmd === 'H'
          ? nums.map((v) => ox + v * w)
          : cmd === 'V'
            ? nums.map((v) => y - h / 2 + v * h)
            : nums.map((v, k) => (k % 2 ? y - h / 2 + v * h : ox + v * w));
      return cmd + put.map((v) => v.toFixed(4)).join(' ') + close;
    });
    s.on('ink').line(d, wide, colour);
    ox += widths[i] + gap;
  }
}

// ---------------------------------------------------------------- the tray
{
  const {
    x: [x0, x1],
    y: [y0, y1],
  } = town.tray;
  const s = sheet('tray', x1 - x0, y1 - y0, { scale: 256, back: C.grass });
  const X = (x) => x - x0,
    Y = (y) => y1 - y;
  const run = (pts) => `M${pts.map(([x, y]) => `${X(x).toFixed(3)} ${Y(y).toFixed(3)}`).join('L')}`;
  const roll = dice(7);
  s.defs = '<filter id="wide"><feGaussianBlur stdDeviation="0.3"/></filter>';
  for (const [x, y, rx, ry] of [
    [-2.4, 2.75, 1.9, 0.5],
    [-2.7, -1.7, 1.2, 0.4],
    [3.0, 1.0, 0.8, 1.3],
    [-5.9, 0.7, 0.6, 0.6],
  ])
    s.on('paint').oval(X(x), Y(y), rx, ry, C.lawn);
  s.rect(
    0,
    0,
    s.w,
    s.h,
    'none',
    0,
    `stroke="${C.dark}" stroke-width="0.7" stroke-opacity="0.22" filter="url(#wide)"`,
  );
  // the beach
  const beach = 'M2.9 -3.6C2.95 -2.75 3.1 -1.75 3.9 -1.6S4.86 -1.0 4.82 0S4.74 2 4.8 3.5L5.4 3.6V-3.6z'
    .replace(/(-?[\d.]+) (-?[\d.]+)/g, (_, a, b) => `${X(+a)} ${Y(+b)}`)
    .replace('V-3.6', `V${Y(-3.6)}`);
  s.path(beach, C.sand).line(beach, 0.03, '#f6ecca');
  // one path, from the mill to the bakery
  const road = run([
    [-5.05, 1.35],
    [-5.3, 0.9],
    [-5.32, 0.4],
    [-5.2, -0.1],
  ]);
  s.line(road, 0.36, C.sand);
  const paved = (x, y, w, h) => {
    s.on('paint').rect(X(x), Y(y + h), w, h, C.stone);
    const size = 0.36;
    for (let r = 0; r * size < h - 0.01; r++)
      for (let c = -1; c * size * 1.4 < w; c++) {
        const bx = Math.max(0, (c + (r % 2) / 2) * size * 1.4),
          ex = Math.min(w, (c + 1 + (r % 2) / 2) * size * 1.4),
          tall = Math.min(size, h - r * size);
        if (ex - bx < 0.03) continue;
        if (roll() < 0.25) s.on('paint').rect(X(x) + bx, Y(y + h) + r * size, ex - bx, tall, '#d3cab4');
        s.on('paint').box(X(x) + bx, Y(y + h) + r * size, ex - bx, tall, 0.012, 0, '#c4baa4');
        s.on('relief').rect(
          X(x) + bx + 0.012,
          Y(y + h) + r * size + 0.012,
          ex - bx - 0.024,
          tall - 0.024,
          '#fff',
          0.01,
          'fill-opacity="0.35"',
        );
      }
  };
  paved(-0.62, -0.18, 1.17, 3.58);
  paved(-0.42, -3.5, 0.97, 2.06);
  paved(2.05, -3.5, 0.42, 2.06);
  paved(2.05, -0.18, 0.42, 3.58);
  paved(-3.5, -2.2, 1.2, 0.9);
  // where the crate waits
  const [pileX, pileY] = town.crane.swing.points[0];
  s.on('paint').rect(X(pileX) - 0.38, Y(pileY) - 0.38, 0.76, 0.76, C.stone, 0.05);
  s.box(X(pileX) - 0.32, Y(pileY) - 0.32, 0.64, 0.64, 0.03, 0.03, C.joint);
  // rail beds: few, wide sleepers, close in tone to what they lie on
  for (const id of ['tram', 'ring']) {
    const d = run(town.tracks[id].points);
    s.on('paint').line(d, 1.0, C.dark, 'stroke-opacity="0.5"').line(d, 0.94, C.bed);
    s.on('relief').line(d, 0.94, '#fff', 'stroke-opacity="0.45"');
    // the ring's last curve joins the straight, so it brings no sleepers of its own
    const { points, length } = town.tracks[id];
    const end = length * (id === 'ring' ? 0.95 : 0.985);
    for (let along = 0.2; along < end; along += 0.43) {
      const i = Math.min(Math.round((along / length) * (points.length - 1)), points.length - 2);
      const [p, q] = [points[Math.max(i - 2, 0)], points[Math.min(i + 2, points.length - 1)]];
      const [x, y] = points[i];
      if (Math.max(Math.abs(x + 1.1), Math.abs(y + 0.8)) < 0.52) continue;
      const turn = (Math.atan2(p[1] - q[1], q[0] - p[0]) * 180) / Math.PI;
      const tie = (plate, fill, more) =>
        s
          .on(plate)
          .rect(
            -0.085,
            -0.4,
            0.17,
            0.8,
            fill,
            0.012,
            `transform="translate(${X(x)} ${Y(y)}) rotate(${turn})" ${more}`,
          );
      tie('paint', C.tie, '');
      tie('relief', '#fff', 'fill-opacity="0.8"');
    }
  }
  // the diamond, where the tram line crosses the ring: a plain pressed plate
  s.on('paint').rect(X(-1.1) - 0.47, Y(-0.8) - 0.47, 0.94, 0.94, C.bed, 0.05);
  s.box(X(-1.1) - 0.44, Y(-0.8) - 0.44, 0.88, 0.88, 0.022, 0.05, C.tie);
  // the plate, where the crate crosses the rails
  {
    const [x, y] = town.crane.plate.at;
    const circle = (r, wide, colour, more = '') =>
      `<circle cx="${X(x)}" cy="${Y(y)}" r="${r}" fill="none" stroke="${colour}" stroke-width="${wide}" ${more}/>`;
    const step = (2 * Math.PI * 0.575) / 28;
    s.on('paint').add(circle(0.575, 0.13, C.navy));
    s.add(circle(0.575, 0.13, C.yellow, `stroke-dasharray="${step} ${step}"`));
  }
  s.on('paint').rect(X(0.55), 0, 1.5, s.h, C.water);
  // a little grass, printed in the same green
  const near = (x, y, gap) =>
    [...town.tracks.ring.points, ...town.tracks.tram.points].some(
      (p) => Math.hypot(p[0] - x, p[1] - y) < gap,
    );
  for (let i = 0; i < 260; i++) {
    const x = roll(-6.3, 4.6),
      y = roll(-3.2, 3.1);
    if (
      (x > -0.8 && x < 2.6) ||
      (x > 2.8 && y < -1.4) ||
      near(x, y, 0.62) ||
      (x > -2.7 && x < -1.7 && y > -0.2 && y < 0.8) ||
      (x > -3.6 && x < -2.2 && y > -2.3 && y < -1.2) ||
      (x < -4.9 && x > -5.7 && y < 1.7 && y > -0.4)
    )
      continue;
    s.on('paint').line(
      `M${X(x) - 0.04} ${Y(y) - 0.05}l0.03 0.05l0.012 -0.08l0.012 0.08l0.032 -0.05`,
      0.014,
      C.leaf,
    );
  }
}

// the band round the side of the tray, one metre to a repeat
{
  const s = sheet('apron', 1, 0.8, { scale: 512, back: C.navy });
  s.rect(0, 0.07, 1, 0.022, C.cream);
  for (const x of [0, 0.5, 1]) {
    const d = `M${x - 0.225} 0.6V0.4a0.225 0.225 0 0 1 0.45 0V0.6z`;
    s.on('paint').path(d, '#274a80').line(d, 0.016, C.cream);
    s.on('relief').path(d, '#fff', 'fill-opacity="0.4"');
    sun(s, x, 0.592, 0.175, { rays: 7, half: true, face: C.amber, ray: '#f3cf83' });
  }
  for (const x of [0.25, 0.75]) {
    s.on('paint').disc(x, 0.25, 0.026, C.amber);
    s.on('relief').disc(x, 0.25, 0.026, '#fff');
  }
  s.on('paint').rect(0, 0.6, 1, 0.022, C.cream);
}

// the canal: calm water with a few white marks, and its stone walls
{
  const s = sheet('water', 1.5, 7.9, { back: C.water });
  const roll = dice(23);
  s.defs = '<filter id="wide"><feGaussianBlur stdDeviation="0.12"/></filter>';
  for (const x of [0, 1.5]) s.on('paint').line(`M${x} 0V7.9`, 0.34, C.deepWater, 'filter="url(#wide)"');
  for (let y = 0.1; y < 7.9; y += 0.27) {
    let d = `M-0.1 ${y}`;
    for (let x = -0.1; x < 1.6; x += 0.5) d += `q0.125 ${-0.05} 0.25 0t0.25 0`;
    s.on('relief').line(d, 0.13, '#fff', 'stroke-opacity="0.22"');
  }
  for (let i = 0; i < 17; i++) {
    const [x, y, w] = [roll(0.22, 0.98), 0.75 + i * 0.4 + roll(-0.1, 0.1), roll(0.09, 0.15)];
    s.on('paint').line(`M${x} ${y}q${w / 2} ${-w * 0.4} ${w} 0t${w} 0`, 0.024, C.pale);
  }
  const w = sheet('quay', 2, 0.35, { back: C.stone });
  bricks(w, 0, 0, 2, 0.35, {
    fill: '#cfc5ad',
    shade: '#c5baa1',
    joint: '#a4987f',
    size: [0.33, 0.175],
    seed: 5,
  });
}

// ---------------------------------------------------------------- buildings
const awning = (s, x, y, w, h, c) => {
  const k = Math.round(w / 0.11);
  for (let i = 0; i < k; i++) {
    const d = `M${x + (i * w) / k} ${y}h${w / k}v${h}a${w / k / 2} ${w / k / 2} 0 0 1 ${-w / k} 0z`;
    s.on('paint')
      .path(d, i % 2 ? C.white : c)
      .on('ink')
      .line(d, 0.009);
    s.on('relief').path(d, '#fff');
  }
};
const quoins = (s, w, h, c, foot = 0.1) => {
  s.on('paint').rect(0, h - foot, w, foot, C.joint);
  s.on('ink').line(`M0 ${h - foot}H${w}`, 0.01);
  for (let y = 0; y < h - foot; y += 0.13)
    for (const x of [0, w]) {
      const wide = Math.round(y / 0.13) % 2 ? 0.07 : 0.11;
      s.panel(x ? x - wide : 0, y, wide, 0.12, c, { wide: 0.006, up: 0.6 });
    }
};
{
  const wall = C.wall;
  const f = sheet('bakery-front', 1.7, 1, { scale: 320, back: wall });
  quoins(f, 1.7, 1, C.white);
  door(f, 0.7, 0.44, 0.3, 0.46, C.bark, { arch: true });
  for (const x of [0.17, 1.09]) {
    pane(f, x, 0.45, 0.44, 0.33, { bars: [3, 1], glass: '#6b4731', sill: C.white });
    for (let i = 0; i < 3; i++) f.on('paint').oval(x + 0.1 + i * 0.12, 0.72, 0.05, 0.034, '#dc9a4a');
    awning(f, x - 0.04, 0.3, 0.52, 0.13, C.yellow);
  }
  f.panel(0.54, 0.12, 0.62, 0.24, C.yellow, { r: 0.04, up: 1 });
  for (const x of [0.7, 0.85, 1.0]) wheat(f, x, 0.34, 0.2, C.white, C.bark);
  const g = sheet('bakery-side', 1.1, 1.5, { scale: 320, back: wall });
  quoins(g, 1.1, 1, C.white);
  for (const plate of ['paint', 'ink', 'relief'])
    g.plates[plate] = g.plates[plate].map((t) => `<g transform="translate(0 .5)">${t}</g>`);
  pane(g, 0.36, 0.62, 0.38, 0.32, { shutters: C.sage, sill: C.white });
  pane(g, 0.36, 1.1, 0.38, 0.24, { bars: [3, 1], sill: C.white });
  tiles(sheet('bakery-roof', 1.9, 0.85, { scale: 320 }), 0, 0, 1.9, 0.85, '#efb02a', '#e2a01d', {
    size: 0.17,
  });
  bricks(sheet('chimney', 0.8, 0.5, { scale: 320 }), 0, 0, 0.8, 0.5, {
    fill: '#c9a583',
    shade: '#ba9471',
    joint: '#ecdfc4',
    size: [0.1, 0.055],
  });
}
{
  const f = sheet('station-front', 1, 0.62, { scale: 400, back: C.wall });
  f.panel(0, 0.54, 1, 0.08, C.joint, { up: 0.6, wide: 0.008 });
  door(f, 0.39, 0.2, 0.22, 0.34, C.bark, { arch: true });
  pane(f, 0.1, 0.22, 0.18, 0.24, { sill: C.white });
  pane(f, 0.72, 0.22, 0.18, 0.24, { sill: C.white });
  awning(f, 0.04, 0.05, 0.92, 0.1, C.red);
  const g = sheet('station-side', 0.7, 1, { scale: 400, back: C.wall });
  g.panel(0, 0.92, 0.7, 0.08, C.joint, { up: 0.6, wide: 0.008 });
  g.on('paint').disc(0.35, 0.33, 0.15, C.ink).disc(0.35, 0.33, 0.124, C.white);
  for (let i = 0; i < 12; i++) {
    const [c, z] = [Math.cos(i * 0.5236), Math.sin(i * 0.5236)];
    g.on('ink').line(
      `M${0.35 + c * 0.088} ${0.33 + z * 0.088}L${0.35 + c * 0.108} ${0.33 + z * 0.108}`,
      0.013,
    );
  }
  g.line('M.35 .33V.245', 0.02).line('M.35 .33L.41 .36', 0.02);
  g.on('relief').disc(0.35, 0.33, 0.15, '#fff');
  pane(g, 0.09, 0.58, 0.19, 0.24, { sill: C.white, face: head(C.navy, C.slate) });
  pane(g, 0.42, 0.58, 0.19, 0.24, { sill: C.white });
  tiles(sheet('station-roof', 1.2, 0.6, { scale: 400 }), 0, 0, 1.2, 0.6, '#cf2f20', '#bd2416', {
    size: 0.15,
    seed: 4,
  });
}
{
  const boards = (s, w, h) => {
    s.on('paint').rect(0, 0, w, h, C.wall);
    for (let x = 0; x < w; x += 0.1) {
      s.on('paint').line(`M${x} 0V${h}`, 0.01, '#cfc2a4');
      s.on('relief').rect(x + 0.01, 0, 0.08, h, '#fff', 0, 'fill-opacity=".3"');
    }
  };
  const f = sheet('boat-house-front', 1, 0.55, { scale: 400 });
  boards(f, 1, 0.55);
  door(f, 0.28, 0.08, 0.44, 0.47, C.slate, { arch: true });
  const g = sheet('boat-house-side', 0.8, 0.95, { scale: 400 });
  boards(g, 0.8, 0.95);
  for (let i = 0; i < 8; i++) {
    const [a, b, r] = [(i * Math.PI) / 4, ((i + 1) * Math.PI) / 4, 0.105];
    g.on('paint').add(
      `<path d="M${0.4 + Math.cos(a) * r} ${0.36 + Math.sin(a) * r}A${r} ${r} 0 0 1 ${0.4 + Math.cos(b) * r} ${0.36 + Math.sin(b) * r}" fill="none" stroke="${i % 2 ? C.white : C.slate}" stroke-width=".07"/>`,
    );
  }
  g.on('relief').add('<circle cx=".4" cy=".36" r=".105" fill="none" stroke="#fff" stroke-width=".07"/>');
  pane(g, 0.24, 0.6, 0.32, 0.2, { bars: [3, 1], sill: C.white });
  tiles(sheet('boat-house-roof', 1.2, 0.62, { scale: 400 }), 0, 0, 1.2, 0.62, '#a9b2ad', '#9ca6a2', {
    size: 0.15,
    seed: 9,
  });
}
for (const [name, w] of [
  ['hotel-front', 1.2],
  ['hotel-side', 1.1],
]) {
  const h = 0.86;
  const s = sheet(name, w, h, { scale: 360, back: '#ecd6b8' });
  quoins(s, w, h, C.white, 0.07);
  for (let i = 0; i < 3; i++) {
    const x = w / 2 - 0.09 + (i - 1) * 0.32;
    pane(s, x, 0.1, 0.18, 0.22, { shutters: C.sage, curtain: C.white, sill: null });
    if (i !== 1)
      pane(s, x - 0.02, 0.49, 0.22, 0.24, {
        bars: [2, 1],
        sill: C.white,
        face: i ? head(C.sage, C.slate) : undefined,
      });
    awning(s, x - 0.05, 0.4, 0.28, 0.08, C.sage);
  }
  door(s, w / 2 - 0.1, 0.49, 0.2, 0.31, C.bark);
  s.panel(0.06, 0.345, w - 0.12, 0.035, C.white, { up: 1, wide: 0.008 });
}
tiles(sheet('hotel-roof', 1.3, 0.75, { scale: 360 }), 0, 0, 1.3, 0.75, '#93a3a6', '#87989c', {
  size: 0.15,
  seed: 6,
});
{
  const s = sheet('light', 1.5, 1, { scale: 320, back: C.white });
  for (const y of [0.0, 0.4, 0.8]) s.on('paint').rect(0, y, 1.5, 0.2, C.blue);
  for (const y of [0.2, 0.4, 0.6, 0.8]) s.on('ink').line(`M0 ${y}H1.5`, 0.01);
  for (const x of [0.19, 0.94]) {
    door(s, x, 0.72, 0.16, 0.28, C.navy, { arch: true });
    pane(s, x + 0.03, 0.24, 0.1, 0.12, { sill: null });
  }
  for (const x of [0.56, 1.31]) pane(s, x, 0.24, 0.1, 0.12, { sill: null });
}

// ---------------------------------------------------------------- the machines
{
  const s = sheet('mill', 4.776, 2.3, { scale: 288, back: '#f5ecd6' });
  const p = 4.776 / 8;
  bricks(s, 0, 1.72, 4.776, 0.58, {
    fill: '#cfc4ab',
    shade: '#c4b89d',
    joint: '#a99d85',
    size: [p / 3, 0.115],
    seed: 12,
  });
  s.panel(0, 1.66, 4.776, 0.07, C.white, { up: 1 });
  for (let i = 0; i < 8; i++) {
    const x = i * p;
    for (let y = 0.14; y < 1.6; y += 0.16) {
      s.on('paint').line(`M${x} ${y}h${p}`, 0.008, '#d2c6a8');
      s.on('relief').rect(x, y + 0.01, p, 0.14, '#fff', 0, 'fill-opacity=".35"');
    }
    s.on('paint').rect(x + p - 0.026, 0, 0.052, 1.66, C.sage);
    s.rect(x, 0, p, 0.08, C.sage);
  }
  s.on('paint').rect(0, 0, 0.026, 1.66, C.sage);
  const mid = (i) => (i + 0.5) * p;
  door(s, mid(7) - 0.14, 1.78, 0.28, 0.5, C.bottle, { arch: true });
  pane(s, mid(7) - 0.12, 1.14, 0.24, 0.27, { shutters: C.bottle, face: head(C.white, C.slate) });
  for (const i of [0, 6, 2, 4]) {
    pane(s, mid(i) - 0.11, 0.82, 0.22, 0.27, { shutters: C.bottle });
    pane(s, mid(i) - 0.1, 1.86, 0.2, 0.24, {});
  }
  s.on('paint').disc(mid(7), 0.62, 0.17, C.yellow);
  s.on('relief').disc(mid(7), 0.62, 0.17, '#fff');
  for (const [dx, h] of [
    [-0.06, 0.18],
    [0.06, 0.18],
    [0, 0.24],
  ])
    wheat(s, mid(7) + dx, 0.74, h, C.white, C.bark);
  tiles(sheet('mill-cap', 1.6, 0.6, { scale: 320 }), 0, 0, 1.6, 0.6, '#aebaa9', '#a1ae9d', {
    size: 0.15,
    seed: 8,
  });
  const v = sheet('sail', 1.2, 0.48, { scale: 400, back: C.bottle });
  v.on('paint').box(0.02, 0.02, 1.16, 0.44, 0.012, 0, '#6f9c80');
}

/** Where the middles of the four sides fall on a band that wraps a rounded box, starting at the back. */
function round(L, W, r) {
  const [q, a, b] = [(Math.PI * r) / 2, W / 2 - r, L - 2 * r];
  return {
    length: 4 * a + 2 * b + 4 * q,
    right: a + q + b / 2,
    front: 2 * a + 2 * q + b,
    left: 3 * a + 3 * q + 1.5 * b,
  };
}
{
  const m = round(1.86, 0.88, 0.24),
    H = 0.56;
  const s = sheet('tram', m.length, H, { scale: 400, back: C.red });
  s.on('paint')
    .rect(0, 0, m.length, 0.28, C.cream)
    .rect(0, 0.272, m.length, 0.03, C.yellow)
    .rect(0, H - 0.05, m.length, 0.05, C.ink);
  s.on('ink').line(`M0 .272H${m.length}M0 .302H${m.length}`, 0.008);
  const hats = [C.navy, C.bark, C.bottle, C.blue, C.ink],
    coats = [C.slate, C.yellow, C.red, C.orange, C.leaf];
  for (const [k, x] of [m.right, m.left].entries()) {
    for (let i = 0; i < 5; i++)
      pane(s, x + (i - 2.5) * 0.27 + 0.02, 0.04, 0.23, 0.215, {
        frame: C.deep,
        bars: [1, 1],
        sill: null,
        face: (i + k) % 4 === 3 ? undefined : head(hats[(i + k) % 5], coats[(i * 2 + k) % 5]),
      });
    s.on('paint').disc(x, 0.41, 0.08, C.cream);
    s.on('relief').disc(x, 0.41, 0.08, '#fff');
    number(s, 5, x, 0.41, 0.095, C.deep, 0.02);
    for (const dx of [-0.42, 0.42]) {
      s.on('paint').line(`M${x + dx - 0.25} .37h.5v.08h-.5z`, 0.012, C.yellow);
      s.on('relief').rect(x + dx - 0.25, 0.37, 0.5, 0.08, '#fff', 0, 'fill-opacity=".7"');
    }
  }
  for (const x of [m.front, 0, m.length]) {
    pane(s, x - 0.19, 0.04, 0.38, 0.215, {
      frame: C.deep,
      bars: [1, 1],
      sill: null,
      face: x === m.front ? head(C.navy, C.navy) : undefined,
    });
    s.on('paint').disc(x, 0.41, 0.075, C.yellow).disc(x, 0.41, 0.05, C.white);
    s.on('ink').add(
      `<circle cx="${x}" cy=".41" r=".075" fill="none" stroke="${C.ink}" stroke-width=".012"/>`,
    );
    s.on('relief').disc(x, 0.41, 0.075, '#fff');
  }
  const r = sheet('tram-roof', 1.86, 0.88, { scale: 320, back: C.red });
  r.on('paint')
    .box(0.24, 0.17, 1.38, 0.54, 0.028, 0.16, C.cream)
    .box(0.1, 0.09, 1.66, 0.7, 0.016, 0.2, C.cream);
  r.on('relief').rect(0.24, 0.17, 1.38, 0.54, '#fff', 0.16, 'fill-opacity=".9"');
}
{
  const s = sheet('cart-side', 1.12, 0.36, { scale: 400, back: C.yellow });
  s.on('paint').box(0.04, 0.04, 1.04, 0.28, 0.016, 0.03, C.white);
  for (const x of [0.28, 0.56, 0.84]) wheat(s, x, 0.29, 0.22, C.white, C.bark);
  s.on('relief').rect(0.05, 0.05, 1.02, 0.26, '#fff', 0.03, 'fill-opacity=".6"');
  const e = sheet('cart-end', 0.84, 0.36, { scale: 400, back: C.yellow });
  e.on('paint').box(0.04, 0.04, 0.76, 0.28, 0.016, 0.03, C.white);
  wheat(e, 0.42, 0.29, 0.22, C.white, C.bark);
  const m = round(0.36, 0.82, 0.1);
  const c = sheet('cart-nose', m.length, 0.36, { scale: 400, back: C.yellow });
  c.on('paint').rect(0, 0.31, m.length, 0.05, C.ink);
  c.panel(m.front - 0.15, 0.06, 0.3, 0.2, C.ink, { r: 0.03, up: 1 });
  for (let i = 1; i < 6; i++) c.on('paint').line(`M${m.front - 0.15 + i * 0.05} .08v.16`, 0.014, C.cream);
  for (const dx of [-0.27, 0.27]) {
    c.on('paint')
      .disc(m.front + dx, 0.16, 0.07, C.ink)
      .disc(m.front + dx, 0.16, 0.055, C.white);
    c.on('relief').disc(m.front + dx, 0.16, 0.07, '#fff');
  }
  const b = sheet('sack', 1, 0.8, { scale: 320, back: '#faf4e2' });
  b.on('paint').line('M0 .13H1M0 .67H1', 0.028, C.amber);
  for (const [x, h] of [
    [0.4, 0.3],
    [0.6, 0.3],
    [0.5, 0.38],
  ])
    wheat(b, x, 0.58, h, C.amber, C.bark);
}
{
  const s = sheet('hull', 4.6, 0.42, { scale: 360, back: C.blue });
  s.on('paint')
    .rect(0, 0, 4.6, 0.08, C.white)
    .rect(0, 0.3, 4.6, 0.12, C.navy)
    .rect(0, 0.285, 4.6, 0.022, C.white);
  s.on('ink').line('M0 .08H4.6', 0.01);
  for (let x = 0.3; x < 4.5; x += 0.3) {
    s.on('paint').disc(x, 0.18, 0.046, C.white).disc(x, 0.18, 0.03, C.glass);
    s.on('relief').disc(x, 0.18, 0.046, '#fff');
  }
  const d = sheet('deck', 1.8, 0.9, { scale: 320, back: '#dcb27a' });
  for (let y = 0.05; y < 0.9; y += 0.1) {
    d.on('paint').line(`M0 ${y}H1.8`, 0.01, '#a87c4a');
    d.on('relief').rect(0, y + 0.01, 1.8, 0.08, '#fff', 0, 'fill-opacity=".4"');
  }
  const m = round(0.52, 0.6, 0.1);
  const c = sheet('boat-cabin', m.length, 0.36, { scale: 400, back: C.white });
  c.on('paint').rect(0, 0.28, m.length, 0.08, C.blue);
  for (const x of [m.right, m.left, 0, m.length]) {
    c.on('paint').disc(x, 0.15, 0.078, C.blue).disc(x, 0.15, 0.052, C.glass);
    c.on('relief').disc(x, 0.15, 0.078, '#fff');
  }
  pane(c, m.front - 0.2, 0.06, 0.4, 0.18, {
    frame: C.blue,
    bars: [3, 1],
    sill: null,
    face: head(C.white, C.navy),
  });
  const k = sheet('crate', 0.6, 0.6, { scale: 400, back: '#cf9a58' });
  for (let i = 0; i < 5; i++) {
    k.on('ink').line(`M0 ${0.12 * i}H.6`, 0.012, C.bark);
    k.on('relief').rect(0, 0.12 * i + 0.008, 0.6, 0.104, '#fff', 0, 'fill-opacity=".3"');
  }
  for (const [x, y, w, h] of [
    [0, 0, 0.1, 0.6],
    [0.5, 0, 0.1, 0.6],
    [0, 0, 0.6, 0.1],
    [0, 0.5, 0.6, 0.1],
  ])
    k.panel(x, y, w, h, '#e4b876', { wide: 0.009 });
  for (const x of [0.05, 0.55]) for (const y of [0.05, 0.55]) k.on('paint').disc(x, y, 0.017, C.bark);
}

const hazard = (s, x, y, w, h, step = 0.1, dark = C.navy) => {
  s.on('paint').rect(x, y, w, h, C.yellow);
  const count = Math.ceil((w + h) / step / 2) + 1;
  const bars = Array.from(
    { length: count },
    (_, i) => `<path d="M${i * step * 2 - h} ${h}l${h} ${-h}h${step}l${-h} ${h}z" fill="${dark}"/>`,
  );
  s.add(`<svg x="${x}" y="${y}" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${bars.join('')}</svg>`);
};
{
  const u = sheet('bridge-under', 1.5, 1.2, { scale: 320, back: '#34507f' });
  for (const y of [0.14, 0.6]) {
    const cross = `M.14 ${y}L1.36 ${y + 0.46}M1.36 ${y}L.14 ${y + 0.46}`;
    u.on('paint').line(cross, 0.09, C.navy);
    u.on('relief').line(cross, 0.08, '#fff');
  }
  hazard(u, 0, 0, 1.5, 0.12, 0.125);
  hazard(u, 0, 1.08, 1.5, 0.12, 0.125);
  hazard(u, 1.36, 0.12, 0.14, 0.96, 0.12);
  const d = sheet('bridge-deck', 1.5, 1.2, { scale: 320, back: '#34507f' });
  for (let x = 0.045; x < 1.5; x += 0.25) {
    d.on('paint').rect(x, 0.2, 0.16, 0.8, '#c4ad86');
    d.on('relief').rect(x, 0.2, 0.16, 0.8, '#fff');
  }
  hazard(d, 0, 0, 1.5, 0.16, 0.125);
  hazard(d, 0, 1.04, 1.5, 0.16, 0.125);
  const p = sheet('bridge-post', 0.24, 1.7, { scale: 320, back: C.navy });
  p.on('paint').box(0.045, 0.06, 0.15, 1.56, 0.014, 0.02, '#5d79a8');
  const b = sheet('bridge-beam', 1.44, 0.3, { scale: 320 });
  hazard(b, 0, 0, 1.44, 0.3, 0.144);
  const e = sheet('buffer', 0.86, 0.2, { scale: 320, back: C.cream });
  for (const x of [0.12, 0.62]) e.on('paint').rect(x, 0, 0.12, 0.2, C.slate);
}
{
  const s = sheet('crane-drum', 2.83, 0.34, { scale: 320, back: C.slate });
  s.on('paint').rect(0, 0.1, 2.83, 0.12, C.stone);
  const m = round(0.74, 0.62, 0.08);
  const c = sheet('crane-cab', m.length, 0.62, { scale: 400, back: C.orange });
  c.on('paint').rect(0, 0.44, m.length, 0.18, C.ink).rect(0, 0.42, m.length, 0.025, C.white);
  for (const x of [m.right, m.left]) {
    pane(c, x - 0.24, 0.1, 0.24, 0.24, {
      frame: C.white,
      bars: [1, 1],
      sill: null,
      face: head(C.yellow, C.slate),
    });
    pane(c, x + 0.05, 0.1, 0.19, 0.24, { frame: C.white, bars: [1, 1], sill: null });
  }
  pane(c, m.front - 0.19, 0.08, 0.38, 0.27, { frame: C.white, bars: [2, 1], sill: null });
  const a = sheet('crane-arm', 3.1, 0.24, { scale: 320, back: C.orange });
  a.on('paint').box(0.016, 0.016, 3.068, 0.208, 0.014, 0, '#f9b27a');
  const k = sheet('crane-mast', 0.34, 1.6, { scale: 320, back: C.orange });
  for (let y = 0.05; y < 1.5; y += 0.3) {
    k.on('paint').line(`M.06 ${y}l.22 .3M.28 ${y}l-.22 .3`, 0.045, C.ink);
    k.on('relief').line(`M.06 ${y}l.22 .3M.28 ${y}l-.22 .3`, 0.045, '#fff');
  }
}
{
  const s = sheet('signal-arm', 1.1, 0.3, { scale: 400, back: C.red });
  s.on('paint').rect(0.72, 0, 0.14, 0.3, C.white);
  s.box(0.014, 0.014, 1.072, 0.272, 0.014, 0, C.white);
  const p = sheet('signal-post', 0.2, 2.2, { scale: 320, back: C.white });
  for (let y = 0.3; y < 2.2; y += 0.55) p.on('paint').rect(0, y, 0.2, 0.275, C.ink);
  const t = sheet('tree', 0.8, 1, { scale: 320, back: C.leaf });
  const roll = dice(21);
  t.rect(0.35, 0.7, 0.1, 0.3, C.bark);
  t.on('paint').path('M0 0H.8V.72H0z', C.leaf);
  for (let i = 0; i < 44; i++) {
    const [x, y] = [roll(0, 0.8), roll(0, 0.7)];
    const d = `M${x - 0.06} ${y}a.06 .06 0 0 1 .12 0`;
    t.on('paint').line(d, 0.02, roll() < 0.5 ? C.lawn : C.dark);
    t.on('relief').line(d, 0.04, '#fff', 'stroke-opacity=".6"');
  }
}

// ---------------------------------------------------------------- the dial, 20 seconds round
{
  const s = sheet('dial', 2, 2, { scale: 512, back: C.amber, slip: [0.003, 0.002] });
  const p = (t, r) => {
    const a = (t / 20) * Math.PI * 2 - Math.PI / 2;
    return `${(1 + Math.cos(a) * r).toFixed(4)} ${(1 + Math.sin(a) * r).toFixed(4)}`;
  };
  s.on('paint').disc(1, 1, 0.985, '#fbb02a');
  s.disc(1, 1, 0.4, '#fdc557');
  s.on('ink').add(`<circle cx="1" cy="1" r=".4" fill="none" stroke="${C.ink}" stroke-width=".014"/>`);
  s.on('relief').disc(1, 1, 0.4, '#fff', 'fill-opacity=".5"');
  for (let t = 0; t < 20; t += 1) {
    const big = t % 5 === 0;
    s.on('ink').line(`M${p(t, 0.95)}L${p(t, big ? 0.865 : 0.89)}`, big ? 0.05 : 0.022);
  }
  for (const t of [0, 5, 10, 15]) {
    const [x, y] = p(t, t % 10 ? 0.61 : 0.655)
      .split(' ')
      .map(Number);
    number(s, t, x, y, 0.23, C.ink, 0.048);
  }
}

const wanted = process.argv.slice(2);
const out = here('../out/sheets');
mkdirSync(out, { recursive: true });
await Promise.all(
  sheets
    .filter((s) => !wanted.length || wanted.includes(s.name))
    .flatMap((s) => [
      sharp(Buffer.from(s.svg('print')), { unlimited: true })
        .png()
        .toFile(`${out}/${s.name}.png`),
      sharp(Buffer.from(s.svg('relief')), { unlimited: true })
        .png()
        .toFile(`${out}/${s.name}.relief.png`),
    ]),
);
console.log(`${wanted.length || sheets.length} sheets printed`);
