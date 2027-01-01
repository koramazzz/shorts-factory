# shorts-factory: rules for every Claude session

Automated English educational Shorts (YouTube Shorts, Instagram Reels, TikTok): real footage
first, motion graphics on top, narration and captions generated, rendered in GitHub Actions.

## How to work

- The owner wants results, not lessons: move in big steps, write the code yourself, keep the
  explanation short. He does not review code line by line, so the code must be right on its own.
- Think before coding: state assumptions, ask when a choice is genuinely his (content, channel
  direction, money). Pick sensible defaults for everything else and say what you picked.
- Simplicity first (YAGNI): build what the task needs, nothing speculative.
- Surgical changes: touch only what the task needs. Never revert something that is staged, even if
  it looks unrelated: it was staged on purpose.
- Goal-driven: define how you will verify the result (a test, a rendered frame, a workflow run)
  and verify it before saying it is done.
- He may steer the session from his phone: keep messages short and scannable.

## Code rules

- Clean code, SOLID, DRY, YAGNI. Small modules with one job each.
- Nothing hardcoded, ever: tunables live in `config/channel.json`; per-video content lives in the
  topic's `topic.json`. Layout constants of a topic's overlay live in the `CFG` object at the top of
  its scene file.
- Comprehensive tests for pure logic (`tests/`), but never change main code only to make it testable.
- Clean folder structure; new code goes where its responsibility already lives.

## Commits

- Follow Chris Beams' seven rules (https://chris.beams.io/git-commit#seven-rules): subject in the
  imperative, capitalised, no period, max 50 chars; blank line; body wrapped at 72 explaining what
  and why.
- Every commit is atomic: one change, even if small.

## Content rules (these protect the channel)

- Real footage and imagery first (NASA, Pixabay). Code-drawn graphics explain; they do not replace
  real images. No AI-generated video or images, except in topics of the "ai" format (an owner-approved
  test, see "AI-format videos" below).
- Every number in a script is checked against a source, and the check is written down in the topic's
  `sources` list. No invented facts.
- NASA material: never use the NASA logo, never imply NASA endorses the channel, avoid footage that
  shows identifiable people.
- Pixabay: avoid identifiable people and brands/logos.
- Credit the sources in the video description (the pipeline writes this into the metadata).
- Never repeat a clip to fill a gap (because the library had too few clips or AI credits ran
  short), not even from a different second, and avoid clips earlier videos already used: filler
  repeats look lazy. A repeat is fine only when the story needs it, such as a loop ending that
  returns to the opening shot or a deliberate callback. If the footage for an idea runs out,
  change the idea or the shots, not the rule.
- Vary format, structure and wording between videos. Mass-produced, near-identical videos are not
  monetisable on YouTube ("inauthentic content") and lose reach on Meta.

## Layout

```
config/channel.json        all tunables (video, voice, music, providers, paths)
channel/voice.md           the channel's voice profile for every script, title and description
.claude/skills/yt-*        vendored YouTube writing skills (see .claude/skills/README.md)
topics/drafts/<id>/        topics being written; scout their footage here, then move to queue
topics/queue/<id>/         topics waiting to be rendered (topic.json)
topics/rendering/<id>/     blender topics while the owner's PC renders them
topics/done/<id>/          rendered topics
pipeline/                  Python: tts, assets, audio, compose, CLI
renderer/                  Node + headless Chrome: draws the transparent overlay per scene
renderer/scenes/<id>.js    one overlay module per topic
renderer/blender/          Blender library (lib/, sports/), run.py, scenes/<id>.py per blender topic
worker/                    the Blender render worker on the owner's Windows PC (see its README.md)
.github/workflows/         render in CI, publish the video as an artifact
goals/<id>/                 pixel goals, answered by the Goal workflow: call.json (commentary, branch call-<id>),
                           watch.json (who does what in the footage, branch watch-<id>)
latest-render (branch)     the newest video + metadata, force-pushed by every render
scout-<id> (branches)      a topic's candidate footage sheets, force-pushed by its scout run
clips (branch)             AI clips of "ai"-format topics, <id>/<shot>.mp4; Blender renders, <id>/blender.mp4
                           (+ <id>/narration.flac and <id>/timeline.json the render was timed to)
blender-jobs (branch)      render jobs for the owner's PC, jobs/<id>.json
releases (one per topic)   every rendered video with its upload text (title, description, tags)
```

## Writing (the yt-* skills in .claude/skills)

The channel's voice profile is `channel/voice.md`; use it wherever a `yt-*` skill asks for
`~/.claude/youtube/voice.md`.

