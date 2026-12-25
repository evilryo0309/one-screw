# White paper

A town cut and folded from white card, on the plan it was drawn on. There is no tray and no table. A low sun draws everything.

| Colour | What it means                                                                                                                                                                |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Cream  | The seven parts that move and can take the screw, and what they carry. Houses are white, some on ruled or squared paper. Live it is a deeper buff than in the drawn pictures |
| Black  | The hole for the screw, one on each of the seven. Live also the arrows for the cart's next way and the strokes at a strain                                                   |
| Amber  | Yours: the dial, the screw and the part under your finger                                                                                                                    |
| Red    | The accident: the page tears and is red below, and the thing hit is red. A house whose job was never done has a red light on                                                 |
| Blue   | Live only: the flag on the fan at the second of the screw                                                                                                                    |
| Yellow | Live only: the light in a house that was served                                                                                                                              |

In a crash the thing that drives is amber and the thing it hits is red.

| File                        | What it shows                                                                                                |
| --------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `phone.png`, `phone@2x.png` | The second lift at 12.72 s, 390 x 844                                                                        |
| `desktop.png`               | The same moment, 1280 x 800                                                                                  |
| `other-moments.jpg`         | Phone: 2 s with a finger on the signal, the low crate, the late boat, and a saved run at 19 s                |
| `other-moments-desktop.jpg` | The same four on the desktop, left to right and then down                                                    |
| `no-bounced-light.jpg`      | 12.72 s with sun, shadow and sky only. The live page starts from here                                        |
| `saved-19s.json`            | The second lift with the screw in the bridge at 6.8 s. `print-moment.ts` cannot print a run with a screw yet |

## The idea

- **The dial is a sundial and a folding fan.** The screw is its pin, and the screw's shadow is the hand. The fan opens one pleat for each second, 20 in all. Turning time back folds it up, and every shadow in the town turns with it.
- **The sun stays behind the town.** Its shadow turns 154 degrees on the phone and 100 on the desktop, always towards the viewer. So the picture has long shadows from 0 s to 20 s. `town.py` stops if the sun ever comes to the viewer's side.
- **The scale tears at the second of the crash.** The seconds that never came lie loose beside it.
- **The tear uses the town's own language.** Water and sleepers are slits cut in the page. A crash is slits that nobody cut on purpose.
- **The town is seen square on**, from 55 degrees up, through a long lens, so the canal and the tram line run straight across the page like lines on a drawing.

## Cameras

`npm run camera -- looks/white-paper/views.json` holds for both.

| Raised bridge           | Phone      | Desktop     |
| ----------------------- | ---------- | ----------- |
| The plan's plain boxes  | 59 px      | 45 px       |
| The bridge in this look | 78 x 63 px | 92 x 199 px |

The camera check cannot go much above 45 px on the desktop while the town is seen square on. The bridge itself is larger than its boxes, because its two pylons stand on wide feet. `measure=1` prints the size of every part.

The desktop dial lies where the plan has its wind-up key, which this look leaves out. The check does not know that. A phone held sideways has no drawn picture. Live, it uses the plan's own sideways camera, moved a little so that a screw in the mill fits on the screen.

## Make it again

```
node tools/print-moment.ts "the second lift" 12.72 > looks/white-paper/moment.json
blender --background --factory-startup --python looks/white-paper/town.py -- <out folder> phone phone@2x desktop samples=256
```

For another crash, print its moment and add `moment=<file> seconds=7.32 crash=low-crate` or `seconds=13.36 crash=late-boat`. `paper.py` holds the card, `town.py` the town.

## What the browser lacks

The page draws every light itself, so two things are weaker than in the drawn picture.

- **Corner shade** is worked out from what the camera sees, so it is thinner between small parts.
- **Metal.** The drawn screw mirrors the page around it. The live one does not.

## Weak points

- The late boat on the drawn desktop: the red bridge stands in front of much of the amber boat. Live, the desktop has a camera of its own and the boat reads.
- The two that crash are drawn a moment after they touch, tilted by 4 to 13 degrees. The rules end at the touch, so the live look plays that knock itself.
- The desktop fan turns only 104 degrees, so one second is about 13 px of drag at its rim, against 20 px on the phone.
- When the signal points right, its arm lies partly behind the crane on the upright phone. The plan has the same fault.

## Live in the browser

`?look=white-paper` opens it. The code is in `src/white-paper`.

| File                         | What it shows                                                                                   |
| ---------------------------- | ----------------------------------------------------------------------------------------------- |
| `live-moments.jpg`           | Eight moments on the phone: two crashes, a new one, a screw carried, a saved run                |
| `live-beside-drawn.jpg`      | The first crash, at 12.7 s on the phone, drawn on the left and live on the right                |
| `live-desktop.jpg`           | The desktop: a strain, two crashes and a saved run                                              |
| `live-desktop-late-boat.jpg` | The late boat on the desktop, with the camera made for it                                       |
| `live-sideways.jpg`          | The phone held sideways: a strain, two crashes and a saved run                                  |
| `live-before-after.jpg`      | Before and after the last changes: 390 x 844, then 390 x 664, where the screw stood on the tram |
| `live-before-after-wide.jpg` | The same on the phone held sideways and on the desktop, before on the left                      |

### Shadows that do not crawl

The usual shadow map looks from the sun. Its texels turn with the sun, so every edge crawls while time runs. Here the map lies on the page, just as the reader's camera sees the page, and its texels never move. The sun only slants what is drawn into it.

`steady.ts` turns the sun in small steps over a town that stands still, and follows each pixel. A shadow that passes changes a pixel once. A change that goes back is a flicker. The usual way was built too, measured, and taken out again.

