// 3D overlay for "do all the planets fit between Earth and the Moon?": Earth at the bottom of the
// frame, the Moon at the top, true to scale on one vertical axis, and the seven other planets
// dropped into the gap one by one. The Moon moves between its average, farthest and closest
// distances. Sizes and distances come from topic.json data; layout and look live in CFG.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    unitKm: 10000,                               // 1 world unit = 10,000 km
    camera: { distance: 72, centerY: 20.6, tilt: 0.0 },
    sun: [0.75, 0.25, 0.6],
    earth: { segments: 96, atmosphere: 1.06, spin: 0.08 },
    look: { nightGain: 0.6, oceanShine: 0.5, rim: 0.7, cloudOpacity: 0.8, haze: [0.02, 0.05, 0.12] },
    stars: { count: 1600, seed: 11, radius: 400, size: 0.9, brightness: 0.5 },
    drop: { height: 26, time: 0.45, stagger: 0.32 },   // planets fall in from above, one after another
    ring: { inner: 1.24, outer: 2.27, tilt: 0.3, size: 1024, color: [226, 210, 176], brightness: 0.85 },
    spin: 0.25,
    label: { x: 56, gap: 18 },                    // planet names, left-aligned at x (px)
    bracket: { x: 1030, tick: 26, width: 4 },     // the gap / overlap marker on the right
    round: 100,                                   // on-screen gaps are rounded like the narration
    moonMarker: { radius: 22, width: 3 },         // a ring around the (true-scale, tiny) Moon
    pill: { x: 0.27, y: 0.05 },                   // status pill, left of the Moon
    overflow: [255, 96, 80], fits: [120, 230, 140],
    texture: { size: [512, 256] },
    palettes: {
      Mercury: { palette: [[80, 78, 75], [132, 128, 122], [176, 171, 164]], noise: { scale: 3, octaves: 5, weight: 1 } },
      Venus: { palette: [[196, 160, 108], [224, 196, 146], [240, 222, 182]], bands: 6, bandWarp: 0.6, noise: { scale: 2, octaves: 4, weight: 0.5 } },
      Mars: { palette: [[110, 52, 30], [176, 92, 52], [206, 142, 96]], noise: { scale: 2.5, octaves: 5, weight: 1 } },
      Jupiter: { palette: [[140, 100, 72], [202, 170, 134], [236, 222, 202], [176, 128, 92]], bands: 22, bandWarp: 0.35, noise: { scale: 3, octaves: 4, weight: 0.25 } },
      Saturn: { palette: [[182, 150, 102], [218, 192, 142], [236, 216, 172]], bands: 18, bandWarp: 0.2, noise: { scale: 3, octaves: 3, weight: 0.15 } },
      Uranus: { palette: [[140, 194, 206], [168, 214, 222]], bands: 4, bandWarp: 0.1, noise: { scale: 2, octaves: 2, weight: 0.1 } },
      Neptune: { palette: [[44, 74, 164], [66, 104, 196], [100, 140, 222]], bands: 8, bandWarp: 0.3, noise: { scale: 2, octaves: 3, weight: 0.3 } },
      Moon: { palette: [[70, 70, 70], [128, 126, 122], [170, 168, 164]], noise: { scale: 3, octaves: 5, weight: 1 } },
    },
  };
  let K, D, R, scene, camera, earth, syncAir, moon, stars, planets;
  const { V } = SPACE;
  const u = km => km / CFG.unitKm;
  const sunDir = V(CFG.sun).normalize();

  function saturnRings(radius) {
    const G = CFG.ring, s = G.size, cv = document.createElement("canvas");
    cv.width = s; cv.height = 1;
    const c = cv.getContext("2d"), img = c.createImageData(s, 1);
    for (let i = 0; i < s; i++) {
      const f = i / s, gap = f > 0.62 && f < 0.68 ? 0.1 : 1;        // the Cassini division
      const a = (0.35 + 0.45 * K.vnoise(f * 40, 0.5, 0.5)) * gap;
      img.data.set([...G.color, a * 255], i * 4);
    }
    c.putImageData(img, 0, 0);
    const geo = new THREE.RingGeometry(radius * G.inner, radius * G.outer, 160, 1), p = geo.attributes.position, uv = geo.attributes.uv;
    for (let i = 0; i < p.count; i++) {
      const r = Math.hypot(p.getX(i), p.getY(i));
      uv.setXY(i, (r / radius - G.inner) / (G.outer - G.inner), 0.5);
    }
    const b = G.brightness, mesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(cv),
      color: new THREE.Color(b, b, b), transparent: true, side: THREE.DoubleSide, depthWrite: false }));
    mesh.rotation.x = Math.PI / 2 - G.tilt;
    return mesh;
  }

  function paint(name) {
    return SPACE.paintedPlanet(K, { size: CFG.texture.size, seed: name.length * 7, ...CFG.palettes[name] });
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 1, far: 1000 }));
    ({ body: earth, sync: syncAir } = (() => {
      const p = SPACE.planetWithAir(SPACE.earthMaterial(K, R, CFG.look, sunDir),
        SPACE.atmosphereMaterial(sunDir, CFG.earth.atmosphere), CFG.earth.atmosphere, CFG.earth.segments);
      scene.add(p.body, p.air);
      return p;
    })());
    earth.scale.setScalar(u(D.earthKm) / 2);
    moon = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 64), paint("Moon"));
    moon.scale.setScalar(u(D.moonKm) / 2);
    let y = u(D.earthKm) / 2;                              // stack upward from Earth's surface
    planets = D.planets.map(p => {
      const r = u(p.km) / 2, mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 64), paint(p.name));
      mesh.scale.setScalar(r);
      const g = new THREE.Group(); g.add(mesh);
      if (p.name === "Saturn") g.add(saturnRings(r));
      const rest = y + r; y += 2 * r;
      scene.add(g);
      return { ...p, r, rest, group: g, mesh };
    });
    stars = SPACE.starField(K, CFG.stars);
    const light = new THREE.DirectionalLight(0xfff4e6, 3.0); light.position.copy(sunDir);
    scene.add(moon, stars, light, new THREE.AmbientLight(0x404858, 0.35));
    camera.position.set(0, CFG.camera.centerY, CFG.camera.distance);
    camera.lookAt(0, CFG.camera.centerY, 0);
  };

  // ---------- helpers ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const gapKm = centerKm => centerKm - D.earthKm / 2 - D.moonKm / 2;       // surface to surface
  const stackKm = () => D.planets.reduce((s, p) => s + p.km, 0);
  const fmt = n => Math.round(n).toLocaleString("en-US");
  const rgba = (c, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;

  function setMoon(centerKm) { moon.position.set(0, u(centerKm), 0); }
  // drop the planets in from `start`; returns how many have landed
  function dropPlanets(t, start, stagger = CFG.drop.stagger) {
    let landed = 0;
    planets.forEach((p, i) => {
      const s = start + i * stagger, f = K.seg(t, s, s + CFG.drop.time);
      p.group.visible = t > s;
      p.group.position.y = p.rest + CFG.drop.height * (1 - K.easeOut(f)) * (1 - f);
      if (f >= 1) landed++;
    });
    return landed;
  }
  function showStack(on) { planets.forEach(p => { p.group.visible = on; p.group.position.y = p.rest; }); }

  function frame(T) {
    syncAir();
    earth.rotation.set(0, T * CFG.earth.spin, 0.41, "ZYX");
    moon.rotation.y = T * 0.05;
    planets.forEach(p => { p.mesh.rotation.y = T * CFG.spin; });
    R.render(scene, camera);
  }

  function nameLabels(alpha) {
    planets.forEach(p => {
      if (!p.group.visible) return;
      const [, y] = project(V([0, p.group.position.y, 0]));
      K.text(p.name, CFG.label.x, y, { font: "small", align: "left", alpha });
    });
  }
  function bodyLabel(text, obj, above, alpha) {
    const r = SPACE.screenRadius(K, camera, obj.position, obj.scale.x), [x, y] = project(obj.position);
    K.text(text, x, above ? y - r - 34 : y + r + 34, { font: "label", alpha });
  }
  // a bracket on the right between two heights (world units), with a caption beside it
  function bracket(y0, y1, text, color, alpha) {
    if (alpha <= 0) return;
    const B = CFG.bracket, [, a] = project(V([0, y0, 0])), [, b] = project(V([0, y1, 0]));
    const c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = rgba(color); c.lineWidth = B.width;
    c.beginPath(); c.moveTo(B.x - B.tick, a); c.lineTo(B.x, a); c.lineTo(B.x, b); c.lineTo(B.x - B.tick, b); c.stroke(); c.restore();
    K.text(text, B.x - B.tick - 14, (a + b) / 2, { font: "label", align: "right", color: rgba(color), alpha });
  }
  // where the top of the stack sits against the Moon: positive = room to spare
  function spare(centerKm) { return gapKm(centerKm) - stackKm(); }
  function fitMarker(centerKm, alpha) {
    const s = spare(centerKm), top = u(D.earthKm / 2 + stackKm()), moonBottom = u(centerKm - D.moonKm / 2);
    const about = n => fmt(Math.round(n / CFG.round) * CFG.round);
    const label = s >= 0 ? `~${about(s)} km to spare` : `~${about(-s)} km too long`;
    bracket(Math.min(top, moonBottom), Math.max(top, moonBottom), label, s >= 0 ? CFG.fits : CFG.overflow, alpha);
  }
  function moonMarker(alpha) {
    const M = CFG.moonMarker, [x, y] = project(moon.position), c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("label"); c.lineWidth = M.width;
    c.beginPath(); c.arc(x, y, M.radius, 0, Math.PI * 2); c.stroke(); c.restore();
  }
  function base(T) {
    for (const p of planets) p.group.visible = false;
    stars.visible = true;
  }

  // ---------- scenes ----------
  window.SCENES = {
    // You have heard every planet fits between Earth and the Moon. But most of the time they never would. Why?
    hook(t, sc, T) {
      base(T); setMoon(D.moonAvgKm);
      const tn = at(sc, "never", sc.duration * 0.6);
      dropPlanets(t, 0.9, Math.max(0.12, (tn - 1.3) / planets.length));
      frame(T); moonMarker(1);
      bodyLabel("Earth", earth, false, K.seg(t, 0.2, 0.6));
      bodyLabel("Moon", moon, true, K.seg(t, 0.4, 0.8));
      fitMarker(D.moonAvgKm, K.seg(t, tn, tn + 0.3));
    },

    // On average, the Moon is 384,400 kilometers away.
    distance(t, sc, T) {
      base(T); setMoon(D.moonAvgKm);
      frame(T); moonMarker(1);
      bodyLabel("Earth", earth, false, 1); bodyLabel("Moon", moon, true, 1);
      const [, a] = project(V([0, u(D.earthKm / 2), 0])), [, b] = project(V([0, u(D.moonAvgKm - D.moonKm / 2), 0]));
      const p = K.easeOut(K.seg(t, 0.2, 1.6)), c = K.ctx;
      c.save(); c.strokeStyle = K.color("label"); c.lineWidth = 4; c.setLineDash([18, 14]);
      c.beginPath(); c.moveTo(K.W / 2, a); c.lineTo(K.W / 2, K.lerp(a, b, p)); c.stroke(); c.restore();
      const tn = at(sc, "384,400", 1.0);
      K.text(`${fmt(D.moonAvgKm * K.easeOut(K.seg(t, tn - 0.2, tn + 0.8)))} km`, K.W / 2, K.H * 0.42,
        { font: "title", alpha: K.seg(t, tn - 0.2, tn + 0.1) });
    },

    // Line up the other 7 planets, Jupiter and Saturn included. Together: 387,941 kilometers.
    stack(t, sc, T) {
      base(T); setMoon(D.moonAvgKm);
      const tt = at(sc, "Together:", sc.duration * 0.6);
      dropPlanets(t, 0.3, Math.max(0.15, (tt - 0.9) / planets.length));
      frame(T); moonMarker(1);
      nameLabels(1);
      bodyLabel("Moon", moon, true, 1);
      const tn = at(sc, "387,941", tt + 0.4);
      K.text(`${fmt(stackKm() * K.easeOut(K.seg(t, tn - 0.2, tn + 0.8)))} km`, K.W / 2, K.H * 0.06,
        { font: "title", alpha: K.seg(t, tn - 0.2, tn + 0.1) });
    },

    // Leave room for Earth and the Moon themselves, and the line misses by about 11,700 kilometers.
    miss(t, sc, T) {
      base(T); setMoon(D.moonAvgKm); showStack(true);
      frame(T); moonMarker(1);
      nameLabels(1);
      const tm = at(sc, "misses", sc.duration * 0.55);
      fitMarker(D.moonAvgKm, K.seg(t, tm - 0.2, tm + 0.3));
      K.pill("average distance", K.W * CFG.pill.x, K.H * CFG.pill.y, { alpha: K.seg(t, 0.2, 0.6) });
    },

    // But the Moon's orbit is stretched. At its farthest, it is 405,500 kilometers away.
    orbit(t, sc, T) {
      base(T); showStack(true);
      const tf = at(sc, "farthest,", sc.duration * 0.5);
      setMoon(K.lerp(D.moonAvgKm, D.moonApogeeKm, K.ease(K.seg(t, tf - 0.6, tf + 0.8))));
      frame(T); moonMarker(1);
      nameLabels(0.6);
      const tn = at(sc, "405,500", tf + 0.5);
      K.text(`${fmt(D.moonApogeeKm)} km`, K.W / 2, K.H * 0.06, { font: "title", alpha: K.seg(t, tn - 0.2, tn + 0.1) });
    },

    // Now all 7 fit, with about 9,400 kilometers to spare.
    fit(t, sc, T) {
      base(T); showStack(true); setMoon(D.moonApogeeKm);
      frame(T); moonMarker(1);
      nameLabels(0.6);
      fitMarker(D.moonApogeeKm, K.seg(t, 0.3, 0.7));
      K.pill("farthest point", K.W * CFG.pill.x, K.H * CFG.pill.y, { alpha: K.seg(t, 0.1, 0.5) });
    },

    // So the famous picture is true only when the Moon is near its farthest point.
    payoff(t, sc, T) {
      base(T); showStack(true);
      const mid = (D.moonApogeeKm + D.moonPerigeeKm) / 2, amp = (D.moonApogeeKm - D.moonPerigeeKm) / 2;
      const d = mid + amp * Math.cos((t / sc.duration) * Math.PI * 2);
      setMoon(d);
      frame(T); moonMarker(1);
      fitMarker(d, 1);
      K.pill(spare(d) >= 0 ? "they fit" : "they don't fit", K.W * CFG.pill.x, K.H * CFG.pill.y,
        { color: spare(d) >= 0 ? "text" : "highlight" });
    },

    // Follow for more.
    close(t, sc, T) {
      base(T); showStack(true); setMoon(D.moonApogeeKm);
      frame(T); moonMarker(1);
      K.pill("Follow for more", K.W * CFG.pill.x, K.H * CFG.pill.y, { alpha: K.seg(t, 0, 0.3), font: "label" });
    },
  };
})();
