// 3D overlay for "the giant squid's eye": eyeballs lined up to scale in the deep sea (a human eye,
// an ostrich's, a blue whale's, the giant squid's), a soccer ball beside the squid's eye, a row of
// human eyes laid across it and across its pupil, then the lights go down and a diving sperm whale
// lights up the tiny creatures around it. Sizes come from topic.json data (1 world unit = 1 cm);
// camera framing and look live in CFG.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    sea: { top: [0.03, 0.14, 0.24], bottom: [0.0, 0.015, 0.04], darkTop: [0.0, 0.02, 0.05], darkBottom: [0.0, 0.0, 0.01] },
    snow: { count: 260, seed: 8, size: 4, opacity: 0.35, depth: [8, 40], spread: 0.7, fall: 0.025, color: [200, 225, 255] },
    light: { key: [0.45, 0.75, 1.0], power: 2.4, ambient: 0.5, dark: 0.12 },
    gap: 2.5,                                     // cm between neighbours in the line-up
    look: 0.06,                                   // how far (radians) the eyes drift as they look around
    // per eye: sclera, iris rim and centre colours, iris and pupil size as a fraction of the eye's width
    eyes: {
      human: { sclera: [0.93, 0.9, 0.88], irisOuter: [0.16, 0.3, 0.4], irisInner: [0.45, 0.62, 0.62], iris: 0.5, pupil: 0.17, veins: 0.08 },
      ostrich: { sclera: [0.55, 0.47, 0.4], irisOuter: [0.32, 0.18, 0.07], irisInner: [0.72, 0.48, 0.2], iris: 0.62, pupil: 0.3, veins: 0.0 },
      whale: { sclera: [0.72, 0.68, 0.66], irisOuter: [0.12, 0.08, 0.06], irisInner: [0.3, 0.2, 0.14], iris: 0.66, pupil: 0.24, veins: 0.1 },
      squid: { sclera: [0.42, 0.13, 0.17], irisOuter: [0.55, 0.62, 0.7], irisInner: [0.82, 0.86, 0.9], iris: 0.6, pupil: null, veins: 0.0 },
    },
    shine: { power: 90, strength: 1.1, rim: 0.35 },
    ball: { size: [1024, 512], seam: 0.012, roughness: 0.45, white: [238, 238, 232], black: [22, 22, 24], seamColor: [70, 70, 70] },
    // camera framing: fraction of the frame's width a subject fills, and where its centre sits (from the top)
    shot: {
      hook: { fill: 0.86, y: 0.43, yaw: 0.0, pitch: 0.04 },
      human: { fill: 0.42, y: 0.46, yaw: 0.25, pitch: 0.12 },
      pair: { fill: 0.86, y: 0.46, yaw: 0.2, pitch: 0.1 },
      lineup: { fill: 0.94, y: 0.5, yaw: 0.1, pitch: 0.08 },
      ball: { fill: 0.9, y: 0.48, yaw: 0.05, pitch: 0.06 },
      pupil: { fill: 1.15, y: 0.45, yaw: 0.0, pitch: 0.03 },
      deep: { fill: 0.36, y: 0.6, yaw: 0.0, pitch: 0.0 },
    },
    // a sperm whale seen from the side, nose at x = 0, tail at x = 1 (body lengths)
    whale: {
      outline: [[0, 0.02], [0.01, 0.09], [0.05, 0.11], [0.3, 0.115], [0.42, 0.1], [0.55, 0.085], [0.62, 0.09], [0.66, 0.075],
                [0.8, 0.04], [0.9, 0.022], [0.95, 0.045], [1.0, 0.06], [0.985, 0.012], [1.0, -0.035], [0.95, -0.02],
                [0.9, -0.018], [0.78, -0.04], [0.6, -0.085], [0.42, -0.1], [0.25, -0.095], [0.12, -0.07], [0.04, -0.05],
                [0.015, -0.035]],
      length: 130, at: [-65, 85, -200], enter: 160, bob: 4, tilt: -0.12, color: [0.03, 0.06, 0.09], opacity: 0.9,
      glow: { count: 900, seed: 3, size: 9, color: [0.35, 1.0, 0.85], halo: 0.06, wake: 0.6, twinkle: 5 },
    },
    rise: 0.45,                                   // seconds an object takes to pop in
    stagger: 0.12,                                // seconds between the eyes of a row
    pillY: 0.715,                                 // pills sit this far down the frame: under the subject, above the captions
    edge: 120, labelGap: 26, minLabelRadius: 30, rowAhead: 0.5,
    ruler: { tick: 18, width: 4, gap: 46 },
    ring: { width: 5, pulse: 6 },
    dash: [14, 12],
  };
  let K, D, R, scene, camera, bgScene, bgCamera, rowScene, sea, snow, key, ambient;
  let eyes, ball, row, whale, glowPts;
  const { V } = SPACE;
  const TAU = Math.PI * 2;
  const eyeMaterials = [];
  const hfov = () => 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(CFG.fov) / 2) * K.W / K.H);
  const ballCm = () => D.soccerBallCircumferenceCm / Math.PI;
  const cm = n => `${n < 10 ? n.toFixed(1).replace(/\.0$/, "") : Math.round(n)} cm`;

  // ---------- builders ----------
  function seaBackdrop() {
    const S = CFG.sea;
    sea = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: { top: { value: V(S.top) }, bottom: { value: V(S.bottom) }, darkTop: { value: V(S.darkTop) },
                  darkBottom: { value: V(S.darkBottom) }, dark: { value: 0 } },
      depthWrite: false, depthTest: false,
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 1.0, 1.0); }`,
      fragmentShader: `
        uniform vec3 top, bottom, darkTop, darkBottom; uniform float dark; varying vec2 vUv;
        void main() {
          vec3 lit = mix(bottom, top, pow(vUv.y, 1.6)), night = mix(darkBottom, darkTop, vUv.y);
          gl_FragColor = vec4(mix(lit, night, dark), 1.0);
          #include <colorspace_fragment>
        }`,
    }));
    const Sn = CFG.snow, r = K.rng(Sn.seed), pos = new Float32Array(Sn.count * 3);
    for (let i = 0; i < Sn.count; i++) {
      const z = K.lerp(Sn.depth[0], Sn.depth[1], r());
      pos.set([(r() - 0.5) * z * Sn.spread * 2, (r() - 0.5) * z * Sn.spread * 2 * K.H / K.W, -z], i * 3);
    }
    const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    snow = new THREE.Points(geo, new THREE.PointsMaterial({ size: Sn.size, sizeAttenuation: false, map: dotSprite(Sn.color),
      transparent: true, opacity: Sn.opacity, depthWrite: false }));
    const s = new THREE.Scene(); s.add(sea, snow);
    return s;
  }

  function dotSprite(color) {
    const cv = document.createElement("canvas"); cv.width = cv.height = 64;
    const c = cv.getContext("2d"), g = c.createRadialGradient(32, 32, 0, 32, 32, 32);
    g.addColorStop(0, `rgba(${color},1)`); g.addColorStop(1, `rgba(${color},0)`);
    c.fillStyle = g; c.fillRect(0, 0, 64, 64);
    return new THREE.CanvasTexture(cv);
  }

  // an eyeball looking down its local +z: sclera, a fibrous iris, a black pupil and a wet shine
  function eyeMaterial(look, pupil) {
    const S = CFG.shine;
    const m = new THREE.ShaderMaterial({
      uniforms: {
        sclera: { value: V(look.sclera) }, irisOuter: { value: V(look.irisOuter) }, irisInner: { value: V(look.irisInner) },
        iris: { value: look.iris }, pupil: { value: pupil }, veins: { value: look.veins },
        lightDir: { value: V(CFG.light.key).normalize() }, light: { value: 1 }, ambient: { value: CFG.light.ambient },
        shinePower: { value: S.power }, shine: { value: S.strength }, rim: { value: S.rim },
      },
      vertexShader: `
        varying vec3 vN; varying vec3 vP; varying vec3 vL;
        void main() {
          vL = normalize(position); vN = normalize(mat3(modelMatrix) * normal); vec4 wp = modelMatrix * vec4(position, 1.0); vP = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }`,
      fragmentShader: `
        uniform vec3 sclera, irisOuter, irisInner, lightDir; uniform float iris, pupil, veins, light, ambient, shinePower, shine, rim;
        varying vec3 vN; varying vec3 vP; varying vec3 vL;
        float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        void main() {
          float r = length(vL.xy) * step(0.0, vL.z) + step(vL.z, 0.0) * 2.0;   // distance from the eye's axis, front half only
          float a = atan(vL.y, vL.x);
          float fibre = 0.75 + 0.25 * h(vec2(floor(a * 60.0), 1.0)) + 0.1 * sin(a * 140.0);
          vec3 col = sclera * (1.0 - veins * smoothstep(0.55, 1.0, r) * (0.5 + 0.5 * sin(a * 23.0 + r * 9.0)));
          float ir = iris, pr = pupil;                                        // fractions of the width = radii on the unit sphere
          vec3 irisCol = mix(irisInner, irisOuter, smoothstep(pr, ir, r)) * fibre;
          irisCol *= 1.0 - 0.6 * smoothstep(ir * 0.85, ir, r);                 // dark ring at the iris edge
          col = mix(col, irisCol, 1.0 - smoothstep(ir - 0.01, ir + 0.01, r));
          col = mix(col, vec3(0.005), 1.0 - smoothstep(pr - 0.006, pr + 0.006, r));
          vec3 n = normalize(vN), v = normalize(cameraPosition - vP);
          float lit = max(dot(n, lightDir), 0.0);
          col = pow(col, vec3(2.2)) * (ambient + 1.2 * lit) * light;
          col += vec3(1.0) * pow(max(dot(n, normalize(lightDir + v)), 0.0), shinePower) * shine * light;
          col += vec3(0.4, 0.6, 0.8) * pow(1.0 - max(dot(n, v), 0.0), 3.0) * rim * light;
          gl_FragColor = vec4(col, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
    eyeMaterials.push(m);
    return m;
  }

  function eyeMesh(look, pupil, segments = 96) {
    return new THREE.Mesh(new THREE.SphereGeometry(1, segments, segments), eyeMaterial(look, pupil));
  }

  // a soccer ball: black pentagons on the icosahedron's 12 vertices, white hexagons on its 20 faces
  function soccerBall() {
    const B = CFG.ball, [w, h] = B.size, cv = document.createElement("canvas");
    cv.width = w; cv.height = h;
    const ico = new THREE.IcosahedronGeometry(1, 0), p = ico.attributes.position, verts = [], faces = [];
    for (let i = 0; i < p.count; i++) {
      const v = V([p.getX(i), p.getY(i), p.getZ(i)]).normalize();
      if (!verts.some(u => u.distanceTo(v) < 1e-3)) verts.push(v);
    }
    for (let i = 0; i < p.count; i += 3) {
      faces.push(V([0, 0, 0]).add(V([p.getX(i), p.getY(i), p.getZ(i)])).add(V([p.getX(i + 1), p.getY(i + 1), p.getZ(i + 1)]))
        .add(V([p.getX(i + 2), p.getY(i + 2), p.getZ(i + 2)])).normalize());
    }
    const centres = [...verts.map(v => [v, true]), ...faces.map(f => [f, false])];
    const ctx = cv.getContext("2d"), img = ctx.createImageData(w, h);
    for (let j = 0; j < h; j++) {
      const lat = (0.5 - (j + 0.5) / h) * Math.PI, cl = Math.cos(lat), y = Math.sin(lat);
      for (let i = 0; i < w; i++) {
        const lon = ((i + 0.5) / w) * TAU, x = cl * Math.cos(lon), z = -cl * Math.sin(lon);
        let best = -2, second = -2, dark = false;
        for (const [c, pent] of centres) {
          const d = c.x * x + c.y * y + c.z * z;
          if (d > best) { second = best; best = d; dark = pent; } else if (d > second) second = d;
        }
        const col = best - second < B.seam ? B.seamColor : dark ? B.black : B.white, o = (j * w + i) * 4;
        img.data[o] = col[0]; img.data[o + 1] = col[1]; img.data[o + 2] = col[2]; img.data[o + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
    const map = new THREE.CanvasTexture(cv); map.colorSpace = THREE.SRGBColorSpace;
    return new THREE.Mesh(new THREE.SphereGeometry(1, 96, 96), new THREE.MeshStandardMaterial({ map, roughness: B.roughness }));
  }

  // the whale's dark body and the glowing creatures around it (outline, body and a trailing wake)
  function makeWhale() {
    const Wh = CFG.whale, G = Wh.glow, outline = Wh.outline.map(([x, y]) => new THREE.Vector2(x, y));
    const shape = new THREE.Shape(); shape.splineThru([...outline, outline[0]]);
    const body = new THREE.Mesh(new THREE.ShapeGeometry(shape, 48), new THREE.MeshBasicMaterial({
      color: new THREE.Color(...Wh.color), transparent: true, opacity: 0, depthWrite: false }));
    const edge = shape.getSpacedPoints(G.count), r = K.rng(G.seed);
    const pos = new Float32Array(G.count * 3), phase = new Float32Array(G.count), order = new Float32Array(G.count);
    for (let i = 0; i < G.count; i++) {
      const e = edge[Math.floor(r() * edge.length)], wake = r() < 0.25;
      const x = wake ? 1 + r() * G.wake : e.x + (r() - 0.5) * G.halo, y = wake ? (r() - 0.5) * 0.12 * (1 + x) : e.y + (r() - 0.5) * G.halo;
      pos.set([x, y, (r() - 0.5) * 0.05], i * 3);
      phase[i] = r() * TAU; order[i] = K.clamp(x / (1 + G.wake)) * 0.6 + r() * 0.4;   // lights up nose first, wake last
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    geo.setAttribute("phase", new THREE.BufferAttribute(phase, 1));
    geo.setAttribute("order", new THREE.BufferAttribute(order, 1));
    glowPts = new THREE.Points(geo, new THREE.ShaderMaterial({
      uniforms: { time: { value: 0 }, reveal: { value: 0 }, size: { value: G.size }, color: { value: V(G.color) }, twinkle: { value: G.twinkle } },
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `
        attribute float phase; attribute float order; uniform float time, reveal, size, twinkle; varying float vA;
        void main() {
          vA = smoothstep(order, order + 0.1, reveal) * (0.45 + 0.55 * sin(time * twinkle + phase));
          gl_PointSize = size; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }`,
      fragmentShader: `
        uniform vec3 color; varying float vA;
        void main() { float d = length(gl_PointCoord - 0.5); gl_FragColor = vec4(color * vA * smoothstep(0.5, 0.0, d), 1.0); }`,
    }));
    const g = new THREE.Group(); g.add(body, glowPts);
    g.scale.setScalar(Wh.length); g.position.set(...Wh.at); g.rotation.z = Wh.tilt;
    return { group: g, body };
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.1, far: 5000 }));
    scene.background = null; R.autoClear = false;
    bgScene = seaBackdrop(); bgCamera = new THREE.PerspectiveCamera(CFG.fov, K.W / K.H, 0.1, 100);
    rowScene = new THREE.Scene();

    // the line-up, left to right, resting on y = 0
    let x = 0;
    eyes = Object.fromEntries(D.eyes.map(e => {
      const r = e.cm / 2, pupil = CFG.eyes[e.id].pupil ?? D.squidPupilCm / e.cm, mesh = eyeMesh(CFG.eyes[e.id], pupil);
      const at = V([x + r, r, 0]); x += 2 * r + CFG.gap;
      scene.add(mesh);
      return [e.id, { ...e, r, at, mesh }];
    }));
    const rb = ballCm() / 2;
    ball = { r: rb, at: V([x + rb, rb, 0]), mesh: soccerBall() };
    scene.add(ball.mesh);

    // human eyes laid across the squid's eye, drawn after it so they sit on top
    const human = eyes.human, squid = eyes.squid;
    row = Array.from({ length: Math.floor(squid.cm / human.cm) }, () => eyeMesh(CFG.eyes.human, CFG.eyes.human.pupil, 48));
    rowScene.add(...row);

    whale = makeWhale();
    scene.add(whale.group);
    key = new THREE.DirectionalLight(0xffffff, CFG.light.power); key.position.set(...CFG.light.key);
    ambient = new THREE.AmbientLight(0xbfd8ff, CFG.light.ambient);
    scene.add(key, ambient);
    rowScene.add(key.clone(), ambient.clone());
  };

  // ---------- helpers ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const radiusPx = (v, r) => SPACE.screenRadius(K, camera, v, r);
  const inside = x => K.clamp(x, CFG.edge, K.W - CFG.edge);

  function reset(T) {
    for (const e of Object.values(eyes)) { e.mesh.visible = false; e.mesh.scale.setScalar(e.r); e.mesh.position.copy(e.at); }
    ball.mesh.visible = false; ball.mesh.scale.setScalar(ball.r); ball.mesh.position.copy(ball.at);
    ball.mesh.rotation.set(0.4, -0.6, 0);
    for (const m of row) m.visible = false;
    whale.group.visible = false; whale.body.material.opacity = 0;
    glowPts.material.uniforms.reveal.value = 0; glowPts.material.uniforms.time.value = T;
    darkness(0);
  }
  function darkness(p) {
    const level = K.lerp(1, CFG.light.dark, p);
    for (const m of eyeMaterials) m.uniforms.light.value = level;
    key.intensity = CFG.light.power * level; ambient.intensity = CFG.light.ambient * level;
    sea.material.uniforms.dark.value = p;
  }
  function show(id, p, T) {                      // an object pops in at p 0..1 and keeps looking around
    const o = id === "ball" ? ball : eyes[id];
    o.mesh.visible = p > 0;
    o.mesh.scale.setScalar(o.r * Math.max(0.001, K.easeBack(p)));
    o.mesh.position.set(o.at.x, o.r * Math.max(0.001, K.easeBack(p)), o.at.z);
    if (id !== "ball") gaze(o.mesh, T, o.cm);
  }
  function gaze(mesh, T, seed) {
    mesh.lookAt(camera.position);
    mesh.rotateY(CFG.look * Math.sin(T * 0.7 + seed)); mesh.rotateX(CFG.look * 0.6 * Math.sin(T * 0.5 + seed * 2));
  }

  // the whale glides in from the left (p 0..1) and bobs; its body and glow fade with opacity and reveal
  function swim(T, p, opacity, reveal) {
    const Wh = CFG.whale, s = eyes.squid.at;
    whale.group.visible = opacity > 0 || reveal > 0;
    whale.group.position.set(s.x + Wh.at[0] - Wh.enter * (1 - p), s.y + Wh.at[1] + Wh.bob * Math.sin(T * 0.8), s.z + Wh.at[2]);
    whale.body.material.opacity = opacity;
    glowPts.material.uniforms.reveal.value = reveal;
  }

  // camera framing a box (centre, width, height) so it fills `fill` of the frame's width
  function pose(centre, width, height, s) {
    const dist = Math.max(width / (s.fill * 2 * Math.tan(hfov() / 2)), height / (0.8 * 2 * Math.tan(THREE.MathUtils.degToRad(CFG.fov) / 2)));
    const visH = 2 * dist * Math.tan(THREE.MathUtils.degToRad(CFG.fov) / 2);
    return { at: [centre.x, centre.y + (s.y - 0.5) * visH, centre.z], dist, yaw: s.yaw, pitch: s.pitch };
  }
  function span(ids, s) {                        // a pose framing several objects of the line-up
    const objs = ids.map(id => (id === "ball" ? ball : eyes[id]));
    const x0 = Math.min(...objs.map(o => o.at.x - o.r)), x1 = Math.max(...objs.map(o => o.at.x + o.r));
    const h = Math.max(...objs.map(o => 2 * o.r));
    return pose(V([(x0 + x1) / 2, h / 2, 0]), x1 - x0, h, s);
  }
  const on = (id, s) => span([id], s);
  function mix(a, b, p) {
    return { at: a.at.map((v, i) => K.lerp(v, b.at[i], p)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)),
             yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) };
  }
  function view(p) {
    const target = V(p.at), cp = Math.cos(p.pitch);
    camera.position.copy(target).add(V([Math.sin(p.yaw) * cp, Math.sin(p.pitch), Math.cos(p.yaw) * cp]).multiplyScalar(p.dist));
    camera.up.set(0, 1, 0); camera.lookAt(target);
    SPACE.clip(camera, p.dist * 0.02, p.dist * 40);
  }
  const glide = (a, b, p) => view(mix(a, b, K.ease(p)));

  // n human eyes side by side across the squid eye's front, centred, popping in one after another
  function layRow(n, p, T) {
    const s = eyes.squid, h = eyes.human, right = V([1, 0, 0]).applyQuaternion(camera.quaternion);
    const toCam = camera.position.clone().sub(s.at).normalize();
    const centre = s.at.clone().addScaledVector(toCam, CFG.rowAhead);
    row.forEach((m, i) => {
      const k = K.clamp(p * (n + 2) * CFG.stagger / CFG.rise - i * CFG.stagger / CFG.rise);
      m.visible = i < n && k > 0;
      m.scale.setScalar(h.r * Math.max(0.001, K.easeBack(k)));
      m.position.copy(centre).addScaledVector(right, (i - (n - 1) / 2) * h.cm);
      gaze(m, T, i);
    });
  }

  function frame(T) {
    snow.position.set(0, -((T * CFG.snow.fall * 40) % 20) + 10, 0);
    R.clear(); R.render(bgScene, bgCamera); R.clearDepth(); R.render(scene, camera);
    R.clearDepth(); R.render(rowScene, camera);
  }

  // ---------- 2D annotations ----------
  function label(id, name, value, alpha, valueAlpha = alpha) {
    const o = id === "ball" ? ball : eyes[id];
    if (!o.mesh.visible) return;
    const c = o.mesh.position, r = radiusPx(c, o.mesh.scale.x), [x, y] = project(c), lx = inside(x);
    if (r < CFG.minLabelRadius && !name) return;
    const top = y - r - CFG.labelGap;
    K.text(value, lx, top - 30, { font: "title", alpha: valueAlpha });
    if (name) K.text(name, lx, top - 100, { font: "label", alpha });
  }
  function ruler(id, text, alpha) {             // a bracket across an object's width, above it
    if (alpha <= 0) return;
    const o = eyes[id], c = o.mesh.position, [x, y] = project(c), r = radiusPx(c, o.mesh.scale.x), G = CFG.ruler;
    const yy = y - r - G.gap, ctx = K.ctx;
    ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = K.color("highlight"); ctx.lineWidth = G.width;
    ctx.beginPath(); ctx.moveTo(x - r, yy); ctx.lineTo(x + r, yy);
    ctx.moveTo(x - r, yy - G.tick); ctx.lineTo(x - r, yy + G.tick); ctx.moveTo(x + r, yy - G.tick); ctx.lineTo(x + r, yy + G.tick);
    ctx.stroke(); ctx.restore();
    K.text(text, x, yy - 60, { font: "stat", color: "highlight", alpha });
  }
  function pupilRing(t, alpha) {
    if (alpha <= 0) return;
    const s = eyes.squid, [x, y] = project(s.mesh.position), r = radiusPx(s.mesh.position, s.r) * D.squidPupilCm / s.cm, ctx = K.ctx;
    ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = K.color("highlight"); ctx.lineWidth = CFG.ring.width;
    ctx.beginPath(); ctx.arc(x, y, r + CFG.ring.pulse * (1 + Math.sin(t * 6)), 0, TAU); ctx.stroke(); ctx.restore();
  }
  function reach(alpha) {                       // dashed line from the squid's eye to the whale's glow
    if (alpha <= 0) return;
    const [x1, y1] = project(eyes.squid.mesh.position), w = whale.group, mid = V([0.3, 0, 0]).applyMatrix4(w.matrixWorld);
    const [x2, y2] = project(mid), ctx = K.ctx, r = radiusPx(eyes.squid.mesh.position, eyes.squid.r);
    ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = K.color("label"); ctx.lineWidth = 4; ctx.setLineDash(CFG.dash);
    ctx.beginPath(); ctx.moveTo(x1, y1 - r - 10); ctx.lineTo(x2, y2 + 60); ctx.stroke(); ctx.restore();
    K.text(`over ${D.warningMeters} m`, inside((x1 + x2) / 2 + 150), (y1 - r + y2) / 2, { font: "title", color: "highlight", alpha });
  }

  // ---------- scenes ----------
  const S = CFG.shot;
  window.SCENES = {
    // You could line up 11 of your eyes across this one. 27 centimeters, made to spot a killer before it strikes. How?
    hook(t, sc, T) {
      reset(T);
      const tl = at(sc, "line", 0.7), tn = at(sc, "27", 3.8), tk = at(sc, "killer", 5.9), th = at(sc, "How?", 7.6);
      view(mix(on("squid", S.hook), on("squid", { ...S.hook, fill: S.hook.fill * 1.08 }), K.ease(K.seg(t, tk, sc.duration))));
      show("squid", 1, T);
      layRow(row.length, K.seg(t, tl, tn) * (1 - K.seg(t, tk - 0.3, tk + 0.1)), T);
      darkness(0.5 * K.seg(t, tk - 0.2, th));
      frame(T);
      ruler("squid", cm(eyes.squid.cm), K.seg(t, tn - 0.15, tn + 0.15));
      K.pill(`${row.length} × your eye`, K.W / 2, K.H * CFG.pillY, { font: "label", alpha: K.seg(t, tl + 0.5, tl + 0.8) * (1 - K.seg(t, tk - 0.3, tk)) });
    },

    // Yours: about 24 millimeters.
    human(t, sc, T) {
      reset(T);
      const tv = at(sc, "24", 1.0);
      view(mix(on("human", { ...S.human, fill: S.human.fill * 0.85 }), on("human", S.human), K.ease(K.seg(t, 0, sc.duration))));
      show("human", K.seg(t, 0, CFG.rise), T);
      frame(T);
      label("human", "Your eye", `${Math.round(eyes.human.cm * 10)} mm`, K.seg(t, 0.1, 0.4), K.seg(t, tv - 0.15, tv + 0.15));
    },

    // An ostrich eye: 5 centimeters. Bigger than its own brain.
    ostrich(t, sc, T) {
      reset(T);
      const to = at(sc, "ostrich", 0.2), tv = at(sc, "5", 1.1), tb = at(sc, "Bigger", 2.0);
      glide(on("human", S.human), span(["human", "ostrich"], S.pair), K.seg(t, 0, to + 0.8));
      show("human", 1, T); show("ostrich", K.seg(t, to, to + CFG.rise), T);
      frame(T);
      label("human", null, `${Math.round(eyes.human.cm * 10)} mm`, 1);
      label("ostrich", "Ostrich", cm(eyes.ostrich.cm), K.seg(t, to + 0.2, to + 0.5), K.seg(t, tv - 0.15, tv + 0.15));
      K.pill("bigger than its brain", K.W / 2, K.H * CFG.pillY, { font: "label", alpha: K.seg(t, tb - 0.1, tb + 0.2) });
    },

    // The blue whale, the largest animal ever: 11 centimeters.
    whale(t, sc, T) {
      reset(T);
      const tw = at(sc, "blue", 0.3), tv = at(sc, "11", 2.8);
      glide(span(["human", "ostrich"], S.pair), span(["human", "ostrich", "whale"], S.pair), K.seg(t, 0, tw + 0.9));
      show("human", 1, T); show("ostrich", 1, T); show("whale", K.seg(t, tw, tw + CFG.rise), T);
      frame(T);
      label("ostrich", null, cm(eyes.ostrich.cm), 1);
      label("whale", "Blue whale", cm(eyes.whale.cm), K.seg(t, tw + 0.2, tw + 0.5), K.seg(t, tv - 0.15, tv + 0.15));
    },

    // Now the giant squid: 27 centimeters. Wider than a soccer ball.
    squid(t, sc, T) {
      reset(T);
      const ts = at(sc, "giant", 0.6), tv = at(sc, "27", 1.6), tb = at(sc, "soccer", 3.7);
      const lineup = span(["human", "ostrich", "whale", "squid"], S.lineup), pair = span(["squid", "ball"], S.ball);
      view(t < tb - 0.6 ? mix(span(["human", "ostrich", "whale"], S.pair), lineup, K.ease(K.seg(t, 0, ts + 0.9)))
                        : mix(lineup, pair, K.ease(K.seg(t, tb - 0.6, tb + 0.6))));
      for (const id of ["human", "ostrich", "whale"]) show(id, 1, T);
      show("squid", K.seg(t, ts, ts + CFG.rise), T);
      show("ball", K.seg(t, tb - 0.4, tb - 0.4 + CFG.rise), T);
      ball.mesh.rotation.z = -2 * (1 - K.easeOut(K.seg(t, tb - 0.4, tb + 0.4)));
      frame(T);
      const back = 1 - K.seg(t, tb - 0.6, tb - 0.3);
      for (const id of ["ostrich", "whale"]) label(id, null, cm(eyes[id].cm), back);
      label("squid", "Giant squid", cm(eyes.squid.cm), K.seg(t, ts + 0.2, ts + 0.5), K.seg(t, tv - 0.15, tv + 0.15));
      label("ball", "Soccer ball", cm(ballCm()), K.seg(t, tb, tb + 0.3));
    },

    // Its pupil alone is 9 centimeters, almost 4 of your eyes.
    pupil(t, sc, T) {
      reset(T);
      const tp = at(sc, "pupil", 0.3), tv = at(sc, "9", 1.4), tf = at(sc, "almost", 2.4);
      glide(span(["squid", "ball"], S.ball), on("squid", S.pupil), K.seg(t, 0, tp + 0.8));
      show("squid", 1, T); show("ball", 1, T);
      layRow(Math.ceil(D.squidPupilCm / eyes.human.cm), K.seg(t, tf, tf + 0.8), T);
      frame(T);
      pupilRing(t, K.seg(t, tp, tp + 0.3) * (1 - K.seg(t, tf, tf + 0.3)));
      const [x, y] = project(eyes.squid.mesh.position), r = radiusPx(eyes.squid.mesh.position, eyes.squid.r);
      K.text(cm(D.squidPupilCm), x, y - r * D.squidPupilCm / eyes.squid.cm - 70, { font: "stat", color: "highlight", alpha: K.seg(t, tv - 0.15, tv + 0.15) });
    },

    // It lives where hardly any sunlight is left. Its killer: the sperm whale.
    dark(t, sc, T) {
      reset(T);
      const tk = at(sc, "killer:", 2.8), tw = at(sc, "sperm", 3.6);
      glide(on("squid", S.pupil), on("squid", S.deep), K.seg(t, 0.3, tk));
      show("squid", 1, T);
      darkness(K.ease(K.seg(t, 0.2, 2.2)));
      swim(T, K.ease(K.seg(t, tk - 0.6, sc.duration)), CFG.whale.opacity * K.seg(t, tk - 0.2, tw + 0.3), 0);
      frame(T);
      const mid = V([0.4, 0.15, 0]).applyMatrix4(whale.group.matrixWorld), [x, y] = project(mid);
      K.text("Sperm whale", inside(x), y - 80, { font: "label", alpha: K.seg(t, tw - 0.1, tw + 0.2) });
    },

    // A diving whale sets tiny creatures glowing. That eye sees it from over 120 meters.
    glow(t, sc, T) {
      reset(T);
      const tg = at(sc, "sets", 1.1), te = at(sc, "That", 3.2), tv = at(sc, "120", 5.3);
      view(on("squid", S.deep));
      show("squid", 1, T); darkness(1);
      swim(T, 1, CFG.whale.opacity, 1.1 * K.seg(t, tg - 0.2, te));
      frame(T);
      reach(K.seg(t, te, te + 0.4) * K.seg(t, tv - 0.6, tv - 0.2));
    },

    // Time to jet away. Staying alive down there takes an eye so big that
    loop(t, sc, T) {
      reset(T);
      const tj = at(sc, "jet", 0.5), ts = at(sc, "Staying", 1.1), gone = K.seg(t, tj, ts + 0.6);
      glide(on("squid", S.deep), on("squid", S.hook), K.seg(t, ts, sc.duration));
      show("squid", 1, T);
      darkness(1 - K.ease(K.seg(t, ts, sc.duration)));
      swim(T, 1, CFG.whale.opacity * (1 - gone), 1.1 * (1 - gone));
      frame(T);
    },
  };
})();
