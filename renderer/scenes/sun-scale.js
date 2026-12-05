// 3D overlay for "shrink the Sun to a basketball": a glowing Sun the size of a basketball with the
// planets laid out below it at true scale and true distance (1 world unit = 1 meter), filmed up
// close one by one, then a globe of the real Earth with the next star as far away as the scale puts
// it. Every size and distance is computed from topic.json data; camera moves and look live in CFG.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    sun: { color: [1.0, 0.42, 0.06], hot: [1.0, 0.78, 0.32], grain: 38, flow: 0.15, intensity: 0.95, glow: 2.4 },
    edge: 210,                                    // labels stay this far (px) inside the frame
    ball: { size: [2048, 1024], pebble: 220, seam: 0.012, color: [214, 98, 36], roughness: 0.62, bump: 0.012, gap: 0.08 },
    hook: { from: 0.34, to: 0.95, overview: 46, away: 1800 },   // camera distances (m)
    // close-ups: camera offset from the body, in body radii [sideways, below, out]
    closeup: { earth: [0.0, -1.4, 10.5], jupiter: [0.0, -1.2, 9.5], neptune: [0.0, -1.2, 10.0] },
    moonShot: { distance: 0.15 },
    spin: 0.25,
    stars: { count: 2200, seed: 9, radius: 3000, size: 6, brightness: 0.55 },
    marker: { radius: 20, width: 3 },
    globe: { at: [0, -5000, 0], distance: 4.3, wide: 5.4, aimY: -0.15, sun: [-0.4, 0.5, 0.8],
             look: { nightGain: 0.7, oceanShine: 0.55, rim: 0.85, cloudOpacity: 0.85, haze: [0.025, 0.06, 0.15] },
             from: [41.0, 29.0], bearing: 270, arcLift: 0.01, arcWidth: 0.0045, pin: 0.018, rotation: -1.55, tilt: 0.3 },
    texture: { size: [512, 256] },
  };
  let K, D, R, scene, camera, sun, glow, ball, stars, bodies, globe, globeAir, globeSync, globeMat, arc, pins;
  const { V } = SPACE;
  let scale;                                    // meters on the model per km in reality
  const m = km => km * scale;
  const proximaKm = () => D.proximaLy * D.lyKm * scale / 1000;   // the model's gap to the next star, in km

  // the Sun's surface: drifting granulation, hotter in the middle, darker at the limb
  function sunMaterial() {
    const S = CFG.sun;
    return new THREE.ShaderMaterial({
      uniforms: { time: { value: 0 }, color: { value: V(S.color) }, hot: { value: V(S.hot) }, grain: { value: S.grain }, flow: { value: S.flow }, intensity: { value: S.intensity } },
      vertexShader: `
        varying vec3 vN; varying vec3 vP; varying vec3 vL;
        void main() {
          vL = position; vN = normalize(mat3(modelMatrix) * normal); vec4 wp = modelMatrix * vec4(position, 1.0); vP = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }`,
      fragmentShader: `
        uniform float time, grain, flow, intensity; uniform vec3 color, hot; varying vec3 vN; varying vec3 vP; varying vec3 vL;
        float h(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
        float n(vec3 p) {
          vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
          return mix(mix(mix(h(i), h(i + vec3(1,0,0)), f.x), mix(h(i + vec3(0,1,0)), h(i + vec3(1,1,0)), f.x), f.y),
                     mix(mix(h(i + vec3(0,0,1)), h(i + vec3(1,0,1)), f.x), mix(h(i + vec3(0,1,1)), h(i + vec3(1,1,1)), f.x), f.y), f.z);
        }
        void main() {
          vec3 p = normalize(vL) * grain + vec3(0.0, 0.0, time * flow);
          float g = 0.55 * n(p) + 0.3 * n(p * 2.3) + 0.15 * n(p * 5.1);
          float mu = max(dot(normalize(vN), normalize(cameraPosition - vP)), 0.0);
          vec3 col = mix(color, hot, g) * (0.35 + 0.65 * pow(mu, 0.45)) * intensity;
          gl_FragColor = vec4(col, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }

  function paint(name) {
    return SPACE.paintedPlanet(K, { size: CFG.texture.size, seed: name.length * 5, ...SPACE.palettes[name] });
  }

  // a planet hanging below the Sun at its true distance, lit from above (from the Sun)
  function body(name, km, distKm, material) {
    const mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 96, 96), material);
    mesh.scale.setScalar(m(km) / 2);
    mesh.position.set(0, -m(distKm), 0);
    scene.add(mesh);
    return mesh;
  }

  // the point reached from (lat, lon) going `km` along a bearing on a sphere of radius `earthKm / 2`
  function destination([lat, lon], bearing, km) {
    const r = THREE.MathUtils.degToRad, d = km / (D.earthKm / 2), b = r(bearing), la = r(lat), lo = r(lon);
    const la2 = Math.asin(Math.sin(la) * Math.cos(d) + Math.cos(la) * Math.sin(d) * Math.cos(b));
    const lo2 = lo + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(la), Math.cos(d) - Math.sin(la) * Math.sin(la2));
    return [THREE.MathUtils.radToDeg(la2), THREE.MathUtils.radToDeg(lo2)];
  }
  function surface([lat, lon], lift = 0) {
    const la = THREE.MathUtils.degToRad(lat), phi = THREE.MathUtils.degToRad(lon + 180);
    return V([-Math.cos(phi) * Math.cos(la), Math.sin(la), Math.sin(phi) * Math.cos(la)]).multiplyScalar(1 + lift);
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    scale = D.ballM / D.sunKm;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.0005, far: 10000 }));
    sun = new THREE.Mesh(new THREE.SphereGeometry(1, 96, 96), sunMaterial());
    sun.scale.setScalar(D.ballM / 2);
    glow = SPACE.glow([255, 170, 70]);
    ball = SPACE.basketball(K, CFG.ball);
    ball.scale.setScalar(D.ballM / 2);
    const sunAbove = V([0, 1, 0]);
    bodies = {
      earth: body("Earth", D.earthKm, D.auKm, SPACE.earthMaterial(K, R, CFG.globe.look, sunAbove)),
      moon: body("Moon", D.moonKm, D.auKm, paint("Moon")),
      jupiter: body("Jupiter", D.jupiterKm, D.jupiterDistKm, paint("Jupiter")),
      neptune: body("Neptune", D.neptuneKm, D.neptuneDistKm, paint("Neptune")),
    };
    bodies.moon.position.y -= m(D.moonDistKm);          // the Moon hangs just below Earth
    const G = CFG.globe;
    globeMat = SPACE.earthMaterial(K, R, G.look, V(G.sun).normalize());
    ({ body: globe, air: globeAir, sync: globeSync } = SPACE.planetWithAir(globeMat,
      SPACE.atmosphereMaterial(V(G.sun).normalize(), 1.022), 1.022, 160));
    globe.position.set(...G.at);
    globe.rotation.set(G.tilt, G.rotation, 0);
    const to = destination(G.from, G.bearing, proximaKm()), pts = [];
    for (let i = 0; i <= 120; i++) pts.push(surface(destination(G.from, G.bearing, proximaKm() * i / 120), G.arcLift));
    arc = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 240, G.arcWidth, 8, false),
      new THREE.MeshBasicMaterial({ color: 0xffffff }));
    pins = [G.from, to].map((ll, i) => {
      const s = new THREE.Mesh(new THREE.SphereGeometry(G.pin, 24, 24), new THREE.MeshBasicMaterial({ color: i ? 0xff5a3c : 0xffc24a }));
      s.position.copy(surface(ll, G.pin));
      return s;
    });
    globe.add(arc, ...pins);
    stars = SPACE.starField(K, CFG.stars);
    const light = new THREE.DirectionalLight(0xfff4e6, 3.0); light.position.copy(sunAbove);
    scene.add(sun, glow, ball, globe, globeAir, stars, light, new THREE.AmbientLight(0x404858, 0.15));
  };

  // ---------- helpers ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  // a length in meters, written the way the narration says it
  function length(meters) {
    if (meters >= 1000) return `${Math.round(meters / 1000).toLocaleString("en-US")} km`;
    if (meters >= 10) return `${Math.round(meters)} m`;
    const dec = v => v.toFixed(1).replace(/\.0$/, "");
    if (meters >= 0.01) return `${dec(meters * 100)} cm`;
    return `${dec(meters * 1000)} mm`;
  }
  function reset() {
    for (const o of [sun, glow, ball, globe, ...Object.values(bodies)]) o.visible = false;
    stars.visible = true;
    SPACE.clip(camera, 0.0005, 10000);
  }
  function look(from, target) { camera.position.copy(from); camera.up.set(0, 1, 0); camera.lookAt(target); }
  function closeup(name, push = 0) {
    const b = bodies[name], r = b.scale.x, o = CFG.closeup[name];
    b.visible = true;
    look(b.position.clone().add(V([o[0] * r, o[1] * r, o[2] * r * (1 - push)])), b.position);
    SPACE.clip(camera, r * 0.5, 10000);
  }
  function showSun(glowSize) {
    sun.visible = glow.visible = true;
    glow.scale.setScalar(glowSize); glow.position.copy(sun.position);
  }
  function marker(v, alpha) {
    const M = CFG.marker, [x, y] = project(v), c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("label"); c.lineWidth = M.width;
    c.beginPath(); c.arc(x, y, M.radius, 0, Math.PI * 2); c.stroke(); c.restore();
  }
  function dashed(a, b, p, alpha) {
    const c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("label"); c.lineWidth = 4; c.setLineDash([16, 12]);
    c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(K.lerp(a[0], b[0], p), K.lerp(a[1], b[1], p)); c.stroke(); c.restore();
  }
  function caption(title, value, x, y, alpha) {
    K.text(title, x, y - 48, { font: "label", alpha });
    K.text(value, x, y, { font: "title", alpha });
  }
  function frame(T) {
    sun.material.uniforms.time.value = T;
    stars.position.copy(camera.position);              // the sky stays around the camera wherever it goes
    for (const b of Object.values(bodies)) b.rotation.y = T * CFG.spin;
    globeSync();
    R.render(scene, camera);
  }
  const earthM = () => m(D.auKm), proximaM = () => proximaKm() * 1000;
  const drawArc = p => arc.geometry.setDrawRange(0, Math.round(arc.geometry.index.count * p / 3) * 3);

  // ---------- scenes ----------
  window.SCENES = {
    // Shrink the Sun to a basketball and you reach Earth in 26 meters. But you would never walk to the next star. Why?
    hook(t, sc, T) {
      reset(); showSun(D.ballM * CFG.sun.glow);
      const H = CFG.hook, tb = at(sc, "basketball", 1.4), tr = at(sc, "reach", tb + 0.8), tn = at(sc, "never", sc.duration * 0.65);
      const zoom = K.ease(K.seg(t, 0, tb + 0.3)), out = K.ease(K.seg(t, tr - 0.2, tr + 1.2)), away = K.ease(K.seg(t, tn, sc.duration));
      ball.visible = t > tb - 0.2 && out < 1;
      ball.scale.setScalar(D.ballM / 2 * Math.max(0.0001, K.easeBack(K.seg(t, tb - 0.2, tb + 0.3))));
      ball.position.set(0, -(D.ballM + CFG.ball.gap), 0);
      bodies.earth.visible = true;
      const pair = V([0, -(D.ballM + CFG.ball.gap) / 2 * zoom, 0]), mid = V([0, -earthM() / 2, 0]);
      const near = pair.clone().add(V([0, 0, K.lerp(H.from, H.to, zoom)])), overview = mid.clone().add(V([0, 0, H.overview]));
      const pos = near.clone().lerp(overview, out).add(V([0, 0, H.away * away]));
      look(pos, pair.clone().lerp(mid, out));
      glow.scale.setScalar(D.ballM * CFG.sun.glow * (1 + out * 8) * (1 + away * 30));
      frame(T);
      caption("Sun", length(D.ballM), K.W / 2, Math.max(CFG.edge * 0.6, project(V([0, D.ballM / 2, 0]))[1] - 50), K.seg(t, tb, tb + 0.3) * (1 - out));
      if (out > 0 && away < 1) {
        const [sx, sy] = project(sun.position), [ex, ey] = project(bodies.earth.position), a = 1 - away;
        marker(bodies.earth.position, out * a);
        dashed([sx, sy + 50], [ex, ey - 30], K.seg(t, tr, tr + 1.0), out * a);
        K.text("Earth", ex, ey + 50, { font: "label", alpha: out * a });
        K.text(length(earthM()), sx + 150, (sy + ey) / 2, { font: "title", alpha: K.seg(t, tr + 0.4, tr + 0.8) * a });
      }
      K.text("next star?", K.W / 2, K.H * 0.4, { font: "title", alpha: K.seg(t, sc.duration - 0.9, sc.duration - 0.5) });
    },

    // Earth is now a 2 millimeter speck, 26 meters from the ball.
    earth(t, sc, T) {
      reset(); closeup("earth", 0.15 * K.ease(t / sc.duration));
      frame(T);
      const [x, y] = project(bodies.earth.position), r = SPACE.screenRadius(K, camera, bodies.earth.position, bodies.earth.scale.x);
      const tn = at(sc, "2", 0.8), td = at(sc, "26", sc.duration * 0.6);
      caption("Earth", length(m(D.earthKm)), x, y - r - 60, K.seg(t, tn - 0.2, tn + 0.2));
      K.pill(`Sun: ${length(earthM())} up there ↑`, K.W / 2, K.H * 0.06, { alpha: K.seg(t, td - 0.2, td + 0.2) });
    },

    // The Moon is smaller than 1 millimeter, just 6.6 centimeters away.
    moon(t, sc, T) {
      reset(); bodies.earth.visible = bodies.moon.visible = true;
      const e = bodies.earth.position, mo = bodies.moon.position, mid = e.clone().lerp(mo, 0.5);
      const pull = K.ease(K.seg(t, 0, 1.6));
      const near = e.clone().add(V(CFG.closeup.earth).multiplyScalar(bodies.earth.scale.x));
      look(near.lerp(mid.clone().add(V([0, 0, CFG.moonShot.distance])), pull), e.clone().lerp(mid, pull));
      SPACE.clip(camera, 0.001, 10000);
      frame(T);
      const tm = at(sc, "Moon", 0.3), td = at(sc, "6.6", sc.duration * 0.6);
      marker(mo, K.seg(t, tm, tm + 0.3)); marker(e, pull);
      const [mx, my] = project(mo), [ex, ey] = project(e);
      K.text("Moon", mx + 60, my, { font: "label", align: "left", alpha: K.seg(t, tm, tm + 0.3) });
      K.text("Earth", ex + 60, ey, { font: "label", align: "left", alpha: pull });
      dashed([ex - 60, ey], [mx - 60, my], K.seg(t, td - 0.5, td + 0.3), 1);
      K.text(length(m(D.moonDistKm)), ex - 90, (ey + my) / 2, { font: "title", align: "right", alpha: K.seg(t, td - 0.2, td + 0.2) });
    },

    // Jupiter, the giant, is a 2.5 centimeter ball, 134 meters out.
    jupiter(t, sc, T) {
      reset(); closeup("jupiter", 0.12 * K.ease(t / sc.duration));
      frame(T);
      const b = bodies.jupiter, [x, y] = project(b.position), r = SPACE.screenRadius(K, camera, b.position, b.scale.x);
      const tn = at(sc, "2.5", 1.2), td = at(sc, "134", sc.duration * 0.7);
      caption("Jupiter", length(m(D.jupiterKm)), x, y - r - 60, K.seg(t, tn - 0.2, tn + 0.2));
      K.pill(`${length(m(D.jupiterDistKm))} from the Sun`, K.W / 2, y + r + 90, { alpha: K.seg(t, td - 0.2, td + 0.2) });
    },

    // Neptune, the last planet, sits 779 meters away.
    neptune(t, sc, T) {
      reset(); closeup("neptune", 0.12 * K.ease(t / sc.duration));
      frame(T);
      const b = bodies.neptune, [x, y] = project(b.position), r = SPACE.screenRadius(K, camera, b.position, b.scale.x);
      const td = at(sc, "779", sc.duration * 0.6);
      caption("Neptune", length(m(D.neptuneKm)), x, y - r - 60, K.seg(t, 0.3, 0.6));
      K.pill(`${length(m(D.neptuneDistKm))} from the Sun`, K.W / 2, y + r + 90, { alpha: K.seg(t, td - 0.2, td + 0.2) });
    },

    // The next star, Proxima Centauri, is a 3.7 centimeter ball. It is 6,930 kilometers away.
    star(t, sc, T) {
      reset(); globe.visible = true; stars.visible = true;
      const G = CFG.globe, c = V(G.at), tk = at(sc, "6,930", sc.duration * 0.7), tb = at(sc, "3.7", sc.duration * 0.4);
      look(c.clone().add(V([0, 0, K.lerp(G.wide, G.distance, K.ease(t / sc.duration))])), c.clone().add(V([0, G.aimY, 0])));
      SPACE.clip(camera, 0.01, 10000);
      arc.visible = true;
      drawArc(K.ease(K.seg(t, tk - 1.2, tk + 0.4)));
      pins[1].visible = t > tk - 0.2;
      frame(T);
      globe.updateMatrixWorld();
      const [ax, ay] = project(pins[0].getWorldPosition(new THREE.Vector3()));
      const [bx, by] = project(pins[1].getWorldPosition(new THREE.Vector3()));
      const inside = x => K.clamp(x, CFG.edge, K.W - CFG.edge);
      K.text(`Sun (${length(D.ballM)} ball)`, inside(ax), ay - 50, { font: "label", alpha: K.seg(t, 0.2, 0.6) });
      K.text(`Proxima (${length(D.ballM * D.proximaRadiusSun)} ball)`, inside(bx), by - 50, { font: "label", alpha: K.seg(t, tb, tb + 0.3) * (t > tk - 0.2 ? 1 : 0) });
      K.text(length(proximaM()), K.W / 2, K.H * 0.1, { font: "title", alpha: K.seg(t, tk - 0.2, tk + 0.2) });
    },

    // So you would never walk there. Between those 2 balls: 6,930 kilometers of almost empty space.
    payoff(t, sc, T) {
      reset(); globe.visible = true;
      const G = CFG.globe, c = V(G.at);
      look(c.clone().add(V([0, 0, K.lerp(G.distance, G.wide * 1.3, K.ease(t / sc.duration))])), c.clone().add(V([0, G.aimY, 0])));
      SPACE.clip(camera, 0.01, 10000);
      drawArc(1); pins[1].visible = true;
      frame(T);
      K.text(length(proximaM()), K.W / 2, K.H * 0.1, { font: "title" });
      K.text("of almost empty space", K.W / 2, K.H * 0.1 + 60, { font: "label", alpha: K.seg(t, sc.duration * 0.5, sc.duration * 0.6) });
    },

    // Follow for more.
    close(t, sc, T) {
      reset(); showSun(D.ballM * CFG.sun.glow);
      look(V([0, 0, CFG.hook.to]), V([0, 0, 0]));
      frame(T);
      K.pill("Follow for more", K.W / 2, K.H * 0.12, { alpha: K.seg(t, 0, 0.3), font: "label" });
    },
  };
})();
