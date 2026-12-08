// 3D overlay for "the pacemaker began as a 1956 mistake": a workbench with a heart-sound recorder on
// a perfboard, a box of loose resistors and an oscilloscope. The resistor the circuit needed and the
// one that was grabbed float side by side with their colour bands, the wrong one drops into the
// circuit, and the scope traces its short pulses a second apart. Then a heart beats to those pulses
// and the pacemaker joins it; the ending cuts back to the box of resistors the video opens on.
// Numbers and labels come from topic.json data (bench: 1 world unit = 1 cm; the heart has its own
// stage); framing, look and timing live in CFG. No shadow maps: soft decals ground the objects.
"use strict";
(() => {
  const CFG = {
    fov: 32, exposure: 1.0,
    background: 0x07090c,
    // reflections for metal and glaze: a strip of sky, a bright band and two soft boxes
    env: { px: [512, 256], top: "#121820", horizon: "#c6ccd4", floor: "#18140f", band: [0.46, 0.56],
           boxes: [[0.12, 0.18, 0.16, 0.16, "#ffffff"], [0.6, 0.24, 0.22, 0.08, "#ffe9cc"]] },
    light: { key: [-30, 60, 45], power: 2.1, fill: [45, 20, 30], fillPower: 0.5, sky: 0xdfe8ff, ground: 0x2a2018, ambient: 0.75 },
    bench: { color: 0x2a231c, rough: 0.85, size: 600, decal: { px: 256, opacity: 0.7 } },
    board: { size: [14, 0.16, 9], color: "#8c5c30", speck: 0.08, hole: "#2b1c10", pitch: 0.5, holeRadius: 0.07, px: 1024,
             rough: 0.7, decal: 1.35 },
    // a carbon resistor lying along x: body length and radius, how long its rounded ends are, the lead
    // wire, the bands' starts along the body (fractions of its length) and their width
    resistor: { length: 1.0, radius: 0.17, end: 0.2, points: 48, radial: 24, px: [8, 256], body: "#d9c29a", rough: 0.55,
                bands: { at: [0.2, 0.34, 0.48], width: 0.1 },
                lead: { radius: 0.025, length: 3.4, color: 0xd5d8dc } },
    bandColors: { black: "#141414", brown: "#6e3b1c", red: "#c42121", orange: "#f07c1c", yellow: "#f2cf1d",
                  green: "#1f9a43", blue: "#2456c8", violet: "#7a3db8", grey: "#8a8a8a", white: "#f2f2f2" },
    // the gap in the circuit the resistor goes into: centre on the board, post spacing from it, post size
    slot: { at: [2.6, 0, 2.2], posts: 1.45, radius: 0.13, height: 0.6, color: 0xc9ccd0 },
    parts: {
      cans: [[-3.9, -1.6], [-1.3, -2.7]], can: { radius: 0.42, height: 0.65, flange: 0.48, lip: 0.06, color: 0xb9bec4 },
      cap: { at: [2.4, -2.7], radius: 0.42, length: 2.3, color: 0x3d5a80 },
      fixed: [{ at: [-4.6, 2.4], yaw: 0, bands: ["red", "red", "orange"] }, { at: [-1.0, 0.8], yaw: Math.PI / 2, bands: ["yellow", "violet", "red"] }],
      wire: { radius: 0.05, segments: 48, radial: 8, lift: 0.35 },
      // wires as lists of [x, z] points on the board (lifted off it), with their colours
      wires: [
        { pts: [[1.15, 2.2], [0.2, 1.8], [-1.0, -0.3], [-1.3, -2.2]], color: 0xc0392b },
        { pts: [[4.05, 2.2], [4.6, 0.4], [3.6, -2.7]], color: 0x1c1c1c },
        { pts: [[-3.9, -1.2], [-4.5, 0.8], [-4.6, 1.9]], color: 0xe0b100 },
        { pts: [[-1.3, -2.3], [-2.6, -3.4], [-3.9, -2.0]], color: 0xeeeeee },
      ],
    },
    // the oscilloscope behind the board: body centre and size, the screen's offset and size on its
    // front, the bezel round it, knobs on the right
    scope: { at: [-1, 7.2, -13.5], size: [17, 13, 14], color: 0x3a3f46, rough: 0.5, metal: 0.35,
             screen: { at: [-2.6, 0.9], size: [9.6, 7.6], px: [640, 512], bezel: 0.45, bezelColor: 0x101214 },
             knobs: { x: [4.6, 6.8], y: [3.6, 0.9, -1.8], radius: 0.6, depth: 0.5, color: 0x1b1d20 },
             jacks: { at: [[4.6, -4.6], [6.8, -4.6]], radius: 0.35, colors: [0xc0392b, 0x1c1c1c] },
             leads: { from: [[-2.4, -4.5], [-1.4, -4.5]], radius: 0.07, sag: 1.2 } },
    // the trace: colours, line widths, graticule, how much of the screen the trace may use, glow
    trace: { bg: "#03130b", grid: "rgba(90,255,160,0.12)", axis: "rgba(90,255,160,0.25)", divs: [10, 8],
             color: "#7dffb0", glow: 14, width: 3.5, gap: 0.08, amp: 0.36, base: 0.0, minPulsePx: 3,
             sound: { cycle: 0.85, bursts: [[0, 0.12, 1], [0.34, 0.09, 0.7]], hz: 38, span: 3, step: 1 / 900 },
             pulse: { span: 4, height: 0.7 } },
    // the box of loose resistors to the right of the board
    tray: { at: [10.6, 0, 2.4], size: [7, 1.6, 5.4], wall: 0.2, color: 0x56606b, rough: 0.6, metal: 0.4,
            count: 26, seed: 5, lift: [0.35, 0.95], tilt: 0.25, margin: [0.9, 0.6],
            mix: [["brown", "black", "orange"], ["red", "red", "brown"], ["yellow", "violet", "orange"], ["brown", "black", "red"],
                  ["orange", "white", "brown"], ["blue", "grey", "red"], ["brown", "red", "orange"]],
            grab: { at: [-0.8, 1.15, 0.9], yaw: 0.35 } },   // the wrong one, on top of the pile (relative to the box)
    // where the two resistors float side by side for the comparison
    compare: { needed: [17, 3.5, 9], grabbed: [17, 1.9, 9], yaw: -0.55, bob: 0.05, hz: 0.6, rise: 0.9, settle: 0.7, labelGap: 120,
               minGlide: 0.4 },
    hookLift: { height: 1.2, time: 0.8 },         // the wrong resistor rises out of the pile at the start (cm, s)
    // the grabbed resistor's trips: seconds and arc height (cm) from the box, then its drop into the circuit
    fly: { time: 0.9, arc: 2.5, drop: 3.5, dropTime: 0.6 },
    // the heart's own stage: heart size and place, the lead from below, the pacemaker can, the beat
    heart: { at: [0.8, 3, 0], size: 6.5, depth: 0.45, bevel: 0.32, color: 0x8f1323, sheen: 0x5a0a14, rough: 0.5, clearcoat: 0.3,
             clearcoatRough: 0.45, curve: 24, squeeze: 0.08, beat: 0.32, flash: 0.6, firstBeat: 0.2,
             // the lead from the pacemaker's header into the heart's tip; before the can docks, a tail carries it
             // on down off screen (to the circuit)
             lead: { can: [[-3.6, -3.7, 1.2], [-3.9, -2.2, 1.4], [-1.6, -1.4, 1.4], [0.8, 0.4, 0.4]],
                     tail: [[-6.5, -20, 1.2], [-4.6, -10, 1.2]],
                     radius: 0.2, color: 0xa9b8c8, travel: 0.3, glow: [140, 230, 255], glowSize: 2.8 },
             can: { at: [-3.6, -6.5, 1.2], radius: 2.3, thick: 0.75, edge: 0.3, color: 0xbfc5cc, metal: 0.55, rough: 0.42,
                    header: { size: [1.9, 0.9, 0.7], color: 0xdde8ee, opacity: 0.8 }, from: [-13, -12, 1.2], slide: 0.8 },
             glow: [255, 90, 90], glowSize: 13, glowOpacity: 0.35, backdrop: 0x0b0608 },
    // shots: at (cm), dist (cm), yaw (radians to the right of the front), pitch (radians above)
    shot: {
      tray: { at: [10.2, 0.8, 2.6], dist: 22, yaw: -0.25, pitch: 0.75 },
      trayNear: { at: [9.9, 1.0, 3.2], dist: 15, yaw: -0.2, pitch: 0.7 },
      wide: { at: [2.5, 3.5, -3], dist: 62, yaw: -0.38, pitch: 0.32 },
      scopeNear: { at: [-2.4, 7.4, -6], dist: 40, yaw: -0.08, pitch: 0.08 },
      board: { at: [0.5, 0.5, 0.3], dist: 34, yaw: 0.28, pitch: 0.95 },
      boardScope: { at: [-0.5, 4.5, -5], dist: 48, yaw: 0.2, pitch: 0.42 },
      compare: { at: [17, 2.7, 9], dist: 10.5, yaw: -0.55, pitch: 0.06 },
      bands: { at: [17, 2.7, 9], dist: 7, yaw: -0.55, pitch: 0.06 },
      slot: { at: [2.6, 0.7, 2.2], dist: 13, yaw: 0.35, pitch: 0.7 },
      slotHigh: { at: [2.6, 1.8, 2.2], dist: 16, yaw: 0.3, pitch: 0.6 },
      screen: { at: [-3.6, 8.1, -6.6], dist: 33, yaw: 0, pitch: 0 },
      heart: { at: [0.8, 1.2, 0], dist: 38, yaw: 0.12, pitch: 0.04 },
      heartWide: { at: [-0.8, -2.9, 0], dist: 53, yaw: 0.15, pitch: 0.05 },
      heartFar: { at: [-0.8, -0.2, 0], dist: 64, yaw: -0.1, pitch: 0.05 },
    },
    dip: 0.3,                                     // seconds of a dip to black at a cut
    kickerY: 250, statY: 330, statLabelGap: 115, edge: 120,
    tagReach: 200, tagLift: 130, driveLift: 330, lineGap: 90,
    side: { x: 0.76, y: 0.6 },                    // where the patient's figures sit (fractions of the frame)
    ring: { width: 5, radius: 46, pulse: 5 },
    bracket: { tick: 16, width: 4, gap: 34 },
    strike: { width: 5, over: 14 },
  };
  let K, D, L, R, camera, env, bench, heart, screen;
  const { V } = SPACE;
  const TAU = Math.PI * 2;
  const fmt = n => Number(n).toLocaleString("en-US");

  // ---------- textures ----------
  function canvasTexture(w, h, paint, color = true) {
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    paint(cv.getContext("2d"), w, h);
    const tex = new THREE.CanvasTexture(cv);
    if (color) tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = R.capabilities.getMaxAnisotropy();
    return tex;
  }

  function environment() {
    const E = CFG.env, [w, h] = E.px;
    const tex = canvasTexture(w, h, (c) => {
      const g = c.createLinearGradient(0, 0, 0, h);
      g.addColorStop(0, E.top); g.addColorStop(E.band[0], E.horizon); g.addColorStop(E.band[1], E.floor); g.addColorStop(1, E.floor);
      c.fillStyle = g; c.fillRect(0, 0, w, h);
      c.filter = "blur(10px)";
      for (const [x, y, bw, bh, col] of E.boxes) { c.fillStyle = col; c.fillRect(x * w, y * h, bw * w, bh * h); }
    });
    tex.mapping = THREE.EquirectangularReflectionMapping;
    const pm = new THREE.PMREMGenerator(R), out = pm.fromEquirectangular(tex).texture;
    pm.dispose(); tex.dispose();
    return out;
  }

  function decalTexture() {
    const s = CFG.bench.decal.px;
    return canvasTexture(s, s, (c) => {
      const g = c.createRadialGradient(s / 2, s / 2, s * 0.15, s / 2, s / 2, s / 2);
      g.addColorStop(0, "rgba(0,0,0,1)"); g.addColorStop(1, "rgba(0,0,0,0)");
      c.fillStyle = g; c.fillRect(0, 0, s, s);
    });
  }

  // perfboard: brown phenolic with a grid of drilled holes
  function boardTexture() {
    const B = CFG.board, [bw, , bd] = B.size, w = B.px, h = Math.round(B.px * bd / bw), r = K.rng(3);
    return canvasTexture(w, h, (c) => {
      c.fillStyle = B.color; c.fillRect(0, 0, w, h);
      for (let i = 0; i < w * h * 0.002; i++) {
        c.fillStyle = `rgba(0,0,0,${B.speck * r()})`; c.fillRect(r() * w, r() * h, 2, 2);
      }
      const step = B.pitch / bw * w, rad = B.holeRadius / bw * w;
      c.fillStyle = B.hole;
      for (let x = step / 2; x < w; x += step) for (let y = step / 2; y < h; y += step) {
        c.beginPath(); c.arc(x, y, rad, 0, TAU); c.fill();
      }
    });
  }

  // ---------- builders ----------
  const mat = (color, rough, metal = 0, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, ...extra });
  function box(x, y, z, material) {                // a box spanning [x0, x1] x [y0, y1] x [z0, z1]
    const m = new THREE.Mesh(new THREE.BoxGeometry(x[1] - x[0], y[1] - y[0], z[1] - z[0]), material);
    m.position.set((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2);
    return m;
  }
  function decal(x, z, sx, sz, opacity) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: bench.decalTex, transparent: true, opacity, depthWrite: false }));
    m.rotation.x = -Math.PI / 2; m.position.set(x, 0.01, z); m.scale.set(sx, sz, 1);
    return m;
  }
  function tube(points, radius, color, segments = CFG.parts.wire.segments) {
    const curve = new THREE.CatmullRomCurve3(points);
    return new THREE.Mesh(new THREE.TubeGeometry(curve, segments, radius, CFG.parts.wire.radial), mat(color, 0.5));
  }

  // the body as a lathe along y, sampled evenly so its v coordinate runs straight along the length
  function resistorBody() {
    const Rs = CFG.resistor, pts = [];
    for (let i = 0; i <= Rs.points; i++) {
      const u = i / Rs.points, e = Math.min(u, 1 - u) * Rs.length;
      const k = Math.min(1, e / Rs.end), r = Rs.lead.radius + (Rs.radius - Rs.lead.radius) * Math.sqrt(1 - (1 - k) * (1 - k));
      pts.push(new THREE.Vector2(r, (u - 0.5) * Rs.length));
    }
    return new THREE.LatheGeometry(pts, Rs.radial);
  }
  const bandMaterials = {};
  function bandMaterial(bands) {
    const key = bands.join("-");
    if (bandMaterials[key]) return bandMaterials[key];
    const Rs = CFG.resistor, [w, h] = Rs.px;
    const map = canvasTexture(w, h, (c) => {
      c.fillStyle = Rs.body; c.fillRect(0, 0, w, h);
      bands.forEach((name, i) => {
        const a = Rs.bands.at[i];
        c.fillStyle = CFG.bandColors[name];
        c.fillRect(0, (1 - a - Rs.bands.width) * h, w, Rs.bands.width * h);   // v runs up the canvas
      });
    });
    return (bandMaterials[key] = mat(0xffffff, Rs.rough, 0, { map }));
  }
  // a resistor centred on its body, lying along x (first band on the left); its band centres are
  // kept in local x for labels
  function resistor(bands) {
    const Rs = CFG.resistor, g = new THREE.Group();
    const body = new THREE.Mesh(bench.resistorGeo, bandMaterial(bands));
    const lead = new THREE.Mesh(bench.leadGeo, bench.leadMat);
    body.rotation.z = lead.rotation.z = -Math.PI / 2;
    g.add(body, lead);
    g.userData.bandX = bands.map((_, i) => (Rs.bands.at[i] + Rs.bands.width / 2 - 0.5) * Rs.length);
    return g;
  }

  function makeScope(scene) {
    const S = CFG.scope, [w, h, d] = S.size, [cx, cy, cz] = S.at, front = cz + d / 2;
    const body = box([cx - w / 2, cx + w / 2], [cy - h / 2, cy + h / 2], [cz - d / 2, front], mat(S.color, S.rough, S.metal));
    const Sc = S.screen, [sw, sh] = Sc.size, sx = cx + Sc.at[0], sy = cy + Sc.at[1];
    const bezel = box([sx - sw / 2 - Sc.bezel, sx + sw / 2 + Sc.bezel], [sy - sh / 2 - Sc.bezel, sy + sh / 2 + Sc.bezel],
      [front, front + 0.3], mat(Sc.bezelColor, 0.4, 0.2));
    const canvas = document.createElement("canvas"); [canvas.width, canvas.height] = Sc.px;
    const map = new THREE.CanvasTexture(canvas); map.colorSpace = THREE.SRGBColorSpace;
    const face = new THREE.Mesh(new THREE.PlaneGeometry(sw, sh), new THREE.MeshBasicMaterial({ map, toneMapped: false }));
    face.position.set(sx, sy, front + 0.32);
    const Kn = S.knobs, knobMat = mat(Kn.color, 0.4, 0.3), parts = [body, bezel, face];
    for (const x of Kn.x) for (const y of Kn.y) {
      const k = new THREE.Mesh(new THREE.CylinderGeometry(Kn.radius, Kn.radius, Kn.depth, 24), knobMat);
      k.rotation.x = Math.PI / 2; k.position.set(cx + x, cy + y, front + Kn.depth / 2); parts.push(k);
    }
    const J = S.jacks, jackAt = J.at.map(([x, y]) => V([cx + x, cy + y, front + 0.2]));
    jackAt.forEach((p, i) => {
      const j = new THREE.Mesh(new THREE.CylinderGeometry(J.radius, J.radius, 0.4, 16), mat(J.colors[i], 0.4));
      j.rotation.x = Math.PI / 2; j.position.copy(p); parts.push(j);
    });
    // probe leads from the back of the board up to the jacks
    S.leads.from.forEach(([x, z], i) => {
      const a = V([x, CFG.board.size[1], z]), b = jackAt[i].clone().add(V([0, 0, 0.3]));
      const mid = a.clone().lerp(b, 0.5).add(V([0, -S.leads.sag, 1.2]));
      parts.push(tube([a, V([x, 0.6, z - 0.6]), mid, b], S.leads.radius, J.colors[i]));
    });
    scene.add(...parts, decal(cx, cz, w * 1.4, d * 1.4, CFG.bench.decal.opacity));
    return { canvas, map, center: V([sx, sy, front + 0.32]), size: [sw, sh] };
  }

  function makeBoard(scene) {
    const B = CFG.board, [bw, bt, bd] = B.size, P = CFG.parts;
    const board = new THREE.Mesh(new THREE.BoxGeometry(bw, bt, bd), [
      mat(0x5a3a1e, 0.8), mat(0x5a3a1e, 0.8), mat(0xffffff, B.rough, 0, { map: boardTexture() }), mat(0x5a3a1e, 0.8),
      mat(0x5a3a1e, 0.8), mat(0x5a3a1e, 0.8)]);
    board.position.y = bt / 2;
    const parts = [board, decal(0, 0, bw * B.decal, bd * B.decal, CFG.bench.decal.opacity)];
    const C = P.can, canMat = mat(C.color, 0.3, 0.85);
    for (const [x, z] of P.cans) {
      const can = new THREE.Mesh(new THREE.CylinderGeometry(C.radius, C.radius, C.height, 32), canMat);
      const lip = new THREE.Mesh(new THREE.CylinderGeometry(C.flange, C.flange, C.lip, 32), canMat);
      can.position.set(x, bt + C.lip + C.height / 2, z); lip.position.set(x, bt + C.lip / 2, z);
      parts.push(can, lip);
    }
    const Cp = P.cap, cap = new THREE.Mesh(new THREE.CapsuleGeometry(Cp.radius, Cp.length - 2 * Cp.radius, 8, 24), mat(Cp.color, 0.45));
    cap.rotation.z = Math.PI / 2; cap.position.set(Cp.at[0], bt + Cp.radius, Cp.at[1]);
    const capLead = new THREE.Mesh(bench.leadGeo, bench.leadMat);
    capLead.rotation.z = Math.PI / 2; capLead.position.copy(cap.position);
    parts.push(cap, capLead);
    for (const F of P.fixed) {
      const r = resistor(F.bands);
      r.position.set(F.at[0], bt + CFG.resistor.radius, F.at[1]); r.rotation.y = F.yaw; parts.push(r);
    }
    const Sl = CFG.slot, postMat = mat(Sl.color, 0.3, 0.85);
    for (const s of [-1, 1]) {
      const post = new THREE.Mesh(new THREE.CylinderGeometry(Sl.radius, Sl.radius, Sl.height, 16), postMat);
      post.position.set(Sl.at[0] + s * Sl.posts, bt + Sl.height / 2, Sl.at[2]); parts.push(post);
    }
    const Wr = P.wire;
    for (const wire of P.wires) parts.push(tube(wire.pts.map(([x, z]) => V([x, bt + Wr.lift, z])), Wr.radius, wire.color));
    scene.add(...parts);
    return V([Sl.at[0], bt + Sl.height - CFG.resistor.lead.radius * 2, Sl.at[2]]);   // where the resistor's axis rests
  }

  function makeTray(scene) {
    const T = CFG.tray, [w, h, d] = T.size, [cx, , cz] = T.at, t = T.wall, m = mat(T.color, T.rough, T.metal);
    const X = [cx - w / 2, cx + w / 2], Z = [cz - d / 2, cz + d / 2];
    scene.add(box(X, [0, t], Z, m), box(X, [0, h], [Z[0], Z[0] + t], m), box(X, [0, h], [Z[1] - t, Z[1]], m),
      box([X[0], X[0] + t], [0, h], Z, m), box([X[1] - t, X[1]], [0, h], Z, m), decal(cx, cz, w * 1.4, d * 1.4, CFG.bench.decal.opacity));
    const r = K.rng(T.seed), loose = [];
    for (let i = 0; i < T.count; i++) {
      const res = resistor(T.mix[Math.floor(r() * T.mix.length)]);
      res.position.set(cx + (r() * 2 - 1) * (w / 2 - T.margin[0]), K.lerp(T.lift[0], T.lift[1], r()), cz + (r() * 2 - 1) * (d / 2 - T.margin[1]));
      res.rotation.set((r() - 0.5) * T.tilt, r() * TAU, (r() - 0.5) * T.tilt);
      loose.push(res);
    }
    scene.add(...loose);
    const G = T.grab;
    return { home: V([cx + G.at[0], G.at[1], cz + G.at[2]]), yaw: G.yaw };
  }

  function makeBench() {
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(CFG.background); scene.environment = env;
    const Li = CFG.light, key = new THREE.DirectionalLight(0xffffff, Li.power), fill = new THREE.DirectionalLight(0xffffff, Li.fillPower);
    key.position.set(...Li.key); fill.position.set(...Li.fill);
    scene.add(key, fill, new THREE.HemisphereLight(Li.sky, Li.ground, Li.ambient));
    const Bn = CFG.bench, top = new THREE.Mesh(new THREE.PlaneGeometry(Bn.size, Bn.size), mat(Bn.color, Bn.rough));
    top.rotation.x = -Math.PI / 2; scene.add(top);
    return scene;
  }

  // a heart from two lobes and a point, extruded with a rounded rim, centred and scaled to `size`
  function heartGeometry() {
    const H = CFG.heart, s = new THREE.Shape();
    s.moveTo(5, 5); s.bezierCurveTo(5, 5, 4, 0, 0, 0); s.bezierCurveTo(-6, 0, -6, 7, -6, 7);
    s.bezierCurveTo(-6, 11, -3, 15.4, 5, 19); s.bezierCurveTo(12, 15.4, 16, 11, 16, 7);
    s.bezierCurveTo(16, 7, 16, 0, 10, 0); s.bezierCurveTo(7, 0, 5, 5, 5, 5);
    const g = new THREE.ExtrudeGeometry(s, { depth: H.depth * 22, bevelEnabled: true, bevelThickness: H.bevel * 22,
      bevelSize: H.bevel * 16, bevelSegments: 8, curveSegments: H.curve });
    g.rotateZ(Math.PI); g.center();
    g.computeBoundingBox();
    const span = g.boundingBox.max.x - g.boundingBox.min.x;
    g.scale(H.size / span, H.size / span, H.size / span);
    g.computeVertexNormals();
    return g;
  }

  // a pacemaker can: a flat disc with rounded rims (a lathe of a stadium), facing the camera
  function canGeometry() {
    const C = CFG.heart.can, r = C.radius, h = C.thick / 2, e = Math.min(C.edge, h), pts = [new THREE.Vector2(0, -h)];
    for (let i = 0; i <= 12; i++) {
      const a = -Math.PI / 2 + (i / 12) * Math.PI;
      pts.push(new THREE.Vector2(r - e + e * Math.cos(a), (h - e) * Math.sign(Math.sin(a)) + e * Math.sin(a)));
    }
    pts.push(new THREE.Vector2(0, h));
    const g = new THREE.LatheGeometry(pts, 64); g.rotateX(Math.PI / 2);
    return g;
  }

  function makeHeart() {
    const H = CFG.heart, scene = new THREE.Scene();
    scene.background = new THREE.Color(H.backdrop); scene.environment = env;
    const Li = CFG.light, key = new THREE.DirectionalLight(0xffffff, Li.power), fill = new THREE.DirectionalLight(0xffd0d0, Li.fillPower);
    key.position.set(...Li.key); fill.position.set(...Li.fill);
    scene.add(key, fill, new THREE.HemisphereLight(Li.sky, Li.ground, Li.ambient));
    const material = new THREE.MeshPhysicalMaterial({ color: H.color, roughness: H.rough, clearcoat: H.clearcoat,
      clearcoatRoughness: H.clearcoatRough, emissive: H.sheen, emissiveIntensity: 0 });
    const body = new THREE.Mesh(heartGeometry(), material);
    body.position.set(...H.at);
    const glow = SPACE.glow(H.glow, 1.6);
    glow.position.set(H.at[0], H.at[1], H.at[2] - 2); glow.scale.setScalar(H.glowSize); glow.material.opacity = H.glowOpacity;
    const Ld = H.lead, leadMat = mat(Ld.color, 0.45), leads = {};
    const pts = { wire: [...Ld.tail, ...Ld.can], can: Ld.can };
    for (const name of ["wire", "can"]) {
      const path = new THREE.CatmullRomCurve3(pts[name].map(p => V(p)));
      leads[name] = { path, mesh: new THREE.Mesh(new THREE.TubeGeometry(path, 80, Ld.radius, 12), leadMat) };
      scene.add(leads[name].mesh);
    }
    const spark = SPACE.glow(Ld.glow, 1.4); spark.scale.setScalar(Ld.glowSize); spark.material.opacity = 0;
    const C = H.can, can = new THREE.Group(), Hd = C.header;
    const header = new THREE.Mesh(new THREE.BoxGeometry(...Hd.size), mat(Hd.color, 0.25, 0, { transparent: true, opacity: Hd.opacity }));
    header.position.y = C.radius - Hd.size[1] * 0.3;
    can.add(new THREE.Mesh(canGeometry(), mat(C.color, C.rough, C.metal)), header);
    scene.add(glow, body, spark, can);
    return { scene, body, material, glow, leads, spark, can };
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data; L = data.labels;
    let scene;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.1, far: 2000 }));
    R.setClearColor(0x000000, 0);
    env = environment();
    bench = { scene: makeBench(), decalTex: decalTexture(), resistorGeo: resistorBody(),
              leadGeo: new THREE.CylinderGeometry(CFG.resistor.lead.radius, CFG.resistor.lead.radius, CFG.resistor.lead.length, 8),
              leadMat: mat(CFG.resistor.lead.color, 0.3, 0.9) };
    bench.rest = makeBoard(bench.scene);
    bench.tray = makeTray(bench.scene);
    screen = makeScope(bench.scene);
    bench.needed = resistor(D.bands.needed); bench.grabbed = resistor(D.bands.grabbed);
    bench.scene.add(bench.needed, bench.grabbed);
    heart = makeHeart();
  };

  // ---------- camera ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const S = CFG.shot;
  function orbit(s) {                              // camera on a sphere round s.at, its up vector tangent to the sphere
    const cp = Math.cos(s.pitch), sp = Math.sin(s.pitch), sy = Math.sin(s.yaw), cy = Math.cos(s.yaw);
    camera.position.set(s.at[0] + s.dist * sy * cp, s.at[1] + s.dist * sp, s.at[2] + s.dist * cy * cp);
    camera.up.set(-sy * sp, cp, -cy * sp); camera.lookAt(...s.at);
    SPACE.clip(camera, s.dist * 0.02, s.dist * 40);
    camera.updateMatrixWorld();
  }
  function mix(a, b, p) {
    return { at: a.at.map((v, i) => K.lerp(v, b.at[i], p)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)),
             yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) };
  }
  const glide = (a, b, p) => orbit(mix(a, b, K.ease(p)));


  // ---------- the bench's moving parts ----------
  // where each loose resistor is: "tray" (the grabbed one still in the box), "compare", or "slot"
  // with a blend p between two of them; the needed one only shows in the comparison
  const placeAt = {
    tray: () => ({ p: bench.tray.home, yaw: bench.tray.yaw }),
    compare: () => ({ p: V(CFG.compare.grabbed), yaw: CFG.compare.yaw }),
    slot: () => ({ p: bench.rest, yaw: 0 }),
    drop: () => ({ p: bench.rest.clone().add(V([0, CFG.fly.drop, 0])), yaw: 0 }),
  };
  function setGrabbed(from, to, p, T = 0) {
    const a = placeAt[from](), b = placeAt[to](), q = K.ease(p);
    const pos = a.p.clone().lerp(b.p, q);
    pos.y += (from === to || from === "drop" ? 0 : CFG.fly.arc) * Math.sin(Math.PI * q);
    bench.grabbed.position.copy(pos);
    const floating = (to === "compare" ? q : from === "compare" ? 1 - q : 0), C = CFG.compare;
    bench.grabbed.position.y += C.bob * Math.sin(TAU * C.hz * T) * floating;
    bench.grabbed.rotation.set(0, K.lerp(a.yaw, b.yaw, q), 0);
  }
  function setNeeded(show, T = 0) {
    bench.needed.visible = show > 0;
    const C = CFG.compare;
    bench.needed.position.set(C.needed[0], C.needed[1] - C.rise * (1 - K.easeBack(show)) + C.bob * Math.sin(TAU * C.hz * T + 1), C.needed[2]);
    bench.needed.scale.setScalar(Math.max(1e-3, show));
    bench.needed.rotation.set(0, C.yaw, 0);
  }
  const benchFrame = () => R.render(bench.scene, camera);

  // ---------- the oscilloscope ----------
  // sweep: the beam crosses the screen every `span` seconds from `origin`; the trace shows what it
  // drew in the last pass, with a small gap just ahead of the beam. Returns the [from, to] times of
  // each stretch on screen, with the pass it belongs to.
  function sweep(now, origin, span) {
    const from = Math.max(origin, now - span * (1 - CFG.trace.gap)), out = [];
    for (let k = Math.floor((from - origin) / span); origin + k * span < now; k++) {
      const a = Math.max(from, origin + k * span), b = Math.min(now, origin + (k + 1) * span);
      if (b > a) out.push({ a, b, pass: k });
    }
    return out;
  }
  const sweepX = (tt, origin, span, pass, w) => ((tt - origin) / span - pass) * w;

  // a heart-sound recording: two short bursts per beat ("lub", "dub")
  function heartSound(tt) {
    const Sn = CFG.trace.sound, p = ((tt % Sn.cycle) + Sn.cycle) % Sn.cycle;
    let y = 0;
    for (const [start, len, gain] of Sn.bursts) {
      const k = (p - start) / len;
      if (k > 0 && k < 1) y += gain * Math.sin(Math.PI * k) * Math.sin(TAU * Sn.hz * tt) * (0.75 + 0.25 * K.vnoise(tt * 90, 1, 2));
    }
    return y;
  }
  // pulses: times of every pulse since `first`, period apart, up to now
  function pulseTimes(first, now) {
    const out = [];
    for (let k = 0; first + k * D.pauseS <= now; k++) out.push(first + k * D.pauseS);
    return out;
  }

  // draws the screen. mode: "off", "sound" or "pulse"; origin: when the sweep started
  function scope({ mode = "off", now = 0, origin = 0, first = 0 }) {
    const Tr = CFG.trace, c = screen.canvas.getContext("2d"), w = screen.canvas.width, h = screen.canvas.height;
    c.fillStyle = Tr.bg; c.fillRect(0, 0, w, h);
    const [nx, ny] = Tr.divs;
    c.lineWidth = 1.5;
    for (let i = 1; i < nx; i++) { c.strokeStyle = i === nx / 2 ? Tr.axis : Tr.grid; c.beginPath(); c.moveTo(i * w / nx, 0); c.lineTo(i * w / nx, h); c.stroke(); }
    for (let j = 1; j < ny; j++) { c.strokeStyle = j === ny / 2 ? Tr.axis : Tr.grid; c.beginPath(); c.moveTo(0, j * h / ny); c.lineTo(w, j * h / ny); c.stroke(); }
    const mid = h * (0.5 - Tr.base), yOf = v => mid - v * Tr.amp * h;
    const stroke = (pts, alpha) => {
      if (pts.length < 2) return;
      c.save(); c.globalAlpha = alpha; c.strokeStyle = Tr.color; c.lineWidth = Tr.width; c.lineJoin = c.lineCap = "round";
      c.shadowColor = Tr.color; c.shadowBlur = Tr.glow;
      c.beginPath(); c.moveTo(...pts[0]); for (const p of pts.slice(1)) c.lineTo(...p); c.stroke(); c.restore();
    };
    if (mode === "sound") {
      const Sn = Tr.sound;
      for (const s of sweep(now, origin, Sn.span)) {
        const pts = [];
        for (let tt = s.a; tt <= s.b; tt += Sn.step) pts.push([sweepX(tt, origin, Sn.span, s.pass, w), yOf(heartSound(tt))]);
        stroke(pts, 1);
      }
    } else if (mode === "pulse") {
      const Pu = Tr.pulse, wide = Math.max(Tr.minPulsePx, D.pulseMs / 1000 / Pu.span * w);
      for (const s of sweep(now, origin, Pu.span)) {
        const pts = [[sweepX(s.a, origin, Pu.span, s.pass, w), yOf(0)]];
        for (const tp of pulseTimes(first, s.b).filter(tp => tp >= s.a)) {
          const x = sweepX(tp, origin, Pu.span, s.pass, w);
          pts.push([x, yOf(0)], [x, yOf(Pu.height)], [x + wide, yOf(Pu.height)], [x + wide, yOf(0)]);
        }
        pts.push([sweepX(s.b, origin, Pu.span, s.pass, w), yOf(0)]);
        stroke(pts, 1);
      }
    }
    screen.map.needsUpdate = true;
  }
  // a point on the screen (u across from the left, v up from the bottom, both 0..1) in the world
  function screenPoint(u, v) {
    const [sw, sh] = screen.size;
    return screen.center.clone().add(V([(u - 0.5) * sw, (v - 0.5) * sh, 0]));
  }
  // where a pulse at time tp sits on the screen now (null when it is not on it)
  function pulseOnScreen(tp, now, origin, v) {
    const span = CFG.trace.pulse.span;
    for (const s of sweep(now, origin, span)) {
      if (tp >= s.a && tp <= s.b) return screenPoint(sweepX(tp, origin, span, s.pass, 1), v);
    }
    return null;
  }
  const pulseTop = () => 0.5 - CFG.trace.base + CFG.trace.amp * CFG.trace.pulse.height;

  // ---------- the heart's stage ----------
  // pulses: times the heart is driven; the heart squeezes and flushes after each, a spark runs down the lead before it
  function heartFrame(t, { pulses = [], can = 0, lead = "can", T = 0 }) {
    const H = CFG.heart, Ld = H.lead;
    let squeeze = 0, flash = 0, sparkAt = -1;
    for (const tp of pulses) {
      const k = (t - tp) / H.beat;
      if (k >= 0 && k <= 1) { squeeze = Math.max(squeeze, Math.sin(Math.PI * k)); flash = Math.max(flash, 1 - k); }
      const u = 1 - (tp - t) / Ld.travel;
      if (u >= 0 && u <= 1) sparkAt = u;
    }
    const s = 1 - H.squeeze * squeeze;
    heart.body.scale.set(s, s * (1 - 0.3 * H.squeeze * squeeze), s);
    heart.material.emissiveIntensity = H.flash * flash;
    heart.glow.material.opacity = H.glowOpacity * (0.6 + 0.4 * flash);
    for (const [name, l] of Object.entries(heart.leads)) l.mesh.visible = name === lead;
    heart.spark.material.opacity = sparkAt >= 0 ? 1 : 0;
    if (sparkAt >= 0) heart.spark.position.copy(heart.leads[lead].path.getPointAt(sparkAt));
    const C = H.can, q = K.ease(can);
    heart.can.visible = can > 0;
    heart.can.position.copy(V(C.from).lerp(V(C.at), q));
    heart.can.rotation.set(0, 0.25 + 0.05 * Math.sin(T * 0.7), 0);
    R.render(heart.scene, camera);
  }

  // ---------- 2D drawing over the picture ----------
  function dip(alpha) {
    if (alpha <= 0) return;
    const c = K.ctx; c.save(); c.globalAlpha = Math.min(1, alpha); c.fillStyle = "#000"; c.fillRect(0, 0, K.W, K.H); c.restore();
  }
  const fadeIn = t => 1 - K.seg(t, 0, CFG.dip);
  const dipAround = (t, tc) => 1 - K.seg(Math.abs(t - tc), 0, CFG.dip);
  const inside = (x, half = 0) => K.clamp(x, CFG.edge + half, K.W - CFG.edge - half);
  const kicker = (str, alpha) => K.pill(str, K.W / 2, CFG.kickerY, { alpha, font: "label" });
  function stat(value, label, alpha) {
    K.text(value, K.W / 2, CFG.statY, { font: "stat", color: "highlight", alpha });
    if (label) K.text(label, K.W / 2, CFG.statY + CFG.statLabelGap, { font: "label", alpha });
  }
  // a label with a leader line to a 3D point; side: -1 puts the text left of it, lift: px above it
  function tag(str, v, alpha, { side = 1, lift = CFG.tagLift, reach = CFG.tagReach, color = "text", font = "label" } = {}) {
    if (alpha <= 0) return;
    const [x, y] = project(v), lx = inside(x + side * reach, K.measure(str, font) / 2), ly = y - lift;
    K.leader(x, y, K.lerp(x, lx, 0.8), ly + Math.sign(lift) * 34, alpha);
    K.text(str, lx, ly, { font, color, alpha });
  }
  function ring(x, y, alpha, t, color = "highlight") {
    if (alpha <= 0) return;
    const G = CFG.ring, c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color); c.lineWidth = G.width;
    c.beginPath(); c.arc(x, y, G.radius + G.pulse * Math.sin(t * TAU), 0, TAU); c.stroke(); c.restore();
  }
  // a measuring bracket over two screen points, its label above the middle
  function bracket(a, b, text, alpha, { color = "highlight" } = {}) {
    if (alpha <= 0) return;
    const B = CFG.bracket, c = K.ctx, y = Math.min(a[1], b[1]) - B.gap;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color); c.lineWidth = B.width; c.lineCap = "round";
    c.beginPath(); c.moveTo(a[0], y); c.lineTo(b[0], y);
    for (const x of [a[0], b[0]]) { c.moveTo(x, y - B.tick); c.lineTo(x, y + B.tick); }
    c.stroke(); c.restore();
    K.pill(text, (a[0] + b[0]) / 2, y - B.gap - 20, { alpha, color, font: "label" });
  }
  // a pill with a line struck through it
  function struck(str, x, y, alpha, strike) {
    if (alpha <= 0) return;
    K.pill(str, x, y, { alpha, color: "label", font: "label" });
    if (strike <= 0) return;
    const St = CFG.strike, half = K.measure(str, "label") / 2 + St.over, c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = St.width; c.lineCap = "round";
    c.beginPath(); c.moveTo(x - half, y); c.lineTo(x - half + 2 * half * K.easeOut(strike), y); c.stroke(); c.restore();
  }
  const ohms = n => `${fmt(n)} ${L.ohm}`;
  const bandPoint = (res, i) => res.localToWorld(V([res.userData.bandX[i], 0, 0]));

  // ---------- scenes ----------
  window.SCENES = {
    // The wrong part should make your circuit fail. But in 1956, that is how one began to beat like a heart.
    hook(t, sc, T) {
      const tb = at(sc, "But", 2.6), ty = at(sc, "1956,", 3.0), tbeat = at(sc, "beat", 5.2);
      if (t < tb) glide(S.tray, S.trayNear, K.seg(t, 0, tb));
      else glide(S.wide, S.scopeNear, K.seg(t, tb, sc.duration + 1));
      setNeeded(0);
      if (t < tb) {
        setGrabbed("tray", "tray", 0);
        bench.grabbed.position.y += CFG.hookLift.height * K.easeOut(K.seg(t, 0.4, 0.4 + CFG.hookLift.time));
      } else setGrabbed("slot", "slot", 0);
      scope(t < tb ? { mode: "off" } : { mode: "pulse", now: t, origin: tb, first: tb + 0.3 });
      benchFrame();
      kicker(`${D.year}`, K.seg(t, ty - 0.15, ty + 0.2));
      if (t < tb) {
        bench.grabbed.updateMatrixWorld();
        const [x, y] = project(bench.grabbed.position);
        const a = K.seg(t, 0.3, 0.6);
        ring(x, y, a, t);
        K.pill(L.wrongPart, x, y - CFG.ring.radius - 50, { alpha: a, color: "highlight", font: "label" });
      }
      const beat = K.seg(t, tbeat - 0.2, tbeat + 0.2);
      if (beat > 0) {
        const tp = pulseTimes(tb + 0.3, t).pop(), p = tp != null ? pulseOnScreen(tp, t, tb, pulseTop()) : null;
        if (p) ring(...project(p), beat * Math.max(0, 1 - (t - tp) / 0.8), t);
      }
    },

    // Wilson Greatbatch was building a circuit to record heart sounds.
    setup(t, sc, T) {
      const tc = at(sc, "circuit", 1.6), tr = at(sc, "record", 2.6);
      glide(S.board, S.boardScope, K.seg(t, 0, sc.duration));
      setNeeded(0); setGrabbed("tray", "tray", 0);
      scope({ mode: "sound", now: T, origin: T - t });
      benchFrame();
      const rec = K.seg(t, tr - 0.1, tr + 0.25);
      tag(L.recorder, screenPoint(0.5, 0.95), rec, { side: 0, lift: 110 });
      const [x, y] = project(bench.rest);
      ring(x, y, K.seg(t, tc - 0.1, tc + 0.2) * (1 - K.seg(t, tr - 0.2, tr + 0.1)), t);
      dip(fadeIn(t));
    },

    // It needed a 10,000 ohm resistor. He grabbed 1 million ohms, 100 times too much.
    needed(t, sc, T) {
      const tn = at(sc, "10,000", 0.6), tg = at(sc, "grabbed", 2.8), tm = at(sc, "million", 3.4), t100 = at(sc, "100", 4.6);
      const shown = Math.max(CFG.compare.minGlide, tn - 0.3);   // the camera settles before the needed one appears
      glide(S.tray, S.compare, K.seg(t, 0, shown));
      setNeeded(K.seg(t, shown, shown + CFG.compare.settle), T);
      setGrabbed("tray", "compare", K.seg(t, tg - 0.1, tg + CFG.fly.time), T);
      scope({ mode: "sound", now: T, origin: 0 });
      benchFrame();
      bench.needed.updateMatrixWorld(); bench.grabbed.updateMatrixWorld();
      const na = K.seg(t, Math.max(shown, tn - 0.1), tn + 0.3), ga = K.seg(t, tm - 0.2, tm + 0.2);
      const [nx, ny] = project(bench.needed.position), [gx, gy] = project(bench.grabbed.position);
      const gap = CFG.compare.labelGap;
      const need = `${L.needed}: ${ohms(D.neededOhms)}`, got = `${L.grabbed}: ${ohms(D.grabbedOhms)}`;
      K.pill(need, inside(nx, K.measure(need, "label") / 2), ny - gap, { alpha: na, font: "label" });
      K.pill(got, inside(gx, K.measure(got, "label") / 2), gy + gap, { alpha: ga, font: "label", color: "highlight" });
      stat(`${L.times}${fmt(D.grabbedOhms / D.neededOhms)}`, null, K.seg(t, t100 - 0.15, t100 + 0.2));
      dip(fadeIn(t));
    },

    // Just 1 stripe was different, green, not orange. He never noticed.
    stripe(t, sc, T) {
      const ts = at(sc, "stripe", 0.4), tg = at(sc, "green,", 1.6), to = at(sc, "orange.", 2.3), tv = at(sc, "never", 3.2);
      const cut = tv - 0.2, before = t < cut;
      if (before) glide(S.compare, S.bands, K.seg(t, 0, ts + 0.6));
      else glide(S.slotHigh, S.slot, K.seg(t, cut, sc.duration));
      setNeeded(before ? 1 : 0, T);
      if (before) setGrabbed("compare", "compare", 1, T);
      else setGrabbed("drop", "slot", K.seg(t, cut, cut + CFG.fly.dropTime));
      scope({ mode: "sound", now: T, origin: 0 });
      benchFrame();
      bench.needed.updateMatrixWorld(); bench.grabbed.updateMatrixWorld();
      const third = D.bands.grabbed.length - 1, show = K.seg(t, ts - 0.1, ts + 0.2) * (1 - K.seg(t, cut - 0.3, cut));
      const [nx, ny] = project(bandPoint(bench.needed, third)), [gx, gy] = project(bandPoint(bench.grabbed, third));
      ring(gx, gy, show * K.seg(t, ts, tg + 0.1), t);
      ring(nx, ny, show * K.seg(t, to - 0.2, to + 0.1), t, "text");
      const gap = CFG.ring.radius + CFG.compare.labelGap / 2;
      K.pill(D.bands.grabbed[third], gx, gy - gap, { alpha: show * K.seg(t, tg - 0.1, tg + 0.2), font: "label", color: "highlight" });
      K.pill(D.bands.needed[third], nx, ny - gap, { alpha: show * K.seg(t, to - 0.1, to + 0.2), font: "label" });
      dip(dipAround(t, cut));
    },

    // He switched it on: a 1.8 millisecond pulse, then 1 second of quiet, then another.
    pulse(t, sc, T) {
      const ton = at(sc, "on:", 0.8), t18 = at(sc, "1.8", 1.3), tq = at(sc, "1", 2.8), ta = at(sc, "another.", 4.6);
      glide(S.slot, S.screen, K.seg(t, 0, ton + 0.2));
      setNeeded(0); setGrabbed("slot", "slot", 0);
      const origin = ton, first = Math.max(ton + 0.2, t18 - 0.1);
      scope(t < ton ? { mode: "off" } : { mode: "pulse", now: t, origin, first });
      benchFrame();
      const p1 = pulseOnScreen(first, t, origin, pulseTop()), p2 = pulseOnScreen(first + D.pauseS, t, origin, pulseTop());
      if (p1) {
        const a = K.seg(t, t18 - 0.05, t18 + 0.25) * (1 - K.seg(t, tq - 0.3, tq));
        tag(`${D.pulseMs} ${L.ms} ${L.pulse}`, p1, a, { side: 0, lift: 150 });
      }
      if (p1 && p2) {
        const a = K.seg(t, tq - 0.1, tq + 0.25) * (1 - K.seg(t, ta - 0.2, ta + 0.1));
        bracket(project(p1), project(p2), `${D.pauseS} ${L.s} ${L.quiet}`, a);
      }
      const last = pulseTimes(first, t).pop(), pa = last != null ? pulseOnScreen(last, t, origin, pulseTop()) : null;
      if (pa) ring(...project(pa), K.seg(t, ta - 0.1, ta + 0.2), t);
    },

    // He saw that beat could drive a heart, not just record one.
    drive(t, sc, T) {
      const td = at(sc, "drive", 1.2), tr = at(sc, "record", 2.6);
      glide(S.heart, S.heart, 0);
      heartFrame(t, { pulses: pulseTimes(CFG.heart.firstBeat, sc.duration + 1), lead: "wire", T });
      const top = project(V(CFG.heart.at))[1] - CFG.driveLift;
      K.pill(L.drive, K.W / 2, top, { alpha: K.seg(t, td - 0.1, td + 0.2), color: "highlight", font: "label" });
      struck(L.record, K.W / 2, top - CFG.lineGap, K.seg(t, tr - 0.1, tr + 0.2), K.seg(t, tr + 0.1, tr + 0.5));
      dip(fadeIn(t));
    },

    // In 1960, his pacemaker went into a 77-year-old man, who lived 18 more months.
    implant(t, sc, T) {
      const ty = at(sc, "1960,", 0.3), tp = at(sc, "pacemaker", 1.0), t77 = at(sc, "77-year-old", 2.4), t18 = at(sc, "18", 4.6);
      glide(S.heart, S.heartWide, K.seg(t, 0, tp + 0.4));
      const pulses = pulseTimes(CFG.heart.firstBeat, sc.duration + 1);
      const can = K.seg(t, tp - 0.3, tp - 0.3 + CFG.heart.can.slide);
      heartFrame(t, { pulses, can, lead: can < 1 ? "wire" : "can", T });
      kicker(`${D.implantYear}`, K.seg(t, ty - 0.15, ty + 0.2));
      heart.can.updateMatrixWorld();
      tag(L.pacemaker, heart.can.position, K.seg(t, tp + 0.2, tp + 0.5) * (1 - K.seg(t, t77 - 0.4, t77 - 0.1)), { side: 1, lift: 40, reach: 300 });
      const sx = K.W * CFG.side.x, sy = K.H * CFG.side.y;
      K.pill(`${D.patientAge} ${L.yearsOld}`, inside(sx), sy, { alpha: K.seg(t, t77 - 0.1, t77 + 0.2), font: "label" });
      K.pill(`+${D.monthsLived} ${L.moreMonths}`, inside(sx, 150), sy + CFG.lineGap, { alpha: K.seg(t, t18 - 0.1, t18 + 0.2), font: "label", color: "highlight" });
    },

    // Now about 1 million are implanted every year. Lucky, because
    loop(t, sc, T) {
      const tm = at(sc, "million", 0.8), tl = at(sc, "Lucky,", 2.8), cut = tl - 0.05;
      if (t >= cut) {                              // the hook's first frame, so the video runs on into it
        orbit(S.tray); setNeeded(0); setGrabbed("tray", "tray", 0); scope({ mode: "off" });
        benchFrame();
        return;
      }
      glide(S.heartWide, S.heartFar, K.seg(t, 0, cut));
      const pulses = pulseTimes(CFG.heart.firstBeat, sc.duration + 1);
      heartFrame(t, { pulses, can: 1, T });
      stat(`${L.approx}${fmt(D.perYear)}`, L.perYear, K.seg(t, tm - 0.3, tm + 0.1));
    },
  };
})();
