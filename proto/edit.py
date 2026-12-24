"""edit.py <cold open,voice 1,voice 2> <film 1,film 2,pick-ups (mp4 or a folder of stills)> <out.mp4> [seconds,...]: the prisoner's story cut to its reading: the film's shots, real footage,
the stadium from above, plates, bloom, grain, real snow in front, and the sound of the place."""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R)]
from pipeline import ambience, audio
from pipeline.config import load_config

VOICES, FILMS, OUT = sys.argv[1].split(","), [Path(p) for p in sys.argv[2].split(",")], sys.argv[3]      # a voice is <folder>/<name>, without its ending
A, W, H, FPS, RATE = Path("/home/claude/work/lp"), 1920, 1080, 24, 48000
LENGTHS = [   # the shots of the films and how long they are; a pick-up takes the place of the shot it is named after
    {"silhouette": 3.5, "driver": 3.4, "reveal": 2.4, "line": 4.9, "posts": 3.2, "foot": 2.4, "cold": 2.9, "run": 3.5, "looking": 2.1, "run to us": 3.7, "him": 2.7, "order": 1.6, "says": 2.2, "hears": 2.1, "go": 2.6},
    {"along": 3.5, "eyes": 3.3, "turn": 3.8, "patch": 4.4, "scream": 3.3, "ready": 1.3, "kick": 1.9, "flight": 1.9, "joy": 3.8, "furious": 4.0, "rule": 1.9, "asked": 3.0, "answer": 5.6},
    {"lights": 1.6, "brush": 1.7, "grin": 2.4, "hero": 3.4, "ball": 3.3, "him": 2.7, "says": 2.2, "hears": 2.1, "eyes": 3.3, "flight": 2.3, "furious": 4.0, "answer": 5.6}]
SHOTS = {k: (film, sum(list(q.values())[:i]), q[k]) for film, q in enumerate(LENGTHS) for i, k in enumerate(q)}      # shot -> film, start, length
GAPS, TAIL = (0.25, 0.5, 1.7), 2.3                         # silence before each part of the reading, and after it
readings = [sf.read(f"{v}.wav") for v in VOICES]
SECONDS = [len(x) / rate for x, rate in readings]
OPENS = [sum(GAPS[:i + 1]) + sum(SECONDS[:i]) for i in range(len(VOICES))]      # when each part of the reading starts
END = OPENS[-1] + SECONDS[-1] + TAIL
words = [(w[0].strip().lower().strip(".,?!'"), w[1] + begins, w[2] + begins) for v, begins in zip(VOICES, OPENS) for w in json.loads(Path(f"{v}.words.json").read_text())]


def said(phrase, n=0):
    """When the phrase (n-th time) starts being said."""
    p = phrase.lower().split()
    hits = [i for i in range(len(words)) if [w[0] for w in words[i:i + len(p)]] == p]
    return words[hits[n]][1]


at = lambda phrase, n=0, shift=-0.12: said(phrase, n) + shift
second = lambda s: OPENS[-1] + s                         # a second of the story's second half, whose film runs on the reading's clock
CARDS = [("1932", "HOCKEY", "87 times in one night"), ("1950", "BASKETBALL", "The team that wouldn't shoot"), ("1951", "BASEBALL", "The 3-foot-7 batter"),
         ("1978", "FOOTBALL", "The fumble that wasn't"), ("1982", "FOOTBALL", "The tractor"), ("2008", "HOCKEY", "The man who turned around")]
