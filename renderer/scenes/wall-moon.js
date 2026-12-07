// 3D overlay for "can you see the Great Wall from the Moon?": Earth rising over the Moon's limb,
// Earth and Moon to true scale, then Earth as a normal eye resolves it from the Moon (one dot per
// minute of arc, so a dot's size on screen follows the camera's field of view), a zoom into one
// dot over northern China with the wall's line, the space station's orbit 400 km up, and a stretch
// of wall on a ridge inside one dot as seen from that orbit, which vanishes once the view is
// broken into dots. Ends back on the opening pose, so the video loops. Distances, sizes, years and
// labels come from topic.json data; camera poses, look and timing live in CFG.
"use strict";
(() => {
  const CFG = {
    exposure: 1.0,
    earth: { segments: 160, atmosphere: 1.025 },
    look: { nightGain: 0.5, oceanShine: 0.55, rim: 0.8, cloudOpacity: 0.35, haze: [0.01, 0.025, 0.06] },
    // the painted Moon: palette noise plus craters (radii in map pixels, a few big, many small)
    moonMap: { size: [2048, 1024], bump: 0.002, craters: { count: 5000, seed: 23, minR: 1, maxR: 12, skew: 3,
               floor: "rgba(20,20,24,0.10)", rim: "rgba(235,235,230,0.05)", rimWidth: 0.3 } },
    stars: { count: 1800, seed: 19, radius: 300, size: 0.9, brightness: 0.55 },
    clip: { near: 0.0005, far: 700 },
    moonTurn: 0.6,                                // which side of the painted Moon faces the camera
    // the Moon's direction from Earth, as an offset (degrees) from the focus point in China, and the
    // sun's direction in that frame: [towards the Moon, up, sideways]
    moonFrom: { dLat: -16, dLon: 4 },
    sun: [1.0, 0.45, 0.75],
    // camera poses in the Moon frame [towards the Moon, up, sideways] (Earth radii) or the focus frame
    // [out of the ground, north, east]; `at` is the origin the eye offset starts from, the target is
    // measured from Earth's centre (or the focus point with `on: "focus"`); fov in degrees
    pose: {
      hookA: { frame: "moon", at: "moon", eye: [2.3, 0.4, -0.06], target: [0, -1.35, 0], up: [0, 1, 0], fov: 8.5 },
      hookB: { frame: "moon", at: "moon", eye: [2.0, 0.36, 0.06], target: [0, -1.2, 0], up: [0, 1, 0], fov: 7.5 },
      side: { frame: "moon", at: "mid", eye: [0, 0, 250], on: "mid", target: [-7, 0, 0], up: [1, 0, 0], fov: 30 },
      sideEarth: { frame: "moon", at: "mid", eye: [0, 0, 250], target: [0, 0, 0], up: [1, 0, 0], fov: 30 },
      eye: { frame: "moon", at: "moonNear", eye: [0, 0, 0], target: [0, -0.3, 0], up: [0, 1, 0], fov: 4.2 },
      dot: { frame: "moon", at: "moonNear", eye: [0, 0, 0], on: "focus", target: [0, 0, 0], up: [0, 1, 0], fov: 0.3 },
      orbit: { frame: "focus", at: "earth", eye: [1.7, -1.05, -0.35], on: "focus", target: [0, 0.12, 0], up: [1, 0, 0], fov: 32 },
      proof: { frame: "moon", at: "moon", eye: [2.5, 0.38, 0.1], target: [0, -1.5, -0.25], up: [0, 1, 0], fov: 8.5 },
    },
    fly: 1.4,                                     // seconds a camera move between poses takes
    reaim: 0.45,                                  // seconds the side view takes to centre Earth before flying in
    mosaic: { from: 1, grid: 0.18, outline: 4, settle: 1.6 },   // pixels per dot at the start; grid line alpha
    orbitRing: { width: 3, samples: 240, dash: [14, 10] },
    marker: { dot: 9, ring: 24 },
    wallLine: { width: 3 },
    // the ground: a ridge (m) with a stretch of wall along its crest, seen from the station's height
    ground: {
      size: 1600, segments: 180,
      ridge: { height: 110, width: 150, bends: [[110, 520], [40, 190]], noise: { scale: 0.012, amp: 14 } },
      // sRGB colours: dry earth, olive scrub, pale earth
      colors: [[0.55, 0.47, 0.35], [0.40, 0.43, 0.28], [0.64, 0.57, 0.45]],
      sky: [0.70, 0.76, 0.84], fog: { near: 1.3, far: 3.2 },     // fog distances as multiples of the camera's distance
      light: { sun: [0.75, 0.5, 0.3], power: 2.4, sky: 0xdfe8ff, soil: 0x5a4c3a, ambient: 0.6 },
      line: 1.6, hiLine: 4, hiFill: 0.22, lineColor: [1.0, 1.0, 1.0], gridAlpha: 0.45, hiColor: [1.0, 0.85, 0.3],
    },
    wall: {
      height: 7.5, sink: 5, step: 4, color: [0.6, 0.55, 0.46], hot: [1.0, 0.8, 0.25],     // sRGB
      tower: { every: 150, size: [11, 13, 11] },
    },
    groundPose: {
      oblique: { eye: [-200, 560, 470], target: [-20, 0, -30], up: [0, 1, 0], fov: 34 },
      top: { eye: [0, 950, 0], target: [0, 0, 0], up: [0, 0, -1], fov: 34 },
    },
    wallLabelDx: 10,                              // the wall's label points this far (m) before the dot
    hookFade: 0.25,                               // seconds the hook's labels take to leave before the cut
    countPast: 0.15,                              // the year count lands this long after "1968" starts
    dip: 0.18,                                    // seconds of the dip to black either side of a cut
    pop: 0.3,
    stat: { y: 230, kickerGap: 100 },
    kicker: { y: 200 },
    eyeLabel: { y: 1335, noteGap: 50 },
    pillGap: 120,
    wallAsk: { gap: 120, dx: 250 },             // the "Great Wall?" pill, up and to the right of China
    swatch: { r: 16, gap: 22, spread: 300, y: 980, fills: ["#f4f4f2", "#4a86d8", "#e2c27a"] },
    nothingY: 1090,
    strike: 5,
  };
  let K, D, R, space, camera, earthMat, syncAir, moon, sunLight, F;
  let ground, gcam, terrainMat, wall, wallMat, crestPath;
  const { V } = SPACE;
  const deg = THREE.MathUtils.degToRad;
  const small = document.createElement("canvas"), sctx = small.getContext("2d");

  // ---------- sizes from the data (Earth radius = 1 world unit in space) ----------
  const moonDist = () => D.moonDistanceKm / D.earthRadiusKm;
  const moonR = () => D.moonRadiusKm / D.earthRadiusKm;
  const arcminRad = () => deg(D.eyeArcmin / 60);
  const dotKm = () => (D.moonDistanceKm - D.moonRadiusKm) * Math.tan(arcminRad());
  const dotsAcross = () => (2 * Math.asin(D.earthRadiusKm / (D.moonDistanceKm - D.moonRadiusKm))) / arcminRad();
  const stationDotM = () => D.issAltitudeKm * 1000 * Math.tan(arcminRad());
  const roundTo = (v, step) => Math.round(v / step) * step;
  const group = n => Math.round(n).toLocaleString("en-US");

  // a point on the unit globe for a latitude and longitude, matching the equirectangular map
  function surface(lat, lon) {
    const la = deg(lat), phi = deg(lon + 180);
    return V([-Math.cos(phi) * Math.cos(la), Math.sin(la), Math.sin(phi) * Math.cos(la)]);
  }

  // the two frames poses are written in: towards the Moon / up / sideways, and out of the ground at
  // the focus point / north / east
  function frames() {
    const f = surface(D.focus.lat + CFG.moonFrom.dLat, D.focus.lon + CFG.moonFrom.dLon);
    const u = V([0, 1, 0]).sub(f.clone().multiplyScalar(f.y)).normalize(), e = f.clone().cross(u);
    const n = surface(D.focus.lat, D.focus.lon);
    const north = V([0, 1, 0]).sub(n.clone().multiplyScalar(n.y)).normalize(), east = north.clone().cross(n);
    return { moon: [f, u, e], focus: [n, north, east] };
  }
  const inFrame = (axes, [a, b, c]) => axes[0].clone().multiplyScalar(a).add(axes[1].clone().multiplyScalar(b)).add(axes[2].clone().multiplyScalar(c));
  const moonPos = () => F.moon[0].clone().multiplyScalar(moonDist());
  const origins = {
    earth: () => V([0, 0, 0]),
    moon: moonPos,
    moonNear: () => F.moon[0].clone().multiplyScalar(moonDist() - moonR() * 1.001),
    mid: () => moonPos().multiplyScalar(0.5),
    focus: () => F.focus[0].clone(),
  };

  // a pose from CFG resolved to world vectors
  function resolve(p) {
    const axes = F[p.frame];
    return {
      eye: origins[p.at]().add(inFrame(axes, p.eye)),
      target: origins[p.on || "earth"]().add(inFrame(axes, p.target)),
      up: inFrame(axes, p.up).normalize(), fov: p.fov,
    };
  }
  // blend two poses: the aim point slides, the distance and the field of view change on a log
  // scale so a move from the Moon down to orbit reads as one smooth fall
  function blend(a, b, p) {
    if (p <= 0) return a;
    if (p >= 1) return b;
    const target = a.target.clone().lerp(b.target, p);
    const da = a.eye.clone().sub(a.target), db = b.eye.clone().sub(b.target);
    const dist = Math.exp(K.lerp(Math.log(da.length()), Math.log(db.length()), p));
    const dir = da.normalize().lerp(db.normalize(), p).normalize();
    return { eye: target.clone().add(dir.multiplyScalar(dist)), target, up: a.up.clone().lerp(b.up, p).normalize(),
             fov: Math.exp(K.lerp(Math.log(a.fov), Math.log(b.fov), p)) };
  }
  function aim(cam, p) {
    cam.position.copy(p.eye); cam.up.copy(p.up); cam.fov = p.fov;
    cam.lookAt(p.target); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
  }
  const P = name => resolve(CFG.pose[name]);
  // move between two named poses over CFG.fly seconds from `start`
  const move = (a, b, t, start = 0) => blend(P(a), P(b), K.ease(K.seg(t, start, start + CFG.fly)));

  // ---------- setup ----------
  // craters painted over the map: a dark floor and a bright rim, widened towards the poles so they
  // stay round on the sphere
  function craters(cv) {
    const C = CFG.moonMap.craters, c = cv.getContext("2d"), r = K.rng(C.seed);
    for (let i = 0; i < C.count; i++) {
      const x = r() * cv.width, y = (0.08 + 0.84 * r()) * cv.height, lat = (0.5 - y / cv.height) * Math.PI;
      const rad = C.minR + (C.maxR - C.minR) * Math.pow(r(), C.skew), sx = 1 / Math.cos(lat);
      c.save(); c.translate(x, y); c.scale(sx, 1);
      const g = c.createRadialGradient(0, 0, 0, 0, 0, rad);
      g.addColorStop(0, C.floor); g.addColorStop(1, "rgba(0,0,0,0)");
      c.fillStyle = g; c.beginPath(); c.arc(0, 0, rad, 0, Math.PI * 2); c.fill();
      c.strokeStyle = C.rim; c.lineWidth = Math.max(1, rad * C.rimWidth); c.beginPath(); c.arc(0, 0, rad, 0, Math.PI * 2); c.stroke();
      c.restore();
    }
  }

  function moonMaterial() {
    const m = SPACE.paintedPlanet(K, { size: CFG.moonMap.size, seed: 5, roughness: 1, ...SPACE.palettes.Moon });
    craters(m.map.image); m.map.needsUpdate = true;
    m.bumpMap = m.map; m.bumpScale = CFG.moonMap.bump;
    return m;
  }

  function buildSpace() {
    ({ R, scene: space, camera } = SPACE.world(K, { fov: 30, exposure: CFG.exposure, near: CFG.clip.near, far: CFG.clip.far }));
    const sunDir = inFrame(F.moon, CFG.sun).normalize();
    earthMat = SPACE.earthMaterial(K, R, CFG.look, sunDir);
    const p = SPACE.planetWithAir(earthMat, SPACE.atmosphereMaterial(sunDir, CFG.earth.atmosphere), CFG.earth.atmosphere, CFG.earth.segments);
    syncAir = p.sync;
    moon = new THREE.Mesh(new THREE.SphereGeometry(1, 128, 128), moonMaterial());
    moon.scale.setScalar(moonR()); moon.position.copy(moonPos());
    sunLight = new THREE.DirectionalLight(0xfff6ea, 3.2); sunLight.position.copy(sunDir);
    space.add(p.body, p.air, moon, sunLight, new THREE.AmbientLight(0x404858, 0.08), SPACE.starField(K, CFG.stars));
  }

  // the ridge: its crest wanders sideways (z) as it runs along x; height falls off across it
  const G = () => CFG.ground;
  const crestZ = x => G().ridge.bends.reduce((z, [amp, len], i) => z + amp * Math.sin(x / len + i * 1.3), 0);
  function heightAt(x, z) {
    const r = G().ridge, n = r.noise, across = (z - crestZ(x)) / r.width;
    return r.height * Math.exp(-across * across) + n.amp * (K.vnoise(x * n.scale, z * n.scale, 0.5) - 0.5);
  }

  function terrainMaterial() {
    const g = G(), L = g.light.sun;
    return new THREE.ShaderMaterial({
      uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {
        sunDir: { value: V(L).normalize() }, cell: { value: 100 }, grid: { value: 0 }, hi: { value: 0 },
        hiCell: { value: new THREE.Vector2() }, lineM: { value: g.line }, hiLineM: { value: g.hiLine }, hiFill: { value: g.hiFill },
        lineColor: { value: V(g.lineColor) },
        hiColor: { value: V(g.hiColor) },
      }]),
      vertexColors: true, fog: true,
      vertexShader: `
        varying vec3 vPos; varying vec3 vN; varying vec3 vCol;
        #include <fog_pars_vertex>
        void main() {
          vPos = (modelMatrix * vec4(position, 1.0)).xyz; vN = normalize(mat3(modelMatrix) * normal); vCol = color;
          vec4 mvPosition = viewMatrix * vec4(vPos, 1.0);
          gl_Position = projectionMatrix * mvPosition;
          #include <fog_vertex>
        }`,
      fragmentShader: `
        uniform vec3 sunDir, lineColor, hiColor; uniform float cell, grid, hi, lineM, hiLineM, hiFill; uniform vec2 hiCell;
        varying vec3 vPos; varying vec3 vN; varying vec3 vCol;
        #include <fog_pars_fragment>
        void main() {
          vec3 col = vCol * (0.45 + 0.75 * max(dot(normalize(vN), sunDir), 0.0));
          vec2 g = vPos.xz / cell, f = fract(g);
          vec2 d = min(f, 1.0 - f) * cell;
          float edge = min(d.x, d.y);
          float line = 1.0 - smoothstep(lineM * 0.5, lineM * 0.5 + 0.6, edge);
          float hiEdge = 1.0 - smoothstep(hiLineM, hiLineM + 0.6, edge);
          float inCell = step(length(floor(g) - hiCell), 0.1);
          col = mix(col, lineColor, line * grid * (1.0 - inCell * hi));
          col = mix(col, hiColor, inCell * hi * (hiEdge + hiFill * (1.0 - hiEdge)));
          gl_FragColor = vec4(col, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
          #include <fog_fragment>
        }`,
    });
  }

  function terrain() {
    const g = G(), geo = new THREE.PlaneGeometry(g.size, g.size, g.segments, g.segments);
    geo.rotateX(-Math.PI / 2);
    const pos = geo.attributes.position, cols = new Float32Array(pos.count * 3), C = g.colors;
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), z = pos.getZ(i);
      pos.setY(i, heightAt(x, z));
      const a = K.vnoise(x * 0.02, z * 0.02, 3.1), b = K.vnoise(x * 0.07, z * 0.07, 7.7);
      const col = new THREE.Color().setRGB(...[0, 1, 2].map(c => K.lerp(K.lerp(C[0][c], C[1][c], a), C[2][c], b * 0.5)), THREE.SRGBColorSpace);
      cols.set([col.r, col.g, col.b], i * 3);
    }
    geo.setAttribute("color", new THREE.BufferAttribute(cols, 3));
    geo.computeVertexNormals();
    terrainMat = terrainMaterial();
    return new THREE.Mesh(geo, terrainMat);
  }

  // the wall along the crest: body segments and towers at intervals
  function wallMesh() {
    const W = CFG.wall, width = D.wallWidthM, half = G().size / 2 - W.step;
    crestPath = [];
    for (let x = -half; x <= half; x += W.step) { const z = crestZ(x); crestPath.push(V([x, heightAt(x, z), z])); }
    const segs = crestPath.length - 1, towers = [];
    let run = 0;
    for (let i = 0; i < segs; i++) {
      const len = crestPath[i].distanceTo(crestPath[i + 1]);
      if (Math.floor((run + len) / W.tower.every) > Math.floor(run / W.tower.every)) towers.push(i);
      run += len;
    }
    wallMat = new THREE.MeshLambertMaterial({ color: new THREE.Color().setRGB(...W.color, THREE.SRGBColorSpace) });
    const box = new THREE.BoxGeometry(1, 1, 1), mesh = new THREE.Group();
    const body = new THREE.InstancedMesh(box, wallMat, segs), tw = new THREE.InstancedMesh(box, wallMat, towers.length);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), X = V([1, 0, 0]);
    const orient = (a, b) => q.setFromUnitVectors(X, b.clone().sub(a).normalize());
    for (let i = 0; i < segs; i++) {
      const a = crestPath[i], b = crestPath[i + 1], len = a.distanceTo(b) + 0.4;
      const mid = a.clone().lerp(b, 0.5).add(V([0, (W.height - W.sink) / 2, 0]));
      body.setMatrixAt(i, m.compose(mid, orient(a, b), V([len, W.height + W.sink, width])));
    }
    towers.forEach((i, k) => {
      const a = crestPath[i], b = crestPath[i + 1], T = W.tower.size;
      tw.setMatrixAt(k, m.compose(a.clone().add(V([0, (T[1] - W.sink) / 2, 0])), orient(a, b), V([T[0], T[1] + W.sink, T[2]])));
    });
    mesh.add(body, tw);
    return mesh;
  }

  function buildGround() {
    const g = G();
    ground = new THREE.Scene();
    const sky = new THREE.Color().setRGB(...g.sky, THREE.SRGBColorSpace);
    ground.background = sky;
    ground.fog = new THREE.Fog(sky, 1, 2);
    gcam = new THREE.PerspectiveCamera(34, K.W / K.H, 1, 5000);
    const L = g.light, sun = new THREE.DirectionalLight(0xfff4e0, L.power);
    sun.position.set(...L.sun);
    wall = wallMesh();
    ground.add(terrain(), wall, sun, new THREE.HemisphereLight(L.sky, L.soil, L.ambient));
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    F = frames();
    buildSpace();
    buildGround();
  };

  // ---------- drawing helpers ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const pop = (t, tw) => K.seg(t, tw - 0.1, tw - 0.1 + CFG.pop);
  const toScreen = (cam, v) => SPACE.project(K, cam, v);

  function spaceFrame(pose) {
    aim(camera, pose);
    syncAir();                                    // clouds stay put, so the last frame meets the first
    moon.rotation.y = CFG.moonTurn;
    R.render(space, camera);
  }

  function groundFrame(pose, { grid = 0, hi = 0, hot = 0 } = {}) {
    aim(gcam, pose);
    const u = terrainMat.uniforms;
    u.cell.value = stationDotM(); u.grid.value = grid * G().gridAlpha; u.hi.value = hi;
    u.hiCell.value.copy(dotCell().index);
    wallMat.color.setRGB(...CFG.wall.color.map((v, i) => K.lerp(v, CFG.wall.hot[i], hot)), THREE.SRGBColorSpace);
    const dist = pose.eye.distanceTo(pose.target), fog = G().fog;
    ground.fog.near = dist * fog.near; ground.fog.far = dist * fog.far;
    R.render(ground, gcam);
  }
  // the dot the wall crosses in the middle of the ridge: its grid index, centre and corners (m)
  function dotCell() {
    const cell = stationDotM(), c = crestPath[Math.floor(crestPath.length / 2)];
    const index = new THREE.Vector2(Math.floor(c.x / cell), Math.floor(c.z / cell));
    const x0 = index.x * cell, z0 = index.y * cell, cx = x0 + cell / 2, cz = z0 + cell / 2;
    return { cell, index, x0, z0, center: V([cx, heightAt(cx, cz), cz]) };
  }
  // ground poses are offsets from the centre of that dot
  const groundPose = name => {
    const p = CFG.groundPose[name], o = dotCell().center;
    return { eye: o.clone().add(V(p.eye)), target: o.clone().add(V(p.target)), up: V(p.up), fov: p.fov };
  };
  // where the wall enters the dot (its label points there)
  const wallEntry = () => {
    const x = dotCell().x0 - CFG.wallLabelDx;
    return crestPath.reduce((best, p) => (Math.abs(p.x - x) < Math.abs(best.x - x) ? p : best));
  };

  // the screen broken into square dots of `cell` pixels, one dot centred on (ax, ay); clipped to
  // a circle when given one (the Earth's disc)
  function mosaic(cell, ax, ay, alpha = 1, circle = null) {
    if (cell < 1.5 || alpha <= 0) return;
    const c = K.ctx, ox = ax - cell / 2 - Math.ceil((ax - cell / 2) / cell) * cell, oy = ay - cell / 2 - Math.ceil((ay - cell / 2) / cell) * cell;
    const cols = Math.ceil((K.W - ox) / cell), rows = Math.ceil((K.H - oy) / cell);
    small.width = cols; small.height = rows;
    sctx.imageSmoothingQuality = "high";
    sctx.drawImage(K.glCanvas, ox, oy, cols * cell, rows * cell, 0, 0, cols, rows);
    c.save(); c.globalAlpha = alpha;
    if (circle) { c.beginPath(); c.arc(circle[0], circle[1], circle[2], 0, Math.PI * 2); c.clip(); }
    c.imageSmoothingEnabled = false;
    c.drawImage(small, 0, 0, cols, rows, ox, oy, cols * cell, rows * cell);
    if (cell > 6) {
      c.strokeStyle = `rgba(0,0,0,${CFG.mosaic.grid})`; c.lineWidth = 1; c.beginPath();
      for (let x = ox; x < K.W; x += cell) { c.moveTo(x, 0); c.lineTo(x, K.H); }
      for (let y = oy; y < K.H; y += cell) { c.moveTo(0, y); c.lineTo(K.W, y); }
      c.stroke();
    }
    c.restore();
  }
  // pixels per dot for a camera on the Moon: one minute of arc in the current field of view
  const dotPx = cam => (K.H * (D.eyeArcmin / 60)) / cam.fov;
  const earthDisc = cam => [...toScreen(cam, V([0, 0, 0])), SPACE.screenRadius(K, cam, V([0, 0, 0]), 1)];

  function stat(value, kicker, alpha) {
    const S = CFG.stat;
    K.text(value, K.W / 2, S.y, { font: "stat", color: "highlight", alpha });
    if (kicker) K.text(kicker, K.W / 2, S.y + S.kickerGap, { font: "kicker", alpha });
  }
  const kicker = (str, alpha, y = CFG.kicker.y) => K.text(str, K.W / 2, y, { font: "kicker", color: "label", alpha });

  // a pill above a point with a leader down to it
  function callout(str, [x, y], alpha, { color = "text", gap = CFG.pillGap, dx = 0, scale = 1 } = {}) {
    if (alpha <= 0) return;
    K.leader(x, y, x + dx, y - gap + Math.sign(gap) * 31, alpha);
    K.pill(str, x + dx, y - gap, { alpha, color, font: "label", scale: (0.85 + 0.15 * K.easeBack(alpha)) * scale });
    return [x + dx, y - gap];
  }

  function strike([x, y], str, alpha) {
    if (alpha <= 0) return;
    const w = K.measure(str, "label") / 2 + 30, c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = CFG.strike; c.lineCap = "round";
    c.beginPath(); c.moveTo(x - w * alpha, y); c.lineTo(x + w * alpha, y); c.stroke(); c.restore();
  }

  function dip(t, cut) {
    const a = 1 - Math.min(1, Math.abs(t - cut) / CFG.dip);
    if (a <= 0) return;
    const c = K.ctx;
    c.save(); c.globalAlpha = a; c.fillStyle = "#000"; c.fillRect(0, 0, K.W, K.H); c.restore();
  }

  // the wall's line on the globe, as a polyline on screen
  function wallLine(cam, alpha) {
    if (alpha <= 0) return;
    const pts = D.wallPath.map(([la, lo]) => toScreen(cam, surface(la, lo))), c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = CFG.wallLine.width;
    c.lineJoin = "round"; c.beginPath(); pts.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.stroke(); c.restore();
  }

  // the station's orbit: a ring 400 km up through the focus point, hidden where Earth is in front
  function orbit(cam, alpha) {
    if (alpha <= 0) return;
    const O = CFG.orbitRing, r = 1 + D.issAltitudeKm / D.earthRadiusKm, [n, , east] = F.focus, c = K.ctx;
    const hidden = p => {
      const d = p.clone().sub(cam.position), L = d.length(); d.normalize();
      const b = cam.position.dot(d), disc = b * b - (cam.position.lengthSq() - 1);
      return disc > 0 && -b - Math.sqrt(disc) > 0 && -b - Math.sqrt(disc) < L;
    };
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("accent"); c.lineWidth = O.width; c.setLineDash(O.dash);
    c.beginPath();
    let pen = false;
    for (let i = 0; i <= O.samples; i++) {
      const a = (i / O.samples) * Math.PI * 2, p = n.clone().multiplyScalar(Math.cos(a) * r).add(east.clone().multiplyScalar(Math.sin(a) * r));
      if (hidden(p)) { pen = false; continue; }
      const [x, y] = toScreen(cam, p);
      if (pen) c.lineTo(x, y); else c.moveTo(x, y);
      pen = true;
    }
    c.stroke(); c.restore();
    return toScreen(cam, n.clone().multiplyScalar(r));
  }

  function marker([x, y], alpha) {
    if (alpha <= 0) return;
    const M = CFG.marker, c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.fillStyle = K.color("highlight"); c.strokeStyle = K.color("highlight"); c.lineWidth = 3;
    c.beginPath(); c.arc(x, y, M.dot, 0, Math.PI * 2); c.fill();
    c.beginPath(); c.arc(x, y, M.ring, 0, Math.PI * 2); c.stroke(); c.restore();
  }

  function square([x, y], size, alpha) {
    if (alpha <= 0) return;
    const c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = CFG.mosaic.outline;
    c.strokeRect(x - size / 2, y - size / 2, size, size); c.restore();
  }

  const focusPoint = () => surface(D.focus.lat, D.focus.lon);
  const L = () => D.labels;
  // the year of the claim, counting up to the first crew at the Moon as the line reaches it
  const yearsStat = (t, sc, alpha) => {
    const Y = D.years, tc = at(sc, "1754,", sc.duration * 0.6), tk = at(sc, "check", sc.duration * 0.8);
    const tv = at(sc, "1968.", sc.duration * 0.9) + CFG.countPast;
    const y = Math.round(K.lerp(Y.claim, Y.visit, K.ease(K.seg(t, tk, tv))));
    stat(String(y), t < tk ? L().claimKicker : L().visitKicker, pop(t, tc) * alpha);
  };

  // ---------- scenes ----------
  window.SCENES = {
    // From the Moon, you can see the Great Wall of China. People said so in 1754, but nobody could
    // check before 1968.
    hook(t, sc) {
      const pose = blend(P("hookA"), P("hookB"), K.ease(K.seg(t, 0, sc.duration)));
      spaceFrame(pose);
      const tw = at(sc, "Wall", sc.duration * 0.3), out = 1 - K.seg(t, sc.duration - CFG.hookFade, sc.duration);
      callout(L().wallAsk, toScreen(camera, focusPoint()), pop(t, tw) * out, { color: "highlight", ...CFG.wallAsk });
      yearsStat(t, sc, out);
    },

    // The Moon is 384,400 kilometers away.
    distance(t, sc) {
      spaceFrame(move("hookB", "side", t));
      const tk = at(sc, "384,400", sc.duration * 0.35), a = K.seg(t, CFG.fly * 0.7, CFG.fly) * (1 - K.seg(t, sc.duration - 0.3, sc.duration));
      const e = toScreen(camera, V([0, 0, 0])), m = toScreen(camera, moonPos()), c = K.ctx;
      const grow = K.easeOut(K.seg(t, tk - 0.1, tk + 0.9));
      c.save(); c.globalAlpha = a; c.strokeStyle = K.color("label"); c.lineWidth = 3; c.setLineDash([12, 10]);
      c.beginPath(); c.moveTo(e[0], e[1] - 30); c.lineTo(K.lerp(e[0], m[0], grow), K.lerp(e[1] - 30, m[1] + 20, grow)); c.stroke(); c.restore();
      K.pill(L().earth, e[0], e[1] + 70, { alpha: a, font: "label" });
      K.pill(L().moon, m[0], m[1] - 60, { alpha: a, font: "label" });
      K.text(`${group(D.moonDistanceKm * grow)} ${L().km}`, e[0] + 40, (e[1] + m[1]) / 2, { font: "label", color: "highlight", align: "left", alpha: pop(t, tk) * a });
      kicker(L().toScale, a);
    },

    // To a normal eye there, Earth is about 115 dots across.
    dots(t, sc) {
      const ra = CFG.reaim, arrive = ra + CFG.fly;
      spaceFrame(t < ra ? blend(P("side"), P("sideEarth"), K.ease(K.seg(t, 0, ra))) : move("sideEarth", "eye", t, ra));
      const te = Math.max(at(sc, "eye", 1.0), arrive - CFG.pop), tn = at(sc, "115", sc.duration * 0.65);
      const full = dotPx(camera), cell = K.lerp(CFG.mosaic.from, full, K.ease(K.seg(t, te, te + CFG.mosaic.settle)));
      const [fx, fy] = toScreen(camera, focusPoint()), disc = earthDisc(camera);
      if (t > arrive) mosaic(cell, fx, fy, 1, disc);
      const E = CFG.eyeLabel;
      K.text(L().eye, K.W / 2, E.y, { font: "label", color: "label", alpha: pop(t, te) });
      K.text(L().eyeNote, K.W / 2, E.y + E.noteGap, { font: "small", alpha: pop(t, te) });
      const n = K.easeOut(K.seg(t, tn - 0.1, tn + 0.6)) * dotsAcross();
      stat(`${L().about}${roundTo(n, D.round.dotsAcross)}`, L().across, pop(t, tn));
    },

    // Each dot covers about 110 kilometers. The wall is 6 meters wide.
    dot(t, sc) {
      spaceFrame(move("eye", "dot", t));
      const tk = at(sc, "110", sc.duration * 0.3), tw = at(sc, "wall", sc.duration * 0.6), tm = at(sc, "6", sc.duration * 0.7);
      const cell = dotPx(camera), f = toScreen(camera, focusPoint());
      mosaic(cell, f[0], f[1]);
      square(f, cell, pop(t, tk));
      K.pill(`${L().dot} ${L().about}${roundTo(dotKm(), D.round.dotKm)} ${L().km}`, f[0], f[1] - cell / 2 - 50, { alpha: pop(t, tk), color: "highlight", font: "label" });
      wallLine(camera, pop(t, tw));
      const wallPx = (D.wallWidthM / (dotKm() * 1000)) * cell, thick = roundTo(CFG.wallLine.width / wallPx, D.round.thick);
      const a = pop(t, tm);
      K.pill(`${L().wall}: ${D.wallWidthM} ${L().m} ${L().wide}`, f[0], f[1] + cell / 2 + 90, { alpha: a, font: "label" });
      K.text(L().thick.replace("{n}", group(thick)), f[0], f[1] + cell / 2 + 160, { font: "small", alpha: a });
    },

    // Even from the space station, 400 kilometers up, one dot is over 100 meters.
    station(t, sc) {
      const ts = at(sc, "station,", 1.6), tk = at(sc, "400", 2.3), to = at(sc, "one", sc.duration * 0.6), th = at(sc, "100", sc.duration * 0.8);
      if (t < to) {
        spaceFrame(move("dot", "orbit", t));
        if (t < CFG.fly * 0.5) { const f = toScreen(camera, focusPoint()); mosaic(dotPx(camera), f[0], f[1], 1 - K.seg(t, 0, CFG.fly * 0.5)); }
        const s = orbit(camera, pop(t, ts));
        if (s) {
          marker(s, pop(t, ts));
          callout(`${L().iss} · ${D.issAltitudeKm} ${L().km} ${L().up}`, s, pop(t, tk), { color: "text" });
        }
      } else {
        groundFrame(groundPose("oblique"), { grid: pop(t, to + 0.2), hi: pop(t, th), hot: 1 });
        const { cell, center } = dotCell(), near = center.clone().add(V([0, 0, cell / 2]));
        callout(`${L().dot} ${L().about}${roundTo(cell, D.round.dotM)} ${L().m}`, toScreen(gcam, near), pop(t, th), { color: "highlight", gap: -CFG.pillGap });
        callout(`${L().wall}: ${D.wallWidthM} ${L().m} ${L().wide}`, toScreen(gcam, wallEntry().clone().add(V([0, CFG.wall.height, 0]))), pop(t, to + 0.4));
      }
      dip(t, to);
    },

    // And the wall is about the same color as the land around it.
    color(t, sc) {
      const ts = at(sc, "same", sc.duration * 0.4), tl = at(sc, "land", sc.duration * 0.65);
      const p = K.ease(K.seg(t, 0, CFG.fly)), pose = blend(groundPose("oblique"), groundPose("top"), p);
      groundFrame(pose, { grid: 1 - K.seg(t, tl, tl + 0.4), hi: 1 - K.seg(t, ts, ts + 0.5), hot: 1 - K.seg(t, 0.2, ts + 0.3) });
      const { cell, center } = dotCell(), [cx, cy] = toScreen(gcam, center);
      const px = Math.abs(toScreen(gcam, center.clone().add(V([cell, 0, 0])))[0] - cx);
      mosaic(px, cx, cy, K.seg(t, tl - 0.1, tl + 0.4));
      K.pill(L().sameColor, K.W / 2, CFG.kicker.y + 40, { alpha: pop(t, ts), font: "label" });
      dip(t, sc.duration);
    },

    // Standing on the Moon, an astronaut saw white, blue and yellow. Nothing we built.
    proof(t, sc) {
      spaceFrame(P("proof"));
      const ta = at(sc, "astronaut", 1.4), tn = at(sc, "Nothing", sc.duration * 0.75);
      kicker(L().astronaut, pop(t, ta) * (1 - K.seg(t, sc.duration - 0.3, sc.duration)));
      const S = CFG.swatch, words = ["white,", "blue", "yellow."];
      L().colors.forEach((name, i) => {
        const a = pop(t, at(sc, words[i], 2 + i * 0.4)) * (1 - K.seg(t, sc.duration - 0.3, sc.duration));
        const x = K.W / 2 + (i - 1) * S.spread, y = S.y, c = K.ctx;
        if (a <= 0) return;
        c.save(); c.globalAlpha = a; c.fillStyle = S.fills[i]; c.beginPath(); c.arc(x - K.measure(name, "label") / 2 - S.gap, y, S.r, 0, Math.PI * 2); c.fill(); c.restore();
        K.text(name, x + S.r, y, { font: "label", alpha: a });
      });
      const f = toScreen(camera, focusPoint()), a = pop(t, tn);
      const pill = callout(L().wallAsk, f, a * (1 - K.seg(t, sc.duration - 0.3, sc.duration)), { color: "highlight", ...CFG.wallAsk });
      if (pill) strike(pill, L().wallAsk, K.seg(t, tn + 0.1, tn + 0.4));
      K.pill(L().nothing, K.W / 2, CFG.nothingY, { alpha: pop(t, tn + 0.2) * (1 - K.seg(t, sc.duration - 0.3, sc.duration)), color: "highlight", font: "label" });
      dip(t, 0);
    },

    // Yet people still tell you that
    loop(t, sc) {
      spaceFrame(blend(P("proof"), P("hookA"), K.ease(K.seg(t, 0, sc.duration))));
    },
  };
})();
