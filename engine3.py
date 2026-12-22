"""Pixel football: draws a goal file at 216x384 and films it five times larger. Only the game: no titles."""
import json, math, random, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator
import figure

W, H, UP = 135, 240, 8                          # big square pixels; the score is drawn on a finer grid
HUD_UP = 5
PX = 6.0                                       # pixels per metre
PITCH, MARGIN = (68.0, 105.0), (16.0, 26.0)
LOOK = {"stripes": [(96, 158, 30), (128, 158, 22)], "stripeM": 7.0, "line": (244, 246, 236), "shadow": 0.30, "net": (240, 244, 236),
        "wall": [(150, 152, 156), (118, 120, 126), (92, 94, 100)], "boards": 15, "boardColors": [((22, 24, 58), (250, 208, 60)), ((250, 238, 206), (24, 24, 40))],
        "boardTexts": ["PIXEL GOALS", "GOAL OF THE CENTURY"],
        "people": [(116, 176, 232), (238, 240, 244), (238, 240, 244), (116, 176, 232), (208, 44, 48), (244, 198, 60), (52, 60, 120), (36, 38, 70)]}
SPACE = 2.0                                    # metres
DUSTY = ("slide", "knees", "lunge", "dive", "cutL", "cutR", "stumble")
LOOK["turf"] = [(70, 104, 22), (150, 178, 60), (112, 84, 40), (190, 204, 110)]
CAM = {"ahead": 4.5, "ease": 0.075, "top": -17.0, "at": 0.56}
FONT = {n: ImageFont.truetype(f"{f}.ttf", 8) for n, f in (("bold", "press-start-2p"), ("thin", "silkscreen"))}
rng = random.Random(1986)


def at(x, y):
    return (x + MARGIN[0]) * PX, (y + MARGIN[1]) * PX


def pitch():
    """The field as one picture: diagonal mown stripes, two greens dithered into each other, and the lines."""
    w, h = (int((a + 2 * b) * PX) for a, b in zip(PITCH, MARGIN))
    yy, xx = np.mgrid[:h, :w]
    band = np.sin((xx + yy) * np.pi / (LOOK["stripeM"] * PX))                      # +1 one stripe, -1 the next
    noise = np.random.default_rng(7).random((h, w))
    checker = ((xx + yy) % 2 == 0)
    second = np.clip(band * 1.6, -1, 1) * 0.5 + 0.5 > np.where(checker, 0.22 + noise * 0.28, 0.5 + noise * 0.42)
    a = np.where(second[..., None], LOOK["stripes"][1], LOOK["stripes"][0]).astype(np.int16)
    a += (np.random.default_rng(8).random((h, w)) < 0.10)[..., None] * -8
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d, L = ImageDraw.Draw(img), LOOK["line"]
    d.fontmode = "1"
    def box(x0, y0, x1, y1): d.rectangle([*at(x0, y0), *at(x1, y1)], outline=L)
    def ring(x, y, r, a0=0, a1=360): d.arc([*at(x - r, y - r), *at(x + r, y + r)], a0, a1, fill=L)
    def dot(x, y): x, y = at(x, y); d.point([x, y], fill=L)
    box(0, 0, *PITCH); d.line([*at(0, 52.5), *at(68, 52.5)], fill=L); ring(34, 52.5, 9.15); dot(34, 52.5)
    for s, y in ((1, 0), (-1, 105)):
        for half, deep in ((20.16, 16.5), (9.16, 5.5)):
            box(34 - half, min(y, y + s * deep), 34 + half, max(y, y + s * deep))
        ring(34, y + s * 11, 9.15, *((37, 143) if s > 0 else (217, 323))); dot(34, y + s * 11)
    for x, a0 in ((0, 0), (68, 90)): ring(x, 0, 1, a0, a0 + 90)
    return img


