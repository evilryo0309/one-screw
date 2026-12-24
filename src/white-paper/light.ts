import {
  type BufferGeometry,
  Color,
  type DataTexture,
  DepthTexture,
  DoubleSide,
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
  UnsignedByteType,
  UnsignedIntType,
  Vector2,
  Vector3,
  Vector4,
  type WebGLRenderer,
  WebGLRenderTarget,
} from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { COLOURS, CUT, cutOf, PAPERS, type Paper } from './papers.ts';
import { BLUR, GLOW, PAPER, SCREEN, SUN_SEES, VERTEX } from './shaders.ts';
import { lightMap, pageMap, sunReach } from './shadow-map.ts';

/** The two ways to look at the town from the sun. ?shadow= names one. */
export type ShadowWay = 'page' | 'turning';

const SUN: readonly [number, number, number] = [1.42, 1.33, 1.17];
const SKY: readonly [number, number, number] = [0.365, 0.375, 0.4];
/** The page was folded into panels of A4: panel width and first fold, across and along. */
const CREASES = [4.2, 0.35, 5.94, 0.3] as const;
/** How far the map on the page goes beyond the screen, to catch the shadows of what stands outside it. */
const BEYOND = [1.5, 1.25] as const;
/** What the turning map has to hold: the page as far as anything stands on it. */
const TOWN = [-9.5, 9.5, -6.5, 6.5] as const;
/** Pixels of the screen for each pixel of the light that paper throws on paper. */
const COARSE = 6;

export interface PieceLooks {
  readonly round?: boolean;
  readonly tears?: boolean;
  readonly inside?: Vector4;
}

/** One shape with its three pictures: what the sun sees, the light it throws, and the paper itself. */
export class PaperMesh {
  readonly mesh: Mesh;
  readonly passes: Readonly<Record<'sun' | 'glow' | 'paper', ShaderMaterial>>;
  readonly #palette: Vector3[];

