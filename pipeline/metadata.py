"""Title, description with sources and footage credits, and tags for the upload step."""


def credits(assets: list, providers_cfg: dict, textures_used: list, textures_cfg: dict) -> list:
    lines, seen = [], set()
    for a in assets:
        if a and a.provider not in seen:
            seen.add(a.provider)
            lines.append(providers_cfg[a.provider]["credit"])
    lines += [textures_cfg[name]["credit"] for name in textures_used]
    return lines


def describe(topic: dict, credit_lines: list) -> dict:
    sources = [f"- {s['claim']}: {s['source']} ({s['url']})" for s in topic["sources"]]
    body = [topic["description"], "", "Sources:", *sources]
    if credit_lines:
        body += ["", *credit_lines]
    if topic.get("hashtags"):
        body += ["", " ".join(topic["hashtags"])]
    return {"id": topic["id"], "format": topic.get("format"),
            "ending": topic.get("ending"), "title": topic["title"],
            "description": "\n".join(body), "tags": topic.get("tags", [])}


def notes(meta: dict) -> str:
    """The text to copy into an upload form: title, description and tags."""
    return "\n".join([meta["title"], "", meta["description"], "", "Tags: " + ", ".join(meta["tags"])])