CARD_AT = [float(x) for x in np.linspace(at("this is six"), at("and every time"), len(CARDS), endpoint=False)]
CUTS = [   # when it starts, what it is, from which second of it
    (0.0, "clip:51771", 5.0), (at("an nfl"), "lights", 0.0), (at("game", 0, 0.1), "brush", 0.0), (at("and break", 0, 0.38), "grin", 0.0), (at("in 1982", 0, -0.4), "hero", 0.0), (at("and the league"), "clip:272756", 1.5),
    (at("this isn't"), "ball", 0.0), *[(t, f"card:{i}", 0.0) for i, t in enumerate(CARD_AT)], (at("and every time"), "clip:131993", 2.0), (at("write a"), "clip:1334", 3.0), (at("it starts"), "silhouette", 0.0),
    (at("his name"), "driver", 0.0), (at("and he's doing"), "clip:20837", 0.5),
    (at("and today"), "clip:345020", 0.5), (at("drive"), "reveal", 0.0), (at("it's december"), "aerial", 0.0), (at("it has been"), "line", 0.0), (at("two field"), "posts", 0.0), (at("there's ice"), "foot", 0.0), (at("these guys"), "cold", 0.0), (at("then"), "clip:90453", 3.0), (at("the new england coach"), "run", 0.0),
    (at("he's looking"), "looking", 0.0), (at("it's not"), "run to us", 0.0), (at("it's the guy"), "him", 0.0), (at("and he says"), "order", 0.0), (at("get on"), "says", 0.0), (at("and do"), "hears", 0.0), (at("do something", 0, 0.45), "go", 0.0),
    *[(second(a), k, 0.0) for a, k in ((0.0, "along"), (3.5, "eyes"), (6.8, "turn"), (10.6, "patch"), (15.0, "scream"), (18.3, "ready"), (19.6, "kick"), (21.5, "flight"), (23.8, "joy"), (27.2, "furious"))],
    (second(31.2), "clip:145399", 7.6), (second(33.1), "clip:108946", 6.0), (second(36.9), "rule", 0.0), (second(38.8), "clip:1335", 3.0), (second(40.4), "asked", 0.0), (second(43.4), "answer", 0.0)]
PLATES = [   # from, to, small line, big line
    (at("mark henderson"), at("and he's doing"), "THE MAN ON THE TRACTOR", "Mark Henderson, 24"), (at("15 years"), at("and today"), "SERVING", "15 years for burglary"),
    (at("december"), at("it has been"), "DECEMBER 12, 1982", "New England vs Miami"), (at("under five"), at("he's looking"), "UNDER 5 MINUTES LEFT", "0 – 0"),
    (second(24.0), second(27.1), "THE ONLY POINTS OF THE GAME", "3 – 0"), (second(28.2), second(31.1), "MIAMI'S COACH", "Don Shula"), (second(33.3), second(36.8), "THE COMMISSIONER", "Pete Rozelle")]
def font(size, weight):
    f = ImageFont.truetype(str(next((A / "fonts").glob("*.ttf"))), size); f.set_variation_by_axes([82, weight] if f.get_variation_axes()[0]["maximum"] <= 100 else [weight, 82]); return f


FONT = lambda size, bold: font(size, 800 if bold else 600)


class Source:
    """Frames of a clip by second, read forward."""
    def __init__(self, path):
        self.cap, self.fps, self.pos, self.last = cv2.VideoCapture(str(path)), 0, -1, None
        self.fps = self.cap.get(cv2.CAP_PROP_FPS); self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))

    def at(self, s):
        want = min(int(s * self.fps), self.n - 1)
        if want < self.pos or want > self.pos + 40:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, want); self.pos = want - 1
        while self.pos < want:
            ok, f = self.cap.read(); self.pos += 1
            if ok: self.last = f
        return self.last


LIFT = {"clip:108946": 1.4}                               # dark footage, made brighter
sources = {}
def source(name):
    if name not in sources: sources[name] = Source(FILMS[name] if isinstance(name, int) else A / "a" / f"{name}.mp4")
    return sources[name]


aerial = cv2.imread(str(A / "a/stadium.png"))
aerial = cv2.resize(aerial, None, fx=3.2, fy=3.2, interpolation=cv2.INTER_LANCZOS4)


