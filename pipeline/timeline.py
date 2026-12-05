"""Joins the script, the narration timing and the resolved b-roll into the timeline every later
step reads: the overlay renderer, the compositor and the audio mixer."""

BROLL_END = "broll_end"
DEFAULT_FX = [{"type": "pop", "at": 0}]


def broll_window(request: dict, duration: float) -> list:
    start, end = request.get("window", [0, None])
    end = duration if end is None else min(end, duration)
    return [round(start, 3), round(end, 3)]


def resolve_fx(fx: list, window) -> list:
    out = []
    for f in fx:
        at = f["at"]
        if at == BROLL_END:
            if window is None:
                continue                      # the transition belongs to footage that never arrived
            at = window[1]
        out.append({"type": f["type"], "at": at})
    return out


def build(topic: dict, narration_scenes: list, assets: list) -> dict:
    scenes = []
    for i, (scene, timing, asset) in enumerate(zip(topic["scenes"], narration_scenes, assets)):
        window = broll_window(scene["broll"], timing["duration"]) if asset else None
        broll = None
        if asset:
            broll = {"kind": asset.kind, "path": asset.path, "window": window,
                     "start": scene["broll"].get("start")}
        fx = scene.get("fx", [] if i == 0 else DEFAULT_FX)
        scenes.append({
            "id": scene["id"], "start": timing["start"], "duration": timing["duration"],
            "words": timing["words"], "highlight": [h.lower() for h in scene["highlight"]],
            "broll": broll, "fx": resolve_fx(fx, window), "graphics": scene.get("graphics", []),
        })
    total = scenes[-1]["start"] + scenes[-1]["duration"]
    return {"id": topic["id"], "overlay": topic["overlay"], "data": topic.get("data", {}),
            "total": round(total, 3), "scenes": scenes}
