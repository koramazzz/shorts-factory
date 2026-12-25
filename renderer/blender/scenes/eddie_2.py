"""eddie_2 (prototype): Eddie Gaedel's one time at bat, the rest of the story, rendered in two parts (eddie_3 is the second): the walk to the plate, the contract, the order, four balls,
the bows, and the pitcher ten years later. On eddie.py's film set."""
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

from lib import draw, mesh, poses
from lib.figure import Figure
from lib.film import bake, blink, on_clock, shot
from lib.motion import Flight, ease, facing_deg, lerp, lerp3
from lib.nodes import material
from lib.person import fabric
from lib.timing import progress
from scenes import eddie
from scenes.eddie import CFG as SET, E, TINTS, player, walk
from sports import baseball

UMP, BOSS = (0.62, -1.95), (-0.42, -2.05)                # where the umpire and the manager stand over the contract
ROOF = (2.0, -43.1, 19.1)                                # the edge of the grandstand's roof
FIRST = (9.0, 9.0)                                       # on the way to first base
GRAVE = (-160.0, 150.0)                                  # ten years later, far from the field
CFG = {
    "number": {"at": (0.0, 0.70), "wideM": 0.125, "liftM": 0.006, "cell": 0.06, "color": (0.13, 0.035, 0.025)},
    "paper": {"sizeM": (0.216, 0.280), "lines": 13, "color": (0.80, 0.76, 0.66), "ink": (0.10, 0.09, 0.09)},
    "low": {"midM": 0.43, "highM": 0.0381},              # his zone in the crouch: an inch and a half
    # the four pitches: the second of its shot the ball crosses the plate, and where the mitt takes it
    "pitchMs": 30.0, "mittRest": (0.05, -0.45, 0.60), "releaseShortM": 1.9, "catch": {"ball 1": (0.75, (0.10, -0.62, 1.14)), "ball 2": (0.85, (-0.06, -0.60, 1.20)), "ball 3": (0.80, (0.14, -0.62, 1.16)), "ball 4": (0.70, (0.06, -0.60, 1.26))},
    "kneelM": -0.470, "flashes": {"count": 26, "radiusM": 0.16, "onS": 0.07, "seed": 3},
    "trees": [(-6.5, -13.0, 7.5), (-2.8, -16.0, 9.0), (1.2, -14.0, 7.0), (5.0, -17.0, 9.5), (8.5, -13.0, 8.0), (-10.5, -17.0, 9.0)],
}
box = SET["box"]
STORY = [
    shot("pull", 3.5, ((1.0, 3.5, 0.55), (0.7, 3.2, 0.58)), ((-1.5, -1.0, 0.95), (-2.1, -2.2, 0.95)), 30.0, ((-8.0, -10.0, 8.0), 34000.0), ((3.5, 4.0, 2.6), 900.0), focus=(-1.6, -1.2, 1.1)),
    shot("walkout", 3.2, ((0.35, 4.6, 0.42), (0.30, 4.3, 0.42)), ((0.0, 0.0, 0.72), (0.0, 0.0, 0.70)), 17.0, ((2.0, -13.0, 7.0), 42000.0), ((1.8, 4.5, 1.6), 520.0), on="eddie"),
    shot("number", 3.4, ((0.75, -2.5, 0.92), (0.55, -1.75, 0.86)), ((0.0, 0.0, 0.76), (0.0, 0.0, 0.76)), 19.0, ((-6.0, 13.0, 9.0), 26000.0), ((1.8, -3.0, 2.2), 620.0), on="eddie"),
    shot("shouts", 2.6, ((UMP[0] - 1.35, UMP[1] + 1.75, 1.42), (UMP[0] - 1.2, UMP[1] + 1.55, 1.44)), ((*UMP, 1.6), (*UMP, 1.6)), 13.0, ((UMP[0] + 6.0, UMP[1] - 8.0, 7.0), 24000.0), ((UMP[0] - 2.6, UMP[1] + 1.4, 2.2), 520.0), face=("umpire", 0.06)),
    shot("paper", 5.4, ((0.55, 3.5, 0.95), (0.40, 3.1, 0.98)), ((0.02, -1.9, 1.16), (0.04, -1.9, 1.16)), 25.0, ((-7.0, -11.0, 8.0), 34000.0), ((3.5, 3.0, 2.4), 1000.0), focus=(0.1, -1.95, 1.4)),
    shot("reads", 1.7, ((UMP[0] - 0.95, UMP[1] + 1.55, 1.30), (UMP[0] - 0.9, UMP[1] + 1.45, 1.32)), ((*UMP, 1.5), (*UMP, 1.5)), 15.0, ((UMP[0] + 6.0, UMP[1] - 8.0, 7.0), 24000.0), ((UMP[0] - 2.6, UMP[1] + 1.4, 2.2), 520.0), face=("umpire", 0.03)),
    shot("points", 1.7, ((2.9, 1.9, 0.80), (2.7, 1.8, 0.80)), ((-0.15, -0.9, 1.02), (-0.15, -0.9, 1.02)), 30.0, ((-8.0, -7.0, 7.0), 34000.0), ((4.0, 3.5, 2.6), 900.0), focus=(0.3, -1.2, 1.2)),
    shot("order", 3.6, ((box[0] + 1.35, box[1] + 0.75, 0.86), (box[0] + 1.15, box[1] + 0.65, 0.88)), ((*box, 0.95), (*box, 0.95)), 13.0, ((box[0] - 6.0, box[1] - 6.0, 6.0), 20000.0), ((box[0] + 1.6, box[1] + 2.4, 1.7), 420.0), face=("eddie", 0.02)),
    shot("roof", 4.4, ((3.6, 1.0, 1.5), (3.6, 1.0, 1.5)), ((ROOF[0], ROOF[1], ROOF[2] + 0.9), (ROOF[0], ROOF[1], ROOF[2] + 1.0)), 5.2, ((ROOF[0] - 6.0, ROOF[1] - 24.0, 30.0), 26000.0), ((5.0, -20.0, 25.0), 0.0), focus=ROOF),
    shot("crouch", 4.6, ((0.85, 2.7, 0.70), (0.60, 2.1, 0.60)), ((-0.40, 0.2, 0.58), (-0.34, 0.2, 0.46)), 27.0, ((-7.0, -7.0, 7.0), 30000.0), ((3.0, 4.0, 2.2), 800.0), focus=(-0.4, 0.216, 0.5)),
    shot("ball", 2.1, ((0.42, 1.25, 0.50), (0.32, 1.05, 0.48)), ((0.0, 0.2, 0.43), (0.0, 0.2, 0.43)), 17.0, ((-5.0, -6.0, 5.0), 22000.0), ((1.6, 2.4, 1.4), 200.0), focus=(0.05, 0.24, 0.43)),
    shot("knees", 2.2, ((2.7, 0.7, 0.55), (2.5, 0.6, 0.55)), ((0.0, -1.05, 0.82), (0.0, -1.05, 0.66)), 25.0, ((-6.0, -8.0, 6.0), 26000.0), ((3.6, 1.8, 2.2), 620.0), focus=(0.1, -0.95, 0.9)),
    shot("laugh", 2.0, ((-1.25, 15.6, 1.72), (-1.1, 15.8, 1.74)), ((0.0, 18.4, 1.9), (0.0, 18.4, 1.9)), 12.0, ((5.0, 27.0, 8.0), 22000.0), ((-2.4, 16.0, 2.8), 520.0), face=("cain", 0.05)),
    shot("ball 1", 1.4, ((-1.62, -2.7, 0.78), (-1.62, -2.7, 0.78)), ((-0.42, 1.2, 0.86), (-0.42, 1.2, 0.86)), 32.0, ((-7.0, 13.0, 9.0), 30000.0), ((2.6, -2.8, 2.4), 700.0), focus=(-0.6, 0.2, 0.8)),
    shot("ball 2", 1.4, ((0.10, 1.45, 0.90), (0.08, 1.42, 0.90)), ((box[0] + 0.12, box[1], 1.02), (box[0] + 0.12, box[1], 1.02)), 24.0, ((box[0] - 6.0, box[1] - 6.0, 6.0), 22000.0), ((1.4, 2.6, 1.7), 420.0), focus=(box[0], box[1], 0.95)),
    shot("ball 3", 1.6, ((0.95, 22.4, 2.15), (0.90, 22.0, 2.12)), ((-0.10, 4.0, 0.98), (-0.10, 4.0, 0.98)), 12.0, ((-7.0, -10.0, 9.0), 42000.0), ((5.0, 21.0, 4.0), 600.0), focus=(-0.3, 0.0, 0.8)),
    shot("ball 4", 1.4, ((1.75, 2.6, 0.62), (1.75, 2.6, 0.62)), ((-0.36, -0.30, 0.88), (-0.36, -0.30, 0.90)), 27.0, ((-8.0, -4.0, 7.0), 30000.0), ((3.6, 2.6, 2.2), 800.0), focus=(-0.2, -0.2, 0.9)),
    shot("base", 1.5, ((1.7, 3.6, 0.55), (1.9, 3.9, 0.55)), ((-0.35, 0.6, 0.62), (0.1, 1.1, 0.62)), 27.0, ((-7.0, -8.0, 7.0), 32000.0), ((4.0, 5.0, 2.4), 800.0), focus=(-0.2, 0.7, 0.8)),
    shot("bows", 3.2, ((FIRST[0] - 0.55, FIRST[1] + 3.1, 0.75), (FIRST[0] - 0.45, FIRST[1] + 2.8, 0.75)), ((*FIRST, 0.86), (*FIRST, 0.86)), 21.0, ((FIRST[0] - 4.0, FIRST[1] - 14.0, 10.0), 40000.0), ((FIRST[0] + 2.0, FIRST[1] + 3.6, 2.2), 620.0), focus=(*FIRST, 0.9)),
    shot("feet", 2.8, ((FIRST[0] + 1.0, FIRST[1] + 2.0, 0.45), (FIRST[0] + 1.3, FIRST[1] + 2.6, 0.45)), ((FIRST[0] - 1.6, FIRST[1] - 6.0, 2.5), (FIRST[0] - 1.6, FIRST[1] - 6.0, 2.7)), 44.0, ((FIRST[0] - 6.0, FIRST[1] - 30.0, 17.0), 60000.0), ((FIRST[0] + 3.0, FIRST[1] + 3.0, 2.0), 500.0), focus=(*FIRST, 1.0)),
    shot("alone", 4.4, ((0.55, 1.95, 0.30), (0.42, 1.60, 0.27)), ((-0.16, 0.25, 0.03), (-0.14, 0.28, 0.03)), 26.0, ((-6.0, -7.0, 5.0), 24000.0), ((2.5, 3.0, 2.0), 160.0), focus=(-0.1, 0.35, 0.03)),
    shot("one", 4.9, ((1.25, 8.6, 0.42), (1.05, 7.6, 0.42)), ((-0.55, 0.0, 1.85), (-0.55, 0.0, 1.70)), 33.0, ((-3.5, -30.0, 17.0), 130000.0), ((5.0, 7.0, 3.0), 500.0), focus=(box[0], box[1], 0.7)),
    shot("pitcher", 3.8, ((GRAVE[0] - 0.75, GRAVE[1] + 2.75, 1.58), (GRAVE[0] - 0.62, GRAVE[1] + 2.35, 1.60)), ((*GRAVE, 1.62), (*GRAVE, 1.62)), 12.5, ((GRAVE[0] + 5.0, GRAVE[1] - 7.0, 6.0), 5000.0), ((GRAVE[0] - 2.6, GRAVE[1] + 2.4, 2.4), 260.0), face=("mourner", 0.07)),
]
PITCHES = 13                                             # the first pitch: from here on it is eddie_3's
SHOTS = on_clock(STORY[:PITCHES])
AT_BAT = ("ball 1", "ball 2", "ball 3", "ball 4")
KNEEL = {"hip_l": (-6, -10, 0), "hip_r": (-6, 10, 0), "knee_l": (98, 0, 0), "knee_r": (98, 0, 0), "ankle_l": (50, 0, 0), "ankle_r": (50, 0, 0), "waist": (10, 0, 0), "neck": (-6, 0, 0), "fingers_r": (80, 50, 0)}


