import {
  BackSide,
  Camera,
  CustomBlending,
  DoubleSide,
  FrontSide,
  Group,
  HalfFloatType,
  type InstancedBufferGeometry,
  LinearFilter,
  LinearMipmapLinearFilter,
  Matrix4,
  Mesh,
  type Object3D,
  OneFactor,
  type PerspectiveCamera,
  PlaneGeometry,
  Scene,
  ShaderMaterial,
  type ShaderMaterialParameters,
  SrcAlphaFactor,
  type Texture,
  Vector2,
  Vector3,
  Vector4,
  type WebGLRenderer,
  WebGLRenderTarget,
  ZeroFactor,
} from 'three';
import { holesOf } from '../../town/holes.ts';
import type { Layout, Range, View } from '../../town/layout.ts';
import type { Piece, Place } from '../../town/placing.ts';
import { project } from '../../town/tap.ts';
import type { Shown } from '../play/look.ts';
import night from './assets/night.json' with { type: 'json' };
import type { Assets, Seen } from './assets.ts';
import { type Dial, handMatrix } from './clock.ts';
import { crashOf } from './crash.ts';
import { beams, COVERS, halos, LIGHTENS, put, putHalo, squares, standsOff } from './glows.ts';
import { burning, HOUSES, type House } from './houses.ts';
import { piecesOf, placesIn } from './pieces.ts';
import { inScene, matrixOf, onGround, type Pool } from './placing.ts';
import { type Post, screwIn } from './screw.ts';
import * as shaders from './shaders.ts';
import { MOST_SIGNS, signsOf, wayLamps } from './signs.ts';

/** What the page knows of one camera besides its pictures. */
export interface Plan {
  readonly view: View;
  /** How large the baked pictures are, in pixels of the plan's window. */
  readonly plate: readonly [width: number, height: number];
  readonly dial: Dial;
  readonly post: Post;
  /** Where the picture of each house's light lies on the baked picture: left, top, right, bottom, from 0 to 1. */
  readonly houses: Readonly<Record<House, readonly [number, number, number, number]>>;
}

const PIECES = night.pieces as readonly (Piece | 'hand' | 'screw' | 'thread')[];
const FEET = night.feet as readonly string[];
const PLAN = { x: [-9, 8], y: [-6, 6], pixels: [544, 384] } as const;
/** The order in which bake.py lays the pools into their picture, three in a row, the first row on top. */
const POOLS = ['tram', 'flour', 'boat', 'crane', 'arm', 'crate'] as const;
const SEA = -0.35;
const WAY_WIDE = 0.62;
const RING = 1.75;
const HUSHED = { by: 0.55, seconds: 0.25 };

const indexOf = (piece: string): number => PIECES.indexOf(piece as Piece);
const TOWN = PIECES.length;
const rect = (x: Range, y: Range): Vector4 => new Vector4(x[0], y[0], x[1] - x[0], y[1] - y[0]);

function halosOfPieces(): InstancedBufferGeometry {
  const shape = halos(night.halos.length);
  night.halos.forEach(({ piece, at, size, rgb, strength }, i) => {
    // the flat deck would cut its halo in two, and every other lamp must stay hidden behind its own part
    const off = piece === 'leaf' ? standsOff(size) : undefined;
    const glow = { place: at, size: [size, size], turn: 0, streak: false, rgb, strength, off } as unknown;
    putHalo(shape, i, indexOf(piece), glow as Parameters<typeof putHalo>[3]);
  });
  return shape;
}

