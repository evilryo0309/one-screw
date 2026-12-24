import {
  CylinderGeometry,
  Group,
  Mesh,
  MeshStandardMaterial,
  type Object3D,
  Quaternion,
  Raycaster,
  Vector3,
} from 'three';
import type { View } from '../../town/layout.ts';
import type { Point } from '../rules/town.ts';
import type { BakedMesh } from './assets.ts';
import { inScene } from './framing.ts';
import { metresPerPixel } from './sign.ts';

const DOWN = new Vector3(0, -1, 0);
/** How the screw lies in its model: its axis tips down a little, because it rests on its head. */
const LIES = { up: 0.27, tips: (8.5 * Math.PI) / 180 };
/** Along its axis, in the model's metres: the flat side of the head, and the tip. */
const HEAD = -0.33;
const TIP = 1.03;
/** How far the neck stands out of a part when the screw is home. */
const NECK = 0.16;
const HEAD_WIDE = 0.8;
/** How wide the head is on the screen, in pixels: in the hand, and at least when it is home. */
const HEAD_SEEN = { carried: 34, home: 27 };
/** It is drawn after the signs, so that no hole shows through it. */
const OVER_SIGNS = 20;
const TURNS = 5;

interface Home {
  readonly key: string;
  readonly on: Object3D;
  /** The way in, as `on` measures. */
  readonly at: Vector3;
}

/** A screw that stands on its tip, to be carried or driven in. */
export class StandingScrew extends Group {
  readonly #turns = new Group();
  readonly #ray = new Raycaster();
  #home?: Home;
  /** A brass washer, because blue on a blue post is hard to see. */
  readonly #washer = new Mesh(
    new CylinderGeometry(0.56, 0.56, 0.09, 40),
    new MeshStandardMaterial({ color: '#f3c85a', roughness: 0.35, metalness: 0.35, transparent: true }),
  );

  constructor(lying: BakedMesh) {
    super();
    const upright = new Group();
    upright.rotation.z = LIES.tips - Math.PI / 2;
    const screw = lying.clone();
    screw.material = lying.material.clone();
    screw.material.transparent = true;
    screw.position.y -= LIES.up;
    screw.renderOrder = this.#washer.renderOrder = OVER_SIGNS;
    upright.add(screw);
    this.#turns.add(upright);
    this.add(this.#turns, this.#washer);
  }

  /** The way the tip points: away from the eye, and more down than that. */
  #aim(view: View): Vector3 {
    const ahead = inScene(view.lookAt).sub(inScene(view.at)).normalize();
    const down = ahead.addScaledVector(DOWN, 0.7).normalize();
    this.quaternion.copy(new Quaternion().setFromUnitVectors(DOWN, down));
    return down;
  }

  /** Holds it with its tip at a place. */
  hold(view: View, tip: Vector3): void {
    const down = this.#aim(view);
    const size = (HEAD_SEEN.carried * metresPerPixel(view, tip)) / HEAD_WIDE;
    this.#washer.visible = false;
    this.scale.setScalar(size);
    this.#turns.rotation.y = 0;
    this.position.copy(tip).addScaledVector(down, -TIP * size);
  }

  /** The first thing that the eye meets on its way to a hole, and where on it. */
  #meet(view: View, hole: Vector3, into: readonly Object3D[]): Omit<Home, 'key'> {
    const eye = inScene(view.at);
    this.#ray.set(eye, hole.clone().sub(eye).normalize());
    const [hit] = this.#ray.intersectObjects([...into], true);
    const on = hit?.object ?? (into[0] as Object3D);
    return { on, at: on.worldToLocal(hit?.point ?? hole.clone()) };
  }

  /**
   * Drives it into the hole of a part. That part no longer moves by itself, so its surface is looked for once, and
   * again only when the part gets or loses a piece: a sack that falls onto the cart must not hide the screw.
   */
  drive(view: View, hole: Point, into: readonly Object3D[], turned: number): void {
    const key = `${hole} ${view.at} ${view.screen} ${into.map(({ id }) => id)}`;
    if (this.#home?.key !== key) this.#home = { key, ...this.#meet(view, inScene(hole), into) };
    const { on, at } = this.#home;
    const surface = on.localToWorld(at.clone());
    const metres = metresPerPixel(view, surface);
    const size = Math.max(0.52, (HEAD_SEEN.home * metres) / HEAD_WIDE);
    const down = this.#aim(view);
    this.scale.setScalar(size);
    this.#turns.rotation.y = -turned * TURNS * 2 * Math.PI;
    const out = NECK + (1 - turned) * (TIP - HEAD - NECK);
    this.#washer.visible = true;
    this.#washer.position.y = -(out + HEAD) + 0.05;
    this.position.copy(surface).addScaledVector(down, -(out + HEAD) * size);
  }
}
