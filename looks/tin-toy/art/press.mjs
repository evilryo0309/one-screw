// A small litho press. A sheet has three plates: paint, ink and relief. All lengths are metres.
export const C = {
  ink: '#1b2036',
  cream: '#f6e9c8',
  white: '#fbf5e4',
  red: '#d3281c',
  deep: '#94170f',
  yellow: '#f6b51c',
  amber: '#ffab12',
  orange: '#ee7718',
  grass: '#7da743',
  leaf: '#4c8a3c',
  dark: '#2c6240',
  lime: '#a9c559',
  teal: '#2f9a9c',
  water: '#3fb3c6',
  pale: '#c5e8de',
  cobalt: '#1d4aa8',
  navy: '#173067',
  pink: '#f0a08c',
  brown: '#8c5830',
  bark: '#5d3a22',
  sand: '#f3d896',
  stone: '#d9cfb8',
  slate: '#5e6f86',
  grey: '#a9aca6',
};

export function dice(seed) {
  let a = seed >>> 0;
  return (from = 0, to = 1) => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return from + (((t ^ (t >>> 14)) >>> 0) / 4294967296) * (to - from);
  };
}

const n = (v) => Number(v.toFixed(4));

export class Sheet {
  constructor(name, w, h, { scale = 256, back = 'none', slip = [0.006, 0.004] } = {}) {
    Object.assign(this, { name, w, h, scale, back, slip });
    this.plates = { paint: [], ink: [], relief: [] };
    this.at = 'paint';
  }
  on(plate) {
    this.at = plate;
    return this;
  }
  add(text) {
    this.plates[this.at].push(text);
    return this;
  }
  rect(x, y, w, h, fill, r = 0, extra = '') {
    return this.add(
      `<rect x="${n(x)}" y="${n(y)}" width="${n(w)}" height="${n(h)}" rx="${r}" fill="${fill}" ${extra}/>`,
    );
  }
  box(x, y, w, h, wide = 0.014, r = 0, stroke = C.ink) {
    return this.rect(x, y, w, h, 'none', r, `stroke="${stroke}" stroke-width="${wide}"`);
  }
  disc(x, y, r, fill, extra = '') {
    return this.add(`<circle cx="${n(x)}" cy="${n(y)}" r="${n(r)}" fill="${fill}" ${extra}/>`);
  }
  oval(x, y, rx, ry, fill, extra = '') {
    return this.add(
      `<ellipse cx="${n(x)}" cy="${n(y)}" rx="${n(rx)}" ry="${n(ry)}" fill="${fill}" ${extra}/>`,
    );
  }
  path(d, fill, extra = '') {
    return this.add(`<path d="${d}" fill="${fill}" ${extra}/>`);
  }
  line(d, wide = 0.014, stroke = C.ink, extra = '') {
    return this.path(
      d,
      'none',
      `stroke="${stroke}" stroke-width="${wide}" stroke-linecap="round" stroke-linejoin="round" ${extra}`,
    );
  }
  /** Paint, outline and a raised shape in one go. */
  panel(x, y, w, h, fill, { r = 0, wide = 0.014, up = 0.6 } = {}) {
    this.on('paint').rect(x, y, w, h, fill, r);
    if (wide) this.on('ink').box(x, y, w, h, wide, r);
    if (up) this.on('relief').rect(x, y, w, h, '#fff', r, `fill-opacity="${up}"`);
    return this.on('paint');
  }
  svg(plate) {
    const defs = `<defs>
      <pattern id="dots" width="0.036" height="0.036" patternUnits="userSpaceOnUse" patternTransform="rotate(30)"><circle cx="0.018" cy="0.018" r="0.0098" fill="${C.ink}"/></pattern>
      <pattern id="fine" width="0.028" height="0.028" patternUnits="userSpaceOnUse" patternTransform="rotate(15)"><circle cx="0.014" cy="0.014" r="0.008" fill="${C.deep}"/></pattern>
      <pattern id="pale" width="0.036" height="0.036" patternUnits="userSpaceOnUse" patternTransform="rotate(30)"><circle cx="0.018" cy="0.018" r="0.0098" fill="${C.white}"/></pattern>
      <filter id="soft" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="0.009"/></filter>
      ${this.defs ?? ''}</defs>`;
    const body =
      plate === 'relief'
        ? `<rect width="${this.w}" height="${this.h}" fill="#000"/><g filter="url(#soft)">${this.plates.relief.join('')}</g>`
        : `${this.back === 'none' ? '' : `<rect width="${this.w}" height="${this.h}" fill="${this.back}"/>`}${this.plates.paint.join('')}<g transform="translate(${this.slip})">${this.plates.ink.join('')}</g>`;
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${Math.round(this.w * this.scale)}" height="${Math.round(this.h * this.scale)}" viewBox="0 0 ${this.w} ${this.h}" preserveAspectRatio="none">${defs}${body}</svg>`;
  }
}

