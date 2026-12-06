// 3D overlay for "the blind spot": a striped test card with a cross and a dot, seen first person so
// the viewer can make the dot vanish on their own phone, then the camera pulls back to a cut-open
// eye that looks at the card. Light from the cross lands on the fovea and light from the dot lands on
// the optic disc, where the nerve fibres leave and there are no light sensors. Back on the card the
// hole is drawn to scale (moons stacked inside it) and mirrored for the other eye.
// World units are millimetres: the eye's nodal point sits at the origin looking down -z, the card
// lies in the plane z = -CFG.card.distance. Angles and labels come from topic.json data; layout and
// look live in CFG.
"use strict";
(() => {
  const CFG = {
    exposure: 1.0,
    background: "#05070b",
    // first-person framing: where the cross and the dot sit on screen when the test is running
    pov: { crossX: 170, dotX: 910, y: 760, camZ: -14 },
    card: {
      distance: 60,                                   // mm from the nodal point to the card
      extent: [-12, 30, -26, 18],                     // x0, x1, y0, y1 of the 3D card (mm)
      px: 2048,                                       // texture width of the 3D card
      bg: "#0c1624", stripe: "rgba(94,200,255,0.32)", period: 0.95, thick: 0.3,
      cross: { color: "#ffffff", arm: 1.1, width: 0.24 },
      dot: { color: "#ffd84d", radius: 1.0 },
      ring: { color: "rgba(255,255,255,0.55)", radius: 2.2, width: 0.12, pulse: 0.5 },
    },
    hole: { dark: "rgba(2,4,8,0.94)", outline: "#ffd84d", width: 5, dash: [16, 12], brush: "rgba(255,216,77,0.9)", brushWidth: 6,
            glow: "rgba(255,216,77,0.18)" },
    bracket: { gap: 120, tick: 22, width: 5, labelGap: 58 },
    zoom: { size: 2.6, other: 0.5 },                  // card scale against the first-person view
    moons: { stagger: 0.07, pop: 0.3, spin: 0.15, labelGap: 40, texture: [256, 128], seed: 5,
             base: [150, 148, 142], maria: [92, 92, 90], noise: 2.4 },
    eye: {
      radius: 12, behind: 5,                          // eyeball radius; its centre this far behind the nodal point
      cut: 1.2,                                       // everything above this height is cut away to show the inside
      cap: 28.6,                                      // degrees from the front axis where the cornea starts
      retina: 11.6, retinaColor: 0xc4553e, sclera: 0xf1ebe2, edge: 0xd9cfc2,
      cornea: { radius: 7.8, color: 0xbfe6ff, opacity: 0.22 },
      iris: { inner: 1.9, outer: 5.6, z: -5.2, color: 0x3b6f86 },
      lens: { size: [4.4, 4.4, 1.9], z: -3.6, color: 0xdff3ff, opacity: 0.45 },
      disc: { radius: 0.9, color: 0xf6e7b5, lift: 0.08 },
      fovea: { radius: 0.6, color: 0x8a2a1c },
      nerve: { radius: 1.6, length: 16, color: 0xe9dcc0 },
    },
    fibres: { count: 260, steps: 20, reach: 78, color: [1.0, 0.92, 0.62], pulse: 26, speed: 5, lift: 0.55, bundle: 0.85 },   // the fibre layer lies over the sensors
    sensors: { count: 2600, reach: 74, size: [0.11, 0.42], color: 0xff9a72, glow: 0xffc46b, gap: 0.25, lift: 0.2 },
    light: { key: [0.3, 1, 0.5], power: 2.6, ambient: 1.1, inner: 1.6 },
    rays: { cross: "#ffffff", dot: "#ffd84d", width: 5, glow: 18 },
    // camera poses in world mm: position, aim point and vertical field of view (degrees)
    shot: {
      overview: { pos: [-16, 70, 52], look: [3, -2, -6], fov: 48 },
      nerve: { pos: [5, 12, 4], look: [-4.6, -1.2, 15.4], fov: 46 },
    },
    fade: 0.4,                                        // seconds of a cross-dissolve between the card and the eye
    pillY: 0.72,
    edge: 90,
  };
  let K, D, L, R, world, camera, eye, card, fibres, sensors, moonTex;
  const { V } = SPACE;
  const TAU = Math.PI * 2;
  const rad = THREE.MathUtils.degToRad;
  const C = CFG.card, E = CFG.eye;
  const dotMm = () => C.distance * Math.tan(rad(D.blindSpot.offDeg));

  // ---------- the card: one painter for the 2D first-person view and the 3D card's texture ----------
  // a view maps card mm to pixels: px = ox + x * s, py = oy - y * s (the cross is at ox, oy)
  const baseView = () => ({ ox: CFG.pov.crossX, oy: CFG.pov.y, s: (CFG.pov.dotX - CFG.pov.crossX) / dotMm() });
  const mixView = (a, b, p) => ({ ox: K.lerp(a.ox, b.ox, p), oy: K.lerp(a.oy, b.oy, p), s: Math.exp(K.lerp(Math.log(a.s), Math.log(b.s), p)) });
  // a view scaled by z around the card point (x, y), which lands on screen at (sx, sy)
  const viewAt = (x, y, z, sx, sy) => { const s = baseView().s * z; return { ox: sx - x * s, oy: sy + y * s, s }; };

  // where the hole of one eye sits on the card (side +1: the right eye's, to the right of the cross)
  function holeBox(side) {
    const B = D.blindSpot, d = C.distance, x0 = d * Math.tan(rad(B.offDeg - B.widthDeg / 2)), x1 = d * Math.tan(rad(B.offDeg + B.widthDeg / 2));
    const slant = d / Math.cos(rad(B.offDeg));
    return { x: side * (x0 + x1) / 2, y: -slant * Math.tan(rad(B.belowDeg)), rx: (x1 - x0) / 2, ry: slant * Math.tan(rad(B.heightDeg / 2)), slant };
  }

  // opts: dot (alpha), ring (alpha of the ring round the cross), glow (alpha of the painted-in patch),
  // holes: [{ side, dark, outline, paint }] where paint 0..1 sweeps the stripes back in from the top
  function paintCard(ctx, v, w, h, opts = {}) {
    const px = x => v.ox + x * v.s, py = y => v.oy - y * v.s;
    ctx.save();
    ctx.fillStyle = C.bg; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = C.stripe;
    const top = (v.oy - 0) / v.s, bottom = (v.oy - h) / v.s, th = C.thick * v.s;
    for (let k = Math.floor(bottom / C.period) - 1; k <= Math.ceil(top / C.period) + 1; k++) ctx.fillRect(0, py(k * C.period) - th / 2, w, th);
    if (opts.glow > 0) {
      const b = holeBox(1), g = ctx.createRadialGradient(px(b.x), py(b.y), 0, px(b.x), py(b.y), b.ry * v.s);
      g.addColorStop(0, CFG.hole.glow); g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.globalAlpha = opts.glow; ctx.fillStyle = g; ctx.fillRect(0, 0, w, h); ctx.globalAlpha = 1;
    }
    for (const hole of opts.holes || []) paintHole(ctx, v, hole);
    const cr = C.cross, a = cr.arm * v.s;
    ctx.strokeStyle = cr.color; ctx.lineWidth = cr.width * v.s; ctx.lineCap = "square";
    ctx.beginPath(); ctx.moveTo(px(0) - a, py(0)); ctx.lineTo(px(0) + a, py(0)); ctx.moveTo(px(0), py(0) - a); ctx.lineTo(px(0), py(0) + a); ctx.stroke();
    if (opts.ring > 0) {
      const Rg = C.ring;
      ctx.globalAlpha = opts.ring; ctx.strokeStyle = Rg.color; ctx.lineWidth = Rg.width * v.s;
      ctx.beginPath(); ctx.arc(px(0), py(0), (Rg.radius + Rg.pulse * (opts.pulse || 0)) * v.s, 0, TAU); ctx.stroke(); ctx.globalAlpha = 1;
    }
    const dot = opts.dot ?? 1;
    if (dot > 0) {
      ctx.globalAlpha = dot; ctx.fillStyle = C.dot.color;
      ctx.beginPath(); ctx.arc(px(dotMm()), py(0), C.dot.radius * v.s, 0, TAU); ctx.fill(); ctx.globalAlpha = 1;
    }
    ctx.restore();
  }

  function paintHole(ctx, v, { side, dark = 0, outline = 0, paint = 0 }) {
    const b = holeBox(side), H = CFG.hole, x = v.ox + b.x * v.s, y = v.oy - b.y * v.s, rx = b.rx * v.s, ry = b.ry * v.s;
    const ellipse = () => { ctx.beginPath(); ctx.ellipse(x, y, rx, ry, 0, 0, TAU); };
    if (dark > 0) {                                   // what the retina sends: nothing, until the brain paints it over
      ctx.save(); ellipse(); ctx.clip();
      const sweep = y - ry + 2 * ry * K.clamp(paint);
      ctx.globalAlpha = dark; ctx.fillStyle = H.dark; ctx.fillRect(x - rx, sweep, 2 * rx, y + ry - sweep);
      if (paint > 0 && paint < 1) {
        ctx.strokeStyle = H.brush; ctx.lineWidth = H.brushWidth;
        ctx.beginPath(); ctx.moveTo(x - rx, sweep); ctx.lineTo(x + rx, sweep); ctx.stroke();
      }
      ctx.restore();
    }
    if (outline > 0) {
      ctx.save(); ctx.globalAlpha = outline; ctx.strokeStyle = H.outline; ctx.lineWidth = H.width; ctx.setLineDash(H.dash);
      ellipse(); ctx.stroke(); ctx.restore();
    }
  }

  // the 2D first-person card over the whole frame
  const drawCard = (v, opts, alpha = 1) => {
    if (alpha <= 0) return;
    K.ctx.save(); K.ctx.globalAlpha = alpha; paintCard(K.ctx, v, K.W, K.H, opts); K.ctx.restore();
  };
  const toScreen = (v, x, y) => [v.ox + x * v.s, v.oy - y * v.s];

  // ---------- the 3D world ----------
  const eyeCentre = () => V([0, 0, E.behind]);
  // where a ray from a card point through the nodal point meets the retina
  function onRetina(x, y) {
    const dir = V([-x, -y, C.distance]).normalize(), c = eyeCentre(), b = dir.dot(c);
    return dir.multiplyScalar(b + Math.sqrt(b * b - c.lengthSq() + E.retina * E.retina));
  }

  function makeCard() {
    const [x0, x1, y0, y1] = C.extent, w = C.px, h = Math.round(w * (y1 - y0) / (x1 - x0));
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    const s = w / (x1 - x0);
    paintCard(cv.getContext("2d"), { ox: -x0 * s, oy: y1 * s, s }, w, h);
    const map = new THREE.CanvasTexture(cv); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = R.capabilities.getMaxAnisotropy();
    const m = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, y1 - y0), new THREE.MeshBasicMaterial({ map, toneMapped: false }));
    m.position.set((x0 + x1) / 2, (y0 + y1) / 2, -C.distance);
    return m;
  }

  function makeEye() {
    const g = new THREE.Group(), c = eyeCentre();
    const cut = new THREE.Plane(V([0, -1, 0]), E.cut), half = new THREE.Plane(V([0, -1, 0]), 0);
    const capZ = c.z - E.radius * Math.cos(rad(E.cap));
    const behindCap = new THREE.Plane(V([0, 0, 1]), -capZ), frontOfCap = new THREE.Plane(V([0, 0, -1]), capZ);
    const std = (color, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.55, side: THREE.DoubleSide, clippingPlanes: [cut], ...extra });
    const sphere = (r, mat) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 96, 64), mat); m.position.copy(c); return m; };

    const sclera = sphere(E.radius, std(E.sclera, { clippingPlanes: [cut, behindCap] }));
    const retina = sphere(E.retina, std(E.retinaColor, { side: THREE.BackSide, clippingPlanes: [cut, behindCap], roughness: 0.8 }));
    const ringR = r => Math.sqrt(r * r - E.cut * E.cut);
    const edge = new THREE.Mesh(new THREE.RingGeometry(ringR(E.retina), ringR(E.radius), 128),
      std(E.edge, { clippingPlanes: [behindCap] }));
    edge.rotation.x = -Math.PI / 2; edge.position.set(c.x, E.cut, c.z);
    const cornea = new THREE.Mesh(new THREE.SphereGeometry(E.cornea.radius, 64, 48),
      std(E.cornea.color, { transparent: true, opacity: E.cornea.opacity, depthWrite: false, clippingPlanes: [cut, frontOfCap] }));
    cornea.position.set(0, 0, corneaCentreZ(capZ));
    const iris = new THREE.Mesh(new THREE.RingGeometry(E.iris.inner, E.iris.outer, 96), std(E.iris.color));
    iris.position.z = E.iris.z;
    const lens = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32),
      std(E.lens.color, { transparent: true, opacity: E.lens.opacity, depthWrite: false }));
    lens.scale.set(...E.lens.size); lens.position.z = E.lens.z;

    // optic disc and fovea on the retina, facing the eye's centre
    const disc = onRetina(dotMm(), 0), fovea = onRetina(0, 0);
    const patch = (at, r, color) => {
      const m = new THREE.Mesh(new THREE.CircleGeometry(r, 48), new THREE.MeshStandardMaterial({ color, roughness: 0.7, emissive: color, emissiveIntensity: 0.15 }));
      const n = c.clone().sub(at).normalize();
      m.position.copy(at).addScaledVector(n, E.disc.lift); m.lookAt(c);
      return m;
    };
    const discMesh = patch(disc, E.disc.radius, E.disc.color);
    const foveaMesh = patch(fovea, E.fovea.radius, E.fovea.color);

    // optic nerve: a half pipe leaving the disc, away from the eye's centre
    const axis = disc.clone().sub(c).normalize(), N = E.nerve;
    const nerve = new THREE.Mesh(new THREE.CylinderGeometry(N.radius, N.radius, N.length, 48, 1, true),
      std(N.color, { clippingPlanes: [half] }));
    nerve.quaternion.setFromUnitVectors(V([0, 1, 0]), axis);
    nerve.position.copy(c).addScaledVector(axis, E.radius - 0.4 + N.length / 2);
    g.add(sclera, retina, edge, cornea, iris, lens, discMesh, foveaMesh, nerve);
    return { group: g, disc, fovea, axis, discMesh, nerveEnd: c.clone().addScaledVector(axis, E.radius + N.length) };
  }
  // the cornea is a smaller sphere through the ring where it meets the sclera, so it bulges forward
  function corneaCentreZ(capZ) {
    const ringR = E.radius * Math.sin(rad(E.cap));
    return capZ + Math.sqrt(E.cornea.radius ** 2 - ringR ** 2);
  }

  // a random direction from the eye's centre on the inside of the bowl, below the cut, within reach of the back
  function bowlPoint(r, reach, minY) {
    for (;;) {
      const u = V([r() * 2 - 1, r() * 2 - 1, r() * 2 - 1]);
      if (u.lengthSq() > 1 || u.lengthSq() < 1e-4) continue;
      u.normalize();
      if (u.z > Math.cos(rad(reach)) && u.y * E.retina < minY) return u;
    }
  }

  // nerve fibres run over the retina to the disc and on down the nerve; prog 0..1 orders the flow
  function makeFibres(e) {
    const F = CFG.fibres, r = K.rng(7), c = eyeCentre(), toDisc = e.disc.clone().sub(c).normalize();
    const rf = E.retina - F.lift, pos = [], prog = [];
    for (let i = 0; i < F.count; i++) {
      const u0 = bowlPoint(r, F.reach, E.cut - 0.3), pts = [];
      for (let k = 0; k <= F.steps; k++) {
        const q = new THREE.Quaternion().setFromUnitVectors(u0, toDisc), id = new THREE.Quaternion();
        pts.push(c.clone().addScaledVector(u0.clone().applyQuaternion(id.slerp(q, k / F.steps)), rf));
      }
      const off = V([r() - 0.5, -r(), r() - 0.5]).multiplyScalar(2 * E.nerve.radius * F.bundle);
      off.addScaledVector(e.axis, -off.dot(e.axis));
      for (let k = 1; k <= F.steps / 2; k++) {
        const f = k / (F.steps / 2);
        pts.push(e.disc.clone().addScaledVector(e.axis, f * (E.nerve.length + 0.4)).addScaledVector(off, Math.min(1, f * 3) * 0.5));
      }
      for (let k = 0; k < pts.length - 1; k++) {
        pos.push(...pts[k].toArray(), ...pts[k + 1].toArray());
        prog.push(k / (pts.length - 1), (k + 1) / (pts.length - 1));
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute("prog", new THREE.Float32BufferAttribute(prog, 1));
    return new THREE.LineSegments(geo, new THREE.ShaderMaterial({
      uniforms: { reveal: { value: 0 }, time: { value: 0 }, color: { value: V(F.color) }, pulse: { value: F.pulse }, speed: { value: F.speed } },
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `attribute float prog; varying float vP; void main() { vP = prog; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `
        uniform float reveal, time, pulse, speed; uniform vec3 color; varying float vP;
        void main() {
          float on = smoothstep(vP - 0.04, vP, reveal);
          float flow = 0.55 + 0.45 * sin(vP * pulse - time * speed);
          gl_FragColor = vec4(color * on * flow, 1.0);
        }`,
    }));
  }

  // rods and cones: little pegs standing on the retina everywhere except the disc
  function makeSensors(e) {
    const S = CFG.sensors, r = K.rng(3), c = eyeCentre(), toDisc = e.disc.clone().sub(c).normalize();
    const mat = new THREE.MeshStandardMaterial({ color: S.color, emissive: S.glow, emissiveIntensity: 0, roughness: 0.5 });
    const mesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(S.size[0], S.size[0], S.size[1], 6), mat, S.count);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), keep = Math.cos((E.disc.radius + S.gap) / E.retina);
    let n = 0;
    while (n < S.count) {
      const u = bowlPoint(r, S.reach, E.cut - 0.4);
      if (u.dot(toDisc) > keep) continue;
      q.setFromUnitVectors(V([0, 1, 0]), u.clone().negate());
      m.compose(c.clone().addScaledVector(u, E.retina - S.lift), q, V([1, 1, 1]));
      mesh.setMatrixAt(n++, m);
    }
    return mesh;
  }

  function makeMoonTexture() {
    const M = CFG.moons, [w, h] = M.texture;
    return K.proceduralTexture(w, h, (x, y, z) => {
      const n = K.vnoise(x * M.noise + M.seed, y * M.noise, z * M.noise), k = K.clamp((n - 0.45) * 4);
      return [0, 1, 2].map(i => K.lerp(M.base[i], M.maria[i], k)).concat([10]);
    });
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data; L = data.labels;
    let scene;
    ({ R, scene, camera } = SPACE.world(K, { fov: 40, exposure: CFG.exposure, near: 0.1, far: 1000 }));
    world = scene; world.background = new THREE.Color(CFG.background);
    R.localClippingEnabled = true;
    card = makeCard();
    eye = makeEye();
    fibres = makeFibres(eye); sensors = makeSensors(eye);
    eye.group.add(fibres, sensors);
    const key = new THREE.DirectionalLight(0xffffff, CFG.light.power); key.position.set(...CFG.light.key);
    const inner = new THREE.PointLight(0xfff2e0, CFG.light.inner, 0, 0); inner.position.set(0, E.cut + 4, E.behind);
    world.add(card, eye.group, key, inner, new THREE.AmbientLight(0xdfe8ff, CFG.light.ambient));
    moonTex = makeMoonTexture(); K.registerTexture("moon", moonTex);
  };

  // ---------- camera ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  // the 3D camera that sees the card exactly as the 2D view draws it
  function povPose(v) {
    const z = CFG.pov.camZ, dist = C.distance + z, x = (K.W / 2 - v.ox) / v.s, y = (v.oy - K.H / 2) / v.s;
    return { pos: [x, y, z], look: [x, y, -C.distance], fov: 2 * THREE.MathUtils.radToDeg(Math.atan(K.H / 2 / (v.s * dist))) };
  }
  // positions glide with p; height rises early so a pull-back from the card clears the cut-open eye
  function pose(a, b, p) {
    const e = K.ease(p), up = K.easeOut(p);
    camera.position.set(K.lerp(a.pos[0], b.pos[0], e), K.lerp(a.pos[1], b.pos[1], up), K.lerp(a.pos[2], b.pos[2], e));
    camera.up.set(0, 1, 0);
    camera.lookAt(...a.look.map((x, i) => K.lerp(x, b.look[i], e)));
    camera.fov = K.lerp(a.fov, b.fov, e);
    SPACE.clip(camera, 0.1, 1000);
  }
  function render3d(T) {
    fibres.material.uniforms.time.value = T;
    R.render(world, camera);
  }
  function reset3d() {
    fibres.material.uniforms.reveal.value = 0;
    sensors.material.emissiveIntensity = 0;
  }

  // ---------- 2D annotations ----------
  function ray(points, color, p, alpha = 1) {        // a glowing polyline drawn from its start up to p (0..1)
    if (p <= 0 || alpha <= 0) return;
    const ctx = K.ctx, px = points.map(project), lens = [];
    let total = 0;
    for (let i = 1; i < px.length; i++) { lens.push(Math.hypot(px[i][0] - px[i - 1][0], px[i][1] - px[i - 1][1])); total += lens[i - 1]; }
    let left = total * K.clamp(p);
    ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = color; ctx.lineWidth = CFG.rays.width; ctx.lineCap = "round";
    ctx.shadowColor = color; ctx.shadowBlur = CFG.rays.glow;
    ctx.beginPath(); ctx.moveTo(...px[0]);
    for (let i = 1; i < px.length && left > 0; i++) {
      const f = Math.min(1, left / lens[i - 1]);
      ctx.lineTo(K.lerp(px[i - 1][0], px[i][0], f), K.lerp(px[i - 1][1], px[i][1], f));
      left -= lens[i - 1];
    }
    ctx.stroke(); ctx.restore();
  }
  function tag(text, v3, dx, dy, alpha, font = "label") {   // a label with a leader line to a 3D point
    if (alpha <= 0) return;
    const [x, y] = project(v3), lx = K.clamp(x + dx, CFG.edge + K.measure(text, font) / 2, K.W - CFG.edge - K.measure(text, font) / 2);
    K.leader(x, y, lx, y + dy + 30 * Math.sign(-dy), alpha);
    K.text(text, lx, y + dy, { font, alpha });
  }
  function bracket(v, alpha) {                       // the span from the cross to the dot, with its angle
    if (alpha <= 0) return;
    const B = CFG.bracket, [x0, y] = toScreen(v, 0, 0), [x1] = toScreen(v, dotMm(), 0), yy = y - B.gap, ctx = K.ctx;
    ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = K.color("highlight"); ctx.lineWidth = B.width;
    ctx.beginPath(); ctx.moveTo(x0, yy); ctx.lineTo(x1, yy);
    ctx.moveTo(x0, yy - B.tick); ctx.lineTo(x0, yy + B.tick); ctx.moveTo(x1, yy - B.tick); ctx.lineTo(x1, yy + B.tick);
    ctx.stroke(); ctx.restore();
    K.text(L.off, (x0 + x1) / 2, yy - B.labelGap, { font: "stat", color: "highlight", alpha });
  }
  function holeLabel(v, side, text, alpha) {
    const b = holeBox(side), [x, y] = toScreen(v, b.x, b.y + b.ry);
    K.pill(text, K.clamp(x, CFG.edge + 160, K.W - CFG.edge - 160), y - 60, { alpha, font: "label" });
  }
  function moons(v, t, t0, alpha) {                  // full moons stacked inside the hole, bottom to top
    const M = CFG.moons, b = holeBox(1), d = b.slant * Math.tan(rad(D.moonDeg)), r = (d / 2) * v.s;
    for (let i = 0; i < D.moons; i++) {
      const p = K.easeBack(K.seg(t, t0 + i * M.stagger, t0 + i * M.stagger + M.pop));
      if (p <= 0) continue;
      const [x, y] = toScreen(v, b.x, b.y - (D.moons * d) / 2 + (i + 0.5) * d);
      K.sphere("moon", x, y, r * p, { rot: t * M.spin + i, alpha, glow: 0.2 });
    }
    const top = toScreen(v, b.x, b.y + (D.moons * d) / 2);
    return top;
  }

  // ---------- scenes ----------
  const base = () => baseView();
  const sizeView = () => { const b = holeBox(1); return viewAt(b.x, b.y, CFG.zoom.size, K.W / 2, K.H * 0.44); };
  const otherView = () => viewAt(0, 0, CFG.zoom.other, K.W / 2, CFG.pov.y);

  window.SCENES = {
    // Close your left eye and stare at the cross. This dot is about to fall into 1 of 2 holes you never noticed. But where?
    hook(t, sc) {
      const tc = at(sc, "cross.", 2.6), td = at(sc, "This", 3.0);
      const ring = K.seg(t, tc - 0.4, tc) * (1 - K.seg(t, td + 0.6, td + 1.2));
      drawCard(base(), { ring, pulse: 0.5 + 0.5 * Math.sin(t * 5) });
    },

    // Keep staring, and slowly move your phone closer. Closer. There. Gone.
    closer() {
      drawCard(base(), {});
    },

    // No black gap. Your brain paints the stripes straight through.
    fill(t, sc) {
      const tp = at(sc, "paints", 1.4), tt = at(sc, "through.", 2.9);
      const p = K.seg(t, tp - 0.1, tt);
      drawCard(base(), { dot: 1 - K.seg(t, tp - 0.2, tp + 0.4), glow: Math.sin(Math.PI * p),
        holes: [{ side: 1, outline: Math.sin(Math.PI * p) * 0.8 }] });
    },

    // The hole is at the back of your eye, where the dot's light lands.
    eye(t, sc, T) {
      reset3d();
      const tb = at(sc, "back", 1.0), te = at(sc, "eye,", 1.7), td = at(sc, "dot's", 2.5), tl = at(sc, "lands.", 3.1);
      pose(povPose(base()), CFG.shot.overview, K.seg(t, CFG.fade * 1.5, tb + 0.8));
      render3d(T);
      drawCard(base(), { dot: K.seg(t, 0, CFG.fade * 0.5) }, 1 - K.seg(t, CFG.fade * 0.5, CFG.fade * 1.5));
      const o = V([0, 0, 0]), dot = V([dotMm(), 0, -C.distance]), cross = V([0, 0, -C.distance]);
      ray([cross, o, eye.fovea], CFG.rays.cross, K.seg(t, te - 0.4, te + 0.4));
      ray([dot, o, eye.disc], CFG.rays.dot, K.seg(t, td - 0.4, tl));
      tag(L.hole, eye.disc, -300, -260, K.seg(t, tl - 0.1, tl + 0.2));
    },

    // Over 1 million nerve fibres leave the eye here. Not one light sensor.
    nerve(t, sc, T) {
      reset3d();
      const tm = at(sc, "million", 0.5), tf = at(sc, "fibres", 1.3), tn = at(sc, "Not", 3.0), ts = at(sc, "sensor.", 3.9);
      pose(CFG.shot.overview, CFG.shot.nerve, K.seg(t, 0, tf + 0.3));
      fibres.material.uniforms.reveal.value = 1.05 * K.ease(K.seg(t, tm - 0.3, tn - 0.2));
      sensors.material.emissiveIntensity = 0.9 * K.seg(t, tn - 0.1, tn + 0.3) * (0.75 + 0.25 * Math.sin(t * 7));
      render3d(T);
      tag(L.fibres, eye.disc, 0, -330, K.seg(t, tf + 0.2, tf + 0.5) * (1 - K.seg(t, tn - 0.3, tn)));
      const [x, y] = project(eye.disc);
      K.pill(L.sensors, K.W / 2, K.H * CFG.pillY, { alpha: K.seg(t, tn, tn + 0.3), font: "label" });
      if (t > tn) K.leader(x, y, K.W / 2, K.H * CFG.pillY - 40, K.seg(t, tn, tn + 0.3) * K.seg(t, tn, ts));
    },

    // It sits 15 degrees to the side, tall enough to hide 10 full moons.
    size(t, sc, T) {
      const t15 = at(sc, "15", 0.5), tt = at(sc, "tall", 2.1), tm = at(sc, "10", 3.4);
      const v = mixView(base(), sizeView(), K.ease(K.seg(t, tt - 0.2, tm - 0.1)));
      const fade = K.seg(t, 0, CFG.fade);
      if (fade < 1) { pose(CFG.shot.nerve, CFG.shot.nerve, 0); render3d(T); }
      drawCard(v, { holes: [{ side: 1, dark: K.seg(t, tt - 0.4, tt), outline: K.seg(t, t15 + 0.4, t15 + 0.8) }],
                    dot: 1 - K.seg(t, tt - 0.4, tt) }, fade);
      bracket(v, K.seg(t, t15 - 0.15, t15 + 0.15) * (1 - K.seg(t, tt - 0.4, tt)));
      const [x, y] = moons(v, t, tm - 0.2, 1);
      const b = holeBox(1), [, top] = toScreen(v, b.x, b.y + b.ry);
      K.text(L.moons, x, Math.min(y, top) - CFG.moons.labelGap, { font: "title", color: "highlight", alpha: K.seg(t, tm + 0.3, tm + 0.6) });
    },

    // Your other eye covers it, and your brain fills in the rest.
    other(t, sc) {
      const to = at(sc, "other", 0.3), tc = at(sc, "covers", 0.9), tf = at(sc, "fills", 2.4);
      const v = mixView(sizeView(), otherView(), K.ease(K.seg(t, 0, to + 0.5)));
      const paint = K.seg(t, tf - 0.1, tf + 0.8), out = 1 - K.seg(t, tf + 0.6, sc.duration);
      drawCard(v, { dot: paint, holes: [
        { side: 1, dark: 1, outline: out, paint },
        { side: -1, dark: K.seg(t, to, to + 0.3), outline: K.seg(t, to, to + 0.3) * out, paint },
      ] });
      moons(v, t + 10, -10, 1 - K.seg(t, 0, to + 0.3));
      holeLabel(v, 1, L.right, K.seg(t, to, to + 0.3) * (1 - K.seg(t, tf, tf + 0.3)));
      holeLabel(v, -1, L.left, K.seg(t, tc - 0.2, tc + 0.1) * (1 - K.seg(t, tf, tf + 0.3)));
    },

    // It is there right now, in both eyes. Try again.
    loop(t, sc) {
      const tt = at(sc, "Try", 2.2);
      drawCard(mixView(otherView(), base(), K.ease(K.seg(t, 0.2, tt))), {});
    },
  };
})();
