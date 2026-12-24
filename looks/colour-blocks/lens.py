"""One parallel camera per screen, from cameras.json.

python lens.py views.json   writes them for `npm run camera -- views.json`. The tool knows only perspective cameras,
so each one is put 3 km away behind a very long lens. That moves nothing in the town by more than about a pixel.
"""
import json
import math
import sys
from pathlib import Path

CAMERAS = json.loads((Path(__file__).parent / "cameras.json").read_text("utf8"))


def axes(view):
    a, e = math.radians(view["azimuth"]), math.radians(view["elevation"])
    right = (-math.sin(a), math.cos(a), 0)
    up = (-math.sin(e) * math.cos(a), -math.sin(e) * math.sin(a), math.cos(e))
    back = (math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))
    return right, up, back


def middle(view):
    """The point in the middle of the screen, on the plane of `sees`."""
    right, up, _ = axes(view)
    (w, h), (px, py), scale = view["screen"], view["at"], view["pixelsPerMetre"]
    return [view["sees"][i] + right[i] * (w / 2 - px) / scale + up[i] * (py - h / 2) / scale for i in range(3)]


def far_away(view, metres=3000):
    look, (_, _, back) = middle(view), axes(view)
    return {
        "screen": view["screen"],
        "at": [look[i] + back[i] * metres for i in range(3)],
        "lookAt": look,
        "fov": math.degrees(2 * math.atan(view["screen"][1] / 2 / view["pixelsPerMetre"] / metres)),
        "town": view["town"],
    }


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps({name: far_away(view) for name, view in CAMERAS.items()}))
