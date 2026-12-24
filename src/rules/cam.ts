import type { Cam } from './town.ts';

/** Where the machine is, from 0 to 1, after its cam has turned for `seconds`. */
export function poseAt(cam: Cam, seconds: number): number {
  let from: number = cam.starts;
  for (const move of cam.moves) {
    const u = (seconds - move.at) / move.takes;
    if (u <= 0) break;
    if (u < 1) return from + (move.to - from) * u * u * (3 - 2 * u);
    from = move.to;
  }
  return from;
}

/** Whether the machine has ever arrived at 1. */
export const hasArrived = (cam: Cam, seconds: number): boolean =>
  cam.moves.some((move) => move.to === 1 && seconds >= move.at + move.takes);
