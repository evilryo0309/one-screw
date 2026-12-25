import {
  BufferGeometry,
  Camera,
  Color,
  type DataTexture,
  DepthTexture,
  DoubleSide,
  Float32BufferAttribute,
  HalfFloatType,
  type IUniform,
  LessEqualCompare,
  LinearFilter,
  Matrix4,
  Mesh,
  NearestFilter,
  NoBlending,
  type PerspectiveCamera,
  RedFormat,
  Scene,
  ShaderMaterial,
  type Texture,
  UnsignedByteType,
  UnsignedIntType,
  Vector2,
  Vector3,
  Vector4,
  type WebGLRenderer,
  WebGLRenderTarget,
} from 'three';
import { COLOURS, type Colour, CUT, cutOf, PAPERS, type Paper } from './papers.ts';
import { BLUR, EVEN, GLOW, OPEN, PAPER, SCREEN, SHAPE, SUN_SEES, VERTEX } from './shaders.ts';
import { lightMap, pageMap, sunReach } from './shadow-map.ts';

/** The two ways to look at the town from the sun. ?shadow= names one. */
export type ShadowWay = 'page' | 'turning';

const SKY: Colour = [0.385, 0.365, 0.405];
/** The page was folded into panels of A4: panel width and first fold, across and along. */
const CREASES = [4.2, 0.35, 5.94, 0.3] as const;
/** How far the map on the page goes beyond the screen, to catch the shadows of what stands outside it. */
const BEYOND = [1.5, 1.25] as const;
/** What the turning map has to hold: the page as far as anything stands on it. */
const TOWN = [-9.5, 9.5, -6.5, 6.5] as const;
/** Pixels of the screen for each pixel of the light that paper throws on paper. */
const COARSE = 6;
/** The same for the picture of how open each place is. */
const CLOSE = 1.5;

/** The layer of all that only the reader sees. */
const DRAWN = 1;

export interface Kind {
  readonly round?: boolean;
  /** The page itself, which a crash tears. */
  readonly tears?: boolean;
  /** A mark for the player and not a thing in the town, so it throws no shadow. */
  readonly drawn?: boolean;
  /** It stays on the ground that is torn. */
  readonly inside?: boolean;
}
type Passes = Readonly<Record<'sun' | 'glow' | 'shape' | 'paper', ShaderMaterial>>;

const overScreen = (fragmentShader: string, uniforms: Record<string, IUniform>): ShaderMaterial =>
  new ShaderMaterial({
    uniforms,
    vertexShader: SCREEN,
    fragmentShader,
    blending: NoBlending,
    depthTest: false,
    depthWrite: false,
  });

/** One shape with its pictures: what the sun sees, the light it throws, and the paper itself. */
class Lit {
  readonly mesh: Mesh;
  readonly whole: Passes;
  /** A shader that can leave pixels out is slow, so it is used only while the page is torn. */
  readonly torn: Passes;

  constructor(
    geometry: BufferGeometry,
    uniforms: Record<string, IUniform>,
    things: number,
    { round, tears, inside }: Kind,
  ) {
    const passes = (cut: boolean): Passes => {
      const pass = (fragmentShader: string, more = {}) =>
        new ShaderMaterial({
          uniforms,
          vertexShader: VERTEX,
          fragmentShader,
          defines: {
            THINGS: things,
            ...(round && { ROUND: '' }),
            ...(inside && { INSIDE: '' }),
            ...(cut && { TEARS: '' }),
            ...more,
          },
          side: DoubleSide,
          blending: NoBlending,
          alphaToCoverage: cut,
        });
      return {
        sun: pass(SUN_SEES, { SEEN_BY_SUN: '' }),
        glow: pass(GLOW),
        shape: pass(SHAPE),
        paper: pass(PAPER),
      };
    };
    this.whole = passes(false);
    this.torn = tears ? passes(true) : this.whole;
    this.mesh = new Mesh(geometry, this.whole.paper);
    this.mesh.matrixAutoUpdate = false;
    this.mesh.frustumCulled = false;
  }
}

