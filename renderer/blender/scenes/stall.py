"""stall (prototype): the lowest score in NBA history, 1950: the man who would not move. The set, the cast and the first part of the
film (stall_2 and stall_3 are the rest): a dark, smoky hall, lit from above. Kits are plain and nobody's; faces are invented."""
import math

import bpy
from mathutils import Vector

from lib import draw, film, mesh, poses
from lib import person as people
from lib import uniform
from lib.figure import Figure, body
from lib.film import bake, blink, dark_world, haze, on_clock, shot
from lib.motion import ease, facing_deg, lerp3
from lib.nodes import material
from lib.person import fabric
from lib.timing import progress
from sports import basketball
from sports.basketball import POSES, stand

CFG = {
    "world": ((0.30, 0.40, 0.55), 0.035), "haze": {"density": 0.010, "anisotropy": 0.45, "color": (0.86, 0.92, 1.0), "boxM": (64.0, 74.0, 16.0)},
    "back": {"color": (0.74, 0.87, 1.0), "sizeM": 0.9, "spotDeg": 48.0}, "warm": {"color": (1.0, 0.88, 0.72), "sizeM": 1.1, "spotDeg": 62.0}, "fStop": 1.9,
    "lamps": {"at": [(x, y) for y in (-9.0, 0.0, 9.0) for x in (-4.2, 4.2)], "highM": 10.5, "watts": 2700.0, "color": (1.0, 0.95, 0.86), "sizeM": 0.35, "spotDeg": 74.0, "shadeM": 0.42},
    "heights": {"center": 2.06, "giant": 2.08, "guard": 1.86, "schemer": 1.78, "loser": 1.83, "referee": 1.80, "alley": 1.72},
    "away": (0.0, 220.0, 0.0),
    "kits": {   # two plain wool-and-satin kits, nobody's real colours
        "home": {"jersey": (0.66, 0.63, 0.56), "pants": (0.085, 0.090, 0.105), "sleeves": (0.6, 0.36, 0.25), "socks": (0.62, 0.60, 0.55), "stripe": (0.05, 0.05, 0.055), "gloves": (0.02, 0.02, 0.022)},
        "road": {"jersey": (0.050, 0.055, 0.065), "pants": (0.050, 0.055, 0.065), "sleeves": (0.6, 0.36, 0.25), "socks": (0.62, 0.60, 0.55), "stripe": (0.55, 0.52, 0.46), "gloves": (0.02, 0.02, 0.022)}},
    "folds": {"jersey": 0.010, "pants": 0.014, "sleeves": 0.002, "socks": 0.006, "stripe": 0.004, "gloves": 0.002},
    "stripes": {"socks": (0.135, 0.150), "sleeve": (2.0, 2.1), "seam": 2.0, "glove": 0.97, "armR": 0.085, "trim": 0.013, "waist": (0.50, 0.62)},
    "outfit": {"jersey": {"offset": 0.0190, "folds": (0.0050, 13.0), "smooth": 130}, "pants": {"offset": 0.0290, "folds": (0.0060, 12.0), "hem": 0.405, "smooth": 60}},      # looser than today's
    "covered": [(0.56, 0.775, 0.066), (0.455, 0.60, 0.125)],      # the skin under vest and shorts: from, to, half width
    "sock": {"from": 0.035, "to": 0.150, "offset": 0.0042, "smooth": 20, "gap": 0.002, "solid": 0.0012},
    # the ball on his hip, and the hand round it (his own frame, fractions of his height)
    "hip": {"ball": (-0.152, -0.030, 0.572), "wrist": {"_r": (-0.212, 0.012, 0.560)}, "elbow": {"_r": (-0.7, 1.0, 0.1)}},
    "akimbo": {"wrists": {"_l": (0.118, 0.004, 0.560), "_r": (-0.118, 0.004, 0.560)}, "elbows": {"_l": (1.0, 0.7, 0.0), "_r": (-1.0, 0.7, 0.0)}},
    "board": {"at": (0.0, -17.6, 6.4), "size": (4.4, 0.22, 2.2), "color": (0.018, 0.024, 0.022), "frame": (0.10, 0.09, 0.075), "paint": (0.70, 0.66, 0.54), "bulb": {"color": (1.0, 0.62, 0.20), "strength": 3.2, "alpha": 1.0},
              "labelM": 0.17, "scoreM": 0.62, "clockM": 0.34, "apartM": 1.18},
}
MAN, BENCH_SIDE = (0.0, 0.0), (8.9, -1.6)                 # where he stands; where his coach does, by the sideline
HOME = [(0.0, 10.6), (-2.3, 9.0), (2.4, 9.2), (-1.5, 12.2), (2.0, 11.9)]           # the champions wait under their basket: the giant first
ROAD = [(-5.6, 2.2), (5.7, 2.6), (-3.9, 7.4), (4.9, 7.9)]
LANE = HOME[0]
SHOTS = on_clock([
    shot("holds", 3.4, ((1.25, 5.6, 0.62), (0.95, 4.7, 0.66)), ((0.0, 0.0, 1.05), (0.0, 0.0, 1.08)), 27.0, ((-3.0, -9.0, 9.0), 9100.0), ((3.6, 5.0, 3.2), 403.0), focus=(0.0, 0.0, 1.2)),
    shot("clock", 2.3, ((1.6, -12.4, 5.1), (1.4, -12.9, 5.2)), ((0.0, -17.6, 6.45), (0.0, -17.6, 6.5)), 27.0, ((-7.0, -12.0, 11.0), 1170.0), ((4.0, -11.0, 6.0), 403.0)),
    shot("face", 3.8, ((0.55, 2.5, 1.80), (0.42, 2.0, 1.86)), ((0.0, 0.0, 1.9), (0.0, 0.0, 1.9)), 12.5, ((-2.4, -5.0, 5.0), 3120.0), ((1.9, 1.7, 2.6), 139.5), face=("center", 0.03)),
    shot("hall", 5.1, ((15.0, -10.0, 7.6), (13.4, -8.6, 7.0)), ((-1.0, 4.6, 0.4), (-0.6, 5.0, 0.4)), 36.0, ((-12.0, 14.0, 13.0), 18200.0), ((9.0, -9.0, 9.0), 775.0), focus=(0.0, 3.0, 1.0)),
    shot("champions", 5.4, ((-3.4, 6.2, 1.25), (2.2, 6.0, 1.30)), ((-1.5, 10.0, 1.45), (0.9, 10.0, 1.50)), 26.0, ((0.0, 17.5, 9.0), 11700.0), ((-3.0, 4.5, 3.0), 496.0), focus=(0.0, 9.6, 1.6)),
    shot("giant", 3.2, ((0.95, 8.75, 0.32), (0.80, 8.55, 0.36)), ((0.0, 10.6, 1.25), (0.0, 10.6, 1.62)), 40.0, ((-1.5, 14.5, 7.5), 6760.0), ((2.4, 8.0, 1.4), 263.5), focus=(0.0, 10.5, 1.7)),
    shot("star", 3.5, ((-0.75, 8.1, 1.78), (-0.60, 8.5, 1.82)), ((0.0, 10.6, 1.9), (0.0, 10.6, 1.9)), 12.5, ((2.4, 15.0, 5.0), 3120.0), ((-2.4, 8.4, 2.6), 155.0), face=("giant", 0.03)),
    shot("schemer", 3.5, ((7.2, 1.0, 1.50), (7.35, 0.75, 1.52)), ((*BENCH_SIDE, 1.6), (*BENCH_SIDE, 1.6)), 14.0, ((13.0, -6.0, 5.5), 3380.0), ((6.4, -0.2, 2.6), 170.5), face=("schemer", 0.05)),
    shot("block", 2.0, ((3.6, 9.4, 0.55), (3.4, 9.5, 0.60)), ((-0.1, 11.4, 2.15), (0.1, 11.4, 2.25)), 36.0, ((-4.0, 16.0, 8.0), 9100.0), ((5.0, 8.0, 3.4), 806.0), focus=(0.0, 11.3, 2.2)),
    shot("thinks", 5.0, ((7.75, 0.55, 1.58), (7.95, 0.25, 1.58)), ((*BENCH_SIDE, 1.6), (*BENCH_SIDE, 1.6)), 11.5, ((13.0, -5.0, 5.5), 3380.0), ((6.9, 0.2, 2.5), 155.0), face=("schemer", 0.03)),
    shot("huddle", 4.4, ((6.75, 0.55, 1.62), (7.0, 0.35, 1.62)), ((8.9, -1.45, 1.66), (8.9, -1.45, 1.66)), 17.0, ((13.5, -5.5, 5.5), 3900.0), ((6.0, -1.0, 3.0), 201.5), focus=(8.7, -1.5, 1.7)),
    shot("above", 3.9, ((0.0, 0.05, 9.6), (0.0, 0.05, 8.6)), ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)), 44.0, ((-3.0, -3.0, 10.4), 3380.0), ((0.5, 6.0, 9.0), 0.0), focus=(0.0, 0.0, 1.0)),
    shot("hip", 3.9, ((-1.35, 1.35, 0.98), (-1.15, 1.15, 1.06)), ((-0.24, 0.0, 1.10), (-0.24, 0.02, 1.16)), 27.0, ((2.2, -4.5, 5.0), 3380.0), ((-3.0, 2.6, 2.6), 232.5), focus=(-0.25, 0.05, 1.15)),
])


