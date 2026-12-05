"""CLI.

  python -m pipeline build <topic_dir>    render one topic to out/<id>.mp4 (+ out/<id>.json)
  python -m pipeline next                 print the first topic waiting in the queue (or nothing)
"""
import logging
import sys
from pathlib import Path

from .config import load_config


def next_topic() -> None:
    cfg = load_config()
    queue = cfg.path("queue")
    waiting = sorted(p.parent for p in queue.glob("*/topic.json")) if queue.exists() else []
    if waiting:
        print(waiting[0].relative_to(cfg.root))


def main(argv: list) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if len(argv) >= 2 and argv[0] == "build":
        from .build import build          # heavy imports only when rendering
        build(Path(argv[1]))
    elif argv[:1] == ["next"]:
        next_topic()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
