"""A pixel footballer with joints: a small 3D skeleton in any pose and heading, drawn limb by limb.

A pose is a dict of numbers in the player's own frame (pixels: f ahead, r to his right, z up):
feet and hands as (f, r, z), "lean" (f, r) of the shoulders over the hips, "hip" height, "pitch"
degrees he lies back (+) or forward (-), "roll" degrees he lies on his right side, "lift" off the ground."""
import math
import numpy as np
from PIL import Image, ImageDraw

SCALE = 0.56                                                               # the poses' numbers to pixels: a short, stocky man
LEG, ARM, HIP_W, SHOULDER_W, TORSO = 2.9, 2.5, 1.5, 2.9, 5.0
HEADS = {                                                                  # h hair, H its light, s skin, w eye; seen by where he looks
    0: [".hHHh.", "hhhhhh", "hssssh", "swssws", ".ssss."],
    45: [".hHHh.", "hhhhhh", "hhssss", "hswssw", ".sssss"],
    90: [".hHHh.", "hhhhhh", "hhhsss", "hhhsws", ".hhss."],
    135: [".hHHh.", "hhhhhh", "hhhhhs", "hhhhss", ".hhhs."],
    180: [".hHHh.", "hhHhhh", "hhhhhh", "hhhhhh", ".hhhh."]}
STAND = {"footL": (0, -2, 0), "footR": (0, 2, 0), "handL": (0.5, -5, 8), "handR": (0.5, 5, 8), "lean": (0.3, 0), "hip": 9.6, "pitch": 0, "roll": 0, "lift": 0}
P = {                                                                                     # changes laid over STAND
    "ready": {"footL": (0.5, -3.4, 0), "footR": (-0.5, 3.4, 0), "handL": (2.5, -6, 10), "handR": (2.5, 6, 10), "lean": (2.2, 0), "hip": 8.2},
    "sole": {"footL": (5, -1, 2.6), "footR": (-1, 2, 0), "handL": (0, -8, 12), "handR": (-1, 7.5, 11), "lean": (-0.6, 0.8), "hip": 9},          # foot on the ball
    "swivel": {"footL": (4.2, -3.2, 1.6), "footR": (-1.5, 2.5, 0), "handL": (1, -8.5, 13), "handR": (-2, 8.5, 12), "lean": (0.6, 1.8), "hip": 8.4},
    "touch": {"footL": (6.4, -1.2, 1.2), "footR": (-4.6, 1.8, 0.6), "handL": (-4, -5.5, 9), "handR": (4.5, 6, 11), "lean": (1.6, 0), "hip": 9.2},
    "cutL": {"footL": (3.6, -5.4, 0.8), "footR": (-1.6, 5.6, 0), "handL": (0, -8.5, 13), "handR": (0.5, 8.5, 9), "lean": (1.8, -3.0), "hip": 7.6},   # pushes off his right foot
    "cutR": {"footL": (-1.6, -5.6, 0), "footR": (3.6, 5.0, 0.8), "handL": (0.5, -8.5, 9), "handR": (0, 8.5, 13), "lean": (1.8, 3.0), "hip": 7.6},
    "backswing": {"footL": (-7.0, -2.6, 5), "footR": (1.4, 2, 0), "handL": (3.5, -6.5, 12), "handR": (-5, 6.5, 13), "lean": (1.6, 1.0), "hip": 9},
    "strike": {"footL": (8.2, -0.6, 3.6), "footR": (-1, 2, 0), "handL": (-5.5, -6.5, 12), "handR": (5, 7, 11), "lean": (-1.0, 0.6), "hip": 9},
    "lunge": {"footL": (-6.5, -2.2, 0), "footR": (9.6, 1.8, 0.6), "handL": (3, -8, 12), "handR": (-3.5, 8, 10), "lean": (1.4, 0), "hip": 5.4},
    "slide": {"footL": (4.2, -3.0, 1.0), "footR": (10.4, 1.4, 0.8), "handL": (-5.5, -5.5, 1.2), "handR": (-1, 7.5, 9), "lean": (-5.6, -1.4), "hip": 2.4},
    "grab": {"footL": (3.4, -2.6, 0), "footR": (-4.4, 2.6, 0.6), "handL": (9.0, -2.4, 13), "handR": (8.4, 2.8, 12), "lean": (3.4, 0), "hip": 8.6},
    "stumble": {"footL": (-6.0, -2.6, 1.0), "footR": (1.8, 3.4, 0), "handL": (7.6, -4.4, 3), "handR": (6.4, 5.4, 2), "lean": (6.2, 0.6), "hip": 6.4},
    "sprawl": {"footL": (-10.6, -3.0, 0.6), "footR": (-9.6, 3.0, 0.8), "handL": (9.6, -4.2, 0.6), "handR": (8.8, 4.4, 0.6), "lean": (6.6, 0), "hip": 1.8, "flat": 1},
    "dive": {"footL": (-10.4, -1.6, 1.4), "footR": (-8.6, 3.2, 3.6), "handL": (13.0, -1.4, 1.4), "handR": (13.4, 2.2, 3.0), "lean": (7.0, 0), "hip": 2.2, "flat": 1},
    "sit": {"footL": (6.2, -3.0, 0), "footR": (7.6, 2.6, 0), "handL": (-3.6, -4.8, 0.6), "handR": (-3.4, 5.0, 0.6), "lean": (-1.8, 0), "hip": 2.0},
    "kneel": {"footL": (-4.6, -2.2, 0.4), "footR": (3.6, 2.4, 0), "handL": (2.6, -5.0, 3.2), "handR": (3.6, 3.4, 5.6), "lean": (2.6, 0), "hip": 5.2},
    "knees": {"footL": (-5.0, -2.8, 0.4), "footR": (-5.0, 2.8, 0.4), "handL": (2.4, -6.4, 8.5), "handR": (2.4, 6.4, 8.5), "lean": (-2.0, 0), "hip": 4.6},     # sliding on his knees, fists clenched
    "hug": {"footL": (0.6, -2.4, 0), "footR": (-1.4, 2.4, 0), "handL": (5.6, -3.4, 13), "handR": (5.6, 3.4, 13), "lean": (1.4, 0), "hip": 9.4},
    "header": {"footL": (-3.4, -2.4, 0), "footR": (-1.0, 2.4, 0.8), "handL": (3.0, -7.5, 12), "handR": (3.0, 7.5, 12), "lean": (3.0, 0), "hip": 9.6, "lift": 5.0},
    "cheer": {"footL": (0.6, -2.6, 0), "footR": (-0.6, 2.6, 0), "handL": (1.0, -6.6, 24), "handR": (1.0, 6.6, 24), "lean": (-0.4, 0), "hip": 9.8},
    "despair": {"footL": (0.4, -2.4, 0), "footR": (-0.4, 2.4, 0), "handL": (1.2, -3.2, 22), "handR": (1.2, 3.2, 22), "lean": (0.8, 0), "hip": 9.4},
}


