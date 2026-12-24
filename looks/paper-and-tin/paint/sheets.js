import { arch, INK, lit, mix, oval, rect, Sheet } from './brush.js';

export const P = {
  cream: '#f3e6c4',
  paper: '#e6d6b2',
  red: '#d9432a',
  mustard: '#eda921',
  blue: '#1f5fa0',
  navy: '#27365e',
  green: '#1f7257',
  grass: '#a3b862',
  sand: '#ecd29a',
  water: '#58a9b8',
  rose: '#dd8a72',
  stone: '#d8cdb4',
  skin: '#e9b48c',
};

const box = (s, x, y, w, h, colour, wide = 0.016, o) => s.shape(rect(x, y, w, h), colour, wide, o);
const line = (s, x0, y0, x1, y1, wide = 0.016, colour = INK, o) =>
  s.ink(
    [
      [x0, y0],
      [x1, y1],
    ],
    wide,
    colour,
    o,
  );
const band = (s, y, h, colour) => {
  s.c.fillStyle = colour;
  s.c.fillRect(-1, y, s.w + 2, h);
  s.paint(rect(-0.05, y, s.w + 0.1, h), colour, { rim: 0, dir: 0 });
};

function frame(s, amount = 1, size = 0.016) {
  const { w, h } = s;
  s.wear(
    [
      [
        [0, 0],
        [w, 0],
      ],
      [
        [0, h],
        [w, h],
      ],
      [
        [0, 0],
        [0, h],
      ],
      [
        [w, 0],
        [w, h],
      ],
    ],
    amount,
    size,
  );
}

function pane(s, x, y, w, h, { round = false, shutter, sill = P.cream } = {}) {
  if (shutter)
    for (const sx of [x - w * 0.42, x + w * 1.02]) {
      box(s, sx, y, w * 0.4, h, shutter, 0.012);
      for (let i = 1; i < 4; i++)
        line(s, sx + 0.015, y + (h * i) / 4, sx + w * 0.4 - 0.015, y + (h * i) / 4, 0.008);
    }
  const shape = round ? arch(x, y, w, h) : rect(x, y, w, h);
  s.shape(shape, P.navy, 0.02, { spread: 0.12 });
  s.c.save();
  s.trace(shape);
  s.c.clip();
  s.marks(rect(x, y + h * 0.1, w, h * 0.3), ['#8fc3cc'], {
    dir: -0.7,
    wide: w * 0.25,
    long: w * 1.3,
    alpha: 0.8,
    cover: 0.5,
  });
  s.c.restore();
  line(s, x + w / 2, y + 0.01, x + w / 2, y + h, 0.016, P.cream);
  line(s, x, y + h * 0.5, x + w, y + h * 0.5, 0.014, P.cream);
  box(s, x - 0.025, y + h - 0.005, w + 0.05, 0.035, sill, 0.01);
}

function door(s, x, y, w, h, colour) {
  s.shape(arch(x, y, w, h), colour, 0.02, { dir: Math.PI / 2 });
  line(s, x + w / 2, y + w * 0.35, x + w / 2, y + h, 0.01);
  s.dot(x + w * 0.62, y + h * 0.6, 0.016, P.mustard);
}

// A printed passenger: head, hair, coat.
function rider(s, x, y, r) {
  s.paint(oval(x, y + r * 2.3, r * 1.45, r * 1.5), s.pick([P.mustard, P.rose, P.water, P.cream]), { rim: 0 });
  s.paint(oval(x, y, r, r * 1.1), s.pick([P.skin, '#c98a62', '#f0c7a4']), { rim: 0, spread: 0.04 });
  const hair = s.pick(['#3a2a30', '#8a4a2a', P.cream, P.red, P.blue]);
  s.paint(oval(x, y - r * 0.25, r * 1.1, r * 0.95, Math.PI, Math.PI * 2), hair, { rim: 0 });
  if (s.rnd() < 0.5)
    s.ink(
      [
        [x - r * 1.5, y - r * 0.25],
        [x + r * 1.5, y - r * 0.25],
      ],
      r * 0.4,
      hair,
    );
  s.dot(x - r * 0.35, y + r * 0.2, r * 0.13, INK);
  s.dot(x + r * 0.35, y + r * 0.2, r * 0.13, INK);
}

function wheat(s, x, y, size, colour, wide = 0.014) {
  s.ink(
    [
      [x, y + size * 0.55],
      [x + size * 0.03, y - size * 0.4],
    ],
    wide,
    colour,
  );
  for (let i = 0; i < 4; i++)
    for (const side of [-1, 1]) {
      const [cx, cy] = [x + side * size * 0.13, y - size * 0.42 + i * size * 0.17];
      const a = side * 0.6;
      const grain = oval(0, 0, size * 0.055, size * 0.12).map(([p, q]) => [
        cx + p * Math.cos(a) - q * Math.sin(a),
        cy + p * Math.sin(a) + q * Math.cos(a),
      ]);
      s.c.fillStyle = colour;
      s.trace(s.shake(grain, true, 0.003));
      s.c.fill();
    }
}

const TRAM = { long: 1.36, turn: 0.471, end: 0.3 };

