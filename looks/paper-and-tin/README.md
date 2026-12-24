# Look: paper and tin

A tin toy town, printed like a picture book, standing on a painted page. A sketch to choose by, not the final models.

| File                                                 | What it is                                      |
| ---------------------------------------------------- | ----------------------------------------------- |
| `picture-phone.png`, `picture-desktop.png`           | The two pictures, 390 x 844 and 1280 x 800      |
| `picture-phone@2x.png`, `picture-desktop@2x.png`     | The same pictures for a sharp screen            |
| `paint/brush.js`, `paint/sheets.js`, `paint.mjs`     | The brush, and every sheet it paints            |
| `build.py`                                           | The models, made from `town/layout.json`        |
| `grade.py`                                           | Shade tint, pen strokes in the shade, ink lines |
| `weigh.mjs`                                          | Weighs the painted sheets as WebP               |

## Rules of the look

- A part and the place it must reach share a colour: red tram and station, yellow cart and bakery, blue boat and harbour light.
- Moving parts wear full colour. Trees, hotel and boat house are quieter, and the page is the palest.
- The dial and the one screw lie on the page as real things, in the strip the plan keeps free.

## Run it again

From the repo root, with `PLAYWRIGHT_FROM` set to the `file:///` address of a `package.json` that has Playwright:

```sh
mkdir -p looks/paper-and-tin/work
node tools/print-moment.ts "the second lift" 9.2 > looks/paper-and-tin/work/moment.json
node looks/paper-and-tin/paint.mjs
blender --background --factory-startup --python looks/paper-and-tin/build.py -- phone 4 48
blender --background --factory-startup --python looks/paper-and-tin/grade.py -- phone 4
```

For the other picture, use `desktop 4 32` and `desktop 4`.
