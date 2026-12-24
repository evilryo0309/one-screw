import { PerspectiveCamera, WebGLRenderer } from 'three';
import { spotsOf } from '../../town/holes.ts';
import type { Layout, View } from '../../town/layout.ts';
import type { Moment } from '../../town/moment.ts';
import { project } from '../../town/tap.ts';
import type { Look } from '../play/look.ts';
import type { Point } from '../rules/town.ts';
import night from './assets/night.json' with { type: 'json' };
import { loadAssets } from './assets.ts';
import { dialSpot, onDial } from './clock.ts';
import { frame } from './framing.ts';
import { inScene } from './placing.ts';
import { DIAL, Town } from './scene.ts';

/** The baked pictures hold two pixels for one of the page's, so a sharper canvas would show nothing more. */
const SHARPEST = 2;
const SCREW_REACH = 48;

/** The town as a harbour at night after rain, lit by its own lamps. */
export async function openLook(canvas: HTMLCanvasElement, layout: Layout): Promise<Look> {
  const renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  const way = new URLSearchParams(location.search).get('light') === 'lamps' ? 'lamps' : 'plan';
  const town = new Town(layout, await loadAssets(), renderer, way);
  const camera = new PerspectiveCamera(22, 1, 4, 300);
  const plan = { ...layout.views.phone, ...(night.view as unknown as Omit<View, 'town'>) };
  let view: View = plan;
  let moment: Moment;

  const fit = (width: number, height: number): void => {
    const framed = frame(plan, width, height);
    view = framed.view;
    renderer.setPixelRatio(Math.min(devicePixelRatio, SHARPEST));
    renderer.setSize(width, height, false);
    camera.fov = view.fov;
    camera.aspect = width / height;
    camera.position.copy(inScene(view.at));
    camera.lookAt(inScene(view.lookAt));
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    town.fit(view, framed.plate);
  };
  fit(canvas.clientWidth, canvas.clientHeight);

  return {
    ink: 'light',
    fit,
    draw(shown) {
      moment = shown.moment;
      town.show(shown);
      town.draw(camera);
    },
    rest: () => true,
    places() {
      const [x, y] = project(view, night.screw as unknown as Point);
      return {
        dial: dialSpot(view, DIAL),
        screw: { x, y, reach: SCREW_REACH },
        parts: spotsOf(layout, view, moment),
      };
    },
    onDial: (x, y) => onDial(view, DIAL, x, y),
  };
}
