import numpy as np
import pytest

from pipeline import audio, metadata
from pipeline.assets import Asset


def test_effect_kinds(cfg):
    fx, rate = cfg["fx"], 8000
    s, lead = audio.effect("pop", fx, rate)
    assert lead == 0 and len(s) == int(fx["pop_seconds"] * rate)
    s, lead = audio.effect("whoosh_in", fx, rate)
    assert lead == fx["whoosh_lead"] and np.abs(s).max() <= 0.5 + 1e-9
    with pytest.raises(ValueError):
        audio.effect("boom", fx, rate)


def test_resample_length():
    assert len(audio.resample(np.zeros(100), 100, 200)) == 200
    x = np.arange(5.0)
    assert audio.resample(x, 10, 10) is x


def test_mix_is_bounded_and_fades(cfg):
    cfg.data["video"]["audio_rate"] = 8000
    voice = np.sin(np.linspace(0, 400, 16000)).astype(np.float32)
    tl = {"scenes": [{"start": 0.0, "fx": []}, {"start": 1.0, "fx": [{"type": "pop", "at": 0}]}]}
    out = audio.mix(voice, 8000, tl, cfg)
    assert len(out) == 16000 and out.dtype == np.float32
    assert np.abs(out).max() <= 0.98 + 1e-6
    assert abs(out[-1]) < 1e-3


def test_music_has_exactly_the_requested_length(cfg):
    for n in (1, 1880872, 12345):
        assert len(audio.music(n, cfg["music"], 48000)) == n


def test_mix_length_follows_voice_after_resampling(cfg):
    voice = np.random.default_rng(0).standard_normal(940436).astype(np.float32) * 0.1   # 24 kHz -> 48 kHz
    out = audio.mix(voice, 24000, {"scenes": []}, cfg)
    assert len(out) == len(audio.resample(voice, 24000, cfg["video"]["audio_rate"]))


def test_credits_dedupe_and_textures(cfg):
    a = cfg["assets"]
    used = [Asset("image", "p", "t", "u", "nasa"), None, Asset("image", "p2", "t2", "u2", "nasa"),
            Asset("video", "v", "t", "u", "pixabay")]
    lines = metadata.credits(used, a, ["earth"], a["textures"])
    assert lines == [a["nasa"]["credit"], a["pixabay"]["credit"], a["textures"]["earth"]["credit"]]


def test_describe_lists_sources_credits_and_hashtags(topic):
    topic["hashtags"] = ["#shorts"]
    meta = metadata.describe(topic, ["Footage: X"])
    d = meta["description"]
    assert d.startswith("D") and "Sources:" in d and "- c: s (https://example.org)" in d
    assert "Footage: X" in d and d.endswith("#shorts")
    assert meta["title"] == "T" and meta["tags"] == []


def test_describe_carries_the_topic_format(topic):
    assert metadata.describe(topic, [])["format"] is None
    topic["format"] = "3d"
    assert metadata.describe(topic, [])["format"] == "3d"


def test_describe_carries_the_topic_ending(topic):
    assert metadata.describe(topic, [])["ending"] is None
    topic["ending"] = "loop"
    assert metadata.describe(topic, [])["ending"] == "loop"


def test_notes_put_title_description_and_tags_in_order(topic):
    topic["tags"] = ["earth", "space"]
    text = metadata.notes(metadata.describe(topic, []))
    assert text.startswith("T\n\nD") and text.endswith("Tags: earth, space")


def test_upload_notes_come_once_per_provider_that_has_one(cfg):
    a = cfg["assets"]
    used = [Asset("video", "x", "t", "u", "generated"), Asset("video", "y", "t", "u", "generated"),
            Asset("video", "z", "t", "u", "pixabay"), None]
    assert metadata.upload_notes(used, a) == [a["generated"]["upload_note"]]


def test_notes_put_upload_notes_first(topic):
    text = metadata.notes(metadata.describe(topic, [], ["Label it as AI."]))
    assert text.startswith("UPLOAD NOTE: Label it as AI.\n\nT\n")


def test_notes_without_upload_notes_start_with_the_title(topic):
    assert metadata.notes(metadata.describe(topic, [])).startswith("T\n")
