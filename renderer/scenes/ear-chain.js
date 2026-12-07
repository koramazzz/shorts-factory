// 3D overlay for "how hearing works": the eardrum's surface atom by atom, then the ear itself in
// 3D, step by step: sound rings down the canal, the eardrum and the three ossicles rock, the stirrup
// pushes on the oval window, the cochlea unrolls into a strip that carries the travelling wave
// (high notes near the start, low notes near the end), and the inner hair cells bend and fire the
// nerve. Numbers come from topic.json data; layout, poses and look live in CFG. The ear's world
// units are millimeters; the atom stage (atom diameters) and the hair-cell stage (micrometers) keep
// their own units and sit far away from the ear, so the camera cuts between them.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.05,
    background: { top: "#0a1c27", bottom: "#220d1a", size: [4, 512] },
    dust: { count: 140, seed: 9, size: 5, opacity: 0.28, depth: [6, 30], spread: 0.6, drift: 0.04, color: [200, 220, 255] },
    light: { key: [0.5, 0.8, 1.0], keyPower: 2.4, ambient: 0.4, sky: 0xa8c8ff, ground: 0x3a1a28, hemi: 0.6 },
    // the eardrum's surface atom by atom (units: atom diameters); the drawn travel stays under 1 atom
    atoms: { at: [0, 3000, 0], cols: 11, rows: 7, radius: 0.47, bump: 0.06, seed: 3, segments: [24, 16],
             colors: [0xbcd7ff, 0xffc9b8, 0xd6c4ff, 0xc8f0e0], travel: 0.36, hz: 1.4, mark: [5, 6], markColor: 0xffd84d, drift: 0.02 },
    // the ear along x: canal (x < 0), eardrum at x = 0, middle ear, inner ear; profile points are [radius, x]
    canal: { profile: [[7, -26], [5.6, -24.6], [4.3, -22.4], [3.7, -19], [3.6, -9], [4.1, -3], [5.2, 0]], points: 64,
             radial: 64, color: [1.0, 0.62, 0.55], strength: 0.85 },
    waves: { count: 5, from: -25, to: -0.8, speed: 8, inset: 0.45, tube: 0.1, color: 0x9fe8ff, fade: 2.5 },
    drum: { depth: 1.6, curve: 1.25, rings: 24, radial: 64, color: 0xf3cfc0, opacity: 0.9, emissive: 0.12 },
    shake: { hz: 4, angle: 0.045 },               // drawn rocking (radians): the real motion is far too small to see
    bone: { color: 0xf0e4c8, roughness: 0.5, glow: 0xffc94d, glowPower: 0.55 },
    pivot: [2.4, 6.4, 0],                         // the hammer and anvil rock together about this point
    hammer: { head: { at: [1.4, 6.3, 0], radius: 1.2, scale: [0.9, 1.25, 0.9] },
              rods: [{ from: [1.85, 0, 0], to: [0.75, 3.9, 0], radius: 0.33 }, { from: [0.75, 3.9, 0], to: [1.25, 5.6, 0], radius: 0.45 }] },
    anvil: { head: { at: [3.3, 6.5, 0], radius: 1.25, scale: [1.15, 1.0, 0.9] },
             rods: [{ from: [3.7, 6.9, 0], to: [5.5, 7.6, 0], radius: 0.42 }, { from: [3.8, 5.8, 0], to: [4.8, 2.3, 0], radius: 0.36 }],
             tip: { at: [5.0, 1.9, 0], radius: 0.42 } },
    stirrup: { head: [5.5, 1.75, 0], headRadius: 0.4, crus: 0.2, arch: 1.15, plate: { x: 8.15, height: 2.8, width: 1.4, thick: 0.25 } },
    window: { tube: 0.12, margin: 0.35, gap: 0.18, color: 0xffd84d },
    vestibule: { at: [9.4, 2.4, 0], radius: 1.4 },
    // the cochlea's centre line: a conical spiral from the vestibule's floor, scaled to the data's length
    cochlea: { start: [9.4, 1.1, 0], turns: 2.75, inner: 0.18, rise: 0.36, radius: [0.62, 0.3], samples: 360, fine: 6000,
               radial: 16, color: [0.45, 0.95, 1.0], strength: 0.95, unroll: -Math.PI / 2, straightWidth: 1.9 },
    membrane: { radius: 0.09, radial: 8, color: 0xffd84d, swing: 0.75, wavelength: 0.11, hz: 2.2,
                rise: 0.32, fall: 0.07, peaks: { mid: 0.5, high: 0.12, low: 0.88 }, glow: [255, 216, 77], glowSize: 3.2 },
    pulse: { color: [140, 230, 255], size: 5, ahead: 0.9, push: 0.6 },   // the glow the stirrup sends into the fluid
    // inner hair cells in a row on the basilar membrane, under the tectorial membrane (units: micrometers)
    hair: { at: [0, -3000, 0], cells: 7, spacing: 12, body: { radius: 4.2, length: 14, y: 15 }, top: 26,
            bundle: { rows: [3.2, 5, 7], per: 7, spread: 6, gap: 1.1, vee: 0.3, radius: 0.32 },
            floor: { size: [110, 2, 26], y: 0, color: 0xff8f86, opacity: 0.7 },
            plate: { size: [110, 2.2, 22], y: 34, color: 0x9fd8ff, opacity: 0.32 },
            fiber: { top: 6.5, end: [0.25, -48, -6], control: -16, radius: 0.7, segments: 40, color: 0xffd84d },
            wave: { lambda: 70, hz: 0.8, lift: 2.2, bend: 0.38 },
            cellColor: 0xff9e8a, hairColor: 0xfff1c9, gate: [255, 216, 77], gateSize: 7, gateFloor: 0.35, focus: 3,
            cellGlow: { rest: 0.1, gate: 0.8, fire: 0.4 },
            spark: { color: [255, 226, 120], size: 11, speed: 0.8, stagger: 0.37, fade: 0.5 } },
    // camera poses: { stage, at: aim point (relative to the stage), dist, yaw, pitch, roll } (radians)
    pose: {
      atom: { stage: "atoms", at: [0.05, -0.3, 2.3], dist: 11, yaw: 0.12, pitch: 0.36 },
      overview: { at: [0, 2, 0], dist: 78, yaw: 0.3, pitch: 0.25, roll: -1.0 },
      canal: { at: [-12, 0.5, 0], dist: 52, yaw: 0.6, pitch: 0.28 },
      drum: { at: [1.5, 0.5, 0], dist: 34, yaw: -0.6, pitch: 0.15 },
      bones: { at: [4.8, 3.6, 0], dist: 27, yaw: 0.3, pitch: 0.12 },
      window: { at: [7.4, 2.4, 0], dist: 21, yaw: 0.4, pitch: 0.15 },
      cochlea: { at: [12.2, 1.2, 0.6], dist: 24, yaw: 0.22, pitch: 0.22 },
      strip: { at: [9.4, -17.8, 0], dist: 81, yaw: 0, pitch: 0 },
      dive: { at: [9.4, -13.9, 0], dist: 3, yaw: 0.5, pitch: 0.15 },
      hairWide: { stage: "hair", at: [0, 14, 0], dist: 240, yaw: 0.4, pitch: 0.2 },
      hairClose: { stage: "hair", at: [6, 27, 0], dist: 75, yaw: 0.55, pitch: 0.25 },
      hairNerve: { stage: "hair", at: [0, -6, 0], dist: 175, yaw: 0.4, pitch: 0.12 },
      hairOut: { stage: "hair", at: [0, -20, 0], dist: 330, yaw: 0.3, pitch: 0.05 },
    },
    // labels: the 3D point each one points at (mm in the ear) and where its text sits
    labels: {
      bones: { at: [3.6, 4.2, 0], side: -1, reach: 220, lift: 160 },
      eardrum: { at: [0.6, 2.75, 0], reach: 230, lift: 170 },
      hammer: { side: -1, reach: 230, lift: 150 }, anvil: { side: 1, reach: 230, lift: 150 }, stirrup: { side: -1, reach: 230, lift: -200 },
      stirrupAgain: { side: -1, reach: 220, lift: -140 },
      cochlea: { at: [12.3, 1.1, 1], reach: 220, lift: 230 },
      high: { reach: 250, lift: 40 }, low: { side: -1, reach: 250, lift: 40 },
      gates: { side: -1, reach: 200, lift: 170 },
    },
    stagger: 0.3,                                 // seconds between the three bones' labels
    statY: 330, kickerY: 250, edge: 150,
    bars: { gap: 95, drum: 50, tick: 20, width: 4, ring: 14, clear: 45, line: 46 },
    inset: { y: 420, radius: 150, x: [330, 780], pad: [90, 120], fill: "rgba(243,207,192,0.9)", window: "rgba(255,216,77,0.95)", corner: 24 },
    ring: { radius: 46, width: 4, pulse: 8 },
  };
  let K, D, R, scene, camera, bgScene, bgCamera, dust;
  let ear, atoms, hair;
  const { V } = SPACE;
  const TAU = Math.PI * 2;
  const fmt = n => Math.round(n).toLocaleString("en-US");
  const MM_PER_CM = 10;
  const drumRadius = () => (D.eardrumCm * MM_PER_CM) / 2;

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
    dust = new THREE.Points(geo, new THREE.PointsMaterial({ size: Dc.size, sizeAttenuation: false, map: dot(Dc.color),
      transparent: true, opacity: Dc.opacity, depthWrite: false }));
    s.add(dust);
    return s;
  }

  function dot(color) {
    const cv = document.createElement("canvas"); cv.width = cv.height = 64;
    const c = cv.getContext("2d"), g = c.createRadialGradient(32, 32, 0, 32, 32, 32);
    g.addColorStop(0, `rgba(${color},1)`); g.addColorStop(1, `rgba(${color},0)`);
    c.fillStyle = g; c.fillRect(0, 0, 64, 64);
    return new THREE.CanvasTexture(cv);
  }

  // edge glow that is see-through in the middle: the canal's skin, the cochlea's fluid-filled tube
  function shellMaterial(color, strength = 1, side = THREE.FrontSide) {
    return new THREE.ShaderMaterial({
      uniforms: { color: { value: V(color) }, strength: { value: strength }, opacity: { value: 1 } },
      transparent: true, depthWrite: false, side,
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

  function glowSprite(color, size) {
    const s = SPACE.glow(color); s.scale.setScalar(size); return s;
  }

  // a capsule laid from a to b
  function rod(a, b, radius, material) {
    const A = V(a), B = V(b), d = B.clone().sub(A);
    const m = new THREE.Mesh(new THREE.CapsuleGeometry(radius, d.length(), 6, 16), material);
    m.position.copy(A).add(B).multiplyScalar(0.5);
    m.quaternion.setFromUnitVectors(V([0, 1, 0]), d.normalize());
    return m;
  }

  function blob(spec, material) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(spec.radius, 32, 24), material);
    m.position.set(...spec.at);
    if (spec.scale) m.scale.set(...spec.scale);
    return m;
  }

  // a surface of revolution about x from [radius, x] profile points (the canal, the eardrum)
  function lathe(points, radial, material) {
    const m = new THREE.Mesh(new THREE.LatheGeometry(points.map(([r, x]) => new THREE.Vector2(r, x)), radial), material);
    m.rotation.z = -Math.PI / 2;                  // the lathe's y axis becomes world x
    return m;
  }

  // a tube along a polyline whose radius may change along it; update() reshapes it in place
  function liveTube(count, radial, material) {
    const geo = new THREE.BufferGeometry(), idx = [];
    geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(count * (radial + 1) * 3), 3));
    for (let i = 0; i < count - 1; i++) {
      for (let j = 0; j < radial; j++) {
        const a = i * (radial + 1) + j, b = a + radial + 1;
        idx.push(a, b, a + 1, b, b + 1, a + 1);
      }
    }
    geo.setIndex(idx);
    const mesh = new THREE.Mesh(geo, material), T = new THREE.Vector3(), U = new THREE.Vector3(), W = new THREE.Vector3(), Z = V([0, 0, 1]);
    mesh.frustumCulled = false;
    mesh.update = (points, radiusAt) => {
      const pos = geo.attributes.position;
      for (let i = 0; i < count; i++) {
        T.subVectors(points[Math.min(count - 1, i + 1)], points[Math.max(0, i - 1)]).normalize();
        U.crossVectors(T, Z).normalize(); W.crossVectors(U, T);
        const p = points[i], r = radiusAt(i / (count - 1));
        for (let j = 0; j <= radial; j++) {
          const a = (j / radial) * TAU, c = r * Math.cos(a), s = r * Math.sin(a);
          pos.setXYZ(i * (radial + 1) + j, p.x + c * U.x + s * W.x, p.y + c * U.y + s * W.y, p.z + c * U.z + s * W.z);
        }
      }
      pos.needsUpdate = true; geo.computeVertexNormals();
    };
    return mesh;
  }

  // the eardrum's surface: a sheet of atoms that rises and falls as one
  function makeAtoms() {
    const A = CFG.atoms, g = new THREE.Group(), sheet = new THREE.Group(), r = K.rng(A.seed), n = A.cols * A.rows;
    g.position.set(...A.at);
    const mesh = new THREE.InstancedMesh(new THREE.SphereGeometry(A.radius, ...A.segments),
      new THREE.MeshStandardMaterial({ roughness: 0.35, metalness: 0.05 }), n);
    const m = new THREE.Matrix4(), cx = (A.cols - 1) / 2, cz = (A.rows - 1) / 2;
    let marked = null;
    for (let row = 0, i = 0; row < A.rows; row++) {
      for (let col = 0; col < A.cols; col++, i++) {
        const p = V([col - cx, (r() - 0.5) * 2 * A.bump, row - cz]);
        mesh.setMatrixAt(i, m.makeTranslation(p.x, p.y, p.z));
        const isMark = col === A.mark[0] && row === A.mark[1];
        mesh.setColorAt(i, new THREE.Color(isMark ? A.markColor : A.colors[Math.floor(r() * A.colors.length)]));
        if (isMark) marked = p;
      }
    }
    sheet.add(mesh); g.add(sheet);
    return { group: g, sheet, marked };
  }

  function makeBones(material) {
    const S = CFG.stirrup, P = V(CFG.pivot), rocker = new THREE.Group(), stirrup = new THREE.Group();
    rocker.position.copy(P);
    const parts = [blob(CFG.hammer.head, material), ...CFG.hammer.rods.map(d => rod(d.from, d.to, d.radius, material)),
      blob(CFG.anvil.head, material), ...CFG.anvil.rods.map(d => rod(d.from, d.to, d.radius, material)), blob(CFG.anvil.tip, material)];
    for (const p of parts) { p.position.sub(P); rocker.add(p); }
    const head = V(S.head), half = S.plate.height / 2;
    stirrup.add(blob({ at: S.head, radius: S.headRadius }, material));
    for (const side of [1, -1]) {
      const curve = new THREE.QuadraticBezierCurve3(head, V([K.lerp(S.head[0], S.plate.x, 0.42), S.head[1] + side * S.arch, 0]),
        V([S.plate.x, S.head[1] + side * (half - S.crus), 0]));
      stirrup.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 24, S.crus, 10, false), material));
    }
    const plate = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, S.plate.thick, 40), material);
    plate.rotation.z = Math.PI / 2; plate.scale.set(half, 1, S.plate.width / 2);
    plate.position.set(S.plate.x, S.head[1], 0);
    stirrup.add(plate);
    return { rocker, stirrup };
  }

  // the cochlea's centre line as evenly spaced steps: planar heading, rise and length of each step
  function cochleaSteps() {
    const C = CFG.cochlea, n = C.fine, raw = [];
    for (let i = 0; i <= n; i++) {
      const u = i / n, th = Math.PI + u * C.turns * TAU, r = 1 - (1 - C.inner) * u;
      raw.push(V([r * Math.cos(th), r * Math.sin(th), C.rise * C.turns * u]));
    }
    const cum = [0];
    for (let i = 1; i <= n; i++) cum.push(cum[i - 1] + raw[i].distanceTo(raw[i - 1]));
    const scale = (D.cochleaCm * MM_PER_CM) / cum[n], m = C.samples - 1, steps = [];
    let k = 0, prev = raw[0], heading = null;
    for (let i = 1; i <= m; i++) {
      const target = (i / m) * cum[n];
      while (cum[k + 1] < target) k++;
      const p = raw[k].clone().lerp(raw[k + 1], (target - cum[k]) / (cum[k + 1] - cum[k]));
      const d = p.clone().sub(prev).multiplyScalar(scale);
      let h = Math.atan2(d.y, d.x);
      if (heading !== null) h += TAU * Math.round((heading - h) / TAU);     // unwrap
      steps.push({ heading: (heading = h), rise: d.z, length: d.length() });
      prev = p;
    }
    return steps;
  }

  // the centre line coiled (c = 1) or unrolled straight (c = 0), keeping its length
  function cochleaPath(steps, c) {
    const C = CFG.cochlea, pts = [V(C.start)], first = steps[0].heading;
    const straight = C.unroll + TAU * Math.round((first - C.unroll) / TAU);
    for (const s of steps) {
      const h = straight + c * (s.heading - straight), dz = c * s.rise, flat = Math.sqrt(s.length * s.length - dz * dz);
      pts.push(pts[pts.length - 1].clone().add(V([flat * Math.cos(h), flat * Math.sin(h), dz])));
    }
    return pts;
  }

  function makeEar() {
    const g = new THREE.Group(), C = CFG.canal, W = CFG.waves, Dr = CFG.drum, B = CFG.bone;
    const canal = lathe(new THREE.SplineCurve(C.profile.map(([r, x]) => new THREE.Vector2(r, x))).getPoints(C.points).map(v => [v.x, v.y]),
      C.radial, shellMaterial(C.color, C.strength));
    const waves = Array.from({ length: W.count }, () => {
      const m = new THREE.Mesh(new THREE.TorusGeometry(1, W.tube, 8, 64),
        new THREE.MeshBasicMaterial({ color: W.color, transparent: true, depthWrite: false }));
      m.rotation.y = Math.PI / 2;
      return m;
    });
    const profile = Array.from({ length: Dr.rings + 1 }, (_, k) => {
      const f = k / Dr.rings;
      return [Math.max(1e-3, f * drumRadius()), Dr.depth * Math.pow(1 - f, Dr.curve)];
    });
    const drum = lathe(profile, Dr.radial, new THREE.MeshStandardMaterial({ color: Dr.color, transparent: true, opacity: Dr.opacity,
      side: THREE.DoubleSide, roughness: 0.45, emissive: Dr.color, emissiveIntensity: Dr.emissive, depthWrite: false }));
    const boneMat = new THREE.MeshStandardMaterial({ color: B.color, roughness: B.roughness, emissive: B.glow, emissiveIntensity: 0 });
    const bones = makeBones(boneMat);
    const Wn = CFG.window, plate = CFG.stirrup.plate;
    const windowRing = new THREE.Mesh(new THREE.TorusGeometry(1, Wn.tube, 10, 64),
      new THREE.MeshBasicMaterial({ color: Wn.color, transparent: true, depthWrite: false }));
    windowRing.rotation.y = Math.PI / 2;
    windowRing.scale.set(plate.width / 2 + Wn.margin, plate.height / 2 + Wn.margin, 1);
    windowRing.position.set(plate.x + Wn.gap, CFG.stirrup.head[1], 0);
    const Ve = CFG.vestibule, Co = CFG.cochlea, M = CFG.membrane;
    const vestibule = new THREE.Mesh(new THREE.SphereGeometry(Ve.radius, 48, 32), shellMaterial(Co.color, Co.strength));
    vestibule.position.set(...Ve.at);
    const tube = liveTube(Co.samples, Co.radial, shellMaterial(Co.color, Co.strength, THREE.DoubleSide));
    const membrane = liveTube(Co.samples, M.radial, new THREE.MeshBasicMaterial({ color: M.color }));
    const peak = glowSprite(M.glow, M.glowSize), pulse = glowSprite(CFG.pulse.color, CFG.pulse.size);
    g.add(canal, ...waves, drum, bones.rocker, bones.stirrup, windowRing, vestibule, membrane, tube, peak, pulse);
    return { group: g, canal, waves, drum, boneMat, ...bones, windowRing, vestibule, tube, membrane, peak, pulse,
             steps: cochleaSteps() };
  }

  function makeHair() {
    const H = CFG.hair, Bu = H.bundle, g = new THREE.Group(), n = H.cells;
    g.position.set(...H.at);
    const floor = new THREE.Mesh(new THREE.BoxGeometry(...H.floor.size),
      new THREE.MeshStandardMaterial({ color: H.floor.color, transparent: true, opacity: H.floor.opacity, roughness: 0.6 }));
    floor.position.y = H.floor.y;
    const plate = new THREE.Mesh(new THREE.BoxGeometry(...H.plate.size),
      new THREE.MeshStandardMaterial({ color: H.plate.color, transparent: true, opacity: H.plate.opacity, roughness: 0.3, depthWrite: false }));
    plate.position.y = H.plate.y;
    const stalk = new THREE.CylinderGeometry(1, 1, 1, 8); stalk.translate(0, 0.5, 0);
    const hairs = new THREE.InstancedMesh(stalk, new THREE.MeshStandardMaterial({ color: H.hairColor, roughness: 0.4 }),
      n * Bu.rows.length * Bu.per);
    const fiberMat = new THREE.MeshStandardMaterial({ color: H.fiber.color, emissive: H.fiber.color, emissiveIntensity: 0.25, roughness: 0.5 });
    const cells = Array.from({ length: n }, (_, i) => {
      const x = (i - (n - 1) / 2) * H.spacing, F = H.fiber;
      const mat = new THREE.MeshStandardMaterial({ color: H.cellColor, roughness: 0.45, emissive: H.cellColor, emissiveIntensity: 0.1 });
      const body = new THREE.Mesh(new THREE.CapsuleGeometry(H.body.radius, H.body.length, 8, 24), mat);
      body.position.set(x, H.body.y, 0);
      const curve = new THREE.QuadraticBezierCurve3(V([x, F.top, 0]), V([x, F.control, 0]), V([x * F.end[0], F.end[1], F.end[2]]));
      const fiber = new THREE.Mesh(new THREE.TubeGeometry(curve, F.segments, F.radius, 8, false), fiberMat);
      const gate = glowSprite(H.gate, H.gateSize), spark = glowSprite(H.spark.color, H.spark.size);
      g.add(body, fiber, gate, spark);
      return { x, body, mat, curve, gate, spark };
    });
    g.add(floor, plate, hairs);
    return { group: g, cells, hairs };
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure }));
    scene.background = null; R.autoClear = false;
    bgScene = backgroundScene(); bgCamera = new THREE.PerspectiveCamera(CFG.fov, K.W / K.H, 0.1, 100);
    atoms = makeAtoms(); ear = makeEar(); hair = makeHair();
    const L = CFG.light, key = new THREE.DirectionalLight(0xffffff, L.keyPower);
    key.position.set(...L.key);
    scene.add(atoms.group, ear.group, hair.group, key,
      new THREE.AmbientLight(0xffffff, L.ambient), new THREE.HemisphereLight(L.sky, L.ground, L.hemi));
  };

  // ---------- camera ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const stageAt = name => (name === "atoms" ? V(CFG.atoms.at) : name === "hair" ? V(CFG.hair.at) : V([0, 0, 0]));
  const P = CFG.pose, L = CFG.labels;

  // camera on a sphere around an aim point; poses of one stage blend with the distance on a log scale
  function mix(a, b, p) {
    return { stage: a.stage, at: a.at.map((v, i) => K.lerp(v, b.at[i], p)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)),
             yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p), roll: K.lerp(a.roll || 0, b.roll || 0, p) };
  }
  function view(pose) {
    const target = V(pose.at).add(stageAt(pose.stage)), cp = Math.cos(pose.pitch);
    camera.position.copy(target).add(V([Math.sin(pose.yaw) * cp, Math.sin(pose.pitch), Math.cos(pose.yaw) * cp]).multiplyScalar(pose.dist));
    camera.up.set(0, 1, 0); camera.lookAt(target); camera.rotateZ(pose.roll || 0);
    SPACE.clip(camera, pose.dist * 0.01, pose.dist * 10);
    camera.updateMatrixWorld();
  }
  const glide = (a, b, p) => view(mix(a, b, K.ease(p)));

  function show(stage) {
    atoms.group.visible = stage === "atoms"; ear.group.visible = stage === "ear"; hair.group.visible = stage === "hair";
  }

  function frame(T) {
    dust.position.set(0, (T * CFG.dust.drift) % 1, 0);
    R.clear(); R.render(bgScene, bgCamera); R.clearDepth(); R.render(scene, camera);
  }

  // ---------- per-frame state ----------
  const sheetLift = T => (CFG.atoms.travel / 2) * Math.sin(TAU * CFG.atoms.hz * T);

  function atomStage(T) {
    show("atoms");
    atoms.sheet.position.y = sheetLift(T);
  }

  const canalRadius = x => {
    const pts = CFG.canal.profile;
    for (let i = 1; i < pts.length; i++) {
      if (x <= pts[i][1]) return K.lerp(pts[i - 1][0], pts[i][0], K.seg(x, pts[i - 1][1], pts[i][1]));
    }
    return pts[pts.length - 1][0];
  };

  // the ear with sound on: rings run down the canal, the eardrum and the ossicles rock together
  // pulse: a point for the fluid glow, or a function of the cochlea's centre line that returns one
  function earStage(T, { glow = 0, windowGlow = 0, coil = 1, wave = null, pulse = null, pulseOpacity = 1 } = {}) {
    show("ear");
    const W = CFG.waves, len = W.to - W.from, Dr = CFG.drum;
    ear.waves.forEach((m, i) => {
      const x = W.from + (((T * W.speed + (i * len) / W.count) % len) + len) % len;
      m.position.set(x, 0, 0); m.scale.setScalar(canalRadius(x) - W.inset);
      m.material.opacity = K.seg(x, W.from, W.from + W.fade) * (1 - K.seg(x, W.to - W.fade, W.to));
    });
    const theta = CFG.shake.angle * Math.sin(TAU * CFG.shake.hz * T), pivotY = CFG.pivot[1];
    ear.rocker.rotation.z = theta;
    ear.drum.scale.y = 1 + (theta * (pivotY - CFG.hammer.rods[0].from[1])) / Dr.depth;
    ear.stirrup.position.x = theta * (pivotY - CFG.stirrup.head[1]);
    ear.boneMat.emissiveIntensity = glow * CFG.bone.glowPower;
    ear.windowRing.material.opacity = windowGlow;
    ear.windowRing.visible = windowGlow > 0;
    cochlea(coil, wave, T);
    const p = typeof pulse === "function" ? pulse(ear.path) : pulse;
    ear.pulse.visible = Boolean(p) && pulseOpacity > 0;
    if (p) { ear.pulse.position.copy(p); ear.pulse.material.opacity = pulseOpacity; }
  }

  // the tube widens as it unrolls (coiled turns would touch), so the wave inside stays visible
  let tubeWidth = 1;
  const tubeRadius = u => tubeWidth * K.lerp(CFG.cochlea.radius[0], CFG.cochlea.radius[1], u);

  // the travelling wave's sideways swing at u (0 = start, 1 = far end): grows slowly, peaks, dies fast
  function swing(u, T, peakAt) {
    const M = CFG.membrane, d = u - peakAt, env = Math.exp(-((d / (d < 0 ? M.rise : M.fall)) ** 2));
    return M.swing * tubeRadius(u) * env * Math.sin(TAU * (u / M.wavelength - M.hz * T));
  }

  function cochlea(coil, wave, T) {
    const pts = cochleaPath(ear.steps, coil), n = pts.length;
    tubeWidth = K.lerp(CFG.cochlea.straightWidth, 1, coil);
    ear.tube.update(pts, tubeRadius);
    const line = pts.map((p, i) => {
      if (!wave) return p;
      const u = i / (n - 1), a = pts[Math.min(n - 1, i + 1)].clone().sub(pts[Math.max(0, i - 1)]);
      const side = V([-a.y, a.x, 0]).normalize();
      return p.clone().addScaledVector(side, swing(u, T, wave.peak) * wave.amount);
    });
    ear.membrane.update(line, () => CFG.membrane.radius);
    ear.peak.visible = Boolean(wave);
    if (wave) {
      ear.peak.position.copy(pointOn(pts, wave.peak));
      ear.peak.material.opacity = wave.amount;
    }
    ear.path = pts;
  }

  const pointOn = (pts, u) => pts[Math.round(K.clamp(u) * (pts.length - 1))].clone();

  function hairStage(T, { bend = 0, gates = 0, fire = 0 } = {}) {
    show("hair");
    const H = CFG.hair, Bu = H.bundle, m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
    let k = 0;
    hair.cells.forEach((c, i) => {
      const s = Math.sin(TAU * (c.x / H.wave.lambda - H.wave.hz * T)), lift = H.wave.lift * s, beta = bend * H.wave.bend * s;
      c.body.position.y = H.body.y + lift;
      Bu.rows.forEach((h, r) => {
        for (let j = 0; j < Bu.per; j++) {
          const z = (j / (Bu.per - 1) - 0.5) * Bu.spread;
          const base = V([c.x + (r - (Bu.rows.length - 1) / 2) * Bu.gap - Math.abs(z) * Bu.vee, H.top + lift, z]);
          q.setFromEuler(e.set(0, 0, -beta));
          hair.hairs.setMatrixAt(k++, m.compose(base, q, V([Bu.radius, h, Bu.radius])));
        }
      });
      const tall = Bu.rows[Bu.rows.length - 1], open = gates * (H.gateFloor + (1 - H.gateFloor) * Math.max(0, s) ** 2);
      c.gate.position.set(c.x + Bu.gap + tall * Math.sin(beta), H.top + lift + tall * Math.cos(beta), 0);
      c.gate.material.opacity = open;
      c.gate.visible = open > 0.01;
      c.mat.emissiveIntensity = H.cellGlow.rest + H.cellGlow.gate * open + H.cellGlow.fire * fire;
      const u = (((T * H.spark.speed + i * H.spark.stagger) % 1) + 1) % 1;
      c.spark.visible = fire > 0;
      c.spark.position.copy(c.curve.getPoint(u));
      c.spark.material.opacity = fire * (1 - u * H.spark.fade);
    });
    hair.hairs.instanceMatrix.needsUpdate = true;
  }

  // ---------- 2D annotations ----------
  const inside = x => K.clamp(x, CFG.edge, K.W - CFG.edge);
  function stat(value, label, alpha) {
    K.text(value, K.W / 2, CFG.statY, { font: "stat", color: "highlight", alpha });
    if (label) K.text(label, K.W / 2, CFG.statY + 110, { font: "label", alpha });
  }
  function kicker(str, alpha) { K.pill(str, K.W / 2, CFG.kickerY, { alpha, font: "label" }); }
  function tag(title, value, v, alpha, { side = 1, lift = 90, reach = 200, valueAlpha = alpha } = {}) {   // spec: CFG.labels.*
    if (alpha <= 0) return;
    const [x, y] = project(v), lx = inside(x + side * reach), ly = y - lift;
    K.leader(x, y, lx - side * 20, lift >= 0 ? ly + 40 : ly - 70, alpha);     // to the label's near edge
    K.text(title, lx, ly - 34, { font: "label", alpha });
    if (value) K.text(value, lx, ly + 22, { font: "title", alpha: Math.min(alpha, valueAlpha) });
  }
  // a measuring bar beside a span from screen point a to b, with its label beyond it
  // (beside: more screen x positions the bar must clear, such as the far edge of a tilted disc)
  function bar(a, b, label, alpha, { side = 1, gap = CFG.bars.gap, font = "title", beside = [] } = {}) {
    if (alpha <= 0) return;
    const B = CFG.bars, c = K.ctx, x = (side > 0 ? Math.max(a[0], b[0], ...beside) : Math.min(a[0], b[0], ...beside)) + side * gap;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("label"); c.lineWidth = B.width;
    c.beginPath(); c.moveTo(x, a[1]); c.lineTo(x, b[1]);
    for (const y of [a[1], b[1]]) { c.moveTo(x - B.tick, y); c.lineTo(x + B.tick, y); }
    c.stroke(); c.restore();
    const lines = label.split("\n"), y0 = (a[1] + b[1]) / 2 - ((lines.length - 1) * B.line) / 2;
    lines.forEach((l, i) => K.text(l, x + side * 40, y0 + i * B.line, { font, align: side > 0 ? "left" : "right", alpha }));
  }
  function ring(v, t, alpha, radius = CFG.ring.radius) {
    if (alpha <= 0) return;
    const [x, y] = project(v), c = K.ctx, G = CFG.ring;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = G.width;
    c.beginPath(); c.arc(x, y, radius + G.pulse * Math.sin(t * 6), 0, TAU); c.stroke(); c.restore();
  }
  // the eardrum's area next to the oval window's, drawn to scale
  function areas(alpha, ratioAlpha) {
    if (alpha <= 0) return;
    const I = CFG.inset, c = K.ctx, small = I.radius / Math.sqrt(D.windowRatio);
    c.save(); c.globalAlpha = alpha; c.fillStyle = K.color("panel"); c.beginPath();
    c.roundRect(I.x[0] - I.radius - I.pad[0], I.y - I.radius - I.pad[0], I.x[1] - I.x[0] + 2 * (I.radius + I.pad[0]),
      2 * I.radius + I.pad[0] + I.pad[1], I.corner);
    c.fill();
    c.fillStyle = I.fill; c.beginPath(); c.arc(I.x[0], I.y, I.radius, 0, TAU); c.fill();
    c.fillStyle = I.window; c.beginPath(); c.arc(I.x[1], I.y, small, 0, TAU); c.fill();
    c.restore();
    K.text("Eardrum", I.x[0], I.y + I.radius + 45, { font: "label", alpha });
    K.text("Window", I.x[1], I.y + I.radius + 45, { font: "label", alpha });
    K.text(`${D.windowRatio}× smaller`, I.x[1], I.y - small - 50, { font: "label", color: "highlight", alpha: Math.min(alpha, ratioAlpha) });
  }

  // ---------- scenes ----------
  window.SCENES = {
    // The quietest sound you can hear moves your eardrum less than the width of 1 atom. But 3 tiny bones never miss it. Watch how.
    hook(t, sc, T) {
      const te = at(sc, "eardrum", 3.0), tw = at(sc, "width", 4.4), tb = at(sc, "But", 5.5), t3 = at(sc, "3", 5.8), tv = at(sc, "Watch", 7.6);
      if (t < tb - 0.05) {
        atomStage(T);
        view({ ...P.atom, yaw: P.atom.yaw + t * CFG.atoms.drift });
        frame(T);
        const A = CFG.atoms, rest = atoms.marked.clone().add(V(A.at)), c = rest.clone().add(V([0, sheetLift(T), 0]));
        const r = SPACE.screenRadius(K, camera, c, A.radius), up = V([0, A.radius, 0]), half = V([0, A.travel / 2, 0]);
        const markAlpha = K.seg(t, tw - 0.3, tw);
        kicker("Your eardrum, atom by atom", K.seg(t, te - 0.2, te + 0.2));
        ring(c, t, markAlpha * 0.9, r + CFG.bars.ring);
        bar(project(c.clone().add(up)), project(c.clone().sub(up)), "1 atom", markAlpha, { side: -1, gap: r + CFG.bars.clear });
        bar(project(rest.clone().add(half)), project(rest.clone().sub(half)), "how far\nit moves", K.seg(t, tw + 0.3, tw + 0.6),
          { side: 1, gap: r + CFG.bars.clear, font: "label" });
        return;
      }
      earStage(T, { glow: K.seg(t, t3 - 0.2, t3 + 0.2) * (1 - 0.5 * K.seg(t, tv, tv + 0.6)) });
      glide(P.overview, P.canal, K.seg(t, tv, sc.duration));
      frame(T);
      tag("3 tiny bones", null, V(L.bones.at), K.seg(t, t3 - 0.1, t3 + 0.2) * (1 - K.seg(t, tv - 0.2, tv)), L.bones);
    },

    // Sound funnels in and shakes your eardrum, about 1 centimeter wide.
    canal(t, sc, T) {
      const te = at(sc, "eardrum,", 2.1), t1 = at(sc, "1", 3.0);
      earStage(T);
      glide(P.canal, P.drum, K.seg(t, 0.4, te + 0.3));
      frame(T);
      const R2 = drumRadius();
      tag("Eardrum", null, V(L.eardrum.at), K.seg(t, te - 0.2, te + 0.2), L.eardrum);
      const rim = [-1, 1].map(z => project(V([0, 0, z * R2]))[0]);
      bar(project(V([0, R2, 0])), project(V([0, -R2, 0])), `${D.eardrumCm} cm`, K.seg(t, t1 - 0.2, t1 + 0.2), { gap: CFG.bars.drum, beside: rim });
    },

    // Then 3 of your smallest bones pass the shake along.
    bones(t, sc, T) {
      const t3 = at(sc, "3", 0.3), ts = at(sc, "smallest", 0.9);
      earStage(T, { glow: K.seg(t, t3 - 0.2, t3 + 0.3) });
      glide(P.drum, P.bones, K.seg(t, 0, Math.max(0.8, t3 + 0.4)));
      frame(T);
      const names = [["Hammer", CFG.hammer.head.at, L.hammer, null], ["Anvil", CFG.anvil.head.at, L.anvil, null],
        ["Stirrup", CFG.stirrup.head, L.stirrup, `${D.stapesMm} mm`]];
      names.forEach(([name, p, spec, value], i) => {
        const t0 = t3 + i * CFG.stagger;
        tag(name, value, V(p), K.seg(t, t0 - 0.1, t0 + 0.15), { ...spec, valueAlpha: K.seg(t, ts, ts + 0.3) });
      });
    },

    // The stirrup pushes on a window 15 times smaller. Same push, 15 times the pressure.
    squeeze(t, sc, T) {
      const tw = at(sc, "window", 1.7), t15 = at(sc, "15", 2.2), ts = at(sc, "Same", 3.5);
      const S = CFG.stirrup, Pu = CFG.pulse, shove = Math.max(0, Math.sin(TAU * CFG.shake.hz * T));
      earStage(T, { glow: 0.5, windowGlow: K.seg(t, tw - 0.2, tw + 0.2),
        pulse: V([S.plate.x + Pu.ahead + shove * Pu.push, S.head[1], 0]), pulseOpacity: shove * K.seg(t, ts - 0.3, ts) });
      glide(P.bones, P.window, K.seg(t, 0, tw + 0.2));
      frame(T);
      tag("Stirrup", null, V(S.head), 1 - K.seg(t, 0.6, 1.0), L.stirrupAgain);
      areas(K.seg(t, tw - 0.2, tw + 0.2) * (1 - K.seg(t, ts - 0.1, ts + 0.2)), K.seg(t, t15 - 0.2, t15 + 0.1));
      stat(`${D.windowRatio}×`, "the pressure", K.seg(t, ts + 0.3, ts + 0.6));
    },

    // Behind it: the cochlea, a snail full of fluid. Unrolled, about 3 centimeters.
    snail(t, sc, T) {
      const tc = at(sc, "cochlea,", 1.1), tf = at(sc, "fluid.", 2.9), tu = at(sc, "Unrolled,", 3.4), t3 = at(sc, "3", 4.5);
      const unroll = K.ease(K.seg(t, tu - 0.1, t3));
      const flow = K.seg(t, tf - 0.8, tu);        // a glow runs through the fluid before it unrolls
      earStage(T, { coil: 1 - unroll, pulse: path => pointOn(path, flow), pulseOpacity: Math.sin(Math.PI * flow) });
      view(mix(mix(P.window, P.cochlea, K.ease(K.seg(t, 0, tc + 0.3))), P.strip, K.ease(K.seg(t, tu - 0.1, t3 + 0.1))));
      frame(T);
      tag("Cochlea", null, V(L.cochlea.at), K.seg(t, tc - 0.2, tc + 0.2) * (1 - K.seg(t, tu - 0.3, tu)), L.cochlea);
      bar(project(ear.path[0]), project(ear.path[ear.path.length - 1]), `${D.cochleaCm} cm`, K.seg(t, t3 - 0.2, t3 + 0.2));
    },

    // A wave rolls along it. High notes peak near the start, low notes near the end.
    map(t, sc, T) {
      const th = at(sc, "High", 1.5), tl = at(sc, "low", 3.5), M = CFG.membrane.peaks;
      const peak = t < th ? M.mid : t < tl ? K.lerp(M.mid, M.high, K.ease(K.seg(t, th - 0.2, th + 0.4)))
        : K.lerp(M.high, M.low, K.ease(K.seg(t, tl - 0.2, tl + 0.6)));
      earStage(T, { coil: 0, wave: { peak, amount: K.seg(t, 0, 0.4) } });
      const dive = K.seg(t, sc.duration - 0.45, sc.duration);
      view(mix(P.strip, P.dive, K.ease(dive)));
      frame(T);
      const hi = pointOn(ear.path, M.high), lo = pointOn(ear.path, M.low), out = 1 - dive;
      tag("High notes", `${fmt(D.highHz)} Hz`, hi, K.seg(t, th - 0.1, th + 0.3) * out, L.high);
      tag("Low notes", `${fmt(D.lowHz)} Hz`, lo, K.seg(t, tl - 0.1, tl + 0.3) * out, L.low);
    },

    // About 3,500 inner hair cells ride it. Their hairs bend, gates open, a nerve fires.
    hairs(t, sc, T) {
      const tn = at(sc, "3,500", 0.5), tt = at(sc, "Their", 3.3), tb = at(sc, "bend,", 4.3), tg = at(sc, "gates", 4.8), tf = at(sc, "nerve", 6.0);
      hairStage(T, { bend: 0.3 + 0.7 * K.seg(t, tb - 0.4, tb), gates: K.seg(t, tg - 0.2, tg + 0.2), fire: K.seg(t, tf - 0.2, tf + 0.2) });
      view(t < tf - 0.3 ? mix(P.hairWide, P.hairClose, K.ease(K.seg(t, tt - 0.6, tb))) : mix(P.hairClose, P.hairNerve, K.ease(K.seg(t, tf - 0.3, sc.duration))));
      frame(T);
      stat(fmt(D.innerHairCells * K.easeOut(K.seg(t, tn - 0.2, tn + 0.6))), "inner hair cells", K.seg(t, tn - 0.2, tn + 0.1) * (1 - K.seg(t, tt - 0.3, tt)));
      const gate = hair.cells[CFG.hair.focus].gate;
      tag("Gates open", null, gate.position.clone().add(hair.group.position), K.seg(t, tg - 0.1, tg + 0.2) * (1 - K.seg(t, tf - 0.4, tf - 0.1)),
        L.gates);
    },

    // Your brain hears it, even though
    loop(t, sc, T) {
      const tb = at(sc, "brain", 0.3), te = at(sc, "even", 1.1);
      if (t < te - 0.05) {
        hairStage(T, { bend: 1, gates: 1, fire: 1 });
        glide(P.hairNerve, P.hairOut, K.seg(t, 0, te));
        frame(T);
        K.pill("To your brain", K.W / 2, CFG.kickerY, { alpha: K.seg(t, tb - 0.2, tb + 0.1), font: "label" });
        return;
      }
      atomStage(T);
      view(P.atom);
      frame(T);
    },
  };
})();
