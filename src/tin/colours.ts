import { CanvasTexture, Color, type ColorRepresentation, SRGBColorSpace, type Texture } from 'three';

/** The renderer's exposure. The room is bright, and the lacquer has to stay under white. */
export const EXPOSURE = 0.285;

/** A colour for a sign that no lamp lights, so that it comes out of the tone mapping as it was asked for. */
export const plain = (colour: ColorRepresentation): Color => new Color(colour).multiplyScalar(1 / EXPOSURE);

/** A small picture, drawn by code. */
export function drawn(
  size: number,
  draw: (context: OffscreenCanvasRenderingContext2D, size: number) => void,
): Texture {
  const canvas = new OffscreenCanvas(size, size);
  const context = canvas.getContext('2d');
  if (!context) throw new Error('this browser cannot draw a picture');
  draw(context, size);
  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}