function tramSide(id) {
  const s = new Sheet(id, 5.205, 0.64, 300);
  band(s, 0, 0.36, P.cream);
  band(s, 0.33, 0.32, P.red);
  s.ink(
    [
      [0, 0.335],
      [s.w, 0.335],
    ],
    0.02,
  );
  s.ink(
    [
      [0, 0.395],
      [s.w, 0.395],
    ],
    0.018,
    P.mustard,
  );
  s.ink(
    [
      [0, 0.565],
      [s.w, 0.565],
    ],
    0.018,
    P.mustard,
  );
  const left = TRAM.end / 2 + TRAM.turn;
  const right = left + TRAM.long + TRAM.turn * 2 + TRAM.end;
  for (const x of [left, right]) {
    for (let i = 0; i < 4; i++) {
      const wx = x - 0.05 + i * 0.375;
      box(s, wx, 0.05, 0.31, 0.25, '#b9dcd6', 0.022, { spread: 0.14, dir: -0.8, wide: 0.05 });
      s.c.save();
      s.trace(rect(wx + 0.01, 0.06, 0.29, 0.23));
      s.c.clip();
      if (i !== 2) rider(s, wx + 0.1, 0.16, 0.058);
      if (i !== 1) rider(s, wx + 0.225, 0.175, 0.052);
      s.c.restore();
      s.outline(rect(wx, 0.05, 0.31, 0.25), 0.022);
    }
    s.shape(oval(x + 0.68, 0.485, 0.085), P.cream, 0.018);
    s.digits('1', x + 0.68, 0.485, 0.11, 0.024, P.red);
    for (const dx of [0.17, 1.19]) line(s, x + dx, 0.42, x + dx, 0.55, 0.012);
  }
  for (const x of [0, s.w, left + TRAM.long + TRAM.turn + TRAM.end / 2]) {
    box(s, x - 0.17, 0.05, 0.34, 0.25, '#b9dcd6', 0.022, { spread: 0.14, dir: -0.8, wide: 0.05 });
    s.c.save();
    s.trace(rect(x - 0.16, 0.06, 0.32, 0.23));
    s.c.clip();
    s.paint(oval(x, 0.13, 0.075, 0.05, Math.PI, Math.PI * 2), P.navy, { rim: 0 });
    s.paint(oval(x, 0.165, 0.058), P.skin, { rim: 0 });
    s.paint(oval(x, 0.32, 0.1, 0.09), P.navy, { rim: 0 });
    s.c.restore();
    for (const dx of [-0.36, 0.24]) box(s, x + dx, 0.06, 0.12, 0.23, '#b9dcd6', 0.018);
    for (const dx of [-0.2, 0.2]) s.shape(oval(x + dx, 0.485, 0.05), P.cream, 0.018);
  }
  s.wear(
    [
      [
        [0, 0.63],
        [s.w, 0.63],
      ],
      [
        [0, 0.01],
        [s.w, 0.01],
      ],
      [
        [0, 0.35],
        [s.w, 0.35],
      ],
    ],
    0.9,
    0.016,
  );
  s.scratches(16);
  s.grain();
  return s;
}

function plain(colour, w, h, extra) {
  return (id, town) => {
    const s = new Sheet(id, w, h, 260);
    s.paint(rect(-0.05, -0.05, w + 0.1, h + 0.1), colour, { rim: 0, dir: 0.05, wide: 0.1, long: 0.6 });
    extra?.(s, town);
    s.grain();
    return s;
  };
}

const tramRoof = plain(P.red, 2.1, 1.02, (s) => {
  for (let x = 0.2; x < 2; x += 0.34) line(s, x, 0.02, x, 1, 0.011, INK, { alpha: 0.6 });
  s.outline(oval(1.05, 0.51, 0.97, 0.44), 0.026, P.cream);
  s.scratches(14);
  frame(s, 1.2, 0.02);
});

function cartSide(id) {
  const s = new Sheet(id, 4.5, 0.46, 300);
  band(s, 0, 0.5, P.mustard);
  band(s, 0.37, 0.12, P.navy);
  s.ink(
    [
      [0, 0.045],
      [s.w, 0.045],
    ],
    0.02,
    P.cream,
  );
  // Panels: front, left, rear, right of a 1.38 by 0.87 plan.
  for (const [x, w] of [
    [0, 0.87],
    [0.87, 1.38],
    [2.25, 0.87],
    [3.12, 1.38],
  ]) {
    s.outline(rect(x + 0.045, 0.08, w - 0.09, 0.25), 0.016);
    if (w > 1) {
      for (const dx of [0.3, 1.08]) wheat(s, x + dx, 0.205, 0.22, P.navy, 0.012);
      s.shape(oval(x + 0.69, 0.205, 0.14, 0.1), P.cream, 0.018);
      wheat(s, x + 0.69, 0.205, 0.15, P.red, 0.012);
    } else wheat(s, x + w / 2, 0.205, 0.22, P.navy, 0.012);
    s.wear(
      [
        [
          [x, 0.02],
          [x, 0.44],
        ],
      ],
      1.6,
      0.018,
    );
  }
  s.wear(
    [
      [
        [0, 0.01],
        [s.w, 0.01],
      ],
      [
        [0, 0.45],
        [s.w, 0.45],
      ],
    ],
    1,
    0.018,
  );
  s.scratches(10);
  s.grain();
  return s;
}

const sack = plain('#f6ecd3', 1, 1, (s) => {
  s.marks(rect(0, 0, 1, 1), ['#dccba4', '#fff8e6'], { dir: 1.2, wide: 0.1, long: 0.4, alpha: 0.35 });
  s.outline(rect(0.07, 0.07, 0.86, 0.86), 0.018, P.red);
  wheat(s, 0.5, 0.5, 0.66, P.mustard, 0.04);
  wheat(s, 0.5, 0.5, 0.62, P.blue, 0.03);
});

function boatHull(id) {
  const s = new Sheet(id, 4.4, 0.6, 280);
  band(s, 0, 0.62, P.blue);
  band(s, 0, 0.1, P.cream);
  band(s, 0.42, 0.2, P.red);
  s.ink(
    [
      [0, 0.1],
      [s.w, 0.1],
    ],
    0.018,
  );
  s.ink(
    [
      [0, 0.42],
      [s.w, 0.42],
    ],
    0.024,
    P.cream,
  );
  for (let x = 0.35; x < s.w; x += 0.37) {
    if (Math.abs(x - 2.2) < 0.4) continue;
    s.shape(oval(x, 0.25, 0.052), P.cream, 0.016);
    s.dot(x, 0.25, 0.03, P.navy);
  }
  s.wear(
    [
      [
        [0, 0.02],
        [s.w, 0.02],
      ],
      [
        [0, 0.4],
        [s.w, 0.4],
      ],
    ],
    1,
    0.018,
  );
  s.scratches(12);
  s.grain();
  return s;
}

const boatDeck = plain('#dfb77a', 1.8, 1, (s) => {
  for (let y = 0.1; y < 1; y += 0.115) line(s, 0, y, 1.8, y, 0.01, INK, { gap: 0.1 });
});

function cabin(id) {
  const s = new Sheet(id, 2.0, 0.36, 300);
  band(s, 0, 0.4, P.cream);
  band(s, 0.29, 0.1, P.blue);
  for (let i = 0; i < 4; i++) {
    for (const dx of [0.07, 0.27]) pane(s, i * 0.5 + dx, 0.07, 0.15, 0.15);
    line(s, i * 0.5, 0, i * 0.5, 0.36, 0.014);
  }
  s.wear(
    [
      [
        [0, 0.34],
        [2, 0.34],
      ],
    ],
    1.2,
    0.014,
  );
  s.grain();
  return s;
}

const funnel = plain(P.mustard, 0.64, 0.4, (s) => {
  band(s, 0.08, 0.11, P.navy);
  s.ink(
    [
      [0, 0.08],
      [0.64, 0.08],
    ],
    0.014,
  );
  s.ink(
    [
      [0, 0.2],
      [0.64, 0.2],
    ],
    0.014,
    P.cream,
  );
});