class Board:
    """The hall's scoreboard: both scores and the clock in light bulbs. show() lights one string in each place."""
    LABELS = (("FORT WAYNE", 1), ("MINNEAPOLIS", -1))

    def __init__(self, states):
        B = CFG["board"]; (x, y, z), (w, d, h) = B["at"], B["size"]
        mesh.box("scoreboard", (x, y, z), (w, d, h), fabric("board", B["color"], 0.001)); mesh.box("scoreboard frame", (x, y - 0.03, z), (w + 0.14, d, h + 0.14), fabric("board frame", B["frame"], 0.001))
        paint, bulb = material("board paint", lambda g: g.principled(Base_Color=(*B["paint"], 1), Roughness=0.7, Emission_Color=(*B["paint"], 1), Emission_Strength=0.10)), draw.glow("bulb", B["bulb"])
        front = y + d / 2 + 0.012
        for label, side in self.LABELS:
            self._text(label, B["labelM"], (x + side * B["apartM"], front, z - 0.72), paint)
        self.lit, places = {}, {"a": ((x + B["apartM"], front, z - 0.12), B["scoreM"]), "b": ((x - B["apartM"], front, z - 0.12), B["scoreM"]), "t": ((x, front, z + 0.66), B["clockM"])}
        for place, body_ in sorted({(p, s) for state in states for p, s in zip("abt", state)}):
            at, high = places[place]; self.lit[place, body_] = self._text(body_, high, at, bulb)

    @staticmethod
    def _text(body_, high, at, mat):
        obj = draw.text(f"board {body_}", body_, high, at, mat); obj.rotation_euler[2] = math.pi
        return obj

    def show(self, a, b, t):
        on = {("a", a), ("b", b), ("t", t)}
        for key, obj in self.lit.items():
            obj.scale = [1.0 if key in on else 0.0001] * 3

    def targets(self):
        return [(o, ("scale",)) for o in self.lit.values()]


