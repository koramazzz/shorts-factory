// Shared documentary graphics, drawn from data in topic.json (scene.graphics), so a new video
// usually needs no code: real footage underneath, these plain, shadowed graphics on top.
//
//   tag    { text }                                    small label near the top
//   title  { kicker, headline }                        opening title
//   stat   { value, from, decimals, prefix, suffix, label, count }   counting number
//   bars   { items: [{ label, value, text }], scale: "log"|"linear", highlight }
//   gauge  { max, from, to, unit, marks: [{ value, label }], move }  vertical depth/height scale
//   follow { text }                                    end card
//   headline { kicker, lines, highlight }              the first frame's big lines; highlight: index in gold
//   card   { label, lines: [{ text, word, count }] }   a panel whose lines land on their words
//   tracker { of, given }                              one dot per clue, "given" of them filled
//   countdown { beats }                                a draining ring and the beat being spoken (words)
//   reveal { name, lines: [{ text, word }] }           the answer: a big name, then its lines
//   choice { options, beats, answer, answerWord }      two options side by side; "beats" (words) count down
//                                                      above them, "answer" (index) turns that one gold
//
// Every graphic takes optional "at" and "until" (seconds within the scene). With "word" it appears as
// that spoken word starts (plus "at"), with "untilWord" it leaves as that word starts, so it lands on
// its words whatever voice reads the script. "instant": true skips its fade in, for the video's very
// first frame (the one the feeds show).
"use strict";
(() => {
  let K, D;
  const fmt = (v, decimals = 0) => v.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  const ctx = () => K.ctx;

  function visibility(g, t, scene) {
    const until = g.until ?? scene.duration, f = D.fade;
    if (t < (g.at || 0) || t > until) return 0;
    const fadeIn = g.instant ? 1 : K.easeOut((t - (g.at || 0)) / f);
    const fadeOut = until < scene.duration ? 1 - K.seg(t, until - f, until) : 1;
    return Math.min(fadeIn, fadeOut);
  }

  function panel(x, y, w, h, alpha) {
    const c = ctx();
    c.save(); c.globalAlpha = alpha; c.fillStyle = K.color("panel");
    c.beginPath(); c.roundRect(x, y, w, h, 18); c.fill(); c.restore();
  }

  // the graphic with its words turned into seconds of the scene
  function anchored(scene, g) {
    if (!g.word && !g.untilWord) return g;
    const second = phrase => {
      const t = K.wordAt(scene, phrase);
      if (t === null || t === undefined) throw new Error(`${scene.id}: no word "${phrase}" for its ${g.kind}`);
      return t;
    };
    return { ...g, at: g.word ? second(g.word) + (g.at || 0) : g.at, until: g.untilWord ? second(g.untilWord) : g.until };
  }

  const pop = (t, t0) => D.pop.from + (1 - D.pop.from) * K.easeBack((t - t0) / D.pop.seconds);
  const shown = (t, t0) => K.easeOut((t - t0) / D.fade);

  // a line that never runs off the frame: shrunk to fit, growing in as it lands
  function line(text, y, { font, color = "text", alpha = 1, scale = 1 }) {
    K.text(text, K.W / 2, y, { font, color, alpha, scale: scale * Math.min(1, (K.W * D.lineWidth) / K.measure(text, font)) });
  }

  const KINDS = {
    headline(g, t, a) {
      const H = D.headline, y = g.y ?? H.y;
      if (g.kicker) K.pill(g.kicker, K.W / 2, y - H.kickerGap, { alpha: a, color: "highlight", font: "label" });
      g.lines.forEach((text, i) => line(text, y + i * H.lineGap, { font: "headline", color: i === g.highlight ? "highlight" : "text", alpha: a }));
    },

    card(g, t, a, scene) {
      const C = D.card, top = g.y ?? C.y, w = K.W * D.lineWidth;
      panel((K.W - w) / 2, top, w, C.pad * 2 + C.labelGap + (g.lines.length - 1) * C.lineGap, a);
      K.pill(g.label, K.W / 2, top + C.pad, { alpha: a, color: "highlight", font: "label" });
      g.lines.forEach((l, i) => {
        const t0 = K.wordAt(scene, l.word) ?? 0, y = top + C.pad + C.labelGap + i * C.lineGap;
        const n = l.count && Math.round(l.count * K.easeOut((t - t0) / C.count));
        line(l.count ? l.text.replace(String(l.count), String(n)) : l.text, y,
          { font: i ? "label" : "title", color: i ? "label" : "text", alpha: a * shown(t, t0), scale: i ? 1 : pop(t, t0) });
      });
    },

    tracker(g, t, a) {
      const T = D.tracker, c = ctx();
      for (let i = 0; i < g.of; i++) {
        const x = K.W / 2 + (i - (g.of - 1) / 2) * T.gap, y = g.y ?? T.y;
        c.save(); c.globalAlpha = a; c.lineWidth = T.ring; c.strokeStyle = K.color("text"); c.fillStyle = K.color("highlight");
        c.beginPath(); c.arc(x, y, T.radius, 0, Math.PI * 2); c.stroke();
        c.beginPath(); c.arc(x, y, T.radius - T.ring / 2, 0, Math.PI * 2);
        if (i < g.given) c.fill();
        c.restore();
      }
    },

    countdown(g, t, a, scene) {
      const C = D.countdown, c = ctx(), cx = K.W / 2, cy = g.y ?? C.y;
      const beats = g.beats.map(b => K.wordAt(scene, b)), left = 1 - K.seg(t, beats[0], scene.duration);
      const ring = (color, share) => {
        c.strokeStyle = color;
        c.beginPath(); c.arc(cx, cy, C.radius, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * share); c.stroke();
      };
      const alpha = a * shown(t, beats[0] - D.fade / 2);
      c.save(); c.globalAlpha = alpha; c.lineWidth = C.width; c.lineCap = "round";
      ring(C.track, 1); ring(K.color("highlight"), left);
      c.restore();
      const i = beats.reduce((last, b, k) => (t >= b ? k : last), 0);
      K.text(g.beats[i].replace(/[^0-9]/g, ""), cx, cy + C.digitDrop, { font: "count", alpha, scale: pop(t, beats[i]) });
    },

    choice(g, t, a, scene) {
      const C = D.choice, c = ctx(), y = g.y ?? C.y, w = (K.W * D.lineWidth - C.gap) / 2;
      const answered = g.answer === undefined ? 0 : shown(t, g.answerWord ? K.wordAt(scene, g.answerWord) : g.at || 0);
      g.options.forEach((text, i) => {
        const right = i === g.answer, cx = K.W / 2 + (i ? 1 : -1) * (w + C.gap) / 2;
        const alpha = a * (right ? 1 : 1 - C.dim * answered), font = "title";
        const box = (color, k) => {
          c.save(); c.globalAlpha = alpha * k; c.fillStyle = color;
          c.beginPath(); c.roundRect(cx - w / 2, y, w, C.height, C.corner); c.fill();
          c.lineWidth = C.edge; c.strokeStyle = K.color("text"); c.stroke(); c.restore();
        };
        box(C.box, 1);
        if (right) box(K.color("highlight"), answered);
        const dark = right && answered > 0.5;
        K.text(text.toUpperCase(), cx, y + C.height / 2, { font, alpha, color: dark ? "#000000" : "text", shadow: dark ? 0 : undefined,
          scale: Math.min(1, (w - C.pad) / K.measure(text.toUpperCase(), font)) });
      });
      if (!g.beats) return;
      const beats = g.beats.map(b => K.wordAt(scene, b)), left = 1 - K.seg(t, beats[0], scene.duration), full = K.W * D.lineWidth;
      const bar = (color, share) => {
        c.save(); c.globalAlpha = a; c.fillStyle = color;
        c.beginPath(); c.roundRect((K.W - full) / 2, y + C.height + C.barGap, full * share, C.bar, C.bar / 2); c.fill(); c.restore();
      };
      bar(C.track, 1);
      if (left > 0) bar(K.color("highlight"), left);
      const i = beats.reduce((last, b, k) => (t >= b ? k : last), -1);
      if (i >= 0) K.text(g.beats[i].replace(/[^0-9]/g, ""), K.W / 2, y - C.digitUp, { font: "count", alpha: a, scale: pop(t, beats[i]) });
    },

    reveal(g, t, a, scene) {
      const R = D.reveal, y = g.y ?? R.y, w = K.W * D.lineWidth;
      panel((K.W - w) / 2, y - R.above, w, R.above + R.firstGap + (g.lines.length - 1) * R.lineGap + R.below, a);
      line(g.name.toUpperCase(), y, { font: "name", color: "highlight", alpha: a, scale: pop(t, g.at || 0) });
      g.lines.forEach((l, i) => line(l.text, y + R.firstGap + i * R.lineGap,
        { font: i ? "label" : "title", color: i ? "label" : "text", alpha: a * shown(t, K.wordAt(scene, l.word) ?? 0) }));
    },

    tag(g, t, a) { K.pill(g.text, K.W / 2, g.y ?? D.tagY, { alpha: a }); },

    title(g, t, a) {
      const y = g.y ?? D.titleY;
      if (g.kicker) K.text(g.kicker.toUpperCase(), K.W / 2, y - 56, { font: "kicker", color: "label", alpha: a });
      K.text(g.headline, K.W / 2, y + 10, { font: "title", alpha: a });
    },

    stat(g, t, a) {
      const p = K.easeOut((t - (g.at || 0)) / (g.count ?? 1.2)), y = g.y ?? D.statY;
      const v = K.lerp(g.from ?? 0, g.value, p);
      K.text(`${g.prefix || ""}${fmt(v, g.decimals || 0)}${g.suffix || ""}`, K.W / 2, y, { font: "stat", alpha: a });
      if (g.label) K.text(g.label, K.W / 2, y + D.statLabelGap, { font: "label", color: "label", alpha: a });
    },

    bars(g, t, a) {
      const B = D.bars, items = g.items, max = Math.max(...items.map(i => i.value));
      const frac = v => (g.scale === "log" ? Math.log10(v) / Math.log10(max) : v / max);
      const h = items.length * B.row + D.panelPad;
      panel(B.x - D.panelPad, B.y - D.panelPad - 30, B.width + 2 * D.panelPad, h + 30, a);
      items.forEach((item, i) => {
        const start = (g.at || 0) + i * B.stagger, grow = K.easeOut((t - start) / B.grow);
        if (t < start) return;
        const y = B.y + i * B.row, hot = i === g.highlight, w = Math.max(6, B.width * frac(item.value) * grow);
        K.text(item.label, B.x, y, { font: "small", align: "left", color: "label", alpha: a });
        const c = ctx();
        c.save(); c.globalAlpha = a; c.fillStyle = hot ? K.color("highlight") : K.color("line");
        c.beginPath(); c.roundRect(B.x, y + 26, w, B.height, B.height / 2); c.fill(); c.restore();
        const label = item.text, lw = K.measure(label, "label");
        const inside = w > lw + 40;
        K.text(label, inside ? B.x + w - 16 : B.x + w + 16, y + 26 + B.height / 2,
          { font: "label", align: inside ? "right" : "left", color: inside ? "#000000" : "text", shadow: inside ? 0 : undefined, alpha: a * grow });
      });
    },

    gauge(g, t, a) {
      const G = D.gauge, c = ctx(), yOf = v => G.top + (v / g.max) * (G.bottom - G.top);
      c.save(); c.globalAlpha = a; c.strokeStyle = K.color("line"); c.lineWidth = 3;
      c.beginPath(); c.moveTo(G.x, G.top); c.lineTo(G.x, G.bottom); c.stroke();
      for (const m of g.marks || []) {
        const y = yOf(m.value);
        c.beginPath(); c.moveTo(G.x - G.tick, y); c.lineTo(G.x, y); c.stroke();
      }
      c.restore();
      for (const m of g.marks || []) K.text(m.label, G.x - G.tick - 12, yOf(m.value), { font: "small", align: "right", color: "label", alpha: a * 0.8 });
      const p = K.ease((t - (g.at || 0)) / (g.move ?? 1.4)), v = K.lerp(g.from ?? 0, g.to, p), y = yOf(v);
      c.save(); c.globalAlpha = a; c.fillStyle = K.color("highlight");
      c.beginPath(); c.moveTo(G.x + 6, y); c.lineTo(G.x + 34, y - 16); c.lineTo(G.x + 34, y + 16); c.closePath(); c.fill(); c.restore();
      K.text(`${fmt(Math.round(v))} ${g.unit}`, G.x - G.tick - 12, y, { font: "label", align: "right", color: "highlight", alpha: a });
    },

    follow(g, t, a) { K.pill(g.text, K.W / 2, g.y ?? D.tagY, { alpha: a, font: "label" }); },
  };

  window.DOC = {
    kinds: KINDS,                     // an overlay module may add its own (scenes/story.js)
    setup(k, style) { K = k; D = style.doc; },
    scene(t, scene, T) {
      K.backdrop(T, 1 - K.brollVisible(scene, t));
      for (const g of (scene.graphics || []).map(g => anchored(scene, g))) {
        const a = visibility(g, t, scene);
        if (a > 0) KINDS[g.kind](g, t, a, scene);
      }
    },
  };
})();
