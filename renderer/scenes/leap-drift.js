// 3D overlay for "what if we deleted leap day": the calendar as a ring of twelve month tiles lying
// inside a fixed ring of the seasons (Northern Hemisphere). A year of seasons is a disc in the middle;
// the 5 h 49 min a 365-day calendar leaves over is a wedge of it, four wedges make February 29. Delete
// leap day and the month ring slips against the seasons, 0.2422 days a year, until July sits in
// winter. Then the real case: October 1582 on a calendar page, where the ten days between the 4th and
// the 15th drop out and the rest of the month slides back. Numbers, names and labels come from
// topic.json data; layout, camera and look live in CFG. Plain lights, no shadow maps.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.05,
    background: { top: "#081018", bottom: "#18222e", size: [4, 512] },
    light: { key: [0.4, 1.0, 0.6], keyPower: 2.2, fill: [-0.6, 0.4, 0.8], fillPower: 0.6, sky: 0xe8f0ff, ground: 0x30302a, hemi: 0.9 },
    ring: {
      months: { radius: 3.15, tile: [1.45, 0.22, 0.95], px: [256, 168], face: "#f4f1ea", text: "#1b2430", hot: "#ffd84d" },
      seasons: { inner: 3.95, outer: 4.75, segments: 32, colors: ["#6fb6ff", "#7fd38a", "#ffcf4a", "#ff8a3d"], lift: 0.02 },
      seasonLabel: 4.35,                            // radius where the season names sit (on their arcs)
      julyLift: 0.18,                               // the highlighted tile rises this much
    },
    day: { radius: 1.6, height: 0.3, y: 0.15, color: 0x3a4b63, wedge: 0xffd84d, gap: 0.06, spread: 0.7 },
    page: { size: [6.2, 5.2], px: [1240, 1040], y: 0.02, paper: "#f4f1ea", ink: "#1b2430", mute: "#9aa3ad", bad: "#e2553c",
            hot: "#ffd84d", head: 170, grid: [60, 230, 1120, 760], fall: 0.9, slide: 0.9 },
    // camera poses: aim point, direction to the eye, distance
    pose: {
      ring: { at: [0, 0, 0.2], dir: [0, 1.25, 1], dist: 34 },
      day: { at: [0, 0, 0], dir: [0, 1.6, 1], dist: 15 },
      page: { at: [0, 0, 0.1], dir: [0, 2.4, 1], dist: 20 },
      end: { at: [0, 0, 0.2], dir: [0.35, 1.1, 1], dist: 35 },
    },
    centerY: 880,                                   // the aim point sits this far down the frame (px)
    settle: 0.9, pop: 0.3, labelGap: 64,
    stat: { y: 250, kickerGap: 100 }, pillY: 0.12, lowY: 1340,
  };
  let K, D, R, scene, camera, monthRing, monthTiles = [], seasonRing, dayDisc, wedges = [], pageMesh, pageTex, pageCtx;
  const { V } = SPACE;
  const TAU = Math.PI * 2;

  // ---------- builders ----------
  function gradient() {
    const B = CFG.background, cv = document.createElement("canvas");
    [cv.width, cv.height] = B.size;
    const c = cv.getContext("2d"), g = c.createLinearGradient(0, 0, 0, cv.height);
    g.addColorStop(0, B.top); g.addColorStop(1, B.bottom);
    c.fillStyle = g; c.fillRect(0, 0, cv.width, cv.height);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  const font = (weight, px) => `${weight} ${px}px ${K.font("label").split(" ").slice(2).join(" ")}`;

  // angle (radians, about +y) of a point on the rings at a share of the year from 1 January's middle;
  // January sits at the front (toward the camera), the year runs clockwise seen from above
  const angleOf = share => share * TAU;
  const onRing = (radius, a, y = 0) => V([radius * Math.sin(a), y, radius * Math.cos(a)]);

  function monthTile(name) {
    const M = CFG.ring.months, [w, h] = M.px, cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    const c = cv.getContext("2d");
    c.fillStyle = M.face; c.fillRect(0, 0, w, h);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    const side = new THREE.MeshStandardMaterial({ color: 0xd8d2c4, roughness: 0.7 });
    const top = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.7, emissive: 0x000000 });
    return new THREE.Mesh(new THREE.BoxGeometry(...M.tile), [side, side, top, side, side, side]);
  }

  function seasonArcs() {
    const S = CFG.ring.seasons, g = new THREE.Group();
    S.colors.forEach((col, i) => {
      // season i is centred on month 3i (Winter on January), a quarter of the year wide
      const mid = angleOf((3 * i) / 12), geo = new THREE.RingGeometry(S.inner, S.outer, S.segments, 1, 0, TAU / 4 - 0.02);
      const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: col, roughness: 0.6, side: THREE.DoubleSide }));
      m.rotation.x = -Math.PI / 2;
      m.rotation.z = mid - TAU / 8 + 0.01 - Math.PI / 2;   // ring angle 0 is +x; ours is +z, clockwise from above
      m.position.y = S.lift;
      g.add(m);
    });
    return g;
  }

  // the day disc and its leftover wedges (each a quarter-day's share of a full turn)
  function dayParts() {
    const Dy = CFG.day, disc = new THREE.Mesh(new THREE.CylinderGeometry(Dy.radius, Dy.radius, Dy.height, 64),
      new THREE.MeshStandardMaterial({ color: Dy.color, roughness: 0.6, transparent: true }));
    disc.position.y = Dy.y;
    const share = D.yearDays - Math.floor(D.yearDays);
    const parts = [0, 1, 2, 3].map(i => {
      const w = new THREE.Mesh(new THREE.CylinderGeometry(Dy.radius, Dy.radius, Dy.height * 1.05, 32, 1, false, i * share * TAU, share * TAU),
        new THREE.MeshStandardMaterial({ color: Dy.wedge, roughness: 0.5, emissive: 0x332200, transparent: true }));
      w.position.y = Dy.y; w.userData.mid = (i + 0.5) * share * TAU;
      return w;
    });
    return { disc, parts };
  }

  function page() {
    const P = CFG.page, cv = document.createElement("canvas");
    [cv.width, cv.height] = P.px;
    pageCtx = cv.getContext("2d");
    pageTex = new THREE.CanvasTexture(cv); pageTex.colorSpace = THREE.SRGBColorSpace;
    const m = new THREE.Mesh(new THREE.BoxGeometry(P.size[0], 0.08, P.size[1]),
      [0, 1, 2, 3, 4, 5].map(i => new THREE.MeshStandardMaterial(i === 2 ? { map: pageTex, roughness: 0.8, transparent: true } : { color: 0xdcd6c8, transparent: true })));
    m.position.y = P.y;
    return m;
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.1, far: 200 }));
    scene.background = gradient();
    const Lt = CFG.light;
    scene.add(new THREE.HemisphereLight(Lt.sky, Lt.ground, Lt.hemi));
    const key = new THREE.DirectionalLight(0xffffff, Lt.keyPower); key.position.set(...Lt.key); scene.add(key);
    const fill = new THREE.DirectionalLight(0xcfe0ff, Lt.fillPower); fill.position.set(...Lt.fill); scene.add(fill);
    seasonRing = seasonArcs(); scene.add(seasonRing);
    monthRing = new THREE.Group(); scene.add(monthRing);
    D.months.forEach((name, i) => {
      const tile = monthTile(name), a = angleOf(i / 12), M = CFG.ring.months;
      tile.position.copy(onRing(M.radius, a, M.tile[1] / 2));
      tile.rotation.y = a;
      monthRing.add(tile); monthTiles.push(tile);
    });
    const dp = dayParts(); dayDisc = dp.disc; wedges = dp.parts;
    scene.add(dayDisc, ...wedges);
    pageMesh = page(); scene.add(pageMesh);
  };

  // ---------- state ----------
  const JULY = 6;
  // drift in days of the calendar against the seasons after `years` without leap days
  const drift = years => years * (D.yearDays - 365);
  // place everything: years of drift, how visible the rings, the day disc, its wedges and the page are
  function set({ years = 0, rings = 1, disc = 0, wedge = 0, gather = 0, page = 0, hot = 1 }) {
    monthRing.rotation.y = -angleOf(drift(years) / D.yearDays);   // the months slide back against the seasons
    for (const g of [monthRing, seasonRing]) { g.visible = rings > 0.01; g.scale.setScalar(0.6 + 0.4 * rings); }
    monthTiles.forEach((tile, i) => {
      const lift = i === JULY ? CFG.ring.julyLift * hot : 0;
      tile.position.y = CFG.ring.months.tile[1] / 2 + lift;
      tile.material[2].emissive.setRGB(0.35, 0.25, 0.02).multiplyScalar(i === JULY ? hot : 0);
    });
    dayDisc.visible = disc > 0.01; dayDisc.material.opacity = disc; dayDisc.scale.setScalar(Math.max(0.01, disc));
    const Dy = CFG.day;
    wedges.forEach((w, i) => {
      const a = K.seg(wedge, i * 0.25, i * 0.25 + 0.25);         // the wedges arrive one after another
      w.visible = a > 0.01; w.material.opacity = a;
      const out = (1 - gather) * Dy.spread + Dy.gap * (1 - gather), m = w.userData.mid;
      w.position.set(Math.sin(m) * out, Dy.y + 0.02, Math.cos(m) * out);
      w.scale.setScalar(Math.max(0.01, a * Math.max(disc, gather)));
    });
    pageMesh.visible = page > 0.01;
    pageMesh.material.forEach(m => { m.opacity = page; });
  }

  // the October 1582 page: days 5 to 14 fade out (gone 0..1), then 15 onward move back ten cells (slide 0..1)
  function drawPage(gone, slide, hot) {
    const P = CFG.page, c = pageCtx, [w, h] = P.px, J = D.jump, [gx, gy, gw, gh] = P.grid;
    c.clearRect(0, 0, w, h);
    c.fillStyle = P.paper; c.fillRect(0, 0, w, h);
    c.fillStyle = P.ink; c.font = font(800, 96); c.textAlign = "center"; c.textBaseline = "middle";
    c.fillText(J.month, w / 2, P.head / 2 + 20);
    const cw = gw / 7, rh = gh / 6;
    c.font = font(700, 40); c.fillStyle = P.mute;
    D.weekdays.forEach((d, i) => c.fillText(d, gx + cw * (i + 0.5), gy - 36));
    const cell = k => [gx + cw * ((k % 7) + 0.5), gy + rh * (Math.floor(k / 7) + 0.5)];
    // a day at its cell k with opacity alpha; the days after the gap fade from their old cells into
    // their new ones ten cells back, rather than sliding across the rows
    const placed = [];
    for (let d = 1; d <= 31; d++) {
      const lost = d > J.from && d < J.to, k0 = D.octoberStart + d - 1;
      if (d >= J.to) placed.push([d, k0, 1 - slide], [d, k0 - (J.to - J.from - 1), slide]);
      else placed.push([d, k0, lost ? 1 - gone : 1]);
    }
    for (const [d, k, alpha] of placed) {
      const lost = d > J.from && d < J.to, [x, y] = cell(k);
      if (alpha <= 0) continue;
      const key = d === J.from || d === J.to;
      c.globalAlpha = alpha;
      if (key && hot > 0) { c.fillStyle = P.hot; c.globalAlpha = alpha * hot; c.beginPath(); c.arc(x, y, rh * 0.42, 0, TAU); c.fill(); c.globalAlpha = alpha; }
      c.fillStyle = lost && gone > 0 ? P.bad : P.ink; c.font = font(800, 64); c.fillText(String(d), x, y + 2);
      if (lost && gone > 0) {
        c.strokeStyle = P.bad; c.lineWidth = 8; c.globalAlpha = Math.min(1, gone * 3) * alpha;
        c.beginPath(); c.moveTo(x - cw * 0.3, y + rh * 0.3); c.lineTo(x + cw * 0.3, y - rh * 0.3); c.stroke();
      }
      c.globalAlpha = 1;
    }
    pageTex.needsUpdate = true;
  }

  // ---------- camera ----------
  const poseOf = p => ({ eye: V(p.at).add(V(p.dir).normalize().multiplyScalar(p.dist)), target: V(p.at), up: V([0, 1, 0]), fov: CFG.fov });
  function aim(a, b = a, p = 0) {
    SPACE.aimCamera(camera, SPACE.blendPose(poseOf(a), poseOf(b), p));
    camera.setViewOffset(K.W, K.H, 0, K.H / 2 - CFG.centerY, K.W, K.H);
    camera.updateMatrixWorld();
  }
  const glide = (from, to, t, span = CFG.settle) => aim(from, to, K.ease(K.seg(t, 0, span)));
  const frame = () => R.render(scene, camera);

  // ---------- 2D marks ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const popIn = (t, tw) => K.seg(t, tw - 0.1, tw - 0.1 + CFG.pop);
  const Lb = () => D.labels;
  const toScreen = v => SPACE.project(K, camera, v);
  function stat(value, kicker, alpha) {
    const S = CFG.stat;
    K.text(value, K.W / 2, S.y, { font: "stat", color: "highlight", alpha });
    if (kicker) K.text(kicker, K.W / 2, S.y + S.kickerGap, { font: "kicker", alpha });
  }
  function seasonNames(alpha) {
    if (alpha <= 0) return;
    D.seasons.forEach((name, i) => {
      const [x, y] = toScreen(onRing(CFG.ring.seasonLabel, angleOf((3 * i) / 12)));
      K.text(name, x, y, { font: "small", color: "text", alpha });
    });
  }
  // month names drawn flat on screen over their tiles, so the far side of the ring stays readable
  function monthNames(alpha) {
    if (alpha <= 0) return;
    monthTiles.forEach((tile, i) => {
      const p = tile.getWorldPosition(V([0, 0, 0])); p.y += CFG.ring.months.tile[1] / 2;
      const [x, y] = toScreen(p);
      K.text(D.months[i], x, y, { font: "small", color: CFG.ring.months.text, alpha, shadow: 0 });
    });
  }
  const yearsPill = (years, alpha, y = CFG.stat.y) => K.pill(`${Math.round(years)} ${Lb().years}`, K.W / 2, y, { font: "label", alpha, color: "highlight" });

  // ---------- scenes ----------
  const P = CFG.pose, flip = () => D.flipYears;
  window.SCENES = {
    // Without leap day, your calendar would lose almost 1 day every 4 years. How long until July lands in winter?
    hook(t, sc) {
      const t1 = at(sc, "1", sc.duration * 0.35), tj = at(sc, "July", sc.duration * 0.75);
      aim(P.ring);
      const years = K.lerp(0, flip() * 0.3, K.ease(K.seg(t, 0.3, sc.duration)));
      set({ years, hot: popIn(t, tj) });
      frame();
      seasonNames(1); monthNames(1);
      K.pill(Lb().noLeap, K.W / 2, CFG.stat.y, { font: "label", alpha: popIn(t, 0.2) });
      K.pill(Lb().perFour, K.W / 2, CFG.stat.y + 90, { font: "label", color: "highlight", alpha: popIn(t, t1) });
    },

    // A year of seasons is 365 days and almost 6 hours.
    year(t, sc) {
      const t6 = at(sc, "6", sc.duration * 0.7);
      glide(P.ring, P.day, t);
      set({ years: flip() * 0.3 * (1 - K.ease(K.seg(t, 0, CFG.settle))), rings: 1 - K.seg(t, 0, CFG.settle), disc: K.seg(t, 0.4, 0.9),
            wedge: 0.25 * K.seg(t, t6 - 0.1, t6 + 0.3), hot: 0 });
      frame();
      monthNames(1 - K.seg(t, 0, CFG.settle * 0.5));
      stat(String(Math.floor(D.yearDays)), Lb().yearUnit, popIn(t, at(sc, "365", 0.5)));
      const [dx, dy] = toScreen(V([0, CFG.day.y, -CFG.day.radius]));
      K.pill(Lb().day, dx, dy - CFG.labelGap, { font: "label", alpha: K.seg(t, 0.6, 0.9) });
      K.pill(D.extraHours, K.W / 2, CFG.lowY, { font: "label", color: "highlight", alpha: popIn(t, t6) });
    },

    // Every 4 years, those hours make a day: February 29.
    leap(t, sc) {
      const t4 = at(sc, "4", 0.3), tf = at(sc, "February", sc.duration * 0.7);
      aim(P.day);
      set({ rings: 0, disc: 1 - K.seg(t, tf - 0.4, tf), wedge: K.lerp(0.25, 1, K.seg(t, t4 - 0.1, t4 + 0.9)), gather: K.ease(K.seg(t, tf - 0.5, tf + 0.2)), hot: 0 });
      frame();
      K.pill(D.extraHours, K.W / 2, CFG.lowY, { font: "label", color: "highlight", alpha: 1 - K.seg(t, tf - 0.3, tf) });
      stat(Lb().leap, null, popIn(t, tf));
    },

    // Delete it, and the calendar slips 24 days a century against the seasons.
    delete(t, sc) {
      const td = at(sc, "Delete", 0.1), t24 = at(sc, "24", sc.duration * 0.55);
      glide(P.day, P.ring, t);
      const gone = K.seg(t, td, td + 0.5);
      const years = 100 * K.ease(K.seg(t, t24 - 0.6, sc.duration));
      set({ years, rings: K.seg(t, 0.2, CFG.settle), disc: 0, wedge: 1 - gone, gather: 1, hot: 0.5 });
      frame();
      seasonNames(K.seg(t, 0.4, CFG.settle)); monthNames(K.seg(t, 0.4, CFG.settle));
      stat(Lb().leap, null, 1 - gone);
      stat(String(D.driftPerCentury), Lb().perCentury, popIn(t, t24));
      yearsPill(years, K.seg(t, t24 - 0.6, t24 - 0.3), CFG.lowY);
    },

    // After about 750 years, July sits in the middle of winter, up north.
    flip(t, sc) {
      const tw = at(sc, "winter,", sc.duration * 0.65), tn = at(sc, "north.", sc.duration * 0.9);
      aim(P.ring);
      const years = K.lerp(100, flip(), K.ease(K.seg(t, 0, tw)));
      set({ years, hot: 1 });
      frame();
      seasonNames(1); monthNames(1);
      yearsPill(years, 1);
      K.pill(Lb().north, K.W / 2, CFG.stat.y + CFG.stat.kickerGap, { font: "label", alpha: popIn(t, tn) });
    },

    // It has happened. The old calendar ran just 11 minutes a year too long,
    julian(t, sc) {
      const t11 = at(sc, "11", sc.duration * 0.6);
      glide(P.ring, P.page, t, CFG.settle * 1.3);
      set({ years: flip() * (1 - K.ease(K.seg(t, 0, CFG.settle))), rings: 1 - K.seg(t, 0.2, CFG.settle), page: K.seg(t, CFG.settle * 0.6, CFG.settle * 1.3), hot: 0 });
      drawPage(0, 0, 0);
      frame();
      monthNames(1 - K.seg(t, 0, CFG.settle * 0.5));
      stat(D.julianError, Lb().julian, popIn(t, t11));
    },

    // so by 1582 it was 10 days off. October 4 was followed by October 15.
    jump(t, sc) {
      const t10 = at(sc, "10", sc.duration * 0.25), t4 = at(sc, "4", sc.duration * 0.55), t15 = at(sc, "15.", sc.duration * 0.85);
      aim(P.page);
      set({ rings: 0, page: 1, hot: 0 });
      const Pg = CFG.page;
      drawPage(K.seg(t, t10, t10 + Pg.fall), K.ease(K.seg(t, t15 - 0.4, t15 - 0.4 + Pg.slide)), popIn(t, t4));
      frame();
      stat(String(D.julianOff), Lb().off, popIn(t, t10) * (1 - K.seg(t, t4 - 0.3, t4)));
    },

    // Leap day is the patch that keeps July in summer. Follow for more.
    follow(t, sc) {
      const tp = at(sc, "patch", 0.5), tf = at(sc, "Follow", sc.duration * 0.6);
      glide(P.page, P.end, t, CFG.settle * 1.2);
      set({ years: 0, rings: K.seg(t, 0.3, CFG.settle), page: 1 - K.seg(t, 0, 0.5), wedge: popIn(t, tp), gather: 1, disc: 0, hot: 1 });
      frame();
      seasonNames(K.seg(t, 0.5, CFG.settle)); monthNames(K.seg(t, 0.5, CFG.settle));
      stat(Lb().leap, null, popIn(t, tp) * (1 - K.seg(t, tf - 0.3, tf)));
      K.pill("Follow for more", K.W / 2, K.H * CFG.pillY, { font: "label", alpha: popIn(t, tf) });
    },
  };
})();
