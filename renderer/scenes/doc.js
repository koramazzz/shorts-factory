// Shared documentary graphics, drawn from data in topic.json (scene.graphics), so a new video
// usually needs no code: real footage underneath, these plain, shadowed graphics on top.
//
//   tag    { text }                                    small label near the top
//   title  { kicker, headline }                        opening title
//   stat   { value, from, decimals, prefix, suffix, label, count }   counting number
//   bars   { items: [{ label, value, text }], scale: "log"|"linear", highlight }
//   gauge  { max, from, to, unit, marks: [{ value, label }], move }  vertical depth/height scale
//   follow { text }                                    end card
//
// Every graphic takes optional "at" and "until" (seconds within the scene).
"use strict";
(() => {
  let K, D;
  const fmt = (v, decimals = 0) => v.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  const ctx = () => K.ctx;

  function visibility(g, t, scene) {
    const until = g.until ?? scene.duration, f = D.fade;
    if (t < (g.at || 0) || t > until) return 0;
    const fadeIn = K.easeOut((t - (g.at || 0)) / f);
    const fadeOut = until < scene.duration ? 1 - K.seg(t, until - f, until) : 1;
    return Math.min(fadeIn, fadeOut);
  }

  function panel(x, y, w, h, alpha) {
    const c = ctx();
    c.save(); c.globalAlpha = alpha; c.fillStyle = K.color("panel");
    c.beginPath(); c.roundRect(x, y, w, h, 18); c.fill(); c.restore();
  }

  const KINDS = {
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
    setup(k, style) { K = k; D = style.doc; },
    scene(t, scene, T) {
      K.backdrop(T, 1 - K.brollVisible(scene, t));
      for (const g of scene.graphics || []) {
        const a = visibility(g, t, scene);
        if (a > 0) KINDS[g.kind](g, t, a);
      }
    },
  };
})();