/** All that lights the paper: the sun with its shadows, the sky, and the paper around. */
export class Light {
  readonly #renderer: WebGLRenderer;
  readonly #way: ShadowWay;
  readonly #scene = new Scene();
  readonly #lit: Lit[] = [];
  /** One triangle that covers the whole screen. */
  readonly #flat = new Mesh(
    new BufferGeometry().setAttribute(
      'position',
      new Float32BufferAttribute([-1, 3, 0, -1, -1, 0, 3, -1, 0], 3),
    ),
  );
  readonly #flatCamera = new Camera();
  readonly #blur = overScreen(BLUR, { picture: { value: null }, way: { value: new Vector2() } });
  readonly #open;
  readonly #even;
  /** What stands where, how open that place is, and the same without the pattern. */
  readonly #shapes: readonly WebGLRenderTarget[];
  readonly #shadow: WebGLRenderTarget;
  readonly #glow: readonly WebGLRenderTarget[];
  /** Where each thing stands. The number of a thing is written into its corners. */
  readonly places: readonly Matrix4[];
  /** The number of the paper that each thing is cut from now. */
  readonly #cards: number[];
  readonly uniforms;

  constructor(renderer: WebGLRenderer, tooth: DataTexture, way: ShadowWay, things: number) {
    this.#renderer = renderer;
    this.#way = way;
    this.places = Array.from({ length: things }, () => new Matrix4());
    this.#cards = this.places.map(() => PAPERS.indexOf('cream'));
    const depth = new DepthTexture(1, 1, UnsignedIntType);
    depth.compareFunction = LessEqualCompare;
    depth.minFilter = depth.magFilter = LinearFilter;
    this.#shadow = new WebGLRenderTarget(1, 1, {
      format: RedFormat,
      type: UnsignedByteType,
      minFilter: NearestFilter,
      magFilter: NearestFilter,
      depthTexture: depth,
    });
    this.#glow = [0, 1, 2, 3].map(
      (i) => new WebGLRenderTarget(1, 1, { type: HalfFloatType, depthBuffer: i === 0 }),
    );
    this.#shapes = [0, 1, 2].map(
      (i) =>
        new WebGLRenderTarget(1, 1, {
          type: HalfFloatType,
          minFilter: NearestFilter,
          magFilter: NearestFilter,
          depthBuffer: i === 0,
        }),
    );
    const palette = (of: (paper: Paper) => Colour) =>
      Array.from({ length: CUT }, (_, i) => new Vector3(...of(PAPERS[i] ?? 'white')));
    const value = <T>(v: T): { value: T } => ({ value: v });
    this.uniforms = {
      places: value(this.places),
      cards: value(this.#cards),
      holes: value(true),
      /** The light of the lamp inside each thing. */
      lamps: value(this.places.map(() => new Vector3())),
      /** The height below which the screw is inside something. */
      sunk: value(-99),
      palette: value([...palette((paper) => COLOURS[paper]), ...palette(cutOf)]),
      shadowMatrix: value(new Matrix4()),
      shadowAlong: value(new Vector3()),
      shadowAcross: value(new Vector3()),
      shadowRise: value(0),
      shadowTexels: value(new Vector2()),
      shadowDepth: value(depth),
      shadowHeight: value(this.#shadow.texture),
      toSun: value(new Vector3()),
      sunReach: value(new Vector2()),
      sunLight: value(new Vector3(1, 1, 1)),
      skyLight: value(new Vector3(...SKY)),
      near: value(this.#glow[1]?.texture),
      wide: value(this.#glow[3]?.texture),
      open: value(this.#shapes[2]?.texture),
      tooth: value(tooth),
      screen: value(new Vector2()),
      creases: value(new Vector4(...CREASES)),
      eye: value(new Vector3()),
      tearMask: value<Texture | null>(null),
      /** Where the crash is, how high the page lies there, and how far the tear is open. */
      tear: value(new Vector4()),
      tearReach: value(1),
      /** The ground that tears: west, south, east and north. */
      inside: value(new Vector4()),
    };
    this.#open = overScreen(OPEN, {
      shape: value(this.#shapes[0]?.texture),
      fromScreen: value(new Matrix4()),
      eye: this.uniforms.eye,
      metre: value(new Vector2()),
    });
    this.#even = overScreen(EVEN, { open: value(this.#shapes[1]?.texture) });
  }

  add(geometry: BufferGeometry, kind: Kind = {}): Mesh {
    const lit = new Lit(geometry, this.uniforms, this.places.length, kind);
    this.#lit.push(lit);
    if (kind.drawn) lit.mesh.layers.set(DRAWN);
    this.#scene.add(lit.mesh);
    return lit.mesh;
  }

  cut(thing: number, paper: Paper): void {
    this.#cards[thing] = PAPERS.indexOf(paper);
  }

  /** Builds every shader. To build one in the middle of a game would stop it. */
  async build(camera: PerspectiveCamera): Promise<void> {
    const { value: tear } = this.uniforms.tear;
    const built = [this.#blur, this.#open, this.#even].map((material) => {
      this.#flat.material = material;
      return this.#renderer.compileAsync(this.#flat, camera);
    });
    for (const open of [0, 1]) {
      tear.w = open;
      for (const pass of ['sun', 'glow', 'shape', 'paper'] as const) {
        this.#wear(pass);
        built.push(this.#renderer.compileAsync(this.#scene, camera));
      }
    }
    tear.w = 0;
    await Promise.all(built);
  }

  /** Draws one picture with each shader, because some browsers build the last part of one only then. */
  tryOut(camera: PerspectiveCamera): void {
    const { value: tear } = this.uniforms.tear;
    for (const open of [1, 0]) {
      tear.w = open;
      this.draw(camera, new Vector3(0, 0, 1), [1, 1, 1]);
    }
  }

  #wear(pass: keyof Passes): void {
    const torn = this.uniforms.tear.value.w > 0;
    for (const lit of this.#lit) lit.mesh.material = (torn ? lit.torn : lit.whole)[pass];
  }

  resize(): void {
    const size = this.#renderer.getDrawingBufferSize(new Vector2());
    const pixels = size.x * BEYOND[0] * size.y * BEYOND[1];
    const most = this.#renderer.capabilities.maxTextureSize;
    // both ways get the same number of pixels, so that only the way itself differs
    const [w, h] =
      this.#way === 'page'
        ? [size.x * BEYOND[0], size.y * BEYOND[1]]
        : [Math.sqrt(pixels), Math.sqrt(pixels)];
    this.#shadow.setSize(Math.min(Math.round(w), most), Math.min(Math.round(h), most));
    this.uniforms.shadowTexels.value.set(this.#shadow.width, this.#shadow.height);
    this.uniforms.screen.value.copy(size);
    const shrink = COARSE * this.#renderer.getPixelRatio();
    for (const target of this.#glow) target.setSize(Math.ceil(size.x / shrink), Math.ceil(size.y / shrink));
    const close = CLOSE * this.#renderer.getPixelRatio();
    for (const target of this.#shapes) target.setSize(Math.ceil(size.x / close), Math.ceil(size.y / close));
  }

  draw(camera: PerspectiveCamera, sun: Vector3, colour: Colour): void {
    const { uniforms: u } = this;
    camera.updateMatrixWorld();
    const onScreen = new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    const map = this.#way === 'page' ? pageMap(onScreen, sun, BEYOND) : lightMap(sun, TOWN);
    u.shadowMatrix.value.copy(map.matrix);
    u.shadowAlong.value.copy(map.along);
    u.shadowAcross.value.copy(map.across);
    u.shadowRise.value = map.rise;
    u.toSun.value.copy(sun);
    u.sunReach.value.set(...sunReach(sun));
    u.eye.value.copy(camera.position);
    u.sunLight.value.set(...colour);

    this.#pass('sun', this.#shadow, camera, new Color(0, 0, 0));
    this.#pass('glow', this.#glow[0] ?? null, camera, new Color(0.5, 0.5, 0.5));
    this.#soften(0, 1, 1);
    this.#soften(1, 3, 2.6);
    this.#pass('shape', this.#shapes[0] ?? null, camera, new Color(0, 0, 0));
    this.#open.uniforms.fromScreen?.value.copy(onScreen).invert();
    const high = 0.5 / Math.tan((camera.fov * Math.PI) / 360) / camera.position.length();
    this.#open.uniforms.metre?.value.set(high / camera.aspect, high);
    this.#over(this.#open, this.#shapes[1]);
    this.#over(this.#even, this.#shapes[2]);
    camera.layers.enable(DRAWN);
    this.#pass('paper', null, camera, new Color(1, 1, 1));
    camera.layers.disable(DRAWN);
  }

  #pass(pass: keyof Passes, to: WebGLRenderTarget | null, camera: PerspectiveCamera, behind: Color): void {
    this.#wear(pass);
    this.#renderer.setRenderTarget(to);
    this.#renderer.setClearColor(behind, 0.15);
    this.#renderer.clear();
    this.#renderer.render(this.#scene, camera);
  }

  /** Two blurs, across and down, from one picture through the spare one to another. */
  #soften(from: number, to: number, by: number): void {
    const [source, spare, target] = [this.#glow[from], this.#glow[2], this.#glow[to]];
    if (!source || !spare || !target) return;
    for (const [read, write, x, y] of [
      [source, spare, by / source.width, 0],
      [spare, target, 0, by / source.height],
    ] as const) {
      if (this.#blur.uniforms.picture) this.#blur.uniforms.picture.value = read.texture;
      this.#blur.uniforms.way?.value.set(x, y);
      this.#over(this.#blur, write);
    }
  }

  #over(material: ShaderMaterial, to: WebGLRenderTarget | undefined): void {
    this.#flat.material = material;
    this.#renderer.setRenderTarget(to ?? null);
    this.#renderer.render(this.#flat, this.#flatCamera);
  }
}
