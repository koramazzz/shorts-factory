"""Renders one job inside Blender: builds the job's scene module on the shared library, then writes
every frame of the video as a PNG.

    blender -b --factory-startup --python-exit-code 1 -P renderer/blender/run.py -- \
        <job.json> <machine.json> <output path prefix>

The job (see pipeline/jobs.py) names the scene module relative to the code root (the folder holding
renderer/), carries the narration timeline the animation syncs to, the video size and the render
look; machine.json is the worker's device settings (config/channel.json blender.worker)."""
import importlib.util
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
CODE_ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))

from lib import render  # noqa: E402
from lib.timing import Timing  # noqa: E402


def script_args() -> list:
    return sys.argv[sys.argv.index("--") + 1:]


def load_scene(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def clear():
    """Start from nothing: the startup file's cube, light and camera go."""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)


def main():
    job_path, machine_path, output = script_args()
    job = json.loads(Path(job_path).read_text())
    machine = json.loads(Path(machine_path).read_text())
    scene = bpy.context.scene
    clear()
    timing = Timing(job["timeline"], job["video"]["fps"])
    load_scene(CODE_ROOT / job["scene"]).build(timing)
    render.configure(scene, job["video"], job["render"], machine)
    scene.frame_start, scene.frame_end = 0, timing.frames - 1
    scene.render.filepath = output
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
