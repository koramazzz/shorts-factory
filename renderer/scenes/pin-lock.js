// 3D overlay for "how a pin tumbler lock reads a key": a lock cylinder cut open along its pins, seen
// from slightly to one side. The plug turns inside the housing; five pin stacks (a red key pin, a
// blue driver pin and a spring) ride on the key's teeth. Without a key the driver pins cross the gap
// between plug and housing (the shear line) and the plug only jams; the right key lifts every split
// onto that line and the plug turns; one wrong tooth leaves a pin across it. Pin places and the two
// keys' tooth heights come from topic.json data (1 world unit = 1 mm); the model, camera and look
// live in CFG. Plain lights, no shadow maps: the scene renders on a software GPU in CI.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.05,
    background: { top: "#0d1622", bottom: "#202c3a", size: [4, 512] },
    light: { key: [-0.5, 0.9, 1.0], keyPower: 2.4, fill: [0.9, 0.2, 0.6], fillPower: 0.7, sky: 0xdfe8ff, ground: 0x2a2620, hemi: 0.9 },
    lock: {
      length: 26,                                  // plug length along x (mm)
      plug: 6.5, bore: 6.65,                       // plug radius and the housing's bore radius
      body: 10.5,                                  // housing body radius
      tower: { top: 23, depth: 5.5 },              // the pin tower above the body: top (y) and depth behind the cut
      chamberTop: 20.5, chamberWidth: 3.2,         // pin chambers run up to this height
      keyway: [-4.8, 3.4],                         // keyway slot in the plug (y range)
      pin: { radius: 1.35, driver: 4.6, rest: -1.0, tip: 0.6 },   // driver pin length; key pins rest on this y with no key
      spring: { radius: 1.05, wire: 0.2, turns: 9 },
      segments: 64,
    },
    key: {
      thickness: 2.0, bottom: -4.4, tip: 25.2, tipY: -1.6, flat: 1.3,   // blade (mm): its tooth tops come from data
      shoulder: -0.6, bow: { x: -9, radius: 7.5, hole: 2.0, y: -0.5 },
      out: -34,                                    // key offset when pulled clear of the lock
    },
    colors: {
      housing: 0xaeb6bf, housingCut: "#d9dee4", chamber: "#5b636c", plug: 0xd7a948, plugCut: "#f0c766",
      keyway: "#3a2c12", keyPin: 0xe25a3c, driverPin: 0x4c8ff0, spring: 0xc9ced4, key: 0xd9c37c, keyCut: 0xf2dfa0,
      bad: [255, 80, 60], good: [110, 230, 140],
    },
    material: { metal: 0.35, rough: 0.38 },
    cutPx: 24,                                     // canvas pixels per mm on the cut faces
    // camera poses: aim point (mm), distance (mm), yaw and pitch (radians); each pose is lifted so the
    // top of the lock sits at topY px, clear of the labels above it and the captions below
    pose: {
      hook: { at: [10, 5, 0], dist: 118, yaw: 0.42, pitch: 0.16 },
      plug: { at: [13, 4, 0], dist: 108, yaw: 0.62, pitch: 0.22 },
      pins: { at: [13, 6, 0], dist: 110, yaw: 0.25, pitch: 0.08 },
      split: { at: [13, 6, 0], dist: 104, yaw: 0.12, pitch: 0.05 },
      key: { at: [6, 4, 0], dist: 118, yaw: 0.2, pitch: 0.06 },
      line: { at: [13, 5, 0], dist: 106, yaw: 0.1, pitch: 0.04 },
      wrong: { at: [13, 6, 0], dist: 100, yaw: 0.08, pitch: 0.03 },
      follow: { at: [12, 4, 0], dist: 122, yaw: 0.55, pitch: 0.2 },
    },
    topY: 360,
    settle: 0.9,                                   // seconds a shot glides from the last pose to its own
    slide: 1.1,                                    // seconds a key takes to slide in or out
    turn: { angle: 0.75, time: 0.8 },              // a full turn of the plug (radians) and its time
    jam: { angle: 0.05, hz: 9, time: 0.7 },        // a jammed plug's rattle
    drop: { height: 16, stagger: 0.18 },
    morph: 0.45,                                   // seconds the key's wrong tooth takes to grow
    pop: 0.3, labelGap: 46,
    shear: { dash: [16, 12], width: 5, past: 3 },  // the dashed shear line runs this far past the plug (mm)
    ticks: { width: 46, stagger: 0.12 },
    ring: 34, stat: { y: 250 }, lowY: 1370, pillY: 0.12,
  };
  let K, D, R, scene, camera;
  let plugGroup, plugMat, keyMesh, keyMat, keyPins = [], drivers = [], springs = [], keyCutsNow = null;
  const { V } = SPACE;
  const L = () => CFG.lock;

  // ---------- builders ----------
  function gradient() {
    const B = CFG.background, cv = document.createElement("canvas");
    [cv.width, cv.height] = B.size;
    const c = cv.getContext("2d"), g = c.createLinearGradient(0, 0, 0, cv.height);
    g.addColorStop(0, B.top); g.addColorStop(1, B.bottom);
    c.fillStyle = g; c.fillRect(0, 0, cv.width, cv.height);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  const metal = color => new THREE.MeshStandardMaterial({ color, metalness: CFG.material.metal, roughness: CFG.material.rough });

  // a shape drawn across the lock's section (u = depth behind the cut, v = height), run along x
  function alongX(shape, length) {
    const g = new THREE.ExtrudeGeometry(shape, { depth: length, bevelEnabled: false, curveSegments: L().segments });
    g.rotateY(Math.PI / 2);                        // local x (depth) -> world -z, local z (length) -> world x
    return g;
  }

  // a flat face on the cut plane (z = 0), painted on a canvas: x0..x1, y0..y1 in mm
  function cutFace(x0, x1, y0, y1, paint) {
    const px = CFG.cutPx, cv = document.createElement("canvas");
    cv.width = Math.round((x1 - x0) * px); cv.height = Math.round((y1 - y0) * px);
    const c = cv.getContext("2d");
    const at = (x, y) => [(x - x0) * px, (y1 - y) * px];
    paint(c, at, px);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, y1 - y0),
      new THREE.MeshStandardMaterial({ map: tex, transparent: true, alphaTest: 0.5, metalness: 0.1, roughness: 0.6 }));
    m.position.set((x0 + x1) / 2, (y0 + y1) / 2, 0.03);
    return m;
  }

  function housing() {
    const g = new THREE.Group(), Lk = L(), mat = metal(CFG.colors.housing), len = Lk.length;
    const body = new THREE.Shape();                // half ring behind the cut: bore to body radius
    body.moveTo(0, -Lk.body); body.absarc(0, 0, Lk.body, -Math.PI / 2, Math.PI / 2, false);
    body.lineTo(0, Lk.bore); body.absarc(0, 0, Lk.bore, Math.PI / 2, -Math.PI / 2, true); body.lineTo(0, -Lk.body);
    g.add(new THREE.Mesh(alongX(body, len), mat));
    const T = Lk.tower, tower = new THREE.Mesh(new THREE.BoxGeometry(len, T.top - Lk.body * 0.6, T.depth), mat);
    tower.position.set(len / 2, (T.top + Lk.body * 0.6) / 2, -T.depth / 2);
    g.add(tower);
    const C = CFG.colors, w = Lk.chamberWidth;
    g.add(cutFace(0, len, -Lk.body, T.top, (c, at, px) => {
      c.fillStyle = C.housingCut; c.fillRect(0, 0, c.canvas.width, c.canvas.height);
      c.globalCompositeOperation = "destination-out";           // the bore is open
      const [bx, by] = at(0, Lk.bore); c.fillRect(bx, by, len * px, 2 * Lk.bore * px);
      c.globalCompositeOperation = "source-over";
      c.fillStyle = C.chamber;                                   // the pin chambers, cut down the middle
      for (const x of D.pinX) { const [cx, cy] = at(x - w / 2, Lk.chamberTop); c.fillRect(cx, cy, w * px, (Lk.chamberTop - Lk.bore) * px); }
      c.strokeStyle = "rgba(0,0,0,0.25)"; c.lineWidth = 3; c.strokeRect(1, 1, c.canvas.width - 2, c.canvas.height - 2);
    }));
    return g;
  }

  function plug() {
    const g = new THREE.Group(), Lk = L(), len = Lk.length, C = CFG.colors, w = Lk.chamberWidth, [k0, k1] = Lk.keyway;
    plugMat = metal(C.plug);
    const half = new THREE.Shape();
    half.moveTo(0, -Lk.plug); half.absarc(0, 0, Lk.plug, -Math.PI / 2, Math.PI / 2, false); half.lineTo(0, -Lk.plug);
    g.add(new THREE.Mesh(alongX(half, len), plugMat));
    g.add(cutFace(0, len, -Lk.plug, Lk.plug, (c, at, px) => {
      c.fillStyle = C.plugCut; c.fillRect(0, 0, c.canvas.width, c.canvas.height);
      c.fillStyle = C.keyway;
      const [kx, ky] = at(0, k1); c.fillRect(kx, ky, len * px, (k1 - k0) * px);
      for (const x of D.pinX) { const [cx, cy] = at(x - w / 2, Lk.plug); c.fillRect(cx, cy, w * px, (Lk.plug - k1) * px + 1); }
    }));
    return g;
  }

  // the key's blade (tooth tops at `cuts` under the pins) and bow, in key-local x (0 = lock face)
  function keyShape(cuts) {
    const Kk = CFG.key, s = new THREE.Shape(), half = Kk.flat / 2, back = Kk.bow.x + Kk.bow.radius * 0.5;
    s.moveTo(back, Kk.bottom);
    s.lineTo(Kk.tip, Kk.bottom);
    s.lineTo(Kk.tip, Kk.tipY);
    for (let i = cuts.length - 1; i >= 0; i--) { s.lineTo(D.pinX[i] + half, cuts[i]); s.lineTo(D.pinX[i] - half, cuts[i]); }
    s.lineTo(Kk.shoulder, cuts[0]);
    s.lineTo(back, cuts[0]);
    s.lineTo(back, Kk.bottom);
    return s;
  }

  // the key's bow: a flat disc with a hole, behind the blade
  function bow(material) {
    const B = CFG.key.bow, s = new THREE.Shape(), hole = new THREE.Path();
    s.absarc(0, 0, B.radius, 0, Math.PI * 2, false);
    hole.absarc(-B.radius * 0.45, 0, B.hole, 0, Math.PI * 2, true); s.holes.push(hole);
    const g = new THREE.ExtrudeGeometry(s, { depth: CFG.key.thickness, bevelEnabled: false, curveSegments: 48 });
    g.translate(B.x, B.y, -CFG.key.thickness / 2);
    return new THREE.Mesh(g, material);
  }

  function setKey(cuts) {
    const sig = cuts.map(c => c.toFixed(3)).join(",");
    if (sig === keyCutsNow) return;
    keyCutsNow = sig;
    const g = new THREE.ExtrudeGeometry(keyShape(cuts), { depth: CFG.key.thickness, bevelEnabled: false, curveSegments: 24 });
    g.translate(0, 0, -CFG.key.thickness / 2);
    if (keyMesh.geometry) keyMesh.geometry.dispose();
    keyMesh.geometry = g;
  }

  // a unit-height helix, scaled to the gap a spring fills
  function springGeometry() {
    const S = L().spring, pts = [], n = S.turns * 24;
    for (let i = 0; i <= n; i++) { const a = (i / 24) * Math.PI * 2; pts.push(V([S.radius * Math.cos(a), i / n, S.radius * Math.sin(a)])); }
    return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), n, S.wire, 6, false);
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 1, far: 2000 }));
    scene.background = gradient();
    const Lt = CFG.light;
    scene.add(new THREE.HemisphereLight(Lt.sky, Lt.ground, Lt.hemi));
    const key = new THREE.DirectionalLight(0xffffff, Lt.keyPower); key.position.set(...Lt.key); scene.add(key);
    const fill = new THREE.DirectionalLight(0xcfe0ff, Lt.fillPower); fill.position.set(...Lt.fill); scene.add(fill);
    scene.add(housing());
    plugGroup = plug(); scene.add(plugGroup);
    keyMat = new THREE.MeshStandardMaterial({ color: CFG.colors.key, metalness: 0.45, roughness: 0.3, transparent: true });
    keyMesh = new THREE.Mesh(undefined, keyMat); keyMesh.add(bow(keyMat)); plugGroup.add(keyMesh);
    const P = L().pin, sg = springGeometry();
    const pinGeo = len => new THREE.CylinderGeometry(P.radius, P.radius, len, 32);
    D.pinX.forEach((x, i) => {
      const kl = keyPinLength(i), kp = new THREE.Mesh(pinGeo(kl), new THREE.MeshStandardMaterial({ color: CFG.colors.keyPin, metalness: 0.3, roughness: 0.4, transparent: true }));
      kp.userData = { x, length: kl }; plugGroup.add(kp); keyPins.push(kp);
      const dp = new THREE.Mesh(pinGeo(P.driver), new THREE.MeshStandardMaterial({ color: CFG.colors.driverPin, metalness: 0.3, roughness: 0.4, transparent: true }));
      scene.add(dp); drivers.push(dp);
      const sp = new THREE.Mesh(sg, new THREE.MeshStandardMaterial({ color: CFG.colors.spring, metalness: 0.5, roughness: 0.35, transparent: true }));
      scene.add(sp); springs.push(sp);
    });
    setKey(D.cuts);
  };

  // ---------- the mechanism's state ----------
  const keyPinLength = i => L().plug - D.cuts[i];          // the right key lifts every split to the shear line

  // the key's tooth top under x (world) with the key pushed in to offset s (0 = home)
  function toothAt(x, s, cuts) {
    const Kk = CFG.key, u = x - s, half = Kk.flat / 2;
    if (u < Kk.shoulder || u > Kk.tip) return -Infinity;
    const pts = [[Kk.shoulder, cuts[0]]];
    cuts.forEach((c, i) => pts.push([D.pinX[i] - half, c], [D.pinX[i] + half, c]));
    pts.push([Kk.tip, Kk.tipY]);
    for (let i = 1; i < pts.length; i++) {
      const [a, b] = [pts[i - 1], pts[i]];
      if (u <= b[0]) return a[1] + ((u - a[0]) / Math.max(1e-6, b[0] - a[0])) * (b[1] - a[1]);
    }
    return Kk.tipY;
  }

  // place everything: key offset s, its tooth heights, plug angle, how far the pin stacks have dropped
  // in (0 = all lifted out above the lock, 1 = home), and how visible the pins and the key are
  function pose3d({ s = CFG.key.out, cuts = D.cuts, angle = 0, drop = 1, pins = 1, key = 1 }) {
    setKey(cuts);
    plugMat.emissive.setRGB(0, 0, 0);
    keyMesh.position.x = s; keyMat.opacity = key; keyMesh.visible = key > 0.01;
    plugGroup.rotation.x = angle;
    const Lk = L(), P = Lk.pin, Dp = CFG.drop;
    D.pinX.forEach((x, i) => {
      const n = D.pinX.length - 1, f = K.easeOut(K.seg(drop * (1 + n * Dp.stagger) - i * Dp.stagger, 0, 1));
      const lift = (1 - f) * Dp.height;
      const bottom = Math.max(P.rest, key > 0.01 ? toothAt(x, s, cuts) : -Infinity) + lift;
      const kp = keyPins[i], kl = kp.userData.length;
      kp.position.set(x, bottom + kl / 2, 0);
      const db = bottom + kl;
      drivers[i].position.set(x, db + P.driver / 2, 0);
      const top = Lk.chamberTop + lift, sb = db + P.driver;
      springs[i].position.set(x, sb, 0); springs[i].scale.set(1, Math.max(0.5, top - sb), 1);
      for (const m of [kp, drivers[i], springs[i]]) { m.material.opacity = pins; m.visible = pins > 0.01; }
    });
  }

  // the split between key pin and driver pin of pin i, as a height (mm)
  const splitAt = i => keyPins[i].position.y + keyPins[i].userData.length / 2;

  // ---------- camera ----------
  function aim(a, b = a, p = 0) {
    const lerp = (x, y) => K.lerp(x, y, p), at = V(a.at).lerp(V(b.at), p);
    const dist = Math.exp(lerp(Math.log(a.dist), Math.log(b.dist))), yaw = lerp(a.yaw, b.yaw), pitch = lerp(a.pitch, b.pitch);
    camera.position.set(at.x + dist * Math.sin(yaw) * Math.cos(pitch), at.y + dist * Math.sin(pitch), at.z + dist * Math.cos(yaw) * Math.cos(pitch));
    camera.up.set(0, 1, 0); camera.lookAt(at);
    const px = K.H / (2 * dist * Math.tan(THREE.MathUtils.degToRad(CFG.fov) / 2));
    camera.setViewOffset(K.W, K.H, 0, K.H / 2 - CFG.topY - (L().tower.top - at.y) * px, K.W, K.H);
    camera.updateMatrixWorld();
  }
  const glide = (from, to, t, span = CFG.settle) => aim(from, to, K.ease(K.seg(t, 0, span)));
  const frame = () => R.render(scene, camera);

  // ---------- 2D marks ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const toScreen = v => SPACE.project(K, camera, v);
  const popIn = (t, tw) => K.seg(t, tw - 0.1, tw - 0.1 + CFG.pop);
  const rgba = (c, a) => `rgba(${c.join(",")},${a})`;

  // a label set off from a point of the model by (dx, dy) px, joined to it by a leader
  function label(text, p, dy, alpha, color = "text", dx = 0) {
    if (alpha <= 0) return;
    const [x, y] = toScreen(V(p)), k = 1 - 30 / Math.max(30, Math.hypot(dx, dy));
    K.leader(x, y, x + dx * k, y + dy * k, alpha);
    K.pill(text, x + dx, y + dy, { alpha, color, font: "label", scale: 0.85 + 0.15 * K.easeBack(alpha) });
  }

  // the shear line: dashed across the top of the plug, tinted good or bad
  function shearLine(alpha, tint = null) {
    if (alpha <= 0) return;
    const S = CFG.shear, y = L().plug, [x0, y0] = toScreen(V([-S.past, y, 0.2])), [x1, y1] = toScreen(V([L().length + S.past, y, 0.2]));
    const c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = tint ? rgba(tint, 1) : K.color("highlight"); c.lineWidth = S.width;
    c.setLineDash(S.dash); c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); c.stroke(); c.restore();
  }

  // a ring on the shear line round pin i (a jam, a good split)
  function ring(i, alpha, color) {
    if (alpha <= 0) return;
    const [x, y] = toScreen(V([D.pinX[i], L().plug, 1])), c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = rgba(color, 1); c.lineWidth = 5;
    c.beginPath(); c.arc(x, y, CFG.ring, 0, Math.PI * 2); c.stroke(); c.restore();
  }

  // the five tooth heights: a short bar under each pin, popping in one after another from tw
  function ticks(t, tw, alpha = 1) {
    const T = CFG.ticks, c = K.ctx;
    D.pinX.forEach((x, i) => {
      const a = popIn(t, tw + i * T.stagger) * alpha;
      if (a <= 0) return;
      const [px, py] = toScreen(V([x, keyPins[i].position.y - keyPins[i].userData.length / 2, 1.5]));
      c.save(); c.globalAlpha = a; c.strokeStyle = K.color("highlight"); c.lineWidth = 6;
      c.beginPath(); c.moveTo(px - T.width / 2, py); c.lineTo(px + T.width / 2, py); c.stroke(); c.restore();
    });
  }

  // the plug trying to turn against a pin: a short rattle that dies away
  const jam = (t, tj) => (t < tj ? 0 : CFG.jam.angle * Math.sin((t - tj) * CFG.jam.hz * Math.PI * 2) * (1 - K.seg(t, tj, tj + CFG.jam.time)));
  const turn = (t, tt, back = false) => CFG.turn.angle * K.ease(back ? 1 - K.seg(t, tt, tt + CFG.turn.time) : K.seg(t, tt, tt + CFG.turn.time));
  const slideIn = (t, t0) => K.lerp(CFG.key.out, 0, K.ease(K.seg(t, t0, t0 + CFG.slide)));
  const mid = () => L().length / 2, Lb = () => D.labels;

  // ---------- scenes ----------
  const P = CFG.pose;
  window.SCENES = {
    // A lock has no idea what your key looks like. It only checks 5 heights, and a wrong one never turns. How?
    hook(t, sc) {
      const t5 = at(sc, "5", sc.duration * 0.45), tw = at(sc, "wrong", sc.duration * 0.7), tn = at(sc, "turns.", sc.duration * 0.8);
      aim(P.hook);
      pose3d({ s: slideIn(t, 0.1), cuts: D.wrongCuts, angle: jam(t, tn) });
      frame();
      ticks(t, t5, 1 - K.seg(t, tw - 0.2, tw + 0.1));
      shearLine(popIn(t, tw), CFG.colors.bad);
      ring(D.wrongPin, popIn(t, tn - 0.1), CFG.colors.bad);
      K.pill(Lb().heights, K.W / 2, CFG.stat.y, { alpha: popIn(t, t5) * (1 - K.seg(t, tw - 0.2, tw + 0.1)), color: "highlight", font: "label" });
      K.pill(Lb().jam, K.W / 2, CFG.stat.y, { alpha: popIn(t, tn), font: "label" });
    },

    // Inside is a cylinder, the plug. Turn it, and the door opens.
    plug(t, sc) {
      const tp = at(sc, "plug.", sc.duration * 0.35), tt = at(sc, "Turn", sc.duration * 0.55), to = at(sc, "opens.", sc.duration * 0.85);
      glide(P.hook, P.plug, t);
      const away = K.seg(t, 0, 0.8);
      pose3d({ s: K.lerp(0, CFG.key.out, K.ease(away)), cuts: D.wrongCuts, pins: 1 - away, drop: 1 - away,
               angle: turn(t, tt) * (1 - K.seg(t, sc.duration - 0.6, sc.duration)), key: 1 - away });
      plugMat.emissive.setRGB(0.25, 0.17, 0.02).multiplyScalar(popIn(t, tp) * (1 - K.seg(t, to + 0.3, to + 0.8)));
      frame();
      label(Lb().plug, [mid(), -L().plug, 0], 150, popIn(t, tp));
      label(Lb().housing, [0, L().tower.top - 4, 0], 0, popIn(t, tp + 0.3), "text", -105);
      K.pill(Lb().opens, K.W / 2, CFG.stat.y, { alpha: popIn(t, to), color: "highlight", font: "label" });
    },

    // But 5 pins, pushed by springs, drop into it from above.
    pins(t, sc) {
      const td = at(sc, "drop", sc.duration * 0.6), ts = at(sc, "springs,", sc.duration * 0.4);
      glide(P.plug, P.pins, t);
      pose3d({ pins: K.seg(t, 0.1, 0.4), drop: K.seg(t, Math.min(0.3, td - 0.6), td + 0.6), key: 0 });
      frame();
      label(Lb().spring, [D.pinX[4] + 1, L().chamberTop - 3, 0.5], -60, popIn(t, ts), "text", 170);
      K.pill(Lb().pins, K.W / 2, CFG.lowY, { font: "label", color: "highlight", alpha: popIn(t, at(sc, "5", 0.2)) });
    },

    // Each pin is cut in two. With no key, the top halves jam it.
    split(t, sc) {
      const tc = at(sc, "two.", sc.duration * 0.3), tn = at(sc, "With", sc.duration * 0.45), tj = at(sc, "jam", sc.duration * 0.8);
      glide(P.pins, P.split, t);
      pose3d({ key: 0, angle: jam(t, tj) });
      frame();
      const a = popIn(t, tc);
      label(Lb().driver, [D.pinX[4] + 1.4, splitAt(4) + 2.5, 0.5], -120, a, "label", 150);
      label(Lb().key, [D.pinX[4] + 1.4, splitAt(4) - 2.5, 0.5], 130, a, "label", 150);
      shearLine(popIn(t, tn));
      K.pill(Lb().shear, K.W / 2, CFG.stat.y, { alpha: popIn(t, tn), color: "highlight", font: "label" });
      D.pinX.forEach((_, k) => ring(k, popIn(t, tj + k * 0.06) * (1 - K.seg(t, tj + 1.2, tj + 1.6)), CFG.colors.bad));
    },

    // Slide the key in. Each tooth lifts its pin to a different height.
    key(t, sc) {
      const ts = at(sc, "Slide", 0.1), tl = at(sc, "lifts", sc.duration * 0.6);
      glide(P.split, P.key, t);
      pose3d({ s: slideIn(t, ts + 0.1) });
      frame();
      shearLine(0.6);
      ticks(t, tl);
    },

    // The right key puts every cut on the gap, the shear line. Now it turns.
    line(t, sc) {
      const tg = at(sc, "gap,", sc.duration * 0.4), tt = at(sc, "turns.", sc.duration * 0.8);
      glide(P.key, P.line, t);
      pose3d({ s: 0, angle: turn(t, tt - 0.2) });
      frame();
      const good = popIn(t, tg);
      shearLine(1, good > 0 ? CFG.colors.good : null);
      D.pinX.forEach((_, k) => ring(k, popIn(t, tg + k * 0.08) * (1 - K.seg(t, tt - 0.3, tt)), CFG.colors.good));
      K.pill(Lb().shear, K.W / 2, CFG.stat.y, { alpha: 1 - popIn(t, tt), color: "highlight", font: "label" });
      K.pill(Lb().opens, K.W / 2, CFG.stat.y, { alpha: popIn(t, tt), color: "highlight", font: "label" });
    },

    // One wrong height, and a pin still blocks it.
    wrong(t, sc) {
      const tw = at(sc, "wrong", 0.2), tb = at(sc, "blocks", sc.duration * 0.7);
      glide(P.line, P.wrong, t, 0.6);
      const tm = Math.max(tw, CFG.turn.time), m = K.ease(K.seg(t, tm, tm + CFG.morph)), w = D.wrongPin;
      const cuts = D.cuts.map((c, k) => K.lerp(c, D.wrongCuts[k], m));
      pose3d({ s: 0, cuts, angle: turn(t, 0, true) + jam(t, tb) });
      frame();
      shearLine(1, CFG.colors.bad);
      ring(w, popIn(t, tm + CFG.morph), CFG.colors.bad);
      label(Lb().wrong, [D.pinX[w] + 1.4, splitAt(w), 1], -40, popIn(t, tm + CFG.morph), "highlight", 330);
    },

    // A key is 5 heights, and a lock only checks they line up. Follow for more.
    follow(t, sc) {
      const t5 = at(sc, "5", 0.3), tl = at(sc, "line", sc.duration * 0.5), tf = at(sc, "Follow", sc.duration * 0.75);
      aim(P.wrong, P.follow, K.ease(K.seg(t, 0, sc.duration)));
      const m = 1 - K.ease(K.seg(t, 0, CFG.morph));
      const cuts = D.cuts.map((c, k) => K.lerp(c, D.wrongCuts[k], m));
      pose3d({ s: 0, cuts, angle: turn(t, tl) });
      frame();
      ticks(t, t5, 1 - K.seg(t, tl - 0.2, tl));
      shearLine(popIn(t, tl) * (1 - K.seg(t, tf - 0.2, tf)), CFG.colors.good);
      K.pill("Follow for more", K.W / 2, K.H * CFG.pillY, { font: "label", alpha: popIn(t, tf) });
    },
  };
})();