  constructor(geometry: BufferGeometry, light: Light, { round, tears, inside }: PieceLooks) {
    this.#palette = Array.from({ length: CUT * 2 }, () => new Vector3());
    const defines = {
      ...(round && { ROUND: '' }),
      ...(tears && { TEARS: '' }),
      ...(inside && { INSIDE: '' }),
    };
    const uniforms = {
      ...light.uniforms,
      palette: { value: this.#palette },
      ...(inside && { inside: { value: inside } }),
    };
    const pass = (fragmentShader: string, more = {}, alphaToCoverage = false) =>
      new ShaderMaterial({
        uniforms,
        vertexShader: VERTEX,
        fragmentShader,
        defines: { ...defines, ...more },
        side: DoubleSide,
        blending: NoBlending,
        alphaToCoverage,
      });
    this.passes = {
      sun: pass(SUN_SEES, { SEEN_BY_SUN: '' }),
      glow: pass(GLOW),
      paper: pass(PAPER, {}, tears),
    };
    this.mesh = new Mesh(geometry, this.passes.paper);
    this.mesh.matrixAutoUpdate = false;
    this.mesh.frustumCulled = false;
    this.cutFrom('cream');
  }

  /** Cream is the card of what moves. Here it becomes the card that this piece is cut from now. */
  cutFrom(paper: Paper, holes = true): void {
    for (const [i, name] of PAPERS.entries()) {
      const own = name === 'cream' ? paper : name === 'dark' && !holes ? paper : name;
      this.#palette[i]?.set(...COLOURS[own]);
      this.#palette[i + CUT]?.set(...cutOf(own));
    }
  }
}

/** All that lights the paper: the sun with its shadows, the sky, and the paper around. */
export class Light {
  readonly scene = new Scene();
  readonly #renderer: WebGLRenderer;
  readonly #way: ShadowWay;
  readonly #pieces: PaperMesh[] = [];
  readonly #quad = new FullScreenQuad();
  readonly #blur = new ShaderMaterial({
    uniforms: { picture: { value: null }, way: { value: new Vector2() } },
    vertexShader: SCREEN,
    fragmentShader: BLUR,
    blending: NoBlending,
    depthTest: false,
    depthWrite: false,
  });
  readonly #shadow: WebGLRenderTarget;
  readonly #glow: readonly WebGLRenderTarget[];
  readonly uniforms: Record<string, IUniform>;

  constructor(renderer: WebGLRenderer, tooth: DataTexture, way: ShadowWay) {
    this.#renderer = renderer;
    this.#way = way;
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
    const value = <T>(v: T): IUniform<T> => ({ value: v });
    this.uniforms = {
      shadowMatrix: value(new Matrix4()),
      shadowAlong: value(new Vector3()),
      shadowAcross: value(new Vector3()),
      shadowRise: value(0),
      shadowTexels: value(new Vector2()),
      shadowDepth: value(depth),
      shadowHeight: value(this.#shadow.texture),
      toSun: value(new Vector3()),
      sunReach: value(new Vector2()),
      sunLight: value(new Vector3(...SUN)),
      skyLight: value(new Vector3(...SKY)),
      near: value(this.#glow[1]?.texture),
      wide: value(this.#glow[3]?.texture),
      tooth: value(tooth),
      screen: value(new Vector2()),
      creases: value(new Vector4(...CREASES)),
      eye: value(new Vector3()),
      tearMask: value(null),
      tear: value(new Vector4()),
      tearReach: value(1),
    };
  }

  add(geometry: BufferGeometry, looks: PieceLooks = {}): PaperMesh {
    const piece = new PaperMesh(geometry, this, looks);
    this.#pieces.push(piece);
    this.scene.add(piece.mesh);
    return piece;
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
    this.uniforms.shadowTexels?.value.set(this.#shadow.width, this.#shadow.height);
    this.uniforms.screen?.value.copy(size);
    const shrink = COARSE * this.#renderer.getPixelRatio();
    for (const target of this.#glow) target.setSize(Math.ceil(size.x / shrink), Math.ceil(size.y / shrink));
  }

  draw(camera: PerspectiveCamera, sun: Vector3): void {
    const { uniforms: u } = this;
    camera.updateMatrixWorld();
    const onScreen = new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    const map = this.#way === 'page' ? pageMap(onScreen, sun, BEYOND) : lightMap(sun, TOWN);
    u.shadowMatrix?.value.copy(map.matrix);
    u.shadowAlong?.value.copy(map.along);
    u.shadowAcross?.value.copy(map.across);
    u.toSun?.value.copy(sun);
    u.sunReach?.value.set(...sunReach(sun));
    u.eye?.value.copy(camera.position);
    if (u.shadowRise) u.shadowRise.value = map.rise;

    this.#pass('sun', this.#shadow, camera, new Color(0, 0, 0));
    this.#pass('glow', this.#glow[0] ?? null, camera, new Color(0.5, 0.5, 0.5));
    this.#soften(0, 1, 1);
    this.#soften(1, 3, 2.6);
    this.#pass('paper', null, camera, new Color(1, 1, 1));
  }

  #pass(
    pass: keyof PaperMesh['passes'],
    to: WebGLRenderTarget | null,
    camera: PerspectiveCamera,
    behind: Color,
  ): void {
    for (const piece of this.#pieces) piece.mesh.material = piece.passes[pass];
    this.#renderer.setRenderTarget(to);
    this.#renderer.setClearColor(behind, 0.15);
    this.#renderer.clear();
    this.#renderer.render(this.scene, camera);
  }

  /** Two blurs, across and down, from one picture through the spare one to another. */
  #soften(from: number, to: number, by: number): void {
    const [source, spare, target] = [this.#glow[from], this.#glow[2], this.#glow[to]];
    if (!source || !spare || !target) return;
    this.#quad.material = this.#blur;
    for (const [read, write, x, y] of [
      [source, spare, by / source.width, 0],
      [spare, target, 0, by / source.height],
    ] as const) {
      if (this.#blur.uniforms.picture) this.#blur.uniforms.picture.value = read.texture;
      this.#blur.uniforms.way?.value.set(x, y);
      this.#renderer.setRenderTarget(write);
      this.#quad.render(this.#renderer);
    }
  }
}
