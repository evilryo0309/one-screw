# The town

One tin town on one tray. A key winds it up, it runs for 20 seconds, and the run ends in an accident. The player turns time back and puts one screw into one moving part at one moment. That part stops for good. The town is saved when nothing crashes and every cart still finishes its job.

This page settles the town before any model is made. The numbers live in `town/layout.json`. The proof is a small simulation in `src/rules`, which knows nothing about drawing or the clock on the wall.

| Phone upright, 390 x 844                                       | Phone sideways, 844 x 390                                          | Desktop, 1280 x 800                                        |
| -------------------------------------------------------------- | ------------------------------------------------------------------ | ---------------------------------------------------------- |
| ![Three crashes in plain boxes, phone upright](plan-phone.jpg) | ![Three crashes in plain boxes, phone sideways](plan-sideways.jpg) | ![Three crashes in plain boxes, desktop](plan-desktop.jpg) |

Each sheet shows the three crashes in the order of the table below: the second lift, the late boat, the low crate. The pictures show plain boxes at the real places, seen by the real cameras. They judge the plan, not the look.

## Moving parts

| Part           | Id       | What it does                                                                    | Its job                              |
| -------------- | -------- | ------------------------------------------------------------------------------- | ------------------------------------ |
| Red tram       | `tram`   | Leaves the beach, waits at the bridge, crosses the canal and the ring           | Bring the passengers to the station  |
| Flour cart     | `flour`  | Waits at the mill for a sack, then goes round the ring                          | Bring the flour to the bakery        |
| Boat           | `boat`   | Waits at the quay for a crate, then passes the bridge                           | Bring the crate to the harbour light |
| Lifting bridge | `bridge` | Opens for the boat, closes for the tram                                         |                                      |
| Harbour crane  | `crane`  | Swings one crate from its pile to the boat                                      |                                      |
| Mill           | `mill`   | Drops the sack that sends the flour cart off                                    |                                      |
| Signal         | `signal` | Its arm picks the flour cart's way: right is the quay way, left is the west way |                                      |

## Where the ways cross

- **The diamond**, at (-1.1, -0.8). The tram line crosses the ring here.
- **The bridge**, at x 0.55 to 2.05. The tram line crosses the canal here.
- **The plate**, at (-1.1, 0.19). The crate swings low over the quay rails here, one metre behind the diamond.

The crane stands at the back edge, at (-1.4, 2.9), and swings on the far side of the rails. So it hides neither the flour cart nor the bridge.

The flour cart starts beside the mill. The quay way takes it past the crane first, and it reaches the bakery at the end. The west way takes it straight down to the bakery first, and the empty cart then goes round the ring back to the mill.

## Rules

- The town moves in steps of 1/50 s. The same screw always gives the same run.
- Every machine has its own cam. A screw stops that cam, and the machine stays as it is.
- A cart with a screw stands still where it is. The others go on and can run into it.
- The tram waits before the bridge until the bridge is flat.
- The boat does not look. It leaves when the crate lands, and it hits the bridge if the leaf is not up at least 90%.
- The signal counts at the moment the flour cart leaves the mill.
- The crane does not start its swing while a cart stands on the plate. It waits, and its cam waits with it.
- The crate hangs low over the rails, and a cart that touches it crashes. Then the crane lifts it over the front of the boat and lets it down into the hold. After it lands, the hook is out of the way.

## Three accidents

Times are in seconds. "Room" is how long the right part stays a right answer.

| Accident        | Left alone                                        | The one answer | When         | Room |
| --------------- | ------------------------------------------------- | -------------- | ------------ | ---- |
| The second lift | Tram and flour cart crash on the diamond at 12.72 | Bridge         | 6.00 to 7.60 | 1.62 |
| The late boat   | Boat hits the bridge at 13.36                     | Flour cart     | 3.72 to 7.34 | 3.64 |
| The low crate   | Flour cart hits the crate at 7.32                 | Signal         | 1.30 to 3.90 | 2.62 |

The search tries all 7 parts at all moments before the crash. In each accident only the part in the table works, and it is never one of the two that crash.

### The second lift

The boat is through the bridge at 5.1. The bridge closes, then opens again at 7.6 for nobody. The tram arrives at 7.6 and has to wait until 10.7. That puts it on the diamond together with the flour cart.

- **Answer:** put the screw in the bridge while it is flat, after the boat and before the second lift. The tram does not wait and crosses long before the cart.
- **Stopping the tram or the flour cart:** its own job is never done. In the last moment they still touch.
- **Screwing the bridge too early:** the boat hits it, or it stays open and the tram never crosses.

### The late boat

The flour cart takes the west way and is done at 3.7. Empty, it rolls on round the ring and stands on the plate when the crane wants to swing. The crate lands 2 s late, the boat leaves late, and the bridge is already closing on it.