def picture(kind, s, seconds):
    if kind == "aerial":                                  # a slow push over the real stadium, cold and dark
        k = s / seconds; z = 1.0 + 0.22 * k; h, w = aerial.shape[:2]
        cw, ch = int(w * 0.86 / z), int(w * 0.86 / z * 9 / 16); x, y = (w - cw) // 2 - 40, (h - ch) // 2 + int(30 * k)
        f = cv2.resize(aerial[y:y + ch, x:x + cw], (W, H), interpolation=cv2.INTER_LINEAR)
        g = cv2.cvtColor(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
        f = cv2.addWeighted(f, 0.35, g, 0.65, 0)
        return cv2.convertScaleAbs(cv2.multiply(f, (0.80, 0.68, 0.58, 0)), alpha=0.95, beta=-12)
    if kind.startswith("clip:"):
        f = source(kind[5:]).at(s)
        if kind == "clip:51771":                          # close on the bars, so they fill the picture; closer still the second time
            z = 0.50 if s < 8.6 else 0.36; h, w = f.shape[:2]; cw, ch = int(w * z), int(h * z); k = int(w * 0.004 * (s - 5))
            x, y = int(w * 0.50 - cw / 2) + k, int(h * 0.60 - ch / 2)
            f = cv2.convertScaleAbs(cv2.resize(f[y:y + ch, x:x + cw], (W, H), interpolation=cv2.INTER_CUBIC), alpha=2.0)
        else:
            g = cv2.cvtColor(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
            f = cv2.multiply(cv2.addWeighted(f, 0.3, g, 0.7, 0), (0.98, 0.86, 0.76, 0))
            f = cv2.convertScaleAbs(f, alpha=LIFT.get(kind, 1.0))
        return f
    if kind.startswith("card:"):                          # one of the six, a slow push
        z = 1.0 + 0.035 * s / seconds
        return cv2.warpAffine(cards[int(kind[5:])], np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR)
    film, start, length = SHOTS[kind]
    if FILMS[film].is_dir():
        return cv2.resize(cv2.imread(str(sorted(FILMS[film].glob("*.png"))[list(LENGTHS[film]).index(kind)])), (W, H))
    return source(film).at(start + min(s, length - 0.05) + 0.5 / FPS)


def card_image(year, sport, what):
    im = Image.new("RGB", (W, H), (11, 14, 20)); d = ImageDraw.Draw(im)
    for text, size, bold, y, colour in ((" ".join(sport), 34, True, 318, (255, 104, 80)), (year, 330, True, 520, (240, 240, 236)), (what, 62, False, 748, (196, 202, 212))):
        d.text((W / 2, y), text, font=FONT(size, bold), fill=colour, anchor="mm")
    return np.asarray(im)[..., ::-1].copy()


cards = [card_image(*c) for c in CARDS]


def bloom(f):
    small = cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    bright = cv2.subtract(small, (195, 195, 195, 0))
    glow = cv2.resize(cv2.GaussianBlur(bright, (0, 0), 22), (W, H))
    return cv2.addWeighted(f, 1.0, glow, 0.9, 0)


yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
vignette = (255 * (1 - 0.42 * np.clip(np.hypot((xx - W / 2) / (W * 0.62), (yy - H / 2) / (H * 0.72)) - 0.35, 0, 1) ** 1.4)).astype(np.uint8)
vignette = cv2.merge([vignette] * 3)
rng = np.random.default_rng(3)
grains = [cv2.GaussianBlur(rng.normal(128, 15, (H, W)).astype(np.float32), (0, 0), 0.8).clip(0, 255).astype(np.uint8) for _ in range(6)]


def plate_image(small, big):
    fs, fb = FONT(30, True), FONT(76, True)
    im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im)
    d.text((132, 748), " ".join(small), font=fs, fill=(255, 104, 80, 255)); d.text((128, 784), big, font=fb, fill=(240, 240, 236, 255))
    d.rectangle((104, 752, 110, 868), fill=(214, 60, 44, 255))
    a = np.asarray(im); shade = cv2.GaussianBlur(cv2.dilate(a[..., 3], np.ones((25, 25), np.uint8)), (0, 0), 28)
    return a[..., 2::-1].copy(), a[..., 3], cv2.convertScaleAbs(shade, alpha=0.8)


plates = [(a, b, *plate_image(s, t)) for a, b, s, t in PLATES]


def finish(f, t, k):
    f = cv2.multiply(bloom(f), vignette, scale=1 / 255)
    for a, b, rgb, alpha, shade in plates:
        if a <= t < b:
            o = min(1, (t - a) / 0.5, (b - t) / 0.3); m = cv2.merge([cv2.convertScaleAbs(alpha, alpha=o)] * 3)
            f = cv2.multiply(f, 255 - cv2.merge([cv2.convertScaleAbs(shade, alpha=o)] * 3), scale=1 / 255)
            f = cv2.add(cv2.multiply(f, 255 - m, scale=1 / 255), cv2.multiply(rgb, m, scale=1 / 255))
    f = cv2.addWeighted(f, 1.0, cv2.merge([grains[k % 6]] * 3), 0.55, -0.55 * 128)
    bar = 108; f[:bar] = 0; f[-bar:] = 0                  # a 2.4:1 picture
    fade = min(1, max(0, END - 0.5 - t) / 0.5)         # no fade in: the first frame is already the picture
    return cv2.convertScaleAbs(f, alpha=fade) if fade < 1 else f


# a close, heavy voice: chest and presence up, mud down, two stages of compression, a little warmth
VOICE_CHAIN = ("highpass=f=65,equalizer=f=120:t=q:w=0.9:g=5,equalizer=f=380:t=q:w=1.1:g=-3.5,equalizer=f=2900:t=q:w=1.0:g=3.5,equalizer=f=7500:t=h:w=4000:g=1.5,"
               "acompressor=threshold=-24dB:ratio=4:attack=4:release=90:makeup=6dB,asoftclip=type=tanh:threshold=0.9,acompressor=threshold=-14dB:ratio=3:attack=2:release=60:makeup=2dB,"
               "deesser=i=0.35,volume=9dB,alimiter=limit=0.82:attack=3:release=50:level=false")
BEDS = {"wind": 0.022, "high wind": 0.008, "crowd": 0.012, "cheer": 0.070, "engine": 0.055, "door": 0.075, "card": 0.16, "kick": 0.30, "bell": 0.035, "keys": 0.10, "note": 0.35}     # how loud each thing round the voice is
DUCK_DB = 7.0                                             # and how much lower still while he speaks


def spoken(voice):
    """A reading through the voice chain, at the mix's rate."""
    to = A / "voice-chain.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{voice}.wav", "-af", f"aresample={RATE}," + VOICE_CHAIN, "-ac", "1", str(to)], check=True)
    return sf.read(to)[0]