const crate = plain('#c98d4c', 0.6, 0.6, (s) => {
  for (const y of [0.15, 0.3, 0.45]) line(s, 0.04, y, 0.56, y, 0.012);
  s.shape(
    [
      [0.05, 0.1],
      [0.1, 0.05],
      [0.55, 0.5],
      [0.5, 0.55],
    ],
    '#dca862',
    0.014,
  );
  for (const r of [
    rect(0, 0, 0.6, 0.085),
    rect(0, 0.515, 0.6, 0.085),
    rect(0, 0, 0.085, 0.6),
    rect(0.515, 0, 0.085, 0.6),
  ])
    s.shape(r, '#dca862', 0.014, { dir: r[1][0] - r[0][0] > 0.3 ? 0 : 1.57 });
  for (const x of [0.043, 0.557]) for (const y of [0.043, 0.557]) s.dot(x, y, 0.014, INK);
});

function stripes(s, colour, step, from = -1) {
  for (let x = from; x < s.w + 1; x += step * 2)
    s.paint(
      [
        [x, 0],
        [x + step, 0],
        [x + step + s.h, s.h],
        [x + s.h, s.h],
      ],
      colour,
      { rim: 0, wob: 0.004 },
    );
}

const leafTop = plain('#d6b27c', 1.5, 1.2, (s) => {
  for (let x = 0.12; x < 1.5; x += 0.125) line(s, x, 0, x, 1.2, 0.013);
});
const leafUnder = plain(P.navy, 1.5, 1.2, (s) => {
  const { cream } = P;
  s.outline(rect(0.06, 0.06, 1.38, 1.08), 0.05, cream, 0);
  for (const x of [0.52, 0.98]) line(s, x, 0.06, x, 1.14, 0.045, cream);
  for (const x of [0.06, 0.52, 0.98]) {
    line(s, x, 0.06, x + 0.46, 1.14, 0.035, cream);
    line(s, x + 0.46, 0.06, x, 1.14, 0.035, cream);
  }
  frame(s, 1.6, 0.025);
  s.scratches(14, 0.3);
});
const hazard = plain(P.mustard, 1.5, 0.18, (s) => {
  stripes(s, P.navy, 0.13);
  frame(s, 1.2, 0.012);
});
const tower = plain(P.navy, 0.8, 1.7, (s) => {
  for (let x = 0; x < 0.8; x += 0.2) {
    s.outline(rect(x + 0.035, 0.05, 0.13, 1.6), 0.014, P.cream);
    for (let y = 0.1; y < 1.6; y += 0.26) {
      line(s, x + 0.04, y, x + 0.16, y + 0.2, 0.013, P.cream);
      line(s, x + 0.16, y, x + 0.04, y + 0.2, 0.013, P.cream);
    }
  }
  frame(s, 1.4, 0.016);
});
const navy = plain(P.navy, 1.3, 0.6, (s) => {
  frame(s, 1.2, 0.015);
  s.scratches(6);
});
const green = plain(P.green, 2.4, 0.6, (s) => {
  frame(s, 1.6, 0.018);
  s.wear(
    [
      [
        [0, 0.3],
        [2.4, 0.3],
      ],
    ],
    0.5,
    0.012,
  );
  s.scratches(14);
});
const mustard = plain(P.mustard, 0.8, 0.5, (s) => frame(s, 1.2, 0.016));
const redTin = plain(P.red, 1, 0.6, (s) => frame(s, 1.2, 0.016));
const blueTin = plain(P.blue, 1, 0.6, (s) => frame(s, 1.2, 0.016));
const creamTin = plain(P.cream, 1, 0.6, (s) => frame(s, 1, 0.014));

function craneCab(id) {
  const s = new Sheet(id, 2.72, 0.66, 300);
  band(s, 0, 0.7, P.green);
  band(s, 0.5, 0.09, P.mustard);
  for (let i = 0; i < 4; i++) {
    const x = i * 0.68;
    if (i === 0) {
      box(s, x + 0.09, 0.09, 0.5, 0.32, '#b9dcd6', 0.022, { spread: 0.14, dir: -0.8 });
      s.c.save();
      s.trace(rect(x + 0.1, 0.1, 0.48, 0.3));
      s.c.clip();
      rider(s, x + 0.34, 0.24, 0.08);
      s.c.restore();
    } else pane(s, x + 0.16, 0.1, 0.36, 0.27);
    line(s, x, 0, x, 0.66, 0.02);
    s.wear(
      [
        [
          [x, 0],
          [x, 0.66],
        ],
      ],
      1.6,
      0.02,
    );
  }
  s.wear(
    [
      [
        [0, 0.64],
        [2.72, 0.64],
      ],
    ],
    1.2,
    0.02,
  );
  s.grain();
  return s;
}

const plinth = plain(P.stone, 3.6, 0.26, (s) => blocks(s, 0.13, 0.32));

function blocks(s, high, long, colour = INK) {
  for (let y = 0, row = 0; y < s.h; y += high, row++) {
    line(s, 0, y, s.w, y, 0.011, colour, { gap: 0.1, alpha: 0.7 });
    for (let x = (row % 2) * long * 0.5; x < s.w; x += long) {
      if (s.rnd() < 0.3)
        s.paint(rect(x, y, long, high), lit(P.stone, s.rnd(-0.12, 0.2)), { rim: 0, spread: 0 });
      line(s, x, y, x, y + high, 0.011, colour, { alpha: 0.7 });
    }
  }
}

function millSide(id) {
  const s = new Sheet(id, 4.7, 2.3, 230);
  band(s, 0, 2.35, '#f4ead0');
  const face = s.w / 8;
  for (let y = 0.17; y < 1.9; y += 0.17) line(s, 0, y, s.w, y, 0.01, INK, { gap: 0.25, alpha: 0.45 });
  s.paint(rect(-0.1, 1.88, 5, 0.5), P.rose, { rim: 0 });
  for (let y = 1.9, r = 0; y < 2.3; y += 0.1, r++) {
    line(s, 0, y, s.w, y, 0.012, INK, { alpha: 0.8 });
    for (let x = (r % 2) * 0.12; x < s.w; x += 0.24) line(s, x, y, x, y + 0.1, 0.01, INK, { alpha: 0.6 });
  }
  for (let i = 0; i < 8; i++) {
    const x = i * face;
    line(s, x, 0, x, 2.3, 0.024);
    s.wear(
      [
        [
          [x, 0],
          [x, 2.2],
        ],
      ],
      0.7,
      0.026,
    );
    const mid = x + face / 2;
    if (i % 2 === 0) pane(s, mid - 0.12, 0.36, 0.24, 0.3, { round: true });
    if (i % 2 === 1) pane(s, mid - 0.12, 1.02, 0.24, 0.32, { round: true });
  }
  door(s, face / 2 - 0.17, 1.62, 0.34, 0.66, P.blue);
  door(s, face * 7.5 - 0.17, 1.62, 0.34, 0.66, P.blue);
  s.scratches(12, 0.4);
  s.grain();
  return s;
}

