"""One request to the Gemini API, and what it answered."""
import logging
import os
import time

import requests

log = logging.getLogger(__name__)


def ask(body: dict, settings: dict) -> dict:
    """The reply to a request, asked again while the model is busy (each wait longer than the last);
    raises ValueError with the API's own words when it refuses."""
    for attempt in range(1, settings["attempts"] + 1):
        r = requests.post(settings["url"], json=body, timeout=settings["timeout"],
                          headers={"x-goog-api-key": os.environ[settings["key_env"]]})
        if r.ok:
            return r.json()
        if r.status_code not in settings["busy_codes"] or attempt == settings["attempts"]:
            raise ValueError(f"HTTP {r.status_code}: {r.text[:settings['error_chars']]}")
        log.info("busy (HTTP %s), waiting", r.status_code)
        time.sleep(settings["wait"] * attempt)


def output(reply: dict, kind: str) -> dict:
    """The first part of this kind ("audio", "text") the model put out; raises ValueError without one."""
    for step in reply.get("steps", []):
        for part in step.get("content", []) if step.get("type") == "model_output" else []:
            if part.get("type") == kind:
                return part
    raise ValueError(f"no {kind} in the reply ({reply.get('status', 'no status')})")
