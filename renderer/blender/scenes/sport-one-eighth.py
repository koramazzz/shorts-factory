"""sport-one-eighth: the 3-foot-7 batter with a strike zone as high as half a baseball.

Everyone is the same generic figure; the batter hangs, with his bat, from an empty that shrinks both
to his true height. The pitcher's four pitches all pass over him into the catcher's raised mitt. A
glowing slab over the plate shows the strike zone at true size, a ball held in front of it."""
import math

import bpy
from mathutils import Vector

from lib import draw, lighting, mesh, poses, rig
from lib.director import Camera
from lib.figure import Figure
from lib.keys import Track, when
from lib.motion import Flight, ease, facing_deg, lerp3
from lib.timing import progress
from sports import baseball

LIGHT, DARK = None, (0.05, 0.055, 0.07)
CFG = {
    "heightM": 1.0922, "modelM": 1.85,                       # 3 ft 7 in; the figure is posed at the model's height, then shrunk
    "box": (-0.62, 0.22), "teammate": {"heightM": 1.88, "at": (-3.55, 1.55), "facing": (0.45, 1.0)}, "beside": (-2.75, 1.75),
    "umpire": {"heightM": 1.82, "at": (0.32, -2.05), "kit": (0.16, 0.16, 0.18)},
    # his stance: upright and crouched, and in each the hands (his own frame, facing -Y, model size) and the bat's direction
    "stance": {
        "up": {"body": {"hip_l": (-14, -10, 0), "knee_l": (26, 0, 0), "hip_r": (-14, 10, 0), "knee_r": (26, 0, 0), "waist": (12, 0, -8)},
               "hands": (-0.20, -0.20, 1.33), "bat": (-0.30, 0.42, 0.86)},
        "low": {"body": {"hip_l": (-102, -14, 0), "knee_l": (112, 0, 0), "hip_r": (-102, 14, 0), "knee_r": (112, 0, 0), "ankle_l": (-24, 0, 0),
                         "ankle_r": (-24, 0, 0), "waist": (48, 0, -8), "neck": (-22, 0, 0)},
                "hands": (-0.18, -0.52, 0.98), "bat": (-0.35, 0.40, 0.85)},
        "headTurn": 72.0, "grip": (75, 45, 0), "grips": {"_l": 0.05, "_r": 0.14}, "wristFromGripM": 0.07,
        "poles": {"_l": (0.3, 0.0, -1.0), "_r": (-0.6, -0.4, -1.0)},
    },
    "crouch": [
        {"when": ("scene", "hook"), "v": 0.0}, {"when": ("scene", "orders"), "v": 0.0}, {"when": ("word", "Crouch", "orders"), "v": 0.0},
        {"when": ("word", "low", "orders"), "v": 1.0}, {"when": ("scene", "loop"), "v": 0.25, "cut": True}, {"when": ("sceneEnd", "loop"), "v": 0.0},
    ],
    "zone": {"highM": 0.0381, "z": 0.40, "liftM": 0.004, "deepM": 0.012, "look": {"color": (1.0, 0.72, 0.08), "strength": 5.0, "alpha": 0.92},
             "from": ("word", "strike zone", "zone"), "to": ("sceneEnd", "zone"), "growS": 0.4,
             "ball": {"from": ("word", "A baseball", "zone"), "at": (0.10, 0.44, 0.40)}},
    # the four pitches: each lands in the mitt a beat after its word, this high over the plate
    "pitches": [{"word": "1.", "to": (0.06, -0.42, 1.02)}, {"word": "2.", "to": (-0.10, -0.42, 1.12)}, {"word": "3.", "to": (0.14, -0.42, 0.98)},
                {"word": "4.", "to": (0.0, -0.42, 1.08)}],
    "pitchMs": 27.0, "lateS": 0.12, "windupS": 0.9, "gravityMs2": 9.81, "releaseShortM": 1.9, "mittRest": (0.05, -0.45, 0.60),
    "walk": {"from": ("word", "He walks", "walk", -0.05), "metresS": 1.5, "startM": 1.4, "amount": 0.42, "strideShare": 0.5},
    "leftBat": {"at": (-0.42, 0.62, 0.032), "turnDeg": 62.0, "scene": "ban"},
    "away": (0.0, -60.0, -60.0), "fStop": 6.3,
    "camera": [
        {"when": ("scene", "hook"), "on": "plate", "eye": (0.9, 4.1, 1.05), "look": (-0.15, -0.6, 0.92), "fov": 40.0},
        {"when": ("sceneEnd", "hook"), "on": "plate", "eye": (0.45, 3.3, 0.95), "look": (-0.25, -0.4, 0.85), "fov": 40.0},
        {"when": ("scene", "when"), "on": "beside", "eye": (1.9, 3.6, 1.25), "look": (-0.35, 0.0, 0.98), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "when"), "on": "beside", "eye": (1.1, 3.3, 1.05), "look": (-0.25, 0.0, 0.92), "fov": 38.0},
        {"when": ("scene", "orders"), "on": "plate", "eye": (1.3, 1.9, 0.75), "look": (-0.6, 0.15, 0.60), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "orders"), "on": "plate", "eye": (0.95, 2.1, 0.62), "look": (-0.5, 0.15, 0.48), "fov": 42.0},
        {"when": ("scene", "zone"), "on": "plate", "eye": (0.45, 2.5, 0.66), "look": (-0.28, 0.2, 0.46), "fov": 36.0, "cut": True},
        {"when": ("word", "A baseball", "zone"), "on": "plate", "eye": (0.45, 1.95, 0.56), "look": (-0.14, 0.2, 0.42), "fov": 35.0},
        {"when": ("sceneEnd", "zone"), "on": "plate", "eye": (0.40, 1.70, 0.52), "look": (-0.07, 0.2, 0.41), "fov": 34.0},
        {"when": ("scene", "walk"), "on": "plate", "eye": (0.75, 3.9, 1.15), "look": (-0.15, 0.0, 0.80), "fov": 40.0, "cut": True},
        {"when": ("word", "Ball 2", "walk", -0.05), "on": "plate", "eye": (2.0, 1.9, 0.50), "look": (-0.35, -0.25, 0.85), "fov": 44.0, "cut": True},
        {"when": ("word", "Ball 3", "walk", -0.05), "on": "plate", "eye": (0.95, -2.3, 1.30), "look": (-0.25, 6.0, 0.80), "fov": 48.0, "cut": True},
        {"when": ("word", "Ball 4", "walk", -0.05), "on": "plate", "eye": (0.55, 3.3, 1.0), "look": (-0.2, 0.0, 0.78), "fov": 40.0, "cut": True},
        {"when": ("word", "He walks", "walk", -0.05), "on": "small", "eye": (2.7, 1.9, 0.85), "look": (0.0, 0.0, 0.72), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "walk"), "on": "small", "eye": (2.4, 2.5, 0.75), "look": (-0.1, 0.0, 0.80), "fov": 42.0},
        {"when": ("scene", "ban"), "on": "plate", "eye": (0.9, 2.5, 1.25), "look": (-0.20, 0.35, 0.05), "fov": 42.0, "cut": True},
        {"when": ("sceneEnd", "ban"), "on": "plate", "eye": (0.35, 1.75, 0.70), "look": (-0.24, 0.50, 0.03), "fov": 38.0},
        {"when": ("scene", "loop"), "on": "plate", "eye": (0.6, 2.4, 0.70), "look": (-0.62, 0.15, 0.68), "fov": 40.0, "cut": True},
        {"when": ("sceneEnd", "loop"), "on": "plate", "eye": (0.9, 4.1, 1.05), "look": (-0.15, -0.6, 0.92), "fov": 40.0},
    ],
}
TO_FIRST, TO_PITCHER, TO_PLATE = (math.sqrt(0.5), math.sqrt(0.5)), (0.0, 1.0), (1.0, 0.0)


