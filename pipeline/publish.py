"""Post the videos whose slot has come to Instagram and Facebook, and record the result in the ledger."""
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from . import social
from .config import Config
from .meta import Graph, MetaError
from .net import download

log = logging.getLogger(__name__)


def _fetch(cfg: Config, repo: str, vid: str) -> tuple:
    meta = cfg["meta"]
    folder = cfg.root / meta["cache_dir"] / vid
    files = {ext: download(meta["release_url"].format(repo=repo, id=vid, ext=ext), folder / f"{vid}.{ext}",
                           meta["timeout"]) for ext in ("json", "mp4")}
    return json.loads(files["json"].read_text()), files["mp4"]


def _save(path: Path, ledger: dict) -> None:
    path.write_text(json.dumps(ledger, indent=1, ensure_ascii=False) + "\n")


def run(cfg: Config, ledger_path: Path, now: datetime = None, dry_run: bool = False) -> list:
    """Publish everything due; returns (id, platform, status) for each attempt."""
    meta = cfg["meta"]
    now = now or datetime.now(timezone.utc)
    ledger = json.loads(Path(ledger_path).read_text())
    graph = Graph(meta, os.environ[meta["token_env"]])
    accounts = graph.accounts()
    log.info("page %s, instagram %s", accounts.page_id, accounts.ig_id)
    results = []
    for platform in meta["platforms"]:
        for vid in social.due(ledger, platform, now, meta["late_minutes"], meta["skip_formats"]):
            if dry_run:
                results.append((vid, platform, "due"))
                continue
            release, video = _fetch(cfg, os.environ["GITHUB_REPOSITORY"], vid)
            text = social.caption(release)
            try:
                link = (graph.instagram_reel(accounts.ig_id, video, text) if platform == "instagram"
                        else graph.facebook_reel(accounts, video, text))
                social.mark(ledger, vid, platform, "published", link=link)
            except MetaError as err:
                log.error("%s %s: %s", vid, platform, err)
                social.mark(ledger, vid, platform, "failed", note=f"Graph API: {str(err)[:300]}")
            results.append((vid, platform, ledger["videos"][vid][platform]["status"]))
            _save(ledger_path, ledger)
    return results
