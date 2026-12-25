# One Screw 一根螺絲

A wind-up town runs for up to 20 seconds and ends in an accident. Turn time back on the dial, put your one screw into one moving part at one moment, and that part stops for good. The town runs on, and it ends well or in another accident.

A browser game in Chinese and English, for a finger, a mouse or the keys. It has three accidents and two looks: white paper and night lanterns. The palette button changes the look in the middle of a try. A third look, a tin toy, opens only by its address, `?look=tin`.

| White paper, the first crash                                               | Night lanterns, the first accident saved                                                        | Tin toy, the first accident saved                                            |
| -------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| ![The paper town at its first crash on a phone](docs/look/white-paper.jpg) | ![The harbour at night on a phone, with the first accident saved](docs/look/night-lanterns.jpg) | ![The tin town on a phone, with the first accident saved](docs/look/tin.jpg) |

![The paper town on a desktop, with the first accident saved](docs/look/desktop.jpg)

## Run it

It needs Node 22.18 or later.

```sh
npm install
npx vite        # the page, while you work on it
npm run build   # the page to put on a server, in dist/
npm test        # the rules, the town and the play, without a browser
npm run play    # plays the built page in a hidden browser and saves pictures
```

`npm run play` needs the browser that `npx playwright-core install chromium` downloads. It plays white paper, and `npm run play look=<folder>` plays another look. `?look=<folder>` in the page's address opens one: `white-paper`, `night-lanterns` or `tin`. `?lang=en` or `?lang=zh` chooses the language.

A site that shows the game under a bar of its own gives the bar's height in the CSS value `--bar` on the root element.

## Read on

- [How it plays](docs/PLAY.md): every touch, state, ending and word, the looks and what a new one must offer, and the checks.
- [The town](docs/TOWN.md): the parts, the three accidents, the cameras and the rules.

## Where everything comes from

Everything a player sees or hears is made in this repo. Nothing was downloaded, bought or made by an image or sound model.

| What                                                   | Made by                                                            | Licence                              |
| ------------------------------------------------------ | ------------------------------------------------------------------ | ------------------------------------ |
| Tin toy: models and their baked light, `town.glb`      | `models/town.py`, `tin.py` and `bake.py`, in Blender               | This project's own                   |
| Tin toy: the print on the tin, inside `town.glb`       | `models/print/`                                                    | This project's own                   |
| Tin toy: the table, `wood.webp` and `table-light.webp` | `models/wood.py` and `bake.py`                                     | This project's own                   |
| Tin toy: the room that the tin mirrors, `room.webp`    | `models/room.py`                                                   | This project's own                   |
| White paper: models, `town.glb`                        | `looks/white-paper/town.py`, `paper.py` and `pack.mjs`, in Blender | This project's own                   |
| White paper: the card, its light and its shadows       | `src/white-paper/`, in the browser                                 | This project's own                   |
| Night lanterns: models, still pictures and light       | `models/night-lanterns/` and `looks/night-lanterns/`, in Blender   | This project's own                   |
| Signs over the town: holes, arrows, lamps, the ring    | `signs.ts` of each look, in the browser                            | This project's own                   |
| Every sound                                            | `src/page/sound.ts`, in the browser                                | This project's own                   |
| Letters                                                | The fonts of the player's own device. None is downloaded           | None is passed on                    |
| [three.js](https://threejs.org/) 0.188                 | The only library in the page. [Notices](public/NOTICES.md)         | MIT, with parts under other licences |
