// The long videos' graphics (profile "long", 1920x1080): plain dark plates in the lower left and a
// score strip above, on top of scenes/doc.js's data-driven graphics, from topic.json.
//
//   lower { kicker, headline }                        a name, a date or a fact, wiped in from the left
//   score { teams: [{ name, score }], clock, end: { word, clock } }   the game's score and its clock
//
// "at", "until", "word", "untilWord" and "instant" work as in doc.js.
"use strict";
(() => {
  const CFG = {
    plate: "rgba(9,11,15,0.86)", bar: 10, wipe: 0.45, rise: 24,
    lower: { x: 110, bottom: 950, height: 164, padX: 38, kicker: { font: "700 34px Inter", dy: 50 }, headline: { font: "800 72px Inter", dy: 112 } },
    score: { x: 110, y: 84, height: 72, padX: 30, gap: 26, font: "700 36px Inter", number: "900 42px Inter", clock: "700 32px Inter" },
  };
  let K;

  const appear = (g, t) => (g.instant ? 1 : K.easeOut((t - (g.at || 0)) / CFG.wipe));

  // a plate growing from its gold bar; what it says is drawn inside the part already open
  function plate(x, y, w, h, open, alpha, draw) {
    const c = K.ctx;
    c.save();
    c.globalAlpha = alpha;
    c.fillStyle = K.color("highlight"); c.fillRect(x, y, CFG.bar, h);
    c.beginPath(); c.rect(x + CFG.bar, y, w * open, h); c.clip();
    c.fillStyle = CFG.plate; c.fillRect(x + CFG.bar, y, w, h);
    draw(x + CFG.bar);
    c.restore();
  }

  function lower(g, t, a) {
    const L = CFG.lower, open = appear(g, t), y = L.bottom - L.height, kicker = g.kicker.toUpperCase();
    const w = Math.max(K.measure(kicker, L.kicker.font), K.measure(g.headline, L.headline.font)) + 2 * L.padX;
    const text = (str, x, part, color) => K.text(str, x + L.padX + (open - 1) * CFG.rise, y + part.dy, { font: part.font, color, align: "left", alpha: a, shadow: 0 });
    plate(L.x, y, w, L.height, open, a, x => { text(kicker, x, L.kicker, "highlight"); text(g.headline, x, L.headline, "text"); });
  }

  function score(g, t, a, scene) {
    const S = CFG.score, ended = g.end && t >= K.wordAt(scene, g.end.word);
    const cells = [...g.teams.flatMap(team => [[team.name, S.font, "text"], [String(team.score), S.number, "highlight"]]),
                   [ended ? g.end.clock : g.clock, S.clock, "label"]];
    const widths = cells.map(([str, font]) => K.measure(str, font));
    const w = widths.reduce((sum, v) => sum + v + S.gap, 2 * S.padX - S.gap);
    plate(S.x, S.y, w, S.height, appear(g, t), a, x => {
      let at = x + S.padX;
      cells.forEach(([str, font, color], i) => {
        K.text(str, at, S.y + S.height / 2 + 2, { font, color, align: "left", alpha: a, shadow: 0 });
        at += widths[i] + S.gap;
      });
    });
  }

  window.SCENE_SETUP = k => { K = k; Object.assign(window.DOC.kinds, { lower, score }); };
})();
