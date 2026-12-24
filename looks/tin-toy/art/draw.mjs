// Prints every litho sheet to out/sheets/*.png. node art/draw.mjs [name ...]
import { mkdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { bricks, C, dice, door, head, pane, Sheet, sun, tiles, wheat } from './press.mjs';

const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const town = JSON.parse(readFileSync(here('../../../town/layout.json'), 'utf8'));
const sheets = [];
const sheet = (...args) => {
  const s = new Sheet(...args);
  sheets.push(s);
  return s;
};

const DIGITS = {
  0: 'M.5 0C.1 0 .05 .3 .05 .5S.1 1 .5 1 .95 .7 .95 .5 .9 0 .5 0z',
  1: 'M.2 .22L.55 0V1',
  2: 'M.08 .25C.1 -.08 .9 -.08 .88 .28 .86 .5 .2 .75 .08 1H.92',
  5: 'M.85 0H.2L.12 .45C.4 .3 .92 .36 .9 .68 .88 1.08 .25 1.08 .08 .82',
  7: 'M.08 0H.92L.4 1',
};
function number(s, text, x, y, h, colour, wide = 0.2) {
  const w = h * 0.62;
  const step = w * 1.35;
  [...String(text)].forEach((ch, i) => {
    const ox = x - (step * String(text).length - (step - w)) / 2 + i * step;
    s.on('paint').add(
      `<path d="${DIGITS[ch]}" transform="translate(${ox} ${y - h / 2}) scale(${w} ${h})" fill="none" stroke="${colour}" stroke-width="${wide}" stroke-linejoin="round"/>`,
    );
  });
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
  s.defs = '<filter id="wide"><feGaussianBlur stdDeviation="0.22"/></filter>';
  // broad flat tones, as a second green would be printed
  for (const [x, y, rx, ry, c] of [
    [-2.8, 2.7, 2.2, 0.55, C.lime],
    [-5.7, 0.6, 0.8, 0.7, C.lime],
    [-2.8, -1.75, 1.1, 0.42, C.lime],
    [-0.2, -2.1, 0.55, 0.9, C.lime],
    [2.8, 1.2, 0.7, 1, C.lime],
    [-6, -2.8, 0.7, 0.6, C.lime],
  ]) {
    s.on('paint').oval(X(x), Y(y), rx, ry, c);
    s.oval(X(x) + 0.05, Y(y) + 0.05, rx, ry, 'url(#pale)', 'fill-opacity="0.25"');
  }
  s.rect(
    0,
    0,
    s.w,
    s.h,
    'none',
    0,
    `stroke="${C.dark}" stroke-width="0.9" stroke-opacity="0.30" filter="url(#wide)"`,
  );
  // beach
  const beach = 'M3.0 -3.6C3.05 -2.7 3.2 -1.75 3.9 -1.55S4.9 -1.0 4.86 0S4.78 2 4.84 3.5L5.4 3.6V-3.6z'
    .replace(/(-?[\d.]+) (-?[\d.]+)/g, (_, a, b) => `${X(+a)} ${Y(+b)}`)
    .replace('V-3.6', `V${Y(-3.6)}`);
  s.path(beach, C.sand).on('ink').line(beach, 0.016, C.brown);
  s.on('paint');
  for (let i = 0; i < 170; i++) {
    const x = roll(3.15, 5.15),
      y = roll(-3.4, -1.7);
    s.disc(X(x), Y(y), roll(0.007, 0.014), roll() < 0.5 ? C.brown : C.white);
  }
  // crop rows in the ring
  s.path(
    `${run([
      [-3.72, -1.42],
      [-1.72, -1.42],
      [-1.72, -1.95],
      [-2.0, -2.15],
      [-3.45, -2.15],
      [-3.72, -1.95],
    ])}z`,
    '#a97a45',
  );
  s.on('ink').line(
    `${run([
      [-3.72, -1.42],
      [-1.72, -1.42],
      [-1.72, -1.95],
      [-2.0, -2.15],
      [-3.45, -2.15],
      [-3.72, -1.95],
    ])}z`,
    0.014,
  );
  for (let r = 0; r < 4; r++)
    for (let c = 0; c < 13; c++) {
      const x = X(-3.55 + c * 0.142),
        y = Y(-1.53 - r * 0.165);
      if (r === 3 && (c < 1 || c > 11)) continue;
      s.on('paint').disc(x, y, 0.052, r % 2 ? C.lime : C.leaf);
      s.on('ink').add(
        `<circle cx="${x}" cy="${y}" r="0.052" fill="none" stroke="${C.dark}" stroke-width="0.012"/>`,
      );
      s.on('relief').disc(x, y, 0.05, '#fff', 'fill-opacity="0.7"');
      if (r % 2) s.on('paint').disc(x, y, 0.02, C.orange);
    }
  // roads: mill to bakery, station square, quays
  const road = (d, wide) => {
    s.on('paint')
      .line(d, wide + 0.05, C.brown)
      .line(d, wide, C.sand);
    s.on('relief').line(d, wide, '#fff', 'stroke-opacity="0.25"');
  };
  road(
    run([
      [-5.05, 1.35],
      [-5.3, 0.9],
      [-5.3, 0.4],
      [-5.15, -0.1],
    ]),
    0.34,
  );
  road(
    run([
      [-5.6, -1.9],
      [-5.55, -2.5],
      [-5.2, -3.0],
      [-4.4, -3.18],
      [-1.4, -3.2],
      [-0.5, -3.1],
    ]),
    0.24,
  );
  road(
    run([
      [-2.62, 2.35],
      [-2.0, 2.2],
      [-1.3, 2.1],
      [-0.6, 1.6],
      [-0.35, 1.2],
    ]),
    0.24,
  );
  const paved = (x, y, w, h) => {
    s.panel(X(x), Y(y + h), w, h, C.stone, { up: 0.3, wide: 0.016 });
    const size = 0.2;
    for (let r = 0; r * size < h - 0.01; r++)
      for (let c = -1; c * size * 1.5 < w; c++) {
        const bx = Math.max(0, (c + (r % 2) / 2) * size * 1.5),
          ex = Math.min(w, (c + 1 + (r % 2) / 2) * size * 1.5);
        const tall = Math.min(size, h - r * size);
        if (ex - bx < 0.03) continue;
        s.on('paint').rect(
          X(x) + bx + 0.008,
          Y(y + h) + r * size + 0.008,
          ex - bx - 0.016,
          tall - 0.016,
          roll() < 0.3 ? '#c4b899' : roll() < 0.3 ? '#e8dfca' : C.stone,
          0.012,
        );
        s.on('ink').box(X(x) + bx, Y(y + h) + r * size, ex - bx, tall, 0.007, 0, '#7b6f5c');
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
  paved(2.05, -3.5, 0.52, 2.06);
  paved(2.05, -0.18, 0.52, 3.58);
  paved(-3.85, -0.36, 1.15, 1.12);
  // where the crate waits
  s.panel(X(-2.72), Y(0.62), 0.84, 0.84, C.stone, { up: 0.4 });
  s.on('paint').line(`M${X(-2.64)} ${Y(0.54)}h0.68v0.68h-0.68zl0.68 0.68m0 -0.68l-0.68 0.68`, 0.05, C.orange);
  // rail beds
  for (const id of ['tram', 'ring']) {
    const d = run(town.tracks[id].points);
    s.on('paint').line(d, 0.98, C.dark, 'stroke-opacity="0.9"').line(d, 0.92, '#ecd9ae');
    s.line(d, 0.92, 'url(#fine)', 'stroke-opacity="0.35"');
    // the ring's last curve joins the straight, so it brings no sleepers of its own
    const ties = run(id === 'ring' ? town.tracks.ring.points.slice(0, -9) : town.tracks.tram.points);
    s.add(
      `<path d="${ties}" fill="none" stroke="${C.bark}" stroke-width="0.8" stroke-dasharray="0.095 0.155"/>`,
    );
    s.add(
      `<path d="${ties}" fill="none" stroke="#a06a3e" stroke-width="0.74" stroke-dasharray="0.05 0.2" stroke-dashoffset="-0.022"/>`,
    );
    s.on('relief').line(d, 0.94, '#fff', 'stroke-opacity="0.45"');
    s.add(
      `<path d="${ties}" fill="none" stroke="#fff" stroke-width="0.8" stroke-dasharray="0.095 0.155" stroke-opacity="0.8"/>`,
    );
  }
  s.on('paint').rect(X(0.55), 0, 1.5, s.h, C.water);
  // the plate where the crate crosses the rails
  {
    const [x, y] = town.crane.plate.at;
    s.on('paint').add(
      `<circle cx="${X(x)}" cy="${Y(y)}" r="0.575" fill="none" stroke="${C.ink}" stroke-width="0.12"/><circle cx="${X(x)}" cy="${Y(y)}" r="0.575" fill="none" stroke="${C.yellow}" stroke-width="0.12" stroke-dasharray="0.18065 0.18065"/>`,
    );
    s.on('ink').add(
      `<circle cx="${X(x)}" cy="${Y(y)}" r="0.64" fill="none" stroke="${C.ink}" stroke-width="0.016"/><circle cx="${X(x)}" cy="${Y(y)}" r="0.51" fill="none" stroke="${C.ink}" stroke-width="0.016"/>`,
    );
  }
  // quay edges
  for (const x of [0.5, 2.1])
    for (const [a, b] of [
      [-3.5, -1.44],
      [-0.18, 3.4],
    ])
      s.on('paint').line(
        run([
          [x, a],
          [x, b],
        ]),
        0.07,
        C.white,
      );
  // bushes and flowers printed flat
  const near = (x, y, gap) =>
    [...town.tracks.ring.points, ...town.tracks.tram.points].some(
      (p) => Math.hypot(p[0] - x, p[1] - y) < gap,
    );
  const bush = (x, y, r) => {
    for (const [dx, dy, k] of [
      [-0.8, 0.12, 0.7],
      [0.8, 0.12, 0.7],
      [0, -0.2, 1],
    ]) {
      s.on('paint').disc(X(x) + dx * r, Y(y) + dy * r, r * k, C.leaf);
      s.path(
        `M${X(x) + dx * r - r * k * 0.6} ${Y(y) + dy * r - r * k * 0.1}a${r * k * 0.62} ${r * k * 0.62} 0 0 1 ${r * k * 0.7} ${-r * k * 0.5}`,
        'none',
        `stroke="${C.lime}" stroke-width="${r * 0.18}" stroke-linecap="round"`,
      );
      s.on('relief').disc(X(x) + dx * r, Y(y) + dy * r, r * k, '#fff', 'fill-opacity="0.7"');
    }
    s.on('ink').line(
      `M${X(x) - r * 1.5} ${Y(y) + r * 0.55}q${r * 1.5} ${r * 0.55} ${r * 3} 0`,
      0.022,
      C.dark,
    );
  };
  for (const [x, y, r] of [
    [-3.55, 2.9, 0.15],
    [-1.4, 2.85, 0.17],
    [-0.95, 3.1, 0.12],
    [-6.25, 0.55, 0.15],
    [-6.2, -2.45, 0.17],
    [3.35, 1.6, 0.16],
    [3.3, 0.5, 0.13],
    [2.95, -1.75, 0.13],
  ])
    bush(x, y, r);
  for (let i = 0; i < 520; i++) {
    const x = roll(-6.4, 5),
      y = roll(-3.3, 3.2);
    if (
      (x > -0.75 && x < 2.65) ||
      (x > 3 && y < -1.4) ||
      x > 4.7 ||
      near(x, y, 0.6) ||
      (y < -2.95 && x > -5.3) ||
      (x < -5.2 && x > -5.85 && y < -1.7) ||
      (x > -2.9 && x < -0.6 && y > 1.4 && y < 2.55) ||
      (x > -3.95 && x < -1.65 && y < -1.35 && y > -2.2) ||
      (x > -3.95 && x < -2.6 && y > -0.45 && y < 0.85) ||
      (x < -4.9 && x > -5.6 && y < 1.7 && y > -0.3) ||
      (x > -2.8 && x < -1.8 && y < 0.7 && y > -0.3)
    )
      continue;
    const kind = roll();
    if (kind < 0.62)
      s.on('ink').line(
        `M${X(x) - 0.035} ${Y(y) - 0.045}l0.025 0.045l0.01 -0.07l0.01 0.07l0.028 -0.045`,
        0.012,
        C.dark,
      );
    else {
      const c = kind < 0.75 ? C.white : kind < 0.9 ? C.yellow : C.red;
      for (let k = 0; k < 5; k++)
        s.on('paint').disc(X(x) + Math.cos(k * 1.257) * 0.026, Y(y) + Math.sin(k * 1.257) * 0.026, 0.019, c);
      s.disc(X(x), Y(y), 0.015, kind < 0.75 ? C.orange : C.deep);
    }
  }
  // parasols and towels on the sand
  for (const [x, y, c, r] of [
    [3.32, -1.98, C.red, 0.2],
    [4.95, 1.2, C.teal, 0.17],
    [4.96, 2.35, C.red, 0.17],
    [3.3, -3.1, C.cobalt, 0.17],
  ]) {
    s.on('paint').disc(X(x) + 0.03, Y(y) + 0.04, r, 'url(#dots)');
    for (let k = 0; k < 8; k++) {
      const [a, b] = [(k * Math.PI) / 4, ((k + 1) * Math.PI) / 4];
      s.path(
        `M${X(x)} ${Y(y)}L${X(x) + Math.cos(a) * r} ${Y(y) + Math.sin(a) * r}A${r} ${r} 0 0 1 ${X(x) + Math.cos(b) * r} ${Y(y) + Math.sin(b) * r}z`,
        k % 2 ? c : C.white,
      );
    }
    s.on('ink').add(
      `<circle cx="${X(x)}" cy="${Y(y)}" r="${r}" fill="none" stroke="${C.ink}" stroke-width="0.014"/>`,
    );
    s.on('relief').disc(X(x), Y(y), r, '#fff', 'fill-opacity="0.8"');
  }
}

// a band that runs round the side of the tray, one metre to a repeat
{
  const s = sheet('apron', 1, 0.8, { scale: 512, back: C.red });
  s.rect(0, 0, 1, 0.07, C.yellow).rect(0, 0.07, 1, 0.03, C.ink);
  for (const x of [0, 0.5, 1]) {
    const d = `M${x - 0.235} 0.62V0.42a0.235 0.235 0 0 1 0.47 0V0.62z`;
    s.on('paint').path(d, C.navy).on('ink').line(d, 0.022, C.yellow);
    s.on('relief').path(d, '#fff', 'fill-opacity="0.4"');
    sun(s, x, 0.6, 0.2, { rays: 7, half: true });
  }
  for (const x of [0.25, 0.75]) {
    s.on('paint').disc(x, 0.27, 0.034, C.yellow);
    s.on('relief').disc(x, 0.27, 0.034, '#fff');
  }
  s.on('paint').rect(0, 0.62, 1, 0.03, C.yellow).rect(0, 0.65, 1, 0.15, C.deep);
  for (let i = 0; i < 10; i++) s.path(`M${i / 10} 0.8L${i / 10 + 0.05} 0.68L${i / 10 + 0.1} 0.8z`, C.yellow);
}

// canal: water sheet with its two folded ends, and the stone walls
{
  const s = sheet('water', 1.5, 7.9, { back: C.water });
  const roll = dice(11);
  for (let y = 0.05; y < 7.9; y += 0.16) {
    let d = `M-0.1 ${y}`;
    for (let x = -0.1; x < 1.6; x += 0.25) d += `q0.0625 ${-0.055} 0.125 0t0.125 0`;
    s.on('paint').line(d, roll(0.012, 0.03), roll() < 0.45 ? C.pale : '#2a8fae');
    s.on('relief').line(d, 0.05, '#fff', 'stroke-opacity="0.5"');
  }
  s.on('paint')
    .rect(0, 0, 0.1, 7.9, '#2a8fae', 0, 'fill-opacity="0.75"')
    .rect(1.4, 0, 0.1, 7.9, '#2a8fae', 0, 'fill-opacity="0.75"');
  s.rect(0.725, 0.7, 0.05, 6.6, C.ink, 0.03);
  s.on('relief').rect(0.68, 0.66, 0.14, 6.68, '#fff', 0.06).rect(0.715, 0.7, 0.07, 6.6, '#000', 0.03);
  const w = sheet('quay', 2, 0.35, { back: C.stone });
  bricks(w, 0, 0, 2, 0.35, {
    fill: '#c9bb9c',
    shade: '#a99a7c',
    joint: '#6b604f',
    size: [0.25, 0.117],
    seed: 5,
  });
}

// ---------------------------------------------------------------- buildings
const box = (s, x, y, w) => {
  s.panel(x, y, w, 0.06, C.leaf, { wide: 0.01 });
  for (let i = 0; i < w / 0.05; i++)
    s.on('paint').disc(x + 0.025 + i * 0.05, y - 0.005, 0.024, i % 2 ? C.red : C.yellow);
};
const awning = (s, x, y, w, h, c) => {
  const k = Math.round(w / 0.1);
  for (let i = 0; i < k; i++) {
    const d = `M${x + (i * w) / k} ${y}h${w / k}v${h}a${w / k / 2} ${w / k / 2} 0 0 1 ${-w / k} 0z`;
    s.on('paint')
      .path(d, i % 2 ? C.white : c)
      .on('ink')
      .line(d, 0.01);
    s.on('relief').path(d, '#fff');
  }
};
const quoins = (s, w, h, c, foot = 0.1) => {
  s.on('paint')
    .rect(0, h - foot, w, foot, C.slate)
    .rect(0, h - foot, w, foot, 'url(#dots)');
  s.on('ink').line(`M0 ${h - foot}H${w}`, 0.014);
  for (let y = 0; y < h - foot; y += 0.13)
    for (const x of [0, w]) {
      const wide = Math.round(y / 0.13) % 2 ? 0.07 : 0.11;
      s.panel(x ? x - wide : 0, y, wide, 0.12, c, { wide: 0.008, up: 0.6 });
    }
};
const pretzel = (s, x, y, r) => {
  const d = `M${x - r * 0.55} ${y + r * 0.75}C${x + r * 0.2} ${y + r * 0.3} ${x + r * 1.35} ${y - r * 0.2} ${x + r * 0.75} ${y - r * 0.75}S${x} ${y - r * 0.4} ${x} ${y - r * 0.1}S${x - r * 0.2} ${y - r * 1.2} ${x - r * 0.75} ${y - r * 0.75}S${x - r * 0.2} ${y + r * 0.3} ${x + r * 0.55} ${y + r * 0.75}`;
  s.on('paint')
    .line(d, r * 0.42, C.ink)
    .line(d, r * 0.3, '#c9792c');
  s.on('relief').line(d, r * 0.36, '#fff');
};
{
  const wall = '#f3dfae';
  const f = sheet('bakery-front', 1.7, 1, { scale: 320, back: wall });
  quoins(f, 1.7, 1, C.white);
  door(f, 0.7, 0.42, 0.3, 0.5, C.teal, { arch: true });
  for (const x of [0.17, 1.09]) {
    pane(f, x, 0.45, 0.44, 0.33, { bars: [3, 1], glass: '#5b3a26', sill: C.white });
    for (let i = 0; i < 3; i++)
      f.on('paint')
        .oval(x + 0.1 + i * 0.12, 0.72, 0.05, 0.032, '#d98d3a')
        .on('ink')
        .add(
          `<ellipse cx="${x + 0.1 + i * 0.12}" cy="0.72" rx="0.05" ry="0.032" fill="none" stroke="${C.ink}" stroke-width="0.008"/>`,
        );
    awning(f, x - 0.04, 0.33, 0.52, 0.12, C.red);
  }
  f.panel(0.52, 0.16, 0.66, 0.22, C.navy, { r: 0.05, up: 1 });
  pretzel(f, 0.85, 0.275, 0.085);
  wheat(f, 0.65, 0.36, 0.18);
  wheat(f, 1.05, 0.36, 0.18);
  const g = sheet('bakery-side', 1.1, 1.5, { scale: 320, back: wall });
  g.add('<g transform="translate(0 .5)">');
  quoins(g, 1.1, 1, C.white);
  g.on('paint').add('</g>');
  g.plates.ink = g.plates.ink.map((t) => `<g transform="translate(0 .5)">${t}</g>`);
  g.plates.relief = g.plates.relief.map((t) => `<g transform="translate(0 .5)">${t}</g>`);
  pane(g, 0.36, 0.62, 0.38, 0.32, { shutters: C.teal, curtain: C.red });
  box(g, 0.34, 0.97, 0.42);
  pane(g, 0.36, 1.1, 0.38, 0.24, { bars: [3, 1], sill: C.white });
  g.on('paint').disc(0.55, 0.36, 0.13, C.navy);
  g.on('ink').add(`<circle cx=".55" cy=".36" r=".13" fill="none" stroke="${C.yellow}" stroke-width=".022"/>`);
  g.on('relief').disc(0.55, 0.36, 0.13, '#fff');
  pretzel(g, 0.55, 0.37, 0.075);
  tiles(sheet('bakery-roof', 1.9, 0.85, { scale: 320 }), 0, 0, 1.9, 0.85, '#c8412a', '#a62e1d', {
    size: 0.15,
  });
  const c = sheet('chimney', 0.8, 0.5, { scale: 320 });
  bricks(c, 0, 0, 0.8, 0.5, { fill: '#b9482f', shade: '#8f321f', joint: '#ecd9b4', size: [0.1, 0.055] });
}
{
  const f = sheet('station-front', 1, 0.62, { scale: 400 });
  const wall = (s, y, w, h) => {
    bricks(s, 0, y, w, h, { fill: '#d06a3e', shade: '#b45230', joint: '#f0d9ae', size: [0.12, 0.055] });
  };
  wall(f, 0, 1, 0.62);
  f.panel(0, 0.53, 1, 0.09, C.stone, { up: 0.6 });
  door(f, 0.39, 0.22, 0.22, 0.36, C.dark, { arch: true });
  pane(f, 0.1, 0.22, 0.18, 0.24, { sill: C.white });
  pane(f, 0.72, 0.22, 0.18, 0.24, { sill: C.white });
  awning(f, 0.04, 0.06, 0.92, 0.1, C.dark);
  const g = sheet('station-side', 0.7, 1, { scale: 400 });
  wall(g, 0, 0.7, 1);
  g.panel(0, 0.91, 0.7, 0.09, C.stone, { up: 0.6 });
  g.on('paint').disc(0.35, 0.34, 0.14, C.ink).disc(0.35, 0.34, 0.118, C.white);
  for (let i = 0; i < 12; i++)
    g.on('ink').line(
      `M${0.35 + Math.cos(i * 0.5236) * 0.085} ${0.34 + Math.sin(i * 0.5236) * 0.085}L${0.35 + Math.cos(i * 0.5236) * 0.105} ${0.34 + Math.sin(i * 0.5236) * 0.105}`,
      0.012,
    );
  g.line('M.35 .34V.255', 0.018).line('M.35 .34L.41 .37', 0.018);
  g.on('relief').disc(0.35, 0.34, 0.14, '#fff');
  pane(g, 0.09, 0.58, 0.19, 0.24, { sill: C.white, face: head(C.navy, C.teal) });
  pane(g, 0.42, 0.58, 0.19, 0.24, { sill: C.white });
  tiles(sheet('station-roof', 1.2, 0.6, { scale: 400 }), 0, 0, 1.2, 0.6, '#3f7f6d', '#2f6455', {
    size: 0.12,
    seed: 4,
  });
}
{
  const boards = (s, y, w, h, a, b) => {
    s.on('paint').rect(0, y, w, h, a);
    for (let x = 0; x < w; x += 0.1) {
      if (Math.round(x / 0.1) % 2) s.on('paint').rect(x, y, 0.1, h, b);
      s.on('ink').line(`M${x} ${y}V${y + h}`, 0.008);
      s.on('relief').rect(x + 0.01, y, 0.08, h, '#fff', 0, 'fill-opacity=".3"');
    }
  };
  const f = sheet('boat-house-front', 1, 0.55, { scale: 400 });
  boards(f, 0, 1, 0.55, C.white, '#7fc0cf');
  door(f, 0.3, 0.1, 0.4, 0.45, C.cobalt, { arch: true });
  const g = sheet('boat-house-side', 0.8, 0.95, { scale: 400 });
  boards(g, 0, 0.8, 0.95, C.white, '#7fc0cf');
  for (let i = 0; i < 8; i++) {
    const [a, b, r] = [(i * Math.PI) / 4, ((i + 1) * Math.PI) / 4, 0.105];
    g.on('paint').add(
      `<path d="M${0.4 + Math.cos(a) * r} ${0.36 + Math.sin(a) * r}A${r} ${r} 0 0 1 ${0.4 + Math.cos(b) * r} ${0.36 + Math.sin(b) * r}" fill="none" stroke="${i % 2 ? C.white : C.red}" stroke-width=".07"/>`,
    );
  }
  for (const r of [0.07, 0.14])
    g.on('ink').add(`<circle cx=".4" cy=".36" r="${r}" fill="none" stroke="${C.ink}" stroke-width=".01"/>`);
  g.on('relief').add('<circle cx=".4" cy=".36" r=".105" fill="none" stroke="#fff" stroke-width=".07"/>');
  pane(g, 0.24, 0.6, 0.32, 0.2, { bars: [3, 1], sill: C.white });
  tiles(sheet('boat-house-roof', 1.2, 0.62, { scale: 400 }), 0, 0, 1.2, 0.62, '#e4c069', '#cfa347', {
    size: 0.13,
    seed: 9,
  });
}
for (const [name, w] of [
  ['hotel-front', 1.2],
  ['hotel-side', 1.1],
]) {
  const h = 0.86;
  const s = sheet(name, w, h, { scale: 360, back: C.pink });
  quoins(s, w, h, C.white, 0.07);
  for (let i = 0; i < 3; i++) {
    const x = w / 2 - 0.09 + (i - 1) * 0.32;
    pane(s, x, 0.1, 0.18, 0.22, { shutters: '#4f9c9a', curtain: i === 1 ? C.yellow : C.white, sill: null });
    if (i !== 1)
      pane(s, x - 0.02, 0.49, 0.22, 0.24, {
        bars: [2, 1],
        sill: C.white,
        face: i ? head(C.yellow, C.cobalt) : undefined,
      });
    awning(s, x - 0.05, 0.4, 0.28, 0.08, C.cobalt);
  }
  door(s, w / 2 - 0.1, 0.49, 0.2, 0.31, C.cobalt);
  s.panel(0.06, 0.345, w - 0.12, 0.035, C.white, { up: 1, wide: 0.01 });
}
tiles(sheet('hotel-roof', 1.3, 0.75, { scale: 360 }), 0, 0, 1.3, 0.75, '#4d86a8', '#3a6c8d', {
  size: 0.13,
  seed: 6,
});
{
  const s = sheet('light', 1.5, 1, { scale: 320, back: C.white });
  for (const y of [0.0, 0.4, 0.8]) s.on('paint').rect(0, y, 1.5, 0.2, C.red);
  for (const y of [0.2, 0.4, 0.6, 0.8]) s.on('ink').line(`M0 ${y}H1.5`, 0.016);
  for (const x of [0.19, 0.94]) {
    door(s, x, 0.72, 0.16, 0.28, C.navy, { arch: true });
    pane(s, x + 0.03, 0.26, 0.1, 0.12, { sill: null });
  }
  for (const x of [0.56, 1.31]) pane(s, x, 0.46, 0.1, 0.12, { sill: null });
}

// ---------------------------------------------------------------- the machines
{
  const s = sheet('mill', 4.776, 2.3, { scale: 288, back: '#f8f0dc' });
  const p = 4.776 / 8;
  bricks(s, 0, 1.72, 4.776, 0.58, {
    fill: '#b9563a',
    shade: '#96402a',
    joint: '#efdcb6',
    size: [p / 4, 0.085],
    seed: 12,
  });
  s.panel(0, 1.66, 4.776, 0.07, C.white, { up: 1 });
  for (let i = 0; i < 8; i++) {
    const x = i * p;
    if (i % 2) s.on('paint').rect(x, 0, p, 1.66, '#e9dcc0');
    for (let y = 0.1; y < 1.6; y += 0.12) {
      s.on('ink').line(`M${x} ${y}h${p}`, 0.007, '#8d8468');
      s.on('relief').rect(x, y + 0.01, p, 0.1, '#fff', 0, 'fill-opacity=".35"');
    }
    s.on('paint').rect(x + p - 0.03, 0, 0.06, 1.66, C.cobalt);
    s.on('ink').line(`M${x + p - 0.03} 0V1.66M${x + p + 0.03} 0V1.66`, 0.009);
    s.on('paint').rect(x, 0, p, 0.09, C.cobalt);
    for (let k = 0; k < 6; k++) s.disc(x + (p * (k + 0.5)) / 6, 0.09, p / 12, C.cobalt);
  }
  s.on('paint').rect(0, 0, 0.03, 1.66, C.cobalt);
  const mid = (i) => (i + 0.5) * p;
  door(s, mid(7) - 0.14, 1.78, 0.28, 0.5, C.cobalt, { arch: true });
  pane(s, mid(7) - 0.12, 1.16, 0.24, 0.27, { shutters: C.red, face: head(C.white, C.teal) });
  box(s, mid(7) - 0.13, 1.46, 0.26);
  for (const i of [0, 6, 2, 4]) {
    pane(s, mid(i) - 0.11, 0.82, 0.22, 0.27, { shutters: C.red });
    pane(s, mid(i) - 0.1, 1.86, 0.2, 0.24, {});
  }
  for (const i of [7]) {
    s.on('paint').disc(mid(i), 0.62, 0.17, C.navy);
    s.on('ink').add(
      `<circle cx="${mid(i)}" cy=".62" r=".17" fill="none" stroke="${C.yellow}" stroke-width=".026"/>`,
    );
    s.on('relief').disc(mid(i), 0.62, 0.17, '#fff');
    for (const [dx, h] of [
      [-0.06, 0.18],
      [0.06, 0.18],
      [0, 0.24],
    ])
      wheat(s, mid(i) + dx, 0.74, h, C.yellow, '#e9c04a');
  }
  tiles(sheet('mill-cap', 1.6, 0.6, { scale: 320 }), 0, 0, 1.6, 0.6, '#c8321f', '#a3230f', {
    size: 0.13,
    seed: 8,
  });
  const v = sheet('sail', 1.2, 0.36, { scale: 400, back: C.white });
  v.rect(0, 0, 1.2, 0.12, C.red);
  v.on('ink').line('M0 .1H1.2', 0.016).box(0.008, 0.008, 1.184, 0.344, 0.016);
  for (let x = 0.06; x < 1.2; x += 0.12) v.on('paint').disc(x, 0.05, 0.016, C.yellow);
}

/** Where the middles of the four sides fall on a band that wraps a rounded box, starting at the back. */
export function round(L, W, r) {
  const [q, a, b] = [(Math.PI * r) / 2, W / 2 - r, L - 2 * r];
  return {
    length: 4 * a + 2 * b + 4 * q,
    right: a + q + b / 2,
    front: 2 * a + 2 * q + b,
    left: 3 * a + 3 * q + 1.5 * b,
    side: b,
    nose: 2 * a,
  };
}
{
  const m = round(1.86, 0.88, 0.24),
    H = 0.56;
  const s = sheet('tram', m.length, H, { scale: 400, back: C.red });
  s.on('paint')
    .rect(0, 0, m.length, 0.29, C.cream)
    .rect(0, 0.28, m.length, 0.035, C.yellow)
    .rect(0, H - 0.05, m.length, 0.05, C.ink);
  s.on('ink').line(`M0 .28H${m.length}M0 .315H${m.length}`, 0.01);
  s.on('paint').line(`M0 .355H${m.length}M0 .475H${m.length}`, 0.012, C.yellow);
  const hats = [C.navy, C.brown, C.dark, C.cobalt, C.ink],
    coats = [C.teal, C.yellow, C.red, C.orange, C.leaf];
  for (const [k, x] of [m.right, m.left].entries()) {
    for (let i = 0; i < 5; i++)
      pane(s, x + (i - 2.5) * 0.27 + 0.02, 0.045, 0.23, 0.215, {
        frame: '#a8431f',
        bars: [1, 1],
        sill: null,
        face: (i + k) % 4 === 3 ? undefined : head(hats[(i + k) % 5], coats[(i * 2 + k) % 5]),
      });
    s.on('paint').disc(x, 0.418, 0.075, C.cream);
    s.on('ink').add(
      `<circle cx="${x}" cy=".418" r=".075" fill="none" stroke="${C.yellow}" stroke-width=".016"/>`,
    );
    s.on('relief').disc(x, 0.418, 0.075, '#fff');
    number(s, 5, x, 0.418, 0.08, C.deep, 0.2);
    for (const dx of [-0.42, 0.42]) {
      s.on('paint').line(`M${x + dx - 0.25} .385h.5v.06h-.5z`, 0.01, C.yellow);
      s.on('relief').rect(x + dx - 0.25, 0.385, 0.5, 0.06, '#fff', 0, 'fill-opacity=".7"');
    }
  }
  for (const x of [m.front, 0, m.length]) {
    pane(s, x - 0.19, 0.045, 0.38, 0.215, {
      frame: '#a8431f',
      bars: [1, 1],
      sill: null,
      face: x === m.front ? head(C.navy, C.navy) : undefined,
    });
    s.on('paint').disc(x, 0.415, 0.07, C.yellow).disc(x, 0.415, 0.048, C.white);
    s.on('ink').add(
      `<circle cx="${x}" cy=".415" r=".07" fill="none" stroke="${C.ink}" stroke-width=".014"/>`,
    );
    s.on('relief').disc(x, 0.415, 0.07, '#fff');
  }
  const r = sheet('tram-roof', 1.86, 0.88, { scale: 320, back: C.red });
  r.panel(0.28, 0.25, 1.3, 0.38, C.cream, { r: 0.12, up: 1 });
  for (let i = 1; i < 9; i++) r.on('ink').line(`M${0.28 + (i * 1.3) / 9} .25v.38`, 0.008, C.brown);
}
{
  const s = sheet('cart-side', 1.02, 0.3, { scale: 400, back: C.yellow });
  s.on('paint').box(0.035, 0.035, 0.95, 0.23, 0.014, 0.03, C.red);
  for (const x of [0.27, 0.51, 0.75]) wheat(s, x, 0.245, 0.19, '#fff2bd', C.deep);
  for (const x of [0.02, 1.0])
    for (const y of [0.04, 0.15, 0.26]) {
      s.on('ink').disc(x, y, 0.01, C.ink);
    }
  s.on('relief').rect(0.05, 0.05, 0.92, 0.2, '#fff', 0.03, 'fill-opacity=".6"');
  const e = sheet('cart-end', 0.84, 0.3, { scale: 400, back: C.yellow });
  e.on('paint').box(0.035, 0.035, 0.77, 0.23, 0.014, 0.03, C.red);
  e.path('M.1 .25L.3 .05h.12L.22 .25zM.42 .25L.62 .05h.12L.54 .25z', C.red);
  const m = round(0.5, 0.86, 0.12);
  const c = sheet('cart-cab', m.length, 0.52, { scale: 400, back: C.yellow });
  c.on('paint')
    .rect(0, 0.33, m.length, 0.19, C.orange)
    .rect(0, 0.315, m.length, 0.02, C.white)
    .rect(0, 0.49, m.length, 0.03, C.ink);
  c.on('ink').line(`M0 .335H${m.length}`, 0.01);
  for (const x of [m.right, m.left])
    pane(c, x - 0.13, 0.07, 0.26, 0.21, {
      frame: C.red,
      bars: [1, 1],
      sill: null,
      face: head(C.white, C.cobalt),
    });
  for (const x of [m.front - 0.17, m.front + 0.17])
    pane(c, x - 0.14, 0.07, 0.28, 0.21, {
      frame: C.red,
      bars: [1, 1],
      sill: null,
      face: x > m.front ? head(C.white, C.cobalt) : undefined,
    });
  c.panel(m.front - 0.16, 0.36, 0.32, 0.11, C.cream, { r: 0.02, up: 1 });
  for (let i = 1; i < 8; i++) c.on('ink').line(`M${m.front - 0.16 + i * 0.04} .37v.09`, 0.012);
  const b = sheet('sack', 0.8, 0.6, { scale: 320, back: '#f7ecd2' });
  b.on('ink').line('M0 .07H.8M0 .53H.8', 0.02, C.cobalt);
  wheat(b, 0.32, 0.42, 0.24, C.yellow, C.brown);
  wheat(b, 0.48, 0.42, 0.24, C.yellow, C.brown);
  wheat(b, 0.4, 0.45, 0.3, C.yellow, C.brown);
}
{
  const s = sheet('hull', 4.6, 0.42, { scale: 360, back: C.navy });
  s.on('paint')
    .rect(0, 0, 4.6, 0.085, C.white)
    .rect(0, 0.3, 4.6, 0.12, C.red)
    .rect(0, 0.285, 4.6, 0.022, C.white);
  s.on('ink').line('M0 .085H4.6', 0.012);
  for (let x = 0.3; x < 4.5; x += 0.26) {
    s.on('paint').disc(x, 0.185, 0.045, C.yellow).disc(x, 0.185, 0.03, '#9fd2d8');
    s.on('ink').add(
      `<circle cx="${x}" cy=".185" r=".045" fill="none" stroke="${C.ink}" stroke-width=".009"/>`,
    );
    s.on('relief').disc(x, 0.185, 0.045, '#fff');
  }
  const d = sheet('deck', 1.8, 0.9, { scale: 320, back: '#d9a35e' });
  for (let y = 0.05; y < 0.9; y += 0.085) {
    d.on('ink').line(`M0 ${y}H1.8`, 0.008, C.bark);
    for (let x = (y * 7) % 0.5; x < 1.8; x += 0.5) d.line(`M${x} ${y}v.085`, 0.008, C.bark);
    d.on('relief').rect(0, y + 0.01, 1.8, 0.07, '#fff', 0, 'fill-opacity=".4"');
  }
  const m = round(0.52, 0.6, 0.1);
  const c = sheet('boat-cabin', m.length, 0.36, { scale: 400, back: C.white });
  c.on('paint').rect(0, 0.28, m.length, 0.08, C.orange);
  c.on('ink').line(`M0 .28H${m.length}`, 0.01);
  for (const x of [m.right, m.left, 0, m.length]) {
    c.on('paint').disc(x, 0.15, 0.075, C.yellow).disc(x, 0.15, 0.05, '#2b5f7d');
    c.on('ink').add(`<circle cx="${x}" cy=".15" r=".075" fill="none" stroke="${C.ink}" stroke-width=".01"/>`);
    c.on('relief').disc(x, 0.15, 0.075, '#fff');
  }
  pane(c, m.front - 0.2, 0.06, 0.4, 0.18, {
    frame: C.cobalt,
    bars: [3, 1],
    sill: null,
    face: head(C.white, C.navy),
  });
  const k = sheet('crate', 0.6, 0.6, { scale: 400, back: '#c98a45' });
  for (let i = 0; i < 5; i++) {
    k.on('ink').line(`M0 ${0.12 * i}H.6`, 0.012, C.bark);
    k.on('relief').rect(0, 0.12 * i + 0.008, 0.6, 0.104, '#fff', 0, 'fill-opacity=".3"');
  }
  k.panel(0, 0, 0.09, 0.6, '#e0a75c');
  k.panel(0.51, 0, 0.09, 0.6, '#e0a75c');
  k.panel(0, 0, 0.6, 0.09, '#e0a75c');
  k.panel(0, 0.51, 0.6, 0.09, '#e0a75c');
  for (const x of [0.045, 0.555]) for (const y of [0.045, 0.555]) k.on('paint').disc(x, y, 0.017, C.ink);
  k.on('paint').line('M.3 .19V.43M.22 .25H.38M.18 .34Q.2 .43 .3 .43T.42 .34', 0.03, C.deep);
  k.add(`<circle cx=".3" cy=".165" r=".03" fill="none" stroke="${C.deep}" stroke-width=".022"/>`);
}

const hazard = (s, x, y, w, h, step = 0.1) => {
  s.on('paint').rect(x, y, w, h, C.yellow);
  s.add(
    `<svg x="${x}" y="${y}" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${Array.from({ length: Math.ceil((w + h) / step / 2) + 1 }, (_, i) => `<path d="M${i * step * 2 - h} ${h}l${h} ${-h}h${step}l${-h} ${h}z" fill="${C.ink}"/>`).join('')}</svg>`,
  );
  s.on('ink').box(x, y, w, h, 0.012);
  s.on('paint');
};
{
  const steel = '#54687d',
    light = '#b4c3cc',
    plate = C.cream;
  const u = sheet('bridge-under', 1.5, 1.2, { scale: 320, back: plate });
  for (const y of [0.14, 0.6]) {
    u.on('paint').line(`M.14 ${y}L1.36 ${y + 0.46}M1.36 ${y}L.14 ${y + 0.46}`, 0.085, C.navy);
    u.on('ink').line(
      `M.14 ${y}L1.36 ${y + 0.46}M1.36 ${y}L.14 ${y + 0.46}`,
      0.01,
      C.ink,
      'stroke-opacity=".6"',
    );
    u.on('relief').line(`M.14 ${y}L1.36 ${y + 0.46}M1.36 ${y}L.14 ${y + 0.46}`, 0.075, '#fff');
  }
  hazard(u, 0, 0, 1.5, 0.12);
  hazard(u, 0, 1.08, 1.5, 0.12);
  hazard(u, 1.38, 0.12, 0.12, 0.96);
  u.on('relief')
    .rect(0, 0, 1.5, 0.12, '#fff')
    .rect(0, 1.08, 1.5, 0.12, '#fff')
    .rect(1.38, 0, 0.12, 1.2, '#fff');
  const d = sheet('bridge-deck', 1.5, 1.2, { scale: 320, back: '#b98754' });
  for (let x = 0.02; x < 1.5; x += 0.125) {
    d.on('paint').rect(x, 0.12, 0.09, 0.96, C.bark);
    d.on('relief').rect(x, 0.12, 0.09, 0.96, '#fff');
  }
  hazard(d, 0, 0, 1.5, 0.1);
  hazard(d, 0, 1.1, 1.5, 0.1);
  const p = sheet('bridge-post', 0.24, 1.7, { scale: 320, back: steel });
  for (let y = 0.14; y < 1.45; y += 0.24) {
    p.on('paint').line(`M.05 ${y}l.14 .24M.19 ${y}l-.14 .24`, 0.03, light);
    p.on('ink').disc(0.05, y, 0.012, C.ink).disc(0.19, y, 0.012, C.ink);
  }
  p.on('ink').box(0.02, 0.1, 0.2, 1.4, 0.012);
  hazard(p, 0, 0, 0.24, 0.1);
  hazard(p, 0, 1.5, 0.24, 0.2);
  const b = sheet('bridge-beam', 1.44, 0.24, { scale: 320 });
  hazard(b, 0, 0, 1.44, 0.24, 0.12);
  b.on('relief').rect(0, 0, 1.44, 0.24, '#fff', 0, 'fill-opacity=".3"');
}
{
  const s = sheet('crane-drum', 2.83, 0.34, { scale: 320 });
  hazard(s, 0, 0.08, 2.83, 0.18, 0.1177);
  s.on('paint').rect(0, 0, 2.83, 0.08, C.slate).rect(0, 0.26, 2.83, 0.08, C.slate);
  s.on('ink').line('M0 .08H2.83M0 .26H2.83', 0.012);
  const m = round(0.74, 0.62, 0.08);
  const c = sheet('crane-cab', m.length, 0.62, { scale: 400, back: C.orange });
  c.on('paint').rect(0, 0.42, m.length, 0.2, C.navy).rect(0, 0.4, m.length, 0.025, C.white);
  c.on('ink').line(`M0 .425H${m.length}`, 0.01);
  for (const x of [m.right, m.left]) {
    pane(c, x - 0.2, 0.1, 0.2, 0.22, {
      frame: C.white,
      bars: [1, 1],
      sill: null,
      face: head(C.yellow, C.teal),
    });
    pane(c, x + 0.04, 0.1, 0.16, 0.22, { frame: C.white, bars: [1, 1], sill: null });
    c.on('paint').line(
      `M${x} .46v.12M${x - 0.045} .49h.09M${x - 0.06} .53q.01 .055 .06 .055t.06 -.055`,
      0.02,
      C.yellow,
    );
  }
  pane(c, m.front - 0.17, 0.08, 0.34, 0.25, { frame: C.white, bars: [2, 1], sill: null });
  const a = sheet('crane-arm', 3.1, 0.24, { scale: 320, back: C.orange });
  a.on('ink').box(0.014, 0.014, 3.072, 0.212, 0.02, 0, C.deep);
  for (let x = 0.06; x < 3.1; x += 0.24) for (const y of [0.045, 0.195]) a.on('ink').disc(x, y, 0.011, C.ink);
  hazard(a, 2.86, 0, 0.24, 0.24, 0.08);
  const k = sheet('crane-mast', 0.34, 1.6, { scale: 320, back: C.orange });
  for (let y = 0.05; y < 1.5; y += 0.26) {
    k.on('paint').line(`M.06 ${y}l.22 .26M.28 ${y}l-.22 .26`, 0.035, C.navy);
    k.on('relief').line(`M.06 ${y}l.22 .26M.28 ${y}l-.22 .26`, 0.04, '#fff');
  }
  k.on('ink').box(0.03, 0.02, 0.28, 1.56, 0.024, 0, C.navy);
}
{
  const s = sheet('signal-arm', 1.1, 0.28, { scale: 400, back: C.red });
  s.on('paint').rect(0.74, 0, 0.12, 0.28, C.white);
  s.on('ink').box(0.012, 0.012, 1.076, 0.256, 0.02);
  s.line('M.74 0V.28M.86 0V.28', 0.012);
  const p = sheet('signal-post', 0.2, 2.2, { scale: 320, back: C.white });
  for (let y = 0.3; y < 2.2; y += 0.55) p.on('paint').rect(0, y, 0.2, 0.275, C.ink);
  const t = sheet('tree', 0.8, 1, { scale: 320, back: C.leaf });
  const roll = dice(21);
  t.rect(0.35, 0.7, 0.1, 0.3, C.brown);
  t.on('ink').line('M.38 .74V1M.42 .74V1', 0.01);
  t.on('paint').path('M0 0H.8V.72H0z', C.leaf);
  for (let i = 0; i < 70; i++) {
    const [x, y] = [roll(0, 0.8), roll(0, 0.7)];
    t.on('paint').path(
      `M${x - 0.045} ${y}a.045 .045 0 0 1 .09 0`,
      'none',
      `stroke="${roll() < 0.5 ? C.lime : C.dark}" stroke-width=".018" stroke-linecap="round"`,
    );
  }
  for (const [x, y] of [
    [0.25, 0.3],
    [0.5, 0.2],
    [0.58, 0.45],
    [0.33, 0.55],
    [0.18, 0.45],
    [0.42, 0.37],
  ]) {
    t.on('paint')
      .disc(x, y, 0.035, C.red)
      .disc(x - 0.01, y - 0.01, 0.01, C.white);
    t.on('relief').disc(x, y, 0.035, '#fff');
  }
}

// ---------------------------------------------------------------- the dial, 20 seconds round
{
  const s = sheet('dial', 2, 2, { scale: 420, back: C.white, slip: [0.004, 0.003] });
  const p = (t, r) => {
    const a = (t / 20) * Math.PI * 2 - Math.PI / 2;
    return `${(1 + Math.cos(a) * r).toFixed(4)} ${(1 + Math.sin(a) * r).toFixed(4)}`;
  };
  const now = 9.34,
    outer = 0.665;
  s.on('paint').disc(1, 1, 0.99, '#f7e9c6');
  s.path(
    `M${p(0, outer)}A${outer} ${outer} 0 0 1 ${p(now, outer)}L${p(now, 0.44)}A.44 .44 0 0 0 ${p(0, 0.44)}z`,
    '#f9ab00',
  );
  s.path(
    `M${p(now, outer)}A${outer} ${outer} 0 1 1 ${p(0, outer)}L${p(0, 0.44)}A.44 .44 0 1 0 ${p(now, 0.44)}z`,
    '#ead6a4',
  );
  s.path(
    `M${p(now, outer)}A${outer} ${outer} 0 1 1 ${p(0, outer)}L${p(0, 0.44)}A.44 .44 0 1 0 ${p(now, 0.44)}z`,
    'url(#fine)',
    'fill-opacity=".3"',
  );
  for (const r of [outer, 0.44])
    s.on('ink').add(`<circle cx="1" cy="1" r="${r}" fill="none" stroke="${C.ink}" stroke-width=".014"/>`);
  for (let t = 0; t < 20; t += 0.5) {
    const big = t % 5 === 0,
      whole = t % 1 === 0;
    s.on('ink').line(
      `M${p(t, 0.96)}L${p(t, big ? 0.895 : whole ? 0.9 : 0.93)}`,
      big ? 0.04 : whole ? 0.02 : 0.01,
    );
  }
  for (const t of [0, 5, 10, 15]) {
    const [x, y] = p(t, 0.775).split(' ').map(Number);
    number(s, t, x, y, 0.115, C.ink, 0.17);
  }
  s.on('paint').disc(1, 1, 0.4, C.teal);
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * Math.PI * 2;
    s.line(
      `M${1 + Math.cos(a) * 0.2} ${1 + Math.sin(a) * 0.2}L${1 + Math.cos(a) * 0.33} ${1 + Math.sin(a) * 0.33}`,
      0.06,
      C.cream,
    );
  }
  s.disc(1, 1, 0.28, C.cream).disc(1, 1, 0.21, C.teal);
  s.on('relief').disc(1, 1, 0.4, '#fff', 'fill-opacity=".5"');
}

const wanted = process.argv.slice(2);
const require = createRequire('a-path-that-stood-here/package.json');
const { chromium } = require('playwright');
mkdirSync(here('../out/sheets'), { recursive: true });
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage();
for (const s of sheets) {
  if (wanted.length && !wanted.includes(s.name)) continue;
  for (const plate of ['print', 'relief']) {
    const [w, h] = [Math.round(s.w * s.scale), Math.round(s.h * s.scale)];
    await page.setViewportSize({ width: w, height: h });
    await page.setContent(
      `<style>*{margin:0;background:transparent}svg{display:block}</style>${s.svg(plate)}`,
    );
    await page.screenshot({
      path: here(`../out/sheets/${s.name}${plate === 'relief' ? '.relief' : ''}.png`),
      omitBackground: true,
    });
  }
}
await browser.close();
console.log(
  `${sheets.length} sheets, ${(sheets.reduce((sum, s) => sum + s.w * s.scale * s.h * s.scale, 0) / 1e6).toFixed(1)} Mpx`,
);
