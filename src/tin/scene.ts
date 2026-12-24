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
  type WebGLRenderer,
} from 'three';
import light from '../../models/light.json' with { type: 'json' };
import { holesOf } from '../../town/holes.ts';
import type { Layout, View } from '../../town/layout.ts';
import type { Moment } from '../../town/moment.ts';
import { type Piece, type Place, placesOf } from '../../town/placing.ts';
import type { Shown } from '../play/look.ts';
import type { PartId } from '../rules/town.ts';
import type { Assets, BakedMesh } from './assets.ts';
import { inScene, onTable } from './framing.ts';
import { fitEdge, lightable } from './lit.ts';
import { piecesAt, piecesOf } from './pieces.ts';
import { StandingScrew } from './screw.ts';
import { movingShades, tableShades } from './shades.ts';
import { hangSigns } from './signs.ts';
import { asTable, litByBake, setShades } from './surfaces.ts';
import { FACE, handAt, type Laid } from './table.ts';

const DEGREE = Math.PI / 180;
const MODEL: Partial<Record<Piece, string>> = { rope: 'rod', 'chain left': 'rod', 'chain right': 'rod' };
/** A screw in one of these goes into the model that moves. In the others it goes into the part that stands. */
const MOVES_WHOLE: readonly PartId[] = ['tram', 'flour', 'boat'];
/** A carried screw floats over the highest roof. */
const CARRIED_AT = 3.4;

export interface TownScene {
  readonly scene: Scene;
  fit(view: View, laid: Laid, grow: number): void;
  show(shown: Shown): void;
  /** Everything at once, with every piece lit or none. It is no picture of the town. It is there to get ready. */
  showAll(lit: boolean): void;
  /** Turns the sun a little, in degrees, to blur the edge of a shadow over many pictures. */
  aimSun(aside: number, up: number): void;
}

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

  const mesh = (name: string): BakedMesh => {
    const found = assets.models.get(name);
    if (!found) throw new Error(`town.glb has no ${name}`);
    return found;
  };
  const model = (name: string): Group => {
    const holder = new Group();
    holder.add(mesh(name).clone());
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
  const fixed = model('fixed');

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
  const lights = Object.fromEntries(
    Object.entries(pieces).map(([name, holder]) => [name, lightable(holder, !MODEL[name as Piece])]),
  ) as Record<Piece, (on: boolean) => void>;
  const [dial, hand, red, blue, lying] = [
    model('dial'),
    model('hand'),
    model('mark'),
    model('mark'),
    model('screw'),
  ];
  (blue.children[0] as Mesh).material = new MeshStandardMaterial({ color: '#1f55e0', roughness: 0.3 });
  const standing = new StandingScrew(mesh('screw'));
  scene.add(standing);
  const hangs = hangSigns(scene, layout);
  let given: { readonly view: View; readonly laid: Laid; readonly grow: number };

  const onFace = (node: Group, seconds: number | undefined, up: number): void => {
    node.visible = seconds !== undefined;
    const { at, radius, faces } = given.laid.dial;
    const turned = faces - 90 + handAt(seconds ?? 0);
    stand(node, { at: [at[0], at[1], at[2] + up * radius], faces: turned, lift: 0, roll: 0 });
    node.scale.setScalar(radius);
  };
  const showScrew = ({ screw, moment }: Shown): void => {
    const { view } = given;
    lying.visible = screw.on === 'table';
    standing.visible = screw.on !== 'table';
    if (screw.on === 'finger') standing.hold(view, inScene(onTable(view, screw.x, screw.y, CARRIED_AT)));
    if (screw.on !== 'part') return;
    const { part, turned } = screw;
    const own = piecesOf(moment, part).map((piece) => pieces[piece]);
    const into = MOVES_WHOLE.includes(part) ? own : [...own, fixed];
    scene.updateMatrixWorld();
    standing.drive(view, holesOf(layout, moment)[part], into, turned);
  };

  return {
    scene,
    aimSun,
    showAll(lit) {
      scene.traverse((node) => {
        node.visible = true;
      });
      for (const lightUp of Object.values(lights)) lightUp(lit);
    },
    fit(view, laid, grow) {
      given = { view, laid, grow };
      fitEdge(view.screen[0], view.screen[1], grow);
      stand(dial, { at: laid.dial.at, faces: laid.dial.faces - 90, lift: 0, roll: 0 });
      dial.scale.setScalar(laid.dial.radius);
      stand(lying, { at: laid.screw.at, faces: laid.screw.faces, lift: 0, roll: 0 });
      lying.scale.setScalar(laid.screw.size);
      const [x, y] = laid.dial.at;
      sun.target.position.copy(inScene([x / 2.6, (y - 0.2) / 2.6, 0]));
      sun.target.updateMatrixWorld();
      aimSun(0, 0);
    },
    show(shown) {
      const { moment, seconds, marks, screw, lit } = shown;
      const bright = lit ? piecesOf(moment, lit) : [];
      for (const [name, place] of Object.entries(piecesAt(layout, shown))) {
        stand(pieces[name as Piece], place);
        lights[name as Piece](bright.includes(name as Piece));
      }
      onFace(hand, seconds, FACE + 0.02);
      onFace(red, marks.crash, FACE);
      onFace(blue, marks.screw, FACE + 0.004);
      setShades([...movingShades(layout, moment), ...tableShades(given.laid, screw.on === 'table')]);
      showScrew(shown);
      hangs(given.view, shown, given.grow);
    },
  };
}

const EMPTY: Moment = {
  tram: { at: [0, 0, 0], faces: 0 },
  flour: { at: [0, 0, 0], faces: 0 },
  boat: { at: [0, 0, 0], faces: 0 },
  bridge: 0,
  crane: { faces: 0, crate: [0, 0, 0] },
  mill: { turned: 0, sack: 0 },
  signal: 0,
};
