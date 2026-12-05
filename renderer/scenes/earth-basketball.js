// Overlay for "If Earth were a basketball". Facts come from topic.json "data"; layout lives in CFG.
// Every scene has a drawn version, so a missing photo or clip never leaves a hole.
"use strict";
(() => {
  const CFG = {
    labelTolerance: 0.06,
    hero: { x: 540, y: 760, r0: 380, r1: 430 },
    pair: { left: 300, right: 800, y: 780, r: 210, labelY: 1060 },
    merged: { x: 540, y: 760, r: 300 },
    titleY: [220, 290],
    tagY: 260,
    surface: { groundY: 1200, pxPerMm: 400, curveRadius: 9000, rulerX: 120, rulerMaxMm: 2 },
    everest: { x: 470, base: 70, labelX: 360, labelY: 820 },
    paper: { x: 640, width: 300, labelX: 820, labelY: 970, drop: 260 },
    half: { labelX: 300, labelY: 920 },
    badge: { x: 930, y: 560, r: 70 },
    iss: { x: 540, y: 800, r: 420, labelX: 300, labelY: 250, pillX: 800, pillY: 300, speed: 0.55, angle0: -2.3 },
    outro: { x: 540, y: 780, r0: 420, r1: 380, pillY: 260 },
  };
  let K, D, mmFromKm;

  // one decimal when that is within CFG.labelTolerance of the value (0.105 -> "0.1"), else two (0.167 -> "0.17")
  const mmLabel = mm => {
    const one = Number(mm.toFixed(1));
    const text = mm >= 1 || Math.abs(one - mm) / mm <= CFG.labelTolerance ? mm.toFixed(1) : mm.toFixed(2);
    return `${text} mm`;
  };

  window.SCENE_SETUP = (k, { data, hasTexture }) => {
    K = k; D = data;
    mmFromKm = km => km * D.ballMm / D.earthKm;
    K.registerTexture("ball", K.proceduralTexture(1024, 512, (x, y, z) => {
      const seam = 0.016;
      if (Math.abs(y) < seam || Math.abs(x) < seam || Math.abs(Math.abs(z) - 0.62 - 0.18 * y * y) < seam * 1.2) return [22, 14, 10, 40];
      const p = K.vnoise(x * 160, y * 160, z * 160) * 0.5;
      return [K.lerp(226, 178, p), K.lerp(104, 70, p), K.lerp(34, 20, p), 90];
    }));
    if (!hasTexture("earth")) {                                  // drawn fallback if NASA was unreachable
      K.registerTexture("earth", K.proceduralTexture(1024, 512, (x, y, z) => {
        const n = K.vnoise(x * 2 + 3, y * 2, z * 2) * 0.6 + K.vnoise(x * 5, y * 5, z * 5) * 0.4;
        return n < 0.52 ? [20, 80, 150, 255] : [60, 130, 70, 30];
      }));
    }
  };

  // ---------- zoomed surface (everest / half / karman) ----------
  const S = CFG.surface;
  const mmY = mm => S.groundY - mm * S.pxPerMm;

  function surface(T, { alpha = 1, everest = 0, sheets = 0, drop = 1, band = 0, karman = 0 } = {}) {
    if (alpha <= 0) return;
    const ctx = K.ctx, W = K.W, cy = S.groundY + S.curveRadius;
    ctx.save(); ctx.globalAlpha = alpha;
    const karmanY = mmY(mmFromKm(D.karmanKm));
    if (karman > 0) {
      const g = ctx.createLinearGradient(0, S.groundY, 0, karmanY);
      g.addColorStop(0, `rgba(90,170,255,${0.32 * karman})`); g.addColorStop(1, "rgba(90,170,255,0)");
      ctx.fillStyle = g; ctx.fillRect(0, karmanY, W, S.groundY - karmanY);
    }
    if (band > 0) {
      const top = mmY(mmFromKm(D.halfAirKm));
      ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W * band, K.H); ctx.clip();
      const g = ctx.createLinearGradient(0, S.groundY, 0, top - 8);
      g.addColorStop(0, "rgba(120,200,255,0.95)"); g.addColorStop(1, "rgba(120,200,255,0.35)");
      ctx.fillStyle = g; ctx.shadowColor = K.color("accent"); ctx.shadowBlur = 30;
      ctx.beginPath(); ctx.arc(W / 2, cy, S.curveRadius + (S.groundY - top), 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }
    const gg = ctx.createLinearGradient(0, S.groundY, 0, K.H);
    gg.addColorStop(0, "#2f8a55"); gg.addColorStop(0.05, "#1f6b45"); gg.addColorStop(0.35, "#0f3a5c"); gg.addColorStop(1, "#06152c");
    ctx.fillStyle = gg; ctx.beginPath(); ctx.arc(W / 2, cy, S.curveRadius, 0, Math.PI * 2); ctx.fill();

    if (everest > 0) {
      const E = CFG.everest, h = mmFromKm(D.everestKm) * S.pxPerMm * K.easeBack(everest);
      ctx.fillStyle = "#8a7a6a";
      ctx.beginPath(); ctx.moveTo(E.x - E.base, S.groundY + 2); ctx.lineTo(E.x, S.groundY - h); ctx.lineTo(E.x + E.base, S.groundY + 2); ctx.fill();
      ctx.fillStyle = "#ffffff";
      ctx.beginPath(); ctx.moveTo(E.x - E.base * 0.32, S.groundY - h * 0.68); ctx.lineTo(E.x, S.groundY - h); ctx.lineTo(E.x + E.base * 0.32, S.groundY - h * 0.68); ctx.fill();
    }
    const P = CFG.paper, sheetH = D.paperMm * S.pxPerMm;
    for (let i = 0; i < 2; i++) {
      const a = K.clamp(sheets - i);
      if (a <= 0) continue;
      const y = S.groundY - sheetH * (i + 1) - (1 - K.easeOut(K.clamp(drop * 2 - i))) * P.drop;
      ctx.globalAlpha = alpha * a;
      ctx.fillStyle = K.color("paper"); ctx.strokeStyle = "#b9b2a4"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.rect(P.x, y, P.width, sheetH - 2); ctx.fill(); ctx.stroke();
    }
    ctx.globalAlpha = alpha;
    if (karman > 0) {
      ctx.save(); ctx.setLineDash([26, 18]); ctx.lineWidth = 6; ctx.strokeStyle = K.color("highlight");
      ctx.shadowColor = K.color("highlight"); ctx.shadowBlur = 18;
      ctx.beginPath(); ctx.moveTo(S.rulerX + 40, karmanY); ctx.lineTo(S.rulerX + 40 + (W - S.rulerX - 80) * karman, karmanY); ctx.stroke();
      ctx.restore();
    }
    ctx.strokeStyle = "rgba(255,255,255,0.85)"; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(S.rulerX, S.groundY); ctx.lineTo(S.rulerX, mmY(S.rulerMaxMm + 0.05)); ctx.stroke();
    for (let i = 0; i <= S.rulerMaxMm * 10; i++) {
      const y = mmY(i / 10), len = i % 10 === 0 ? 34 : i % 5 === 0 ? 22 : 12;
      ctx.beginPath(); ctx.moveTo(S.rulerX, y); ctx.lineTo(S.rulerX + len, y); ctx.stroke();
    }
    ctx.restore();
    for (let mm = 0; mm <= S.rulerMaxMm; mm++) K.text(`${mm} mm`, S.rulerX - 14, mmY(mm), { font: "small", align: "right", alpha, stroke: 6 });
    badge(T, alpha);
  }

  function badge(T, alpha) {
    const B = CFG.badge;
    K.sphere("earth", B.x, B.y, B.r, { rot: K.spin(T), alpha });
    K.text("ZOOMED IN", B.x, B.y + B.r + 30, { font: "small", alpha, stroke: 6, color: "label" });
  }

  // a footage scene shows a tag over the clip, then hands over to the drawing
  function footageTag(scene, t, label) {
    const v = K.brollVisible(scene, t);
    K.pill(label, 540, CFG.tagY, { alpha: v * K.seg(t, 0.2, 0.5), color: "highlight", font: "label" });
    return 1 - v;
  }

  window.SCENES = {
    hook(t, scene, T) {
      const drawn = 1 - K.brollVisible(scene, t);
      K.backdrop(T, drawn);
      K.sphere("earth", CFG.hero.x, CFG.hero.y, K.lerp(CFG.hero.r0, CFG.hero.r1, K.ease(t / scene.duration)), { rot: K.spin(T), alpha: drawn });
      K.text("IF EARTH WERE A", 540, CFG.titleY[0], { font: "small", color: "label", alpha: K.easeOut(t / 0.4), stroke: 8 });
      K.text("BASKETBALL…", 540, CFG.titleY[1], { font: "title", color: "highlight", alpha: K.easeOut((t - 0.15) / 0.4) });
    },
    shrink(t, scene, T) {
      const P = CFG.pair, drawn = 1 - K.brollVisible(scene, t), p = K.ease(K.seg(t, 0.2, 2.0));
      K.backdrop(T, drawn);
      if (K.hasBroll(scene)) {
        K.sphere("earth", CFG.hero.x, CFG.hero.y, K.lerp(CFG.hero.r1, P.r, p), { rot: K.spin(T), alpha: drawn });
        K.pill(`≈ ${D.ballMm / 10} cm`, 540, CFG.tagY, { alpha: K.brollVisible(scene, t), color: "highlight", font: "label" });
        return;
      }
      K.sphere("earth", K.lerp(CFG.hero.x, P.left, p), K.lerp(CFG.hero.y, P.y, p), K.lerp(CFG.hero.r1, P.r, p), { rot: K.spin(T) });
      K.sphere("ball", P.right, P.y, P.r * K.easeBack(K.seg(t, 1.6, 2.6)), { rot: K.spin(T) * 0.6 + 1, glow: 0 });
      K.text("EARTH", P.left, P.labelY, { alpha: K.seg(t, 1.8, 2.4) });
      K.text("BASKETBALL", P.right, P.labelY, { alpha: K.seg(t, 2.2, 2.8) });
    },
    numbers(t, scene, T) {
      const P = CFG.pair, M = CFG.merged, d = scene.duration, merge = K.ease(K.seg(t, d - 1.0, d)), a = 1 - merge;
      K.backdrop(T);
      K.sphere("earth", K.lerp(P.left, M.x, merge), K.lerp(P.y, M.y, merge), K.lerp(P.r, M.r, merge), { rot: K.spin(T) });
      K.sphere("ball", K.lerp(P.right, M.x, merge), K.lerp(P.y, M.y, merge), K.lerp(P.r, M.r, merge), { rot: K.spin(T) * 0.6 + 1, glow: 0, alpha: a });
      const km = Math.round(D.earthKm * K.easeOut(K.seg(t, 0.1, 2.0)));
      K.text(`${km.toLocaleString("en-US")} km`, P.left, P.labelY, { font: "title", color: "highlight", alpha: a });
      const cm = K.easeBack(K.seg(t, 2.6, 3.1));
      K.text(`${D.ballMm / 10} cm`, P.right, P.labelY, { font: "title", color: "highlight", alpha: a * K.clamp(cm * 2), scale: cm });
      K.text("→", 550, P.labelY, { font: "title", alpha: a * K.seg(t, 2.2, 2.6) });
    },
    everest(t, scene, T) {
      const drawn = footageTag(scene, t, `MOUNT EVEREST · ${(D.everestKm * 1000).toLocaleString("en-US")} m`);
      const u = t - K.brollEnd(scene), E = CFG.everest, P = CFG.paper;
      K.backdrop(T, drawn);
      surface(T, { alpha: drawn, everest: K.seg(u, 0.1, 0.6), sheets: K.seg(u, 1.3, 1.7) * 2, drop: K.seg(u, 1.3, 2.1) });
      const lab = drawn * K.seg(u, 0.6, 1.0), lab2 = drawn * K.seg(u, 1.9, 2.3);
      K.leader(E.x, mmY(mmFromKm(D.everestKm)) - 6, E.labelX, E.labelY + 40, lab);
      K.text("MOUNT EVEREST", E.labelX, E.labelY, { alpha: lab });
      K.text(mmLabel(mmFromKm(D.everestKm)), E.labelX, E.labelY + 60, { alpha: lab, font: "title", color: "highlight" });
      K.leader(P.x + 150, mmY(2 * D.paperMm) - 6, P.labelX, P.labelY + 40, lab2);
      K.text("2 SHEETS OF PAPER", P.labelX, P.labelY, { alpha: lab2, font: "small" });
      K.flash(t, K.brollEnd(scene));
    },
    half(t, scene, T) {
      const drawn = footageTag(scene, t, "THE AIR WE BREATHE");
      const u = t - K.brollEnd(scene), H = CFG.half, P = CFG.paper;
      K.backdrop(T, drawn);
      surface(T, { alpha: drawn, everest: 1, sheets: 2 - K.seg(u, 2.0, 2.4), band: K.ease(K.seg(u, 0.1, 1.2)) });
      const lab = drawn * K.seg(u, 1.0, 1.4), lab2 = drawn * K.seg(u, 2.3, 2.7);
      K.leader(H.labelX - 50, mmY(D.paperMm / 2), H.labelX, H.labelY + 60, lab);
      K.text("HALF OF ALL AIR", H.labelX, H.labelY, { alpha: lab });
      K.text(mmLabel(mmFromKm(D.halfAirKm)), H.labelX, H.labelY + 65, { alpha: lab, font: "title", color: "highlight" });
      K.leader(P.x + 150, mmY(D.paperMm) - 4, P.labelX, P.labelY + 70, lab2);
      K.text("= 1 SHEET", P.labelX, P.labelY + 40, { alpha: lab2, font: "small" });
    },
    karman(t, scene, T) {
      const drawn = footageTag(scene, t, `${D.karmanKm} km UP`);
      const u = t - K.brollEnd(scene), y = mmY(mmFromKm(D.karmanKm));
      K.backdrop(T, drawn);
      surface(T, { alpha: drawn, everest: 1, sheets: 1, band: 1, karman: K.ease(K.seg(u, 0.1, 1.0)) });
      const lab = drawn * K.seg(u, 0.7, 1.1);
      K.text(`EDGE OF SPACE · ${D.karmanKm} km`, 600, y - 60, { alpha: lab });
      K.text(mmLabel(mmFromKm(D.karmanKm)), 600, y + 70, { alpha: lab, font: "title", color: "highlight" });
    },
    iss(t, scene, T) {
      const I = CFG.iss, drawn = footageTag(scene, t, `SPACE STATION · ${D.issKm} km`);
      const u = t - K.brollEnd(scene), out = K.ease(K.seg(u, 0, 0.6)), ctx = K.ctx;
      K.backdrop(T, drawn);
      const pxPerMm = I.r / (D.ballMm / 2), rK = I.r + mmFromKm(D.karmanKm) * pxPerMm, rI = I.r + mmFromKm(D.issKm) * pxPerMm;
      K.sphere("earth", I.x, I.y, K.lerp(I.r * 1.4, I.r, out), { rot: K.spin(T), alpha: drawn * out });
      ctx.save(); ctx.globalAlpha = drawn * out;
      ctx.strokeStyle = K.color("highlight"); ctx.lineWidth = 2; ctx.setLineDash([10, 8]);
      ctx.beginPath(); ctx.arc(I.x, I.y, rK, 0, Math.PI * 2); ctx.stroke();
      ctx.setLineDash([]); ctx.strokeStyle = "rgba(255,255,255,0.55)";
      ctx.beginPath(); ctx.arc(I.x, I.y, rI, 0, Math.PI * 2); ctx.stroke();
      const ang = I.angle0 + u * I.speed, ix = I.x + Math.cos(ang) * rI, iy = I.y + Math.sin(ang) * rI;
      ctx.translate(ix, iy); ctx.rotate(ang + Math.PI / 2);
      ctx.fillStyle = "#ffffff"; ctx.shadowColor = "#ffffff"; ctx.shadowBlur = 16; ctx.fillRect(-5, -5, 10, 10);
      ctx.fillStyle = "#7fb8ff"; ctx.fillRect(-26, -3, 16, 6); ctx.fillRect(10, -3, 16, 6);
      ctx.restore();
      const lab = drawn * K.seg(u, 0.7, 1.1);
      K.leader(ix, iy, I.labelX, I.labelY + 50, lab);
      K.text("SPACE STATION", I.labelX, I.labelY, { alpha: lab });
      K.text(mmLabel(mmFromKm(D.issKm)), I.labelX, I.labelY + 70, { alpha: lab, font: "title", color: "highlight" });
      K.pill("TRUE SCALE", I.pillX, I.pillY, { alpha: lab });
    },
    outro(t, scene, T) {
      const O = CFG.outro, d = scene.duration;
      K.backdrop(T);
      K.sphere("earth", O.x, O.y, K.lerp(O.r0, O.r1, K.ease(t / d)), { rot: K.spin(T), glow: 1.3 });
      const f = K.easeBack(K.seg(t, d - 2.0, d - 1.5));
      K.pill("FOLLOW FOR MORE", 540, O.pillY, { alpha: K.clamp(f * 2), scale: f, color: "highlight", font: "label" });
    },
  };
})();