- **Answer:** stop the flour cart after the bakery and before the tram line. Its job is done, so nobody misses it.
- **Stopping the bridge while it is up:** the boat gets through, but the tram never crosses.
- **Stopping the flour cart too late:** on the diamond, or just past it, the tram hits it. Further on, the tram gets by, but the cart stands on the plate and the crane never swings.

### The low crate

The signal shows the west way from 1.6, but turns back to the quay way at 3.6. The flour cart leaves at 4.6 and meets the crate over the quay rails. The tram leaves only at 10, so it plays no part.

- **Answer:** hold the signal on the west way, or past the middle of its first turn. The cart goes to the bakery first and passes the crane long after the crate has landed.
- **Stopping the crane:** the boat never gets its crate.
- **Stopping the flour cart:** the bakery never gets its flour.

## The layout file

`town/layout.json` is written by `npm run layout` from `town/plan.ts`. Change the plan, never the JSON. A test fails when the two differ.

- Lengths are metres, and z is up. Zero is the top of the tray. One metre stands for 5 cm of tin.
- x runs from the mill to the sea side. y runs from the front rail to the back.
- three.js has y up, so `[x, y, z]` here is `[x, z, -y]` there. Blender uses the numbers as they are.
- Angles are degrees, counter-clockwise from +x seen from above.
- `at` is the middle of a part's foot. `size` is along, across, high, where along is the way the part `faces`.

| Key                                 | What it holds                                                     |
| ----------------------------------- | ----------------------------------------------------------------- |
| `tray`, `canal`, `key`              | The base, the water and the wind-up key                           |
| `movers`                            | Speed, size, bumpers and routes. A route is a path plus its stops |
| `bridge`, `crane`, `mill`, `signal` | Places, sizes and the two ends of each movement                   |
| `tracks`                            | The middle line of the rails to model, longer than the routes     |
| `buildings`                         | Bakery, station, boat house, harbour light, beach hotel           |
| `views`                             | The three cameras: `phone`, `sideways`, `desktop`                 |

Points on a path are at equal distances, so the place at `s` metres needs no search. `src/rules/path.ts` reads it, and `town/moment.ts` gives the place and angle of every rigid part at one tick. The third number of a point on the crane's swing is the height of the crate's foot.

For a still picture, `node tools/print-moment.ts "the second lift" 9` prints that moment as JSON, with the plain boxes it is made of. At 9 s the bridge is open, the tram waits, the boat is at the light and the mill has just dropped its sack.

## Cameras

All three are plain perspective cameras. The angle of view is vertical.

| View                  | Camera at             | Looks at         | Angle | Town keeps to (px)       | Free for the dial (px) |
| --------------------- | --------------------- | ---------------- | ----- | ------------------------ | ---------------------- |
| `phone`, 390 x 844    | (28.5, -3.87, 32.71)  | (1.32, -0.05, 0) | 24    | x 8 to 382, y 64 to 640  | Bottom, y 640 to 844   |
| `sideways`, 844 x 390 | (9.75, -17.22, 18.68) | (0.98, 1.58, 0)  | 20    | x 60 to 610, y 0 to 390  | Right, x 610 to 844    |
| `desktop`, 1280 x 800 | (8, -15.94, 17.51)    | (0.63, 0.62, 0)  | 24    | x 24 to 1044, y 4 to 776 | Right, x 1044 to 1280  |

The upright phone looks along the long side of the tray, and the other two look across it. The same corner of the tray, sea side and front, is nearest in all three. So one set of models needs its best detail on the same two sides.

On the upright phone the wind-up key sits right above the dial.

The sideways camera has almost nothing to spare. The town fills the whole height, and only the foot of the tray's front wall runs off the bottom. A step closer cuts off a roof, and a step back makes the bridge too small to tap.

## Check a camera

A look may bring its own cameras. This says whether they still show the game:

```
npm run camera                 the plan's own three cameras
npm run camera -- views.json   the cameras in a file
```

```json
{
  "phone": { "at": [26, -6, 34], "fov": 25 },
  "tablet": {
    "screen": [820, 1180],
    "at": [28, -4, 33],
    "lookAt": [1.3, 0, 0],
    "fov": 24,
    "town": { "x": [0, 820], "y": [0, 900] }
  }
}
```

`phone`, `sideways` and `desktop` take whatever you leave out from the plan. A view with another name needs all five keys. `town` is the part of the screen the town must stay in, so what is outside it is free for the dial. The camera has to be a perspective one with z up.

The answer is `holds` or `does not hold` for each view, with one line per question. A line that starts with `FAILS` names the part, the accident and the second. The exit code is 0 when every view holds, 1 when one does not, and 2 when a view lacks a key.

| Question                     | Holds when                                                                                                       |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Is the crash in plain sight? | Both things that crash are at least 70% open and 20 px large, from two seconds before the crash until it happens |
| Is a part ever lost?         | Every part is at least 25% open at any time, in the run left alone and in the run that is saved                  |
| Can a finger hit it?         | Every part has 44 px or more, everywhere it goes                                                                 |
| Is something cut off?        | Every plain box and the edge of the ground stay inside `town` in all three runs left alone                       |

