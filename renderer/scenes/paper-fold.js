// 3D overlay for "fold a sheet of paper 42 times": a sheet folding in half on the beat, its 0.1 mm
// edge, the 10 cm block after 10 folds, a column passing a generic skyscraper at 23 folds, then the
// Earth with the stack crossing the edge of space (30 folds) and passing the Moon (42), the strips of
// paper that 11, 12 and 13 folds need, the record strip, and back down to the flat sheet the video
// opens on, so it loops. Sizes come from topic.json data (ground stage: 1 unit = 1 m; planet stage:
// 1 unit = 1 km); framing, colours and timing live in CFG. No shadow maps: CI renders on a software GPU.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    sky: { top: [0.16, 0.36, 0.66], horizon: [0.74, 0.83, 0.92] },
    fog: { near: 1.5, far: 14 },                  // fog distances as multiples of the camera's distance
    ground: { size: 80000, px: 512, tile: 3, base: [124, 128, 134], line: [104, 108, 114], grain: 12, rough: 0.95 },
    light: { dir: [-0.45, 0.9, 0.55], power: 2.2, ambient: 1.0 },
    paper: { color: 0xf7f5ef, edge: [240, 238, 230], seam: [196, 194, 186], rough: 0.85, px: [16, 8], maxLines: 160 },
    footFolds: 3,                                 // after this many folds the block keeps its footprint
    foldTime: 0.42,                               // seconds for one animated fold
    cutLead: 0.15,                                // the cut from the sheet's edge comes this long before the fold
    column: { minPx: 12 },                         // a tall stack is drawn at least this wide on screen
    tower: { x: -260, color: 0xb9cad8, metal: 0.1, rough: 0.35, window: [40, 52, 66],
             tiers: [[0.22, 74], [0.4, 58], [0.55, 44], [0.67, 32], [0.76, 22], [0.83, 12], [1.0, 3]], rise: 0.9 },
    // ground shots: look (aim point, m), dist (m), yaw (radians to the right), pitch (radians up)
    shot: {
      sheet: { look: [0, 0, 0], dist: 1.05, yaw: 0.45, pitch: 1.0 },
      hookEnd: { look: [0, 0.004, 0], dist: 0.42, yaw: 0.85, pitch: 0.6 },
      edge: { look: [0.1485, 0.0001, 0.06], dist: 0.006, yaw: 0.25, pitch: 0.12 },
      edgeOut: { look: [0.02, 0.003, 0], dist: 0.6, yaw: 0.55, pitch: 0.7 },
      ten: { look: [0, 0.05, 0], dist: 0.42, yaw: 0.6, pitch: 0.3 },
      tower: { look: [-120, 470, 0], dist: 2700, yaw: 0.1, pitch: 0.05 },
      strips: { look: [150, 0, -1280], dist: 10000, yaw: 0.0, pitch: 1.42 },
      record: { look: [-250, 0, -410], dist: 3200, yaw: 0.0, pitch: 1.42 },
    },
    planet: {
      segments: 160, atmosphere: 1.014, sun: [-0.6, 0.5, 0.62],
      look: { nightGain: 0.5, oceanShine: 0.6, rim: 0.9, cloudOpacity: 0.8, haze: [0.025, 0.06, 0.15] },
      base: [30, 15], facing: [5, 25],             // where the stack stands (lat, lon) and the point turned to the camera
      stars: { count: 1800, seed: 6, radius: 3000000, size: 2400, brightness: 0.55 },
      // planet shots: look (aim point, km above the stack's foot), dist (km), yaw
      shot: {
        low: { look: [0, 150, 0], dist: 1300, yaw: 0.0 },
        high: { look: [0, 400, 0], dist: 3600, yaw: 0.0 },
        far: { look: [0, 250000, 0], dist: 1250000, yaw: 0.0 },
      },
      moonAngle: -0.16,                            // the Moon's direction from straight up (radians), beside the stack
      moonMinPx: 9, earthMinPx: 14,
      shell: { width: 3, dash: [16, 12], segments: 512 },
      stackMinPx: 5, head: { size: 0.03, color: [255, 236, 170] },
      moon: { size: [512, 256], seed: 9 },
    },
    strips: { gap: 400, minPx: 7, start: -0.4, color: 0xf3f1ea, factor: { x: 0.22, y: 0.45 } },
    counter: { y: 0.11 }, big: { y: 0.2 }, recordText: { x: 0.36, pill: 0.3, big: 0.4 },
    labelGap: 34, edge: 70,
    bracket: { tick: 16, width: 4, gap: 40, textGap: 20 },
    dip: 0.3,
    loopText: { y: 0.24, line: 80 },
  };
  let K, D, R, L, floor, ground, sky, skyCam, planet, camera, lights, fog, focus;
  let paper, block, flap, flapPivot, tower, strips, earth, earthMat, syncAir, stackLine, head, moon, moonGlow, earthGlow;
  const { V } = SPACE;
  const TAU = Math.PI * 2;
  const vfov = () => THREE.MathUtils.degToRad(CFG.fov);

  // ---------- sizes from the data ----------
  const tM = () => D.thicknessMm / 1000;
  const thickM = n => tM() * Math.pow(2, n);
  // Gallivan's minimum length for n folds in one direction: (pi t / 6)(2^n + 4)(2^n - 1)
  const stripM = n => (Math.PI * tM() / 6) * (Math.pow(2, n) + 4) * (Math.pow(2, n) - 1);
  // the footprint [x, z] in m after k folds: each fold halves the longer side
  function footprint(k) {
    let [a, b] = D.sheetMm.map(v => v / 1000);
    for (let i = 0; i < Math.min(k, CFG.footFolds); i++) { if (a >= b) a /= 2; else b /= 2; }
    return [a, b];
  }
  const group = n => Math.round(n).toLocaleString("en-US");
  const mm = m => `${(m * 1000).toFixed(1)} mm`;
  const cm = m => `${(m * 100).toFixed(1)} cm`;
  const metres = m => `${group(m)} m`;
  const km = k => (k < 10 ? `${k.toFixed(1)} km` : `${group(k)} km`);
  const SUP = { "-": "⁻", 0: "⁰", 1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹" };
  const power10 = v => `10${String(Math.floor(Math.log10(v))).split("").map(c => SUP[c]).join("")}`;

  // ---------- textures and builders ----------
  function canvasTexture(w, h, paint, color = true) {
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    paint(cv.getContext("2d"), w, h);
    const tex = new THREE.CanvasTexture(cv);
    if (color) tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = R.capabilities.getMaxAnisotropy();
    return tex;
  }

  // the cut side of a pile of sheets: one sheet per texture repeat, a faint seam between sheets
  function paperMaterials() {
    const P = CFG.paper, [w, h] = P.px;
    const edge = canvasTexture(w, h, (c) => {
      c.fillStyle = `rgb(${P.edge})`; c.fillRect(0, 0, w, h);
      c.fillStyle = `rgb(${P.seam})`; c.fillRect(0, 0, w, 1);
    });
    edge.wrapT = THREE.RepeatWrapping;
    const side = new THREE.MeshStandardMaterial({ map: edge, roughness: P.rough });
    const face = new THREE.MeshStandardMaterial({ color: P.color, roughness: P.rough });
    return { side, list: [side, side, face, face, side, side] };
  }

  function groundTexture() {
    const G = CFG.ground, r = K.rng(3);
    const tex = canvasTexture(G.px, G.px, (c, w, h) => {
      const img = c.createImageData(w, h);
      for (let k = 0; k < w * h; k++) {
        const n = (r() - 0.5) * G.grain, o = k * 4;
        img.data[o] = G.base[0] + n; img.data[o + 1] = G.base[1] + n; img.data[o + 2] = G.base[2] + n; img.data[o + 3] = 255;
      }
      c.putImageData(img, 0, 0);
      c.strokeStyle = `rgb(${G.line})`; c.lineWidth = 4; c.strokeRect(0, 0, w, h);
    });
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(G.size / G.tile, G.size / G.tile);
    return tex;
  }

  function skyBackdrop() {
    const S = CFG.sky, s = new THREE.Scene();
    s.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: { top: { value: V(S.top) }, horizon: { value: V(S.horizon) }, tilt: { value: 0 } },
      depthWrite: false, depthTest: false,
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 1.0, 1.0); }`,
      fragmentShader: `
        uniform vec3 top, horizon; uniform float tilt; varying vec2 vUv;
        void main() {
          float k = clamp(vUv.y + tilt, 0.0, 1.0);
          gl_FragColor = vec4(mix(horizon, top, pow(k, 0.8)), 1.0);
          #include <colorspace_fragment>
        }`,
    })));
    return s;
  }

  // a generic stepped glass tower, its tiers from CFG, scaled to the record height
  function makeTower() {
    const T = CFG.tower, H = D.buildingM, g = new THREE.Group();
    const win = canvasTexture(64, 256, (c, w, h) => {
      c.fillStyle = "#ffffff"; c.fillRect(0, 0, w, h);
      c.fillStyle = `rgb(${T.window})`; for (let y = 0; y < h; y += 16) c.fillRect(0, y, w, 5);
    });
    win.wrapS = win.wrapT = THREE.RepeatWrapping;
    let base = 0;
    for (const [top, width] of T.tiers) {
      const h = (top - base) * H, tex = win.clone(); tex.needsUpdate = true; tex.repeat.set(1, h / 20);
      const m = new THREE.Mesh(new THREE.CylinderGeometry(width / 2 * 0.86, width / 2, h, 6),
        new THREE.MeshStandardMaterial({ color: T.color, metalness: T.metal, roughness: T.rough, map: tex }));
      m.position.y = base * H + h / 2;
      g.add(m); base = top;
    }
    g.position.x = T.x;
    return g;
  }

  // the floor and the things standing on it are two scenes, drawn one after the other: nothing goes
  // below the floor, and a sheet 0.1 mm thick would otherwise lose the depth test to a floor 80 km wide
  function litScene() {
    const s = new THREE.Scene(), Li = CFG.light;
    s.fog = fog; s.background = null;
    const sun = new THREE.DirectionalLight(0xfff6e8, Li.power);
    s.add(sun, sun.target, new THREE.HemisphereLight(0xcfe2ff, 0x6a6258, Li.ambient));
    lights.push(sun);
    return s;
  }
  function makeGround() {
    fog = new THREE.Fog(new THREE.Color(...CFG.sky.horizon), 1, 10); lights = [];
    floor = litScene(); ground = litScene();
    const G = CFG.ground, plane = new THREE.Mesh(new THREE.PlaneGeometry(G.size, G.size),
      new THREE.MeshStandardMaterial({ map: groundTexture(), roughness: G.rough }));
    plane.rotation.x = -Math.PI / 2;
    floor.add(plane);
  }

  // the sheet: a static block plus a flap hinged on the fold line, both sharing the paper materials
  function makePaper() {
    const mats = paperMaterials(), box = () => new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), mats.list);
    const g = new THREE.Group();
    block = box(); flap = box(); flapPivot = new THREE.Group();
    flapPivot.add(flap); g.add(block, flapPivot);
    g.userData.side = mats.side;
    return g;
  }

  function makeStrips() {
    const mat = new THREE.MeshStandardMaterial({ color: CFG.strips.color, roughness: 0.9 });
    return D.strips.map(() => { const m = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), mat); ground.add(m); return m; });
  }

  // turn the globe so `base` points up (+y) and `facing` leans toward the camera (+z)
  function orient(mesh, base, facing) {
    const up = SPACE.surface(...base), f = SPACE.surface(...facing);
    const toward = f.addScaledVector(up, -f.dot(up)).normalize(), right = up.clone().cross(toward);
    const m = new THREE.Matrix4().set(right.x, right.y, right.z, 0, up.x, up.y, up.z, 0, toward.x, toward.y, toward.z, 0, 0, 0, 0, 1);
    mesh.quaternion.setFromRotationMatrix(m);
  }

  function makePlanet() {
    const P = CFG.planet, s = new THREE.Scene(), sunDir = V(P.sun).normalize(), r = D.earthRadiusKm;
    s.background = new THREE.Color(0x000000);
    earthMat = SPACE.earthMaterial(K, R, P.look, sunDir);
    const p = SPACE.planetWithAir(earthMat, SPACE.atmosphereMaterial(sunDir, P.atmosphere), P.atmosphere, P.segments);
    earth = p.body; syncAir = p.sync;
    earth.scale.setScalar(r); earth.position.set(0, -r, 0); orient(earth, P.base, P.facing);
    moon = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 48), SPACE.paintedPlanet(K, { ...SPACE.palettes.Moon, size: P.moon.size, seed: P.moon.seed }));
    moon.scale.setScalar(D.moonRadiusKm);
    moon.position.set(D.moonKm * Math.sin(P.moonAngle), D.moonKm * Math.cos(P.moonAngle) - r, 0);
    moonGlow = SPACE.glow([220, 220, 215], 2.2);
    earthGlow = SPACE.glow([120, 170, 255], 2.0);
    stackLine = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.0, 0.97, 0.88) }));
    head = SPACE.glow(P.head.color, 1.8);
    const sun = new THREE.DirectionalLight(0xfff4e6, 3.0); sun.position.copy(sunDir);
    s.add(earth, p.air, moon, moonGlow, earthGlow, stackLine, head, SPACE.starField(K, P.stars), sun, new THREE.AmbientLight(0x404a5a, 0.25));
    return s;
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data; L = data.labels;
    let scene;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.0001, far: 1e7 }));
    R.autoClear = false;
    makeGround();
    sky = skyBackdrop(); skyCam = new THREE.PerspectiveCamera(CFG.fov, K.W / K.H, 0.1, 10);
    paper = makePaper(); tower = makeTower();
    ground.add(paper, tower);
    strips = makeStrips();
    planet = makePlanet();
  };

  // ---------- cameras ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const S = CFG.shot, PS = CFG.planet.shot;
  function mix(a, b, p) {
    return { look: a.look.map((v, i) => K.lerp(v, b.look[i], p)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)),
             yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch ?? 0, b.pitch ?? 0, p) };
  }
  function view(p) {
    const target = V(p.look), cp = Math.cos(p.pitch);
    camera.position.copy(target).add(V([Math.sin(p.yaw) * cp, Math.sin(p.pitch), Math.cos(p.yaw) * cp]).multiplyScalar(p.dist));
    camera.up.set(0, 1, 0); camera.lookAt(target); camera.updateMatrixWorld(); focus = target;
    SPACE.clip(camera, Math.max(1e-5, Math.min(p.dist * 0.02, camera.position.y * 0.5)), p.dist * 80);
    fog.near = p.dist * CFG.fog.near; fog.far = p.dist * CFG.fog.far;
  }
  const glide = (a, b, p) => view(mix(a, b, K.ease(p)));
  const worldPerPx = d => 2 * d * Math.tan(vfov() / 2) / K.H;
  // a pull-back whose aim point moves in step with the distance, so something growing at the same
  // exponential rate stays framed
  function zoomOut(a, b, p) {
    const dist = Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)), q = (dist - a.dist) / (b.dist - a.dist);
    view({ look: a.look.map((v, i) => K.lerp(v, b.look[i], q)), dist, yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) });
  }

  // ---------- ground stage ----------
  function reset() {
    paper.visible = false; tower.visible = false;
    for (const s of strips) s.visible = false;
  }
  function setLines(n) {
    const lines = Math.min(Math.pow(2, n), CFG.paper.maxLines);
    paper.userData.side.map.repeat.set(1, lines);
  }
  // the paper n folds in (fractional n animates the fold in progress while k < footFolds, and
  // grows a folded block smoothly after that); kept at least minPx wide on screen
  function folded(n) {
    paper.visible = true;
    const k = Math.floor(n + 1e-9), p = K.ease(n - k);
    if (k < CFG.footFolds && p > 0) {
      const [a, b] = footprint(k), h = thickM(k), alongX = a >= b, half = (alongX ? a : b) / 2, w = alongX ? b : a;
      setLines(k);
      const dims = alongX ? [half, h, w] : [w, h, half];
      block.scale.set(...dims); flap.scale.set(...dims);
      flapPivot.visible = true;
      flapPivot.position.set(0, h, 0); flapPivot.rotation.set(0, 0, 0);
      const shift = (half / 2) * p;
      if (alongX) {
        block.position.set(-half / 2, h / 2, 0); flap.position.set(half / 2, -h / 2, 0); flapPivot.rotation.z = Math.PI * p;
        paper.position.set(shift, 0, 0);
      } else {
        block.position.set(0, h / 2, -half / 2); flap.position.set(0, -h / 2, half / 2); flapPivot.rotation.x = -Math.PI * p;
        paper.position.set(0, 0, shift);
      }
      paper.scale.set(1, 1, 1);
      return;
    }
    flapPivot.visible = false;
    const [a, b] = footprint(Math.round(n)), h = thickM(n);
    setLines(Math.min(Math.round(n), 30));
    block.scale.set(a, h, b); block.position.set(0, h / 2, 0); paper.position.set(0, 0, 0);
    const d = camera.position.distanceTo(V([0, h / 2, 0])), wide = Math.max(1, CFG.column.minPx * worldPerPx(d) / Math.min(a, b));
    paper.scale.set(wide, 1, wide);
  }
  // a strip of paper n folds need, laid on the ground from z = start toward -z, length len (m)
  function strip(i, len) {
    const s = strips[i], x = i * CFG.strips.gap, d = camera.position.distanceTo(V([x, 0, -len / 2]));
    const w = Math.max(D.sheetMm[1] / 1000, CFG.strips.minPx * worldPerPx(d));
    s.visible = len > 0;
    s.scale.set(w, tM(), Math.max(1e-6, len)); s.position.set(x, tM() / 2, CFG.strips.start - len / 2);
    return [V([x, 0, CFG.strips.start]), V([x, 0, CFG.strips.start - len])];
  }
  function groundFrame() {
    const look = V([0, 0, -1]).applyQuaternion(camera.quaternion);
    sky.children[0].material.uniforms.tilt.value = look.y * 0.9;
    for (const sun of lights) {
      sun.position.copy(focus).addScaledVector(V(CFG.light.dir).normalize(), 10); sun.target.position.copy(focus);
    }
    R.clear(); R.render(sky, skyCam); R.clearDepth(); R.render(floor, camera); R.clearDepth(); R.render(ground, camera);
  }

  // ---------- planet stage ----------
  const P = CFG.planet;
  // the aim point moves in step with the distance, so a deep pull-back stays on what it framed
  function planetView(a, b = a, p = 0) {
    const k = K.ease(p), dist = Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), k));
    const q = b.dist === a.dist ? k : (dist - a.dist) / (b.dist - a.dist), look = a.look.map((v, i) => K.lerp(v, b.look[i], q));
    const yaw = K.lerp(a.yaw, b.yaw, k);
    camera.position.set(look[0] + Math.sin(yaw) * dist, look[1], look[2] + Math.cos(yaw) * dist);
    camera.up.set(0, 1, 0); camera.lookAt(...look); camera.updateMatrixWorld();
    SPACE.clip(camera, dist * 0.02, dist * 40);
  }
  function stackTo(kmHigh) {
    const d = camera.position.distanceTo(V([0, kmHigh / 2, 0]));
    const w = Math.max(Math.min(...footprint(CFG.footFolds)) / 1000, P.stackMinPx * worldPerPx(d));
    stackLine.visible = kmHigh > 0; head.visible = kmHigh > 0;
    stackLine.scale.set(w, Math.max(1e-6, kmHigh), w); stackLine.position.set(0, kmHigh / 2, 0);
    head.position.set(0, kmHigh, 0); head.scale.setScalar(P.head.size * d);
  }
  // keep a small body visible from far away: a glow at least minPx across
  function beacon(glow, body, r, minPx) {
    const d = camera.position.distanceTo(body.position), px = r / worldPerPx(d);
    glow.position.copy(body.position);
    glow.visible = px < minPx;
    glow.scale.setScalar(minPx * 2.4 * worldPerPx(d));
  }
  function planetFrame(T) {
    earthMat.uniforms.cloudShift.value = T * 0.002;
    syncAir();
    beacon(moonGlow, moon, D.moonRadiusKm, P.moonMinPx);
    beacon(earthGlow, earth, D.earthRadiusKm, P.earthMinPx);
    R.clear(); R.render(planet, camera);
  }
  // a dashed circle kmUp above the surface, drawn in 2D through the projection
  function shell(kmUp, text, alpha) {
    if (alpha <= 0) return;
    const r = D.earthRadiusKm + kmUp, c = K.ctx, Sh = P.shell;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("label"); c.lineWidth = Sh.width; c.setLineDash(Sh.dash);
    c.beginPath();
    let started = false;
    for (let i = 0; i <= Sh.segments; i++) {
      const a = (i / Sh.segments) * TAU, p = V([r * Math.sin(a), r * Math.cos(a) - D.earthRadiusKm, 0]);
      if (p.clone().sub(camera.position).dot(V([0, 0, -1])) <= 0) { started = false; continue; }
      const [x, y] = project(p);
      if (started) c.lineTo(x, y); else c.moveTo(x, y);
      started = true;
    }
    c.stroke(); c.restore();
    const [, y0] = project(V([0, kmUp, 0]));
    K.text(text, CFG.edge, y0 + CFG.labelGap, { font: "label", color: "label", align: "left", alpha });
  }
  function dip(alpha) {
    if (alpha <= 0) return;
    K.ctx.save(); K.ctx.globalAlpha = Math.min(1, alpha); K.ctx.fillStyle = "#000"; K.ctx.fillRect(0, 0, K.W, K.H); K.ctx.restore();
  }

  // ---------- 2D annotations ----------
  // a vertical bracket beside screen points a (bottom) and b (top), text on its outer side
  function bracket(a, b, text, alpha, { side = 1, color = "highlight", font = "title" } = {}) {
    if (alpha <= 0) return;
    const [ax, ay] = project(a), [bx, by] = project(b), B = CFG.bracket, c = K.ctx;
    const x = (side > 0 ? Math.max(ax, bx) : Math.min(ax, bx)) + side * B.gap;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color); c.lineWidth = B.width;
    c.beginPath(); c.moveTo(x, ay); c.lineTo(x, by);
    c.moveTo(x - B.tick, ay); c.lineTo(x + B.tick, ay); c.moveTo(x - B.tick, by); c.lineTo(x + B.tick, by);
    c.stroke(); c.restore();
    const tx = x + side * B.textGap, room = side > 0 ? K.W - CFG.edge - tx : tx - CFG.edge;
    K.text(text, tx, (ay + by) / 2, { font, color, alpha, align: side > 0 ? "left" : "right",
      scale: Math.min(1, room / K.measure(text, font)) });
  }
  // a label beside a world point, kept inside the frame
  function tag(p, text, alpha, { font = "label", color = "text", dx = 0, dy = -CFG.labelGap, align = "center" } = {}) {
    if (alpha <= 0) return;
    const [x, y] = project(p);
    const half = align === "center" ? K.measure(text, font) / 2 : 0;
    const lx = K.clamp(x + dx, CFG.edge + half, K.W - CFG.edge - half);
    K.text(text, lx, y + dy, { font, color, alpha, align });
  }
  const counter = (n, alpha) => K.text(`${L.fold} ${n}`, K.W / 2, K.H * CFG.counter.y, { font: "title", color: "highlight", alpha });
  const fit = (text, font) => Math.min(1, (K.W - 2 * CFG.edge) / K.measure(text, font));

  // ---------- scenes ----------
  window.SCENES = {
    // Fold your sheet of paper 42 times and it would reach past the Moon. But nobody has ever folded one more than 12 times. Why?
    hook(t, sc, T) {
      reset();
      const t1 = at(sc, "Fold", 0.25), t2 = at(sc, "times", 1.6), t3 = at(sc, "reach", 2.6);
      const t42 = at(sc, "42", 1.3), tm = at(sc, "Moon.", 3.4), tn = at(sc, "nobody", 4.6), t12 = at(sc, "12", 6.4), tw = at(sc, "Why?", 7.6);
      const F = CFG.foldTime, f = k => K.seg(t, k, k + F);
      folded(f(t1) + f(t2) + f(t3));
      glide(S.sheet, S.hookEnd, K.seg(t, t1, sc.duration));
      groundFrame();
      const B = CFG.big, gone = 1 - K.seg(t, tn - 0.3, tn);
      K.text(`42 ${L.folds}`, K.W / 2, K.H * B.y, { font: "stat", color: "highlight", alpha: K.seg(t, t42 - 0.1, t42 + 0.2) * gone });
      K.pill(L.pastMoon, K.W / 2, K.H * B.y + 120, { font: "label", alpha: K.seg(t, tm - 0.1, tm + 0.2) * gone });
      K.text(`${L.record}: ${D.record.folds}`, K.W / 2, K.H * B.y, { font: "stat", alpha: K.seg(t, t12 - 0.1, t12 + 0.2) });
      K.text("?", K.W / 2, K.H * B.y + 190, { font: "stat", color: "highlight", alpha: K.seg(t, tw - 0.1, tw + 0.2) });
    },

    // A sheet is about 0.1 millimeters thick, and every fold doubles it.
    sheet(t, sc, T) {
      reset();
      const tv = at(sc, "0.1", 1.0), tf = at(sc, "fold", 2.8), td = at(sc, "doubles", 3.4);
      view(t < tf - CFG.cutLead ? S.edge : S.edgeOut);          // a cut: a pull-back would fill the frame with the sheet
      const F = CFG.foldTime;
      folded(K.seg(t, tf, tf + F) + K.seg(t, td, td + F) + K.seg(t, td + F + 0.15, td + 2 * F + 0.15));
      groundFrame();
      const [a] = footprint(0), edge = V([a / 2, thickM(0), CFG.shot.edge.look[2]]), [ex, ey] = project(edge);
      const av = K.seg(t, tv - 0.15, tv + 0.15) * (1 - K.seg(t, tf - CFG.cutLead - 0.2, tf - CFG.cutLead));
      K.leader(ex, ey, ex, ey - 260, av);
      K.text(mm(thickM(0)), ex, ey - 260 - CFG.labelGap, { font: "stat", color: "highlight", alpha: av });
      const done = [tf + F, td + F, td + 2 * F + 0.15].filter(e => t >= e).length;
      K.text(L.double, K.W / 2, K.H * CFG.big.y, { font: "stat", color: "highlight", alpha: K.seg(t, tf, tf + 0.2) });
      K.pill(mm(thickM(done)), K.W / 2, K.H * CFG.big.y + 120, { font: "label", alpha: K.seg(t, tf + F, tf + F + 0.2) });
    },

    // 10 folds: about 10 centimeters.
    ten(t, sc, T) {
      reset();
      const t10 = at(sc, "10", 0.0), tc = at(sc, "centimeters.", 1.4), n0 = CFG.footFolds, n1 = D.folds.ten;
      const grow = K.ease(K.seg(t, t10, tc));
      const n = K.lerp(n0, n1, grow);
      view(S.ten);
      folded(n);
      groundFrame();
      counter(Math.floor(n + 1e-6), 1);
      const [a] = footprint(n0);
      bracket(V([a / 2, 0, 0]), V([a / 2, thickM(n), 0]), cm(thickM(n1)), K.seg(t, tc - 0.15, tc + 0.15));
    },

    // 23 folds: 839 meters, taller than any skyscraper.
    tower(t, sc, T) {
      reset();
      const t23 = at(sc, "23", 0.0), tv = at(sc, "839", 0.9), ts = at(sc, "skyscraper.", 2.6);
      const grow = K.ease(K.seg(t, t23, tv + 0.4)), n = K.lerp(D.folds.ten, D.folds.tower, grow);
      zoomOut(S.ten, S.tower, grow);
      folded(n);
      const rise = K.easeOut(K.seg(t, tv, tv + CFG.tower.rise));
      tower.visible = rise > 0; tower.scale.set(1, Math.max(1e-3, rise), 1);
      groundFrame();
      counter(Math.floor(n + 1e-6), 1);
      bracket(V([0, 0, 0]), V([0, thickM(n), 0]), metres(thickM(D.folds.tower)), K.seg(t, tv - 0.15, tv + 0.15) * K.seg(grow, 0.97, 1));
      tag(V([CFG.tower.x, D.buildingM * rise, 0]), L.tower, K.seg(t, ts - 0.4, ts - 0.1), { dy: -CFG.labelGap - 60 });
      tag(V([CFG.tower.x, D.buildingM * rise, 0]), metres(D.buildingM), K.seg(t, ts - 0.4, ts - 0.1), { font: "title", color: "label" });
    },

    // 30 folds: past the edge of space.
    space(t, sc, T) {
      const t30 = at(sc, "30", 0.0), te = at(sc, "edge", 1.2), n = K.lerp(D.folds.tower, D.folds.space, K.ease(K.seg(t, t30, te + 0.5)));
      const kmHigh = thickM(n) / 1000;
      planetView(PS.low, PS.high, K.seg(t, t30, sc.duration));
      stackTo(kmHigh);
      planetFrame(T);
      shell(D.spaceKm, `${L.space} · ${D.spaceKm} km`, K.seg(t, te - 0.5, te - 0.2));
      counter(Math.floor(n + 1e-6), 1);
      const [hx, hy] = project(V([0, kmHigh, 0]));
      K.text(km(thickM(D.folds.space) / 1000), hx, hy - 70, { font: "title", color: "highlight", alpha: K.seg(t, te + 0.3, te + 0.6) });
      dip(1 - K.seg(t, 0, CFG.dip));
    },

    // 42 folds: 440,000 kilometers, beyond the Moon.
    moon(t, sc, T) {
      const t42 = at(sc, "42", 0.0), tk = at(sc, "440,000", 1.0), tm = at(sc, "Moon.", 3.2);
      const grow = K.ease(K.seg(t, t42, tk + 0.6)), n = K.lerp(D.folds.space, D.folds.moon, grow);
      planetView(PS.high, PS.far, K.seg(t, 0, tk + 0.6));
      stackTo(thickM(n) / 1000);
      planetFrame(T);
      counter(Math.floor(n + 1e-6), 1);
      const top = thickM(D.folds.moon) / 1000, [hx, hy] = project(V([0, thickM(n) / 1000, 0]));
      K.text(km(top), hx, hy - 60, { font: "title", color: "highlight", alpha: K.seg(t, tk - 0.15, tk + 0.15) * K.seg(grow, 0.97, 1) });
      tag(moon.position, L.moon, K.seg(t, tm - 0.6, tm - 0.3), { dy: -100 });
      tag(moon.position, `${group(D.moonKm)} km`, K.seg(t, tm - 0.6, tm - 0.3), { dy: -50, font: "small", color: "label" });
    },

    // The catch: each fold needs 4 times the paper.
    catch(t, sc, T) {
      reset();
      const tc = at(sc, "catch:", 0.0), te = at(sc, "each", 0.8), t4 = at(sc, "4", 1.6), tp = at(sc, "paper.", 2.4);
      view(S.strips);
      const starts = [te - 0.2, t4 - 0.2, tp - 0.2];
      D.strips.forEach((n, i) => {
        const len = stripM(n) * K.easeOut(K.seg(t, starts[i], starts[i] + 0.6)), [, end] = strip(i, len);
        const lab = `${n} ${L.folds} · ${stripM(n) < 1000 ? metres(stripM(n)) : km(stripM(n) / 1000)}`;
        tag(end, lab, K.seg(t, starts[i] + 0.5, starts[i] + 0.7), { dy: -40 });
      });
      groundFrame();
      const Fx = CFG.strips.factor;
      K.text(`×${D.lengthFactor}`, K.W * Fx.x, K.H * Fx.y, { font: "stat", color: "highlight", alpha: K.seg(t, t4 - 0.1, t4 + 0.2) });
      K.pill(L.needs, K.W * Fx.x, K.H * Fx.y + 110, { font: "label", alpha: K.seg(t, tc, tc + 0.3) });
      dip(1 - K.seg(t, 0, CFG.dip));
    },

    // In 2002, a student used a 1.2 kilometer strip, and stopped at 12.
    record(t, sc, T) {
      reset();
      const Rt = CFG.recordText, ty = at(sc, "2002,", 0.1), tl = at(sc, "1.2", 2.0), t12 = at(sc, "at 12.", 4.6), Rc = D.record;
      glide(S.strips, S.record, K.seg(t, 0, tl));
      const [a, b] = strip(0, Rc.stripM * K.easeOut(K.seg(t, ty, tl + 0.5)));
      groundFrame();
      K.pill(`${Rc.name}, ${Rc.year}`, K.W * Rt.x, K.H * Rt.pill, { font: "label", alpha: K.seg(t, ty - 0.1, ty + 0.2) });
      bracket(a, b, km(Rc.stripM / 1000), K.seg(t, tl + 0.4, tl + 0.6), { side: 1 });
      K.text(`${Rc.folds} ${L.folds}`, K.W * Rt.x, K.H * Rt.big, { font: "stat", color: "highlight", alpha: K.seg(t, t12 - 0.1, t12 + 0.2) });
    },

    // No sheet is long enough. But on paper, all you have to do is
    loop(t, sc, T) {
      reset();
      const tn = at(sc, "No", 0.0), tb = at(sc, "But", 1.8), tp = at(sc, "paper,", 2.4);
      const down = K.seg(t, tb - 0.2, sc.duration - 0.15);
      glide(S.record, S.sheet, down);
      if (down < 0.6) strip(0, D.record.stripM);
      if (down > 0.5) folded(0);
      groundFrame();
      const Lt = CFG.loopText, a = K.seg(t, tn - 0.1, tn + 0.2) * (1 - K.seg(t, tp - 0.2, tp + 0.2));
      const line1 = `42 ${L.folds} ${L.length}`, line2 = `${power10(stripM(D.folds.moon) / 1000)} km`;
      K.text(line1, K.W / 2, K.H * Lt.y, { font: "title", alpha: a, scale: fit(line1, "title") });
      K.text(line2, K.W / 2, K.H * Lt.y + Lt.line + 40, { font: "stat", color: "highlight", alpha: a });
    },
  };
})();
