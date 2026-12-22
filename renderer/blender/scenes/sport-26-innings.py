"""sport-26-innings: two pitchers, 26 innings, no winner.

One mound serves both pitchers in turn (Brooklyn in the light kit, Boston in the dark). A long
scoreboard in the outfield fills up inning by inning as the camera travels along it, the baseballs of
one arm's day lie in rows on the grass, and the afternoon fades to dusk by dimming the sun and the sky."""
import math

import bpy

from lib import draw, lighting, mesh, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import ease, facing_deg, lerp
from lib.nodes import material
from lib.timing import progress
from sports import baseball

LIGHT, DARK = None, (0.05, 0.055, 0.07)
CFG = {
    "contact": (0.02, 0.50, 0.85), "pitchMs": 36.0, "windupS": 1.3, "swingS": 0.16, "gravityMs2": 9.81, "releaseShortM": 1.9,
    "mitt": (0.05, -0.45, 0.60),
    # who is on the mound, from when
    "mound": [{"when": ("scene", "hook"), "team": "light"}, {"when": ("word", "in 1", "hook"), "team": "dark"}, {"when": ("scene", "when"), "team": "light"},
              {"when": ("word", "and Joe", "arms", -0.1), "team": "dark"}, {"when": ("scene", "pitches"), "team": "light"}],
    "clock": [                                            # seconds from when the pitch crosses the plate
        {"when": ("scene", "hook"), "v": -1.5},
        {"when": ("word", "in 1", "hook", -0.001), "v": 0.2, "hold": True},
        {"when": ("word", "in 1", "hook"), "v": -1.7, "cut": True},
        {"when": ("sceneEnd", "hook"), "v": 0.6},
        {"when": ("scene", "arms"), "v": -2.6, "cut": True},
        {"when": ("word", "and Joe", "arms", -0.101), "v": 0.3, "hold": True},
        {"when": ("word", "and Joe", "arms", -0.1), "v": -1.8, "cut": True},
        {"when": ("sceneEnd", "arms"), "v": 1.0},
        {"when": ("scene", "pitches"), "v": -9.0, "cut": True},
    ],
    "daylight": [                                         # 1 the afternoon .. 0 too dark to see
        {"when": ("scene", "hook"), "v": 1.0}, {"when": ("scene", "zeros"), "v": 1.0}, {"when": ("sceneEnd", "zeros"), "v": 0.45},
        {"when": ("scene", "arms"), "v": 0.75, "cut": True}, {"when": ("sceneEnd", "arms"), "v": 0.5}, {"when": ("scene", "dark"), "v": 0.35, "cut": True},
        {"when": ("word", "too dark", "dark"), "v": 0.22}, {"when": ("sceneEnd", "close"), "v": 0.24},
    ],
    "sun": (0.05, 4.4), "sky": (0.012, 0.12),
    # the scoreboard: 26 columns, Brooklyn over Boston; runs by inning, the rest are zeros
    "board": {"innings": 26, "runs": {("top", 5): 1, ("bottom", 6): 1}, "stepM": 1.15, "digitM": 0.95, "rowsZ": (3.05, 1.55), "headZ": 4.35, "headM": 0.5,
              "at": (0.0, 62.0), "heightM": 4.9, "marginM": 1.0, "thickM": 0.3, "color": (0.018, 0.045, 0.030), "ink": (0.85, 0.84, 0.78), "inkGlow": 0.35,
              "run": (1.0, 0.72, 0.08), "runGlow": 2.6, "legsM": 0.16, "popS": 0.18,
              "early": 6, "from": ("word", "nothing", "zeros"), "to": ("sceneEnd", "zeros", -0.5)},
    "balls": {"rows": 20, "columns": 15, "stepM": 0.155, "at": (0.0, 11.4), "groups": 10, "color": (0.80, 0.79, 0.75), "from": ("word", "guessed", "pitches"), "overS": 1.5, "popS": 0.25,
              "scene": "pitches"},
    "umpire": {"scene": "dark", "at": (0.35, 1.9), "heightM": 1.82, "kit": (0.16, 0.16, 0.18), "from": ("word", "stops", "dark", -0.3), "s": 0.4,
               "stop": {"shoulder_l": (-165, -35, 0), "shoulder_r": (-165, 35, 0), "elbow_l": (-10, 0, 0), "elbow_r": (-10, 0, 0)}},
    "pair": {"scene": "close", "at": [(-0.62, 15.6), (0.62, 15.6)], "bow": {**poses.STAND, "neck": (22, 0, 0), "head": (14, 0, 0), "waist": (10, 0, 0)}},
    "fStop": 8.0,
    "camera": [
        {"when": ("scene", "hook"), "on": "mound", "eye": (1.9, -4.6, 0.9), "look": (0.0, -0.6, 1.25), "fov": 42.0},
        {"when": ("word", "in 1", "hook", -0.001), "on": "mound", "eye": (1.5, -4.2, 0.9), "look": (0.0, -0.8, 1.25), "fov": 42.0},
        {"when": ("word", "in 1", "hook"), "on": "mound", "eye": (-1.5, 5.0, 1.9), "look": (-0.1, -4.0, 0.9), "fov": 44.0, "cut": True},
        {"when": ("sceneEnd", "hook"), "on": "mound", "eye": (-1.1, 4.3, 2.0), "look": (0.0, -5.0, 0.9), "fov": 44.0},
        {"when": ("scene", "when"), "on": "inning 5", "eye": (-1.4, -9.5, 0.6), "look": (0.4, 0.0, 0.4), "fov": 46.0, "cut": True},
        {"when": ("word", "and Boston", "when"), "on": "inning 5", "eye": (-0.2, -7.4, 0.2), "look": (0.2, 0.0, 0.3), "fov": 46.0},
        {"when": ("sceneEnd", "when"), "on": "inning 6", "eye": (0.4, -7.0, 0.0), "look": (0.0, 0.0, 0.2), "fov": 46.0},
        {"when": ("scene", "zeros"), "on": "inning 6", "eye": (-0.6, -6.6, 0.3), "look": (1.6, 0.0, 0.3), "fov": 48.0, "cut": True},
        {"when": ("sceneEnd", "zeros"), "on": "inning 26", "eye": (-7.0, -8.6, 1.2), "look": (-2.2, 0.0, 0.3), "fov": 48.0},
        {"when": ("scene", "arms"), "on": "mound", "eye": (-2.6, -3.6, 0.8), "look": (0.0, -0.5, 1.25), "fov": 42.0, "cut": True},
        {"when": ("word", "and Joe", "arms", -0.101), "on": "mound", "eye": (-1.9, -3.8, 0.8), "look": (0.0, -0.7, 1.25), "fov": 42.0},
        {"when": ("word", "and Joe", "arms", -0.1), "on": "mound", "eye": (2.8, -3.4, 0.9), "look": (0.0, -0.5, 1.25), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "arms"), "on": "mound", "eye": (1.6, -4.2, 0.8), "look": (0.0, -0.9, 1.25), "fov": 42.0},
        {"when": ("scene", "pitches"), "on": "balls", "eye": (0.9, -3.4, 1.5), "look": (0.0, 1.2, 0.2), "fov": 50.0, "cut": True},
        {"when": ("sceneEnd", "pitches"), "on": "balls", "eye": (0.4, -3.3, 2.4), "look": (0.0, 1.4, 0.2), "fov": 52.0},
        {"when": ("scene", "dark"), "eye": (-1.2, 6.6, 1.2), "look": (0.35, 1.9, 1.35), "fov": 46.0, "cut": True},
        {"when": ("sceneEnd", "dark"), "eye": (-0.5, 6.0, 1.1), "look": (0.35, 1.9, 1.45), "fov": 46.0},
        {"when": ("scene", "close"), "eye": (1.4, 10.8, 1.0), "look": (0.0, 15.6, 1.35), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "close"), "eye": (0.3, 9.6, 1.3), "look": (0.0, 15.6, 1.45), "fov": 42.0},
    ],
    "away": (0.0, -60.0, -60.0),
}


