"""eddie.py: the 3-foot-7 batter, 1951: its cuts, plates and sound. Every second below is a second of the reading."""
from proto import cut
from proto.cut import A, cicadas, key, rustle, slap, thump, tick

READING = cut.Reading([f"/home/claude/work/{v}/charon" for v in ("b1", "v4")], gaps=(0.7, 0.55), tail=3.0)     # the line that leads here, over the chapter's card, then the story
CARD = READING.opens[-1]                                  # how long the card stays
FILMS = [A / "film" / f"eddie-{i}.mp4" for i in (1, 2, 3)]
LENGTHS = [
    {"cake": 3.3, "inside": 4.4, "pop": 2.4, "tall": 5.1, "loser": 2.7, "empty": 2.6, "owner": 4.1, "zone": 6.6, "small": 4.4},
    {"pull": 3.5, "walkout": 3.2, "number": 3.4, "shouts": 2.6, "paper": 5.4, "reads": 1.7, "points": 1.7, "order": 3.6, "roof": 4.4, "crouch": 4.6, "ball": 2.1, "knees": 2.2, "laugh": 2.0},
    {"ball 1": 1.4, "ball 2": 1.4, "ball 3": 1.6, "ball 4": 1.4, "base": 1.5, "bows": 3.2, "feet": 2.8, "alone": 4.4, "one": 4.9, "pitcher": 3.8}]
said = lambda s: CARD + s
CUTS = [(0.0, "card", 0.0), *[(said(a), what, begins) for a, what, begins in (
    (-0.05, "cake", 0.0), (3.25, "inside", 0.0), (7.6, "pop", 0.0), (10.0, "tall", 0.0), (15.1, "clip:171435", 2.0), (17.55, "loser", 0.0), (20.25, "empty", 0.0), (22.85, "owner", 0.0), (26.95, "clip:207982", 3.6),
    (28.5, "zone", 0.0), (35.1, "small", 0.0), (39.4, "clip:349087", 2.0), (44.0, "clip:37006", 6.5), (47.4, "pull", 0.0), (50.9, "walkout", 0.0), (54.1, "number", 0.0), (57.5, "shouts", 0.0), (60.1, "paper", 0.0), (65.5, "reads", 0.0),
    (67.1, "points", 0.0), (68.8, "order", 0.0), (72.4, "roof", 0.0), (76.8, "crouch", 0.0), (81.4, "ball", 0.0), (83.5, "knees", 0.0), (85.7, "laugh", 0.0), (87.7, "ball 1", 0.0), (89.1, "ball 2", 0.0), (90.5, "ball 3", 0.0), (92.0, "ball 4", 0.0),
    (93.3, "base", 0.0), (94.75, "bows", 0.0), (97.95, "feet", 0.0), (100.75, "alone", 0.0), (105.15, "clip:198890", 4.6), (109.8, "one", 0.0), (114.7, "clip:110151", 2.0), (117.5, "clip:28236", 1.0), (122.3, "clip:136460", 6.5), (125.2, "pitcher", 0.0))]]
PLATES = [(said(a), said(b), small, big) for a, b, small, big in (
    (7.9, 11.6, "THE MAN IN THE CAKE", "Eddie Gaedel, 26"), (12.1, 15.0, "HIS HEIGHT", "3 ft 7 in"), (23.4, 26.8, "THE OWNER", "Bill Veeck"), (30.4, 34.2, "THE STRIKE ZONE", "Armpits to knees"),
    (47.7, 50.8, "AUGUST 19, 1951", "Bottom of the 1st"), (79.0, 81.3, "HIS STRIKE ZONE", "1.5 inches"), (81.6, 83.4, "THE BALL", "2.9 inches"),
    (88.0, 89.1, "BALLS", "1"), (89.4, 90.5, "BALLS", "2"), (90.9, 92.0, "BALLS", "3"), (92.3, 93.3, "BALLS", "4"), (98.3, 100.7, "ON THEIR FEET", "18,369 people"), (125.5, 130.0, "THE PITCHER", "Bob Cain"))]
CARD_IMAGE = cut.card_image("1951", "BASEBALL", "The 3-foot-7 batter")
GRADES = {   # the office and the old things are browned like the summer; the ten years later are cold
    "171435": lambda f, s: cut.warm(cut.crop(f, 1.45 + 0.03 * s, 0.44, 0.52), 1.25), "207982": lambda f, _: cut.warm(f, 1.35), "349087": lambda f, _: cut.warm(cut.crop(f, 1.3, 0.55, 0.62), 0.8), "37006": lambda f, _: cut.warm(f, 0.95),
    "198890": lambda f, s: cut.warm(cut.crop(f, 1.6 + 0.02 * s, 0.42, 0.68), 0.8), "110151": lambda f, _: cut.cold(f, 0.7), "28236": lambda f, _: cut.cold(f, 0.85), "136460": lambda f, s: cut.cold(cut.crop(f, 1.5, 0.5, 0.5), 0.95)}
