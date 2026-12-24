"""The town cut out of whole blocks, at the places in town/layout.json. All that is not in the plan lies below z = 0, so it hides nothing."""
import json
import math
import os
from pathlib import Path

from solids import arc, ball, block, drum, paint, prism, ribbon, ring, set_sun, stairs, standing, upright

HERE = Path(__file__).parent
TOWN = json.loads((HERE / "../../town/layout.json").resolve().read_text("utf8"))
MOMENT = json.loads(Path(os.environ.get("MOMENT", HERE / "moment.json")).read_text("utf8"))
SECONDS = float(os.environ.get("SECONDS", 12.72))
SUN = (-0.52, -0.92, 0.95)
GROUND = -3.0
LAND = -0.015  # a hair below the ways, so no two tops share a plane

#            from above  its shadow  in the sun  not in the sun
COLOURS = {
    "ground": ("#FF6A8E", "#D42A78", "#FF6A8E", "#D42A78"),
    "low": ("#FF6A8E", "#D42A78", "#FF9DB4", "#3A2BC4"),
    "mid": ("#FF9DB4", "#E04A8A", "#FF9DB4", "#3A2BC4"),
    "town": ("#FFC6D2", "#F0709F", "#FF9DB4", "#3A2BC4"),
    "way": ("#FFF0EA", "#C3B2FF", "#FF9DB4", "#3A2BC4"),
    "rail": ("#3A2BC4", "#24178A", "#3A2BC4", "#24178A"),
    "water": ("#3F6BFF", "#3A2BC4", "#3F6BFF", "#24178A"),
    "white": ("#FFF0EA", "#C3B2FF", "#FFF0EA", "#9A8AF5"),
    "blue": ("#3F6BFF", "#24178A", "#3A2BC4", "#24178A"),
    "rose": ("#FF6A8E", "#D42A78", "#FF6A8E", "#D42A78"),
    "red": ("#FF3B1F", "#B0123F", "#FF3B1F", "#B0123F"),
    "yellow": ("#FFC517", "#F08300", "#FFC517", "#F08300"),
    "amber": ("#FFC517", "#F08300", "#F08300", "#3A2BC4"),
}


def body():
    west, east = TOWN["canal"]["x"]
    line = TOWN["tracks"]["tram"]["points"]
    beach = [p for p in line if p[0] > east] + [(east, line[-1][1])]
    town_side = [(west, line[-1][1])] + [p for p in line if p[0] < west]
    for points in (TOWN["tracks"]["ring"]["points"], beach, town_side):
        ribbon(points, 0, 1.1, GROUND, 0, "way")
        for side in (-0.3, 0.3):
            ribbon(points, side, 0.09, 0, 0.05, "rail")
    y0, y1 = TOWN["tray"]["y"]
    # west bank
    block((-6.6, -4.9), (-2.0, 1.2), (GROUND, LAND), "town")
    block((-6.6, -4.9), (1.1, y1), (GROUND, LAND), "town")
    block((-3.95, -1.55), (-0.35, 0.85), (GROUND, -1.2), "low")
    block((-2.65, -1.75), (-0.2, 0.8), (GROUND, LAND), "town")
    block((-3.95, -1.55), (-2.3, -1.25), (GROUND, -1.2), "low")
    block((-3.5, -2.3), (-2.2, -1.2), (GROUND, LAND), "town")
    block((-4.0, west), (1.7, y1), (GROUND, -0.8), "mid")
    block((-3.05, -2.15), (1.7, 2.85), (GROUND, LAND), "town")
    block((-1.95, -0.85), (1.7, y1), (GROUND, LAND), "town")
    block((-0.7, west), (-1.4, 0.6), (GROUND, LAND), "town")
    stairs((-0.65, west), (0.6, y1), 0, 3, "mid", "+y", GROUND, 0.4)
    block((west - 0.22, west), (y0, y1), (GROUND, 0), "way")
    block((-0.5, west), (y0, -2.4), (GROUND, LAND), "town")
    block((-1.2, west), (-2.5, -1.2), (GROUND, -0.8), "mid")
    # a stair along the south wall
    block((-6.6, -4.9), (-3.85, -2.0), (GROUND, -0.6), "town")
    stairs((-4.9, 0), (-3.85, -3.2), -0.6, 7, "town", "+x", GROUND, 0.3)
    # canal
    block((west, east), (y0, y1), (GROUND, TOWN["canal"]["water"]), "water")
    # east bank
    block((east, east + 0.22), (y0, y1), (GROUND, 0), "way")
    block((2.3, 3.6), (2.35, y1), (GROUND, LAND), "town")
    stairs((2.27, 3.7), (-0.3, 2.35), 0, 3, "mid", "+x", GROUND, 0.4)
    stairs((2.27, 3.4), (y0, -1.3), 0, 4, "mid", "-y", GROUND, 0.5)
    block((3.35, 5.2), (y0, -1.3), (GROUND, LAND), "town")
    block((4.6, 5.2), (-1.35, 1.1), (GROUND, LAND), "town")
    block((4.6, 5.2), (1.0, y1), (GROUND, -0.8), "mid")
    # the front stair, down to the screw
    stairs((5.2, 0), (y0, -2.05), 0, 11, "town", "+x", GROUND)
    # what falls out of the canal runs off over the ground
    block((west, east), (-60, y0), (GROUND, GROUND + 0.02), "water")
    # ground
    block((-80, 80), (-80, 80), (GROUND - 1, GROUND), "ground")


