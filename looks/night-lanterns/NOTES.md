# Night lanterns

A small harbour town after rain, lit only by its own lamps. There is no tray and no table: two stone quays stand in black-blue water, and a sleeping town with a few lit windows closes the far side. The dial is the face of a clock house in the harbour and the largest lamp of all. The screw stands on its own post under the one cold light.

| File                        | What it shows                                                                  |
| --------------------------- | ------------------------------------------------------------------------------ |
| `phone.png`, `phone@2x.png` | The second lift at 12.72 s, 390 x 844                                          |
| `desktop.png`               | The same moment, 1280 x 800                                                    |
| `no-traced-light.png`       | The phone picture drawn without traced light, so without mirrors or soft light |

## The idea

- **What moves carries lamps.** Tram: a string of bulbs and lit windows. Flour cart: one headlamp and a hoop lantern. Boat: red, green and a white mast lamp. Bridge: turquoise bulbs. Crane: a white lamp that shines on whatever hangs from the hook. Mill: sails with bulbs along the edges. Signal: a red glass arm. Street lamps are smaller and dimmer.
- **Only the dial is a large area of amber.** The red ring on it is the time already run. The red jewel in its rim is the crash.
- **Wet stone and water say every light twice.** That is half of the mood, and also the part a phone pays most for.
- **The crash is a star of light** over the place where the two parts touch, drawn on top of everything, so the tram cannot hide it.

## Cameras

Lower than the plan's own, about 32 degrees instead of 44 to 50, so the water and the far shore fit in. `npm run camera -- looks/night-lanterns/views.json` holds for both. The upright phone has nothing to spare on the flour cart: exactly 44 px. No sideways phone camera this low held, so that view would keep the plan's own camera.

## Make it again

```
node tools/print-moment.ts "the second lift" 12.72 > looks/night-lanterns/moment.json
blender --background --factory-startup --python looks/night-lanterns/build.py -- phone phone@2x.png 2 224 phone.png
blender --background --factory-startup --python looks/night-lanterns/build.py -- desktop desktop.png 1 256
```

Add `raster` at the end for the version without traced light. `kit.py` holds shapes, wet paint and lamps, `build.py` the town, `develop.py` the step from light to picture. The dial's time and the place of the star are written for the second lift.

## What a browser will lose

- **Mirrors.** The town in the water, the lamps in the puddles and the dial's long amber smear are traced here. A page can draw the scene a second time, upside down, for the water. A second mirror at street height for the puddles is likely too much for a phone, so the puddles would get painted smears and a small mirror for the tram at most.
- **Lamps that light things.** The scene has 88 lights. A page can keep about four live ones. The light of what stands still can be baked. The moving parts would carry a painted pool of light under them, so they no longer light the walls they pass.
- **Soft shadows and warm bounced light** between moving parts. `no-traced-light.png` shows the flatter, bluer stone.
- **What stays:** halos, beams, bulbs, the star, the lit dial, fog, the colour curve and the camera. They are flat cards, open cones and one last shader.

Neither 60 frames a second nor 3 MB has been measured for this look. It also has 1,849 separate objects, which a page must join into a few.

## Weak points

- At arm's length on a phone in sunlight, a dark picture is hard to read. Every daytime look wins there.
- The dark parts of the town (crane mast, boat house, mill tower) sink into the blue. Their lamps carry them, not their shapes.
- The flour cart is the weakest moving part: pale sacks and one headlamp, close to the tram's warm windows.
- The lighthouse beam and the green buoy are bright and do nothing in the game. The beam should turn slowly or point where the crash will be, or go.
- On the desktop the screw stands small in front of the dial's reflection.
