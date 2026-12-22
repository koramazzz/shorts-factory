"""The commentator's call of a pixel goal, spoken by Gemini's speech model.

A call file (goals/<id>/call.json) holds the lines, each with the style it is said in, and the takes:
the voices that each read the whole call. Every take is one request, so the voice builds up from line
to line, and is written as <take>.wav with the words a recogniser heard in it and when
(<take>.words.json), for timing the call to the play.
"""
import base64
import json
import logging
import os
from pathlib import Path

import requests

from .align import make_aligner
from .config import Config

log = logging.getLogger(__name__)


def request_body(lines: list, voice: str, model: str) -> dict:
    content = [{"type": "text", "text": line["text"],
                "annotations": [{"type": "speech_metadata", "style": line["style"]}]} for line in lines]
    return {"model": model, "input": [{"type": "user_input", "content": content}],
            "response_format": {"type": "audio"},
            "generation_config": {"speech_config": [{"voice": voice}]}}


def spoken(reply: dict) -> bytes:
    """The WAV in a reply; raises ValueError when it holds none."""
    for step in reply.get("steps", []):
        for part in step.get("content", []) if step.get("type") == "model_output" else []:
            if part.get("type") == "audio":
                return base64.b64decode(part["data"])
    raise ValueError(f"no audio in the reply ({reply.get('status', 'no status')})")


def _speak(body: dict, settings: dict) -> bytes:
    r = requests.post(settings["url"], json=body, timeout=settings["timeout"],
                      headers={"x-goog-api-key": os.environ[settings["key_env"]]})
    if not r.ok:
        raise ValueError(f"HTTP {r.status_code}: {r.text[:settings['error_chars']]}")
    return spoken(r.json())


def make_call(path: Path, cfg: Config, out: Path) -> list:
    """Write every take of the call to out; returns the names of those made. A take that fails is
    logged and skipped; raises when all of them do."""
    import soundfile as sf
    call, settings = json.loads(Path(path).read_text()), cfg["call"]
    out.mkdir(parents=True, exist_ok=True)
    aligner, made = make_aligner(cfg["align"], cfg.path("models")), []
    for take in call["takes"]:
        try:
            wav = _speak(request_body(call["lines"], take["voice"], settings["model"]), settings)
        except (requests.RequestException, ValueError) as exc:
            log.error("%s: %s", take["name"], exc)
            continue
        target = out / f"{take['name']}.wav"
        target.write_bytes(wav)
        if aligner:
            audio, rate = sf.read(target, dtype="float32")
            words = aligner.hear(audio, rate, [])
            (out / f"{take['name']}.words.json").write_text(json.dumps(words))
        made.append(take["name"])
    if not made:
        raise RuntimeError("no take of the call was made")
    return made