def arch(x, y, z, faces, wide, high, colour):
    half = wide / 2
    prism([(-half, 0), (half, 0), *arc(0, high - half, half, 0, 180, 24)], 0, 0.012, colour, upright((x, y, z), faces))


def buildings():
    at = {b["id"]: b for b in TOWN["buildings"]}
    for y in (1.15, 2.45):
        arch(5.2, y, GROUND, 0, 0.9, 1.75, "rail")
    arch(4.3, -3.5, GROUND, -90, 1.0, 1.9, "rail")
    arch(-5.75, -3.85, GROUND, -90, 0.9, 1.6, "rail")

    x, y, _ = at["bakery"]["at"]
    block((x - 0.55, x + 0.55), (y - 0.85, y + 0.85), (0, 1.3), "rose")
    drum(0, 0, 0.42, -0.6, 0.6, "white", standing((x, y, 1.3), 90) @ standing((0, 0, 0), 0, 90), steps=64)
    for dy in (-0.42, 0.42):
        arch(x + 0.55, y + dy, 0, 0, 0.5, 0.85, "blue")
    arch(x, y - 0.85, 0, -90, 0.55, 0.9, "blue")

    for x, y, foot in ((-6.2, -2.7, -0.6), (-5.5, -3.3, -0.6), (4.9, 1.65, -0.8), (4.9, 2.75, -0.8)):
        drum(x, y, 0.24, foot, foot + 0.78, "blue", top=0)

    x, y, _ = at["station"]["at"]
    block((x - 0.5, x + 0.5), (y - 0.35, y + 0.35), (0, 0.85), "white")
    block((x - 0.57, x + 0.57), (y - 0.42, y + 0.42), (0.85, 1.05), "blue")
    arch(x + 0.5, y, 0, 0, 0.4, 0.65, "blue")
    for dx in (-0.25, 0.25):
        arch(x + dx, y - 0.35, 0, -90, 0.32, 0.6, "blue")

    x, y, _ = at["boat house"]["at"]
    block((x - 0.5, x + 0.5), (y - 0.4, y + 0.4), (0, 0.55), "white")
    drum(0, 0, 0.45, -0.52, 0.52, "blue", standing((x, y, 0.55), 0, 90), steps=64)
    arch(x + 0.5, y, 0, 0, 0.45, 0.6, "blue")
    arch(x, y - 0.4, 0, -90, 0.5, 0.5, "blue")

    x, y, _ = at["harbour light"]["at"]
    drum(x, y, 0.27, 0, 0.45, "white")
    drum(x, y, 0.27, 0.45, 0.8, "blue")
    drum(x, y, 0.27, 0.8, 1.1, "white")
    ball((x, y, 1.1), 0.27, "blue", low=0)

    x, y, _ = at["beach hotel"]["at"]
    block((x - 0.6, x + 0.6), (y - 0.55, y + 0.55), (0, 0.95), "white")
    block((x - 0.6, x + 0.1), (y - 0.55, y + 0.55), (0.95, 1.2), "rose")
    for row in (0.12, 0.54):
        for i in (-1, 0, 1):
            block((-0.11, 0.11), (0, 0.28), (0, 0.012), "blue", upright((x + 0.6, y + i * 0.34, row), 0))
            block((-0.11, 0.11), (0, 0.28), (0, 0.012), "blue", upright((x + i * 0.36, y - 0.55, row), -90))


