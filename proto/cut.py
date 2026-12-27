"""cut.py: the cutting room of the long video. A story (proto/stories/<id>.py) gives a Story its reading, its films, its list of cuts, its plates
and its sound; Story.make writes the video: footage graded cold, bloom, grain, plates, a 2.4:1 picture, and a mix that stays under the voice."""
import json
import subprocess
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

from pipeline import ambience
from pipeline.config import load_config

A, W, H, FPS, RATE = Path("/home/claude/work/lp"), 1920, 1080, 24, 48000
BAR = 108                                                 # the black bars that make the picture 2.4:1
RED, WHITE, GREY = (255, 104, 80), (240, 240, 236), (196, 202, 212)


class Reading:
    """The narration: one or more recordings, one after the other, and when each word of them is said."""
    def __init__(self, voices, gaps, tail):
        self.voices = voices
        seconds = [len(x) / rate for x, rate in (sf.read(f"{v}.wav") for v in voices)]
        self.opens = [sum(gaps[:i + 1]) + sum(seconds[:i]) for i in range(len(voices))]      # when each recording starts
        self.end = self.opens[-1] + seconds[-1] + tail
        self.words = [(w[0].strip().lower().strip(".,?!'"), w[1] + begins) for v, begins in zip(voices, self.opens) for w in json.loads(Path(f"{v}.words.json").read_text())]

    def at(self, phrase, n=0, shift=-0.12):
        """When the phrase (n-th time) starts being said, a moment early as a cut is."""
        p = phrase.lower().split()
        hits = [i for i in range(len(self.words)) if [w[0] for w in self.words[i:i + len(p)]] == p]
        return self.words[hits[n]][1] + shift


def font(size, weight):
    f = ImageFont.truetype(str(next((A / "fonts").glob("*.ttf"))), size); f.set_variation_by_axes([82, weight] if f.get_variation_axes()[0]["maximum"] <= 100 else [weight, 82]); return f


BOLD, SEMI = 800, 600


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


def cold(f, lift=1.0):
    """Footage graded to sit beside the films: most of its colour gone, a little blue."""
    g = cv2.cvtColor(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    return cv2.convertScaleAbs(cv2.multiply(cv2.addWeighted(f, 0.3, g, 0.7, 0), (0.98, 0.86, 0.76, 0)), alpha=lift)


def warm(f, lift=1.0):
    """Footage graded for a summer long ago: half its colour, browned."""
    g = cv2.cvtColor(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    return cv2.convertScaleAbs(cv2.multiply(cv2.addWeighted(f, 0.45, g, 0.55, 0), (0.66, 0.86, 1.0, 0)), alpha=lift)


def crop(f, zoom, x, y):
    """The part of a frame 1/zoom wide round (x, y), shares of the frame, at full size."""
    h, w = f.shape[:2]; cw, ch = w / zoom, h / zoom
    left, top = min(max(x * w - cw / 2, 0), w - cw), min(max(y * h - ch / 2, 0), h - ch)
    return cv2.resize(f[int(top):int(top + ch), int(left):int(left + cw)], (W, H), interpolation=cv2.INTER_CUBIC)


def push(f, zoom):
    """A still, pushed in on its middle."""
    return cv2.warpAffine(f, np.float32([[zoom, 0, W / 2 * (1 - zoom)], [0, zoom, H / 2 * (1 - zoom)]]), (W, H), flags=cv2.INTER_LINEAR)


def card_image(year, sport, what):
    im = Image.new("RGB", (W, H), (11, 14, 20)); d = ImageDraw.Draw(im)
    for text, size, bold, y, colour in ((" ".join(sport), 34, True, 318, RED), (year, 330, True, 520, WHITE), (what, 62, False, 748, GREY)):
        d.text((W / 2, y), text, font=font(size, BOLD if bold else SEMI), fill=colour, anchor="mm")
    return np.asarray(im)[..., ::-1].copy()


@lru_cache
def film(path):
    """A film or a clip that a picture reads from, opened once."""
    return Source(path)


BEHIND = 0.42                                             # how bright the film behind a card is


def carded(image, behind):
    """A picture for a Story: a card over films that go on behind it, dimmed. behind: (from which share of the card, film, from which second of it)."""
    def picture(_, s, seconds):
        begins, path, start = [b for b in behind if b[0] * seconds <= s][-1]
        dim = cv2.convertScaleAbs(cold(film(path).at(start + s - begins * seconds)), alpha=BEHIND)
        return push(cv2.max(cv2.resize(dim, (W, H)), image), 1.0 + 0.035 * s / seconds)
    return picture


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
    fs, fb = font(30, BOLD), font(76, BOLD)
    im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im)
    d.text((132, 748), " ".join(small), font=fs, fill=RED); d.text((128, 784), big, font=fb, fill=WHITE)
    d.rectangle((104, 752, 110, 868), fill=(214, 60, 44, 255))
    a = np.asarray(im); shade = cv2.GaussianBlur(cv2.dilate(a[..., 3], np.ones((25, 25), np.uint8)), (0, 0), 28)
    return a[..., 2::-1].copy(), a[..., 3], cv2.convertScaleAbs(shade, alpha=0.8)


# a close, heavy voice: chest and presence up, mud down, two stages of compression, a little warmth
VOICE_CHAIN = ("highpass=f=65,equalizer=f=120:t=q:w=0.9:g=5,equalizer=f=380:t=q:w=1.1:g=-3.5,equalizer=f=2900:t=q:w=1.0:g=3.5,equalizer=f=7500:t=h:w=4000:g=1.5,"
               "acompressor=threshold=-24dB:ratio=4:attack=4:release=90:makeup=6dB,asoftclip=type=tanh:threshold=0.9,acompressor=threshold=-14dB:ratio=3:attack=2:release=60:makeup=2dB,"
               "deesser=i=0.35,volume=9dB,alimiter=limit=0.82:attack=3:release=50:level=false")
DUCK_DB = 7.0                                             # how much lower everything else is while he speaks


def spoken(voice):
    """A recording through the voice chain, at the mix's rate."""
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


def slap(seed=5):
    """A ball into a leather mitt."""
    t = np.arange(int(0.35 * RATE)) / RATE
    return 0.7 * np.sin(2 * np.pi * (150 * t - 90 * t ** 2)) * np.exp(-t / 0.035) + ambience.band_noise(len(t), RATE, 700, 5200, seed) * np.exp(-t / 0.018)


def tick(seed=1):
    """One tick of a wall clock."""
    t = np.arange(int(0.08 * RATE)) / RATE
    return ambience.band_noise(len(t), RATE, 1800, 7000, seed) * np.exp(-t / 0.004) + 0.5 * np.sin(2 * np.pi * 1250 * t) * np.exp(-t / 0.012)


def rustle(seconds, seed=2):
    """A sheet of paper, taken and turned."""
    n = int(seconds * RATE); grain = np.random.default_rng(seed).random(int(seconds * 38) + 2) ** 3
    return ambience.band_noise(n, RATE, 1500, 9000, seed) * np.interp(np.arange(n) / RATE * 38, np.arange(len(grain)), grain) * np.sin(np.pi * np.arange(n) / n)


def cicadas(seconds, seed=8):
    """A hot afternoon."""
    n = int(seconds * RATE); t = np.arange(n) / RATE
    return ambience.band_noise(n, RATE, 4300, 6200, seed) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t)) * ambience.drift(n, RATE, 0.35, 0.8, seed)


