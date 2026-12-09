"""CLI.

  python -m pipeline build <topic_dir>    render one topic to out/<id>.mp4 (+ out/<id>.json)
  python -m pipeline scout <topic_dir>    write candidate footage sheets to scout/<id>/ for picking
  python -m pipeline next                 print the first topic waiting in the queue (or nothing)
  python -m pipeline meta <ledger> [--dry-run]
                                          post due videos to Instagram and Facebook, update the ledger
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
    elif len(argv) >= 2 and argv[0] == "scout":
        from .scout import scout          # needs Pillow and ffmpeg
        topic_dir = Path(argv[1])
        print(scout(topic_dir, load_config().path("scout") / topic_dir.name))
    elif argv[:1] == ["next"]:
        next_topic()
    elif len(argv) >= 2 and argv[0] == "meta":
        from .publish import run
        for row in run(load_config(), Path(argv[1]), dry_run="--dry-run" in argv):
            print(*row)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