class SmallBatter:
    """The batter at his true height: a model-size figure and bat hanging from an empty that shrinks them."""

    def __init__(self):
        self.shrink = CFG["heightM"] / CFG["modelM"]
        self.fig = Figure("small", CFG["modelM"], LIGHT)
        baseball.dress(self.fig, "batter")
        self.bat = baseball.bat(self.fig.mats["accent"])
        self.frame = mesh.link(bpy.data.objects.new("true height", None))
        self.frame.scale = [self.shrink] * 3
        self.fig.root.parent = self.bat.parent = self.frame

    def _model(self, xy):
        """A place on the field in the model's own (unshrunk) coordinates."""
        return (xy[0] / self.shrink, xy[1] / self.shrink, 0.0)

    def stand(self, xy, way, pose):
        self.fig.place(self._model(xy), facing_deg(way))
        self.fig.pose(pose)
        self.fig.plant()

    def bat_up(self, xy, way, crouch):
        """In his stance with the bat on his shoulder, crouch 0 upright .. 1 as low as he can."""
        S = CFG["stance"]
        a, b = S["up"], S["low"]
        body = poses.mix(a["body"], b["body"], crouch)
        self.stand(xy, way, {**body, "head": (0.0, 0.0, S["headTurn"]), "fingers_l": S["grip"], "fingers_r": S["grip"]})
        turn = self.fig.root.matrix_basis.to_3x3()
        ground = Vector(self._model(xy))
        along = (turn @ Vector(lerp3(a["bat"], b["bat"], crouch))).normalized()
        knob = ground + turn @ Vector(lerp3(a["hands"], b["hands"], crouch)) - along * S["wristFromGripM"]
        self.bat.location = knob
        self.bat.rotation_euler = Vector((0, 0, 1)).rotation_difference(along).to_euler()
        for side, at in S["grips"].items():
            grip = knob + along * at
            shoulder = Vector(self.fig.position(f"shoulder{side}"))
            self.fig.reach(side, grip + (shoulder - grip).normalized() * S["wristFromGripM"], turn @ Vector(S["poles"][side]))

    def lay_bat(self, at, turn_deg):
        self.bat.location = [c / self.shrink for c in at]
        self.bat.rotation_euler = (math.pi / 2, 0.0, math.radians(turn_deg))

    def targets(self):
        return [*self.fig.targets(), (self.bat, ("location", "rotation_euler"))]


