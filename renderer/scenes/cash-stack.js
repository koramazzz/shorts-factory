// 3D overlay for "a trillion dollars in 100 dollar bills": a plain, unbranded 100 note, a million
// dollars stacked in strapped bundles beside a grey mannequin, a billion as one thin column rising
// past a generic skyscraper, then the Earth with a trillion-dollar stack climbing past the edge of
// space and the space station's orbit. Every size comes from topic.json data (ground stage:
// 1 world unit = 1 m; planet stage: 1 unit = 1 km); camera framing, colours and timing live in CFG.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    sky: { top: [0.17, 0.38, 0.68], horizon: [0.74, 0.83, 0.92] },
    fog: { near: 0.9, far: 9 },                   // fog distances as multiples of the camera's distance
    ground: { size: 40000, tile: 2, px: 512, base: [118, 122, 128], line: [92, 96, 102], grain: 14, rough: 0.95 },
    sun: { dir: [-0.55, 0.85, 0.45], distance: 20, power: 2.6, ambient: 0.75, shadow: 2048, area: 3 },
    note: {
      px: [1024, 436], paper: "#dfe6d9", ink: "#47604d", light: "#9fb7a2", strap: "#c9a227", strapInk: "#6b5410",
      border: 0.035, oval: 0.3, rings: 9, corner: "700 92px Inter", big: "900 300px Inter",
      edge: { px: [512, 64], paper: [226, 230, 218], shade: 22, lines: 64 },
      strapWidth: 0.18,                           // the paper band's width as a fraction of the note's length
    },
    jitter: { shift: 0.0025, turn: 0.012, seed: 4 },  // how untidy the bundles sit (m, radians)
    drop: { height: 0.5, time: 0.22 },            // a bundle falls this far (m) in this many seconds
    person: { height: 1.75, gap: 0.55, color: 0x9aa3ad, rough: 0.6 },
    tower: { x: -390, color: 0xb9cad8, metal: 0.1, rough: 0.35, window: [40, 52, 66], rise: 1.0,
             // tiers from the ground up: [top as a fraction of the height, width in m]
             tiers: [[0.22, 74], [0.4, 58], [0.55, 44], [0.67, 32], [0.76, 22], [0.83, 12], [1.0, 3]] },
    column: { minPx: 7 },                          // the billion column, kept at least minPx wide on screen
    // ground shots: look (aim point, m), dist (m), yaw (radians to the right), pitch (radians up)
    shot: {
      hookStart: { look: [-0.28, 0.95, 0], dist: 5.4, yaw: 0.28, pitch: 0.1 },
      hookUp: { look: [0, 70, 0], dist: 16, yaw: 0.5, pitch: -1.25 },
      bill: { look: [0, 1.2, 0], dist: 0.62, yaw: 0.35, pitch: 0.42 },
      millionNear: { look: [0, 0.4, 0], dist: 1.7, yaw: 0.2, pitch: 0.3 },
      million: { look: [-0.2, 0.95, 0], dist: 4.4, yaw: 0.3, pitch: 0.1 },
      billion: { look: [-195, 560, 0], dist: 3150, yaw: 0.05, pitch: -0.1 },
    },
    fogHook: { near: 40, far: 420 },
    // the single note floats at y (m) and bobs; the close-up ends on its front edge, edgeAt of the
    // way from its centre to its end, from `edge` (dist, yaw, pitch)
    bill: { y: 1.2, bob: 0.01, spin: 1.2, edgeAt: 0.6, label: 240, edge: { dist: 0.055, yaw: 0.35, pitch: 0.06 } },              // hides the top of the stack in the opening shot
    planet: {
      segments: 192, atmosphere: 1.014, sun: [-0.6, 0.55, 0.6],
      look: { nightGain: 0.5, oceanShine: 0.6, rim: 0.9, cloudOpacity: 0.8, haze: [0.025, 0.06, 0.15] },
      base: [24.7, 46.7],                         // where on Earth the stack stands (lat, lon)
      facing: [5, 15],                            // the point the camera faces, turned to 90 degrees from the base
      stars: { count: 1800, seed: 6, radius: 90000, size: 90, brightness: 0.55 },
      // planet shots: look (aim point, km above the stack's foot), dist (km) and yaw
      shot: {
        low: { look: [0, 150, 0], dist: 1300, yaw: 0.0 },
        high: { look: [0, 520, 0], dist: 4300, yaw: 0.0 },
        far: { look: [0, -4200, 0], dist: 34000, yaw: 0.0 },
      },
      shell: { width: 3, dash: [16, 12], segments: 512 },
      station: { size: 9, speed: 0.06 },
      head: { size: 0.03, color: [255, 236, 170] },
      stackMinPx: 5,
    },
    count: { y: 0.16 },                            // the big dollar figure in the hook
    pillY: 0.7,
    labelGap: 34, edge: 70,
    bracket: { tick: 16, width: 4, gap: 46, textGap: 22 },
    summary: { y: 0.12, line: 84 },
    dip: 0.3,
    kmStep: 100,                                   // the trillion stack's height is said to the nearest 100 km
  };
  let K, D, R, ground, sky, skyCam, planet, camera, sunLight, fog, focus;
  let noteMesh, bundles, column, person, tower, earth, earthMat, syncAir, stackLine, head, station;
  const { V } = SPACE;
  const TAU = Math.PI * 2;
  const vfov = () => THREE.MathUtils.degToRad(CFG.fov);

  // ---------- sizes from the data ----------
  const noteM = () => ({ l: D.note.lengthMm / 1000, w: D.note.widthMm / 1000, t: D.note.thicknessMm / 1000 });
  const notes = amount => amount / D.note.value;
  const heightM = amount => notes(amount) * noteM().t;
  const bundleCount = () => notes(D.amounts.million) / D.bundleNotes;
  const group = n => Math.round(n).toLocaleString("en-US");
  const metres = m => `${m.toFixed(2)} m`;
  const km = m => `${(m / 1000).toFixed(1)} km`;
  const roundKm = k => `${group(Math.round(k / CFG.kmStep) * CFG.kmStep)} km`;
  const dollars = amount => `$${group(amount)}`;

  // ---------- textures ----------
  function canvasTexture(w, h, paint, color = true) {
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    paint(cv.getContext("2d"), w, h);
    const tex = new THREE.CanvasTexture(cv);
    if (color) tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = R.capabilities.getMaxAnisotropy();
    return tex;
  }

  // the face of a plain 100 note: frame, corner numerals, a guilloche oval (no portrait, no seal),
  // with an optional paper strap across the middle
  function noteFace(strap) {
    const N = CFG.note, [w, h] = N.px;
    return canvasTexture(w, h, (c) => {
      c.fillStyle = N.paper; c.fillRect(0, 0, w, h);
      const b = N.border * w;
      c.strokeStyle = N.ink; c.lineWidth = 10; c.strokeRect(b, b, w - 2 * b, h - 2 * b);
      c.strokeStyle = N.light; c.lineWidth = 3; c.strokeRect(b + 18, b + 18, w - 2 * b - 36, h - 2 * b - 36);
      for (let i = 0; i < N.rings; i++) {
        c.beginPath(); c.ellipse(w / 2, h / 2, N.oval * h * (1 - i / (N.rings + 2)) * 1.15, N.oval * h * (1 - i / (N.rings + 2)), 0, 0, TAU);
        c.strokeStyle = i % 2 ? N.light : N.ink; c.lineWidth = 3; c.stroke();
      }
      c.fillStyle = N.light; c.font = N.big; c.textAlign = "center"; c.textBaseline = "middle";
      c.globalAlpha = 0.35; c.fillText(String(D.note.value), w * 0.78, h * 0.52); c.globalAlpha = 1;
      c.fillStyle = N.ink; c.font = N.corner;
      for (const [x, y] of [[0.13, 0.22], [0.87, 0.22], [0.13, 0.8], [0.87, 0.8]]) c.fillText(String(D.note.value), x * w, y * h);
      if (strap) {
        const sw = N.strapWidth * w;
        c.fillStyle = N.strap; c.fillRect(w / 2 - sw / 2, 0, sw, h);
        c.fillStyle = N.strapInk; c.font = "800 44px Inter";
        c.save(); c.translate(w / 2, h / 2); c.rotate(-Math.PI / 2); c.fillText(dollars(D.note.value * D.bundleNotes), 0, 0); c.restore();
      }
    });
  }

  // the side of a pile of notes: fine paper edges, optionally crossed by the strap
  function edgeTexture(strap, lines) {
    const E = CFG.note.edge, [w, h] = E.px, r = K.rng(E.lines);
    return canvasTexture(w, h, (c) => {
      const rows = lines;
      for (let i = 0; i < rows; i++) {
        const s = Math.round((r() - 0.5) * E.shade);
        c.fillStyle = `rgb(${E.paper[0] + s},${E.paper[1] + s},${E.paper[2] + s})`;
        c.fillRect(0, (i / rows) * h, w, h / rows + 1);
      }
      if (strap) { const sw = CFG.note.strapWidth * w; c.fillStyle = CFG.note.strap; c.fillRect(w / 2 - sw / 2, 0, sw, h); }
    });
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
      c.strokeStyle = `rgb(${G.line})`; c.lineWidth = 6; c.strokeRect(0, 0, w, h);
    });
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(G.size / G.tile, G.size / G.tile);
    return tex;
  }

  // ---------- builders ----------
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

  // a box of paper: note faces on top and bottom, paper edges on the sides (they can repeat
  // up the box, see growColumn)
  function paperBox(l, h, w, { strap, lines }) {
    const edges = band => {
      const map = edgeTexture(band, lines);
      map.wrapT = THREE.RepeatWrapping;
      return new THREE.MeshStandardMaterial({ map, roughness: 0.9 });
    };
    const face = new THREE.MeshStandardMaterial({ map: noteFace(strap), roughness: 0.85 });
    const side = edges(strap), end = edges(false);
    const m = new THREE.Mesh(new THREE.BoxGeometry(l, h, w), [end, end, face, face, side, side]);
    m.castShadow = true; m.receiveShadow = true;
    return m;
  }

  function makeBundles() {
    const n = noteM(), h = n.t * D.bundleNotes, J = CFG.jitter, r = K.rng(J.seed), out = [];
    const proto = paperBox(n.l, h, n.w, { strap: true, lines: D.bundleNotes });
    for (let i = 0; i < bundleCount(); i++) {
      const m = proto.clone();
      m.userData = { y: h * (i + 0.5), x: (r() - 0.5) * J.shift, z: (r() - 0.5) * J.shift, turn: (r() - 0.5) * J.turn };
      out.push(m); ground.add(m);
    }
    return out;
  }

  // a faceless grey mannequin, for scale
  function makePerson() {
    const P = CFG.person, s = P.height, g = new THREE.Group();
    const mat = new THREE.MeshStandardMaterial({ color: P.color, roughness: P.rough });
    const part = (geo, x, y, z = 0, rz = 0) => {
      const m = new THREE.Mesh(geo, mat); m.position.set(x * s, y * s, z * s); m.rotation.z = rz; m.castShadow = true; g.add(m);
    };
    part(new THREE.SphereGeometry(0.065 * s, 32, 24), 0, 0.925);
    part(new THREE.CapsuleGeometry(0.1 * s, 0.22 * s, 8, 24), 0, 0.68);
    for (const k of [-1, 1]) {
      part(new THREE.CapsuleGeometry(0.045 * s, 0.4 * s, 8, 16), k * 0.06, 0.27);
      part(new THREE.CapsuleGeometry(0.032 * s, 0.32 * s, 8, 16), k * 0.15, 0.6, 0, k * 0.08);
    }
    g.position.set(-CFG.person.gap, 0, 0);
    return g;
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
      m.position.y = base * H + h / 2; m.castShadow = true;
      g.add(m); base = top;
    }
    g.position.x = T.x;
    return g;
  }

  function makeGround() {
    const s = new THREE.Scene();
    fog = new THREE.Fog(new THREE.Color(...CFG.sky.horizon), 1, 10); s.fog = fog;
    const G = CFG.ground, floor = new THREE.Mesh(new THREE.PlaneGeometry(G.size, G.size),
      new THREE.MeshStandardMaterial({ map: groundTexture(), roughness: G.rough }));
    floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true;
    const S = CFG.sun;
    sunLight = new THREE.DirectionalLight(0xfff6e8, S.power); sunLight.position.set(...S.dir);
    sunLight.castShadow = true; sunLight.shadow.mapSize.set(S.shadow, S.shadow);
    Object.assign(sunLight.shadow.camera, { left: -S.area, right: S.area, top: S.area, bottom: -S.area, near: 0.1, far: 50 });
    sunLight.shadow.bias = -0.0004;
    s.add(floor, sunLight, sunLight.target, new THREE.HemisphereLight(0xcfe2ff, 0x6a6258, S.ambient));
    return s;
  }

  // a point on the unit sphere as three.js maps an equirectangular texture onto it
  function surface([lat, lon]) {
    const la = THREE.MathUtils.degToRad(lat), phi = THREE.MathUtils.degToRad(lon + 180);
    return V([-Math.cos(phi) * Math.cos(la), Math.sin(la), Math.sin(phi) * Math.cos(la)]);
  }
  // turn the globe so `base` points up (+y) and `facing` leans toward the camera (+z)
  function orient(mesh, base, facing) {
    const up = surface(base), toward = surface(facing).addScaledVector(up, -surface(facing).dot(up)).normalize();
    const right = up.clone().cross(toward);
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
    const n = noteM();
    stackLine = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.0, 0.93, 0.7) }));
    head = SPACE.glow(P.head.color, 1.8);
    station = SPACE.glow([255, 255, 255], 2.2);
    stackLine.userData.width = n.l / 1000;
    const light = new THREE.DirectionalLight(0xfff4e6, 3.0); light.position.copy(sunDir);
    s.add(earth, p.air, stackLine, head, station, SPACE.starField(K, P.stars), light, new THREE.AmbientLight(0x404a5a, 0.25));
    return s;
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    let scene;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.01, far: 100000 }));
    R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap; R.autoClear = false;
    ground = makeGround(); ground.background = null;
    sky = skyBackdrop(); skyCam = new THREE.PerspectiveCamera(CFG.fov, K.W / K.H, 0.1, 10);
    const n = noteM();
    noteMesh = paperBox(n.l, n.t, n.w, { strap: false, lines: 1 });
    bundles = makeBundles();
    column = paperBox(n.l, heightM(D.amounts.billion), n.w, { strap: true, lines: D.bundleNotes });
    column.position.set(0, heightM(D.amounts.billion) / 2, 0);
    person = makePerson(); tower = makeTower();
    ground.add(noteMesh, column, person, tower);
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
    camera.up.set(0, 1, 0); camera.lookAt(target); focus = target;
    SPACE.clip(camera, Math.min(p.dist * 0.02, camera.position.y * 0.5 + 0.005), p.dist * 60);
    fog.near = p.dist * CFG.fog.near; fog.far = p.dist * CFG.fog.far;
  }
  const glide = (a, b, p) => view(mix(a, b, K.ease(p)));
  const worldPerPx = d => 2 * d * Math.tan(vfov() / 2) / K.H;

  // ---------- ground stage ----------
  function reset() {
    noteMesh.visible = false; column.visible = false; person.visible = false; tower.visible = false;
    for (const b of bundles) b.visible = false;
  }
  // bundles 0..n-1 in place; bundle n falls in over p 0..1
  function stackBundles(count) {
    const whole = Math.floor(count), p = count - whole, Dr = CFG.drop;
    bundles.forEach((b, i) => {
      const u = b.userData, fall = i === whole ? Dr.height * (1 - K.easeOut(p)) : 0;
      b.visible = i < whole || (i === whole && p > 0);
      b.position.set(u.x, u.y + fall, u.z); b.rotation.y = u.turn;
    });
  }
  // the billion column from `from` up to `to` m where the million stands, its paper edges kept one
  // bundle tall, and never thinner than minPx on screen
  function growColumn(from, to, minPx = CFG.column.minPx) {
    const n = noteM(), full = heightM(D.amounts.billion), h = to - from, d = camera.position.distanceTo(V([0, (from + to) / 2, 0]));
    const wide = Math.max(1, minPx * worldPerPx(d) / n.l);
    column.visible = h > 0;
    column.scale.set(wide, Math.max(1e-6, h / full), wide);
    column.position.set(0, (from + to) / 2, 0);
    for (const m of column.material) if (m.map.wrapT === THREE.RepeatWrapping) m.map.repeat.y = h / (n.t * D.bundleNotes);
  }
  // a pull-back from a to b: distance grows exponentially with p and the aim point moves in step
  // with the distance, so something growing at the same rate stays framed
  function zoomOut(a, b, p) {
    const dist = Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)), q = (dist - a.dist) / (b.dist - a.dist);
    view({ look: a.look.map((v, i) => K.lerp(v, b.look[i], q)), dist, yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) });
  }
  function groundFrame(hookFog) {
    if (hookFog) { fog.near = hookFog.near; fog.far = hookFog.far; }
    const look = V([0, 0, -1]).applyQuaternion(camera.quaternion);
    sky.children[0].material.uniforms.tilt.value = look.y * 0.9;
    sunLight.target.position.set(focus.x, 0, focus.z);
    sunLight.position.copy(sunLight.target.position).addScaledVector(V(CFG.sun.dir).normalize(), CFG.sun.distance);
    R.clear(); R.render(sky, skyCam); R.clearDepth(); R.render(ground, camera);
  }

  // ---------- planet stage ----------
  const P = CFG.planet;
  function planetView(a, b = a, p = 0) {
    const k = K.ease(p), look = a.look.map((v, i) => K.lerp(v, b.look[i], k)), dist = Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), k));
    const yaw = K.lerp(a.yaw, b.yaw, k);
    camera.position.set(look[0] + Math.sin(yaw) * dist, look[1], look[2] + Math.cos(yaw) * dist);
    camera.up.set(0, 1, 0); camera.lookAt(...look);
    SPACE.clip(camera, dist * 0.05, dist * 40);
  }
  function stackTo(kmHigh) {                      // the trillion stack from the ground up to kmHigh
    const d = camera.position.distanceTo(V([0, kmHigh / 2, 0]));
    const w = Math.max(stackLine.userData.width, P.stackMinPx * worldPerPx(d));
    stackLine.visible = kmHigh > 0; head.visible = kmHigh > 0;
    stackLine.scale.set(w, Math.max(1e-6, kmHigh), w); stackLine.position.set(0, kmHigh / 2, 0);
    head.position.set(0, kmHigh, 0); head.scale.setScalar(P.head.size * d);
  }
  function planetFrame(T) {
    earthMat.uniforms.cloudShift.value = T * 0.002;
    syncAir();
    const a = T * P.station.speed, r = D.earthRadiusKm + D.stationKm, d = camera.position.length();
    station.position.set(r * Math.sin(a + 0.25), r * Math.cos(a + 0.25) - D.earthRadiusKm, 0);
    station.scale.setScalar(P.station.size * worldPerPx(d) * 6);
    R.clear(); R.render(planet, camera);
  }
  // a dashed circle at `kmUp` above the surface, drawn in 2D through the projection
  function shell(kmUp, text, alpha, color = "label") {
    if (alpha <= 0) return;
    const r = D.earthRadiusKm + kmUp, c = K.ctx, Sh = P.shell;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color); c.lineWidth = Sh.width; c.setLineDash(Sh.dash);
    c.beginPath();
    let started = false, best = null;
    for (let i = 0; i <= Sh.segments; i++) {
      const a = (i / Sh.segments) * TAU, p = V([r * Math.sin(a), r * Math.cos(a) - D.earthRadiusKm, 0]);
      if (p.clone().sub(camera.position).dot(V([0, 0, -1])) <= 0) { started = false; continue; }
      const [x, y] = project(p);
      if (started) c.lineTo(x, y); else c.moveTo(x, y);
      started = true;
      if (x > K.W * 0.55 && x < K.W - CFG.edge && (!best || y < best[1])) best = [x, y];
    }
    c.stroke(); c.restore();
    const [, y0] = project(V([0, kmUp, 0]));
    K.text(text, K.W - CFG.edge, y0 - CFG.labelGap, { font: "label", color, align: "right", alpha });
  }
  function dip(alpha) {
    if (alpha <= 0) return;
    K.ctx.save(); K.ctx.globalAlpha = Math.min(1, alpha); K.ctx.fillStyle = "#000"; K.ctx.fillRect(0, 0, K.W, K.H); K.ctx.restore();
  }

  // ---------- 2D annotations ----------
  // a vertical bracket beside world points a (bottom) and b (top), text on its outer side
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
  // a label above a world point, kept inside the frame
  function tag(p, lines, alpha) {
    if (alpha <= 0) return;
    const [x, y] = project(p), lx = K.clamp(x, CFG.edge + 160, K.W - CFG.edge - 160);
    lines.forEach(([text, font, color], i) => K.text(text, lx, y - CFG.labelGap - (lines.length - 1 - i) * 62, { font, color, alpha }));
  }

  // ---------- scenes ----------
  window.SCENES = {
    // Stack a trillion dollars in 100 dollar bills next to you, and you would never see the top. But how high does it go?
    hook(t, sc, T) {
      reset();
      const tt = at(sc, "trillion", 0.5), tn = at(sc, "next", 2.0), tv = at(sc, "never", 3.0), th = at(sc, "how", 4.8);
      glide(S.hookStart, S.hookUp, K.seg(t, tn, sc.duration));
      person.visible = true;
      growColumn(0, heightM(D.amounts.billion), 0);
      groundFrame(K.seg(t, tv - 0.6, tv + 0.6) > 0 ? CFG.fogHook : null);
      K.text(dollars(D.amounts.trillion), K.W / 2, K.H * CFG.count.y, { font: "title", color: "highlight", alpha: K.seg(t, tt - 0.1, tt + 0.2) * (1 - K.seg(t, tv - 0.3, tv)) });
      K.pill(`in ${dollars(D.note.value)} bills`, K.W / 2, K.H * CFG.count.y + 90, { font: "label", alpha: K.seg(t, tt + 0.6, tt + 0.9) * (1 - K.seg(t, tv - 0.3, tv)) });
      K.text("?", K.W / 2, K.H * CFG.count.y + 40, { font: "stat", alpha: K.seg(t, th - 0.1, th + 0.2) });
    },

    // Start with 1 bill: about 0.1 millimeters thin.
    bill(t, sc, T) {
      reset();
      const tb = at(sc, "bill:", 0.6), tv = at(sc, "0.1", 1.6), B = CFG.bill, n = noteM();
      const edge = [n.l / 2 * B.edgeAt, B.y, n.w / 2];
      glide(S.bill, { look: edge, ...B.edge }, K.seg(t, tb + 0.2, tv + 0.2));
      noteMesh.visible = true;
      const settle = K.ease(K.seg(t, 0, tv));
      noteMesh.position.set(0, B.y + B.bob * Math.sin(T * 1.5) * (1 - settle), 0); noteMesh.rotation.set(0, (1 - settle) * B.spin, 0);
      groundFrame();
      const [ex, ey] = project(V(edge)), a = K.seg(t, tv - 0.15, tv + 0.15);
      K.leader(ex, ey, ex, ey - B.label, a);
      K.text("0.1 mm", ex, ey - B.label - CFG.labelGap, { font: "stat", color: "highlight", alpha: a });
      K.text(dollars(D.note.value), K.W / 2, K.H * 0.18, { font: "title", color: "highlight", alpha: K.seg(t, tb - 0.2, tb + 0.1) * (1 - K.seg(t, tv - 0.3, tv)) });
    },

    // A million dollars is 10,000 bills. Stacked, just over 1 meter tall.
    million(t, sc, T) {
      reset();
      const tm = at(sc, "million", 0.3), tn = at(sc, "10,000", 1.4), ts = at(sc, "Stacked,", 2.6), tv = at(sc, "1", 3.6);
      glide(S.millionNear, S.million, K.seg(t, 0, ts));
      person.visible = true;
      stackBundles(bundleCount() * K.seg(t, tm, ts + 0.3));
      groundFrame();
      const h = heightM(D.amounts.million), n = noteM();
      K.text(dollars(D.amounts.million), K.W / 2, K.H * 0.14, { font: "title", color: "highlight", alpha: K.seg(t, tm - 0.1, tm + 0.2) });
      K.pill(`${group(notes(D.amounts.million))} bills`, K.W / 2, K.H * 0.14 + 90, { font: "label", alpha: K.seg(t, tn - 0.1, tn + 0.2) });
      bracket(V([n.l / 2, 0, 0]), V([n.l / 2, h, 0]), metres(h), K.seg(t, tv - 0.15, tv + 0.15), { side: 1 });
    },

    // A billion is 1,000 of those stacks: 1.1 kilometers, taller than the tallest building on Earth, at 828 meters.
    billion(t, sc, T) {
      reset();
      const tb = at(sc, "billion", 0.3), tth = at(sc, "1,000", 1.0), tk = at(sc, "1.1", 2.6), tt = at(sc, "taller", 4.0), tv = at(sc, "828", 7.2);
      const grow = K.ease(K.seg(t, tth - 0.3, tk));
      zoomOut(S.million, S.billion, grow);
      const full = heightM(D.amounts.billion), h = Math.exp(K.lerp(Math.log(heightM(D.amounts.million)), Math.log(full), grow));
      person.visible = true;
      stackBundles(bundleCount());
      growColumn(heightM(D.amounts.million), h);
      const rise = K.easeOut(K.seg(t, tt - 0.2, tt - 0.2 + CFG.tower.rise));
      tower.visible = rise > 0; tower.scale.set(1, Math.max(1e-3, rise), 1);
      groundFrame();
      K.text(dollars(D.amounts.billion), K.W / 2, K.H * 0.08, { font: "title", color: "highlight", alpha: K.seg(t, tb - 0.1, tb + 0.2) });
      K.pill(`${group(D.amounts.billion / D.amounts.million)} stacks`, K.W / 2, K.H * 0.08 + 90, { font: "label", alpha: K.seg(t, tth - 0.1, tth + 0.2) * (1 - K.seg(t, tk - 0.3, tk)) });
      bracket(V([0, 0, 0]), V([0, full, 0]), km(full), K.seg(t, tk - 0.15, tk + 0.15) * K.seg(grow, 0.98, 1), { side: 1 });
      const tx = CFG.tower.x;
      const roof = V([tx, D.buildingM * rise, 0]);
      tag(roof, [["Tallest building", "label", "text"], ["", "title", "highlight"]], K.seg(t, tt + 0.6, tt + 0.9));
      tag(roof, [[`${D.buildingM} m`, "title", "highlight"]], K.seg(t, tv - 0.15, tv + 0.15));
    },

    // Now a trillion. It passes the edge of space at 100 kilometers, the space station at 400, and stops near 1,100 kilometers.
    trillion(t, sc, T) {
      const te = at(sc, "edge", 1.6), t1 = at(sc, "100", 2.8), ts = at(sc, "station", 4.6), t4 = at(sc, "400,", 5.2), tend = at(sc, "1,100", 8.0);
      const top = heightM(D.amounts.trillion) / 1000;
      // the stack climbs so it crosses each line on the word that names it
      const keys = [[0.4, 0], [t1, D.spaceKm], [t4, D.stationKm], [tend, top]];
      let kmHigh = top;
      for (let i = 1; i < keys.length; i++) {
        if (t <= keys[i][0]) { kmHigh = K.lerp(keys[i - 1][1], keys[i][1], K.ease(K.seg(t, keys[i - 1][0], keys[i][0]))); break; }
      }
      planetView(PS.low, PS.high, K.seg(t, t1, tend));
      stackTo(kmHigh);
      planetFrame(T);
      shell(D.spaceKm, `Edge of space · ${D.spaceKm} km`, K.seg(t, te - 0.2, te + 0.2));
      shell(D.stationKm, `Space station · ${D.stationKm} km`, K.seg(t, ts - 0.2, ts + 0.2), "accent");
      K.text(dollars(D.amounts.trillion), K.W / 2, K.H * 0.08, { font: "title", color: "highlight", alpha: K.seg(t, 0.1, 0.4) });
      const [hx, hy] = project(V([0, kmHigh, 0]));
      K.text(roundKm(top), hx, hy - 70, { font: "title", color: "highlight", alpha: K.seg(t, tend - 0.15, tend + 0.15) });
      dip(1 - K.seg(t, 0, CFG.dip));
    },

    // A million is a stack. A billion is a skyscraper. A trillion reaches space. Follow for more.
    follow(t, sc, T) {
      const tm = at(sc, "million", 0.3), tb = at(sc, "billion", 1.6), tt = at(sc, "trillion", 3.0), tf = at(sc, "Follow", 4.4);
      planetView(PS.high, PS.far, K.seg(t, 0, tb));
      stackTo(heightM(D.amounts.trillion) / 1000);
      planetFrame(T);
      const Su = CFG.summary, rows = [
        [`${dollars(D.amounts.million)}  ·  ${metres(heightM(D.amounts.million))}`, tm],
        [`${dollars(D.amounts.billion)}  ·  ${km(heightM(D.amounts.billion))}`, tb],
        [`${dollars(D.amounts.trillion)}  ·  ${roundKm(heightM(D.amounts.trillion) / 1000)}`, tt],
      ];
      rows.forEach(([text, t0], i) => K.text(text, K.W / 2, K.H * Su.y + i * Su.line, { font: "title", color: i === 2 ? "highlight" : "text",
        alpha: K.seg(t, t0 - 0.15, t0 + 0.15), scale: Math.min(1, (K.W - 2 * CFG.edge) / K.measure(text, "title")) }));
      K.pill("Follow for more", K.W / 2, K.H * CFG.pillY, { font: "label", alpha: K.seg(t, tf - 0.1, tf + 0.2) });
    },
  };
})();
