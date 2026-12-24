import {
  Color,
  DirectionalLight,
  DoubleSide,
  Group,
  Mesh,
  MeshStandardMaterial,
  PCFShadowMap,
  PlaneGeometry,
  Scene,
  Vector3,
  type WebGLRenderer,
} from 'three';
import light from '../../models/light.json' with { type: 'json' };
import type { Layout, View } from '../../town/layout.ts';
import type { Moment } from '../../town/moment.ts';
import { type Piece, type Place, placesOf } from '../../town/placing.ts';
import type { Point } from '../rules/town.ts';
import type { Assets } from './assets.ts';
import { handAt } from './dial.ts';
import { onTable } from './framing.ts';
import { asTable, litByBake, type Shade, setShades } from './surfaces.ts';

const DEGREE = Math.PI / 180;
const MODEL: Partial<Record<Piece, string>> = { rope: 'rod', 'chain left': 'rod', 'chain right': 'rod' };
/** How high the dial's face lies over the table, in dial radii. */
const FACE = 0.27;

/** Where the two things on the table lie, in pixels of the view they were laid out for. */
const ON_TABLE = {
  phone: { dial: { at: [232, 738], radius: 98 }, screw: { at: [72, 738], size: 1.35, turn: 62 } },
  desktop: { dial: { at: [1156, 640], radius: 98 }, screw: { at: [1148, 424], size: 1.2, turn: 20 } },
} as const;

export interface DialPlace {
  readonly at: Point;
  readonly radius: number;
  /** Where twelve o'clock points, in degrees. */
  readonly faces: number;
}

export interface TownScene {
  readonly scene: Scene;
  readonly sun: DirectionalLight;
  readonly dial: DialPlace;
  show(moment: Moment, seconds: number): void;
  layTable(view: View, name: 'phone' | 'desktop', crashAt: number): void;
  /** Turns the sun a little, in degrees, to blur the edge of a shadow over many pictures. */
  aimSun(aside: number, up: number): void;
}

/** The layout has z up, and three.js has y up. */
export const inScene = ([x, y, z]: Point): Vector3 => new Vector3(x, z, -y);

function stand(node: Group, { at, faces, lift, roll, length }: Place): void {
  node.position.copy(inScene(at));
  node.rotation.set(roll * DEGREE, faces * DEGREE, lift * DEGREE, 'YZX');
  node.scale.set(length ?? 1, 1, 1);
}

