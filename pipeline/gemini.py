"""One request to the Gemini API, and what it answered."""
import os

import requests


def ask(body: dict, settings: dict) -> dict:
    """The reply to a request; raises ValueError with the API's own words when it refuses."""
    r = requests.post(settings["url"], json=body, timeout=settings["timeout"],
                      headers={"x-goog-api-key": os.environ[settings["key_env"]]})
    if not r.ok:
        raise ValueError(f"HTTP {r.status_code}: {r.text[:settings['error_chars']]}")
    return r.json()


def output(reply: dict, kind: str) -> dict:
    """The first part of this kind ("audio", "text") the model put out; raises ValueError without one."""
    for step in reply.get("steps", []):
        for part in step.get("content", []) if step.get("type") == "model_output" else []:
            if part.get("type") == kind:
                return part
    raise ValueError(f"no {kind} in the reply ({reply.get('status', 'no status')})")