const millCap = plain(P.navy, 3.2, 1, (s) => {
  for (let y = 0.12, r = 0; y < 1; y += 0.13, r++)
    for (let x = (r % 2) * 0.1; x < 3.2; x += 0.2)
      s.ink(oval(x, y, 0.1, 0.09, 0, Math.PI), 0.013, '#8ea0c0', { alpha: 0.8 });
  s.scratches(8);
});

const sail = plain(P.red, 1.2, 0.42, (s) => {
  for (let x = 0; x < 6; x++)
    for (let y = 0; y < 2; y++)
      box(s, 0.05 + x * 0.19, 0.045 + y * 0.18, 0.145, 0.14, P.cream, 0.012, { rim: 0 });
  frame(s, 1.2, 0.014);
});

const post = plain(P.cream, 0.5, 2.2, (s) => {
  for (let y = 0; y < 2.2; y += 0.44) s.paint(rect(-0.1, y, 0.8, 0.22), P.navy, { rim: 0 });
  s.wear(
    [
      [
        [0.1, 0],
        [0.1, 2.2],
      ],
      [
        [0.35, 0],
        [0.35, 2.2],
      ],
    ],
    1.2,
    0.02,
  );
});

const arm = plain(P.red, 1.12, 0.36, (s) => {
  s.paint(
    [
      [0.72, 0],
      [0.86, 0],
      [0.78, 0.18],
      [0.86, 0.36],
      [0.72, 0.36],
      [0.64, 0.18],
    ],
    P.cream,
    { rim: 0 },
  );
  s.outline(rect(0.02, 0.025, 1.08, 0.31), 0.014, P.cream);
  frame(s, 1.2, 0.016);
});

// Walls run front, left, back, right.
function walls(l, w, eave, colour, draw) {
  return (id) => {
    const s = new Sheet(id, 2 * (l + w), eave, 260);
    band(s, -0.02, eave + 0.04, colour);
    const faces = [
      [0, w],
      [w, l],
      [w + l, w],
      [2 * w + l, l],
    ];
    faces.forEach(([x, wide], i) => {
      s.c.save();
      s.trace(rect(x, 0, wide, eave));
      s.c.clip();
      draw(s, x, wide, eave, i);
      s.c.restore();
      line(s, x + 0.008, 0, x + 0.008, eave, 0.02);
      line(s, x + wide - 0.008, 0, x + wide - 0.008, eave, 0.02);
      s.wear(
        [
          [
            [x, eave * 0.3],
            [x, eave],
          ],
          [
            [x, eave - 0.02],
            [x + wide, eave - 0.02],
          ],
        ],
        0.8,
        0.018,
      );
    });
    s.grain();
    return s;
  };
}

function awning(s, x, y, w, colour, h = 0.14) {
  const n = Math.max(4, Math.round(w / 0.11));
  for (let i = 0; i < n; i++) {
    const at = x + (w * i) / n;
    const c = i % 2 ? P.cream : colour;
    s.paint(
      [
        [at, y],
        [at + w / n, y],
        [at + w / n, y + h],
        ...oval(at + w / n / 2, y + h, w / n / 2, 0.03, 0, Math.PI),
        [at, y + h],
      ],
      c,
      { rim: 0, wob: 0.003 },
    );
  }
  s.outline(rect(x, y, w, h), 0.014);
}

const bakery = walls(1.1, 1.7, 0.85, '#f0dfb6', (s, x, w, h, i) => {
  s.paint(rect(x, h - 0.16, w, 0.2), P.rose, { rim: 0 });
  line(s, x, h - 0.16, x + w, h - 0.16, 0.014);
  if (i % 2 === 0) {
    door(s, x + w / 2 - 0.16, 0.27, 0.32, 0.6, P.green);
    for (const wx of [0.12, w - 0.57]) {
      pane(s, x + wx, 0.34, 0.45, 0.3);
      for (let k = 0; k < 3; k++)
        s.shape(oval(x + wx + 0.09 + k * 0.135, 0.59, 0.055, 0.038), '#d9913f', 0.01);
      awning(s, x + wx - 0.04, 0.19, 0.53, P.mustard);
    }
  } else for (const wx of [0.2, w - 0.46]) pane(s, x + wx, 0.26, 0.26, 0.32, { shutter: P.green });
});

const station = walls(0.7, 1, 0.58, '#f2e2bd', (s, x, w, h, i) => {
  s.paint(rect(x, h - 0.12, w, 0.14), P.stone, { rim: 0 });
  line(s, x, h - 0.12, x + w, h - 0.12, 0.012);
  if (i % 2 === 0) {
    door(s, x + w / 2 - 0.13, 0.14, 0.26, 0.45, P.red);
    pane(s, x + 0.1, 0.17, 0.18, 0.22);
    pane(s, x + w - 0.28, 0.17, 0.18, 0.22);
  } else {
    pane(s, x + w / 2 - 0.22, 0.15, 0.17, 0.24, { round: true });
    pane(s, x + w / 2 + 0.05, 0.15, 0.17, 0.24, { round: true });
  }
});

const boatHouse = walls(0.8, 1, 0.5, '#bcd3cb', (s, x, w, h, i) => {
  for (let k = 0.1; k < w; k += 0.1) line(s, x + k, 0, x + k, h, 0.01, INK, { alpha: 0.6 });
  if (i % 2 === 0) {
    box(s, x + 0.22, 0.1, w - 0.44, h - 0.1, P.cream, 0.02);
    line(s, x + 0.22, 0.1, x + w - 0.22, h, 0.024);
    line(s, x + w - 0.22, 0.1, x + 0.22, h, 0.024);
    line(s, x + w / 2, 0.1, x + w / 2, h, 0.018);
  } else pane(s, x + w / 2 - 0.13, 0.13, 0.26, 0.2);
});