export function buildScene(layout: Layout, assets: Assets, renderer: WebGLRenderer): TownScene {
  const scene = new Scene();
  scene.environment = assets.room;
  scene.background = new Color(0.62, 0.57, 0.5);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;

  const model = (name: string): Group => {
    const mesh = assets.models.get(name);
    if (!mesh) throw new Error(`town.glb has no ${name}`);
    const holder = new Group();
    holder.add(mesh.parent ? mesh.clone() : mesh);
    scene.add(holder);
    return holder;
  };
  const materials = new Set([...assets.models.values()].map((mesh) => mesh.material));
  for (const mesh of assets.models.values()) mesh.castShadow = mesh.receiveShadow = true;
  for (const material of materials) {
    material.shadowSide = DoubleSide;
    for (const map of [material.map, material.normalMap, material.roughnessMap, material.aoMap])
      if (map) map.anisotropy = 8;
    litByBake(material, material.name !== 'moving');
  }
  model('ground');
  model('fixed');

  const wood = new MeshStandardMaterial({ roughness: 0.62, aoMap: null });
  assets.wood.anisotropy = 8;
  asTable(wood, assets.wood, assets.tableLight);
  const table = new Mesh(new PlaneGeometry(160, 160), wood);
  table.rotation.x = -Math.PI / 2;
  table.position.y = layout.tray.z[0];
  table.receiveShadow = true;
  scene.add(table);

  const sun = new DirectionalLight(
    new Color(...(light.sun.colour as [number, number, number])),
    light.sun.strength,
  );
  sun.castShadow = true;
  const reach = 11.5;
  Object.assign(sun.shadow.camera, {
    left: -reach,
    right: reach,
    top: reach,
    bottom: -reach,
    near: 5,
    far: 60,
  });
  sun.shadow.mapSize.set(4096, 4096);
  sun.shadow.normalBias = 0.018;
  sun.shadow.bias = -0.0002;
  sun.shadow.radius = 1.6;
  scene.add(sun, sun.target);
  const aimSun = (aside: number, up: number): void => {
    const [az, el] = [(light.sun.azimuth + aside) * DEGREE, (light.sun.elevation + up) * DEGREE];
    sun.position
      .copy(inScene([Math.cos(az) * Math.cos(el), Math.sin(az) * Math.cos(el), Math.sin(el)]))
      .multiplyScalar(30)
      .add(sun.target.position);
  };
  aimSun(0, 0);

  const pieces = Object.fromEntries(
    Object.keys(placesOf(layout, EMPTY)).map((name) => [name, model(MODEL[name as Piece] ?? name)]),
  ) as Record<Piece, Group>;
  const [dial, hand, mark, screw] = ['dial', 'hand', 'mark', 'screw'].map(model) as [
    Group,
    Group,
    Group,
    Group,
  ];
  let laid: DialPlace = { at: [0, 0, 0], radius: 1, faces: 90 };
  const onDialAndScrew: Shade[] = [];

  return {
    scene,
    sun,
    get dial() {
      return laid;
    },
    aimSun,
    show(moment, seconds) {
      const places = placesOf(layout, moment);
      for (const [name, place] of Object.entries(places)) stand(pieces[name as Piece], place);
      stand(hand, {
        at: raised(laid, FACE + 0.02),
        faces: laid.faces - 90 + handAt(seconds),
        lift: 0,
        roll: 0,
      });
      hand.scale.setScalar(laid.radius);
      setShades([...movingShades(layout, moment), ...onDialAndScrew]);
    },
    layTable(view, name, crashAt) {
      const plan = ON_TABLE[name];
      const z = layout.tray.z[0];
      const [px, py] = plan.dial.at;
      const at = onTable(view, px, py, z);
      const right = onTable(view, px + plan.dial.radius, py, z);
      const up = onTable(view, px, py - 40, z);
      laid = {
        at,
        radius: Math.hypot(right[0] - at[0], right[1] - at[1]) / 1.15,
        faces: Math.atan2(up[1] - at[1], up[0] - at[0]) / DEGREE,
      };
      stand(dial, { at, faces: laid.faces - 90, lift: 0, roll: 0 });
      stand(mark, { at: raised(laid, FACE), faces: laid.faces - 90 + handAt(crashAt), lift: 0, roll: 0 });
      for (const node of [dial, mark]) node.scale.setScalar(laid.radius);
      const lies = onTable(view, plan.screw.at[0], plan.screw.at[1], z);
      const { size, turn } = plan.screw;
      stand(screw, { at: lies, faces: laid.faces - 90 + turn, lift: 0, roll: 0 });
      screw.scale.setScalar(size);
      const r = laid.radius * 1.15;
      const angle = (laid.faces - 90 + turn) * DEGREE;
      onDialAndScrew.splice(
        0,
        2,
        {
          x: at[0],
          y: at[1],
          turn: 0,
          halfLong: r,
          halfWide: r,
          corner: r,
          bottom: z,
          top: z + 0.3 * laid.radius,
        },
        {
          x: lies[0] + Math.cos(angle) * 0.2 * size,
          y: lies[1] + Math.sin(angle) * 0.2 * size,
          turn: angle,
          halfLong: 0.72 * size,
          halfWide: 0.19 * size,
          corner: 0.15 * size,
          bottom: z + 0.05,
          top: z + 0.42 * size,
        },
      );
      const middle = inScene([(at[0] + 0) / 2.6, (at[1] - 0.2) / 2.6, 0]);
      sun.target.position.copy(middle);
      sun.target.updateMatrixWorld();
      aimSun(0, 0);
    },
  };
}

const raised = ({ at, radius }: DialPlace, by: number): Point => [at[0], at[1], at[2] + by * radius];

const EMPTY: Moment = {
  tram: { at: [0, 0, 0], faces: 0 },
  flour: { at: [0, 0, 0], faces: 0 },
  boat: { at: [0, 0, 0], faces: 0 },
  bridge: 0,
  crane: { faces: 0, crate: [0, 0, 0] },
  mill: { turned: 0, sack: 0 },
  signal: 0,
};

function movingShades(layout: Layout, moment: Moment): Shade[] {
  const { bridge, crane, movers } = layout;
  const cart = (id: 'tram' | 'flour' | 'boat', gap: number, high: number): Shade => {
    const { at, faces } = moment[id];
    const [long, wide] = movers[id].size;
    return {
      x: at[0],
      y: at[1],
      turn: faces * DEGREE,
      halfLong: long / 2 - 0.06,
      halfWide: wide / 2 - 0.06,
      corner: 0.2,
      bottom: at[2] + gap,
      top: at[2] + high,
    };
  };
  const [cx, cy, cz] = moment.crane.crate;
  const half = crane.crate.size[0] / 2;
  const lifted = moment.bridge * DEGREE;
  const span = (bridge.deck.x[1] - bridge.deck.x[0]) * Math.cos(lifted);
  const wide = bridge.deck.y[1] - bridge.deck.y[0];
  const box = { turn: 0, corner: 0.03 };
  return [
    cart('tram', 0.1, 0.8),
    cart('flour', 0.12, 0.6),
    cart('boat', 0, 0.45),
    { ...box, x: cx, y: cy, halfLong: half, halfWide: half, bottom: cz, top: cz + 0.5 },
    {
      ...box,
      x: bridge.hinge[0] + span / 2,
      y: bridge.hinge[1],
      halfLong: span / 2,
      halfWide: wide / 2,
      bottom: -0.08,
      top: Math.max(Math.sin(lifted), 0) * 1.2,
    },
  ];
}
