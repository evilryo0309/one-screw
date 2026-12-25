import { BufferAttribute, BufferGeometry, ShapeUtils, Vector2 } from 'three';
import { CUT, PAPERS, type Paper } from './papers.ts';

export type Spot2 = readonly [x: number, y: number];
export type Outline = readonly Spot2[];
type Place = readonly [x: number, y: number, z: number];

/** Shapes that the page cuts by itself: each triangle with its paper, in the layout's axes. */
export class Card {
  readonly places: number[] = [];
  readonly papers: number[] = [];

  triangle(a: Place, b: Place, c: Place, paper: number): void {
    this.places.push(...a, ...b, ...c);
    this.papers.push(paper, paper, paper);
  }

  quad(a: Place, b: Place, c: Place, d: Place, paper: number): void {
    this.triangle(a, b, c, paper);
    this.triangle(a, c, d, paper);
  }

  /** A flat piece between two heights. Nobody sees its underside, so it has none. */
  sheet(outline: Outline, holes: readonly Outline[], low: number, high: number, paper: Paper): void {
    const number = PAPERS.indexOf(paper);
    const loops = [outline, ...holes];
    const [contour, ...inner] = loops.map((loop) => loop.map(([x, y]) => new Vector2(x, y)));
    const all = loops.flat();
    const at = (i: number, z: number): Place => [...(all[i] ?? [0, 0]), z];
    for (const [a = 0, b = 0, c = 0] of ShapeUtils.triangulateShape(contour ?? [], inner))
      this.triangle(at(a, high), at(b, high), at(c, high), number);
    if (high > low)
      for (const loop of loops)
        for (const [i, a] of loop.entries()) {
          const b = loop[(i + 1) % loop.length] ?? a;
          this.quad([...a, low], [...b, low], [...b, high], [...a, high], number + CUT);
        }
  }

  geometry(): BufferGeometry {
    return new BufferGeometry()
      .setAttribute('position', new BufferAttribute(new Float32Array(this.places), 3))
      .setAttribute('paper', new BufferAttribute(new Uint8Array(this.papers), 1));
  }
}