| From second | On the page           | From the sun, taken out |
| ----------- | --------------------- | ----------------------- |
| 3           | 7,030 pixels go back  | 40,689 pixels go back   |
| 9           | 11,374 pixels go back | 36,738 pixels go back   |
| 16          | 14,016 pixels go back | 43,458 pixels go back   |

### How it is made

- **Bounced light** comes from a small blurred copy of the lit page. The amber tram warms the white beside it with no painted patch.
- **One tear** serves every crash. It is laid out from the point and direction of the crash, so it also fits a crash after a wrong screw. Its shader costs time, so it is only on while the page is torn.
- **Card, not an unpainted model:** each card has a brown cut edge, folds have a crease, slots and tabs show how the parts hold together, and the plan is printed on the page in thin lines.
- **What rides on a part belongs to it.** The sack on the cart and the crate on the boat shake with it and are knocked with it. They keep their own card, because an amber boat under an amber crate is one lump.
- **With reduced motion** nothing shakes, and the crash and its tear are there at once. A picture then stays the same to the pixel until the player moves something.
- **Fewer pixels on a slow phone.** The look draws up to 2 pixels for each css pixel. When 40 pictures come too slowly it tries 1.5 and then 1.2, and it goes back if that does not help. See `sharpness.ts`.

### Rules that are easy to break

- **The holes stand where a finger can tell them apart.** The signal's is on a bracket half way up its mast and the crane's on a tongue beside its cab. On top of the mast and of the arm, signal and flour cart came within 19 px of each other on a phone. The bridge has a lower post and the flour cart a higher deck for the same reason. `tests/white-paper-holes.test.ts` measures it. The pictures in this folder that Blender drew are older and show the first places.
- **The screw stays 60 px or more from every hole.** The play code gives a finger within 44 px of the screw to the screw. With less room a tap on the tram takes hold of the screw instead. In a short window, such as a phone that shows the bars of its browser, the camera steps back until the words, the town, that gap, the screw and the fan fit below each other.
- **The movers' card is far from white and from amber.** `white-paper-papers.test.ts` measures both. A deeper card is easier to find and harder to tell from a lit part.
- **The dial ends where the fan ends.** Beside it the page is no dial, because the screw and the tram at its station lie closer to the pin than the rim of the fan does. `framing.ts` says so to the play code.
- **A screw in the mill needs room.** It is the highest thing in the town. The camera moves up the page until the screw's head is clear of the game's words in every window, and the fan stays where it was.
- **One plain terrace lies under the words.** A hill step behind them makes them hard to read. `hill` in `town.py` keeps the steps away from there for every tall window.
- **The first colour of the page** is in `first.json`. It is measured from the first picture, so nothing flashes when the town arrives.

### Measured

On a laptop with an RTX 4070 and a small Intel Arc chip, in headless Chrome. The PC did other work at the same time. No real phone was used.

| What                                              | Phone upright | Phone sideways | Desktop |
| ------------------------------------------------- | ------------- | -------------- | ------- |
| First visit                                       | 0.50 MB       | 0.50 MB        | 0.50 MB |
| Ready at 10 Mbit/s                                | 1.3 s         | 1.2 s          | 1.2 s   |
| Town running, 95% of the pictures come within     | 17.2 ms       | 16.9 ms        | 16.8 ms |
| Ready, processor 4 times slower                   | 3.0 s         |                |         |
| 4 times slower, dial turning, half and 95% within | 16.7, 18.1 ms |                |         |
| 4 times slower, town running, half and 95% within | 16.7, 33.4 ms |                |         |
| RTX 4070, all passes of one picture               | 0.91 ms       |                | 0.97 ms |
| Small Intel chip, all passes of one picture       | 11.6 ms       |                | 12.3 ms |

`npm run play` measures the first six rows and `speed.ts` the last two. The first six rows are the worse of two runs. In the better one the slowed phone was ready in 2.6 s, and 95% of its pictures came within 17.0 ms on the dial and 16.8 ms in a run. Its check of an even pace fails in some runs on a full machine, where 95% of the pictures come within 19.5 ms. An empty page and the tin toy do the same in the same minutes. Shadows that turn with the sun are not what costs the most. On the small chip the new shadow map for each picture takes 1.7 ms, the bounced light 0.9 and the page itself 5.6.

### Make it again

```
blender --background --factory-startup --python looks/white-paper/town.py -- models/out live=models/out/white-paper.bin
node looks/white-paper/pack.mjs
node looks/white-paper/trial/shoot.ts <out folder> phone
node looks/white-paper/trial/steady.ts
node looks/white-paper/trial/speed.ts chip=low
node looks/white-paper/trial/passes.ts chip=low
npm run play -- <out folder> look=white-paper
```

`src/white-paper/views.json` holds the live cameras for the upright phone and the desktop. `npm run camera -- src/white-paper/views.json` holds for both.

The camera for a phone held sideways is worked out in `framing.ts`, so the file does not have it. Given to the same check, everything in it holds but one line: the plan's slab of ground runs off the screen. This look draws no slab. Its page goes on past the screen. In a window of 390 x 664 the plan's boxes are 36 to 43 px for five of the parts, under the 44 px the check asks for. A finger still has 44 px around each hole there.

### Still open

- `npm run play` says `FAIL sound: the dial ticks`. The dial does tick: a slow finger from 9 s to 1 s makes 23 clicks. The script gets across this short fan in two or three moves, each move clicks once, and the check wants more than two. `ASKS.md` has the change for it.
- The screw is orange card and does not look like metal.
- The tear's edge is a little rough on the desktop.