def whistle():
    """A referee's whistle, one hard blow."""
    t = np.arange(int(0.55 * RATE)) / RATE
    return np.sin(2 * np.pi * 2650 * t + 9 * np.sin(2 * np.pi * 38 * t)) * np.clip(np.minimum(t / 0.012, (0.55 - t) / 0.06), 0, 1) + 0.25 * ambience.band_noise(len(t), RATE, 2200, 6000, 3) * np.clip((0.55 - t) / 0.1, 0, 1)


def buzzer(seconds=1.0):
    """The horn at the end of the clock."""
    t = np.arange(int(seconds * RATE)) / RATE
    return np.tanh(1.6 * sum(np.sin(2 * np.pi * f * t) for f in (196, 247, 294, 392))) * np.clip(np.minimum(t / 0.01, (seconds - t) / 0.08), 0, 1)


def bounce():
    """A basketball on a wooden floor."""
    t = np.arange(int(0.4 * RATE)) / RATE
    return np.sin(2 * np.pi * (112 * t - 50 * t ** 2)) * np.exp(-t / 0.055) + 0.35 * np.sin(2 * np.pi * 870 * t) * np.exp(-t / 0.018) + 0.25 * ambience.band_noise(len(t), RATE, 500, 3500, 6) * np.exp(-t / 0.01)


def swish():
    """A ball through a net."""
    n = int(0.42 * RATE); t = np.arange(n) / RATE
    return ambience.band_noise(n, RATE, 1800, 8000, 12) * np.sin(np.pi * np.clip(t / 0.42, 0, 1)) ** 1.5


class Mix:
    """The sound of a story: beds and single sounds laid at their seconds, one low held note, and the voice over them."""
    def __init__(self, reading):
        self.reading, self.n, self.cfg = reading, int(reading.end * RATE), load_config()["ambience"]
        self.rest, self.voice = np.zeros(self.n), np.zeros(self.n)
        for voice, begins in zip(reading.voices, reading.opens):
            v = spoken(voice); i = int(begins * RATE); self.voice[i:i + len(v)] += v[:self.n - i]

    def put(self, x, a, gain):
        j = int(a * RATE); self.rest[j:j + len(x)] += (x * gain)[:self.n - j]

    def bed(self, kind, a, b, gain, fade=(0.35, 0.35), **over):
        x = ambience.KINDS[kind](int((b - a) * RATE), RATE, {**self.cfg[kind], **over}); f, g = (int(q * RATE) for q in fade)
        x[:f] *= np.linspace(0, 1, f); x[-g:] *= np.linspace(1, 0, g); self.put(x, a, gain)

    def note(self, gain, swell, root=55.0):
        """swell: (second, how loud) points of the held note."""
        t = np.arange(self.n) / RATE
        tones = sum(a * np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * 0.07 * t + f)) for a, f in ((1, root), (.6, 1.498 * root), (.35, 2.005 * root), (.2, 2.993 * root)))
        self.rest += gain * np.interp(t, *(np.array(q, float) for q in zip(*swell))) * tones

    def master(self):
        t = np.arange(self.n) / RATE; steps = np.arange(0, self.n, 480)
        talk = np.interp(t, steps / RATE, np.sqrt(np.convolve((self.voice ** 2)[::480], np.ones(35) / 35, "same")))
        rest, on = self.rest * 10 ** (-DUCK_DB / 20 * np.clip(talk / 0.05, 0, 1)), self.voice != 0
        print("voice over the rest, dB:", round(20 * np.log10(self.voice[on].std() / rest[on].std()), 1), flush=True)
        return np.clip(self.voice + rest, -0.98, 0.98)


