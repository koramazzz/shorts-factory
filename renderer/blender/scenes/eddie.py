"""eddie (prototype): Eddie Gaedel's one time at bat, 1951, first half: from the birthday cake to the hole in the rule. A low
summer sun behind the men, dust in the air. eddie_2.py is the second half, on the same film set. Every face is invented."""
import math

import bpy

from lib import draw, film, mesh, poses, uniform
from lib import person as people
from lib.figure import Figure
from lib.film import aim, bake, blink, dark_world, haze, on_clock, shot
from lib.motion import ease, facing_deg, lerp, lerp3
from lib.nodes import material
from lib.person import fabric
from lib.snow import LOOK as MOTES, Snowfall
from lib.timing import progress
from sports import baseball

CFG = {
    "collar": {"half_wide": 0.042, "below": 0.862},      # the skin under a jersey, in body heights
    "world": ((0.60, 0.70, 0.86), 0.30), "haze": {"density": 0.0035, "anisotropy": 0.60, "color": (1.0, 0.86, 0.66), "boxM": (170.0, 170.0, 30.0)},
    "back": {"color": (1.0, 0.80, 0.54), "sizeM": 1.6, "spotDeg": 62.0}, "warm": {"color": (1.0, 0.90, 0.78), "sizeM": 1.4, "spotDeg": 75.0}, "fStop": 2.2,
    "sun": {"from": (-60.0, -34.0, 34.0), "strength": 2.6, "color": (1.0, 0.78, 0.52), "angleDeg": 1.2},
    "motes": {"count": 5200, "sizeM": (0.0012, 0.0036), "fallMs": 0.05, "driftMs": 0.35, "glow": 1.6, "color": (1.0, 0.86, 0.62)},
    "heights": {"eddie": 1.0922, "big": 1.88, "owner": 1.83, "umpire": 1.80, "manager": 1.80, "cain": 1.83, "catcher": 1.83},
    "box": (-0.80, 0.216), "away": (0.0, 160.0, 0.0),
    "zone": {"look": {"color": (1.0, 0.55, 0.05), "strength": 3.0, "alpha": 0.13}, "edge": {"color": (1.0, 0.55, 0.06), "strength": 5.0, "alpha": 1.0},
             "deepM": 0.012, "edgeM": 0.0045, "armpit": 0.10, "knee": 0.035},      # below the shoulder joint and above the knee joint, for a man of 1.85 m
    "cake": {"at": (0.0, 7.5), "tiers": [(0.98, 0.85), (0.72, 0.68), (0.47, 0.57)], "dots": 34, "dotM": 0.045, "icing": (0.86, 0.80, 0.74), "trim": (0.62, 0.16, 0.14), "cartM": 0.16},
    "inside": {"at": (-150.0, 0.0), "radiusM": 0.62, "highM": 1.9, "slit": (0.045, 0.62)},
    "bench": {"at": (-5.2, -16.4), "size": (3.4, 0.34, 0.05), "highM": 0.44},
}
E = CFG["heights"]["eddie"]
INSIDE, CAKE, BENCH = CFG["inside"]["at"], CFG["cake"]["at"], CFG["bench"]["at"]
RAIL = (4.0, -9.0)                                       # where the owner stands
TALL = (0.4, 5.0)                                        # where Eddie stands between two teammates
SHOTS = on_clock([
    shot("cake", 3.3, ((3.0, 15.2, 0.75), (2.3, 13.6, 0.85)), ((0.0, 7.5, 1.35), (0.0, 7.5, 1.28)), 27.0, ((-7.0, -9.0, 12.0), 40000.0), ((6.0, 15.0, 5.0), 1500.0), focus=(0.0, 6.8, 1.3)),
    shot("inside", 4.4, ((INSIDE[0] + 0.30, INSIDE[1] + 1.55, 0.98), (INSIDE[0] + 0.22, INSIDE[1] + 1.35, 0.98)), ((*INSIDE, 1.0), (*INSIDE, 1.0)), 13.0, ((INSIDE[0] - 1.6, INSIDE[1] - 5.0, 3.2), 0.0), ((INSIDE[0] + 4.0, INSIDE[1] + 0.9, 1.25), 2600.0), face=("eddie", 0.02)),
    shot("pop", 2.4, ((1.7, 12.9, 1.35), (1.5, 12.4, 1.45)), ((0.0, 7.5, 2.15), (0.0, 7.5, 2.30)), 24.0, ((-6.0, -7.0, 11.0), 38000.0), ((4.0, 13.0, 4.5), 1300.0), focus=(0.0, 7.4, 2.6)),
    shot("tall", 5.1, ((0.75, 8.6, 0.88), (0.95, 10.4, 1.20)), ((TALL[0], TALL[1], 0.86), (TALL[0], TALL[1], 1.12)), 21.0, ((-7.0, -10.0, 9.0), 36000.0), ((4.0, 12.0, 1.9), 1700.0), focus=(*TALL, 0.95)),
    shot("loser", 2.7, ((-3.2, -13.4, 0.95), (-3.5, -13.7, 0.98)), ((BENCH[0], BENCH[1], 0.82), (BENCH[0], BENCH[1], 0.84)), 21.0, ((-13.0, -14.0, 7.0), 9000.0), ((-2.0, -11.0, 3.0), 420.0)),
    shot("empty", 2.6, ((1.8, -3.4, 0.9), (1.2, -4.0, 0.9)), ((-4.2, -17.0, 3.9), (-4.4, -17.0, 3.8)), 40.0, ((-12.0, -30.0, 15.0), 60000.0), ((-1.0, -9.0, 4.0), 500.0), focus=(BENCH[0], BENCH[1], 1.0)),
    shot("owner", 4.1, ((RAIL[0] - 1.05, RAIL[1] + 2.35, 1.20), (RAIL[0] - 0.85, RAIL[1] + 2.05, 1.26)), ((*RAIL, 1.66), (*RAIL, 1.66)), 12.0, ((RAIL[0] - 6.0, RAIL[1] - 3.0, 6.0), 9000.0), ((RAIL[0] + 1.6, RAIL[1] + 3.2, 2.5), 420.0), face=("owner", 0.05)),
    shot("zone", 6.6, ((1.85, 3.7, 1.15), (1.45, 3.2, 1.08)), ((-0.42, 0.1, 1.00), (-0.40, 0.15, 0.98)), 30.0, ((-7.0, -7.0, 8.0), 30000.0), ((3.5, 4.5, 3.0), 900.0), focus=(-0.3, 0.216, 1.0)),
    shot("small", 4.4, ((1.45, 3.1, 0.80), (1.15, 2.7, 0.72)), ((-0.50, 0.15, 0.70), (-0.42, 0.18, 0.62)), 30.0, ((-7.0, -7.0, 8.0), 30000.0), ((3.5, 4.5, 3.0), 900.0), focus=(-0.5, 0.216, 0.8)),
])
CLOTH = {   # two neutral wool uniforms, nobody's real colours
    "home": {"jersey": (0.62, 0.58, 0.50), "pants": (0.62, 0.58, 0.50), "sleeves": (0.16, 0.055, 0.035), "socks": (0.14, 0.05, 0.035), "stripe": (0.13, 0.035, 0.025), "gloves": (0.012, 0.011, 0.010), "cap": (0.12, 0.035, 0.025),
             "pins": {"jersey": ((0.20, 0.07, 0.05), 26, 0.07), "pants": ((0.20, 0.07, 0.05), 17, 0.07)}},
    "away": {"jersey": (0.30, 0.31, 0.32), "pants": (0.30, 0.31, 0.32), "sleeves": (0.03, 0.04, 0.075), "socks": (0.03, 0.04, 0.075), "stripe": (0.03, 0.04, 0.08), "gloves": (0.012, 0.011, 0.010), "cap": (0.025, 0.032, 0.065)}}