def surroundings(img, texts, crowd):
    """The boards and the grey wall round the pitch; returns the people behind it, back rows first."""
    d = ImageDraw.Draw(img); d.fontmode = "1"
    y, B = int(at(0, -8.0)[1]), LOOK["boards"]
    wall_y = y - B - 6
    d.rectangle([0, 0, img.width, wall_y], fill=(26, 26, 44))
    for i in range(6): d.line([0, wall_y + i, img.width, wall_y + i], fill=LOOK["wall"][0 if i < 2 else 1 if i < 5 else 2])
    for x in range(0, img.width, 3): d.line([x, wall_y + 1, x, wall_y + 4], fill=LOOK["wall"][1 if x % 6 else 0])
    x = -30; i = 0
    while x < img.width:
        s, (back, ink) = texts[i % len(texts)], LOOK["boardColors"][i % 2]
        w = int(d.textlength(s, font=FONT["thin"])) + 26
        d.rectangle([x, y - B, x + w - 2, y], fill=back); d.line([x, y - B, x + w - 2, y - B], fill=(170, 172, 178)); d.rectangle([x, y + 1, x + w - 2, y + 2], fill=(38, 74, 14))
        d.text((x + w / 2 - 1, y - B / 2 + 1), s, font=FONT["thin"], fill=ink, anchor="mm")
        x += w; i += 1
    def fan(): return rng.choice(crowd), rng.choice([(226, 168, 122), (240, 190, 150), (170, 112, 74), (110, 70, 46)]), rng.choice([(30, 22, 20), (60, 40, 28), (120, 80, 44), (20, 18, 20)]), rng.random()
    people = [(x + row % 2 * 3, wall_y - 8 - row * 7, *fan()) for row in range(14) for x in range(0, img.width, 6)]
    for side in (-1, 1):
        edge = int(at(-5.5 if side < 0 else PITCH[0] + 5.5, 0)[0])
        a, b = sorted([edge, edge + side * 6]); d.rectangle([a, y - B, b, img.height], fill=LOOK["wall"][1]); d.line([edge, y - B, edge, img.height], fill=LOOK["wall"][2])
        a, b = sorted([edge + side * 7, edge + side * 200]); d.rectangle([a, y - B, b, img.height], fill=(26, 26, 44))
        people += [(edge + side * (12 + col * 6) - 2, y - B + row * 7 + col % 2 * 3, *fan()) for col in range(10) for row in range((img.height - y) // 7)]
    return sorted(people, key=lambda p: p[1])


def paste(frame, art, x, y, dark=False):
    x, y = int(round(x)), int(round(y)); h, w = art.shape[:2]
    a, b, c, e = max(0, y), min(H, y + h), max(0, x), min(W, x + w)
    if a < b and c < e:
        part, spot = art[a - y:b - y, c - x:e - x], frame[a:b, c:e]
        m = part[..., 3] > 0
        spot[m] = (spot[m] * LOOK["shadow"]).astype(np.uint8) if dark else part[..., :3][m]


def fallen(art, ground):
    """A figure's shadow: every pixel laid down to the lower right by its height over the ground."""
    ys, xs = np.nonzero(art[..., 3]); k = np.maximum(0, ground - ys)
    sx, sy = (xs + 1 + k * 0.42).astype(int), (ground - 1 + k * 0.20).astype(int)
    out = np.zeros((int(ground * 1.4) + 4, art.shape[1] + ground, 4), np.uint8); out[np.clip(sy, 0, out.shape[0] - 1), np.clip(sx, 0, out.shape[1] - 1)] = 255
    return out


class Player:
    BLEND, POSES_A_SECOND = 0.11, 15                                       # how fast one move runs into the next; the retro frame rate

    def __init__(self, spec, kits):
        self.spec = spec
        self.colors = {k: tuple(v) for k, v in {**kits[spec["kit"]], **spec.get("look", {})}.items() if k != "outline"}
        self.colors["H"] = tuple(min(255, c + 28) for c in self.colors["h"]); self.colors["J"] = tuple(int(c * .78) for c in self.colors["j"])
        t, x, y = zip(*spec["path"])
        self.fx, self.fy = PchipInterpolator(t, x), PchipInterpolator(t, y)
        self.stride, self.heading, self.speed = rng.random(), 180.0 if spec["kit"] == "arg" else 0.0, 0.0
        self.shown, self.kept = -1, None

    def pos(self, t):
        return float(self.fx(t)), float(self.fy(t))

    def step(self, t, dt, look):
        (x0, y0), (x1, y1) = self.pos(max(0, t - 0.08)), self.pos(t + 0.08)
        vx, vy = (x1 - x0) / 0.16, (y1 - y0) / 0.16
        self.speed = math.hypot(vx, vy); self.stride += self.speed * dt / (1.7 + 0.24 * self.speed)        # longer strides when faster
        x, y = self.pos(t); act = self.act(t)
        if self.speed < 1.2 or (act and act[2] == "ready"): vx, vy = look[0] - x, look[1] - y
        want = math.degrees(math.atan2(vx, vy))
        if act and len(act) > 3:
            k = min(1, max(0, (t - act[0]) / (act[1] - act[0]))); self.heading = act[3] + (act[4] - act[3]) * k
        else: self.heading += ((want - self.heading + 180) % 360 - 180) * min(1, dt * 11)
        return x, y

    def act(self, t):
        return next((a for a in self.spec.get("acts", []) if a[0] <= t < a[1]), None)

    def moving(self):
        return figure.running(self.stride, self.speed) if self.speed > 0.7 else figure.pose("stand")

    def body(self, t):
        """The pose at t: a move from his list (arms only with "*"), or the run, blended at the joins."""
        run, out = self.moving(), None
        for a in self.spec.get("acts", []):
            k = min(1, max(0, (t - a[0] + self.BLEND / 2) / self.BLEND)) * min(1, max(0, (a[1] + self.BLEND / 2 - t) / self.BLEND))
            if k <= 0: continue
            move = figure.pose(a[2].rstrip("*"))
            if a[2].endswith("*"): move = {**run, "handL": move["handL"], "handR": move["handR"]}
            if a[2] == "ready" and self.speed > 1.2:                        # shuffling: short quick steps in the crouch
                f = math.sin(self.stride * 4 * math.pi); move = {**move, "footL": (2.2 * f, -3.4, max(0, 1.6 * f)), "footR": (-2.2 * f, 3.4, max(0, -1.6 * f))}
            if a[2] == "cheer": move = {**move, "lift": 3.2 * abs(math.sin(t * 7 + self.stride * 6))}
            out = figure.mix(out if out else run, move, k)
        return out or run

    def art(self, t, clock):
        tick = int(clock * self.POSES_A_SECOND)
        if tick != self.shown: self.shown, self.kept = tick, figure.draw(self.body(t), round(self.heading / 45) * 45, self.colors)
        return self.kept


def goal_art():
    """The goal: a roof of net leaning back, the net behind, posts and bar; and its shadow on the grass."""
    w, up, roof = int(7.32 * PX), int(2.44 * PX) + 3, 9
    art = np.zeros((up + roof + 2, w + 6, 4), np.uint8)
    yy, xx = np.mgrid[:art.shape[0], :art.shape[1]]
    inside = (xx >= 3) & (xx < w + 3) & (yy >= 1) & (yy < roof + up)
    art[inside & ((xx + yy) % 2 == 0)] = (*LOOK["net"], 255)
    art[inside & (yy >= roof + up - 6) & ~((xx % 4 == 0) & (yy % 2 == 0))] = 0                         # near the ground the net thins out
    im = Image.fromarray(art); d = ImageDraw.Draw(im); white, black = (252, 252, 252, 255), (18, 20, 22, 255)
    d.line([3, 0, w + 2, 0], fill=(200, 204, 200, 255))
    d.rectangle([1, roof - 1, w + 4, roof], fill=white); d.line([3, roof + 1, w + 2, roof + 1], fill=black)
    for x in (1, w + 3): d.rectangle([x, roof - 1, x + 1, roof + up], fill=white)
    d.line([3, roof + 1, 3, roof + up], fill=black); d.line([w + 5, roof + 1, w + 5, roof + up], fill=black)
    return np.array(im), roof + up


BALLS = [[".ww.", "wbww", "wwwb", ".bw."], [".bw.", "wwww", "bwwb", ".ww."], [".ww.", "bwwb", "wwww", ".wb."]]


def apart(spot, star):
    """A man no nearer to the star than SPACE, so a duel shows two bodies and not one heap."""
    dx, dy = spot[0] - star[0], spot[1] - star[1]; d = math.hypot(dx, dy * 0.75) or 1e-6
    if d >= SPACE: return spot
    k = (SPACE - (SPACE - d) * 0.12) / d; return star[0] + dx * k, star[1] + dy * k


def beside(ball, star, k):
    """The ball at his left foot instead of hidden behind his back when he runs up the screen."""
    ahead = star[1] - ball[1]
    if not 0 < ahead < 3.4: return ball
    want = min(ball[0], star[0] - 1.05); fade = k * min(1, ahead * 2) * min(1, (3.4 - ahead) * 2)
    return ball[0] + (want - ball[0]) * fade, ball[1]


def close_up(frame, zoom, x, y):
    """The frame filmed zoom times closer round a point (0 = its top left), at full size."""
    w, h = W / zoom, H / zoom
    x0, y0 = np.clip(x - w / 2, 0, W - w), np.clip(y - h * CAM["at"], 0, H - h)
    k = UP * zoom
    return cv2.warpAffine(frame, np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]]), (W * UP, H * UP), flags=cv2.INTER_NEAREST)


