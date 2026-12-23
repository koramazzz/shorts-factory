// Shared drawing toolkit for every topic's overlay. A topic's scene file registers
// window.SCENES = { sceneId(t, scene, T) {...} } and draws with the helpers on window.K.
"use strict";
(() => {
  const K = (window.K = {});
  let canvas, ctx, W, H, STYLE, TIMELINE, STARS;
  const textures = {};
  const off = document.createElement("canvas"), offCtx = off.getContext("2d", { willReadFrequently: true });

  // ---------- math ----------
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  Object.assign(K, {
    clamp, lerp,
    ease: t => { t = clamp(t); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; },
    easeOut: t => 1 - Math.pow(1 - clamp(t), 3),
    easeBack: t => { t = clamp(t); const c = 1.70158; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); },
    seg: (t, a, b) => clamp((t - a) / (b - a)),
  });
  function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
  K.rng = rng;

  // ---------- noise (procedural textures and fallbacks) ----------
  const PERM = (() => { const r = rng(7), p = [...Array(256).keys()];
    for (let i = 255; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [p[i], p[j]] = [p[j], p[i]]; }
    return new Uint8Array([...p, ...p]); })();
  const VALS = Float32Array.from({ length: 256 }, rng(11));
  function vnoise(x, y, z) {
    const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z), xf = x - xi, yf = y - yi, zf = z - zi;
    const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf), w = zf * zf * (3 - 2 * zf);
    const h = (a, b, c) => VALS[PERM[PERM[PERM[a & 255] + (b & 255)] + (c & 255)]];
    const l = (a, b, t) => a + (b - a) * t;
    return l(l(l(h(xi, yi, zi), h(xi + 1, yi, zi), u), l(h(xi, yi + 1, zi), h(xi + 1, yi + 1, zi), u), v),
             l(l(h(xi, yi, zi + 1), h(xi + 1, yi, zi + 1), u), l(h(xi, yi + 1, zi + 1), h(xi + 1, yi + 1, zi + 1), u), v), w);
  }
  K.vnoise = vnoise;

  // ---------- textures: { w, h, data (RGBA), spec (0-255 shine) } ----------
  function proceduralTexture(w, h, painter) {
    const data = new Uint8ClampedArray(w * h * 4), spec = new Uint8Array(w * h);
    for (let j = 0; j < h; j++) {
      const lat = (0.5 - (j + 0.5) / h) * Math.PI, cl = Math.cos(lat), sl = Math.sin(lat);
      for (let i = 0; i < w; i++) {
        const lon = ((i + 0.5) / w - 0.5) * 2 * Math.PI;
        const [r, g, b, s] = painter(cl * Math.sin(lon), sl, cl * Math.cos(lon), lat);
        const k = j * w + i;
        data[k * 4] = r; data[k * 4 + 1] = g; data[k * 4 + 2] = b; data[k * 4 + 3] = 255; spec[k] = s;
      }
    }
    return { w, h, data, spec };
  }
  K.proceduralTexture = proceduralTexture;
  K.registerTexture = (name, tex) => { textures[name] = tex; };

  const images = {};
  K.image = name => images[name];

  async function imageTexture(name, url) {
    const img = new Image();
    img.src = url;
    await img.decode();
    images[name] = img;
    const c = document.createElement("canvas");
    c.width = img.naturalWidth; c.height = img.naturalHeight;
    const cc = c.getContext("2d");
    cc.drawImage(img, 0, 0);
    const data = cc.getImageData(0, 0, c.width, c.height).data, spec = new Uint8Array(c.width * c.height);
    for (let k = 0; k < spec.length; k++) {           // water shines, land does not
      const r = data[k * 4], g = data[k * 4 + 1], b = data[k * 4 + 2];
      spec[k] = b > r * 1.25 && b > g ? 255 : 30;
    }
    return { w: c.width, h: c.height, data, spec };
  }

  // ---------- sphere ----------
  K.sphere = (name, cx, cy, R, { rot = 0, alpha = 1, glow = STYLE.sphere.rim, halo = STYLE.sphere.halo } = {}) => {
    const tex = textures[name];
    R = Math.round(R);
    if (!tex || R < 2 || alpha <= 0) return;
    const S = STYLE.sphere, L = STYLE.light, size = 2 * R + 2;
    off.width = size; off.height = size;
    const img = offCtx.createImageData(size, size), px = img.data, { w, h, data, spec } = tex;
    const ln = Math.hypot(L.x, L.y, L.z), lx = L.x / ln, ly = L.y / ln, lz = L.z / ln;
    const hn = Math.hypot(lx, ly, lz + 1), hx = lx / hn, hy = ly / hn, hz = (lz + 1) / hn;
    const ct = Math.cos(S.tilt), st = Math.sin(S.tilt), cr = Math.cos(rot), sr = Math.sin(rot);
    for (let py = 0; py < size; py++) {
      const y = (py - R) / R;
      for (let pxl = 0; pxl < size; pxl++) {
        const x = (pxl - R) / R, d2 = x * x + y * y;
        if (d2 > 1) continue;
        const z = Math.sqrt(1 - d2), y1 = y * ct - z * st, z1 = y * st + z * ct;
        const lat = Math.asin(clamp(-y1, -1, 1)), lon = Math.atan2(x * cr + z1 * sr, -x * sr + z1 * cr);
        const tu = Math.floor((lon / (2 * Math.PI) + 0.5) * w) % w;
        const tv = Math.min(h - 1, Math.floor((0.5 - lat / Math.PI) * h)), k = tv * w + tu;
        const lam = Math.max(0, x * lx + y * ly + z * lz), shade = 0.16 + 0.98 * lam;
        const sp = Math.pow(Math.max(0, x * hx + y * hy + z * hz), S.specPower) * (0.15 + 0.6 * spec[k] / 255);
        const rim = Math.pow(1 - z, 2.6) * glow, o = (py * size + pxl) * 4;
        px[o] = data[k * 4] * shade + 255 * sp + 70 * rim;
        px[o + 1] = data[k * 4 + 1] * shade + 255 * sp + 150 * rim;
        px[o + 2] = data[k * 4 + 2] * shade + 255 * sp + 255 * rim;
        px[o + 3] = 255 * clamp((1 - Math.sqrt(d2)) * R) * alpha;
      }
    }
    offCtx.putImageData(img, 0, 0);
    if (halo > 0) {
      const g = ctx.createRadialGradient(cx, cy, R * 0.96, cx, cy, R * 1.18);
      g.addColorStop(0, `rgba(110,190,255,${0.55 * halo * alpha})`);
      g.addColorStop(0.35, `rgba(70,140,255,${0.22 * halo * alpha})`);
      g.addColorStop(1, "rgba(40,90,255,0)");
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(cx, cy, R * 1.18, 0, Math.PI * 2); ctx.fill();
    }
    ctx.drawImage(off, cx - R - 1, cy - R - 1);
  };
  K.spin = T => T * STYLE.sphere.spin;

  // ---------- backdrop: drawn space, faded out wherever real footage shows ----------
  // shots that touch merge into one stretch of footage; the drawing fades only at a stretch's ends
  const footageSpans = scene => {
    const spans = [];
    for (const { window: [a, b] } of [...scene.shots].sort((x, y) => x.window[0] - y.window[0])) {
      const last = spans[spans.length - 1];
      if (last && a <= last[1] + 1e-3) last[1] = Math.max(last[1], b);
      else spans.push([a, b]);
    }
    return spans;
  };
  K.brollVisible = (scene, t) => {
    const f = STYLE.brollFade;
    for (const [a, b] of footageSpans(scene)) {
      if (t < a || t > b) continue;
      const fadeIn = a > 0 ? K.seg(t, a, a + f) : 1;
      const fadeOut = b < scene.duration ? 1 - K.seg(t, b - f, b) : 1;
      return Math.min(fadeIn, fadeOut);
    }
    return 0;
  };
  // seconds into the scene where a phrase starts (null if the script has no such words)
  const norm = w => w.toLowerCase().replace(/[^a-z0-9]/g, "");
  K.wordAt = (scene, phrase) => {
    const target = phrase.split(/\s+/).map(norm), words = scene.words.map(w => norm(w.w));
    for (let i = 0; i + target.length <= words.length; i++) {
      if (target.every((t, k) => words[i + k] === t)) return scene.words[i].t0;
    }
    return null;
  };
  K.brollEnd = scene => Math.max(0, ...scene.shots.map(s => s.window[1]));
  K.hasBroll = scene => scene.shots.length > 0;

  K.backdrop = (T, alpha = 1) => {
    if (alpha <= 0) return;
    const c = STYLE.colors;
    ctx.save(); ctx.globalAlpha = alpha;
    const g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, c.bgTop); g.addColorStop(1, c.bgBottom);
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    for (const s of STARS) {
      const a = 0.35 + 0.65 * (0.5 + 0.5 * Math.sin(T * s.f + s.p));
      ctx.fillStyle = `rgba(255,255,255,${a * 0.8})`;
      ctx.beginPath(); ctx.arc(s.x, (s.y + T * STYLE.stars.drift * s.s) % H, s.s, 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
  };

  // ---------- text and labels ----------
  K.font = name => STYLE.fonts[name];
  K.color = name => STYLE.colors[name];
  K.text = (str, x, y, { font = "label", color = "text", align = "center", alpha = 1, stroke = STYLE.text.stroke,
                         shadow = STYLE.text.shadow, scale = 1 } = {}) => {
    if (alpha <= 0) return;
    ctx.save();
    ctx.globalAlpha = alpha; ctx.translate(x, y); ctx.scale(scale, scale);
    ctx.font = STYLE.fonts[font] || font; ctx.textAlign = align; ctx.textBaseline = "middle"; ctx.lineJoin = "round";
    if (stroke) { ctx.lineWidth = stroke; ctx.strokeStyle = STYLE.colors.stroke; ctx.strokeText(str, 0, 0); }
    if (shadow) { ctx.shadowColor = STYLE.colors.shadow; ctx.shadowBlur = shadow; ctx.shadowOffsetY = shadow / 4; }
    ctx.fillStyle = STYLE.colors[color] || color; ctx.fillText(str, 0, 0);
    ctx.restore();
  };
  K.measure = (str, font) => { ctx.save(); ctx.font = STYLE.fonts[font] || font; const w = ctx.measureText(str).width; ctx.restore(); return w; };
  K.pill = (str, x, y, { alpha = 1, color = STYLE.pill.color, font = STYLE.pill.font, scale = 1 } = {}) => {
    if (alpha <= 0) return;
    const P = STYLE.pill;
    ctx.save();
    ctx.globalAlpha = alpha; ctx.translate(x, y); ctx.scale(scale, scale);
    ctx.font = STYLE.fonts[font];
    const wd = ctx.measureText(str).width + 2 * P.padding, ht = P.height, col = STYLE.colors[color];
    ctx.fillStyle = P.fill;
    ctx.beginPath(); ctx.roundRect(-wd / 2, -ht / 2, wd, ht, P.radius); ctx.fill();
    if (P.border) { ctx.strokeStyle = col; ctx.lineWidth = P.border; ctx.stroke(); }
    ctx.fillStyle = col; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(str, 0, 2);
    ctx.restore();
  };
  K.leader = (x1, y1, x2, y2, alpha) => {
    if (alpha <= 0) return;
    ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = STYLE.colors.label; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
    ctx.fillStyle = STYLE.colors.label; ctx.beginPath(); ctx.arc(x1, y1, 7, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  };

  // ---------- captions ----------
  function splitAfter(words, ends) {
    const out = [[]];
    for (const w of words) {
      if (out[out.length - 1].length && ends.test(out[out.length - 1].at(-1).w)) out.push([]);
      out[out.length - 1].push(w);
    }
    return out;
  }
  // A caption is a phrase: short neighbours of one sentence share one ("May 25, 2025:"), and a long
  // phrase is cut into even parts, so no word is left alone on the screen.
  function chunks(words, max) {
    return splitAfter(words, /[.!?]$/).flatMap(sentence => {
      const groups = [];
      for (const phrase of splitAfter(sentence, /[,:;]$/)) {
        const last = groups.at(-1);
        if (last && last.length + phrase.length <= max) last.push(...phrase);
        else groups.push([...phrase]);
      }
      return groups.flatMap(g => {
        const parts = Math.ceil(g.length / max);
        return Array.from({ length: parts }, (_, i) =>
          g.slice(Math.round(i * g.length / parts), Math.round((i + 1) * g.length / parts)));
      });
    });
  }
  function captions(scene, t) {
    const C = STYLE.caption;
    if (!C.show) return;
    const groups = chunks(scene.words, C.maxWords);
    const g = groups.find((c, i) => t >= c[0].t0 &&
      (i === groups.length - 1 ? t <= c[c.length - 1].t1 + C.linger : t < groups[i + 1][0].t0));
    if (!g) return;
    const k = (t - g[0].t0) / C.popTime;
    const pop = C.animation === "pop" ? K.easeBack(k) : 1, alpha = C.animation === "pop" ? clamp(k * 3) : K.easeOut(k);
    ctx.save(); ctx.font = STYLE.fonts.caption;
    const parts = g.map(w => (C.uppercase ? w.w.toUpperCase() : w.w)), space = ctx.measureText(" ").width;
    const widths = parts.map(p => ctx.measureText(p).width);
    ctx.restore();
    const total = widths.reduce((a, b) => a + b, 0) + space * (parts.length - 1);
    const s = Math.min(1, C.maxWidth / total) * (C.animation === "pop" ? 0.85 + 0.15 * pop : 1);
    if (C.box) {
      ctx.save(); ctx.globalAlpha = alpha; ctx.fillStyle = C.box;
      const bw = total * s + 2 * C.boxPad, bh = C.boxHeight;
      ctx.beginPath(); ctx.roundRect(W / 2 - bw / 2, C.y - bh / 2, bw, bh, C.boxRadius); ctx.fill();
      ctx.restore();
    }
    let x = W / 2 - (total * s) / 2;
    g.forEach((w, i) => {
      const hot = C.highlight && scene.highlight.includes(w.w.toLowerCase());
      K.text(parts[i], x + (widths[i] * s) / 2, C.y, { font: "caption", color: hot ? "highlight" : "text",
        stroke: C.stroke, shadow: C.shadow, scale: s, alpha });
      x += (widths[i] + space) * s;
    });
  }

  // ---------- lifecycle ----------
  K.setup = async ({ timeline, video, style, fonts, textures: urls }) => {
    TIMELINE = timeline; STYLE = style; W = video.width; H = video.height;
    canvas = document.getElementById("c"); canvas.width = W; canvas.height = H;
    ctx = canvas.getContext("2d"); K.ctx = ctx; K.W = W; K.H = H;
    K.glCanvas = document.getElementById("gl"); K.glCanvas.width = W; K.glCanvas.height = H;
    for (const f of fonts) {
      const bytes = Uint8Array.from(atob(f.data), ch => ch.charCodeAt(0));
      const face = new FontFace(style.fonts.family, bytes, { weight: String(f.weight) });
      document.fonts.add(await face.load());
    }
    const r = rng(style.stars.seed);
    STARS = Array.from({ length: style.stars.count }, () => ({ x: r() * W, y: r() * H, s: 0.6 + r() * 2.2, p: r() * 6.28, f: 0.6 + r() * 1.8 }));
    for (const [name, url] of Object.entries(urls)) if (url) textures[name] = await imageTexture(name, url);
    window.DOC.setup(K, style);
    if (window.SCENE_SETUP) window.SCENE_SETUP(K, { data: timeline.data || {}, hasTexture: n => Boolean(textures[n]) });
    return true;
  };

  K.renderFrame = (index, t) => {
    const scene = TIMELINE.scenes[index];
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const custom = window.SCENES && window.SCENES[scene.id];
    if (custom) custom(t, scene, scene.start + t);
    else window.DOC.scene(t, scene, scene.start + t);
    captions(scene, t);
    return true;
  };
})();