def pose(name):
    """A pose by name; "~name" is the same with his other foot."""
    if name.startswith("~"): return mirror(pose(name[1:]))
    return {**STAND, **P.get(name, {})}


def mirror(p):
    flip = lambda q: (q[0], -q[1], q[2])
    return {**p, "footL": flip(p["footR"]), "footR": flip(p["footL"]), "handL": flip(p["handR"]), "handR": flip(p["handL"]), "lean": (p["lean"][0], -p["lean"][1])}


def mix(a, b, k):
    out = {}
    for key in {*a, *b}:
        x, y = a.get(key, 0), b.get(key, 0)
        out[key] = tuple(u + (v - u) * k for u, v in zip(x, y)) if isinstance(x, tuple) or isinstance(y, tuple) else x + (y - x) * k
    return out


def running(phase, speed):
    """The run at a phase (1 = both feet), its reach and lean growing with the speed (m/s)."""
    k, a = min(1.0, speed / 7.0), phase * 2 * math.pi
    reach, lift = 3.0 + 4.6 * k, 1.4 + 3.6 * k
    foot = lambda s: (reach * math.sin(a + s) * (1.0 if math.sin(a + s) > 0 else 1.15), 0, max(0.0, lift * math.cos(a + s)) + (1.2 * k if math.sin(a + s) < -0.6 else 0))
    (lf, _, lz), (rf, _, rz) = foot(0), foot(math.pi)
    return {**STAND, "footL": (lf, -1.7, lz), "footR": (rf, 1.7, rz), "handL": (-0.85 * lf + 1, -5.2, 10 + 1.5 * k + max(0, -lf) * .35), "handR": (-0.85 * rf + 1, 5.2, 10 + 1.5 * k + max(0, -rf) * .35),
            "lean": (0.6 + 2.0 * k, 0), "hip": 9.4 + 0.7 * abs(math.cos(a)) * k}


def _knee(hip, foot, bend, ahead):
    """The joint between two ends of a limb of two equal bones, bent toward ahead (a unit vector)."""
    mid = (hip + foot) / 2; d = np.linalg.norm(foot - hip) / 2
    return mid + ahead * math.sqrt(max(0.0, bend * bend - d * d))


def head(heading):
    """The head that looks nearest to this way, its left-hand views mirrored."""
    turn = (heading + 180) % 360 - 180; rows = HEADS[int(round(abs(turn) / 45)) * 45]
    return rows if turn >= 0 else [r[::-1] for r in rows]


