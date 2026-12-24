import {
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  Euler,
  LinearFilter,
  Matrix4,
  type Mesh,
  Quaternion,
  Vector3,
} from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import type { Layout } from '../../town/layout.ts';
import type { Shown } from '../play/look.ts';
import { highFirst } from './assets.ts';
import type { Outline } from './card.ts';
import { FOLDS, fanPlaces, scaleCard } from './fan.ts';
import { type Frame, holesOn, SCREW } from './framing.ts';
import type { Light } from './light.ts';
import { PAPERS } from './papers.ts';
import { PIECES, papersOf, placedPieces } from './pieces.ts';
import { LEANS } from './sun.ts';
import { REACH, tearAt } from './tear.ts';

const DEGREE = Math.PI / 180;
const MASK = 1024;
/** The page is open this many real seconds after the crash. */
const OPENS_IN = 0.18;
/** The screw model is as long as this, in metres. */
const SCREW_LONG = 1.09;
/** A screw in a part is as large as the hole it sits in. */
const IN_PART = 0.62;

const upright = (at: readonly [number, number, number], turn: number, size: number, tilt = 0): Matrix4 =>
  new Matrix4().compose(
    new Vector3(...at),
    new Quaternion().setFromEuler(new Euler(tilt, 0, turn, 'ZYX')),
    new Vector3(size, size, size),
  );

/** White where the page is missing. The tear fills the picture from edge to edge, with the crash in its middle. */
function maskOf(cracks: readonly Outline[]): CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = MASK;
  const pen = canvas.getContext('2d');
  if (!pen) throw new Error('this browser cannot draw a picture');
  pen.fillRect(0, 0, MASK, MASK);
  pen.fillStyle = '#fff';
  const spot = (v: number): number => (v / REACH / 2 + 0.5) * MASK;
  for (const outline of cracks) {
    pen.beginPath();
    for (const [x, y] of outline) pen.lineTo(spot(x), MASK - spot(y));
    pen.closePath();
    pen.fill();
  }
  const mask = new CanvasTexture(canvas);
  mask.generateMipmaps = false;
  mask.minFilter = LinearFilter;
  return mask;
}

/** All that stands or moves by itself, by the numbers that the corners carry. */
export const THINGS = [...PIECES, 'screw', 'tear', 'scale', 'fan'] as const;
type Thing = (typeof THINGS)[number];
const numberOf = (thing: Thing): number => THINGS.indexOf(thing);

const numbered = (geometry: BufferGeometry, thing: Thing): BufferGeometry => {
  const corners = geometry.getAttribute('position').count;
  return geometry.setAttribute(
    'thing',
    new BufferAttribute(new Uint8Array(corners).fill(numberOf(thing)), 1),
  );
};

/** Every piece of the town, the fan and the screw. It puts them where one picture wants them. */
export class PaperTown {
  readonly #layout: Layout;
  readonly #light: Light;
  readonly #fan: Mesh;
  readonly #scale: Mesh;
  readonly #tear: Mesh;
  #torn = '';
  #scaled = '';

  constructor(layout: Layout, light: Light, shapes: ReadonlyMap<string, BufferGeometry>) {
    this.#layout = layout;
    this.#light = light;
    const shape = (name: Thing): BufferGeometry => {
      const found = shapes.get(name);
      if (!found) throw new Error(`the models have no ${name}`);
      return numbered(found, name);
    };
    // all that is not the page is one mesh, because each mesh costs the processor time in every picture
    light.add(highFirst(mergeGeometries(PIECES.filter((name) => name !== 'ground').map(shape))));
    light.add(shape('screw'), { round: true });
    const folds = Array.from({ length: FOLDS }, (_, i) => [0, 1, 3, 0, 3, 2].map((k) => i * 2 + k)).flat();
    const fan = new BufferGeometry()
      .setAttribute('position', new BufferAttribute(new Float32Array((FOLDS + 1) * 6), 3))
      .setAttribute(
        'paper',
        new BufferAttribute(new Uint8Array((FOLDS + 1) * 2).fill(PAPERS.indexOf('amber')), 1),
      )
      .setIndex(folds);
    this.#fan = light.add(numbered(fan, 'fan'));
    this.#scale = light.add(new BufferGeometry());
    light.add(highFirst(shape('ground')), { tears: true });
    this.#tear = light.add(numbered(tearAt(0).card.geometry(), 'tear'), { inside: true });
  }

