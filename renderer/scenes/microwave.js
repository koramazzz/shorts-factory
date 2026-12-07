// 3D overlay for "why your microwave door has 1 mm holes": a plain, unbranded microwave oven on a
// dark counter, light streaming out through its door screen while the microwaves bounce back, the
// screen's holes next to one wavelength, the magnetron firing into the cavity, a water molecule
// twisted back and forth by the field, and the standing-wave hot spots on the food that the turning
// plate carries it through. Sizes come from topic.json data (oven: 1 world unit = 1 cm; the molecule
// has its own stage); camera framing, look and timing live in CFG. No shadow maps: a soft decal
// grounds the oven instead.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    background: 0x06080b,
    // reflections for the steel: an equirectangular strip of sky, a bright band and two soft boxes
    env: { px: [512, 256], top: "#10151f", horizon: "#c9d2de", floor: "#141414", band: [0.46, 0.56],
           boxes: [[0.15, 0.2, 0.14, 0.16, "#ffffff"], [0.62, 0.26, 0.2, 0.08, "#fff1dc"]] },
    light: { key: [-40, 70, 90], power: 1.6, sky: 0xdfe8ff, floor: 0x202020, ambient: 0.7 },
    counter: { color: 0x0f1114, rough: 0.85, size: 800, decal: { px: 256, spread: 1.3, opacity: 0.75 } },
    oven: {
      cavity: [34, 22, 32],                       // inner width, height, depth (cm)
      wall: 2, side: 12,                          // shell thickness; width of the control side on the right
      seam: 0.05,                                 // cm between the shell and the cavity's walls, so their faces never fight
      body: { color: 0x8e959d, metal: 0.75, rough: 0.38 },
      inner: { color: 0xd4d7db, rough: 0.6 },
      door: { margin: 3.2, color: 0x1a1d21, rough: 0.45, metal: 0.3 },
      screen: { pitchMm: 1.5, px: 64, color: "#26292d", metal: 0.6, rough: 0.5 },   // hole spacing and the screen's look
      glass: { color: 0xbfd4e2, opacity: 0.08 },
      panel: { color: 0x0c0e11, rough: 0.2, metal: 0.2 },
      display: { size: [8, 2.6], y: 19.5, color: 0x0d3b38 },
      buttons: { rows: 3, cols: 2, radius: 1.15, depth: 0.4, gapX: 3.8, gapY: 3.4, top: 15, color: 0x30353b },
      start: { radius: 1.9, y: 3.4, color: 0x1d4a30, on: 0x45ff95, glow: 0.9 },
      lamp: { at: [10, 20, -10], color: 0xffd6a0, power: 2.2, reach: 36 },   // reach: cm before it fades, so it lights the cavity, not the counter
      lift: 30,                                   // cm the cut-away covers rise while they fade out
    },
    plate: { radius: 13.5, thick: 0.5, y: 1.0, color: 0xe2ecf2, opacity: 0.45, spin: 0.6 },   // spin: radians a second
    food: { radius: 11.2, thick: 1.3, color: [0.85, 0.66, 0.4], side: 0xb88a52, grain: 0.07, cells: 6 },
    // thermal view of the food: palette from cold to hot, samples along the turning path, the
    // standing-wave phase (cos^2: a hot spot at the plate's centre), contrast, and how hot the food
    // gets once the plate has turned
    heat: { palette: [[24, 36, 96], [118, 44, 156], [226, 64, 44], [255, 156, 34], [255, 244, 170]],
            samples: 48, phase: [Math.PI / 2, Math.PI / 2], power: 0.8, gainEnd: 2.4, fade: 0.6 },
    magnetron: { at: [23.5, 12, -5], core: { r: 2.2, len: 6, color: 0xb87333 }, fins: { n: 7, size: 8, thick: 0.22, color: 0xc8cdd3 },
                 magnet: { r: 3.4, len: 1.1, color: 0x3a3e44 }, antenna: { r: 0.9, color: 0xd9dde2 },
                 guide: { len: 2.6, y: [9.5, 14.5], z: [-8, -2] },
                 glow: [255, 150, 60], glowSize: 11, emissive: 0xff7a2a },
    wave: { width: 7, glow: 16, amp: 1.6, step: 0.15, chunks: 14, tail: 0.15 },
    rays: { count: 18, seed: 4, length: 40, spread: 0.1, width: 4, glow: 10, color: [255, 228, 160], dash: [40, 26], flow: 180 },
    flash: { size: 70, life: 0.5 },               // the glow where a wave hits a wall (px, seconds)
    // the hook's microwaves: start points inside the cavity (x, y), how far they swing sideways on the
    // way back, how far the start is from the door, their speed (cm/s) and how much of each shows
    hookWaves: { starts: [[-9, 7], [-2, 14], [5, 9]], back: 7, from: -12, speed: 30, show: 26, amp: 1.4, stagger: 0.25 },
    meshWave: { speed: 8, amp: 2.2, lift: 1.2 },  // the wave beside the door screen: cm/s, swing, cm in front of it
    feed: { y: 12, speed: 28 },                   // the magnetron's wave: height in the cavity, cm/s
    bounce: { y: 12, dir: [-0.78, 0.62], length: 330, speed: 75, show: 70, amp: 1.6 },
    standing: { amp: 1.6, lift: 0.5, hz: 1.1 },   // the standing waves drawn across the food, swinging in its plane
    molecule: { o: 1.0, h: 0.62, bond: 1.25, oColor: 0xe0452f, hColor: 0xf1f3f5, rough: 0.35, segments: 32,
                crowd: { count: 34, seed: 9, x: 14, y: 22, z: [-20, -4], clear: 4, tumble: 0.25, jitter: 0.5, spin: 2.2 },
                swing: 1.4, hz: 0.9, lag: 0.12, ramp: 0.5, wobble: 0.08, wobbleHz: 0.2,
                badge: { radius: 42, gapO: 1.9, gapH: 1.5 } },
    glowHeat: { color: [255, 110, 40], size: 30, at: [0, 0, -8], opacity: 0.5 },
    field: { x: [70, 1010], y: [640, 940, 1240], length: 120, width: 10, head: 28 },
    // shots: at (cm), dist (cm), yaw (radians to the right of the front), pitch (radians above)
    shot: {
      front: { at: [5, 10, 8], dist: 185, yaw: -0.42, pitch: 0.16 },
      hookNear: { at: [-1, 11, 16], dist: 95, yaw: -0.62, pitch: 0.1 },
      mesh: { at: [-1.2, 11.2, 18], dist: 11, yaw: 0, pitch: 0 },
      meshWide: { at: [-1.2, 11.2, 18], dist: 46, yaw: 0, pitch: 0 },
      panelFar: { at: [23, 10, 18], dist: 85, yaw: 0.25, pitch: 0.08 },
      panel: { at: [23, 8, 18], dist: 60, yaw: 0.3, pitch: 0.1 },
      cutaway: { at: [6, 6, -1], dist: 170, yaw: 0.2, pitch: 0.95 },
      top: { at: [5, 0, 0], dist: 175, yaw: 0, pitch: Math.PI / 2 },
      spotsFar: { at: [0, 2.8, 1], dist: 140, yaw: 0, pitch: 1.4 },
      spots: { at: [0, 2.8, 1.5], dist: 105, yaw: 0, pitch: 1.3 },
      molFar: { at: [0, 0, 0], dist: 30, yaw: 0, pitch: 0 },
      molNear: { at: [0, 0.3, 0], dist: 17, yaw: 0, pitch: 0 },
      molHeat: { at: [0, 0, -3], dist: 34, yaw: 0, pitch: 0 },
    },
    dip: 0.3,                                     // seconds of a dip to black at a cut
    labelY: 0.12, lineGap: 72, pillY: 0.7,
    ratioStep: 10,                                // the wave-to-hole ratio is shown rounded to this
    shade: { y: 0.78, half: 0.11, alpha: 0.75 },  // a dark band behind the captions over the bright door screen (fractions of the height)
    bracket: { tick: 16, width: 4, gap: 36, textGap: 30 },
    ring: { width: 5, radius: 22, pulse: 6 },
  };
  let K, D, L, R, camera, oven, mol, env;
  const { V } = SPACE;
  const TAU = Math.PI * 2;

  // ---------- sizes from the data ----------
  const CM_PER_M = 100, MM_PER_CM = 10, NM_PER_MM = 1e6, HZ_PER_MHZ = 1e6;
  const lambda = () => D.lightMetersPerSecond / (D.frequencyMHz * HZ_PER_MHZ) * CM_PER_M;   // cm
  const spacing = () => lambda() / 2;                                                       // cm between hot spots
  const holeCm = () => D.holeMm / MM_PER_CM;
  const ratio = () => Math.round(lambda() * MM_PER_CM / D.holeMm / CFG.ratioStep) * CFG.ratioStep;
  const lightBound = () => Math.pow(10, Math.ceil(Math.log10(D.lightMaxNm / NM_PER_MM)));  // mm, a power of ten above light's wavelength
  const fmt = n => Math.round(n).toLocaleString("en-US");
  const about = n => `${L.about} ${Math.round(n)} cm`;

  // ---------- textures ----------
  function canvasTexture(w, h, paint, color = true) {
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    paint(cv.getContext("2d"), w, h);
    const tex = new THREE.CanvasTexture(cv);
    if (color) tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = R.capabilities.getMaxAnisotropy();
    return tex;
  }

  function environment() {
    const E = CFG.env, [w, h] = E.px;
    const tex = canvasTexture(w, h, (c) => {
      const g = c.createLinearGradient(0, 0, 0, h);
      g.addColorStop(0, E.top); g.addColorStop(E.band[0], E.horizon); g.addColorStop(E.band[1], E.floor); g.addColorStop(1, E.floor);
      c.fillStyle = g; c.fillRect(0, 0, w, h);
      c.filter = "blur(10px)";
      for (const [x, y, bw, bh, col] of E.boxes) { c.fillStyle = col; c.fillRect(x * w, y * h, bw * w, bh * h); }
    });
    tex.mapping = THREE.EquirectangularReflectionMapping;
    const pm = new THREE.PMREMGenerator(R), out = pm.fromEquirectangular(tex).texture;
    pm.dispose(); tex.dispose();
    return out;
  }

  // one tile of the door screen: metal with round holes, staggered rows (holes at the corners and centre)
  function screenTexture(widthCm, heightCm) {
    const S = CFG.oven.screen, pitch = S.pitchMm / MM_PER_CM, w = S.px, h = Math.round(S.px * Math.sqrt(3));
    const r = (holeCm() / 2) / pitch * w;
    const tex = canvasTexture(w, h, (c) => {
      c.fillStyle = S.color; c.fillRect(0, 0, w, h);
      c.globalCompositeOperation = "destination-out";
      for (const [x, y] of [[0, 0], [w, 0], [0, h], [w, h], [w / 2, h / 2]]) { c.beginPath(); c.arc(x, y, r, 0, TAU); c.fill(); }
    });
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(widthCm / pitch, heightCm / (pitch * Math.sqrt(3)));
    return tex;
  }

  function decalTexture() {
    const s = CFG.counter.decal.px;
    return canvasTexture(s, s, (c) => {
      const g = c.createRadialGradient(s / 2, s / 2, s * 0.2, s / 2, s / 2, s / 2);
      g.addColorStop(0, "rgba(0,0,0,1)"); g.addColorStop(1, "rgba(0,0,0,0)");
      c.fillStyle = g; c.fillRect(0, 0, s, s);
    });
  }

  // ---------- builders ----------
  const steel = (O, extra = {}) => new THREE.MeshStandardMaterial({ color: O.color, metalness: O.metal ?? 0, roughness: O.rough, ...extra });
  function box(x, y, z, mat) {                     // a box spanning [x0, x1] x [y0, y1] x [z0, z1]
    const m = new THREE.Mesh(new THREE.BoxGeometry(x[1] - x[0], y[1] - y[0], z[1] - z[0]), mat);
    m.position.set((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2);
    return m;
  }

  // the food's top: its own colour, or a thermal picture of the heat it has taken from the standing
  // wave, summed along the path the plate has carried each point
  function heatMaterial() {
    const H = CFG.heat, lin = c => V(c.map(v => Math.pow(v / 255, 2.2)));
    return new THREE.ShaderMaterial({
      defines: { SAMPLES: H.samples },
      uniforms: {
        base: { value: V(CFG.food.color.map(v => Math.pow(v, 2.2))) }, pal: { value: H.palette.map(lin) },
        thermal: { value: 0 }, spacing: { value: spacing() }, sweep: { value: 0 }, angle: { value: 0 }, gain: { value: 1 },
        power: { value: H.power }, grain: { value: CFG.food.grain }, cells: { value: CFG.food.cells }, lightness: { value: 1 },
        phase: { value: new THREE.Vector2(...H.phase) },
      },
      vertexShader: `
        varying vec3 vWorld;
        void main() { vec4 w = modelMatrix * vec4(position, 1.0); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `
        uniform vec3 base; uniform vec3 pal[5]; uniform vec2 phase;
        uniform float thermal, spacing, sweep, angle, gain, power, grain, cells, lightness;
        varying vec3 vWorld;
        float field(vec2 q) { float a = sin(3.14159265 * q.x / spacing + phase.x), b = sin(3.14159265 * q.y / spacing + phase.y); return a * a * b * b; }
        vec2 rot(vec2 v, float a) { float c = cos(a), s = sin(a); return vec2(v.x * c + v.y * s, -v.x * s + v.y * c); }
        float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
        vec3 thermalColor(float h) {
          h = clamp(h, 0.0, 1.0) * 4.0;
          vec3 c = mix(pal[0], pal[1], clamp(h, 0.0, 1.0));
          c = mix(c, pal[2], clamp(h - 1.0, 0.0, 1.0)); c = mix(c, pal[3], clamp(h - 2.0, 0.0, 1.0));
          return mix(c, pal[4], clamp(h - 3.0, 0.0, 1.0));
        }
        void main() {
          vec2 p = rot(vWorld.xz, -angle);
          vec3 col = base * lightness * (1.0 - grain * hash(floor(p * cells)));
          if (thermal > 0.0) {
            int n = sweep > 0.0 ? SAMPLES : 1;
            float h = 0.0;
            for (int i = 0; i < SAMPLES; i++) {
              if (i >= n) break;
              h += field(rot(p, angle - sweep * (float(i) + 0.5) / float(n)));
            }
            h = pow(clamp(h / float(n) * gain, 0.0, 1.0), power);
            col = mix(col, thermalColor(h), thermal);
          }
          gl_FragColor = vec4(col, 1.0);
          #include <colorspace_fragment>
        }`,
    });
  }

  function makeMagnetron(parent) {
    const M = CFG.magnetron, g = new THREE.Group(), O = CFG.oven;
    const core = new THREE.MeshStandardMaterial({ color: M.core.color, metalness: 0.8, roughness: 0.35, emissive: M.emissive, emissiveIntensity: 0 });
    const axis = m => { m.rotation.z = Math.PI / 2; return m; };     // cylinders lie along x, the antenna pointing at the cavity
    g.add(axis(new THREE.Mesh(new THREE.CylinderGeometry(M.core.r, M.core.r, M.core.len, 32), core)));
    const fin = steel({ color: M.fins.color, metal: 0.7, rough: 0.4 });
    for (let i = 0; i < M.fins.n; i++) {
      const f = new THREE.Mesh(new THREE.BoxGeometry(M.fins.thick, M.fins.size, M.fins.size), fin);
      f.position.x = (i / (M.fins.n - 1) - 0.5) * (M.core.len - 1); g.add(f);
    }
    const magnet = steel({ color: M.magnet.color, metal: 0.3, rough: 0.6 });
    for (const s of [-1, 1]) {
      const m = axis(new THREE.Mesh(new THREE.CylinderGeometry(M.magnet.r, M.magnet.r, M.magnet.len, 32), magnet));
      m.position.x = s * (M.core.len / 2 + M.magnet.len / 2); g.add(m);
    }
    const tip = new THREE.Mesh(new THREE.SphereGeometry(M.antenna.r, 24, 16), steel({ color: M.antenna.color, metal: 0.8, rough: 0.3 }));
    tip.position.x = -(M.core.len / 2 + M.magnet.len + M.antenna.r * 0.6); g.add(tip);
    g.position.set(...M.at);
    const wall = O.cavity[0] / 2 + O.seam, guide = box([wall, wall + M.guide.len], M.guide.y, M.guide.z, steel(O.body));
    const glow = SPACE.glow(M.glow, 1.8);
    glow.position.set(O.cavity[0] / 2, CFG.feed.y, M.at[2]); glow.scale.setScalar(M.glowSize); glow.material.opacity = 0;
    parent.add(g, guide, glow);
    return { core, glow };
  }

  function makePanel(parent) {
    const O = CFG.oven, [cw, ch] = O.cavity, w = O.wall, x0 = cw / 2, x1 = x0 + O.side, z = O.cavity[2] / 2;
    const plate = box([x0, x1], [-w, ch + w], [z, z + w], steel(O.panel));
    const cx = (x0 + x1) / 2, front = z + w;
    const display = new THREE.Mesh(new THREE.PlaneGeometry(...O.display.size), new THREE.MeshBasicMaterial({ color: O.display.color }));
    display.position.set(cx, O.display.y, front + 0.02);
    const B = O.buttons, btn = steel({ color: B.color, metal: 0.2, rough: 0.5 }), parts = [plate, display];
    for (let r = 0; r < B.rows; r++) for (let c = 0; c < B.cols; c++) {
      const b = new THREE.Mesh(new THREE.CylinderGeometry(B.radius, B.radius, B.depth, 24), btn);
      b.rotation.x = Math.PI / 2; b.position.set(cx + (c - (B.cols - 1) / 2) * B.gapX, B.top - r * B.gapY, front + B.depth / 2); parts.push(b);
    }
    const S = O.start, startMat = new THREE.MeshStandardMaterial({ color: S.color, roughness: 0.4, emissive: S.on, emissiveIntensity: 0 });
    const start = new THREE.Mesh(new THREE.CylinderGeometry(S.radius, S.radius, B.depth, 32), startMat);
    start.rotation.x = Math.PI / 2; start.position.set(cx, S.y, front + B.depth / 2); parts.push(start);
    parent.add(...parts);
    return { startMat, startAt: start.position.clone() };
  }

  // the door: a dark frame round a window whose metal screen has the holes; the window's corner is
  // remembered so a hole's exact centre can be found again for its label
  function makeDoor(parent) {
    const O = CFG.oven, [cw, ch, cd] = O.cavity, w = O.wall, m = O.door.margin, z = [cd / 2, cd / 2 + w];
    const x = [-cw / 2 - w, cw / 2], y = [-w, ch + w], mat = steel(O.door);
    const wx = [x[0] + m, x[1] - m], wy = [y[0] + m, y[1] - m];
    parent.add(box(x, [y[0], wy[0]], z, mat), box(x, [wy[1], y[1]], z, mat), box([x[0], wx[0]], wy, z, mat), box([wx[1], x[1]], wy, z, mat));
    const ww = wx[1] - wx[0], wh = wy[1] - wy[0];
    const screen = new THREE.Mesh(new THREE.PlaneGeometry(ww, wh), new THREE.MeshStandardMaterial({
      map: screenTexture(ww, wh), transparent: true, metalness: O.screen.metal, roughness: O.screen.rough, side: THREE.DoubleSide }));
    screen.position.set((wx[0] + wx[1]) / 2, (wy[0] + wy[1]) / 2, (z[0] + z[1]) / 2);
    const glass = new THREE.Mesh(new THREE.PlaneGeometry(ww, wh), new THREE.MeshStandardMaterial({
      color: O.glass.color, transparent: true, opacity: O.glass.opacity, roughness: 0.05, metalness: 0.1, depthWrite: false }));
    glass.position.set(screen.position.x, screen.position.y, z[1] - 0.05);
    parent.add(screen, glass);
    return { window: { x: wx, y: wy, z: screen.position.z, front: z[1] } };
  }

  function makeOven() {
    const O = CFG.oven, [cw, ch, cd] = O.cavity, w = O.wall, scene = new THREE.Scene();
    scene.background = new THREE.Color(CFG.background); scene.environment = env;
    const Li = CFG.light, key = new THREE.DirectionalLight(0xffffff, Li.power);
    key.position.set(...Li.key);
    const lamp = new THREE.PointLight(O.lamp.color, O.lamp.power, O.lamp.reach, 0);
    lamp.position.set(...O.lamp.at);
    scene.add(key, new THREE.HemisphereLight(Li.sky, Li.floor, Li.ambient), lamp);

    const C = CFG.counter, counter = new THREE.Mesh(new THREE.PlaneGeometry(C.size, C.size), steel({ color: C.color, rough: C.rough }));
    counter.rotation.x = -Math.PI / 2; counter.position.y = -w - 0.01;
    const decal = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: decalTexture(), transparent: true,
      opacity: C.decal.opacity, depthWrite: false }));
    decal.rotation.x = -Math.PI / 2; decal.position.set(O.side / 2, -w + 0.02, 0);
    decal.scale.set((cw + 2 * w + O.side) * C.decal.spread, (cd + 2 * w) * C.decal.spread, 1);
    scene.add(counter, decal);

    // the cavity: drawn from inside, so from any outside angle the far walls show and the near ones vanish
    const cavity = new THREE.Mesh(new THREE.BoxGeometry(cw, ch, cd), steel(O.inner, { side: THREE.BackSide }));
    cavity.position.y = ch / 2;
    const body = steel(O.body), X = [-cw / 2 - w, cw / 2], Z = [-cd / 2 - w, cd / 2], e = O.seam;
    scene.add(cavity, box(X, [-w, -e], Z, body), box([X[0], -cw / 2 - e], [0, ch], Z, body), box(X, [0, ch], [Z[0], -cd / 2 - e], body));
    // the covers the cut-away shots lift off: the roof and the control side's casing
    const coverMat = steel(O.body, { transparent: true });
    const covers = [box(X, [ch + e, ch + w], Z, coverMat), box([cw / 2 + e, cw / 2 + O.side], [-w, ch + w], Z, coverMat)];
    covers.forEach(c => { c.userData.y = c.position.y; });
    scene.add(...covers);

    const P = CFG.plate, F = CFG.food, turntable = new THREE.Group();
    const plate = new THREE.Mesh(new THREE.CylinderGeometry(P.radius, P.radius, P.thick, 64), new THREE.MeshStandardMaterial({
      color: P.color, transparent: true, opacity: P.opacity, roughness: 0.1, metalness: 0.1, depthWrite: false }));
    plate.position.y = P.y;
    const foodY = P.y + P.thick / 2, foodSide = new THREE.Mesh(new THREE.CylinderGeometry(F.radius, F.radius, F.thick, 64, 1, true),
      new THREE.MeshStandardMaterial({ color: F.side, roughness: 0.8 }));
    foodSide.position.y = foodY + F.thick / 2;
    const heat = heatMaterial(), foodTop = new THREE.Mesh(new THREE.CircleGeometry(F.radius, 96), heat);
    foodTop.rotation.x = -Math.PI / 2; foodTop.position.y = foodY + F.thick;
    turntable.add(plate, foodSide, foodTop);
    scene.add(turntable);

    const door = makeDoor(scene), panel = makePanel(scene), magnetron = makeMagnetron(scene);
    return { scene, lamp, covers, coverMat, turntable, heat, foodTop: foodY + F.thick, door, panel, magnetron };
  }

  // a water molecule: oxygen at the origin, both hydrogens towards +y, so +y is its positive end
  function makeWater(mats, geo) {
    const M = CFG.molecule, g = new THREE.Group(), half = THREE.MathUtils.degToRad(D.bondAngleDeg) / 2;
    g.add(new THREE.Mesh(geo.o, mats.o));
    for (const s of [-1, 1]) {
      const h = new THREE.Mesh(geo.h, mats.h);
      h.position.set(s * M.bond * Math.sin(half), M.bond * Math.cos(half), 0); g.add(h);
    }
    return g;
  }

  function makeMolecules() {
    const M = CFG.molecule, scene = new THREE.Scene();
    scene.background = new THREE.Color(CFG.background); scene.fog = new THREE.Fog(CFG.background, 10, 60);
    const Li = CFG.light, key = new THREE.DirectionalLight(0xffffff, Li.power * 1.4);
    key.position.set(...Li.key);
    scene.add(key, new THREE.HemisphereLight(Li.sky, Li.floor, Li.ambient));
    const mats = { o: new THREE.MeshStandardMaterial({ color: M.oColor, roughness: M.rough }), h: new THREE.MeshStandardMaterial({ color: M.hColor, roughness: M.rough }) };
    const geo = { o: new THREE.SphereGeometry(M.o, M.segments, M.segments / 2), h: new THREE.SphereGeometry(M.h, M.segments, M.segments / 2) };
    const main = makeWater(mats, geo), C = M.crowd, r = K.rng(C.seed), crowd = [];
    while (crowd.length < C.count) {
      const p = V([(r() * 2 - 1) * C.x, (r() * 2 - 1) * C.y, K.lerp(C.z[0], C.z[1], r())]);
      if (Math.hypot(p.x, p.y) < C.clear) continue;
      const m = makeWater(mats, geo);
      m.userData = { home: p, turn: [r() * TAU, r() * TAU, r() * TAU], rate: [r() - 0.5, r() - 0.5, r() - 0.5], seed: r() * 100 };
      crowd.push(m);
    }
    const G = CFG.glowHeat, glow = SPACE.glow(G.color, 1.5);
    glow.position.set(...G.at); glow.scale.setScalar(G.size); glow.material.opacity = 0;
    scene.add(main, glow, ...crowd);
    return { scene, main, crowd, glow };
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data; L = data.labels;
    let scene;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.1, far: 2000 }));
    env = environment();
    oven = makeOven(); mol = makeMolecules();
  };

  // ---------- camera ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const S = CFG.shot;
  function orbit(s) {                              // camera on a sphere round s.at, its up vector tangent to the sphere
    const cp = Math.cos(s.pitch), sp = Math.sin(s.pitch), sy = Math.sin(s.yaw), cy = Math.cos(s.yaw);
    camera.position.set(s.at[0] + s.dist * sy * cp, s.at[1] + s.dist * sp, s.at[2] + s.dist * cy * cp);
    camera.up.set(-sy * sp, cp, -cy * sp); camera.lookAt(...s.at);
    SPACE.clip(camera, s.dist * 0.02, s.dist * 20);
    camera.updateMatrixWorld();
  }
  function mix(a, b, p) {
    return { at: a.at.map((v, i) => K.lerp(v, b.at[i], p)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)),
             yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) };
  }
  const glide = (a, b, p) => orbit(mix(a, b, K.ease(p)));

  // ---------- oven state ----------
  // p 0..1: the roof and the control side's casing rise and fade, showing the cavity and the magnetron
  function cutaway(p) {
    oven.coverMat.opacity = 1 - p;
    oven.coverMat.depthWrite = p === 0;
    for (const c of oven.covers) { c.visible = p < 1; c.position.y = c.userData.y + CFG.oven.lift * K.ease(p); }
  }
  // the oven as it runs: plate angle, the food's look, lamp, magnetron and start button
  function ovenState({ angle = 0, thermal = 0, sweep = 0, gain = 1, lamp = 1, power = 0, start = 0, cut = 0 } = {}) {
    oven.turntable.rotation.y = angle;
    const u = oven.heat.uniforms;
    u.angle.value = angle; u.thermal.value = thermal; u.sweep.value = Math.min(sweep, TAU); u.gain.value = gain;
    oven.lamp.intensity = CFG.oven.lamp.power * lamp;
    oven.magnetron.core.emissiveIntensity = power;
    oven.magnetron.glow.material.opacity = power;
    oven.panel.startMat.emissiveIntensity = CFG.oven.start.glow * start;
    cutaway(cut);
  }
  const spin = T => CFG.plate.spin * T;
  const ovenFrame = () => R.render(oven.scene, camera);

  // ---------- 2D drawing over the 3D picture ----------
  function dip(alpha) {
    if (alpha <= 0) return;
    const c = K.ctx; c.save(); c.globalAlpha = Math.min(1, alpha); c.fillStyle = "#000"; c.fillRect(0, 0, K.W, K.H); c.restore();
  }
  const dipAround = (t, tc) => 1 - K.seg(Math.abs(t - tc), 0, CFG.dip);
  function shade(alpha) {                          // keeps the captions readable over the close-up of the screen
    if (alpha <= 0) return;
    const Sh = CFG.shade, c = K.ctx, y0 = K.H * (Sh.y - Sh.half), y1 = K.H * (Sh.y + Sh.half), g = c.createLinearGradient(0, y0, 0, y1);
    g.addColorStop(0, "rgba(0,0,0,0)"); g.addColorStop(0.5, `rgba(0,0,0,${Sh.alpha * alpha})`); g.addColorStop(1, "rgba(0,0,0,0)");
    c.save(); c.fillStyle = g; c.fillRect(0, y0, K.W, y1 - y0); c.restore();
  }

  // a path of 3D points with its running lengths, to walk along by distance
  function path(points) {
    const lens = [0];
    for (let i = 1; i < points.length; i++) lens.push(lens[i - 1] + points[i].distanceTo(points[i - 1]));
    return { points, lens, total: lens[lens.length - 1] };
  }
  function along(P, s) {                           // point and direction at distance s
    let i = 1;
    while (i < P.points.length - 1 && P.lens[i] < s) i++;
    const a = P.points[i - 1], b = P.points[i], d = b.clone().sub(a).normalize();
    return { p: a.clone().addScaledVector(d, s - P.lens[i - 1]), d };
  }
  // a wave travelling along the path: its head at distance head, `show` cm of it visible behind,
  // swinging amp cm sideways (in the horizontal plane, or along `up` when given), its true wavelength
  function wave(P, { head, show, amp, up = null, alpha = 1, color = K.color("accent") }) {
    const Wv = CFG.wave, s1 = Math.min(head, P.total), s0 = Math.max(0, head - show);
    if (alpha <= 0 || s1 <= s0) return;
    const pts = [];
    for (let s = s0; s <= s1 + 1e-6; s += Wv.step) {
      const { p, d } = along(P, s), side = up || V([-d.z, 0, d.x]);
      pts.push(project(p.addScaledVector(side, amp * Math.sin(TAU * (s - head) / lambda()))));
    }
    const c = K.ctx, n = pts.length, per = Math.ceil(n / Wv.chunks);
    c.save(); c.strokeStyle = color; c.lineWidth = Wv.width; c.lineCap = c.lineJoin = "round";
    c.shadowColor = color; c.shadowBlur = Wv.glow;
    for (let k = 0; k < n - 1; k += per) {         // brighter towards the head
      c.globalAlpha = alpha * K.lerp(Wv.tail, 1, (k + per) / n);
      c.beginPath(); c.moveTo(...pts[k]);
      for (let j = k + 1; j <= Math.min(n - 1, k + per); j++) c.lineTo(...pts[j]);
      c.stroke();
    }
    c.restore();
  }
  function flash(x, y, age, color = K.color("accent")) {    // a burst where a wave meets metal
    const F = CFG.flash, k = age / F.life;
    if (k < 0 || k > 1) return;
    const c = K.ctx, r = F.size * (0.4 + 0.6 * K.easeOut(k)), g = c.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, color); g.addColorStop(1, "rgba(0,0,0,0)");
    c.save(); c.globalAlpha = 1 - k; c.globalCompositeOperation = "lighter"; c.fillStyle = g;
    c.beginPath(); c.arc(x, y, r, 0, TAU); c.fill(); c.restore();
  }
  // flashes at every corner of the path the head has passed
  function hits(P, head, speed, color) {
    for (let i = 1; i < P.points.length - 1; i++) flash(...project(P.points[i]), (head - P.lens[i]) / speed, color);
  }
  function bracket(a, b, text, alpha, { side = -1, color = "highlight", font = "label" } = {}) {
    if (alpha <= 0) return;
    const B = CFG.bracket, [ax, ay] = project(a), [bx, by] = project(b), len = Math.hypot(bx - ax, by - ay) || 1;
    let nx = -(by - ay) / len, ny = (bx - ax) / len;
    if (Math.sign(ny || 1) !== side) { nx = -nx; ny = -ny; }
    const o = B.gap, c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color); c.lineWidth = B.width; c.lineCap = "round";
    c.beginPath(); c.moveTo(ax + nx * o, ay + ny * o); c.lineTo(bx + nx * o, by + ny * o);
    for (const [x, y] of [[ax, ay], [bx, by]]) { c.moveTo(x + nx * (o - B.tick), y + ny * (o - B.tick)); c.lineTo(x + nx * (o + B.tick), y + ny * (o + B.tick)); }
    c.stroke(); c.restore();
    const tx = (ax + bx) / 2 + nx * (o + B.textGap), ty = (ay + by) / 2 + ny * (o + B.textGap);
    K.pill(text, tx, ty, { alpha, color, font });
  }
  function ring(x, y, alpha, t, color = "highlight") {
    if (alpha <= 0) return;
    const G = CFG.ring, c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color); c.lineWidth = G.width;
    c.beginPath(); c.arc(x, y, G.radius + G.pulse * Math.sin(t * TAU), 0, TAU); c.stroke(); c.restore();
  }
  const title = (str, alpha, { line = 0, color = "text", font = "title" } = {}) =>
    K.text(str, K.W / 2, K.H * CFG.labelY + line * CFG.lineGap, { font, color, alpha });

  // ---------- the oven's pieces in world coordinates ----------
  const win = () => oven.door.window;
  // the centre of the screen hole nearest a point on the door (holes sit on a staggered grid)
  function holeNear(x, y) {
    const pitch = CFG.oven.screen.pitchMm / MM_PER_CM, row = pitch * Math.sqrt(3) / 2, w = win();
    const j = Math.round((y - w.y[0]) / row), shift = j % 2 ? pitch / 2 : 0;
    const i = Math.round((x - w.x[0] - shift) / pitch);
    return V([w.x[0] + shift + i * pitch, w.y[0] + j * row, w.front]);
  }
  // light leaving the window towards the viewer: dashed rays flowing outwards
  function rays(t, alpha) {
    if (alpha <= 0) return;
    const Ra = CFG.rays, w = win(), r = K.rng(Ra.seed), c = K.ctx, col = Ra.color.join(",");
    c.save(); c.lineWidth = Ra.width; c.setLineDash(Ra.dash); c.lineDashOffset = -t * Ra.flow; c.lineCap = "round";
    c.shadowColor = `rgb(${col})`; c.shadowBlur = Ra.glow;
    for (let i = 0; i < Ra.count; i++) {
      const p = V([K.lerp(w.x[0], w.x[1], r()), K.lerp(w.y[0], w.y[1], r()), w.front]);
      const d = V([(r() * 2 - 1) * Ra.spread, (r() * 2 - 1) * Ra.spread, 1]).normalize();
      const [ax, ay] = project(p), [bx, by] = project(p.clone().addScaledVector(d, Ra.length));
      const g = c.createLinearGradient(ax, ay, bx, by);
      g.addColorStop(0, `rgba(${col},${alpha})`); g.addColorStop(1, `rgba(${col},0)`);
      c.strokeStyle = g; c.beginPath(); c.moveTo(ax, ay); c.lineTo(bx, by); c.stroke();
    }
    c.restore();
  }
  // microwaves inside: from the back of the cavity to the door's inner face, and back again
  function hookPaths() {
    const H = CFG.hookWaves, inner = CFG.oven.cavity[2] / 2;
    return H.starts.map(([x, y]) => path([V([x, y, H.from]), V([x, y, inner]), V([x + H.back, y, H.from])]));
  }
  // the magnetron's wave crossing the cavity, from the feed on the right wall to the left wall
  function feedPath() {
    const [cw] = CFG.oven.cavity, z = CFG.magnetron.at[2];
    return path([V([cw / 2, CFG.feed.y, z]), V([-cw / 2, CFG.feed.y, z])]);
  }
  // a ray bouncing round the cavity's floor plan, mirrored at every wall
  function bouncePath() {
    const B = CFG.bounce, [cw, , cd] = CFG.oven.cavity, pts = [V([cw / 2, B.y, CFG.magnetron.at[2]])];
    let [x, z] = [pts[0].x, pts[0].z], [dx, dz] = B.dir, left = B.length;
    const n = Math.hypot(dx, dz); dx /= n; dz /= n;
    while (left > 1e-6) {
      const tx = dx > 0 ? (cw / 2 - x) / dx : dx < 0 ? (-cw / 2 - x) / dx : Infinity;
      const tz = dz > 0 ? (cd / 2 - z) / dz : dz < 0 ? (-cd / 2 - z) / dz : Infinity;
      const step = Math.min(tx, tz, left);
      x += dx * step; z += dz * step; left -= step;
      pts.push(V([x, B.y, z]));
      if (step === tx) dx = -dx;
      if (step === tz) dz = -dz;
    }
    return path(pts);
  }
  const magnetronLabel = (alpha) => {
    const [x, y] = project(V(CFG.magnetron.at));
    K.pill(L.magnetron, x, y - CFG.bracket.gap * 3, { alpha, color: "highlight", font: "label" });
  };

  // ---------- the molecule stage ----------
  const dipoleDir = phi => V([Math.sin(phi), Math.cos(phi), 0]);
  // phi: the main molecule's positive end, measured from straight up towards +x
  function moleculeFrame(T, { phi = Math.PI / 2, field = 0, jostle = 0, heat = 0 }) {
    const M = CFG.molecule, C = M.crowd;
    mol.main.rotation.set(0, 0, -phi);
    mol.main.position.set(jostle * C.jitter * (K.vnoise(T * C.spin, 1, 0) - 0.5), jostle * C.jitter * (K.vnoise(T * C.spin, 2, 0) - 0.5), 0);
    for (const m of mol.crowd) {
      const u = m.userData, wob = jostle * C.jitter * 2;
      m.position.copy(u.home).add(V([wob * (K.vnoise(T * C.spin, u.seed, 0) - 0.5), wob * (K.vnoise(T * C.spin, u.seed, 5) - 0.5), 0]));
      m.rotation.set(u.turn[0] + T * C.tumble * u.rate[0], u.turn[1] + T * C.tumble * u.rate[1],
                     u.turn[2] + T * C.tumble * u.rate[2] - M.swing * field + jostle * TAU * (K.vnoise(T * C.spin, u.seed, 9) - 0.5));
    }
    mol.glow.material.opacity = CFG.glowHeat.opacity * heat;
    const d = camera.position.length();
    mol.scene.fog.near = d * 0.9; mol.scene.fog.far = d * 2.2;
    R.render(mol.scene, camera);
  }
  function badges(phi, alpha) {                    // "-" off the oxygen, "+" past the hydrogens
    if (alpha <= 0) return;
    const M = CFG.molecule, B = M.badge, d = dipoleDir(phi), half = THREE.MathUtils.degToRad(D.bondAngleDeg) / 2;
    const o = mol.main.position.clone(), hmid = o.clone().addScaledVector(d, M.bond * Math.cos(half));
    const spots = [[o.clone().addScaledVector(d, -B.gapO), "−", "accent", alpha[0]], [hmid.addScaledVector(d, B.gapH), "+", "highlight", alpha[1]]];
    for (const [p, sign, color, a] of spots) {
      if (a <= 0) continue;
      const [x, y] = project(p), c = K.ctx;
      c.save(); c.globalAlpha = a; c.fillStyle = K.color(color); c.beginPath(); c.arc(x, y, B.radius * K.easeBack(a), 0, TAU); c.fill(); c.restore();
      K.text(sign, x, y + 2, { font: "title", color: "bgTop", alpha: a, shadow: 0 });
    }
  }
  function fieldArrows(E, alpha) {                 // the wave's electric field, up or down, on both sides of the frame
    if (alpha <= 0) return;
    const F = CFG.field, c = K.ctx, len = F.length * E, col = K.color("accent");
    c.save(); c.globalAlpha = alpha; c.strokeStyle = c.fillStyle = col; c.lineWidth = F.width; c.lineCap = "round";
    c.shadowColor = col; c.shadowBlur = 12;
    for (const x of F.x) for (const y of F.y) {
      if (Math.abs(len) < 2) continue;
      const tip = y - len, s = Math.sign(len);
      c.beginPath(); c.moveTo(x, y + len * 0.4); c.lineTo(x, tip + s * F.head * 0.6); c.stroke();
      c.beginPath(); c.moveTo(x, tip); c.lineTo(x - F.head * 0.6, tip + s * F.head); c.lineTo(x + F.head * 0.6, tip + s * F.head); c.closePath(); c.fill();
    }
    c.restore();
  }
  // the field's direction now, and the molecule a moment behind it
  const fieldAt = (t, t0) => Math.sin(TAU * CFG.molecule.hz * (t - t0)) * K.seg(t, t0, t0 + CFG.molecule.ramp);

  // ---------- the hot spots on the food ----------
  const spotY = () => oven.foodTop + 0.05;
  // a standing wave across the food through its centre, along x (across) or z (towards the door),
  // swinging in the food's plane; its antinodes sit on the hot spots (the field there is cos^2)
  function standing(t, alpha, alongX) {
    if (alpha <= 0) return;
    const St = CFG.standing, r = CFG.food.radius, s = spacing(), c = K.ctx, col = K.color("accent");
    const swing = Math.cos(TAU * St.hz * t), pts = [];
    for (let u = -r; u <= r; u += CFG.wave.step) {
      const v = St.amp * Math.cos(Math.PI * u / s) * swing, y = spotY() + St.lift;
      pts.push(project(alongX ? V([u, y, v]) : V([v, y, u])));
    }
    c.save(); c.globalAlpha = alpha; c.strokeStyle = col; c.lineWidth = CFG.wave.width; c.shadowColor = col; c.shadowBlur = CFG.wave.glow;
    c.beginPath(); c.moveTo(...pts[0]); for (const p of pts.slice(1)) c.lineTo(...p); c.stroke(); c.restore();
  }

  // ---------- scenes ----------
  window.SCENES = {
    // Light gets through your microwave door, but the waves cooking your food never do, and 1 millimeter is the reason.
    hook(t, sc, T) {
      const tl = at(sc, "Light", 0.2), tb = at(sc, "but", 2.7), tw = at(sc, "waves", 3.2), tm = at(sc, "millimeter", 5.7), tr = at(sc, "reason.", 6.8);
      if (t < tm - 0.6) glide(S.front, S.hookNear, K.seg(t, 0, tw + 1.5));
      else glide(S.hookNear, S.mesh, K.seg(t, tm - 0.6, tr));
      ovenState({ angle: spin(T), power: 1 });
      ovenFrame();
      const away = 1 - K.seg(t, tm - 0.7, tm - 0.3), H = CFG.hookWaves;
      rays(t, K.seg(t, tl - 0.1, tl + 0.4) * away);
      for (const [i, P] of hookPaths().entries()) {
        const head = (t - tw + 0.3 - i * H.stagger) * H.speed;
        wave(P, { head, show: H.show, amp: H.amp, up: V([0, 1, 0]), alpha: away });
        hits(P, head, H.speed);
      }
      title(L.light, K.seg(t, tl, tl + 0.3) * away, { color: `rgb(${CFG.rays.color})` });
      title(L.microwaves, K.seg(t, tw, tw + 0.3) * away, { line: 1, color: "accent" });
      const [hx, hy] = project(holeNear(...S.mesh.at.slice(0, 2)));
      const shown = K.seg(t, tm, tm + 0.3);
      shade(K.seg(t, tm - 0.6, tm));
      ring(hx, hy, shown, t);
      K.pill(`${D.holeMm} mm ${L.hole}`, hx, hy - CFG.ring.radius * 3, { alpha: shown, color: "highlight", font: "label" });
    },

    // Press start: a magnetron fires microwaves about 12 centimeters long.
    magnetron(t, sc, T) {
      const ts = at(sc, "start", 0.4), tm = at(sc, "magnetron", 1.1), tf = at(sc, "fires", 1.8), tn = at(sc, "12", 3.3);
      if (t < tm - 0.2) glide(S.panelFar, S.panel, K.seg(t, 0, tm));
      else glide(S.panel, S.cutaway, K.seg(t, tm - 0.2, tf + 0.6));
      const power = K.seg(t, tf - 0.2, tf + 0.2);
      ovenState({ angle: spin(T), power, start: K.seg(t, ts, ts + 0.2), cut: K.seg(t, tm - 0.2, tf + 0.3) });
      ovenFrame();
      const P = feedPath(), head = (t - tf) * CFG.feed.speed;
      wave(P, { head, show: Infinity, amp: CFG.wave.amp * 1.5 });
      magnetronLabel(K.seg(t, tf, tf + 0.3));
      const s0 = P.total / 2 - lambda() / 2, a = along(P, s0).p, b = along(P, s0 + lambda()).p;
      bracket(a, b, about(lambda()), K.seg(t, tn - 0.15, tn + 0.15) * K.seg(head, s0 + lambda(), s0 + lambda() + 1));
      dip(1 - K.seg(t, 0, CFG.dip));
    },

    // 120 times the size of the door's holes. Too big to fit, they bounce off the metal walls.
    holes(t, sc, T) {
      const t1 = at(sc, "120", 0), th = at(sc, "holes.", 2.5), tt = at(sc, "Too", 2.9), tw = at(sc, "walls.", 6.1), cut = tt - 0.15;
      const power = 1;
      if (t < cut) {
        glide(S.mesh, S.meshWide, K.seg(t, 0.1, th));
        ovenState({ angle: spin(T), power });
        ovenFrame();
        const M = CFG.meshWave, w = win(), y = S.mesh.at[1], z = w.front + M.lift;
        const P = path([V([w.x[0], y, z]), V([w.x[1], y, z])]);
        wave(P, { head: P.total * 0.5 + lambda() / 2 + t * M.speed, show: P.total, amp: M.amp, up: V([0, 1, 0]), alpha: K.seg(t, 0.2, 0.6) });
        shade(1);
        const hole = holeNear(...S.mesh.at.slice(0, 2)), [hx, hy] = project(hole);
        ring(hx, hy, 1, t);
        const a = V([S.mesh.at[0] - lambda() / 2, y + M.amp, z]), b = V([S.mesh.at[0] + lambda() / 2, y + M.amp, z]);
        bracket(a, b, about(lambda()), K.seg(t, 0.3, 0.6));
        K.pill(`${D.holeMm} mm`, hx, hy + CFG.ring.radius * 3, { alpha: 1, color: "highlight", font: "label" });
        title(`×${ratio()}`, K.seg(t, t1, t1 + 0.25), { font: "stat", color: "highlight" });
        K.pill(`${L.light}: ${L.under} ${lightBound()} mm`, K.W / 2, K.H * CFG.pillY, { alpha: K.seg(t, t1 + 0.8, t1 + 1.1), color: "text" });
      } else {
        orbit(S.top);
        ovenState({ angle: spin(T), power, cut: 1 });
        ovenFrame();
        const P = bouncePath(), B = CFG.bounce, head = (t - cut) * B.speed;
        wave(P, { head, show: B.show, amp: B.amp });
        hits(P, head, B.speed);
        magnetronLabel(1 - K.seg(t, cut, cut + 0.4));
      }
      dip(Math.max(1 - K.seg(t, 0, CFG.dip), dipAround(t, cut)));
    },

    // Every water molecule in your food has a negative end and a positive end.
    water(t, sc, T) {
      const tm = at(sc, "molecule", 0.8), tn = at(sc, "negative", 2.6), tp = at(sc, "positive", 3.8);
      glide(S.molFar, S.molNear, K.seg(t, 0, tm + 1.2));
      const M = CFG.molecule, phi = Math.PI / 2 + M.wobble * Math.sin(T * M.wobbleHz * TAU);
      moleculeFrame(T, { phi });
      badges(phi, [K.seg(t, tn - 0.1, tn + 0.25), K.seg(t, tp - 0.1, tp + 0.25)]);
      dip(1 - K.seg(t, 0, CFG.dip));
    },

    // The waves twist it back and forth 2.45 billion times a second. That jostling is heat.
    twist(t, sc, T) {
      const tw = at(sc, "waves", 0.3), tn = at(sc, "2.45", 2.6), tj = at(sc, "jostling", 5.0), th = at(sc, "heat.", 5.9);
      if (t < tj - 0.3) orbit(S.molNear);
      else glide(S.molNear, S.molHeat, K.seg(t, tj - 0.3, th + 0.4));
      const M = CFG.molecule, E = fieldAt(t, tw), lagged = fieldAt(t - M.lag, tw);
      const jostle = K.seg(t, tj - 0.3, th), phi = Math.PI / 2 - M.swing * lagged;
      moleculeFrame(T, { phi, field: lagged * (1 - jostle), jostle, heat: K.seg(t, tj, th + 0.3) });
      const on = 1 - K.seg(t, tj - 0.4, tj);
      badges(phi, [on, on]);
      fieldArrows(E, K.seg(t, tw - 0.1, tw + 0.3) * on);
      K.pill(L.slowed, K.W / 2, K.H * CFG.labelY + 2 * CFG.lineGap, { alpha: K.seg(t, tw + 0.3, tw + 0.6) * on, color: "text" });
      title(fmt(D.frequencyMHz * HZ_PER_MHZ), K.seg(t, tn - 0.1, tn + 0.2) * on, { color: "highlight" });
      title(L.perSecond, K.seg(t, tn + 0.2, tn + 0.5) * on, { line: 1, font: "label" });
      title(L.heat, K.seg(t, th - 0.1, th + 0.2), { font: "stat", color: "highlight" });
    },

    // Bouncing waves overlap into hot spots, half a wave apart: about 6 centimeters. Between them, almost nothing.
    spots(t, sc, T) {
      const to = at(sc, "overlap", 1.0), tx = at(sc, "hot", 1.9), th = at(sc, "half", 2.7), t6 = at(sc, "6", 4.4), tb = at(sc, "Between", 5.4);
      glide(S.spotsFar, S.spots, K.seg(t, 0, tx + 0.6));
      ovenState({ power: 1, cut: 1, thermal: K.seg(t, tx - 0.3, tx + CFG.heat.fade - 0.3) });   // the plate stands still
      ovenFrame();
      const waves = K.seg(t, 0.2, to) * (1 - K.seg(t, tx + 0.4, tx + 0.8));
      standing(t, waves, true); standing(t, waves, false);
      const s = spacing(), y = spotY(), a = V([0, y, 0]), b = V([s, y, 0]);
      const gone = 1 - K.seg(t, tb - 0.2, tb + 0.1);
      const half = K.seg(t, th - 0.1, th + 0.2) * (1 - K.seg(t, t6 - 0.2, t6)), cm6 = K.seg(t, t6 - 0.1, t6 + 0.2) * gone;
      bracket(a, b, L.halfWave, half, { side: 1, color: "text" });
      bracket(a, b, about(s), cm6, { side: 1, color: "text" });
      const [nx, ny] = project(V([s / 2, y, 0])), cold = K.seg(t, tb - 0.1, tb + 0.3);
      ring(nx, ny, cold, t, "accent");
      K.pill(L.cold, nx, ny - CFG.ring.radius * 3, { alpha: cold, color: "accent", font: "label" });
      dip(1 - K.seg(t, 0, CFG.dip));
    },

    // So the plate carries your food through the hot spots,
    turn(t, sc, T) {
      const tp = at(sc, "plate", 0.4), turned = TAU * K.ease(K.seg(t, tp, sc.duration));
      orbit(S.spots);
      ovenState({ angle: turned, sweep: turned, power: 1, cut: 1, thermal: 1, gain: K.lerp(1, CFG.heat.gainEnd, turned / TAU) });
      ovenFrame();
    },

    // and you can watch it all, because
    loop(t, sc, T) {
      const tb = at(sc, "because", 1.6), cut = tb - 0.1;
      if (t >= cut) {                              // the hook's first frame, so the video runs on into it
        orbit(S.front); ovenState({ angle: spin(0), power: 1 }); ovenFrame();
        return;
      }
      const p = K.seg(t, 0, cut);                  // the heat has evened out into rings, so the plate's angle no longer shows
      glide(S.spots, S.front, p);
      ovenState({ angle: TAU + spin(t), sweep: TAU, power: 1, gain: CFG.heat.gainEnd, thermal: 1 - K.seg(p, 0.2, 0.85), cut: 1 - K.seg(p, 0, 0.85) });
      ovenFrame();
    },
  };
})();
