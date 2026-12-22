"""Who did what in a goal: Gemini watches the footage, listens to its commentator, and writes it down.

A watch file (goals/<id>/watch.json) names the public YouTube video, the seconds to watch and the
question; the answer is written as watch.md and is only for drawing and calling the goal ourselves.
"""
import json
from pathlib import Path

from .config import Config
from .gemini import ask, output


def request_body(watch: dict, model: str) -> dict:
    return {"model": model, "input": [
        {"type": "video", "uri": watch["video"],
         "processing": {"type": "static", "start_offset": f"{watch['start']}s",
                        "end_offset": f"{watch['end']}s", "fps": watch["fps"]}},
        {"type": "text", "text": "\n".join(watch["ask"])}]}


def watch_goal(path, cfg, out):
    import os, requests
    out.mkdir(parents=True, exist_ok=True)
    h, url, got, token = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, "https://generativelanguage.googleapis.com/v1beta/voices", [], None
    for _ in range(40):
        r = requests.get(url, headers=h, params={"pageSize": 100, **({"pageToken": token} if token else {})}, timeout=60)
        if not r.ok: print("NO", r.status_code, r.text[:500], flush=True); break
        d = r.json(); got += d.get("voices", []); token = d.get("nextPageToken") or d.get("next_page_token")
        if not token: break
    (out / "voices.json").write_text(json.dumps(got)); print("GOT", len(got), json.dumps(got[:2])[:900], flush=True)
    return out
