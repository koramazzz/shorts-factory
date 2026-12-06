// 3D overlay for "light is too slow for your phone": a plain, unbranded phone and a 30 cm ruler on a
// dark desk, a pulse of light racing along them in slow motion, a copper wire as long as a
// nanosecond, and the Earth with a streak of light lapping it 7.5 times in one second. Sizes and
// speeds come from topic.json data (desk: 1 world unit = 1 cm; Earth: 1 unit = its radius); camera
// framing, colours and timing live in CFG.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    desk: { color: 0x14181f, roughness: 0.85, size: 400 },
    light: { key: [-30, 60, 40], power: 2.6, ambient: 0.55, shadow: 2048, area: 45 },
    ruler: { margin: 0.8, width: 3.4, thick: 0.3, color: [236, 214, 160], ink: "#2a2118", pxPerCm: 64,
             ticks: { cm: 0.42, half: 0.3, mm: 0.18 }, numberFont: "700 30px Inter", numberAt: 0.66 },
    phone: { radius: 0.95, bevel: 0.12, gap: 0.8, body: 0x4a515c, metal: 0.5, rough: 0.35, inset: 0.28,
             screenTop: [30, 52, 92], screenBottom: [14, 22, 40], screenGloss: 0.2 },
    chip: { size: 2.4, px: 256, color: [120, 220, 255], idle: 0.25, flash: 0.22, strobe: 9 },
    wire: { gap: 1.2, radius: 0.12, wave: 0.35, waves: 3, color: 0xc4733f, metal: 0.65, rough: 0.35 },
    pulse: { color: [190, 235, 255], head: 2.6, trail: 0.45, lift: 0.35, cmPerSecond: 12 },
    earth: { segments: 160, atmosphere: 1.022, spin: 0.05, phase: 2.2,
             look: { nightGain: 0.5, oceanShine: 0.6, rim: 0.85, cloudOpacity: 0.85, haze: [0.025, 0.06, 0.15] } },
    sun: [-0.5, 0.35, 0.8],
    stars: { count: 1400, seed: 5, radius: 40, size: 0.05, brightness: 0.5 },
    lap: { radius: 1.08, tube: 0.007, tilt: 1.15, roll: 0.25, trail: 9, base: 0.06, head: 0.32, color: [0.75, 0.92, 1.0] },
    // desk shots look down on the desk with +x (the ruler's length) pointing up the screen, so the
    // phone stands in portrait; at: aim point (cm), dist: cm away, pitch: elevation above the desk,
    // yaw: swing to the side (radians)
    shot: {
      hookFar: { at: [5.0, 0, -6.1], dist: 54, yaw: 0, pitch: 1.25 },
      hook: { at: [5.0, 0, -6.1], dist: 46, yaw: 0, pitch: 1.2 },
      hookRuler: { at: [11, 0, -3.2], dist: 82, yaw: 0, pitch: 1.2 },
      ruler: { at: [11, 0, 0], dist: 80, yaw: 0, pitch: 1.2 },
      wire: { at: [11, 0, 1.4], dist: 82, yaw: 0, pitch: 1.2 },
      chip: { at: [11, 0, -3.2], dist: 84, yaw: 0, pitch: 1.2 },
      tick: { at: [5.0, 0, -7.8], dist: 70, yaw: 0, pitch: 1.2 },
    },
    // Earth shots: camera distance (Earth radii) and how far below the centre it aims
    globe: { wide: { dist: 8.6, aimY: -0.45 }, near: { dist: 8.0, aimY: -0.42 } },
    dip: 0.35,                                    // seconds of a dip to black between the desk and the Earth
    slice: { y: 0.36, x0: 90, x1: 990, height: 26, levels: 9, minGap: 7, labelGap: 90, dim: 0.85 },
    labelY: 0.08, lineGap: 70, statY: 0.7, bracket: { tick: 16, width: 4, gap: 40, textGap: 24, margin: 40 },
    ring: { width: 5, radius: 70, grow: 40 },
  };
  let K, D, L, R, desk, earthStage, camera, ruler, phone, chipMat, wire, pulse, earth, earthMat, syncAir, lap, lapHead;
  const { V } = SPACE;
  const TAU = Math.PI * 2;
  const sunDir = V(CFG.sun).normalize();
  const nsCm = () => D.lightKmPerSecond * 1e5 / 1e9;            // cm light travels in 1 nanosecond
  const tickCm = () => nsCm() / D.clockGHz;                      // cm light travels in 1 tick of the chip
  const laps = () => D.lightKmPerSecond / (TAU * D.earthRadiusKm);
  const fmt = n => Math.round(n).toLocaleString("en-US");
  const cm = n => `${n < 10 ? n.toFixed(1) : Math.round(n)} cm`;
  const phoneLength = () => D.phoneCm[1];

  // ---------- builders ----------
  function canvas(w, h, paint) {
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    paint(cv.getContext("2d"), w, h);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = R.capabilities.getMaxAnisotropy();
    return tex;
  }

  // a wooden ruler from x = 0 to x = rulerCm along its far edge, lying flat on the desk at z = 0
  function makeRuler() {
    const U = CFG.ruler, len = D.rulerCm + 2 * U.margin, px = U.pxPerCm;
    const map = canvas(Math.round(len * px), Math.round(U.width * px), (c, w, h) => {
      c.fillStyle = `rgb(${U.color})`; c.fillRect(0, 0, w, h);
      c.strokeStyle = U.ink; c.fillStyle = U.ink; c.font = U.numberFont; c.textAlign = "center"; c.textBaseline = "middle";
      for (let mm = 0; mm <= D.rulerCm * 10; mm++) {
        const x = (U.margin + mm / 10) * px, T = U.ticks, k = mm % 10 === 0 ? T.cm : mm % 5 === 0 ? T.half : T.mm;
        c.lineWidth = mm % 10 === 0 ? 3 : 2;
        c.beginPath(); c.moveTo(x, 0); c.lineTo(x, k * h); c.stroke();
        if (mm % 10 === 0) {                     // turned a quarter so the numbers stand upright with the ruler upright on screen
          c.save(); c.translate(x, U.numberAt * h); c.rotate(Math.PI / 2); c.fillText(String(mm / 10), 0, 0); c.restore();
        }
      }
    });
    const side = new THREE.MeshStandardMaterial({ color: new THREE.Color(...U.color.map(v => v / 255)).convertSRGBToLinear(), roughness: 0.7 });
    const top = new THREE.MeshStandardMaterial({ map, roughness: 0.7 });
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(len, U.thick, U.width), [side, side, top, side, side, side]);
    mesh.position.set(D.rulerCm / 2, U.thick / 2, 0);
    mesh.castShadow = mesh.receiveShadow = true;
    const g = new THREE.Group(); g.add(mesh);
    return g;
  }

  // a plain phone lying screen-up behind the ruler, its bottom edge at x = 0; a chip glows under the glass
  function makePhone() {
    const P = CFG.phone, [w, l, d] = D.phoneCm, r = P.radius, s = new THREE.Shape();
    s.moveTo(r, 0); s.lineTo(l - r, 0); s.quadraticCurveTo(l, 0, l, r); s.lineTo(l, w - r); s.quadraticCurveTo(l, w, l - r, w);
    s.lineTo(r, w); s.quadraticCurveTo(0, w, 0, w - r); s.lineTo(0, r); s.quadraticCurveTo(0, 0, r, 0);
    const body = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: d - 2 * P.bevel, bevelEnabled: true, bevelThickness: P.bevel,
      bevelSize: P.bevel, bevelSegments: 4, curveSegments: 16 }),
      new THREE.MeshStandardMaterial({ color: P.body, metalness: P.metal, roughness: P.rough }));
    body.rotation.x = Math.PI / 2; body.position.y = d - P.bevel;          // shape y runs toward +z, thickness up
    body.castShadow = body.receiveShadow = true;
    const screenMap = canvas(512, 256, (c, cw, ch) => {      // u runs along the phone's length
      const g = c.createLinearGradient(0, 0, cw, 0);
      g.addColorStop(0, `rgb(${P.screenBottom})`); g.addColorStop(1, `rgb(${P.screenTop})`);
      c.fillStyle = g; c.fillRect(0, 0, cw, ch);
    });
    const screen = new THREE.Mesh(new THREE.PlaneGeometry(l - 2 * P.inset, w - 2 * P.inset),
      new THREE.MeshStandardMaterial({ map: screenMap, roughness: P.screenGloss, metalness: 0.1 }));
    screen.rotation.x = -Math.PI / 2; screen.position.set(l / 2, d + 0.01, w / 2);
    const C = CFG.chip;
    chipMat = new THREE.MeshBasicMaterial({ map: chipTexture(), transparent: true, opacity: C.idle, depthWrite: false,
      blending: THREE.AdditiveBlending });
    const chip = new THREE.Mesh(new THREE.PlaneGeometry(C.size, C.size), chipMat);
    chip.rotation.x = -Math.PI / 2; chip.position.set(l / 2, d + 0.02, w / 2);
    const g = new THREE.Group(); g.add(body, screen, chip);
    g.position.set(0, 0, -(CFG.ruler.width / 2 + P.gap + w));
    return g;
  }

  function chipTexture() {
    const C = CFG.chip;
    return canvas(C.px, C.px, (c, s) => {
      const col = `rgb(${C.color})`, a = s * 0.28, b = s * 0.72, pins = 6;
      c.strokeStyle = col; c.lineWidth = s * 0.03; c.strokeRect(a, a, b - a, b - a);
      c.fillStyle = `rgba(${C.color},0.25)`; c.fillRect(a, a, b - a, b - a);
      for (let i = 0; i < pins; i++) {
        const p = a + (b - a) * (i + 0.5) / pins;
        for (const [x0, y0, x1, y1] of [[p, a, p, s * 0.12], [p, b, p, s * 0.88], [a, p, s * 0.12, p], [b, p, s * 0.88, p]]) {
          c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); c.stroke();
        }
      }
    });
  }

  // a copper wire as long as light travels in 1 nanosecond, in front of the ruler, gently waving
  function makeWire() {
    const Wr = CFG.wire, len = nsCm(), z = CFG.ruler.width / 2 + Wr.gap;
    const pts = Array.from({ length: 64 }, (_, i) => {
      const x = (i / 63) * len;
      return V([x, Wr.radius, z + Wr.wave * Math.sin((i / 63) * Math.PI * Wr.waves)]);
    });
    const mesh = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 256, Wr.radius, 12),
      new THREE.MeshStandardMaterial({ color: Wr.color, metalness: Wr.metal, roughness: Wr.rough }));
    mesh.castShadow = true;
    return mesh;
  }

  // a light pulse: a glowing head and a fading trail laid flat behind it
  function makePulse() {
    const P = CFG.pulse;
    const head = SPACE.glow(P.color, 1.6);
    const trailMap = canvas(256, 16, (c, w, h) => {
      const g = c.createLinearGradient(0, 0, w, 0);
      g.addColorStop(0, `rgba(${P.color},0)`); g.addColorStop(1, `rgba(${P.color},1)`);
      c.fillStyle = g; c.fillRect(0, 0, w, h);
    });
    const trail = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: trailMap, transparent: true,
      blending: THREE.AdditiveBlending, depthWrite: false }));
    trail.rotation.x = -Math.PI / 2;
    const g = new THREE.Group(); g.add(head, trail);
    return { group: g, head, trail };
  }

  // the Earth and a great circle of light around it, brightest at its head with a fading tail
  function makeEarth() {
    const s = new THREE.Scene(); s.background = new THREE.Color(0x000000);
    earthMat = SPACE.earthMaterial(K, R, CFG.earth.look, sunDir);
    const E = CFG.earth, p = SPACE.planetWithAir(earthMat, SPACE.atmosphereMaterial(sunDir, E.atmosphere), E.atmosphere, E.segments);
    earth = p.body; syncAir = p.sync;
    const Lp = CFG.lap;
    lap = new THREE.Mesh(new THREE.TorusGeometry(Lp.radius, Lp.tube, 8, 720), new THREE.ShaderMaterial({
      uniforms: { head: { value: 0 }, trail: { value: Lp.trail }, base: { value: Lp.base }, color: { value: V(Lp.color) }, on: { value: 0 } },
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `
        uniform float head, trail, base, on; uniform vec3 color; varying vec2 vUv;
        void main() {
          float behind = fract(head - vUv.x);
          float a = (exp(-behind * trail) + base) * on;
          gl_FragColor = vec4(color * a * 2.0, 1.0);
        }`,
    }));
    lap.rotation.set(Lp.tilt, 0, Lp.roll);
    lapHead = SPACE.glow(CFG.pulse.color, 1.6);
    lapHead.scale.setScalar(Lp.head);
    const light = new THREE.DirectionalLight(0xfff4e6, 3.0); light.position.copy(sunDir);
    s.add(earth, p.air, lap, lapHead, SPACE.starField(K, CFG.stars), light, new THREE.AmbientLight(0x404a5a, 0.25));
    return s;
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data; L = data.labels;
    let scene;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.1, far: 2000 }));
    R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
    desk = scene;
    const De = CFG.desk, floor = new THREE.Mesh(new THREE.PlaneGeometry(De.size, De.size),
      new THREE.MeshStandardMaterial({ color: De.color, roughness: De.roughness }));
    floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true;
    const Li = CFG.light, key = new THREE.DirectionalLight(0xffffff, Li.power);
    key.position.set(...Li.key); key.target.position.set(D.rulerCm / 2, 0, 0);
    key.castShadow = true; key.shadow.mapSize.set(Li.shadow, Li.shadow);
    Object.assign(key.shadow.camera, { left: -Li.area, right: Li.area, top: Li.area, bottom: -Li.area, near: 1, far: 300 });
    ruler = makeRuler(); phone = makePhone(); wire = makeWire(); pulse = makePulse();
    desk.add(floor, key, key.target, new THREE.AmbientLight(0xc8d8ff, Li.ambient), ruler, phone, wire, pulse.group);
    earthStage = makeEarth();
  };

  // ---------- helpers ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const S = CFG.shot;

  function mix(a, b, p) {
    return { at: a.at.map((v, i) => K.lerp(v, b.at[i], p)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)),
             yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) };
  }
  function view(p) {                              // a desk shot: standing toward -x, +x up the screen
    const target = V(p.at), cp = Math.cos(p.pitch);
    camera.position.copy(target).add(V([-Math.cos(p.yaw) * cp, Math.sin(p.pitch), Math.sin(p.yaw) * cp]).multiplyScalar(p.dist));
    camera.up.set(1, 0, 0); camera.lookAt(target);
    SPACE.clip(camera, p.dist * 0.02, p.dist * 40);
  }
  function globe(a, b = a, p = 0) {               // an Earth shot, gliding from a to b
    const k = K.ease(p);
    camera.position.set(0, 0, K.lerp(a.dist, b.dist, k)); camera.up.set(0, 1, 0);
    camera.lookAt(0, K.lerp(a.aimY, b.aimY, k), 0);
    SPACE.clip(camera, 0.01, 100);
  }
  const glide = (a, b, p) => view(mix(a, b, K.ease(p)));

  function reset() {
    ruler.visible = false; phone.visible = false; wire.visible = false; pulse.group.visible = false;
    chipMat.opacity = CFG.chip.idle;
  }
  // an object pops up out of the desk at p 0..1
  function show(obj, p) {
    obj.visible = p > 0;
    obj.scale.set(1, Math.max(0.001, K.easeBack(p)), 1);
  }
  // the pulse from x0 to x1 (cm) along the line at height y and depth z
  function race(x0, x1, y, z, alpha = 1) {
    const P = CFG.pulse;
    pulse.group.visible = alpha > 0;
    pulse.head.position.set(x1, y + P.lift, z);
    pulse.head.scale.setScalar(P.head);
    pulse.head.material.opacity = alpha;
    pulse.trail.position.set((x0 + x1) / 2, y + P.lift * 0.5, z);
    pulse.trail.scale.set(Math.max(0.001, x1 - x0), P.trail, 1);
    pulse.trail.material.opacity = alpha;
  }
  const phoneLine = () => [D.phoneCm[2], phone.position.z + D.phoneCm[0] / 2];
  const rulerLine = () => [CFG.ruler.thick, -CFG.ruler.width / 2 + 0.4];
  function chipFlash(t, t0) {                    // the chip lights up as it ticks, then dims
    const C = CFG.chip, k = t - t0;
    chipMat.opacity = k < 0 ? C.idle : K.lerp(1, C.idle, K.seg(k, 0, C.flash * 3));
  }
  function deskFrame() { R.render(desk, camera); }
  function earthFrame(T, p) {                     // p: laps run so far (head position)
    earth.rotation.set(0, CFG.earth.phase + T * CFG.earth.spin, 0);
    syncAir();
    earthMat.uniforms.cloudShift.value = T * 0.004;
    const u = lap.material.uniforms;
    u.head.value = p; u.on.value = p > 0 ? 1 : 0;
    lap.updateMatrixWorld();
    const a = TAU * p;
    lapHead.position.set(CFG.lap.radius * Math.cos(a), CFG.lap.radius * Math.sin(a), 0).applyMatrix4(lap.matrixWorld);
    lapHead.visible = p > 0;
    R.render(earthStage, camera);
  }
  function dip(alpha) {                          // fade to black over the 3D picture
    if (alpha <= 0) return;
    K.ctx.save(); K.ctx.globalAlpha = Math.min(1, alpha); K.ctx.fillStyle = "#000"; K.ctx.fillRect(0, 0, K.W, K.H); K.ctx.restore();
  }
  const dipAround = (t, tc) => 1 - K.seg(Math.abs(t - tc), 0, CFG.dip);      // black at tc, clear CFG.dip away

  // a bracket along the desk from x0 to x1 (cm) at height y and depth z, drawn beside it on the
  // screen (side -1 left, 1 right) with its text next to it
  function bracket(x0, x1, y, z, text, alpha, { color = "highlight", side = -1 } = {}) {
    if (alpha <= 0) return;
    const [ax, ay] = project(V([x0, y, z])), [bx, by] = project(V([x1, y, z])), B = CFG.bracket, c = K.ctx;
    const xx = (side < 0 ? Math.min(ax, bx) : Math.max(ax, bx)) + side * B.gap;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color); c.lineWidth = B.width;
    c.beginPath(); c.moveTo(xx, ay); c.lineTo(xx, by);
    c.moveTo(xx - B.tick, ay); c.lineTo(xx + B.tick, ay); c.moveTo(xx - B.tick, by); c.lineTo(xx + B.tick, by);
    c.stroke(); c.restore();
    const tx = xx + side * B.textGap, room = side < 0 ? tx - B.margin : K.W - B.margin - tx;   // shrink text that would leave the frame
    K.text(text, tx, (ay + by) / 2, { font: "title", color, alpha, align: side < 0 ? "right" : "left",
      scale: Math.min(1, room / K.measure(text, "title")) });
  }
  function ring(x, y, t, t0) {                    // an expanding ring where the chip ticks
    const k = K.seg(t, t0, t0 + 0.6);
    if (k <= 0 || k >= 1) return;
    const c = K.ctx;
    c.save(); c.globalAlpha = 1 - k; c.strokeStyle = K.color("accent"); c.lineWidth = CFG.ring.width;
    c.beginPath(); c.arc(x, y, CFG.ring.radius + CFG.ring.grow * k, 0, TAU); c.stroke(); c.restore();
  }
  const chipScreen = () => project(V([phoneLength() / 2, D.phoneCm[2], phone.position.z + D.phoneCm[0] / 2]));

  // the pulse runs up the phone from t0, stops after one tick's distance at tStop, and the chip flashes
  function oneTick(t, t0, tStop) {
    const [y, z] = phoneLine();
    race(0, tickCm() * K.seg(t, t0, tStop), y, z);
    chipFlash(t, tStop);
  }
  const phoneBracket = (x1, text, alpha, color) => {
    const [y, z] = phoneLine();
    bracket(0, x1, y, z - D.phoneCm[0] / 2, text, alpha, { color, side: -1 });
  };

  // ---------- scenes ----------
  window.SCENES = {
    // Light is too slow for your phone. Before it crosses 15 centimeters, your chip has ticked again, and the reason fits on a ruler.
    hook(t, sc, T) {
      reset();
      const tb = at(sc, "Before", 2.4), tf = at(sc, "15", 3.6), tk = at(sc, "ticked", 5.4), tw = at(sc, "reason", 6.8), tr = at(sc, "ruler.", 7.9);
      if (t < tw - 0.4) glide(S.hookFar, S.hook, K.seg(t, 0, tk));
      else glide(mix(S.hookFar, S.hook, K.ease(K.seg(tw - 0.4, 0, tk))), S.hookRuler, K.seg(t, tw - 0.4, tr + 0.3));
      show(phone, 1);
      oneTick(t, tb, tk);
      show(ruler, K.seg(t, tr - 0.5, tr));
      deskFrame();
      phoneBracket(phoneLength(), `${Math.round(phoneLength())} cm`, K.seg(t, tf - 0.15, tf + 0.15) * (1 - K.seg(t, tk - 0.3, tk)));
      const [cx, cy] = chipScreen();
      ring(cx, cy, t, tk);
      phoneBracket(tickCm(), L.tick, K.seg(t, tk, tk + 0.2) * (1 - K.seg(t, tw - 0.3, tw)), "accent");
    },

    // 1 second: light covers almost 300,000 kilometers, 7.5 laps of the Earth.
    second(t, sc, T) {
      const tl = at(sc, "light", 0.9), tk = at(sc, "300,000", 2.7), tv = at(sc, "7.5", 4.4);
      const p = laps() * K.ease(K.seg(t, tl, tv + 0.3)), G = CFG.globe;
      globe(G.wide, G.near, K.seg(t, 0, sc.duration));
      earthFrame(T, p);
      K.text(L.second, K.W / 2, K.H * CFG.labelY, { font: "title", alpha: K.seg(t, 0.1, 0.4) });
      K.text(`${fmt(Math.floor(D.lightKmPerSecond))} km`, K.W / 2, K.H * CFG.labelY + CFG.lineGap, { font: "title", color: "highlight", alpha: K.seg(t, tk - 0.15, tk + 0.15) });
      K.text(`${p.toFixed(1)} ${L.laps}`, K.W / 2, K.H * CFG.statY, { font: "stat", alpha: K.seg(t, tl, tl + 0.3) });
      dip(1 - K.seg(t, 0, CFG.dip));
    },

    // Cut that second into 1 billion slices: 1 nanosecond each.
    slice(t, sc, T) {
      const tc = at(sc, "Cut", 0), ti = at(sc, "into", 1.2), ts = at(sc, "slices:", 2.3), tn = at(sc, "nanosecond", 3.1);
      globe(CFG.globe.near);
      earthFrame(T, laps());
      dip(K.seg(t, 0, 0.5) * CFG.slice.dim);
      const Sl = CFG.slice, c = K.ctx, y = K.H * Sl.y, w = Sl.x1 - Sl.x0, z = Math.pow(10, Sl.levels * K.ease(K.seg(t, ti, ts + 0.5)));
      const shown = K.seg(t, tc, tc + 0.3), hot = K.seg(t, tn - 0.2, tn + 0.1);
      c.save(); c.globalAlpha = shown;
      c.fillStyle = K.color("accent"); c.fillRect(Sl.x0, y - Sl.height / 2, w, Sl.height);
      c.strokeStyle = K.color("bgTop"); c.lineWidth = 2;
      for (let k = 1; k <= Sl.levels; k++) {     // every power of ten of slices, drawn once its gaps are wide enough to see
        const gap = w * z / Math.pow(10, k), a = K.seg(gap, Sl.minGap, Sl.minGap * 4) * (1 - hot);
        if (a <= 0) continue;
        c.globalAlpha = a * shown;
        for (let x = Sl.x0 + gap; x < Sl.x1; x += gap) { c.beginPath(); c.moveTo(x, y - Sl.height); c.lineTo(x, y + Sl.height); c.stroke(); }
      }
      c.globalAlpha = hot; c.fillStyle = K.color("highlight"); c.fillRect(Sl.x0, y - Sl.height / 2, w, Sl.height);
      c.restore();
      K.text(L.second, K.W / 2, y - Sl.labelGap, { font: "title", alpha: shown * (1 - K.seg(t, ti, ti + 0.4)) });
      const n = Math.min(Math.pow(10, Sl.levels), Math.pow(10, Math.floor(Math.log10(z) + 1e-6)));
      K.text(`${fmt(n)} ${L.slices}`, K.W / 2, y + Sl.labelGap, { font: "title", alpha: K.seg(t, ti, ti + 0.3) * (1 - hot) });
      K.text(L.nanosecond, K.W / 2, y - Sl.labelGap, { font: "title", color: "highlight", alpha: hot });
      K.text(L.slice, K.W / 2, y + Sl.labelGap, { font: "label", alpha: hot });
    },

    // In 1 nanosecond, light gets only 30 centimeters: about a ruler.
    ruler(t, sc, T) {
      reset();
      const tl = at(sc, "light", 1.2), tv = at(sc, "30", 2.3);
      view(S.ruler);
      show(ruler, 1);
      const [y, z] = rulerLine(), d = nsCm() * K.seg(t, tl - 0.2, tv);
      race(0, d, y, z, t >= tl - 0.2 ? 1 : 0);
      deskFrame();
      dip(1 - K.seg(t, 0, CFG.dip));
      K.text(L.nanosecond, K.W / 2, K.H * CFG.labelY, { font: "title", alpha: K.seg(t, 0.2, 0.5) });
      bracket(0, d, y, CFG.ruler.width / 2, cm(d), K.seg(t, tl, tl + 0.2), { side: 1 });
    },

    // Grace Hopper handed out wires this long, to show that smaller parts make faster computers.
    hopper(t, sc, T) {
      reset();
      const tw = at(sc, "wires", 1.5), tl = at(sc, "long,", 2.2);
      glide(S.ruler, S.wire, K.seg(t, 0, tw + 0.6));
      show(ruler, 1); show(wire, K.seg(t, tw - 0.2, tw + 0.3));
      const [y, z] = rulerLine();
      race(0, nsCm(), y, z, 1 - K.seg(t, 0, 0.5));
      deskFrame();
      K.pill(L.hopper, K.W / 2, K.H * CFG.labelY, { font: "label", alpha: K.seg(t, 0, 0.3) });
      K.text(L.wire, K.W / 2, K.H * CFG.labelY + CFG.lineGap * 1.3, { font: "title", alpha: K.seg(t, tl - 0.1, tl + 0.2) });
    },

    // Your phone's chip ticks over 3 billion times every second.
    chip(t, sc, T) {
      reset();
      const tc = at(sc, "chip", 0.7), tn = at(sc, "3", 1.6);
      glide(S.wire, S.chip, K.seg(t, 0, tc + 0.5));
      show(ruler, 1); show(wire, 1 - K.seg(t, 0, 0.4)); show(phone, K.seg(t, 0.1, 0.5));
      const C = CFG.chip, strobe = t > tc ? 0.5 + 0.5 * Math.sin((t - tc) * TAU * C.strobe) : 0;
      chipMat.opacity = K.lerp(C.idle, 1, strobe);
      deskFrame();
      K.text(L.ticks, K.W / 2, K.H * CFG.labelY, { font: "title", alpha: K.seg(t, tn - 0.15, tn + 0.15) });
    },

    // So in 1 tick, light gets under 10 centimeters. Your phone is about 15 centimeters.
    tick(t, sc, T) {
      reset();
      const t1 = at(sc, "1", 0.5), tu = at(sc, "under", 1.9), tp = at(sc, "phone", 3.8);
      glide(S.chip, S.tick, K.seg(t, 0, t1 + 0.4));
      show(ruler, 1); show(phone, 1);
      const t0 = t1 + 0.2, tStop = t0 + tickCm() / CFG.pulse.cmPerSecond;
      oneTick(t, t0, tStop);
      deskFrame();
      const [cx, cy] = chipScreen();
      ring(cx, cy, t, tStop);
      K.text(L.tick, K.W / 2, K.H * CFG.labelY, { font: "title", color: "accent", alpha: K.seg(t, t1, t1 + 0.3) });
      phoneBracket(tickCm(), L.under, K.seg(t, tu - 0.15, tu + 0.15) * (1 - K.seg(t, tp - 0.3, tp)), "accent");
      phoneBracket(phoneLength(), `${Math.round(phoneLength())} cm`, K.seg(t, tp, tp + 0.3));
    },

    // 7.5 laps of Earth a second, and still,
    loop(t, sc, T) {
      reset();
      const ts = at(sc, "still,", 2.5), cut = ts - 0.1;
      if (t < cut) {
        globe(CFG.globe.near);
        earthFrame(T, laps() * K.seg(t, 0, cut));
        K.text(L.second, K.W / 2, K.H * CFG.labelY, { font: "title", alpha: K.seg(t, 0.1, 0.3) });
        K.text(`${laps().toFixed(1)} ${L.laps}`, K.W / 2, K.H * CFG.statY, { font: "stat", alpha: K.seg(t, 0.1, 0.3) });
      } else {
        view(S.hookFar); show(phone, 1); race(0, 0, ...phoneLine()); deskFrame();     // the hook's first frame
      }
      dip(Math.max(1 - K.seg(t, 0, CFG.dip), dipAround(t, cut)));
    },
  };
})();