FOLDS = {"jersey": 0.015, "pants": 0.016, "sleeves": 0.006, "socks": 0.004, "stripe": 0.006, "gloves": 0.002}
STRIPES = {"socks": (0.135, 0.150), "sleeve": (0.44, 0.47), "seam": 2.0, "glove": 0.97, "armR": 0.085, "placket": 0.0050, "collar": 0.846}
SKIN = {"player3": (0.105, 0.045, 0.026)}                # bare hands, where they are not DEFAULT_SKIN
DEFAULT_SKIN = (0.60, 0.36, 0.25)
SIT = {"hip_l": (-88, -9, 0), "hip_r": (-88, 9, 0), "knee_l": (86, 0, 0), "knee_r": (86, 0, 0), "waist": (44, 0, 0), "neck": (22, 0, 0), "shoulder_l": (-48, -4, 0), "shoulder_r": (-48, 4, 0), "elbow_l": (-52, 0, 0), "elbow_r": (-52, 0, 0)}
CROSSED = {"_l": (-0.074, -0.131, 0.665), "_r": (0.080, -0.153, 0.636)}
ELBOWS = {"_l": (1.0, 0.1, -0.4), "_r": (-1.0, 0.1, -0.4)}
TINTS = {"owner": {"clothes": (2.6, 2.45, 2.2, 0.0), "hair": (4.2, 2.3, 1.1), "brows": (1.0, 0.7, 0.45)}, "umpire": {"clothes": (0.5, 0.5, 0.55, 0.2), "hair": (2.0, 2.0, 2.0)}, "manager": {"hair": (2.4, 2.4, 2.4)},
         "eddie": {"hair": (0.55, 0.45, 0.38)}, "cain": {"hair": (0.8, 0.55, 0.4)}, "cain-suit": {"hair": (0.8, 0.55, 0.4), "clothes": (0.55, 0.55, 0.62, 0.2)}}


