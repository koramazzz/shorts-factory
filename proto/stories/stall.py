"""stall.py: the team that wouldn't shoot, 1950: its cuts, plates and sound. Every second below is a second of the reading."""
from proto import cut
from proto.cut import A, bounce, buzzer, slap, swish, thump, tick, whistle

READING = cut.Reading([f"/home/claude/work/{v}/charon" for v in ("b2", "v5")], gaps=(0.7, 0.55), tail=3.4)     # the line that leads here, over the chapter's card, then the story
CARD = READING.opens[-1]                                  # how long the card stays
FILMS = [A / "film" / f"stall-{i}.mp4" for i in (1, 2, 3, 4)]                                                    # the last: pick-ups
LENGTHS = [
    {"holds": 3.4, "clock": 2.3, "face": 3.8, "hall": 5.1, "champions": 5.4, "giant": 3.2, "star": 3.5, "schemer": 3.5, "block": 2.0, "thinks": 5.0, "huddle": 4.4, "above": 3.9, "hip": 3.9},
    {"waits": 1.95, "one minute": 1.3, "two minutes": 1.4, "three": 1.0, "boo": 2.75, "stomp": 1.85, "yells": 2.4, "nothing": 4.55, "8-7": 3.4, "13-11": 3.0, "scores": 2.7, "last minute": 4.4, "they hold": 3.4, "nine": 1.9, "pass": 1.75, "out": 1.5},
    {"throw in": 2.4, "straight": 2.35, "hook": 3.4, "drops": 1.8, "19-18": 2.9, "silence": 2.7, "loser": 5.0, "counts": 5.2, "twenty-four": 3.6, "buzzer": 3.9, "still": 5.2},
    {"straight": 2.35, "silence": 2.7}]
said = lambda s: CARD + s
CUTS = [(0.0, "card", 0.0), *[(said(a), what, begins) for a, what, begins in (
    (-0.05, "holds", 0.0), (3.35, "clock", 0.0), (5.65, "face", 0.0), (9.45, "hall", 0.0), (14.55, "champions", 0.0), (19.9, "giant", 0.0), (23.1, "star", 0.0), (26.6, "schemer", 0.0), (30.1, "block", 0.0), (32.1, "thinks", 0.0), (37.1, "huddle", 0.0),
    (41.5, "above", 0.0), (45.4, "hip", 0.0), (49.3, "waits", 0.0), (51.7, "one minute", 0.0), (53.0, "two minutes", 0.0), (54.4, "three", 0.0), (55.4, "boo", 0.0), (58.15, "stomp", 0.0), (60.0, "yells", 0.0), (62.4, "nothing", 0.0), (66.95, "8-7", 0.0),
    (70.35, "13-11", 0.0), (73.35, "scores", 0.0), (76.05, "last minute", 0.0), (80.45, "they hold", 0.0), (83.85, "nine", 0.0), (85.75, "pass", 0.0), (87.5, "out", 0.0), (89.0, "throw in", 0.0), (91.4, "straight", 0.0), (93.75, "hook", 0.0), (97.15, "drops", 0.0),
    (98.9, "19-18", 0.0), (101.75, "silence", 0.0), (104.2, "loser", 0.0), (109.0, "clip:208442", 2.0), (112.3, "clip:104177", 4.0), (114.4, "counts", 0.0), (119.6, "clip:73144", 0.8), (124.1, "clip:43295", 3.0), (128.3, "clip:50803", 2.0), (130.1, "twenty-four", 0.0),
    (132.1, "buzzer", 0.0), (135.75, "still", 0.0))]]
PLATES = [(said(a), said(b), small, big) for a, b, small, big in (
    (10.0, 14.4, "NOVEMBER 22, 1950", "Fort Wayne at Minneapolis"), (16.4, 19.7, "AT HOME", "29 wins in a row"), (23.3, 26.5, "THE BIGGEST STAR", "George Mikan, 6 ft 10"), (27.0, 30.0, "FORT WAYNE'S COACH", "Murray Mendenhall"),
    (51.9, 53.0, "STILL WAITING", "1 minute"), (53.2, 54.4, "STILL WAITING", "2 minutes"), (54.5, 55.4, "STILL WAITING", "3 minutes"), (73.7, 76.0, "MIKAN'S FIRST HALF", "12 of 13 points"), (90.4, 92.6, "THE ROOKIE", "Larry Foust"),
    (102.0, 104.1, "THE LOWEST EVER", "37 points"), (104.7, 108.8, "THE LOSING COACH", "John Kundla"), (115.2, 119.4, "SYRACUSE'S OWNER", "Danny Biasone"), (120.2, 124.0, "SHOTS IN A GAME", "60 + 60 = 120"), (125.2, 128.2, "SECONDS IN A GAME", "2,880"), (128.6, 130.1, "DIVIDED UP", "2,880 \u00f7 120"))]
