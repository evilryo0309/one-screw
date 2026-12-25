import {
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  LinearFilter,
  type Matrix4,
  type Mesh,
  Quaternion,
  Vector3,
} from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import type { Layout } from '../../town/layout.ts';
import type { Shown } from '../play/look.ts';
import { highFirst } from './assets.ts';
import { Card, type Outline } from './card.ts';
import { FOLDS, fanPlaces, scaleCard } from './fan.ts';
import { type Frame, holesOn } from './framing.ts';
import type { Light } from './light.ts';
import { type Colour, PAPERS } from './papers.ts';
import { knocksOf, PIECES, papersOf, placedPieces } from './pieces.ts';
import { screwPlace, upright } from './screw.ts';
import { type Building, type Lamp, lampsOf, strainStrokes, wayArrows } from './signs.ts';
import { openAfter, REACH, tearAt } from './tear.ts';

const DEGREE = Math.PI / 180;
const MASK = 1024;
const LAMPS: Readonly<Record<Lamp, Colour>> = {
  dark: [0, 0, 0],
  lit: [1.15, 0.62, 0.18],
  red: [1.5, 0.07, 0.02],
};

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
  readonly #pieces: Mesh;
  readonly #screw: Mesh;
  readonly #ground: Mesh;
  readonly #fan: Mesh;
  readonly #scale: Mesh;
  readonly #tear: Mesh;
  readonly #signs: Mesh;
  #torn = '';
  #scaled = '';
  #signed = '';

  constructor(layout: Layout, light: Light) {
    this.#layout = layout;
    this.#light = light;
    // three.js builds a shader again for a shape that lacks what the next one has, so an empty one has it too
    const empty = (): BufferGeometry => new Card().geometry();
    this.#pieces = light.add(empty());
    this.#screw = light.add(empty().setAttribute('normal', new BufferAttribute(new Float32Array(), 3)), {
      round: true,
    });
    const folds = Array.from({ length: FOLDS }, (_, i) => [0, 1, 3, 0, 3, 2].map((k) => i * 2 + k)).flat();
    const fan = new BufferGeometry()
      .setAttribute('position', new BufferAttribute(new Float32Array((FOLDS + 1) * 6), 3))
      .setAttribute(
        'paper',
        new BufferAttribute(new Uint8Array((FOLDS + 1) * 2).fill(PAPERS.indexOf('amber')), 1),
      )
      .setIndex(folds);
    this.#fan = light.add(numbered(fan, 'fan'));
    this.#scale = light.add(empty());
    this.#ground = light.add(empty(), { tears: true });
    this.#signs = light.add(empty(), { drawn: true });
    this.#tear = light.add(numbered(tearAt(0).card.geometry(), 'tear'), { inside: true });
  }

  /** Puts the models in. The town can be made before they are there, and its shaders are built meanwhile. */
  fill(shapes: ReadonlyMap<string, BufferGeometry>): void {
    const shape = (name: Thing): BufferGeometry => {
      const found = shapes.get(name);
      if (!found) throw new Error(`the models have no ${name}`);
      return numbered(found, name);
    };
    // all that is not the page is one mesh, because each mesh costs the processor time in every picture
    this.#pieces.geometry = highFirst(mergeGeometries(PIECES.filter((name) => name !== 'ground').map(shape)));
    this.#screw.geometry = shape('screw');
    this.#ground.geometry = highFirst(shape('ground'));
  }

  show(shown: Shown, frame: Frame): void {
    const places = placedPieces(this.#layout, shown);
    const papers = papersOf(shown);
    for (const name of PIECES) {
      this.#place(name).copy(places[name]);
      this.#light.cut(numberOf(name), papers[name]);
    }
    for (const [building, lamp] of Object.entries(lampsOf(shown)) as [Building, Lamp][])
      this.#light.uniforms.lamps.value[numberOf(building)]?.set(...LAMPS[lamp]);
    this.#light.uniforms.holes.value = shown.holes;
    this.#openFan(shown, frame);
    this.#standScrew(shown, frame);
    this.#hangSigns(shown, frame);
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

  #standScrew(shown: Shown, frame: Frame): void {
    const { place, sunk } = screwPlace(this.#layout, frame, shown);
    const { screw } = shown;
    const push = screw.on === 'part' ? knocksOf(shown)[screw.part] : undefined;
    this.#place('screw').copy(push ? place.premultiply(push) : place);
    this.#light.uniforms.sunk.value = sunk;
  }

  /** The way of the flour cart lies between the rails, and strokes stand over what pulls in vain. */
  #hangSigns({ way, strains, moment }: Shown, { view }: Frame): void {
    const holes = holesOn(this.#layout, moment);
    const held = strains.map((part) => holes[part]);
    const key = JSON.stringify([way, held, view.at]);
    if (key === this.#signed) return;
    this.#signed = key;
    const card = new Card();
    if (way)
      for (const { outline } of wayArrows(this.#layout, way)) card.sheet(outline, [], 0.036, 0.056, 'shade');
    for (const hole of held)
      for (const [p, q, r, s] of strainStrokes(hole, view.at))
        if (p && q && r && s) card.quad(p, q, r, s, PAPERS.indexOf('ink'));
    this.#signs.geometry.dispose();
    this.#signs.geometry = numbered(card.geometry(), 'houses');
    this.#signs.visible = card.papers.length > 0;
  }

  #tearPage({ end, moment, calm }: Shown): void {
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
    const open = openAfter(end.age, calm);
    tear.value.set(x, y, level, open);
    this.#place('tear').compose(new Vector3(x, y, level), new Quaternion(), new Vector3(open, open, 1));
  }
}