def film(path, out, stills=None):
    goal = json.load(open(path)); fps, dt = goal["fps"], 1 / goal["fps"]
    img = pitch(); people = surroundings(img, goal.get("boards", LOOK["boardTexts"]), [tuple(c) for c in goal.get("crowd", LOOK["people"])]); field = np.array(img)
    players = {n: Player(s, goal["kits"]) for n, s in goal["players"].items()}
    tb, bx, by = zip(*goal["ball"]); ball_x, ball_y = PchipInterpolator(tb, bx), PchipInterpolator(tb, by)
    net, base = goal_art(); scored, cam, rolled = goal["goalAt"], None, 0.0
    pipe = None if stills else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * UP}x{H * UP}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    kept = []
    t, zoom, clock, dust, seen = 0.0, 1.0, 0.0, [], set()
    warp = []
    while t < goal["end"]:
        slow = next((x for x in goal.get("slow", []) if x[0] <= t < x[1]), None)
        rate = 1.0 if slow is None else slow[2]; near = 1.0 if slow is None else slow[3]
        zoom += (near - zoom) * 0.11; warp.append(t); clock += dt; step = dt * rate; f = len(warp) - 1; was, t = t, t + step
        ball = float(ball_x(t)), float(ball_y(t)); high = float(np.interp(t, *zip(*goal.get("ballHeight", [[0, 0]])))); star = players[goal["follow"]].pos(t)
        if goal["dribble"][0] < t < goal["dribble"][1]: ball = beside(ball, star, min(1, (t - goal["dribble"][0]) * 3, (goal["dribble"][1] - t) * 5))
        rolled += np.hypot(ball[0] - float(ball_x(was)), ball[1] - float(ball_y(was))) if f else 0
        focus = players[goal["follow"]].pos(t) if t > goal["followAfter"] else ball
        want = np.array([focus[0], focus[1] - (CAM["ahead"] if t < goal["followAfter"] else 0)])
        cam = want if cam is None else cam + (want - cam) * CAM["ease"]
        left, top = at(*cam)
        L = int(np.clip(left - W / 2, 0, field.shape[1] - W)); T = int(np.clip(top - H * CAM["at"], at(0, CAM["top"])[1], field.shape[0] - H))
        frame = field[T:T + H, L:L + W].copy()
        joy = min(1.0, (t - scored) * 3) if t > scored else 0.25 if t > scored - 2.5 else 0.0
        for x, y, shirt, skin, hair, ph in people:
            sx, sy = int(x - L), int(y - T)
            if -6 < sx < W and -9 < sy < H:
                sy -= int(round(abs(np.sin(clock * 5.5 + ph * 6)) * 3 * joy))
                c0, c1 = max(0, sx), max(0, sx + 5)
                frame[max(0, sy + 4):max(0, sy + 9), c0:c1] = shirt
                frame[max(0, sy):max(0, sy + 2), max(0, sx + 1):max(0, sx + 4)] = hair; frame[max(0, sy + 2):max(0, sy + 4), max(0, sx + 1):max(0, sx + 4)] = skin
                if joy > 0.5 and ph > 0.45: frame[max(0, sy + 1):max(0, sy + 5), c0:max(0, sx + 1)] = skin; frame[max(0, sy + 1):max(0, sy + 5), max(0, sx + 4):c1] = skin
        gx, gy = at(34 - 3.66, 0); gx, gy = gx - L - 3, gy - T - base
        shade = np.zeros((9, net.shape[1] + 8, 4), np.uint8); yy, xx = np.mgrid[:9, :shade.shape[1]]
        shade[(xx > yy) & (xx < net.shape[1] + yy) & ((xx + yy) % 3 > 0)] = 255; paste(frame, shade, gx, gy + base - 1, dark=True)
        spots = {n: p.step(t, step, ball) for n, p in players.items()}
        if t < goal["dribble"][1]: spots = {n: apart(q, star) if n != goal["follow"] else q for n, q in spots.items()}
        arts = {n: p.art(t, clock) for n, p in players.items()}
        for n, (x, y) in spots.items():
            px, py = at(x, y); art, (ox, oy) = arts[n]
            paste(frame, fallen(art, int(oy)), px - L - ox, py - T - oy, dark=True)
            for a in players[n].spec.get("acts", []):
                if a[2].lstrip("~") in DUSTY and a[0] <= t < a[1] and (n, a[0]) not in seen:
                    seen.add((n, a[0])); dust += [[clock, px + rng.uniform(-3, 3), py + rng.uniform(-2, 2), rng.uniform(-14, 14), rng.uniform(-10, 4), rng.choice(LOOK["turf"])] for _ in range(14)]
        for born, x, y, vx, vy, color in dust:
            age = clock - born; q = int(x + vx * age - L), int(y + vy * age + 30 * age * age - T)
            if age < 0.45 and 1 < q[0] < W - 1 and 1 < q[1] < H - 1: frame[q[1], q[0]] = color; frame[q[1], q[0] - (age < .25)] = color
        bxp, byp = at(*ball); bxp, byp = bxp - L, byp - T
        face = BALLS[int(rolled / 0.45) % 3]
        art = np.array([[{"w": (250, 250, 250, 255), "b": (24, 26, 30, 255), ".": (0, 0, 0, 0)}[c] for c in r] for r in face], np.uint8)
        streak = ([] if not f else streak[-6:]) + [(bxp + L, byp + T - 2 - high * PX * 0.92, math.hypot(ball[0] - last[0], ball[1] - last[1]) / max(step, 1e-6) if f else 0)]; last = ball
        def draw_ball():
            for i, (x, y, v) in enumerate(streak[:-1]):                       # a hard shot leaves a streak
                if v > 19 and 0 < (q := int(y - T)) < H - 1 and 0 < (p := int(x - L)) < W - 1: frame[q:q + 1, p:p + 1] = (frame[q:q + 1, p:p + 1] * (1 - .12 * i) + 255 * .12 * i).astype(np.uint8)
            paste(frame, art, bxp + 1, byp - 1, dark=True)
            paste(frame, art, bxp - 2, byp - 3 - high * PX * 0.92)
        if ball[1] < 0: draw_ball()
        paste(frame, net, gx, gy)
        done = ball[1] < 0
        for n, (x, y) in sorted(spots.items(), key=lambda s: s[1][1]):
            if not done and y > ball[1]: draw_ball(); done = True
            px, py = at(x, y); a, (ox, oy) = arts[n]
            paste(frame, a, px - L - ox, py - T - oy)
        if not done: draw_ball()
        big = close_up(frame, zoom, bxp if t < goal["followAfter"] else W / 2, byp - 8 if t < goal["followAfter"] else H * CAM["at"])
        hud = Image.new("RGB", (W * UP // HUD_UP, H * UP // HUD_UP)); d = ImageDraw.Draw(hud); d.fontmode = "1"; board(d, goal, t)
        hud = cv2.resize(np.array(hud), None, fx=HUD_UP, fy=HUD_UP, interpolation=cv2.INTER_NEAREST); on = hud.any(axis=2); big[on] = hud[on]
        if stills is None: pipe.stdin.write(big.tobytes())
        elif stills and any(abs(t - x) < step / 2 + 1e-6 for x in stills): kept.append(cv2.resize(big, (432, 768), interpolation=cv2.INTER_AREA))
    if pipe: pipe.stdin.close(); pipe.wait()
    json.dump(warp, open(path.replace(".json", ".warp.json"), "w"))
    return kept


def board(d, goal, t):
    """The score, as on television: clock, teams, numbers."""
    S = goal["score"]; m, s = map(int, S["clock"].split(":")); sec = m * 60 + s + int(t)
    a, b = S["after"] if t > goal["goalAt"] + 0.6 else S["before"]
    x, y = 10, 34
    def cell(w, back, words, ink, font="thin"):
        nonlocal x
        d.polygon([(x, y), (x + w, y), (x + w - 3, y + 10), (x - 3, y + 10)], fill=back); d.text((x + w / 2 - 1, y + 6), words, font=FONT[font], fill=ink, anchor="mm"); x += w
    cell(32, (204, 34, 52), f"{sec // 60}:{sec % 60:02d}", (255, 255, 255)); cell(26, (18, 20, 46), S["home"], (255, 255, 255)); cell(30, (250, 208, 60), f"{a} - {b}", (18, 20, 46)); cell(26, (18, 20, 46), S["away"], (255, 255, 255))


if __name__ == "__main__":
    if len(sys.argv) > 3:
        ts = [round(float(x) * 30) / 30 for x in sys.argv[3].split(",")]
        fs = film(sys.argv[1], None, ts); c = 6
        rows = [np.hstack(fs[i:i + c] + [np.zeros_like(fs[0])] * (c - len(fs[i:i + c]))) for i in range(0, len(fs), c)]
        cv2.imwrite(sys.argv[2], cv2.resize(np.vstack(rows)[..., ::-1], None, fx=.75, fy=.75, interpolation=cv2.INTER_AREA))
    else: film(sys.argv[1], sys.argv[2])