CARD_IMAGE = cut.card_image("1950", "BASKETBALL", "The team that wouldn't shoot")
GRADES = {"208442": lambda f, _: cut.cold(f, 0.85), "104177": lambda f, _: cut.warm(f, 1.15), "73144": lambda f, _: cut.warm(f, 0.95), "43295": lambda f, _: cut.warm(f, 0.85), "50803": lambda f, _: cut.warm(cut.crop(f, 1.35, 0.30, 0.55), 0.8)}
LOWER = {"holds": 95, "nothing": 85, "they hold": 60, "still": 95}
STORY = cut.Story(READING, FILMS, LENGTHS, CUTS, PLATES, grades=GRADES, lower=LOWER, pictures={"card": cut.carded(CARD_IMAGE, [(0, A / "film/stall-1.mp4", 9.5), (0.62, A / "film/stall-2.mp4", 12.65)])})
BEDS = {"air": 0.012, "hall": 0.012, "murmur": 0.022, "boo": 0.070, "cheer": 0.055, "wind": 0.018, "card": 0.16, "tick": 0.09, "stomp": 0.22, "whistle": 0.05, "ball": 0.15, "swat": 0.20, "swish": 0.09, "pencil": 0.05, "horn": 0.055, "lamp": 0.16, "note": 0.30}


def sound():
    mix = cut.Mix(READING)
    crowd = lambda a, b, gain, **over: mix.bed("crowd", said(a), said(b), BEDS[gain], **over)
    mix.bed("wind", 0, READING.end, BEDS["air"], band=[60, 240])                                             # the hall's own hum
    mix.put(thump(), 0.05, BEDS["card"])
    for a in (*(3.45 + i for i in range(3)), *(51.9, 53.2, 54.5), *(76.2 + i for i in range(5)), 84.0, 85.0, *(124.2 + 0.5 * i for i in range(8)), *(128.4 + 0.4 * i for i in range(4)), *(132.1 + 0.85 * i for i in range(3))):
        mix.put(tick(int(a) % 2), said(a), BEDS["tick"])
    crowd(0.0, 49.5, "hall", band=[200, 900]); crowd(49.5, 55.6, "murmur", swell_hz=2.2, seed=33, fade=(2.5, 0.3))
    mix.put(slap(7), said(31.08), BEDS["swat"]); mix.put(bounce(), said(31.75), 0.6 * BEDS["ball"])
    crowd(55.3, 63.0, "boo", band=[130, 520], swell_hz=1.2, seed=36, fade=(0.5, 1.6)); crowd(55.3, 104.0, "murmur", seed=37, fade=(0.5, 1.5))
    for i in range(9):
        mix.put(thump(), said(57.9 + 0.476 / 2 * 2 * i), BEDS["stomp"] * (1 - 0.05 * i))
    mix.put(whistle(), said(60.02), BEDS["whistle"])
    for a in (66.98, 70.38, 98.92):                                                                          # the board changes
        mix.put(slap(9), said(a), 0.5 * BEDS["swat"])
    mix.put(swish(), said(75.1), BEDS["swish"]); crowd(82.6, 89.0, "murmur", band=[400, 1800], swell_hz=3.5, seed=39, fade=(1.0, 0.8))
    mix.put(slap(3), said(86.2), 0.4 * BEDS["swat"]); mix.put(bounce(), said(88.05), BEDS["ball"]); mix.put(bounce(), said(88.67), 0.6 * BEDS["ball"])
    mix.put(slap(4), said(90.15), 0.4 * BEDS["swat"])
    for i in range(4):
        mix.put(bounce(), said(91.75 + 0.62 * i), 0.8 * BEDS["ball"])
    mix.put(swish(), said(98.2), 1.2 * BEDS["swish"]); mix.bed("crowd", said(97.0), said(98.1), 0.4 * BEDS["boo"], band=[300, 1500], seed=41, fade=(0.8, 0.2))
    mix.bed("wind", said(104.0), said(132.0), BEDS["wind"], fade=(1.0, 1.0), seed=44)
    for i, a in enumerate((114.9, 115.5, 116.4, 117.2, 119.9, 120.6, 121.3, 122.3, 123.0)):
        mix.put(cut.rustle(0.35, 50 + i), said(a), BEDS["pencil"])
    mix.bed("crowd", said(131.8), said(135.7), BEDS["cheer"], band=[400, 2200], fade=(1.6, 0.05), seed=45)
    mix.put(buzzer(1.0), said(134.65), BEDS["horn"])
    for i in range(6):                                                                                       # the lamps go out
        mix.put(thump(), said(136.8 + 0.42 * i), BEDS["lamp"] * 0.6)
    # the held note: under the riddle, the question, the count; gone when nothing can be called; back for the last shot and the last man
    mix.note(BEDS["note"], [(0, .10), (said(5.7), .12), (said(9.4), .05), (said(20.0), .09), (said(26.6), .04), (said(32.4), .05), (said(37.4), .13), (said(41.4), .02), (said(45.4), .06), (said(55.2), .14), (said(55.5), .0), (said(66.0), 0), (said(76.0), .05), (said(83.8), .10),
                            (said(92.0), .08), (said(96.9), .15), (said(97.2), 0), (said(104.2), .03), (said(112.3), .05), (said(124.1), .08), (said(130.0), .14), (said(130.4), .02), (said(134.6), .05), (said(135.7), .10), (READING.end - 1.0, .10), (READING.end, 0)], root=51.9)
    return mix.master()