export function pane(
  s,
  x,
  y,
  w,
  h,
  { frame = C.white, glass = '#2b5f7d', bars = [2, 2], curtain, shutters, sill = C.cream, face } = {},
) {
  if (shutters) {
    for (const sx of [x - w * 0.42, x + w * 1.02]) {
      s.panel(sx, y, w * 0.4, h, shutters, { up: 0.5, wide: 0.01 });
      for (let i = 1; i < 5; i++) s.on('ink').line(`M${sx + w * 0.07} ${y + (h * i) / 5}h${w * 0.26}`, 0.008);
    }
  }
  s.panel(x, y, w, h, frame, { up: 0.9 });
  const m = Math.min(w, h) * 0.11;
  s.on('paint').rect(x + m, y + m, w - 2 * m, h - 2 * m, glass);
  s.path(
    `M${x + m} ${y + h * 0.62}L${x + w * 0.62} ${y + m}h${w * 0.2}L${x + m} ${y + h - m}z`,
    '#6fb0bd',
    'fill-opacity="0.75"',
  );
  if (curtain) {
    s.path(
      `M${x + m} ${y + m}h${w - 2 * m}q${-w * 0.06} ${h * 0.35} ${-w * 0.3} ${h * 0.45}q${w * 0.02} ${-h * 0.25} ${-(w / 2 - m - w * 0.3)} ${-h * 0.33}q${-w * 0.02} ${h * 0.12} ${-(w / 2 - m - w * 0.3)} ${h * 0.33}q${-w * 0.24} ${-h * 0.1} ${-w * 0.3} ${-h * 0.45}z`,
      curtain,
    );
  }
  if (face) face(s, x + w / 2, y + h - m, Math.min(w * 0.5, (h - 2 * m) * 0.82));
  s.on('relief').rect(x + m, y + m, w - 2 * m, h - 2 * m, '#000');
  for (let i = 1; i < bars[0]; i++)
    s.on('paint').rect(x + m + ((w - 2 * m) * i) / bars[0] - m * 0.3, y + m, m * 0.6, h - 2 * m, frame);
  for (let i = 1; i < bars[1]; i++)
    s.on('paint').rect(x + m, y + m + ((h - 2 * m) * i) / bars[1] - m * 0.3, w - 2 * m, m * 0.6, frame);
  s.on('ink').box(x + m, y + m, w - 2 * m, h - 2 * m, 0.01);
  if (sill) s.panel(x - w * 0.06, y + h, w * 1.12, h * 0.1, sill, { wide: 0.01, up: 1 });
  s.on('paint');
}

export function door(s, x, y, w, h, fill, { arch = false } = {}) {
  const top = arch
    ? `M${x} ${y + h}V${y + w / 2}A${w / 2} ${w / 2} 0 0 1 ${x + w} ${y + w / 2}V${y + h}z`
    : `M${x} ${y + h}V${y}H${x + w}V${y + h}z`;
  s.on('paint').path(top, fill);
  s.on('ink').path(top, 'none', `stroke="${C.ink}" stroke-width="0.016"`);
  s.on('relief').path(top, '#fff', 'fill-opacity="0.7"');
  s.on('ink').line(`M${x + w / 2} ${y + 0.02}V${y + h}`, 0.01);
  for (const side of [0.12, 0.6]) {
    s.on('paint').rect(x + w * side, y + h * 0.28, w * 0.28, h * 0.28, '#2b5f7d');
    s.on('ink').box(x + w * side, y + h * 0.28, w * 0.28, h * 0.28, 0.008);
  }
  s.on('paint').disc(x + w * 0.6, y + h * 0.68, w * 0.05, C.yellow);
}

export function tiles(s, x, y, w, h, base, shade, { size = 0.13, seed = 1 } = {}) {
  const roll = dice(seed);
  s.on('paint').rect(x, y, w, h, base);
  const rows = Math.ceil(h / (size * 0.72));
  for (let r = rows; r >= 0; r--) {
    const cy = y + (r * h) / rows;
    for (let c = -1; c <= w / size + 1; c++) {
      const cx = x + (c + (r % 2) / 2) * size;
      const d = `M${n(cx)} ${n(cy - size * 0.4)}V${n(cy + size * 0.3)}a${size / 2} ${size / 2} 0 0 0 ${size} 0V${n(cy - size * 0.4)}z`;
      s.on('paint').path(d, roll() < 0.24 ? shade : base);
      s.path(
        `M${n(cx + size * 0.14)} ${n(cy + size * 0.25)}a${size * 0.38} ${size * 0.38} 0 0 0 ${size * 0.38} ${size * 0.4}`,
        'none',
        `stroke="${C.white}" stroke-opacity="0.35" stroke-width="0.012"`,
      );
      s.path(d, 'none', `stroke="${C.ink}" stroke-width="0.01"`);
      s.on('relief').path(d, '#fff', 'fill-opacity="0.12"');
    }
  }
}

