import pytest

from pipeline import assets
from pipeline.assets import (AssetLibrary, Candidate, GeneratedClips, NasaLibrary, PixabayVideos, is_excluded,
                             slug)


def test_slug():
    assert slug("Earth limb, Atmosphere!") == "earth-limb-atmosphere"


def test_exclusion_matches_word_starts():
    assert is_excluded("Astronauts at the press briefing", ["astronaut"])
    assert not is_excluded("Disaster relief", ["aster"])


NASA_CFG = {"api": "https://nasa.test", "page_size": 5, "max_candidates": 2,
            "image_suffixes": ["~orig.jpg", "~medium.jpg"], "video_suffixes": ["~orig.mp4"],
            "preview_suffixes": ["~thumb.jpg"], "video_preview_suffixes": ["~mobile.mp4"],
            "exclude_terms": ["astronaut"]}


def nasa_fetch(url, params, timeout):
    if url.endswith("/search"):
        return {"collection": {"items": [
            {"data": [{"nasa_id": "p1", "title": "Astronaut portrait", "keywords": []}]},
            {"data": [{"nasa_id": "e1", "title": "Earth limb", "description": "taken by an astronaut", "keywords": ["earth"]}]},
            {"data": [{"nasa_id": "nofile", "title": "Earth", "keywords": []}]},
            {"data": [{"nasa_id": "e2", "title": "Earth again", "keywords": []}]},
            {"data": [{"nasa_id": "e3", "title": "Earth third", "keywords": []}]},
        ]}}
    nasa_id = url.rsplit("/", 1)[1]
    if nasa_id == "nofile":
        return {"collection": {"items": [{"href": "http://nasa.test/x~thumb.jpg"}]}}
    if nasa_id == "v1":
        return {"collection": {"items": [{"href": "http://nasa.test/v1~mobile.mp4"}, {"href": "http://nasa.test/v1~orig.mp4"}]}}
    return {"collection": {"items": [{"href": f"http://nasa.test/{nasa_id}~thumb.jpg"},
                                     {"href": f"http://nasa.test/{nasa_id}~medium.jpg"}]}}


def test_nasa_search_filters_people_and_files_and_caps():
    found = NasaLibrary(NASA_CFG, 1, fetch=nasa_fetch).search("earth", "image")
    assert [c.id for c in found] == ["e1", "e2"]                    # description is not judged; cap of 2
    c = found[0]
    assert c.file_url == "https://nasa.test/e1~medium.jpg" and c.preview_url == "https://nasa.test/e1~thumb.jpg"
    assert c.preview_kind == "image" and c.page_url.endswith("/e1") and c.title == "Earth limb"


def test_nasa_video_by_id_previews_with_small_video():
    c = NasaLibrary(NASA_CFG, 1, fetch=nasa_fetch).by_id("v1", "video")
    assert c.file_url.endswith("v1~orig.mp4") and c.preview_url.endswith("v1~mobile.mp4") and c.preview_kind == "video"


def test_nasa_video_without_small_clip_previews_with_thumbnail():
    def fetch(url, params, timeout):
        return {"collection": {"items": [{"href": "http://nasa.test/v2~orig.mp4"}, {"href": "http://nasa.test/v2~thumb.jpg"}]}}
    c = NasaLibrary(NASA_CFG, 1, fetch=fetch).by_id("v2", "video")
    assert c.preview_url.endswith("v2~thumb.jpg") and c.preview_kind == "image"


def test_cache_name_of_ids_with_spaces(lib):
    library, _ = lib
    assert library._cache_base("nasa", {"id": "NHQ 2019 Earth Views", "kind": "video"}).name == "id-nhq-2019-earth-views-video"


def test_nasa_by_id_without_usable_file():
    assert NasaLibrary(NASA_CFG, 1, fetch=nasa_fetch).by_id("nofile", "image") is None


PIX_CFG = {"api": "https://pix.test", "key_env": "PIX_KEY", "per_page": 5, "max_candidates": 5,
           "renditions": ["large", "medium"], "preview_renditions": ["tiny"], "min_height": 720}

HITS = [
    {"id": 10, "videos": {"large": {"url": "", "height": 0}, "medium": {"url": "m0", "height": 360}}},
    {"id": 11, "videos": {"large": {"url": "L1", "height": 2160}, "tiny": {"url": "t1", "height": 360}},
     "tags": "ball", "pageURL": "https://pix/11", "duration": 12},
    {"id": 12, "videos": {"medium": {"url": "M2", "height": 1080}}},
]


def pix_fetch(url, params, timeout):
    assert params["key"] == "k" and params["safesearch"] == "true"
    if "id" in params:
        return {"hits": [h for h in HITS if str(h["id"]) == params["id"]]}
    return {"hits": HITS}