def clang():
    """A cell door shutting."""
    t = np.arange(int(2.2 * RATE)) / RATE
    ring = sum(a * np.sin(2 * np.pi * f * t + p) * np.exp(-t / d) for a, f, p, d in ((1, 58, 0, .12), (.5, 143, 1, .5), (.35, 311, 2, .7), (.22, 527, 0, .6), (.14, 918, 1, .4), (.08, 1467, 2, .3)))
    return ring + 0.5 * ambience.band_noise(len(t), RATE, 300, 3000, 9) * np.exp(-t / 0.02)


def thump():
    """A boot through a football."""
    t = np.arange(int(0.5 * RATE)) / RATE
    return np.sin(2 * np.pi * (95 * t - 60 * t ** 2)) * np.exp(-t / 0.07) + 0.5 * ambience.band_noise(len(t), RATE, 400, 4000, 5) * np.exp(-t / 0.012)


def bell():
    """An old telephone ringing once."""
    t = np.arange(int(1.5 * RATE)) / RATE
    beats = (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 20 * t))) * np.clip(np.minimum(t / 0.02, np.exp(-np.maximum(t - 0.9, 0) / 0.16)), 0, 1)
    return beats * sum(a * np.sin(2 * np.pi * f * t) for a, f in ((1, 1050), (.8, 1320), (.3, 2640), (.2, 3170)))


def key(seed):
    """One strike of a typewriter."""
    t = np.arange(int(0.12 * RATE)) / RATE
    return ambience.band_noise(len(t), RATE, 900, 6500, seed) * np.exp(-t / 0.010) + 0.4 * np.sin(2 * np.pi * 210 * t) * np.exp(-t / 0.02)


