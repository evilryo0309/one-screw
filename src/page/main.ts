import {
  NeutralToneMapping,
  PerspectiveCamera,
  Plane,
  Raycaster,
  Vector2,
  Vector3,
  WebGLRenderer,
} from 'three';
import { accidents } from '../../town/accidents.ts';
import { layout } from '../../town/layout.ts';
import { blend, momentOf } from '../../town/moment.ts';
import { play } from '../rules/play.ts';
import { loadAssets } from '../tin/assets.ts';
import { turned } from '../tin/dial.ts';
import { frame } from '../tin/framing.ts';
import { buildScene, inScene } from '../tin/scene.ts';
import { Still } from '../tin/still.ts';

const OPENS_AT = 10.9;
const STEP = 0.1;
/** Pictures added to a resting town per frame. */
const PER_FRAME = 2;

const canvas = document.querySelector('canvas') as HTMLCanvasElement;

async function open(): Promise<void> {
  const accident = accidents.find(({ id }) => id === 'the second lift');
  if (!accident) throw new Error('the second lift is not among the accidents');
  const moments = play(layout, accident).states.map((state) => momentOf(layout, accident, state));
  const { ticksPerSecond } = layout.clock;
  const end = (moments.length - 1) / ticksPerSecond;

  const renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.toneMapping = NeutralToneMapping;
  renderer.toneMappingExposure = 0.285;
  const town = buildScene(layout, await loadAssets(renderer), renderer);
  const camera = new PerspectiveCamera(24, 1, 4, 120);
  const still = new Still(renderer);

  let seconds = OPENS_AT;
  let running = false;
  let held: { pointer: number; angle: number } | undefined;
  let focus = 30;
  let asked = false;
  let moved = true;
  let before = 0;

  const ask = (): void => {
    if (!asked) requestAnimationFrame(draw);
    asked = true;
  };
  const go = (to: number): void => {
    seconds = to;
    moved = true;
    canvas.ariaValueNow = seconds.toFixed(1);
    ask();
  };

  function draw(now: number): void {
    asked = false;
    const passed = Math.min((now - before) / 1000, 0.1);
    before = now;
    if (running) {
      go(Math.min(seconds + passed, end));
      running = seconds < end;
    }
    if (moved) {
      const tick = seconds * ticksPerSecond;
      const [a, b] = [moments[Math.floor(tick)], moments[Math.min(Math.floor(tick) + 1, moments.length - 1)]];
      if (a && b) town.show(blend(a, b, tick % 1), seconds);
      still.restart();
      renderer.shadowMap.needsUpdate = true;
      renderer.render(town.scene, camera);
      moved = false;
      ask();
    } else if (!held && !still.done) {
      still.refine(town, camera, focus, PER_FRAME);
      ask();
    }
    canvas.dataset.rests = String(still.done);
  }

  function fit(): void {
    const [width, height] = [canvas.clientWidth, canvas.clientHeight];
    const { view, fov } = frame(layout.views, width, height);
    renderer.setPixelRatio(Math.min(devicePixelRatio, 3));
    renderer.setSize(width, height, false);
    const size = renderer.getDrawingBufferSize(new Vector2());
    still.resize(size.x, size.y);
    camera.fov = fov;
    camera.aspect = width / height;
    camera.position.copy(inScene(view.at));
    camera.lookAt(inScene(view.lookAt));
    camera.updateProjectionMatrix();
    focus = camera.position.distanceTo(inScene(view.lookAt));
    town.layTable(view, view === layout.views.phone ? 'phone' : 'desktop', end);
    go(seconds);
  }

  const ray = new Raycaster();
  /** Where a finger is, seen from the middle of the dial: its angle, and its distance in dial radii. */
  function onDial({ clientX, clientY }: PointerEvent): { angle: number; far: number } {
    const spot = new Vector2((clientX / canvas.clientWidth) * 2 - 1, 1 - (clientY / canvas.clientHeight) * 2);
    ray.setFromCamera(spot, camera);
    const { at, radius } = town.dial;
    const middle = inScene(at);
    const hit = ray.ray.intersectPlane(
      new Plane(new Vector3(0, 1, 0), -middle.y - 0.27 * radius),
      new Vector3(),
    );
    if (!hit) return { angle: 0, far: Number.POSITIVE_INFINITY };
    const [x, y] = [hit.x - middle.x, middle.z - hit.z];
    return { angle: (Math.atan2(y, x) * 180) / Math.PI, far: Math.hypot(x, y) / radius };
  }

  canvas.addEventListener('pointerdown', (event) => {
    const { angle, far } = onDial(event);
    if (far > 1.3) return;
    running = false;
    held = { pointer: event.pointerId, angle };
    canvas.setPointerCapture(event.pointerId);
    canvas.style.cursor = 'grabbing';
  });
  canvas.addEventListener('pointermove', (event) => {
    const { angle, far } = onDial(event);
    if (held?.pointer !== event.pointerId) {
      if (!held) canvas.style.cursor = far < 1.15 ? 'grab' : '';
      return;
    }
    go(turned(seconds, held.angle, angle, end));
    held.angle = angle;
  });
  const letGo = (): void => {
    held = undefined;
    canvas.style.cursor = '';
    ask();
  };
  canvas.addEventListener('pointerup', letGo);
  canvas.addEventListener('pointercancel', letGo);
  canvas.addEventListener('keydown', ({ key }) => {
    if (key === ' ') {
      running = !running;
      if (running && seconds >= end) seconds = 0;
      ask();
    }
    if (key === 'ArrowLeft') go(Math.max(seconds - STEP, 0));
    if (key === 'ArrowRight') go(Math.min(seconds + STEP, end));
    if (key === 'Home') go(0);
    if (key === 'End') go(end);
  });

  canvas.ariaValueMax = end.toFixed(1);
  new ResizeObserver(fit).observe(canvas);
  fit();
  canvas.classList.add('ready');
}

open().catch((error: unknown) => {
  console.error(error);
  const note = document.querySelector('p') as HTMLParagraphElement;
  note.textContent = 'This browser could not draw the town.';
  note.hidden = false;
});
