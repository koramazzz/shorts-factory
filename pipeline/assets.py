"""Real footage and imagery: NASA image library (no key) and Pixabay videos (free key).

Each provider turns a b-roll request ({query, kind, pick}) into a downloaded file plus the credit
that goes into the video description. A request that cannot be met returns None, and the scene
falls back to its drawn version, so a missing key or an empty search never breaks a render.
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


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def is_excluded(text: str, terms: list) -> bool:
    low = text.lower()
    return any(re.search(rf"\b{re.escape(t)}", low) for t in terms)


class NasaImages:
    """images-api.nasa.gov: search, filter out people/logos, pick the largest usable JPEG."""
    name = "nasa"

    def __init__(self, cfg: dict, timeout: float, fetch=get_json):
        self.cfg, self.timeout, self.fetch = cfg, timeout, fetch

    def candidates(self, query: str) -> list:
        res = self.fetch(f"{self.cfg['api']}/search",
                         {"q": query, "media_type": "image", "page_size": self.cfg["page_size"]}, self.timeout)
        out = []
        for item in res.get("collection", {}).get("items", []):
            data = (item.get("data") or [{}])[0]
            text = " ".join([data.get("title", ""), data.get("description", ""), " ".join(data.get("keywords", []))])
            if not is_excluded(text, self.cfg["exclude_terms"]):
                out.append(data)
        return out

    def file_url(self, nasa_id: str):
        res = self.fetch(f"{self.cfg['api']}/asset/{nasa_id}", {}, self.timeout)
        hrefs = [i["href"] for i in res.get("collection", {}).get("items", [])]
        for suffix in self.cfg["image_suffixes"]:
            for h in hrefs:
                if h.lower().endswith(suffix):
                    return h.replace("http://", "https://", 1)
        return None

    def resolve(self, query: str, kind: str, pick: int):
        if kind != "image":
            return None
        for data in self.candidates(query)[pick:]:
            url = self.file_url(data["nasa_id"])
            if url:
                return url, data.get("title", data["nasa_id"]), f"https://images.nasa.gov/details/{data['nasa_id']}"
        return None


class PixabayVideos:
    """pixabay.com/api/videos: the first hit with a rendition tall enough to crop to 9:16."""
    name = "pixabay"

    def __init__(self, cfg: dict, timeout: float, fetch=get_json, env=os.environ):
        self.cfg, self.timeout, self.fetch = cfg, timeout, fetch
        self.key = env.get(cfg["key_env"])

    def pick_rendition(self, hit: dict):
        for name in self.cfg["renditions"]:
            r = hit.get("videos", {}).get(name)
            if r and r.get("url") and r.get("height", 0) >= self.cfg["min_height"]:
                return r["url"]
        return None

    def resolve(self, query: str, kind: str, pick: int):
        if kind != "video":
            return None
        if not self.key:
            log.warning("pixabay: %s is not set, skipping %r", self.cfg["key_env"], query)
            return None
        res = self.fetch(self.cfg["api"], {"key": self.key, "q": query, "per_page": self.cfg["per_page"],
                                           "safesearch": "true", "video_type": "film"}, self.timeout)
        usable = [(h, self.pick_rendition(h)) for h in res.get("hits", [])]
        usable = [(h, u) for h, u in usable if u]
        if len(usable) <= pick:
            return None
        hit, url = usable[pick]
        return url, hit.get("tags", query), hit.get("pageURL", "https://pixabay.com")


class AssetLibrary:
    def __init__(self, cfg, providers=None):
        a = cfg["assets"]
        self.cache = cfg.root / a["cache_dir"]
        self.timeout = a["timeout"]
        self.textures = a["textures"]
        self.providers = providers or {p.name: p for p in (NasaImages(a["nasa"], self.timeout),
                                                          PixabayVideos(a["pixabay"], self.timeout))}

    def broll(self, request: dict):
        provider = self.providers[request["provider"]]
        pick = request.get("pick", 0)
        base = self.cache / provider.name / f"{slug(request['query'])}-{request['kind']}-{pick}"
        meta = base.with_suffix(".json")
        if meta.exists():
            return Asset(**json.loads(meta.read_text()))
        try:
            found = provider.resolve(request["query"], request["kind"], pick)
            if not found:
                log.warning("%s: nothing usable for %r", provider.name, request["query"])
                return None
            url, title, page = found
            ext = Path(url.split("?")[0]).suffix or (".mp4" if request["kind"] == "video" else ".jpg")
            path = download(url, base.with_suffix(ext), self.timeout)
        except Exception as exc:  # network or API failure: the scene falls back to its drawn version
            log.warning("%s: %r failed: %s", provider.name, request["query"], exc)
            return None
        asset = Asset(request["kind"], str(path), title, page, provider.name)
        meta.write_text(json.dumps(asdict(asset)))
        return asset

    def texture(self, name: str):
        spec = self.textures[name]
        dest = self.cache / "textures" / f"{name}{Path(spec['url']).suffix}"
        try:
            return download(spec["url"], dest, self.timeout)
        except Exception as exc:
            log.warning("texture %s failed: %s", name, exc)
            return None
