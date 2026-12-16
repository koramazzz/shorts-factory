"""Demo scene for the worker's test render (python -m worker test) and a template for topic scenes:
a faceless pitcher on the mound winds up and throws on the word "pitch", the ball breaks toward the
plate until "late." ends, and the camera rides from behind the plate in toward the ball.

A topic's scene module looks the same: renderer/blender/scenes/<id>.py with CFG at the top and a
build(timing) function that makes the set, the cast and the camera, then bakes their motion."""
from lib import camera, lighting, poses, rig
from lib.figure import Figure
from lib.motion import Flight, ease, lerp, lerp3
from lib.timing import progress
from sports import baseball

CFG = {
    "windup": "Watch",                      # the wind-up starts on this word
    "release": "pitch.",                    # and the ball leaves the hand as this word ends
    "arrive": "late.",                      # the ball reaches the plate as this word ends
    "plateArrivalM": (-0.12, 0.35, 0.62),   # where the ball crosses the front of the plate
    "accelMs2": (-5.0, 0.0, -15.0),         # gravity plus the curveball's downward and sideways break
    "flightS": 0.5,                         # real seconds of flight (shown in slow motion)
    "eye": {"start": (1.6, -4.2, 1.35), "end": (0.9, -2.2, 1.0)},
    "fov": {"start": 34.0, "end": 22.0},
    "fStop": 2.2,
    "poses": {
        "set": {"shoulder_r": (20, 0, -10), "elbow_r": (-80, 0, 0), "shoulder_l": (20, 0, 10), "elbow_l": (-80, 0, 0)},
        "cocked": {"hip_l": (-85, 0, 0), "knee_l": (95, 0, 0), "waist": (0, 0, -35), "shoulder_r": (150, 0, -25),
                   "elbow_r": (-70, 0, 0), "shoulder_l": (-60, 0, 30), "elbow_l": (-40, 0, 0)},
        "release": {"hip_l": (-30, 0, 0), "knee_l": (30, 0, 0), "hip_r": (20, 0, 0), "waist": (25, 0, 20),
                    "shoulder_r": (-40, 0, -10), "elbow_r": (-10, 0, 0), "shoulder_l": (10, 0, 40), "elbow_l": (-60, 0, 0)},
    },
}


def build(timing):
    baseball.field()
    lighting.stadium_evening()
    ball = baseball.ball()
    pitcher = Figure("pitcher")
    baseball.dress(pitcher, "pitcher")
    pitcher.place(baseball.rubber_front())
    cam = camera.create(focus=ball, fstop=CFG["fStop"])

    release, arrive = timing.at(CFG["release"], end=True), timing.at(CFG["arrive"], end=True)
    windup = (timing.at(CFG["windup"]), release)
    flight = None
    P = CFG["poses"]

    def update(t):
        nonlocal flight
        k = progress(t, *windup)
        pose = poses.mix(P["set"], P["cocked"], ease(k / 0.7)) if k < 0.7 else \
            poses.mix(P["cocked"], P["release"], ease((k - 0.7) / 0.3))
        pitcher.pose(pose)
        hand = pitcher.position("wrist_r")
        if t < release:
            ball.location = hand
        else:
            flight = flight or Flight(hand, CFG["plateArrivalM"], CFG["accelMs2"], CFG["flightS"])
            ball.location = flight.at(CFG["flightS"] * progress(t, release, arrive))
        ball.rotation_euler = (t * 40.0, 0.0, t * 6.0)
        m = ease(t / timing.total)
        camera.aim(cam, lerp3(CFG["eye"]["start"], CFG["eye"]["end"], m), list(ball.location),
                   lerp(CFG["fov"]["start"], CFG["fov"]["end"], m))

    rig.bake(timing, update, [(ball, ("location", "rotation_euler")), cam, cam.data, *pitcher.targets()])
