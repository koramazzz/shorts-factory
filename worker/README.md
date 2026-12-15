# Blender render worker (Windows PC)

Renders the background of every `blender`-format topic on this PC's GPU. CI narrates a queued
topic and puts a render job on the `blender-jobs` branch; this worker polls that branch, claims one
job at a time, renders it headless with Blender (Cycles, OptiX, denoised on the GPU), encodes it
with ffmpeg, pushes it to the `clips` branch as `<id>/blender.mp4` and marks the job rendered. CI
then makes the video (`.github/workflows/blender.yml`).

## Install (once)

Needs Python 3.12+, Git (signed in to GitHub, so `git push` works), ffmpeg and Blender:

    winget install Python.Python.3.13
    winget install Git.Git
    winget install Gyan.FFmpeg
    winget install BlenderFoundation.Blender

Then, in a new terminal, in this repository:

    git pull
    python -m worker check                                     # every line should say OK
    python -m worker test                                      # renders the demo: cache\worker\test\demo.mp4
    powershell -ExecutionPolicy Bypass -File worker\install.ps1   # start at every logon, and now

## Settings

`config/channel.json` → `blender.worker` (poll interval, claim timeout, device, encoding) and
`blender.render` (samples, bounces, motion blur: the same for every machine). Settings for this
PC only go in `config/worker.local.json` (not committed), e.g. a Blender that auto-detect misses:

    {"blender": "D:/Blender 5.3/blender.exe"}

## Running

- Log: `cache\worker\worker.log`; each job's Blender and ffmpeg output: `cache\worker\jobs\<id>\`.
- `python -m worker once` renders at most one job and stops (handy to watch a render).
- The PC must be on and awake to render: set sleep to "never" while plugged in.
- A render cut off by a restart or sleep is claimed again after `claim_timeout_minutes` (at once
  when this worker starts idle), up to `max_attempts` times; a failed render's error is in the job.
- After `git pull` with worker changes, restart it: `Stop-ScheduledTask` / `Start-ScheduledTask`
  with `-TaskName "shorts-factory Blender worker"`. Scene code needs no restart: every job renders
  the code of the commit that queued it.
