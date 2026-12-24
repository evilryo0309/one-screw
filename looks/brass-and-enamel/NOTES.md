# Brass and enamel

A clockmaker's model of the town. The town plate stands on pillars inside a round movement, and the movement's edge is the amber dial.

- **Colours.** What stands still is sage green, bottle green and ivory. What moves carries red or navy. The one screw is blued steel, and nothing else is that bright blue.
- **Metal under enamel.** The canal and the dial are clear colour over an engraved pattern, as on old watch dials. In a browser that is one normal map under a clear coat.
- **The dial.** A full turn is 20 seconds. The index holds the screw and points at the present moment, here 9 s. The red tooth marks the crash at 12.72 s. The numerals stand upright to each camera, so the two views place them differently.

## Pictures

| File                                     | What it is                                           |
| ---------------------------------------- | ---------------------------------------------------- |
| `phone.png`, `desktop.png`               | The look at exact screen size, 390x844 and 1280x800  |
| `phone@2x.jpg`, `desktop@2x.jpg`         | The same at double size, as a sharp screen shows it  |
| `raster-phone.png`, `raster-desktop.png` | The same town with no traced light and nothing baked |

## Run it again

```sh
node tools/print-moment.ts "the second lift" 9 > looks/brass-and-enamel/moment.json
blender --background --factory-startup --python looks/brass-and-enamel/town.py -- phone out.png 1 256
blender --background --factory-startup --python looks/brass-and-enamel/raster.py -- phone out.png
```

The first render on this laptop took 7 minutes. Later ones took under 80 seconds.
