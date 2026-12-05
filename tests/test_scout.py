import json
import subprocess

from PIL import Image

from pipeline import scout as scout_mod
from pipeline.assets import Candidate
from pipeline.scout import _sheet, frame_times


def test_frame_times():
    assert frame_times(20, [0.15, 0.5, 0.85]) == [3.0, 10.0, 17.0]


def test_sheet_layout(cfg, tmp_path):
    s = cfg["scout"]
    w, h = s["tile"]
    tiles = []
    for k in range(3):
        p = tmp_path / f"t{k}.jpg"
        Image.new("RGB", (w, h), (k * 80, 0, 0)).save(p)
        tiles.append((p, f"{k}s"))
    _sheet([("#0\nabc", tiles), ("#1\ndef", tiles[:1])], s, tmp_path / "sheet.jpg")
    with Image.open(tmp_path / "sheet.jpg") as im:
        assert im.size == (s["label_width"] + 3 * (w + s["padding"]) + s["padding"], 2 * (h + s["padding"]) + s["padding"])


class FakeLibrary:
    def __init__(self, cfg):
        pass

    def candidates(self, req):
        return [Candidate("c1", "video", "ball", "https://p/c1", "https://x/c1.mp4", "https://x/c1-tiny.mp4", "video", 10.0),
                Candidate("c2", "video", "nope", "https://p/c2", "https://x/c2.mp4", "", "video", 5.0)]


def test_scout_writes_sheets_for_shots_without_ids(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    (root / "topics" / "queue" / "t").mkdir(parents=True)
    topic = {"id": "t", "title": "T", "description": "D", "overlay": "doc", "sources": [],
             "scenes": [{"id": "a", "text": "Watch the ball now.", "highlight": [], "shots": [
                 {"broll": {"provider": "pixabay", "kind": "video", "query": "city", "id": "99"}},
                 {"word": "ball", "broll": {"provider": "pixabay", "kind": "video", "query": "basketball"}}]}]}
    (root / "topics" / "queue" / "t" / "topic.json").write_text(json.dumps(topic))
    from pipeline import config
    real = config.load_config()
    monkeypatch.setattr(scout_mod, "load_config", lambda: config.Config(real.data, root))
    monkeypatch.setattr(scout_mod, "AssetLibrary", FakeLibrary)

    def fake_download(url, dest, timeout):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=640x360:d=10",
                        "-pix_fmt", "yuv420p", str(dest)], check=True)
        return dest
    monkeypatch.setattr(scout_mod, "download", fake_download)

    index = scout_mod.scout(root / "topics" / "queue" / "t", tmp_path / "out")
    data = json.loads(index.read_text())
    assert [(e["scene"], e["shot"], e["word"]) for e in data["shots"]] == [("a", 1, "ball")]   # shot 0 already has an id
    entry = data["shots"][0]
    assert entry["sheet"] == "a-1.jpg" and (tmp_path / "out" / "a-1.jpg").exists()
    assert [c["id"] for c in entry["candidates"]] == ["c1"]                                  # c2 has no preview
