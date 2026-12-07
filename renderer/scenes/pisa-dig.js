// 3D overlay for "how engineers saved the Leaning Tower of Pisa by digging": the tower on its
// ground, cut open below the surface (north to the left, south to the right). Its lean and overhang
// are measured, its weight presses on soft ground that is softer to the south, drills slide in
// under the high north side and draw soil out, the cavities close, and the tower swings back by
// half a degree past a ghost of its 1990 pose. Real footage of the tower plays under the hook's
// first line and under the ending; the 3D canvas steps aside wherever footage shows. Numbers come
// from topic.json data (1 world unit = 1 m); the model, framing and look live in CFG. No shadow
// maps, no heavy geometry: the scene renders on a software GPU in CI.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    background: { top: "#0b1626", bottom: "#33475e", size: [4, 512] },
    light: { key: [-0.45, 0.8, 0.9], keyPower: 2.6, fill: [0.8, 0.3, 0.4], fillPower: 0.6, ambient: 0.35,
             sky: 0xbcd4ff, ground: 0x5a4632, hemi: 0.7 },
    // the tower in its own frame: y up from the top of the foundation (m)
    tower: {
      marble: 0xeee6d4, core: 0x9c917f, rough: 0.75,
      foundation: { radius: 9.8, depth: 3, color: 0x8d8a84, cap: 0x6d6a64 },
      base: { top: 11.6, radius: 7.7, pilasters: 15, pilasterRadius: 0.38 },
      galleries: { count: 6, height: 5.9, wall: 6.4, columns: 30, columnRadius: 0.3, ring: 7.45 },
      belfry: { height: 9.0, wall: 4.9, columns: 16, columnRadius: 0.34, ring: 5.35, roof: 5.6 },
      arcade: 1.0,                                  // height of the band of arches above each colonnade
      cornice: { overhang: 0.35, height: 0.45 },
      segments: 40,
    },
    ghost: { color: 0xffd84d, opacity: 0.6, pad: 0.12 },
    // the ground block, cut along the tower's centre plane (z = 0) so its face shows the layers
    ground: {
      width: 160, depth: 32, back: 70, lawn: 0x4f7a3c, sides: 0x3a2c20,
      px: [1600, 320], seed: 5, grain: 26, strata: { every: 2.2, width: 0.25, wave: 0.35, dark: 0.82 },
      layers: [{ to: 10, color: [146, 112, 76], name: "silt" }, { to: 32, color: [96, 104, 112], name: "clay" }],
      soft: { from: 0, to: 22, depth: 10, color: 0xffd84d, opacity: 0.32 },   // the softer ground south of the centre
    },
    // drills fan out from one spot north of the tower to just under the foundation's north edge
    drills: {
      entry: [-23, 0.3],                            // where the drills go in, at the surface
      tips: [[-9.5, -3.6], [-7.5, -5.2], [-5.5, -6.8]], z: 0.45, radius: 0.36, color: 0xb8c2cc,
      stagger: 0.25, slide: 1.1,
      grains: 9, grainSize: 0.55, grainColor: 0xc08a50, speed: 0.55,
      cavity: { radius: [2.2, 1.2], color: 0x140d08, z: 0.08 },
    },
    // the soil taken out, as one cube; it lands this long (s) after "38", the swing starts this long after "top"
    cube: { at: [-29, 0, -3], color: 0x9a6a3c, rough: 0.9, landAfter: 0.3, swingAfter: 0.3 },
    // camera poses: aim point (m), dist (m), yaw and pitch (radians)
    pose: {
      hook: { at: [1, 24, 0], dist: 135, yaw: 0.32, pitch: 0.1 },
      hookDig: { at: [-4, 22, 0], dist: 160, yaw: 0.15, pitch: 0.04 },
      full: { at: [2, 26, 0], dist: 160, yaw: 0.0, pitch: 0.02 },
      upper: { at: [7, 38, 0], dist: 80, yaw: 0.0, pitch: 0.0 },
      top: { dist: 30, yaw: 0.0, pitch: 0.0, inset: -1.5 },   // aimed just inside the swing-back measure (m)
      section: { at: [0, -2, 0], dist: 96, yaw: 0.05, pitch: 0.02 },
      north: { at: [-15, -2, 0], dist: 70, yaw: 0.12, pitch: 0.02 },
      cube: { at: [-17, 6, 0], dist: 100, yaw: 0.18, pitch: 0.08 },
      end: { at: [4, 30, 0], dist: 175, yaw: -0.25, pitch: 0.08 },
    },
    seventhFloor: 47.0,                           // height of the seventh floor along the axis (m)
    angle: { reach: 66, arc: 0.85, dash: [14, 12], labelGap: 70 },   // lines reach this far up (m); arc at this share of them
    bar: { tick: 18, width: 4, bold: 7, gap: 40 },
    arrow: { width: 10, head: 30, color: "highlight" },
    weight: { from: 28, to: 4, labelGap: 60 },
    press: { count: 7, from: -8.5, to: 8.5, below: 0.6, base: 46, grow: 62, speed: 0.9 },
    creep: { length: 120, pulse: 18, hz: 1.4, lift: 70 },
    settleArrows: { xs: [-9, -7, -5], top: 0, length: 70, hz: 1.2 },
    compass: { y: -1.4, x: 30 },
    overhangLabel: 9,                             // m right of the axis where the overhang's figure sits
    swingLabel: { gap: 40, pill: 90, rise: 170 },  // px: the swing-back figure and the year pills beside the gap
    // labels: where each points (m, when not a part of the model) and where its text sits (px)
    labels: {
      name: { side: 1, lift: 110, reach: 90 },
      soft: { at: [-16, -6, 0], side: -1, lift: -160, reach: 60 },
      softer: { at: [14, -5, 0], side: 1, lift: -170, reach: 60, color: "highlight" },
      high: { side: -1, lift: 200, reach: 120 },
      drills: { along: 0.45, side: -1, lift: -200, reach: 40 },
    },
    labelReach: 210, edge: 140, statY: 330, kickerY: 250, statLabelGap: 110,
  };
  let K, D, R, scene, camera, bgScene, bgCamera;
  let lean, ghost, soft, drills, cube;
  const { V } = SPACE;
  const TAU = Math.PI * 2;
  const rad = deg => (deg * Math.PI) / 180;
  const fmt = n => n.toLocaleString("en-US");
  const T0 = () => CFG.tower;
  const towerTop = () => T0().base.top + T0().galleries.count * T0().galleries.height + T0().belfry.height;
  const sink0 = () => T0().foundation.radius * Math.sin(rad(D.leanDeg));   // keeps the north edge at the surface in 1990

  // ---------- builders ----------
  function backgroundScene() {
    const B = CFG.background, cv = document.createElement("canvas");
    [cv.width, cv.height] = B.size;
    const c = cv.getContext("2d"), g = c.createLinearGradient(0, 0, 0, cv.height);
    g.addColorStop(0, B.top); g.addColorStop(1, B.bottom);
    c.fillStyle = g; c.fillRect(0, 0, cv.width, cv.height);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    const s = new THREE.Scene(); s.background = tex;
    return s;
  }

  function cylinder(radius, height, y, material, { segments = T0().segments, open = false } = {}) {
    const m = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, height, segments, 1, open), material);
    m.position.y = y + height / 2;
    return m;
  }

  // a ring of columns as one instanced mesh
  function colonnade(count, ring, radius, height, y, material) {
    const geo = new THREE.CylinderGeometry(radius, radius, height, 10);
    const mesh = new THREE.InstancedMesh(geo, material, count), m = new THREE.Matrix4();
    for (let i = 0; i < count; i++) {
      const a = (i / count) * TAU;
      mesh.setMatrixAt(i, m.makeTranslation(ring * Math.cos(a), y + height / 2, ring * Math.sin(a)));
    }
    return mesh;
  }

  // the tower above the foundation: a blind-arcaded base, six open galleries and the belfry
  function makeTower() {
    const Tw = T0(), g = new THREE.Group(), Cn = Tw.cornice;
    const marble = new THREE.MeshStandardMaterial({ color: Tw.marble, roughness: Tw.rough });
    const core = new THREE.MeshStandardMaterial({ color: Tw.core, roughness: Tw.rough });
    const ledge = (r, y) => g.add(cylinder(r + Cn.overhang, Cn.height, y - Cn.height / 2, marble));
    const arcade = (r, top) => cylinder(r, Tw.arcade, top - Tw.arcade, marble, { open: true });
    const B = Tw.base, G = Tw.galleries, Bf = Tw.belfry;
    g.add(cylinder(B.radius, B.top, 0, marble), colonnade(B.pilasters, B.radius, B.pilasterRadius, B.top, 0, marble));
    for (let i = 0; i < G.count; i++) {
      const y = B.top + i * G.height;
      ledge(B.radius, y);
      g.add(cylinder(G.wall, G.height, y, core), colonnade(G.columns, G.ring, G.columnRadius, G.height, y, marble),
        arcade(G.ring + G.columnRadius, y + G.height));
    }
    const yb = B.top + G.count * G.height;
    ledge(B.radius, yb);
    g.add(cylinder(Bf.wall, Bf.height, yb, core), colonnade(Bf.columns, Bf.ring, Bf.columnRadius, Bf.height, yb, marble),
      arcade(Bf.ring + Bf.columnRadius, yb + Bf.height));
    ledge(Bf.ring, yb + Bf.height);
    g.add(cylinder(Bf.roof, Cn.height, yb + Bf.height, marble));
    // the foundation: its back half sits inside the ground block, its cut face shows on the section
    const F = Tw.foundation;
    const half = new THREE.Mesh(new THREE.CylinderGeometry(F.radius, F.radius, F.depth, Tw.segments, 1, false, Math.PI / 2, Math.PI),
      new THREE.MeshStandardMaterial({ color: F.color, roughness: 0.9 }));
    half.position.y = -F.depth / 2;
    const cap = new THREE.Mesh(new THREE.PlaneGeometry(2 * F.radius, F.depth), new THREE.MeshStandardMaterial({ color: F.cap, roughness: 0.9 }));
    cap.position.set(0, -F.depth / 2, 0.03);
    g.add(half, cap);
    return g;
  }

  // the 1990 pose as an envelope drawn from the inside: the tower hides all of it except where the
  // two no longer overlap, so it reads as an outline and the swing back shows as a sliver beside it
  function makeGhost() {
    const Tw = T0(), Gh = CFG.ghost, g = new THREE.Group();
    const mat = new THREE.MeshBasicMaterial({ color: Gh.color, transparent: true, opacity: Gh.opacity, depthWrite: false,
      toneMapped: false, side: THREE.BackSide });
    const yb = Tw.base.top + Tw.galleries.count * Tw.galleries.height;
    g.add(cylinder(Tw.base.radius + Tw.cornice.overhang + Gh.pad, yb, 0, mat),
      cylinder(Tw.belfry.ring + Tw.cornice.overhang + Gh.pad, Tw.belfry.height, yb, mat));
    return g;
  }

  function sectionTexture() {
    const G = CFG.ground, [w, h] = G.px, cv = document.createElement("canvas");
    cv.width = w; cv.height = h;
    const c = cv.getContext("2d"), img = c.createImageData(w, h), r = K.rng(G.seed);
    for (let j = 0; j < h; j++) {
      const depth = (j / h) * G.depth, layer = G.layers.find(l => depth <= l.to) || G.layers[G.layers.length - 1], St = G.strata;
      for (let i = 0; i < w; i++) {
        const n = (K.vnoise(i * 0.03, j * 0.08, 1) - 0.5) * G.grain + (r() - 0.5) * G.grain * 0.5, o = (j * w + i) * 4;
        const band = ((depth + St.wave * Math.sin(i * 0.01) + St.wave * K.vnoise(i * 0.004, 0, 3)) % St.every) < St.width ? St.dark : 1;
        img.data[o] = (layer.color[0] + n) * band; img.data[o + 1] = (layer.color[1] + n) * band; img.data[o + 2] = (layer.color[2] + n) * band;
        img.data[o + 3] = 255;
      }
    }
    c.putImageData(img, 0, 0);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  function makeGround() {
    const G = CFG.ground, plain = color => new THREE.MeshStandardMaterial({ color, roughness: 0.95 });
    const face = new THREE.MeshStandardMaterial({ map: sectionTexture(), roughness: 0.95 });
    const block = new THREE.Mesh(new THREE.BoxGeometry(G.width, G.depth, G.back),
      [plain(G.sides), plain(G.sides), plain(G.lawn), plain(G.sides), face, plain(G.sides)]);
    block.position.set(0, -G.depth / 2, -G.back / 2);
    const S = G.soft;
    soft = new THREE.Mesh(new THREE.PlaneGeometry(S.to - S.from, S.depth),
      new THREE.MeshBasicMaterial({ color: S.color, transparent: true, opacity: 0, depthWrite: false }));
    soft.position.set((S.from + S.to) / 2, -S.depth / 2, 0.02);
    return [block, soft];
  }

  // a capsule-free rod laid from a to b
  function rod(a, b, radius, material) {
    const d = b.clone().sub(a), m = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, 1, 12), material);
    m.quaternion.setFromUnitVectors(V([0, 1, 0]), d.clone().normalize());
    m.userData = { a, b };
    return m;
  }

  function makeDrills() {
    const Dr = CFG.drills, g = new THREE.Group(), steel = new THREE.MeshStandardMaterial({ color: Dr.color, metalness: 0.6, roughness: 0.35 });
    const entry = V([...Dr.entry, Dr.z]);
    const grainGeo = new THREE.SphereGeometry(Dr.grainSize, 8, 6), grainMat = new THREE.MeshStandardMaterial({ color: Dr.grainColor, roughness: 1 });
    const holeMat = new THREE.MeshBasicMaterial({ color: Dr.cavity.color });
    const tubes = Dr.tips.map(([x, y]) => {
      const tip = V([x, y, Dr.z]), tube = rod(entry, tip, Dr.radius, steel);
      const grains = new THREE.InstancedMesh(grainGeo, grainMat, Dr.grains);
      const hole = new THREE.Mesh(new THREE.CircleGeometry(1, 32), holeMat);
      hole.position.set(x, y, Dr.cavity.z);
      g.add(tube, grains, hole);
      return { tube, grains, hole, entry, tip };
    });
    return { group: g, tubes };
  }

  function makeCube(material) {
    const s = Math.cbrt(D.soilM3), m = new THREE.Mesh(new THREE.BoxGeometry(s, s, s), material);
    m.position.set(CFG.cube.at[0], CFG.cube.at[1] + s / 2, CFG.cube.at[2]);
    return m;
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure }));
    scene.background = null; R.autoClear = false;
    bgScene = backgroundScene(); bgCamera = new THREE.PerspectiveCamera(CFG.fov, K.W / K.H, 0.1, 100);
    lean = new THREE.Group(); lean.add(makeTower());
    ghost = makeGhost();
    drills = makeDrills();
    cube = makeCube(new THREE.MeshStandardMaterial({ color: CFG.cube.color, roughness: CFG.cube.rough }));
    const L = CFG.light, key = new THREE.DirectionalLight(0xffffff, L.keyPower), fill = new THREE.DirectionalLight(0xffffff, L.fillPower);
    key.position.set(...L.key); fill.position.set(...L.fill);
    scene.add(lean, ghost, drills.group, cube, ...makeGround(), key, fill,
      new THREE.AmbientLight(0xffffff, L.ambient), new THREE.HemisphereLight(L.sky, L.ground, L.hemi));
  };

  // ---------- state ----------
  // tilt: degrees from vertical toward the south (+x); the foundation turns about its top centre
  function pose(tilt) {
    lean.rotation.z = -rad(tilt);
    lean.position.y = -sink0();
    lean.updateMatrixWorld(true);
  }
  function setGhost(visible, fade = 1) {
    ghost.visible = visible && fade > 0;
    ghost.children.forEach(m => { m.material.opacity = CFG.ghost.opacity * fade; });
    ghost.rotation.z = -rad(D.leanDeg); ghost.position.y = -sink0();
    ghost.updateMatrixWorld(true);
  }
  const onAxis = h => lean.localToWorld(V([0, h, 0]));
  const ghostAxis = h => ghost.localToWorld(V([0, h, 0]));
  const fixed = p => D.leanDeg - D.fixDeg * p;   // the tilt as the fix plays out (p from 0 to 1)

  // drills: slide (0..1 per tube, staggered), pull (grains flowing), hole (cavity size 0..1)
  function setDrills(T, { visible = true, slide = 1, pull = 0, hole = 0, count = drills.tubes.length } = {}) {
    const Dr = CFG.drills, m = new THREE.Matrix4();
    drills.group.visible = visible;
    drills.tubes.forEach((d, i) => {
      const s = i < count ? K.easeOut(K.clamp(slide * (1 + Dr.stagger * (drills.tubes.length - 1)) - i * Dr.stagger)) : 0;
      const end = d.entry.clone().lerp(d.tip, s), len = Math.max(1e-3, end.distanceTo(d.entry));
      d.tube.visible = s > 0;
      d.tube.position.copy(d.entry).add(end).multiplyScalar(0.5); d.tube.scale.set(1, len, 1);
      d.grains.visible = pull > 0 && s >= 1;
      for (let k = 0; k < Dr.grains; k++) {
        const u = (((T * Dr.speed + k / Dr.grains) % 1) + 1) % 1, p = d.tip.clone().lerp(d.entry, u);
        d.grains.setMatrixAt(k, m.makeScale(pull, pull, pull).setPosition(p));
      }
      d.grains.instanceMatrix.needsUpdate = true;
      d.hole.visible = hole > 0;
      d.hole.scale.set(Dr.cavity.radius[0] * hole, Dr.cavity.radius[1] * hole, 1);
    });
  }

  // ---------- camera ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const P = CFG.pose, Lb = CFG.labels;
  function mix(a, b, p) {
    return { at: a.at.map((v, i) => K.lerp(v, b.at[i], p)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)),
             yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) };
  }
  function view(p) {
    const target = V(p.at), cp = Math.cos(p.pitch);
    camera.position.copy(target).add(V([Math.sin(p.yaw) * cp, Math.sin(p.pitch), Math.cos(p.yaw) * cp]).multiplyScalar(p.dist));
    camera.up.set(0, 1, 0); camera.lookAt(target);
    SPACE.clip(camera, p.dist * 0.05, p.dist * 10);
    camera.updateMatrixWorld();
  }
  const glide = (a, b, p) => view(mix(a, b, K.ease(p)));

  // the 3D canvas steps aside (fades) wherever real footage shows underneath
  function frame(sc, t) {
    const drawn = 1 - K.brollVisible(sc, t);
    K.glCanvas.style.opacity = String(drawn);
    if (drawn > 0) { R.clear(); R.render(bgScene, bgCamera); R.clearDepth(); R.render(scene, camera); }
    return drawn;
  }

  // ---------- 2D annotations ----------
  const c2 = () => K.ctx;
  const inside = (x, half = 0) => K.clamp(x, CFG.edge + half, K.W - CFG.edge - half);   // half: half the text's width
  function stat(value, label, alpha) {
    K.text(value, K.W / 2, CFG.statY, { font: "stat", color: "highlight", alpha });
    if (label) K.text(label, K.W / 2, CFG.statY + CFG.statLabelGap, { font: "label", alpha });
  }
  const kicker = (str, alpha) => K.pill(str, K.W / 2, CFG.kickerY, { alpha, font: "label" });
  // a label with a leader line to a 3D point; side: -1 puts the text left of it
  function tag(title, v, alpha, { side = 1, lift = 120, reach = CFG.labelReach, color = "text" } = {}) {
    if (alpha <= 0) return;
    const [x, y] = project(v), lx = inside(x + side * reach, K.measure(title, "label") / 2 - CFG.edge / 2), ly = y - lift;
    K.leader(x, y, lx - side * 20, ly + (lift >= 0 ? 30 : -30), alpha);
    K.text(title, lx, ly, { font: "label", color, alpha });
  }
  function line(a, b, alpha, { dash = null, width = CFG.bar.width, color = "label" } = {}) {
    if (alpha <= 0) return;
    const c = c2();
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color); c.lineWidth = width;
    if (dash) c.setLineDash(dash);
    c.beginPath(); c.moveTo(...a); c.lineTo(...b); c.stroke(); c.restore();
  }
  // a measuring bar between two screen points with end ticks, label beside its middle
  function bar(a, b, label, alpha, { below = true, font = "title", color = "label", width = CFG.bar.width } = {}) {
    if (alpha <= 0) return;
    const B = CFG.bar, c = c2(), dx = b[0] - a[0], dy = b[1] - a[1], n = Math.hypot(dx, dy) || 1;
    const nx = -dy / n, ny = dx / n;
    line(a, b, alpha, { color, width });
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color); c.lineWidth = width; c.beginPath();
    for (const p of [a, b]) { c.moveTo(p[0] - nx * B.tick, p[1] - ny * B.tick); c.lineTo(p[0] + nx * B.tick, p[1] + ny * B.tick); }
    c.stroke(); c.restore();
    if (!label) return;
    const s = below ? 1 : -1;
    K.text(label, inside((a[0] + b[0]) / 2), (a[1] + b[1]) / 2 + s * (B.gap + 20), { font, alpha });
  }
  function arrow(from, to, alpha, { width = CFG.arrow.width, head = CFG.arrow.head, color = CFG.arrow.color } = {}) {
    if (alpha <= 0) return;
    const c = c2(), dx = to[0] - from[0], dy = to[1] - from[1], n = Math.hypot(dx, dy) || 1, ux = dx / n, uy = dy / n;
    const base = [to[0] - ux * head, to[1] - uy * head];
    c.save(); c.globalAlpha = alpha; c.strokeStyle = c.fillStyle = K.color(color); c.lineWidth = width; c.lineCap = "round";
    c.beginPath(); c.moveTo(...from); c.lineTo(...base); c.stroke();
    c.beginPath(); c.moveTo(...to); c.lineTo(base[0] - uy * head * 0.6, base[1] + ux * head * 0.6);
    c.lineTo(base[0] + uy * head * 0.6, base[1] - ux * head * 0.6); c.closePath(); c.fill(); c.restore();
  }
  // the lean as an angle between true vertical and the tower's axis, both drawn up from the base
  function angle(tilt, label, alpha) {
    if (alpha <= 0) return;
    const A = CFG.angle, base = project(onAxis(0)), up = project(onAxis(0).add(V([0, A.reach, 0])));
    const axis = project(onAxis(A.reach)), c = c2();
    line(base, up, alpha, { dash: A.dash, color: "text" });
    line(base, axis, alpha, { color: "highlight" });
    const a0 = Math.atan2(up[1] - base[1], up[0] - base[0]), a1 = Math.atan2(axis[1] - base[1], axis[0] - base[0]);
    const r = A.arc * Math.hypot(axis[0] - base[0], axis[1] - base[1]);
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = CFG.bar.width;
    c.beginPath(); c.arc(base[0], base[1], r, a0, a1); c.stroke(); c.restore();
    K.text(label, base[0] + r * Math.cos(a1) + A.labelGap, base[1] + r * Math.sin(a1), { font: "title", color: "highlight", align: "left", alpha });
  }
  function compass(alpha) {
    if (alpha <= 0) return;
    const C = CFG.compass;
    for (const [name, x] of [["North", -C.x], ["South", C.x]]) {
      const [px, py] = project(V([x, C.y, 0.1]));
      K.pill(name, inside(px), py, { alpha });
    }
  }
  // the overhang at the seventh floor: from the vertical above the base to the tower's axis
  function overhang(label, alpha) {
    if (alpha <= 0) return;
    const p = onAxis(CFG.seventhFloor), q = V([onAxis(0).x, p.y, 0]), a = project(q), b = project(p), base = project(onAxis(0));
    line(base, a, alpha, { dash: CFG.angle.dash, color: "text" });
    line(base, b, alpha, { color: "highlight" });
    bar(a, b, null, alpha, { color: "highlight", width: CFG.bar.bold });
    const [lx, ly] = project(p.clone().add(V([CFG.overhangLabel, 0, 0])));
    K.text(label, lx, ly, { font: "title", color: "highlight", align: "left", alpha });
  }

  // the swing back is measured where it reaches the narrated shift, on the south rim of the top
  function swingMark() {
    const lost = Math.abs(Math.sin(rad(D.leanDeg)) - Math.sin(rad(D.leanDeg - D.fixDeg)));
    const h = Math.min((D.shiftCm / 100) / lost, towerTop()), rim = V([T0().belfry.ring + T0().cornice.overhang, 0, 0]);
    return { ghost: ghostAxis(h).add(rim), now: onAxis(h).add(rim) };
  }
  const topPose = () => ({ ...P.top, at: swingMark().now.add(V([P.top.inset, 0, 0])).toArray() });

  // ---------- scenes ----------
  window.SCENES = {
    // To stop a falling tower, you would never dig under it. But in 1999, that is what engineers did in Pisa.
    hook(t, sc) {
      const tb = at(sc, "But", 3.0), t99 = at(sc, "1999,", 3.4), te = at(sc, "engineers", 4.6), tp = at(sc, "Pisa.", 5.6);
      pose(D.leanDeg); setGhost(false); cube.visible = false;
      setDrills(t, { slide: K.seg(t, te - 0.2, te + CFG.drills.slide), count: 1 });
      glide(P.hook, P.hookDig, K.seg(t, tb - 0.2, sc.duration));
      const drawn = frame(sc, t);
      kicker(`Pisa, ${D.digYear}`, drawn * K.seg(t, t99 - 0.2, t99 + 0.2) * (1 - K.seg(t, tp - 0.5, tp - 0.2)));
      tag("Leaning Tower of Pisa", onAxis(towerTop()), drawn * K.seg(t, tp - 0.3, tp + 0.1), Lb.name);
    },

    // By 1990, it leaned 5.5 degrees, its top 4.5 meters out, and still moving.
    lean(t, sc, T) {
      const t90 = at(sc, "1990,", 0.3), t55 = at(sc, "5.5", 2.0), t45 = at(sc, "4.5", 4.1), tm = at(sc, "moving.", 6.8);
      pose(D.leanDeg); setGhost(false); cube.visible = false; setDrills(t, { slide: 1 - K.seg(t, 0, CFG.drills.slide), count: 1 });
      view(t < t45 - 0.4 ? mix(P.hookDig, P.full, K.ease(K.seg(t, 0, t55))) : mix(P.full, P.upper, K.ease(K.seg(t, t45 - 0.4, t45 + 0.4))));
      frame(sc, t);
      kicker(`${D.closedYear}`, K.seg(t, t90 - 0.2, t90 + 0.2) * (1 - K.seg(t, t45 - 0.6, t45 - 0.3)));
      angle(D.leanDeg, `${D.leanDeg}°`, K.seg(t, t55 - 0.2, t55 + 0.2) * (1 - K.seg(t, t45 - 0.5, t45 - 0.2)));
      overhang(`${D.overhangM} m`, K.seg(t, t45 - 0.1, t45 + 0.3));
      const C = CFG.creep, top = project(onAxis(towerTop())), a = K.seg(t, tm - 0.5, tm), push = C.pulse * Math.sin(TAU * C.hz * T);
      const y = top[1] - C.lift;
      arrow([top[0], y], [top[0] + C.length + push, y], a);
      K.text(`${D.creepMmYear} mm a year`, top[0] + C.length / 2, y - 60, { font: "label", alpha: a });
    },

    // Its 14,500 tonnes sit on soft ground, softer to the south. That side kept sinking.
    soil(t, sc, T) {
      const tw = at(sc, "14,500", 0.3), tg = at(sc, "soft", 2.1), ts = at(sc, "softer", 3.1), tk = at(sc, "sinking.", 6.1);
      pose(D.leanDeg); setGhost(false); cube.visible = false; setDrills(t, { visible: false });
      soft.material.opacity = CFG.ground.soft.opacity * K.seg(t, ts - 0.2, ts + 0.3) * (0.75 + 0.25 * Math.sin(TAU * T));
      glide(P.upper, P.section, K.seg(t, 0, tg));
      frame(sc, t);
      const W = CFG.weight, a = K.seg(t, tw - 0.3, tw + 0.1);
      const from = project(onAxis(W.from)), to = project(onAxis(W.to).setX(onAxis(W.from).x));
      arrow(from, to, a);
      K.pill(`${fmt(D.tonnes)} tonnes`, from[0], from[1] - W.labelGap, { alpha: a, font: "label" });
      const G = CFG.ground;
      tag(`Soft ${G.layers[0].name} and ${G.layers[1].name}`, V(Lb.soft.at), K.seg(t, tg - 0.2, tg + 0.2) * (1 - K.seg(t, ts - 0.3, ts)), Lb.soft);
      tag("Softer", V(Lb.softer.at), K.seg(t, ts - 0.1, ts + 0.3), Lb.softer);
      compass(K.seg(t, ts - 0.4, ts));
      // the ground presses back harder under the south edge; there it gives way
      const Pr = CFG.press, k = K.seg(t, tk - 0.6, tk + 0.2);
      for (let i = 0; i < Pr.count; i++) {
        const u = i / (Pr.count - 1), x = K.lerp(Pr.from, Pr.to, u), foot = lean.localToWorld(V([x, -T0().foundation.depth - Pr.below, 0]));
        const [px, py] = project(foot), len = Pr.base + Pr.grow * u * (0.6 + 0.4 * Math.sin(TAU * Pr.speed * T)) * k;
        arrow([px, py], [px, py + len], K.seg(t, tw + 0.2, tw + 0.6) * (0.5 + 0.5 * u), { width: 6, head: 18, color: u > 0.5 ? "highlight" : "label" });
      }
    },

    // So drills slid in under the high side and pulled out soil, 15 to 20 liters at a time.
    dig(t, sc, T) {
      const td = at(sc, "drills", 0.3), th = at(sc, "high", 1.4), tp = at(sc, "pulled", 1.9), t15 = at(sc, "15", 3.0);
      pose(D.leanDeg); setGhost(false); cube.visible = false;
      setDrills(T, { slide: K.seg(t, td - 0.2, td + CFG.drills.slide), pull: K.seg(t, tp - 0.1, tp + 0.3), hole: 0.6 * K.seg(t, tp, sc.duration) });
      soft.material.opacity = 0;
      glide(P.section, P.north, K.seg(t, 0, td + 0.6));
      frame(sc, t);
      const north = lean.localToWorld(V([-T0().foundation.radius, 0, 0]));
      tag("High side", north, K.seg(t, th - 0.2, th + 0.2), Lb.high);
      tag("Drills", drills.tubes[0].entry.clone().lerp(drills.tubes[0].tip, Lb.drills.along), K.seg(t, td - 0.1, td + 0.3) * (1 - K.seg(t, th - 0.3, th)), Lb.drills);
      const L = D.litersPerPass;
      stat(`${L[0]}–${L[1]} L`, "each time", K.seg(t, t15 - 0.2, t15 + 0.2));
      compass(1 - K.seg(t, 0, 0.5));
    },

    // 38 cubic meters in all. The high side settled, and the top swung back 45 centimeters.
    settle(t, sc, T) {
      const t38 = at(sc, "38", 0.2), ts = at(sc, "settled,", 3.0), tt = at(sc, "top", 4.3), t45 = at(sc, "45", 5.4);
      const Cu = CFG.cube, close = K.seg(t, ts - 0.2, tt), swing = K.ease(K.seg(t, tt + Cu.swingAfter, t45 + Cu.swingAfter));
      pose(fixed(swing)); setGhost(t > ts); cube.visible = true;
      cube.scale.setScalar(K.easeBack(K.seg(t, t38 + Cu.landAfter, t38 + Cu.landAfter + 0.5)) * (1 - K.seg(t, ts - 0.4, ts)) + 1e-3);
      setDrills(T, { pull: 1 - close, hole: 0.6 + 0.4 * K.seg(t, 0, t38) - close });
      view(t < tt - 0.4 ? mix(P.north, P.cube, K.ease(K.seg(t, 0, t38 + 0.6))) : mix(P.cube, topPose(), K.ease(K.seg(t, tt - 0.4, tt + 0.4))));
      frame(sc, t);
      const s = Math.cbrt(D.soilM3), top = project(V([CFG.cube.at[0], s + 1, CFG.cube.at[2]]));
      K.text(`${D.soilM3} m³`, top[0], top[1] - 60, { font: "title", alpha: K.seg(cube.scale.x, 0.5, 0.9) });
      const Sa = CFG.settleArrows, down = K.seg(t, ts - 0.2, ts + 0.2) * (1 - K.seg(t, tt - 0.6, tt - 0.3));
      for (const x of Sa.xs) {
        const [px, py] = project(V([x, Sa.top, 0.5])), off = (T * Sa.hz % 1) * 30;
        arrow([px, py - Sa.length + off], [px, py + off], down, { width: 6, head: 18 });
      }
      const m = swingMark(), g = project(m.ghost), n = project(m.now), a = K.seg(t, t45 - 0.2, t45 + 0.2);
      bar(n, g, null, a, { color: "highlight", width: CFG.bar.bold });
      K.text(`${D.shiftCm} cm`, g[0] + CFG.swingLabel.gap, g[1], { font: "title", color: "highlight", align: "left", alpha: a });
      const Sl = CFG.swingLabel;
      K.pill(`${D.closedYear}`, g[0] + Sl.pill, g[1] - Sl.rise, { alpha: a, color: "highlight" });
      K.pill(`${D.doneYear}`, n[0] - Sl.pill, n[1] + Sl.rise, { alpha: a });
    },

    // Back to its lean of 1838, and safe for at least 200 years. Strange, because
    loop(t, sc) {
      const t18 = at(sc, "1838,", 1.9), ta = at(sc, "and", 2.5), t2 = at(sc, "200", 4.6), tst = at(sc, "Strange,", 5.6);
      pose(fixed(1)); setGhost(true, 1 - K.seg(t, 0, t18)); cube.visible = false; setDrills(t, { visible: false });
      view(t < tst - 0.05 ? mix(topPose(), P.end, K.ease(K.seg(t, 0, ta))) : P.hook);
      frame(sc, t);
      stat(`${D.backToYear}`, `−${D.fixDeg}°: the same lean as then`, K.seg(t, t18 - 0.3, t18 + 0.1) * (1 - K.seg(t, ta - 0.1, ta + 0.2)));
      stat(`${D.safeYears}+`, "years, at least", K.seg(t, t2 - 0.3, t2 + 0.1) * (1 - K.seg(t, tst - 0.3, tst)));
    },
  };
})();
