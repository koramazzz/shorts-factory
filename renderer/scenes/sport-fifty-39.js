// Overlay for "Who scored 50 goals in 39 games?" over the Blender render: the record as the
// question, an old-record card, three clue cards with a clue tracker, a 3-2-1 countdown ring on the
// spoken beats, the name reveal with the stat, and the follow card. Every text comes from topic.json
// data and appears on its spoken word; layout and timing constants live in CFG.
"use strict";
(() => {
  const CFG = {
    fade: 0.25,                                     // seconds to fade a graphic in or out
    pop: 0.35,                                      // seconds a popping graphic takes to land
    kickerY: 0.12,                                  // fractions of the frame height
    hook: { statY: 0.25, gamesY: 0.33 },
    card: { y: 0.17, width: 0.8, height: 0.2, radius: 28, labelY: 0.045, line1Y: 0.105, line2Y: 0.16 },
    tracker: { y: 0.12, gap: 64, radius: 13, ring: 4 },
    count: { seconds: 0.9 },
    countdown: { y: 0.33, radius: 150, width: 16, digit: "900 190px Inter", track: "rgba(255,255,255,0.22)" },
    question: { y: 0.15 },
    reveal: { panelY: 0.235, panelH: 0.2, nameY: 0.19, statY: 0.26, dateY: 0.31, name: "900 96px Inter" },
    follow: { statY: 0.2, lineY: 0.265, panel: 0.15, pillY: 0.7 },
  };
  let K, D;

  // ---------- timing ----------
  const at = (sc, phrase) => K.wordAt(sc, phrase) ?? 0;
  const appear = (t, t0) => K.easeOut((t - t0) / CFG.fade);
  const leave = (t, sc) => 1 - K.seg(t, sc.duration - CFG.fade, sc.duration);
  const pop = (t, t0) => 0.6 + 0.4 * K.easeBack((t - t0) / CFG.pop);

  // ---------- pieces ----------
  function panel(cx, cy, w, h, alpha) {
    const c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.fillStyle = K.color("panel");
    c.beginPath(); c.roundRect(cx - w / 2, cy - h / 2, w, h, CFG.card.radius); c.fill(); c.restore();
  }

  function card(t, sc, { label, labelAt, lines }) {
    const C = CFG.card, out = leave(t, sc), top = K.H * C.y, w = K.W * C.width, h = K.H * C.height;
    const shown = appear(t, at(sc, labelAt) - 0.1) * out;
    panel(K.W / 2, top + h / 2, w, h, shown);
    K.pill(label, K.W / 2, top + K.H * C.labelY, { alpha: shown, color: "highlight", font: "label" });
    lines.forEach((line, i) => {
      const t0 = at(sc, line.at), a = appear(t, t0 - 0.05) * out;
      let text = line.text;
      if (line.count) {
        const n = Math.round(line.count * K.easeOut((t - t0) / CFG.count.seconds));
        text = text.replace(String(line.count), String(n));
      }
      K.text(text, K.W / 2, top + K.H * (i ? C.line2Y : C.line1Y), { font: i ? "label" : "title", color: i ? "label" : "text",
        alpha: a, scale: i ? 1 : pop(t, t0) });
    });
  }

  // one dot per clue, filled once that clue has been given
  function tracker(given, alpha) {
    const T = CFG.tracker, c = K.ctx, n = D.clues.length, y = K.H * T.y;
    for (let i = 0; i < n; i++) {
      const x = K.W / 2 + (i - (n - 1) / 2) * T.gap, fill = K.clamp(given - i);
      c.save(); c.globalAlpha = alpha;
      c.lineWidth = T.ring; c.strokeStyle = K.color("text");
      c.beginPath(); c.arc(x, y, T.radius, 0, Math.PI * 2); c.stroke();
      c.globalAlpha = alpha * fill; c.fillStyle = K.color("highlight");
      c.beginPath(); c.arc(x, y, T.radius - T.ring / 2, 0, Math.PI * 2); c.fill();
      c.restore();
    }
  }

  // the countdown: a draining ring and the digit of the beat being spoken
  function countdown(t, sc) {
    const C = CFG.countdown, c = K.ctx, cx = K.W / 2, cy = K.H * C.y;
    const beats = D.ask.beats.map(b => at(sc, b)), start = beats[0], left = 1 - K.seg(t, start, sc.duration);
    const a = appear(t, start - 0.15) * leave(t, sc);
    if (a <= 0) return;
    c.save(); c.globalAlpha = a; c.lineWidth = C.width; c.lineCap = "round";
    c.strokeStyle = C.track; c.beginPath(); c.arc(cx, cy, C.radius, 0, Math.PI * 2); c.stroke();
    c.strokeStyle = K.color("highlight");
    c.beginPath(); c.arc(cx, cy, C.radius, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * left); c.stroke();
    c.restore();
    const i = beats.reduce((last, b, k) => (t >= b - 0.05 ? k : last), 0);
    const digit = D.ask.beats[i].replace(/[^0-9]/g, "");
    K.text(digit, cx, cy + 8, { font: C.digit, alpha: a, scale: pop(t, beats[i] - 0.05) });
  }

  window.SCENE_SETUP = (k, { data }) => { K = k; D = data; };

  const clueScene = index => (t, sc) => {
    const clue = D.clues[index];
    tracker(index + K.seg(t, at(sc, clue.lines[0].at) - 0.1, at(sc, clue.lines[0].at) + 0.2), appear(t, 0) * leave(t, sc));
    card(t, sc, { label: clue.label, labelAt: sc.words[0].w, lines: clue.lines });
  };

  window.SCENES = {
    // Can you name the only NHL player who scored 50 goals in 39 games, before the clock hits 0?
    hook(t, sc) {
      const H = CFG.hook, out = leave(t, sc), t50 = at(sc, "50"), t39 = at(sc, "39");
      K.pill(D.kicker, K.W / 2, K.H * CFG.kickerY, { alpha: appear(t, 0.1) * out, color: "highlight", font: "label" });
      K.text(`${D.record.goals} goals`, K.W / 2, K.H * H.statY, { font: "stat", alpha: appear(t, t50 - 0.05) * out, scale: pop(t, t50 - 0.05) });
      K.text(`in ${D.record.games} games`, K.W / 2, K.H * H.gamesY, { font: "title", color: "highlight",
        alpha: appear(t, t39 - 0.05) * out, scale: pop(t, t39 - 0.05) });
    },

    // The old record: 50 goals in 50 games, set in 1945.
    record(t, sc) {
      const O = D.oldRecord;
      card(t, sc, { label: O.label, labelAt: "record:", lines: [
        { text: `${O.goals} goals in ${O.games} games`, at: O.at[0] },
        { text: O.since, at: O.at[1] },
      ] });
    },

    clue1: clueScene(0),
    clue2: clueScene(1),
    clue3: clueScene(2),

    // Who was it? 3... 2... 1...
    ask(t, sc) {
      const out = leave(t, sc), tw = at(sc, "Who");
      tracker(D.clues.length, out);
      K.text(D.ask.question, K.W / 2, K.H * CFG.question.y + 60, { font: "title", alpha: appear(t, tw - 0.05) * out, scale: pop(t, tw - 0.05) });
      countdown(t, sc);
    },

    // Wayne Gretzky. 50 goals in 39 games, December 30, 1981.
    reveal(t, sc) {
      const R = CFG.reveal, A = D.answer, out = leave(t, sc);
      const tn = at(sc, A.at[0]), ts = at(sc, A.at[1]), td = at(sc, A.at[2]);
      panel(K.W / 2, K.H * R.panelY, K.W * CFG.card.width, K.H * R.panelH, appear(t, tn - 0.15) * out);
      K.text(A.name.toUpperCase(), K.W / 2, K.H * R.nameY, { font: R.name, color: "highlight", alpha: appear(t, tn - 0.05) * out, scale: pop(t, tn - 0.05) });
      K.text(A.stat, K.W / 2, K.H * R.statY, { font: "title", alpha: appear(t, ts - 0.05) * out });
      K.text(A.date, K.W / 2, K.H * R.dateY, { font: "label", color: "label", alpha: appear(t, td - 0.05) * out });
    },

    // 11 games faster than anyone before him. Follow for more.
    follow(t, sc) {
      const F = CFG.follow, M = D.margin, tm = at(sc, M.at[0]), tl = at(sc, M.at[1]), tf = at(sc, "Follow");
      panel(K.W / 2, K.H * (F.statY + F.lineY) / 2, K.W * CFG.card.width, K.H * F.panel, appear(t, tm - 0.15));
      K.text(M.text, K.W / 2, K.H * F.statY, { font: "stat", color: "highlight", alpha: appear(t, tm - 0.05), scale: pop(t, tm - 0.05) });
      K.text(M.line, K.W / 2, K.H * F.lineY, { font: "title", alpha: appear(t, tl - 0.05) });
      K.pill(D.follow, K.W / 2, K.H * F.pillY, { font: "label", alpha: appear(t, tf - 0.1) });
    },
  };
})();
