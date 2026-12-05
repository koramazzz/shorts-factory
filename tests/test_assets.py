import json

import pytest

from pipeline import assets
from pipeline.assets import AssetLibrary, NasaImages, PixabayVideos, is_excluded, slug


def test_slug():
    assert slug("Earth limb, Atmosphere!") == "earth-limb-atmosphere"


def test_exclusion_matches_word_starts():
    assert is_excluded("Astronauts at the press briefing", ["astronaut"])
    assert not is_excluded("Disaster relief", ["aster"])


NASA_CFG = {"api": "https://nasa.test", "page_size": 5, "image_suffixes": ["~orig.jpg", "~medium.jpg"],
            "exclude_terms": ["astronaut"]}


def nasa_fetch(url, params, timeout):
    if url.endswith("/search"):
        return {"collection": {"items": [
            {"data": [{"nasa_id": "p1", "title": "Astronaut portrait", "description": "", "keywords": []}]},
            {"data": [{"nasa_id": "e1", "title": "Earth limb", "description": "photographed by an astronaut", "keywords": ["earth"]}]},
            {"data": [{"nasa_id": "e2", "title": "Earth again", "description": "", "keywords": []}]},
        ]}}
    nasa_id = url.rsplit("/", 1)[1]
    return {"collection": {"items": [{"href": f"http://nasa.test/{nasa_id}~thumb.jpg"},
                                     {"href": f"http://nasa.test/{nasa_id}~medium.jpg"}]}}


def test_nasa_skips_people_and_prefers_listed_suffix():
    url, title, page = NasaImages(NASA_CFG, 1, fetch=nasa_fetch).resolve("earth", "image", 0)
    assert url == "https://nasa.test/e1~medium.jpg"
    assert title == "Earth limb"
    assert page.endswith("/e1")


def test_nasa_pick_and_kind():
    n = NasaImages(NASA_CFG, 1, fetch=nasa_fetch)
    assert n.resolve("earth", "image", 1)[0] == "https://nasa.test/e2~medium.jpg"
    assert n.resolve("earth", "video", 0) is None
    assert n.resolve("earth", "image", 5) is None


PIX_CFG = {"api": "https://pix.test", "key_env": "PIX_KEY", "per_page": 5,
           "renditions": ["large", "medium"], "min_height": 720}


def pix_fetch(url, params, timeout):
    assert params["key"] == "k"
    return {"hits": [
        {"videos": {"large": {"url": "", "height": 0}, "medium": {"url": "m0", "height": 360}}},
        {"videos": {"large": {"url": "L1", "height": 1080}}, "tags": "ball", "pageURL": "https://pix/1"},
        {"videos": {"large": {"url": "", "height": 0}, "medium": {"url": "M2", "height": 720}}},
    ]}


def test_pixabay_picks_tall_enough_rendition():
    p = PixabayVideos(PIX_CFG, 1, fetch=pix_fetch, env={"PIX_KEY": "k"})
    assert p.resolve("ball", "video", 0) == ("L1", "ball", "https://pix/1")
    assert p.resolve("ball", "video", 1)[0] == "M2"
    assert p.resolve("ball", "video", 2) is None
    assert p.resolve("ball", "image", 0) is None


def test_pixabay_without_key_returns_none():
    p = PixabayVideos(PIX_CFG, 1, fetch=pix_fetch, env={})
    assert p.resolve("ball", "video", 0) is None


class FakeProvider:
    name = "nasa"

    def __init__(self, result=("https://x/a.jpg", "A", "https://x/page"), error=None):
        self.result, self.error, self.calls = result, error, 0

    def resolve(self, query, kind, pick):
        self.calls += 1
        if self.error:
            raise self.error
        return self.result


def fake_download(url, dest, timeout):
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(b"x")
    return dest


def test_library_downloads_once_and_caches(cfg, monkeypatch):
    monkeypatch.setattr(assets, "download", fake_download)
    provider = FakeProvider()
    lib = AssetLibrary(cfg, providers={"nasa": provider})
    req = {"provider": "nasa", "kind": "image", "query": "Earth"}
    first = lib.broll(req)
    second = lib.broll(req)
    assert first == second
    assert first.path.endswith(".jpg") and first.provider == "nasa"
    assert provider.calls == 1


def test_library_returns_none_on_failure(cfg, monkeypatch):
    monkeypatch.setattr(assets, "download", fake_download)
    lib = AssetLibrary(cfg, providers={"nasa": FakeProvider(error=RuntimeError("down"))})
    assert lib.broll({"provider": "nasa", "kind": "image", "query": "Earth"}) is None
    lib = AssetLibrary(cfg, providers={"nasa": FakeProvider(result=None)})
    assert lib.broll({"provider": "nasa", "kind": "image", "query": "Earth"}) is None


def test_texture_failure_returns_none(cfg, monkeypatch):
    def boom(url, dest, timeout):
        raise OSError("offline")
    monkeypatch.setattr(assets, "download", boom)
    assert AssetLibrary(cfg, providers={}).texture("earth") is None
