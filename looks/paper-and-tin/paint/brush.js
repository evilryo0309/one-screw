// A sheet of tin or paper, painted by hand-like marks. Units are metres, y runs down.
export const INK = '#2a2b4a';

const parse = (hex) => [1, 3, 5].map((i) => Number.parseInt(hex.slice(i, i + 2), 16));
const hex = (rgb) =>
  `#${rgb
    .map((v) =>
      Math.round(Math.min(255, Math.max(0, v)))
        .toString(16)
        .padStart(2, '0'),
    )
    .join('')}`;
export const mix = (a, b, t) => {
  const [p, q] = [parse(a), parse(b)];
  return hex(p.map((v, i) => v + (q[i] - v) * t));
};
export const lit = (c, by) => (by > 0 ? mix(c, '#fff6dc', by) : mix(c, '#23264f', -by));

export const rect = (x, y, w, h) => [
  [x, y],
  [x + w, y],
  [x + w, y + h],
  [x, y + h],
];
export const oval = (cx, cy, rx, ry = rx, from = 0, to = Math.PI * 2) => {
  const n = 40;
  return Array.from({ length: n }, (_, i) => {
    const a = from + ((to - from) * i) / (to - from > 6.2 ? n : n - 1);
    return [cx + rx * Math.cos(a), cy + ry * Math.sin(a)];
  });
};
export const arch = (x, y, w, h) => [
  [x, y + h],
  ...oval(x + w / 2, y + w / 2, w / 2, w / 2, Math.PI, Math.PI * 2),
  [x + w, y + h],
];

export class Sheet {
  constructor(name, w, h, ppm = 220) {
    Object.assign(this, { name, w, h, ppm });
    this.seed = [...name].reduce((s, ch) => (s * 31 + ch.charCodeAt(0)) >>> 0, 7);
    this.c = this.layer();
    this.m = this.layer();
    this.m.fillStyle = '#000';
    this.m.fillRect(0, 0, w, h);
  }

  layer() {
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(this.w * this.ppm);
    canvas.height = Math.round(this.h * this.ppm);
    const ctx = canvas.getContext('2d');
    ctx.scale(this.ppm, this.ppm);
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    return ctx;
  }

  rnd(a = 0, b = 1) {
    this.seed = (this.seed + 0x6d2b79f5) >>> 0;
    let t = this.seed;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return a + (b - a) * (((t ^ (t >>> 14)) >>> 0) / 4294967296);
  }

  pick(list) {
    return list[Math.floor(this.rnd() * list.length)];
  }

  // Smooth noise from -1 to 1.
  n(x, y) {
    const h = (i, j) => {
      const s = Math.sin(i * 127.1 + j * 311.7 + this.name.length * 17.3) * 43758.5453;
      return (s - Math.floor(s)) * 2 - 1;
    };
    const [i, j] = [Math.floor(x), Math.floor(y)];
    const [u, v] = [x - i, y - j].map((t) => t * t * (3 - 2 * t));
    const top = h(i, j) + (h(i + 1, j) - h(i, j)) * u;
    const low = h(i, j + 1) + (h(i + 1, j + 1) - h(i, j + 1)) * u;
    return top + (low - top) * v;
  }