export function bricks(
  s,
  x,
  y,
  w,
  h,
  { fill, joint, size = [0.16, 0.075], shade, seed = 3, relief = 0.4 } = {},
) {
  const roll = dice(seed);
  s.on('paint').rect(x, y, w, h, joint);
  for (let r = 0; r * size[1] < h; r++) {
    for (let c = -1; c * size[0] < w; c++) {
      const bx = Math.max(x, x + (c + (r % 2) / 2) * size[0]);
      const wide = Math.min(x + w, x + (c + 1 + (r % 2) / 2) * size[0]) - bx - 0.012;
      if (wide <= 0.01) continue;
      const by = y + r * size[1];
      const tall = Math.min(size[1] - 0.012, y + h - by);
      if (tall <= 0.01) continue;
      s.on('paint').rect(bx, by, wide, tall, roll() < 0.22 ? shade : fill, 0.006);
      s.on('relief').rect(bx, by, wide, tall, '#fff', 0.006, `fill-opacity="${relief}"`);
    }
  }
  s.on('paint');
}

export function head(hat, coat, skin = '#f2c49b') {
  return (s, x, y, size) => {
    s.on('paint').path(
      `M${x - size * 0.6} ${y}q0 ${-size * 0.55} ${size * 0.6} ${-size * 0.55}t${size * 0.6} ${size * 0.55}z`,
      coat,
    );
    s.disc(x, y - size * 0.72, size * 0.32, skin);
    s.path(
      `M${x - size * 0.36} ${y - size * 0.8}q0 ${-size * 0.4} ${size * 0.36} ${-size * 0.4}t${size * 0.36} ${size * 0.4}z`,
      hat,
    );
    s.disc(x - size * 0.1, y - size * 0.68, size * 0.045, C.ink).disc(
      x + size * 0.14,
      y - size * 0.68,
      size * 0.045,
      C.ink,
    );
    s.disc(x - size * 0.18, y - size * 0.58, size * 0.06, '#e8765c').disc(
      x + size * 0.2,
      y - size * 0.58,
      size * 0.06,
      '#e8765c',
    );
  };
}

export function sun(s, x, y, r, { rays = 12, half = false, face = C.amber, ray = C.yellow } = {}) {
  const span = half ? Math.PI : Math.PI * 2;
  for (let i = 0; i < rays; i++) {
    const a = (half ? Math.PI : 0) + (span * (i + 0.5)) / rays;
    const w = (span / rays) * 0.3;
    const p = (rr, b) => `${n(x + Math.cos(b) * rr)} ${n(y + Math.sin(b) * rr)}`;
    s.on('paint').path(`M${p(r * 0.62, a - w)}L${p(r, a)}L${p(r * 0.62, a + w)}z`, ray);
  }
  const d = half
    ? `M${x - r * 0.52} ${y}A${r * 0.52} ${r * 0.52} 0 0 1 ${x + r * 0.52} ${y}z`
    : `M${x - r * 0.52} ${y}a${r * 0.52} ${r * 0.52} 0 1 0 ${r * 1.04} 0a${r * 0.52} ${r * 0.52} 0 1 0 ${-r * 1.04} 0z`;
  s.path(d, face);
  s.on('ink').path(d, 'none', `stroke="${C.ink}" stroke-width="0.012"`);
  s.on('relief').path(d, '#fff', 'fill-opacity="0.8"');
  s.on('paint');
}

export function wheat(s, x, y, h, colour = C.yellow, edge = C.ink) {
  s.on('ink').line(`M${x} ${y}V${y - h}`, h * 0.05, edge);
  for (let i = 0; i < 5; i++) {
    for (const side of [-1, 1]) {
      const cy = y - h * (0.42 + i * 0.12);
      s.on('ink').add(
        `<ellipse cx="0" cy="0" rx="${n(h * 0.05)}" ry="${n(h * 0.11)}" transform="translate(${n(x + side * h * 0.09)} ${n(cy)}) rotate(${side * 32})" fill="${colour}" stroke="${edge}" stroke-width="${n(h * 0.025)}"/>`,
      );
    }
  }
  s.on('paint');
}
