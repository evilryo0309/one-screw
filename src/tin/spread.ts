const TURN = 2 * Math.PI;
const part = (value: number): number => value - Math.floor(value);

/** Point number i of a run of points that fill the unit disc evenly, however early the run is stopped. */
export function spread(i: number, which: number): readonly [x: number, y: number] {
  if (i === 0) return [0, 0];
  // the two steps of the plane's golden ratio, started at another place for each use
  const r = Math.sqrt(part(i * 0.7548776662466927 + which * 0.31));
  const a = TURN * part(i * 0.5698402909980532 + which * 0.57);
  return [r * Math.cos(a), r * Math.sin(a)];
}