def key():
    k = TOWN["key"]
    x, y, z = k["at"]
    half = k["size"][2] / 2
    drum(0, 0, 0.36, 0, 0.1, "white", upright((x, y, z), 0))
    block((x, x + 0.55), (y - 0.12, y + 0.12), (z - half, z + half), "yellow")
    for side in (-1, 1):
        ring(x + 0.62, y + side * 0.4, 0.34, 0.15, z - half, z + half, "yellow")


def pill(long, wide):
    r = wide / 2
    return arc(long / 2 - r, 0, r, -90, 90, 24) + arc(r - long / 2, 0, r, 90, 270, 24)


def tram():
    m = MOMENT["tram"]
    place = standing(m["at"], m["faces"])
    prism(pill(1.86, 0.8), 0.05, 0.2, "blue", place)
    prism(pill(2.0, 0.98), 0.2, 0.55, "red", place)
    prism(pill(1.94, 0.92), 0.55, 0.85, "white", place)
    for along in (-0.62, -0.21, 0.21, 0.62):
        block((along - 0.05, along + 0.05), (-0.475, 0.475), (0.55, 0.85), "red", place)
    prism(pill(2.0, 0.98), 0.85, 1.0, "red", place)
    prism(pill(1.2, 0.42), 1.0, 1.15, "red", place)


def flour():
    m = MOMENT["flour"]
    place = standing(m["at"], m["faces"])
    block((-0.7, 0.7), (-0.36, 0.36), (0.05, 0.2), "blue", place)
    block((-0.8, 0.8), (-0.49, 0.49), (0.2, 0.62), "yellow", place)
    if MOMENT["mill"]["sack"]:
        drum(0, 0, 0.38, -0.62, 0.62, "white", place @ standing((0, 0, 0.62), 0, 90), steps=64)


def boat():
    m = MOMENT["boat"]
    place = standing(m["at"], m["faces"])
    hull = [(-0.9, -0.48), (0.25, -0.48), (0.62, -0.3), (0.9, 0), (0.62, 0.3), (0.25, 0.48), (-0.9, 0.48)]
    prism(hull, -0.05, 0.42, "red", place)
    prism([(x * 0.86, y * 0.8) for x, y in hull], 0.42, 0.46, "white", place)
    block((-0.05, 0.4), (-0.28, 0.28), (0.42, 0.85), "white", place)
    drum(0.17, 0, 0.13, 0.85, 1.2, "red", place)


def bridge():
    b = TOWN["bridge"]
    x, y, _ = b["hinge"]
    long = b["deck"]["x"][1] - b["deck"]["x"][0]
    leaf = standing((x, y, 0), 0, MOMENT["bridge"])
    block((0, long), (-0.6, 0.6), (-0.14, 0.0), "yellow", leaf)
    block((0, long), (-0.44, 0.44), (0, 0.012), "way", leaf)
    for side in (-0.3, 0.3):
        block((0, long), (side - 0.045, side + 0.045), (0, 0.05), "rail", leaf)
    half = b["frame"][1] / 2
    for side in (-half, half):
        block((x - 0.1, x + 0.1), (y + side - 0.08, y + side + 0.08), (0, 1.7), "white")
    block((x - 0.1, x + 0.1), (y - half - 0.08, y + half + 0.08), (1.5, 1.7), "white")


def crane():
    c = TOWN["crane"]
    x, y, _ = c["at"]
    drum(x, y, 0.45, 0, 0.7, "white")
    block((x - 0.2, x + 0.2), (y - 0.2, y + 0.2), (0.7, 2.5), "red")
    px, py = c["swing"]["points"][0][:2]
    reach = math.hypot(px - x, py - y)
    jib = standing((x, y, 0), MOMENT["crane"]["faces"])
    block((-0.55, reach + 0.12), (-0.12, 0.12), (2.3, 2.52), "red", jib)
    block((-0.75, -0.35), (-0.26, 0.26), (2.05, 2.6), "white", jib)
    cx, cy, cz = MOMENT["crane"]["crate"]
    size = c["crate"]["size"]
    block((-size[0] / 2, size[0] / 2), (-size[1] / 2, size[1] / 2), (0, size[2] - 0.03), "red", standing((cx, cy, cz)))
    for x_, y_ in ((size[0], 0.16), (0.16, size[1])):
        block((-x_ / 2 - 0.012, x_ / 2 + 0.012), (-y_ / 2 - 0.012, y_ / 2 + 0.012), (0, size[2]), "white", standing((cx, cy, cz)))
    held = math.hypot(cx - x - math.cos(math.radians(MOMENT["crane"]["faces"])) * reach, cy - y - math.sin(math.radians(MOMENT["crane"]["faces"])) * reach) < 0.1
    foot = cz + size[2] if held else 1.75
    block((reach - 0.03, reach + 0.03), (-0.03, 0.03), (foot, 2.3), "white", jib)
    if not held:
        block((reach - 0.13, reach + 0.13), (-0.13, 0.13), (1.55, 1.8), "yellow", jib)


