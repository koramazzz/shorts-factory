"""closing.py: the end of the video: the three men once more, who really writes a rulebook, and the question, held for the end screen."""
import cv2
import numpy as np
from PIL import Image, ImageDraw

from proto import cut
from proto.cut import A, H, W, key, thump
from proto.stories import eddie, prisoner, stall

READING = cut.Reading(["/home/claude/work/b3/charon"], gaps=(0.5,), tail=9.5)                                    # the tail: YouTube's end screen
at = READING.at
FILMS = [*prisoner.FILMS, *eddie.FILMS, *stall.FILMS, *(A / "film" / f"close-{i}.mp4" for i in (1, 2, 3))]
LENGTHS = [*prisoner.LENGTHS, *eddie.LENGTHS, *stall.LENGTHS, {"tractor": 5.0}, {"one eighth": 4.6}, {"center": 5.0}]
CUTS = [(0.0, "tractor", 0.0), (at("a man"), "one eighth", 0.0), (at("and a center"), "center", 0.0), (at("not one"), "clip:143683", 10.3), (at("that's why"), "clip:107242", 2.5), (at("you'd think"), "clip:107240", 4.0),
        (at("it isn't"), "furious", 0.0), (at("written by people"), "loser", 0.0), (at("so which"), "question", 0.0)]
GRADES = {"107240": lambda f, _: cut.cold(f, 1.5), "107242": lambda f, _: cut.cold(f, 1.2), "143683": lambda f, _: cut.cold(cut.crop(f, 1.4, 0.62, 0.45), 1.25)}

PANEL, GAP, TOP, FOOT = 520, 40, 330, 850                                                                       # the three pictures of the question
CHOICES = [("THE TRACTOR", A / "film/close-1.mp4", 4.8, (0.56, 0.56), 0.9), ("THE BATTER", A / "film/eddie-2.mp4", 7.8, (0.50, 0.45), 0.9), ("THE STALL", A / "film/stall-2.mp4", 14.2, (0.44, 0.40), 0.8)]      # name, film, second, middle, zoom
ASKED = [at("the tractor the"), at("the batter"), at("the stall")]
OFF, LIT = 0.40, 1.0                                      # how bright a picture is before and after its name is said


def panel(name, path, second, middle, zoom):
    f = cut.Source(path).at(second); w, h = PANEL / zoom, (FOOT - TOP) / zoom
    x, y = (int(np.clip(m * size - part / 2, 0, size - part)) for m, size, part in zip(middle, (W, H), (w, h)))
    f = cv2.resize(f[y:y + int(h), x:x + int(w)], (PANEL, FOOT - TOP), interpolation=cv2.INTER_AREA)
    im = Image.fromarray(f[..., ::-1]); d = ImageDraw.Draw(im, "RGBA")
    d.rectangle((0, FOOT - TOP - 96, PANEL, FOOT - TOP), fill=(8, 10, 14, 205)); d.text((PANEL / 2, FOOT - TOP - 48), name, font=cut.font(50, cut.BOLD), fill=cut.WHITE, anchor="mm")
    return np.asarray(im)[..., ::-1].copy()


def title():
    im = Image.new("RGB", (W, H), (11, 14, 20)); ImageDraw.Draw(im).text((W / 2, 226), "Which one would you have allowed?", font=cut.font(84, cut.BOLD), fill=cut.WHITE, anchor="mm")
    return np.asarray(im)[..., ::-1].copy()


PANELS, TITLE = [panel(*c) for c in CHOICES], title()


def question(_, s, seconds):
    f, t = TITLE.copy(), at("so which") + s
    for i, (picture, asked) in enumerate(zip(PANELS, ASKED)):
        x = (W - 3 * PANEL - 2 * GAP) // 2 + i * (PANEL + GAP); light = OFF + (LIT - OFF) * float(np.clip((t - asked) / 0.25, 0, 1))
        f[TOP:FOOT, x:x + PANEL] = cv2.convertScaleAbs(picture, alpha=light)
    return cut.push(f, 1.0 + 0.02 * s / seconds)


STORY = cut.Story(READING, FILMS, LENGTHS, CUTS, [], grades=GRADES, lower={"one eighth": 75, "center": 60}, pictures={"question": question})
BEDS = {"wind": 0.016, "crowd": 0.016, "pick": 0.15, "keys": 0.05, "note": 0.32}


def sound():
    mix = cut.Mix(READING); end = READING.end
    mix.bed("wind", 0, end, BEDS["wind"], fade=(0.8, 2.0)); mix.bed("crowd", at("a man"), at("not one"), BEDS["crowd"], fade=(0.8, 0.8))
    for a in (0.05, *ASKED):
        mix.put(thump(), a, BEDS["pick"])
    for i, a in enumerate(np.arange(at("you'd think"), at("it isn't") - 0.3, 0.31)):
        mix.put(key(i), a + 0.05 * (i % 3), BEDS["keys"])
    mix.note(BEDS["note"], [(0, .05), (at("not one"), .12), (at("you'd think"), .05), (at("it isn't"), .13), (at("so which"), .06), (at("tell me"), .10), (end - 2, .06), (end, 0)])
    return mix.master()
