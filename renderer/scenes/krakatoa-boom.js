// 3D overlay for "the sound that went around the world": the 1883 Krakatoa blast on a NASA-mapped
// globe at true scale. One wave front leaves the volcano, amber while people could still hear it (out
// to Rodrigues Island), blue once it is only a pressure wave. It closes on the far side of the planet,
// rolls back and laps the globe while a Glasgow barometer counts its passes: the front crosses Glasgow
// at the hours the barograph there recorded. The last shot ends on the hook's pose with the wave
// closing on the volcano again, so the video loops. Places, hours and labels come from topic.json
// data; camera poses, look and timing live in CFG.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.15,
    earth: { segments: 160, atmosphere: 1.022 },
    look: { nightGain: 1.0, oceanShine: 0.55, rim: 0.85, cloudOpacity: 0, haze: [0.003, 0.008, 0.02] },
    stars: { count: 1400, seed: 83, radius: 40, size: 0.05, brightness: 0.5 },
    sun: [-0.45, 0.4, 0.8],                       // camera space (right, up, toward the camera): facing side lit
    wave: {
      lift: 1.003,                                // the wave's shell sits just above the ground
      sound: [1.0, 0.7, 0.25], pressure: [0.72, 0.93, 1.0],
      ringPx: 6, glowPx: 34,                      // the front's line and halo, in screen pixels
      wake: 0.14, wakeAlpha: 0.28,                // soft band behind the front (radians of arc)
      keep: 0.8,                                  // strength kept per lap round the planet
      appear: 0.03,                               // radians the front travels while it fades in from a point
      recolor: 0.6,                               // seconds amber takes to turn blue
    },
    // camera poses: looking down on (lat, lon) from `distance` Earth radii, the globe lifted `lift`
    // pixels above the frame's centre to keep it clear of the captions; `exposure` (default above)
    // brightens a close look at the dark rainforest round the volcano
    pose: {
      hook: { lat: -13, lon: 84, distance: 4.6, lift: 220 },
      wide: { lat: -3, lon: 76, distance: 6.2, lift: 180 },
      island: { lat: -5.5, lon: 105.5, distance: 2.4, lift: 220, exposure: 2.0 },
      heard: { lat: -13, lon: 84, distance: 4.4, lift: 210 },
      wave: { lat: 5, lon: 20, distance: 6.2, lift: 160 },
      antipode: { lat: 6, lon: -74.6, distance: 5.2, lift: 170 },
      laps: { lat: 28, lon: 52, distance: 6.4, lift: 0 },
    },
    // where the front is (radians of travel from the volcano) at the ends of the shots that move it
    reach: { hook: 1.4, island: 0.05, heardOver: 1.06, wave: 2.25, antipodeOver: 0.55 },
    lapAfterHours: 3,                             // hours the clock runs on after Glasgow's last pass
    settle: 1.0,                                  // seconds a shot glides from the last pose to its own
    dive: 1.3,                                    // seconds the camera takes to dive in on the volcano
    pull: 1.2,                                    // seconds a pull back out to the globe takes
    pop: 0.35,                                    // seconds a label takes to appear
    facing: 0.2,                                  // labels hide when their place turns further away than this
    flash: { radius: 170, time: 1.1, core: [255, 250, 235] },
    pin: { dot: 10, ring: 26, pulse: 3 },
    labelGap: 52,
    arc: { steps: 48, dash: [18, 12], width: 5, labelLift: 58, labelFrom: 0.25 },   // label once a quarter is drawn
    stat: { y: 250, kickerGap: 100 },
    hit: { near: 0.05, ring: 70 },                // a place glows while the front is this close (radians)
    panel: { x: 90, y: 120, width: 900, height: 330, pad: 34, radius: 24, titleY: 46, traceTop: 110,
             traceHeight: 110, spikeHours: 2.2, tickHours: 24, marginHours: 7, tickGap: 32, axisGap: 72, line: 5, fade: 0.4 },
  };
  let K, D, R, scene, camera, earthMat, waveMat, syncAir, knots;
  const { V } = SPACE;
  const sunDir = V(CFG.sun).normalize();
  const TAU = Math.PI * 2;

  // the wave's shell: a bright line on the front, a halo round it and a soft wake on the side it came
  // from; `front` is the front's angle from the volcano, `outward` whether it is moving away from it
  function waveMaterial(center) {
    return new THREE.ShaderMaterial({
      uniforms: {
        center: { value: center }, color: { value: V(CFG.wave.sound) }, front: { value: 0 }, outward: { value: 1 },
        ringWidth: { value: 0.01 }, glowWidth: { value: 0.03 }, wakeWidth: { value: CFG.wave.wake },
        wake: { value: CFG.wave.wakeAlpha }, strength: { value: 0 },
      },
      transparent: true, depthWrite: false,
      vertexShader: `
        varying vec3 vP;
        void main() { vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `
        uniform vec3 center, color; uniform float front, outward, ringWidth, glowWidth, wakeWidth, wake, strength;
        varying vec3 vP;
        void main() {
          float a = acos(clamp(dot(normalize(vP), center), -1.0, 1.0));
          float d = a - front, edge = abs(d);
          float line = 1.0 - smoothstep(ringWidth * 0.5, ringWidth * 0.5 + 0.002, edge);
          float halo = (1.0 - smoothstep(0.0, glowWidth, edge)) * 0.5;
          float behind = outward > 0.5 ? -d : d;
          float trail = behind > 0.0 ? (1.0 - smoothstep(0.0, wakeWidth, behind)) * wake : 0.0;
          gl_FragColor = vec4(color, clamp((line + halo + trail) * strength, 0.0, 1.0));
        }`,
    });
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.01, far: 100 }));
    earthMat = SPACE.earthMaterial(K, R, CFG.look, sunDir);
    const p = SPACE.planetWithAir(earthMat, SPACE.atmosphereMaterial(sunDir, CFG.earth.atmosphere), CFG.earth.atmosphere, CFG.earth.segments);
    syncAir = p.sync;
    waveMat = waveMaterial(at3(D.volcano));
    const shell = new THREE.Mesh(new THREE.SphereGeometry(CFG.wave.lift, CFG.earth.segments, CFG.earth.segments), waveMat);
    scene.add(p.body, p.air, shell, SPACE.starField(K, CFG.stars));
    knots = travelKnots();
  };

  // ---------- geometry and the wave's clock ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const at3 = place => SPACE.surface(place.lat, place.lon);
  const angleTo = place => Math.acos(K.clamp(at3(place).dot(at3(D.volcano)), -1, 1));

  // travel (radians round a great circle) after each hour Glasgow's barograph saw the wave: out past
  // Glasgow, then back over it the long way round from the far side, and so on, a lap apart
  function travelKnots() {
    const g = angleTo(D.glasgow), out = [[0, 0]];
    D.glasgow.passHours.forEach((h, i) => out.push([h, TAU * Math.ceil(i / 2) + (i % 2 ? -g : g)]));
    return out;
  }
  // piecewise straight between the knots (x -> y), carried on at the last stretch's rate
  function through(x, xi, yi) {
    let i = 1;
    while (i < knots.length - 1 && x > knots[i][xi]) i++;
    const [a, b] = [knots[i - 1], knots[i]];
    return a[yi] + ((x - a[xi]) / (b[xi] - a[xi])) * (b[yi] - a[yi]);
  }
  const travel = hours => through(Math.max(0, hours), 0, 1);
  const hoursFor = s => through(Math.max(0, s), 1, 0);
  const passesBy = hours => D.glasgow.passHours.filter(h => h <= hours).length;
  const lastPass = () => D.glasgow.passHours[D.glasgow.passHours.length - 1];

  // ---------- camera and light ----------
  function pose(a, b = a, p = 0) {
    const lat = K.lerp(a.lat, b.lat, p), lon = K.lerp(a.lon, b.lon, p);
    const dist = Math.exp(K.lerp(Math.log(a.distance), Math.log(b.distance), p));
    camera.position.copy(SPACE.surface(lat, lon)).multiplyScalar(dist);
    camera.up.set(0, 1, 0);
    camera.lookAt(0, 0, 0);
    camera.setViewOffset(K.W, K.H, 0, K.lerp(a.lift, b.lift, p), K.W, K.H);
    camera.updateMatrixWorld();
    R.toneMappingExposure = K.lerp(a.exposure ?? CFG.exposure, b.exposure ?? CFG.exposure, p);
    const [r, u, f] = CFG.sun;                    // the sun follows the camera: the facing side stays lit
    const right = V([1, 0, 0]).applyQuaternion(camera.quaternion), up = V([0, 1, 0]).applyQuaternion(camera.quaternion);
    sunDir.copy(right.multiplyScalar(r).add(up.multiplyScalar(u)).add(camera.position.clone().normalize().multiplyScalar(f))).normalize();
  }
  const glide = (from, to, t, span = CFG.settle) => pose(from, to, K.ease(K.seg(t, 0, span)));

  // the wave after `s` radians of travel, in a colour between sound (0) and pressure (1)
  function wave(s, blue) {
    const W = CFG.wave, u = waveMat.uniforms, px = SPACE.screenRadius(K, camera, V([0, 0, 0]), 1);
    const front = Math.acos(Math.cos(s));
    u.front.value = front;
    u.outward.value = Math.sin(s) >= 0 ? 1 : 0;
    u.strength.value = s <= 0 ? 0 : Math.pow(W.keep, s / TAU) * K.seg(front, 0, W.appear);
    u.ringWidth.value = W.ringPx / px; u.glowWidth.value = W.glowPx / px;
    u.wakeWidth.value = Math.min(W.wake, front);
    u.color.value.copy(V(W.sound).lerp(V(W.pressure), K.clamp(blue)));
  }

  function frame() {
    syncAir();
    R.render(scene, camera);
  }

  // ---------- 2D marks ----------
  const toScreen = v => SPACE.project(K, camera, v);
  const facing = v => v.dot(camera.position.clone().normalize()) > CFG.facing;
  const popIn = (t, tw) => K.seg(t, tw - 0.1, tw - 0.1 + CFG.pop);

  // a place's dot with its name above (or below), popping in at time tw
  function tag(t, place, tw, { color = "text", alpha = 1, below = false } = {}) {
    const n = at3(place), a = popIn(t, tw) * alpha;
    if (a <= 0 || !facing(n)) return;
    const [x, y] = toScreen(n), c = K.ctx;
    c.save(); c.globalAlpha = a; c.fillStyle = K.color(color);
    c.beginPath(); c.arc(x, y, 7, 0, TAU); c.fill(); c.restore();
    K.pill(place.name, x, y + (below ? CFG.labelGap : -CFG.labelGap), { alpha: a, color, font: "label", scale: 0.85 + 0.15 * K.easeBack(a) });
  }

  // a ringed pin on the volcano
  function pin(t, alpha) {
    const n = at3(D.volcano);
    if (alpha <= 0 || !facing(n)) return null;
    const [x, y] = toScreen(n), P = CFG.pin, c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.fillStyle = K.color("highlight"); c.strokeStyle = K.color("highlight"); c.lineWidth = 4;
    c.beginPath(); c.arc(x, y, P.dot, 0, TAU); c.fill();
    c.beginPath(); c.arc(x, y, P.ring + P.pulse * Math.sin(t * 6), 0, TAU); c.stroke();
    c.restore();
    return [x, y];
  }

  // a burst of light on a place (the blast, or the wave closing on itself), white at the core and
  // tinted with the wave's colour (0..1 components), fading over CFG.flash.time
  function flash(t, tf, place, tint) {
    const k = K.seg(t, tf, tf + CFG.flash.time), n = at3(place);
    if (t < tf || k >= 1 || !facing(n)) return;
    const [x, y] = toScreen(n), r = CFG.flash.radius * (0.4 + 0.6 * K.easeOut(k)), c = K.ctx;
    const g = c.createRadialGradient(x, y, 0, x, y, r);
    const [r1, g1, b1] = tint.map(v => Math.round(v * 255));
    g.addColorStop(0, `rgba(${CFG.flash.core.join(",")},${1 - k})`);
    g.addColorStop(0.3, `rgba(${r1},${g1},${b1},${0.7 * (1 - k)})`);
    g.addColorStop(1, `rgba(${r1},${g1},${b1},0)`);
    c.save(); c.globalCompositeOperation = "lighter"; c.fillStyle = g;
    c.beginPath(); c.arc(x, y, r, 0, TAU); c.fill(); c.restore();
  }

  // a place lights up while the front sweeps over it
  function hit(place, s, alpha = 1) {
    const n = at3(place), near = 1 - K.seg(Math.abs(Math.acos(Math.cos(s)) - angleTo(place)), 0, CFG.hit.near);
    if (near <= 0 || alpha <= 0 || !facing(n)) return;
    const [x, y] = toScreen(n), c = K.ctx;
    c.save(); c.globalAlpha = near * alpha; c.strokeStyle = K.color("text"); c.lineWidth = 4;
    c.beginPath(); c.arc(x, y, CFG.hit.ring * (1.2 - 0.6 * near), 0, TAU); c.stroke(); c.restore();
  }

  // the great-circle path from the volcano to Rodrigues, drawn out as far as the front has come, with
  // the distance counting up to the topic's figure on arrival
  function arc(s, alpha) {
    const full = angleTo(D.heard), part = K.clamp(s / full);
    if (alpha <= 0 || part <= 0) return;
    const A = CFG.arc, a = at3(D.volcano), b = at3(D.heard);
    const pts = Array.from({ length: A.steps + 1 }, (_, i) => {
      const f = (i / A.steps) * part, sin = Math.sin(full);
      const p = a.clone().multiplyScalar(Math.sin((1 - f) * full) / sin).add(b.clone().multiplyScalar(Math.sin(f * full) / sin));
      return toScreen(p.multiplyScalar(CFG.wave.lift));
    });
    const c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = A.width; c.setLineDash(A.dash);
    c.beginPath(); pts.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.stroke(); c.restore();
    const [mx, my] = pts[A.steps >> 1], km = Math.round((part * D.heard.km) / 100) * 100;
    K.pill(`${km.toLocaleString("en-US")} ${D.labels.km}`, mx, my - A.labelLift,
           { alpha: alpha * K.seg(part, A.labelFrom, A.labelFrom + 0.1), color: "highlight", font: "label" });
  }

  function stat(value, kicker, alpha) {
    const S = CFG.stat;
    K.text(value, K.W / 2, S.y, { font: "stat", color: "highlight", alpha });
    if (kicker) K.text(kicker, K.W / 2, S.y + S.kickerGap, { font: "kicker", alpha });
  }

  // Glasgow's barograph: the trace drawn up to `hours`, a spike at each recorded pass, and the count
  function barograph(hours, alpha) {
    if (alpha <= 0) return;
    const P = CFG.panel, c = K.ctx, passes = D.glasgow.passHours;
    const span = passes[passes.length - 1] + P.marginHours, x0 = P.x + P.pad, w = P.width - 2 * P.pad;
    const base = P.y + P.traceTop + P.traceHeight, xAt = h => x0 + (h / span) * w;
    const spike = h => Math.max(0, ...passes.map(p => 1 - Math.abs(h - p) / P.spikeHours));
    c.save(); c.globalAlpha = alpha; c.fillStyle = K.color("panel");
    c.beginPath(); c.roundRect(P.x, P.y, P.width, P.height, P.radius); c.fill();
    c.strokeStyle = "rgba(255,255,255,0.25)"; c.lineWidth = 2;
    c.beginPath(); c.moveTo(x0, base); c.lineTo(x0 + w, base); c.stroke();
    c.strokeStyle = K.color("accent"); c.lineWidth = P.line; c.lineJoin = "round"; c.beginPath();
    const end = Math.min(hours, span), step = P.spikeHours / 4;
    for (let h = 0; h <= end; h += step) {
      const [x, y] = [xAt(h), base - spike(h) * P.traceHeight];
      h ? c.lineTo(x, y) : c.moveTo(x, y);
    }
    c.lineTo(xAt(end), base - spike(end) * P.traceHeight); c.stroke();
    c.restore();
    K.text(D.labels.barometer, x0, P.y + P.titleY, { font: "label", align: "left", alpha });
    K.text(`${passesBy(hours)} ${D.labels.passes}`, x0 + w, P.y + P.titleY, { font: "label", color: "highlight", align: "right", alpha });
    for (let h = 0; h <= span; h += P.tickHours) K.text(String(h), xAt(h), base + P.tickGap, { font: "small", color: "label", alpha });
    K.text(D.labels.hours, x0 + w, base + P.axisGap, { font: "small", color: "label", align: "right", alpha: alpha * 0.9 });
  }

  // ---------- scenes ----------
  const P = CFG.pose, reach = CFG.reach;
  window.SCENES = {
    // One island blew up so loud in 1883, you could hear it 4,800 kilometers away.
    // But what you never heard went around the world. How?
    hook(t, sc) {
      const tb = sc.words[0].t0, tk = at(sc, "4,800", sc.duration * 0.42), tbut = at(sc, "But", sc.duration * 0.6);
      const tw = at(sc, "world.", sc.duration * 0.9), ty = at(sc, "1883,", sc.duration * 0.25), full = angleTo(D.heard);
      const s = t < tbut ? full * K.easeOut(K.seg(t, tb, tk)) : K.lerp(full, reach.hook, K.ease(K.seg(t, tbut, tw + 0.6)));
      pose(P.hook, P.wide, K.ease(K.seg(t, tbut, tw + 0.6)));
      wave(s, K.seg(t, tbut, tbut + CFG.wave.recolor));
      frame();
      const away = 1 - K.seg(t, tbut - 0.1, tbut + 0.3);
      pin(t, 1);
      flash(t, tb, D.volcano, CFG.wave.sound);
      arc(s, K.seg(t, tb, tb + 0.3) * away);
      tag(t, D.heard, tk, { alpha: away, below: true });
      stat(D.year, null, K.seg(t, ty - 0.15, ty + 0.15) * away);
      hit(D.heard, s, away);
    },

    // Krakatoa, between Java and Sumatra, tore itself apart.
    island(t, sc) {
      const tt = at(sc, "tore", sc.duration * 0.6);
      const dive = Math.min(CFG.dive, sc.duration * 0.45), landed = dive * 0.7;
      glide(P.wide, P.island, t, dive);
      wave(reach.island * K.easeOut(K.seg(t, tt, sc.duration)), 0);
      frame();
      const xy = pin(t, popIn(t, landed));
      if (xy) K.pill(D.volcano.name, xy[0], xy[1] + CFG.labelGap, { alpha: popIn(t, landed), font: "label", color: "highlight" });
      for (const n of D.neighbours) tag(t, n, Math.max(landed, at(sc, n.word, sc.duration * 0.4)), { color: "label" });
      K.pill(D.date, K.W / 2, CFG.stat.y, { alpha: popIn(t, 0.3), font: "label" });
      flash(t, tt, D.volcano, CFG.wave.sound);
    },

    // On Rodrigues Island, a police chief logged what sounded like distant heavy guns.
    heard(t, sc) {
      const th = at(sc, "heavy", sc.duration * 0.8), full = angleTo(D.heard);
      glide(P.island, P.heard, t, CFG.pull);
      const s = t < th ? K.lerp(reach.island, full, K.seg(t, 0, th))
                       : K.lerp(full, full * reach.heardOver, K.seg(t, th, sc.duration));
      wave(s, 0);
      frame();
      pin(t, 1);
      arc(s, 1);
      tag(t, D.heard, Math.max(CFG.pull * 0.75, at(sc, "Rodrigues", 0.2)), { below: true });
      hit(D.heard, s);
    },

    // Its pressure wave was too low to hear, but over 50 weather stations caught it.
    wave(t, sc) {
      const tp = at(sc, "pressure", 0.2), tn = at(sc, "50", sc.duration * 0.55), full = angleTo(D.heard);
      glide(P.heard, P.wave, t, sc.duration);
      wave(K.lerp(full * reach.heardOver, reach.wave, K.seg(t, 0, sc.duration)), K.seg(t, tp, tp + CFG.wave.recolor));
      frame();
      const a = K.seg(t, tn - 0.15, tn + 0.15);
      stat(`${Math.round(D.stations * K.easeOut(K.seg(t, tn - 0.15, tn + 0.5)))}+`, D.labels.stations, a);
    },

    // It met itself on the far side of the world, in Colombia, and rolled back.
    antipode(t, sc) {
      const tf = at(sc, "far", sc.duration * 0.3);
      glide(P.wave, P.antipode, t, Math.min(tf + 0.3, sc.duration * 0.5));
      const s = t < tf ? K.lerp(reach.wave, Math.PI, K.seg(t, 0, tf))
                       : K.lerp(Math.PI, Math.PI + reach.antipodeOver, K.seg(t, tf, sc.duration));
      wave(s, 1);
      frame();
      flash(t, tf, D.antipode, CFG.wave.pressure);
      tag(t, D.antipode, at(sc, "Colombia,", sc.duration * 0.6), { below: true });
    },

    // Each lap took about a day and a half. In Glasgow, the barometer jumped 7 times in 5 days,
    laps(t, sc) {
      const tg = at(sc, "Glasgow,", sc.duration * 0.45), tn = at(sc, "times", sc.duration * 0.78);
      const tl = at(sc, "lap", 0.3), last = lastPass();
      const h0 = hoursFor(Math.PI + reach.antipodeOver), lap = hoursFor(TAU);
      const hours = t < tg ? K.lerp(h0, lap, K.seg(t, 0, tg))
                  : t < tn ? K.lerp(lap, last, K.seg(t, tg, tn))
                  : K.lerp(last, last + CFG.lapAfterHours, K.seg(t, tn, sc.duration));
      glide(P.antipode, P.laps, t, CFG.pull);
      const s = travel(hours);
      wave(s, 1);
      frame();
      stat(D.labels.lap, D.labels.lapKicker, K.seg(t, tl - 0.1, tl + 0.2) * (1 - K.seg(t, tg - 0.3, tg)));
      barograph(hours, K.seg(t, tg - 0.1, tg + CFG.panel.fade));
      tag(t, D.glasgow, tg, { below: true });
      hit(D.glasgow, s);
    },

    // each jump the same blast, still echoing from the day
    echo(t, sc) {
      const hours = lastPass() + CFG.lapAfterHours, from = travel(hours);
      const out = 1 - K.seg(t, 0, CFG.panel.fade);
      pose(P.laps, P.hook, K.ease(K.seg(t, 0, sc.duration)));
      // the front closes on the volcano exactly as the shot ends, where the hook's blast begins
      wave(K.lerp(from, Math.ceil(from / TAU) * TAU, K.ease(K.seg(t, 0, sc.duration))), 1);
      frame();
      barograph(hours, out);
      tag(t, D.glasgow, 0, { below: true, alpha: out });
      pin(t, K.seg(t, sc.duration - CFG.settle, sc.duration));     // the hook opens on the pinned volcano
    },
  };
})();