LOWER = {"knees": 105, "number": 60}
STORY = cut.Story(READING, FILMS, LENGTHS, CUTS, PLATES, grades=GRADES, lower=LOWER, pictures={"card": cut.carded(CARD_IMAGE, [(0, A / "film/eddie-2.mp4", 25.1), (0.7, A / "film/eddie-1.mp4", 24.6)])})
BEDS = {"air": 0.012, "crowd": 0.014, "murmur": 0.022, "cheer": 0.060, "wind": 0.024, "cicadas": 0.006, "radio": 0.010, "rain": 0.012, "card": 0.16, "burst": 0.16, "keys": 0.08, "tick": 0.10, "paper": 0.09, "mitt": 0.26, "stamp": 0.20, "note": 0.30}
MITT = {"ball 1": 0.75, "ball 2": 0.85, "ball 3": 0.80, "ball 4": 0.70}      # the second of its shot each pitch is caught (the film's CFG)
SPREAD = 0.05                                             # how much later the leather is heard than the ball is seen to stop


def sound():
    mix = cut.Mix(READING); starts = {what: a for a, what, _ in CUTS}
    crowd = lambda a, b, gain, **over: mix.bed("crowd", said(a), said(b), BEDS[gain], **over)
    mix.bed("wind", 0, READING.end, BEDS["air"])
    mix.put(thump(), 0.05, BEDS["card"])
    crowd(0.0, 3.3, "crowd"); crowd(3.3, 7.7, "crowd", band=[120, 420]); crowd(7.7, 15.2, "murmur")          # muffled, inside the cake
    mix.put(slap(11), said(7.85), BEDS["burst"]); mix.bed("cheer", said(7.9), said(11.5), BEDS["cheer"], fade=(0.2, 2.0), seed=21)
    mix.bed("crowd", said(15.1), said(17.55), BEDS["radio"], band=[900, 3200], swell_hz=9.0, seed=5)
    mix.bed("wind", said(17.5), said(22.9), BEDS["wind"])
    mix.put(cicadas(5.4), said(17.5), BEDS["cicadas"]); mix.put(cicadas(11.0), said(28.4), BEDS["cicadas"])
    crowd(28.5, 39.4, "crowd")
    for i, a in enumerate((39.75, 39.93, 40.04, 40.27, 40.41, 40.60, 40.74, 40.98, 41.10, 41.33)):
        mix.put(key(i), said(a), BEDS["keys"])
    for i in range(4):
        mix.put(tick(i % 2), said(44.2 + 0.85 * i), BEDS["tick"])
    crowd(47.4, 51.0, "crowd"); crowd(50.6, 68.9, "murmur", swell_hz=2.6, seed=33); mix.put(rustle(1.3), said(61.6), BEDS["paper"]); mix.put(rustle(1.0, 4), said(65.5), BEDS["paper"])
    crowd(68.8, 87.7, "crowd", band=[250, 900]); crowd(85.6, 93.4, "murmur", swell_hz=3.0, seed=35)
    for i, (shot, caught) in enumerate(MITT.items()):
        mix.put(slap(i), starts[shot] + caught + SPREAD, BEDS["mitt"])
    mix.bed("cheer", starts["ball 4"] + MITT["ball 4"] + 0.15, said(98.0), BEDS["cheer"], fade=(0.1, 1.0), fall=6.0, seed=22)
    mix.bed("cheer", said(97.7), said(103.0), 1.7 * BEDS["cheer"], fade=(0.4, 2.6), fall=9.0, seed=23)
    mix.put(thump(), said(102.55), BEDS["stamp"])
    for i, a in enumerate((103.55, 103.71, 103.86, 104.08, 104.21, 104.42)):
        mix.put(key(i + 20), said(a), BEDS["keys"])
    crowd(109.7, 114.8, "crowd", fade=(0.8, 1.6)); mix.bed("wind", said(114.5), READING.end, BEDS["wind"], fade=(0.8, 1.5), seed=44)
    mix.bed("crowd", said(117.4), said(122.4), BEDS["rain"], fade=(0.5, 0.6), band=[1800, 9000], swell_hz=0.8, swell=0.2, seed=9)
    # the held note: under the riddle, the rule, the order; gone for the four balls; low and long for the funeral
    mix.note(BEDS["note"], [(0, .10), (said(3.3), .06), (said(7.5), .13), (said(7.8), 0), (said(23), .02), (said(28.5), .10), (said(35.3), .12), (said(39.4), .05), (said(47.4), .03), (said(57), .09), (said(57.6), 0), (said(66), .08), (said(68.9), .07), (said(72.5), .13),
                            (said(77), .08), (said(81.4), .13), (said(83.5), 0), (said(98), 0), (said(101), .06), (said(109.8), .04), (said(114.7), .07), (said(121), .10), (said(125.1), .12), (said(127), .10), (READING.end, 0)])
    return mix.master()
