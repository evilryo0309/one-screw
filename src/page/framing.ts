import type { View } from '../../town/layout.ts';
import type { Point } from '../rules/town.ts';

const DEGREE = Math.PI / 180;
const tangent = (view: View): number => Math.tan((view.fov / 2) * DEGREE);

/** The camera for a window: all that the view was drawn to show stays in sight, whatever the window's shape. */
export function frame(
  views: { readonly phone: View; readonly desktop: View },
  width: number,
  height: number,
): { view: View; fov: number } {
  const view = width < height ? views.phone : views.desktop;
  const narrower = Math.max(view.screen[0] / view.screen[1] / (width / height), 1);
  return { view, fov: (Math.atan(tangent(view) * narrower) / DEGREE) * 2 };
}

/** The place at a height that lies under one pixel of the view's own screen. */
export function onTable(view: View, px: number, py: number, z: number): Point {
  const [width, height] = view.screen;
  const [ax, ay, az] = [0, 1, 2].map((i) => (view.lookAt[i] ?? 0) - (view.at[i] ?? 0)) as [
    number,
    number,
    number,
  ];
  const long = Math.hypot(ax, ay, az);
  const flat = Math.hypot(ax, ay);
  const ahead = [ax / long, ay / long, az / long] as const;
  const right = [ay / flat, -ax / flat, 0] as const;
  const up = [
    -right[1] * -ahead[2],
    -(right[0] * ahead[2]),
    right[0] * ahead[1] - right[1] * ahead[0],
  ] as const;
  const [u, v] = [((px - width / 2) / (height / 2)) * tangent(view), (1 - (py * 2) / height) * tangent(view)];
  const ray = ([0, 1, 2] as const).map((i) => ahead[i] + right[i] * u + up[i] * v) as [
    number,
    number,
    number,
  ];
  const far = (z - view.at[2]) / ray[2];
  return [view.at[0] + ray[0] * far, view.at[1] + ray[1] * far, z];
}
