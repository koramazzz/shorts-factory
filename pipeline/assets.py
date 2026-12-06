"""Footage and imagery: NASA's library (images and videos, no key), Pixabay videos (free key) and AI
clips made in Flow for the "ai" format, uploaded as assets of a GitHub release.

A b-roll request names a provider, a kind ("image"/"video") and either the exact clip ("id", chosen
from a scout sheet) or a search ("query" plus an optional "pick" index). Providers list candidates
for scouting and fetch one by id for rendering, so the clip picked by looking is the clip rendered.
A request that cannot be met returns None and the shot falls back to the drawn backdrop: a missing
key or an empty search never breaks a render.
"""
import json
import logging
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from .net import download, get_json

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Asset:
    kind: str          # "image" or "video"
    path: str
    title: str
    page_url: str
    provider: str


@dataclass(frozen=True)
class Candidate:
    id: str
    kind: str
    title: str
    page_url: str
    file_url: str = ""         # what a render downloads
    preview_url: str = ""      # something small to look at when scouting
    preview_kind: str = ""     # "image" or "video"
    duration: float = 0.0


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def is_excluded(text: str, terms: list) -> bool:
    low = text.lower()
    return any(re.search(rf"\b{re.escape(t)}", low) for t in terms)


class NasaLibrary:
    """images-api.nasa.gov: people, logos and events are filtered out by title and keywords."""
    name = "nasa"

    def __init__(self, cfg: dict, timeout: float, fetch=get_json):
        self.cfg, self.timeout, self.fetch = cfg, timeout, fetch

    def _files(self, nasa_id: str) -> list:
        res = self.fetch(f"{self.cfg['api']}/asset/{nasa_id}", {}, self.timeout)
        return [i["href"].replace("http://", "https://", 1) for i in res.get("collection", {}).get("items", [])]

    @staticmethod
    def _first(hrefs: list, suffixes: list) -> str:
        for suffix in suffixes:
            for h in hrefs:
                if h.lower().endswith(suffix):
                    return h
        return ""

    def _complete(self, nasa_id: str, kind: str, title: str) -> Candidate:
        files = self._files(nasa_id)
        preview, preview_kind = "", "image"
        if kind == "video":                       # frames over time show title cards and talking heads
            preview, preview_kind = self._first(files, self.cfg["video_preview_suffixes"]), "video"
        if not preview:
            preview, preview_kind = self._first(files, self.cfg["preview_suffixes"]), "image"
        return Candidate(nasa_id, kind, title, f"https://images.nasa.gov/details/{nasa_id}",
                         self._first(files, self.cfg[f"{kind}_suffixes"]), preview, preview_kind)

    def search(self, query: str, kind: str) -> list:
        res = self.fetch(f"{self.cfg['api']}/search",
                         {"q": query, "media_type": kind, "page_size": self.cfg["page_size"]}, self.timeout)
        found = []
        for item in res.get("collection", {}).get("items", []):
            data = (item.get("data") or [{}])[0]
            text = " ".join([data.get("title", ""), " ".join(data.get("keywords", []))])
            if data.get("nasa_id") and not is_excluded(text, self.cfg["exclude_terms"]):
                c = self._complete(data["nasa_id"], kind, data.get("title", data["nasa_id"]))
                if c.file_url:
                    found.append(c)
            if len(found) >= self.cfg["max_candidates"]:
                break
        return found

    def by_id(self, nasa_id: str, kind: str):
        c = self._complete(nasa_id, kind, nasa_id)
        return c if c.file_url else None


class PixabayVideos:
    """pixabay.com/api/videos: renditions tall enough to crop to 9:16."""
    name = "pixabay"

    def __init__(self, cfg: dict, timeout: float, fetch=get_json, env=os.environ):
        self.cfg, self.timeout, self.fetch = cfg, timeout, fetch
        self.key = env.get(cfg["key_env"])

    @staticmethod
    def _rendition(hit: dict, names: list, min_height: int = 0) -> str:
        for name in names:
            r = hit.get("videos", {}).get(name)
            if r and r.get("url") and r.get("height", 0) >= min_height:
                return r["url"]
        return ""

    def _candidate(self, hit: dict):
        url = self._rendition(hit, self.cfg["renditions"], self.cfg["min_height"])
        if not url:
            return None
        return Candidate(str(hit["id"]), "video", hit.get("tags", ""), hit.get("pageURL", "https://pixabay.com"),
                         url, self._rendition(hit, self.cfg["preview_renditions"]), "video",
                         float(hit.get("duration", 0)))

    def _query(self, params: dict) -> list:
        if not self.key:
            log.warning("pixabay: %s is not set", self.cfg["key_env"])
            return []
        res = self.fetch(self.cfg["api"], {"key": self.key, "safesearch": "true", **params}, self.timeout)
        return [c for c in map(self._candidate, res.get("hits", [])) if c]

    def search(self, query: str, kind: str) -> list:
        if kind != "video":
            return []
        found = self._query({"q": query, "per_page": self.cfg["per_page"], "video_type": "film"})
        return found[: self.cfg["max_candidates"]]

    def by_id(self, clip_id: str, kind: str):
        found = self._query({"id": clip_id}) if kind == "video" else []
        return found[0] if found else None


