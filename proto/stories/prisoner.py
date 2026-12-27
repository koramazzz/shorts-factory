"""prisoner.py: the prisoner's story, behind the cold open of the whole video: its cuts, plates and sound."""
from pathlib import Path

import cv2
import numpy as np

from proto import cut
from proto.cut import A, H, W, bell, clang, key, thump

WORK = Path("/home/claude/work")
READING = cut.Reading([f"{WORK}/{v}/charon" for v in ("v6", "v2b", "v3")], gaps=(0.25, 0.5, 1.7), tail=2.3)      # the cold open, then the story in two halves
FILMS = [A / "film" / f"{i}.mp4" for i in (1, 2, 3)]
at = READING.at
second = lambda s: READING.opens[-1] + s                 # a second of the story's second half, whose film runs on the reading's clock
LENGTHS = [   # the shots of the films and how long they are; a pick-up takes the place of the shot it is named after
    {"silhouette": 3.5, "driver": 3.4, "reveal": 2.4, "line": 4.9, "posts": 3.2, "foot": 2.4, "cold": 2.9, "run": 3.5, "looking": 2.1, "run to us": 3.7, "him": 2.7, "order": 1.6, "says": 2.2, "hears": 2.1, "go": 2.6},
    {"along": 3.5, "eyes": 3.3, "turn": 3.8, "patch": 4.4, "scream": 3.3, "ready": 1.3, "kick": 1.9, "flight": 1.9, "joy": 3.8, "furious": 4.0, "rule": 1.9, "asked": 3.0, "answer": 5.6},
    {"lights": 1.6, "brush": 1.7, "grin": 2.4, "hero": 3.4, "ball": 3.3, "him": 2.7, "says": 2.2, "hears": 2.1, "eyes": 3.3, "flight": 2.3, "furious": 4.0, "answer": 5.6}]
CARDS = [("1982", "FOOTBALL", "The tractor"), ("1951", "BASEBALL", "The 3-foot-7 batter"), ("1950", "BASKETBALL", "The team that wouldn't shoot")]
BEHIND = [(A / "film/2.mp4", 0.0), (A / "film/eddie-2.mp4", 6.7), (A / "film/stall-2.mp4", 12.7)]                    # what goes on behind each card: a shot of its story
CARD_AT = [float(x) for x in np.linspace(at("this is three"), at("and every time"), len(CARDS), endpoint=False)]
CUTS = [   # when it starts, what it is, from which second of it
    (0.0, "clip:51771", 5.0), (at("an nfl"), "lights", 0.0), (at("game", 0, 0.1), "brush", 0.0), (at("and break", 0, 0.38), "grin", 0.0), (at("in 1982", 0, -0.4), "hero", 0.0), (at("and the league"), "clip:272756", 1.5),
    (at("this isn't"), "ball", 0.0), *[(t, f"card {i}", 0.0) for i, t in enumerate(CARD_AT)], (at("and every time"), "clip:131993", 2.0), (at("write a"), "clip:1334", 3.0), (at("it starts"), "silhouette", 0.0),
    (at("his name"), "driver", 0.0), (at("and he's doing"), "clip:20837", 0.5),
    (at("and today"), "clip:345020", 0.5), (at("drive"), "reveal", 0.0), (at("it's december"), "aerial", 0.0), (at("it has been"), "line", 0.0), (at("two field"), "posts", 0.0), (at("there's ice"), "foot", 0.0), (at("these guys"), "cold", 0.0), (at("then"), "clip:90453", 3.0), (at("the new england coach"), "run", 0.0),
    (at("he's looking"), "looking", 0.0), (at("it's not"), "run to us", 0.0), (at("it's the guy"), "him", 0.0), (at("and he says"), "order", 0.0), (at("get on"), "says", 0.0), (at("and do"), "hears", 0.0), (at("do something", 0, 0.45), "go", 0.0),
    *[(second(a), k, 0.0) for a, k in ((0.0, "along"), (3.5, "eyes"), (6.8, "turn"), (10.6, "patch"), (15.0, "scream"), (18.3, "ready"), (19.6, "kick"), (21.5, "flight"), (23.8, "joy"), (27.2, "furious"))],
    (second(31.2), "clip:145399", 7.6), (second(33.1), "clip:108946", 6.0), (second(36.9), "rule", 0.0), (second(38.8), "clip:1335", 3.0), (second(40.4), "asked", 0.0), (second(43.4), "answer", 0.0)]
