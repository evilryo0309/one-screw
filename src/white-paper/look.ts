import { LinearSRGBColorSpace, NoToneMapping, PerspectiveCamera, Vector3, WebGLRenderer } from 'three';
import type { Layout } from '../../town/layout.ts';
import type { Moment } from '../../town/moment.ts';
import type { Look } from '../play/look.ts';
import { loadShapes, toothOfCard } from './assets.ts';
import { type Frame, frameFor, onDial, spotsIn } from './framing.ts';
import { Light } from './light.ts';
import { PaperTown, THINGS } from './scene.ts';
import { sunlight, towardSun } from './sun.ts';

/** More pixels than this cost a phone more than the eye gets. */
const SHARPEST = 2;

/** The town as a pop-up plan of white card, with one sun. The sun is the clock. */
export async function openLook(canvas: HTMLCanvasElement, layout: Layout): Promise<Look> {
  // the torn edge writes its cover into alpha, and with an alpha channel the page behind would shine through
  const context = canvas.getContext('webgl2', {
    alpha: false,
    antialias: true,
    powerPreference: 'high-performance',
  });
  if (!context) throw new Error('this browser has no WebGL 2');
  const renderer = new WebGLRenderer({ canvas, context });
  // the paper's own shader makes screen colours, so three.js must leave them alone
  renderer.outputColorSpace = LinearSRGBColorSpace;
  renderer.toneMapping = NoToneMapping;
  renderer.autoClear = false;
  const way = new URLSearchParams(location.search).get('shadow') === 'turning' ? 'turning' : 'page';
  const light = new Light(renderer, toothOfCard(), way, THINGS.length);
  const town = new PaperTown(layout, light, await loadShapes());
  const camera = new PerspectiveCamera(8, 1, 10, 400);
  camera.up.set(0, 0, 1);
  let frame: Frame;
  let moment: Moment;

  const fit = (width: number, height: number): void => {
    frame = frameFor(layout, width, height);
    const { view } = frame;
    renderer.setPixelRatio(Math.min(devicePixelRatio, SHARPEST));
    renderer.setSize(width, height, false);
    camera.fov = view.fov;
    camera.aspect = width / height;
    camera.position.set(...view.at);
    camera.lookAt(...view.lookAt);
    camera.updateProjectionMatrix();
    light.resize();
  };
  fit(canvas.clientWidth, canvas.clientHeight);
  await light.warmUp(camera, new Vector3(0, 0, 1));

  return {
    ink: 'dark',
    fit,
    draw(shown) {
      moment = shown.moment;
      town.show(shown, frame);
      light.draw(camera, towardSun(frame.fan.plan, shown.seconds), sunlight(shown.seconds));
    },
    rest: () => true,
    places: () => spotsIn(layout, frame, moment),
    onDial: (x, y) => onDial(frame, x, y),
  };
}
