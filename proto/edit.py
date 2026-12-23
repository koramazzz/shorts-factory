"""edit.py <voice> <film.mp4 | stills dir> <out.mp4>: the prisoner's story cut to a reading of it: the film's shots, real footage,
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

VOICE, FILM, OUT = sys.argv[1], Path(sys.argv[2]), sys.argv[3]      # voice: the folder with the reading and its name, <folder>/<name>
A, W, H, FPS, RATE = Path("/home/claude/work/lp"), 1920, 1080, 24, 48000
LENGTHS = {"silhouette": 3.5, "driver": 3.4, "reveal": 2.4, "line": 4.9, "posts": 3.2, "foot": 2.4, "cold": 2.9, "run": 3.5, "looking": 2.1, "run to us": 3.7, "him": 2.7, "order": 1.6, "says": 2.2, "hears": 2.1, "go": 5.0}
STARTS = {k: sum(list(LENGTHS.values())[:i]) for i, k in enumerate(LENGTHS)}
words = [(w[0].strip().lower().strip(".,?!'"), w[1], w[2]) for w in json.loads(Path(f"{VOICE}.words.json").read_text())]


def said(phrase, n=0):
    """When the phrase (n-th time) starts being said."""
    p = phrase.lower().split()
    hits = [i for i in range(len(words)) if [w[0] for w in words[i:i + len(p)]] == p]
    return words[hits[n]][1]


voice, vr = sf.read(f"{VOICE}.wav"); LEAD, TAIL = 0.6, 4.2
END = LEAD + len(voice) / vr + TAIL
at = lambda phrase, n=0, shift=-0.12: LEAD + said(phrase, n) + shift
CUTS = [   # when it starts, what it is, from which second of it
    (0.0, "silhouette", 0.0), (at("woke up"), "clip:51771", 5.0), (at("his name"), "driver", 0.0), (at("and he's doing"), "clip:51771", 8.6),
    (at("and today"), "clip:345020", 0.5), (at("drive"), "reveal", 0.0), (at("it's december"), "aerial", 0.0), (at("it has been"), "line", 0.0), (at("two field"), "posts", 0.0), (at("there's ice"), "foot", 0.0), (at("these guys"), "cold", 0.0), (at("then"), "clip:90453", 3.0), (at("the new england coach"), "run", 0.0),
    (at("he's looking"), "looking", 0.0), (at("it's not"), "run to us", 0.0), (at("it's the guy"), "him", 0.0), (at("and he says"), "order", 0.0), (at("get on"), "says", 0.0), (at("and do"), "hears", 0.0), (at("do something", 0, 0.45), "go", 0.0)]
PLATES = [   # from, to, small line, big line
    (at("mark henderson"), at("and he's doing"), "THE MAN ON THE TRACTOR", "Mark Henderson, 24"), (at("15 years"), at("and today"), "SERVING", "15 years for burglary"),
    (at("december"), at("it has been"), "DECEMBER 12, 1982", "New England vs Miami"), (at("under"), at("the new england coach"), "UNDER 5 MINUTES LEFT", "0 – 0")]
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


sources = {}
def source(name):
    if name not in sources: sources[name] = Source(FILM if name == "film" else A / "a" / f"{name}.mp4")
    return sources[name]


still_dir = FILM.is_dir()
stills = sorted(FILM.glob("*.png")) if still_dir else []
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
        return f
    if still_dir:
        return cv2.resize(cv2.imread(str(stills[list(LENGTHS).index(kind) % len(stills)])), (W, H))
    return source("film").at(STARTS[kind] + min(s, LENGTHS[kind] - 0.05) + 0.5 / FPS)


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
    fade = min(1, t / 0.8, max(0, END - 0.5 - t) / 0.5)
    return cv2.convertScaleAbs(f, alpha=fade) if fade < 1 else f


# a close, heavy voice: chest and presence up, mud down, two stages of compression, a little warmth
VOICE_CHAIN = ("highpass=f=65,equalizer=f=120:t=q:w=0.9:g=5,equalizer=f=380:t=q:w=1.1:g=-3.5,equalizer=f=2900:t=q:w=1.0:g=3.5,equalizer=f=7500:t=h:w=4000:g=1.5,"
               "acompressor=threshold=-24dB:ratio=4:attack=4:release=90:makeup=6dB,asoftclip=type=tanh:threshold=0.9,acompressor=threshold=-14dB:ratio=3:attack=2:release=60:makeup=2dB,"
               "deesser=i=0.35,volume=9dB,alimiter=limit=0.82:attack=3:release=50:level=false")
BEDS = {"wind": 0.022, "high wind": 0.008, "crowd": 0.012, "engine": 0.055, "door": 0.075, "note": 0.35}     # how loud each thing round the voice is
DUCK_DB = 7.0                                             # and how much lower still while he speaks


def spoken():
    """The reading through the voice chain, at the mix's rate."""
    to = A / "voice-chain.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{VOICE}.wav", "-af", f"aresample={RATE}," + VOICE_CHAIN, "-ac", "1", str(to)], check=True)
    return sf.read(to)[0]


