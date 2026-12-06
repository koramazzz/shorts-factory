// 3D overlay for "Cleopatra lived closer to you than to the building of the Great Pyramid": one
// timeline laid on desert ground at true scale (1 world unit = 1 century, the future toward -z),
// with the Great Pyramid, a band for the last woolly mammoths, a golden pillar for Cleopatra, the
// Moon over 1969 and a pin for today. The camera walks the line, then rises to look straight down
// on it so the gaps compare fairly. Every year comes from topic.json data; framing, colours and
// timing live in CFG.
"use strict";
(() => {
  const CFG = {
    fov: 30, exposure: 1.05,
    sky: { top: "#0d1a36", mid: "#3a3f63", horizon: "#d99a64", px: [4, 512], horizonAt: 0.62 },
    fog: { color: "#a77a5a", near: 1.6, far: 9 },     // fog distances as multiples of the camera's distance
    ground: { size: 600, px: 512, repeat: 40, base: [86, 66, 48], grain: 16 },
    sun: { dir: [-0.6, 0.55, 0.45], power: 2.2, sky: 0xc6d6ff, soil: 0x6a5036, ambient: 0.9 },
    // the line runs from `pastMargin` centuries before the first event to today
    line: { width: 0.2, height: 0.04, color: [1.0, 0.95, 0.82], pastMargin: 1.4 },
    ticks: { minor: 0.5, major: 0.95, depth: 0.06, height: 0.05, every: 5, color: [1.0, 0.95, 0.82] },
    tickLabel: { side: -0.75, maxDist: 26, font: "small", color: "label" },
    pyramid: { base: 2.2, height: 1.4, color: "#c9a26b", course: "#9c7a4c", courses: 18, px: 256 },
    pillar: { radius: 0.17, height: 2.1, color: 0xd8a93a, emissive: 0x3a2604, metal: 0.35, rough: 0.35,
              glow: [255, 214, 120], glowSize: 1.1 },
    moon: { radius: 0.5, lift: 1.3, seed: 9, size: [512, 256], grow: 0.5 },
    pin: { head: 0.28, stem: 1.1, color: 0x5ec8ff, glow: [120, 210, 255], glowSize: 1.0, grow: 0.5 },
    ring: { inner: 0.6, outer: 0.74, opacity: 0.85,
            colors: { pyramid: 0xf0b25a, cleopatra: 0xffd84d, moon: 0xdfe6ef, today: 0x5ec8ff } },
    mammoth: { x: -2.1, width: 0.42, color: 0x8fd0ff, opacity: 0.85 },
    // shots: look (aim point), dist, yaw (radians around y; 0 looks toward the future), pitch (radians up)
    shot: {
      cleo: { look: [0, 1.0, 0], dist: 7.5, yaw: 0.55, pitch: 0.22 },
      pyramid: { look: [0, 0.55, 0], dist: 6.2, yaw: -0.65, pitch: 0.2 },
      mammoth: { look: [-0.6, 0, -1.5], dist: 15, yaw: -0.35, pitch: 0.55 },
    },
    walk: { lookY: 0.55, ahead: 4.2, dist: 13.5, yaw: 0.18, pitch: 0.12 },
    // straight-down shot of the whole line: it fills `fill` of the screen height, centred at
    // (lineX, lineY) as fractions of the screen; while held, the camera drifts `push` closer
    overview: { fill: 0.5, lineX: 0.4, lineY: 0.44, pitch: 1.5, push: 0.06 },
    counter: { y: 0.1, pillY: 0.17 },
    label: { gap: 46, line: 50, side: 70, edge: 60 },
    bracket: { tick: 16, width: 5, gap: 58, textGap: 22 },
    ask: { y: 0.1 },
    fadeOut: 0.35,
  };
  let K, D, R, scene, camera, fog, pyramid, pillar, pillarGlow, moon, pin, pinGlow, band, bandMat;
  const { V } = SPACE;

  // ---------- years ----------
  const astro = y => (y < 0 ? y + 1 : y);                       // there is no year 0
  const zOf = y => -astro(y) / 100;
  const yearsBetween = (a, b) => astro(b) - astro(a);
  const Y = () => D.years;
  const mammothEnd = () => Y().today - D.mammothYearsAgo;
  const lineStart = () => Y().pyramid - CFG.line.pastMargin * 100;
  const group = n => Math.round(n).toLocaleString("en-US");
  const yearLabel = y => (y < 0 ? `${-y} ${D.labels.bc}` : `${D.labels.ad} ${y}`);
  const dated = key => `${D.approx.includes(key) ? `${D.labels.circa} ` : ""}${key === "today" ? Y()[key] : yearLabel(Y()[key])}`;
  const rounded = (n, step) => Math.round(n / step) * step;
  // the years between two events, said exactly unless the first date is approximate
  const span = (a, b) => {
    const n = yearsBetween(Y()[a], Y()[b]), approx = D.approx.includes(a) || D.approx.includes(b);
    return `${approx ? D.labels.about : ""}${group(approx ? rounded(n, D.spanRound) : n)} ${D.labels.years}`;
  };
  const at3 = key => V([0, 0, zOf(Y()[key])]);

  // ---------- builders ----------
  function canvasTexture(w, h, paint) {
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    paint(cv.getContext("2d"), w, h);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = R.capabilities.getMaxAnisotropy();
    return tex;
  }

  function skyTexture() {
    const S = CFG.sky;
    return canvasTexture(S.px[0], S.px[1], (c, w, h) => {
      const g = c.createLinearGradient(0, 0, 0, h);
      g.addColorStop(0, S.top); g.addColorStop(S.horizonAt * 0.7, S.mid); g.addColorStop(S.horizonAt, S.horizon);
      g.addColorStop(1, CFG.fog.color);
      c.fillStyle = g; c.fillRect(0, 0, w, h);
    });
  }

  function groundTexture() {
    const G = CFG.ground, r = K.rng(5);
    const tex = canvasTexture(G.px, G.px, (c, w, h) => {
      const img = c.createImageData(w, h);
      for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
        const n = (r() - 0.5) * G.grain, o = (j * w + i) * 4;
        img.data[o] = G.base[0] + n; img.data[o + 1] = G.base[1] + n * 0.85; img.data[o + 2] = G.base[2] + n * 0.7;
        img.data[o + 3] = 255;
      }
      c.putImageData(img, 0, 0);
    });
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(G.repeat, G.repeat);
    return tex;
  }

  const basic = (rgb, extra = {}) => new THREE.MeshBasicMaterial({ color: new THREE.Color(...rgb), ...extra });

  // the line from the first century shown to today, a tick on every century
  function makeLine() {
    const L = CFG.line, T = CFG.ticks, g = new THREE.Group();
    const z0 = zOf(lineStart()), z1 = zOf(Y().today), len = z0 - z1;
    const bar = new THREE.Mesh(new THREE.BoxGeometry(L.width, L.height, len), basic(L.color));
    bar.position.set(0, L.height / 2, (z0 + z1) / 2);
    g.add(bar);
    const mat = basic(T.color);
    for (const c of centuries()) {
      const w = c % (T.every * 100) === 0 ? T.major : T.minor;
      const m = new THREE.Mesh(new THREE.BoxGeometry(w, T.height, T.depth), mat);
      m.position.set(0, T.height / 2, zOf(c));
      g.add(m);
    }
    return g;
  }
  // every whole century on the line, as historical years (no year 0)
  function centuries() {
    const out = [];
    for (let c = Math.ceil(lineStart() / 100) * 100; c <= Y().today; c += 100) if (c !== 0) out.push(c);
    return out;
  }

  // a stepped-looking pyramid: four flat-shaded faces striped with stone courses
  function makePyramid() {
    const P = CFG.pyramid;
    const map = canvasTexture(P.px, P.px, (c, w, h) => {
      c.fillStyle = P.color; c.fillRect(0, 0, w, h);
      c.strokeStyle = P.course; c.lineWidth = 2;
      for (let i = 1; i < P.courses; i++) { const y = (i / P.courses) * h; c.beginPath(); c.moveTo(0, y); c.lineTo(w, y); c.stroke(); }
    });
    const m = new THREE.Mesh(new THREE.ConeGeometry(P.base / Math.SQRT2, P.height, 4, 1),
      new THREE.MeshStandardMaterial({ map, flatShading: true, roughness: 0.95 }));
    m.rotation.y = Math.PI / 4;
    m.position.copy(at3("pyramid")).setY(P.height / 2);
    return m;
  }

  function makePillar() {
    const P = CFG.pillar;
    const m = new THREE.Mesh(new THREE.CylinderGeometry(P.radius, P.radius * 1.25, P.height, 32),
      new THREE.MeshStandardMaterial({ color: P.color, emissive: P.emissive, metalness: P.metal, roughness: P.rough }));
    m.position.copy(at3("cleopatra")).setY(P.height / 2);
    pillarGlow = SPACE.glow(P.glow, 1.8);
    pillarGlow.position.copy(at3("cleopatra")).setY(P.height);
    pillarGlow.scale.setScalar(P.glowSize);
    return m;
  }

  function makeMoon() {
    const M = CFG.moon;
    const m = new THREE.Mesh(new THREE.SphereGeometry(M.radius, 48, 32),
      SPACE.paintedPlanet(K, { size: M.size, seed: M.seed, ...SPACE.palettes.Moon }));
    m.position.copy(at3("moon")).setY(M.lift);
    return m;
  }

  function makePin() {
    const P = CFG.pin, g = new THREE.Group(), mat = new THREE.MeshStandardMaterial({ color: P.color, emissive: P.color, emissiveIntensity: 0.35, roughness: 0.4 });
    const stem = new THREE.Mesh(new THREE.ConeGeometry(P.head * 0.45, P.stem, 24), mat);
    stem.rotation.x = Math.PI; stem.position.y = P.stem / 2;
    const head = new THREE.Mesh(new THREE.SphereGeometry(P.head, 32, 16), mat);
    head.position.y = P.stem + P.head * 0.6;
    g.add(stem, head);
    g.position.copy(at3("today"));
    pinGlow = SPACE.glow(P.glow, 1.8);
    pinGlow.position.copy(at3("today")).setY(P.stem + P.head * 0.6);
    pinGlow.scale.setScalar(P.glowSize);
    return g;
  }

  function makeRings() {
    const R0 = CFG.ring, g = new THREE.Group();
    for (const [key, color] of Object.entries(R0.colors)) {
      const m = new THREE.Mesh(new THREE.RingGeometry(R0.inner, R0.outer, 64),
        new THREE.MeshBasicMaterial({ color, transparent: true, opacity: R0.opacity, depthWrite: false }));
      m.rotation.x = -Math.PI / 2; m.position.copy(at3(key)).setY(0.01);
      g.add(m);
    }
    return g;
  }

  // the last mammoths: a band beside the line from the past edge to ~4,000 years ago
  function makeBand() {
    const M = CFG.mammoth;
    bandMat = new THREE.MeshBasicMaterial({ color: M.color, transparent: true, opacity: M.opacity, depthWrite: false });
    const m = new THREE.Mesh(new THREE.PlaneGeometry(M.width, 1), bandMat);
    m.rotation.x = -Math.PI / 2;
    return m;
  }
  // grow the band over p 0..1 from the past edge toward its end, faded by alpha
  function showBand(p, alpha = 1) {
    const z0 = zOf(lineStart()), z1 = K.lerp(z0, zOf(mammothEnd()), p), len = Math.max(1e-3, z0 - z1);
    band.visible = p > 0 && alpha > 0;
    band.scale.set(1, len, 1); band.position.set(CFG.mammoth.x, 0.02, (z0 + z1) / 2);
    bandMat.opacity = CFG.mammoth.opacity * alpha;
  }

  // the pin for today, grown in over p 0..1 (hidden while the Moon stands in front of it)
  function showPin(p) {
    pin.visible = pinGlow.visible = p > 0;
    pin.scale.setScalar(Math.max(1e-3, K.easeBack(p)));
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.05, far: 2000 }));
    scene.background = skyTexture();
    fog = new THREE.Fog(new THREE.Color(CFG.fog.color), 10, 100); scene.fog = fog;
    const G = CFG.ground, floor = new THREE.Mesh(new THREE.PlaneGeometry(G.size, G.size),
      new THREE.MeshStandardMaterial({ map: groundTexture(), roughness: 1 }));
    floor.rotation.x = -Math.PI / 2;
    const S = CFG.sun, sun = new THREE.DirectionalLight(0xffe2c0, S.power);
    sun.position.set(...S.dir);
    pyramid = makePyramid(); pillar = makePillar(); moon = makeMoon(); pin = makePin(); band = makeBand();
    scene.add(floor, sun, new THREE.HemisphereLight(S.sky, S.soil, S.ambient), makeLine(), makeRings(),
      pyramid, pillar, pillarGlow, moon, pin, pinGlow, band);
  };

  // ---------- cameras ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const halfTan = () => Math.tan(THREE.MathUtils.degToRad(CFG.fov) / 2);
  const shotAt = (s, key) => ({ ...s, look: [s.look[0], s.look[1], s.look[2] + zOf(Y()[key])] });
  const cleoShot = () => shotAt(CFG.shot.cleo, "cleopatra");
  const pyramidShot = () => shotAt(CFG.shot.pyramid, "pyramid");
  const mammothShot = () => shotAt(CFG.shot.mammoth, "pyramid");
  function walkShot(year) {
    const Wk = CFG.walk;
    return { look: [0, Wk.lookY, zOf(year) - Wk.ahead], dist: Wk.dist, yaw: Wk.yaw, pitch: Wk.pitch };
  }
  // drift 0..1 moves the camera in by `push` of its distance, toward the same framing point
  function overviewShot(drift = 0) {
    const O = CFG.overview, z0 = zOf(Y().pyramid), z1 = zOf(Y().today);
    const dist = (z0 - z1) / (O.fill * 2 * halfTan()), h = 2 * dist * halfTan(), w = h * K.W / K.H;
    return { look: [(0.5 - O.lineX) * w, 0, (z0 + z1) / 2 + (0.5 - O.lineY) * h], dist: dist * (1 - O.push * drift), yaw: 0, pitch: O.pitch };
  }
  function mix(a, b, p) {
    return { look: a.look.map((v, i) => K.lerp(v, b.look[i], p)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)),
             yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) };
  }
  function view(p) {
    const target = V(p.look), cp = Math.cos(p.pitch);
    camera.position.copy(target).add(V([Math.sin(p.yaw) * cp, Math.sin(p.pitch), Math.cos(p.yaw) * cp]).multiplyScalar(p.dist));
    camera.up.set(0, 1, 0); camera.lookAt(target);
    SPACE.clip(camera, Math.max(0.02, p.dist * 0.01), p.dist * 40);
    fog.near = p.dist * CFG.fog.near; fog.far = p.dist * CFG.fog.far;
  }
  const glide = (a, b, p) => view(mix(a, b, K.ease(p)));
  // walk the camera along the line from year a to year b over p 0..1; returns the year reached
  function walk(a, b, p) {
    const y = K.lerp(a, b, K.ease(p));
    view(walkShot(y));
    return y;
  }

  function draw(T) {
    pillarGlow.material.opacity = 0.75 + 0.25 * Math.sin(T * 2.4);
    pinGlow.material.opacity = 0.75 + 0.25 * Math.sin(T * 3.1 + 1);
    moon.rotation.y = T * 0.15;
    R.render(scene, camera);
  }

  // ---------- 2D annotations ----------
  const visible = p => p.clone().sub(camera.position).dot(camera.getWorldDirection(V([0, 0, 0]))) > 0;
  // a label stack above a world point, kept inside the frame
  function tag(p, lines, alpha) {
    if (alpha <= 0 || !visible(p)) return;
    const L = CFG.label, [x, y] = project(p), half = Math.max(...lines.map(([text, font]) => K.measure(text, font))) / 2;
    const lx = K.clamp(x, L.edge + half, K.W - L.edge - half);
    lines.forEach(([text, font, color], i) => K.text(text, lx, y - L.gap - (lines.length - 1 - i) * L.line, { font, color, alpha }));
  }
  // a label to the left of a world point on the straight-down view, with a short leader
  function sideTag(p, lines, alpha) {
    if (alpha <= 0) return;
    const L = CFG.label, [x, y] = project(p), tx = x - L.side;
    K.leader(x, y, tx + 12, y, alpha);
    lines.forEach(([text, font, color], i) => K.text(text, tx, y + (i - (lines.length - 1) / 2) * L.line,
      { font, color, alpha, align: "right", scale: Math.min(1, (tx - L.edge) / K.measure(text, font)) }));
  }
  // a vertical bracket to the right of world points a and b, text beside it; it draws itself
  // from a toward b as `grow` goes 0..1 (by default in step with its alpha)
  function bracket(a, b, text, alpha, color = "highlight", grow = alpha) {
    if (alpha <= 0) return;
    const [ax, ay] = project(a), [bx, by] = project(b), B = CFG.bracket, c = K.ctx;
    const x = Math.max(ax, bx) + B.gap, yb = K.lerp(ay, by, K.easeOut(grow));
    c.save(); c.globalAlpha = Math.min(1, alpha * 2); c.strokeStyle = K.color(color); c.lineWidth = B.width;
    c.beginPath(); c.moveTo(x, ay); c.lineTo(x, yb);
    c.moveTo(x - B.tick, ay); c.lineTo(x + B.tick, ay); c.moveTo(x - B.tick, yb); c.lineTo(x + B.tick, yb);
    c.stroke(); c.restore();
    if (!text) return;
    const tx = x + B.textGap, room = K.W - CFG.label.edge - tx;
    K.text(text, tx, (ay + by) / 2, { font: "title", color, alpha: K.seg(alpha, 0.6, 1), align: "left",
      scale: Math.min(1, room / K.measure(text, "title")) });
  }
  // dates every few centuries beside the line, faded with distance in the low shots
  function tickLabels(alpha) {
    if (alpha <= 0) return;
    const T = CFG.tickLabel, every = CFG.ticks.every * 100;
    for (const c of centuries()) {
      if (c % every !== 0) continue;
      const p = V([T.side, 0, zOf(c)]), d = camera.position.distanceTo(p);
      if (!visible(p) || d > T.maxDist) continue;
      const [x, y] = project(p);
      K.text(yearLabel(c), x, y, { font: T.font, color: T.color, align: "right", alpha: alpha * (1 - K.seg(d, T.maxDist * 0.6, T.maxDist)) });
    }
  }
  const counter = (year, alpha) => K.text(yearLabel(Math.round(year) || 1), K.W / 2, K.H * CFG.counter.y,
    { font: "stat", color: "highlight", alpha });
  const name = key => D.labels[key];
  function overviewTags(alpha, keys) {
    for (const key of keys) sideTag(at3(key), [[name(key), "label", "text"], [dated(key), "small", "label"]], alpha);
  }

  // ---------- scenes ----------
  window.SCENES = {
    // Cleopatra lived closer to you than to the building of the Great Pyramid. But how? It was over 2,000 years old before she was born.
    hook(t, sc, T) {
      const tc = at(sc, "closer", 0.7), ty = at(sc, "you", 1.3), tb = at(sc, "building", 2.0), tp = at(sc, "Pyramid.", 3.0);
      const th = at(sc, "how?", 4.0), to = at(sc, "2,000", 5.6);
      const land = tb + 0.4;
      if (t < land) glide(cleoShot(), overviewShot(), K.seg(t, tc - 0.3, land));
      else view(overviewShot(K.seg(t, land, sc.duration)));
      showBand(0); showPin(1);
      draw(T);
      const ov = K.seg(t, land - 0.5, land);
      tag(V([0, CFG.pillar.height, zOf(Y().cleopatra)]), [[D.labels.cleopatraName, "title", "highlight"]], 1 - ov);
      overviewTags(ov, ["pyramid", "cleopatra", "today"]);
      bracket(at3("cleopatra"), at3("today"), "", K.seg(t, land - 0.2, land + 0.4), "accent");
      bracket(at3("pyramid"), at3("cleopatra"), "", K.seg(t, tp, tp + 0.6));
      K.text("?", K.W / 2, K.H * CFG.ask.y, { font: "stat", color: "highlight", alpha: K.seg(t, th - 0.1, th + 0.2) * (1 - K.seg(t, to - 0.3, to)) });
      K.pill(D.labels.oldBefore, K.W / 2, K.H * CFG.ask.y, { font: "label", alpha: K.seg(t, to - 0.1, to + 0.2) });
    },

    // About 4,500 years ago, Egypt finishes the Great Pyramid.
    pyramid(t, sc, T) {
      const ta = at(sc, "4,500", 0.4), tg = at(sc, "Great", 2.6);
      glide(overviewShot(1), pyramidShot(), K.seg(t, 0, ta + 1.0));
      showBand(0); showPin(1);
      draw(T);
      const out = 1 - K.seg(t, 0, CFG.fadeOut);              // the hook's annotations leave as the camera dives
      overviewTags(out, ["pyramid", "cleopatra", "today"]);
      bracket(at3("cleopatra"), at3("today"), "", out, "accent", 1);
      bracket(at3("pyramid"), at3("cleopatra"), "", out, "highlight", 1);
      const top = V([0, CFG.pyramid.height, zOf(Y().pyramid)]);
      K.text(`${D.labels.about}${group(rounded(yearsBetween(Y().pyramid, Y().today), D.agoRound))} ${D.labels.ago}`, K.W / 2, K.H * CFG.counter.y, { font: "title", color: "highlight", alpha: K.seg(t, ta - 0.1, ta + 0.2) });
      tag(top, [[name("pyramid"), "title", "highlight"], [dated("pyramid"), "label", "text"]], K.seg(t, tg - 0.2, tg + 0.2));
    },

    // Woolly mammoths were still alive then, on an Arctic island.
    mammoth(t, sc, T) {
      const tw = at(sc, "Woolly", 0.2), ta = at(sc, "alive", 1.4), ti = at(sc, "Arctic", 2.4);
      glide(pyramidShot(), mammothShot(), K.seg(t, 0, ta + 0.6));
      showBand(K.ease(K.seg(t, tw, ta + 0.4))); showPin(1);
      draw(T);
      const end = V([CFG.mammoth.x, 0, zOf(mammothEnd())]);
      tag(end, [[name("mammoth"), "title", "accent"], [D.labels.mammothNote, "label", "text"]], K.seg(t, ti - 0.3, ti + 0.1));
      tag(V([0, CFG.pyramid.height, zOf(Y().pyramid)]), [[name("pyramid"), "label", "highlight"]], 1 - K.seg(t, ti - 0.6, ti - 0.3));
    },

    // Each tick here is 1 century. Walk about 2,500 years, and Cleopatra dies, in 30 BC.
    walk(t, sc, T) {
      const tt = at(sc, "tick", 0.3), tw = at(sc, "Walk", 2.0), tc = at(sc, "Cleopatra", 4.4), td = at(sc, "30", 5.6);
      const into = K.seg(t, 0, tw);
      let year = Y().pyramid;
      if (into < 1) glide(mammothShot(), walkShot(year), into);
      else year = walk(Y().pyramid, Y().cleopatra, K.seg(t, tw, tc + 0.4));
      showBand(1); showPin(1);
      draw(T);
      tickLabels(1);
      K.pill(D.labels.century, K.W / 2, K.H * CFG.counter.y, { font: "label", alpha: K.seg(t, tt - 0.1, tt + 0.2) * (1 - K.seg(t, tw - 0.2, tw)) });
      counter(year, K.seg(t, tw - 0.1, tw + 0.2));
      tag(V([0, CFG.pillar.height, zOf(Y().cleopatra)]), [[name("cleopatra"), "title", "highlight"], [dated("cleopatra"), "label", "text"]],
        K.seg(t, td - 0.2, td + 0.2));
    },

    // Apollo 11 lands on the Moon in 1969: under 2,000 years after her.
    moon(t, sc, T) {
      const tm = at(sc, "Moon", 1.2), ty = at(sc, "1969:", 2.0), tu = at(sc, "under", 3.0);
      const year = walk(Y().cleopatra, Y().moon, K.seg(t, 0.1, ty + 0.3));
      showBand(1); showPin(0);
      const grow = K.easeBack(K.seg(t, tm - CFG.moon.grow, tm));
      moon.scale.setScalar(Math.max(1e-3, grow));
      draw(T);
      moon.scale.setScalar(1);
      tickLabels(1);
      counter(year, 1);
      K.pill(`${group(yearsBetween(Y().cleopatra, Y().moon))} ${D.labels.after}`, K.W / 2, K.H * CFG.counter.pillY, { font: "label", alpha: K.seg(t, tu - 0.1, tu + 0.2) });
      tag(V([0, CFG.moon.lift + CFG.moon.radius, zOf(Y().moon)]), [[name("moon"), "title", "text"], [dated("moon"), "label", "label"]],
        K.seg(t, ty - 0.2, ty + 0.2));
    },

    // Today, you are just over 2,000 years from her. She was about 2,500 from the pyramid.
    today(t, sc, T) {
      const tt = at(sc, "Today,", 0.1), ty = at(sc, "2,000", 1.6), ts = at(sc, "She", 3.4), tp = at(sc, "2,500", 4.4);
      const arrive = K.seg(t, 0, tt + 0.5);
      if (arrive < 1) walk(Y().moon, Y().today, arrive);
      else if (t < ty - 0.2) glide(walkShot(Y().today), overviewShot(), K.seg(t, tt + 0.5, ty - 0.2));
      else view(overviewShot(K.seg(t, ty - 0.2, sc.duration)));
      showBand(1); showPin(K.seg(t, tt, tt + CFG.pin.grow));
      draw(T);
      const ov = K.seg(t, ty - 0.8, ty - 0.2);
      counter(Y().today, 1 - ov);
      overviewTags(ov, ["pyramid", "cleopatra", "today"]);
      bracket(at3("cleopatra"), at3("today"), span("cleopatra", "today"), K.seg(t, ty - 0.2, ty + 0.6), "accent");
      bracket(at3("pyramid"), at3("cleopatra"), span("pyramid", "cleopatra"), K.seg(t, Math.min(ts + 0.3, tp - 0.2), tp + 0.4));
    },

    // To her, the pyramid was already ancient. So ancient that
    loop(t, sc, T) {
      const ts = at(sc, "So", 2.2);
      glide(overviewShot(1), cleoShot(), K.seg(t, ts - 0.4, sc.duration));
      showBand(1, 1 - K.seg(t, ts - 0.4, ts + 0.4)); showPin(1);
      draw(T);
      const ov = 1 - K.seg(t, ts - 0.4, ts);
      overviewTags(ov, ["pyramid", "cleopatra", "today"]);
      bracket(at3("cleopatra"), at3("today"), span("cleopatra", "today"), ov, "accent", 1);
      bracket(at3("pyramid"), at3("cleopatra"), span("pyramid", "cleopatra"), ov, "highlight", 1);
      tag(V([0, CFG.pillar.height, zOf(Y().cleopatra)]), [[D.labels.cleopatraName, "title", "highlight"]], K.seg(t, sc.duration - 0.8, sc.duration - 0.2));
    },
  };
})();
