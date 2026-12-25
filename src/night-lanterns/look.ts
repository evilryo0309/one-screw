import { PerspectiveCamera, WebGLRenderer } from 'three';
import { spotsOf } from '../../town/holes.ts';
import type { Layout } from '../../town/layout.ts';
import { project } from '../../town/tap.ts';
import type { Look, Shown } from '../play/look.ts';
import { loadAssets, loadSeen, type Seen } from './assets.ts';
import { dialSpot, onDial } from './clock.ts';
import { type Frame, frame, type ViewName, viewFor } from './framing.ts';
import { inScene } from './placing.ts';
import { planOf } from './plans.ts';
import { Town } from './scene.ts';

/** The baked pictures hold two pixels for one of the page's, so a sharper canvas would show nothing more. */
const SHARPEST = 2;
const SCREW_REACH = 48;

/** The town as a harbour at night after rain, lit by its own lamps. */
export async function openLook(canvas: HTMLCanvasElement, layout: Layout): Promise<Look> {
  const size = (): readonly [number, number] => [canvas.clientWidth, canvas.clientHeight];
  let from: ViewName = viewFor(...size());
  // the files are asked for first, because a slow phone needs long to make a renderer
  const files = Promise.all([loadAssets(), loadSeen(from)]);
  const renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  const camera = new PerspectiveCamera(22, 1, 4, 300);

  const [assets, first] = await files;
  const loaded: Partial<Record<ViewName, Seen>> = { [from]: first };
  const waiting = new Set<ViewName>();
  const town = new Town(layout, assets, renderer);
  let plan = planOf(layout, from);
  let framed: Frame;
  let last: Shown | undefined;
  town.stand(plan, first);

  /** A window of another kind needs other pictures. Until they are there, it shows the old ones. */
  const turnTo = async (name: ViewName): Promise<void> => {
    if (waiting.has(name)) return;
    waiting.add(name);
    loaded[name] = await loadSeen(name).finally(() => waiting.delete(name));
    if (viewFor(...size()) === name) fit(...size());
    if (last) look.draw(last);
  };

  function fit(width: number, height: number): void {
    const name = viewFor(width, height);
    const seen = loaded[name];
    if (!seen) void turnTo(name);
    else if (name !== from) {
      from = name;
      plan = planOf(layout, from);
      town.stand(plan, seen);
    }
    framed = frame(plan.view, plan.plate, width, height);
    const { view, plate } = framed;
    renderer.setPixelRatio(Math.min(devicePixelRatio, SHARPEST));
    renderer.setSize(width, height, false);
    camera.fov = view.fov;
    camera.aspect = width / height;
    camera.position.copy(inScene(view.at));
    camera.lookAt(inScene(view.lookAt));
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    town.fit(view, plate);
  }

  const look: Look = {
    ink: 'light',
    fit,
    draw(shown) {
      last = shown;
      town.show(shown);
      town.draw(camera);
    },
    rest: () => waiting.size === 0,
    places() {
      if (!last) throw new Error('nothing is drawn yet');
      const { view } = framed;
      const [x, y] = project(view, plan.post.at);
      return {
        dial: dialSpot(view, plan.dial),
        screw: { x, y, reach: SCREW_REACH },
        parts: spotsOf(layout, view, last.moment),
      };
    },
    onDial: (x, y) => onDial(framed.view, plan.dial, x, y),
  };
  fit(...size());
  town.warm(camera);
  return look;
}