def draw(pose, heading, colors, size=32):
    """RGBA picture of the pose seen from the stand, built of square blocks like a cartridge game's;
    heading in degrees, 0 = down the screen, 90 = right. Returns (picture, the pixel of the ground under his hips)."""
    colors = {"v": colors["j"], **colors}                                  # v: the sleeves
    img = np.zeros((size, size, 4), np.uint8); ox, oy = size // 2, int(size * 0.7)
    h = math.radians(heading); fwd, side = np.array([math.sin(h), math.cos(h), 0.0]), np.array([-math.cos(h), math.sin(h), 0.0])   # screen x, field y (down), up
    k = SCALE; w = lambda p: (fwd * p[0] + side * p[1] + np.array([0, 0, p[2] + pose["lift"]])) * k
    s = lambda q: (ox + q[0], oy + q[1] * 0.7 - q[2])
    def block(q, bw, bh, color):
        x, y = s(q); x, y = int(round(x - bw / 2)), int(round(y - bh)); img[max(0, y):max(0, y + bh), max(0, x):max(0, x + bw)] = (*colors[color], 255)
    def limb(a, b, bw, bh, color):
        n = max(1, int(math.ceil(np.abs(np.array(s(b)) - s(a)).max())))
        for i in range(n + 1): block(a + (b - a) * i / n, bw, bh, color)
    hip = w((0, 0, pose["hip"])); lean = np.array(pose["lean"]) * k; flat = pose.get("flat", 0)
    up = np.array([0, 0, math.sqrt(max(1.0, TORSO ** 2 - (lean ** 2).sum())) * (1 - flat) + flat * 0.8])
    neck = hip + fwd * lean[0] + side * lean[1] + up; axis = (neck - hip) / np.linalg.norm(neck - hip)
    parts = []
    for sgn, foot, hand in ((-1, "footL", "handL"), (1, "footR", "handR")):
        hj = hip + side * sgn * HIP_W; ft = w(pose[foot]); ft = ft + side * sgn * 0.4; reach = ft - hj; L = np.linalg.norm(reach)
        if L > 2 * LEG: ft = hj + reach / L * 2 * LEG
        kn = _knee(hj, ft, LEG, fwd * 0.9 + np.array([0, 0, 0.35]))
        def leg(hj=hj, kn=kn, ft=ft):
            limb(kn, ft, 2, 1, "o"); limb(hj, kn, 2, 1, "s"); limb(hj, hj + (kn - hj) * .55, 3, 2, "p"); block(ft + fwd * .8, 2 if abs(fwd[0]) < .5 else 3, 1, "b")
        parts.append((ft[1] - 0.5, leg))
        sj = neck + side * sgn * SHOULDER_W - axis * 1.2; hd = w(pose[hand]); reach = hd - sj; L = np.linalg.norm(reach)
        if L > 2 * ARM: hd = sj + reach / L * 2 * ARM
        el = _knee(sj, hd, ARM, -fwd * 0.6 + side * sgn * 0.5 - np.array([0, 0, 0.5]))
        def arm(sj=sj, el=el, hd=hd): limb(el, hd, 1, 2, "s"); limb(sj, el, 2, 2, "v"); block(hd, 2, 2, "s")
        parts.append((neck[1] + sgn * side[1] * 3 + (0.3 if flat else 0), arm))
    broad = 4 + int(round(2 * abs(fwd[1])))
    def body():
        limb(hip, neck - axis * 1.5, broad, 3, "j"); limb(hip, hip + axis * .5, broad, 1, "J")
        limb(hip - axis * 1.0, hip - axis * .4, broad, 1, "p")
    parts.append(((hip[1] + neck[1]) / 2, body))
    rows = head(heading); x, y = s(neck + axis * (2.4 if flat else 0.2)); x, y = int(round(x - 3)), int(round(y - (3 if flat else 5)))
    def top():
        for i, r in enumerate(rows):
            for j, c in enumerate(r):
                if c != "." and 0 <= y + i < size and 0 <= x + j < size: img[y + i, x + j] = (*colors[c], 255)
    parts.append((neck[1] + 1.2 if fwd[1] > -0.3 else neck[1] + .9, top))
    for _, paint in sorted(parts, key=lambda p: p[0]): paint()
    return img, (ox, oy)


if __name__ == "__main__":
    c = {"h": (70, 44, 30), "H": (104, 70, 48), "s": (232, 164, 116), "w": (20, 16, 16), "j": (208, 28, 44), "J": (160, 18, 34), "v": (246, 246, 246), "p": (246, 246, 246), "o": (208, 28, 44), "b": (18, 18, 22)}
    names = [n for n in P]; n = 32; sheet = Image.new("RGB", (n * 12, n * 6), (104, 158, 28))
    def put(a, i, j): a = Image.fromarray(a); sheet.paste(a, (n * i, n * j), a)
    for i in range(12): put(draw(running(i / 12, 7), (90, 0, 180)[i // 4], c)[0], i, 0)
    for i in range(12): put(draw(running(0.25, 7), i * 30, c)[0], i, 1)
    for i, name in enumerate(names):
        for q, hd in enumerate((90, 180)): put(draw(pose(name), hd, c)[0], i % 12, 2 + 2 * (i // 12) + q)
    sheet.resize((n * 12 * 4, n * 6 * 4), 0).save("poses.png")
