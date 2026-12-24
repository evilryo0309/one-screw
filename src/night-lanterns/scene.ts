import {
  BackSide,
  BufferAttribute,
  type BufferGeometry,
  Camera,
  CustomBlending,
  DoubleSide,
  FrontSide,
  HalfFloatType,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  LinearFilter,
  LinearMipmapLinearFilter,
  Matrix4,
  Mesh,
  OneFactor,
  OneMinusSrcColorFactor,
  type PerspectiveCamera,
  PlaneGeometry,
  Scene,
  ShaderMaterial,
  SrcAlphaFactor,
  Vector2,
  Vector3,
  Vector4,
  type WebGLRenderer,
  WebGLRenderTarget,
  ZeroFactor,
} from 'three';
import type { Layout, View } from '../../town/layout.ts';
import { type Piece, placesOf } from '../../town/placing.ts';
import { project } from '../../town/tap.ts';
import type { Shown } from '../play/look.ts';
import type { Point } from '../rules/town.ts';
import night from './assets/night.json' with { type: 'json' };
import type { Assets } from './assets.ts';
import { type Dial, handMatrix } from './clock.ts';
import { crashOf } from './crash.ts';
import { burning, HOUSES } from './houses.ts';
import { fewLamps, type Lamp } from './lamps.ts';
import { inScene, matrixOf, onGround, type Pool } from './placing.ts';
import * as shaders from './shaders.ts';

/** `plan` draws each piece's baked pool of light on a map of the town. `lamps` adds up live lamps at every pixel. */
export type LightWay = 'plan' | 'lamps';

export const DIAL = night.dial as unknown as Dial;
const PIECES = night.pieces as readonly (Piece | 'hand')[];
const PLAN = { x: [-9, 8], y: [-6, 6], pixels: [544, 384] } as const;
/** The order in which bake.py lays the pools into their picture, three in a row, the first row on top. */
const POOLS = ['tram', 'flour', 'boat', 'crane', 'arm', 'crate'] as const;
const SEA = -0.35;
/** Blender's watts to the light that comes back from a white wall one metre away. */
const WATT = 1 / (4 * Math.PI ** 2);
const RAD = Math.PI / 180;

const glow = {
  blending: CustomBlending,
  blendSrc: OneFactor,
  blendDst: OneMinusSrcColorFactor,
  transparent: true,
  depthWrite: false,
} as const;

const quad = (instances: number, extra: Record<string, number>): InstancedBufferGeometry => {
  const shape = new InstancedBufferGeometry();
  const plane = new PlaneGeometry(2, 2);
  shape.index = plane.index;
  shape.setAttribute('position', plane.getAttribute('position'));
  shape.instanceCount = instances;
  for (const [name, size] of Object.entries(extra))
    shape.setAttribute(name, new InstancedBufferAttribute(new Float32Array(instances * size), size));
  return shape;
};
const put = (shape: BufferGeometry, name: string, at: number, values: readonly number[]): void => {
  const attribute = shape.getAttribute(name) as BufferAttribute;
  attribute.array.set(values, at * attribute.itemSize);
  attribute.needsUpdate = true;
};
const three = ([x = 0, y = 0, z = 0]: readonly number[]): Point => [x, z, -y];
const indexOf = (piece: string): number => PIECES.indexOf(piece as Piece);

function halosOf(): InstancedBufferGeometry {
  const shape = quad(night.halos.length, { centre: 4, tint: 4, shape: 4 });
  night.halos.forEach(({ piece, at, size, rgb, strength }, i) => {
    put(shape, 'centre', i, [...three(at), indexOf(piece)]);
    put(shape, 'tint', i, [...rgb, strength]);
    put(shape, 'shape', i, [size, size, 0, 0]);
  });
  return shape;
}

