"""Meta Graph API: post a local video file as an Instagram Reel or a Facebook Page Reel.

Both use Meta's resumable upload, so the file goes up byte for byte (no re-encoding, no public URL).
"""
import time
from dataclasses import dataclass
from pathlib import Path

import requests


class MetaError(RuntimeError):
    pass


@dataclass(frozen=True)
class Accounts:
    page_id: str
    page_token: str
    ig_id: str


class Graph:
    def __init__(self, cfg: dict, token: str):
        self.cfg, self.token = cfg, token

    def _call(self, method: str, path: str, token: str = None, **params) -> dict:
        params["access_token"] = token or self.token
        r = requests.request(method, f"{self.cfg['graph']}/{path}", data=params if method == "POST" else None,
                             params=None if method == "POST" else params, timeout=self.cfg["timeout"])
        body = r.json() if r.content else {}
        if r.status_code >= 400 or "error" in body:
            raise MetaError(f"{method} {path}: {body.get('error', r.text)}")
        return body

    def _upload(self, url: str, token: str, video: Path) -> dict:
        data = Path(video).read_bytes()
        r = requests.post(url, data=data, timeout=self.cfg["timeout"],
                          headers={"Authorization": f"OAuth {token}", "offset": "0",
                                   "file_size": str(len(data))})
        body = r.json() if r.content else {}
        if r.status_code >= 400 or not body.get("success", True):
            raise MetaError(f"upload {url}: {r.text}")
        return body

    def accounts(self) -> Accounts:
        """The Page named in config, its Page token and its linked Instagram account."""
        pages = self._call("GET", "me/accounts",
                           fields="id,name,access_token,instagram_business_account")["data"]
        page = next((p for p in pages if p["name"] == self.cfg["page_name"]), None)
        if not page:
            raise MetaError(f"page {self.cfg['page_name']!r} not among {[p['name'] for p in pages]}")
        ig = page.get("instagram_business_account", {}).get("id")
        if not ig:
            raise MetaError(f"page {page['name']!r} has no linked Instagram account")
        return Accounts(page["id"], page["access_token"], ig)

    def instagram_reel(self, ig_id: str, video: Path, text: str) -> str:
        """Publish now; returns the Reel's permalink."""
        box = self._call("POST", f"{ig_id}/media", media_type="REELS", upload_type="resumable",
                         caption=text, share_to_feed="true")
        self._upload(f"{self.cfg['rupload']}/ig-api-upload/{self._version()}/{box['id']}", self.token, video)
        for _ in range(self.cfg["poll_tries"]):
            status = self._call("GET", box["id"], fields="status_code,status")
            if status.get("status_code") == "FINISHED":
                break
            if status.get("status_code") in ("ERROR", "EXPIRED"):
                raise MetaError(f"instagram processing: {status}")
            time.sleep(self.cfg["poll_seconds"])
        else:
            raise MetaError("instagram processing timed out")
        media = self._call("POST", f"{ig_id}/media_publish", creation_id=box["id"])
        return self._call("GET", media["id"], fields="permalink").get("permalink", "")

    def facebook_reel(self, acc: Accounts, video: Path, text: str) -> str:
        """Publish now on the Page; returns the Reel's link."""
        start = self._call("POST", f"{acc.page_id}/video_reels", token=acc.page_token, upload_phase="start")
        self._upload(start["upload_url"], acc.page_token, video)
        self._call("POST", f"{acc.page_id}/video_reels", token=acc.page_token, upload_phase="finish",
                   video_id=start["video_id"], video_state="PUBLISHED", description=text)
        return f"https://www.facebook.com/reel/{start['video_id']}"

    def _version(self) -> str:
        return self.cfg["graph"].rstrip("/").rsplit("/", 1)[-1]