  show(shown: Shown, frame: Frame): void {
    const places = placedPieces(this.#layout, shown);
    const papers = papersOf(shown);
    for (const name of PIECES) {
      this.#place(name).copy(places[name]);
      this.#light.cut(numberOf(name), papers[name]);
    }
    this.#light.uniforms.holes.value = shown.holes;
    this.#openFan(shown, frame);
    this.#standScrew(shown, frame);
    this.#tearPage(shown);
  }

  #place(thing: Thing): Matrix4 {
    const place = this.#light.places[numberOf(thing)];
    if (!place) throw new Error(`the light knows no ${thing}`);
    return place;
  }

  #openFan({ seconds, marks }: Shown, { fan }: Frame): void {
    const at = upright(fan.at, fan.plan.right * DEGREE, fan.size);
    this.#place('fan').copy(at);
    this.#place('scale').copy(at);
    const places = this.#fan.geometry.getAttribute('position') as BufferAttribute;
    (places.array as Float32Array).set(fanPlaces(fan.plan, seconds));
    places.needsUpdate = true;
    const key = JSON.stringify([marks, fan.plan]);
    if (key === this.#scaled) return;
    this.#scaled = key;
    this.#scale.geometry.dispose();
    this.#scale.geometry = numbered(scaleCard(fan.plan, marks).geometry(), 'scale');
  }

  #standScrew({ screw, moment }: Shown, { fan }: Frame): void {
    const matrix = this.#place('screw');
    const turn = fan.plan.right * DEGREE;
    if (screw.on !== 'part') {
      const [x, y, z] = fan.at;
      matrix.copy(upright([x, y, z + 0.08 * fan.size], turn, SCREW * fan.size, -LEANS));
      return;
    }
    const [x, y, z] = holesOn(this.#layout, moment)[screw.part];
    const out = (1 - 0.62 * screw.turned) * IN_PART * SCREW_LONG - IN_PART * SCREW_LONG * 0.55;
    matrix.copy(upright([x, y, z + out], turn + screw.turned * 5 * Math.PI, IN_PART));
  }

  #tearPage({ end, moment }: Shown): void {
    const { tear, tearMask, tearReach, inside } = this.#light.uniforms;
    const crash = end?.crash;
    this.#tear.visible = crash !== undefined;
    if (!end || !crash) {
      tear.value.set(0, 0, 0, 0);
      return;
    }
    const { canal } = this.#layout;
    const [x, y] = crash.at;
    const [west, east] = canal.x;
    const [first] = crash.parts;
    const mover = first === 'tram' || first === 'flour' || first === 'boat' ? moment[first] : undefined;
    const faces = mover?.faces ?? 0;
    const onWater = first === 'boat';
    if (onWater) inside.value.set(west, -99, east, 99);
    else if (x < (west + east) / 2) inside.value.set(-99, -99, west, 99);
    else inside.value.set(east, -99, 99, 99);
    const key = JSON.stringify([crash, faces]);
    if (key !== this.#torn) {
      this.#torn = key;
      const [w, s, e, n] = inside.value.toArray();
      const { cracks, card } = tearAt(faces, [w - x, s - y, e - x, n - y]);
      this.#tear.geometry.dispose();
      this.#tear.geometry = numbered(card.geometry(), 'tear');
      tearMask.value?.dispose();
      tearMask.value = maskOf(cracks);
      tearReach.value = REACH;
    }
    const level = onWater ? canal.water : 0;
    const open = Math.min(0.35 + (0.65 * end.age) / OPENS_IN, 1);
    tear.value.set(x, y, level, open);
    this.#place('tear').compose(new Vector3(x, y, level), new Quaternion(), new Vector3(open, open, 1));
  }
}
