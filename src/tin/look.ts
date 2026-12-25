import { NeutralToneMapping, PerspectiveCamera, Vector2, WebGLRenderer } from 'three';
import { spotsOf } from '../../town/holes.ts';
import type { Layout, View } from '../../town/layout.ts';
import type { Moment } from '../../town/moment.ts';
import type { Look } from '../play/look.ts';
import { assetsOf, fetchFiles } from './assets.ts';
import { EXPOSURE } from './colours.ts';
import { frame, inScene } from './framing.ts';
import { buildScene } from './scene.ts';
import { Still } from './still.ts';
import { dialSpot, type Laid, layTable, onDial, screwSpot } from './table.ts';

/** Pictures added to a resting town per frame. */
const PER_FRAME = 2;
const SHARPEST = 2;

/** The town as a printed tin toy on a wooden table. */
export async function openLook(canvas: HTMLCanvasElement, layout: Layout): Promise<Look> {
  // The page already fetches the town, and to make the renderer takes long on a slow phone.
  const files = fetchFiles();
  const renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.toneMapping = NeutralToneMapping;
  renderer.toneMappingExposure = EXPOSURE;
  const town = buildScene(layout, assetsOf(await files, renderer), renderer);
  const camera = new PerspectiveCamera(24, 1, 4, 120);
  const still = new Still(renderer);
  let seen: { readonly view: View; readonly laid: Laid; readonly focus: number };
  let moment: Moment;

  const fit = (width: number, height: number): void => {
    const { plan, view } = frame(layout.views, width, height);
    renderer.setPixelRatio(Math.min(devicePixelRatio, SHARPEST));
    renderer.setSize(width, height, false);
    const size = renderer.getDrawingBufferSize(new Vector2());
    still.resize(size.x, size.y);
    const [at, aim] = [inScene(view.at), inScene(view.lookAt)];
    camera.fov = view.fov;
    camera.aspect = width / height;
    camera.position.copy(at);
    camera.lookAt(aim);
    camera.updateProjectionMatrix();
    seen = { view, laid: layTable(layout, plan, view), focus: at.distanceTo(aim) };
    town.fit(view, seen.laid, Math.max(height / plan.screen[1], 1));
  };
  fit(canvas.clientWidth, canvas.clientHeight);

  const look: Look = {
    ink: 'dark',
    fit,
    draw(shown) {
      moment = shown.moment;
      town.show(shown);
      still.restart();
      renderer.shadowMap.needsUpdate = true;
      renderer.render(town.scene, camera);
    },
    rest() {
      if (!still.done) still.refine(town, camera, seen.focus, PER_FRAME);
      return still.done;
    },
    places: () => ({
      dial: dialSpot(seen.view, seen.laid),
      screw: screwSpot(seen.view, seen.laid),
      parts: spotsOf(layout, seen.view, moment),
    }),
    onDial: (x, y) => onDial(seen.view, seen.laid, x, y),
  };

  // What is first drawn in the middle of a game stops it for half a second, so everything is drawn here once.
  const build = () => renderer.compileAsync(town.scene, camera);
  for (const lit of [false, true]) {
    town.showAll(lit);
    await build();
    await still.within(build);
    renderer.render(town.scene, camera);
    look.rest();
  }
  return look;
}
