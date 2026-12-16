# Blender render worker (Windows PC)

Narrates and renders the background of every `blender`-format topic on this PC's GPU. CI puts a
queued topic's render job on the `blender-jobs` branch; this worker polls that branch, claims one
job at a time, narrates it with Chatterbox (its built-in voice, in its own Python environment),
times the words with faster-whisper, renders the scene to that timing headless with Blender (Cycles,
OptiX, denoised on the GPU), encodes it with ffmpeg, pushes `<id>/blender.mp4`, `<id>/narration.flac`
and `<id>/timeline.json` to the `clips` branch and marks the job rendered. CI then makes the video
with exactly that narration and timing (`.github/workflows/blender.yml`).

## Install (once)

Needs Python 3.12+, Git (signed in to GitHub, so `git push` works), ffmpeg and Blender:

    winget install Python.Python.3.13
    winget install Git.Git
    winget install Gyan.FFmpeg
    winget install BlenderFoundation.Blender

and Chatterbox in its own virtual environment (PyTorch with CUDA for the RTX 5070), with the word
aligner beside it:

    <venv>\Scripts\python.exe -m pip install "faster-whisper>=1.1"

Tell the worker where that Python is, in `config/worker.local.json`:

    {"voice_python": "C:/path/to/chatterbox-venv/Scripts/python.exe"}

Then, in a new terminal, in this repository:

    git pull
    python -m worker check                                     # every line should say OK
    python -m worker test                                      # narrates and renders the demo (cache\worker\test\)
    powershell -ExecutionPolicy Bypass -File worker\install.ps1   # start at every logon, and now

## Settings

`config/channel.json` → `blender.worker` (poll interval, claim and narration timeouts, device,
encoding), `blender.render` (samples, bounces, motion blur: the same for every machine) and
`voice.engines.chatterbox` (exaggeration, cfg_weight, seed; `blender.narration` picks Chatterbox for
blender topics, every other format keeps Kokoro in CI). Each job carries the voice settings CI had
when it queued it. Settings for this PC only go in `config/worker.local.json` (not committed): the
narration Python, and e.g. a Blender that auto-detect misses:

    {"voice_python": "C:/path/to/chatterbox-venv/Scripts/python.exe", "blender": "D:/Blender 5.3/blender.exe"}

## Running

- Log: `cache\worker\worker.log`; each job's narration, Blender and ffmpeg output:
  `cache\worker\jobs\<id>\` (`narration.log`, `narration\`, `blender.log`, `ffmpeg.log`).
- `python -m worker once` narrates and renders at most one job and stops (handy to watch a render).
- The PC must be on and awake to render: set sleep to "never" while plugged in.
- A render cut off by a restart or sleep is claimed again after `claim_timeout_minutes` (at once
  when this worker starts idle), up to `max_attempts` times; a failed narration or render goes back
  to the queue the same way, its error in the job.
- Every narrated line is checked against its script by what faster-whisper hears
  (`voice.fidelity` in `config/channel.json`; the log shows each take, e.g. `scene 2 take 1/3:
  heard 6/6 words; extra: and -> extra words: and`). A line with extra or dropped words is read
  again with the next seed, up to `voice.engines.chatterbox.takes`; when no take says the script
  the narration fails with the scene and the best take, and the job is retried with new seeds.
- After `git pull` with worker changes, restart it: `Stop-ScheduledTask` / `Start-ScheduledTask`
  with `-TaskName "shorts-factory Blender worker"`. Scene code needs no restart: every job renders
  the code of the commit that queued it. Narration runs this checkout's `pipeline/` in a fresh
  process per job, so it follows `git pull` at once.
