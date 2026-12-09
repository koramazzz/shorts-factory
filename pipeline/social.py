"""Pure rules for posting released videos to social platforms from the upload ledger.

The ledger (uploads/schedule.json on the reports branch) maps each video id to its slot, its format
and one entry per platform: {"status": "waiting" | "scheduled" | "published" | ..., "link", "note"}.
"""
from datetime import datetime, timedelta


def caption(meta: dict) -> str:
    """Title, the description's first paragraph, then its hashtag line (the short-form caption)."""
    lines = meta["description"].strip().split("\n")
    hashtags = [line for line in lines if line.startswith("#")]
    parts = [meta["title"].strip(), lines[0].strip()]
    if hashtags:
        parts.append(hashtags[-1].strip())
    return "\n\n".join(parts)


def due(ledger: dict, platform: str, now: datetime, late_minutes: int, skip_formats=()) -> list:
    """Video ids waiting on platform whose slot has come and is at most late_minutes old, oldest first."""
    found = []
    for vid, entry in ledger["videos"].items():
        if entry.get("format") in skip_formats or not entry.get("slot"):
            continue
        if entry.get(platform, {}).get("status") != "waiting":
            continue
        slot = datetime.fromisoformat(entry["slot"])
        if slot <= now <= slot + timedelta(minutes=late_minutes):
            found.append((slot, vid))
    return [vid for _, vid in sorted(found)]


def mark(ledger: dict, vid: str, platform: str, status: str, link: str = None, note: str = None) -> None:
    """Replace the platform's entry for vid, dropping any old note or link."""
    entry = {"status": status}
    if link:
        entry["link"] = link
    if note:
        entry["note"] = note
    ledger["videos"][vid][platform] = entry
