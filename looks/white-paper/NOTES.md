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

The desktop dial lies where the plan has its wind-up key, which this look leaves out. The check does not know that. A phone held sideways has no picture and no camera of its own here. Square on, the raised bridge would be too small there, so it needs the plan's own sideways camera.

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

- The late boat on the desktop: the red bridge stands in front of much of the amber boat. The tear and the colours carry it, the shape of the boat does not.
- The two that crash are drawn a moment after they touch, tilted by 4 to 13 degrees. The rules end at the touch, so the page has to play that knock itself.
- The desktop fan turns only 100 degrees, so one second is about 13 px of drag at its rim, against 20 px on the phone.
- When the signal points right, its arm lies partly behind the crane on the upright phone. The plan has the same fault.
