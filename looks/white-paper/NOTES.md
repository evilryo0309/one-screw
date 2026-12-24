# White paper

A town cut and folded from white card, on the plan it was drawn on. There is no tray, no table and no printed colour. A low sun draws everything. Amber is the dial, the screw and the part under your finger, and nothing else. Black is a hole that the screw fits, one on each of the seven moving parts.

| File                               | What it shows                                                                                |
| ---------------------------------- | -------------------------------------------------------------------------------------------- |
| `phone.png`, `phone@2x.png`        | The second lift at 12.72 s, 390 x 844, finger on the tram                                    |
| `desktop.png`                      | The same moment, 1280 x 800                                                                  |
| `other-moments.jpg`                | 2.5 s, 7.3 s and 13.34 s: finger on the mill, on the cart (low crate), on the bridge (late boat) |
| `no-bounced-light.jpg`             | 12.72 s with sun, shadow and corner shade only. The live page starts from here               |

## The idea

- **The dial is a sundial.** The screw stands in its middle and its shadow is the hand. Turn time back and every shadow in the town turns with it. One turn is the whole run.
- **The run is a paper fan.** It opens one pleat for each second, 20 in all. Turning time back folds it up again.
- **The town is seen square on**, from 55 degrees up, through a long lens, so the canal and the tram line run straight across the page like lines on a drawing. The creases are the folds of the plan, A4 at the town's own scale.

## Cameras

`npm run camera -- looks/white-paper/views.json` holds for both. The desktop has nothing to spare: the raised bridge is exactly 44 px. The desktop dial lies in a corner of the area kept for the town, on the sea, where no part ever goes. A phone held sideways has no picture and no camera of its own here. Square on, the raised bridge would be about 25 px there, so it needs the plan's own sideways camera.

## Make it again

```
node tools/print-moment.ts "the second lift" 12.72 > looks/white-paper/moment.json
blender --background --factory-startup --python looks/white-paper/town.py -- <out folder> phone phone@2x desktop samples=256
```

`paper.py` holds the card, `town.py` the town. The light is one sun and a plain pale sky.

## What a browser will lose

- **Bounced light.** White card throws light into its own shade, and amber warms the white beside it. Live, the shaded sides start as dark as in `no-bounced-light.jpg`. A pale light from below lifts them again, but evenly. The warm glow beside the tram becomes a painted patch that moves with it.
- **Corner shade between moving parts.** It can be baked for what stands still, and inside each part, but not where the cart passes the station.
- **Shadow edges that soften with distance.** The sharp edge stays. The soft end of the mill's shadow costs extra work for each pixel and may go on a phone.
- **The tooth of the card and the creases** stay, as one small normal map.

## Weak points

- From 0 to about 4 s, and again near 20 s, the sun stands on the viewer's side. The fronts turn white on white and the picture goes flat, as in the first picture of `other-moments.jpg`. The sun can swing through less than a full turn, or the light can drop a little there.
- White carts among white houses are harder to find than red ones. Movement, the black hole and the amber touch have to do that work.
- When the signal points right, its arm lies partly behind the crane on the upright phone. The plan has the same fault.
- On the desktop the dial is small beside the town.