def sound():
    n = int(END * RATE); cfg = load_config()["ambience"]; out, said_ = np.zeros(n), np.zeros(n)
    for voice, begins in zip(VOICES, OPENS):
        v = spoken(voice); i = int(begins * RATE); said_[i:i + len(v)] += v[:n - i]

    def put(x, a, gain):
        j = int(a * RATE); out[j:j + len(x)] += (x * gain)[:n - j]

    def bed(kind, a, b, gain, fade=(0.35, 0.35), **over):
        x = ambience.KINDS[kind](int((b - a) * RATE), RATE, {**cfg[kind], **over}); f, g = (int(q * RATE) for q in fade)
        x[:f] *= np.linspace(0, 1, f); x[-g:] *= np.linspace(1, 0, g); put(x, a, gain)

    kick, cheer = second(20.95), second(21.75)
    bed("wind", 0, END, BEDS["wind"]); bed("wind", 0, END, BEDS["high wind"], band=[700, 2200], swell_hz=0.3, seed=77)
    bed("crowd", at("it's december"), second(31.2), BEDS["crowd"]); bed("crowd", cheer, second(29.0), BEDS["cheer"], fade=(0.5, 4.5), seed=21)
    bed("engine", at("do something", 0, 0.1), second(15.2), BEDS["engine"], fade=(0.35, 1.2)); bed("engine", at("game"), at("and the league"), BEDS["engine"] * 0.8); bed("engine", second(36.9), second(38.9), BEDS["engine"] * 0.6)
    for a in (0.0, at("and he's doing")):
        put(clang(), a + 0.05, BEDS["door"])
    for a in CARD_AT:
        put(thump(), a, BEDS["card"])
    put(thump(), kick, BEDS["kick"]); put(bell(), second(32.6), BEDS["bell"])
    for i, a in enumerate((38.85, 39.02, 39.13, 39.34, 39.47, 39.66, 39.80, 39.90, 40.12)):
        put(key(i), second(a), BEDS["keys"])
    t = np.arange(n) / RATE                                                        # one low held note: it opens at the order, stops at the kick, comes back for the answer
    swell = np.interp(t, [0, at("in 1982"), at("and the league"), at("this isn't"), at("and every time"), at("it starts"), at("his name"), at("then"), at("it's the guy") - .1, at("it's the guy"), at("and he says"), at("do something") + .4, second(5.7), second(10.4), second(15), second(20.6), kick, second(27.2), second(36), second(43.5), second(45.7), second(46.8), END],
                         [.06, .12, .05, .04, .13, .03, .05, .05, .11, 0.0, 0.03, .13, .05, .10, .04, .13, 0, .03, .05, .03, 0, .08, 0])
    out += BEDS["note"] * swell * sum(a * np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * 0.07 * t + f)) for a, f in ((1, 55), (.6, 82.4), (.35, 110.3), (.2, 164.6)))
    talk = np.interp(t, np.arange(0, n, 480) / RATE, np.sqrt(np.convolve((said_ ** 2)[::480][:len(np.arange(0, n, 480))], np.ones(35) / 35, "same")))
    out *= 10 ** (-DUCK_DB / 20 * np.clip(talk / 0.05, 0, 1))
    print("voice over the rest, dB:", round(20 * np.log10(said_[said_ != 0].std() / out[said_ != 0].std()), 1), flush=True)
    return np.clip(said_ + out, -0.98, 0.98)


wav = A / "mix.wav"; sf.write(wav, sound(), RATE)
enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "medium",
                        "-crf", "20", "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p", "-af", "alimiter=limit=0.84:level=false", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
print("length", round(END, 1), [(round(a, 1), k) for a, k, _ in CUTS], flush=True)
only = [float(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else None
for k in range(int(END * FPS)) if only is None else [int(x * FPS) for x in only]:
    t = k / FPS; i = max(j for j, c in enumerate(CUTS) if c[0] <= t); a, kind, start = CUTS[i]; b = CUTS[i + 1][0] if i + 1 < len(CUTS) else END
    f = finish(picture(kind, start + t - a, b - a), t, k)
    if only: cv2.imwrite(f"/tmp/e{t:05.1f}.jpg", f)
    enc.stdin.write(f.tobytes())
enc.stdin.close(); enc.wait()