def mill():
    m = TOWN["mill"]
    x, y, _ = m["at"]
    drum(x, y, 0.75, 0, m["height"], "white", top=0.6)
    ball((x, y, m["height"]), 0.6, "blue", low=0, squash=0.85)
    for box in boxes("sail"):
        block((-0.05, 0.05), (0.12, m["sails"]), (-0.03, 0.38), "red", standing(box["at"], box["faces"], 0, box["roll"]))
    ball(m["hub"], 0.17, "yellow")


def boxes(piece):
    return [b for b in MOMENT["boxes"] if b["piece"] == piece]


def signal():
    s = TOWN["signal"]
    x, y, _ = s["at"]
    drum(x, y, 0.26, 0, 0.16, "white")
    drum(x, y, 0.09, 0.16, s["height"], "white")
    ball((x, y, s["height"] + 0.05), 0.15, "red")
    (arm,) = boxes("arm")
    place = standing(arm["at"], arm["faces"], arm["lift"])
    block((0, s["arm"] - 0.3), (-0.05, 0.05), (-0.16, 0.16), "red", place)
    block((s["arm"] - 0.3, s["arm"]), (-0.05, 0.05), (-0.16, 0.16), "yellow", place)


def dial(seconds, front, x, y):
    """A stair of one step a second. It starts at the front, goes round clockwise and ends where the town stopped."""
    r, hole, turn = 2.0, 0.8, 360 / TOWN["clock"]["seconds"]
    at = lambda second: front - turn * second
    height = lambda second: GROUND + 0.45 + 0.08 * second
    drum(x, y, 2.3, GROUND, GROUND + 0.2, "white")
    drum(x, y, 1.0, GROUND, GROUND + 0.3, "rail")
    for second in range(0, 20, 5):
        block((1.98, 2.26), (-0.13, 0.13), (0, 0.36), "blue", standing((x, y, GROUND), at(second)))
    for second in range(TOWN["clock"]["seconds"]):
        end = min(second + 1, seconds) if second < seconds else second + 1
        gone = second < seconds
        ring(x, y, r, hole, GROUND, height(second) if gone else GROUND + 0.45, "amber", start=at(end) + (0 if gone else 1.2), end=at(second) - (0 if gone else 1.2), steps=24)
    middle, angle = (r + hole) / 2, math.radians(at(seconds - 0.45))
    ball((x + math.cos(angle) * middle, y + math.sin(angle) * middle, height(int(seconds)) + 0.44), 0.46, "red")


def screw(x, y):
    foot = GROUND
    drum(x, y, 0.95, foot, foot + 0.3, "white")
    drum(x, y, 0.27, foot + 0.3, foot + 1.9, "blue")
    for i in range(4):
        z = foot + 0.45 + i * 0.32
        drum(x, y, 0.45, z, z + 0.15, "blue")
    top = foot + 1.9
    drum(x, y, 0.72, top, top + 0.26, "blue")
    for side in (0, 180):
        cut = 12
        prism(arc(x, y, 0.72, side + 45 + cut, side + 225 - cut, 40), top + 0.26, top + 0.46, "blue")


def town(view):
    """The town is the same in every view. Only the dial and the screw stand where that screen has room for a thumb."""
    set_sun(SUN)
    for name, colours in COLOURS.items():
        paint(name, *colours)
    body()
    buildings()
    key()
    tram()
    flour()
    boat()
    bridge()
    crane()
    mill()
    signal()
    dial(SECONDS, view["azimuth"], *view["dial"])
    screw(*view["screw"])
