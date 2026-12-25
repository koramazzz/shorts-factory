"""edit.py <story> <out.mp4> [seconds,...]: write a story of the long video (proto/stories/<story>.py); with seconds, only those frames."""
import importlib
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R)]

name, out, *rest = sys.argv[1:]
story, only = importlib.import_module(f"proto.stories.{name}"), [float(x) for x in rest[0].split(",")] if rest else None
story.STORY.make(None if only else story.sound(), out, only)