class Contract:
    """A typed sheet of paper, a little curled."""

    def __init__(self):
        P = CFG["paper"]; (w, h), n = P["sizeM"], 12
        sheet = material("contract", lambda g: g.principled(Base_Color=(*P["color"], 1), Roughness=0.8, Transmission_Weight=0.05))
        curl = lambda u: 0.018 * math.sin(math.pi * (u + 0.5))
        self.root = mesh.mesh_object("contract", [(w * u, curl(u), h * v) for u in (i / n - 0.5 for i in range(n + 1)) for v in (-0.5, 0.5)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], sheet)
        ink = fabric("ink", P["ink"])
        for i in range(P["lines"]):
            v, long = 0.40 - 0.80 * i / P["lines"], 0.34 if i % 4 else 0.20
            if i == P["lines"] - 1: long = 0.10
            for side in (-1, 1):
                pts = [(w * u, curl(u) + side * 0.0012, h * v + s) for u in (-0.38 + (0.38 + long) * j / 8 for j in range(9)) for s in (0.0, 0.0032)]
                line = mesh.mesh_object(f"line {i} {side}", pts, [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(8)], ink); line.parent = self.root

    def hold(self, hand, facing, tilt=-35.0):
        self.root.location = hand
        self.root.rotation_euler = (math.radians(tilt), 0.0, math.radians(facing))