def walk(metres, height, amount=0.42):
    """The pose of a man of this height who has walked so far."""
    return poses.mix(poses.STAND, poses.sprint(metres / (poses.STRIDE_M * height / 1.85 * 0.5)), amount)


def wool(name, color):
    return material(name, lambda g: g.principled(Base_Color=(*color, 1), Roughness=0.95, Sheen_Weight=0.5, Normal=(g.bump((g.noise(g.coords(), 700.0, 3.0), 0), 0.5, 0.0012), "Normal")))


def player(name, height, cloth, person, tints=None):
    """A ballplayer of the day: loose wool, bare hands, a cap."""
    fig = Figure(name, height, outfit=baseball.FLANNEL, person=person, tints=tints or TINTS.get(person))
    bare = material("bare hands", lambda g: g.principled(Base_Color=(*SKIN.get(person, DEFAULT_SKIN), 1), Roughness=0.55, Subsurface_Weight=0.1))
    uniform.wear(fig, cloth, CLOTH[cloth], FOLDS, STRIPES, hands=bare)
    uniform.tuck(fig, **CFG["collar"])
    baseball.belt(fig, fabric("belt leather", (0.015, 0.011, 0.009)))
    fig.cap = baseball.cap(fig, wool(f"{cloth} cap", CLOTH[cloth]["cap"]))
    return fig


class Zone:
    """The strike zone over the plate, a pane of light as high as the batter makes it."""

    def __init__(self):
        Z, w = CFG["zone"], baseball.DIMENSIONS["plateWidthM"]
        self.pane = mesh.box("zone", (0.0, 0.0, 0.0), (w, Z["deepM"], 1.0), draw.glow("zone", Z["look"]))
        edge = draw.glow("zone edge", Z["edge"])
        self.rails = [mesh.box(f"zone rail {i}", (0.0, 0.0, 0.0), (w + 2 * Z["edgeM"], Z["edgeM"] * 2, Z["edgeM"]), edge) for i in range(2)]
        self.posts = [mesh.box(f"zone post {i}", (0.0, 0.0, 0.0), (Z["edgeM"], Z["edgeM"] * 2, 1.0), edge) for i in range(2)]

    def between(self, low, high, shown=1.0):
        """From low to high (m); shown 0..1 opens it from the middle."""
        w, y = baseball.DIMENSIONS["plateWidthM"], baseball.DIMENSIONS["plateWidthM"] / 2
        mid, tall = (low + high) / 2, max(1e-4, (high - low) * shown)
        for obj in (self.pane, *self.posts):
            obj.scale.z = tall
        self.pane.location = (0.0, y, mid) if shown > 0 else CFG["away"]
        for i, obj in enumerate(self.posts):
            obj.location = ((2 * i - 1) * w / 2, y, mid) if shown > 0 else CFG["away"]
        for i, obj in enumerate(self.rails):
            obj.location = (0.0, y, mid + (i - 0.5) * tall) if shown > 0 else CFG["away"]

    def of(self, fig, shown=1.0):
        """The zone the rule gives this batter as he stands: from the top of his knees to his armpits."""
        Z, k = CFG["zone"], fig.h / 1.85
        z = lambda joint: (fig.position(f"{joint}_l")[2] + fig.position(f"{joint}_r")[2]) / 2
        self.between(z("knee") + Z["knee"] * k, z("shoulder") - Z["armpit"] * k, shown)

    def targets(self):
        return [(o, ("location", "scale")) for o in (self.pane, *self.rails, *self.posts)]