def test_pixabay_candidates_need_tall_renditions():
    found = PixabayVideos(PIX_CFG, 1, fetch=pix_fetch, env={"PIX_KEY": "k"}).search("ball", "video")
    assert [c.id for c in found] == ["11", "12"]
    assert found[0] == Candidate("11", "video", "ball", "https://pix/11", "L1", "t1", "video", 12.0)


def test_pixabay_by_id_and_kinds():
    p = PixabayVideos(PIX_CFG, 1, fetch=pix_fetch, env={"PIX_KEY": "k"})
    assert p.by_id("12", "video").file_url == "M2"
    assert p.by_id("10", "video") is None
    assert p.search("ball", "image") == [] and p.by_id("11", "image") is None


def test_pixabay_without_key_finds_nothing():
    assert PixabayVideos(PIX_CFG, 1, fetch=pix_fetch, env={}).search("ball", "video") == []


class FakeProvider:
    name = "nasa"

    def __init__(self, found=None, error=None):
        self.found = found if found is not None else [
            Candidate("a", "image", "A", "https://x/a", "https://x/a.jpg"),
            Candidate("b", "image", "B", "https://x/b", "https://x/b.jpg")]
        self.error, self.calls = error, []

    def search(self, query, kind):
        self.calls.append(("search", query))
        if self.error:
            raise self.error
        return self.found

    def by_id(self, clip_id, kind):
        self.calls.append(("id", clip_id))
        return next((c for c in self.found if c.id == clip_id), None)


def fake_download(url, dest, timeout):
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(b"x")
    return dest


@pytest.fixture
def lib(cfg, monkeypatch):
    monkeypatch.setattr(assets, "download", fake_download)
    provider = FakeProvider()
    return AssetLibrary(cfg, providers={"nasa": provider}), provider


def test_library_by_id_wins_over_search(lib):
    library, provider = lib
    a = library.broll({"provider": "nasa", "kind": "image", "query": "earth", "id": "b"})
    assert a.title == "B" and a.path.endswith("id-b-image.jpg")
    assert provider.calls == [("id", "b")]


def test_library_search_pick_and_cache(lib):
    library, provider = lib
    req = {"provider": "nasa", "kind": "image", "query": "Earth", "pick": 1}
    first = library.broll(req)
    assert first.title == "B" and library.broll(req) == first
    assert provider.calls == [("search", "Earth")]                    # second call served from cache


def test_library_returns_none_when_nothing_fits(lib):
    library, _ = lib
    assert library.broll({"provider": "nasa", "kind": "image", "query": "Earth", "pick": 5}) is None
    assert library.broll({"provider": "nasa", "kind": "image", "query": "x", "id": "zz"}) is None


def test_library_survives_provider_errors(cfg, monkeypatch):
    monkeypatch.setattr(assets, "download", fake_download)
    library = AssetLibrary(cfg, providers={"nasa": FakeProvider(error=RuntimeError("down"))})
    assert library.broll({"provider": "nasa", "kind": "image", "query": "Earth"}) is None


def test_library_candidates_pass_through(lib):
    library, _ = lib
    assert [c.id for c in library.candidates({"provider": "nasa", "kind": "image", "query": "e"})] == ["a", "b"]


def test_texture_failure_returns_none(cfg, monkeypatch):
    def boom(url, dest, timeout):
        raise OSError("offline")
    monkeypatch.setattr(assets, "download", boom)
    assert AssetLibrary(cfg, providers={}).texture("earth") is None


def test_prepare_texture_converts_and_limits_width(tmp_path):
    from PIL import Image
    from pipeline.assets import prepare_texture
    src = tmp_path / "map.source.tif"
    Image.new("L", (400, 200), 128).save(src)
    out = prepare_texture(src, tmp_path / "map.jpg", max_width=100)
    with Image.open(out) as im:
        assert im.format == "JPEG" and im.size == (100, 50) and im.mode == "RGB"
    assert prepare_texture(src, tmp_path / "map.jpg", max_width=100) == out          # reused


def test_texture_downloads_then_prepares(cfg, monkeypatch):
    from PIL import Image

    def fake(url, dest, timeout):
        dest.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (64, 32)).save(dest, format="PNG")
        return dest
    monkeypatch.setattr(assets, "download", fake)
    path = AssetLibrary(cfg, providers={}).texture("earth")
    assert path.name == "earth.jpg" and path.exists()


GEN_CFG = {"url": "https://example.org/releases/download/{id}"}


def test_generated_clip_is_fetched_from_its_release_asset():
    c = GeneratedClips(GEN_CFG).by_id("clips-t/a.mp4", "video")
    assert c.file_url == "https://example.org/releases/download/clips-t/a.mp4"
    assert (c.id, c.kind) == ("clips-t/a.mp4", "video")


def test_generated_clips_cannot_be_searched():
    assert GeneratedClips(GEN_CFG).search("a prompt", "video") == []