"Open" is the part of a thing's own picture that nothing else covers. "Large" is the side of a square with as many pixels as can be seen of it. In a crash the crane counts as its crate, and the bridge as its leaf.

The check knows only the plain boxes in `town/boxes.ts`. It does not see trees, lamps, smoke, or a model that is larger than its box. So look at a picture of each crash too: 12.72 s, 13.36 s and 7.32 s.

What the plan's own cameras reach, at the worst moment:

| Accident        | Thing       | Phone      | Sideways   | Desktop     |
| --------------- | ----------- | ---------- | ---------- | ----------- |
| The second lift | Red tram    | 86%, 62 px | 82%, 64 px | 82%, 120 px |
| The second lift | Flour cart  | 79%, 57 px | 71%, 48 px | 73%, 90 px  |
| The late boat   | Boat        | 81%, 65 px | 85%, 53 px | 85%, 98 px  |
| The late boat   | Bridge leaf | 84%, 35 px | 93%, 21 px | 94%, 32 px  |
| The low crate   | Flour cart  | 77%, 50 px | 86%, 49 px | 85%, 91 px  |
| The low crate   | Crate       | 98%, 30 px | 96%, 29 px | 97%, 53 px  |

## Tap targets

The number is the shorter side of the box a part covers on the screen, in CSS pixels. For a cart it is the smallest value anywhere on its way. For a machine it is the smaller of its two ends.

| Part                           | Phone | Sideways | Desktop |
| ------------------------------ | ----- | -------- | ------- |
| Red tram                       | 56    | 69       | 129     |
| Flour cart                     | 46    | 45       | 79      |
| Boat                           | 77    | 66       | 119     |
| Lifting bridge                 | 63    | 44       | 79      |
| Harbour crane, without its arm | 53    | 50       | 90      |
| Mill, without its sails        | 76    | 91       | 168     |
| Signal                         | 49    | 47       | 84      |

Parts can overlap on the screen, for example when the tram is on the bridge. A tap should pick the part whose middle is nearest. This is how far away the nearest other part is while an answer is open:

| Answer     | Phone | Sideways | Desktop |
| ---------- | ----- | -------- | ------- |
| Bridge     | 88    | 75       | 140     |
| Flour cart | 80    | 94       | 175     |
| Signal     | 38    | 50       | 92      |

The signal on the upright phone is the tight one: its neighbour is the flour cart at the mill.

## For the models

- Keep each cart and the boat inside the length and width of its `size`. The rules test only those two, so a longer or wider flour cart touches things the rules say it misses.
- The height in `size` is that of the plain box, without a key or a funnel. The tin models stand higher: the tram 1.40 against 1.15, the boat 1.22 against 1.10, the flour cart 1.06 against 1.00. That is fine for the rules, but whatever stands above the box can hide a cart, and `npm run camera` does not see it.
- Keep the buildings at their height. A taller station or light hides a cart.
- Give the bridge its own colour. In red it reads as part of the tram. Its leaf is thin from the side, above all on the sideways phone, so give its edge or its underside a colour that stands out from the water.
- Keep trees and other extras low between the cameras and the rails, above all in front of the diamond, the plate and the bridge.
- Keep the signal's arm large, because the third accident depends on seeing it turn.

## Run it again

| Command                                                                                                                   | What it does                                                                                           |
| ------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| `npm test`                                                                                                                | Rules, three accidents, clearances, tap targets, views, crashes in plain sight                         |
| `npm run types`, `npm run lint`                                                                                           | Type check, formatter and linter                                                                       |
| `npm run prove`                                                                                                           | Prints each accident and its answers, and fails if one is not fair                                     |
| `npm run tap`                                                                                                             | Prints the tap targets                                                                                 |
| `npm run camera`                                                                                                          | Says whether a camera shows the crashes and keeps the parts large enough                               |
| `npm run layout`                                                                                                          | Writes `town/layout.json`                                                                              |
| `npm run models`                                                                                                          | Prints the sheets, bakes every model in Blender, packs them for the page (`BLENDER` names the program) |
| `npm run build`                                                                                                           | Builds the page into `dist/`                                                                           |
| `npm run look`                                                                                                            | Opens the built page headless, saves `docs/look/`, prints bytes, frame times, errors                   |
| `blender --background --factory-startup --python tools/blockout.py -- <moment.json> <phone\|sideways\|desktop> <out.jpg>` | Renders the plain boxes of one `print-moment` file                                                     |

## Not known yet

- Whether the accidents are fun or clear. The proof says they can be solved, not that a person sees why.
- How the taps feel on a real phone. The numbers come from geometry.
- The mill, the crane, the tram and the boat are never an answer in these three. A later accident should use one of them.
- The page does not use the sideways camera yet. A phone held sideways gets the desktop one.
- The pictures in `looks/` were made before the crane and the station moved, so they show the old places.
