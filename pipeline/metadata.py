"""Title, description with sources and footage credits, and tags for the upload step."""


def credits(assets: list, providers_cfg: dict, textures_used: list, textures_cfg: dict) -> list:
    lines, seen = [], set()
    for a in assets:
        if a and a.provider not in seen:
            seen.add(a.provider)
            lines.append(providers_cfg[a.provider]["credit"])
    lines += [textures_cfg[name]["credit"] for name in textures_used]
    return lines


def upload_notes(assets: list, providers_cfg: dict) -> list:
    """Things to do by hand when uploading, such as an AI-content label, one per provider used."""
    providers = dict.fromkeys(a.provider for a in assets if a)
    return [providers_cfg[p]["upload_note"] for p in providers if providers_cfg[p].get("upload_note")]


def describe(topic: dict, credit_lines: list, notes_for_upload: list = ()) -> dict:
    sources = [f"- {s['claim']}: {s['source']} ({s['url']})" for s in topic["sources"]]
    body = [topic["description"], "", "Sources:", *sources]
    if credit_lines:
        body += ["", *credit_lines]
    if topic.get("hashtags"):
        body += ["", " ".join(topic["hashtags"])]
    return {"id": topic["id"], "format": topic.get("format"),
            "ending": topic.get("ending"), "title": topic["title"],
            "description": "\n".join(body), "tags": topic.get("tags", []),
            "upload_notes": list(notes_for_upload)}


def notes(meta: dict) -> str:
    """The text to copy into an upload form: title, description and tags, after anything to do by hand."""
    todo = [f"UPLOAD NOTE: {n}" for n in meta.get("upload_notes", [])]
    return "\n".join([*todo, *([""] if todo else []), meta["title"], "", meta["description"], "",
                      "Tags: " + ", ".join(meta["tags"])])
