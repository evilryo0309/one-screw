import type { Layout, View } from '../../town/layout.ts';
import night from './assets/night.json' with { type: 'json' };
import type { ViewName } from './framing.ts';
import type { Plan } from './scene.ts';

/** This look's own three cameras, with what stands round the town for each of them. */
export function planOf(layout: Layout, name: ViewName): Plan {
  const { screen, at, lookAt, fov, plate, dial, screw, houses } = night.views[name];
  const view = { ...layout.views[name], screen, at, lookAt, fov } as unknown as View;
  return { view, plate, dial, post: screw, houses } as unknown as Plan;
}
