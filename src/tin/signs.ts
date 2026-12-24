import { Mesh, MeshBasicMaterial, PlaneGeometry, type Scene, type Texture } from 'three';
import { holesOf } from '../../town/holes.ts';
import type { Layout, View } from '../../town/layout.ts';
import { standingAt } from '../../town/moment.ts';
import type { Shown } from '../play/look.ts';
import type { MoverId, PartId, Point } from '../rules/town.ts';
import { drawn, plain } from './colours.ts';
import { inScene } from './framing.ts';
import { Sign } from './sign.ts';

type Pen = OffscreenCanvasRenderingContext2D;

const TURN = 2 * Math.PI;
const INK = '#1f2743';
const RED = '#d8232a';
const CREAM = '#fffaf0';

function disc(c: Pen, x: number, y: number, r: number, fill: string | CanvasGradient): void {
  c.beginPath();
  c.arc(x, y, r, 0, TURN);
  c.fillStyle = fill;
  c.fill();
}

/** Draws the same strokes twice: wide and light first, so that a sign stands out from whatever is behind it. */
function twice(c: Pen, wide: number, thin: number, strokes: () => void): void {
  c.lineCap = c.lineJoin = 'round';
  for (const [width, colour] of [
    [wide, CREAM],
    [thin, RED],
  ] as const) {
    c.lineWidth = width;
    c.strokeStyle = colour;
    strokes();
  }
}

/** A dark hole in a brass ring. */
const hole = () =>
  drawn(96, (c) => {
    disc(c, 48, 48, 46, 'rgb(20 22 34 / 0.35)');
    disc(c, 48, 48, 42, '#fff3cf');
    disc(c, 48, 48, 36, '#c9962f');
    const deep = c.createRadialGradient(48, 40, 6, 48, 48, 30);
    deep.addColorStop(0, '#05060c');
    deep.addColorStop(1, '#2a2d44');
    disc(c, 48, 48, 29, deep);
  });

/** Three short strokes, as a comic draws them over a thing that pulls and does not move. */
const strain = () =>
  drawn(128, (c) => {
    c.translate(64, 122);
    twice(c, 20, 10, () => {
      for (const angle of [-0.62, 0, 0.62]) {
        c.beginPath();
        c.moveTo(Math.sin(angle) * 54, -Math.cos(angle) * 54);
        c.lineTo(Math.sin(angle) * 92, -Math.cos(angle) * 92);
        c.stroke();
      }
    });
  });

/** A round stroke of a thick red pen. */
const ring = () =>
  drawn(256, (c) =>
    twice(c, 27, 15, () => {
      c.beginPath();
      c.arc(128, 128, 108, 0, TURN);
      c.stroke();
    }),
  );

const GLASS = {
  dark: { glass: '#5d6272', glow: '31 39 67', far: 0.25 },
  lit: { glass: '#ffe58a', glow: '255 205 70', far: 0.95 },
  red: { glass: '#ff4a3d', glow: '226 40 40', far: 0.95 },
};
/** One lamp on a roof: dark, lit, or red because nobody came. */
const lamp = ({ glass, glow, far }: (typeof GLASS)['dark']) =>
  drawn(128, (c) => {
    const light = c.createRadialGradient(64, 64, 20, 64, 64, 62);
    light.addColorStop(0, `rgb(${glow} / ${far})`);
    light.addColorStop(1, `rgb(${glow} / 0)`);
    disc(c, 64, 64, 62, light);
    disc(c, 64, 64, 28, INK);
    disc(c, 64, 64, 21, glass);
    disc(c, 57, 56, 5, 'rgb(255 255 255 / 0.8)');
  });

/** One arrow of the way, lying between the rails. */
const arrow = () =>
  drawn(96, (c) => {
    c.lineCap = c.lineJoin = 'round';
    for (const [width, colour] of [
      [34, INK],
      [19, '#ffc72e'],
    ] as const) {
      c.lineWidth = width;
      c.strokeStyle = colour;
      c.beginPath();
      c.moveTo(33, 22);
      c.lineTo(63, 48);
      c.lineTo(33, 74);
      c.stroke();
    }
  });

