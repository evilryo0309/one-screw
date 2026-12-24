import { Mesh, MeshBasicMaterial, PlaneGeometry, type Texture, Vector3 } from 'three';
import type { View } from '../../town/layout.ts';
import type { Point } from '../rules/town.ts';
import { plain } from './colours.ts';
import { inScene } from './framing.ts';

const SQUARE = new PlaneGeometry(1, 1);

/** How many metres one pixel is, at a place in the town. */
export function metresPerPixel(view: View, at: Vector3): number {
  const [eye, aim] = [inScene(view.at), inScene(view.lookAt)];
  const depth = at.clone().sub(eye).dot(aim.sub(eye).normalize());
  return (2 * depth * Math.tan((view.fov * Math.PI) / 360)) / view.screen[1];
}

/** A flat picture that lies over the whole town and always keeps its size on the screen. */
export class Sign extends Mesh<PlaneGeometry, MeshBasicMaterial> {
  constructor(map: Texture, order: number) {
    super(
      SQUARE,
      new MeshBasicMaterial({
        map,
        color: plain('white'),
        transparent: true,
        depthTest: false,
        depthWrite: false,
      }),
    );
    this.renderOrder = order;
    this.visible = false;
  }

  /** Puts it over a place in the town, some pixels wide, and some pixels above that place. */
  put(view: View, at: Point, wide: number, above = 0): void {
    this.position.copy(inScene(at));
    const metres = metresPerPixel(view, this.position);
    this.lookAt(this.position.clone().add(inScene(view.at).sub(inScene(view.lookAt))));
    this.position.add(new Vector3(0, above * metres, 0).applyQuaternion(this.quaternion));
    this.scale.setScalar(wide * metres);
    this.visible = true;
  }
}
