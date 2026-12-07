// 3D overlay for "does crossing the equator flip a toilet's swirl?": three sets that take turns on
// one stage. A NASA-mapped Earth turns, paths that travel far curve right in the north and left in
// the south, and two storms spin opposite ways across the equator. A toilet (bowl, seat, cistern)
// swirls the way its rim jets are angled. Shapiro's 1962 tank rests under a cover, is drained, and
// its float turns counterclockwise; the 1965 Sydney tank beside it turns clockwise. Real footage of
// a toilet plays under the hook's first line; the 3D canvas steps aside wherever footage shows.
// Numbers and words come from topic.json data (1 world unit = 1 m, except the Earth: radius 1);
// layout, camera poses and look live in CFG. No shadow maps, no heavy geometry: CI renders on a
// software GPU.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    room: { top: "#1b2433", bottom: "#07090d", size: [4, 512] },
    light: { key: [0.5, 1.2, 0.9], keyPower: 2.2, fill: [-0.9, 0.4, 0.3], fillPower: 0.5, ambient: 0.35,
             sky: 0xdfe8ff, ground: 0x4a4038, hemi: 0.6 },
    // the Earth: sunlight from front-left, face: the longitude turned to the camera mid-scene (degrees)
    sun: [-0.35, 0.3, 0.9],
    look: { nightGain: 0, oceanShine: 0.55, rim: 0.8, cloudOpacity: 0.5, haze: [0.025, 0.06, 0.15] },
    earth: { segments: 128, atmosphere: 1.025, face: 126, spin: 0.04, hookSpin: 0.35, cloudDrift: 0.002 },
    stars: { count: 1400, seed: 4, radius: 40, size: 0.05, brightness: 0.55 },
    equator: { radius: 1.003, tube: 0.004, color: 0xffd84d },
    // the hook's turning arrow: a ring of this radius at this height around the axis, front half only
    spinArrow: { radius: 1.12, y: 0.55, from: -2.8, to: -0.35 },
    // paths that travel far, heading east from lat (+/-) and lon (degrees), bending toward the equator
    paths: { lat: 32, lon: 92, reach: 50, bend: 15, steps: 48, dash: [16, 14], grow: 1.1, label: [110, 60] },   // label: px left of the tip and toward the equator
    // storms on the globe; turn: +1 counterclockwise seen from above, -1 clockwise
    storms: [{ lat: 20, lon: 133, turn: 1 }, { lat: -15, lon: 118, turn: -1 }],
    storm: { radius: 0.15, lift: 1.006, arms: 3, wind: 2.6, inner: 0.14, px: 512, alpha: 0.85, rate: 1.5, eye: 0.1,
             arc: 1.4, sweep: 4.4, pop: 0.5, labelGap: 40 },
    // the swirl painted on water (toilet and tanks): fainter streaks than a storm's
    waterSwirl: { arms: 3, wind: 2.2, inner: 0.1, px: 512, alpha: 0.3 },
    // the toilet, in meters: the bowl is a lathe profile (r, y), outer wall up, over the rim, inner wall
    // down to the drain; stretch makes it longer front to back
    toilet: {
      ceramic: 0xf3f2ee, shininess: 90, specular: 0x5a5a5a, stretch: 1.28, segments: 72,
      profile: [[0.12, 0], [0.11, 0.08], [0.115, 0.16], [0.15, 0.26], [0.18, 0.33], [0.195, 0.37], [0.2, 0.39],
                [0.196, 0.405], [0.18, 0.408], [0.172, 0.395], [0.165, 0.365], [0.14, 0.3], [0.1, 0.24],
                [0.06, 0.19], [0.035, 0.15], [0, 0.14]],
      innerFrom: 9,                                // first profile point on the inner wall
      seat: { radius: 0.192, tube: 0.019, y: 0.425 },
      lid: { radius: 0.2, thick: 0.02, y: 0.44, z: -0.21, tilt: 0.12 },
      cistern: { size: [0.42, 0.36, 0.17], y: 0.44, z: -0.36, cap: 0.025, button: [0.03, 0.012] },
      water: { level: 0.25, color: 0xd6eef8, opacity: 0.93, rate: 1.6, base: ["#5f9dbd", "#cfe8f4"] },
      jets: { count: 14, y: 0.388, sweep: 0.55, drop: 0.07, samples: 10, width: 6, dash: [12, 9], flow: 60,
              head: 16, hole: 6, facing: -0.15, labelDrop: 0.1, makerY: 0.7 },   // labelDrop: m below the jets; makerY: share of the height
      floor: { size: 6, tile: 0.3, base: "#cfd3d6", grout: "#9aa1a7", px: 1024 },
      wall: { size: [6, 4], tile: 0.15, base: "#9fc3d8", grout: "#7f9fb3", px: 1024, z: -0.47 },
    },
    // the lab: two tanks on one floor, north (Massachusetts) and south (Sydney); sizes from data
    lab: {
      sites: { north: [0, 0, -1.25], south: [0, 0, 1.25] },
      stand: 0.72, plate: 0.03, legs: 4, leg: 0.035, standColor: 0x5b646d, segments: 96,
      wall: 0xc4ccd3, rim: 0.012,
      water: { color: 0x8cc4e0, opacity: 0.9, full: 0.9, drained: 0.55, drain: 0.04 },   // shares of the depth; drain per s
      swirl: { opacity: 0.5 },
      float: { size: [0.2, 0.014, 0.02], color: 0xc08a50, lift: 0.008, spin: 0.9, ramp: 1.2 },   // drawn larger than the real 1-inch slivers so it reads on a phone
      cover: { color: 0xeaf4ff, opacity: 0.5, lift: 0.05, over: 1.05, rise: 0.8, fade: 0.6 },
      hose: { radius: 0.016, color: 0x2a2f35, points: [[0, 0, 0], [0, -0.42, 0], [0.12, -0.66, 0.12], [0.5, -0.69, 0.5], [0.78, -0.69, 0.78]] },
      stopper: { radius: 0.024, length: 0.06, color: 0xd9534f, pop: [0.25, 0.2, 0.15], time: 0.5 },   // pop: where it lands (x, z) and how high it flies (y), m
      floor: { size: 14, base: [92, 96, 100], grain: 26, px: 512 },
      person: { color: 0x9aa3ad, rough: 0.6, height: 1.75, at: [-0.5, 0, -1.3], face: 0.25,   // behind the north tank (m from it)
                body: { head: { r: 0.065, y: 0.925 }, torso: { r: 0.1, len: 0.22, y: 0.68 },
                        arm: { r: 0.032, len: 0.3, x: 0.15, at: 0.82 }, leg: { r: 0.045, len: 0.4, x: 0.06, at: 0.5 } },
                pose: [0.08, 0.03] },
      arc: { radius: 0.3, sweep: 4.4, label: 0.55, side: { north: -1, south: 1 } },   // the turning arrow around a float (m, radians); its word sits this far north (-1) or south (+1) of the float (m)
      clock: { count: 1.2 },                     // s the 24-hour counter takes to run up
    },
    // camera poses: at (aim point), dist, yaw (radians to the right), pitch (radians up)
    pose: {
      earthWide: { at: [0, 0, 0], dist: 7.2, yaw: 0, pitch: 0.3 },
      earthNear: { at: [0, -0.1, 0], dist: 4.6, yaw: 0, pitch: 0.04 },
      toiletSide: { at: [0, 0.34, -0.05], dist: 2.4, yaw: 0.6, pitch: 0.36 },
      toiletInto: { at: [0, 0.27, -0.02], dist: 1.05, yaw: 0.08, pitch: 1.0 },
      toiletEnd: { at: [0, 0.3, -0.05], dist: 1.6, yaw: -0.35, pitch: 0.75 },
      tankPeek: { site: "north", at: [0, 0.75, 0], dist: 3.6, yaw: 0.3, pitch: 0.9 },
      tankPeekIn: { site: "north", at: [0, 0.75, 0], dist: 3.1, yaw: 0.2, pitch: 1.0 },
      tankWide: { site: "north", at: [-0.1, 0.85, -0.45], dist: 7.0, yaw: 0.3, pitch: 0.32 },
      tankNear: { site: "north", at: [0, 0.8, -0.3], dist: 6.2, yaw: 0.22, pitch: 0.38 },
      tankTop: { site: "north", at: [0, 0.75, 0], dist: 3.4, yaw: 0, pitch: 1.42 },
      bothTop: { at: [0, 0.75, 0.69], dist: 10.5, yaw: 0, pitch: 1.5 },
    },
    arrow: { width: 8, head: 26 },
    labelReach: 200, edge: 120, statY: 330, kickerY: 250, statLabelGap: 110, pillY: 0.12,
    cut: 0.1,                                    // s before a word that a set change lands
  };
  let K, D, Lb, R, scene, camera, sets, roomBg, spaceBg;
  let globe, earthMat, storms, toilet, bowlWater, tanks;
  const { V } = SPACE;
  const TAU = Math.PI * 2;
  const deg = d => (d * Math.PI) / 180;
  const fmt = n => n.toLocaleString("en-US");

  // ---------- small builders ----------
  function canvas(w, h, paint) {
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    paint(cv.getContext("2d"), w, h);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }
  const gradient = B => canvas(B.size[0], B.size[1], (c, w, h) => {
    const g = c.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, B.top); g.addColorStop(1, B.bottom);
    c.fillStyle = g; c.fillRect(0, 0, w, h);
  });

  // a tiled surface: px canvas, tiles of `tile` m on a surface `span` m wide
  function tiles(T, span) {
    const tex = canvas(T.px, T.px, (c, w) => {
      const n = Math.round(span / T.tile), s = w / n;
      c.fillStyle = T.grout; c.fillRect(0, 0, w, w);
      c.fillStyle = T.base;
      for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) c.fillRect(i * s + 1.5, j * s + 1.5, s - 3, s - 3);
    });
    tex.anisotropy = R.capabilities.getMaxAnisotropy();
    return tex;
  }

  // a swirl seen from above (north up): arms wind inward counterclockwise; mirror the mesh for the other way
  function swirlTexture(S, { base = null, eye = 0 } = {}) {
    return canvas(S.px, S.px, (c, w) => {
      const h = w / 2;
      if (base) {
        const g = c.createRadialGradient(h, h, 0, h, h, h);
        g.addColorStop(0, base[0]); g.addColorStop(1, base[1]);
        c.fillStyle = g; c.beginPath(); c.arc(h, h, h, 0, TAU); c.fill();
      }
      c.lineCap = "round";
      for (let k = 0; k < S.arms; k++) {
        for (let i = 0; i < 90; i++) {
          const u0 = i / 90, u1 = (i + 1) / 90;
          const pt = u => {
            const r = h * (S.inner + (1 - S.inner) * u), a = k * TAU / S.arms + S.wind * TAU * (1 - u) * 0.5;
            return [h + r * Math.cos(a), h - r * Math.sin(a)];
          };
          const [x0, y0] = pt(u0), [x1, y1] = pt(u1);
          c.strokeStyle = `rgba(255,255,255,${S.alpha * Math.sin(Math.PI * u0)})`;
          c.lineWidth = w * (0.07 * (1 - u0) + 0.015);
          c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); c.stroke();
        }
      }
      if (eye) { c.fillStyle = "rgba(10,20,40,0.55)"; c.beginPath(); c.arc(h, h, h * eye, 0, TAU); c.fill(); }
    });
  }

  function flatDisc(radius, material, segments = 64) {
    const holder = new THREE.Group(), disc = new THREE.Mesh(new THREE.CircleGeometry(radius, segments), material);
    disc.rotation.x = -Math.PI / 2;
    holder.add(disc);
    holder.userData.disc = disc;
    return holder;
  }
  // turn a flat disc: positive angles turn it counterclockwise seen from above
  const turnDisc = (holder, a) => { holder.userData.disc.rotation.z = a; };

  function tube(points, radius, material) {
    const curve = new THREE.CatmullRomCurve3(points.map(p => V(p)));
    return new THREE.Mesh(new THREE.TubeGeometry(curve, 64, radius, 10, false), material);
  }

  // ---------- the Earth ----------
  function makeEarth() {
    const E = CFG.earth, g = new THREE.Group(), sunDir = V(CFG.sun).normalize();
    earthMat = SPACE.earthMaterial(K, R, CFG.look, sunDir);
    globe = new THREE.Mesh(new THREE.SphereGeometry(1, E.segments, E.segments), earthMat);
    const Q = CFG.equator, ring = new THREE.Mesh(new THREE.TorusGeometry(Q.radius, Q.tube, 8, 256),
      new THREE.MeshBasicMaterial({ color: Q.color, toneMapped: false }));
    ring.rotation.x = Math.PI / 2;
    globe.add(ring);
    const S = CFG.storm, tex = swirlTexture(S, { eye: S.eye });
    storms = CFG.storms.map(st => {
      const n = SPACE.surface(st.lat, st.lon), holder = new THREE.Group();
      holder.position.copy(n.clone().multiplyScalar(S.lift));
      holder.lookAt(n.clone().multiplyScalar(2));
      const disc = new THREE.Mesh(new THREE.CircleGeometry(S.radius, 64),
        new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, toneMapped: false }));
      disc.scale.x = st.turn;                     // mirrored arms for a clockwise storm
      holder.add(disc); globe.add(holder);
      return { ...st, holder, disc };
    });
    const air = new THREE.Mesh(new THREE.SphereGeometry(E.atmosphere, 96, 96), SPACE.atmosphereMaterial(sunDir, E.atmosphere));
    g.add(globe, air, SPACE.starField(K, CFG.stars));
    return g;
  }

  // the longitude `face` turned to the camera, plus a drift of `angle` radians eastward
  function turnEarth(angle, T) {
    const p = SPACE.surface(0, CFG.earth.face);
    globe.rotation.y = -Math.atan2(p.x, p.z) + angle;
    globe.updateMatrixWorld(true);
    earthMat.uniforms.cloudShift.value = T * CFG.earth.cloudDrift;
  }
  const onGlobe = (lat, lon, r = 1) => globe.localToWorld(SPACE.surface(lat, lon).multiplyScalar(r));
  const facing = p => p.clone().normalize().dot(camera.position.clone().sub(p).normalize()) > 0.05;

  function setStorms(T, scale) {
    for (const s of storms) {
      s.holder.visible = scale > 0;
      s.holder.scale.setScalar(Math.max(scale, 1e-3));
      s.disc.rotation.z = s.turn * CFG.storm.rate * T;
    }
  }

  // ---------- the toilet ----------
  const Tt = () => CFG.toilet;
  // the inner wall's radius at height y (the profile's inner part runs downward)
  function innerRadius(y) {
    const P = Tt().profile.slice(Tt().innerFrom);
    for (let i = 0; i + 1 < P.length; i++) {
      const [r0, y0] = P[i], [r1, y1] = P[i + 1];
      if (y <= y0 && y >= y1) return K.lerp(r0, r1, (y0 - y) / (y0 - y1));
    }
    return P[P.length - 1][0];
  }
  // a point on the inner wall at angle a (counterclockwise from +x seen from above) and height y
  const wallPoint = (a, y, inset = 0) => {
    const r = innerRadius(y) - inset;
    return toilet.localToWorld(V([r * Math.cos(a), y, -r * Math.sin(a) * Tt().stretch]));
  };

  function makeToilet() {
    const Ti = Tt(), g = new THREE.Group();
    const ceramic = new THREE.MeshPhongMaterial({ color: Ti.ceramic, shininess: Ti.shininess, specular: Ti.specular, side: THREE.DoubleSide });
    const bowl = new THREE.Mesh(new THREE.LatheGeometry(Ti.profile.map(([r, y]) => new THREE.Vector2(r, y)), Ti.segments), ceramic);
    bowl.scale.z = Ti.stretch;
    const S = Ti.seat, seat = new THREE.Mesh(new THREE.TorusGeometry(S.radius, S.tube, 16, 96), ceramic);
    seat.rotation.x = Math.PI / 2; seat.position.y = S.y; seat.scale.y = Ti.stretch;
    const Ld = Ti.lid, lid = new THREE.Mesh(new THREE.CylinderGeometry(Ld.radius, Ld.radius, Ld.thick, 64), ceramic);
    lid.scale.z = Ti.stretch; lid.rotation.x = Math.PI / 2 - Ld.tilt;
    lid.position.set(0, Ld.y + Ld.radius * Ti.stretch, Ld.z);
    const C = Ti.cistern, cistern = new THREE.Mesh(new THREE.BoxGeometry(...C.size), ceramic);
    cistern.position.set(0, C.y + C.size[1] / 2, C.z);
    const cap = new THREE.Mesh(new THREE.BoxGeometry(C.size[0] + C.cap, C.cap, C.size[2] + C.cap), ceramic);
    cap.position.set(0, C.y + C.size[1] + C.cap / 2, C.z);
    const button = new THREE.Mesh(new THREE.CylinderGeometry(C.button[0], C.button[0], C.button[1], 32), ceramic);
    button.position.set(0, C.y + C.size[1] + C.cap + C.button[1] / 2, C.z);
    const W = Ti.water;
    bowlWater = flatDisc(innerRadius(W.level) * 0.99, new THREE.MeshPhongMaterial({
      map: swirlTexture(CFG.waterSwirl, { base: W.base }), color: W.color,
      transparent: true, opacity: W.opacity, shininess: 120, specular: 0x888888 }));
    bowlWater.position.y = W.level; bowlWater.scale.z = Ti.stretch;
    const F = Ti.floor, floor = new THREE.Mesh(new THREE.PlaneGeometry(F.size, F.size),
      new THREE.MeshStandardMaterial({ map: tiles(F, F.size), roughness: 0.6 }));
    floor.rotation.x = -Math.PI / 2;
    const Wl = Ti.wall, wall = new THREE.Mesh(new THREE.PlaneGeometry(...Wl.size),
      new THREE.MeshStandardMaterial({ map: tiles(Wl, Wl.size[0]), roughness: 0.5 }));
    wall.position.set(0, Wl.size[1] / 2, Wl.z);
    g.add(bowl, seat, lid, cistern, cap, button, bowlWater, floor, wall);
    return g;
  }

  // ---------- the lab ----------
  const La = () => CFG.lab;
  const tankR = () => D.tankM / 2;
  const depth = () => D.depthCm / 100;

  function makeTank(material, standMat, floatMat) {
    const L = La(), g = new THREE.Group(), r = tankR(), h = depth(), top = L.stand;
    const wall = new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, L.segments, 1, true), material);
    wall.position.y = top + h / 2;
    const bottom = flatDisc(r, material, L.segments); bottom.position.y = top + 0.001;
    const rim = new THREE.Mesh(new THREE.TorusGeometry(r, L.rim, 8, L.segments), material);
    rim.rotation.x = Math.PI / 2; rim.position.y = top + h;
    const plate = new THREE.Mesh(new THREE.CylinderGeometry(r * 1.02, r * 1.02, L.plate, L.segments), standMat);
    plate.position.y = top - L.plate / 2;
    g.add(wall, bottom, rim, plate);
    for (let i = 0; i < L.legs; i++) {
      const a = (i + 0.5) * TAU / L.legs, leg = new THREE.Mesh(new THREE.BoxGeometry(L.leg, top - L.plate, L.leg), standMat);
      leg.position.set(0.85 * r * Math.cos(a), (top - L.plate) / 2, 0.85 * r * Math.sin(a));
      g.add(leg);
    }
    const Wt = L.water, water = flatDisc(r * 0.995, new THREE.MeshPhongMaterial({ color: Wt.color, transparent: true,
      opacity: Wt.opacity, shininess: 100, specular: 0x777777 }), L.segments);
    const swirl = flatDisc(r * 0.995, new THREE.MeshBasicMaterial({ map: swirlTexture(CFG.waterSwirl),
      transparent: true, opacity: 0, depthWrite: false }), L.segments);
    const Fl = L.float, flt = new THREE.Group();
    for (const a of [0, Math.PI / 2]) {
      const stick = new THREE.Mesh(new THREE.BoxGeometry(...Fl.size), floatMat);
      stick.rotation.y = a; flt.add(stick);
    }
    g.add(water, swirl, flt);
    return { group: g, water, swirl, float: flt };
  }

  function makeLab() {
    const L = La(), g = new THREE.Group();
    const material = new THREE.MeshPhongMaterial({ color: L.wall, shininess: 40, side: THREE.DoubleSide });
    const standMat = new THREE.MeshStandardMaterial({ color: L.standColor, roughness: 0.6, metalness: 0.3 });
    const floatMat = new THREE.MeshStandardMaterial({ color: L.float.color, roughness: 0.8 });
    tanks = {};
    for (const [name, at] of Object.entries(L.sites)) {
      const t = makeTank(material, standMat, floatMat);
      t.group.position.set(...at);
      tanks[name] = t; g.add(t.group);
    }
    // the north tank's drain hose, its stopper, its cover and the professor beside it
    const N = tanks.north, Hs = L.hose, St = L.stopper;
    const hose = tube(Hs.points.map(([x, y, z]) => [x, y + L.stand, z]), Hs.radius,
      new THREE.MeshStandardMaterial({ color: Hs.color, roughness: 0.7 }));
    const end = Hs.points[Hs.points.length - 1], before = Hs.points[Hs.points.length - 2];
    N.stopper = new THREE.Mesh(new THREE.CylinderGeometry(St.radius, St.radius, St.length, 24),
      new THREE.MeshStandardMaterial({ color: St.color, roughness: 0.5 }));
    N.stopperAt = V([end[0], end[1] + L.stand, end[2]]);
    N.stopper.quaternion.setFromUnitVectors(V([0, 1, 0]), V(end).sub(V(before)).normalize());
    const Cv = L.cover;
    N.cover = flatDisc(tankR() * Cv.over, new THREE.MeshStandardMaterial({ color: Cv.color, transparent: true, opacity: Cv.opacity,
      roughness: 0.3, depthWrite: false, side: THREE.DoubleSide }), L.segments);
    N.group.add(hose, N.stopper, N.cover);
    const P = L.person, person = SPACE.mannequin(new THREE.MeshStandardMaterial({ color: P.color, roughness: P.rough }), P.body);
    person.pose(...P.pose);
    person.root.scale.setScalar(P.height); person.root.position.set(...P.at); person.root.rotation.y = P.face;
    N.person = person.root; N.group.add(person.root);
    const F = L.floor, floor = new THREE.Mesh(new THREE.PlaneGeometry(F.size, F.size), new THREE.MeshStandardMaterial({
      roughness: 0.9, map: canvas(F.px, F.px, (c, w) => {
        const img = c.createImageData(w, w), r = K.rng(5);
        for (let k = 0; k < w * w; k++) {
          const n = (K.vnoise((k % w) * 0.05, Math.floor(k / w) * 0.05, 2) - 0.5) * F.grain + (r() - 0.5) * F.grain * 0.4;
          for (let ch = 0; ch < 3; ch++) img.data[k * 4 + ch] = F.base[ch] + n;
          img.data[k * 4 + 3] = 255;
        }
        c.putImageData(img, 0, 0);
      }) }));
    floor.rotation.x = -Math.PI / 2;
    g.add(floor);
    return g;
  }

  // one tank's state: level (share of the depth), angle of its float (+ counterclockwise), swirl
  // (0..1 visibility of the turning water), cover (1 on, 0 gone), stopper (0 in, 1 popped out)
  function setTank(name, { level = La().water.full, angle = 0, swirl = 0, cover = 0, stopper = 0, visible = true, person = true } = {}) {
    const t = tanks[name], L = La(), y = L.stand + depth() * level;
    t.group.visible = visible;
    if (t.person) t.person.visible = person;
    t.water.position.y = y; t.swirl.position.y = y + 0.002;
    t.swirl.userData.disc.material.opacity = L.swirl.opacity * swirl;
    turnDisc(t.swirl, angle);
    t.float.position.y = y + L.float.lift; t.float.rotation.y = angle;
    if (t.cover) {
      const Cv = L.cover, up = 1 - cover;
      t.cover.visible = cover > 0;
      t.cover.position.y = L.stand + depth() + Cv.lift + Cv.rise * up;
      t.cover.userData.disc.material.opacity = Cv.opacity * K.clamp(cover / Cv.fade);
    }
    if (t.stopper) {                              // pops off the hose's end in an arc and lands on the floor
      const [dx, hop, dz] = L.stopper.pop, e = K.easeOut(stopper);
      t.stopper.position.copy(t.stopperAt).add(V([dx * e, hop * 4 * stopper * (1 - stopper), dz * e]));
    }
  }
  const siteAt = (name, offset = [0, 0, 0]) => V(La().sites[name]).add(V(offset));
  const waterCenter = (name, level) => siteAt(name, [0, La().stand + depth() * level, 0]);

  // ---------- stage ----------
  function show(name) {
    for (const [k, g] of Object.entries(sets)) g.visible = k === name;
    scene.background = name === "earth" ? spaceBg : roomBg;
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data; Lb = data.labels;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure }));
    spaceBg = new THREE.Color(0x000000); roomBg = gradient(CFG.room);
    sets = { earth: makeEarth(), toilet: (toilet = makeToilet()), lab: makeLab() };
    const L = CFG.light, key = new THREE.DirectionalLight(0xffffff, L.keyPower), fill = new THREE.DirectionalLight(0xffffff, L.fillPower);
    key.position.set(...L.key); fill.position.set(...L.fill);
    scene.add(...Object.values(sets), key, fill, new THREE.AmbientLight(0xffffff, L.ambient),
      new THREE.HemisphereLight(L.sky, L.ground, L.hemi));
  };

  // ---------- camera ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const P = CFG.pose;
  const aim = p => (p.site ? siteAt(p.site, p.at) : V(p.at)).toArray();
  function mix(a, b, p) {
    const A = aim(a), B = aim(b);
    return { at: A.map((v, i) => K.lerp(v, B[i], p)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)),
             yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) };
  }
  function view(p) {
    const target = V(aim(p)), cp = Math.cos(p.pitch);
    camera.position.copy(target).add(V([Math.sin(p.yaw) * cp, Math.sin(p.pitch), Math.cos(p.yaw) * cp]).multiplyScalar(p.dist));
    camera.up.set(0, 1, 0); camera.lookAt(target);
    SPACE.clip(camera, p.dist * 0.02, p.dist * 20);
    camera.updateMatrixWorld();
  }
  const glide = (a, b, p) => view(mix(a, b, K.ease(p)));

  // the 3D canvas steps aside (fades) wherever real footage shows underneath
  function frame(sc, t) {
    const drawn = 1 - K.brollVisible(sc, t);
    K.glCanvas.style.opacity = String(drawn);
    if (drawn > 0) R.render(scene, camera);
    return drawn;
  }

  // ---------- 2D annotations ----------
  const c2 = () => K.ctx;
  const inside = (x, half = 0) => K.clamp(x, CFG.edge + half, K.W - CFG.edge - half);
  function stat(value, label, alpha) {
    K.text(value, K.W / 2, CFG.statY, { font: "stat", color: "highlight", alpha });
    if (label) K.text(label, K.W / 2, CFG.statY + CFG.statLabelGap, { font: "label", alpha });
  }
  const kicker = (str, alpha) => K.pill(str, K.W / 2, CFG.kickerY, { alpha, font: "label" });
  // a label with a leader line to a 3D point; side: -1 puts the text left of it
  function tag(title, v, alpha, { side = 1, lift = 120, reach = CFG.labelReach, color = "text" } = {}) {
    if (alpha <= 0) return;
    const [x, y] = project(v), lx = inside(x + side * reach, K.measure(title, "label") / 2 - CFG.edge / 2), ly = y - lift;
    K.leader(x, y, lx - side * 20, ly + (lift >= 0 ? 30 : -30), alpha);
    K.text(title, lx, ly, { font: "label", color, alpha });
  }
  // a polyline of screen points with an arrowhead at its end
  function arrowLine(pts, alpha, { color = "highlight", width = CFG.arrow.width, head = CFG.arrow.head, dash = null, offset = 0 } = {}) {
    if (alpha <= 0 || pts.length < 2) return;
    const c = c2(), [x1, y1] = pts[pts.length - 1], [x0, y0] = pts[pts.length - 2];
    const n = Math.hypot(x1 - x0, y1 - y0) || 1, ux = (x1 - x0) / n, uy = (y1 - y0) / n;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = c.fillStyle = K.color(color); c.lineWidth = width;
    c.lineCap = "round"; c.lineJoin = "round";
    if (dash) { c.setLineDash(dash); c.lineDashOffset = offset; }
    c.beginPath(); c.moveTo(...pts[0]);
    for (const p of pts.slice(1, -1)) c.lineTo(...p);
    c.lineTo(x1 - ux * head * 0.6, y1 - uy * head * 0.6); c.stroke();
    c.setLineDash([]);
    if (head) {
      c.beginPath(); c.moveTo(x1, y1);
      c.lineTo(x1 - ux * head - uy * head * 0.6, y1 - uy * head + ux * head * 0.6);
      c.lineTo(x1 - ux * head + uy * head * 0.6, y1 - uy * head - ux * head * 0.6);
      c.closePath(); c.fill();
    }
    c.restore();
  }
  // an arc around a 3D center in the plane of u and v (counterclockwise from u toward v), projected;
  // turn +1 draws it counterclockwise, -1 clockwise, grown to share `grow` of its sweep
  function arc3d(center, u, v, radius, sweep, turn, alpha, grow = 1, start = 0) {
    const pts = [], n = 40;
    for (let i = 0; i <= n; i++) {
      const a = start + turn * sweep * grow * (i / n);
      pts.push(project(center.clone().add(u.clone().multiplyScalar(radius * Math.cos(a))).add(v.clone().multiplyScalar(radius * Math.sin(a)))));
    }
    arrowLine(pts, alpha);
    return pts;
  }

  // ---------- Earth annotations ----------
  function spinArrow(alpha, grow) {
    const S = CFG.spinArrow, pts = [], n = 40;
    for (let i = 0; i <= n; i++) {
      const a = K.lerp(S.from, S.to, grow * i / n);
      pts.push(project(V([S.radius * Math.cos(a), S.y, -S.radius * Math.sin(a)])));
    }
    arrowLine(pts, alpha);
    return pts[pts.length - 1];
  }
  // a path that travels east and bends toward the equator; hemi +1 north, -1 south
  function farPath(hemi, grow, alpha) {
    const Pa = CFG.paths, bent = [], straight = [];
    for (let i = 0; i <= Pa.steps; i++) {
      const u = i / Pa.steps, lon = Pa.lon + Pa.reach * u;
      straight.push(project(onGlobe(hemi * Pa.lat, lon, 1.004)));
      if (u <= grow) bent.push(project(onGlobe(hemi * (Pa.lat - Pa.bend * u * u), lon, 1.004)));
    }
    arrowLine(straight, alpha * 0.6, { color: "text", width: 4, head: 0, dash: Pa.dash });
    arrowLine(bent, alpha);
    return bent[bent.length - 1];
  }
  function stormArcs(alpha, grow) {
    const S = CFG.storm;
    return storms.map(s => {
      const c = onGlobe(s.lat, s.lon, S.lift), up = c.clone().normalize();
      const east = V([0, 1, 0]).cross(up).normalize(), north = up.clone().cross(east).normalize();
      const pts = facing(c) ? arc3d(c, east, north, S.radius * S.arc, S.sweep, s.turn, alpha, grow) : null;
      return { s, pts, edge: project(c.clone().add(north.multiplyScalar(s.turn * S.radius * S.arc))) };   // north of the north storm, south of the south one
    });
  }
  function hemiPills(alpha) {
    for (const s of storms) {
      const [x, y] = project(onGlobe(s.lat, s.lon));
      K.pill(s.turn > 0 ? Lb.north : Lb.south, inside(x - 300), y, { alpha, font: "label" });
    }
  }
  function equatorPill(alpha) {
    const [x, y] = project(onGlobe(0, CFG.earth.face + 70, 1));
    K.pill(Lb.equator, inside(x, 120), y, { alpha, color: "highlight" });
  }

  // ---------- toilet annotations ----------
  // the rim jets on the far inner wall, streaming down at the angle they were built with
  function jets(T, alpha) {
    if (alpha <= 0) return null;
    const J = Tt().jets, camDir = camera.position.clone().sub(toilet.localToWorld(V([0, J.y, 0]))).setY(0).normalize();
    let shown = null;
    for (let i = 0; i < J.count; i++) {
      const a0 = (i / J.count) * TAU, start = wallPoint(a0, J.y, 0.004);
      const out = start.clone().sub(toilet.localToWorld(V([0, J.y, 0]))).setY(0).normalize();
      if (out.dot(camDir) > J.facing) continue;
      const pts = [];
      for (let k = 0; k <= J.samples; k++) {
        const s = k / J.samples;
        pts.push(project(wallPoint(a0 + J.sweep * s, J.y - J.drop * s, 0.004)));
      }
      arrowLine(pts, alpha, { color: "accent", width: J.width, head: J.head, dash: J.dash, offset: -T * J.flow });
      const c = c2(); c.save(); c.globalAlpha = alpha; c.fillStyle = "#1a1a1a";
      c.beginPath(); c.arc(...pts[0], J.hole, 0, TAU); c.fill(); c.restore();
      if (!shown || pts[0][1] < shown[1]) shown = pts[0];
    }
    return shown;
  }
  function spinWater(T) { turnDisc(bowlWater, Tt().water.rate * T); }

  // ---------- lab annotations ----------
  function floatArc(name, level, turn, alpha, grow) {
    if (alpha <= 0) return null;
    const A = La().arc;
    return arc3d(waterCenter(name, level).add(V([0, 0.01, 0])), V([1, 0, 0]), V([0, 0, -1]), A.radius, A.sweep, turn, alpha, grow);
  }
  // the place and year just north of (above) a tank seen from above
  function sitePill(name, alpha, gap = 50) {
    const S = D.sites[name], [x, y] = project(siteAt(name, [0, La().stand + depth(), -tankR()]));
    K.pill(`${S.place}, ${S.year}`, inside(x, 200), y - gap, { alpha, font: "label" });
  }
  // the word for a float's turn, on the water just south of the float
  function turnWord(name, level, word, alpha) {
    const A = La().arc, [x, y] = project(waterCenter(name, level).add(V([0, 0, A.side[name] * A.label])));
    K.text(word, inside(x, 170), y, { font: "label", color: "highlight", alpha });
  }
  // a measuring bar across a tank's diameter with its figure above
  function diameter(alpha) {
    if (alpha <= 0) return;
    const r = tankR(), y = La().stand + depth() + 0.03, a = project(siteAt("north", [-r, y, 0.02])), b = project(siteAt("north", [r, y, 0.02]));
    const c = c2();
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = 6;
    c.beginPath(); c.moveTo(...a); c.lineTo(...b); c.stroke();
    for (const p of [a, b]) { c.beginPath(); c.moveTo(p[0], p[1] - 18); c.lineTo(p[0], p[1] + 18); c.stroke(); }
    c.restore();
    const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
    K.text(`${D.tankM} m`, mx, my - 70, { font: "title", color: "highlight", alpha });
    K.pill(`${D.depthCm} cm ${Lb.deep}`, mx, my + 80, { alpha });
  }
  const counter = (value, unit, alpha) => K.pill(`${value} ${unit}`, K.W / 2, CFG.kickerY, { alpha, font: "title" });
  const followPill = alpha => K.pill(Lb.follow, K.W / 2, K.H * CFG.pillY, { font: "label", alpha });

  // the jets, their name on the bowl below them, and the maker's angle low on the screen
  function jetLabels(T, alpha, maker, named = true) {
    const J = Tt().jets, first = jets(T, alpha);
    if (first && named) {
      const [x, y] = project(wallPoint(Math.PI / 2, J.y - J.labelDrop));   // on the far wall, among the jets
      K.pill(Lb.jets, x, y, { font: "label", color: "accent", alpha });
    }
    K.text(Lb.maker, K.W / 2, K.H * J.makerY, { font: "title", color: "highlight", alpha: maker });
  }
  // the equator between the two tanks seen from above
  function equatorLine(alpha) {
    if (alpha <= 0) return;
    const [, y] = project(V([0, La().stand, 0])), c = c2();
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = 4; c.setLineDash([22, 16]);
    c.beginPath(); c.moveTo(0, y); c.lineTo(K.W, y); c.stroke(); c.restore();
    K.pill(Lb.equator, K.W - CFG.edge - 40, y, { alpha, color: "highlight" });
  }

  // ---------- scenes ----------
  window.SCENES = {
    // Crossing the equator never flips your toilet's swirl. But Earth's spin can turn 1 drain, if you
    // wait 24 hours before you pull the plug.
    hook(t, sc, T) {
      const tb = at(sc, "But", 3.6), td = at(sc, "drain,", 5.0), t24 = at(sc, "24", 6.4), tpl = at(sc, "pull", 7.6);
      if (t < td - CFG.cut) {
        show("earth"); turnEarth(CFG.earth.hookSpin * (t - tb), T); setStorms(T, 0);
        view(P.earthWide);
        const drawn = frame(sc, t), tip = spinArrow(drawn * K.seg(t, tb, tb + 0.3), K.easeOut(K.seg(t, tb, tb + 0.9)));
        K.text(Lb.spin, inside(tip[0], 150), tip[1] - 60, { font: "label", color: "highlight", alpha: drawn * K.seg(t, tb + 0.3, tb + 0.6) });
        return;
      }
      show("lab");
      const L = La(), turn = Math.max(0, t - td) * L.float.spin;
      setTank("north", { angle: turn, swirl: K.seg(t, td, td + 1), person: false });
      setTank("south", { visible: false });
      glide(P.tankPeek, P.tankPeekIn, K.seg(t, td, sc.duration));
      frame(sc, t);
      floatArc("north", L.water.full, D.sites.north.turn, K.seg(t, td, td + 0.3), K.easeOut(K.seg(t, td, td + 1)));
      const run = K.seg(t, t24 - 0.2, t24 - 0.2 + L.clock.count);
      counter(Math.round(D.restHours * run), Lb.hours, K.seg(t, t24 - 0.3, t24) * (1 - K.seg(t, tpl - 0.4, tpl - 0.2)));
      kicker(Lb.plug, K.seg(t, tpl - 0.2, tpl + 0.1));
    },

    // Earth's spin does curve anything that travels far, so hurricanes turn opposite ways, north and south.
    spin(t, sc, T) {
      const tc = at(sc, "curve", 0.9), th = at(sc, "hurricanes", 2.9), to = at(sc, "opposite", 3.9), tn = at(sc, "north", 5.0);
      show("earth"); turnEarth(CFG.earth.spin * (t - sc.duration / 2), T);
      setStorms(T, K.easeBack(K.seg(t, th - 0.1, th - 0.1 + CFG.storm.pop)));
      glide(P.earthWide, P.earthNear, K.seg(t, 0, tc + 0.4));
      frame(sc, t);
      const Pa = CFG.paths, grow = K.easeOut(K.seg(t, tc - 0.1, tc - 0.1 + Pa.grow)), a = K.seg(t, tc - 0.2, tc) * (1 - K.seg(t, th - 0.3, th));
      const nEnd = farPath(1, grow, a), sEnd = farPath(-1, grow, a), la = a * K.seg(grow, 0.8, 1), shift = Pa.label;
      K.text(Lb.right, inside(nEnd[0] - shift[0], 150), nEnd[1] + shift[1], { font: "label", color: "highlight", alpha: la });
      K.text(Lb.left, inside(sEnd[0] - shift[0], 150), sEnd[1] - shift[1], { font: "label", color: "highlight", alpha: la });
      equatorPill(K.seg(t, tc - 0.2, tc + 0.2));
      const S = CFG.storm;
      for (const { s, pts, edge } of stormArcs(K.seg(t, to - 0.2, to + 0.1), K.easeOut(K.seg(t, to - 0.2, to + 0.6)))) {
        if (pts) K.text(s.turn > 0 ? Lb.ccw : Lb.cw, inside(edge[0], 170), edge[1] - s.turn * S.labelGap,
          { font: "label", color: "highlight", alpha: K.seg(t, to, to + 0.3) });
      }
      hemiPills(K.seg(t, tn - 0.2, tn + 0.1));
    },

    // In your toilet, that pull is 10 million times weaker than gravity. Rim jets, angled by the maker, decide.
    bowl(t, sc, T) {
      const t10 = at(sc, "10", 1.4), tr = at(sc, "Rim", 4.2), ta = at(sc, "angled", 5.0);
      show("toilet"); spinWater(T);
      glide(P.toiletSide, P.toiletInto, K.seg(t, tr - 0.5, tr + 0.5));
      frame(sc, t);
      stat(`${fmt(D.weakerThanGravity)}×`, Lb.weaker, K.seg(t, t10 - 0.2, t10 + 0.2) * (1 - K.seg(t, tr - 0.5, tr - 0.2)));
      jetLabels(T, K.seg(t, tr - 0.1, tr + 0.3), K.seg(t, ta - 0.2, ta + 0.2));
    },

    // In 1962, an MIT professor let water rest in a covered tank for 24 hours, then pulled the plug.
    tank(t, sc, T) {
      const t62 = at(sc, "1962,", 0.3), tp = at(sc, "professor", 1.4), tw = at(sc, "water", 1.9),
            tco = at(sc, "covered", 2.9), t24 = at(sc, "24", 4.0), tpl = at(sc, "pulled", 5.6);
      show("lab");
      const L = La(), cover = K.seg(t, tco - 0.2, tco + 0.4) * (1 - K.seg(t, tpl - 0.1, tpl + L.cover.fade));
      const out = K.seg(t, tpl, tpl + L.stopper.time), level = L.water.full - L.water.drain * Math.max(0, t - tpl);
      setTank("north", { level, cover, stopper: out });
      setTank("south", { visible: false });
      glide(P.tankWide, P.tankNear, K.seg(t, 0, sc.duration));
      frame(sc, t);
      const N = D.sites.north;
      kicker(`${N.place}, ${N.year}`, K.seg(t, t62 - 0.2, t62 + 0.2) * (1 - K.seg(t, t24 - 0.5, t24 - 0.2)));
      tag(Lb.professor, tanks.north.person.localToWorld(V([0, 0.95, 0])), K.seg(t, tp - 0.2, tp + 0.2) * (1 - K.seg(t, tco - 0.3, tco)),
        { side: -1, lift: 140, reach: 60 });
      diameter(K.seg(t, tw - 0.1, tw + 0.3) * (1 - K.seg(t, tco - 0.3, tco)));
      tag(Lb.cover, siteAt("north", [0.35, L.stand + depth() + L.cover.lift, 0.3]), K.seg(t, tco, tco + 0.3) * (1 - K.seg(t, tpl - 0.3, tpl)),
        { side: 1, lift: 200, reach: 60 });
      const run = K.seg(t, t24 - 0.2, t24 - 0.2 + L.clock.count);
      counter(Math.round(D.restHours * run), Lb.hours, K.seg(t, t24 - 0.3, t24) * (1 - K.seg(t, tpl - 0.3, tpl)));
      tag(Lb.plug, tanks.north.group.localToWorld(tanks.north.stopperAt.clone()), K.seg(t, tpl, tpl + 0.3),
        { side: 1, lift: 360, reach: 40, color: "highlight" });
    },

    // For 12 minutes, nothing. Then it turned counterclockwise. In Sydney, the same test: clockwise.
    turn(t, sc, T) {
      const t12 = at(sc, "12", 0.3), tn = at(sc, "nothing.", 1.2), tt = at(sc, "turned", 2.0),
            tcc = at(sc, "counterclockwise.", 2.5), tsy = at(sc, "Sydney,", 3.9), tcl = at(sc, "clockwise.", 5.4);
      show("lab");
      const L = La(), Fl = L.float, level = L.water.drained;
      const spun = (from, s) => Math.max(0, s - from) * Fl.spin * K.seg(s, from, from + Fl.ramp);
      const north = D.sites.north, south = D.sites.south, ts = tsy + 0.3;
      setTank("north", { level, angle: north.turn * spun(tt, t), swirl: K.seg(t, tt, tt + 1), stopper: 1, person: false });
      setTank("south", { level, angle: south.turn * spun(ts, t), swirl: K.seg(t, ts, ts + 1), visible: t > tsy - 0.4 });
      glide(P.tankTop, P.bothTop, K.seg(t, tsy - 0.3, tsy + 0.6));
      frame(sc, t);
      const run = K.easeOut(K.seg(t, t12 - 0.3, tn + 0.2));
      counter(Math.round(D.stillMinutes * run), Lb.minutes, K.seg(t, t12 - 0.4, t12 - 0.1) * (1 - K.seg(t, tt + 0.2, tt + 0.5)));
      floatArc("north", level, north.turn, K.seg(t, tt, tt + 0.3), K.easeOut(K.seg(t, tt, tt + 1)));
      turnWord("north", level, Lb.ccw, K.seg(t, tcc - 0.1, tcc + 0.2));
      floatArc("south", level, south.turn, K.seg(t, ts, ts + 0.3), K.easeOut(K.seg(t, ts, ts + 1)));
      turnWord("south", level, Lb.cw, K.seg(t, tcl - 0.1, tcl + 0.2));
      sitePill("north", K.seg(t, tsy - 0.2, tsy + 0.2));
      sitePill("south", K.seg(t, tsy, tsy + 0.3));
      equatorLine(K.seg(t, tsy, tsy + 0.3));
    },

    // Earth spins the storms, and your toilet spins the way it was built. Follow for more.
    follow(t, sc, T) {
      const ty = at(sc, "toilet", 2.0), tb = at(sc, "built.", 3.0), tf = at(sc, "Follow", 3.6);
      if (t < ty - CFG.cut) {
        show("earth"); turnEarth(CFG.earth.spin * t, T); setStorms(T, 1);
        view(P.earthNear);
        frame(sc, t);
        stormArcs(1, 1);
        return;
      }
      show("toilet"); spinWater(T);
      glide(P.toiletInto, P.toiletEnd, K.seg(t, ty, sc.duration));
      frame(sc, t);
      jetLabels(T, K.seg(t, ty, ty + 0.3), K.seg(t, tb - 0.4, tb) * (1 - K.seg(t, tf - 0.3, tf)), false);
      followPill(K.seg(t, tf - 0.1, tf + 0.2));
    },
  };
})();