def sound():
    n = int(END * RATE); cfg = load_config()["ambience"]; out = np.zeros(n)
    v = spoken(); i = int(LEAD * RATE); said_ = np.zeros(n); said_[i:i + len(v)] = v[:n - i]
    def bed(kind, a, b, gain, **over):
        m = int((b - a) * RATE); x = ambience.KINDS[kind](m, RATE, {**cfg[kind], **over}); f = int(0.35 * RATE)
        x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f); j = int(a * RATE); out[j:j + m] += (x * gain)[:n - j]
    dark = at("woke up"), at("his name")
    bed("wind", 0, END, BEDS["wind"]); bed("wind", 0, END, BEDS["high wind"], band=[700, 2200], swell_hz=0.3, seed=77); bed("crowd", at("it's december"), END, BEDS["crowd"])
    bed("engine", at("do something", 0, 0.1), END, BEDS["engine"])
    for k in (dark[0] + 0.05, at("and he's doing") + 0.05):                       # a cell door shutting
        t = np.arange(int(2.2 * RATE)) / RATE
        clang = sum(a * np.sin(2 * np.pi * f * t + p) * np.exp(-t / d) for a, f, p, d in ((1, 58, 0, .12), (.5, 143, 1, .5), (.35, 311, 2, .7), (.22, 527, 0, .6), (.14, 918, 1, .4), (.08, 1467, 2, .3)))
        clang += 0.5 * ambience.band_noise(len(t), RATE, 300, 3000, 9) * np.exp(-t / 0.02); j = int(k * RATE); out[j:j + len(t)] += clang * BEDS["door"]
    t = np.arange(n) / RATE                                                        # one low held note that opens at the end
    swell = np.interp(t, [0, 3, at("then"), at("it's the guy") - .1, at("it's the guy"), at("and he says"), at("do something") + .4, END], [0, .05, .05, .11, 0.0, 0.03, .13, 0])
    out += BEDS["note"] * swell * sum(a * np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * 0.07 * t + f)) for a, f in ((1, 55), (.6, 82.4), (.35, 110.3), (.2, 164.6)))
    talk = np.interp(t, np.arange(0, n, 480) / RATE, np.sqrt(np.convolve((said_ ** 2)[::480][:len(np.arange(0, n, 480))], np.ones(35) / 35, "same")))
    out *= 10 ** (-DUCK_DB / 20 * np.clip(talk / 0.05, 0, 1))
    print("voice over the rest, dB:", round(20 * np.log10(said_[said_ != 0].std() / out[said_ != 0].std()), 1), flush=True)
    return np.clip(said_ + out, -0.98, 0.98)


wav = A / f"mix-{Path(VOICE).name}.wav"; sf.write(wav, sound(), RATE)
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
