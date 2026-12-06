// 3D overlay for "how 2 meters of DNA fit in one cell": a double helix stretched out of a cell, the
// cell and its nucleus, the nucleus blown up to a tennis ball with the DNA spun out of it as a
// thread, the thread wound on nucleosome spools, and the spools coiled and folded back into the
// nucleus. Every number is computed from topic.json data; camera poses and look live in CFG.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.05,
    background: { top: "#0a1026", bottom: "#1a0b24", size: [4, 512] },
    dust: { count: 160, seed: 5, size: 5, opacity: 0.3, depth: [6, 30], spread: 0.6, drift: 0.05, color: [190, 210, 255] },
    light: { key: [0.6, 0.8, 1.0], keyPower: 2.6, ambient: 0.35, sky: 0x9ab8ff, ground: 0x2a1530, hemi: 0.6 },
    // B-DNA proportions: pitch 1.7 times the diameter, minor groove a little under half a turn
    helix: { turns: 40, pitch: 1.7, radius: 0.5, tube: 0.07, groove: 2.4, rungsPerTurn: 10, rung: 0.05,
             segmentsPerTurn: 24, spin: 0.6, backbone: 0x5ec8ff, bases: [0xffd84d, 0xff7a59, 0x8cf08c, 0xc58cff] },
    cell: { membrane: 2.6, color: [1.0, 0.62, 0.55], nucleusColor: 0x7a4bd6, nucleusOpacity: 0.32,
            chromatin: { steps: 160, step: 0.22, tube: 0.035, color: 0xc9a2ff, seed: 4 },
            nucleolus: { radius: 0.28, at: [0.25, 0.2, -0.1], color: 0x4a2a9a }, spin: 0.15 },
    ball: { size: [512, 256], felt: [206, 224, 58], seam: 0.05, seamColor: [245, 245, 235], fuzz: 9, roughness: 0.95, spin: 0.25 },
    thread: { turns: 11, start: 1.25, growth: 0.42, wobble: 0.06, tube: 0.06, segments: 3000, color: 0x8fe6ff },
    spools: { count: 7, spacing: 1.5, zigzag: 0.55, radius: 0.55, height: 0.42, wrap: 1.7, wrapRadius: 0.62,
              pointsPerTurn: 28, tube: 0.07, core: 0xff9a6b, dna: 0x5ec8ff },
    fold: { count: 420, bead: 0.045, string: 12, coilRadius: 0.16, perTurn: 6, coilPitch: 0.05, globe: 0.9, step: 0.1,
            seed: 12, stagger: 0.35, color: 0xff9a6b, link: 0x5ec8ff, shell: [0.55, 0.4, 1.0] },
    // camera poses: { at: aim point, dist, yaw, pitch } (radians, yaw around y, pitch up)
    pose: {
      helixClose: { at: [0, 52, 0], dist: 5, yaw: 0.5, pitch: 0.1 },
      helixWide: { at: [0, 33, 0], dist: 210, yaw: 0.25, pitch: 0.05 },
      cellSpeck: { at: [0, 1, 0], dist: 26, yaw: 0.25, pitch: 0.15 },
      cellNear: { at: [0, 0, 0], dist: 11, yaw: 0.35, pitch: 0.2 },
      nucleusNear: { at: [0, 0, 0], dist: 7.5, yaw: 0.55, pitch: 0.18 },
      ball: { at: [0, 0, 0], dist: 8.5, yaw: 0.8, pitch: 0.25 },
      threadStart: { at: [0, 0, 0], dist: 11, yaw: 0.8, pitch: 0.75 },
      threadWide: { at: [0, 0, 2], dist: 120, yaw: 0.6, pitch: 1.0 },
      spoolClose: { at: [-0.55, 4.5, 0], dist: 6.5, yaw: 0.3, pitch: 0.15 },
      spoolWide: { at: [0, 1.5, 0], dist: 28, yaw: 0.35, pitch: 0.1 },
      foldString: { at: [0, 0, 0], dist: 30, yaw: 0.3, pitch: 0.1 },
      foldCoil: { at: [0, 0, 0], dist: 13, yaw: 0.45, pitch: 0.15 },
      foldGlobe: { at: [0, 0, 0], dist: 5.6, yaw: 0.7, pitch: 0.2 },
      speck: { at: [0, 0, 0], dist: 700, yaw: 0.9, pitch: 0.25 },
    },
    zoomToCell: 1.0,                              // longest the camera takes to reach the cell (s)
    reel: 0.82,                                   // how far the hook pulls the helix back into the cell
    lineCell: 1.2,                                // the cell's radius (world units) at the foot of the helix
    statY: 330, labelGap: 60, edge: 150,
    inset: { y: 330, width: 560, pxPerMicrometer: 3, gap: 130, pad: 40, radius: 18 },
    ring: { radius: 46, width: 4, pulse: 8 },
  };
  let K, D, R, scene, camera, bgScene, bgCamera, dust;
  let helix, cell, ball, thread, spools, fold;
  const { V } = SPACE;
  const TAU = Math.PI * 2;

  // ---------- numbers, all from topic.json ----------
  const enlargement = () => (D.ballCentimeters / 100) / (D.nucleusMicrometers * 1e-6);
  const threadKm = () => D.dnaMeters * enlargement() / 1000;
  const threadMicrometers = () => D.helixNanometers * enlargement() / 1000;
  const fmt = n => Math.round(n).toLocaleString("en-US");
  const millions = n => `${fmt(n / 1e6)} million`;

  // ---------- builders ----------
  function backgroundScene() {
    const B = CFG.background, cv = document.createElement("canvas");
    [cv.width, cv.height] = B.size;
    const c = cv.getContext("2d"), g = c.createLinearGradient(0, 0, 0, cv.height);
    g.addColorStop(0, B.top); g.addColorStop(1, B.bottom);
    c.fillStyle = g; c.fillRect(0, 0, cv.width, cv.height);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    const s = new THREE.Scene(); s.background = tex;
    const Dc = CFG.dust, r = K.rng(Dc.seed), pos = new Float32Array(Dc.count * 3);
    for (let i = 0; i < Dc.count; i++) {
      const z = K.lerp(Dc.depth[0], Dc.depth[1], r());
      pos.set([(r() - 0.5) * z * Dc.spread * 2, (r() - 0.5) * z * Dc.spread * 2 * K.H / K.W, -z], i * 3);
    }
    const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const sprite = document.createElement("canvas"); sprite.width = sprite.height = 64;
    const sc = sprite.getContext("2d"), rg = sc.createRadialGradient(32, 32, 0, 32, 32, 32);
    rg.addColorStop(0, `rgba(${Dc.color},1)`); rg.addColorStop(1, `rgba(${Dc.color},0)`);
    sc.fillStyle = rg; sc.fillRect(0, 0, 64, 64);
    dust = new THREE.Points(geo, new THREE.PointsMaterial({ size: Dc.size, sizeAttenuation: false, map: new THREE.CanvasTexture(sprite),
      transparent: true, opacity: Dc.opacity, depthWrite: false }));
    s.add(dust);
    return s;
  }

  class Helical extends THREE.Curve {
    constructor(H, phase) { super(); this.H = H; this.phase = phase; }
    getPoint(t, target = new THREE.Vector3()) {
      const a = TAU * this.H.turns * t + this.phase;
      return target.set(this.H.radius * Math.cos(a), t * this.H.turns * this.H.pitch, this.H.radius * Math.sin(a));
    }
  }

  // a cylinder per instance, laid from a to b
  function placeBetween(mesh, i, a, b, radius) {
    const d = b.clone().sub(a), q = new THREE.Quaternion().setFromUnitVectors(V([0, 1, 0]), d.clone().normalize());
    mesh.setMatrixAt(i, new THREE.Matrix4().compose(a.clone().add(b).multiplyScalar(0.5), q, V([radius, d.length(), radius])));
  }

  // the double helix standing on y = 0, rising along y
  function doubleHelix() {
    const H = CFG.helix, g = new THREE.Group(), segs = H.turns * H.segmentsPerTurn;
    const back = new THREE.MeshStandardMaterial({ color: H.backbone, roughness: 0.35, metalness: 0.1, emissive: H.backbone, emissiveIntensity: 0.15 });
    const strands = [0, H.groove].map(ph => new Helical(H, ph));
    for (const s of strands) g.add(new THREE.Mesh(new THREE.TubeGeometry(s, segs, H.tube, 8, false), back));
    const n = H.turns * H.rungsPerTurn;
    const rungs = new THREE.InstancedMesh(new THREE.CylinderGeometry(1, 1, 1, 8), new THREE.MeshStandardMaterial({ roughness: 0.5 }), n);
    for (let i = 0; i < n; i++) {
      const t = (i + 0.5) / n;
      placeBetween(rungs, i, strands[0].getPoint(t), strands[1].getPoint(t), H.rung);
      rungs.setColorAt(i, new THREE.Color(H.bases[i % H.bases.length]));
    }
    g.add(rungs);
    return g;
  }

  // edge glow that is see-through in the middle: a membrane or a nuclear envelope
  function shellMaterial(color, strength = 1) {
    return new THREE.ShaderMaterial({
      uniforms: { color: { value: V(color) }, strength: { value: strength }, opacity: { value: 1 } },
      transparent: true, depthWrite: false, side: THREE.FrontSide,
      vertexShader: `
        varying vec3 vN; varying vec3 vP;
        void main() {
          vN = normalize(mat3(modelMatrix) * normal); vec4 wp = modelMatrix * vec4(position, 1.0); vP = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }`,
      fragmentShader: `
        uniform vec3 color; uniform float strength, opacity; varying vec3 vN; varying vec3 vP;
        void main() {
          float f = pow(1.0 - abs(dot(normalize(vN), normalize(cameraPosition - vP))), 2.2);
          gl_FragColor = vec4(color * (0.35 + 1.2 * f) * strength, (0.08 + 0.85 * f) * opacity);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }

  // a smooth random walk kept inside a sphere
  function walk(seed, steps, step, radius) {
    const r = K.rng(seed), pts = [V([0, 0, 0])], dir = V([1, 0, 0]);
    for (let i = 1; i < steps; i++) {
      dir.add(V([r() - 0.5, r() - 0.5, r() - 0.5]).multiplyScalar(1.4)).normalize();
      const next = pts[i - 1].clone().addScaledVector(dir, step);
      if (next.length() > radius) { dir.addScaledVector(next.clone().normalize(), -1.5).normalize(); next.copy(pts[i - 1]).addScaledVector(dir, step); }
      pts.push(next.clampLength(0, radius));
    }
    return pts;
  }

  // a cell whose nucleus has radius 1: membrane, nuclear envelope, chromatin and nucleolus
  function makeCell() {
    const C = CFG.cell, g = new THREE.Group();
    const membrane = new THREE.Mesh(new THREE.SphereGeometry(C.membrane, 96, 96), shellMaterial(C.color, 0.9));
    const nucleus = new THREE.Mesh(new THREE.SphereGeometry(1, 96, 96),
      new THREE.MeshStandardMaterial({ color: C.nucleusColor, transparent: true, opacity: C.nucleusOpacity, roughness: 0.4, depthWrite: false }));
    const H = C.chromatin, curve = new THREE.CatmullRomCurve3(walk(H.seed, H.steps, H.step, 0.85));
    const chromatin = new THREE.Mesh(new THREE.TubeGeometry(curve, H.steps * 6, H.tube, 6, false),
      new THREE.MeshStandardMaterial({ color: H.color, emissive: H.color, emissiveIntensity: 0.35, roughness: 0.5 }));
    const N = C.nucleolus, nucleolus = new THREE.Mesh(new THREE.SphereGeometry(N.radius, 48, 48), new THREE.MeshStandardMaterial({ color: N.color, roughness: 0.6 }));
    nucleolus.position.set(...N.at);
    nucleus.renderOrder = 1; membrane.renderOrder = 2;
    g.add(chromatin, nucleolus, nucleus, membrane);
    return { group: g, membrane, nucleus, chromatin, nucleolus };
  }

  // the tennis ball's seam: the classic two-lobed curve on a unit sphere
  function seamPoints(n) {
    const pts = [], a = 0.75, b = 0.25;
    for (let i = 0; i < n; i++) {
      const t = (i / n) * TAU;
      pts.push(V([a * Math.cos(t) + b * Math.cos(3 * t), a * Math.sin(t) - b * Math.sin(3 * t), 2 * Math.sqrt(a * b) * Math.sin(2 * t)]).normalize());
    }
    return pts;
  }

  function tennisBall() {
    const B = CFG.ball, [w, h] = B.size, cv = document.createElement("canvas");
    cv.width = w; cv.height = h;
    const ctx = cv.getContext("2d"), img = ctx.createImageData(w, h), seam = seamPoints(360);
    for (let j = 0; j < h; j++) {
      const lat = (0.5 - (j + 0.5) / h) * Math.PI, cl = Math.cos(lat), y = Math.sin(lat);
      for (let i = 0; i < w; i++) {
        const lon = ((i + 0.5) / w) * TAU, x = cl * Math.cos(lon), z = -cl * Math.sin(lon);
        let d = Infinity;
        for (const s of seam) d = Math.min(d, (x - s.x) ** 2 + (y - s.y) ** 2 + (z - s.z) ** 2);
        const fuzz = 0.82 + 0.18 * K.vnoise(x * B.fuzz, y * B.fuzz, z * B.fuzz), o = (j * w + i) * 4;
        const onSeam = Math.sqrt(d) < B.seam;
        for (let c = 0; c < 3; c++) img.data[o + c] = onSeam ? B.seamColor[c] : B.felt[c] * fuzz;
        img.data[o + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
    const map = new THREE.CanvasTexture(cv); map.colorSpace = THREE.SRGBColorSpace;
    return new THREE.Mesh(new THREE.SphereGeometry(1, 96, 96), new THREE.MeshStandardMaterial({ map, roughness: B.roughness }));
  }

  // the DNA spun out of the ball: a spiral on the ball's equator plane growing outward
  function threadSpiral() {
    const T = CFG.thread, pts = [], n = T.turns * 120;
    for (let i = 0; i <= n; i++) {
      const a = (i / n) * T.turns * TAU, r = T.start + T.growth * a;
      pts.push(V([r * Math.cos(a), T.wobble * Math.sin(a * 7), r * Math.sin(a)]));
    }
    pts.unshift(V([0.9, 0, 0]));
    return new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), T.segments, T.tube, 6, false),
      new THREE.MeshBasicMaterial({ color: T.color }));
  }

  // beads on a string: histone cores with the DNA wrapped 1.7 times round each, joined by linkers
  function makeSpools() {
    const S = CFG.spools, g = new THREE.Group(), pts = [], centers = [];
    const cores = new THREE.InstancedMesh(new THREE.CylinderGeometry(S.radius, S.radius, S.height, 40),
      new THREE.MeshStandardMaterial({ color: S.core, roughness: 0.55 }), S.count);
    for (let i = 0; i < S.count; i++) {
      const c = V([(i % 2 ? 1 : -1) * S.zigzag, ((S.count - 1) / 2 - i) * S.spacing, 0]);
      const axis = V([Math.cos(i * 1.3), 0.35, Math.sin(i * 1.3)]).normalize();
      const u = new THREE.Vector3().crossVectors(axis, V([0, 1, 0])).normalize(), v = new THREE.Vector3().crossVectors(axis, u);
      cores.setMatrixAt(i, new THREE.Matrix4().compose(c, new THREE.Quaternion().setFromUnitVectors(V([0, 1, 0]), axis), V([1, 1, 1])));
      const n = Math.round(S.wrap * S.pointsPerTurn);
      for (let k = 0; k <= n; k++) {
        const f = k / n, a = f * S.wrap * TAU;
        pts.push(c.clone().addScaledVector(u, S.wrapRadius * Math.cos(a)).addScaledVector(v, S.wrapRadius * Math.sin(a))
          .addScaledVector(axis, K.lerp(-0.45, 0.45, f) * S.height));
      }
      centers.push(c);
    }
    const dna = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), pts.length * 4, S.tube, 8, false),
      new THREE.MeshStandardMaterial({ color: S.dna, emissive: S.dna, emissiveIntensity: 0.25, roughness: 0.35 }));
    g.add(cores, dna);
    return { group: g, dna, centers };
  }

  // the same chain of beads in three layouts: a straight string, a coil, and folded into a ball
  function makeFold() {
    const F = CFG.fold, n = F.count;
    const string = [], coil = [], globe = walk(F.seed, n, F.step, F.globe);
    const coilHeight = (n / F.perTurn) * F.coilPitch;
    for (let i = 0; i < n; i++) {
      string.push(V([0, F.string / 2 - (i / (n - 1)) * F.string, 0]));
      const a = (i / F.perTurn) * TAU;
      coil.push(V([F.coilRadius * Math.cos(a), coilHeight / 2 - (i / F.perTurn) * F.coilPitch, F.coilRadius * Math.sin(a)]));
    }
    const beads = new THREE.InstancedMesh(new THREE.SphereGeometry(F.bead, 16, 12), new THREE.MeshStandardMaterial({ color: F.color, roughness: 0.5 }), n);
    const line = new THREE.Line(new THREE.BufferGeometry().setAttribute("position", new THREE.BufferAttribute(new Float32Array(n * 3), 3)),
      new THREE.LineBasicMaterial({ color: F.link }));
    const shell = new THREE.Mesh(new THREE.SphereGeometry(1, 96, 96), shellMaterial(F.shell, 0.8));
    const g = new THREE.Group(); g.add(beads, line, shell);
    return { group: g, beads, line, shell, layouts: [string, coil, globe] };
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure }));
    scene.background = null; R.autoClear = false;
    bgScene = backgroundScene(); bgCamera = new THREE.PerspectiveCamera(CFG.fov, K.W / K.H, 0.1, 100);
    helix = doubleHelix(); cell = makeCell(); ball = tennisBall(); thread = threadSpiral(); spools = makeSpools(); fold = makeFold();
    const L = CFG.light, key = new THREE.DirectionalLight(0xffffff, L.keyPower);
    key.position.set(...L.key);
    scene.add(helix, cell.group, ball, thread, spools.group, fold.group, key,
      new THREE.AmbientLight(0xffffff, L.ambient), new THREE.HemisphereLight(L.sky, L.ground, L.hemi));
  };

  // ---------- helpers ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const helixLength = () => CFG.helix.turns * CFG.helix.pitch;

  function reset() {
    for (const o of [helix, cell.group, ball, thread, spools.group, fold.group]) o.visible = false;
    for (const o of [cell.membrane, cell.nucleus, cell.chromatin, cell.nucleolus]) o.visible = true;
    cell.membrane.material.uniforms.opacity.value = 1;
    cell.nucleus.material.opacity = CFG.cell.nucleusOpacity;
    cell.group.position.set(0, 0, 0); cell.group.scale.setScalar(1);
    helix.scale.set(1, 1, 1); ball.scale.setScalar(1); fold.shell.material.uniforms.opacity.value = 1;
    thread.geometry.setDrawRange(0, Infinity); spools.dna.geometry.setDrawRange(0, Infinity);
  }

  // camera on a sphere around an aim point; poses blend with the distance on a log scale
  function mix(a, b, p) {
    return { at: a.at.map((v, i) => K.lerp(v, b.at[i], p)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)),
             yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) };
  }
  function view(pose) {
    const target = V(pose.at), cp = Math.cos(pose.pitch);
    camera.position.copy(target).add(V([Math.sin(pose.yaw) * cp, Math.sin(pose.pitch), Math.cos(pose.yaw) * cp]).multiplyScalar(pose.dist));
    camera.up.set(0, 1, 0); camera.lookAt(target);
    SPACE.clip(camera, pose.dist * 0.01, pose.dist * 10);
  }
  const P = CFG.pose;
  const glide = (a, b, p) => view(mix(a, b, K.ease(p)));

  const reveal = (mesh, p) => {
    const g = mesh.geometry, per = g.parameters.radialSegments * 6;
    g.setDrawRange(0, Math.round(K.clamp(p) * g.parameters.tubularSegments) * per);
  };

  // the cell at the foot of the helix, with the helix reeled in by r (0 = fully stretched)
  function lineScene(T, r) {
    helix.visible = cell.group.visible = true;
    helix.rotation.y = T * CFG.helix.spin;
    helix.scale.set(1, Math.max(0.002, 1 - r), 1);
    cell.group.scale.setScalar(CFG.lineCell / CFG.cell.membrane);
    cell.group.rotation.y = T * CFG.cell.spin;
  }

  function layoutFold(p1, p2) {
    const F = CFG.fold, [string, coil, globe] = fold.layouts, n = F.count, m = new THREE.Matrix4(), pos = fold.line.geometry.attributes.position;
    const staggered = (p, i) => K.ease(K.clamp((p * (1 + F.stagger) - F.stagger * (i / n))));
    for (let i = 0; i < n; i++) {
      const v = string[i].clone().lerp(coil[i], staggered(p1, i)).lerp(globe[i], staggered(p2, i));
      fold.beads.setMatrixAt(i, m.makeTranslation(v.x, v.y, v.z));
      pos.setXYZ(i, v.x, v.y, v.z);
    }
    fold.beads.instanceMatrix.needsUpdate = true; pos.needsUpdate = true;
    fold.line.geometry.computeBoundingSphere(); fold.beads.computeBoundingSphere();
  }

  function frame(T) {
    dust.position.set(0, (T * CFG.dust.drift) % 1, 0);
    R.clear(); R.render(bgScene, bgCamera); R.clearDepth(); R.render(scene, camera);
  }

  // ---------- 2D annotations ----------
  const inside = x => K.clamp(x, CFG.edge, K.W - CFG.edge);
  function stat(value, label, alpha) {
    K.text(value, K.W / 2, CFG.statY, { font: "stat", color: "highlight", alpha });
    if (label) K.text(label, K.W / 2, CFG.statY + 110, { font: "label", alpha });
  }
  function ring(v, t, alpha) {
    const [x, y] = project(v), c = K.ctx, G = CFG.ring;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = G.width;
    c.beginPath(); c.arc(x, y, G.radius + G.pulse * Math.sin(t * 6), 0, TAU); c.stroke(); c.restore();
  }
  function ruler(a, b, label, alpha) {
    if (alpha <= 0) return;
    const c = K.ctx, x = Math.max(a[0], b[0]) + 110, tick = 22;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("label"); c.lineWidth = 4;
    c.beginPath(); c.moveTo(x, a[1]); c.lineTo(x, b[1]);
    c.moveTo(x - tick, a[1]); c.lineTo(x + tick, a[1]); c.moveTo(x - tick, b[1]); c.lineTo(x + tick, b[1]); c.stroke(); c.restore();
    K.text(label, x + 40, (a[1] + b[1]) / 2, { font: "title", align: "left", alpha });
  }
  function tag(title, value, v, r, alpha, valueAlpha = alpha, side = 1) {
    const [x, y] = project(v), lx = inside(x + side * (r + 180)), ly = y - r * 0.6 - 90;
    K.leader(x + side * r * 0.7, y - r * 0.7, lx - side * 20, ly + 40, alpha);
    K.text(title, lx, ly - 34, { font: "label", alpha });
    if (value) K.text(value, lx, ly + 22, { font: "title", alpha: Math.min(alpha, valueAlpha) });
  }
  function widthBars(alpha) {
    const I = CFG.inset, c = K.ctx, x0 = (K.W - I.width) / 2;
    c.save(); c.globalAlpha = alpha; c.fillStyle = K.color("panel");
    c.beginPath(); c.roundRect(x0 - I.pad, I.y - 100, I.width + 2 * I.pad, I.gap + 160, I.radius); c.fill(); c.restore();
    [["DNA thread", threadMicrometers(), "accent"], ["Thinnest human hair", D.thinnestHairMicrometers, "label"]].forEach(([name, um, col], i) => {
      const y = I.y + i * I.gap;
      c.save(); c.globalAlpha = alpha; c.fillStyle = K.color(col);
      c.fillRect(x0, y - (um * I.pxPerMicrometer) / 2, I.width, um * I.pxPerMicrometer); c.restore();
      K.text(`${name}: ${fmt(um)} µm`, K.W / 2, y - 55, { font: "small", alpha });
    });
  }

  // ---------- scenes ----------
  window.SCENES = {
    // Your DNA is 2 meters long. The space it lives in, you will never see. Watch how it fits.
    hook(t, sc, T) {
      reset();
      const tm = at(sc, "2", 0.9), ts = at(sc, "The", 2.0), tn = at(sc, "never", 4.2), tw = at(sc, "Watch", 5.0);
      lineScene(T, CFG.reel * K.ease(K.seg(t, tw, sc.duration)));
      const close = { ...P.helixClose, at: [0, P.helixClose.at[1] + t * 0.6, 0], yaw: P.helixClose.yaw + t * 0.15 };
      glide(close, P.helixWide, K.seg(t, ts, tn + 0.2));
      frame(T);
      stat(`${D.dnaMeters} m`, "of DNA", K.seg(t, tm - 0.1, tm + 0.2) * (1 - K.seg(t, ts + 0.6, ts + 1.0)));
      ring(V([0, 0, 0]), t, K.seg(t, tn - 0.1, tn + 0.2));
    },

    // That is the DNA from just 1 of your cells, stretched end to end.
    unwound(t, sc, T) {
      reset();
      const tc = at(sc, "1", 1.6), tst = at(sc, "stretched", 2.7);
      const stretch = K.ease(K.seg(t, tst - 0.2, sc.duration - 0.2));
      lineScene(T, CFG.reel * (1 - stretch));
      view(mix(mix(P.helixWide, P.cellSpeck, K.ease(K.seg(t, 0, Math.min(tc, CFG.zoomToCell)))), P.helixWide, K.ease(K.seg(t, tst - 0.3, sc.duration - 0.2))));
      frame(T);
      const cellAlpha = K.seg(t, tc - 0.2, tc + 0.2) * (1 - K.seg(t, tst, tst + 0.4));
      tag("1 cell", null, V([0, 0, 0]), SPACE.screenRadius(K, camera, V([0, 0, 0]), CFG.lineCell), cellAlpha);
      ruler(project(V([0, 0, 0])), project(V([0, helixLength() * helix.scale.y, 0])), `${D.dnaMeters} m`, K.seg(t, tst + 0.2, tst + 0.6));
    },

    // It is packed into the nucleus, typically about 10 micrometers wide.
    nucleus(t, sc, T) {
      reset();
      cell.group.visible = true; cell.group.rotation.y = T * CFG.cell.spin;
      const tn = at(sc, "nucleus,", 1.4), tv = at(sc, "10", 2.9);
      glide(P.cellNear, P.nucleusNear, K.seg(t, 0, sc.duration));
      cell.membrane.material.uniforms.opacity.value = 1 - 0.6 * K.seg(t, tn, sc.duration);
      frame(T);
      const r = SPACE.screenRadius(K, camera, V([0, 0, 0]), 1);
      tag("Nucleus", `${fmt(D.nucleusMicrometers)} µm`, V([0, 0, 0]), r, K.seg(t, tn - 0.2, tn + 0.2), K.seg(t, tv - 0.2, tv + 0.1));
    },

    // Now blow that nucleus up to the size of a tennis ball.
    blowup(t, sc, T) {
      reset();
      const tb = at(sc, "blow", 0.25), tt = at(sc, "tennis", 2.6);
      const grow = K.ease(K.seg(t, tb, tt + 0.3));
      cell.group.visible = true; cell.group.rotation.y = T * CFG.cell.spin;
      cell.membrane.material.uniforms.opacity.value = 0.4 * (1 - K.seg(t, tb, tb + 0.8));
      cell.group.scale.setScalar(1 + 0.08 * grow);
      cell.nucleus.material.opacity = CFG.cell.nucleusOpacity * (1 - K.seg(t, tt - 0.2, tt + 0.3));
      cell.chromatin.visible = cell.nucleolus.visible = t < tt + 0.1;
      ball.visible = t > tt - 0.25;
      ball.scale.setScalar(Math.max(0.001, K.easeBack(K.seg(t, tt - 0.25, tt + 0.25))));
      ball.rotation.set(0.3, T * CFG.ball.spin, 0);
      glide(P.nucleusNear, P.ball, K.seg(t, 0, sc.duration));
      frame(T);
      const r = SPACE.screenRadius(K, camera, V([0, 0, 0]), 1);
      tag("Nucleus", `${fmt(D.nucleusMicrometers)} µm`, V([0, 0, 0]), r, 1 - K.seg(t, tb, tb + 0.4));
      K.pill(`× ${fmt(enlargement())}`, K.W / 2, CFG.statY, { alpha: K.seg(t, tb + 0.3, tb + 0.7), font: "title" });
      tag("Tennis ball", `${D.ballCentimeters} cm`, V([0, 0, 0]), r, K.seg(t, tt, tt + 0.3));
    },

    // The DNA inside becomes a thread 13 kilometers long, and still thinner than a human hair.
    thread(t, sc, T) {
      reset();
      ball.visible = thread.visible = true; ball.rotation.set(0.3, T * CFG.ball.spin, 0);
      const tk = at(sc, "13", 2.1), th = at(sc, "thinner", 4.1);
      reveal(thread, K.seg(t, 0.2, th));
      view(mix(mix(P.ball, P.threadStart, K.ease(K.seg(t, 0, 0.8))), P.threadWide, K.ease(K.seg(t, 0.6, th))));
      frame(T);
      const out = K.seg(t, th - 0.4, th);
      stat(`${fmt(threadKm() * K.easeOut(K.seg(t, tk - 0.4, tk + 0.5)))} km`, "of thread", K.seg(t, tk - 0.4, tk) * (1 - out));
      widthBars(K.seg(t, th - 0.1, th + 0.3));
    },

    // It is not just stuffed in. It is wound around about 30 million tiny spools.
    spools(t, sc, T) {
      reset();
      spools.group.visible = true; spools.group.rotation.y = 0.2 * Math.sin(T * 0.4);
      const tw = at(sc, "wound", 2.2), tn = at(sc, "30", 3.4);
      reveal(spools.dna, K.ease(K.seg(t, 0.1, tn)));
      glide(P.spoolClose, P.spoolWide, K.seg(t, tw - 0.6, tn + 0.4));
      frame(T);
      stat(millions(D.spools * K.easeOut(K.seg(t, tn - 0.2, tn + 0.6))), "spools in every nucleus", K.seg(t, tn - 0.2, tn + 0.1));
    },

    // Then the spools coil and fold, again and again, until it all fits.
    fold(t, sc, T) {
      reset();
      fold.group.visible = true; fold.group.rotation.y = T * 0.2;
      const tc = at(sc, "coil", 0.9), tf = at(sc, "fold,", 1.5), te = at(sc, "fits.", sc.duration - 0.6);
      layoutFold(K.seg(t, tc - 0.3, tf + 0.3), K.seg(t, tf, te));
      fold.shell.material.uniforms.opacity.value = K.seg(t, te - 0.8, te);
      const p = K.seg(t, 0, te);
      view(p < 0.4 ? mix(P.foldString, P.foldCoil, K.ease(p / 0.4)) : mix(P.foldCoil, P.foldGlobe, K.ease((p - 0.4) / 0.6)));
      frame(T);
      K.pill("coil", K.W / 2, CFG.statY, { alpha: K.seg(t, tc - 0.1, tc + 0.2) * (1 - K.seg(t, tf, tf + 0.2)), font: "title" });
      K.pill("fold", K.W / 2, CFG.statY, { alpha: K.seg(t, tf, tf + 0.2) * (1 - K.seg(t, te - 0.4, te)), font: "title" });
    },

    // 2 meters of you, folded into a speck you will never see.
    remember(t, sc, T) {
      reset();
      fold.group.visible = true; fold.group.rotation.y = T * 0.2; layoutFold(1, 1);
      cell.group.visible = true; cell.nucleus.visible = cell.chromatin.visible = cell.nucleolus.visible = false;
      const ts = at(sc, "speck", 1.8);
      glide(P.foldGlobe, P.speck, K.seg(t, 0.2, ts + 0.2));
      frame(T);
      stat(`${D.dnaMeters} m`, "folded into a speck", K.seg(t, 0, 0.3));
      ring(V([0, 0, 0]), t, K.seg(t, ts - 0.1, ts + 0.2));
    },

    // Follow for more.
    close(t, sc, T) {
      reset();
      fold.group.visible = true; fold.group.rotation.y = T * 0.2; layoutFold(1, 1);
      cell.group.visible = true; cell.nucleus.visible = cell.chromatin.visible = cell.nucleolus.visible = false;
      view(P.speck);
      frame(T);
      stat(`${D.dnaMeters} m`, "folded into a speck", 1);
      ring(V([0, 0, 0]), t, 1);
      K.pill("Follow for more", K.W / 2, K.H * 0.1, { alpha: K.seg(t, 0, 0.3), font: "label" });
    },
  };
})();