export class Town {
  readonly #renderer: WebGLRenderer;
  readonly #layout: Layout;
  readonly #scene = new Scene();
  readonly #mirrored = new Scene();
  readonly #planned = new Scene();
  readonly #picked = new Scene();
  readonly #flat = new Camera();
  readonly #plan = new WebGLRenderTarget(...PLAN.pixels, { type: HalfFloatType, depthBuffer: false });
  readonly #mirror = new WebGLRenderTarget(8, 8, {
    type: HalfFloatType,
    generateMipmaps: true,
    minFilter: LinearMipmapLinearFilter,
    magFilter: LinearFilter,
  });
  readonly #mask = new WebGLRenderTarget(8, 8, { depthBuffer: false, samples: 4 });
  readonly #matrices = [...PIECES, 'the town'].map(() => new Matrix4());

  /** What the shaders share. Whatever changes with the window or the moment is changed in here. */
  readonly #all = {
    screen: { value: new Vector2() },
    plate: { value: new Vector2(1, 1) },
    pixel: { value: 1 },
    ahead: { value: new Vector2() },
    pieces: { value: this.#matrices },
    plan: { value: this.#plan.texture },
    field: { value: rect(PLAN.x, PLAN.y) },
    burns: { value: HOUSES.map(() => 0) },
    seconds: { value: 0 },
    marks: { value: new Vector2(-1, -1) },
    hush: { value: new Vector3() },
    spark: { value: new Vector4() },
    cold: { value: new Vector4() },
    seaShift: { value: 0 },
    chosen: { value: [...PIECES, 'the town', ...FEET].map(() => 0) },
    chosenMask: { value: this.#mask.texture },
    power: { value: 1 },
    still: { value: null as Texture | null },
    paint: { value: null as Texture | null },
    wet: { value: null as Texture | null },
    sea: { value: null as Texture | null },
    veil: { value: null as Texture | null },
    houseLight: { value: [] as Texture[] },
    houseRect: { value: HOUSES.map(() => new Vector4()) },
  };
  readonly #pools = squares(POOLS.length, { corner: 2, sides: 4, tile: 4 });
  readonly #signs = squares(MOST_SIGNS, { centre: 4, kind: 2 });
  readonly #dial: Mesh;
  readonly #sparks: Mesh<InstancedBufferGeometry>;
  readonly #coldGlow: Mesh<InstancedBufferGeometry>;
  readonly #ring = new Group();
  readonly #edge: Mesh;
  readonly #ways: Readonly<Record<'quay' | 'west', Group>>;
  #view!: View;
  #seenFrom!: Plan;

  constructor(layout: Layout, assets: Assets, renderer: WebGLRenderer) {
    this.#layout = layout;
    this.#renderer = renderer;
    const { pictures, ripple } = assets;
    const made = (
      vertexShader: string,
      fragmentShader: string,
      { uniforms = {}, ...how }: ShaderMaterialParameters = {},
    ): ShaderMaterial =>
      new ShaderMaterial({ vertexShader, fragmentShader, uniforms: { ...this.#all, ...uniforms }, ...how });

    const ground = made(shaders.STILL_VERTEX, shaders.STILL_FRAGMENT, {
      uniforms: { mirror: { value: this.#mirror.texture }, ripple: { value: ripple } },
    });
    const water = new Mesh(new PlaneGeometry(400, 400).rotateX(-Math.PI / 2), ground);
    water.position.y = SEA;
    assets.still.material = ground;

    const solid = (mirrored: boolean): ShaderMaterial =>
      made(shaders.PIECE_VERTEX, shaders.PIECE_FRAGMENT, {
        defines: mirrored ? { MIRRORED: '' } : {},
        side: mirrored ? BackSide : FrontSide,
        uniforms: {
          flip: { value: mirrored ? -1 : 1 },
          lamplight: { value: pictures.field },
          houseField: { value: pictures['field-houses'] },
          around: { value: pictures.round },
          lampField: { value: rect(night.field.x as unknown as Range, night.field.y as unknown as Range) },
        },
      });
    const again = ({ geometry, matrixWorld }: Mesh, material: ShaderMaterial): Mesh => {
      const mesh = new Mesh(geometry, material);
      mesh.matrix.copy(matrixWorld);
      mesh.matrixAutoUpdate = false;
      return mesh;
    };
    assets.pieces.material = solid(false);
    this.#mirrored.add(again(assets.pieces, solid(true)));

    const chosen = made(shaders.CHOSEN_VERTEX, shaders.CHOSEN_FRAGMENT, {
      side: DoubleSide,
      depthTest: false,
    });
    this.#picked.add(again(assets.pieces, chosen), again(assets.feet, chosen));

    const lightens = (shape: InstancedBufferGeometry, vertex: string, fragment: string) =>
      new Mesh(shape, made(vertex, fragment, { side: DoubleSide, ...LIGHTENS }));
    const glow = (shape: InstancedBufferGeometry) =>
      lightens(shape, shaders.HALO_VERTEX, shaders.HALO_FRAGMENT);
    this.#sparks = glow(halos(crashOf([0, 0], 0).glows.length));
    this.#coldGlow = glow(halos(1));

    this.#dial = new Mesh(
      new PlaneGeometry(2.4, 2.4),
      made(shaders.DIAL_VERTEX, shaders.DIAL_FRAGMENT, { transparent: true, depthWrite: false }),
    );
    this.#dial.matrixAutoUpdate = false;

    const arrow = made(shaders.FLOOR_VERTEX, shaders.WAY_FRAGMENT, LIGHTENS);
    const square = new PlaneGeometry(WAY_WIDE, WAY_WIDE).rotateX(-Math.PI / 2);
    const wayOf = (way: 'quay' | 'west'): Group => {
      const lamps = wayLamps(layout, way).map(({ at: [x, y], faces }) => {
        const lamp = new Mesh(square, arrow);
        lamp.position.copy(inScene([x, y, 0.03]));
        lamp.rotation.y = (faces * Math.PI) / 180;
        return lamp;
      });
      return new Group().add(...lamps);
    };
    this.#ways = { quay: wayOf('quay'), west: wayOf('west') };

    // behind a cart the ring only glimmers, so that it never hides what hit what
    const floor = new PlaneGeometry(2 * RING, 2 * RING).rotateX(-Math.PI / 2);
    for (const [power, depthTest] of [
      [0.85, true],
      [0.22, false],
    ] as const)
      this.#ring.add(
        new Mesh(
          floor,
          made(shaders.FLOOR_VERTEX, shaders.RING_FRAGMENT, {
            ...COVERS,
            depthTest,
            uniforms: { power: { value: power } },
          }),
        ),
      );

    const over = { transparent: true, depthTest: false, depthWrite: false } as const;
    this.#edge = new Mesh(
      new PlaneGeometry(2, 2),
      made(shaders.FLAT_VERTEX, shaders.EDGE_FRAGMENT, { ...LIGHTENS, depthTest: false }),
    );
    const signs = new Mesh(this.#signs, made(shaders.SIGN_VERTEX, shaders.SIGN_FRAGMENT, over));
    const cones = beams(night.beams, indexOf);

    const inOrder: Object3D[] = [
      water,
      assets.still,
      assets.pieces,
      this.#dial,
      this.#ways.quay,
      this.#ways.west,
      this.#ring,
      lightens(cones, shaders.BEAM_VERTEX, shaders.BEAM_FRAGMENT),
      glow(halosOfPieces()),
      this.#sparks,
      this.#edge,
      signs,
      this.#coldGlow,
    ];
    inOrder.forEach((thing, i) => {
      thing.traverse((each) => {
        each.renderOrder = i;
      });
    });
    this.#scene.add(...inOrder);

    this.#planned.add(
      new Mesh(
        this.#pools,
        made(shaders.POOL_VERTEX, shaders.POOL_FRAGMENT, {
          uniforms: { pools: { value: pictures.pools } },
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
    for (const scene of [this.#scene, this.#mirrored, this.#planned, this.#picked])
      scene.traverse((thing) => {
        thing.frustumCulled = false;
      });
  }

  /** Puts the town in front of another camera. */
  stand(plan: Plan, seen: Seen): void {
    this.#seenFrom = plan;
    const { still, paint, wet, sea, veil, dial } = { ...seen, dial: plan.dial };
    const all = this.#all;
    all.still.value = still;
    all.paint.value = paint;
    all.wet.value = wet;
    all.sea.value = sea;
    all.veil.value = veil;
    all.houseLight.value = HOUSES.map((house) => seen[house === 'harbour light' ? 'harbour-light' : house]);
    HOUSES.forEach((house, i) => {
      all.houseRect.value[i]?.set(...plan.houses[house]);
    });
    const { at, lookAt } = plan.view;
    all.ahead.value.set(lookAt[0] - at[0], at[1] - lookAt[1]).normalize();
    const [right, up] = [inScene(dial.right), inScene(dial.up)];
    const out = right.clone().cross(up).normalize();
    this.#dial.matrix.makeBasis(right, up, out).setPosition(inScene(dial.middle));
  }

  fit(view: View, plate: readonly [number, number]): void {
    this.#view = view;
    const all = this.#all;
    const size = this.#renderer.getDrawingBufferSize(all.screen.value);
    const [halfWide, halfHigh] = [Math.ceil(size.x / 2), Math.ceil(size.y / 2)];
    this.#mirror.setSize(halfWide, halfHigh);
    this.#mask.setSize(halfWide, halfHigh);
    all.plate.value.set(...plate);
    all.pixel.value = (size.y / view.screen[1]) * Math.max(view.screen[1] / this.#seenFrom.view.screen[1], 1);
    const [, over] = project(view, [0, 0, 0]);
    const [, under] = project(view, [0, 0, 2 * SEA]);
    all.seaShift.value = (under - over) / view.screen[1];
  }

  show(shown: Shown): void {
    const { moment, seconds, marks, screw, lit, way, end, calm } = shown;
    const places = placesIn(this.#layout, shown);
    const holes = holesOf(this.#layout, moment);
    const { head, thread } = screwIn(this.#view, this.#seenFrom.post, screw, (part) => holes[part]);
    PIECES.forEach((piece, i) => {
      const matrix = this.#matrices[i] as Matrix4;
      if (piece === 'hand') handMatrix(this.#seenFrom.dial, seconds, matrix);
      else if (piece === 'screw') matrix.copy(head);
      else if (piece === 'thread') matrix.copy(thread);
      else matrixOf(places[piece], matrix);
    });
    const all = this.#all;
    all.seconds.value = seconds;
    all.marks.value.set(marks.crash ?? -1, marks.screw ?? -1);
    const burns = burning(shown);
    all.burns.value = HOUSES.map((house) => burns[house]);
    this.#coldLight(screw, screw.on === 'part' ? holes[screw.part] : undefined);
    this.#choose(shown);
    this.#ways.quay.visible = way === 'quay';
    this.#ways.west.visible = way === 'west';
    this.#edge.visible = lit !== undefined;
    this.#putSigns(shown);
    this.#crash(end?.crash?.at, calm ? 1.5 : (end?.age ?? 0));
    this.#layPools(places);
  }

  draw(camera: PerspectiveCamera): void {
    const renderer = this.#renderer;
    const onto = (target: WebGLRenderTarget | null, scene: Scene, seenBy: Camera, alpha = 0): void => {
      renderer.setRenderTarget(target);
      renderer.setClearColor(0x000000, alpha);
      renderer.render(scene, seenBy);
    };
    onto(this.#plan, this.#planned, this.#flat, 1);
    onto(this.#mirror, this.#mirrored, camera);
    if (this.#edge.visible) onto(this.#mask, this.#picked, camera);
    onto(null, this.#scene, camera, 1);
  }

  /** Draws everything there is, once, so that nothing has to be built in the middle of a game. */
  warm(camera: PerspectiveCamera): void {
    for (const thing of [
      this.#ways.quay,
      this.#ways.west,
      this.#ring,
      this.#sparks,
      this.#coldGlow,
      this.#edge,
    ])
      thing.visible = true;
    this.draw(camera);
  }

  #coldLight(screw: Shown['screw'], hole: readonly [number, number, number] | undefined): void {
    const wide = this.#matrices[indexOf('screw')]?.getMaxScaleOnAxis() ?? 1;
    const size = (screw.on === 'table' ? 1.15 : 1.0) * wide;
    putHalo(this.#coldGlow.geometry, 0, indexOf('screw'), {
      // behind the steel, so that it stands out dark and bright against its own light
      place: [0, 0, screw.on === 'table' ? -0.7 : 0],
      off: screw.on === 'table' ? 0.12 : -wide,
      size: [size, size],
      turn: 0,
      streak: false,
      rgb: [0.45, 0.7, 1],
      strength: screw.on === 'table' ? 0.08 : 0.7,
    });
    const cold = this.#all.cold.value;
    if (!hole) {
      cold.set(0, 0, 0, 0);
      return;
    }
    // the lamp hangs over the hole, on the eye's side of it
    const at = inScene(hole);
    at.add(inScene(this.#view.at).sub(at).setLength(0.45));
    cold.set(at.x, at.y, at.z, 0.28);
  }

  #choose({ moment, lit }: Shown): void {
    const pieces: readonly string[] = lit ? piecesOf(moment, lit) : [];
    this.#all.chosen.value = [...PIECES, 'the town', ...FEET].map((name, i) =>
      Number(i > TOWN ? name === lit : pieces.includes(name)),
    );
  }

  #putSigns(shown: Shown): void {
    const signs = signsOf(this.#layout, shown);
    this.#signs.instanceCount = signs.length;
    signs.forEach(({ kind, at, size }, i) => {
      put(this.#signs, 'centre', i, [...inScene(at).toArray(), 0]);
      put(this.#signs, 'kind', i, [kind === 'strain' ? 1 : 0, size]);
    });
  }

  #layPools(places: Readonly<Record<Piece, Place>>): void {
    POOLS.forEach((name, i) => {
      const place = places[name];
      const { corner, along, across } = onGround(place, night.pools[name] as unknown as Pool);
      put(this.#pools, 'corner', i, corner);
      put(this.#pools, 'sides', i, [...along, ...across]);
      const near = name === 'crate' ? Math.exp(-Math.max(place.at[2], 0) * 2.2) : 1;
      put(this.#pools, 'tile', i, [i % 3, i < 3 ? 1 : 0, near, near]);
    });
  }

  #crash(at: readonly [number, number] | undefined, age: number): void {
    this.#sparks.visible = this.#ring.visible = !!at;
    const { hush, spark } = this.#all;
    if (!at) {
      hush.value.set(0, 0, 0);
      spark.value.set(0, 0, 0, 0);
      return;
    }
    const { flash, glows } = crashOf(at, age);
    spark.value.copy(new Vector4(...inScene([...at, 0.75]).toArray(), flash));
    hush.value.set(...at, HUSHED.by * Math.min(age / HUSHED.seconds, 1));
    this.#ring.position.copy(inScene([...at, 0.04]));
    glows.forEach((glow, i) => {
      putHalo(this.#sparks.geometry, i, TOWN, glow);
    });
  }
}
