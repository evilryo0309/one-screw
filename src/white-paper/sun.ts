import { Vector3 } from 'three';

const DEGREE = Math.PI / 180;
/** The whole run opens the fan once. */
const SECONDS = 20;
const HIGH = 27 * DEGREE;
/** The screw is stuck in at a slant, so that its head does not cover its own shadow. */
export const LEANS = 14 * DEGREE;

/** Angles are degrees, counter-clockwise, and count from the right of the screen. */
export interface FanPlan {
  /** Which way right on the screen is in the layout. */
  readonly right: number;
  /** Where the hand stands at 0 s. */
  readonly start: number;
  /** How far it goes, clockwise, until the last second. */
  readonly sweep: number;
}

export const handAt = ({ start, sweep }: FanPlan, seconds: number): number =>
  start - (sweep * seconds) / SECONDS;

/**
 * The second whose hand points along an angle. Off the fan it goes on past both ends, and behind the pin the two ends
 * are 40 s apart. The play code takes 20 s for one round, so a finger that passes there makes no jump.
 */
export function secondAt({ start, sweep }: FanPlan, angle: number): number {
  const half = sweep / 2;
  const turned = start - half - angle;
  const off = turned - 360 * Math.round(turned / 360);
  if (Math.abs(off) <= half) return SECONDS / 2 + (off / sweep) * SECONDS;
  const past = (Math.abs(off) - half) / (180 - half);
  return SECONDS / 2 + Math.sign(off) * (SECONDS / 2) * (1 + past);
}

/** The top of a screw 1 m long, seen from its foot, in the layout's axes. */
export function screwTip({ right }: FanPlan): Vector3 {
  const back = (right + 90) * DEGREE;
  return new Vector3(Math.cos(back) * Math.sin(LEANS), Math.sin(back) * Math.sin(LEANS), Math.cos(LEANS));
}

/** The way to the sun, chosen so that the shadow of the leaning screw is the hand of the fan. */
export function towardSun(fan: FanPlan, seconds: number): Vector3 {
  const hand = handAt(fan, seconds) * DEGREE;
  const long = Math.cos(LEANS) / Math.tan(HIGH);
  const shadow = hand - Math.asin((Math.sin(LEANS) * Math.cos(hand)) / long) + fan.right * DEGREE;
  return new Vector3(-Math.cos(shadow) * Math.cos(HIGH), -Math.sin(shadow) * Math.cos(HIGH), Math.sin(HIGH));
}