STATES = [("5", "4", "7:42"), ("5", "4", "7:41"), ("5", "4", "7:40"), ("8", "7", "0:00"), ("11", "13", "0:00"), ("17", "18", "0:31"), ("17", "18", "0:30"), ("17", "18", "0:29"), ("17", "18", "0:09"), ("17", "18", "0:08"), ("19", "18", "0:00")]


def player(name, height, kit, person, tints=None):
    """A ballplayer of 1950: satin shorts, a loose vest, white socks, black shoes, his own bare arms."""
    fig = Figure(name, height, outfit={k: {**v, **CFG["outfit"][k]} for k, v in basketball.OUTFIT.items()}, person=person, tints=tints)
    uniform.wear(fig, kit, CFG["kits"][kit], CFG["folds"], CFG["stripes"])
    uniform.cover(fig, CFG["covered"])
    S, z = CFG["sock"], body()["verts"][:, 2]
    fig.shell("socks", (z > S["from"]) & (z < S["to"]), S, fabric(f"{kit} socks", CFG["kits"][kit]["socks"], 0.004))
    return fig


def own(fig, spot):
    """A place in his own frame (fractions of his height) in the world."""
    return list(fig.root.matrix_basis @ (Vector(spot) * fig.h))


class Film(film.Film):
    shots, look = SHOTS, CFG

    def set(self):
        people.LOOK["snow"]["amount"] = 0.0
        self.nets = basketball.court("nba1950")
        dark_world(*CFG["world"]); haze(CFG["haze"])
        self.back.visible_glossy = False                 # or it would mirror itself in the varnished floor
        self.crowds = [o for o in bpy.data.objects if o.name.startswith("crowd")]
        L = CFG["lamps"]; shine = draw.glow("lamp", {"color": L["color"], "strength": 14.0, "alpha": 1.0}); tin = fabric("tin", (0.03, 0.035, 0.035), 0.001)
        self.lamps = []
        for i, (x, y) in enumerate(L["at"]):
            lamp = film.spot(f"lamp {i}", L); film.aim(lamp, (x, y, L["highM"]), (x, y, 0.0)); lamp.data.energy, lamp.visible_glossy = L["watts"], False; self.lamps.append(lamp)
            shade = mesh.lathe(f"shade {i}", [(0.0, L["shadeM"]), (0.32, 0.10), (0.36, 0.0)], 32, tin); shade.location = (x, y, L["highM"] + 0.03)
            disc = mesh.lathe(f"bulb {i}", [(0.0, 0.0), (0.0, L["shadeM"] * 0.8), (0.02, 0.0)], 32, shine); disc.location = (x, y, L["highM"] + 0.05)
            mesh.box(f"cord {i}", (x, y, L["highM"] + 3.3), (0.03, 0.03, 6.0), tin)
        self.board, self.ball = Board(STATES), basketball.ball()

    def cast(self):
        H = CFG["heights"]
        self.center = player("center", H["center"], "road", "center")
        self.giant = player("giant", H["giant"], "home", "giant")
        dark, fair, red = {"hair": (0.45, 0.38, 0.32)}, {"hair": (2.2, 1.7, 1.1)}, {"hair": (1.6, 0.8, 0.45)}
        self.home = [self.giant, *(player(f"home {i}", h, "home", who, t) for i, (h, who, t) in enumerate(((1.86, "guard", dark), (1.93, "center", fair), (1.90, "guard", fair), (1.84, "center", dark))))]
        self.road = [player(f"road {i}", h, "road", who, t) for i, (h, who, t) in enumerate(((1.83, "guard", red), (1.90, "giant", dark), (1.88, "guard", dark), (1.85, "center", red)))]
        self.schemer = Figure("schemer", H["schemer"], person="schemer", tints={"clothes": (1.5, 1.35, 1.15, 0.2), "hair": (1.5, 1.5, 1.5)})
        self.loser = Figure("loser", H["loser"], person="loser", tints={"clothes": (0.55, 0.58, 0.66, 0.3)})
        self.referee = Figure("referee", H["referee"], person="referee", tints={"clothes": (1.3, 1.3, 1.3, 0.0), "hair": (2.6, 2.1, 1.7)})
        self.faces.update(center=self.center, giant=self.giant, schemer=self.schemer, loser=self.loser, referee=self.referee)
        return [self.center, *self.home, *self.road, self.schemer, self.loser, self.referee]

    # ---- what they do ----
    def hip(self, fig, at, way, s, up=1.0, head=0.0, nod=0.0):
        """He stands with the ball on his hip (up 0: still in both hands), breathing."""
        fig.place((*at, 0.0), facing_deg(way))
        breath = math.sin(1.7 * s)
        both = poses.mix(POSES["hold"], {**poses.STAND, "hip_l": (-3, -5, 0), "hip_r": (-3, 5, 0), "knee_l": (6, 0, 0), "shoulder_l": (4 + breath, -9, 0), "fingers_r": (22, 14, 0), "fingers_l": (30, 18, 0)}, up)
        fig.pose({**both, "neck": (nod + 0.6 * breath, 0, head)}); fig.plant()
        H = CFG["hip"]; held = basketball.in_hands(fig)
        if up > 0:
            rest = {side: fig.position(f"wrist{side}") for side in ("_r",)}
            fig.reach("_r", lerp3(rest["_r"], own(fig, H["wrist"]["_r"]), up), fig.root.matrix_basis.to_3x3() @ Vector(H["elbow"]["_r"]))
        self.ball.location = lerp3(held, own(fig, H["ball"]), up); self.ball.rotation_euler = (0.5, 0.35, 0.9)

    def idle(self, fig, at, way, s, how, seed=0):
        """Waiting: "ready" (crouched to defend), "akimbo", "loose", "arms" (folded)."""
        sway = math.sin(1.1 * s + 1.9 * seed)
        fig.place((*at, 0.0), facing_deg(way))
        base = POSES["guard"] if how == "ready" else {**poses.STAND, "hip_l": (-3, -5, 0), "hip_r": (-3, 5, 0), "fingers_l": (30, 18, 0), "fingers_r": (30, 18, 0)}
        fig.pose({**base, "waist": (base.get("waist", (0, 0, 0))[0] + 1.2 * sway, 0, 2.0 * sway), "neck": (-2, 0, 5 * sway)}); fig.plant()
        if how == "akimbo":
            fig.hands_to(CFG["akimbo"]["wrists"], CFG["akimbo"]["elbows"])
        elif how == "arms":
            fig.hands_to({"_l": (-0.074, -0.131, 0.665), "_r": (0.080, -0.153, 0.636)}, {"_l": (1.0, 0.1, -0.4), "_r": (-1.0, 0.1, -0.4)})
        fig.person.express(frown=0.45, press=0.2, blink=blink(s, 0.8 + 0.37 * (seed % 5), 2.9 + 0.23 * (seed % 4)))

    HOWS = ("ready", "ready", "ready", "ready", "ready", "loose", "loose", "loose", "loose")

    def tableau(self, s, hows=HOWS, shift=lambda i: (0.0, 0.0), turned=lambda i: 0.0):
        """Everybody else in his place, looking at the man with the ball."""
        for i, (fig, at) in enumerate(zip([*self.home, *self.road], [*HOME, *ROAD])):
            x, y = (a + b for a, b in zip(at, shift(i)))
            a = math.atan2(MAN[1] - y, MAN[0] - x) + math.radians(turned(i))
            self.idle(fig, (x, y), (math.cos(a), math.sin(a)), s, hows[i], i)

    def clear(self):
        for fig in self.acting:
            fig.place(CFG["away"], 0.0)
        self.ball.location = CFG["away"]
        for net in self.nets.values():
            basketball.swing(net, None)
        for lamp in self.lamps:
            lamp.data.energy = CFG["lamps"]["watts"]
        for crowd in self.crowds:
            crowd.location.z = 0.0
        self.board.show("5", "4", "7:42")

    def play(self, sid, s, k, t):
        self.clear(); getattr(self, "do_" + sid.replace(" ", "_"))(s, k)
        return (0.0, 0.0, 0.0)

    def do_holds(self, s, k):
        self.hip(self.center, MAN, (0.05, 1.0), s, head=8 * math.sin(0.8 * s)); self.center.person.express(blink=blink(s, 1.1, 2.7), press=0.2)
        self.referee_waits(s, (-3.2, -3.4))

    def referee_waits(self, s, at):
        self.referee.place((*at, 0.0), facing_deg((MAN[0] - at[0], MAN[1] - at[1])))
        self.referee.pose({**poses.STAND, "neck": (-3, 0, 4 * math.sin(s))}); self.referee.plant(); self.referee.hands_to(CFG["akimbo"]["wrists"], CFG["akimbo"]["elbows"])

    def do_clock(self, s, k):
        self.board.show("5", "4", ("7:42", "7:41", "7:40")[min(2, int(s + 0.35))])

    def do_face(self, s, k):
        self.hip(self.center, MAN, (0.12, 1.0), s, head=-10 + 14 * ease(progress(s, 0.5, 1.5)), nod=-2)
        self.center.person.express(blink=blink(s, 0.55, 2.5), press=0.45 * ease(progress(s, 1.6, 2.2)), frown=0.25, gaze=0.35 * (1 - ease(progress(s, 1.0, 1.4))), smile=0.35 * ease(progress(s, 2.7, 3.3)))

    def do_hall(self, s, k):
        self.hip(self.center, MAN, (0.0, 1.0), s); self.tableau(s); self.referee_waits(s, (-3.2, -3.4))

    def do_champions(self, s, k):
        self.tableau(s, ("akimbo", "arms", "loose", "ready", "ready", "loose", "loose", "loose", "loose"))
        for fig in self.road:
            fig.place(CFG["away"], 0.0)

    def do_giant(self, s, k):
        g = self.giant
        g.place((*LANE, 0.0), facing_deg((0.25, -1.0)))
        g.pose({**poses.STAND, "waist": (4, 0, 0), "neck": (14 - 6 * k, 0, 8 - 14 * k), "shoulder_l": (6, -14, 0), "shoulder_r": (6, 14, 0), "fingers_l": (35, 25, 0), "fingers_r": (35, 25, 0)}); g.plant()
        g.person.express(frown=0.5, press=0.3, blink=blink(s, 1.5))

    def do_star(self, s, k):
        g = self.giant
        g.place((*LANE, 0.0), facing_deg((-0.2, -1.0)))
        g.pose({**poses.STAND, "neck": (3, 0, 22 - 26 * ease(progress(s, 0.4, 1.4)))}); g.plant()
        g.person.express(frown=0.55, press=0.35 + 0.2 * k, blink=blink(s, 0.5, 2.3))

    def coach(self, s, way=(-1.0, 0.75), **body_):
        self.schemer.place((*BENCH_SIDE, 0.0), facing_deg(way)); self.schemer.pose({**poses.STAND, **body_}); self.schemer.plant()

    def do_schemer(self, s, k):
        self.coach(s, neck=(6 + 8 * ease(progress(s, 2.2, 3.0)), 0, 10 * math.cos(1.1 * s)))
        self.schemer.person.express(frown=0.75, press=0.5, blink=blink(s, 0.7, 2.3), gaze=0.2 * math.sin(2 * s))

    def do_thinks(self, s, k):
        idea = ease(progress(s, 2.0, 2.6))
        self.coach(s, neck=(12 - 15 * idea, 0, 4 + 6 * idea))
        self.schemer.person.express(frown=0.6 * (1 - idea), press=0.4 * (1 - idea), blink=blink(s, 0.6, 1.95, 3.7), smile=0.75 * ease(progress(s, 2.9, 3.9)), gaze=0.35 * (1 - idea), **{"raise": 0.5 * idea})

    def do_huddle(self, s, k):
        """The question, in his center's ear."""
        self.coach(s, (-0.35, 1.0), waist=(6, 0, 0), neck=(-16, 0, -6), shoulder_r=(-50, 20, 0), elbow_r=(-60, 0, 0))
        talk = 0.5 * abs(math.sin(7.3 * s)) * (0.6 + 0.4 * math.sin(2.1 * s)) * (s < 3.6)
        self.schemer.person.express(talk=talk, smile=0.25, blink=blink(s, 1.4, 3.2), **{"raise": 0.4 * ease(progress(s, 2.2, 2.7))})
        c = self.center; c.place((8.72, -0.80, 0.0), facing_deg((-0.75, -0.8)))
        c.pose({**poses.STAND, "waist": (16, 0, 0), "neck": (14, 0, 12)}); c.plant()
        c.person.express(blink=blink(s, 0.9, 2.6), frown=0.3 * (1 - ease(progress(s, 2.9, 3.3))), **{"raise": 0.8 * ease(progress(s, 2.9, 3.3))})

    def do_block(self, s, k):
        """Nothing works: a shot, and the giant's hand."""
        tau = 0.75 * (s - 0.95); shooter, g = self.road[0], self.giant
        at, hit = (-0.35, 10.0), 0.02
        x, y, z = basketball.jump_shot(shooter, at, (0.15, 1.0), hit, 0.45)          # where the ball is when the hand meets it
        held = basketball.jump_shot(shooter, at, (0.15, 1.0), tau, 0.45)
        up, down = ease(progress(tau, -0.45, 0.0)), ease(progress(tau, 0.04, 0.22))
        stand(g, (0.05, 11.05), (-0.30, -1.0), poses.mix(poses.mix(POSES["guard"], POSES["block"], up), POSES["swat"], down), 0.50 * math.sin(math.pi * progress(tau, -0.32, 0.55)))
        g.person.express(frown=0.8, talk=0.35 * up)
        u = max(0.0, tau - hit)
        self.ball.location = held if tau < hit else (x + 5.2 * u, y - 5.5 * u, z + 0.6 * u - 4.9 * u * u)
        self.ball.rotation_euler = (9 * tau, 4 * tau, 0.0)
        for fig, spot, i in ((self.home[1], (-2.6, 11.2), 1), (self.road[2], (-3.6, 12.6), 2), (self.home[3], (-3.4, 9.0), 3)):
            self.idle(fig, spot, (0.8, 0.0), s, "ready", i)

    def do_above(self, s, k):
        self.hip(self.center, MAN, (0.0, 1.0), s); self.tableau(s)
        for i, (fig, at) in enumerate(zip(self.road, ((-3.6, 1.6), (3.9, -1.2), (-3.0, -2.2), (3.2, 2.3)))):
            self.idle(fig, at, (-at[0], -at[1]), s, ("akimbo", "loose", "akimbo", "loose")[i], i)

    def do_hip(self, s, k):
        self.hip(self.center, MAN, (-0.35, 1.0), s, up=ease(progress(s, 1.7, 2.5)))
        self.center.person.express(blink=blink(s, 1.2, 3.0))

    def targets(self):
        return [*super().targets(), (self.ball, ("location", "rotation_euler")), *self.board.targets(), *[(n, ("scale",)) for n in self.nets.values()], *[(l.data, ("energy",)) for l in self.lamps], *[(c, ("location",)) for c in self.crowds]]


def build(timing):
    bake(Film(), timing)