class Cake:
    """The seven-foot birthday cake on its cart; its lid lifts off."""

    def __init__(self):
        C = CFG["cake"]
        icing = material("icing", lambda g: g.principled(Base_Color=(*C["icing"], 1), Roughness=0.42, Subsurface_Weight=0.25, Normal=(g.bump((g.noise(g.coords(), 9.0, 4.0), 0), 0.5, 0.012), "Normal")))
        trim = material("trim", lambda g: g.principled(Base_Color=(*C["trim"], 1), Roughness=0.4, Subsurface_Weight=0.1))
        self.root, (x, y) = mesh.link(bpy.data.objects.new("cake", None)), (0.0, 0.0)
        parts = [mesh.box("cart", (x, y, C["cartM"]), (2.3, 2.3, 0.20), fabric("cart", (0.30, 0.27, 0.23), 0.01))]
        z = C["cartM"] + 0.10
        for i, (r, h) in enumerate(C["tiers"]):
            tier = mesh.lathe(f"tier {i}", [(0.0, r), (h - 0.04, r), (h - 0.01, r - 0.02), (h, r - 0.05), (h, 0.0)], 96, icing)
            tier.location = (x, y, z); parts.append(tier)
            n = int(C["dots"] * r)
            for ring, up in enumerate((0.02, h - 0.03)):
                for j in range(n):
                    a = 2 * math.pi * (j + 0.5 * ring) / n
                    dot = draw.sphere(f"dot {i} {ring} {j}", C["dotM"], trim if ring else icing, 8, 12)
                    dot.location = (x + r * math.cos(a), y + r * math.sin(a), z + up); parts.append(dot)
            z += h
        self.top = z
        r = C["tiers"][-1][0]
        self.lid = mesh.lathe("lid", [(0.0, 0.0), (0.0, r + 0.01), (0.03, r + 0.01), (0.05, r - 0.04), (0.05, 0.0)], 96, icing)
        for i in range(9):                               # the candles
            a = 2 * math.pi * i / 9
            stick = mesh.lathe(f"candle {i}", [(0.0, 0.0), (0.0, 0.016), (0.20, 0.016), (0.20, 0.0)], 12, trim)
            stick.location, stick.parent = (0.33 * math.cos(a), 0.33 * math.sin(a), 0.05), self.lid
        for part in (*parts, self.lid):
            part.parent = self.root

    def lift(self, k, here=True):
        """The lid from shut (0) to thrown off behind (1); here: whether the cake is on the field."""
        self.root.location = (*CFG["cake"]["at"], 0.0) if here else CFG["away"]
        x = y = 0.0
        self.lid.location = (x - 1.6 * k, y - 1.3 * k, self.top + 2.2 * k - 2.6 * k * k)
        self.lid.rotation_euler = (math.radians(70 * k), math.radians(-150 * k), 0.0)

    def targets(self):
        return [(self.root, ("location",)), (self.lid, ("location", "rotation_euler"))]


