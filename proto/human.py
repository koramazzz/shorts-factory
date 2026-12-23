"""CC0 human parts (skins, eyes, brows, beards, boots, gloves) from the MakeHuman asset packs, for the style test."""
import io
import json
import sys
import zipfile
from pathlib import Path

import requests

want, out = json.loads(Path("proto/human.json").read_text()), Path(sys.argv[1])
for pack in want["packs"]:
    for base in (want["base"], want["mirror"]):
        try:
            r = requests.get(f"{base}/{pack}/{pack}_cc0.zip", timeout=300); r.raise_for_status(); break
        except requests.RequestException as e:
            print(pack, base, e)
    else:
        continue
    zipfile.ZipFile(io.BytesIO(r.content)).extractall(out / pack)
    print(pack, len(r.content) >> 20, "MB")