const hotel = walls(1.1, 1.2, 0.8, '#eaa793', (s, x, w, _h, i) => {
  s.paint(rect(x, 0.37, w, 0.05), P.cream, { rim: 0 });
  s.outline(rect(x - 0.05, 0.37, w + 0.1, 0.05), 0.01);
  const n = 3;
  for (let k = 0; k < n; k++) {
    const wx = x + (w * (k + 0.5)) / n - 0.1;
    pane(s, wx, 0.08, 0.2, 0.24, { round: true });
    if (k === 1 && i !== 1) door(s, wx - 0.02, 0.5, 0.24, 0.32, P.green);
    else pane(s, wx, 0.53, 0.2, 0.18);
  }
  if (i !== 1) awning(s, x + 0.06, 0.43, w - 0.12, P.green, 0.07);
});

function gable(w, rise, colour, extra) {
  return (id) => {
    const s = new Sheet(id, w, rise, 260);
    band(s, -0.02, rise + 0.04, colour);
    extra(s, w, rise);
    line(s, 0.01, rise, w / 2, 0.01, 0.024);
    line(s, w / 2, 0.01, w - 0.01, rise, 0.024);
    s.grain();
    return s;
  };
}
const roundel = (s, w, h) => {
  s.shape(oval(w / 2, h * 0.62, h * 0.2), P.navy, 0.02);
  line(s, w / 2, h * 0.44, w / 2, h * 0.8, 0.014, P.cream);
  line(s, w / 2 - h * 0.18, h * 0.62, w / 2 + h * 0.18, h * 0.62, 0.014, P.cream);
};
const clock = (s, w, h) => {
  s.shape(oval(w / 2, h * 0.62, h * 0.26), P.cream, 0.024);
  line(s, w / 2, h * 0.62, w / 2, h * 0.44, 0.018);
  line(s, w / 2, h * 0.62, w / 2 + h * 0.13, h * 0.66, 0.018);
};

function roof(colour, w, h, extra, tile = 0.13) {
  return (id) => {
    const s = new Sheet(id, w, h, 260);
    band(s, -0.02, h + 0.04, colour);
    for (let y = 0, r = 0; y < h; y += tile, r++)
      for (let x = (r % 2) * tile * 0.75 - tile; x < w; x += tile * 1.5) {
        if (s.rnd() < 0.28)
          s.paint(rect(x, y, tile * 1.5, tile), lit(colour, s.rnd(-0.16, 0.2)), { rim: 0, spread: 0 });
        s.ink(oval(x + tile * 0.75, y + tile * 0.35, tile * 0.75, tile * 0.62, 0, Math.PI), 0.012, INK, {
          alpha: 0.75,
        });
      }
    extra?.(s, w, h);
    s.wear(
      [
        [
          [0, h - 0.015],
          [w, h - 0.015],
        ],
        [
          [0, 0.015],
          [w, 0.015],
        ],
      ],
      0.8,
      0.011,
    );
    s.grain();
    return s;
  };
}
const loaf = (s, w, h) => {
  s.shape(oval(w / 2, h * 0.52, 0.4, 0.23), P.cream, 0.022);
  s.shape(oval(w / 2, h * 0.52, 0.27, 0.12), '#d58a35', 0.022, { spread: 0.18 });
  for (const dx of [-0.13, 0, 0.13])
    line(s, w / 2 + dx - 0.03, h * 0.52 - 0.08, w / 2 + dx + 0.04, h * 0.52 + 0.03, 0.022, P.cream);
};

function lightSide(id) {
  const s = new Sheet(id, 1.4, 0.95, 260);
  band(s, 0, 1, P.cream);
  for (const y of [0.13, 0.5]) band(s, y, 0.19, P.blue);
  for (const y of [0.13, 0.32, 0.5, 0.69])
    s.ink(
      [
        [0, y],
        [1.4, y],
      ],
      0.014,
    );
  for (let x = 0.12; x < 1.4; x += 0.35) pane(s, x, 0.35, 0.09, 0.12);
  door(s, 0.95, 0.72, 0.15, 0.25, P.blue);
  s.wear(
    [
      [
        [0, 0.94],
        [1.4, 0.94],
      ],
      [
        [0, 0.41],
        [1.4, 0.41],
      ],
    ],
    1.2,
    0.018,
  );
  s.grain();
  return s;
}

function wheel(id) {
  const s = new Sheet(id, 0.4, 0.4, 400);
  s.paint(rect(-0.1, -0.1, 0.6, 0.6), INK, { rim: 0 });
  s.paint(oval(0.2, 0.2, 0.145), P.cream, { rim: 0 });
  for (let i = 0; i < 4; i++) {
    const a = (i * Math.PI) / 4 + 0.2;
    line(
      s,
      0.2 - 0.14 * Math.cos(a),
      0.2 - 0.14 * Math.sin(a),
      0.2 + 0.14 * Math.cos(a),
      0.2 + 0.14 * Math.sin(a),
      0.026,
    );
  }
  s.dot(0.2, 0.2, 0.045, P.red);
  s.grain();
  return s;
}

function tree(tones, fruit) {
  return (id) => {
    const s = new Sheet(id, 1, 1.2, 260);
    s.paint(rect(-0.1, -0.1, 1.2, 1.4), tones[1], { rim: 0, spread: 0 });
    for (let i = 0; i < 90; i++) {
      const [x, y] = [s.rnd(0, 1), s.rnd(0, 1.0)];
      const up = (1 - y) * 0.6 + (1 - x) * 0.4 + s.rnd(-0.25, 0.25);
      s.paint(oval(x, y, s.rnd(0.06, 0.12), s.rnd(0.05, 0.09)), tones[up > 0.6 ? 0 : up > 0.35 ? 1 : 2], {
        rim: 0,
        spread: 0.05,
        wide: 0.05,
        long: 0.15,
      });
    }
    for (let i = 0; i < 34; i++) {
      const [x, y] = [s.rnd(0.1, 0.9), s.rnd(0.12, 0.95)];
      s.ink(oval(x, y, 0.05, 0.04, 0.3, Math.PI - 0.3), 0.014, INK, { alpha: 0.75 });
    }
    if (fruit) for (let i = 0; i < 9; i++) s.dot(s.rnd(0.2, 0.8), s.rnd(0.2, 0.85), 0.035, fruit);
    s.grain();
    return s;
  };
}

function ribbon(points, wide) {
  const side = (sign) =>
    points.map((p, i) => {
      const [a, b] = [points[Math.max(0, i - 1)], points[Math.min(points.length - 1, i + 1)]];
      const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      return [p[0] - (sign * wide * (b[1] - a[1])) / l / 2, p[1] + (sign * wide * (b[0] - a[0])) / l / 2];
    });
  return [...side(1), ...side(-1).reverse()];
}

