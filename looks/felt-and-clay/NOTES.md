# Felt and clay

A small film set, made by hand. The town is two stuffed felt cushions sewn with blanket stitch. The canal between them is knitted, and the ball of yarn it is knitted from lies in the hills. Behind the set hangs a painted cloth with a felt sun and cotton clouds on threads.

| File                        | What it shows                                                                                                  |
| --------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `phone.png`, `phone@2x.png` | The second lift at 12.72 s, 390 x 844                                                                          |
| `desktop.png`               | The same moment, 1280 x 800                                                                                    |
| `other-crashes.jpg`         | The late boat at 13.36 s and the low crate at 7.32 s, desktop and phone. The dial hand was not moved for these |

## The idea

- **Soft things stand still, clay things move.** The land is pale felt. The moving parts are thumb-pressed clay in full colour.
- **Only the dial and the screw are metal**, so they are the only things that shine. The dial leans on a small pillow to face the player. The screw waits in a pin cushion.
- **The camera is low**, about 34 degrees up, with a wider lens than the first three looks, so there is a horizon, hills and a sky.
- A warm low light behind the set makes the edges of the wool glow. A weaker lamp in front shows the faces.

## Cameras

`npm run camera -- looks/felt-and-clay/views.json` holds for both. The tightest numbers are the flour cart: 47 px to tap on the phone, and 73% open before the second lift on the desktop, where 70% is the limit. A phone held sideways has no picture and no camera of its own here.

## Make it again

```
node tools/print-moment.ts "the second lift" 12.72 > looks/felt-and-clay/moment.json
blender --background --factory-startup --python looks/felt-and-clay/shoot.py -- phone phone.png 1 160
```

The two numbers are the scale and the samples. `kit.py` holds the materials and shapes, `town.py` the town, `stage.py` the hills, light, dial and screw.

## What a browser will lose

- **The loose wool.** The pictures hold about 1.7 million real hairs. Live, they become a few see-through shells or a painted fuzz texture. Edges of hills, pompoms and cotton get smoother, and this is the biggest loss.
- **Light inside things.** Glow through cotton, clay and amber has to be faked with colour.
- **Soft light between things.** It can be baked for what stands still. Moving parts get one simple shadow.
- **The size.** About 2 million triangles here. Knitted stitches, tiles and thumb marks must become normal maps on simple shapes to fit 3 MB.
- **The blur** of the far hills can be baked into them.

## Weak points

- Most of the charm is in the surface, so this look loses more on the way to a browser than the flat ones.
- The set is busy. On the phone the signal arm lies over the mill, and the crane points at the viewer at 12.72 s.
- The bridge post stands in front of the tram on the desktop.
- On the phone the dial's cloth reaches 10 to 20 px from the bottom edge, close to the system bar.
- Pastel light keeps the contrast low. In strong sun outdoors the cream track on lilac may be hard to read.