def _zone():
    """The strike zone at true size: a glowing slab over the plate, as high as the rules gave him."""
    Z, w = CFG["zone"], baseball.DIMENSIONS["plateWidthM"]
    slab = mesh.box("strike zone", (0.0, 0.0, 0.0), (w, Z["deepM"], Z["highM"]), draw.glow("strike zone", Z["look"]))
    slab.location = (0.0, w / 2, Z["z"])
    return slab


def build(timing):
    baseball.field()
    baseball.outfield_stands()
    lighting.stadium_day()
    small, slab, ball = SmallBatter(), _zone(), baseball.ball()
    pitcher = baseball.Pitcher(baseball.rubber_front()[1] - CFG["releaseShortM"], kit=DARK)
    catcher, C = baseball.catcher(DARK), baseball.PLAYERS["catcher"]
    U, M = CFG["umpire"], CFG["teammate"]
    umpire = Figure("umpire", U["heightM"], U["kit"], location=(*U["at"], 0.0), facing_deg=facing_deg(TO_PITCHER))
    baseball.dress(umpire, "batter")
    umpire.pose({**poses.STAND, "waist": (22, 0, 0), "neck": (-14, 0, 0)})
    umpire.plant()
    mate = Figure("teammate", M["heightM"], LIGHT, location=(*M["at"], 0.0), facing_deg=facing_deg(M["facing"]))
    baseball.dress(mate, "batter")
    mate.pose(poses.STAND)
    mate.plant()
    pitcher.pose(1.0)
    release, g = pitcher.hand(), (0.0, 0.0, -CFG["gravityMs2"])
    pitches = [(when(timing, ("word", p["word"], "walk", CFG["lateS"])), Flight(release, p["to"], g, math.dist(release, p["to"]) / CFG["pitchMs"]))
               for p in CFG["pitches"]]
    crouch, spans = Track(timing, CFG["crouch"]), {sid: timing.scene(sid) for sid in timing.scenes}
    W, Z, L = CFG["walk"], CFG["zone"], CFG["leftBat"]
    walks, zone_from, zone_to, ball_from = (when(timing, k) for k in (W["from"], Z["from"], Z["to"], Z["ball"]["from"]))
    here = {"small": (*CFG["box"], 0.0)}
    cam = Camera(timing, CFG["camera"], CFG["fStop"], {
        "plate": lambda: (0.0, 0.0, 0.0), "beside": lambda: (*CFG["beside"], 0.0), "small": lambda: here["small"]})

    def the_batter(t, now):
        xy = CFG["box"]
        if now == L["scene"]:
            small.fig.place(CFG["away"])
            small.lay_bat(L["at"], L["turnDeg"])
        elif now == "walk" and t >= walks:
            gone = W["metresS"] * (t - walks)
            xy = tuple(c + d * (W["startM"] + gone) for c, d in zip(xy, TO_FIRST))
            stride = poses.sprint(gone / (poses.STRIDE_M * small.shrink * W["strideShare"]))
            small.stand(xy, TO_FIRST, poses.mix(poses.STAND, stride, W["amount"]))
            small.lay_bat(L["at"], L["turnDeg"])
        elif now == "when":
            xy = CFG["beside"]
            small.bat_up(xy, M["facing"], 0.0)
        else:
            small.bat_up(xy, TO_PLATE, crouch.at(t))
        here["small"] = (*xy, 0.0)

    def the_pitch(t, now):
        """The pitcher and where the ball and the mitt are: the pitch on its way, or the last one caught."""
        lands, flight = next(((s, f) for s, f in pitches if t <= s + CFG["lateS"]), pitches[-1])
        if now != "walk":
            pitcher.pose(0.0)
            return CFG["mittRest"], CFG["mittRest"]
        since = t - (lands - flight.seconds)
        pitcher.pose_at(since, CFG["windupS"])
        at = pitcher.hand() if since < 0 else flight.at(min(since, flight.seconds))
        return at, lerp3(CFG["mittRest"], flight.at(flight.seconds), ease(progress(since, -0.1, flight.seconds)))

    def update(t):
        now = next(sid for sid, (a, _) in reversed(spans.items()) if t >= a)
        the_batter(t, now)
        at, mitt = the_pitch(t, now)
        catcher.pose(baseball.POSES["catcher"])
        catcher.reach("_l", mitt, C["poles"]["_l"])
        catcher.reach("_r", C["free"], C["poles"]["_r"])
        shown = now == "zone" and t >= ball_from
        ball.location = Z["ball"]["at"] if shown else at
        mate.root.location.x = M["at"][0] if now == "when" else CFG["away"][1]
        k = ease(progress(t, zone_from, zone_from + Z["growS"])) if zone_from <= t < zone_to else 0.0
        slab.scale = (k, 1.0, 1.0) if k > 0 else (0.0, 0.0, 0.0)
        cam.update(t)

    rig.bake(timing, update, [(ball, ("location",)), (slab, ("scale",)), (mate.root, ("location",)), *cam.targets(), *small.targets(),
                              *pitcher.fig.targets(), *catcher.targets()],
             cuts=[*cam.cuts(), *(a for a, _ in spans.values())])
