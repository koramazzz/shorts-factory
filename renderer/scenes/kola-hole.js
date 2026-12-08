// 3D overlay for "the deepest hole ever dug": the Kola Superdeep Borehole at true scale. The ground is
// cut open along the hole (1 world unit = 1 m). It opens on a basketball beside the 23 cm mouth, pulls
// back until the 12,262 m hole is a thread, pulls out to the whole planet to place it, comes back to
// stack 14 of the tallest building down it and set the deepest ocean beside it, dives to the hot
// bottom, and ends on the planet cut open to its centre, where the hole is too small to see. The
// planet is NASA's Blue Marble on a sphere of Earth's true radius whose top is the drill site; a
// clipping plane opens its near half whenever the camera is close, so the cut face shows. Numbers and
// labels come from topic.json data; camera poses, model sizes and look live in CFG. No shadow maps.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.05,
    background: { top: "#060a12", bottom: "#141c28", size: [4, 512] },
    light: { key: [0.45, 0.75, 0.9], keyPower: 2.6, fill: [-0.8, 0.2, 0.5], fillPower: 0.6, sky: 0xdfe8ff, ground: 0x3a3028, hemi: 0.75 },
    earth: { segments: 128, sink: 5 },             // the sphere's top sits this far (m) below the ground
    section: {                                     // the cut face (m): width, depth, painted strata
      width: 60000, depth: 30000, px: [1800, 900], seed: 9, grain: 22,
      layers: [{ to: 400, color: [118, 92, 70] }, { to: 30000, color: [128, 120, 116] }],
      band: { every: 900, width: 120, dark: 0.86 }, heat: [90, 15, -30],   // rock warms toward the bottom
    },
    ground: { size: 80000, repeat: 40, px: 512, color: [96, 104, 72], grain: 40 },
    near: { width: 8, depth: 5, soil: 0.7, px: [640, 400], soilColor: [104, 80, 58], rockColor: [132, 126, 120], grain: 30 },
    gravel: { size: 8, px: 512, color: [118, 110, 96], grain: 60 },
    holeColor: 0x050505, shaftPieces: 2000,
    inside: [[0, "#fff3c8"], [0.2, "#ffc94a"], [0.55, "#e8641e"], [0.97, "#8a2a12"], [0.985, "#6e5a48"], [1, "#5a4a3c"]],
    ball: { size: [1024, 512], pebble: 220, seam: 0.012, color: [214, 98, 36], roughness: 0.62, bump: 0.012, gap: 0.22 },
    ocean: { x: [-9000, -2500], color: 0x2f7fd0, opacity: 0.55 },
    towers: { x: 2200, width: 24, stagger: 0.14, color: [255, 216, 77] },
    // camera poses: aim point (m), direction from it to the eye, distance (m)
    pose: {
      ball: { at: [0.22, -0.08, -0.15], dir: [0.2, 0.6, 1], dist: 2.8 },
      section: { at: [0, -8400, 0], dir: [0.18, 0.06, 1], dist: 40600 },
      globe: { at: [0, -3500000, 0], dir: [0.05, 0.75, 0.66], dist: 30000000 },
      bottom: { at: [0, -11000, 0], dir: [0.15, 0.04, 1], dist: 10000 },
      cutaway: { at: [0, -6371005, 0], dir: [0.7, 0.25, 1], dist: 44000000 },
      end: { at: [0, -6371005, 0], dir: [0.55, 0.35, 1], dist: 47000000 },
    },
    nearShare: 0.05,                               // near clip plane as a share of the camera distance
    openNear: 60000, openFar: 600000,              // the near half is cut away closer than openNear (m)
    cut: 0.01,                                      // where the cut plane sits (m in front of the face)
    discFrom: 2000000, slice: 3,                    // the cutaway opens between these distances (m, times discFrom)
    siteTo: 150000,                                 // the ground and section hide beyond this camera distance (m)
    settle: 1.0, pull: 1.6, pop: 0.3,
    line: { width: 6, minPx: 6 },                   // the hole as a line, once its true width is thinner than minPx
    gauge: { offset: 150, every: 2000, tick: 26, gap: 18 },
    glow: { radius: 120, pulse: 0.25, hz: 1.4, color: [255, 120, 40] },
    stat: { y: 250, kickerGap: 100 }, tipGap: 70, labelGap: 70, pillY: 0.12, margin: 60,
  };
  let K, D, R, scene, camera, earth, clipPlane, disc, ocean, ballMesh, site;
  const { V } = SPACE;
  const Rm = () => D.earthRadiusKm * 1000;
  const center = () => V([0, -Rm() - CFG.earth.sink, 0]);

  // ---------- painted textures ----------
  function canvasTexture(w, h, paint, repeat = 1) {
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    const c = cv.getContext("2d"), img = c.createImageData(w, h);
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
      const [r, g, b] = paint(i, j), o = (j * w + i) * 4;
      img.data[o] = r; img.data[o + 1] = g; img.data[o + 2] = b; img.data[o + 3] = 255;
    }
    c.putImageData(img, 0, 0);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    if (repeat > 1) { tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(repeat, repeat); }
    tex.anisotropy = R.capabilities.getMaxAnisotropy();
    return tex;
  }
  const noisy = (base, grain, n) => base.map(v => v + (n - 0.5) * grain);

  // a textured plane; `lift` > 0 pulls it toward the camera in the depth test, so a detail plane lying
  // on a larger one wins (the software GPU's depth buffer is too coarse for millimetre gaps)
  function plane(w, h, tex, pos, rotX = 0, lift = 0) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.95,
      polygonOffset: lift > 0, polygonOffsetFactor: -lift, polygonOffsetUnits: -lift }));
    m.rotation.x = rotX; m.position.set(...pos);
    return m;
  }

  // the cut face: strata over the full section, warming with depth
  function sectionFace() {
    const S = CFG.section, [w, h] = S.px, r = K.rng(S.seed);
    const tex = canvasTexture(w, h, (i, j) => {
      const depth = (j / h) * S.depth, layer = S.layers.find(l => depth <= l.to);
      const wave = 140 * Math.sin(i * 0.02) + 300 * K.vnoise(i * 0.01, 0, 3);
      const band = ((depth + wave) % S.band.every) < S.band.width ? S.band.dark : 1;
      const warm = S.heat.map(v => v * (depth / S.depth) ** 2);
      return noisy(layer.color, S.grain, K.vnoise(i * 0.05, j * 0.12, 1) * 0.7 + r() * 0.3).map((v, k) => (v + warm[k]) * band);
    });
    return plane(S.width, S.depth, tex, [0, -S.depth / 2, 0]);
  }

  function groundPlanes() {
    const G = CFG.ground, N = CFG.near, Gr = CFG.gravel, r = K.rng(3);
    const tundra = canvasTexture(G.px, G.px, (i, j) => noisy(G.color, G.grain, K.vnoise(i * 0.06, j * 0.06, 2) * 0.6 + r() * 0.4), G.repeat);
    const gravel = canvasTexture(Gr.px, Gr.px, (i, j) => noisy(Gr.color, Gr.grain, K.vnoise(i * 0.25, j * 0.25, 4) * 0.5 + r() * 0.5));
    const [nw, nh] = N.px;
    const near = canvasTexture(nw, nh, (i, j) => noisy((j / nh) * N.depth < N.soil ? N.soilColor : N.rockColor, N.grain,
      K.vnoise(i * 0.2, j * 0.2, 5) * 0.6 + r() * 0.4));
    return [
      plane(G.size, G.size / 2, tundra, [0, 0, -G.size / 4], -Math.PI / 2),
      plane(Gr.size, Gr.size / 2, gravel, [0, 0.002, -Gr.size / 4], -Math.PI / 2, 2),
      plane(N.width, N.depth, near, [0, -N.depth / 2, 0.002], 0, 2),
    ];
  }

  // the hole: a dark mouth on the ground against the cut edge, and its shaft down the face
  function hole() {
    const r = D.widthCm / 200, mat = new THREE.MeshBasicMaterial({ color: CFG.holeColor, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -6 });
    const mouth = new THREE.Mesh(new THREE.CircleGeometry(r, 48, 0, Math.PI), mat);
    mouth.rotation.x = -Math.PI / 2; mouth.position.set(0, 0.008, 0);
    // cut into short pieces: one sliver 12 km long breaks down near the camera on the software GPU
    const shaft = new THREE.Mesh(new THREE.PlaneGeometry(2 * r, D.depth, 1, CFG.shaftPieces), mat);
    shaft.position.set(0, -D.depth / 2, 0.008);
    return [mouth, shaft];
  }

  // the planet's inside on the cut: a thin rock rim warming to a white-hot centre (a look, not a map of
  // the layers)
  function coreDisc() {
    const s = 1024, cv = document.createElement("canvas"); cv.width = cv.height = s;
    const c = cv.getContext("2d"), g = c.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2);
    CFG.inside.forEach(([at, color]) => g.addColorStop(at, color));
    c.fillStyle = g; c.beginPath(); c.arc(s / 2, s / 2, s / 2, 0, Math.PI * 2); c.fill();
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    const m = new THREE.Mesh(new THREE.CircleGeometry(Rm(), 128), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false }));
    m.position.copy(center()); m.position.z = -CFG.cut;
    return m;
  }

  function planet() {
    const map = SPACE.texture(K, R, "earth");
    const mat = new THREE.MeshStandardMaterial({ map, roughness: 0.9, clippingPlanes: [clipPlane] });
    const m = new THREE.Mesh(new THREE.SphereGeometry(Rm(), CFG.earth.segments, CFG.earth.segments), mat);
    m.quaternion.setFromUnitVectors(SPACE.surface(D.site.lat, D.site.lon), V([0, 1, 0]));
    m.position.copy(center());
    return m;
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.01, far: 1e9 }));
    R.localClippingEnabled = true;
    const B = CFG.background, bg = document.createElement("canvas"); [bg.width, bg.height] = B.size;
    const bc = bg.getContext("2d"), grad = bc.createLinearGradient(0, 0, 0, bg.height);
    grad.addColorStop(0, B.top); grad.addColorStop(1, B.bottom); bc.fillStyle = grad; bc.fillRect(0, 0, bg.width, bg.height);
    scene.background = new THREE.CanvasTexture(bg); scene.background.colorSpace = THREE.SRGBColorSpace;
    const Lt = CFG.light;
    scene.add(new THREE.HemisphereLight(Lt.sky, Lt.ground, Lt.hemi));
    const key = new THREE.DirectionalLight(0xffffff, Lt.keyPower); key.position.set(...Lt.key); scene.add(key);
    const fill = new THREE.DirectionalLight(0xcfe0ff, Lt.fillPower); fill.position.set(...Lt.fill); scene.add(fill);
    clipPlane = new THREE.Plane(V([0, 0, -1]), CFG.cut);
    earth = planet(); disc = coreDisc();
    site = new THREE.Group(); site.add(sectionFace(), ...groundPlanes(), ...hole());
    scene.add(earth, disc, site);
    const O = CFG.ocean;
    ocean = new THREE.Mesh(new THREE.PlaneGeometry(O.x[1] - O.x[0], D.trench),
      new THREE.MeshBasicMaterial({ color: O.color, transparent: true, opacity: 0, depthWrite: false }));
    ocean.position.set((O.x[0] + O.x[1]) / 2, -D.trench / 2, 0.01);
    site.add(ocean);
    ballMesh = SPACE.basketball(K, CFG.ball);
    const br = D.ballCm / 200; ballMesh.scale.setScalar(br);
    ballMesh.position.set(D.widthCm / 200 + CFG.ball.gap + br, br, -br - 0.02);
    site.add(ballMesh);
  };

  // ---------- camera ----------
  const poseOf = p => ({ eye: V(p.at).add(V(p.dir).normalize().multiplyScalar(p.dist)), target: V(p.at), up: V([0, 1, 0]), fov: CFG.fov });
  // the near half of the planet is cut away while the camera is close to the site (or always, `open`)
  // the aim point follows the distance itself (not its log), squared, so a deep zoom keeps looking at
  // the site, with the camera above ground, until it is far enough out to take in its next target
  function aim(a, b = a, p = 0, open = false) {
    const pa = poseOf(a), pb = poseOf(b), pose = SPACE.blendPose(pa, pb, p);
    const d = pose.eye.distanceTo(pose.target), da = a.dist, db = b.dist;
    const w = da === db ? p : K.clamp((d - da) / (db - da)) ** 2;   // squared: stay above ground on the way out
    const target = pa.target.clone().lerp(pb.target, w);
    pose.eye = target.clone().add(pose.eye.clone().sub(pose.target)); pose.target = target;
    SPACE.aimCamera(camera, pose);
    // closed while the camera is far from the site, except in the cutaway, which slices the near half
    // away as the camera pulls out past discFrom
    const far = open ? 1 - K.seg(Math.log(d), Math.log(CFG.discFrom), Math.log(CFG.discFrom * CFG.slice))
                     : K.seg(Math.log(pose.eye.length()), Math.log(CFG.openNear), Math.log(CFG.openFar));
    const planetInView = open || far > 0;
    SPACE.clip(camera, d * CFG.nearShare, planetInView ? d * 20 + 2 * Rm() : d * 20);
    clipPlane.constant = CFG.cut + far * 3 * Rm();
    disc.visible = open && d > CFG.discFrom;
    site.visible = d < CFG.siteTo;
    return d;
  }
  const glide = (from, to, t, span = CFG.settle, open = false) => aim(from, to, K.ease(K.seg(t, 0, span)), open);
  const frame = () => R.render(scene, camera);

  // ---------- 2D marks ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const toScreen = v => SPACE.project(K, camera, V(v));
  const popIn = (t, tw) => K.seg(t, tw - 0.1, tw - 0.1 + CFG.pop);
  const fmt = n => Math.round(n).toLocaleString("en-US");
  const Lb = () => D.labels;

  // the hole drawn as a line down to `depth` once it is too thin to see; returns the tip on screen
  function holeLine(depth, alpha = 1) {
    const [x0, y0] = toScreen([0, 0, 0]), [x1, y1] = toScreen([0, -depth, 0]);
    const px = SPACE.screenRadius(K, camera, V([0, -depth / 2, 0]), D.widthCm / 100);
    const a = alpha * (1 - K.seg(px, CFG.line.minPx * 0.5, CFG.line.minPx));
    if (a > 0) {
      const c = K.ctx;
      c.save(); c.globalAlpha = a; c.strokeStyle = K.color("highlight"); c.lineWidth = CFG.line.width; c.lineCap = "round";
      c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); c.stroke(); c.restore();
    }
    return [x1, y1];
  }

  // depth ticks every 2 km, a fixed distance left of the hole on screen
  function gauge(alpha) {
    if (alpha <= 0) return;
    const G = CFG.gauge, c = K.ctx;
    for (let d = 0; d <= D.depth; d += G.every) {
      const [hx, y] = toScreen([0, -d, 0]), x = hx - G.offset;
      c.save(); c.globalAlpha = alpha * 0.8; c.strokeStyle = K.color("label"); c.lineWidth = 3;
      c.beginPath(); c.moveTo(x - G.tick, y); c.lineTo(x, y); c.stroke(); c.restore();
      K.text(`${d / 1000} km`, x - G.tick - G.gap, y, { font: "small", color: "label", align: "right", alpha });
    }
  }

  // a label pill, kept inside the frame's side margins
  function pill(text, x, y, alpha, color = "text") {
    const half = K.measure(text, "label") / 2 + CFG.margin;
    K.pill(text, K.clamp(x, half, K.W - half), y, { alpha, color, font: "label", scale: 0.85 + 0.15 * K.easeBack(alpha) });
  }
  function stat(value, kicker, alpha) {
    const S = CFG.stat;
    K.text(value, K.W / 2, S.y, { font: "stat", color: "highlight", alpha });
    if (kicker) K.text(kicker, K.W / 2, S.y + S.kickerGap, { font: "kicker", alpha });
  }

  // the hot bottom: an orange glow round the tip, pulsing
  function glow(x, y, t, alpha) {
    if (alpha <= 0) return;
    const G = CFG.glow, r = G.radius * (1 + G.pulse * Math.sin(t * G.hz * Math.PI * 2)), c = K.ctx;
    const g = c.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, `rgba(255,240,200,${alpha})`); g.addColorStop(0.3, `rgba(${G.color.join(",")},${0.8 * alpha})`);
    g.addColorStop(1, `rgba(${G.color.join(",")},0)`);
    c.save(); c.globalCompositeOperation = "lighter"; c.fillStyle = g; c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill(); c.restore();
  }

  // 14 slim tower outlines stacked down beside the hole, each the building's true height, popping in from tw
  function towerStack(t, tw, alpha) {
    const T = CFG.towers, h = D.tower.height, c = K.ctx;
    for (let i = 0; i < D.tower.count; i++) {
      const a = alpha * popIn(t, tw + i * T.stagger);
      if (a <= 0) continue;
      const [x, yt] = toScreen([T.x, -i * h, 0]), [, yb] = toScreen([T.x, -(i + 1) * h, 0]), w = T.width, hh = yb - yt;
      c.save(); c.globalAlpha = a; c.fillStyle = `rgba(${T.color.join(",")},0.9)`; c.strokeStyle = "rgba(0,0,0,0.55)"; c.lineWidth = 2;
      c.beginPath();                               // upright: a tower stepping in twice, then a spire
      c.moveTo(x - w / 2, yb - 1); c.lineTo(x + w / 2, yb - 1); c.lineTo(x + w / 2, yb - hh * 0.45);
      c.lineTo(x + w * 0.3, yb - hh * 0.45); c.lineTo(x + w * 0.3, yb - hh * 0.72); c.lineTo(x + w * 0.12, yb - hh * 0.72);
      c.lineTo(x, yt + 1);
      c.lineTo(x - w * 0.12, yb - hh * 0.72); c.lineTo(x - w * 0.3, yb - hh * 0.72); c.lineTo(x - w * 0.3, yb - hh * 0.45);
      c.lineTo(x - w / 2, yb - hh * 0.45); c.closePath();
      c.fill(); c.stroke(); c.restore();
    }
  }

  // ---------- scenes ----------
  const P = CFG.pose;
  window.SCENES = {
    // A hole you could cover with a basketball goes down 12 kilometers. Why did it take 19 years, and why did it stop?
    hook(t, sc) {
      const tb = at(sc, "basketball", 0.8), tg = at(sc, "goes", sc.duration * 0.3), tk = at(sc, "kilometers.", sc.duration * 0.5);
      const ty = at(sc, "19", sc.duration * 0.7), ts = at(sc, "stop?", sc.duration * 0.9);
      const p = K.ease(K.seg(t, tg - 0.2, tk + 0.6));
      aim(P.ball, P.section, p);
      frame();
      const close = 1 - K.seg(p, 0.05, 0.2);
      const [bx, by] = toScreen(ballMesh.position.clone().add(V([0, D.ballCm / 200, 0])));
      const [wx, wy] = toScreen([0, -0.35, 0]);
      pill(Lb().width, wx + 150, wy, popIn(t, 0.3) * close, "highlight");
      pill(Lb().ball, bx, by - CFG.labelGap, popIn(t, tb) * close);
      const [tx, tyy] = holeLine(D.depth * K.seg(p, 0.15, 0.95));
      pill(`${fmt(D.depth * K.easeOut(K.seg(p, 0.15, 0.95)))} ${Lb().depthUnit}`, tx, tyy + CFG.tipGap, K.seg(p, 0.2, 0.3), "highlight");
      gauge(K.seg(p, 0.6, 0.9));
      pill(Lb().years, K.W / 2, CFG.stat.y, popIn(t, ty));
      glow(tx, tyy, t, popIn(t, ts));
    },

    // In 1970, the Soviets started drilling on Russia's Kola Peninsula.
    start(t, sc) {
      const ty = at(sc, "1970,", 0.2), tk = at(sc, "Kola", sc.duration * 0.7);
      aim(P.section, P.globe, K.ease(K.seg(t, 0.1, Math.min(CFG.pull * 1.4, sc.duration * 0.6))));
      frame();
      holeLine(D.depth, 1 - K.seg(t, 0, 0.5));
      const [x, y] = toScreen([0, 0, 0]), c = K.ctx, a = popIn(t, Math.min(tk, sc.duration * 0.6));
      c.save(); c.globalAlpha = a; c.fillStyle = K.color("highlight"); c.beginPath(); c.arc(x, y, 12, 0, Math.PI * 2); c.fill(); c.restore();
      pill(Lb().place, x, y - CFG.labelGap, a);
      stat(String(D.started), null, popIn(t, ty) * (1 - K.seg(t, sc.duration - 0.3, sc.duration)));
    },

    // Stack the world's tallest building 14 times inside it, and there's still room.
    towers(t, sc) {
      const t14 = at(sc, "14", sc.duration * 0.4), tr = at(sc, "room.", sc.duration * 0.85);
      aim(P.globe, P.section, K.ease(K.seg(t, 0, CFG.pull)));
      frame();
      const [tx, ty] = holeLine(D.depth, K.seg(t, CFG.pull * 0.6, CFG.pull));
      gauge(K.seg(t, CFG.pull * 0.6, CFG.pull));
      const show = K.seg(t, CFG.pull * 0.8, CFG.pull);
      towerStack(t, Math.max(t14 - 0.3, CFG.pull), show);
      const [, ys] = toScreen([CFG.towers.x, -D.tower.height * D.tower.count, 0]);
      pill(Lb().room, tx + 170, (ys + ty) / 2, popIn(t, tr), "highlight");
      pill(Lb().tower, K.W / 2, CFG.stat.y, popIn(t, t14));
    },

    // It goes deeper than the deepest point of the ocean.
    trench(t, sc) {
      const td = at(sc, "deeper", 0.3), to = at(sc, "ocean.", sc.duration * 0.7);
      aim(P.section);
      ocean.material.opacity = CFG.ocean.opacity * K.seg(t, 0, 0.6);
      frame();
      holeLine(D.depth); gauge(1);
      towerStack(t, -10, 1 - K.seg(t, 0, 0.4));
      const [ox, oy] = toScreen([(CFG.ocean.x[0] + CFG.ocean.x[1]) / 2, -D.trench, 0]);
      pill(Lb().trench, ox + 60, oy + CFG.labelGap * 0.8, popIn(t, td));
      const [tx, ty] = toScreen([0, -D.depth, 0]);
      pill(Lb().deeper, tx + 120, ty + CFG.tipGap, popIn(t, to), "highlight");
    },

    // By 1989: 12,262 meters, and rock at 180 degrees Celsius,
    bottom(t, sc) {
      const ty = at(sc, "1989,", 0.2), td = at(sc, "12,262", sc.duration * 0.3), th = at(sc, "180", sc.duration * 0.7);
      aim(P.section, P.bottom, K.ease(K.seg(t, 0, CFG.settle)));
      ocean.material.opacity = CFG.ocean.opacity * (1 - K.seg(t, 0, 0.5));
      frame();
      const [tx, tyy] = holeLine(D.depth); gauge(1);
      pill(`${fmt(D.depth * K.easeOut(K.seg(t, td - 0.1, td + 0.8)))} ${Lb().depthUnit}`, tx, tyy + CFG.tipGap, popIn(t, td), "highlight");
      stat(String(D.reached), null, popIn(t, ty) * (1 - K.seg(t, th - 0.3, th - 0.1)));
      glow(tx, tyy, t, K.seg(t, th - 0.2, th + 0.4));
      stat(Lb().temp, null, popIn(t, th));
    },

    // almost twice the forecast, too hot to keep drilling.
    heat(t, sc) {
      const th = at(sc, "hot", sc.duration * 0.6);
      aim(P.bottom);
      frame();
      const [tx, tyy] = holeLine(D.depth); gauge(1);
      glow(tx, tyy, t, 1);
      stat(Lb().temp, Lb().tempKicker, 1);
      pill(Lb().stopped, tx, tyy + CFG.tipGap, popIn(t, th));
    },

    // Zoom out. The center is 6,371 kilometers down. The hole covers 0.2 percent.
    zoom(t, sc) {
      const tc = at(sc, "center", sc.duration * 0.3), tp = at(sc, "0.2", sc.duration * 0.75);
      aim(P.bottom, P.cutaway, K.ease(K.seg(t, 0.1, Math.min(tc + 0.2, sc.duration * 0.4))), true);
      frame();
      holeLine(D.depth, 1 - K.seg(t, 0.2, 0.8));
      const [x0, y0] = toScreen([0, 0, 0]), [x1, y1] = toScreen(center().setZ(0)), c = K.ctx, a = popIn(t, tc);
      c.save(); c.globalAlpha = a; c.strokeStyle = K.color("text"); c.lineWidth = 4; c.setLineDash([16, 12]);
      c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); c.stroke(); c.restore();
      pill(Lb().center, x1, y1 + CFG.labelGap, a);
      const ah = popIn(t, tp);
      c.save(); c.globalAlpha = ah; c.fillStyle = K.color("highlight"); c.beginPath(); c.arc(x0, y0, 9, 0, Math.PI * 2); c.fill(); c.restore();
      pill(Lb().hole, x0, y0 - CFG.labelGap, ah, "highlight");
      stat(D.percent, Lb().percentKicker, ah);
    },

    // Our deepest hole barely scratches Earth. Follow for more.
    follow(t, sc) {
      const tf = at(sc, "Follow", sc.duration * 0.6);
      aim(P.cutaway, P.end, K.ease(K.seg(t, 0, sc.duration)), true);
      frame();
      const [x0, y0] = toScreen([0, 0, 0]), c = K.ctx;
      c.save(); c.fillStyle = K.color("highlight"); c.beginPath(); c.arc(x0, y0, 9, 0, Math.PI * 2); c.fill(); c.restore();
      pill(Lb().hole, x0, y0 - CFG.labelGap, 1 - K.seg(t, tf - 0.3, tf), "highlight");
      K.pill("Follow for more", K.W / 2, K.H * CFG.pillY, { font: "label", alpha: popIn(t, tf) });
    },
  };
})();