class Story:
    """reading; films: their files (mp4, or a folder of stills); lengths: per film, its shots and their seconds (a later film's shot replaces an earlier one's);
    cuts: (from, what, from which second of it), what being a shot's name, "clip:<file>" or one of `pictures`; plates: (from, to, small line, big line);
    grades: how to treat a clip that is not just `grade`d; pictures: name -> f(name's argument, second, seconds), for a cut called "name" or "name:argument";
    lower: shots whose picture is let down by so many pixels (at most BAR), so that the upper bar does not cut a head off."""
    def __init__(self, reading, films, lengths, cuts, plates, grade=cold, grades=None, pictures=None, lower=None):
        self.reading, self.films, self.lengths, self.cuts = reading, films, lengths, cuts
        self.shots = {k: (film, sum(list(q.values())[:i]), q[k]) for film, q in enumerate(lengths) for i, k in enumerate(q)}
        self.plates = [(a, b, *plate_image(s, t)) for a, b, s, t in plates]
        self.grade, self.grades, self.pictures, self.lower, self.sources = grade, grades or {}, pictures or {}, lower or {}, {}

    def source(self, path):
        if path not in self.sources: self.sources[path] = Source(path)
        return self.sources[path]

    def picture(self, kind, s, seconds):
        name, _, what = kind.partition(":")
        if name == "clip":
            return self.grades.get(what, lambda f, _: self.grade(f))(self.source(A / "a" / f"{what}.mp4").at(s), s)
        if name in self.pictures:
            return self.pictures[name](what, s, seconds)
        film, start, length = self.shots[kind]
        if self.films[film].is_dir():
            return cv2.resize(cv2.imread(str(sorted(self.films[film].glob("*.png"))[list(self.lengths[film]).index(kind)])), (W, H))
        f = self.source(self.films[film]).at(start + min(s, length - 0.05) + 0.5 / FPS); down = self.lower.get(kind, 0)
        return np.roll(f, down, axis=0) if down else f       # what wraps round is behind the bar

    def finish(self, f, t, k):
        f = cv2.multiply(bloom(f), vignette, scale=1 / 255)
        for a, b, rgb, alpha, shade in self.plates:
            if a <= t < b:
                o = min(1, (t - a) / 0.5, (b - t) / 0.3); m = cv2.merge([cv2.convertScaleAbs(alpha, alpha=o)] * 3)
                f = cv2.multiply(f, 255 - cv2.merge([cv2.convertScaleAbs(shade, alpha=o)] * 3), scale=1 / 255)
                f = cv2.add(cv2.multiply(f, 255 - m, scale=1 / 255), cv2.multiply(rgb, m, scale=1 / 255))
        f = cv2.addWeighted(f, 1.0, cv2.merge([grains[k % 6]] * 3), 0.55, -0.55 * 128)
        f[:BAR] = 0; f[-BAR:] = 0
        fade = min(1, max(0, self.reading.end - 0.5 - t) / 0.5)      # no fade in: the first frame is already the picture
        return cv2.convertScaleAbs(f, alpha=fade) if fade < 1 else f

    def frame(self, k):
        t = k / FPS; i = max(j for j, c in enumerate(self.cuts) if c[0] <= t); a, kind, start = self.cuts[i]
        b = self.cuts[i + 1][0] if i + 1 < len(self.cuts) else self.reading.end
        return self.finish(self.picture(kind, start + t - a, b - a), t, k)

    def make(self, sound, out, only=None):
        """Write the video; with only (seconds): just those frames, as /tmp/e<second>.jpg."""
        print("length", round(self.reading.end, 1), [(round(a, 1), k) for a, k, _ in self.cuts], flush=True)
        if only:
            for t in only: cv2.imwrite(f"/tmp/e{t:05.1f}.jpg", self.frame(int(t * FPS)))
            return
        wav = Path(out).with_suffix(".wav"); sf.write(wav, sound, RATE)
        enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "medium",
                                "-crf", "20", "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p", "-af", "alimiter=limit=0.84:level=false", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
        for k in range(int(self.reading.end * FPS)):
            enc.stdin.write(self.frame(k).tobytes())
        enc.stdin.close(); enc.wait()
