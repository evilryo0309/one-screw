# The town

One tin town on one tray. A key winds it up, it runs for 20 seconds, and the run ends in an accident. The player turns time back and puts one screw into one moving part at one moment. That part stops for good. The town is saved when nothing crashes and every cart still finishes its job.

This page settles the town before any model is made. The numbers live in `town/layout.json`. The proof is a small simulation in `src/rules`, which knows nothing about drawing or the clock on the wall.

| Phone, 390 x 844                                        | Desktop, 1280 x 800                                         |
| ------------------------------------------------------- | ----------------------------------------------------------- |
| ![Plain boxes seen by the phone camera](plan-phone.jpg) | ![Plain boxes seen by the desktop camera](plan-desktop.jpg) |

The pictures show plain boxes at the real places, seen by the real cameras. They judge the plan, not the look.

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
- **The plate**, at (-2.23, 1.3). The crate swings low over the north rails here.

The flour cart starts beside the mill. The quay way takes it past the crane first, and it reaches the bakery at the end. The west way takes it straight down to the bakery first, and the empty cart then goes round the ring back to the mill.

## Rules

- The town moves in steps of 1/50 s. The same screw always gives the same run.
- Every machine has its own cam. A screw stops that cam, and the machine stays as it is.
- A cart with a screw stands still where it is. The others go on and can run into it.
- The tram waits before the bridge until the bridge is flat.
- The boat does not look. It leaves when the crate lands, and it hits the bridge if the leaf is not up at least 90%.
- The signal counts at the moment the flour cart leaves the mill.
- The crane does not start its swing while a cart stands on the plate. It waits, and its cam waits with it.
- The crate hangs low during the swing. A cart that touches it crashes. After it lands, the hook is out of the way.

## Three accidents

Times are in seconds. "Room" is how long the right part stays a right answer.

| Accident        | Left alone                                        | The one answer | When         | Room |
| --------------- | ------------------------------------------------- | -------------- | ------------ | ---- |
| The second lift | Tram and flour cart crash on the diamond at 12.72 | Bridge         | 6.00 to 7.60 | 1.62 |
| The late boat   | Boat hits the bridge at 14.96                     | Flour cart     | 3.72 to 7.34 | 3.64 |
| The low crate   | Flour cart hits the crate at 5.98                 | Signal         | 1.30 to 3.90 | 2.62 |

The search tries all 7 parts at all moments before the crash. In each accident only the part in the table works, and it is never one of the two that crash.

### The second lift

The boat is through the bridge at 5.1. The bridge closes, then opens again at 7.6 for nobody. The tram arrives at 7.6 and has to wait until 10.7. That puts it on the diamond together with the flour cart.

- **Answer:** put the screw in the bridge while it is flat, after the boat and before the second lift. The tram does not wait and crosses long before the cart.
- **Stopping the tram or the flour cart:** its own job is never done. In the last moment they still touch.
- **Screwing the bridge too early:** the boat hits it, or it stays open and the tram never crosses.

### The late boat

The flour cart takes the west way and is done at 3.7. Empty, it rolls on round the ring and stands on the plate when the crane wants to swing. The crate lands 1.7 s late, the boat leaves late, and the bridge is already closing on it.

- **Answer:** stop the flour cart after the bakery and before the tram line. Its job is done, so nobody misses it.
- **Stopping the bridge while it is up:** the boat gets through, but the tram never crosses.
- **Stopping the flour cart too late:** on the diamond the tram hits it. On the plate the crane never swings.

### The low crate

The signal shows the west way from 1.6, but turns back to the quay way at 3.6. The flour cart leaves at 4.6 and meets the crate over the north rails.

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
| `views`                             | The two cameras                                                   |

Points on a path are at equal distances, so the place at `s` metres needs no search. `src/rules/path.ts` reads it, and `town/moment.ts` gives the place and angle of every rigid part at one tick.

For a still picture, `node tools/print-moment.ts "the second lift" 9` prints that moment as JSON. At 9 s the bridge is open, the tram waits, the boat is at the light and the mill has just dropped its sack.

## Cameras

Both are plain perspective cameras with a vertical angle of view of 24 degrees.

| View                | Camera at            | Looks at         | Town keeps to (px)        | Free for the dial (px) |
| ------------------- | -------------------- | ---------------- | ------------------------- | ---------------------- |
| Phone, 390 x 844    | (28.5, -3.87, 32.71) | (1.32, -0.05, 0) | x 8 to 382, y 70 to 640   | Bottom, y 640 to 844   |
| Desktop, 1280 x 800 | (8, -15.94, 17.51)   | (0.63, 0.62, 0)  | x 24 to 1044, y 24 to 776 | Right, x 1044 to 1280  |

The phone looks along the long side of the tray, and the desktop looks across it. The same corner of the tray, sea side and front, is nearest in both. So one set of models needs its best detail on the same two sides.

On the phone the wind-up key sits right above the dial.

## Tap targets

The number is the shorter side of the box a part covers on the screen, in CSS pixels. For a cart it is the smallest value anywhere on its way. For a machine it is the smaller of its two ends.

| Part                           | Phone | Desktop |
| ------------------------------ | ----- | ------- |
| Red tram                       | 56    | 129     |
| Flour cart                     | 46    | 79      |
| Boat                           | 77    | 119     |
| Lifting bridge                 | 63    | 79      |
| Harbour crane, without its arm | 49    | 95      |
| Mill, without its sails        | 76    | 168     |
| Signal                         | 49    | 84      |

Parts can overlap on the screen, for example when the tram is on the bridge. A tap should pick the part whose middle is nearest. While an answer is open, the nearest other part on the phone is 72 px away for the bridge, 80 px for the flour cart and 38 px for the signal. The signal is the tight one: its neighbour is the flour cart at the mill.

## For the models

- Keep each part inside its `size`. A bigger flour cart touches things the rules say it misses.
- Keep the buildings at their height. A taller station or light hides a cart on the phone.
- Give the bridge its own colour. In red it reads as part of the tram.
- Keep the signal's arm large, because the third accident depends on seeing it turn.

## Run it again

| Command                                                                                                         | What it does                                                                                           |
| --------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| `npm test`                                                                                                      | Rules, three accidents, clearances, tap targets, views                                                 |
| `npm run types`, `npm run lint`                                                                                 | Type check, formatter and linter                                                                       |
| `npm run prove`                                                                                                 | Prints each accident and its answers, and fails if one is not fair                                     |
| `npm run tap`                                                                                                   | Prints the tap targets                                                                                 |
| `npm run layout`                                                                                                | Writes `town/layout.json`                                                                              |
| `npm run models`                                                                                                | Prints the sheets, bakes every model in Blender, packs them for the page (`BLENDER` names the program) |
| `npm run build`                                                                                                 | Builds the page into `dist/`                                                                           |
| `npm run look`                                                                                                  | Opens the built page headless, saves `docs/look/`, prints bytes, frame times, errors                   |
| `blender --background --factory-startup --python tools/blockout.py -- <moment.json> <phone\|desktop> <out.jpg>` | Renders the plain boxes                                                                                |

## Not known yet

- Whether the accidents are fun or clear. The proof says they can be solved, not that a person sees why.
- How the taps feel on a real phone. The numbers come from geometry.
- The mill, the crane, the tram and the boat are never an answer in these three. A later accident should use one of them.
- In the late boat the tram reaches the station at 19.60, so that run has 0.4 s to spare.
