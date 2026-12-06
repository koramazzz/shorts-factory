// 3D overlay for "the circle that holds most of humanity": a NASA-mapped globe with a glowing
// spherical cap of the topic's radius around its centre city. The circle is swept out like a
// compass, the night side's city lights show who lives inside, labels pop on their words, the globe
// spins past the rest of the world and two bars tally inside against everyone else. The last shot
// ends on the hook's pose, so the video loops. Places, radius and counts come from topic.json data;
// camera poses and look live in CFG.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    earth: { segments: 192, atmosphere: 1.022 },
    look: { nightGain: 2.2, oceanShine: 0.55, rim: 0.85, cloudOpacity: 0.06, haze: [0.01, 0.025, 0.06] },
    stars: { count: 1400, seed: 33, radius: 40, size: 0.05, brightness: 0.5 },
    // sun direction in camera space (right, up, toward the camera): day keeps the facing side lit,
    // night turns it away so the city lights show
    sun: { day: [-0.45, 0.4, 0.8], night: [-0.3, 0.3, -0.9] },
    cap: {
      lift: 1.003,                                // the cap's shell sits just above the ground
      color: [1.0, 0.85, 0.3], fill: 0.1, ring: 0.95, ringPx: 7, glowPx: 26, dimOutside: 0.45,
    },
    // camera poses: where it looks from (lat, lon), distance in Earth radii, and how far (pixels) the
    // globe is lifted above the frame's centre to keep it clear of the captions
    pose: {
      hook: { lat: 18, lon: 102.5, distance: 4.7, lift: 260 },
      push: { lat: 20, lon: 102.5, distance: 4.3, lift: 250 },
      pin: { lat: 24.3, lon: 102.5, distance: 3.2, lift: 240 },
      sweep: { lat: 20, lon: 102.5, distance: 4.7, lift: 260 },
      inside: { lat: 24, lon: 99, distance: 4.4, lift: 250 },
      empty: { lat: 28, lon: 94, distance: 3.7, lift: 240 },
      area: { lat: 12, lon: 102.5, distance: 6.6, lift: 100 },
      spin: { distance: 6.2, lift: 300 },
    },
    // the spin past the rest of the world: camera (lat, lon) as it reaches each place's word;
    // longitudes run on past -180 so the globe keeps turning one way and ends back on the hook's pose
    spin: [
      { at: "Europe,", lat: 38, lon: 18 },
      { at: "Africa,", lat: 8, lon: 14 },
      { at: "Americas,", lat: 12, lon: -80 },
      { at: "Australia.", lat: -12, lon: -222 },
    ],
    settle: 1.0,                                  // seconds a shot glides from the last pose to its own
    sweepTime: 1.6,                               // seconds the compass takes to go round
    pop: 0.35,                                    // seconds a label takes to appear
    facing: 0.25,                                 // labels hide when their place turns further away than this
    pin: { dot: 11, ring: 30, pulse: 3 },
    labelGap: 34,
    below: ["bangladesh"],                       // places whose name sits under the dot, clear of a neighbour's
    stat: { y: 250, kickerGap: 100 },
    bars: { x: 110, width: 860, y: 230, row: 150, height: 34, grow: 0.6, pad: 40, fadeOut: 0.5 },
  };
  let K, D, R, scene, camera, earthMat, capMat, cap, syncAir;
  const { V } = SPACE;
  const sunDir = V(CFG.sun.day).normalize();
  const deg = THREE.MathUtils.degToRad;

  // a point on the unit globe for a latitude and longitude, matching the equirectangular map
  function surface(lat, lon) {
    const la = deg(lat), phi = deg(lon + 180);
    return V([-Math.cos(phi) * Math.cos(la), Math.sin(la), Math.sin(phi) * Math.cos(la)]);
  }
  const tangent = (lat, lon, dLat, dLon) => surface(lat + dLat, lon + dLon).sub(surface(lat, lon)).normalize();

  // glowing cap: soft fill inside the angular radius, a bright ring at its edge drawn round from
  // north through east up to `sweep`, and a dimmer outside
  function capMaterial(center, north, east, angle) {
    const C = CFG.cap;
    return new THREE.ShaderMaterial({
      uniforms: {
        center: { value: center }, north: { value: north }, east: { value: east }, angle: { value: angle },
        sweep: { value: 1 }, fill: { value: 0 }, ring: { value: 0 }, dim: { value: 0 },
        ringWidth: { value: 0.01 }, glowWidth: { value: 0.03 }, color: { value: V(C.color) },
      },
      transparent: true, depthWrite: false,
      vertexShader: `
        varying vec3 vP;
        void main() { vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `
        uniform vec3 center, north, east, color; uniform float angle, sweep, fill, ring, dim, ringWidth, glowWidth;
        varying vec3 vP;
        const float TAU = 6.28318530718;
        void main() {
          vec3 p = normalize(vP);
          float a = acos(clamp(dot(p, center), -1.0, 1.0));
          vec3 q = p - center * dot(p, center);
          float az = atan(dot(q, east), dot(q, north));
          az = az < 0.0 ? az + TAU : az;
          float drawn = step(az / TAU, sweep);
          float edge = abs(a - angle);
          float line = (1.0 - smoothstep(ringWidth * 0.5, ringWidth * 0.5 + 0.0025, edge)) * drawn;
          float halo = (1.0 - smoothstep(0.0, glowWidth, edge)) * drawn * 0.45;
          float inside = 1.0 - smoothstep(angle - 0.004, angle + 0.004, a);
          vec3 col = color * (line + halo + inside * fill);
          float alpha = clamp((line + halo) * ring + inside * fill + (1.0 - inside) * dim, 0.0, 1.0);
          vec3 rgb = alpha > 0.0 ? col * ((line + halo) * ring + inside * fill) / alpha : vec3(0.0);
          gl_FragColor = vec4(rgb, alpha);
        }`,
    });
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.01, far: 100 }));
    earthMat = SPACE.earthMaterial(K, R, CFG.look, sunDir);
    const p = SPACE.planetWithAir(earthMat, SPACE.atmosphereMaterial(sunDir, CFG.earth.atmosphere), CFG.earth.atmosphere, CFG.earth.segments);
    syncAir = p.sync;
    const { lat, lon } = D.center;
    capMat = capMaterial(surface(lat, lon), tangent(lat, lon, 0.01, 0), tangent(lat, lon, 0, 0.01), D.radiusKm / D.earthRadiusKm);
    cap = new THREE.Mesh(new THREE.SphereGeometry(CFG.cap.lift, CFG.earth.segments, CFG.earth.segments), capMat);
    scene.add(p.body, p.air, cap, SPACE.starField(K, CFG.stars));
  };

  // ---------- helpers ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const place = id => D.places.find(p => p.id === id);
  const angle = () => D.radiusKm / D.earthRadiusKm;
  const outsideBillion = () => D.worldBillion - D.insideBillion;
  const surfaceShare = () => (1 - Math.cos(angle())) / 2;

  // camera pose blended between two poses: positions slerp around the globe, distance and lift lerp
  function pose(a, b = a, p = 0) {
    const lat = K.lerp(a.lat, b.lat, p), lon = K.lerp(a.lon, b.lon, p);
    camera.position.copy(surface(lat, lon)).multiplyScalar(K.lerp(a.distance, b.distance, p));
    camera.up.set(0, 1, 0);
    camera.lookAt(0, 0, 0);
    camera.setViewOffset(K.W, K.H, 0, K.lerp(a.lift, b.lift, p), K.W, K.H);
    camera.updateMatrixWorld();
  }
  // glide into a shot's own pose from the previous one over the first CFG.settle seconds
  const glide = (from, to, t) => pose(from, to, K.ease(K.seg(t, 0, CFG.settle)));

  // the sun follows the camera: 0 = facing side lit, 1 = facing side at night
  function light(night) {
    const [r, u, f] = [0, 1, 2].map(i => K.lerp(CFG.sun.day[i], CFG.sun.night[i], night));
    const right = V([1, 0, 0]).applyQuaternion(camera.quaternion), up = V([0, 1, 0]).applyQuaternion(camera.quaternion);
    const toCam = camera.position.clone().normalize();
    sunDir.copy(right.multiplyScalar(r).add(up.multiplyScalar(u)).add(toCam.multiplyScalar(f))).normalize();
  }

  function circle({ sweep = 1, ring = 1, fill = 1, dim = 1 } = {}) {
    const C = CFG.cap, u = capMat.uniforms, px = SPACE.screenRadius(K, camera, V([0, 0, 0]), 1);
    u.sweep.value = sweep; u.ring.value = C.ring * ring; u.fill.value = C.fill * fill; u.dim.value = C.dimOutside * dim;
    u.ringWidth.value = C.ringPx / px; u.glowWidth.value = C.glowPx / px;
  }

  function frame(T) {
    syncAir();
    earthMat.uniforms.cloudShift.value = T * 0.003;
    R.render(scene, camera);
  }

  const toScreen = v => SPACE.project(K, camera, v);
  const facing = v => v.dot(camera.position.clone().normalize()) > CFG.facing;

  // a place's name above a dot, popping in at its word
  function tag(sc, t, p, { color = "text", alpha = 1 } = {}) {
    const n = surface(p.lat, p.lon);
    if (!facing(n)) return;
    const tw = at(sc, p.word, 0), a = K.seg(t, tw - 0.1, tw - 0.1 + CFG.pop) * alpha;
    if (a <= 0) return;
    const [x, y] = toScreen(n), c = K.ctx;
    c.save(); c.globalAlpha = a; c.fillStyle = K.color(color);
    c.beginPath(); c.arc(x, y, 7, 0, Math.PI * 2); c.fill(); c.restore();
    const dy = CFG.below.includes(p.id) ? CFG.labelGap + 20 : -CFG.labelGap - 20;
    K.pill(p.name, x, y + dy, { alpha: a, color, font: "label", scale: 0.85 + 0.15 * K.easeBack(a) });
  }

  function pin(t, alpha) {
    if (alpha <= 0) return;
    const [x, y] = toScreen(surface(D.center.lat, D.center.lon)), P = CFG.pin, c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.fillStyle = K.color("highlight"); c.strokeStyle = K.color("highlight"); c.lineWidth = 4;
    c.beginPath(); c.arc(x, y, P.dot, 0, Math.PI * 2); c.fill();
    c.beginPath(); c.arc(x, y, P.ring + P.pulse * Math.sin(t * 6), 0, Math.PI * 2); c.stroke();
    c.restore();
    return [x, y];
  }

  // the compass arm: a great-circle line from the centre out to the ring at the sweep's bearing
  function arm(sweep, alpha, label) {
    if (alpha <= 0) return;
    const u = capMat.uniforms, c0 = u.center.value, b = sweep * Math.PI * 2;
    const dir = u.north.value.clone().multiplyScalar(Math.cos(b)).add(u.east.value.clone().multiplyScalar(Math.sin(b)));
    const pt = s => c0.clone().multiplyScalar(Math.cos(s)).add(dir.clone().multiplyScalar(Math.sin(s))).multiplyScalar(CFG.cap.lift);
    const steps = 24, pts = Array.from({ length: steps + 1 }, (_, i) => toScreen(pt((angle() * i) / steps)));
    const c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = 5; c.setLineDash([16, 12]);
    c.beginPath(); pts.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.stroke(); c.restore();
    const [mx, my] = pts[steps >> 1];
    K.pill(label, mx, my - 50, { alpha, color: "highlight", font: "label" });
  }

  function stat(value, kicker, alpha) {
    const S = CFG.stat;
    K.text(value, K.W / 2, S.y, { font: "stat", color: "highlight", alpha });
    K.text(kicker, K.W / 2, S.y + S.kickerGap, { font: "kicker", alpha });
  }

  const billions = n => `${n.toFixed(1)} ${D.labels.unit}`;

  // two bars, inside against everyone else, each growing in at its own time
  function bars(t, tInside, tOutside, alpha) {
    const B = CFG.bars, c = K.ctx, max = Math.max(D.insideBillion, outsideBillion());
    c.save(); c.globalAlpha = alpha * K.seg(t, Math.min(tInside, tOutside) - 0.1, Math.min(tInside, tOutside) + 0.2);
    c.fillStyle = K.color("panel");
    c.beginPath(); c.roundRect(B.x - B.pad, B.y - B.pad - 20, B.width + 2 * B.pad, B.row + B.height + 2 * B.pad + 60, 24); c.fill();
    c.restore();
    [[D.labels.inside, D.insideBillion, "highlight", tInside], [D.labels.outside, outsideBillion(), "label", tOutside]].forEach(([name, v, color, ts], i) => {
      const a = K.seg(t, ts - 0.1, ts + 0.2) * alpha, g = K.ease(K.seg(t, ts, ts + B.grow)), y = B.y + i * B.row;
      if (a <= 0) return;
      K.text(name, B.x, y, { font: "label", color, align: "left", alpha: a });
      K.text(billions(v * g), B.x + B.width, y, { font: "label", color, align: "right", alpha: a });
      c.save(); c.globalAlpha = a; c.fillStyle = "rgba(255,255,255,0.15)";
      c.beginPath(); c.roundRect(B.x, y + 40, B.width, B.height, B.height / 2); c.fill();
      c.fillStyle = K.color(color);
      c.beginPath(); c.roundRect(B.x, y + 40, Math.max(B.height, B.width * (v / max) * g), B.height, B.height / 2); c.fill();
      c.restore();
    });
  }

  // camera through the spin keyframes, each reached on its word; ends on the hook's pose
  function spinPose(sc, t) {
    const P = CFG.pose, keys = [{ t: 0, ...P.area }];
    CFG.spin.forEach((k, i) => keys.push({ t: at(sc, k.at, (i + 1) * sc.duration / (CFG.spin.length + 1)), ...P.spin, lat: k.lat, lon: k.lon }));
    let i = 0;
    while (i < keys.length - 2 && t > keys[i + 1].t) i++;
    pose(keys[i], keys[i + 1], K.ease(K.seg(t, keys[i].t, keys[i + 1].t)));
  }

  // ---------- scenes ----------
  const P = CFG.pose;
  window.SCENES = {
    // If you live outside this circle, you are in the minority, and you never knew it.
    // 4.3 billion people live inside. But how small is it?
    hook(t, sc, T) {
      const ts = at(sc, "small", sc.duration * 0.8);
      pose(P.hook, P.push, K.ease(K.seg(t, ts - 0.6, sc.duration)));
      light(0); circle({ dim: 1 - K.seg(t, ts - 0.4, ts) * 0.5 });
      frame(T);
      const tn = at(sc, "4.3", sc.duration * 0.55);
      const a = K.seg(t, tn - 0.15, tn + 0.15) * (1 - K.seg(t, ts - 0.2, ts + 0.2));
      stat(billions(D.insideBillion * K.easeOut(K.seg(t, tn - 0.15, tn + 0.6))), D.labels.people, a);
    },

    // Start in Yuxi, a city in southwest China, and reach out 4,000 kilometers in every direction.
    center(t, sc, T) {
      const ty = at(sc, "Yuxi,", 0.3), tr = at(sc, "reach", sc.duration * 0.45), tk = at(sc, "4,000", sc.duration * 0.6);
      const out = K.ease(K.seg(t, 0, 0.5));                          // the old circle fades as the camera dives in
      if (t < tr) pose(P.push, P.pin, K.ease(K.seg(t, 0, ty + 0.6)));
      else pose(P.pin, P.sweep, K.ease(K.seg(t, tr, tr + CFG.settle)));
      const sweep = K.ease(K.seg(t, tk, tk + CFG.sweepTime)), drawn = t >= tk;
      light(0);
      circle(drawn ? { sweep, fill: sweep, dim: sweep } : { ring: 1 - out, fill: 1 - out, dim: 1 - out });
      frame(T);
      const xy = pin(t, K.seg(t, ty - 0.1, ty + 0.2));
      if (xy) K.pill(`${D.center.name}`, xy[0], xy[1] + 70, { alpha: K.seg(t, ty, ty + 0.3) * (1 - K.seg(t, tk, tk + 0.4)), font: "label" });
      arm(sweep, K.seg(t, tk - 0.2, tk + 0.1), `${D.radiusKm.toLocaleString("en-US")} km`);
    },

    // Inside are all of China and India, plus Bangladesh, most of Japan, and the Philippines.
    inside(t, sc, T) {
      glide(P.sweep, P.inside, t);
      light(K.ease(K.seg(t, 0.2, 1.4))); circle({ fill: 0.6 });
      frame(T);
      pin(t, 1);
      for (const id of ["china", "india", "bangladesh", "japan", "philippines"]) tag(sc, t, place(id));
    },

    // But it also holds the Tibetan Plateau, the Taklamakan Desert, and a lot of open ocean.
    empty(t, sc, T) {
      glide(P.inside, P.empty, t);
      light(1); circle({ fill: 0.6 });
      frame(T);
      for (const id of ["tibet", "taklamakan", "ocean"]) tag(sc, t, place(id), { color: "label" });
    },

    // All of that covers less than 10 percent of Earth's surface.
    area(t, sc, T) {
      glide(P.empty, P.area, t);
      light(1 - K.ease(K.seg(t, 0, 1.2))); circle({ fill: 1.6 });
      frame(T);
      const tn = at(sc, "10", sc.duration * 0.5), share = surfaceShare() * 100;
      stat(`${(share * K.easeOut(K.seg(t, tn - 0.2, tn + 0.7))).toFixed(1)}%`, D.labels.surface, K.seg(t, tn - 0.3, tn));
    },

    // Now turn the globe. Europe, Africa, both Americas, Australia.
    outside(t, sc, T) {
      spinPose(sc, t);
      light(0); circle();
      frame(T);
      for (const id of ["europe", "africa", "americas", "australia"]) tag(sc, t, place(id), { color: "label" });
    },

    // Add up everyone out here, and they still come up short, which means
    tally(t, sc, T) {
      const last = CFG.spin[CFG.spin.length - 1];
      glide({ ...P.spin, lat: last.lat, lon: last.lon }, { ...P.hook, lon: P.hook.lon - 360 }, t);
      light(0); circle();
      frame(T);
      // the bars leave before the cut, so the hook's first frame follows on without a jump
      bars(t, at(sc, "short,", sc.duration * 0.6), at(sc, "Add", 0.2), 1 - K.seg(t, sc.duration - CFG.bars.fadeOut, sc.duration));
    },
  };
})();
