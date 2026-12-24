# Living island

A real small island in an open sea in the last hour of sun, seen from a balloon. There is no tray, no table and no toy. Waves break on the rocks, wind lays the grass over, clouds pass below the camera and gulls pass below the clouds.

| File                        | What it shows                         |
| --------------------------- | ------------------------------------- |
| `phone.png`, `phone@2x.png` | The second lift at 12.72 s, 390 x 844 |
| `desktop.png`               | The same moment, 1280 x 800           |

## The idea

- **The dial is a sundial on its own reef in the sea, and the screw is its pin.** The screw's shadow is the hand. The ring of twenty stones turns until the wanted second lies in the shadow. Amber blocks fill the seconds that have run. The empty groove holds sea water. The numbers stand on round stones that stay upright on the screen while the ring turns.
- **One world, not a picture with a control under it.** The dial lies in the same sea as the town. Each screen has its own place for it: below the town on the phone, at the lower left on the desktop.
- **Nature is large, the town is small.** The canal is a strait between two islands. The mountain is worn by a rain simulation. The wind-up key is an old bronze thing on the beach.
- **The moving parts keep the clean, strong colours.** Red tram, yellow flour cart, blue and white boat, orange crane, red signal arm. The houses, the mill and the land are worn and weathered, so the clean colour marks what moves.

## Cameras

`npm run camera -- looks/living-island/views.json` holds for both. The tightest part is the flour cart on the phone, 45 px against the 44 px floor. On the desktop the smallest is 69 px. That tool does not see clouds, trees or tall models, so the late boat (13.36 s) and the low crate (7.32 s) were also drawn in both views and looked at. Nothing covers either crash. A sideways phone has no camera yet.

## Make it again

```
blender --background --factory-startup --python looks/living-island/clouds.py -- phone 160
blender --background --factory-startup --python looks/living-island/clouds.py -- desktop 160
sh looks/living-island/shot.sh phone phone@2x.png 2 192
sh looks/living-island/shot.sh phone phone.png 1 256
sh looks/living-island/shot.sh desktop desktop.png 1 256
```

The clouds come first, because the pictures need them. `shot.sh` writes a relative path next to itself. For another moment, print it with `tools/print-moment.ts`, add `"at_seconds"` to the JSON and give the file as the last argument.

- `land.py` holds coast, mountain, sea, rocks and grass. A change there or in `kit.py` makes the next picture about two minutes slower, because the slow fields are worked out again.
- `town.py` holds houses, moving parts, dial, screw and key. `trim.py` holds the small things on them: roof tiles, gutters, barrels, fences, lamps, rowing boats.
- `air.py` holds clouds, gulls, sheep and people, `light.py` the hour, `grade.py` haze and colour.

## What a browser will lose

- **Soft light between things.** The light that bounces off sand and walls is traced here. For what stands still it can be baked. Moving parts would get one shadow map and flat fill light, so they sit less firmly on the ground.
- **The wear on the paint.** Dirt in the corners, worn edges and cracks in the rock are worked out by the renderer from the shape. A page needs them baked into pictures, and 3 MB buys few large pictures. Close up, walls and rocks will be softer.
- **The sea, partly.** Colour by depth, wave trains, the calm lee and the foam at the shore can be a shader with a small baked map of the shore. True reflections of the island go, and the light on the waves will flicker on a phone unless it is softened.
- **The grass.** About 83,000 blades of grass and wheat let the sun shine through them. A phone gets a painted ground with perhaps a tenth of the blades, and the glow becomes a trick in the shader.
- **The clouds, when the camera moves.** They are flat pictures made for one view. They can drift, but a large turn of the camera shows that they are flat.
- **The amber glow.** Light passes through the amber here. A page gets a bright colour and a soft bloom.
- **What stays:** the shapes, the palette, the low sun with long shadows, the haze, the cloud shadows, the shadow as the hand and the colour curve.

Neither 60 frames a second nor 3 MB has been measured. The scene has about 460,000 triangles in about 2,380 objects. A page must join, repeat or drop most of them.

## Weak points

- On the phone the crane points at the viewer at 12.72 s, so it reads as an orange tower until it swings.
- In grey the town on the phone is still mostly middle tones. The pale rails, the tram and the dial stand out, the houses do not.
- The dial is brighter and simpler than the town, so on the phone the eye goes to it before it goes to the crash.
- The screw stands in front of its own dial. When a number passes behind it, part of that number is hidden, such as the 15 at 7.32 s on the phone.
- The small things (sheep, people, barrels, fence) are only a few pixels on a phone. They give scale and nothing more, and they are the first to cut.
- The phone shows less of the golden hour than the desktop, because it looks down more steeply.
- The rounded shapes of the tram and the boat are still a little like a toy beside the rock.