class Film(film.Film):
    shots, look = SHOTS, CFG

    def set(self):
        people.LOOK["snow"]["amount"] = 0.0              # it is August
        baseball.field(); baseball.outfield_stands()
        dark_world(*CFG["world"]); haze(CFG["haze"])
        S = CFG["sun"]
        sun = bpy.data.lights.new("sun", "SUN"); sun.energy, sun.color, sun.angle = S["strength"], S["color"], math.radians(S["angleDeg"])
        aim(mesh.link(bpy.data.objects.new("sun", sun)), S["from"], (0.0, 0.0, 0.0))
        MOTES["flakes"].update(CFG["motes"]); self.motes = Snowfall()
        self.crowds = [o for o in bpy.data.objects if o.name.startswith("crowd")]
        self.zone, self.ball = Zone(), baseball.ball()

    def air(self, t, at):
        self.motes.update(t, at)

    def cast(self):
        H = CFG["heights"]
        self.cake = Cake()
        self._inside()
        x, y = BENCH; B = CFG["bench"]
        mesh.box("bench", (x, y, B["highM"]), B["size"], fabric("bench wood", (0.16, 0.10, 0.06)))
        self.eddie = player("eddie", H["eddie"], "home", "eddie"); self.small = baseball.Hitter(self.eddie)
        self.big = player("big", H["big"], "home", "player2"); self.tall = baseball.Hitter(self.big)
        self.mate = player("mate", 1.86, "home", "player3")
        self.owner = Figure("owner", H["owner"], person="owner", tints=TINTS["owner"])
        self.faces.update(eddie=self.eddie, owner=self.owner)
        return [self.eddie, self.big, self.mate, self.owner]

    @staticmethod
    def _inside():
        """The dark inside of the cake: a paper drum with one slit of daylight."""
        I = CFG["inside"]
        (x, y), n, (half, _) = I["at"], 96, I["slit"]
        gap = half / I["radiusM"]
        ring = [(x + I["radiusM"] * math.cos(a), y + I["radiusM"] * math.sin(a)) for a in (gap + 0.35 + (2 * math.pi - 2 * gap) * i / n for i in range(n + 1)) if not 1.05 < a % (2 * math.pi) < 1.95]
        paper = material("paper", lambda g: g.principled(Base_Color=(0.42, 0.33, 0.24, 1), Roughness=0.9, Normal=(g.bump((g.noise(g.coords(), 14.0, 3.0), 0), 0.4, 0.006), "Normal")))
        verts = [(*p, z) for p in ring for z in (0.0, I["highM"])]
        near = [i for i in range(len(ring) - 1) if math.dist(ring[i], ring[i + 1]) < 0.1]
        mesh.mesh_object("drum", verts, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in near], paper)
        dark = fabric("dark", (0.01, 0.009, 0.008))
        mesh.box("night above", (x, y, I["highM"] + 1.2), (9.0, 9.0, 0.02), dark)
        for i, (dx, dy, w, d) in enumerate(((-4.5, 0, 0.02, 9.0), (0, -4.5, 9.0, 0.02), (0, 4.5, 9.0, 0.02))):
            mesh.box(f"night {i}", (x + dx, y + dy, 1.5), (w, d, 3.2), dark)

    def play(self, sid, s, k, t):
        self.empty(sid in ("loser", "empty"))
        self._eddie(sid, s, k)
        self._others(sid, s, k)
        self._pitch(sid, s)
        self.cake.lift(ease(progress(s, 0.12, 0.75)) if sid == "pop" else 0.0, sid in ("cake", "pop"))
        return (0.0, 0.0, 0.0)

    def empty(self, nobody):
        """Whether the stands are empty."""
        for crowd in self.crowds:
            crowd.location.z = -80.0 if nobody else 0.0

    def _eddie(self, sid, s, k):
        man, bat = self.eddie, False
        if sid == "inside":                              # crouched in the dark, listening; then he looks up
            up = ease(progress(s, 2.2, 2.8))
            man.place((*INSIDE, 0.0), facing_deg((0.15, 1.0)))
            man.pose({**poses.STAND, "waist": (6, 0, 0), "neck": (10 - 22 * up, 0, 10 * math.sin(1.1 * s) * (1 - up))}); man.plant()
            man.person.express(gaze=0.0, press=0.35, smile=0.7 * ease(progress(s, 3.0, 3.6)), blink=blink(s, 0.8, 2.15), **{"raise": 0.5 * up})
        elif sid == "pop":
            up = ease(progress(s, 0.15, 0.62)); hop = abs(math.sin(math.pi * 1.6 * s)) * (s > 0.6)
            man.place((*CAKE, lerp(self.cake.top - E - 0.15, self.cake.top - 0.50 * E, up) + 0.05 * hop), facing_deg((0.25, 1.0)))
            man.pose(poses.mix({**poses.STAND, "neck": (12, 0, 0)}, {**poses.CELEBRATE, "neck": (-8, 0, 0)}, ease(progress(s, 0.35, 0.8))))
            man.person.express(smile=0.95, talk=0.35 + 0.15 * math.sin(10 * s), **{"raise": 0.5})
        elif sid == "tall":
            turn = 16 * math.sin(math.pi * progress(s, 1.4, 2.9))
            man.place((*TALL, 0.0), facing_deg((0.12, 1.0)))
            man.pose({**poses.STAND, "neck": (-4 - 6 * math.sin(math.pi * progress(s, 1.4, 2.9)), 0, turn)}); man.hands_to(CROSSED, ELBOWS); man.plant()
            man.person.express(smile=0.35, frown=0.2, blink=blink(s, 1.35, 2.9, 4.3))
        elif sid == "small":
            bat = True
            self.small.bat_up(CFG["box"], 90.0, 0.0)
            man.person.express(frown=0.35, press=0.2, blink=blink(s, 1.5, 3.2))
        else:
            man.place(CFG["away"], 0.0)
        if not bat:
            self.small.bat.location = CFG["away"]

    def _others(self, sid, s, k):
        big, mate, owner = self.big, self.mate, self.owner
        if sid == "zone":
            self.tall.bat_up((-0.98, 0.216), 90.0, 0.0)
            big.person.express(frown=0.4, blink=blink(s, 1.2, 3.9))
            self.zone.of(big, ease(progress(s, 1.15, 1.9)))
        elif sid == "small":                             # the same rule, on a man of 3 feet 7
            self.zone.of(self.eddie, ease(progress(s, 0.5, 1.1)))
        else:
            self.zone.between(0.5, 1.0, 0.0)
        if sid == "tall":
            for fig, dx, way in ((big, -0.62, 0.10), (mate, 0.64, -0.08)):
                fig.place((TALL[0] + dx, TALL[1] - 0.12, 0.0), facing_deg((way, 1.0)))
                fig.pose({**poses.STAND, "neck": (14 * ease(progress(s, 2.2, 3.0)), 0, (-22 if dx < 0 else 22) * ease(progress(s, 2.2, 3.0)))}); fig.plant()
                fig.person.express(blink=blink(s, 1.0, 3.6), smile=0.4 * ease(progress(s, 2.8, 3.4)))
        elif sid in ("loser", "empty"):                             # head down, then a slow shake of it
            big.place((*BENCH, 0.0), facing_deg((0.35, 1.0)))
            big.pose({**SIT, "neck": (26, 0, 10 * math.sin(2 * math.pi * 0.55 * s))}); big.plant()
            big.person.express(frown=0.6, press=0.4, blink=blink(s, 0.9))
        if sid not in ("tall", "loser", "empty", "zone"):
            big.place(CFG["away"], 0.0)
        if sid != "tall":
            mate.place(CFG["away"], 0.0)
        if sid != "zone":
            self.tall.bat.location = CFG["away"]
        if sid == "owner":                               # looks for players, then has a thought
            idea = ease(progress(s, 2.2, 2.7))
            owner.place((*RAIL, 0.0), facing_deg((-0.45, 1.0)))
            owner.pose({**poses.STAND, "waist": (6, 0, 0), "neck": (4 - 6 * idea, 0, 20 * math.cos(1.25 * s) * (1 - idea) + 4 * idea)}); owner.plant()
            owner.person.express(frown=0.5 * (1 - idea), smile=0.85 * ease(progress(s, 2.7, 3.4)), gaze=0.4 * (1 - idea), blink=blink(s, 0.8, 2.2), **{"raise": 0.6 * idea})
        else:
            owner.place(CFG["away"], 0.0)

    def _pitch(self, sid, s):
        """A strike: a ball through the middle of the zone."""
        k = progress(s, 2.05, 2.55)
        self.ball.location = lerp3((0.0, 17.0, 1.95), (0.02, -1.6, 0.92), k) if sid == "zone" and 0 < k < 1 else CFG["away"]
        self.ball.rotation_euler = (-40.0 * s, 0.0, 0.3)

    def targets(self):
        return [*super().targets(), *self.motes.targets(), *self.zone.targets(), *self.cake.targets(), *self.small.targets(), *self.tall.targets(),
                *[(c, ("location",)) for c in self.crowds], (self.ball, ("location", "rotation_euler"))]


def build(timing):
    bake(Film(), timing)