- Topic: `yt-viral` (what is working in the niche) and `yt-plan` (what to post next).
- Script: `yt-script`. Generate its scored hooks and only go on with one whose verdict is at least
  `config/channel.json` `writing.min_hook_verdict`; write the script with its retention beats.
  Write numbers as digits with the unit as a word ("24 centimeters"): the voice reads them
  correctly, captions show digits, and the word aligner matches them.
- Packaging: `yt-package` for the title, `yt-seo` for the description and tags; they go into the
  topic's `title`, `description` and `tags`.
- After publishing: `yt-retention` on the Studio retention export, `yt-comment` for replies; what
  they teach goes into the next scripts.

## Making a video

1. Write `topics/drafts/<id>/topic.json`: script, sources, `format` ("footage", "3d", "ai" or "blender", kept
   in the metadata so the formats can be compared), `ending` (see below), and shots (each shot starts on
   a word of its scene's text and asks for footage with a provider, kind and query).

   Endings are an A/B test, kept in the metadata like `format`. Give each new topic the ending
   that fewer topics in `topics/done` and `topics/queue` have (a tie goes to "loop"), so both
   groups stay the same size across formats:
   - "follow": the last line turns the idea into one sentence to remember, then "Follow for more."
     (spoken, and the overlay shows the "Follow for more" pill).
   - "loop": no call to follow, in the narration or the overlay. The last line is written so it
     runs straight back into the hook: when the video restarts, the first line completes it.
2. Scout: run the Render workflow by hand with mode=scout and topic=topics/drafts/<id>. Fetch the
   topic's own `scout-<id>` branch (each topic's scout runs separately, so several topics can be
   scouted at once) and look at every sheet; copy the chosen candidate's id (and a "start" second
   for clips) into each shot. Never pick a clip with an identifiable person, a logo, or a subject
   that is not what the narration says.
3. Move the topic to `topics/queue/`; the push renders it, and each run starts the next one until
   the queue is empty. Check frames from the topic's release before handing the video over. The
   owner uploads from the releases with each platform's own scheduler (API uploads from unaudited
   apps are locked to private on YouTube and TikTok).

## AI-format videos

A test the owner approved: every shot is a clip generated in Flow (labs.google/fx/tools/flow, Google
Veo) on the owner's Google AI Pro account, through Claude in Chrome on his Mac. His monthly Flow
credits are limited, so make few, deliberate generations and never retry a clip more than twice.

