// 3D overlay for "the heaviest land vehicle, to scale": a bucket-wheel excavator built from generic
// shapes (no brand, no markings) on a mine floor. A faceless mannequin stands by its wheel, the
// camera pulls back to the whole machine, two football pitches unroll under it, the Statue of Liberty
// rises beside its mast at the same distance from the camera (so the two heights compare fairly), and
// a third pitch beside it sinks into the ground by a day's digging. Sizes come from topic.json data
// (1 world unit = 1 m); the machine's shape, framing, look and timing live in CFG. No shadow maps:
// one instanced mesh draws every truss member, and soft dark decals ground the objects.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    sky: { top: [0.06, 0.11, 0.22], horizon: [0.66, 0.6, 0.54] },
    fog: { near: 1.5, far: 9 },                   // fog distances as multiples of the camera's distance
    ground: { size: 8000, tile: 8, px: 512, base: [112, 94, 74], grain: 30, rough: 0.97 },
    light: { key: [-0.5, 0.85, 0.65], power: 2.3, sky: 0xc8d8ff, floor: 0x4a3a2c, ambient: 0.8 },
    decal: { px: 256, spread: 1.3, opacity: 0.5, lift: 0.15 },   // lift: above the pitches (m)
    // the machine: front of the wheel at x = 0, running along +x; z points at the camera's side
    machine: {
      steel: 0xd2d5d8, white: 0xe9e7e1, dark: 0x303337, bucket: 0x70757b, cable: 0x26292d, rough: 0.6,
      glow: [1.0, 0.7, 0.1], glowLit: 0.3,
      base: { at: 0.4,                            // turntable centre, as a fraction of the length
              crawler: [18, 5, 10], front: -17, rear: 12,   // a crawler group's size (m); the groups' x offsets from the centre
              ring: { r: 16, h: 5 } },
      body: { size: [46, 17, 30], dx: 4, house: [22, 10, 20], houseDx: 9 },
      // bucket: [radial, along the rim, across] (m); spin in turns per second; side: gap to the boom (m)
      wheel: { lift: 0.4, axle: 4.6, rimTube: 0.8, rimInset: 2.8, spokes: 9, spokeW: 0.7, hub: 2.4,
               bucket: [3.4, 2.3, 5.4], tilt: 0.45, spin: 0.05, side: 1.0 },
      boom: { pivot: [-8, 28], size: [9, 9] },    // pivot relative to the turntable centre (dx, y); cross-section (m)
      mast: { foot: [9, 7], apexDx: 1, braces: [0.3, 0.55, 0.78] },  // feet at (±x, ±z) off the centre on the body's top
      counter: { from: [6, 34], to: [52, 46], size: [8, 8], weight: [16, 14, 16] },
      bridge: { from: [26, 22], endY: 16, size: [6, 6], crawler: [12, 4, 8], legDx: 8, legGap: 2.4 },
      truss: { panel: 8, chord: 1.3, brace: 0.6, leg: 1.8, cable: 0.6, cableGap: 3, wheelCableAt: 0.86 },
    },
    person: {
      height: 1.75, color: 0x9aa3ad, rough: 0.6, gap: 3.5, pose: [0.08, 0.03],
      body: { head: { r: 0.065, y: 0.925 }, torso: { r: 0.1, len: 0.22, y: 0.68 },
              arm: { r: 0.032, len: 0.3, x: 0.15, at: 0.82 }, leg: { r: 0.045, len: 0.4, x: 0.06, at: 0.5 } },
    },
    // two pitches lie end to end under the machine from its front; a third, the one that sinks, lies
    // beside it on the camera's side (digX: its near end, m); markings follow the Laws of the Game
    // (dimGap: m beyond the pitches' edge; secondGap: px between the two length lines; labelAlong: where
    // along each line its label sits)
    pitch: { gap: 22, digX: 30, y: 0.06, dimGap: 6, secondGap: 100, labelAlong: [0.3, 0.7],
             px: [1400, 920], grass: ["#3f7a38", "#478740"], stripes: 14, line: "#f2f2f2", lineM: 0.15,
             circleM: 9.15, box: [16.5, 40.32], goalBox: [5.5, 18.32], spotM: 11, rise: 0.6, stagger: 0.35,
             glow: [0.25, 0.45, 0.05] },
    pit: { open: 0.01, px: [16, 512], bands: [[122, 96, 68], [98, 76, 54], [136, 112, 80], [86, 68, 50]], bandM: 4.5, grain: 18 },
    // a generic statue on its pedestal: heights from the data, shape as fractions of the statue's height
    liberty: {
      side: -95,                                  // m right of the mast in the height shot's view (negative: left)
      robe: 0xa3cfc0, stone: 0xb9ae9b, flame: 0xffc94a, rough: 0.7, rise: 0.9,
      foundation: { h: 0.42, w: 30 }, pedestal: { w: 19, top: 16 },  // h: share of the pedestal height; widths (m)
      statue: { robe: [0.6, 0.13, 0.1], chest: [0.72, 0.095], head: [0.79, 0.055],
                arm: { x: 0.075, top: 0.93, r: 0.028 }, torch: [0.93, 0.965, 0.04], flame: 0.035,
                crown: { rays: 7, len: 0.08, r: 0.012 }, tablet: { x: -0.11, y: 0.52, size: [0.07, 0.2, 0.05] } },
      segments: 20,
    },
    // shots: look (aim point, m), dist (m), yaw (radians to the right), pitch (radians up)
    shot: {
      near: { look: [13, 4.5, 9], dist: 60, yaw: 0.3, pitch: 0.05 },
      nearIn: { look: [13, 4.5, 9], dist: 54, yaw: 0.38, pitch: 0.05 },
      reveal: { look: [105, 40, 0], dist: 470, yaw: 0.6, pitch: 0.16 },
      wheel: { look: [4, 11, 6], dist: 110, yaw: 0.25, pitch: 0.06 },
      length: { look: [120, 0, -15], dist: 600, yaw: 0.95, pitch: 0.8 },
      height: { look: [50, 50, -27], dist: 420, yaw: -0.6, pitch: 0.04 },
      dig: { look: [60, 20, 70], dist: 470, yaw: 0.3, pitch: 0.75 },
      end: { look: [85, 20, 45], dist: 540, yaw: 0.75, pitch: 0.32 },
      endTo: { look: [85, 20, 45], dist: 580, yaw: 1.05, pitch: 0.36 },
    },
    titleY: 0.12, followGap: 190, statY: 0.2, edge: 70, labelLift: 90,
    dim: { tick: 16, width: 4, gap: 40, textGap: 26 },
    bucketStagger: 0.05,                          // seconds between buckets lighting up as they are counted
    settle: 1.2,                                  // seconds the last scene's camera takes to reach its drift
  };
  const { V } = SPACE;
  const TAU = Math.PI * 2;
  let K, D, R, world, sky, skyCam, camera, fog;
  let wheel, buckets, person, pitches, pit, lid, liberty, layout;

  // ---------- text helpers ----------
  const group = n => Math.round(n).toLocaleString("en-US");
  const metres = m => `${Number.isInteger(m) ? m : m.toFixed(1)} m`;

  // ---------- textures ----------
  function canvasTexture(w, h, paint, color = true) {
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    paint(cv.getContext("2d"), w, h);
    const tex = new THREE.CanvasTexture(cv);
    if (color) tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = R.capabilities.getMaxAnisotropy();
    return tex;
  }

  function noisy(c, w, h, base, grain, seed) {
    const r = K.rng(seed), img = c.createImageData(w, h);
    for (let k = 0; k < w * h; k++) {
      const n = (r() - 0.5) * grain, o = k * 4;
      img.data[o] = base[0] + n; img.data[o + 1] = base[1] + n; img.data[o + 2] = base[2] + n; img.data[o + 3] = 255;
    }
    c.putImageData(img, 0, 0);
  }

  function groundTexture() {
    const G = CFG.ground;
    const tex = canvasTexture(G.px, G.px, (c, w, h) => noisy(c, w, h, G.base, G.grain, 3));
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(1 / G.tile, 1 / G.tile);       // the ground's UVs are in metres
    return tex;
  }

  // the pit's walls: bands of soil, repeated down the wall as it deepens
  function strataTexture() {
    const P = CFG.pit, [w, h] = P.px;
    const tex = canvasTexture(w, h, (c) => {
      const band = h / P.bands.length;
      P.bands.forEach((col, i) => {
        const cv = document.createElement("canvas"); cv.width = w; cv.height = Math.ceil(band);
        noisy(cv.getContext("2d"), w, cv.height, col, P.grain, 40 + i);
        c.drawImage(cv, 0, i * band);
      });
    });
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    return tex;
  }

  function decalTexture() {
    const s = CFG.decal.px;
    return canvasTexture(s, s, (c) => {
      const g = c.createRadialGradient(s / 2, s / 2, s * 0.18, s / 2, s / 2, s / 2);
      g.addColorStop(0, "rgba(0,0,0,1)"); g.addColorStop(1, "rgba(0,0,0,0)");
      c.fillStyle = g; c.fillRect(0, 0, s, s);
    });
  }

  // a pitch seen from above, length along the canvas width: mown stripes and the field markings
  function pitchTexture() {
    const P = CFG.pitch, [L, Wd] = D.pitchM, [pw, ph] = P.px, sx = pw / L, sy = ph / Wd;
    return canvasTexture(pw, ph, (c) => {
      for (let i = 0; i < P.stripes; i++) { c.fillStyle = P.grass[i % 2]; c.fillRect(i * pw / P.stripes, 0, pw / P.stripes + 1, ph); }
      c.strokeStyle = P.line; c.fillStyle = P.line; c.lineWidth = Math.max(2, P.lineM * sx);
      const inset = c.lineWidth / 2;
      c.strokeRect(inset, inset, pw - 2 * inset, ph - 2 * inset);
      c.beginPath(); c.moveTo(pw / 2, 0); c.lineTo(pw / 2, ph); c.stroke();
      c.beginPath(); c.ellipse(pw / 2, ph / 2, P.circleM * sx, P.circleM * sy, 0, 0, TAU); c.stroke();
      for (const [x0, dir] of [[0, 1], [pw, -1]]) {
        for (const [deep, wide] of [P.box, P.goalBox]) {
          const x1 = x0 + dir * deep * sx, y0 = ph / 2 - wide * sy / 2;
          c.strokeRect(Math.min(x0, x1), y0, Math.abs(x1 - x0), wide * sy);
        }
        c.beginPath(); c.arc(x0 + dir * P.spotM * sx, ph / 2, c.lineWidth, 0, TAU); c.fill();
      }
    });
  }

  // ---------- builders ----------
  function skyBackdrop() {
    const S = CFG.sky, s = new THREE.Scene();
    s.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: { top: { value: V(S.top) }, horizon: { value: V(S.horizon) }, tilt: { value: 0 } },
      depthWrite: false, depthTest: false,
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 1.0, 1.0); }`,
      fragmentShader: `
        uniform vec3 top, horizon; uniform float tilt; varying vec2 vUv;
        void main() {
          float k = clamp(vUv.y + tilt, 0.0, 1.0);
          gl_FragColor = vec4(mix(horizon, top, pow(k, 0.7)), 1.0);
          #include <colorspace_fragment>
        }`,
    })));
    return s;
  }

  const material = (color, rough = CFG.machine.rough, extra = {}) =>
    new THREE.MeshStandardMaterial({ color, roughness: rough, ...extra });

  function box(size, mat, at) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(...size), mat);
    m.position.set(...at);
    return m;
  }

  function decal(w, d, x, z) {
    const s = CFG.decal.spread, m = new THREE.Mesh(new THREE.PlaneGeometry(w * s, d * s),
      new THREE.MeshBasicMaterial({ map: layout.decalTex, transparent: true, opacity: CFG.decal.opacity, depthWrite: false }));
    m.rotation.x = -Math.PI / 2; m.position.set(x, CFG.decal.lift, z); m.renderOrder = 1;
    return m;
  }

  // the mine floor, with a hole where the dig pitch sinks and a lid of the same floor that closes
  // it until then; UVs in metres, so the lid's texture runs on from the floor's
  function makeGround({ x0, z0, x1, z1 }) {
    const G = CFG.ground, h = G.size / 2, mat = material(0xffffff, G.rough, { map: groundTexture() });
    const outline = pts => pts.map(([x, z]) => new THREE.Vector2(x, -z));
    const rect = outline([[x0, z0], [x0, z1], [x1, z1], [x1, z0]]);
    const shape = new THREE.Shape(outline([[-h, -h], [h, -h], [h, h], [-h, h]]));
    shape.holes.push(new THREE.Path(rect));
    const flat = geo => { const m = new THREE.Mesh(geo, mat); m.rotation.x = -Math.PI / 2; return m; };
    lid = flat(new THREE.ShapeGeometry(new THREE.Shape([...rect].reverse())));
    return flat(new THREE.ShapeGeometry(shape));
  }

  // straight members (truss bars, mast legs, cables) as one instanced unit box each, end to end
  function members(list, mat) {
    const mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), mat, list.length);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = V([0, 1, 0]);
    list.forEach(([a, b, t], i) => {
      const d = b.clone().sub(a), len = d.length();
      q.setFromUnitVectors(up, d.normalize());
      m.compose(a.clone().add(b).multiplyScalar(0.5), q, V([t, len, t]));
      mesh.setMatrixAt(i, m);
    });
    return mesh;
  }

  // a box truss from a to b (both on the machine's centre plane): four chords, a ring of bars at
  // every panel and a diagonal across each face of each panel
  function truss(a, b, [width, depth]) {
    const T = CFG.machine.truss, u = b.clone().sub(a), len = u.length(); u.normalize();
    const side = V([0, 0, 1]), n = side.clone().cross(u).normalize();
    const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([s, k]) => side.clone().multiplyScalar(s * width / 2).add(n.clone().multiplyScalar(k * depth / 2)));
    const panels = Math.max(1, Math.round(len / T.panel)), at = (i, c) => a.clone().addScaledVector(u, len * i / panels).add(corners[c]);
    const out = corners.map((_, c) => [at(0, c), at(panels, c), T.chord]);
    for (let i = 0; i <= panels; i++) for (let c = 0; c < 4; c++) out.push([at(i, c), at(i, (c + 1) % 4), T.brace]);
    for (let i = 0; i < panels; i++) for (let c = 0; c < 4; c++) {
      const flip = (i + c) % 2;
      out.push([at(i + flip, c), at(i + 1 - flip, (c + 1) % 4), T.brace]);
    }
    return out;
  }

  // where everything sits, worked out once from the data and the CFG shape
  function computeLayout() {
    const M = CFG.machine, Wh = M.wheel, rw = D.wheelM / 2, cx = D.lengthM * M.base.at;
    const zw = M.boom.size[0] / 2 + Wh.side + Wh.axle / 2;
    const deckTop = M.base.crawler[1] + M.base.ring.h, bodyTop = deckTop + M.body.size[1];
    const [pl, pw] = D.pitchM, pitchAt = (x0, z0) => ({ x0, z0, x1: x0 + pl, z1: z0 + pw });
    return {
      cx, rw, zw, deckTop, bodyTop,
      hub: V([rw, rw + Wh.lift, zw]),
      pivot: V([cx + M.boom.pivot[0], M.boom.pivot[1], 0]),
      apex: V([cx + M.mast.apexDx, D.heightM, 0]),
      counterEnd: V([cx + M.counter.to[0], M.counter.to[1], 0]),
      bridgeEnd: V([D.lengthM, M.bridge.endY, 0]),
      pitches: [pitchAt(0, -pw / 2), pitchAt(pl, -pw / 2)],
      dig: pitchAt(CFG.pitch.digX, pw / 2 + CFG.pitch.gap),
      decalTex: decalTexture(),
    };
  }

  function makeWheel() {
    const M = CFG.machine, Wh = M.wheel, rw = layout.rw, g = new THREE.Group();
    const steel = material(M.steel), dark = material(M.dark);
    const rimR = rw - Wh.rimInset;
    for (const s of [-1, 1]) {
      const rim = new THREE.Mesh(new THREE.TorusGeometry(rimR, Wh.rimTube, 10, 72), steel);
      rim.position.z = s * Wh.axle / 2; g.add(rim);
      for (let i = 0; i < Wh.spokes; i++) {
        const spoke = box([Wh.spokeW, rimR, Wh.spokeW], steel, [0, 0, s * Wh.axle / 2]);
        spoke.geometry.translate(0, rimR / 2, 0); spoke.rotation.z = (i / Wh.spokes) * TAU; g.add(spoke);
      }
    }
    const hub = new THREE.Mesh(new THREE.CylinderGeometry(Wh.hub, Wh.hub, Wh.axle + 1, 24), dark);
    hub.rotation.x = Math.PI / 2; g.add(hub);
    const [br, bt, bw] = Wh.bucket;
    buckets = Array.from({ length: D.buckets }, (_, i) => {
      const a = (i / D.buckets) * TAU, b = new THREE.Mesh(new THREE.BoxGeometry(br, bt, bw), material(M.bucket));
      b.position.set(Math.cos(a) * (rw - br / 2), Math.sin(a) * (rw - br / 2), 0); b.rotation.z = a + Wh.tilt;
      g.add(b);
      return b;
    });
    g.position.copy(layout.hub);
    return g;
  }

  function makeMachine() {
    const M = CFG.machine, B = M.base, T = M.truss, L = layout, g = new THREE.Group();
    const steel = material(M.steel), white = material(M.white), dark = material(M.dark);
    const [cl, ch, cw] = B.crawler, side = D.widthM / 2 - cw / 2;
    for (const [dx, z] of [[B.front, 0], [B.rear, -side], [B.rear, side]]) {
      g.add(box(B.crawler, dark, [L.cx + dx, ch / 2, z]));
    }
    const ring = new THREE.Mesh(new THREE.CylinderGeometry(B.ring.r, B.ring.r, B.ring.h, 40), steel);
    ring.position.set(L.cx, ch + B.ring.h / 2, 0); g.add(ring);
    const Bd = M.body;
    g.add(box(Bd.size, white, [L.cx + Bd.dx, L.deckTop + Bd.size[1] / 2, 0]));
    g.add(box(Bd.house, white, [L.cx + Bd.houseDx, L.bodyTop + Bd.house[1] / 2, 0]));
    const W = M.counter, cw0 = V([L.cx + W.from[0], W.from[1], 0]);
    g.add(box(W.weight, dark, [L.counterEnd.x, L.counterEnd.y - W.weight[1] / 2, 0]));
    const Br = M.bridge, bStart = V([L.cx + Br.from[0], Br.from[1], 0]), legX = D.lengthM - Br.legDx;
    g.add(box(Br.crawler, dark, [legX, Br.crawler[1] / 2, 0]));
    const boomAxis = L.hub.clone().setZ(0);
    const bars = [
      ...truss(L.pivot, boomAxis, M.boom.size), ...truss(cw0, L.counterEnd, W.size), ...truss(bStart, L.bridgeEnd, Br.size),
    ];
    const bridgeY = x => K.lerp(bStart.y, L.bridgeEnd.y, (x - bStart.x) / (L.bridgeEnd.x - bStart.x));
    for (const s of [-1, 1]) bars.push([V([legX, Br.crawler[1], s * Br.legGap]), V([legX, bridgeY(legX), s * Br.legGap]), T.leg]);
    const [fx, fz] = M.mast.foot, feet = [[-fx, -fz], [fx, -fz], [fx, fz], [-fx, fz]].map(([x, z]) => V([L.cx + x, L.bodyTop, z]));
    for (const f of feet) bars.push([f, L.apex, T.leg]);
    for (const k of M.mast.braces) {
      const ring = feet.map(f => f.clone().lerp(L.apex, k));
      ring.forEach((p, i) => bars.push([p, ring[(i + 1) % 4], T.brace]));
    }
    g.add(members(bars, steel));
    const wheelCable = L.pivot.clone().lerp(boomAxis, T.wheelCableAt);
    const cables = [];
    for (const s of [-1, 1]) {
      const top = L.apex.clone().setZ(s * T.cableGap / 2);
      cables.push([top, wheelCable.clone().setZ(s * T.cableGap / 2), T.cable], [top, L.counterEnd.clone().setZ(s * T.cableGap / 2), T.cable]);
    }
    g.add(members(cables, material(M.cable)));
    g.add(decal(D.widthM, D.widthM, L.cx, 0), decal(Br.crawler[0], Br.crawler[2], legX, 0),
          decal(D.wheelM, M.wheel.axle * 2, L.hub.x, L.hub.z));
    return g;
  }

  function makePerson() {
    const P = CFG.person, p = SPACE.mannequin(material(P.color, P.rough), P.body);
    p.pose(...P.pose);
    p.root.scale.setScalar(P.height);
    p.root.position.set(layout.hub.x + P.gap, 0, layout.zw + CFG.machine.wheel.axle / 2 + P.gap);
    p.root.add(decal(0.5, 0.5, 0, 0));
    return p.root;
  }

  function makePitches() {
    const tex = pitchTexture(), [pl, pw] = D.pitchM;
    return [...layout.pitches, layout.dig].map(p => {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(pl, pw), material(0xffffff, 0.9, { map: tex }));
      m.rotation.x = -Math.PI / 2; m.position.set((p.x0 + p.x1) / 2, CFG.pitch.y, (p.z0 + p.z1) / 2);
      return m;
    });
  }

  // an open-topped box sunk under the first pitch: seen from above, only its inner walls and floor show
  function makePit() {
    const p = layout.dig, [pl, pw] = D.pitchM, tex = strataTexture();
    const geo = new THREE.BoxGeometry(pl, 1, pw); geo.translate(0, -0.5, 0);
    const m = new THREE.Mesh(geo, material(0xffffff, 0.95, { map: tex, side: THREE.BackSide }));
    m.position.set((p.x0 + p.x1) / 2, 0, (p.z0 + p.z1) / 2);
    m.userData.tex = tex;
    return m;
  }

  // the statue on its pedestal, standing on the origin, from the two published heights
  function makeLiberty() {
    const Lb = CFG.liberty, S = Lb.statue, seg = Lb.segments, g = new THREE.Group();
    const stone = material(Lb.stone, Lb.rough), robe = material(Lb.robe, Lb.rough);
    const ped = D.liberty.groundToPedestalM, h = D.liberty.groundToTorchM - ped, fh = Lb.foundation.h * ped;
    g.add(box([Lb.foundation.w, fh, Lb.foundation.w], stone, [0, fh / 2, 0]));
    const pedestal = new THREE.Mesh(new THREE.CylinderGeometry(Lb.pedestal.top / Math.SQRT2, Lb.pedestal.w / Math.SQRT2, ped - fh, 4), stone);
    pedestal.rotation.y = Math.PI / 4; pedestal.position.y = fh + (ped - fh) / 2; g.add(pedestal);
    const at = (part, y) => { part.position.y = ped + y * h; g.add(part); return part; };
    const [ry, rb, rt] = S.robe, [cy, cr] = S.chest, [hy, hr] = S.head;
    at(new THREE.Mesh(new THREE.CylinderGeometry(rt * h, rb * h, ry * h, seg), robe), ry / 2);
    at(new THREE.Mesh(new THREE.CylinderGeometry(cr * h * 0.8, rt * h, (cy - ry) * h, seg), robe), (ry + cy) / 2);
    at(new THREE.Mesh(new THREE.SphereGeometry(hr * h, seg, seg), robe), hy);
    const C = S.crown;
    for (let i = 0; i < C.rays; i++) {
      const a = Math.PI * (0.15 + 0.7 * i / (C.rays - 1)), ray = new THREE.Mesh(new THREE.ConeGeometry(C.r * h, C.len * h, 8), robe);
      ray.rotation.z = a - Math.PI / 2;
      ray.position.set(Math.cos(a) * (hr + C.len / 2) * h, 0, 0);
      at(ray, hy + Math.sin(a) * (hr + C.len / 2));
    }
    const A = S.arm, shoulder = V([A.x * h, ped + cy * h, 0]), hand = V([A.x * h * 1.3, ped + A.top * h, 0]);
    g.add(members([[shoulder, hand, A.r * 2 * h]], robe));
    const [t0, t1, tr] = S.torch, torch = new THREE.Mesh(new THREE.CylinderGeometry(tr * h, tr * h * 0.6, (t1 - t0) * h, seg), robe);
    torch.position.x = hand.x; at(torch, (t0 + t1) / 2);
    const flame = new THREE.Mesh(new THREE.ConeGeometry(tr * h * 0.9, S.flame * h, seg),
      material(Lb.flame, 0.4, { emissive: new THREE.Color(Lb.flame), emissiveIntensity: 0.6 }));
    flame.position.x = hand.x; at(flame, t1 + S.flame / 2);
    const Tb = S.tablet, tablet = box(Tb.size.map(s => s * h), robe, [Tb.x * h, 0, Tb.size[2] * h]);
    at(tablet, Tb.y);
    g.add(decal(Lb.foundation.w, Lb.foundation.w, 0, 0));
    return g;
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    let scene;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.5, far: 20000 }));
    R.autoClear = false;
    layout = computeLayout();
    world = new THREE.Scene();
    fog = new THREE.Fog(new THREE.Color(...CFG.sky.horizon), 1, 10); world.fog = fog;
    const Lt = CFG.light, key = new THREE.DirectionalLight(0xfff1dc, Lt.power);
    key.position.set(...Lt.key);
    world.add(key, new THREE.HemisphereLight(Lt.sky, Lt.floor, Lt.ambient), makeGround(layout.dig), lid);
    sky = skyBackdrop(); skyCam = new THREE.PerspectiveCamera(CFG.fov, K.W / K.H, 0.1, 10);
    wheel = makeWheel(); person = makePerson(); pitches = makePitches(); pit = makePit(); liberty = makeLiberty();
    // beside the mast, the same distance from the height shot's camera, so the heights compare fairly
    const yaw = CFG.shot.height.yaw;
    liberty.position.copy(V([layout.apex.x, 0, 0]).add(V([Math.cos(yaw), 0, -Math.sin(yaw)]).multiplyScalar(CFG.liberty.side)));
    world.add(makeMachine(), wheel, person, ...pitches, pit, liberty);
  };

  // ---------- cameras ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const S = CFG.shot;
  function mix(a, b, p) {
    return { look: a.look.map((v, i) => K.lerp(v, b.look[i], p)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)),
             yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) };
  }
  function view(p) {
    const target = V(p.look), cp = Math.cos(p.pitch);
    camera.position.copy(target).add(V([Math.sin(p.yaw) * cp, Math.sin(p.pitch), Math.cos(p.yaw) * cp]).multiplyScalar(p.dist));
    camera.up.set(0, 1, 0); camera.lookAt(target);
    SPACE.clip(camera, Math.max(0.3, p.dist * 0.01), p.dist * 40);
    fog.near = p.dist * CFG.fog.near; fog.far = p.dist * CFG.fog.far;
  }
  const glide = (a, b, p) => view(mix(a, b, K.ease(p)));
  // a pull-back: the aim point moves in step with the distance, so the reveal reads as one move
  function zoomOut(a, b, p) {
    const dist = Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)), q = (dist - a.dist) / (b.dist - a.dist);
    view({ look: a.look.map((v, i) => K.lerp(v, b.look[i], q)), dist, yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) });
  }

  // ---------- staging ----------
  // every scene sets the whole stage: wheel turning, pitches laid out (0..1 each: the two under the
  // machine, then the one that sinks), statue risen out of the ground (0..1), pit dug (m)
  function stage(T, { pitchesOut = [0, 0, 0], statue = 0, depth = 0, pitchGlow = 0, bucketsLit = 0 } = {}) {
    wheel.rotation.z = -T * CFG.machine.wheel.spin * TAU;
    pitches.forEach((m, i) => { m.visible = pitchesOut[i] > 0; m.scale.set(Math.max(1e-3, pitchesOut[i]), 1, 1); });
    const dig = pitches[2], P = CFG.pitch;
    dig.position.y = P.y - depth;
    dig.material.emissive.setRGB(...P.glow).multiplyScalar(pitchGlow);
    pit.visible = depth > CFG.pit.open; lid.visible = !pit.visible; pit.scale.y = Math.max(1e-3, depth);
    pit.userData.tex.repeat.set(1, depth / CFG.pit.bandM / CFG.pit.bands.length);
    liberty.visible = statue > 0; liberty.position.y = (statue - 1) * D.liberty.groundToTorchM;   // rises out of the ground
    const G = CFG.machine.glow;
    buckets.forEach((b, i) => b.material.emissive.setRGB(...G).multiplyScalar(i < bucketsLit ? CFG.machine.glowLit : 0));
  }
  function frame() {
    const look = V([0, 0, -1]).applyQuaternion(camera.quaternion);
    sky.children[0].material.uniforms.tilt.value = look.y * 0.9;
    R.clear(); R.render(sky, skyCam); R.clearDepth(); R.render(world, camera);
  }

  // ---------- 2D annotations ----------
  // a dimension line between world points a and b, pushed `gap` px off to one side, text beyond it
  function dimension(a, b, text, alpha, { side = 1, color = "highlight", font = "title", textAlong = 0.5, gap = CFG.dim.gap } = {}) {
    if (alpha <= 0) return;
    const [ax, ay] = project(a), [bx, by] = project(b), Dm = CFG.dim, c = K.ctx;
    const len = Math.hypot(bx - ax, by - ay) || 1, nx = -(by - ay) / len * side, ny = (bx - ax) / len * side;
    const o = gap, p1 = [ax + nx * o, ay + ny * o], p2 = [bx + nx * o, by + ny * o];
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color); c.lineWidth = Dm.width;
    c.shadowColor = K.color("shadow"); c.shadowBlur = 8;
    c.beginPath(); c.moveTo(...p1); c.lineTo(...p2);
    for (const [x, y] of [p1, p2]) { c.moveTo(x - nx * Dm.tick, y - ny * Dm.tick); c.lineTo(x + nx * Dm.tick, y + ny * Dm.tick); }
    c.stroke(); c.restore();
    if (!text) return;
    // the label clears the line by textGap whatever the line's angle: its half-extent along the normal
    const w = K.measure(text, font), h = K.measure("M", font), d = Dm.textGap + Math.abs(nx) * w / 2 + Math.abs(ny) * h / 2;
    const tx = K.lerp(p1[0], p2[0], textAlong) + nx * d, ty = K.lerp(p1[1], p2[1], textAlong) + ny * d;
    K.text(text, K.clamp(tx, CFG.edge + w / 2, K.W - CFG.edge - w / 2), ty, { font, color, alpha });
  }
  // a pill centred on a world point, lifted `lift` px, kept inside the frame
  function pillAt(p, text, alpha, { color = "text", lift = 0, font = "small" } = {}) {
    if (alpha <= 0) return;
    const [x, y] = project(p), w = K.measure(text, font) / 2 + 40;
    K.pill(text, K.clamp(x, CFG.edge + w, K.W - CFG.edge - w), y - lift, { alpha, color, font });
  }
  function dashed(a, b, alpha) {
    if (alpha <= 0) return;
    const [ax, ay] = project(a), [bx, by] = project(b), c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = 3; c.setLineDash([18, 14]);
    c.beginPath(); c.moveTo(ax, ay); c.lineTo(bx, by); c.stroke(); c.restore();
  }
  const title = (text, alpha, y = CFG.titleY) => K.text(text, K.W / 2, K.H * y, { font: "title", color: "highlight", alpha });
  const fadeIn = (t, t0) => K.seg(t, t0 - 0.15, t0 + 0.15);

  const digDepth = () => D.dailyM3 / (D.pitchM[0] * D.pitchM[1]);
  const statueTop = () => liberty.position.clone().setY(D.liberty.groundToTorchM);

  // ---------- scenes ----------
  window.SCENES = {
    // Stand beside this wheel and you almost disappear. But do not stop there: the digger behind it
    // outweighs the Eiffel Tower by over 4,000 tonnes.
    hook(t, sc, T) {
      const tb = at(sc, "But", 3.0), to = at(sc, "outweighs", 5.8), te = at(sc, "Eiffel", 6.6), tk = at(sc, "4,000", 8.3);
      if (t < tb) view(mix(S.near, S.nearIn, K.seg(t, 0, tb)));   // a slow push-in, then the pull-back
      else zoomOut(S.nearIn, S.reveal, K.ease(K.seg(t, tb, te + 0.4)));
      stage(T);
      frame();
      const head = person.position.clone().setY(CFG.person.height);
      pillAt(head, "You", K.seg(t, 0.2, 0.5) * (1 - K.seg(t, tb, tb + 0.4)), { font: "label", lift: CFG.labelLift });
      title(`${group(D.tonnes)} tonnes`, fadeIn(t, to));
      K.pill(`Eiffel Tower · ${group(D.eiffelTonnes)} tonnes`, K.W / 2, K.H * CFG.titleY + 90, { font: "small", alpha: fadeIn(t, te) });
      K.text(`${group(D.tonnes - D.eiffelTonnes)} tonnes heavier`, K.W / 2, K.H * CFG.titleY + 175,
        { font: "label", color: "highlight", alpha: fadeIn(t, tk) });
    },

    // The wheel alone is 21.6 meters across, with 18 buckets.
    wheel(t, sc, T) {
      const tw = at(sc, "21.6", 1.4), tn = at(sc, "18", 3.2);
      glide(S.reveal, S.wheel, K.seg(t, 0, Math.max(1, tw - 0.1)));
      stage(T, { bucketsLit: Math.floor(K.clamp((t - tn + 0.2) / CFG.bucketStagger, 0, D.buckets)) });
      frame();
      const h = layout.hub, r = layout.rw;
      dimension(V([h.x - r, h.y - r, h.z]), V([h.x - r, h.y + r, h.z]), metres(D.wheelM), fadeIn(t, tw), { side: -1 });
      pillAt(V([h.x, h.y + r, h.z]), `${D.buckets} buckets`, fadeIn(t, tn), { font: "label", color: "highlight", lift: CFG.labelLift });
    },

    // End to end, it runs 220 meters, longer than 2 football pitches.
    length(t, sc, T) {
      const tl = at(sc, "220", 1.3), tf = at(sc, "football", 3.6), P = CFG.pitch, [pl, pw] = D.pitchM;
      glide(S.wheel, S.length, K.seg(t, 0, Math.max(1.2, tl)));
      const out = [0, 1].map(i => K.easeOut(K.seg(t, tf - 0.3 + i * P.stagger, tf - 0.3 + i * P.stagger + P.rise)));
      stage(T, { pitchesOut: [...out, 0] });
      frame();
      // two parallel lines along the far side, where the frame has room: the machine's length, and
      // further out the two pitches'
      const far = -pw / 2 - P.dimGap;
      dimension(V([0, 0, far]), V([D.lengthM, 0, far]), metres(D.lengthM), fadeIn(t, tl), { side: -1, textAlong: P.labelAlong[0] });
      dimension(V([0, 0, far]), V([2 * pl, 0, far]), `2 pitches · ${metres(2 * pl)}`, K.seg(t, tf + 0.6, tf + 0.9),
        { side: -1, font: "label", color: "label", textAlong: P.labelAlong[1], gap: P.secondGap });
    },

    // Its top stands 94.5 meters high, taller than the Statue of Liberty, pedestal and all.
    height(t, sc, T) {
      const th = at(sc, "94.5", 1.0), ts = at(sc, "Statue", 2.9), tp = at(sc, "pedestal", 4.6);
      glide(S.length, S.height, K.seg(t, 0, Math.max(1.2, th)));
      stage(T, { pitchesOut: [1, 1, 0], statue: K.easeOut(K.seg(t, ts - 0.4, ts - 0.4 + CFG.liberty.rise)) });
      frame();
      dimension(V([layout.apex.x, 0, 0]), layout.apex, metres(D.heightM), fadeIn(t, th), { side: -1 });
      const top = statueTop();
      dashed(layout.apex, V([top.x, D.heightM, top.z]), K.seg(t, tp - 0.2, tp + 0.2));
      pillAt(top, `Statue of Liberty · ${metres(Math.round(D.liberty.groundToTorchM))}`, K.seg(t, ts + 0.3, ts + 0.6), { lift: CFG.labelLift });
    },

    // In 1 day, it digs out 240,000 cubic meters: a football pitch, dug over 33 meters deep.
    dig(t, sc, T) {
      const td = at(sc, "day,", 0.5), tv = at(sc, "240,000", 1.6), tp = at(sc, "football", 4.0), tg = at(sc, "dug", 4.6), t33 = at(sc, "33", 5.6);
      const depth = digDepth(), P = CFG.pitch;
      glide(S.height, S.dig, K.seg(t, 0, Math.max(1.2, tv)));
      stage(T, { pitchesOut: [1, 1, K.easeOut(K.seg(t, tp - 0.3, tp - 0.3 + P.rise))], statue: 1 - K.ease(K.seg(t, 0, CFG.liberty.rise)),
                 depth: depth * K.ease(K.seg(t, tg - 0.1, t33 + 0.4)), pitchGlow: K.seg(t, tp, tp + 0.3) * (1 - K.seg(t, tg, tg + 0.8)) });
      frame();
      title("1 day", fadeIn(t, td));
      K.text(`${group(D.dailyM3)} m³`, K.W / 2, K.H * CFG.statY, { font: "title", color: "text", alpha: fadeIn(t, tv) });
      const p = layout.dig;
      dimension(V([p.x0, 0, p.z0]), V([p.x0, -depth, p.z0]), metres(Math.round(depth * 10) / 10), fadeIn(t, t33), { side: -1 });
    },

    // The heaviest vehicle on land is a shovel, run by just 5 people. Follow for more.
    follow(t, sc, T) {
      const th = at(sc, "heaviest", 0.2), t5 = at(sc, "5", 2.6), tf = at(sc, "Follow", 3.6);
      if (t < CFG.settle) glide(S.dig, S.end, K.seg(t, 0, CFG.settle));
      else view(mix(S.end, S.endTo, K.seg(t, CFG.settle, sc.duration)));   // a slow, even drift to the end
      stage(T, { pitchesOut: [1, 1, 1], depth: digDepth() });
      frame();
      title("Heaviest land vehicle", fadeIn(t, th));
      K.text(`${group(D.tonnes)} tonnes · crew of ${D.crew}`, K.W / 2, K.H * CFG.titleY + 90, { font: "label", alpha: fadeIn(t, t5) });
      K.pill("Follow for more", K.W / 2, K.H * CFG.titleY + CFG.followGap, { font: "label", alpha: K.seg(t, tf - 0.1, tf + 0.2) });
    },
  };
})();