function ground(id, town) {
  const { tray, canal, tracks, crane } = town;
  const s = new Sheet(id, tray.x[1] - tray.x[0], tray.y[1] - tray.y[0], 210);
  const at = ([x, y]) => [x - tray.x[0], tray.y[1] - y];
  const area = (x0, y0, x1, y1) => {
    const [a, b] = [at([x0, y1]), at([x1, y0])];
    return rect(a[0], a[1], b[0] - a[0], b[1] - a[1]);
  };
  const flow = (x, y) => 0.5 + 0.8 * s.n(x * 0.35, y * 0.35);
  const { grass } = P;
  s.c.fillStyle = grass;
  s.c.fillRect(0, 0, s.w, s.h);
  const tones = [
    lit(grass, 0.2),
    lit(grass, 0.1),
    lit(grass, -0.08),
    mix(grass, '#6f9a58', 0.5),
    mix(grass, '#d9c65c', 0.4),
  ];
  s.marks(rect(0, 0, s.w, s.h), tones, { dir: flow, wide: 0.42, long: 1.3, cover: 1.6, alpha: 0.34 });
  s.marks(rect(0, 0, s.w, s.h), tones, { dir: flow, wide: 0.16, long: 0.6, cover: 0.5, alpha: 0.4 });

  // The beach side is sand with a soft edge of grass.
  const shore = [
    at([2.0, 3.6]),
    at([2.9, 3.6]),
    at([3.2, 2.2]),
    at([3.05, 1.2]),
    at([3.35, 0.2]),
    at([2.9, -1.6]),
    at([2.6, -2.4]),
    at([2.7, -3.7]),
    at([5.4, -3.7]),
    at([5.4, 3.6]),
  ];
  s.paint(shore.slice(1), P.sand, { wob: 0.09, rim: 0.1, wide: 0.3, long: 1.1, dir: flow, spread: 0.12 });
  for (let i = 0; i < 260; i++) {
    const p = at([s.rnd(2.7, 5.2), s.rnd(-3.5, 3.4)]);
    s.dot(...p, s.rnd(0.008, 0.016), lit(P.sand, -0.3));
  }

  // Wheat beside the mill.
  const field = area(-6.45, 0.12, -5.1, 1.3);
  s.shape(field, '#dcab3e', 0.02, { wob: 0.03, dir: 1.57 });
  for (let x = 0.1; x < 1.35; x += 0.17) {
    const p = at([-6.45 + x, 1.25]);
    s.ink([p, [p[0] + 0.02, p[1] + 1.08]], 0.04, '#b67f22', { alpha: 0.8 });
    for (let y = 0.03; y < 1.1; y += 0.075) {
      line(s, p[0], p[1] + y + 0.05, p[0] - 0.05, p[1] + y, 0.016, '#f6d777');
      line(s, p[0], p[1] + y + 0.05, p[0] + 0.05, p[1] + y, 0.016, '#f6d777');
    }
  }

  // Quays of pale stone along the water, and paved yards at the places where jobs end.
  const cobble = (points, gap = 0.2) => {
    s.shape(points, P.stone, 0.022, { wob: 0.012, wide: 0.15, long: 0.4 });
    const xs = points.map((p) => p[0]);
    const ys = points.map((p) => p[1]);
    s.c.save();
    s.trace(points);
    s.c.clip();
    for (let y = Math.min(...ys), r = 0; y < Math.max(...ys); y += gap * 0.8, r++)
      for (let x = Math.min(...xs) + (r % 2) * gap * 0.5; x < Math.max(...xs); x += gap) {
        const stone = rect(x + 0.012, y + 0.012, gap - 0.03, gap * 0.8 - 0.03);
        s.paint(stone, lit(P.stone, s.rnd(-0.14, 0.22)), { rim: 0, spread: 0, wob: 0.008 });
        s.outline(stone, 0.007, mix(INK, P.stone, 0.35));
      }
    s.c.restore();
    s.outline(points, 0.022);
  };
  cobble(area(canal.x[0] - 0.42, -3.6, canal.x[0], 3.5));
  cobble(area(canal.x[1], -3.6, canal.x[1] + 0.36, 3.5));
  cobble(area(-0.62, 0.0, 0.2, 1.2));
  cobble(area(-3.95, -0.32, -2.6, 0.62));
  cobble(area(-5.2, -1.75, -4.75, -0.25));
  cobble(area(3.6, -2.05, 4.8, -1.15));

  // The plate under the north rails, where the crate swings low.
  const plate = at(crane.plate.at);
  const ring = (r, a, b) => oval(...plate, r, r, a, b);
  const layPlate = () => {
    s.shape(ring(0.78), P.mustard, 0.026);
    for (let i = 0; i < 12; i++) {
      const [a, b] = [(i * Math.PI) / 6, ((i + 0.5) * Math.PI) / 6];
      s.paint([...ring(0.77, a, b), ...ring(0.64, a, b).reverse()], P.navy, { rim: 0, wob: 0.003 });
    }
    s.shape(ring(0.63), P.stone, 0.022);
  };

  // Track beds, printed in register with the raised rails.
  const laid = [];
  for (const track of [tracks.tram, tracks.ring]) {
    const line2 = track.points.map(at).filter((_, i) => i % 2 === 0);
    s.paint(ribbon(line2, 0.94), lit(P.sand, -0.18), {
      wob: 0.02,
      rim: 0.2,
      wide: 0.12,
      long: 0.3,
      spread: 0.14,
    });
    if (track === tracks.ring) layPlate();
    for (let d = 0, i = 0; i + 1 < track.points.length; i++) {
      const [a, b] = [at(track.points[i]), at(track.points[i + 1])];
      const l = Math.hypot(b[0] - a[0], b[1] - a[1]);
      d += l;
      if (d < 0.27) continue;
      d = 0;
      if (laid.some(([x, y, t]) => Math.hypot(x - a[0], y - a[1]) < (t === track ? 0.2 : 0.62))) continue;
      laid.push([...a, track]);
      const [nx, ny, tx, ty] = [-(b[1] - a[1]) / l, (b[0] - a[0]) / l, (b[0] - a[0]) / l, (b[1] - a[1]) / l];
      const c = (u, v) => [a[0] + nx * u + tx * v, a[1] + ny * u + ty * v];
      s.shape([c(-0.4, -0.05), c(0.4, -0.05), c(0.4, 0.05), c(-0.4, 0.05)], '#8a5638', 0.012, {
        rim: 0,
        wob: 0.008,
        wide: 0.03,
        long: 0.2,
      });
    }
  }

  // Tufts, stones and flowers on the free grass.
  const free = ([x, y]) =>
    [tracks.ring, tracks.tram].every((t) => t.points.every((p) => Math.hypot(p[0] - x, p[1] - y) > 0.6)) &&
    x < canal.x[0] - 0.5 &&
    !(x < -4.9 && y > 0) &&
    !(x > -0.75 && y > -0.1 && y < 1.3) &&
    !(x > -4 && x < -2.5 && y > -0.4 && y < 0.7);
  for (let i = 0; i < 520; i++) {
    const spot = [s.rnd(-6.5, 0.1), s.rnd(-3.45, 3.35)];
    if (!free(spot)) continue;
    const [x, y] = at(spot);
    const kind = s.rnd();
    if (kind < 0.55)
      for (const dx of [-0.03, 0, 0.03])
        line(s, x, y, x + dx * 1.4, y - 0.075 + Math.abs(dx), 0.013, lit(grass, -0.45), { alpha: 0.8 });
    else if (kind < 0.85) {
      const colour = s.pick([P.cream, P.cream, P.red, P.mustard]);
      for (let k = 0; k < 3; k++) s.dot(x + s.rnd(-0.08, 0.08), y + s.rnd(-0.06, 0.06), 0.022, colour);
    }
  }
  s.wear(
    [
      [
        [0, 0.01],
        [s.w, 0.01],
      ],
      [
        [0, s.h - 0.01],
        [s.w, s.h - 0.01],
      ],
      [
        [0.01, 0],
        [0.01, s.h],
      ],
      [
        [s.w - 0.01, 0],
        [s.w - 0.01, s.h],
      ],
    ],
    0.5,
    0.018,
  );
  s.scratches(24, 0.5);
  s.grain(8);
  return s;
}

