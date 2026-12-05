"""Joins the script, the narration timing and the resolved footage into the timeline every later
step reads: the overlay renderer, the compositor and the audio mixer.

A scene's footage is a list of shots, each with a window in scene time. A scene cut into "shots"
starts each shot on its word (a hair early, so the picture changes as the word lands); a scene with
a single "broll" keeps that b-roll's window.
"""
from .align import normalize
from .topic import find_phrase, shot_requests

BROLL_END = "broll_end"
DEFAULT_FX = [{"type": "pop", "at": 0}]


def broll_window(request: dict, duration: float) -> list:
    start, end = request.get("window", [0, None])
    end = duration if end is None else min(end, duration)
    return [round(start, 3), round(end, 3)]


def shot_windows(scene: dict, words: list, duration: float, cut_lead: float) -> list:
    if "shots" not in scene:
        return [broll_window(scene["broll"], duration)] if "broll" in scene else []
    script = [normalize(w["w"]) for w in words]
    starts, cursor = [0.0], 0
    for shot in scene["shots"][1:]:
        at = find_phrase(script, shot["word"], cursor)
        cursor = at + 1
        starts.append(round(max(starts[-1], words[at]["t0"] - cut_lead), 3))
    ends = starts[1:] + [duration]
    return [[s, round(e, 3)] for s, e in zip(starts, ends)]


def resolve_fx(fx: list, footage_end) -> list:
    out = []
    for f in fx:
        at = f["at"]
        if at == BROLL_END:
            if footage_end is None:
                continue                      # the transition belongs to footage that never arrived
            at = footage_end
        out.append({"type": f["type"], "at": at})
    return out


def _shot_graphics(scene: dict, windows: list) -> list:
    """Shot graphics are timed from their shot's start and last until its end unless told otherwise."""
    out = []
    for shot, (start, end) in zip(scene.get("shots", []), windows):
        for g in shot.get("graphics", []):
            at = start + g.get("at", 0)
            until = start + g["until"] if "until" in g else end
            out.append({**g, "at": round(at, 3), "until": round(until, 3)})
    return out


def _shot_fx(scene: dict, windows: list) -> list:
    return [{"type": shot["fx"], "at": start}
            for shot, (start, _) in zip(scene.get("shots", []), windows) if shot.get("fx")]


def build(topic: dict, narration_scenes: list, assets: list, cut_lead: float = 0.0) -> dict:
    """assets: per scene, one resolved Asset (or None) per shot, in shot order."""
    scenes = []
    for i, (scene, timing, found) in enumerate(zip(topic["scenes"], narration_scenes, assets)):
        windows = shot_windows(scene, timing["words"], timing["duration"], cut_lead)
        shots = [{"kind": a.kind, "path": a.path, "window": w, "start": r.get("start")}
                 for a, w, r in zip(found, windows, shot_requests(scene)) if a]
        footage_end = max((s["window"][1] for s in shots), default=None)
        fx = scene.get("fx", [] if i == 0 else DEFAULT_FX)
        scenes.append({
            "id": scene["id"], "start": timing["start"], "duration": timing["duration"],
            "words": timing["words"], "highlight": [h.lower() for h in scene["highlight"]],
            "shots": shots, "fx": resolve_fx(fx, footage_end) + _shot_fx(scene, windows),
            "graphics": scene.get("graphics", []) + _shot_graphics(scene, windows),
        })
    total = scenes[-1]["start"] + scenes[-1]["duration"]
    return {"id": topic["id"], "overlay": topic["overlay"], "data": topic.get("data", {}),
            "total": round(total, 3), "scenes": scenes}