PLATES = [   # from, to, small line, big line
    (at("mark henderson"), at("and he's doing"), "THE MAN ON THE TRACTOR", "Mark Henderson, 24"), (at("15 years"), at("and today"), "SERVING", "15 years for burglary"),
    (at("december"), at("it has been"), "DECEMBER 12, 1982", "New England vs Miami"), (at("under five"), at("he's looking"), "UNDER 5 MINUTES LEFT", "0 – 0"),
    (second(24.0), second(27.1), "THE ONLY POINTS OF THE GAME", "3 – 0"), (second(28.2), second(31.1), "MIAMI'S COACH", "Don Shula"), (second(33.3), second(36.8), "THE COMMISSIONER", "Pete Rozelle")]


BARS = {"near": 0.50, "nearer": 0.36, "until": 8.6}       # how much of the picture the bars' clip shows: closer the second time


def bars(f, s):
    z = BARS["near"] if s < BARS["until"] else BARS["nearer"]
    return cv2.convertScaleAbs(cut.crop(f, 1 / z, 0.50 + 0.004 * (s - 5), 0.60), alpha=2.0)


aerial = cv2.imread(str(A / "a/stadium.png"))
aerial = cv2.resize(aerial, None, fx=3.2, fy=3.2, interpolation=cv2.INTER_LANCZOS4)


def from_above(_, s, seconds):
    """A slow push over the real stadium, cold and dark."""
    k = s / seconds; z = 1.0 + 0.22 * k; h, w = aerial.shape[:2]
    cw, ch = int(w * 0.86 / z), int(w * 0.86 / z * 9 / 16); x, y = (w - cw) // 2 - 40, (h - ch) // 2 + int(30 * k)
    f = cv2.resize(aerial[y:y + ch, x:x + cw], (W, H), interpolation=cv2.INTER_LINEAR)
    g = cv2.cvtColor(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    return cv2.convertScaleAbs(cv2.multiply(cv2.addWeighted(f, 0.35, g, 0.65, 0), (0.80, 0.68, 0.58, 0)), alpha=0.95, beta=-12)


CARD_PICTURES = {f"card {i}": cut.carded(cut.card_image(*card), [(0, *behind)]) for i, (card, behind) in enumerate(zip(CARDS, BEHIND))}


STORY = cut.Story(READING, FILMS, LENGTHS, CUTS, PLATES, grades={"51771": bars, "108946": lambda f, _: cut.cold(f, 1.4)}, pictures={**CARD_PICTURES, "aerial": from_above})
BEDS = {"wind": 0.022, "high wind": 0.008, "crowd": 0.012, "cheer": 0.070, "engine": 0.055, "door": 0.075, "card": 0.16, "kick": 0.30, "bell": 0.035, "keys": 0.10, "note": 0.35}     # how loud each thing round the voice is


def sound():
    mix, end = cut.Mix(READING), READING.end
    bed, put = mix.bed, mix.put
    kick, cheer = second(20.95), second(21.75)
    bed("wind", 0, end, BEDS["wind"]); bed("wind", 0, end, BEDS["high wind"], band=[700, 2200], swell_hz=0.3, seed=77)
    bed("crowd", at("it's december"), second(31.2), BEDS["crowd"]); bed("crowd", cheer, second(29.0), BEDS["cheer"], fade=(0.5, 4.5), seed=21)
    bed("engine", at("do something", 0, 0.1), second(15.2), BEDS["engine"], fade=(0.35, 1.2)); bed("engine", at("game"), at("and the league"), BEDS["engine"] * 0.8); bed("engine", second(36.9), second(38.9), BEDS["engine"] * 0.6)
    for a in (0.0, at("and he's doing")):
        put(clang(), a + 0.05, BEDS["door"])
    for a in CARD_AT:
        put(thump(), a, BEDS["card"])
    put(thump(), kick, BEDS["kick"]); put(bell(), second(32.6), BEDS["bell"])
    for i, a in enumerate((38.85, 39.02, 39.13, 39.34, 39.47, 39.66, 39.80, 39.90, 40.12)):
        put(key(i), second(a), BEDS["keys"])
    # one low held note: it opens at the order, stops at the kick, comes back for the answer
    mix.note(BEDS["note"], zip([0, at("in 1982"), at("and the league"), at("this isn't"), at("and every time"), at("it starts"), at("his name"), at("then"), at("it's the guy") - .1, at("it's the guy"), at("and he says"), at("do something") + .4, second(5.7), second(10.4), second(15), second(20.6), kick, second(27.2), second(36), second(43.5), second(45.7), second(46.8), end],
                               [.06, .12, .05, .04, .13, .03, .05, .05, .11, 0.0, 0.03, .13, .05, .10, .04, .13, 0, .03, .05, .03, 0, .08, 0]))
    return mix.master()
