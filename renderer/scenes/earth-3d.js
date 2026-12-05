// 3D overlay for the Earth video: a lit globe built from NASA maps (day surface, night lights,
// clouds) with a thin atmosphere, a basketball, a tissue, and true-scale props on a basketball-sized
// Earth (Everest, paper, the air, the edge of space, the space station), filmed by a camera that
// follows the narration. Layout, camera poses and look live in CFG; facts come from topic.json.
"use strict";
(() => {
  const CFG = {
    fov: 35,
    sun: [-0.45, 0.3, 0.85],                   // direction the sunlight comes from (world space)
    earth: { segments: 192, spin: 0.035, phase: -1.75, tilt: 0.41, atmosphere: 1.022, cloudDrift: 0.004 },
    look: { exposure: 1.0, nightGain: 0.8, oceanShine: 0.55, rim: 0.85, cloudOpacity: 0.85, haze: [0.025, 0.06, 0.15] },
    stars: { count: 1400, seed: 5, radius: 40, size: 0.05, brightness: 0.55 },
    wide: { distance: 3.7, height: 0.05, aimY: -0.22 },
    horizon: { from: [0.0, 0.62, 1.04], to: [0.0, 0.58, 0.98], target: [0.0, 1.35, -0.6], roll: 0.06 },
    hook: { startScale: 1.0, endScale: 0.42, y: 0.1, labelGap: 0.62, pulse: 1.4 },
    stack: { earthY: 0.52, ballY: -0.42, radius: 0.33, swap: 0.35 },
    ball: { size: [2048, 1024], pebble: 220, seam: 0.012, color: [214, 98, 36], roughness: 0.62, bump: 0.012 },
    tissue: { size: [1.6, 2.0], folds: 0.045, sweep: 0.9, gap: 0.12, cover: 1.15, tilt: 0.35, opacity: 0.96 },
    // macro shots on the basketball-sized Earth: 1 unit = the ball's radius = 120 mm
    // (all lengths below in mm): a low camera a few millimeters from the props, Everest left, paper right
    macro: {
      mmPerUnit: 120, distance: 6, eye: 0.9, aim: 0.05, liftDistance: 9, liftEye: 2.4, liftAim: 1.0, drift: 0.1,
      everestBase: 0.3, lateral: 0.45, sheetLength: 1.2, sheetDepth: 0.6, bandLength: 3, bandDepth: 2.6,
      karmanWidth: 3, dash: [0.22, 0.14], dashThickness: 0.03, labelLift: 0.12,
    },
    iss: { distance: 7.2, size: 0.045, speed: 0.12, angle0: 1.25, tube: 0.0025, label: [0.5, 0.2], pillY: 0.08 },
    close: { scale: 0.55, y: 0.12 },
  };
  let K, D, R, scene, camera, earth, earthMat, atmosphere, ball, stars, tissue;
  let site, everest, sheets, airMost, airHalf, karmanLine, orbit, karmanRing, iss;
  const V = (a) => new THREE.Vector3(...a);
  const sunDir = V(CFG.sun).normalize();
  const mm = v => v / CFG.macro.mmPerUnit;

  // ---------- materials ----------
  function mapTexture(name, color = true) {
    const img = K.image(name);
    if (!img) return null;
    const tex = new THREE.Texture(img);
    tex.colorSpace = color ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    tex.anisotropy = R.capabilities.getMaxAnisotropy();
    tex.wrapS = THREE.RepeatWrapping;
    tex.needsUpdate = true;
    return tex;
  }

  function earthMaterial() {
    const blank = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
    blank.needsUpdate = true;
    return new THREE.ShaderMaterial({
      uniforms: {
        dayMap: { value: mapTexture("earth") || blank },
        nightMap: { value: mapTexture("earth_night") || blank },
        cloudMap: { value: mapTexture("earth_clouds", false) || blank },
        sunDir: { value: sunDir },
        cloudShift: { value: 0 },
        nightGain: { value: CFG.look.nightGain },
        oceanShine: { value: CFG.look.oceanShine },
        rim: { value: CFG.look.rim },
        haze: { value: new THREE.Vector3(...CFG.look.haze) },
        cloudOpacity: { value: CFG.look.cloudOpacity },
      },
      vertexShader: `
        varying vec3 vNormal; varying vec3 vPos; varying vec2 vUv;
        void main() {
          vUv = uv;
          vNormal = normalize(mat3(modelMatrix) * normal);
          vec4 wp = modelMatrix * vec4(position, 1.0);
          vPos = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }`,
      fragmentShader: `
        uniform sampler2D dayMap, nightMap, cloudMap;
        uniform vec3 sunDir, haze; uniform float cloudShift, nightGain, oceanShine, rim, cloudOpacity;
        varying vec3 vNormal; varying vec3 vPos; varying vec2 vUv;
        vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
        void main() {
          vec3 n = normalize(vNormal), v = normalize(cameraPosition - vPos);
          float ndl = dot(n, sunDir), lit = max(ndl, 0.0);
          float day = smoothstep(-0.12, 0.22, ndl);
          vec3 albedo = lin(texture2D(dayMap, vUv).rgb);
          float cloud = texture2D(cloudMap, vUv + vec2(cloudShift, 0.0)).r * cloudOpacity;
          float water = smoothstep(0.02, 0.08, albedo.b - max(albedo.r, albedo.g));
          vec3 col = albedo * (0.015 + 1.15 * lit) + haze * lit;
          vec3 h = normalize(sunDir + v);
          col += vec3(1.0, 0.92, 0.8) * pow(max(dot(n, h), 0.0), 70.0) * water * oceanShine * lit * (1.0 - cloud);
          col = mix(col, vec3(0.92, 0.94, 1.0) * (0.01 + 1.05 * lit), cloud);
          col += lin(texture2D(nightMap, vUv).rgb) * vec3(1.0, 0.78, 0.5) * nightGain * (1.0 - day) * (1.0 - cloud * 0.8);
          float f = pow(1.0 - max(dot(n, v), 0.0), 2.5);
          col += vec3(0.25, 0.5, 1.0) * f * rim * (0.08 + smoothstep(-0.3, 0.6, ndl));
          gl_FragColor = vec4(col, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }

  // glow from how close each view ray passes to the planet: brightest just above the surface,
  // fading to nothing at the top of the shell, so the air has no hard upper edge
  function atmosphereMaterial() {
    return new THREE.ShaderMaterial({
      uniforms: { sunDir: { value: sunDir }, center: { value: new THREE.Vector3() }, inner: { value: 1 },
                  outer: { value: CFG.earth.atmosphere }, strength: { value: 1 } },
      side: THREE.BackSide, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,
      vertexShader: `
        varying vec3 vPos;
        void main() {
          vec4 wp = modelMatrix * vec4(position, 1.0); vPos = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }`,
      fragmentShader: `
        uniform vec3 sunDir, center; uniform float inner, outer, strength; varying vec3 vPos;
        void main() {
          vec3 rd = normalize(vPos - cameraPosition), oc = center - cameraPosition;
          vec3 closest = cameraPosition + rd * dot(oc, rd) - center;
          float d = length(closest);
          float h = clamp((d - inner) / (outer - inner), 0.0, 1.0);
          float density = pow(1.0 - h, 2.2);
          float ndl = dot(normalize(closest), sunDir);
          float lit = smoothstep(-0.3, 0.4, ndl);
          float dusk = smoothstep(-0.25, 0.05, ndl) * (1.0 - smoothstep(0.05, 0.4, ndl));
          vec3 col = mix(vec3(0.32, 0.58, 1.0), vec3(1.0, 0.5, 0.22), dusk * 0.75) * density * (0.04 + 1.5 * lit) * strength;
          gl_FragColor = vec4(col, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }

  // a basketball's colour and pebbled bump, painted once onto equirectangular canvases
  function basketballMaps() {
    const B = CFG.ball, [w, h] = B.size;
    const col = document.createElement("canvas"), bump = document.createElement("canvas");
    col.width = bump.width = w; col.height = bump.height = h;
    const ci = col.getContext("2d").createImageData(w, h), bi = bump.getContext("2d").createImageData(w, h);
    for (let j = 0; j < h; j++) {
      const lat = (0.5 - (j + 0.5) / h) * Math.PI, cl = Math.cos(lat), y = Math.sin(lat);
      for (let i = 0; i < w; i++) {
        const lon = ((i + 0.5) / w - 0.5) * 2 * Math.PI, x = cl * Math.sin(lon), z = cl * Math.cos(lon);
        const seam = Math.abs(y) < B.seam || Math.abs(x) < B.seam || Math.abs(Math.abs(z) - 0.62 - 0.18 * y * y) < B.seam * 1.2;
        const p = K.vnoise(x * B.pebble, y * B.pebble, z * B.pebble), o = (j * w + i) * 4;
        const shade = 0.88 + 0.12 * p;
        ci.data[o] = seam ? 18 : B.color[0] * shade; ci.data[o + 1] = seam ? 14 : B.color[1] * shade;
        ci.data[o + 2] = seam ? 12 : B.color[2] * shade; ci.data[o + 3] = 255;
        const b = seam ? 40 : 140 + 115 * p;
        bi.data[o] = bi.data[o + 1] = bi.data[o + 2] = b; bi.data[o + 3] = 255;
      }
    }
    col.getContext("2d").putImageData(ci, 0, 0); bump.getContext("2d").putImageData(bi, 0, 0);
    const map = new THREE.CanvasTexture(col); map.colorSpace = THREE.SRGBColorSpace;
    return { map, bumpMap: new THREE.CanvasTexture(bump) };
  }

  function starField() {
    const S = CFG.stars, r = K.rng(S.seed), pos = new Float32Array(S.count * 3);
    for (let i = 0; i < S.count; i++) {
      const u = r() * 2 - 1, a = r() * Math.PI * 2, s = Math.sqrt(1 - u * u);
      pos.set([S.radius * s * Math.cos(a), S.radius * u, S.radius * s * Math.sin(a)], i * 3);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    return new THREE.Points(g, new THREE.PointsMaterial({ size: S.size, color: new THREE.Color(S.brightness, S.brightness, S.brightness), sizeAttenuation: true }));
  }

  // a soft, creased paper tissue
  function makeTissue() {
    const T = CFG.tissue, g = new THREE.PlaneGeometry(T.size[0], T.size[1], 80, 100), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i);
      p.setZ(i, T.folds * (Math.sin(x * 7 + y * 2.5) + 0.6 * Math.sin(y * 13 + x * 1.5) + 0.4 * K.vnoise(x * 6, y * 6, 1.3)));
    }
    g.computeVertexNormals();
    return new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0xf6f5f1, roughness: 0.95, side: THREE.DoubleSide, transparent: true, opacity: T.opacity }));
  }

  const scaled = km => km * D.ballMm / D.earthKm;          // a real height in km -> mm on the ball

  // true-scale props on the basketball-sized Earth, standing on one point of its surface
  function makeSite() {
    const M = CFG.macro, g = new THREE.Group();
    g.position.set(0, 0, 1);
    g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1));   // local +Y = surface normal
    const ev = scaled(D.everestKm);
    everest = new THREE.Mesh(new THREE.ConeGeometry(mm(M.everestBase), mm(ev), 7, 1),
      new THREE.MeshStandardMaterial({ color: 0x9a948c, roughness: 0.9, flatShading: true }));
    everest.position.set(0, mm(ev) / 2, -mm(M.lateral));
    const paper = new THREE.MeshStandardMaterial({ color: 0xf2efe6, roughness: 0.85 });
    sheets = [0, 1].map(i => {
      const s = new THREE.Mesh(new THREE.BoxGeometry(mm(M.sheetLength), mm(D.paperMm), mm(M.sheetDepth)), paper);
      s.position.set(0, mm(D.paperMm) * (i + 0.5), mm(M.lateral));
      return s;
    });
    const band = (thicknessMm, color) => new THREE.Mesh(new THREE.BoxGeometry(mm(M.bandLength), mm(thicknessMm), mm(M.bandDepth)),
      new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.45, depthWrite: false }));
    airMost = band(ev, 0x6fb6ff); airHalf = band(scaled(D.halfAirKm), 0x9fd4ff);
    karmanLine = new THREE.Group();
    const dashMat = new THREE.MeshBasicMaterial({ color: 0xffffff }), k = scaled(D.karmanKm);
    for (let z = -M.karmanWidth / 2; z < M.karmanWidth / 2; z += M.dash[0] + M.dash[1]) {
      const d = new THREE.Mesh(new THREE.BoxGeometry(mm(M.dashThickness), mm(M.dashThickness), mm(M.dash[0])), dashMat);
      d.position.set(0, mm(k), mm(z + M.dash[0] / 2));
      karmanLine.add(d);
    }
    g.add(everest, ...sheets, airMost, airHalf, karmanLine);
    return g;
  }

  function makeIss() {
    const S = CFG.iss.size, g = new THREE.Group();
    const body = new THREE.MeshStandardMaterial({ color: 0xdedede, roughness: 0.5, metalness: 0.3 });
    const panel = new THREE.MeshStandardMaterial({ color: 0x2a3f6e, roughness: 0.35, metalness: 0.6 });
    g.add(new THREE.Mesh(new THREE.BoxGeometry(S * 1.2, S * 0.25, S * 0.25), body));
    for (const x of [-1, 1]) {
      const p = new THREE.Mesh(new THREE.BoxGeometry(S * 0.9, S * 0.02, S * 0.4), panel);
      p.position.set(x * S * 0.95, 0, 0); g.add(p);
    }
    return g;
  }

  const ring = (radius, tube, color, opacity) => new THREE.Mesh(new THREE.TorusGeometry(radius, tube, 8, 256),
    new THREE.MeshBasicMaterial({ color, transparent: true, opacity }));

  // ---------- world ----------
  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    R = new THREE.WebGLRenderer({ canvas: K.glCanvas, antialias: true, preserveDrawingBuffer: true });
    R.setPixelRatio(1); R.setSize(K.W, K.H, false);
    R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = CFG.look.exposure;
    R.outputColorSpace = THREE.SRGBColorSpace;
    scene = new THREE.Scene(); scene.background = new THREE.Color(0x000000);
    camera = new THREE.PerspectiveCamera(CFG.fov, K.W / K.H, 0.00005, 100);

    earthMat = earthMaterial();
    earth = new THREE.Mesh(new THREE.SphereGeometry(1, CFG.earth.segments, CFG.earth.segments), earthMat);
    atmosphere = new THREE.Mesh(new THREE.SphereGeometry(CFG.earth.atmosphere, CFG.earth.segments, CFG.earth.segments), atmosphereMaterial());
    const { map, bumpMap } = basketballMaps();
    ball = new THREE.Mesh(new THREE.SphereGeometry(1, 128, 128),
      new THREE.MeshStandardMaterial({ map, bumpMap, bumpScale: CFG.ball.bump, roughness: CFG.ball.roughness }));
    tissue = makeTissue();
    site = makeSite();
    // orbit radii in Earth radii, true to scale
    orbit = ring(1 + 2 * D.issKm / D.earthKm, CFG.iss.tube, 0xffffff, 0.55);
    karmanRing = ring(1 + 2 * D.karmanKm / D.earthKm, CFG.iss.tube * 0.8, 0xffd84d, 0.5);
    iss = makeIss();
    stars = starField();
    const light = new THREE.DirectionalLight(0xfff4e6, 3.2); light.position.copy(sunDir);
    scene.add(earth, atmosphere, ball, tissue, site, orbit, karmanRing, iss, stars, light,
      new THREE.HemisphereLight(0x8fb4ff, 0x1a1008, 0.35));
  };

  // ---------- helpers ----------
  const lerpV = (a, b, t) => V(a).lerp(V(b), t);
  const at = (sc, phrase, fallback) => K.wordAt(sc, phrase) ?? fallback;
  function project(v) {
    const p = v.clone().project(camera);
    return [(p.x * 0.5 + 0.5) * K.W, (-p.y * 0.5 + 0.5) * K.H];
  }
  // every scene starts from nothing but the planet and turns on what it films
  function reset() {
    for (const o of [ball, tissue, site, orbit, karmanRing, iss, everest, ...sheets, airMost, airHalf, karmanLine]) o.visible = false;
    earth.visible = true; earth.scale.setScalar(1); earth.position.set(0, 0, 0);
    atmosphere.material.uniforms.strength.value = 1;
    stars.visible = true;
  }
  function frame(T, { spin = true } = {}) {
    atmosphere.visible = earth.visible;
    atmosphere.position.copy(earth.position); atmosphere.scale.copy(earth.scale);
    const u = atmosphere.material.uniforms;
    u.center.value.copy(earth.position); u.inner.value = earth.scale.x; u.outer.value = earth.scale.x * CFG.earth.atmosphere;
    earth.rotation.set(0, CFG.earth.phase + (spin ? T * CFG.earth.spin : 0), CFG.earth.tilt, "ZYX");
    earthMat.uniforms.cloudShift.value = T * CFG.earth.cloudDrift;
    ball.rotation.set(0.35, T * 0.6, 0);
    R.render(scene, camera);
  }
  function wide(aimY = CFG.wide.aimY, distance = CFG.wide.distance) {
    camera.position.set(0, CFG.wide.height, distance);
    camera.up.set(0, 1, 0);
    camera.lookAt(0, aimY, 0);
  }
  function horizonPose(p) {
    const H = CFG.horizon;
    camera.position.copy(lerpV(H.from, H.to, p));
    camera.up.set(Math.sin(H.roll * (1 - p)), Math.cos(H.roll * (1 - p)), 0);
    camera.lookAt(V(H.target));
  }
  // camera beside the props, looking along the surface; lift 0..1 rises to show the edge of space
  function macroPose(lift, drift) {
    const M = CFG.macro;
    const eye = mm(K.lerp(M.eye, M.liftEye, lift)), dist = mm(K.lerp(M.distance, M.liftDistance, lift) - drift);
    site.updateMatrixWorld();
    camera.position.copy(site.localToWorld(new THREE.Vector3(-dist, eye, 0)));
    camera.up.set(0, 0, 1);
    camera.lookAt(site.localToWorld(new THREE.Vector3(0, mm(K.lerp(M.aim, M.liftAim, lift)), 0)));
  }
  // the tissue slides across the globe just in front of its atmosphere
  function sweepTissue(t, start) {
    const T = CFG.tissue, p = K.seg(t, start, start + T.sweep), r = earth.scale.x, size = r * T.cover;
    tissue.visible = p > 0 && p < 1;
    tissue.position.set(K.lerp(1.9, -1.9, K.ease(p)) * size, earth.position.y, r * CFG.earth.atmosphere + T.gap);
    tissue.rotation.set(T.tilt * Math.sin(p * Math.PI), 0.3, -0.25 + 0.5 * p);
    tissue.scale.setScalar(size);
    return p;
  }
  function labelAt(local, liftMm = 0) {
    site.updateMatrixWorld();
    return project(site.localToWorld(new THREE.Vector3(local[0], local[1] + mm(liftMm), local[2])));
  }
  function grow(mesh, p) {                                // scale a band or cone up from the surface
    mesh.scale.y = Math.max(0.001, p);
    mesh.position.y = mesh.geometry.parameters.height * mesh.scale.y / 2;
  }

  // ---------- scenes ----------
  window.SCENES = {
    // Shrink Earth to 24 centimeters. You would die without it, but you could wipe it off with one tissue. What is it?
    hook(t, sc, T) {
      reset(); wide();
      const H = CFG.hook, tYou = at(sc, "You", 1.8), s = K.ease(K.seg(t, 0.1, tYou));
      earth.scale.setScalar(K.lerp(H.startScale, H.endScale, s)); earth.position.set(0, H.y, 0);
      sweepTissue(t, at(sc, "tissue.", sc.duration * 0.7) - 0.35);
      const tw = at(sc, "What", sc.duration - 0.8);
      atmosphere.material.uniforms.strength.value = 1 + H.pulse * K.seg(t, tw, tw + 0.5);
      frame(T);
      const [x, y] = project(V([0, H.y - H.labelGap * earth.scale.x / H.endScale, 0]));
      K.text(`${D.ballMm / 10} cm`, x, y, { font: "title", alpha: K.seg(t, tYou - 0.3, tYou + 0.1) });
    },

    // The air. Watch how thin it gets.
    turn(t, sc, T) {
      reset();
      horizonPose(K.ease(t / sc.duration));
      frame(T);
    },

    // Earth is 12,742 kilometers across. On the ball, 24 centimeters.
    scale(t, sc, T) {
      reset(); wide();
      const S = CFG.stack;
      camera.position.x = Math.sin(t * 0.25) * 0.35; camera.lookAt(0, CFG.wide.aimY, 0);
      earth.scale.setScalar(S.radius); earth.position.set(0, S.earthY, 0);
      const tb = at(sc, "On the ball", sc.duration * 0.55);
      ball.visible = true; ball.scale.setScalar(S.radius * Math.max(0.001, K.easeBack(K.seg(t, tb - 0.2, tb + 0.35))));
      ball.position.set(0, S.ballY, 0);
      frame(T);
      const [x, y] = project(V([0, (S.earthY + S.ballY) / 2, 0]));
      const km = Math.round(D.earthKm * K.easeOut(K.seg(t, 0.1, 1.6))), b = K.easeOut(K.seg(t, tb, tb + S.swap));
      K.text(`${km.toLocaleString("en-US")} km`, x, y, { font: "title", alpha: K.seg(t, 0, 0.3) * (1 - b) });
      K.text(`${D.ballMm / 10} cm`, x, y, { font: "title", alpha: b });
    },

    // Mount Everest, the tallest mountain on Earth, is 0.17 millimeters. Less than two sheets of paper.
    everest(t, sc, T) {
      reset(); site.visible = true; stars.visible = false;
      macroPose(0, t * CFG.macro.drift);
      everest.visible = true; grow(everest, K.easeBack(K.seg(t, 0.1, 0.7)));
      const ts = at(sc, "two sheets", sc.duration * 0.7);
      sheets.forEach((s, i) => {
        const start = ts - 0.2 + i * 0.25;
        s.visible = t > start;
        s.position.y = mm(D.paperMm) * (i + 0.5) + mm(1.2) * (1 - K.easeOut(K.seg(t, start, start + 0.5)));
      });
      frame(T, { spin: false });
      const ev = scaled(D.everestKm), M = CFG.macro;
      const [ex, ey] = labelAt([0, mm(ev), -mm(M.lateral)], M.labelLift + 0.1);
      K.text("Mount Everest", ex, ey - 60, { font: "label", alpha: K.seg(t, 0.6, 1.0) });
      K.text(`${ev.toFixed(2)} mm`, ex, ey, { font: "title", alpha: K.seg(t, 0.6, 1.0) });
      const [px, py] = labelAt([0, mm(2 * D.paperMm), mm(M.lateral)], M.labelLift);
      K.text("2 sheets of paper", px, py, { font: "label", alpha: K.seg(t, ts + 0.3, ts + 0.7) });
    },

    // Most of the air you breathe sits below its summit. Half of it is even lower: 0.1 millimeters. One sheet.
    half(t, sc, T) {
      reset(); site.visible = true; stars.visible = false;
      macroPose(0, t * CFG.macro.drift);
      everest.visible = true; sheets[0].visible = true;
      const th = at(sc, "Half", sc.duration * 0.45), to = at(sc, "One sheet.", sc.duration * 0.8);
      airMost.visible = true; grow(airMost, K.easeOut(K.seg(t, 0.2, 1.0)));
      airMost.material.opacity = 0.35 * (1 - 0.6 * K.seg(t, th, th + 0.4));
      airHalf.visible = t > th; grow(airHalf, K.easeOut(K.seg(t, th, th + 0.5)));
      frame(T, { spin: false });
      const half = scaled(D.halfAirKm), M = CFG.macro;
      const [hx, hy] = labelAt([0, mm(half), 0], M.labelLift + 0.2);
      K.text("Half of all air", hx, hy - 60, { font: "label", alpha: K.seg(t, th + 0.3, th + 0.7) });
      K.text(`${half.toFixed(1)} mm`, hx, hy, { font: "title", alpha: K.seg(t, th + 0.3, th + 0.7) });
      const [px, py] = labelAt([0, mm(D.paperMm), mm(M.lateral)], M.labelLift);
      K.text("= 1 sheet", px, py, { font: "label", alpha: K.seg(t, to, to + 0.4) });
    },

    // The edge of space? 1.9 millimeters.
    karman(t, sc, T) {
      reset(); site.visible = true;
      macroPose(K.ease(K.seg(t, 0, 1.2)), 0);
      everest.visible = true; sheets[0].visible = true; airHalf.visible = true; grow(airHalf, 1);
      karmanLine.visible = true;
      const n = karmanLine.children.length, shown = K.seg(t, 0.2, 1.0) * n;
      karmanLine.children.forEach((d, i) => { d.visible = i < shown; });
      frame(T, { spin: false });
      const k = scaled(D.karmanKm), tn = at(sc, "1.9", sc.duration * 0.5);
      const [kx, ky] = labelAt([0, mm(k), 0], CFG.macro.labelLift + 0.3);
      K.text("Edge of space", kx, ky - 60, { font: "label", alpha: K.seg(t, 0.6, 1.0) });
      K.text(`${k.toFixed(1)} mm`, kx, ky, { font: "title", alpha: K.seg(t, tn, tn + 0.3) });
    },

    // The space station orbits just 7.5 millimeters up.
    iss(t, sc, T) {
      reset(); wide(0, CFG.iss.distance);
      orbit.visible = true; karmanRing.visible = true; iss.visible = true;
      const I = CFG.iss, a = I.angle0 + t * I.speed, r = orbit.geometry.parameters.radius;
      iss.position.set(r * Math.cos(a), r * Math.sin(a), 0); iss.rotation.z = a + Math.PI / 2;
      frame(T);
      const [x, y] = project(iss.position), tn = at(sc, "7.5", sc.duration * 0.5);
      const lx = I.label[0] * K.W, ly = I.label[1] * K.H;
      K.leader(x, y, lx, ly + 40, K.seg(t, 0.4, 0.8));
      K.text("Space station", lx, ly - 30, { font: "label", alpha: K.seg(t, 0.4, 0.8) });
      K.text(`${scaled(D.issKm).toFixed(1)} mm`, lx, ly + 20, { font: "title", alpha: K.seg(t, tn, tn + 0.3) });
      K.pill("true scale", K.W / 2, K.H * I.pillY, { alpha: K.seg(t, 0.8, 1.2) });
    },

    // That is the thing you would die without. A film of air you could wipe off with one tissue.
    payoff(t, sc, T) {
      const C = CFG.close;
      reset(); wide(C.y - 0.25);
      earth.scale.setScalar(C.scale); earth.position.set(0, C.y, 0);
      const tf = at(sc, "film", sc.duration * 0.45), tt = at(sc, "tissue.", sc.duration * 0.8) - 0.35;
      const p = sweepTissue(t, tt);
      atmosphere.material.uniforms.strength.value = (1 + 0.8 * K.seg(t, tf, tf + 0.4)) * (1 - K.seg(p, 0.35, 0.6));
      frame(T);
    },

    // Follow for more.
    close(t, sc, T) {
      const C = CFG.close;
      reset(); wide(C.y - 0.25);
      earth.scale.setScalar(C.scale); earth.position.set(0, C.y, 0);
      atmosphere.material.uniforms.strength.value = K.seg(t, 0.1, sc.duration);
      frame(T);
      K.pill("Follow for more", K.W / 2, K.H * 0.12, { alpha: K.seg(t, 0, 0.3), font: "label" });
    },
  };
})();
