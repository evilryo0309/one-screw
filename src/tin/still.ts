import {
  AddEquation,
  CustomBlending,
  FloatType,
  HalfFloatType,
  LinearFilter,
  LinearSRGBColorSpace,
  Matrix4,
  NearestFilter,
  NoBlending,
  OneFactor,
  type PerspectiveCamera,
  ShaderMaterial,
  type WebGLRenderer,
  WebGLRenderTarget,
  ZeroFactor,
} from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import type { TownScene } from './scene.ts';
import { spread } from './spread.ts';

/** A resting town is drawn this many times over, each time from a slightly different place on the lens and the sun. */
const PICTURES = 72;
const LENS = 0.09;
const SUN = 0.9;

const VERTEX = /* glsl */ `
varying vec2 vUv;
void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

/** Sharpens a town that stands still, by adding up many slightly different pictures of it. */
export class Still {
  #taken = 0;
  readonly #one: WebGLRenderTarget;
  readonly #sum: WebGLRenderTarget;
  readonly #quad = new FullScreenQuad();
  readonly #add = new ShaderMaterial({
    uniforms: { picture: { value: null }, share: { value: 1 } },
    vertexShader: VERTEX,
    fragmentShader: /* glsl */ `
      uniform sampler2D picture; varying vec2 vUv;
      #include <tonemapping_pars_fragment>
      void main() { gl_FragColor = vec4(NeutralToneMapping(texture2D(picture, vUv).rgb), 1.0); }`,
    blending: CustomBlending,
    blendEquation: AddEquation,
    blendSrc: OneFactor,
    blendDst: OneFactor,
    blendSrcAlpha: OneFactor,
    blendDstAlpha: OneFactor,
    depthTest: false,
    depthWrite: false,
  });
  readonly #show = new ShaderMaterial({
    uniforms: { sum: { value: null } },
    vertexShader: VERTEX,
    fragmentShader: /* glsl */ `
      uniform sampler2D sum; varying vec2 vUv;
      void main() {
        vec4 all = texture2D(sum, vUv);
        gl_FragColor = linearToOutputTexel(vec4(all.rgb / all.a, 1.0));
      }`,
    blending: NoBlending,
    depthTest: false,
    depthWrite: false,
  });

  readonly renderer: WebGLRenderer;
  constructor(renderer: WebGLRenderer) {
    this.renderer = renderer;
    this.#one = new WebGLRenderTarget(1, 1, { type: HalfFloatType, samples: 4, magFilter: LinearFilter });
    this.#sum = new WebGLRenderTarget(1, 1, {
      type: FloatType,
      depthBuffer: false,
      minFilter: NearestFilter,
      magFilter: NearestFilter,
      colorSpace: LinearSRGBColorSpace,
    });
  }

  get done(): boolean {
    return this.#taken >= PICTURES;
  }

  restart(): void {
    this.#taken = 0;
  }

  /** Runs some work as if it drew one of the many pictures. */
  async within(work: () => Promise<unknown>): Promise<void> {
    this.renderer.setRenderTarget(this.#one);
    await work();
    this.renderer.setRenderTarget(null);
  }

  resize(width: number, height: number): void {
    this.#one.setSize(width, height);
    this.#sum.setSize(width, height);
    this.restart();
  }

  /** Adds a few pictures and shows the sum so far. */
  refine(town: TownScene, camera: PerspectiveCamera, focus: number, count: number): void {
    const { renderer } = this;
    const { width, height } = this.#one;
    for (let i = 0; i < count && !this.done; i++, this.#taken++) {
      const [lens, sun, dot] = [spread(this.#taken, 0), spread(this.#taken, 1), spread(this.#taken, 2)];
      camera.updateProjectionMatrix();
      const [dx, dy] = [lens[0] * LENS, lens[1] * LENS];
      camera.projectionMatrix.multiply(
        new Matrix4().set(1, 0, -dx / focus, -dx, 0, 1, -dy / focus, -dy, 0, 0, 1, 0, 0, 0, 0, 1),
      );
      const [e8 = 0, e9 = 0] = [camera.projectionMatrix.elements[8], camera.projectionMatrix.elements[9]];
      camera.projectionMatrix.elements[8] = e8 + dot[0] / width;
      camera.projectionMatrix.elements[9] = e9 + dot[1] / height;
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
      town.aimSun(sun[0] * SUN, sun[1] * SUN);
      renderer.shadowMap.needsUpdate = true;
      renderer.setRenderTarget(this.#one);
      renderer.render(town.scene, camera);
      this.#add.uniforms.picture = { value: this.#one.texture };
      this.#add.blendDst = this.#add.blendDstAlpha = this.#taken ? OneFactor : ZeroFactor;
      this.#quad.material = this.#add;
      renderer.setRenderTarget(this.#sum);
      renderer.autoClear = false;
      this.#quad.render(renderer);
      renderer.autoClear = true;
    }
    camera.updateProjectionMatrix();
    town.aimSun(0, 0);
    this.#show.uniforms.sum = { value: this.#sum.texture };
    this.#quad.material = this.#show;
    renderer.setRenderTarget(null);
    this.#quad.render(renderer);
  }
}
