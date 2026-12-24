# Colour blocks

The town cut out of whole blocks and painted in five colours: hot pink, ultramarine, white, red and yellow. No texture, no soft light, no perspective. The town stands on deep walls with stairs and arches, and the canal runs off over the ground.

| File                        | What it shows                                                                                 |
| --------------------------- | --------------------------------------------------------------------------------------------- |
| `phone.png`, `phone@2x.png` | The second lift at 12.72 s, 390 x 844                                                         |
| `desktop.png`               | The same moment, 1280 x 800                                                                   |
| `other-crashes.jpg`         | The low crate at 7.32 s on a phone, then the late boat at 13.34 s on a phone and on a desktop |

## The idea

- **Colour is the rule.** Red and yellow move. White, pink and blue stand still. The screw is blue, because it makes a thing stand still. In the game, a part that is screwed down can turn blue.
- **The dial is a round stair**, one amber step for each second, 20 in all. It climbs from the front, clockwise, and ends in a cliff where the town stopped. The red ball on the last step is the handle. Pull it back down the stair to turn time back.
- **Everything that is not in the plan lies below the ways**, so the stairs, wells and arches cannot hide a moving part.
- **Four flat colours for each paint**: from above and from the side, in the sun and out of it. One sun and one hard shadow choose between them. There is no other light.

## Cameras

Both are parallel, from 45 degrees up. `npm run camera -- looks/colour-blocks/views.json` holds for both. That tool knows only perspective cameras, so `lens.py` puts each one 3 km away behind a very long lens, which moves nothing in the town by more than a pixel.

## Make it again

```
node tools/print-moment.ts "the second lift" 12.72 > looks/colour-blocks/moment.json
python looks/colour-blocks/lens.py looks/colour-blocks/views.json
blender --background --factory-startup --python looks/colour-blocks/shoot.py -- phone <out.png> 2
```

For another moment, set `MOMENT` to its file and `SECONDS` to its time. `solids.py` holds the paint and the blocks, `town.py` the town, `cameras.json` the two cameras.

## What a browser will lose

This was tried, not guessed. A throwaway three.js page drew the same models with one small shader and one 4096 shadow map, in a hidden browser.

- **The edges of shadows and thin lines.** Under 1% of the pixels changed clearly, nearly all in lines one or two pixels wide. Nothing else was lost.
- 53,000 triangles, 183 draws, 1.1 MB of models (0.3 MB zipped) without three.js or sound. It kept 60 frames a second on a laptop with a strong graphics card. **No phone was tried.** A phone may need a smaller shadow map, and its shadow edges would then be rougher.

## Weak points

- A phone held sideways has no camera. 32 parallel ones were tried, and none passed the camera tool.
- The upright phone is turned only 10 degrees, so the "impossible building" shows much better on a desktop.
- Blue and pink stripes crowd the middle of the phone picture, and the crane is seen along its arm there.
- The dial may read as a round stair first and as a dial second. Early in the run it is almost flat, and only the ball marks the time.
- The colours are loud. They leave little room for a quiet or sad moment.