def _ink(name, color, strength):
    return material(name, lambda g: g.principled(Base_Color=(*color, 1), Roughness=0.6, Emission_Color=(*color, 1), Emission_Strength=strength))


def _digit(name, text, height, at, mat):
    """A painted number standing up, facing home plate, centred on at (x, y, z)."""
    data = bpy.data.curves.new(name, "FONT")
    data.body, data.size, data.align_x, data.align_y = text, height * 1.38, "CENTER", "CENTER"
    data.offset, data.extrude = 0.012 * height, 0.01
    data.materials.append(mat)
    obj = mesh.link(bpy.data.objects.new(name, data))
    obj.location, obj.rotation_euler = at, (math.pi / 2, 0.0, 0.0)
    return obj


class Scoreboard:
    """26 innings in a row, Brooklyn over Boston; fill(t) paints the late innings one after another."""

    def __init__(self, timing):
        B = CFG["board"]
        self.n, (cx, self.y) = B["innings"], B["at"]
        self.x0 = cx - (self.n - 1) / 2 * B["stepM"]
        wide, front = self.n * B["stepM"] + 2 * B["marginM"], self.y - B["thickM"] / 2 - 0.02
        wood = material("board", lambda g: g.principled(Base_Color=(*B["color"], 1), Roughness=0.7))
        mesh.box("board", (cx, self.y, B["heightM"] / 2 + 0.45), (wide, B["thickM"], B["heightM"]), wood)
        for z in (B["headZ"] - 0.45, (B["rowsZ"][0] + B["rowsZ"][1]) / 2):
            mesh.box(f"rule {z:.1f}", (cx, front, z), (wide - 0.4, 0.012, 0.03), _ink("chalk", B["ink"], B["inkGlow"]))
        ink, run = _ink("ink", B["ink"], B["inkGlow"]), _ink("run", B["run"], B["runGlow"])
        self.late = []
        for i in range(1, self.n + 1):
            _digit(f"inning {i}", str(i), B["headM"], (self.x(i), front, B["headZ"]), ink)
            for half, z in zip(("top", "bottom"), B["rowsZ"]):
                scored = B["runs"].get((half, i), 0)
                obj = _digit(f"{half} {i}", str(scored), B["digitM"], (self.x(i), front, z), run if scored else ink)
                if i > B["early"]:
                    self.late.append((obj, (i - B["early"] - 1 + (half == "bottom") * 0.5) / (self.n - B["early"])))
        self.span = [when(timing, B[k]) for k in ("from", "to")]

    def x(self, inning):
        return self.x0 + (inning - 1) * CFG["board"]["stepM"]

    def middle(self, inning):
        return (self.x(inning), self.y, sum(CFG["board"]["rowsZ"]) / 2)

    def fill(self, t):
        a, b = self.span
        for obj, share in self.late:
            at = lerp(a, b, share)
            obj.scale = [ease(progress(t, at, at + CFG["board"]["popS"]))] * 3


