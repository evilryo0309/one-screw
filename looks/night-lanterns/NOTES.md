# Night lanterns

A small harbour town after rain, lit only by its own lamps. There is no tray and no table: two stone quays stand in black-blue water, and a sleeping town with a few lit windows closes the far side. The dial is the face of a clock house in the harbour and the largest lamp of all. The screw stands on its own post under the one cold light.

`?look=night-lanterns` opens it.

| File                                                                 | What it shows                                                                           |
| -------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `phone.png`, `phone@2x.png`, `sideways.png`, `desktop.png`           | Drawn in Blender: the second lift at 12.72 s from the three cameras                     |
| `live/phone.jpg`, `live/sideways.jpg`, `live/desktop.jpg`            | The page itself: the three accidents, choosing, the screw carried and home, a saved run |
| `live/beside-phone.jpg`, `beside-sideways.jpg`, `beside-desktop.jpg` | Drawn and live side by side                                                             |
| `no-traced-light.png`                                                | An earlier state, drawn without traced light, so without mirrors or soft light          |

## The idea

- **What moves carries lamps.** Tram: a string of bulbs and lit windows. Flour cart: peony pink, with one headlamp and a hoop lantern. Boat: red, green and a white mast lamp. Bridge: turquoise bulbs, and a turquoise frame of light under the leaf, which shows only when the bridge is up. Crane: a white lamp that shines on whatever hangs from the hook. Mill: sails with bulbs along the edges. Street lamps are smaller and dimmer.
- **Every colour has one job.** Cold white and blue are you and the screw. Red is the crash. Amber is the town. Peony is the flour cart and its way: the arm of the signal and the arrows between the rails wear it too.
- **A house burns low until its cart has come.** The bakery waits for the flour cart, the station for the tram, the lighthouse for the crate on the boat. The one that waits in vain blinks. With reduced motion it shines at half strength.
- **Only the dial is a large area of amber.** The red band on it is the time already run. The red lamp with a white star on its rim is the crash, 24 px across on a phone and 18 px on the smallest ones. The blue bead is your screw.
- **Wet stone and water say every light twice.** That is half of the mood.
- **The crash is a small star of light** where the two parts touch, with a red ring on the stones round it, and the rest of the town burns lower. Behind a cart the ring only glimmers, so it never hides what hit what.

## How the page affords the light

- **What stands still is a picture.** The camera never moves, so the still town is baked once for each of the three cameras, with its lamps, mirrors and soft light, and laid over simple shapes that hide and get hidden. Three more pictures hold the light of the houses, so each can burn low, blink and light up.
- **What moves is a shape** with the light of its own lamps baked into its corners.
- **The light that a moving part throws** is a baked pool. Each frame draws the six pools on a small map of the town, and stones, walls and other carts read that map. It carries the cart's shadow too.
- **Water and puddles** show the moving parts from a second, half-size drawing upside down.
- **There are two live lamps in all:** the flash of a crash and the cold light of a screw that is in a part.

A trial with nine live lamps at every pixel is in commit c24119e. The pictures were equally near to the drawn ones, and it asked more of the graphics card.

## Cameras

`npm run camera -- looks/night-lanterns/views.json` holds for all three.

| Window     | Smallest tap target         | Dial, radius |
| ---------- | --------------------------- | ------------ |
| 390 x 844  | signal 46 px                | 89 px        |
| 844 x 390  | flour cart and bridge 44 px | 81 px        |
| 1280 x 800 | bridge 63 px                | 119 px       |

`tests/night-lanterns-windows.test.ts` checks ten windows, from 360 x 640 to 1920 x 1080: dial and screw stand clear of the words, of each other and of the edge, and the Next button, which the page lays on the screw's place, leaves the dial free. A phone that is turned while it plays gets the pictures of the other camera. Until they are there, it shows the old ones.

## Numbers

Measured on the built page at 390 x 844, headless Chrome on an RTX 4070 Laptop and a Core Ultra 9 185H, while other work held the processor at 100%.

`node tools/play.ts <folder> look=night-lanterns --only weight`, the game's own check:

