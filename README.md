# One Screw 一根螺絲

A wind-up town runs for up to 20 seconds and ends in an accident. Turn time back on the dial, put your one screw into one moving part at one moment, and that part stops for good. The town runs on, and it ends well or in another accident.

A browser game in Chinese and English, for a finger, a mouse or the keys. It has three accidents.

| Phone upright, the first crash                                 | Desktop, the first accident saved                               |
| -------------------------------------------------------------- | --------------------------------------------------------------- |
| ![The town at its first crash on a phone](docs/look/phone.jpg) | ![The first accident saved on a desktop](docs/look/desktop.jpg) |

![The third accident saved on a phone held sideways](docs/look/sideways.jpg)

The tin toy in these pictures stands in until the final look is chosen.

## Run it

It needs Node 22.18 or later.

```sh
npm install
npx vite        # the page, while you work on it
npm run build   # the page to put on a server, in dist/
npm test        # the rules, the town and the play, without a browser
npm run play    # plays the built page in a hidden browser and saves pictures
```

`npm run play` needs the browser that `npx playwright-core install chromium` downloads. `npm run play look=<folder>` plays another look, and `?look=<folder>` in the page's address opens it.

## Read on

- [How it plays](docs/PLAY.md): every touch, state, ending and word, what a new look must offer, and the checks.
- [The town](docs/TOWN.md): the parts, the three accidents, the cameras and the rules.

## Where everything comes from

Everything a player sees or hears is made in this repo. Nothing was downloaded, bought or made by an image or sound model.

| What                                                | Made by                                                  | Licence            |
| --------------------------------------------------- | -------------------------------------------------------- | ------------------ |
| Models and their baked light, `town.glb`            | `models/town.py`, `tin.py` and `bake.py`, in Blender     | This project's own |
| The print on the tin, inside `town.glb`             | `models/print/`                                          | This project's own |
| The table, `wood.webp` and `table-light.webp`       | `models/wood.py` and `bake.py`                           | This project's own |
| The room that the tin mirrors, `room.webp`          | `models/room.py`                                         | This project's own |
| Signs over the town: holes, arrows, lamps, the ring | `src/tin/signs.ts`, in the browser                       | This project's own |
| Every sound                                         | `src/page/sound.ts`, in the browser                      | This project's own |
| Letters                                             | The fonts of the player's own device. None is downloaded | None is passed on  |
| [three.js](https://threejs.org/) 0.188              | The only library in the page                             | MIT                |