def _balls():
    """300 baseballs in rows on the grass, in groups that appear one after another."""
    B = CFG["balls"]
    r = baseball.DIMENSIONS["ballDiameterM"] / 2
    mat = material("day's balls", lambda g: g.principled(Base_Color=(*B["color"], 1), Roughness=0.55))
    per, groups = B["rows"] // B["groups"], []
    for g in range(B["groups"]):
        first = draw.sphere(f"balls {g}", r, mat, 10, 14)
        verts, faces = [tuple(v.co) for v in first.data.vertices], [tuple(p.vertices) for p in first.data.polygons]
        spots = [((c - (B["columns"] - 1) / 2) * B["stepM"], (g * per + k) * B["stepM"]) for k in range(per) for c in range(B["columns"])]
        n = len(verts)
        bpy.data.objects.remove(first)
        groups.append(mesh.mesh_object(f"balls {g}", [(x + dx, y + dy, z + r) for dx, dy in spots for x, y, z in verts],
                                       [tuple(i + s * n for i in f) for s in range(len(spots)) for f in faces], mat))
    return groups


def build(timing):
    baseball.field()
    baseball.outfield_stands()
    lamps = lighting.stadium_day()
    sky = bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"]
    kits = {"light": LIGHT, "dark": DARK}
    pitchers = {team: baseball.Pitcher(baseball.rubber_front()[1] - CFG["releaseShortM"], kit=kit) for team, kit in kits.items()}
    batters = {team: baseball.Batter(CFG["contact"], kit=kits["dark" if team == "light" else "light"]) for team in kits}
    at_bats = {team: baseball.AtBat(p, batters[team], CFG["contact"], CFG["pitchMs"], CFG["windupS"], CFG["swingS"], CFG["gravityMs2"]) for team, p in pitchers.items()}
    baseball.catcher()
    board, groups, ball = Scoreboard(timing), _balls(), baseball.ball()
    B, U, P = CFG["balls"], CFG["umpire"], CFG["pair"]
    umpire = Figure("umpire", U["heightM"], U["kit"], location=(*U["at"], 0.0), facing_deg=facing_deg((0.0, 1.0)))
    baseball.dress(umpire, "batter")
    clock, daylight = Track(timing, CFG["clock"]), Track(timing, CFG["daylight"])
    turns = [(when(timing, m["when"]), m["team"]) for m in CFG["mound"]]
    spans = {sid: timing.scene(sid) for sid in timing.scenes}
    balls_from, stops = when(timing, B["from"]), when(timing, U["from"])
    rubber = baseball.rubber_front()
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "mound": lambda: tuple(rubber), "balls": lambda: (*B["at"], 0.0), **{f"inning {i}": (lambda i=i: board.middle(i)) for i in (5, 6, CFG["board"]["innings"])}})

    def update(t):
        now = next(sid for sid, (a, _) in reversed(spans.items()) if t >= a)
        team = next(who for a, who in reversed(turns) if t >= a)
        light = daylight.at(t)
        for lamp in lamps:
            lamp.data.energy = lerp(*CFG["sun"], light)
        sky.default_value = lerp(*CFG["sky"], light)
        for name, at_bat in at_bats.items():
            held = at_bat.pose(clock.at(t))
            if name == team:
                ball.location = held or CFG["mitt"]
            else:
                pitchers[name].fig.place(CFG["away"])
            if name != team or now == U["scene"]:
                batters[name].fig.place(CFG["away"])
                batters[name].bat.location = CFG["away"]
        if now == P["scene"]:
            ball.location = CFG["away"]
            for p, at in zip(pitchers.values(), P["at"]):
                p.fig.place((*at, 0.0), facing_deg((0.0, -1.0)))
                p.fig.pose(P["bow"])
                p.fig.plant()
        umpire.place((*U["at"], 0.0) if now == U["scene"] else CFG["away"])
        umpire.pose(poses.mix(poses.STAND, U["stop"], ease(progress(t, stops, stops + U["s"]))))
        umpire.plant() if now == U["scene"] else None
        for i, g in enumerate(groups):
            a = balls_from + i / len(groups) * B["overS"]
            k = ease(progress(t, a, a + B["popS"])) if now == B["scene"] else 0.0
            g.location, g.scale = (*B["at"], 0.0) if k > 0 else CFG["away"], (1.0, 1.0, max(k, 1e-3))
        board.fill(t)
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location",)), *cam.targets(), *umpire.targets(), *[x for a in at_bats.values() for x in a.targets()],
                              *[(g, ("location", "scale")) for g in groups], *[(o, ("scale",)) for o, _ in board.late],
                              *[(lamp.data, ("energy",)) for lamp in lamps], (sky, ("default_value",))],
             cuts=[*cam.cuts(), *(a for a, _ in turns), *(a for a, _ in spans.values())])