|                                      | Processor as it is | 4 times slower |
| ------------------------------------ | ------------------ | -------------- |
| To play at 10 Mbit/s                 | 3.1 s              | 4.5 s          |
| The town runs, 95% of frames within  | 16.8 ms            | 16.9 ms        |
| The town runs, slowest frame         | 17.4 ms            | 33.8 ms        |
| The dial turns, 95% of frames within | 16.8 ms            | 16.9 ms        |

Two earlier tries on the busy machine gave 18.8 and 19.5 ms for the running town and failed the limit of 17.5. The tin toy, measured in turn with it, passed once and failed once, with 168 ms.

`speed.ts` looks into one frame. Best of four runs:

|                            | Processor as it is | 4 times slower |
| -------------------------- | ------------------ | -------------- |
| Frame to frame, mean       | 16.7 ms            | 18.2 ms        |
| Frame to frame, 95% within | 16.8 ms            | 33.3 ms        |
| Frame to frame, slowest    | 17.5 ms            | 81.6 ms        |
| Script, mean               | 1.5 ms             | 7.9 ms         |
| Script, 95% within         | 2.7 ms             | 20.1 ms        |
| Graphics card, mean        | 1.9 ms             | 2.3 ms         |

The two tools do not agree on the slowed processor: the game's check says 16.9 ms and `speed.ts` says 33.3 ms for 95% of the frames. The game's check keeps the best of up to six runs and `speed.ts` the best of four, on a machine whose load changes. So 60 frames a second at 4 times slower is reached in the best run and not proven for every run.

The first visit is 2031 KB upright, 2008 KB sideways and 2249 KB on the desktop, with the page's own code in it. The limit is 3 MB. No phone's graphics card was measured.

## Make it again

`moment.json` holds one moment of the town. `print-places.ts` writes another:

```
node looks/night-lanterns/print-places.ts "the second lift" 12.72 > looks/night-lanterns/moment.json
blender --background --factory-startup --python looks/night-lanterns/build.py -- phone looks/night-lanterns/moment.json phone@2x.png 2 96
```

Add `raster` at the end for the version without traced light. `kit.py` holds shapes, wet paint and lamps, `harbour.py` the town, `build.py` one drawn moment, `develop.py` the step from light to picture. `views.json` holds the three cameras, with the place of the clock house and the screw's post in each. Nothing else floats beside the screw, because it would look as if it could be used.

What the page loads:

```
blender --background --factory-startup --python models/night-lanterns/bake.py -- phone light
blender --background --factory-startup --python models/night-lanterns/bake.py -- phone pictures      (then sideways, then desktop)
blender --background --factory-startup --python models/night-lanterns/bake.py -- phone town
blender --background --factory-startup --python models/night-lanterns/bake.py -- phone pieces
node models/night-lanterns/pack.mjs
npx biome format --write src/night-lanterns/assets/night.json
```

`pack.mjs` packs whatever lies in `models/out`, which git does not see. After an experiment with `bake.py`, bake that step again before you pack.

The page's pictures: `npx vite build && node looks/night-lanterns/live.ts <folder> [phone,short,sideways,desktop]`.

## Weak points

- At arm's length on a phone in sunlight, a dark picture is hard to read. Every daytime look wins there.
- In a short upright window, 390 x 664, the town is smaller and has empty water at both sides.
- Beside the drawn picture: the flour cart's long pink smear on the wet stones is weaker, and the water in the two wide views is calmer.
- On the desktop, a far window is cut by the right edge.
- The blue bead of your screw on the dial is still small, about 8 px on a phone.
- The pictures drawn in Blender (`phone.png`, `sideways.png`, `desktop.png`) are older than the star on the dial, the frame under the bridge and the open water beside the screw. They still show a rowing boat there. So do the `beside-*.jpg` sheets in `live/`, which set the page of that time beside them.
- In the two wide views a flat bridge shows its turquoise frame in the water below it. A lifted one is told by its upright leaf and by the frame on it.
- Two rowing boats still lie at the far side of the town. On the desktop one of them is close behind the arm of the signal.
