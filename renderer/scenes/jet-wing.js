// 3D overlay for "how a jumbo jet's wing holds it up": a generic four-engine jet (no markings) over
// drifting clouds, and a slice of its wing in a dark tunnel where the airflow is computed, not drawn
// by hand: ideal (potential) flow round a Joukowski airfoil, with the Kutta condition fixing the
// circulation. Smoke pulses show the top air reaching the back edge first, streamlines show the air
// leaving heading down, and a pressure field shows low pressure above and higher below. Weight, wing
// area and air pressure come from topic.json data (1 world unit = 1 m on the jet); the model, the
// airfoil, framing and look live in CFG. Real footage, where a scene asks for it, plays under the
// drawing. No shadow maps, no heavy geometry: CI renders on a software GPU.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    sky: { size: [4, 512], stops: [[0, "#1d5596"], [0.6, "#6aa2d6"], [1, "#d3e4f1"]] },
    tunnel: { size: [4, 512], stops: [[0, "#07101d"], [1, "#11233b"]] },
    dip: { color: "#0a1526", half: 0.22 },        // the cut between the jet and the tunnel (s each way)
    light: { sun: [-0.35, 1, -0.55], sunPower: 2.3, fill: [0.5, -0.4, 0.6], fillPower: 0.45,
             sky: 0xd4e6ff, ground: 0x7a8490, hemi: 1.1 },
    // the jet in its own frame: nose toward +x, up +y, left wing toward +z; lengths in m
    jet: {
      length: 70.7, radius: 3.25, nose: 9, tail: 17, tailTip: 0.12, stations: 56, around: 32,
      body: 0xf2f4f7, wingColor: 0xd2d8e0, engine: 0xe3e6ea, intake: 0x13171c, window: 0x1b2530, rough: 0.45,
      windows: { from: 25, to: -18, pitch: 1.0, height: 0.3, size: [0.34, 0.44, 0.1] },
      profile: 14,                                 // points along each surface of a wing section
      camber: [0.02, 0.4],                         // NACA-style camber and where it peaks (share of chord)
      wing: { le: [9, -1.8], chord: 15, thick: 0.11, span: 32.2, sweepDeg: 37.5, dihedralDeg: 7, tipChord: 4, tipThick: 0.09 },
      stab: { le: [-24.5, 0.9], chord: 9, thick: 0.1, span: 11, sweepDeg: 37, dihedralDeg: 7, tipChord: 3, tipThick: 0.08 },
      fin: { le: [-20.5, 2.6], chord: 12, thick: 0.1, height: 10.5, sweepDeg: 45, tipChord: 4, tipThick: 0.08 },
      engines: { spans: [11.8, 21.3], ahead: 3.6, below: 2.1, radius: [1.35, 1.05], length: 6.5, intake: 1.12,
                 pylon: [4.2, 1.6, 0.45], segments: 28 },
      slice: 18,                                   // span (m) where the wing is cut open
      wingGlow: 0.85,                              // how far the wing turns to the highlight colour when its area is shown
    },
    clouds: { count: 34, y: -150, area: [1600, 1000], size: [80, 180], px: 256, puffs: 16, seed: 9, speed: 55, opacity: 0.85 },
    streaks: { count: 60, box: [170, 60, 90], length: 18, speed: 130, width: 0.3, color: 0xffffff, opacity: 0.45, seed: 3 },
    downwash: { rows: 10, per: 4, run: 70, length: 12, speed: 50, angleDeg: 16, width: 0.35, color: 0xdff3ff, opacity: 0.8, seed: 5 },
    climbDeg: { hook: 8, gap: 2, follow: 6 },
    // the tunnel's wing slice: a Joukowski airfoil (circle centre mu, through zeta = 1), world x along
    // the flow, chord about 4 units; depth: how far the slab runs back from its cut face
    airfoil: { mu: [-0.09, 0.1], aoaDeg: 6, points: 180, depth: 3.4, face: 0xb7c3d2, side: 0xd3dae3, rough: 0.5 },
    // seeds start at x = start across `spread` (y); traced in flow time (U = 1) and shown `speed` times faster
    flow: { start: -6.6, end: 9.2, seeds: 73, spread: [-4.4, 4.4], dt: 0.02, maxT: 30, step: 0.004, speed: 1.6,
            every: 4, width: 3, alpha: 0.5, dotGap: 0.5, dot: 5, decimate: 3 },
    field: { size: [26, 36], low: [0.3, 0.72, 1.0], high: [1.0, 0.55, 0.2], gain: 0.55, max: 0.62 },
    pulse: { ahead: 1.4, width: 5, dot: 7, near: 0.8, label: [1.3, 1.1, 170] },   // label: tunnel units left of / off the back edge, px left   // ahead: chords before the nose a pulse is shown from
    myth: { dot: 15, ghost: [10, 10], arrive: 0.5 },   // arrive: s after "bottom" the two parcels reach the back edge
    angle: { wind: 0.6, gap: 0.2, label: 0.5, airLift: 0.4 },   // tunnel units
    // camera poses: aim point, dist, yaw (radians round from +z) and pitch (radians up)
    pose: {
      hookWide: { at: [-6, 4, 0], dist: 175, yaw: 2.15, pitch: -0.12 },
      hookPush: { at: [-6, 0, -14], dist: 110, yaw: 2.45, pitch: 0.4 },
      wing: { at: [-6, 0, -18], dist: 62, yaw: 2.55, pitch: 0.9 },
      tunnelTurn: { at: [0.2, -0.6, -1.4], dist: 17, yaw: -0.6, pitch: 0.32 },
      tunnel: { at: [0, -1.2, 0], dist: 18, yaw: -0.06, pitch: 0.03 },
      tunnelWide: { at: [0.1, -1.3, 0], dist: 20, yaw: -0.08, pitch: 0.03 },
      tunnelLow: { at: [0.5, 0.7, 0], dist: 21.5, yaw: -0.08, pitch: 0.03 },
      lift: { at: [-4, 2, 0], dist: 178, yaw: -2.05, pitch: 0.62 },
      follow: { at: [-14, 0, 0], dist: 135, yaw: -2.25, pitch: 0.2 },
      followEnd: { at: [-6, 0, 0], dist: 165, yaw: -2.45, pitch: 0.24 },
    },
    arrow: { width: 10, head: 30 },
    weightArrow: { length: 230, label: 60 },
    liftArrows: { span: [0.15, 0.95], chord: 0.45, rows: 5, length: 150, rise: 40, hz: 1.3, width: 7, head: 22 },
    bend: { airLength: 180, liftLength: 260 },
    stat: { y: 300, labelGap: 110 },
    bar: { y: 520, width: 760, height: 46, labelGap: 58 },
    pills: { y: 250, pressureLift: 2.0 },        // pressureLift: tunnel units above/below the slice for the labels
    followY: 0.14,
    edge: 80, labelReach: 170,
  };
  let K, D, R, camera, bgCamera;
  const sets = {};                               // jet and tunnel: { scene, bg }
  let jet, wingMaterial, clouds, streaks, downwash, flow, slab, field;
  const { V } = SPACE;
  const TAU = Math.PI * 2;
  const rad = deg => (deg * Math.PI) / 180;
  const fmt = n => n.toLocaleString("en-US");

  // ---------- complex numbers [re, im] ----------
  const cx = {
    add: (a, b) => [a[0] + b[0], a[1] + b[1]],
    sub: (a, b) => [a[0] - b[0], a[1] - b[1]],
    mul: (a, b) => [a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]],
    div: (a, b) => { const d = b[0] * b[0] + b[1] * b[1]; return [(a[0] * b[0] + a[1] * b[1]) / d, (a[1] * b[0] - a[0] * b[1]) / d]; },
    scale: (a, k) => [a[0] * k, a[1] * k],
    conj: a => [a[0], -a[1]],
    abs: a => Math.hypot(a[0], a[1]),
    sqrt: a => { const r = Math.hypot(a[0], a[1]), re = Math.sqrt(Math.max(0, (r + a[0]) / 2)), im = Math.sqrt(Math.max(0, (r - a[0]) / 2));
                 return [re, a[1] < 0 ? -im : im]; },
  };

  // ---------- ideal flow round the airfoil ----------
  // The circle |zeta - mu| = a passes through zeta = 1, which the Joukowski map z = zeta + 1/zeta sends
  // to the sharp back edge. The airfoil frame sees the free stream (U = 1) arrive at the angle of
  // attack; the world turns that frame so the stream runs along +x and the slice tilts nose up.
  function makeFlow() {
    const A = CFG.airfoil, F = CFG.flow, mu = A.mu, al = rad(A.aoaDeg);
    const a = Math.hypot(1 - mu[0], mu[1]), thetaTE = Math.atan2(-mu[1], 1 - mu[0]);
    const gamma = 4 * Math.PI * a * Math.sin(al - thetaTE);          // Kutta condition: smooth flow off the back edge
    const eA = [Math.cos(al), Math.sin(al)], eM = cx.conj(eA);
    const toZ = zeta => cx.add(zeta, cx.div([1, 0], zeta));
    const toWorld = z => cx.mul(z, eM), toFrame = w => cx.mul(w, eA);
    const dW = zeta => {
      const s = cx.sub(zeta, mu);
      return cx.add(cx.sub(eM, cx.div(cx.scale(eA, a * a), cx.mul(s, s))), cx.div([0, gamma / TAU], s));
    };
    // a particle's velocity in the circle plane: conj(dW/dzeta) / |dz/dzeta|^2
    const vel = zeta => {
      const j = cx.sub([1, 0], cx.div([1, 0], cx.mul(zeta, zeta))), j2 = j[0] * j[0] + j[1] * j[1];
      return cx.scale(cx.conj(dW(zeta)), 1 / Math.max(j2, 1e-9));
    };
    const outside = zeta => {                    // keep a particle off the circle (round-off near the nose)
      const s = cx.sub(zeta, mu), r = cx.abs(s);
      return r < a * 1.0005 ? cx.add(mu, cx.scale(s, (a * 1.0005) / r)) : zeta;
    };
    const fromWorld = w => {
      const z = toFrame(w), s = cx.sqrt(cx.sub(cx.mul(z, z), [4, 0]));
      const z1 = cx.scale(cx.add(z, s), 0.5), z2 = cx.scale(cx.sub(z, s), 0.5);
      return cx.abs(cx.sub(z1, mu)) > cx.abs(cx.sub(z2, mu)) ? z1 : z2;
    };
    function rk4(z, h) {
      const k1 = vel(z), k2 = vel(cx.add(z, cx.scale(k1, h / 2))), k3 = vel(cx.add(z, cx.scale(k2, h / 2))), k4 = vel(cx.add(z, cx.scale(k3, h)));
      return outside(cx.add(z, cx.scale(cx.add(cx.add(k1, k4), cx.scale(cx.add(k2, k3), 2)), h / 6)));
    }
    // a streamline as positions every dt of flow time, until it leaves the tunnel
    function trace(w0) {
      let zeta = fromWorld(w0);
      const pts = [w0[0], w0[1]], n = Math.round(F.maxT / F.dt);
      for (let i = 0; i < n; i++) {
        for (let left = F.dt; left > 1e-9;) {
          const h = Math.min(left, F.step / Math.max(cx.abs(vel(zeta)), 1e-6));
          zeta = rk4(zeta, h); left -= h;
        }
        const w = toWorld(toZ(zeta));
        pts.push(w[0], w[1]);
        if (w[0] > F.end) break;
      }
      return Float32Array.from(pts);
    }
    // the outline from the back edge over the top to the nose and back underneath
    const outline = Array.from({ length: A.points + 1 }, (_, i) => {
      const th = thetaTE + (i / A.points) * TAU;
      return toWorld(toZ(cx.add(mu, [a * Math.cos(th), a * Math.sin(th)])));
    });
    const nose = outline.reduce((m, p, i) => (toFrame(p)[0] < toFrame(outline[m])[0] ? i : m), 0);
    const upper = outline.slice(0, nose + 1).reverse(), lower = outline.slice(nose);   // both run nose to tail
    const le = outline[nose], te = outline[0];
    const along = (side, x) => {                 // y of a surface at frame-x (both surfaces in the airfoil frame)
      const pts = side.map(toFrame);
      for (let i = 1; i < pts.length; i++) {
        if ((pts[i - 1][0] - x) * (pts[i][0] - x) <= 0) {
          const u = (x - pts[i - 1][0]) / ((pts[i][0] - pts[i - 1][0]) || 1e-9);
          return K.lerp(pts[i - 1][1], pts[i][1], u);
        }
      }
      return pts[pts.length - 1][1];
    };
    const leF = toFrame(le), teF = toFrame(te);
    const camber = Array.from({ length: 33 }, (_, i) => {
      const x = K.lerp(leF[0], teF[0], i / 32);
      return toWorld([x, (along(upper, x) + along(lower, x)) / 2]);
    });
    const seeds = Array.from({ length: F.seeds }, (_, k) => K.lerp(F.spread[1], F.spread[0], k / (F.seeds - 1)));
    const paths = seeds.map(y => trace([F.start, y]));
    // which seeds pass over the top: the camber line splits them at mid-chord
    const mid = camber[16];
    const crossing = (p, x) => {                 // first sample index at or past x
      for (let i = 0; i < p.length / 2; i++) if (p[2 * i] >= x) return i;
      return -1;
    };
    const over = paths.map(p => { const i = crossing(p, mid[0]); return i >= 0 && p[2 * i + 1] > mid[1]; });
    return { a, mu, gamma, eA, le, te, upper, lower, camber, paths, over, crossing };
  }

  // a path's position at flow time tau (null once it has left the tunnel)
  function pathAt(p, tau) {
    const F = CFG.flow, f = Math.max(0, tau) / F.dt, i = Math.floor(f), n = p.length / 2;
    if (i >= n - 1) return null;
    const u = f - i;
    return [K.lerp(p[2 * i], p[2 * i + 2], u), K.lerp(p[2 * i + 1], p[2 * i + 3], u)];
  }

  // ---------- the tunnel set: the slice and its pressure field ----------
  function makeSlab() {
    const A = CFG.airfoil, shape = new THREE.Shape(flow.upper.slice().reverse().concat(flow.lower.slice(1)).map(([x, y]) => new THREE.Vector2(x, y)));
    const geo = new THREE.ExtrudeGeometry(shape, { depth: A.depth, bevelEnabled: false, curveSegments: 1 });
    geo.translate(0, 0, -A.depth);
    return new THREE.Mesh(geo, [new THREE.MeshStandardMaterial({ color: A.face, roughness: A.rough, metalness: 0.2 }),
                                 new THREE.MeshStandardMaterial({ color: A.side, roughness: A.rough, metalness: 0.35 })]);
  }

  // pressure coefficient 1 - (v/U)^2 on the cut plane, computed per pixel with the same flow
  function makeField() {
    const Fd = CFG.field;
    const mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, toneMapped: false,
      uniforms: { mu: { value: new THREE.Vector2(...flow.mu) }, a: { value: flow.a }, gamma: { value: flow.gamma },
                  eA: { value: new THREE.Vector2(...flow.eA) }, low: { value: V(Fd.low) }, high: { value: V(Fd.high) },
                  gain: { value: Fd.gain }, cmax: { value: Fd.max }, opacity: { value: 0 } },
      vertexShader: `
        varying vec2 vW;
        void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xy; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `
        uniform vec2 mu, eA; uniform float a, gamma, gain, cmax, opacity; uniform vec3 low, high; varying vec2 vW;
        vec2 cmul(vec2 p, vec2 q) { return vec2(p.x * q.x - p.y * q.y, p.x * q.y + p.y * q.x); }
        vec2 cdiv(vec2 p, vec2 q) { return vec2(p.x * q.x + p.y * q.y, p.y * q.x - p.x * q.y) / dot(q, q); }
        vec2 csqrt(vec2 z) { float r = length(z); float im = sqrt(max(0.5 * (r - z.x), 0.0));
                             return vec2(sqrt(max(0.5 * (r + z.x), 0.0)), z.y < 0.0 ? -im : im); }
        void main() {
          vec2 z = cmul(vW, eA), s = csqrt(cmul(z, z) - vec2(4.0, 0.0));
          vec2 z1 = 0.5 * (z + s), z2 = 0.5 * (z - s);
          vec2 zeta = length(z1 - mu) > length(z2 - mu) ? z1 : z2, d = zeta - mu;
          if (length(d) < a) discard;
          vec2 dw = vec2(eA.x, -eA.y) - cdiv(a * a * eA, cmul(d, d)) + cdiv(vec2(0.0, gamma / 6.2831853), d);
          vec2 j = vec2(1.0, 0.0) - cdiv(vec2(1.0, 0.0), cmul(zeta, zeta));
          float cp = 1.0 - dot(dw, dw) / max(dot(j, j), 1e-6);
          gl_FragColor = vec4(cp < 0.0 ? low : high, clamp(abs(cp) * gain, 0.0, cmax) * opacity);
        }`,
    });
    const m = new THREE.Mesh(new THREE.PlaneGeometry(...Fd.size), mat);
    m.position.set(CFG.flow.start + Fd.size[0] / 2 - 2, 0, 0.004);
    return m;
  }

  // ---------- the jet ----------
  // a body of revolution along x whose centre line rises toward the tail (flat top, upswept belly)
  function fuselage(material) {
    const J = CFG.jet, L = J.length, Rr = J.radius, n = J.stations, m = J.around;
    const xs = Array.from({ length: n + 1 }, (_, i) => L / 2 - (i / n) * L);
    const radius = x => {
      const noseStart = L / 2 - J.nose, tailStart = -L / 2 + J.tail;
      if (x > noseStart) return Rr * Math.sqrt(Math.max(0, 1 - ((x - noseStart) / J.nose) ** 2));
      if (x < tailStart) { const u = (tailStart - x) / J.tail; return Rr * (1 - (1 - J.tailTip) * Math.pow(u, 1.3)); }
      return Rr;
    };
    const centre = x => {
      const noseStart = L / 2 - J.nose;
      if (x > noseStart) return -0.22 * Rr * ((x - noseStart) / J.nose) ** 2;
      return Rr - radius(x) - (x < -L / 2 + J.tail ? 0.05 * Rr : 0);
    };
    const pos = [], idx = [];
    xs.forEach((x, i) => {
      const r = i === n ? 0 : radius(x), c = centre(x);
      for (let j = 0; j <= m; j++) { const f = (j / m) * TAU; pos.push(x, c + r * Math.sin(f), r * Math.cos(f)); }
    });
    for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) {
      const p = i * (m + 1) + j, q = p + m + 1;
      idx.push(p, q, p + 1, p + 1, q, q + 1);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); geo.setIndex(idx); geo.computeVertexNormals();
    return new THREE.Mesh(geo, material);
  }

  // NACA-style section: points round the profile (tail, over the top to the nose, back underneath)
  // as [along chord 0..1, across chord] in chord lengths
  function section(thick) {
    const J = CFG.jet, [mc, pc] = J.camber, n = J.profile, out = [];
    const yt = u => 5 * thick * (0.2969 * Math.sqrt(u) - 0.126 * u - 0.3516 * u * u + 0.2843 * u ** 3 - 0.1036 * u ** 4);
    const yc = u => (u < pc ? (mc / (pc * pc)) * (2 * pc * u - u * u) : (mc / ((1 - pc) ** 2)) * (1 - 2 * pc + 2 * pc * u - u * u));
    for (let i = 0; i <= n; i++) { const u = (1 - Math.cos(Math.PI * (1 - i / n))) / 2; out.push([u, yc(u) + yt(u)]); }
    for (let i = 1; i <= n; i++) { const u = (1 - Math.cos((Math.PI * i) / n)) / 2; out.push([u, yc(u) - yt(u)]); }
    return out;
  }

  // a lifting surface lofted from root to tip: le(s) gives the leading edge, `across` the thickness axis
  function surface(S, spanAxis, across, material) {
    const steps = 6, pts = [], idx = [], rootSec = section(S.thick), tipSec = section(S.tipThick), np = rootSec.length;
    const span = S.span ?? S.height, sw = Math.tan(rad(S.sweepDeg)), dh = Math.tan(rad(S.dihedralDeg || 0));
    for (let k = 0; k <= steps; k++) {
      const s = k / steps, chord = K.lerp(S.chord, S.tipChord, s);
      const le = V([S.le[0] - s * span * sw, S.le[1], 0]).add(spanAxis.clone().multiplyScalar(s * span))
        .add(V([0, spanAxis.y ? 0 : s * span * dh, 0]));
      for (let i = 0; i < np; i++) {
        const u = K.lerp(rootSec[i][0], tipSec[i][0], s), v = K.lerp(rootSec[i][1], tipSec[i][1], s);
        const p = le.clone().add(V([-u * chord, 0, 0])).add(across.clone().multiplyScalar(v * chord));
        pts.push(p.x, p.y, p.z);
      }
    }
    for (let k = 0; k < steps; k++) for (let i = 0; i < np - 1; i++) {
      const p = k * np + i, q = p + np;
      idx.push(p, p + 1, q, p + 1, q + 1, q);
    }
    const tip = steps * np;                       // close the tip with a fan
    for (let i = 1; i < np - 2; i++) idx.push(tip, tip + i, tip + i + 1);
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3)); geo.setIndex(idx); geo.computeVertexNormals();
    const mesh = new THREE.Mesh(geo, material);
    mesh.material.side = THREE.DoubleSide;
    return mesh;
  }

  // where a wing station sits in the jet's frame: leading edge, chord and height at span s (m, signed)
  function wingStation(s) {
    const W = CFG.jet.wing, a = Math.abs(s);
    const le = V([W.le[0] - a * Math.tan(rad(W.sweepDeg)), W.le[1] + a * Math.tan(rad(W.dihedralDeg)), s]);
    return { le, chord: K.lerp(W.chord, W.tipChord, a / W.span), te: le.clone().add(V([-K.lerp(W.chord, W.tipChord, a / W.span), 0, 0])) };
  }

  function engines(group, body, intake) {
    const E = CFG.jet.engines;
    for (const side of [-1, 1]) for (const s of E.spans) {
      const st = wingStation(side * s), x = st.le.x + E.ahead - E.length / 2;
      const pod = new THREE.Mesh(new THREE.CylinderGeometry(E.radius[0], E.radius[1], E.length, E.segments), body);
      pod.rotation.z = -Math.PI / 2;
      pod.position.set(x, st.le.y - E.below, st.le.z);
      const mouth = new THREE.Mesh(new THREE.CircleGeometry(E.intake, E.segments), intake);
      mouth.rotation.y = Math.PI / 2;
      mouth.position.set(x + E.length / 2 + 0.02, st.le.y - E.below, st.le.z);
      const pylon = new THREE.Mesh(new THREE.BoxGeometry(...E.pylon), body);
      pylon.position.set(x - 0.6, st.le.y - E.below / 2 + 0.2, st.le.z);
      group.add(pod, mouth, pylon);
    }
  }

  function windows(group, material) {
    const W = CFG.jet.windows, R0 = CFG.jet.radius, n = Math.floor((W.from - W.to) / W.pitch);
    const mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(...W.size), material, 2 * n), m = new THREE.Matrix4();
    const y = W.height * R0, z = Math.sqrt(R0 * R0 - y * y);
    for (let i = 0; i < n; i++) for (const side of [0, 1]) {
      m.makeTranslation(W.from - i * W.pitch, y, side ? z : -z);
      mesh.setMatrixAt(2 * i + side, m);
    }
    group.add(mesh);
  }

  function makeJet() {
    const J = CFG.jet, g = new THREE.Group();
    const std = color => new THREE.MeshStandardMaterial({ color, roughness: J.rough, metalness: 0.1 });
    const body = std(J.body), engine = std(J.engine);
    wingMaterial = std(J.wingColor);
    g.add(fuselage(body));
    windows(g, new THREE.MeshBasicMaterial({ color: J.window }));
    const zAxis = V([0, 0, 1]), yAxis = V([0, 1, 0]);
    for (const side of [-1, 1]) {
      g.add(surface(J.wing, zAxis.clone().multiplyScalar(side), yAxis, wingMaterial));
      g.add(surface(J.stab, zAxis.clone().multiplyScalar(side), yAxis, body));
    }
    g.add(surface(J.fin, yAxis, zAxis, body));
    engines(g, engine, new THREE.MeshBasicMaterial({ color: J.intake }));
    return g;
  }

  // ---------- sky, clouds and moving air ----------
  function gradient(G) {
    const cv = document.createElement("canvas");
    [cv.width, cv.height] = G.size;
    const c = cv.getContext("2d"), g = c.createLinearGradient(0, 0, 0, cv.height);
    for (const [at, col] of G.stops) g.addColorStop(at, col);
    c.fillStyle = g; c.fillRect(0, 0, cv.width, cv.height);
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    const s = new THREE.Scene(); s.background = tex;
    return s;
  }

  function cloudTexture() {
    const Cl = CFG.clouds, r = K.rng(Cl.seed), cv = document.createElement("canvas");
    cv.width = cv.height = Cl.px;
    const c = cv.getContext("2d"), h = Cl.px / 2;
    for (let i = 0; i < Cl.puffs; i++) {
      const x = h + (r() - 0.5) * h * 0.9, y = h + (r() - 0.5) * h * 0.45, rr = h * (0.22 + r() * 0.3);
      const g = c.createRadialGradient(x, y, 0, x, y, rr);
      g.addColorStop(0, "rgba(255,255,255,0.55)"); g.addColorStop(1, "rgba(255,255,255,0)");
      c.fillStyle = g; c.beginPath(); c.arc(x, y, rr, 0, TAU); c.fill();
    }
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  function makeClouds() {
    const Cl = CFG.clouds, r = K.rng(Cl.seed + 1), map = cloudTexture(), g = new THREE.Group();
    const items = Array.from({ length: Cl.count }, () => {
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map, transparent: true, depthWrite: false, opacity: Cl.opacity }));
      const size = K.lerp(Cl.size[0], Cl.size[1], r());
      s.scale.set(size * 1.8, size, 1);
      g.add(s);
      return { s, x: (r() - 0.5) * Cl.area[0], z: (r() - 0.5) * Cl.area[1], y: Cl.y - r() * 30 };
    });
    return { group: g, update(T) {
      for (const it of items) {
        const x = ((((it.x - T * Cl.speed) / Cl.area[0] + 0.5) % 1 + 1) % 1 - 0.5) * Cl.area[0];
        it.s.position.set(x, it.y, it.z);
      }
    } };
  }

  // streaks of moving air as thin boxes (lines would be 1 px wide), each laid from a to b
  function streakSet(count, { color, width }) {
    const mat = new THREE.MeshBasicMaterial({ color, transparent: true, depthWrite: false, toneMapped: false, opacity: 0 });
    const mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), mat, count), m = new THREE.Matrix4();
    const q = new THREE.Quaternion(), x = V([1, 0, 0]);
    mesh.frustumCulled = false;
    return {
      mesh,
      lay(i, a, b) {
        const d = b.clone().sub(a), len = Math.max(1e-3, d.length());
        q.setFromUnitVectors(x, d.multiplyScalar(1 / len));
        mesh.setMatrixAt(i, m.compose(a.clone().add(b).multiplyScalar(0.5), q, V([len, width, width])));
      },
      show(opacity) { mat.opacity = opacity; mesh.visible = opacity > 0; mesh.instanceMatrix.needsUpdate = true; },
    };
  }

  // air rushing past the jet (it flies toward +x), in a box that travels with it
  function makeStreaks() {
    const S = CFG.streaks, r = K.rng(S.seed), set = streakSet(S.count, S);
    const seeds = Array.from({ length: S.count }, () => [r(), (r() - 0.5) * S.box[1], (r() - 0.5) * S.box[2]]);
    return { mesh: set.mesh, update(T, opacity) {
      seeds.forEach(([u, y, z], i) => {
        const x = (((u - (T * S.speed) / S.box[0]) % 1 + 1) % 1 - 0.5) * S.box[0];
        set.lay(i, V([x + S.length, y, z]), V([x, y, z]));
      });
      set.show(opacity);
    } };
  }

  // air leaving the wings' back edges heading down and back, in the jet's own frame
  function makeDownwash() {
    const Dw = CFG.downwash, J = CFG.jet, r = K.rng(Dw.seed), set = streakSet(2 * Dw.rows * Dw.per, Dw);
    const dir = V([-Math.cos(rad(Dw.angleDeg)), -Math.sin(rad(Dw.angleDeg)), 0]);
    const starts = [];
    for (const side of [-1, 1]) for (let i = 0; i < Dw.rows; i++) {
      const st = wingStation(side * K.lerp(J.radius + 1, J.wing.span * 0.95, i / (Dw.rows - 1)));
      for (let k = 0; k < Dw.per; k++) starts.push({ from: st.te, phase: r() });
    }
    return { mesh: set.mesh, update(T, opacity) {
      starts.forEach(({ from, phase }, i) => {
        const u = ((T * Dw.speed) / Dw.run + phase) % 1, a = from.clone().add(dir.clone().multiplyScalar(u * Dw.run));
        set.lay(i, a.clone().add(dir.clone().multiplyScalar(-Dw.length * Math.min(1, u * 4))), a);
      });
      set.show(opacity);
    } };
  }

  function lights(scene) {
    const L = CFG.light, sun = new THREE.DirectionalLight(0xffffff, L.sunPower), fill = new THREE.DirectionalLight(0xffffff, L.fillPower);
    sun.position.set(...L.sun); fill.position.set(...L.fill);
    scene.add(sun, fill, new THREE.HemisphereLight(L.sky, L.ground, L.hemi));
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    let scene;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure }));
    scene.background = null; R.autoClear = false;
    bgCamera = new THREE.PerspectiveCamera(CFG.fov, K.W / K.H, 0.1, 100);
    flow = makeFlow();
    jet = makeJet(); clouds = makeClouds(); streaks = makeStreaks(); downwash = makeDownwash();
    jet.add(downwash.mesh);
    lights(scene);
    scene.add(jet, clouds.group, streaks.mesh);
    sets.jet = { scene, bg: gradient(CFG.sky) };
    const tunnel = new THREE.Scene();
    slab = makeSlab(); field = makeField();
    lights(tunnel);
    tunnel.add(slab, field);
    sets.tunnel = { scene: tunnel, bg: gradient(CFG.tunnel) };
  };

  // ---------- data ----------
  const gapShare = () => (D.takeoffKg * D.gravity) / D.wingAreaM2 / D.seaLevelPa;   // average pressure gap over the wing

  // ---------- camera and frame ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const P = CFG.pose;
  function mix(a, b, p) {
    return { at: a.at.map((v, i) => K.lerp(v, b.at[i], p)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)),
             yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) };
  }
  function view(p) {
    const target = V(p.at), cp = Math.cos(p.pitch);
    camera.position.copy(target).add(V([Math.sin(p.yaw) * cp, Math.sin(p.pitch), Math.cos(p.yaw) * cp]).multiplyScalar(p.dist));
    camera.up.set(0, 1, 0); camera.lookAt(target);
    SPACE.clip(camera, p.dist * 0.05, p.dist * 20);
    camera.updateMatrixWorld();
  }
  const glide = (a, b, p) => view(mix(a, b, K.ease(p)));

  // the jet climbing, its clouds and air moving; footage (if any) shows through where the drawing fades
  function flyJet(T, climbDeg, { streak = 0, wash = 0, glow = 0 } = {}) {
    jet.rotation.z = rad(climbDeg); jet.updateMatrixWorld(true);
    clouds.update(T); streaks.update(T, streak * CFG.streaks.opacity); downwash.update(T, wash * CFG.downwash.opacity);
    wingMaterial.color.set(CFG.jet.wingColor).lerp(new THREE.Color(K.color("highlight")), glow * CFG.jet.wingGlow);
  }
  function frame(sc, t, set) {
    const drawn = 1 - K.brollVisible(sc, t), S = sets[set];
    K.glCanvas.style.opacity = String(drawn);
    if (drawn > 0) { R.clear(); R.render(S.bg, bgCamera); R.clearDepth(); R.render(S.scene, camera); }
    return drawn;
  }
  // a dip to dark that hides the cut between the jet and the tunnel
  function dip(t, cut) {
    const a = 1 - K.clamp(Math.abs(t - cut) / CFG.dip.half);
    if (a <= 0) return;
    const c = K.ctx;
    c.save(); c.globalAlpha = a; c.fillStyle = CFG.dip.color; c.fillRect(0, 0, K.W, K.H); c.restore();
  }

  // ---------- 2D annotations ----------
  const project = v => SPACE.project(K, camera, v);
  const onJet = v => jet.localToWorld(v.clone());
  const flat = ([x, y]) => project(V([x, y, 0]));
  const inside = (x, half = 0) => K.clamp(x, CFG.edge + half, K.W - CFG.edge - half);
  function stroke(points, alpha, { color = "label", width = CFG.flow.width, dash = null } = {}) {
    if (alpha <= 0 || points.length < 2) return;
    const c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color) || color; c.lineWidth = width; c.lineJoin = c.lineCap = "round";
    if (dash) c.setLineDash(dash);
    c.beginPath(); c.moveTo(...points[0]); for (const p of points.slice(1)) c.lineTo(...p); c.stroke(); c.restore();
  }
  function dot(p, r, alpha, color) {
    if (alpha <= 0) return;
    const c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.fillStyle = K.color(color) || color; c.beginPath(); c.arc(p[0], p[1], r, 0, TAU); c.fill(); c.restore();
  }
  function arrow(from, to, alpha, { width = CFG.arrow.width, head = CFG.arrow.head, color = "highlight" } = {}) {
    if (alpha <= 0) return;
    const c = K.ctx, dx = to[0] - from[0], dy = to[1] - from[1], n = Math.hypot(dx, dy) || 1, ux = dx / n, uy = dy / n;
    const base = [to[0] - ux * head, to[1] - uy * head];
    c.save(); c.globalAlpha = alpha; c.strokeStyle = c.fillStyle = K.color(color) || color; c.lineWidth = width; c.lineCap = "round";
    c.beginPath(); c.moveTo(...from); c.lineTo(...base); c.stroke();
    c.beginPath(); c.moveTo(...to); c.lineTo(base[0] - uy * head * 0.6, base[1] + ux * head * 0.6);
    c.lineTo(base[0] + uy * head * 0.6, base[1] - ux * head * 0.6); c.closePath(); c.fill(); c.restore();
  }
  // a label with a leader line to a screen point; side -1 puts it left, lift > 0 above
  function tag(title, p, alpha, { side = 1, lift = 110, reach = CFG.labelReach, color = "text" } = {}) {
    if (alpha <= 0) return;
    const half = K.measure(title, "label") / 2, lx = inside(p[0] + side * reach, half), ly = p[1] - lift;
    K.leader(p[0], p[1], lx, ly + (lift >= 0 ? 30 : -30), alpha);
    K.text(title, lx, ly, { font: "label", color, alpha });
  }
  function stat(value, label, alpha) {
    K.text(value, K.W / 2, CFG.stat.y, { font: "stat", color: "highlight", alpha });
    if (label) K.text(label, K.W / 2, CFG.stat.y + CFG.stat.labelGap, { font: "label", alpha });
  }

  // ---------- flow drawings ----------
  const F = () => CFG.flow;
  // streamlines drawn in up to x = reach (tunnel units)
  function streamlines(reach, alpha) {
    if (alpha <= 0) return;
    flow.paths.forEach((p, k) => {
      if (k % F().every) return;
      const pts = [];
      for (let i = 0; i < p.length / 2; i += F().decimate) { if (p[2 * i] > reach) break; pts.push(flat([p[2 * i], p[2 * i + 1]])); }
      stroke(pts, alpha * F().alpha, { color: flow.over[k] ? "label" : "accent" });
    });
  }
  // dots riding the streamlines at the computed speed: they spread out where the air is fast
  function riders(T, alpha) {
    if (alpha <= 0) return;
    const phase = (T * F().speed) % F().dotGap;
    flow.paths.forEach((p, k) => {
      if (k % F().every) return;
      for (let tau = phase; ; tau += F().dotGap) {
        const q = pathAt(p, tau);
        if (!q) break;
        dot(flat(q), F().dot, alpha, flow.over[k] ? "text" : "accent");
      }
    });
  }
  // a smoke pulse: every seed released at once, shown at flow time tau; the top and bottom halves
  // are separate lines, split where the stream divides at the nose
  function pulse(tau, alpha) {
    if (alpha <= 0) return;
    for (const top of [true, false]) {
      const pts = flow.paths.map((p, k) => (flow.over[k] === top ? pathAt(p, tau) : null)).filter(Boolean).map(flat);
      const color = top ? "highlight" : "accent";
      stroke(pts, alpha, { color, width: CFG.pulse.width });
      for (const p of pts) dot(p, CFG.pulse.dot, alpha, color);
    }
  }
  // flow time when the pulse's top half first reaches the back edge near the wing
  const pulseArrives = () => Math.min(...flow.paths.map((p, k) => {
    if (!flow.over[k]) return Infinity;
    const i = flow.crossing(p, flow.te[0]);
    return i >= 0 && Math.abs(p[2 * i + 1] - flow.te[1]) < CFG.pulse.near ? i * F().dt : Infinity;
  }));
  // flow time when a far, undisturbed seed would sit `ahead` chords before the nose
  const pulseStart = () => flow.le[0] - CFG.pulse.ahead * (flow.te[0] - flow.le[0]) - F().start;
  // a point a share s (0..1, by arc length) along a surface from nose to tail
  function alongSurface(side, s) {
    const len = [0];
    for (let i = 1; i < side.length; i++) len.push(len[i - 1] + Math.hypot(side[i][0] - side[i - 1][0], side[i][1] - side[i - 1][1]));
    const goal = s * len[len.length - 1], i = Math.max(1, len.findIndex(l => l >= goal));
    const u = (goal - len[i - 1]) / ((len[i] - len[i - 1]) || 1);
    return [K.lerp(side[i - 1][0], side[i][0], u), K.lerp(side[i - 1][1], side[i][1], u)];
  }
  // the direction the air leaves the back edge: from the streamline passing closest to it
  function leaving() {
    let best = null, gap = Infinity;
    flow.paths.forEach(p => {
      const i = flow.crossing(p, flow.te[0]);
      if (i >= 0 && Math.abs(p[2 * i + 1] - flow.te[1]) < gap) { gap = Math.abs(p[2 * i + 1] - flow.te[1]); best = p; }
    });
    const i = flow.crossing(best, flow.te[0] + 0.3), j = flow.crossing(best, flow.te[0] + 1.8);
    return { from: [best[2 * i], best[2 * i + 1]], to: [best[2 * j], best[2 * j + 1]] };
  }
  function pressureLabels(low, high = low) {
    const mid = flow.camber[16], lift = CFG.pills.pressureLift;
    const up = flat([mid[0], mid[1] + lift]), down = flat([mid[0], mid[1] - lift]);
    K.pill("Low pressure", up[0], up[1], { alpha: low, font: "label", color: "accent" });
    K.pill("Higher pressure", down[0], down[1], { alpha: high, font: "label", color: "highlight" });
  }
  function tunnelState({ fieldOn = 0 } = {}) { field.material.uniforms.opacity.value = fieldOn; field.visible = fieldOn > 0; }

  // ---------- jet drawings ----------
  function weight(alpha, label) {
    if (alpha <= 0) return;
    const W = CFG.weightArrow, c = project(onJet(V([0, -CFG.jet.radius, 0])));
    arrow(c, [c[0], c[1] + W.length], alpha);
    K.pill(label, c[0], c[1] + W.length + W.label, { alpha, font: "label", color: "highlight" });
  }
  function liftArrows(T, alpha) {
    if (alpha <= 0) return;
    const L = CFG.liftArrows, J = CFG.jet;
    for (const side of [-1, 1]) for (let i = 0; i < L.rows; i++) {
      const st = wingStation(side * K.lerp(L.span[0], L.span[1], i / (L.rows - 1)) * J.wing.span);
      const p = project(onJet(st.le.clone().add(V([-L.chord * st.chord, 0.4, 0]))));
      const bob = L.rise * (0.5 + 0.5 * Math.sin(TAU * L.hz * T + i));
      arrow([p[0], p[1]], [p[0], p[1] - L.length - bob], alpha, { width: L.width, head: L.head });
    }
  }
  const tonnes = () => `${fmt(D.tonnes)} tonnes`;

  // ---------- scenes ----------
  window.SCENES = {
    // Nearly 400 tonnes of jet, and you inside, with only air to stop the fall. But the reason you were taught is wrong.
    hook(t, sc, T) {
      const t4 = at(sc, "400", 0.7), ta = at(sc, "air", 3.7), tb = at(sc, "But", 5.3), tw = at(sc, "wrong.", 7.6);
      flyJet(T, CFG.climbDeg.hook, { streak: K.seg(t, ta - 0.3, ta + 0.3) });
      glide(P.hookWide, P.hookPush, K.seg(t, tb - 0.2, sc.duration));
      const drawn = frame(sc, t, "jet");
      weight(K.seg(t, t4 - 0.2, t4 + 0.2) * (1 - K.seg(t, tw - 0.6, tw - 0.2)) * drawn, tonnes());
    },

    // Slice the wing open: curved, and tilted slightly into the air.
    slice(t, sc, T) {
      const to = at(sc, "open:", 0.9), tc = at(sc, "curved,", 1.3), tt = at(sc, "tilted", 2.0), cut = to - 0.1;
      if (t < cut) {
        flyJet(T, CFG.climbDeg.hook);
        glide(P.hookPush, P.wing, K.seg(t, 0, cut));
        frame(sc, t, "jet");
        const st = wingStation(-CFG.jet.slice), a = project(onJet(st.le)), b = project(onJet(st.te));
        const u = K.easeOut(K.seg(t, 0.05, cut - 0.1));
        stroke([a, [K.lerp(a[0], b[0], u), K.lerp(a[1], b[1], u)]], 1, { color: "highlight", width: 8 });
      } else {
        tunnelState();
        glide(P.tunnelTurn, P.tunnel, K.seg(t, cut, tt + 0.2));
        frame(sc, t, "tunnel");
        stroke(flow.camber.map(flat), K.seg(t, tc - 0.2, tc + 0.2) * (1 - 0.6 * K.seg(t, tt - 0.2, tt + 0.2)), { color: "highlight", width: 6, dash: [16, 12] });
        const camberMid = flat(flow.camber[12]);
        tag("Curved", camberMid, K.seg(t, tc - 0.1, tc + 0.3) * (1 - K.seg(t, tt - 0.2, tt + 0.1)), { side: 1, lift: 170, reach: 60, color: "highlight" });
        // tilted: the chord line against a level line, the angle opening at the back edge, and the air arriving
        const A = CFG.angle, le = flow.le, te = flow.te, k = K.seg(t, tt - 0.2, tt + 0.3);
        stroke([flat(te), flat(le)], k, { color: "highlight", width: 4 });
        stroke([flat(te), flat([le[0], te[1]])], k, { color: "text", width: 4, dash: [14, 12] });
        stroke([flat([le[0], te[1]]), flat(le)], k, { color: "highlight", width: 8 });      // how far the nose rises
        const lp = flat([le[0], te[1] - A.label]);
        K.text("Tilted", lp[0], lp[1], { font: "label", color: "highlight", alpha: k });
        const air = [le[0] - A.gap, le[1] + A.airLift];
        arrow(flat([air[0] - A.wind, air[1]]), flat(air), k, { color: "label", width: 6, head: 22 });
        const ap = flat([air[0] - A.wind / 2, air[1] + A.label * 0.8]);
        K.text("Air", ap[0], ap[1], { font: "label", color: "label", alpha: k });
      }
      dip(t, cut);
    },

    // You were told the top air hurries to meet the bottom air. It never does. It arrives first.
    myth(t, sc, T) {
      const ttop = at(sc, "top", 1.1), tm = at(sc, "meet", 2.2), tbot = at(sc, "bottom air.", 2.8), tn = at(sc, "never", 3.6),
        tf = at(sc, "first.", 5.0);
      tunnelState();
      view(P.tunnel);
      frame(sc, t, "tunnel");
      // the myth: two parcels leave the nose together and are made to meet at the back edge
      const M = CFG.myth, gone = 1 - K.seg(t, tn - 0.2, tn + 0.2), s = K.ease(K.seg(t, ttop, tbot + CFG.myth.arrive));
      const myth = K.seg(t, 0.1, 0.4) * gone;
      for (const [side, color] of [[flow.upper, "highlight"], [flow.lower, "accent"]]) {
        const trail = Array.from({ length: 24 }, (_, i) => flat(alongSurface(side, (s * i) / 23)));
        stroke(trail, myth * 0.8, { color, width: 5, dash: M.ghost });
        dot(flat(alongSurface(side, s)), M.dot, myth, color);
      }
      const te = flat(flow.te);
      K.pill("Meet here?", te[0] - 40, te[1] - 150, { alpha: K.seg(t, tm - 0.2, tm + 0.2) * gone, font: "label" });
      // the real thing: a smoke pulse, its top half past the back edge while the bottom is still underneath
      const start = pulseStart(), end = pulseArrives(), real = K.seg(t, tn - 0.1, tn + 0.3);
      pulse(K.lerp(start, end, K.seg(t, tn - 0.1, tf)) + Math.max(0, t - tf) * 0.4 * F().speed, real);
      const Pl = CFG.pulse, first = K.seg(t, tf - 0.25, tf + 0.1);
      const top = flat([flow.te[0] - Pl.label[0], flow.te[1] + Pl.label[1]]), under = flat([flow.camber[10][0], flow.te[1] - Pl.label[1]]);
      K.pill("There first", top[0], top[1], { alpha: first, font: "label", color: "highlight" });
      K.pill("Still underneath", under[0] - Pl.label[2], under[1], { alpha: first, font: "label", color: "accent" });
    },

    // What counts is the curve. It bends the air down, and air pushed down pushes the wing up.
    bend(t, sc, T) {
      const tc = at(sc, "curve.", 1.2), tb = at(sc, "bends", 1.8), td = at(sc, "down,", 2.6), tp = at(sc, "pushes", 4.2),
        tu = at(sc, "up.", 5.2);
      tunnelState();
      glide(P.tunnel, P.tunnelWide, K.seg(t, 0, tb));
      frame(sc, t, "tunnel");
      stroke(flow.camber.map(flat), K.seg(t, tc - 0.3, tc) * (1 - K.seg(t, tb + 0.4, tb + 0.8)), { color: "highlight", width: 6, dash: [16, 12] });
      const reach = K.lerp(F().start, F().end, K.easeOut(K.seg(t, tb - 0.4, td + 0.3)));
      streamlines(reach, 1);
      riders(T, K.seg(t, td, td + 0.5) * 0.7);
      const L = leaving(), from = flat(L.from), to = flat(L.to), n = Math.hypot(to[0] - from[0], to[1] - from[1]);
      const B = CFG.bend, air = K.seg(t, td - 0.2, td + 0.2);
      const end = [from[0] + ((to[0] - from[0]) / n) * B.airLength, from[1] + ((to[1] - from[1]) / n) * B.airLength];
      arrow(from, end, air, { color: "accent" });
      K.text("Air down", inside(end[0], K.measure("Air down", "label") / 2), end[1] + 60, { font: "label", color: "accent", alpha: air });
      const mid = flat(flow.camber[14]), up = K.seg(t, tp - 0.2, tu);
      arrow([mid[0], mid[1] - 30], [mid[0], mid[1] - 30 - B.liftLength * K.easeOut(up)], K.seg(t, tp - 0.2, tp + 0.1));
      K.text("Wing up", mid[0] + 130, mid[1] - 30 - B.liftLength * 0.8, { font: "label", color: "highlight", alpha: K.seg(t, tu - 0.3, tu) });
    },

    // The wing feels it as pressure: low above, higher below.
    pressure(t, sc, T) {
      const tp = at(sc, "pressure:", 1.3), tl = at(sc, "low", 1.9), th = at(sc, "higher", 2.5);
      tunnelState({ fieldOn: K.seg(t, tp - 0.3, tp + 0.3) });
      view(P.tunnelWide);
      frame(sc, t, "tunnel");
      streamlines(F().end, 1 - 0.5 * K.seg(t, tp - 0.3, tp + 0.3));
      riders(T, 0.7);
      pressureLabels(K.seg(t, tl - 0.2, tl + 0.1), K.seg(t, th - 0.2, th + 0.1));
    },

    // The gap is only about 7 percent of normal air pressure. Over 525 square meters, it lifts nearly 400 tonnes.
    gap(t, sc, T) {
      const tg = at(sc, "gap", 0.3), t7 = at(sc, "7", 1.9), to = at(sc, "Over", 4.7), t5 = at(sc, "525", 5.1),
        tl = at(sc, "lifts", 6.9), t4 = at(sc, "400", 7.9), cut = to - 0.15;
      const share = gapShare();
      if (t < cut) {
        tunnelState({ fieldOn: 1 });
        glide(P.tunnelWide, P.tunnelLow, K.seg(t, 0, t7));
        frame(sc, t, "tunnel");
        streamlines(F().end, 0.5);
        riders(T, 0.6);
        pressureLabels(1 - K.seg(t, tg, tg + 0.4));
        const a = K.seg(t, t7 - 0.3, t7 + 0.1), Bb = CFG.bar, x0 = (K.W - Bb.width) / 2, c = K.ctx;
        stat(`≈${Math.round(share * 100)}%`, "of normal air pressure", a);
        const g = K.seg(t, t7, t7 + 0.8), seg = Bb.width * share;
        c.save(); c.globalAlpha = a;
        c.strokeStyle = K.color("text"); c.lineWidth = 4; c.strokeRect(x0, Bb.y, Bb.width, Bb.height);
        c.fillStyle = "rgba(255,255,255,0.18)"; c.fillRect(x0, Bb.y, Bb.width - seg, Bb.height);
        c.fillStyle = K.color("highlight"); c.fillRect(x0 + Bb.width - seg, Bb.y, seg * g, Bb.height);
        c.restore();
        K.text(`Normal air pressure: ${fmt(D.seaLevelPa)} Pa`, K.W / 2, Bb.y + Bb.height + Bb.labelGap, { font: "small", alpha: a });
        K.text("The gap", x0 + Bb.width - seg / 2, Bb.y - Bb.labelGap / 2, { font: "small", color: "highlight", alpha: a * g });
      } else {
        flyJet(T, CFG.climbDeg.gap, { glow: K.seg(t, t5 - 0.2, t5 + 0.3) * (1 - 0.5 * K.seg(t, tl, tl + 0.4)) });
        glide(P.follow, P.lift, K.seg(t, cut, t5 + 0.4));
        frame(sc, t, "jet");
        const st = wingStation(CFG.jet.wing.span * 0.55), p = project(onJet(st.le.clone().add(V([-0.4 * st.chord, 0.5, 0]))));
        tag(`${fmt(D.wingAreaM2)} m²`, p, K.seg(t, t5 - 0.2, t5 + 0.2) * (1 - K.seg(t, tl - 0.3, tl)), { side: 1, lift: 200, reach: 90, color: "highlight" });
        liftArrows(T, K.seg(t, tl - 0.2, tl + 0.2));
        K.pill(tonnes(), K.W / 2, CFG.pills.y, { alpha: K.seg(t, t4 - 0.3, t4 + 0.1), font: "label", color: "highlight" });
      }
      dip(t, cut);
    },

    // A wing does not float on air. It throws air down. Follow for more.
    follow(t, sc, T) {
      const tt = at(sc, "throws", 2.2), tf = at(sc, "Follow", 3.2);
      flyJet(T, CFG.climbDeg.follow, { wash: K.seg(t, tt - 0.4, tt + 0.2) });
      glide(P.follow, P.followEnd, K.seg(t, 0, sc.duration));
      frame(sc, t, "jet");
      K.pill("Follow for more", K.W / 2, K.H * CFG.followY, { font: "label", alpha: K.seg(t, tf - 0.1, tf + 0.2) });
    },
  };
})();
