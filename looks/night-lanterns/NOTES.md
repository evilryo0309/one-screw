# Night lanterns

A small harbour town after rain, lit only by its own lamps. There is no tray and no table: two stone quays stand in black-blue water, and a sleeping town with a few lit windows closes the far side. The dial is the face of a clock house in the harbour and the largest lamp of all. The screw stands on its own post under the one cold light.

| File                        | What it shows                                                                  |
| --------------------------- | ------------------------------------------------------------------------------ |
| `phone.png`, `phone@2x.png` | The second lift at 12.72 s, 390 x 844                                          |
| `trial/`                    | Drawn on the left, live in the browser on the right, at 2, 7.3, 12.72 and 19 s |
| `desktop.png`               | The same moment, 1280 x 800, before the flour cart got its own colour          |
| `no-traced-light.png`       | The phone picture drawn without traced light, so without mirrors or soft light |

## The idea

- **What moves carries lamps.** Tram: a string of bulbs and lit windows. Flour cart: peony pink, the only one in the town, with one headlamp and a hoop lantern. Boat: red, green and a white mast lamp. Bridge: turquoise bulbs. Crane: a white lamp that shines on whatever hangs from the hook. Mill: sails with bulbs along the edges. Signal: a red glass arm. Street lamps are smaller and dimmer.
- **Only the dial is a large area of amber.** The red ring on it is the time already run. The red jewel in its rim is the crash.
- **Wet stone and water say every light twice.** That is half of the mood, and also the part a phone pays most for.
- **The crash is a star of light** over the place where the two parts touch, drawn on top of everything, so the tram cannot hide it.

## Cameras

`node tools/check-camera.ts looks/night-lanterns/views.json` holds for both. The phone camera now looks down more steeply, about 38 degrees, through a longer lens. The town is larger that way. The smallest tap target is the flour cart with 48 px. No sideways phone camera this low held, so that view would keep the plan's own camera.

## Make it again

```
node looks/night-lanterns/print-places.ts "the second lift" 12.72 > looks/night-lanterns/moment.json
blender --background --factory-startup --python looks/night-lanterns/build.py -- phone looks/night-lanterns/moment.json phone@2x.png 2 96
```

Add `raster` at the end for the version without traced light. `kit.py` holds shapes, wet paint and lamps, `harbour.py` the town, `build.py` one drawn moment, `develop.py` the step from light to picture.

What the page loads:

```
blender --background --factory-startup --python models/night-lanterns/bake.py -- pictures
blender --background --factory-startup --python models/night-lanterns/bake.py -- shapes
node models/night-lanterns/pack.mjs
npx biome format --write src/night-lanterns/assets/night.json
```

## Live in the browser: the trial

`?look=night-lanterns` opens it. Only the upright phone is done. The question was whether a page can come near the drawn picture with the light it can afford. It can.

- **What stands still is a picture.** The camera never moves, so the still town is baked once from the game's own camera, with its lamps, mirrors and soft light, and laid over simple shapes that hide and get hidden. Three more pictures hold the light of the houses that wait for a cart, so each can burn low, blink and light up.
- **What moves is a shape** with the light of its own lamps baked into its corners.
- **The light that a moving part throws** is a baked pool. Each frame draws the six pools on a small map of the town, and stones, walls and other carts read that map. It carries the cart's shadow too.
- **Water and puddles** show the moving parts from a second, half-size drawing upside down.

The other way added up nine live lamps at every pixel instead of the pools. Commit c24119e has both behind `?light=`. The pictures are equally near to the drawn ones. The pools stayed because they ask less of the graphics card:

| One frame at 390 x 844                             | Baked pools   | Nine live lamps |
| -------------------------------------------------- | ------------- | --------------- |
| Software renderer, scale 1, half of all frames     | 141 to 152 ms | 197 to 200 ms   |
| RTX 4070 Laptop, 21 megapixels, half of all frames | 3.3 to 3.9 ms | 3.4 to 4.1 ms   |

Measured on the built page with `live.ts` and `speed.ts`, in headless Chrome on an RTX 4070 Laptop, while other work held all 22 processor threads at 100%. Best of four runs, without the tin toy's town, which `index.html` still fetches for every look:

|                           | Processor as it is | 4 times slower |
| ------------------------- | ------------------ | -------------- |
| First visit               | 1512 KB            | 1512 KB        |
| To play at 10 Mbit/s      | 2.5 s              | 3.9 s          |
| 95% of frames come within | 17.0 ms            | 17.0 ms        |
| Slowest frame             | 23.4 ms            | 33.4 ms        |
| Script in 95% of frames   | 3.7 ms             | 11.6 ms        |
| Graphics card in 95%      | 0.5 ms             | 3.4 ms         |

No phone's graphics card was measured. Turning time back to 2 s gives the same picture to the last bit.

### Still missing

- Holes, the lit part, the way sign, strain, and the screw in the hand or in a part. The screw always stands on its post.
- Pictures for other windows. Another upright phone shows the middle of the same pictures. A short phone, a sideways one and the desktop each need a bake of their own. This one is 0.35 MB, so expect about as much for each, and a page needs only one.
- The sea under the dial repeats its last row for about 20 px, because the page's waves reach past the baked picture.
- Beside the drawn picture: the flour cart's long pink smear on the wet stones is much weaker, the bridge's rails stay blue where the tram's light should turn them gold, the tram's roof is redder, and the sparks of the crash are larger and fewer.

## Weak points

- At arm's length on a phone in sunlight, a dark picture is hard to read. Every daytime look wins there.
- The dark parts of the town (crane mast, boat house, mill tower) sink into the blue. Their lamps carry them, not their shapes.
- The lighthouse beam and the green buoy are bright and do nothing in the game. The beam should turn slowly or point where the crash will be, or go.
- On the desktop the screw stands small in front of the dial's reflection.
