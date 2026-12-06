// 3D overlay for "the fastest pitch ever": a generic ball field at true scale (1 world unit = 1 m,
// home plate's back tip at the origin, the pitcher toward -z), faceless grey mannequins for the
// pitcher and the batter, and the record pitch flying with drag. A time bar shows the flight, a
// slow blink, the swing and what is left to decide. Sizes, speeds and times come from topic.json
// data; camera framing, colours and timing live in CFG.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    sky: { px: 256, stops: [[0, "#2d5f9c"], [0.55, "#8fb6dc"], [1, "#dfe9f1"]] },
    fog: { color: "#cfdde9", near: 45, far: 160 },
    sun: { dir: [-0.5, 0.9, 0.35], power: 2.4, ambient: 0.8, shadow: 2048, area: 14, center: [0, 0, -9] },
    grass: { size: 400, px: 512, stripe: 4, light: [92, 150, 70], dark: [78, 134, 60], grain: 10, rough: 0.95 },
    dirt: { color: 0xb5835a, rough: 1, homeRadius: 3.96, lift: 0.004 },
    chalk: { color: 0xf4f1ea, width: 0.076, lift: 0.006 },
    plate: { color: 0xf7f7f2, lift: 0.01 },
    rubber: { color: 0xf7f7f2, height: 0.03 },
    ball: { px: [512, 256], white: "#f3f0e6", seam: "#c8322b", seamWidth: 10, wave: 0.42, rough: 0.5, spin: 40 },
    person: { color: 0x9aa3ad, rough: 0.6, shoulder: 0.8, hand: 0.36 },   // shoulder height and arm reach, as fractions of height
    pitcher: { height: 1.9, glove: 0.9 },
    batter: { height: 1.85, reach: 1.25 },
    bat: { length: 0.84, radius: [0.033, 0.014], color: 0xc9a06a, hands: [0, 1.05, 0.3],
           ready: [0, 1.0], contact: [1.571, 0.08], finish: [2.8, 0.5] },   // [yaw from pointing at the catcher, lift] (radians)
    drop: 0.65,                                    // share of the ball's fall that curves in late, like gravity
    zone: { width: 0.9, opacity: 0.45, lift: 0.012 },
    // shots: look (aim point, m), dist (m), yaw (radians round from behind home plate), pitch (radians up)
    shot: {
      hookStart: { look: [0, 0.6, -7.5], dist: 16, yaw: 0.22, pitch: 0.42 },
      hookFreeze: { look: [-0.6, 0.3, -3.4], dist: 12.5, yaw: 0.3, pitch: 0.75 },
      overview: { look: [0, 0, -9.2], dist: 31, yaw: 0.35, pitch: 0.95 },
      mound: { look: [0, 0.9, -17.4], dist: 7.5, yaw: 1.35, pitch: 0.3 },
      hand: { look: [0, 1.75, -16.5], dist: 2.2, yaw: 1.45, pitch: 0.1 },
      handWide: { look: [0, 1.3, -16.9], dist: 5.0, yaw: 1.25, pitch: 0.18 },
      catcher: { look: [0, 0.5, -9], dist: 18, yaw: 0.25, pitch: 0.5 },
      batter: { look: [-0.5, 0.9, -1.2], dist: 11, yaw: 1.35, pitch: 0.2 },
      follow: { look: [0, 0, -8.5], dist: 33, yaw: -0.25, pitch: 1.0 },
    },
    colors: { late: "#ff5a4d" },
    slow: 2.2,                                     // seconds a slow-motion replay of the whole pitch lasts
    trail: 0.05,                                   // seconds of flight the ball's trail covers
    ring: { radius: 26, width: 4, pulse: 5 },
    span: { tick: 14, width: 4, gap: 46 },
    bar: { y: 0.12, height: 26, maxS: 0.45, tick: 0.1, labelGap: 46, tickGap: 30 },
    stat: { y: 0.2, pillGap: 100, timerY: 0.64 },   // timerY: where the pitch clock sits, below the pitch
    summary: { y: 0.3, line: 86 },
    pillY: 0.7,
    edge: 70,
  };
  let K, D, R, scene, camera, sunLight, ball, pitcher, batter, batYaw, batTilt, decideZone, lateZone;
  const { V } = SPACE;
  const TAU = Math.PI * 2;

  // ---------- the pitch: speed falls exponentially with distance (quadratic drag) ----------
  const releaseZ = () => -(D.rubberToPlateM - D.extensionM);
  const pathM = () => D.rubberToPlateM - D.extensionM;
  const v0 = () => D.recordKmh / 3.6;
  const drag = () => -Math.log(1 - D.speedLoss) / pathM();
  const flightS = () => (Math.exp(drag() * pathM()) - 1) / (drag() * v0());
  const travelled = t => Math.log(1 + drag() * v0() * K.clamp(t, 0, flightS())) / drag();
  const commitS = () => flightS() - D.swingS;
  const commitOut = () => pathM() - travelled(commitS());        // metres still to go when the swing starts
  function ballAt(t) {
    const s = travelled(t) / pathM(), fall = (1 - CFG.drop) * s + CFG.drop * s * s;
    return V([0, K.lerp(D.releaseHeightM, D.plateHeightM, fall), releaseZ() + travelled(t)]);
  }
  const secs = s => `${s.toFixed(2)} s`;
  const metres = m => `${m.toFixed(m < 10 ? 1 : 2)} m`;

  // ---------- textures ----------
  function canvasTexture(w, h, paint) {
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    paint(cv.getContext("2d"), w, h);
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = R.capabilities.getMaxAnisotropy();
    return tex;
  }
  function skyTexture() {
    return canvasTexture(2, CFG.sky.px, (c, w, h) => {
      const g = c.createLinearGradient(0, 0, 0, h);
      for (const [at, col] of CFG.sky.stops) g.addColorStop(at, col);
      c.fillStyle = g; c.fillRect(0, 0, w, h);
    });
  }
  // mown grass: stripes running toward the pitcher, with a little grain
  function grassTexture() {
    const G = CFG.grass, r = K.rng(5);
    const tex = canvasTexture(G.px, G.px, (c, w, h) => {
      const img = c.createImageData(w, h);
      for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
        const col = i < w / 2 ? G.light : G.dark, n = (r() - 0.5) * G.grain, o = (j * w + i) * 4;
        img.data[o] = col[0] + n; img.data[o + 1] = col[1] + n; img.data[o + 2] = col[2] + n; img.data[o + 3] = 255;
      }
      c.putImageData(img, 0, 0);
    });
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(G.size / (2 * G.stripe), G.size / (2 * G.stripe));
    return tex;
  }
  // a plain ball with its red seam (two lobes winding round it)
  function ballTexture() {
    const B = CFG.ball, [w, h] = B.px;
    return canvasTexture(w, h, (c) => {
      c.fillStyle = B.white; c.fillRect(0, 0, w, h);
      c.strokeStyle = B.seam; c.lineWidth = B.seamWidth; c.setLineDash([B.seamWidth, B.seamWidth * 0.8]);
      c.beginPath();
      for (let i = 0; i <= w; i++) {
        const y = h / 2 + B.wave * h * Math.sin((i / w) * 2 * TAU) * 0.5;
        if (i === 0) c.moveTo(i, y); else c.lineTo(i, y);
      }
      c.stroke();
    });
  }

  // ---------- builders ----------
  const flat = (geo, color, y, rough = 1) => {
    const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color, roughness: rough }));
    m.rotation.x = -Math.PI / 2; m.position.y = y; m.receiveShadow = true;
    return m;
  };
  // the outline of a rectangle in chalk, centre (x, z), size w by d
  function chalkBox(x, z, w, d) {
    const C = CFG.chalk, g = new THREE.Group(), lw = C.width;
    for (const [px, pz, sx, sz] of [[x, z - d / 2, w, lw], [x, z + d / 2, w, lw], [x - w / 2, z, lw, d], [x + w / 2, z, lw, d]]) {
      const m = flat(new THREE.PlaneGeometry(sx, sz), C.color, C.lift); m.position.x = px; m.position.z = pz; g.add(m);
    }
    return g;
  }
  // home plate: a pentagon with its point at the origin (toward the catcher), its flat front edge
  // toward the pitcher
  function homePlate() {
    const w = D.field.plateWidthM, s = new THREE.Shape();
    s.moveTo(0, 0); s.lineTo(w / 2, w / 2); s.lineTo(w / 2, w); s.lineTo(-w / 2, w); s.lineTo(-w / 2, w / 2); s.closePath();
    const m = flat(new THREE.ShapeGeometry(s), CFG.plate.color, CFG.plate.lift, 0.6);
    m.rotation.x = Math.PI / 2;                    // the shape's +y becomes -z: the front edge faces the pitcher
    return m;
  }
  function field() {
    const F = D.field, Di = CFG.dirt, g = new THREE.Group();
    g.add(flat(new THREE.PlaneGeometry(CFG.grass.size, CFG.grass.size), 0xffffff, 0, CFG.grass.rough));
    g.children[0].material.map = grassTexture();
    const home = flat(new THREE.CircleGeometry(Di.homeRadius, 96), Di.color, Di.lift); home.position.z = -D.field.plateWidthM / 2; g.add(home);
    const moundZ = -D.rubberToPlateM + F.rubberBehindMoundM, moundR = F.moundDiameterM / 2;
    const mound = new THREE.Mesh(new THREE.CylinderGeometry(moundR * 0.35, moundR, F.moundHeightM, 96),
      new THREE.MeshStandardMaterial({ color: Di.color, roughness: Di.rough }));
    mound.position.set(0, F.moundHeightM / 2, moundZ); mound.receiveShadow = true; g.add(mound);
    const [rw, rd] = F.rubberM, rubber = new THREE.Mesh(new THREE.BoxGeometry(rw, CFG.rubber.height, rd),
      new THREE.MeshStandardMaterial({ color: CFG.rubber.color, roughness: 0.6 }));
    rubber.position.set(0, F.moundHeightM + CFG.rubber.height / 2, -D.rubberToPlateM - rd / 2); g.add(rubber);
    g.add(homePlate());
    const [bw, bd] = F.boxM, bx = F.plateWidthM / 2 + F.boxGapM + bw / 2;
    for (const k of [-1, 1]) g.add(chalkBox(k * bx, -F.plateWidthM / 2, bw, bd));
    return g;
  }

  // a faceless grey mannequin facing +z; arms hang from shoulder pivots so they can be raised
  // (raise: radians, 0 hanging, PI/2 straight forward)
  function mannequin(height) {
    const s = height, g = new THREE.Group(), mat = new THREE.MeshStandardMaterial({ color: CFG.person.color, roughness: CFG.person.rough });
    const part = (parent, geo, x, y, z = 0) => {
      const m = new THREE.Mesh(geo, mat); m.position.set(x * s, y * s, z * s); m.castShadow = true; parent.add(m); return m;
    };
    part(g, new THREE.SphereGeometry(0.065 * s, 32, 24), 0, 0.925);
    part(g, new THREE.CapsuleGeometry(0.1 * s, 0.22 * s, 8, 24), 0, 0.68);
    for (const k of [-1, 1]) part(g, new THREE.CapsuleGeometry(0.045 * s, 0.4 * s, 8, 16), k * 0.06, 0.27);
    g.userData.arms = [-1, 1].map(k => {
      const pivot = new THREE.Group(); pivot.position.set(k * 0.15 * s, CFG.person.shoulder * s, 0); g.add(pivot);
      part(pivot, new THREE.CapsuleGeometry(0.032 * s, 0.32 * s, 8, 16), 0, -0.19);
      return pivot;
    });
    return g;
  }
  const raise = (person, right, left) => { person.userData.arms[1].rotation.x = -right; person.userData.arms[0].rotation.x = -left; };

  // the bat swings round the batter: yaw turns it about the vertical, tilt lifts its barrel
  function makeBat() {
    const B = CFG.bat, yaw = new THREE.Group(), tilt = new THREE.Group();
    const bat = new THREE.Mesh(new THREE.CylinderGeometry(B.radius[0], B.radius[1], B.length, 24),
      new THREE.MeshStandardMaterial({ color: B.color, roughness: 0.5 }));
    bat.rotation.z = Math.PI / 2; bat.position.x = -B.length / 2; bat.castShadow = true;   // grip at the pivot, barrel along -x
    tilt.add(bat); yaw.add(tilt);
    return { yaw, tilt };
  }
  function makeBatter() {
    const g = mannequin(CFG.batter.height), F = D.field;
    g.position.set(-(F.plateWidthM / 2 + F.boxGapM + F.boxM[0] / 2), 0, -F.plateWidthM / 2);
    g.rotation.y = Math.PI / 2;                   // faces the plate
    raise(g, CFG.batter.reach, CFG.batter.reach);
    const bat = makeBat(); bat.yaw.position.set(...CFG.bat.hands); g.add(bat.yaw);
    batYaw = bat.yaw; batTilt = bat.tilt;
    return g;
  }
  // the pitcher stands so his throwing hand, raised to the release height, is at the release point
  function makePitcher() {
    const P = CFG.pitcher, M = CFG.person, g = mannequin(P.height), reach = M.hand * P.height;
    const drop = D.field.moundHeightM + M.shoulder * P.height - D.releaseHeightM, arm = Math.acos(K.clamp(drop / reach, -1, 1));
    g.position.set(0, D.field.moundHeightM, releaseZ() - reach * Math.sin(arm));
    raise(g, arm, P.glove);
    return g;
  }
  // a strip on the ground along the pitch, from fromZ to toZ
  function zone(color) {
    const Z = CFG.zone, m = new THREE.Mesh(new THREE.PlaneGeometry(Z.width, 1),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(color), transparent: true, opacity: 0, depthWrite: false }));
    m.rotation.x = -Math.PI / 2; m.position.y = Z.lift;
    m.userData.place = (fromZ, toZ) => { m.scale.y = Math.abs(toZ - fromZ); m.position.z = (fromZ + toZ) / 2; };
    scene.add(m);
    return m;
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.01, far: 1000 }));
    R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
    scene.background = skyTexture();
    scene.fog = new THREE.Fog(new THREE.Color(CFG.fog.color), CFG.fog.near, CFG.fog.far);
    const S = CFG.sun;
    sunLight = new THREE.DirectionalLight(0xfff4e2, S.power);
    sunLight.target.position.set(...S.center); sunLight.position.copy(V(S.center)).addScaledVector(V(S.dir).normalize(), 30);
    sunLight.castShadow = true; sunLight.shadow.mapSize.set(S.shadow, S.shadow); sunLight.shadow.bias = -0.0004;
    Object.assign(sunLight.shadow.camera, { left: -S.area, right: S.area, top: S.area, bottom: -S.area, near: 1, far: 80 });
    scene.add(sunLight, sunLight.target, new THREE.HemisphereLight(0xdfeaff, 0x5a6a48, S.ambient));
    ball = new THREE.Mesh(new THREE.SphereGeometry(D.field.ballDiameterM / 2, 48, 32),
      new THREE.MeshStandardMaterial({ map: ballTexture(), roughness: CFG.ball.rough }));
    ball.castShadow = true;
    pitcher = makePitcher(); batter = makeBatter();
    scene.add(field(), ball, pitcher, batter);
    decideZone = zone(K.color("highlight")); lateZone = zone(CFG.colors.late);
    decideZone.userData.place(releaseZ(), -commitOut());
    lateZone.userData.place(-commitOut(), 0);
  };

  // ---------- camera ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const S = CFG.shot;
  function view(p) {
    const target = V(p.look), cp = Math.cos(p.pitch);
    camera.position.copy(target).add(V([Math.sin(p.yaw) * cp, Math.sin(p.pitch), Math.cos(p.yaw) * cp]).multiplyScalar(p.dist));
    camera.up.set(0, 1, 0); camera.lookAt(target);
    SPACE.clip(camera, Math.max(0.01, p.dist * 0.01), p.dist * 40);
  }
  function glide(a, b, p) {
    const k = K.ease(p);
    view({ look: a.look.map((v, i) => K.lerp(v, b.look[i], k)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), k)),
           yaw: K.lerp(a.yaw, b.yaw, k), pitch: K.lerp(a.pitch, b.pitch, k) });
  }

  // ---------- frame state ----------
  // the ball at flight time ft (null: still in the hand), the bat swung by p (0 ready, 0.5 contact,
  // 1 finished), and the two ground zones' opacity
  function pose({ ft = 0, bat = 0, decide = 0, late = 0, T = 0 } = {}) {
    ball.position.copy(ballAt(ft)); ball.rotation.x = -ft * CFG.ball.spin - T;
    const B = CFG.bat, [a, b, p] = bat < 0.5 ? [B.ready, B.contact, bat * 2] : [B.contact, B.finish, bat * 2 - 1];
    batYaw.rotation.y = K.lerp(a[0], b[0], p); batTilt.rotation.z = -K.lerp(a[1], b[1], p);
    decideZone.material.opacity = CFG.zone.opacity * decide; decideZone.visible = decide > 0;
    lateZone.material.opacity = CFG.zone.opacity * late; lateZone.visible = late > 0;
    R.render(scene, camera);
  }
  // flight time for a slow-motion replay of [from, to] seconds of the pitch, played between a and b
  const replay = (t, a, b, from = 0, to = flightS()) => K.lerp(from, to, K.seg(t, a, b));
  // a fast-forward real-time pitch starting at a
  const live = (t, a) => K.clamp(t - a, 0, flightS());

  // ---------- 2D annotations ----------
  function ring(p, alpha, T, color = "highlight") {
    if (alpha <= 0) return;
    const [x, y] = project(p), Rg = CFG.ring, c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color) || color; c.lineWidth = Rg.width;
    c.beginPath(); c.arc(x, y, Rg.radius + Rg.pulse * Math.sin(T * 6), 0, TAU); c.stroke(); c.restore();
  }
  function trail(ft, alpha) {
    if (alpha <= 0 || ft <= 0) return;
    const c = K.ctx, steps = 12;
    c.save(); c.lineCap = "round";
    for (let i = 0; i < steps; i++) {
      const [x1, y1] = project(ballAt(ft - (CFG.trail * (i + 1)) / steps)), [x2, y2] = project(ballAt(ft - (CFG.trail * i) / steps));
      c.globalAlpha = alpha * (1 - i / steps) * 0.8; c.strokeStyle = "#ffffff"; c.lineWidth = 6 * (1 - i / steps) + 1;
      c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke();
    }
    c.restore();
  }
  // a measured span between two world points, with end ticks and its length beside the middle
  function span(a, b, text, alpha, { color = "highlight", side = 1, font = "title" } = {}) {
    if (alpha <= 0) return;
    const [ax, ay] = project(a), [bx, by] = project(b), Sp = CFG.span, c = K.ctx, col = K.color(color) || color;
    const len = Math.hypot(bx - ax, by - ay) || 1, nx = -(by - ay) / len * side, ny = (bx - ax) / len * side;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = col; c.lineWidth = Sp.width;
    c.beginPath(); c.moveTo(ax, ay); c.lineTo(bx, by);
    for (const [x, y] of [[ax, ay], [bx, by]]) { c.moveTo(x - nx * Sp.tick, y - ny * Sp.tick); c.lineTo(x + nx * Sp.tick, y + ny * Sp.tick); }
    c.stroke(); c.restore();
    const w = K.measure(text, font) / 2 + Sp.gap;
    const tx = K.clamp((ax + bx) / 2 + nx * w, CFG.edge + w - Sp.gap, K.W - CFG.edge - w + Sp.gap), ty = (ay + by) / 2 + ny * Sp.gap;
    K.text(text, tx, ty, { font, color, alpha });
  }
  // the time bar: 0 to maxS seconds across the frame, with coloured stretches and their labels
  // parts: [{ from, to, color, text, below, alpha, grow }]
  function timeBar(alpha, parts) {
    if (alpha <= 0) return;
    const B = CFG.bar, c = K.ctx, x0 = CFG.edge, w = K.W - 2 * CFG.edge, y = K.H * B.y, h = B.height;
    const x = s => x0 + (s / B.maxS) * w;
    c.save(); c.globalAlpha = alpha; c.fillStyle = K.color("panel");
    c.beginPath(); c.roundRect(x0, y - h / 2, w, h, h / 2); c.fill(); c.restore();
    for (let s = 0; s <= B.maxS + 1e-9; s += B.tick) {
      K.text(`${s.toFixed(1)}`, x(s), y + h / 2 + B.tickGap, { font: "small", color: "label", alpha: alpha * 0.8 });
    }
    for (const p of parts) {
      const a = alpha * (p.alpha ?? 1);
      if (a <= 0) continue;
      const to = K.lerp(p.from, p.to, p.grow ?? 1), col = K.color(p.color) || p.color;
      c.save(); c.globalAlpha = a; c.fillStyle = col;
      c.beginPath(); c.roundRect(x(p.from), y - h / 2 + (p.thin ? h * 0.3 : 0), Math.max(2, x(to) - x(p.from)), p.thin ? h * 0.4 : h, h / 2); c.fill(); c.restore();
      if (!p.text) continue;
      const tw = K.measure(p.text, "label") / 2, tx = K.clamp((x(p.from) + x(p.to)) / 2, CFG.edge + tw, K.W - CFG.edge - tw);
      K.text(p.text, tx, p.below ? y + h / 2 + B.tickGap + B.labelGap : y - h / 2 - B.labelGap / 1.4, { font: "label", color: p.color, alpha: a });
    }
  }
  const pitchPart = (alpha, grow = 1, text = `Pitch · ${secs(flightS())}`) => ({ from: 0, to: flightS(), color: "text", text, alpha, grow });
  const blinkPart = alpha => ({ from: D.blinkS[0], to: D.blinkS[1], color: "accent", text: `Blink · ${D.blinkS[0]}–${D.blinkS[1]} s`, below: true, alpha, thin: true });
  const swingPart = (alpha, text = `Swing · ${secs(D.swingS)}`) => ({ from: commitS(), to: flightS(), color: CFG.colors.late, text, alpha });
  const decidePart = (alpha, text = `Decide · ${secs(commitS())}`) => ({ from: 0, to: commitS(), color: "highlight", text, alpha });
  function stat(big, small, alpha, smallAlpha = alpha) {
    K.text(big, K.W / 2, K.H * CFG.stat.y, { font: "stat", color: "highlight", alpha });
    K.pill(small, K.W / 2, K.H * CFG.stat.y + CFG.stat.pillGap, { font: "label", alpha: smallAlpha });
  }

  // ---------- scenes ----------
  window.SCENES = {
    // Against the fastest pitch ever, your eyes stop helping 6 meters out. But a batter still has to hit it. Here is how.
    hook(t, sc, T) {
      const tf = at(sc, "fastest", 0.4), t6 = at(sc, "6", 2.6), tb = at(sc, "batter", 4.2), th = at(sc, "how.", 6.6);
      const ft = replay(t, 0.3, t6, 0, commitS());
      glide(S.hookStart, S.hookFreeze, K.seg(t, t6 - 0.4, tb));
      if (t > th - 0.3) glide(S.hookFreeze, S.overview, K.seg(t, th - 0.3, sc.duration));
      pose({ ft, late: K.seg(t, t6, t6 + 0.4), T });
      trail(ft, 1 - K.seg(t, t6, t6 + 0.3));
      ring(ball.position, K.seg(t, 0.3, 0.6) * (1 - K.seg(t, th - 0.3, th)), T);
      span(ballAt(commitS()).setY(0), V([0, 0, 0]), metres(commitOut()), K.seg(t, t6 - 0.1, t6 + 0.2) * (1 - K.seg(t, th - 0.3, th)), { side: -1 });
      K.text(`${D.recordMph} mph`, K.W / 2, K.H * CFG.stat.y, { font: "title", color: "highlight", alpha: K.seg(t, tf - 0.1, tf + 0.2) * (1 - K.seg(t, th - 0.3, th)) });
      K.pill("Fastest pitch ever", K.W / 2, K.H * CFG.stat.y + 80, { alpha: K.seg(t, tf + 0.2, tf + 0.5) * (1 - K.seg(t, th - 0.3, th)) });
    },

    // Mound to home plate: 18.4 meters. The ball leaves the hand 2 meters closer.
    distance(t, sc, T) {
      const t18 = at(sc, "18.4", 1.4), tb = at(sc, "The", 2.6), tl = at(sc, "leaves", 3.2), t2 = at(sc, "2", 4.4);
      glide(S.overview, S.mound, K.seg(t, tb - 0.2, tl + 0.3));
      pose({ T });
      span(V([0.6, 0, -D.rubberToPlateM]), V([0.6, 0, 0]), metres(D.rubberToPlateM), K.seg(t, t18 - 0.15, t18 + 0.15) * (1 - K.seg(t, tb - 0.3, tb)));
      ring(ball.position, K.seg(t, tl - 0.1, tl + 0.2), T);
      span(V([0.4, 0, -D.rubberToPlateM]), V([0.4, 0, releaseZ()]), `${Math.round(D.extensionM)} m`,
        K.seg(t, t2 - 0.15, t2 + 0.15), { side: 1, color: "accent" });
    },

    // The record, from 2010: 170 kilometers an hour.
    speed(t, sc, T) {
      const tr = at(sc, "record,", 0.3), t17 = at(sc, "170", 2.0);
      glide(S.handWide, S.hand, K.seg(t, 0, t17));
      pose({ T: T * 0.3 });
      K.text(`${D.recordYear} record`, K.W / 2, K.H * CFG.stat.y - 120, { font: "title", alpha: K.seg(t, tr - 0.1, tr + 0.2) });
      stat(`${Math.round(D.recordKmh)} km/h`, `${D.recordMph} mph`, K.seg(t, t17 - 0.15, t17 + 0.15), K.seg(t, t17 + 0.5, t17 + 0.8));
      ring(ball.position, K.seg(t, t17 - 0.1, t17 + 0.2), T);
    },

    // It crosses that gap in under 0.4 seconds, about one slow blink.
    flight(t, sc, T) {
      const tc = at(sc, "crosses", 0.3), t4 = at(sc, "0.4", 1.8), tb = at(sc, "blink.", 3.6);
      glide(S.catcher, S.catcher, 0);
      const fast = live(t, tc), slowStart = tc + flightS() + 0.5, ft = t < slowStart ? fast : replay(t, slowStart, slowStart + CFG.slow);
      pose({ ft, T });
      trail(ft, ft > 0 && ft < flightS() ? 1 : 0);
      const shown = t < slowStart ? fast : ft;
      K.text(secs(shown), K.W / 2, K.H * CFG.stat.timerY, { font: "stat", color: "highlight", alpha: K.seg(t, tc - 0.1, tc + 0.1) });
      timeBar(K.seg(t, 0, 0.3), [pitchPart(K.seg(t, tc, tc + 0.1), shown / flightS(), shown >= flightS() - 1e-6 ? undefined : ""),
        blinkPart(K.seg(t, tb - 0.15, tb + 0.15))]);
      ring(V([0, D.plateHeightM, 0]), K.seg(t, t4 - 0.15, t4 + 0.15) * (1 - K.seg(t, tb, tb + 0.4)), T, "text");
    },

    // A swing takes about 0.15 seconds, and nothing seen after it starts can change it.
    swing(t, sc, T) {
      const ts = at(sc, "swing", 0.2), t15 = at(sc, "0.15", 1.3), tn = at(sc, "nothing", 3.2);
      glide(S.catcher, S.batter, K.seg(t, 0, t15));
      const ft = replay(t, tn - 0.2, tn + 1.8, commitS(), flightS()), bat = K.seg(ft, commitS(), flightS()) * 0.5 + 0.5 * K.seg(t, tn + 1.8, tn + 2.4);
      pose({ ft, bat, late: K.seg(t, tn - 0.15, tn + 0.15), T });
      trail(ft, K.seg(t, tn - 0.2, tn) * (1 - K.seg(ft, flightS() - 0.01, flightS())));
      timeBar(1, [pitchPart(1, 1, ""), swingPart(K.seg(t, t15 - 0.15, t15 + 0.15))]);
      ring(ball.position, K.seg(t, ts, ts + 0.3) * (1 - K.seg(t, tn - 0.3, tn)), T, CFG.colors.late);
    },

    // So the bat starts here, with the ball still over 6 meters out.
    commit(t, sc, T) {
      const th = at(sc, "here,", 0.9), t6 = at(sc, "6", 2.6);
      glide(S.batter, S.hookFreeze, K.seg(t, 0, th));
      pose({ ft: commitS(), late: 1, T });
      ring(ball.position, K.seg(t, th - 0.1, th + 0.2), T);
      span(ballAt(commitS()).setY(0), V([0, 0, 0]), metres(commitOut()), K.seg(t, t6 - 0.15, t6 + 0.15), { side: -1 });
      timeBar(1, [pitchPart(1, 1, ""), swingPart(1)]);
    },

    // That leaves about 0.2 seconds to spot it, read it and choose.
    decide(t, sc, T) {
      const t2 = at(sc, "0.2", 1.0), ts = at(sc, "spot", 2.0);
      glide(S.hookFreeze, S.overview, K.seg(t, 0, t2));
      const ft = replay(t, ts - 0.3, sc.duration - 0.3, 0, commitS());
      pose({ ft: t < ts - 0.3 ? commitS() : ft, decide: K.seg(t, t2 - 0.15, t2 + 0.15), late: 1, T });
      ring(ball.position, K.seg(t, ts - 0.3, ts), T);
      timeBar(1, [pitchPart(1, 1, ""), swingPart(1), decidePart(K.seg(t, t2 - 0.15, t2 + 0.15))]);
    },

    // At that speed, hitting is not reacting. It is deciding early. Follow for more.
    follow(t, sc, T) {
      const tr = at(sc, "reacting.", 1.4), td = at(sc, "deciding", 2.4), tf = at(sc, "Follow", 3.6);
      glide(S.overview, S.follow, K.seg(t, 0, sc.duration));
      pose({ ft: commitS(), decide: 1, late: 1, T });
      const Su = CFG.summary;
      K.text("Not reacting.", K.W / 2, K.H * Su.y, { font: "title", alpha: K.seg(t, tr - 0.5, tr - 0.2) });
      K.text("Deciding early.", K.W / 2, K.H * Su.y + Su.line, { font: "title", color: "highlight", alpha: K.seg(t, td - 0.15, td + 0.15) });
      K.pill("Follow for more", K.W / 2, K.H * CFG.pillY, { font: "label", alpha: K.seg(t, tf - 0.1, tf + 0.2) });
    },
  };
})();
