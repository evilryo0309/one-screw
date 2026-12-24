# White paper

A town cut and folded from white card, on the plan it was drawn on. There is no tray and no table. A low sun draws everything.

| Colour | What it means                                                           |
| ------ | ----------------------------------------------------------------------- |
| Cream  | The seven parts that move and can take the screw. Houses are white      |
| Black  | The hole for the screw, one on each of the seven                        |
| Amber  | Yours: the dial, the screw and the part under your finger               |
| Red    | The accident: the page tears and is red below, and the thing hit is red |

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

The desktop dial lies where the plan has its wind-up key, which this look leaves out. The check does not know that. A phone held sideways has no drawn picture. Live, it uses the plan's own sideways camera.

## Make it again

```
node tools/print-moment.ts "the second lift" 12.72 > looks/white-paper/moment.json
blender --background --factory-startup --python looks/white-paper/town.py -- <out folder> phone phone@2x desktop samples=256
```

For another crash, print its moment and add `moment=<file> seconds=7.32 crash=low-crate` or `seconds=13.36 crash=late-boat`. `paper.py` holds the card, `town.py` the town.

## What a browser will lose

- **Bounced light.** White card throws light into its own shade, and amber warms the white beside it. Live, the white starts as grey as in `no-bounced-light.jpg`. A pale light from below and a brighter exposure lift it again, but evenly. The warm glow beside the tram becomes a painted patch that moves with it.
- **Corner shade between moving parts.** It can be baked for what stands still, and inside each part, but not where the cart passes the station.
- **Shadow edges that soften with distance.** The sharp edge stays. The soft end of the mill's shadow costs extra work for each pixel and may go on a phone.
- **The tear is cut here with real holes.** Live, each of the three crashes gets its own ready-made tear that is switched on. A crash at any other place, after a wrong screw, needs one general tear that is laid on the page.
- **The tooth of the card and the creases** stay, as one small normal map.

## Weak points

- The late boat on the drawn desktop: the red bridge stands in front of much of the amber boat. Live, the desktop has a camera of its own and the boat reads.
- The two that crash are drawn a moment after they touch, tilted by 4 to 13 degrees. The rules end at the touch, so the page has to play that knock itself.
- The desktop fan turns only 100 degrees, so one second is about 13 px of drag at its rim, against 20 px on the phone.
- When the signal points right, its arm lies partly behind the crane on the upright phone. The plan has the same fault.

## Live in the browser

`?look=white-paper` opens it. The code is in `src/white-paper`. This was a trial of the riskiest part, the shadows, and it works.

| File                         | What it shows                                                |
| ---------------------------- | ------------------------------------------------------------ |
| `live-moments.jpg`           | Phone: 2, 7.3 and 12.7 s, and 19 s of a saved run            |
| `live-beside-drawn.jpg`      | 12.7 s on the phone, drawn on the left and live on the right |
| `live-desktop-late-boat.jpg` | The late boat on the desktop, with the camera made for it    |

### Two ways to cast the shadows

Both cast every shadow live, with the same number of texels and the same soft edge.

- **`page`, kept.** The shadow map lies on the page and its texels never move. The sun only slants what is drawn into it.
- **`turning`, for comparison with `&shadow=turning`.** The usual camera that looks from the sun. Its texels turn with the sun, so every edge crawls.

`steady.ts` turns the sun in small steps over a town that stands still, and follows each pixel. A shadow that passes changes a pixel once. A change that goes back is a flicker.

| From second | `page`                | `turning`             |
| ----------- | --------------------- | --------------------- |
| 3           | 7,050 pixels go back  | 43,582 pixels go back |
| 9           | 10,128 pixels go back | 41,391 pixels go back |
| 16          | 14,148 pixels go back | 46,685 pixels go back |

### What else was tried

- **Bounced light** comes from a small blurred copy of the lit page. The amber tram warms the white beside it with no painted patch.
- **One tear** serves every crash. It is laid out from the point and direction of the crash, so it also fits a crash after a wrong screw. Its shader costs time, so it is only on while the page is torn.
- **With reduced motion** nothing shakes, and the crash and its tear are there at once.
- **Card, not an unpainted model:** each card has a brown cut edge, folds have a crease, and the numbers 0, 5, 10 and 15 stand on the scale.
- **A pass for depth first** was dropped. Drawing the highest cards first does the same for less.

### Measured

On a laptop with an RTX 4070 and a small Intel Arc chip, in headless Chrome. The processor was at 100% with other work all the time, so the slowed numbers are worse than on a quiet machine. No real phone was used.

| What                                        | Phone upright            | Phone sideways | Desktop      |
| ------------------------------------------- | ------------------------ | -------------- | ------------ |
| First visit, without the tin toy's town     | 0.40 MB                  | 0.40 MB        | 0.40 MB      |
| Ready at 10 Mbit/s                          | 3.4 to 4.0 s, once 8.9 s | 1.7 to 1.9 s   | 2.8 to 5.6 s |
| Ready, processor 4 times slower             | 2.7 to 7.3 s             | 3.6 to 9.1 s   | 6.7 to 8.4 s |
| Picture to picture, middle                  | 16.7 ms                  | 16.7 ms        | 16.7 ms      |
| 4 times slower, dial turning, middle        | 16.7 ms                  | 16.7 ms        | 16.7 ms      |
| 4 times slower, town running, middle        | 17 to 33 ms              | 33 ms          | 33 ms        |
| Small Intel chip, all passes of one picture | about 7 ms               |                | about 6 ms   |

The look's own share of a slowed picture is 6 to 8 ms, so 60 pictures a second should fit on a quiet machine. That is still to be shown. `index.html` fetches the tin toy's town for every look today, which makes the first visit 2.44 MB.

### Make it again

```
blender --background --factory-startup --python looks/white-paper/town.py -- models/out live=models/out/white-paper.bin
node looks/white-paper/pack.mjs
node looks/white-paper/trial/shoot.ts <out folder> phone
node looks/white-paper/trial/steady.ts
node looks/white-paper/trial/speed.ts chip=low
npx vite build && node looks/white-paper/trial/page.ts <out folder>
```

### Still open

- The signs for the way a part will go, for a part that was served and for the bridge that strains are not drawn.
- Less shade in corners than in the drawn picture. The hole in the flour sack shows cream where the drawn one shows red. The screw looks less like metal.
- The tear's edge is a little rough on the desktop.