class GeneratedClips:
    """AI clips generated outside the pipeline and uploaded as release assets. The request id is
    "<release tag>/<file name>" and its query keeps the prompt the clip was generated from."""
    name = "generated"

    def __init__(self, cfg: dict):
        self.cfg = cfg

    def search(self, query: str, kind: str) -> list:
        return []

    def by_id(self, clip_id: str, kind: str):
        url = self.cfg["url"].format(id=clip_id)
        return Candidate(clip_id, kind, clip_id, url, url)


class AssetLibrary:
    def __init__(self, cfg, providers=None):
        a = cfg["assets"]
        self.cache = cfg.root / a["cache_dir"]
        self.timeout = a["timeout"]
        self.textures = a["textures"]
        self.providers = providers or {p.name: p for p in (NasaLibrary(a["nasa"], self.timeout),
                                                          PixabayVideos(a["pixabay"], self.timeout),
                                                          GeneratedClips(a["generated"]))}

    def candidates(self, request: dict) -> list:
        return self.providers[request["provider"]].search(request["query"], request["kind"])

    def _choose(self, provider, request: dict):
        if request.get("id"):
            return provider.by_id(str(request["id"]), request["kind"])
        found = provider.search(request["query"], request["kind"])
        pick = request.get("pick", 0)
        return found[pick] if len(found) > pick else None

    def _cache_base(self, provider_name: str, request: dict) -> Path:
        key = f"id-{slug(str(request['id']))}" if request.get("id") else f"{slug(request['query'])}-{request.get('pick', 0)}"
        return self.cache / provider_name / f"{key}-{request['kind']}"

    def broll(self, request: dict):
        provider = self.providers[request["provider"]]
        base = self._cache_base(provider.name, request)
        meta = base.with_suffix(".json")
        if meta.exists():
            return Asset(**json.loads(meta.read_text()))
        label = request.get("id") or request.get("query")
        try:
            chosen = self._choose(provider, request)
            if not chosen:
                log.warning("%s: nothing usable for %r", provider.name, label)
                return None
            ext = Path(chosen.file_url.split("?")[0]).suffix or (".mp4" if chosen.kind == "video" else ".jpg")
            path = download(chosen.file_url, base.with_suffix(ext), self.timeout)
        except Exception as exc:  # network or API failure: the shot falls back to the backdrop
            log.warning("%s: %r failed: %s", provider.name, label, exc)
            return None
        asset = Asset(chosen.kind, str(path), chosen.title, chosen.page_url, provider.name)
        meta.write_text(json.dumps(asdict(asset)))
        return asset

    def texture(self, name: str):
        """A map for the renderer: downloaded once, then turned into a JPEG no wider than max_width
        (browsers cannot read NASA's TIFFs, and smaller maps travel faster into the page)."""
        spec = self.textures[name]
        folder = self.cache / "textures"
        try:
            source = download(spec["url"], folder / f"{name}.source{Path(spec['url']).suffix}", self.timeout)
            return prepare_texture(source, folder / f"{name}.jpg", spec.get("max_width"))
        except Exception as exc:
            log.warning("texture %s failed: %s", name, exc)
            return None


def prepare_texture(source: Path, dest: Path, max_width=None) -> Path:
    if dest.exists() and dest.stat().st_mtime >= source.stat().st_mtime:
        return dest
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None                 # NASA maps are legitimately enormous
    with Image.open(source) as im:
        im = im.convert("RGB")
        if max_width and im.width > max_width:
            im = im.resize((max_width, round(im.height * max_width / im.width)), Image.LANCZOS)
        im.save(dest, quality=92)
    return dest
