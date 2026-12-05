"""HTTP helpers shared by everything that downloads: atomic writes and a disk cache."""
from pathlib import Path

import requests


def download(url: str, dest: Path, timeout: float) -> Path:
    """Download url to dest unless it is already there. Writes to a temp name first."""
    dest = Path(dest)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    with requests.get(url, stream=True, timeout=timeout) as r:
        r.raise_for_status()
        with open(tmp, "wb") as fh:
            for chunk in r.iter_content(chunk_size=1 << 20):
                fh.write(chunk)
    tmp.rename(dest)
    return dest


def get_json(url: str, params: dict, timeout: float) -> dict:
    r = requests.get(url, params=params, timeout=timeout)
    r.raise_for_status()
    return r.json()