const water = plain(P.water, 1.5, 6.9, (s) => {
  s.marks(rect(0, 0, 1.5, 6.9), ['#3f8fa8', '#7cc3c6', '#4a9cb2'], {
    dir: 1.4,
    wide: 0.25,
    long: 1.2,
    alpha: 0.45,
    cover: 1.6,
  });
  for (let i = 0; i < 46; i++) {
    const [x, y, w] = [s.rnd(0.1, 1.2), s.rnd(0.1, 6.8), s.rnd(0.12, 0.3)];
    s.ink(
      [
        [x, y],
        [x + w * 0.25, y - 0.035],
        [x + w * 0.5, y],
        [x + w * 0.75, y - 0.035],
        [x + w, y],
      ],
      0.02,
      '#eef3dd',
      { alpha: 0.9 },
    );
  }
});

const canalWall = plain(P.stone, 6.9, 0.5, (s) => blocks(s, 0.16, 0.42));

// One repeat of the printed band round the tray.
function traySide(id) {
  const s = new Sheet(id, 6, 0.9, 200);
  band(s, 0, 0.95, P.navy);
  band(s, 0.16, 0.42, P.cream);
  for (let x = 0; x < 6; x += 0.5) {
    s.paint(
      [
        [x, 0.58],
        [x + 0.25, 0.24],
        [x + 0.5, 0.58],
      ],
      (x * 2) % 2 ? P.red : P.mustard,
      { rim: 0 },
    );
    s.outline(
      [
        [x, 0.58],
        [x + 0.25, 0.24],
        [x + 0.5, 0.58],
      ],
      0.016,
    );
    s.dot(x, 0.27, 0.035, P.navy);
  }
  for (const y of [0.16, 0.58])
    s.ink(
      [
        [0, y],
        [6, y],
      ],
      0.02,
    );
  s.ink(
    [
      [0, 0.72],
      [6, 0.72],
    ],
    0.024,
    P.mustard,
  );
  s.wear(
    [
      [
        [0, 0.02],
        [6, 0.02],
      ],
      [
        [0, 0.86],
        [6, 0.86],
      ],
      [
        [0, 0.5],
        [6, 0.5],
      ],
    ],
    1,
    0.028,
  );
  s.scratches(16, 0.4);
  s.grain();
  return s;
}

// The page the toy stands on: a pale drawing of the land round the town.
function page(id) {
  const s = new Sheet(id, 42, 34, 80);
  const at = (x, y) => [x + 20, 20 - y];
  const { c } = s;
  c.fillStyle = P.paper;
  c.fillRect(0, 0, s.w, s.h);
  s.marks(rect(0, 0, s.w, s.h), ['#efe1c2', '#dccaa3', '#ebdcba'], {
    dir: 0.2,
    wide: 1.6,
    long: 6,
    alpha: 0.3,
    cover: 1.2,
    turn: 0.5,
  });
  const wash = (points, colour, alpha = 0.34) => {
    c.globalAlpha = alpha;
    c.fillStyle = colour;
    s.trace(s.shake(points, true, 0.12));
    c.fill();
    c.globalAlpha = 1;
    s.marks(points, [lit(colour, 0.25), lit(colour, -0.06)], {
      wide: 0.7,
      long: 2.5,
      alpha: 0.16,
      cover: 0.9,
      dir: 0.2,
    });
  };
  const river = (sign) => {
    const mid = Array.from({ length: 24 }, (_, i) => [
      1.3 + Math.sin(i * 0.28) * 1.5 * (i / 10),
      sign * (3.3 + i * 0.75),
    ]);
    const left = mid.map(([x, y], i) => at(x - 0.75 - i * 0.05, y));
    const right = mid.map(([x, y], i) => at(x + 0.75 + i * 0.05, y));
    wash([...left, ...right.reverse()], '#a9c4b6', 0.75);
    s.ink(left, 0.035, '#93a29a', { alpha: 0.7 });
    s.ink(right, 0.035, '#93a29a', { alpha: 0.7 });
    for (const [x, y] of mid)
      s.ink([at(x - 0.4, y), at(x - 0.2, y + 0.07), at(x, y), at(x + 0.2, y + 0.07)], 0.035, '#e9dfc2');
  };
  const pencil = '#b09c80';
  const plot = (x, y, w, h, turn, colour, rows) => {
    const pts = rect(-w / 2, -h / 2, w, h).map(([a, b]) =>
      at(x + a * Math.cos(turn) - b * Math.sin(turn), y + a * Math.sin(turn) + b * Math.cos(turn)),
    );
    wash(pts, colour);
    if (rows)
      for (let b = -h / 2 + rows * 0.6; b < h / 2 - 0.1; b += rows)
        for (let a = -w / 2 + 0.25; a < w / 2 - 0.15; a += 0.24) {
          const [px, py] = at(
            x + a * Math.cos(turn) - b * Math.sin(turn),
            y + a * Math.sin(turn) + b * Math.cos(turn),
          );
          s.dot(px + s.rnd(-0.03, 0.03), py + s.rnd(-0.03, 0.03), s.rnd(0.055, 0.085), lit(colour, -0.13));
        }
    const hedge = s.shake(pts, true, 0.05).filter((_, i) => i % 9 === 0);
    for (const [px, py] of hedge) s.dot(px, py, s.rnd(0.09, 0.15), s.pick(['#c3c793', '#cdce9f', '#b9c08a']));
  };
  plot(-9.6, 2.2, 3.6, 3.4, 0.12, '#cfd49a', 0.34);
  plot(-9.9, -2.4, 4, 3.6, -0.1, '#ead19a', 0.4);
  plot(-5.6, 6.6, 4.4, 3, 0.06, '#e6cf9c', 0.36);
  plot(-0.9, 7.2, 2.8, 2.4, -0.12, '#cfd49a');
  plot(-14.2, 1, 3.4, 5, 0.08, '#dfe0b4');
  plot(5.4, 7, 3.6, 3, 0.1, '#cfd49a', 0.34);
  plot(-5.4, -6.4, 4.6, 2.8, 0.05, '#cfd49a', 0.36);
  plot(-10.4, -7.2, 3.4, 3, -0.14, '#e6cf9c');
  river(1);
  river(-1);
  for (const [x, y] of [
    [-7.7, 5.1],
    [-8.4, 5.5],
    [-2.6, 5.4],
    [3.7, 5.0],
    [7.8, 6.2],
    [8.6, 5.4],
    [-7.6, -4.7],
    [-8.2, -5.2],
    [-2.3, -5.2],
    [-1.4, -5.7],
    [-12, 4.6],
    [-7.9, 0.1],
  ]) {
    const [px, py] = at(x, y);
    s.ink(
      [
        [px, py + 0.55],
        [px, py],
      ],
      0.05,
      pencil,
    );
    s.paint(oval(px, py - 0.15, 0.36, 0.42), '#cbca96', { rim: 0, wob: 0.05 });
    s.ink([...oval(px, py - 0.15, 0.36, 0.42), [px + 0.36, py - 0.15]], 0.03, pencil, { gap: 0.1 });
  }
  s.grain(7);
  return s;
}

