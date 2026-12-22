"""Narration fidelity: did the voice say the scene's script, no more and no less?

The speech engines can add or drop words (Chatterbox once read "Watch the pitch. It breaks late." as
"Watch the pitch, and it breaks late."). The recogniser that times the words (align.py) hears every
clip anyway; compare() matches what it heard with the script and tells recogniser noise from a real
change to the speech:

- Both sides become tokens: lower case, no punctuation, hyphenated words split, symbols read as
  words (config symbols: "50%" is "50 percent"), and every number, in digits or in words, its value:
  "24" and "twenty-four", "1883" and "eighteen eighty-three", "2" and "second" match.
- A heard word the script does not have is extra speech only when its span holds voiced audio
  (min_word_seconds); without, the recogniser made it up (noise). So is a symbol the recogniser
  adds to a number ("$10 billion" for "10 billion"): it has no audio of its own.
- A script word that was not heard was missed by the recogniser (unheard) when voiced audio between
  its heard neighbours leaves room for it; with no room, the voice dropped it (missing).
- A heard word spelled close to a script word (similar_ratio: "brakes" for "breaks", "there" for
  "their") counts as that word, and so does a contraction heard in full ("it is" for "it's").
- Script words heard as other words ("stirrup" as "steer up", "folded" as "fold it") are misheard:
  the recogniser's error while they are few (min_match_ratio). Extra speech is only what is heard
  between script words heard as written. A number heard as another number is never let through: the
  channel lives on its numbers. Sound tags the recogniser writes ("[MUSIC]") are not words.

verdict() says what fails a take: extra or missing words beyond the few function words allowed, a
wrong number, or too few script words heard (min_match_ratio).
"""
import re
from dataclasses import dataclass, field
from decimal import Decimal
from difflib import SequenceMatcher

import numpy as np

from .align import normalize

UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine".split())}
TEENS = {w: i + 10 for i, w in enumerate(
    "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: (i + 2) * 10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
HUNDRED = {"hundred": 100}
SCALES = {"thousand": 10 ** 3, "million": 10 ** 6, "billion": 10 ** 9, "trillion": 10 ** 12}
VALUES = {**UNITS, **TEENS, **TENS, **HUNDRED, **SCALES}
KINDS = {word: kind for kind, table in (("unit", UNITS), ("teen", TEENS), ("tens", TENS), ("hundred", HUNDRED),
                                        ("scale", SCALES)) for word in table}
IRREGULAR_ORDINALS = {"first": "one", "second": "two", "third": "three", "fifth": "five", "eighth": "eight",
                      "ninth": "nine", "twelfth": "twelve"}
POINT = "point"
NUMBER_MARK = "#"
DIGITS = re.compile(r"\d[\d,]*(\.\d+)?")
ORDINAL_DIGITS = re.compile(r"(\d[\d,]*)(st|nd|rd|th)")
SPLITS = re.compile("[-\u2010-\u2015/]+")              # hyphens, dashes and slashes join words
TAG_OPEN, TAG_CLOSE = ("[", "("), ("]", ")")              # the recogniser's sound tags: "[MUSIC]", "(buzzer buzzes)"


@dataclass
class Token:
    key: str
    text: str
    t0: float = 0.0
    t1: float = 0.0
    symbol: bool = False       # a symbol's word ("$10" -> "dollars"): the number's audio, not its own


@dataclass
class Comparison:
    words: int                                     # script tokens
    matched: int = 0
    extra: list = field(default_factory=list)      # heard, not in the script, with voiced audio
    noise: list = field(default_factory=list)      # heard, not in the script, without voiced audio
    missing: list = field(default_factory=list)    # script words with no room in the audio
    unheard: list = field(default_factory=list)    # script words the recogniser missed
    misheard: list = field(default_factory=list)   # (script word, heard word)
    numbers: list = field(default_factory=list)    # (script number, the other number heard for it)

    @property
    def ratio(self) -> float:
        return self.matched / self.words if self.words else 1.0

    def summary(self) -> str:
        parts = [f"heard {self.matched}/{self.words} words"]
        for name in ("extra", "missing", "unheard", "noise"):
            if getattr(self, name):
                parts.append(f"{name}: {' '.join(getattr(self, name))}")
        if self.misheard:
            parts.append("misheard: " + ", ".join(f"{a}->{b}" for a, b in self.misheard))
        return "; ".join(parts)


# ---- tokens ----

def _ordinal_base(word: str) -> tuple:
    """(cardinal word, True) for an ordinal number word ("twentieth" -> "twenty"), else (word, False)."""
    if word in IRREGULAR_ORDINALS:
        return IRREGULAR_ORDINALS[word], True
    for suffix, base in (("ieth", "y"), ("th", "")):
        stem = word[: -len(suffix)] + base
        if word.endswith(suffix) and _kind(stem):
            return stem, True
    return word, False


def _kind(word: str):
    return KINDS.get(word)


def _pieces(word: str, symbols: dict) -> list:
    """A raw word as pieces: ("digits", Decimal), ("word", normalised) or ("symbol", its word)."""
    out = []
    for part in SPLITS.split(word):
        spoken = [name for sym, name in symbols.items() if sym in part]
        for sym in symbols:
            part = part.replace(sym, "")
        core = re.sub(r"^[^\w]+|[^\w]+$", "", part.lower())
        ordinal = ORDINAL_DIGITS.fullmatch(core)
        if DIGITS.fullmatch(core) or ordinal:
            out.append(("digits", Decimal((ordinal.group(1) if ordinal else core).replace(",", ""))))
        elif normalize(core):
            out.append(("word", normalize(core)))
        out.extend(("symbol", normalize(name)) for name in spoken)
    return out


class _Number:
    """One number read from consecutive pieces: digits ("2.5"), words ("twenty-four"), both ("2.5
    million"), with decimals ("three point five")."""

    FOLLOWS = {"unit": (None, "tens", "hundred", "scale"), "teen": (None, "hundred", "scale"),
               "tens": (None, "hundred", "scale"), "hundred": (None, "unit", "teen", "tens", "digits"),
               "scale": (None, "unit", "teen", "tens", "hundred", "digits", "decimal")}

    def __init__(self):
        self.total, self.group, self.last, self.scale = Decimal(0), Decimal(0), None, None
        self.places, self.words_only, self.first, self.end = 0, True, None, None

    def accepts(self, kind: str, value) -> bool:
        if kind == "digits":
            return self.last is None
        if kind == "point":
            return self.last != "decimal"
        if kind == "unit" and self.last == "decimal":
            return True
        if kind == "scale" and self.scale is not None and value >= self.scale:
            return False
        return self.last in self.FOLLOWS[kind]

    def add(self, kind: str, value, index: int) -> None:
        if kind == "point" or (kind == "unit" and self.last == "decimal"):
            self.places += kind == "unit"
            self.group += Decimal(value or 0).scaleb(-self.places)
            kind = "decimal"
        elif kind == "digits":
            self.group, self.words_only = value, False
        elif kind == "hundred":
            self.group = (self.group or 1) * value
        elif kind == "scale":
            self.total += (self.group or 1) * value
            self.group, self.scale = Decimal(0), value
        else:
            self.group += value
        self.last = kind
        self.first = index if self.first is None else self.first
        self.end = index + 1

    @property
    def value(self) -> Decimal:
        return self.total + self.group


def _numbers(pieces: list) -> list:
    """The pieces as (key, first piece, end piece); a number's key is NUMBER_MARK and its value. A
    symbol's word follows the whole number ("$1 billion" is "1 billion dollars")."""
    items, number, symbols = [], _Number(), []

    def flush():
        nonlocal number
        if number.first is not None:
            items.append(number)
        items.extend(symbols)
        number = _Number()
        symbols.clear()

    for i, (kind, value) in enumerate(pieces):
        if kind == "symbol":
            symbols.append((value, i, i + 1))
            continue
        step, ordinal = ("digits", value), False
        if kind == "word":
            base, ordinal = _ordinal_base(value)
            step = (_kind(base), VALUES[base]) if _kind(base) else None
            if value == POINT and i + 1 < len(pieces) and _kind(pieces[i + 1][1]) == "unit":
                step = ("point", None)
        if step is None:
            flush()
            items.append((value, i, i + 1))
            continue
        if not number.accepts(*step):
            flush()
        number.add(*step, i)
        if ordinal:
            flush()
    flush()
    return _years(items)


def _years(items: list) -> list:
    """Two-digit pairs read as a year ("eighteen eighty-three") as one number; then every number as
    its key."""
    out, i = [], 0
    while i < len(items):
        a = items[i]
        b = items[i + 1] if i + 1 < len(items) else None
        if _pair_digits(a) and _pair_digits(b) and a.end == b.first:
            out.append((_key(a.value * 100 + b.value), a.first, b.end))
            i += 2
            continue
        out.append((_key(a.value), a.first, a.end) if isinstance(a, _Number) else a)
        i += 1
    return out


def _pair_digits(item) -> bool:
    return isinstance(item, _Number) and item.words_only and item.value == int(item.value) and 10 <= item.value <= 99


def _key(value: Decimal) -> str:
    return f"{NUMBER_MARK}{value.normalize():f}"


def tokens(words: list, symbols: dict, times: list = None) -> list:
    """words: raw words (script or heard); times: their (t0, t1), when heard."""
    pieces, owner = [], []
    for w, word in enumerate(words):
        for piece in _pieces(word, symbols):
            pieces.append(piece)
            owner.append(w)
    out = []
    for key, first, end in _numbers(pieces):
        a, b = owner[first], owner[end - 1]
        text = " ".join(words[a: b + 1]).strip()
        t0, t1 = (times[a][0], times[b][1]) if times else (0.0, 0.0)
        out.append(Token(key, text, float(t0), float(t1), pieces[first][0] == "symbol"))
    return out


# ---- comparison ----

def _similar(a: str, b: str, ratio: float) -> bool:
    return a.isalpha() and b.isalpha() and SequenceMatcher(None, a, b).ratio() >= ratio


def _pair_close(a: list, b: list, ratio: float) -> tuple:
    """(matched, script tokens left, heard tokens left) of a replaced stretch: each script word takes
    the next heard word spelled close to it ("brakes" for "breaks"), in order."""
    taken_a, taken_b, j = set(), set(), 0
    for i, x in enumerate(a):
        k = next((k for k in range(j, len(b)) if _similar(x.key, b[k].key, ratio)), None)
        if k is not None:
            taken_a.add(i)
            taken_b.add(k)
            j = k + 1
    return (len(taken_a), [x for i, x in enumerate(a) if i not in taken_a],
            [y for k, y in enumerate(b) if k not in taken_b])


def _same_words(a: list, b: list, ratio: float) -> bool:
    """A replaced stretch that still says the script: one word written as two or the other way round
    ("baseball" / "base ball", "it's" / "it is")."""
    ja, jb = "".join(t.key for t in a), "".join(t.key for t in b)
    return ja == jb or (sorted((len(a), len(b))) == [1, 2] and _similar(ja, jb, ratio))


def _without_sound_tags(heard: list) -> list:
    out, inside = [], False
    for h in heard:
        word = h[0].strip()
        if inside or word.startswith(TAG_OPEN):
            inside = not word.endswith(TAG_CLOSE)
        else:
            out.append(h)
    return out


def compare(text: str, heard: list, duration: float, voiced, cfg: dict) -> Comparison:
    """text: the script the voice read; heard: [(word, t0, t1)] from the recogniser (clip seconds);
    duration: the clip's seconds; voiced(t0, t1): seconds of voiced audio in that span;
    cfg: config voice.fidelity."""
    script = tokens(text.split(), cfg["symbols"])
    heard = _without_sound_tags(heard)
    heard_tokens = tokens([h[0] for h in heard], cfg["symbols"], [(h[1], h[2]) for h in heard])
    result = Comparison(len(script))
    least = cfg["min_word_seconds"]

    def dropped(run: list, j: int):
        left = heard_tokens[j - 1].t1 if j > 0 else 0.0
        right = heard_tokens[j].t0 if j < len(heard_tokens) else duration
        room = voiced(left, right) >= least * len(run)
        (result.unheard if room else result.missing).extend(t.text for t in run)

    def inserted(run: list):
        for t in run:
            spoken = not t.symbol and voiced(t.t0, t.t1) >= least
            (result.extra if spoken else result.noise).append(t.text)

    matcher = SequenceMatcher(None, [t.key for t in script], [t.key for t in heard_tokens], autojunk=False)
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        a, b = script[i1:i2], heard_tokens[j1:j2]
        if op == "equal" or (op == "replace" and _same_words(a, b, cfg["similar_ratio"])):
            result.matched += len(a)
            continue
        if op == "insert":
            inserted(b)
            continue
        close, left_a, left_b = _pair_close(a, b, cfg["similar_ratio"])
        result.matched += close
        if left_b:
            result.misheard.append((" ".join(t.text for t in a), " ".join(t.text for t in b)))
            said = [[t.text for t in side if t.key.startswith(NUMBER_MARK)] for side in (a, b)]
            if all(said):
                result.numbers.append(tuple(" ".join(side) for side in said))
        elif left_a:
            dropped(left_a, j2)
    return result


def verdict(c: Comparison, cfg: dict) -> list:
    """Why the take fails, or [] when it says the script. cfg: config voice.fidelity."""
    function_words = set(cfg["function_words"])
    reasons = []
    for name, words, allowed in (("extra", c.extra, cfg["max_extra_function_words"]),
                                 ("missing", c.missing, cfg["max_missing_function_words"])):
        tolerated = all(normalize(w) in function_words for w in words) and len(words) <= allowed
        if words and not tolerated:
            reasons.append(f"{name} words: {' '.join(words)}")
    if c.numbers:
        reasons.append("wrong numbers: " + ", ".join(f"{b} for {a}" for a, b in c.numbers))
    if c.ratio < cfg["min_match_ratio"]:
        reasons.append(f"only {c.matched}/{c.words} script words heard (needs {cfg['min_match_ratio']:.0%})")
    return reasons


def score(c: Comparison, cfg: dict) -> tuple:
    """Orders takes: passing first, then fewer extra or missing words, then more words heard."""
    return not verdict(c, cfg), -(len(c.extra) + len(c.missing) + len(c.numbers)), c.ratio


def judge(forms: list, heard: list, audio: np.ndarray, rate: int, cfg: dict) -> Comparison:
    """How a clip compares with the closest of its script's forms (as written, as respelled for the
    voice); heard: what the recogniser heard in it."""
    voiced = Loudness(audio, rate, cfg)
    return max((compare(form, heard, len(audio) / rate, voiced, cfg) for form in dict.fromkeys(forms)),
               key=lambda c: score(c, cfg))


# ---- audio ----

class Loudness:
    """Callable (t0, t1) -> seconds of voiced audio in that span of a clip: frames
    (frame_seconds long) whose level is within speech_db of the clip's loudest frame."""

    def __init__(self, audio: np.ndarray, rate: int, cfg: dict):
        self.frame = cfg["frame_seconds"]
        n = max(1, int(rate * self.frame))
        frames = len(audio) // n
        rms = np.sqrt(np.mean(np.square(audio[: frames * n].reshape(frames, n), dtype=np.float64), axis=1))
        peak = rms.max(initial=0.0)
        self.loud = rms >= peak * 10 ** (cfg["speech_db"] / 20) if peak > 0 else np.zeros(frames, dtype=bool)

    def __call__(self, t0: float, t1: float) -> float:
        i, j = max(0, int(t0 / self.frame)), max(0, int(np.ceil(t1 / self.frame)))
        return float(self.loud[i:j].sum()) * self.frame