  walk(points, closed, step = 0.02) {
    const all = closed ? [...points, points[0]] : points;
    const out = [];
    for (let i = 0; i + 1 < all.length; i++) {
      const [a, b] = [all[i], all[i + 1]];
      const cuts = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / step));
      for (let k = 0; k < cuts; k++)
        out.push([a[0] + ((b[0] - a[0]) * k) / cuts, a[1] + ((b[1] - a[1]) * k) / cuts]);
    }
    if (!closed) out.push(all.at(-1));
    return out;
  }

  shake(points, closed, amp) {
    return this.walk(points, closed).map(([x, y]) => [
      x + amp * (this.n(x * 4 + 9, y * 4) + 0.4 * this.n(x * 17, y * 17 + 5)),
      y + amp * (this.n(x * 4, y * 4 + 31) + 0.4 * this.n(x * 17 + 8, y * 17)),
    ]);
  }

  trace(points, ctx = this.c) {
    ctx.beginPath();
    points.forEach(([x, y], i) => {
      if (i) ctx.lineTo(x, y);
      else ctx.moveTo(x, y);
    });
    ctx.closePath();
  }

  // Broad dry-brush marks inside a shape.
  marks(points, tones, { dir = 0, wide = 0.12, long = 0.7, cover = 1.2, alpha = 0.3, turn = 0.12 } = {}) {
    const { c } = this;
    const xs = points.map((p) => p[0]);
    const ys = points.map((p) => p[1]);
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    const count = Math.ceil((cover * (x1 - x0) * (y1 - y0)) / (wide * long)) + 2;
    c.save();
    this.trace(points);
    c.clip();
    for (let i = 0; i < count; i++) {
      const at = [this.rnd(x0, x1), this.rnd(y0, y1)];
      const angle = (typeof dir === 'function' ? dir(...at) : dir) + this.rnd(-turn, turn);
      const [dx, dy] = [Math.cos(angle), Math.sin(angle)];
      const [size, reach] = [wide * this.rnd(0.6, 1.4), long * this.rnd(0.5, 1.3)];
      const bend = this.rnd(-0.08, 0.08) * reach;
      c.strokeStyle = this.pick(tones);
      const hairs = Math.max(3, Math.round(size * this.ppm * 0.22));
      for (let b = 0; b < hairs; b++) {
        const off = (b / (hairs - 1) - 0.5) * size;
        const [s, e] = [-reach / 2 + this.rnd(0, 0.15) * reach, reach / 2 - this.rnd(0, 0.35) * reach];
        c.globalAlpha = alpha * this.rnd(0.25, 1);
        c.lineWidth = (size / hairs) * this.rnd(0.7, 1.7);
        c.beginPath();
        c.moveTo(at[0] + dx * s - dy * off, at[1] + dy * s + dx * off);
        c.quadraticCurveTo(
          at[0] - dy * (off + bend),
          at[1] + dx * (off + bend),
          at[0] + dx * e - dy * off,
          at[1] + dy * e + dx * off,
        );
        c.stroke();
      }
    }
    c.restore();
  }

  // Flat gouache with a slightly uneven edge, brush marks, and a darker rim where paint pools.
  paint(points, colour, { wob = 0.008, rim = 0.12, spread = 0.09, ...brush } = {}) {
    const { c } = this;
    const edge = this.shake(points, true, wob);
    c.fillStyle = colour;
    this.trace(edge);
    c.fill();
    if (spread)
      this.marks(edge, [lit(colour, spread), lit(colour, spread * 0.5), lit(colour, -spread)], brush);
    if (rim) {
      c.save();
      this.trace(edge);
      c.clip();
      c.globalAlpha = rim;
      c.strokeStyle = lit(colour, -0.6);
      c.lineWidth = 0.03;
      c.stroke();
      c.restore();
    }
    return edge;
  }

  // One ink line: it swells, thins and shakes like a pen on paper.
  ink(points, wide = 0.02, colour = INK, { amp = 0.006, gap = 0, alpha = 0.95 } = {}) {
    const { c } = this;
    const line = this.shake(points, false, amp);
    const start = this.rnd(0, 50);
    c.strokeStyle = colour;
    c.globalAlpha = alpha;
    for (let i = 0; i + 1 < line.length; i++) {
      const press = 0.95 + 0.45 * this.n(start + i * 0.11, 3.3);
      const taper = Math.min(1, 0.45 + Math.min(i, line.length - i) * 0.12);
      if (gap && this.n(start + i * 0.07, 9.1) > 1 - gap * 2) continue;
      c.lineWidth = wide * press * taper;
      c.beginPath();
      c.moveTo(...line[i]);
      c.lineTo(...line[i + 1]);
      c.stroke();
    }
    c.globalAlpha = 1;
  }

  // Outline drawn side by side, each side running a little past its corner.
  outline(points, wide = 0.02, colour = INK, over = 0.006) {
    if (points.length > 8) {
      this.ink([...points, points[0]], wide, colour);
      return;
    }
    points.forEach((a, i) => {
      const b = points[(i + 1) % points.length];
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      const [dx, dy] = [((b[0] - a[0]) / len) * over, ((b[1] - a[1]) / len) * over];
      this.ink(
        [
          [a[0] - dx, a[1] - dy],
          [b[0] + dx, b[1] + dy],
        ],
        wide,
        colour,
      );
    });
  }

  shape(points, colour, wide = 0.018, options = {}) {
    this.paint(points, colour, options);
    if (wide) this.outline(points, wide, options.line ?? INK);
  }

  hatch(points, angle, gap, wide, colour = INK, alpha = 0.7) {
    const { c } = this;
    const xs = points.map((p) => p[0]);
    const ys = points.map((p) => p[1]);
    const mid = [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2];
    const reach = Math.hypot(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) / 2;
    const [dx, dy] = [Math.cos(angle), Math.sin(angle)];
    c.save();
    this.trace(points);
    c.clip();
    for (let o = -reach; o < reach; o += gap * this.rnd(0.8, 1.2))
      this.ink(
        [
          [mid[0] - dx * reach - dy * o, mid[1] - dy * reach + dx * o],
          [mid[0] + dx * reach - dy * o, mid[1] + dy * reach + dx * o],
        ],
        wide,
        colour,
        { gap: 0.12, alpha },
      );
    c.restore();
  }

  dot(x, y, r, colour) {
    const pts = this.shake(oval(x, y, r), true, r * 0.25);
    this.c.fillStyle = colour;
    this.trace(pts);
    this.c.fill();
  }

  // Paint knocked off along an edge: bright tin, with a dark lip.
  chip(x, y, r) {
    const turn = this.rnd(0, 6);
    const pts = Array.from({ length: 9 }, (_, i) => {
      const a = (i / 9) * Math.PI * 2;
      const q = r * this.rnd(0.45, 1.15);
      const [px, py] = [Math.cos(a) * q * 1.6, Math.sin(a) * q * 0.8];
      return [x + px * Math.cos(turn) - py * Math.sin(turn), y + px * Math.sin(turn) + py * Math.cos(turn)];
    });
    this.c.globalAlpha = 0.6;
    this.c.fillStyle = '#4a3c3a';
    this.trace(pts.map(([a, b]) => [a + r * 0.18, b + r * 0.22]));
    this.c.fill();
    this.c.globalAlpha = 1;
    for (const [ctx, colour] of [
      [this.c, '#c9c2b2'],
      [this.m, '#fff'],
    ]) {
      ctx.fillStyle = colour;
      this.trace(pts, ctx);
      ctx.fill();
    }
  }

  wear(edges, amount = 1, size = 0.018) {
    for (const [a, b] of edges) {
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const spots = Math.round(len * 3 * amount);
      for (let i = 0; i < spots; i++) {
        const t = this.rnd();
        const [x, y] = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
        const many = this.rnd() < 0.3 ? 4 : 1;
        for (let k = 0; k < many; k++)
          this.chip(
            x + this.rnd(-1, 1) * size * k,
            y + this.rnd(-1, 1) * size * k,
            size * this.rnd(0.35, 1.1),
          );
      }
    }
  }

  scratches(count, long = 0.25) {
    for (let i = 0; i < count; i++) {
      const [x, y, a] = [this.rnd(0, this.w), this.rnd(0, this.h), this.rnd(0, 3.1)];
      const l = long * this.rnd(0.3, 1);
      for (const [ctx, colour, alpha] of [
        [this.c, '#d8d0bd', 0.55],
        [this.m, '#fff', 0.5],
      ]) {
        ctx.globalAlpha = alpha;
        ctx.strokeStyle = colour;
        ctx.lineWidth = 0.005;
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l);
        ctx.stroke();
        ctx.globalAlpha = 1;
      }
    }
  }

  // Tooth of the paper: fine uneven tone and tiny misses in the print.
  grain(depth = 7, misses = 0.001) {
    const { canvas } = this.c;
    const data = this.c.getImageData(0, 0, canvas.width, canvas.height);
    const px = data.data;
    for (let i = 0; i < px.length; i += 4) {
      const g = (this.rnd() + this.rnd() - 1) * depth;
      const miss = this.rnd() < misses ? 26 : 0;
      for (let k = 0; k < 3; k++) px[i + k] = px[i + k] + g + miss;
    }
    this.c.putImageData(data, 0, 0);
  }

  digits(text, x, y, size, wide, colour = INK) {
    const glyph = {
      0: [oval(0.32, 0.5, 0.27, 0.47)],
      1: [
        [
          [0.12, 0.25],
          [0.36, 0.03],
          [0.36, 0.98],
        ],
      ],
      2: [[...oval(0.32, 0.28, 0.27, 0.25, Math.PI, Math.PI * 2.25), [0.06, 0.96], [0.64, 0.96]]],
      5: [
        [
          [0.58, 0.04],
          [0.14, 0.04],
          [0.1, 0.44],
          ...oval(0.3, 0.68, 0.29, 0.29, -Math.PI * 0.6, Math.PI * 0.85),
        ],
      ],
    };
    const advance = size * 0.72;
    [...text].forEach((ch, i) => {
      const left = x - (advance * text.length) / 2 + advance * i;
      for (const line of glyph[ch])
        this.ink(
          (ch === '0' ? [...line, line[0], line[1]] : line).map(([a, b]) => [
            left + a * size,
            y + (b - 0.5) * size,
          ]),
          wide,
          colour,
          { amp: 0.004 },
        );
    });
  }
}