function beamsOf(): InstancedBufferGeometry {
  const [rows, seams] = [12, 28];
  const points: number[] = [];
  const faces: number[] = [];
  for (let i = 0; i <= rows; i++)
    for (let j = 0; j <= seams; j++) {
      const a = (j / seams) * 2 * Math.PI;
      points.push(i / rows, Math.cos(a), Math.sin(a));
      const at = i * (seams + 1) + j;
      if (i < rows && j < seams)
        faces.push(at, at + 1, at + seams + 1, at + 1, at + seams + 2, at + seams + 1);
    }
  const shape = new InstancedBufferGeometry();
  shape.setAttribute('position', new BufferAttribute(new Float32Array(points), 3));
  shape.setIndex(faces);
  const beams = night.beams;
  shape.instanceCount = beams.length;
  for (const [name, size] of Object.entries({ start: 4, way: 4, shape: 4, tint: 3 }))
    shape.setAttribute(name, new InstancedBufferAttribute(new Float32Array(beams.length * size), size));
  beams.forEach(({ piece, at, to, shape: long, rgb, strength }, i) => {
    const [from, way] = [new Vector3(...three(at)), new Vector3(...three(to))];
    put(shape, 'start', i, [...from.toArray(), indexOf(piece)]);
    put(shape, 'way', i, [...way.sub(from).normalize().toArray(), strength]);
    put(shape, 'shape', i, [...long, 0]);
    put(shape, 'tint', i, rgb);
  });
  return shape;
}

