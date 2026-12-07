// 3D overlay for "what if you fell through a hole in the Earth": a NASA-mapped globe cut in half to
// show its layers (crust, mantle, outer and inner core, sized from topic.json data), a tunnel from
// pole to pole and a glowing ball that falls through it. The fall follows the constant-gravity
// profile, which Klotz (2015) found close to the real Earth: speeding up to the center, slowing to a
// stop at the far surface. Gravity arrows, the drilled-hole comparison and the clock are drawn in 2D
// on top. Camera poses, look and timing live in CFG; numbers come from topic.json. No shadow maps.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    sun: [0.55, 0.45, 0.75],                     // direction the sunlight comes from (world space)
    look: { nightGain: 0, oceanShine: 0.5, rim: 0.85, cloudOpacity: 0.8, haze: [0.025, 0.06, 0.15] },
    earth: { segments: 128, atmosphere: 1.025, uShift: 0.62, cloudDrift: 0.003 },
    stars: { count: 1400, seed: 9, radius: 40, size: 0.05, brightness: 0.5 },
    clip: { near: 0.2, far: 60 },                // near plane as a share of the camera distance; far in units
    // the cut face, painted from the center outwards: [r, g, b] at the inner and outer edge of each layer
    layers: { px: 1024, grain: 0.1, grainScale: 18,
              inner: [[255, 226, 140], [250, 196, 84]], outer: [[244, 150, 50], [214, 92, 26]],
              mantle: [[214, 84, 34], [112, 36, 24]], crust: 0x8c7c6c },
    lift: { crust: 0.0004, ring: 0.0008, tunnel: 0.0012 },   // how far each flat piece sits in front of the cut
    tunnel: { width: 0.026, color: 0x040506, glow: 0x5ec8ff, glowWidth: 0.07, glowOpacity: 0.55 },
    ring: { width: 0.006, color: 0x5ec8ff, opacity: 0.9 },
    ball: { radius: 0.032, color: 0xffd84d, glow: 0.32, trail: 0.42, trailWidth: 0.034, trailOpacity: 0.55 },
    hole: { width: 0.0005, color: 0xffd84d },
    // shots: target (aim point), dist, yaw (radians to the right), pitch (radians up)
    shot: {
      wide: { target: [0, -0.3, 0], dist: 7.2, yaw: 0.42, pitch: 0.1 },
      macro: { target: [0, 0.9985, 0], dist: 0.04, yaw: 0, pitch: 0 },
      imagine: { target: [0, -0.18, 0], dist: 6.0, yaw: 0.32, pitch: 0.06 },
      follow: { dist: 2.5, yaw: 0.3, pitch: 0.05, below: 0.12 },
      center: { dist: 1.9, yaw: 0.24, pitch: 0.04 },
      far: { target: [0, -0.62, 0], dist: 3.4, yaw: 0.34, pitch: 0.05 },
    },
    hook: { open: [-2.6, 0.15, 2.4], openYaw: -0.9, openTime: 0.9, titleY: 0.1 },
    drill: { zoom: 1.3, labelX: 46, labelUp: 230, dimTick: 18, dimGap: 34, dimLabelY: 0.72, airMacro: 0.3 },   // airMacro: glow of the air in the close-up, so the sky stays dark
    arrow: { px: 150, width: 7, head: 24, gap: 30, spokes: 8, outline: 6 },
    pill: { y: 0.1, sideY: 0.17, sideX: 0.25, noteGap: 62 },
    textStroke: 5,                               // dark edge on labels drawn over the bright cut face
    center: { hold: 0.5, after: 0.62 },          // fall progress (share of the trip) at the center and when the scene ends
    loop: { swings: 1.6, close: 0.9 },           // trips shown before the globe closes; closing time (s)
  };
  let K, D, R, scene, camera, front, back, air, earthMat, stars;
  let tunnel, tunnelGlow, coreRing, hole, ball, ballGlow, trail;
  const { V } = SPACE;
  const sunDir = V(CFG.sun).normalize();

  // ---------- sizes from the data ----------
  const radiusKm = () => D.earthKm / 2;
  const coreR = () => 1 - D.coreDepthKm / radiusKm();
  const fallSeconds = () => D.fall.minutes * 60 + D.fall.seconds;
  const group = n => Math.round(n).toLocaleString("en-US");
  const clock = s => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

  // ---------- the fall ----------
  // p is the share of one trip's time (0 at the top, 1 at the bottom). Constant gravity towards the
  // center: the distance grows with p squared on the way in and mirrors on the way out.
  const fallY = p => (p < 0.5 ? 1 - 4 * p * p : -(1 - 4 * (1 - p) * (1 - p)));
  const speed = p => 1 - Math.abs(2 * p - 1);                 // 0 at either surface, 1 at the center
  const pAtY = y => Math.sqrt((1 - y) / 4);                    // first-half inverse of fallY
  // q counts trips without stopping: odd trips go down, even trips come back up
  const swingY = q => { const k = Math.floor(q), f = q - k; return k % 2 === 0 ? fallY(f) : fallY(1 - f); };
  const swingDir = q => (Math.floor(q) % 2 === 0 ? -1 : 1);

  // ---------- builders ----------
  function canvasTexture(px, paint) {
    const cv = document.createElement("canvas"); cv.width = cv.height = px;
    paint(cv.getContext("2d"), px);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  // the cut face: inner core, outer core and mantle as radial bands with a little grain
  function layerTexture() {
    const L = CFG.layers, rIn = D.innerCoreKm / radiusKm(), rCore = coreR();
    const bands = [[0, rIn, L.inner], [rIn, rCore, L.outer], [rCore, 1, L.mantle]];
    return canvasTexture(L.px, (c, px) => {
      const img = c.createImageData(px, px), h = px / 2;
      for (let j = 0; j < px; j++) for (let i = 0; i < px; i++) {
        const x = (i + 0.5 - h) / h, y = (j + 0.5 - h) / h, r = Math.hypot(x, y), o = (j * px + i) * 4;
        const [a, b, cols] = bands.find(([, end]) => r < end) || bands[bands.length - 1];
        const f = K.clamp((r - a) / (b - a)), n = 1 + L.grain * (K.vnoise(x * L.grainScale, y * L.grainScale, 0.5) - 0.5);
        for (let k = 0; k < 3; k++) img.data[o + k] = K.lerp(cols[0][k], cols[1][k], f) * n;
        img.data[o + 3] = 255;
      }
      c.putImageData(img, 0, 0);
    });
  }

  // half a globe (phiStart 0: the half facing the camera, PI: the half behind the cut), with its
  // texture coordinates put back where a whole sphere has them
  function hemisphere(phiStart, cap) {
    const E = CFG.earth, g = new THREE.SphereGeometry(1, E.segments, E.segments, phiStart, Math.PI), uv = g.attributes.uv;
    for (let i = 0; i < uv.count; i++) uv.setX(i, (phiStart + uv.getX(i) * Math.PI) / (2 * Math.PI) + E.uShift);
    const half = new THREE.Group();
    half.add(new THREE.Mesh(g, earthMat), cap);
    return half;
  }

  function flat(geometry, color, { z = 0, opacity = 1, additive = false } = {}) {
    const m = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ color, toneMapped: false, transparent: opacity < 1 || additive,
      opacity, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending, depthWrite: !additive }));
    m.position.z = z;
    return m;
  }

  function capDisc(map, facing) {
    const m = new THREE.Mesh(new THREE.CircleGeometry(1, 256), new THREE.MeshBasicMaterial({ map, toneMapped: false }));
    m.rotation.y = facing < 0 ? Math.PI : 0;
    return m;
  }

  // ---------- world ----------
  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure }));
    earthMat = SPACE.earthMaterial(K, R, CFG.look, sunDir);
    const layers = layerTexture(), Lf = CFG.lift;
    back = hemisphere(Math.PI, capDisc(layers, 1));
    front = hemisphere(0, capDisc(layers, -1));
    back.add(flat(new THREE.RingGeometry(1 - D.crustKm / radiusKm(), 1, 512), CFG.layers.crust, { z: Lf.crust }));
    const Rg = CFG.ring;
    coreRing = flat(new THREE.RingGeometry(coreR() - Rg.width / 2, coreR() + Rg.width / 2, 256), Rg.color, { z: Lf.ring, opacity: Rg.opacity });
    const Tn = CFG.tunnel;
    tunnel = flat(new THREE.PlaneGeometry(Tn.width, 2), Tn.color, { z: Lf.tunnel });
    tunnelGlow = flat(new THREE.PlaneGeometry(Tn.glowWidth, 1), Tn.glow, { z: Lf.tunnel, opacity: Tn.glowOpacity, additive: true });
    const holeLen = D.holeKm / radiusKm();
    hole = flat(new THREE.PlaneGeometry(CFG.hole.width, holeLen), CFG.hole.color, { z: Lf.tunnel });
    hole.position.y = 1 - holeLen / 2;
    back.add(coreRing, tunnel, tunnelGlow, hole);
    const B = CFG.ball;
    ball = new THREE.Mesh(new THREE.SphereGeometry(B.radius, 32, 16), new THREE.MeshBasicMaterial({ color: B.color, toneMapped: false }));
    ballGlow = SPACE.glow([255, 216, 77]); ballGlow.scale.setScalar(B.glow);
    trail = flat(new THREE.PlaneGeometry(B.trailWidth, 1), B.color, { opacity: B.trailOpacity, additive: true });
    air = new THREE.Mesh(new THREE.SphereGeometry(CFG.earth.atmosphere, 96, 96), SPACE.atmosphereMaterial(sunDir, CFG.earth.atmosphere));
    stars = SPACE.starField(K, CFG.stars);
    scene.add(back, front, air, ball, ballGlow, trail, stars);
  };

  // ---------- helpers ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, V(v));
  const label = (str, x, y, opts) => K.text(str, x, y, { stroke: CFG.textStroke, ...opts });

  // every frame starts from the cut globe with the front half in place and nothing else switched on
  function reset() {
    for (const o of [coreRing, tunnelGlow, hole, ball, ballGlow, trail]) o.visible = false;
    tunnel.visible = true; air.material.uniforms.strength.value = 1;
    front.visible = true; front.position.set(0, 0, 0); front.rotation.set(0, 0, 0);
  }
  // 0: the front half closes the globe; 1: it has swung away and the cut is open
  function openFront(e) {
    const H = CFG.hook;
    front.visible = e < 1;
    front.position.copy(V(H.open).multiplyScalar(e));
    front.rotation.y = H.openYaw * e;
  }

  function pose(S, target = S.target) {
    const tg = V(target), c = Math.cos(S.pitch);
    camera.position.copy(tg).add(V([Math.sin(S.yaw) * c, Math.sin(S.pitch), Math.cos(S.yaw) * c]).multiplyScalar(S.dist));
    camera.up.set(0, 1, 0); camera.lookAt(tg);
    SPACE.clip(camera, S.dist * CFG.clip.near, CFG.clip.far);
  }
  // between two poses, with the distance eased on a log scale so a deep zoom feels even
  function blend(A, B, e) {
    return {
      target: V(A.target).lerp(V(B.target), e).toArray(),
      dist: Math.exp(K.lerp(Math.log(A.dist), Math.log(B.dist), e)),
      yaw: K.lerp(A.yaw, B.yaw, e), pitch: K.lerp(A.pitch, B.pitch, e),
    };
  }

  // the ball at height y on the tunnel axis, with a streak behind it as long as it is fast
  function placeBall(y, v, dir) {
    const B = CFG.ball, z = B.radius + CFG.lift.tunnel;
    ball.visible = ballGlow.visible = true;
    ball.position.set(0, y, z); ballGlow.position.copy(ball.position);
    const len = B.trail * v;
    trail.visible = len > 0.005;
    trail.scale.y = Math.max(len, 1e-4);
    trail.position.set(0, y - dir * len / 2, z);
  }

  function frame(T) {
    earthMat.uniforms.cloudShift.value = T * CFG.earth.cloudDrift;
    R.render(scene, camera);
  }

  function arrow(x1, y1, x2, y2, alpha, color = "label") {
    if (alpha <= 0) return;
    const A = CFG.arrow, c = K.ctx, a = Math.atan2(y2 - y1, x2 - x1);
    const shape = () => {
      c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2 - Math.cos(a) * A.head * 0.6, y2 - Math.sin(a) * A.head * 0.6); c.stroke();
      c.beginPath(); c.moveTo(x2, y2);
      c.lineTo(x2 - A.head * Math.cos(a - 0.45), y2 - A.head * Math.sin(a - 0.45));
      c.lineTo(x2 - A.head * Math.cos(a + 0.45), y2 - A.head * Math.sin(a + 0.45));
      c.closePath();
    };
    c.save(); c.globalAlpha = alpha; c.lineCap = c.lineJoin = "round";
    c.strokeStyle = K.color("stroke"); c.lineWidth = A.width + A.outline; shape(); c.stroke();   // dark edge first
    c.strokeStyle = c.fillStyle = K.color(color); c.lineWidth = A.width; shape(); c.fill();
    c.restore();
  }

  // gravity on the ball: an arrow towards the center, scaled by g
  function gravityArrow(g, alpha) {
    const A = CFG.arrow, [bx, by] = project(ball.position.toArray()), [cx, cy] = project([0, 0, ball.position.z]);
    const d = Math.hypot(cx - bx, cy - by) || 1, ux = (cx - bx) / d, uy = (cy - by) / d, len = A.px * g;
    arrow(bx + ux * A.gap, by + uy * A.gap, bx + ux * (A.gap + len), by + uy * (A.gap + len), alpha);
    return [bx + ux * (A.gap + len / 2), by + uy * (A.gap + len / 2)];
  }

  // ---------- scenes ----------
  window.SCENES = {
    // 38 minutes is all a fall through the whole Earth would take. But you never hit the bottom, until the far side catches you.
    hook(t, sc, T) {
      reset(); pose(CFG.shot.wide);
      const H = CFG.hook, tFall = at(sc, "fall", 1.5), tGo = at(sc, "whole", 2.6), tEnd = at(sc, "catches", sc.duration - 1) + 0.4;
      openFront(K.ease(K.seg(t, tFall - 0.2, tFall - 0.2 + H.openTime)));
      const p = K.seg(t, tGo, tEnd), falling = t >= tGo;
      if (falling) placeBall(fallY(p), p < 1 ? speed(p) : 0, -1);
      frame(T);
      const y = K.H * H.titleY, swap = K.seg(t, tGo - 0.15, tGo + 0.15);
      K.text(`${D.fall.minutes} min`, K.W / 2, y, { font: "stat", alpha: 1 - swap });
      K.text(clock(p * fallSeconds()), K.W / 2, y, { font: "stat", color: p >= 1 ? "highlight" : "text", alpha: swap });
    },

    // The deepest hole ever drilled stops at 12 kilometers. Earth is 12,742 kilometers across.
    drill(t, sc, T) {
      reset(); openFront(1); tunnel.visible = false; hole.visible = true;
      const S = CFG.shot, Dr = CFG.drill, tOut = at(sc, "Earth", sc.duration * 0.55), e = K.ease(K.seg(t, tOut - 0.1, tOut - 0.1 + Dr.zoom));
      const p = blend(S.macro, S.wide, e);
      // keep the hole in view while the camera pulls away: the aim slides to the center as the distance grows
      p.target = V(S.macro.target).lerp(V(S.wide.target), K.seg(p.dist, S.macro.dist, S.wide.dist)).toArray();
      pose(p);
      air.material.uniforms.strength.value = K.lerp(Dr.airMacro, 1, e);
      frame(T);
      const holeLen = D.holeKm / radiusKm(), tNum = at(sc, "12", sc.duration * 0.4);
      const [hx, hy] = project([0, 1 - holeLen / 2, 0]), lab = K.seg(t, 0.3, 0.7) * (1 - K.seg(t, tOut - 0.2, tOut + 0.2));
      const [tx, ty] = project([0, 1, 0]);
      K.leader(tx, ty - 10, tx, ty - Dr.labelUp + 40, lab);
      label("Deepest hole ever drilled", tx, ty - Dr.labelUp, { font: "label", alpha: lab });
      label(`${group(D.holeKm)} km`, hx + Dr.labelX, hy, { font: "title", align: "left", alpha: lab * K.seg(t, tNum - 0.1, tNum + 0.2) });
      // the whole diameter, measured down the axis the tunnel will take
      const tDim = at(sc, "12,742", sc.duration * 0.7), dim = K.seg(t, tDim - 0.3, tDim + 0.1);
      if (dim > 0) {
        const [x1, y1] = project([0, 1, 0]), [x2, y2] = project([0, -1, 0]), c = K.ctx, tk = Dr.dimTick;
        c.save(); c.globalAlpha = dim; c.strokeStyle = K.color("text"); c.lineWidth = 4;
        c.beginPath(); c.moveTo(x1, y1); c.lineTo(K.lerp(x1, x2, dim), K.lerp(y1, y2, dim));
        c.moveTo(x1 - tk, y1); c.lineTo(x1 + tk, y1);
        if (dim >= 1) { c.moveTo(x2 - tk, y2); c.lineTo(x2 + tk, y2); }
        c.stroke(); c.restore();
        const [lx, ly] = project([0, Dr.dimLabelY, 0]);
        label(`${group(D.earthKm)} km`, lx + Dr.dimGap, ly, { font: "title", align: "left", alpha: K.seg(dim, 0.6, 1) });
      }
    },

    // So imagine a tunnel straight through. No air, no heat.
    imagine(t, sc, T) {
      reset(); openFront(1);
      pose(CFG.shot.imagine);
      const tT = at(sc, "tunnel", 0.8), g = K.ease(K.seg(t, tT - 0.3, at(sc, "through.", 1.8) + 0.3));
      tunnel.scale.y = Math.max(g, 1e-4); tunnel.position.y = 1 - g;
      tunnelGlow.visible = g > 0; tunnelGlow.scale.y = Math.max(2 * g, 1e-4); tunnelGlow.position.y = 1 - g;
      frame(T);
      const P = CFG.pill, tAir = at(sc, "air,", 2.4), tHeat = at(sc, "heat.", 3.0);
      K.pill("Thought experiment", K.W / 2, K.H * P.y, { alpha: K.seg(t, 0, 0.3), font: "label" });
      K.pill("No air", K.W * P.sideX, K.H * P.sideY, { alpha: K.seg(t, tAir - 0.1, tAir + 0.2), font: "label" });
      K.pill("No heat", K.W * (1 - P.sideX), K.H * P.sideY, { alpha: K.seg(t, tHeat - 0.1, tHeat + 0.2), font: "label" });
      K.text(`(core: about ${group(D.coreC)} °C)`, K.W * (1 - P.sideX), K.H * P.sideY + P.noteGap, { font: "small", alpha: K.seg(t, tHeat, tHeat + 0.3) });
    },

    // Step in. Gravity does not fade as you sink. It grows about 10 percent, all the way to the core.
    sink(t, sc, T) {
      reset(); openFront(1);
      const tCore = at(sc, "core.", sc.duration - 0.6), p = K.seg(t, 0.25, tCore) * pAtY(coreR());
      const y = fallY(p), F = CFG.shot.follow;
      pose({ ...F, target: [0, y - F.below, 0] });
      placeBall(y, speed(p), -1);
      coreRing.visible = true; coreRing.material.opacity = CFG.ring.opacity * K.seg(t, tCore - 0.5, tCore);
      frame(T);
      const tG = at(sc, "Gravity", 0.6), tPct = at(sc, "percent,", 4.0), grow = K.ease(K.seg(t, at(sc, "grows", 3.0), tPct + 0.3));
      const [lx, ly] = gravityArrow(K.lerp(1, D.gCore, grow), K.seg(t, tG - 0.1, tG + 0.2));
      const la = K.seg(t, tG, tG + 0.3), gx = lx + CFG.arrow.gap;
      label("gravity", gx, ly - 46, { font: "label", align: "left", alpha: la });
      label(grow < 1 ? "1 g" : `${D.gCore} g`, gx, ly + 10, { font: "title", align: "left", color: grow < 1 ? "text" : "highlight", alpha: la });
      const [rx, ry] = project([0, coreR(), 0]), ca = K.seg(t, tCore - 0.2, tCore + 0.2);
      label(`core, ${group(D.coreDepthKm)} km down`, rx - CFG.arrow.gap, ry + 60, { font: "label", align: "right", alpha: ca });
    },

    // At the center, it pulls from every side and cancels out. Yet this is where you move fastest, over 8 kilometers a second.
    center(t, sc, T) {
      reset(); openFront(1);
      const C = CFG.center, tC = at(sc, "center,", 0.5) + 0.2, tYet = at(sc, "Yet", 3.7);
      const p = t < tC ? K.lerp(pAtY(coreR()), C.hold, K.seg(t, 0, tC))
        : K.lerp(C.hold, C.after, K.seg(t, tYet, sc.duration));
      const y = fallY(p), moving = t >= tYet, S = CFG.shot.center;
      pose({ ...S, target: [0, y * 0.5, 0] });
      placeBall(y, moving || t < tC ? speed(p) : 0, -1);
      frame(T);
      // equal pulls on every side, then they cancel
      const A = CFG.arrow, tPull = at(sc, "pulls", 1.2), tCancel = at(sc, "cancels", 2.9);
      const show = K.seg(t, tPull - 0.1, tPull + 0.3), shrink = 1 - K.ease(K.seg(t, tCancel, tCancel + 0.5));
      const [bx, by] = project(ball.position.toArray());
      for (let i = 0; i < A.spokes; i++) {
        const a = (i / A.spokes) * Math.PI * 2, len = A.px * show * shrink;
        if (len > 1) arrow(bx + Math.cos(a) * A.gap, by + Math.sin(a) * A.gap, bx + Math.cos(a) * (A.gap + len), by + Math.sin(a) * (A.gap + len), 1);
      }
      const zero = K.seg(t, tCancel + 0.3, tCancel + 0.6) * (1 - K.seg(t, tYet - 0.2, tYet + 0.1));
      label("0 g", bx + A.gap * 2, by - A.gap * 2, { font: "title", align: "left", color: "highlight", alpha: zero });
      const tOver = at(sc, "over", 6.1);
      label(`over ${D.speedKms} km/s`, bx + A.gap * 2, by, { font: "title", align: "left", color: "highlight", alpha: K.seg(t, tOver - 0.1, tOver + 0.3) });
    },

    // Then the far side slows you, to a stop right at the other surface.
    far(t, sc, T) {
      reset(); openFront(1);
      const tStop = at(sc, "stop", 2.1) + 0.3, p = K.lerp(CFG.center.after, 1, K.seg(t, 0, tStop));
      pose(CFG.shot.far);
      placeBall(fallY(p), p < 1 ? speed(p) : 0, -1);
      frame(T);
      const tSlow = at(sc, "slows", 1.1), [lx, ly] = gravityArrow(1, K.seg(t, tSlow - 0.2, tSlow + 0.2));
      label("pulls back", lx + CFG.arrow.gap, ly, { font: "label", align: "left", alpha: K.seg(t, tSlow, tSlow + 0.3) });
      const [bx, by] = project(ball.position.toArray());
      label("0 km/s", bx + CFG.arrow.gap * 2, by + CFG.arrow.gap * 2, { font: "title", align: "left", color: "highlight",
        alpha: K.seg(t, tStop - 0.1, tStop + 0.2) });
    },

    // Miss the edge, and you drop back in, and swing forever. Each way, just
    loop(t, sc, T) {
      reset(); pose(CFG.shot.wide);
      const L = CFG.loop, tDrop = at(sc, "drop", 1.3), tEach = at(sc, "Each", sc.duration - 1.2);
      const q = 1 + L.swings * K.seg(t, tDrop, tEach), close = K.ease(K.seg(t, tEach, tEach + L.close));
      openFront(1 - close);
      placeBall(swingY(q), q > 1 ? speed(q % 1) : 0, swingDir(q));
      frame(T);
    },
  };
})();
