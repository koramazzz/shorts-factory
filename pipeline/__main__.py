"""CLI.

  python -m pipeline build <topic_dir>    render one topic to out/<id>.mp4 (+ out/<id>.json)
  python -m pipeline scout <topic_dir>    write candidate footage sheets to scout/<id>/ for picking
  python -m pipeline next                 print the topic to render next (or nothing): a blender topic
                                          whose render has arrived, else the first in the queue
  python -m pipeline stage <topic_dir>    print what CI does with it: "video", or "blender-job"
  python -m pipeline job <topic_dir>      hand a blender topic's render job to the PC
  python -m pipeline narrate <job.json> <out_dir>
                                          narrate a blender job and write its timeline (the PC's worker
                                          runs this with the speech engine's Python)
  python -m pipeline voice-check          print what blender jobs are narrated with, or fail
  python -m pipeline call <call.json> <out_dir>
                                          speak a pixel goal's commentary, one file per take
  python -m pipeline watch <watch.json> <out_dir>
                                          write down who does what in a goal's footage
  python -m pipeline meta <ledger> [--dry-run]
                                          post due videos to Instagram and Facebook, update the ledger
"""
import json
import logging
import sys
from pathlib import Path

from .config import load_config


def next_topic() -> None:
    from .stages import next_topic as pick     # standard library only: runs before installs
    cfg = load_config()
    found = pick(cfg)
    if found:
        print(found.relative_to(cfg.root))


def topic_and_config(topic_dir: Path):
    from .topic import load_topic
    topic = load_topic(topic_dir)
    return topic, load_config().merged(topic.get("overrides", {}))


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
    elif len(argv) >= 2 and argv[0] == "stage":
        from .stages import stage
        topic, cfg = topic_and_config(Path(argv[1]))
        print(stage(topic, Path(argv[1]), cfg))
    elif len(argv) >= 2 and argv[0] == "job":
        from .blender import job
        job(*topic_and_config(Path(argv[1])))
    elif len(argv) >= 3 and argv[0] == "narrate":
        from .blender import narrate_job
        narrate_job(json.loads(Path(argv[1]).read_text()), load_config(), Path(argv[2]))
    elif argv[:1] == ["voice-check"]:
        from .blender import check_narration
        print(check_narration(load_config()))
    elif len(argv) >= 3 and argv[0] == "call":
        from .call import make_call
        print(*make_call(Path(argv[1]), load_config(), Path(argv[2])))
    elif len(argv) >= 3 and argv[0] == "watch":
        from .watch import watch_goal
        print(watch_goal(Path(argv[1]), load_config(), Path(argv[2])))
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