/** Where a cart's job shows: the station, the bakery and the harbour light. */
const JOB_AT: Readonly<Record<MoverId, { readonly building: string; readonly up: number }>> = {
  tram: { building: 'station', up: 1.42 },
  flour: { building: 'bakery', up: 1.5 },
  boat: { building: 'harbour light', up: 1.12 },
};
/** Metres along the way that its arrows cover. */
const ARROWS = [1.35, 1.95, 2.55, 3.15, 3.75];

/** Bigger than it stays, for a moment. */
const pops = (age: number): number =>
  age < 0.1 ? 0.5 + age * 7.5 : 1 + 0.25 * Math.max(0, 1 - (age - 0.1) / 0.2);
/** Three times on in the second and a half after the end, and then for good. */
const blinks = (age: number): boolean => age >= 1.5 || age % 0.5 < 0.3;

const entries = Object.entries as <K extends string, V>(all: Readonly<Record<K, V>>) => [K, V][];
const each = <K extends string, V>(keys: readonly K[], make: (key: K) => V): Record<K, V> =>
  Object.fromEntries(keys.map((key) => [key, make(key)])) as Record<K, V>;

/** All that is drawn over the town and is not a thing in it. Returns what puts it there for one picture. */
export function hangSigns(scene: Scene, layout: Layout): (view: View, shown: Shown, grow: number) => void {
  const sign = (map: Texture, order: number): Sign => {
    const made = new Sign(map, order);
    scene.add(made);
    return made;
  };
  const parts: readonly PartId[] = ['tram', 'flour', 'boat', 'bridge', 'crane', 'mill', 'signal'];
  const movers: readonly MoverId[] = ['tram', 'flour', 'boat'];
  const [holeMap, strainMap] = [hole(), strain()];
  const lampMaps = { dark: lamp(GLASS.dark), lit: lamp(GLASS.lit), red: lamp(GLASS.red) };
  const lamps = each(movers, () => ({
    dark: sign(lampMaps.dark, 5),
    lit: sign(lampMaps.lit, 5),
    red: sign(lampMaps.red, 5),
  }));
  const strains = each(parts, () => sign(strainMap, 6));
  const holes = each(parts, () => sign(holeMap, 7));
  const crash = sign(ring(), 8);

  const square = new PlaneGeometry(0.62, 0.62).rotateX(-Math.PI / 2);
  const paint = new MeshBasicMaterial({
    map: arrow(),
    color: plain('white'),
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -4,
    polygonOffsetUnits: -4,
  });
  const ways = each(['quay', 'west'], (way) =>
    ARROWS.map((s) => {
      const route = layout.movers.flour.routes[way === 'quay' ? 0 : 1];
      if (!route) throw new Error(`the flour cart has no ${way} way`);
      const { at, faces } = standingAt(route.path, s);
      const mesh = new Mesh(square, paint);
      mesh.position.copy(inScene([at[0], at[1], 0.05]));
      mesh.rotation.y = (faces * Math.PI) / 180;
      scene.add(mesh);
      return mesh;
    }),
  );

  const roofOf = (id: MoverId): Point => {
    const { building, up } = JOB_AT[id];
    const at = layout.buildings.find(({ id: name }) => name === building)?.at;
    if (!at) throw new Error(`the town has no ${building}`);
    return [at[0], at[1], up];
  };

  return (view, { moment, holes: open, lit, way, strains: held, served, end, calm }, grow) => {
    const at = holesOf(layout, moment);
    for (const [part, sign] of entries(holes)) {
      sign.visible = open;
      if (open) sign.put(view, at[part], (part === lit ? 28 : 20) * grow);
    }
    for (const [part, sign] of entries(strains)) {
      sign.visible = held.includes(part);
      if (sign.visible) sign.put(view, at[part], 36 * grow, 34 * grow);
    }
    for (const [id, signs] of entries(lamps)) {
      const misses = end?.missing === id && (calm || blinks(end.age));
      const now = served[id] ? 'lit' : misses ? 'red' : 'dark';
      for (const [state, sign] of entries(signs)) {
        sign.visible = state === now;
        if (state === now) sign.put(view, roofOf(id), (now === 'dark' ? 26 : 40) * grow);
      }
    }
    for (const [name, arrows] of entries(ways)) for (const mesh of arrows) mesh.visible = way === name;
    crash.visible = end?.crash !== undefined;
    if (end?.crash) crash.put(view, [...end.crash.at, 0.45], 112 * grow * pops(end.age));
  };
}
