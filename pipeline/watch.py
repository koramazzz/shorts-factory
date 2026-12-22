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


def watch_goal(path: Path, cfg: Config, out: Path) -> Path:
    settings = cfg["gemini"]
    reply = ask(request_body(json.loads(Path(path).read_text()), settings["video_model"]), settings)
    out.mkdir(parents=True, exist_ok=True)
    notes = out / "watch.md"
    notes.write_text(output(reply, "text")["text"])
    return notes