function parasol(id) {
  const s = new Sheet(id, 1, 1, 260);
  s.c.fillStyle = P.cream;
  s.c.fillRect(0, 0, 1, 1);
  for (let i = 0; i < 10; i++) {
    const [a, b] = [(i * Math.PI) / 5, ((i + 1) * Math.PI) / 5];
    const tip = (t) => [0.5 + 0.8 * Math.cos(t), 0.5 + 0.8 * Math.sin(t)];
    if (i % 2) s.paint([[0.5, 0.5], tip(a), tip(b)], P.rose, { rim: 0, wob: 0.003 });
    s.ink([[0.5, 0.5], tip(a)], 0.014);
  }
  s.grain();
  return s;
}

function dial(id) {
  const s = new Sheet(id, 4, 4, 340);
  const amber = '#f0a21c';
  s.paint(rect(-0.1, -0.1, 4.2, 4.2), amber, {
    rim: 0,
    spread: 0.12,
    wide: 0.3,
    long: 1,
    dir: (x, y) => Math.atan2(y - 2, x - 2) + 1.57,
  });
  const ray = (t, r) => {
    const a = -Math.PI / 2 + (t / 20) * Math.PI * 2;
    return [2 + r * Math.cos(a), 2 + r * Math.sin(a)];
  };
  // Time already run, up to the 9.2 seconds of this picture.
  const arc = (r, from, to) => Array.from({ length: 40 }, (_, i) => ray(from + ((to - from) * i) / 39, r));
  s.paint([...arc(1.86, 0, 9.2), ...arc(1.0, 0, 9.2).reverse()], '#d97f12', {
    rim: 0.1,
    spread: 0.1,
    wide: 0.1,
    long: 0.4,
  });
  s.ink([...oval(2, 2, 1.86), [3.86, 2]], 0.03);
  s.ink([...oval(2, 2, 1.0), [3, 2]], 0.024);
  for (let t = 0; t < 20; t++) {
    const big = t % 5 === 0;
    s.ink([ray(t, 1.82), ray(t, big ? 1.62 : 1.69)], big ? 0.06 : 0.034);
    s.ink([ray(t + 0.5, 1.82), ray(t + 0.5, 1.74)], 0.016);
    if (big) s.digits(String(t), ...ray(t, 1.38), 0.3, 0.046);
  }
  // The accident waits at 12.72 seconds.
  s.shape([ray(12.35, 1.86), ray(13.09, 1.86), ray(12.72, 1.45)], P.red, 0.024);
  s.wear(
    [
      [ray(2, 1.9), ray(6, 1.9)],
      [ray(11, 1.9), ray(17, 1.9)],
    ],
    1.5,
    0.03,
  );
  s.scratches(16, 0.5);
  s.grain();
  return s;
}

export const sheets = {
  page,
  ground,
  water,
  canalWall,
  traySide,
  dial,
  parasol,
  tramSide,
  tramRoof,
  cartSide,
  sack,
  boatHull,
  boatDeck,
  cabin,
  funnel,
  crate,
  leafTop,
  leafUnder,
  hazard,
  tower,
  navy,
  green,
  mustard,
  redTin,
  blueTin,
  creamTin,
  craneCab,
  plinth,
  millSide,
  millCap,
  sail,
  post,
  arm,
  bakery,
  station,
  boatHouse,
  hotel,
  lightSide,
  wheel,
  bakeryGable: gable(1.1, 0.65, '#f0dfb6', roundel),
  stationGable: gable(0.7, 0.47, '#f2e2bd', clock),
  boatHouseGable: gable(0.8, 0.5, '#bcd3cb', roundel),
  bakeryRoof: roof('#e0a63c', 1.9, 0.98, loaf),
  stationRoof: roof('#c9563d', 1.2, 0.68),
  boatHouseRoof: roof('#7a8c93', 1.2, 0.74),
  hotelRoof: roof('#6e8f7d', 1.4, 1.4),
  treeA: tree(['#b5cf6e', '#84ad5a', '#5a8f55']),
  treeB: tree(['#f3cf5e', '#dcb145', '#b58f3a'], P.red),
  treeC: tree(['#8cc3a0', '#569b82', '#3a7a70']),
};