export class Town {
  readonly #renderer: WebGLRenderer;
  readonly #layout: Layout;
  readonly #way: LightWay;
  readonly #scene = new Scene();
  readonly #mirrored = new Scene();
  readonly #planned = new Scene();
  readonly #flat = new Camera();
  readonly #plan = new WebGLRenderTarget(...PLAN.pixels, { type: HalfFloatType, depthBuffer: false });
  readonly #mirror = new WebGLRenderTarget(8, 8, {
    type: HalfFloatType,
    generateMipmaps: true,
    minFilter: LinearMipmapLinearFilter,
    magFilter: LinearFilter,
  });
  readonly #matrices = [...PIECES, 'the town'].map(() => new Matrix4());
  readonly #burns = { value: HOUSES.map(() => 0) };
  readonly #seconds = { value: 0 };
  readonly #dimmed = { value: 1 };
  readonly #screen = { value: new Vector2() };
  readonly #plate = { value: new Vector2(1, 1) };
  readonly #crash = { value: new Vector3() };
  readonly #marks = { value: new Vector2(-1, -1) };
  readonly #seaShift = { value: 0 };
  readonly #pools: InstancedBufferGeometry;
  readonly #sparks: Mesh<InstancedBufferGeometry>;
  readonly #lamps: readonly Lamp[];
  readonly #lampAt: Vector4[];
  readonly #lampTo: Vector4[];
  readonly #boxes: Vector4[];

  constructor(layout: Layout, assets: Assets, renderer: WebGLRenderer, way: LightWay) {
    this.#layout = layout;
    this.#renderer = renderer;
    this.#way = way;
    const { pictures, houses } = assets;
    const { field } = night;
    const rect = (x: readonly number[], y: readonly number[]): Vector4 => {
      const [x0 = 0, x1 = 0] = x;
      const [y0 = 0, y1 = 0] = y;
      return new Vector4(x0, y0, x1 - x0, y1 - y0);
    };
    this.#lamps = fewLamps(night.lamps as unknown as Lamp[]);
    this.#lampAt = this.#lamps.map(() => new Vector4());
    this.#lampTo = this.#lamps.map(() => new Vector4());
    const boxed = [layout.movers.tram, layout.movers.flour];
    this.#boxes = boxed.map(() => new Vector4());

    const everywhere = {
      screen: this.#screen,
      plate: this.#plate,
      dimmed: this.#dimmed,
      crash: this.#crash,
      burns: this.#burns,
      pieces: { value: this.#matrices },
      plan: { value: this.#plan.texture },
      field: { value: rect(PLAN.x, PLAN.y) },
      lampAt: { value: this.#lampAt },
      lampTo: { value: this.#lampTo },
      lampRgb: {
        value: this.#lamps.map(({ rgb, watts }) => new Vector3(...rgb).multiplyScalar(watts * WATT)),
      },
      boxes: { value: this.#boxes },
      boxSizes: { value: boxed.map(({ size }) => new Vector2(size[0] / 2, size[1] / 2)) },
    };
    const defines = way === 'plan' ? { PLAN: '' } : { LAMPS: this.#lamps.length, BOXES: this.#boxes.length };

    const ground = new ShaderMaterial({
      vertexShader: shaders.STILL_VERTEX,
      fragmentShader: shaders.STILL_FRAGMENT,
      defines,
      uniforms: {
        ...everywhere,
        still: { value: pictures.still },
        paint: { value: pictures.paint },
        wet: { value: pictures.wet },
        sea: { value: pictures.sea },
        veil: { value: pictures.veil },
        houseLight: { value: HOUSES.map((house) => houses[house]) },
        houseRect: { value: HOUSES.map((house) => new Vector4(...night.houses[house])) },
        mirror: { value: this.#mirror.texture },
        ripple: { value: assets.ripple },
        seconds: this.#seconds,
        seaShift: this.#seaShift,
      },
    });
    const water = new Mesh(new PlaneGeometry(400, 400).rotateX(-Math.PI / 2), ground);
    water.position.y = SEA;
    assets.still.material = ground;
    this.#scene.add(water, assets.still);

    const solid = (mirrored: boolean): ShaderMaterial =>
      new ShaderMaterial({
        vertexShader: shaders.PIECE_VERTEX,
        fragmentShader: shaders.PIECE_FRAGMENT,
        defines: { ...defines, OTHERS: way === 'plan' ? '0.6' : '0.3', ...(mirrored && { MIRRORED: '' }) },
        side: mirrored ? BackSide : FrontSide,
        uniforms: {
          ...everywhere,
          flip: { value: mirrored ? -1 : 1 },
          lamplight: { value: pictures.field },
          houseField: { value: pictures.fieldHouses },
          around: { value: pictures.round },
          lampField: { value: rect(field.x, field.y) },
        },
      });
    const upsideDown = new Mesh(assets.pieces.geometry, solid(true));
    upsideDown.matrix.copy(assets.pieces.matrixWorld);
    upsideDown.matrixAutoUpdate = false;
    assets.pieces.material = solid(false);
    this.#mirrored.add(upsideDown);

    const light = (shape: InstancedBufferGeometry, vertexShader: string, fragmentShader: string) =>
      new Mesh(
        shape,
        new ShaderMaterial({ vertexShader, fragmentShader, uniforms: everywhere, side: DoubleSide, ...glow }),
      );
    this.#sparks = light(
      quad(crashOf([0, 0], 0).glows.length, { centre: 4, tint: 4, shape: 4 }),
      shaders.HALO_VERTEX,
      shaders.HALO_FRAGMENT,
    );
    const dial = new Mesh(
      new PlaneGeometry(2.4, 2.4),
      new ShaderMaterial({
        vertexShader: shaders.DIAL_VERTEX,
        fragmentShader: shaders.DIAL_FRAGMENT,
        uniforms: {
          ...everywhere,
          still: { value: pictures.still },
          seconds: this.#seconds,
          marks: this.#marks,
        },
        transparent: true,
        depthWrite: false,
      }),
    );
    const [right, up] = [inScene(DIAL.right), inScene(DIAL.up)];
    dial.matrix.makeBasis(right, up, right.clone().cross(up).normalize()).setPosition(inScene(DIAL.middle));
    dial.matrixAutoUpdate = false;
    this.#scene.add(
      assets.pieces,
      dial,
      light(beamsOf(), shaders.BEAM_VERTEX, shaders.BEAM_FRAGMENT),
      light(halosOf(), shaders.HALO_VERTEX, shaders.HALO_FRAGMENT),
      this.#sparks,
    );

    this.#pools = quad(POOLS.length, { corner: 2, sides: 4, tile: 4 });
    this.#planned.add(
      new Mesh(
        this.#pools,
        new ShaderMaterial({
          vertexShader: shaders.POOL_VERTEX,
          fragmentShader: shaders.POOL_FRAGMENT,
          uniforms: { ...everywhere, pools: { value: pictures.pools } },
          depthTest: false,
          depthWrite: false,
          side: DoubleSide,
          blending: CustomBlending,
          blendSrc: OneFactor,
          blendDst: OneFactor,
          blendSrcAlpha: ZeroFactor,
          blendDstAlpha: SrcAlphaFactor,
        }),
      ),
    );
    for (const scene of [this.#scene, this.#mirrored, this.#planned])
      scene.traverse((thing) => {
        thing.frustumCulled = false;
      });
  }

  fit(view: View, plate: readonly [number, number]): void {
    const size = this.#renderer.getDrawingBufferSize(this.#screen.value);
    this.#mirror.setSize(Math.ceil(size.x / 2), Math.ceil(size.y / 2));
    this.#plate.value.set(...plate);
    const [, over] = project(view, [0, 0, 0]);
    const [, under] = project(view, [0, 0, 2 * SEA]);
    this.#seaShift.value = (under - over) / view.screen[1];
  }

  show({ moment, seconds, marks, served, end, calm }: Shown): void {
    const places = placesOf(this.#layout, moment);
    PIECES.forEach((piece, i) => {
      const matrix = this.#matrices[i] as Matrix4;
      if (piece === 'hand') handMatrix(DIAL, seconds, matrix);
      else matrixOf(places[piece], matrix);
    });
    this.#seconds.value = seconds;
    this.#marks.value.set(marks.crash ?? -1, marks.screw ?? -1);
    const burns = burning({ served, end, calm });
    this.#burns.value = HOUSES.map((house) => burns[house]);
    this.#accident(end?.crash?.at, end?.age ?? 0, calm);
    if (this.#way === 'plan') this.#layPools(places);
    else this.#moveLamps();
  }

  draw(camera: PerspectiveCamera): void {
    const renderer = this.#renderer;
    if (this.#way === 'plan') {
      renderer.setRenderTarget(this.#plan);
      renderer.setClearColor(0x000000, 1);
      renderer.render(this.#planned, this.#flat);
    }
    renderer.setRenderTarget(this.#mirror);
    renderer.setClearColor(0x000000, 0);
    renderer.render(this.#mirrored, camera);
    renderer.setRenderTarget(null);
    renderer.render(this.#scene, camera);
  }

  #layPools(
    places: Readonly<Record<Piece, { readonly at: Point; faces: number; lift: number; roll: number }>>,
  ): void {
    POOLS.forEach((name, i) => {
      const place = places[name];
      const { corner, along, across } = onGround(place, night.pools[name] as unknown as Pool);
      put(this.#pools, 'corner', i, corner);
      put(this.#pools, 'sides', i, [...along, ...across]);
      const near = name === 'crate' ? Math.exp(-Math.max(place.at[2], 0) * 2.2) : 1;
      put(this.#pools, 'tile', i, [i % 3, i < 3 ? 1 : 0, near, near]);
    });
  }

  #moveLamps(): void {
    this.#lamps.forEach(({ piece, at, to, angle = 0, blend = 0 }, i) => {
      const matrix = this.#matrices[indexOf(piece)] as Matrix4;
      const place = inScene(at).applyMatrix4(matrix);
      const way = to ? inScene(to).transformDirection(matrix) : new Vector3();
      const outer = Math.cos((angle / 2) * RAD);
      this.#lampAt[i]?.set(place.x, place.y, place.z, outer + (1 - outer) * blend);
      this.#lampTo[i]?.set(way.x, way.y, way.z, to ? outer : 2);
    });
    (['tram', 'flour'] as const).forEach((mover, i) => {
      const [c = 1, , s = 0, , , , , , , , , , x = 0, , z = 0] = (this.#matrices[indexOf(mover)] as Matrix4)
        .elements;
      this.#boxes[i]?.set(x, -z, c, -s);
    });
  }

  #accident(at: readonly [number, number] | undefined, age: number, calm: boolean): void {
    this.#sparks.visible = !!at;
    if (!at) {
      this.#crash.value.set(0, 0, 0);
      return;
    }
    const { flash, glows } = crashOf(at, calm ? 1.5 : age);
    this.#crash.value.set(at[0], at[1], flash);
    glows.forEach(({ place, size, turn, streak, rgb, strength }, i) => {
      put(this.#sparks.geometry, 'centre', i, [...three(place), PIECES.length]);
      put(this.#sparks.geometry, 'tint', i, [...rgb, strength]);
      put(this.#sparks.geometry, 'shape', i, [...size, turn, streak ? 1 : 0]);
    });
  }
}