class Film(eddie.Film):
    shots = SHOTS

    def cast(self):
        H, first = SET["heights"], super().cast()
        self._number()
        self.umpire = Figure("umpire", H["umpire"], person="umpire", tints=TINTS["umpire"]); baseball.cap(self.umpire, eddie.wool("umpire cap", (0.012, 0.013, 0.018)))
        self.boss = player("manager", H["manager"], "home", "manager")
        self.cain, self.catcher = player("cain", H["cain"], "away", "cain"), player("catcher", H["catcher"], "away", "player2")
        G = baseball.GEAR; tan = fabric("glove leather", (0.13, 0.065, 0.03), 0.004)
        baseball.gear.mitt(self.catcher, "_l", G["mitt"], tan); baseball.gear.mitt(self.cain, "_l", G["glove"], tan)
        self.catcher.shell("chest protector", baseball._chest(), G["chest"], fabric("canvas", (0.05, 0.055, 0.07), 0.012))
        self.catcher.shell("shin guards", baseball._shins(), G["shins"], fabric("guards", (0.07, 0.04, 0.025), 0.004))
        centre, half = self.catcher.skull()
        baseball.gear.cage(self.catcher, "mask", centre, half + 0.02, G["cage"], self.catcher.mats["accent"])
        self.pitcher = baseball.Pitcher(baseball.rubber_front()[1] - CFG["releaseShortM"], fig=self.cain)
        self.pitcher.pose(1.0); self.release = tuple(self.pitcher.hand())
        self.mourner = Figure("mourner", H["cain"], person="cain-suit", tints=TINTS["cain-suit"])
        self.contract = Contract()
        self._trees(); self._flashes()
        self.faces.update(umpire=self.umpire, cain=self.cain, mourner=self.mourner)
        return [*first, self.umpire, self.boss, self.cain, self.catcher, self.mourner]

    def _number(self):
        """1/8 on his back, the one number in the story: felt letters laid on the jersey, and moving with it."""
        N, man = CFG["number"], self.eddie
        jersey = next(o for o in man.root.children if o.name.startswith("eddie jersey"))
        text = bpy.data.curves.new("number", "FONT"); text.body, text.offset = "1/8", 0.02
        flat = mesh.link(bpy.data.objects.new("number flat", text))
        data = bpy.data.meshes.new_from_object(flat.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(flat)
        bm = bmesh.new(); bm.from_mesh(data); bmesh.ops.triangulate(bm, faces=bm.faces)
        for _ in range(5):
            bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > N["cell"]], cuts=1); bmesh.ops.triangulate(bm, faces=bm.faces)
        cloth = jersey.data
        tree = BVHTree.FromPolygons([v.co for v in cloth.vertices], [tuple(f.vertices) for f in cloth.polygons])
        near = KDTree(len(cloth.vertices))
        for i, v in enumerate(cloth.vertices): near.insert(v.co, i)
        near.balance()
        ends = [(min(v.co[i] for v in bm.verts), max(v.co[i] for v in bm.verts)) for i in (0, 1)]
        middle, scale = [(a + b) / 2 for a, b in ends], N["wideM"] / (ends[0][1] - ends[0][0])
        for v in bm.verts:                               # seen from behind, x runs the other way
            x, z = -scale * (v.co.x - middle[0]), N["at"][1] * E + scale * (v.co.y - middle[1])
            hit = tree.ray_cast(Vector((x, 1.0, z)), Vector((0.0, -1.0, 0.0)))[0]
            v.co = hit + Vector((0.0, N["liftM"], 0.0))
        bm.to_mesh(data); bm.free()
        data.materials.clear(); data.materials.append(fabric("felt", N["color"], 0.001))
        obj = mesh.link(bpy.data.objects.new("number", data)); obj.parent = man.root
        groups = {g.index: obj.vertex_groups.new(name=g.name) for g in jersey.vertex_groups}
        for v in data.vertices:
            for w in cloth.vertices[near.find(v.co)[1]].groups:
                groups[w.group].add([v.index], w.weight, "REPLACE")
        obj.modifiers.new("skeleton", "ARMATURE").object = man.root

    @staticmethod
    def _trees():
        dark = fabric("trees", (0.018, 0.026, 0.024))
        for i, (x, y, h) in enumerate(CFG["trees"]):
            tree = mesh.lathe(f"tree {i}", [(0.0, 0.0), (0.1, 0.2), (h * 0.15, h * 0.26), (h * 0.5, h * 0.20), (h, 0.0)], 14, dark)
            tree.location = (GRAVE[0] + x, GRAVE[1] + y, 0.0)

    def _flashes(self):
        """Flashbulbs in the stands, each lit for an instant."""
        import random
        F = CFG["flashes"]; rnd = random.Random(F["seed"]); glow = draw.glow("flash", {"color": (1.0, 0.98, 0.94), "strength": 60.0, "alpha": 1.0})
        self.flashes = []
        for i in range(F["count"]):
            a, row = math.radians(rnd.uniform(-34, 46)), rnd.choice([rnd.uniform(0.5, 9.5), rnd.uniform(13.5, 21.0)])
            r, z = (21.3 + 0.85 * row, 3.6 + 0.40 * row) if row < 10 else (21.3 + 8.5 + 4.0 + 0.85 * (row - 13), 10.8 + 0.55 * (row - 13))
            o = draw.sphere(f"flash {i}", F["radiusM"], glow, 8, 12); o.location = (r * math.sin(a), -r * math.cos(a), z)
            self.flashes.append((o, rnd.uniform(0.0, 2.8)))

    def play(self, sid, s, k, t):
        self.empty(False)
        self.cake.lift(0.0, False)
        for fig in (self.mate, self.owner, self.big, self.umpire, self.boss, self.cain, self.catcher, self.mourner):
            fig.place(SET["away"], 0.0)
        self.tall.bat.location = self.contract.root.location = self.ball.location = SET["away"]
        self.zone.between(0.5, 1.0, 0.0)
        self._eddie(sid, s, k)
        self._officials(sid, s)
        self._battery(sid, s)
        for o, on in self.flashes:
            o.scale = [1.0 if sid in ("bows", "feet") and abs(s - on) < CFG["flashes"]["onS"] else 0.001] * 3
        for crowd in self.crowds:                        # they get on their feet
            crowd.location.z = 0.30 * ease(progress(s, 0.2, 0.9)) + 0.05 * abs(math.sin(9.0 * s)) * (s > 0.9) if sid == "feet" else 0.0
        if sid == "roof":
            self.owner.place(ROOF, facing_deg((0.05, 1.0)))
            self.owner.pose({**poses.STAND, "neck": (14, 0, 6 * math.sin(0.9 * s))}); self.owner.hands_to(eddie.CROSSED, eddie.ELBOWS); self.owner.plant(ROOF[2])
        if sid == "pull":                                # the first batter turns round and walks back
            gone = 1.15 * max(0.0, s - 0.55)
            at = (-1.15 - 0.42 * gone, 0.0 - 0.9 * gone)
            self.big.place((*at, 0.0), facing_deg((-0.42, -0.9)))
            self.big.pose({**walk(gone, self.big.h), "neck": (10, 0, 16 * math.sin(math.pi * progress(s, 0.9, 2.4)))}); self.big.plant()
            hand = self.big.position("wrist_r")
            self.tall.bat.location, self.tall.bat.rotation_euler = (hand[0], hand[1], hand[2] - 0.06), (math.radians(158), 0.0, math.radians(25))
        if sid == "pitcher":
            up = ease(progress(s, 1.2, 1.9))
            self.mourner.place((*GRAVE, 0.0), facing_deg((-0.22, 1.0)))
            self.mourner.pose({**poses.STAND, "waist": (3, 0, 0), "neck": (20 - 17 * up, 0, 4 * up)}); self.mourner.plant()
            self.mourner.person.express(press=0.35, frown=0.25, blink=blink(s, 0.6, 1.3, 2.9), **{"raise": 0.35 * up})
        at = self.eddie.root.location
        return (at.x, at.y, 0.0) if sid in ("walkout", "number") else (0.0, 0.0, 0.0)

    def _eddie(self, sid, s, k):
        man, small, away = self.eddie, self.small, SET["away"]
        small.bat.location = away
        calm = {"blink": blink(s, 0.9, 2.6)}
        if sid == "walkout":
            gone = 0.95 * s
            man.place((-2.4 + 0.35 * gone, -7.5 + gone, 0.0), facing_deg((0.15, 1.0)))
            man.pose({**walk(gone, E, 0.38), "neck": (-4, 0, 0), "fingers_r": (75, 45, 0)}); man.plant(); small.on_shoulder()
            man.person.express(smile=0.3, frown=0.25, **calm)
        elif sid == "number":
            gone = 0.35 * s
            man.place((-1.0, -3.2 + gone, 0.0), facing_deg((0.0, 1.0)))
            man.pose({**walk(gone, E, 0.22), "shoulder_l": (4, -12, 0)}); man.plant()
        elif sid in ("paper", "reads", "points"):
            man.place((*box, 0.0), facing_deg((0.55, -1.0) if sid == "paper" else (1.0, -0.35)))
            man.pose({**poses.STAND, "neck": (-16, 0, 14 * math.sin(1.5 * s))}); man.plant()
            small.lay_bat((box[0] - 0.05, box[1] + 0.36, 0.03), 80.0)
        elif sid == "order":                             # hears it, looks up at the roof, swallows
            up = ease(progress(s, 1.9, 2.4))
            small.bat_up(box, 90.0, 0.0, head=62.0 - 24.0 * up)
            man.pose({**{j: v for j, v in small.STANCE["up"]["body"].items()}, "neck": (-4 - 16 * up, 0, 28 - 10 * up), "head": (0, 0, 34 - 12 * up)}); man.plant()
            small.bat_up(box, 90.0, 0.0, head=62.0)
            man.person.express(gaze=-0.5 * up, press=0.75 * math.sin(math.pi * progress(s, 2.5, 3.2)), blink=blink(s, 0.7, 1.85, 3.1), **{"raise": 0.75 * up})
        elif sid in ("crouch", "ball", *AT_BAT):
            low = ease(progress(s, 0.35, 1.25)) if sid == "crouch" else 1.0 if sid == "ball" else 0.45 + 0.03 * math.sin(3 * s)
            small.bat_up(box, 90.0, low)
            man.person.express(frown=0.5, press=0.4, **{"blink": blink(s, 0.25, 2.3), **({"gaze": -0.3} if sid == "ball 2" else {})})
            if sid in ("crouch", "ball"):
                L, Z, r = CFG["low"], SET["zone"], E / 1.85
                z = lambda joint: (man.position(f"{joint}_l")[2] + man.position(f"{joint}_r")[2]) / 2
                shut = ease(progress(low, 0.0, 1.0))
                self.zone.between(lerp(z("knee") + Z["knee"] * r, L["midM"] - L["highM"] / 2, shut), lerp(z("shoulder") - Z["armpit"] * r, L["midM"] + L["highM"] / 2, shut))
                if sid == "ball":
                    self.ball.location, self.ball.rotation_euler = (lerp(0.30, 0.075, ease(progress(s, 0.0, 0.55))), 0.262, L["midM"]), (0.3, 0.5 * s, 0.2)
        elif sid == "base":
            gone = 2.0 * max(0.0, s - 0.25)
            man.place((-0.62 + 0.70 * gone, 0.35 + 0.72 * gone, 0.0), facing_deg((0.7, 0.72)))
            man.pose(walk(gone, E, 0.7)); man.plant()
            man.person.express(smile=0.8)
            fall = ease(progress(s, 0.0, 0.35))
            small.lay_bat((-0.62, 0.40, lerp(0.45, 0.03, fall)), 62.0)
        elif sid in ("bows", "feet"):
            bow = sum(math.sin(math.pi * progress(s, a, a + 0.85)) for a in (0.70, 1.75)) if sid == "bows" else 0.0
            turned = (0.15, 1.0) if sid == "bows" else (-0.25, -1.0)
            man.place((*FIRST, 0.0), facing_deg(turned))
            arms = {"shoulder_r": (-18 * bow, 14 + 24 * bow, 0), "elbow_r": (-20 - 70 * bow, 0, 0), "shoulder_l": (5, -8 - 22 * bow, 0)} if sid == "bows" else {j: v for j, v in poses.CELEBRATE.items()}
            wave = 7 * math.sin(6 * s) if sid == "feet" else 0
            man.pose({**poses.STAND, **arms, "waist": (52 * bow, 0, wave), "neck": (14 * bow - 8 * (sid == "feet"), 0, 0)}); man.plant()
            man.person.express(smile=0.95, talk=0.15, blink=blink(s, 1.7))
        elif sid == "one":
            small.bat_up(box, 90.0, 0.25)
            man.person.express(frown=0.3)
        else:
            man.place(away, 0.0)
            if sid == "alone":                           # the bat he left by the plate
                small.lay_bat((-0.36, 0.42, 0.03), 62.0)

    def _officials(self, sid, s):
        """The umpire shouts, the manager brings the contract, the umpire reads it and points to the plate."""
        ump, boss, sheet = self.umpire, self.boss, self.contract
        if sid in ("shouts", "paper", "reads", "points", *AT_BAT[:1], "ball 3", "ball 4", "one"):
            if sid in ("ball 1", "ball 3", "ball 4", "one"):
                ump.place((0.30, -2.35, 0.0), facing_deg((-0.05, 1.0)))
                ump.pose({**poses.STAND, "waist": (26, 0, 0), "neck": (-16, 0, 0), "hip_l": (-22, -8, 0), "hip_r": (-22, 8, 0), "knee_l": (34, 0, 0), "knee_r": (34, 0, 0)}); ump.plant()
                return
            ump.place((*UMP, 0.0), facing_deg((-0.55, 1.0) if sid != "paper" else (-0.75, 0.75)))
            body = {**poses.STAND, "waist": (8, 0, 0), "neck": (-4, 0, 0)}
            face = {"frown": 0.9, "blink": blink(s, 0.6, 1.9)}
            if sid == "shouts":
                loud = math.sin(math.pi * progress(s, 1.15, 1.5)) + math.sin(math.pi * progress(s, 1.5, 2.0)) + 0.6 * math.sin(math.pi * progress(s, 0.45, 0.8))
                body.update({"neck": (-8 + 4 * loud, 0, 0), "shoulder_l": (-30 - 10 * loud, -30, 0), "elbow_l": (-60, 0, 0), "shoulder_r": (-30 - 10 * loud, 30, 0), "elbow_r": (-60, 0, 0)})
                face.update({"talk": min(1.0, 0.9 * loud), "raise": 0.4 * loud})
            elif sid == "points":
                out = ease(progress(s, 0.35, 0.6))
                body = poses.mix(body, {**body, "shoulder_r": (-68, 6, 0), "elbow_r": (-4, 0, 0), "fingers_r": (60, 35, 0), "waist": (10, 0, 18)}, out)
                face["talk"] = 0.5 * math.sin(math.pi * progress(s, 0.5, 1.1))
            has = sid == "reads" or (sid == "paper" and s > 2.2)
            if has:
                body.update({"shoulder_l": (-38, -4, 0), "elbow_l": (-72, 0, 0), "neck": (20 if sid == "reads" else 16, 0, 6 + (5 * math.sin(3.4 * s) if sid == "reads" else 0))})
                face["frown"] = 0.7
            ump.pose(body); ump.plant(); ump.person.express(**face)
            hand = ump.position("wrist_l")
            if has:
                sheet.hold((hand[0] - 0.10, hand[1] + 0.10, hand[2] + 0.13), 38.0 if sid == "paper" else 28.0)
        if sid == "paper":                               # he walks in with it and holds it out
            gone, reach = 1.9 * min(s, 1.7), ease(progress(s, 1.45, 1.95)) * (1 - ease(progress(s, 2.4, 2.9)))
            boss.place((BOSS[0] - 0.85 * (3.23 - gone), BOSS[1] - 0.35 * (3.23 - gone), 0.0), facing_deg((0.92, 0.36) if s < 1.6 else (0.95, 0.25)))
            stride = walk(gone, boss.h, 0.42 * (1 - ease(progress(s, 1.5, 1.75))))
            boss.pose(poses.onto(stride, {"shoulder_r": (-58, 4, 0), "elbow_r": (-22, 0, 0)}, reach)); boss.plant()
            boss.person.express(smile=0.5 * ease(progress(s, 3.0, 3.6)), blink=blink(s, 1.2, 3.3))
            if s <= 2.2:
                hand = boss.position("wrist_r"); sheet.hold((hand[0] + 0.12, hand[1] + 0.03, hand[2] + 0.05), 70.0)

    def _battery(self, sid, s):
        """The catcher and the pitcher: the four pitches, all high."""
        cat, cain, C = self.catcher, self.cain, baseball.PLAYERS["catcher"]
        if sid == "knees":
            down = ease(progress(s, 0.45, 1.05))
            cat.place((0.0, -1.05, 0.0), 180.0)
            cat.pose(poses.mix({**poses.STAND, "waist": (8, 0, 0)}, KNEEL, down))
            cat.root.location.z = lerp(0.0, CFG["kneelM"], down)
            cat.reach("_l", lerp3((0.25, -0.75, 1.0), CFG["mittRest"], down), C["poles"]["_l"])
        elif sid in (*AT_BAT, "one"):
            cat.place((0.0, -1.05, CFG["kneelM"]), 180.0); cat.pose(KNEEL)
            mitt = CFG["mittRest"]
            if sid in CFG["catch"]:
                at, to = CFG["catch"][sid]
                flight = Flight(self.release, to, (0.0, 0.0, -9.81), math.dist(self.release, to) / CFG["pitchMs"])
                since = s - (at - flight.seconds)
                self.pitcher.pose_at(since, 0.9)
                self.ball.location = self.pitcher.hand() if since < 0 else flight.at(min(since, flight.seconds))
                self.ball.rotation_euler = (-60.0 * min(since, flight.seconds), 0.0, 0.3)
                mitt = lerp3(mitt, to, ease(progress(since, 0.1, flight.seconds)))
            cat.reach("_l", mitt, C["poles"]["_l"]); cat.reach("_r", C["free"], C["poles"]["_r"])
        if sid == "laugh":
            shake = math.sin(2 * math.pi * 3.4 * s)
            cain.place((*baseball.rubber_front()[:2], baseball.DIMENSIONS["moundHeightM"]), 0.0)
            cain.pose({**poses.STAND, "waist": (6 + 2.0 * shake, 0, 0), "neck": (-10 + 3 * shake + 14 * ease(progress(s, 1.0, 1.4)), 0, -8), "shoulder_l": (-14, -10, 0), "elbow_l": (-70, 0, 0)}); cain.plant(baseball.DIMENSIONS["moundHeightM"])
            cain.person.express(smile=1.0, talk=0.30 + 0.16 * shake, blink=0.35 + 0.1 * shake)

    def targets(self):
        return [*super().targets(), (self.contract.root, ("location", "rotation_euler")), *[(o, ("scale",)) for o, _ in self.flashes]]


def build(timing):
    bake(Film(), timing)