1. Write the topic as usual (script, sources, `format: "ai"`, `ending`), with one shot per clip. Each
   shot's broll is `{"provider": "generated", "kind": "video", "query": "<the exact Flow prompt>",
   "id": "<id>/<shot>.mp4"}`. Prompts ask for vertical 9:16, no text, no logos or brands, no
   real or recognisable people, and show exactly what that line says; clips are at most 8 seconds.
2. Generate each clip in Flow, download it, and look at it: reject clips with garbled shapes, text,
   faces or anything the line does not say.
3. Commit the clips as `<id>/<shot>.mp4` on the `clips` branch (clips only, never merged into
   main, so main stays light) and push it, then queue the topic. The release notes of the video
   then start with an upload note to label it as AI-generated.

## Blender-format videos

The owner's choice for 3D sports Shorts: the narration (Chatterbox, its built-in voice) and the
background (Blender, Cycles) are made on his Windows PC's GPU (RTX 5070, OptiX); captions, overlay
and mix stay in CI. Every other format keeps Kokoro in CI.

1. Write the topic as usual (script, sources, `format: "blender"`, `ending`) with no footage (no
   broll, no shot footage): the render is every scene's background. `overlay` is "doc": its graphics
   (`renderer/scenes/doc.js`: headline, card, stat, tracker, countdown, reveal ...) are data in
   `topic.json`, timed with `word` and `untilWord`. The first scene opens on a `headline` with
   `"instant": true`: big, readable text in the very first frame. Write a scene file of its own only
   for a graphic doc.js cannot draw.
2. Write its scene module `renderer/blender/scenes/<id>.py` (a blender topic is invalid without
   it): `CFG` at the top with every layout and look constant, and `build(timing)` that builds the
   set, the cast and the camera from the library, then bakes the motion with
   `rig.bake(timing, update, targets)`. Time every action to the narration with
   `timing.at("word")` and `timing.scene(id)` (video seconds), never with fixed seconds.
   Direct with keys in `CFG`: `lib/keys.py` (moments, `Track`) and `lib/director.py` (`Camera`);
   `renderer/blender/scenes/sport-99-yards.py` is the template.
   - `lib/`: materials, crowd (people on every seat row), lighting (`stadium_day`, `stadium_evening`: prefer bright
     pictures), draw (glowing lines, trails, arrows), camera (depth of field, `aim`), rig (`bake`),
     mesh, motion (easing, ball `Flight`), timing, and the figure: `figure` (the owner's look B,
     "Stilize": a satin-vinyl body with an egg head, no face, on a real armature; kit tint and
     accent per figure, never team colours), `skeleton` + `poses` (joint angles, `reach`,
     `plant`), `gear` (helmets, cages, mitts). The body is baked CC0 MakeHuman data in
     `assets/figure` (see its NOTICE); `tools/bake_figure.py` rebakes it.
   - `sports/`: one kit per sport at true scale, its dimensions sourced in its docstring, with its
     players' outfit, gear (`dress`) and `POSES`. Add a sport as a new module there, built on
     `lib/`; move what two kits share into `lib/`.
   - Check the look before queueing: render a few low-resolution stills here with `bpy`
     (`pip install bpy`, CPU) through `renderer/blender/run.py`; the full render happens on the PC.
3. Queue the topic. CI puts its render job (the topic, the voice settings, scene module, commit) on
   `blender-jobs` and moves the topic to `topics/rendering/`. The worker on the owner's PC
   (`worker/`, started at logon) narrates it with Chatterbox (`voice.engines.chatterbox`; the
   engine for blender topics is `blender.narration`), aligns the words with faster-whisper (which
   also checks every line says its script, `voice.fidelity`: a line with added or dropped words is
   read again with the next seed, up to the engine's `takes`, else the narration fails), renders
   1080x1920 at 30 fps timed to that narration and pushes `<id>/blender.mp4`,
   `<id>/narration.flac` and `<id>/timeline.json` to `clips`; `blender.yml` (started by each push of the PC to
   `blender-jobs`, through that branch's copy of `blender-arrived.yml`, and every 15 minutes) sees
   it and starts the Render workflow, which makes the video with exactly that narration and timing,
   and its release, as for every format, and moves the topic to done.
   - Renders wait while the PC is off. The job's state is in `jobs/<id>.json` on `blender-jobs`
     (queued, claimed, rendered, composing, failed with its error).
   - A failed narration or render is retried up to `max_attempts`; after the last, fix the scene
     (or the voice settings), then queue the topic again (move it from rendering back to the
     queue); the new job replaces the old. Failed compose (status composing, topic still in
     rendering): fix it, then run the Render workflow by hand with topic=topics/rendering/<id>.

## Long videos

The channel's direction since 23 December 2026: horizontal YouTube videos of 8 to 10 minutes that tell
several sports stories, made with the full `yt-*` workflow (niche data, title and thumbnail, scored
hook, script, plan). A long video is made in parts of about a minute, each an ordinary blender topic
with `"profile": "long"` (config `profiles.long`: 1920x1080, calmer voice, no burned-in captions) and
`"overlay": "story"` (`renderer/scenes/story.js`: name plates and the score strip). A part stays
near a minute so its render fits the worker's time limit.

- Frame for the wide picture: the camera's field of view is vertical, so shots go closer (22 to 38
  degrees), change every 3 to 5 seconds, and what is shown is what that sentence says.
- Men who hold one pose are statues (`lib/statue.py`: one shared mesh per pose), so a crowded field
  stays light; only men who move keep their skeleton.

"You decide" videos (`sport-pick-*`, the owner's pick of 30 December 2026: draw the viewer in): the
camera is the player's own eyes, and the first second asks for a choice of two. Scenes: hook (what
comes at you, the stakes, the two options), count ("Decide. 3... 2... 1..."), wrong (what the tempting
pick costs), why (the rule), again + win (the right pick, from the same eyes), twist (when it flips,
or the one real game where it happened: the only place for a name or a year), loop ("what did you
pick?"). The first sentence gives the viewer's role ("You are the punter"), or they pick for the wrong
side. Since 1 January 2027 (the owner: call people to follow) these videos all have `ending`
"follow": the last scene ends "What did you pick? Follow for more: the next play is yours.", with
a `title` graphic on "Follow" in place of the pill. `lib/pov.py` (`Pov`) runs the takes, the clock,
the camera at `Figure.eyes()` with his head hidden, the marks and who is there in which take; the
overlay asks with the doc graphic `choice`.

Sports rights (these protect the channel): no broadcast or league footage; no league, team,
sponsor or event logos; no team names, numbers or real team colour schemes on kits; no likeness of
real athletes (faces, signature looks): people are only the generic faceless figure in a neutral
kit. Athletes' names, stats, dates and what happened are facts: say and show them as text, each
one sourced in the topic's `sources`. Fields, courts, rinks and balls at true scale. Never imply a
league endorses the channel.

Run locally: `python -m pipeline build topics/queue/<id>` (needs ffmpeg, Chrome, `npm ci` in
`renderer/`).
