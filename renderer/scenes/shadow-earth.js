// 3D overlay for "how Eratosthenes measured the Earth with a shadow": the globe with a ship's
// route around it and the years counting back from 1522, a push into Egypt, then a side-on cut
// through the planet with the Sun straight above Syene. Parallel rays fall on a stick at Syene
// (no shadow) and one at Alexandria (a short shadow); the shadow's angle reappears at Earth's
// centre as one slice of the circle, 50 slices go round, and his range in kilometers is drawn as a
// band that holds the real Earth. Ends back on the opening pose, so the video loops. Places,
// angles, distances and labels come from topic.json data; poses, look and timing live in CFG.
"use strict";
(() => {
  const CFG = {
    exposure: 1.0,
    earth: { segments: 128, atmosphere: 1.025 },
    look: { nightGain: 0.55, oceanShine: 0.5, rim: 0.8, cloudOpacity: 0.3, haze: [0.01, 0.025, 0.06] },
    stars: { count: 1500, seed: 29, radius: 300, size: 0.9, brightness: 0.5 },
    clip: { nearShare: 0.5, minNear: 0.001, far: 400 },
    // camera poses in the diagram frame [towards the Sun, along the arc to Alexandria, sideways]:
    // the aim point is an anchor plus `offset`, the eye sits `dist` away along `dir`, and `height`
    // is how many Earth radii the screen spans top to bottom at the aim point
    pose: {
      hookA: { on: "centre", offset: [0, -0.15, 0], dir: [0.9, -0.25, 0.35], dist: 4.6, height: 3.9, up: [0, 1, 0] },
      hookB: { on: "centre", offset: [0, -0.12, 0], dir: [0.9, -0.25, 0.35], dist: 4.3, height: 3.6, up: [0, 1, 0] },
      egypt: { on: "egypt", offset: [0, 0, 0], dir: [0.9, -0.25, 0.35], dist: 1.2, height: 0.8, up: [0, 1, 0] },
      side: { on: "sticks", offset: [0, 0, 0], dir: [0, 0, 1], dist: 40, height: 0.42, up: [1, 0, 0] },
      mid: { on: "sticks", offset: [-0.25, 0, 0], dir: [0, 0, 1], dist: 40, height: 1.1, up: [1, 0, 0] },
      zoomA: { on: "alexTop", offset: [0, 0, 0], dir: [0, 0, 1], dist: 40, height: 0.16, up: [1, 0, 0] },
      centre: { on: "centre", offset: [0.38, 0.06, 0], dir: [0, 0, 1], dist: 40, height: 1.75, up: [1, 0, 0] },
      whole: { on: "centre", offset: [-0.18, 0, 0], dir: [0, 0, 1], dist: 40, height: 4.5, up: [1, 0, 0] },
    },
    fly: 1.4,                                     // seconds a camera move between poses takes
    stick: { height: 0.06, width: 0.0028, minPx: 4, maxPx: 16, color: "#e8c27a", grow: 0.5,
             zoomAt: 0.6 },                       // the close-up on Alexandria aims this far up its stick
    shadow: { fill: 0.55, edge: 0.85, color: "#000", labelGap: 1.6 },   // labelGap: pill gaps below the tip
    rays: { spacing: 0.01, top: 3, minPx: 40, fadePx: 40, width: 2, alpha: 0.28, dash: [26, 34], speed: 260,
            color: "255,214,120", hot: 4 },
    sunGlow: { y: -260, radius: 1000, alpha: 0.5, color: "255,200,110" },
    ring: { radius: 1.08, normal: [0.35, 1, 0.45], width: 4, dash: [16, 12], samples: 240, ship: 9 },
    marker: { dot: 9, ring: 22, line: 3 },
    cityStagger: 0.4,                             // seconds between the two cities' labels
    arcWidth: 6,
    arcSamples: 48,
    radii: { width: 3, dash: [14, 10] },
    curveSpan: 25,                                // degrees of curved ground lit either side of the cities
    // the angle at the stick's top (radius in px, label right of the ray at `labelAt` of the radius)
    // and at Earth's centre (label `centreR` Earth radii up the slice)
    angle: { r: 430, line: 4, labelAt: 0.75, labelDx: 36, fill: "rgba(255,216,77,0.5)", centreR: 0.2, centreLabelDx: 70,
             fractionDx: 120, fractionDy: 90 },
    extend: 2,                                    // seconds the stick lines take to reach the centre
    slices: { sweep: 1.7, fill: ["rgba(255,216,77,0.34)", "rgba(255,216,77,0.16)"], edge: "rgba(255,216,77,0.7)", line: 2 },
    band: { fill: "rgba(255,216,77,0.32)", edge: "rgba(255,216,77,0.85)", line: 3, samples: 180 },
    realRing: { line: 6 },
    veil: 0.5,                                    // darkening over the globe while the geometry inside is drawn
    pop: 0.3,
    fade: 0.3,
    stat: { y: 220, kickerGap: 95 },
    kicker: { y: 200, pillDy: 40 },               // pillDy: a pill in the kicker's place sits this much lower
    range: { y: 230, noteGap: 70 },
    pillGap: 110,
    pillHalf: 31,                                 // half a pill's height (style.pill.height): where a leader stops
    stickLabelGap: 70,
    stadiaGap: 90,
    noScaleY: 1385,
    realDx: 300,
  };
  let K, D, R, space, camera, syncAir, F, view;
  const { V } = SPACE;
  const deg = THREE.MathUtils.degToRad;

  // ---------- geometry from the data (Earth radius = 1) ----------
  const L = () => D.labels;
  const theta = () => deg(D.angleDeg);
  const group = n => Math.round(n).toLocaleString("en-US");
  const roundTo = (v, step) => Math.round(v / step) * step;
  const kmRange = () => D.stadionM.map(m => (D.resultStadia * m) / 1000);

  // the diagram frame: up towards the Sun (straight above Syene), along the great circle towards
  // Alexandria, sideways out of that plane (the side-on camera looks back along it)
  function frames() {
    const C = D.cities, up = SPACE.surface(C.syene.lat, C.syene.lon), alex = SPACE.surface(C.alexandria.lat, C.alexandria.lon);
    const along = alex.clone().sub(up.clone().multiplyScalar(up.dot(alex))).normalize();
    return { up, along, side: along.clone().cross(up), alex };
  }
  const inFrame = ([u, a, s]) => F.up.clone().multiplyScalar(u).add(F.along.clone().multiplyScalar(a)).add(F.side.clone().multiplyScalar(s));
  // a point in the diagram plane: `a` radians from Syene towards Alexandria, `r` Earth radii out
  const onArc = (a, r = 1) => F.up.clone().multiplyScalar(Math.cos(a) * r).add(F.along.clone().multiplyScalar(Math.sin(a) * r));
  const syene = () => onArc(0);
  const alexandria = () => onArc(theta());
  const stickTop = (base, grow = 1) => base.clone().multiplyScalar(1 + CFG.stick.height * grow);
  const anchors = {
    centre: () => V([0, 0, 0]),
    egypt: () => F.up.clone().add(F.alex).normalize(),
    sticks: () => onArc(theta() / 2, 1 + CFG.stick.height / 2),
    alexTop: () => onArc(theta(), 1 + CFG.stick.height * CFG.stick.zoomAt),
  };

  function resolve(p) {
    const target = anchors[p.on]().add(inFrame(p.offset)), dir = inFrame(p.dir).normalize();
    return { eye: target.clone().add(dir.multiplyScalar(p.dist)), target, up: inFrame(p.up).normalize(),
             fov: THREE.MathUtils.radToDeg(2 * Math.atan(p.height / 2 / p.dist)) };
  }
  const P = name => resolve(CFG.pose[name]);
  const move = (a, b, t, start = 0) => SPACE.blendPose(P(a), P(b), K.ease(K.seg(t, start, start + CFG.fly)));

  // ---------- setup ----------
  function buildSpace() {
    ({ R, scene: space, camera } = SPACE.world(K, { fov: 30, exposure: CFG.exposure }));
    const sunDir = F.up.clone();
    const earthMat = SPACE.earthMaterial(K, R, CFG.look, sunDir);
    const p = SPACE.planetWithAir(earthMat, SPACE.atmosphereMaterial(sunDir, CFG.earth.atmosphere), CFG.earth.atmosphere, CFG.earth.segments);
    syncAir = p.sync;
    space.add(p.body, p.air, SPACE.starField(K, CFG.stars));
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    F = frames();
    buildSpace();
  };

  // ---------- drawing helpers ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const pop = (t, tw) => K.seg(t, tw - 0.1, tw - 0.1 + CFG.pop);
  const out = (t, sc) => 1 - K.seg(t, sc.duration - CFG.fade, sc.duration);
  const scr = v => SPACE.project(K, camera, v);
  const ppu = () => K.H / view.height;            // screen pixels per Earth radius at the aim point
  const sideness = () => K.clamp(camera.up.dot(F.up));

  function spaceFrame(pose) {
    view = { ...pose, height: 2 * pose.eye.distanceTo(pose.target) * Math.tan(deg(pose.fov) / 2) };
    SPACE.aimCamera(camera, pose);
    const d = pose.eye.length();
    SPACE.clip(camera, Math.max(CFG.clip.minNear, (d - 1) * CFG.clip.nearShare), d + CFG.clip.far);
    syncAir();
    R.render(space, camera);
  }

  function stroke(points, { color, width = 3, alpha = 1, dash = null, offset = 0, cap = "round" }) {
    if (alpha <= 0 || points.length < 2) return;
    const c = K.ctx;
    c.save(); c.globalAlpha = Math.min(1, alpha); c.strokeStyle = color; c.lineWidth = width; c.lineCap = cap; c.lineJoin = "round";
    if (dash) { c.setLineDash(dash); c.lineDashOffset = offset; }
    c.beginPath(); points.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.stroke(); c.restore();
  }
  function fill(points, color, alpha = 1, rule = "nonzero", breaks = []) {
    if (alpha <= 0) return;
    const c = K.ctx;
    c.save(); c.globalAlpha = Math.min(1, alpha); c.fillStyle = color; c.beginPath();
    points.forEach(([x, y], i) => (i === 0 || breaks.includes(i) ? c.moveTo(x, y) : c.lineTo(x, y)));
    c.fill(rule); c.restore();
  }
  const arc = (a0, a1, r = 1, n = CFG.arcSamples) => Array.from({ length: n + 1 }, (_, i) => scr(onArc(K.lerp(a0, a1, i / n), r)));
  const wedge = (a0, a1, r = 1) => [scr(V([0, 0, 0])), ...arc(a0, a1, r)];

  function stat(value, kicker, alpha) {
    const S = CFG.stat;
    K.text(value, K.W / 2, S.y, { font: "stat", color: "highlight", alpha });
    if (kicker) K.text(kicker, K.W / 2, S.y + S.kickerGap, { font: "kicker", alpha });
  }
  const kicker = (str, alpha) => K.text(str, K.W / 2, CFG.kicker.y, { font: "kicker", color: "label", alpha });

  // a pill above (gap > 0) or below (gap < 0) a point, with a leader down to it
  function callout(str, [x, y], alpha, { color = "text", gap = CFG.pillGap } = {}) {
    if (alpha <= 0) return;
    K.leader(x, y, x, y - gap + Math.sign(gap) * CFG.pillHalf, alpha);
    K.pill(str, x, y - gap, { alpha, color, font: "label", scale: 0.85 + 0.15 * K.easeBack(alpha) });
  }

  function marker([x, y], alpha) {
    if (alpha <= 0) return;
    const M = CFG.marker, c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.fillStyle = K.color("highlight"); c.strokeStyle = K.color("highlight"); c.lineWidth = M.line;
    c.beginPath(); c.arc(x, y, M.dot, 0, Math.PI * 2); c.fill();
    c.beginPath(); c.arc(x, y, M.ring, 0, Math.PI * 2); c.stroke(); c.restore();
  }

  // ---------- the hook: a route around the globe, then the years back to the measurement ----------
  function hidden(p) {
    const d = p.clone().sub(camera.position), len = d.length(); d.normalize();
    const b = camera.position.dot(d), disc = b * b - (camera.position.lengthSq() - 1), near = -b - Math.sqrt(Math.max(disc, 0));
    return disc > 0 && near > 0 && near < len;
  }
  // the ship's route: a ring over the globe, drawn up to `progress`, hidden where Earth is in front
  function route(progress, alpha) {
    if (alpha <= 0 || progress <= 0) return;
    const G = CFG.ring, n = inFrame(G.normal).normalize();
    const u = V([0, 1, 0]).cross(n).normalize(), w = n.clone().cross(u);
    const runs = [[]], last = Math.round(G.samples * progress);
    let head = null;
    for (let i = 0; i <= last; i++) {
      const a = (i / G.samples) * Math.PI * 2;
      const p = u.clone().multiplyScalar(Math.cos(a) * G.radius).add(w.clone().multiplyScalar(Math.sin(a) * G.radius));
      if (hidden(p)) { if (runs[runs.length - 1].length) runs.push([]); head = null; continue; }
      head = scr(p); runs[runs.length - 1].push(head);
    }
    runs.forEach(r => stroke(r, { color: K.color("text"), width: G.width, alpha, dash: G.dash }));
    if (head && progress < 1) {
      const c = K.ctx;
      c.save(); c.globalAlpha = alpha; c.fillStyle = K.color("highlight");
      c.beginPath(); c.arc(head[0], head[1], G.ship, 0, Math.PI * 2); c.fill(); c.restore();
    }
  }
  // both cities at their real places on the map, labelled
  function cities(alexAlpha, syeneAlpha) {
    const C = D.cities, al = scr(SPACE.surface(C.alexandria.lat, C.alexandria.lon)), sy = scr(SPACE.surface(C.syene.lat, C.syene.lon));
    marker(al, alexAlpha); callout(L().alexandria, al, alexAlpha);
    marker(sy, syeneAlpha); callout(L().syene, sy, syeneAlpha, { gap: -CFG.pillGap });
  }
  const yearText = y => (Math.round(y) > 0 ? String(Math.round(y)) : `${Math.max(1, -Math.round(y))} ${L().bc}`);

  // ---------- the side-on diagram ----------
  // a ray's level: how many times every other ray can be dropped before this one goes
  const level = i => (i === 0 ? Infinity : Math.log2(Math.abs(i) & -Math.abs(i)));
  // parallel rays falling from the Sun, thinned out as the camera pulls back (a ray stays while its
  // gap to the next ray kept on screen is wide enough), each stopped by a stick or the ground
  function rays(T, alpha, grows) {
    const Y = CFG.rays, gap = Y.spacing * ppu(), n = Math.floor(1 / Y.spacing);
    for (let i = -n; i <= n; i++) {
      const x = i * Y.spacing, kept = gap * 2 ** level(i);
      const a = alpha * K.clamp((kept - Y.minPx) / Y.fadePx);
      if (a <= 0 || Math.abs(x) >= 1) continue;
      ray(T, x, a, grows, Y.width, `rgba(${Y.color},1)`);
    }
  }
  function rayEnd(x, grows) {
    if (Math.abs(x) < 1e-9) return stickTop(syene(), grows.s);
    const sa = Math.sin(theta()), s = x / sa;                // where it would meet Alexandria's stick
    if (grows.a > 0 && s >= 1 && s <= 1 + CFG.stick.height * grows.a) return alexandria().multiplyScalar(s);
    return F.along.clone().multiplyScalar(x).add(F.up.clone().multiplyScalar(Math.sqrt(1 - x * x)));
  }
  function ray(T, x, alpha, grows, width, color) {
    const Y = CFG.rays, a = scr(F.along.clone().multiplyScalar(x).add(F.up.clone().multiplyScalar(Y.top))), b = scr(rayEnd(x, grows));
    stroke([a, b], { color, width, alpha: alpha * Y.alpha });
    stroke([a, b], { color, width, alpha, dash: Y.dash, offset: -T * Y.speed, cap: "butt" });
  }
  // the ray that just clears the top of Alexandria's stick, and where it lands
  const grazeX = () => (1 + CFG.stick.height) * Math.sin(theta());
  const shadowTip = () => F.along.clone().multiplyScalar(grazeX()).add(F.up.clone().multiplyScalar(Math.sqrt(1 - grazeX() ** 2)));

  function stick(base, grow) {
    if (grow <= 0) return;
    const S = CFG.stick, w = K.clamp(S.width * ppu(), S.minPx, S.maxPx);
    stroke([scr(base), scr(stickTop(base, K.easeBack(grow)))], { color: S.color, width: w });
  }

  function shadow(alpha) {
    if (alpha <= 0) return;
    const base = scr(alexandria()), top = scr(stickTop(alexandria())), tip = scr(shadowTip());
    const S = CFG.shadow, st = CFG.stick;
    fill([base, top, tip], S.color, S.fill * alpha);
    stroke([base, tip], { color: S.color, width: K.clamp(st.width * ppu(), st.minPx, st.maxPx), alpha: S.edge * alpha });
  }

  // the angle between the stick and the sunlight at the top of Alexandria's stick
  function topAngle(alpha) {
    if (alpha <= 0) return;
    const A = CFG.angle, v = stickTop(alexandria()), [vx, vy] = scr(v);
    const dirAt = d => { const [x, y] = scr(v.clone().add(d.clone().multiplyScalar(0.01))); return Math.atan2(y - vy, x - vx); };
    const a1 = dirAt(alexandria().negate()), a2 = dirAt(F.up.clone().negate()), c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.fillStyle = A.fill; c.strokeStyle = K.color("highlight"); c.lineWidth = A.line;
    c.beginPath(); c.moveTo(vx, vy); c.arc(vx, vy, A.r, Math.min(a1, a2), Math.max(a1, a2)); c.closePath(); c.fill();
    c.beginPath(); c.arc(vx, vy, A.r, Math.min(a1, a2), Math.max(a1, a2)); c.stroke(); c.restore();
    const right = Math.abs(Math.cos(a1)) > Math.abs(Math.cos(a2)) ? a2 : a1;     // the edge nearer vertical
    K.text(`${D.angleDeg}${L().degrees}`, vx + Math.cos(right) * A.r * A.labelAt + A.labelDx, vy + Math.sin(right) * A.r * A.labelAt,
           { font: "title", color: "highlight", alpha, align: "left" });
  }

  // dashed lines from both stick tops down through the ground towards Earth's centre
  function radii(progress, alpha) {
    for (const base of [syene(), alexandria()]) {
      const top = stickTop(base), end = top.clone().multiplyScalar(1 - K.ease(progress));
      stroke([scr(top), scr(end)], { color: K.color("label"), width: CFG.radii.width, alpha, dash: CFG.radii.dash });
    }
  }

  function centreAngle(alpha, label = alpha) {
    if (alpha <= 0) return;
    fill(wedge(0, theta()), CFG.angle.fill, alpha);
    const A = CFG.angle, [x, y] = scr(onArc(theta() / 2, A.centreR));
    K.text(`${D.angleDeg}${L().degrees}`, x + A.centreLabelDx, y, { font: "title", color: "highlight", alpha: label, align: "left" });
  }

  function veil(alpha) {
    if (alpha <= 0) return;
    const [x, y] = scr(V([0, 0, 0])), r = SPACE.screenRadius(K, camera, V([0, 0, 0]), 1), c = K.ctx;
    c.save(); c.globalAlpha = alpha * CFG.veil; c.fillStyle = "#000"; c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill(); c.restore();
  }

  function sunGlow(alpha) {
    if (alpha <= 0) return;
    const G = CFG.sunGlow, c = K.ctx, g = c.createRadialGradient(K.W / 2, G.y, 0, K.W / 2, G.y, G.radius);
    g.addColorStop(0, `rgba(${G.color},${G.alpha * alpha})`); g.addColorStop(1, `rgba(${G.color},0)`);
    c.save(); c.globalCompositeOperation = "lighter"; c.fillStyle = g; c.fillRect(0, 0, K.W, G.y + G.radius); c.restore();
  }

  function slices(count, alpha) {
    const S = CFG.slices, a = theta();
    for (let k = 1; k < count; k++) {
      const pts = wedge(k * a, (k + 1) * a, 1);
      fill(pts, S.fill[k % 2], alpha);
      stroke(pts.slice(1), { color: S.edge, width: S.line, alpha });
    }
  }

  function band(alpha) {
    if (alpha <= 0) return;
    const B = CFG.band, [r1, r2] = kmRange().map(km => km / D.earthCircumferenceKm), n = B.samples;
    const outer = arc(0, Math.PI * 2, r2, n), inner = arc(0, Math.PI * 2, r1, n);
    fill([...outer, ...inner.reverse()], B.fill, alpha, "evenodd", [outer.length]);
    stroke(arc(0, Math.PI * 2, r2, n), { color: B.edge, width: B.line, alpha });
    stroke(arc(0, Math.PI * 2, r1, n), { color: B.edge, width: B.line, alpha });
  }

  // the whole side-on picture: rays, sticks, shadow and labels, each with its own visibility
  function diagram(T, v) {
    const grows = { s: v.stickS || 0, a: v.stickA || 0 }, hot = K.color("highlight"), light = sideness() * (v.rays ?? 1);
    sunGlow(light);
    veil(v.veil || 0);
    rays(T, light, grows);
    if (v.hotS) ray(T, 0, v.hotS, grows, CFG.rays.hot, hot);
    if (v.hotA) ray(T, grazeX(), v.hotA, grows, CFG.rays.hot, hot);
    shadow(v.shadow || 0);
    stick(syene(), v.stickS || 0);
    stick(alexandria(), v.stickA || 0);
    const names = v.names || 0, lift = CFG.stickLabelGap;
    if (names > 0) {
      const [sx, sy] = scr(stickTop(syene())), [ax, ay] = scr(stickTop(alexandria()));
      K.pill(L().syene, sx, sy - lift, { alpha: names * K.clamp(v.stickS || 0), font: "label" });
      K.pill(L().alexandria, ax, ay - lift, { alpha: names * K.clamp(v.stickA || 0), font: "label" });
    }
    K.text(L().notToScale, K.W / 2, CFG.noScaleY, { font: "small", color: "label", alpha: (v.noScale || 0) * sideness() });
  }

  // ---------- scenes ----------
  window.SCENES = {
    // Nobody sailed around your planet until 1522. But long before, a stick and its shadow measured it.
    hook(t, sc) {
      const tb = at(sc, "before,", sc.duration * 0.55), ts = at(sc, "stick", sc.duration * 0.65);
      const pose = t < tb ? SPACE.blendPose(P("hookA"), P("hookB"), K.ease(K.seg(t, 0, tb))) : move("hookB", "egypt", t, tb);
      spaceFrame(pose);
      const t1 = at(sc, "1522.", sc.duration * 0.4), tsail = at(sc, "sailed", 0.8);
      route(K.ease(K.seg(t, tsail, t1 + 0.2)), 1 - K.seg(t, tb, tb + 0.5));
      const y = K.lerp(D.years.sailed, D.years.measured, K.ease(K.seg(t, tb, tb + 1.1)));
      stat(yearText(y), t < tb ? L().sailed : L().measured, pop(t, t1) * out(t, sc));
      cities(pop(t, ts), pop(t, ts + CFG.cityStagger));
    },

    // At noon on the longest day, sticks in southern Egypt cast no shadow.
    south(t, sc) {
      const tn = at(sc, "noon", 0.2), tk = at(sc, "sticks", 1.8), tz = at(sc, "no", sc.duration * 0.75);
      spaceFrame(move("egypt", "side", t, tn));
      const a = 1 - K.seg(t, tn, tn + CFG.fly * 0.4);
      cities(a, a);
      const grow = K.seg(t, tk - 0.1, tk - 0.1 + CFG.stick.grow);
      diagram(t + sc.start, { stickS: grow, hotS: pop(t, tz), names: 1, noScale: grow });
      kicker(L().solstice, pop(t, tn) * out(t, sc));
      if (t > tz - 0.1) callout(L().noShadow, scr(syene()), pop(t, tz), { color: "highlight", gap: -CFG.pillGap });
    },

    // In Alexandria, 5,000 stadia north, Eratosthenes saw a stick cast one.
    north(t, sc) {
      spaceFrame(P("side"));
      const ta = at(sc, "Alexandria,", 0.3), td = at(sc, "5,000", 1.2), te = at(sc, "Eratosthenes", 2.7), tc = at(sc, "cast", sc.duration * 0.8);
      const grow = K.seg(t, ta, ta + CFG.stick.grow);
      diagram(t + sc.start, { stickS: 1, stickA: grow, hotS: 1 - 0.5 * K.seg(t, 0, 0.5), hotA: pop(t, tc), shadow: pop(t, tc), names: 1, noScale: 1 });
      const da = pop(t, td);
      stroke(arc(0, theta()), { color: K.color("highlight"), width: CFG.arcWidth, alpha: da });
      const [mx, my] = scr(onArc(theta() / 2));
      K.pill(`${group(D.distanceStadia)} ${L().stadia}`, mx, my + CFG.stadiaGap, { alpha: da, color: "highlight", font: "label" });
      kicker(L().librarian, pop(t, te));
      if (t > tc - 0.1) callout(L().shadow, scr(shadowTip()), pop(t, tc + 0.2), { gap: -CFG.pillGap * CFG.shadow.labelGap });
    },

    // Sunlight arrives in parallel rays, so that shadow means the ground curves.
    parallel(t, sc) {
      spaceFrame(move("side", "mid", t));
      const tp = at(sc, "parallel", 1.3), ts = at(sc, "shadow", 2.7), tc = at(sc, "curves.", sc.duration * 0.85);
      const bright = 1 + pop(t, tp) * (1 - K.seg(t, ts, ts + 0.5));
      diagram(t + sc.start, { stickS: 1, stickA: 1, rays: bright, hotS: 0.5, hotA: 1, shadow: 1, names: 1 - K.seg(t, 0, 0.4), noScale: 1 });
      K.pill(L().parallel, K.W / 2, CFG.kicker.y + CFG.kicker.pillDy, { alpha: pop(t, tp) * (1 - K.seg(t, tc - 0.3, tc)), color: "highlight", font: "label" });
      const span = deg(CFG.curveSpan), dc = pop(t, tc);
      stroke(arc(-span, theta() + span), { color: K.color("highlight"), width: CFG.arcWidth, alpha: dc });
      const [cx, cy] = scr(onArc(theta() / 2));
      K.pill(L().curves, cx, cy + CFG.stadiaGap, { alpha: dc, color: "highlight", font: "label" });
    },

    // The shadow's angle: 7.2 degrees, 1/50 of a circle.
    angle(t, sc) {
      const tk = at(sc, "7.2", 1.7), tf = at(sc, "1/50", 2.9), tz = Math.max(tk + 0.5, tf - 0.6);
      spaceFrame(t < tz ? move("mid", "zoomA", t) : move("zoomA", "centre", t, tz));
      const reach = K.seg(t, tz, tz + CFG.extend), arrive = K.seg(t, tz + CFG.fly * 0.6, tz + CFG.fly);
      diagram(t + sc.start, { stickS: 1, stickA: 1, hotA: 1, shadow: 1, veil: reach, rays: 1 - 0.5 * reach });
      topAngle(pop(t, tk) * (1 - K.seg(t, tz, tz + CFG.fly * 0.5)));
      radii(reach, K.seg(t, tz, tz + 0.2));
      const c = Math.min(pop(t, tf), arrive);
      centreAngle(c);
      const [x, y] = scr(onArc(theta() / 2, CFG.angle.centreR));
      K.pill(L().fraction, x + CFG.angle.centreLabelDx + CFG.angle.fractionDx, y + CFG.angle.fractionDy, { alpha: c, color: "highlight", font: "label" });
    },

    // So the Earth is 50 times that gap: 250,000 stadia.
    times(t, sc) {
      spaceFrame(move("centre", "whole", t));
      const t5 = at(sc, "50", 1.5), tr = at(sc, "250,000", 3.2), f = K.seg(t, 0, 0.4);
      const sweep = K.ease(K.seg(t, t5, t5 + CFG.slices.sweep)), n = 1 + Math.floor(sweep * (D.slices - 1) + 1e-6);
      diagram(t + sc.start, { stickS: 1, stickA: 1, hotA: 1 - f, shadow: 1 - f, veil: 1, rays: 0.5 * (1 - f) });
      radii(1, 1 - f);
      centreAngle(1, 1 - pop(t, t5));
      slices(n, 1);
      const [x, y] = scr(V([0, 0, 0]));
      K.pill(`${n} ${L().times} ${group(D.distanceStadia)} ${L().stadia}`, x, y, { alpha: pop(t, t5), font: "label" });
      stat(group(D.resultStadia), L().stadia, pop(t, tr));
    },

    // In kilometers, 38,000 to 46,000. The real 40,000 falls inside.
    result(t, sc) {
      spaceFrame(P("whole"));
      const tk = at(sc, "38,000", 1.6), tr = at(sc, "40,000", sc.duration * 0.65), f = 1 - K.seg(t, tk - 0.3, tk + 0.3);
      diagram(t + sc.start, { veil: 1, rays: 0 });
      centreAngle(f, 0);
      slices(D.slices, f);
      stat(group(D.resultStadia), L().stadia, 1 - K.seg(t, tk - 0.4, tk));
      const [lo, hi] = kmRange().map(v => group(roundTo(v, D.round.km))), a = pop(t, tk);
      band(a);
      K.text(`${lo}–${hi} ${L().km}`, K.W / 2, CFG.range.y, { font: "title", color: "highlight", alpha: a * out(t, sc) });
      K.text(`${L().his} · ${L().stadion}`, K.W / 2, CFG.range.y + CFG.range.noteGap, { font: "small", alpha: a * out(t, sc) });
      const b = pop(t, tr);
      stroke(arc(0, Math.PI * 2, 1, CFG.band.samples), { color: K.color("accent"), width: CFG.realRing.line, alpha: b });
      const [rx, ry] = scr(onArc(Math.PI / 2, 1)), real = `${L().real}: ${group(roundTo(D.earthCircumferenceKm, D.round.km))} ${L().km}`;
      const px = rx - CFG.realDx;
      K.leader(rx, ry, px, ry, b * out(t, sc));           // the pill drawn next covers the leader's end
      K.pill(real, px, ry, { alpha: b * out(t, sc), color: "accent", font: "label" });
    },

    // He never had to go around it. And
    loop(t, sc) {
      spaceFrame(SPACE.blendPose(P("whole"), P("hookA"), K.ease(K.seg(t, 0, sc.duration))));
      const f = 1 - K.seg(t, 0, 0.4);
      diagram(t + sc.start, { veil: f, rays: 0 });
      band(f);
    },
  };
})();
