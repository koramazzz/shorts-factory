from datetime import datetime

from pipeline import social


def _ledger():
    return {"videos": {
        "a": {"slot": "2026-12-16T14:00:00+03:00", "format": "footage",
              "instagram": {"status": "waiting", "note": "stuck"}, "facebook": {"status": "scheduled"}},
        "b": {"slot": "2026-12-16T11:00:00+03:00", "format": "3d", "instagram": {"status": "waiting"}},
        "c": {"slot": "2026-12-16T14:00:00+03:00", "format": "ai", "instagram": {"status": "waiting"}},
        "d": {"slot": None, "format": "footage", "instagram": {"status": "waiting"}},
        "e": {"slot": "2026-12-16T17:00:00+03:00", "format": "footage", "instagram": {"status": "waiting"}},
        "f": {"slot": "2026-12-16T05:00:00+03:00", "format": "footage", "instagram": {"status": "waiting"}},
    }}


def test_caption_uses_title_first_paragraph_and_last_hashtag_line():
    meta = {"title": " T ", "description": "First line.\nSecond.\n\nSources:\n- x\n\n#a #b #c\n"}
    assert social.caption(meta) == "T\n\nFirst line.\n\n#a #b #c"


def test_caption_without_hashtags():
    assert social.caption({"title": "T", "description": "Only."}) == "T\n\nOnly."


def test_due_picks_waiting_slots_in_window_oldest_first():
    now = datetime.fromisoformat("2026-12-16T14:05:00+03:00")
    assert social.due(_ledger(), "instagram", now, 240, ["ai"]) == ["b", "a"]


def test_due_ignores_other_platform_status_and_future_slots():
    now = datetime.fromisoformat("2026-12-16T13:59:00+03:00")
    assert social.due(_ledger(), "instagram", now, 240, ["ai"]) == ["b"]
    assert social.due(_ledger(), "facebook", now, 240, ["ai"]) == []


def test_due_compares_across_time_zones():
    now = datetime.fromisoformat("2026-12-16T11:00:00+00:00")   # 14:00 in Istanbul
    assert "a" in social.due(_ledger(), "instagram", now, 240)
    assert "c" in social.due(_ledger(), "instagram", now, 240)   # no skip list given


def test_mark_replaces_entry():
    ledger = _ledger()
    social.mark(ledger, "a", "instagram", "published", link="https://x")
    assert ledger["videos"]["a"]["instagram"] == {"status": "published", "link": "https://x"}
    social.mark(ledger, "a", "facebook", "failed", note="boom")
    assert ledger["videos"]["a"]["facebook"] == {"status": "failed", "note": "boom"}
