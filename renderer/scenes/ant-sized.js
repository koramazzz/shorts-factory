// 3D overlay for "what if you were the size of an ant": a faceless grey mannequin and a small ant on
// paving at the foot of a tall generic tower (1 world unit = 1 m). The mannequin falls past the tower
// and shrinks mid-fall (the facade's rush slows to a crawl), lands unhurt and is caught in a drop of
// water; then the square-cube numbers, gravity against air, the two fall speeds, the water film a bath
// leaves, and the same film at ant size swelling into a drop. The last shot is the first one, so the
// video loops. Sizes, speeds and the shrink factor come from topic.json data; framing, look and timing
// live in CFG. No shadow maps: a soft dark decal grounds each object.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    anisotropy: 2,                                  // texture filtering: higher is sharper at grazing angles but slow on CI's software GPU
    sky: { px: 256, stops: [[0, "#2f63a8"], [0.6, "#8db8e0"], [1, "#dde8f0"]] },
    fog: { color: "#dde8f0", near: 150, far: 900 },
    light: { dir: [-0.5, 0.9, 0.6], power: 2.3, sky: 0xdfeaff, floor: 0x6a645c, ambient: 0.9 },
    clip: { near: 0.02, far: 100, farMin: 1200 },   // near and far as multiples of the camera distance (far at least farMin m)
    ground: {
      size: 4000, segments: 32, warp: 4,             // vertices crowd toward the origin (|u|^warp), so positions stay precise at ant scale
      paving: { tileM: 1.2, px: 512, slabs: 2, seam: 5, base: [170, 162, 152], vary: 12, grain: 18, seamColor: [132, 125, 117],
                offset: 0.25 },                          // offset: in tiles, so the figure's spot is mid-slab, not on a joint
      grit: { tileM: 0.006, px: 512, grains: 1600, size: [3, 12], base: [156, 149, 140], vary: 70, seed: 9 },
      gritNear: 0.03, gritFar: 0.15, shade: 0.92,   // grit shows on ground closer than gritNear..gritFar m
    },
    tower: { width: 40, height: 340, depth: 30, front: -4, bay: [3, 3.6], px: 256, wall: "#c4c8ce",
             glass: ["#4f6a86", "#a7c1d6"], frame: "#3b4048", window: [0.74, 0.64], rough: 0.55, metal: 0.15 },
    person: {
      color: 0x9aa3ad, rough: 0.6,
      body: { head: { r: 0.065, y: 0.925 }, torso: { r: 0.1, len: 0.22, y: 0.68 },
              arm: { r: 0.032, len: 0.3, x: 0.15, at: 0.82 }, leg: { r: 0.045, len: 0.4, x: 0.06, at: 0.5 } },
      stand: [0.08, 0.03], spread: [1.9, 0.32], struggle: [2.45, 0.22],   // [arm, leg] spread, radians
      wave: { amp: 0.4, rate: 7 },                    // arms flailing in the drop
      wobble: { amp: 0.06, perM: 0.35 },              // a falling body rocks with height fallen (rad, cycles per m)
      skinTint: 0.45, weightTint: 0.5,                // emissive glow while skin or weight is named
    },
    ant: {
      at: [1.35, 0, -0.25], face: -1.87,              // where it stands (shrunk-body heights from the figure); heading (rad)
      color: 0x2a1c14, rough: 0.32, lift: 0.16,       // lift: body height above the ground, in ant lengths
      head: { at: 0.37, r: [0.12, 0.1, 0.12] }, mesosoma: { at: 0.12, r: [0.17, 0.075, 0.07] },
      petiole: { at: -0.07, r: 0.05 }, gaster: { at: -0.3, r: [0.21, 0.16, 0.16] },
      legs: [[0.2, 0.14, 0.27], [0.12, 0.0, 0.0], [0.04, -0.12, -0.3]],   // [attach x, knee dx, foot dx]
      legSpread: [0.05, 0.22, 0.36], knee: 0.26, legR: [0.022, 0.016],     // [hip, knee, foot] z; knee height; femur, tibia radius
      antenna: { base: [0.45, 0.2, 0.05], elbow: [0.5, 0.42, 0.14], tip: [0.72, 0.3, 0.2], r: 0.012 },
      spin: 1.6, tilt: 0.5,                           // while falling: turns per second, roll
    },
    water: { tint: [0.42, 0.68, 0.95], edge: [0.9, 0.96, 1.0], alpha: 0.22, rim: 0.85, spec: 220, shine: 1.3,
             minPad: 0.006 },                          // the film is drawn at least this thick (body heights) so it shows at full size
    drop: { radius: 0.9, squash: 0.82, spread: 1.12, rise: 0.55, freeScale: 0.85, from: 9,   // in shrunk-body heights
            wobble: { amp: 0.07, rate: 17, decay: 3.2 }, fallS: 0.35, growS: 0.5 },
    puddle: { radius: 0.32, lift: 0.002 },           // m, under the wet full-size figure
    decal: { px: 128, size: 0.6, antSize: 1.5, opacity: 0.45 },
    fall: { x: 17, z: -1.5, hookY: 170, airY: 200, fullY: 320, steps: 240 },   // falling column (m) and start heights, high
                                                                               // enough that no shot reaches the ground, and the loop's lead-in stays below the roof
    land: { from: 2.6, arms: 0.5 },                    // the hook's landing: start height in body heights, seconds to lower the arms
    antLand: 0.25,                                   // the ant lands this long after "walk"
    tau: 0.3,                                       // seconds a sudden drag takes to bleed off the extra speed
    // shots, in body heights around an anchor: look offset, distance, yaw (radians round from +z), pitch
    shot: {
      fallSide: { look: [0, 0, 0], dist: 4.6, yaw: 0.75, pitch: 0.35 },
      airSide: { look: [0, 0.05, 0], dist: 4.6, yaw: -0.45, pitch: 0.15 },
      fallTop: { look: [0, 0, 0], dist: 4.6, yaw: 0.25, pitch: 1.2 },
      ground: { look: [0.65, 0.8, 0], dist: 6.6, yaw: 0.3, pitch: 0.06 },
      groundNear: { look: [0.5, 0.7, 0], dist: 5.6, yaw: 0.28, pitch: 0.08 },
      dropView: { look: [0.25, 0.6, 0], dist: 4.4, yaw: 0.25, pitch: 0.15 },
      close: { look: [0, 0.55, 0], dist: 2.6, yaw: 0.3, pitch: 0.1 },
      side: { look: [0.7, 0.45, 0], dist: 6.4, yaw: 0.1, pitch: 0.12 },
      orbit: { look: [0.7, 0.45, 0], dist: 6.6, yaw: 0.7, pitch: 0.3 },
      antFall: { look: [0, 0, 0], dist: 5.5, yaw: 0.5, pitch: 0.15 },
      bath: { look: [0, 0.55, 0], dist: 2.5, yaw: 0.35, pitch: 0.08 },
      trap: { look: [0.1, 0.6, 0], dist: 3.6, yaw: 0.3, pitch: 0.12 },
      wide: { look: [0.8, 0.9, 0], dist: 8.5, yaw: 0.45, pitch: 0.1 },
    },
    streaks: { count: 16, seed: 4, len: [120, 320], width: 2, pxPerM: 260, alpha: 0.22 },
    arrow: { len: 230, width: 14, head: 34, gap: 70, maxRatio: 2.4, labelGap: 46 },
    balance: { y: 0.13, beam: 520, post: 120, hang: 90, pan: 70, tilt: 0.28, drop: 34, icon: 30 },
    titleY: 0.12, statY: 0.16, pillGap: 100, rowGap: 92, edge: 70, dim: { gap: 90, tick: 14, width: 4 },
  };
  let K, D, R, scene, camera, person, coatDepth, coat, ant, drop, puddle, personDecal, antDecal, personMat;
  const { V } = SPACE;
  const TAU = Math.PI * 2;

  // ---------- sizes and speeds from the data ----------
  const fullH = () => D.personM;
  const tinyH = () => D.personM / D.shrink;
  const heightAt = p => fullH() * Math.pow(D.shrink, -p);           // p: 0 full size .. 1 shrunk
  const kmh = v => v / 3.6;                                          // km/h to m/s
  const vYou = () => kmh(D.fallKmh.you), vAnt = () => kmh(D.fallKmh.ant);
  // terminal speed for a body h tall, on a log scale between the two measured ends
  const terminal = h => Math.exp(K.lerp(Math.log(vYou()), Math.log(vAnt()), Math.log(fullH() / h) / Math.log(D.shrink)));
  const filmM = () => D.filmMm / 1000;
  const group = n => Math.round(n).toLocaleString("en-US");
  const mm = m => `${+(m * 1000).toFixed(1)} mm`;

  // height after falling for t seconds from y0 at speed(t) m/s
  function fallen(y0, speed, t) {
    const n = Math.max(1, Math.ceil(t * CFG.fall.steps)), dt = t / n;
    let y = y0;
    for (let i = 0; i < n; i++) y -= speed((i + 0.5) * dt) * dt;
    return y;
  }

  // ---------- textures ----------
  function canvasTexture(w, h, paint, color = true) {
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    paint(cv.getContext("2d"), w, h);
    const tex = new THREE.CanvasTexture(cv);
    if (color) tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = Math.min(CFG.anisotropy, R.capabilities.getMaxAnisotropy());
    return tex;
  }
  const repeat = tex => { tex.wrapS = tex.wrapT = THREE.RepeatWrapping; return tex; };
  const rgb = (c, k = 0) => `rgb(${c[0] + k},${c[1] + k},${c[2] + k})`;

  // square paving slabs with dark seams and a fine speckle
  function pavingTexture() {
    const P = CFG.ground.paving, r = K.rng(5);
    return repeat(canvasTexture(P.px, P.px, (c, w) => {
      const s = w / P.slabs;
      for (let i = 0; i < P.slabs; i++) for (let j = 0; j < P.slabs; j++) {
        c.fillStyle = rgb(P.base, Math.round((r() - 0.5) * P.vary)); c.fillRect(i * s, j * s, s, s);
      }
      const img = c.getImageData(0, 0, w, w);
      for (let k = 0; k < w * w; k++) {
        const n = (r() - 0.5) * P.grain;
        for (let ch = 0; ch < 3; ch++) img.data[k * 4 + ch] += n;
      }
      c.putImageData(img, 0, 0);
      c.strokeStyle = rgb(P.seamColor); c.lineWidth = P.seam;
      for (let i = 0; i <= P.slabs; i++) {
        c.beginPath(); c.moveTo(i * s, 0); c.lineTo(i * s, w); c.moveTo(0, i * s); c.lineTo(w, i * s); c.stroke();
      }
    }));
  }
  // what the same paving looks like from an ant's height: loose grains of grit
  function gritTexture() {
    const G = CFG.ground.grit, r = K.rng(G.seed);
    return repeat(canvasTexture(G.px, G.px, (c, w) => {
      c.fillStyle = rgb(G.base); c.fillRect(0, 0, w, w);
      for (let i = 0; i < G.grains; i++) {
        const x = r() * w, y = r() * w, rad = K.lerp(G.size[0], G.size[1], r() * r()), k = Math.round((r() - 0.5) * G.vary);
        for (const [dx, dy] of [[0, 0], [w, 0], [-w, 0], [0, w], [0, -w]]) {   // wrap so the tile repeats seamlessly
          const g = c.createRadialGradient(x + dx - rad * 0.3, y + dy - rad * 0.3, rad * 0.1, x + dx, y + dy, rad);
          g.addColorStop(0, rgb(G.base, k + 30)); g.addColorStop(1, rgb(G.base, k - 25));
          c.fillStyle = g; c.beginPath(); c.arc(x + dx, y + dy, rad, 0, TAU); c.fill();
        }
      }
    }));
  }
  // one bay of the tower: wall, framed window, glass reflecting the sky
  function facadeTexture() {
    const T = CFG.tower, s = T.px;
    const tex = repeat(canvasTexture(s, s, (c) => {
      c.fillStyle = T.wall; c.fillRect(0, 0, s, s);
      const ww = s * T.window[0], wh = s * T.window[1], x = (s - ww) / 2, y = (s - wh) / 2;
      const g = c.createLinearGradient(0, y, 0, y + wh);
      g.addColorStop(0, T.glass[1]); g.addColorStop(1, T.glass[0]);
      c.fillStyle = g; c.fillRect(x, y, ww, wh);
      c.strokeStyle = T.frame; c.lineWidth = s * 0.02; c.strokeRect(x, y, ww, wh);
      c.beginPath(); c.moveTo(s / 2, y); c.lineTo(s / 2, y + wh); c.stroke();
    }));
    tex.repeat.set(T.width / T.bay[0], T.height / T.bay[1]);
    return tex;
  }
  function skyTexture() {
    return canvasTexture(2, CFG.sky.px, (c, w, h) => {
      const g = c.createLinearGradient(0, 0, 0, h);
      for (const [at, col] of CFG.sky.stops) g.addColorStop(at, col);
      c.fillStyle = g; c.fillRect(0, 0, w, h);
    });
  }
  function decalTexture() {
    const s = CFG.decal.px;
    return canvasTexture(s, s, (c) => {
      const g = c.createRadialGradient(s / 2, s / 2, s * 0.12, s / 2, s / 2, s / 2);
      g.addColorStop(0, "rgba(0,0,0,1)"); g.addColorStop(1, "rgba(0,0,0,0)");
      c.fillStyle = g; c.fillRect(0, 0, s, s);
    });
  }

  // ---------- materials ----------
  // the ground blends paving (far) into grit (near), by each pixel's distance from the camera
  function groundMaterial() {
    const G = CFG.ground, F = CFG.fog;
    return new THREE.ShaderMaterial({
      uniforms: {
        paving: { value: pavingTexture() }, grit: { value: gritTexture() },
        pavingTile: { value: G.paving.tileM }, pavingOffset: { value: G.paving.offset }, gritTile: { value: G.grit.tileM },
        gritNear: { value: G.gritNear }, gritFar: { value: G.gritFar }, shade: { value: G.shade },
        fogColor: { value: new THREE.Color(F.color) }, fogNear: { value: F.near }, fogFar: { value: F.far },
      },
      vertexShader: `
        varying vec3 vPos;
        void main() { vec4 wp = modelMatrix * vec4(position, 1.0); vPos = wp.xyz; gl_Position = projectionMatrix * viewMatrix * wp; }`,
      fragmentShader: `
        uniform sampler2D paving, grit; uniform vec3 fogColor;
        uniform float pavingTile, pavingOffset, gritTile, gritNear, gritFar, shade, fogNear, fogFar;
        varying vec3 vPos;
        void main() {
          float d = distance(cameraPosition, vPos);
          vec3 far = texture2D(paving, vPos.xz / pavingTile + pavingOffset).rgb, near = texture2D(grit, vPos.xz / gritTile).rgb;
          vec3 col = mix(near, far, smoothstep(gritNear, gritFar, d)) * shade;
          gl_FragColor = vec4(mix(col, fogColor, smoothstep(fogNear, fogFar, d)), 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }

  // clear water: faint in the middle, bright at grazing angles, with a sharp sun glint
  function waterMaterial() {
    const Wt = CFG.water;
    return new THREE.ShaderMaterial({
      uniforms: {
        tint: { value: new THREE.Color().setRGB(...Wt.tint) }, edge: { value: new THREE.Color().setRGB(...Wt.edge) },
        lightDir: { value: V(CFG.light.dir).normalize() }, alpha: { value: Wt.alpha }, rim: { value: Wt.rim },
        spec: { value: Wt.spec }, shine: { value: Wt.shine }, fade: { value: 1 },
      },
      transparent: true, depthWrite: false, depthFunc: THREE.LessEqualDepth,
      vertexShader: `
        varying vec3 vN, vView;
        void main() {
          vec4 mv = modelViewMatrix * vec4(position, 1.0);
          vN = normalize(normalMatrix * normal); vView = mv.xyz;
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `
        uniform vec3 tint, edge, lightDir; uniform float alpha, rim, spec, shine, fade;
        varying vec3 vN, vView;
        void main() {
          vec3 n = normalize(vN), v = normalize(-vView), l = normalize((viewMatrix * vec4(lightDir, 0.0)).xyz);
          float f = pow(1.0 - max(dot(n, v), 0.0), 3.0), s = pow(max(dot(n, normalize(l + v)), 0.0), spec);
          gl_FragColor = vec4(mix(tint, edge, f) + vec3(s * shine), clamp((alpha + rim * f + s) * fade, 0.0, 1.0));
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }

  // ---------- builders ----------
  function makeGround() {
    const G = CFG.ground, geo = new THREE.PlaneGeometry(2, 2, G.segments, G.segments), pos = geo.attributes.position;
    const warp = u => Math.sign(u) * Math.pow(Math.abs(u), G.warp) * G.size / 2;
    for (let i = 0; i < pos.count; i++) pos.setXY(i, warp(pos.getX(i)), warp(pos.getY(i)));
    const m = new THREE.Mesh(geo, groundMaterial());
    m.rotation.x = -Math.PI / 2;
    return m;
  }
  function makeTower() {
    const T = CFG.tower, m = new THREE.Mesh(new THREE.BoxGeometry(T.width, T.height, T.depth),
      new THREE.MeshStandardMaterial({ map: facadeTexture(), roughness: T.rough, metalness: T.metal }));
    m.position.set(0, T.height / 2, T.front - T.depth / 2);
    return m;
  }
  function makeDecal(size) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: decalTexture(), transparent: true,
      opacity: CFG.decal.opacity, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
    m.rotation.x = -Math.PI / 2; m.userData.size = size;
    return m;
  }
  // the figure, plus a water coat drawn in two passes (depth, then colour) so overlapping parts
  // read as one surface
  function makePerson() {
    const P = CFG.person;
    personMat = new THREE.MeshStandardMaterial({ color: P.color, roughness: P.rough });
    const body = SPACE.mannequin(personMat, P.body);
    coatDepth = SPACE.mannequin(new THREE.MeshBasicMaterial({ colorWrite: false }), P.body);
    coat = SPACE.mannequin(waterMaterial(), P.body);
    for (const m of coatDepth.parts) m.renderOrder = 1;
    for (const m of coat.parts) m.renderOrder = 2;
    body.root.add(coatDepth.root, coat.root);
    return body;
  }
  // a capsule from point a to point b
  function segment(a, b, r, material) {
    const dir = b.clone().sub(a), len = dir.length();
    const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, len, 6, 12), material);
    m.position.copy(a).add(b).multiplyScalar(0.5);
    m.quaternion.setFromUnitVectors(V([0, 1, 0]), dir.normalize());
    return m;
  }
  // a small worker ant, 1 unit long, head toward +x, standing on the origin
  function makeAnt() {
    const A = CFG.ant, g = new THREE.Group(), mat = new THREE.MeshStandardMaterial({ color: A.color, roughness: A.rough });
    const blob = (x, r, y = A.lift) => {
      const [rx, ry, rz] = Array.isArray(r) ? r : [r, r, r];
      const m = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 20), mat); m.position.set(x, y, 0); m.scale.set(rx, ry, rz); g.add(m);
    };
    blob(A.head.at, A.head.r); blob(A.mesosoma.at, A.mesosoma.r); blob(A.petiole.at, A.petiole.r); blob(A.gaster.at, A.gaster.r);
    const [hip, kneeZ, footZ] = A.legSpread;
    for (const [x, knee, foot] of A.legs) for (const k of [-1, 1]) {
      const a = V([x, A.lift, k * hip]), b = V([x + knee, A.knee, k * kneeZ]), c = V([x + foot, 0, k * footZ]);
      g.add(segment(a, b, A.legR[0], mat), segment(b, c, A.legR[1], mat));
    }
    const An = A.antenna;
    for (const k of [-1, 1]) {
      const [p0, p1, p2] = [An.base, An.elbow, An.tip].map(([x, y, z]) => V([x, y, k * z]));
      g.add(segment(p0, p1, An.r, mat), segment(p1, p2, An.r, mat));
    }
    return g;
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.001, far: CFG.clip.farMin }));
    scene.background = skyTexture();
    scene.fog = new THREE.Fog(new THREE.Color(CFG.fog.color), CFG.fog.near, CFG.fog.far);
    const L = CFG.light, sun = new THREE.DirectionalLight(0xfff2e0, L.power);
    sun.position.copy(V(L.dir).normalize());
    scene.add(sun, new THREE.HemisphereLight(L.sky, L.floor, L.ambient));
    person = makePerson(); ant = makeAnt();
    drop = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 48), waterMaterial()); drop.renderOrder = 3;
    puddle = new THREE.Mesh(new THREE.CircleGeometry(1, 64), waterMaterial()); puddle.rotation.x = -Math.PI / 2; puddle.renderOrder = 3;
    personDecal = makeDecal(CFG.decal.size); antDecal = makeDecal(CFG.decal.antSize);
    scene.add(makeGround(), makeTower(), person.root, ant, drop, puddle, personDecal, antDecal);
  };

  // ---------- staging ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const S = CFG.shot, P = CFG.person;
  const UP = new THREE.Quaternion();
  // face down, head along +x: the belly-to-earth position of a falling body
  const PRONE = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(V([0, 0, -1]), V([1, 0, 0]), V([0, -1, 0])));

  function reset() {
    for (const o of [drop, puddle, personDecal, antDecal, coat.root, coatDepth.root]) o.visible = false;
    ant.visible = false;
    person.root.visible = true;
    personMat.emissive.setRGB(0, 0, 0);
  }
  function placeDecal(d, x, z, size) {
    d.visible = true; d.position.set(x, size * 0.002, z); d.scale.set(size * d.userData.size, size * d.userData.size, 1);
  }
  // the figure h tall standing at (x, y, z), limbs spread by pose [arm, leg]
  function stand(h, pose = P.stand, [x, y, z] = [0, 0, 0]) {
    person.root.position.set(x, y, z); person.root.scale.setScalar(h); person.root.quaternion.copy(UP);
    person.pose(...pose); coat.pose(...pose); coatDepth.pose(...pose);
    if (y <= 0) placeDecal(personDecal, x, z, h);
  }
  // the figure h tall falling belly-down at pos, rocking with the height it has fallen
  function prone(h, pos) {
    const Wb = P.wobble, phase = pos.y * Wb.perM * TAU;
    person.root.scale.setScalar(h);
    person.root.quaternion.copy(PRONE).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(Wb.amp * Math.sin(phase), 0, Wb.amp * Math.cos(phase * 0.7))));
    person.root.position.copy(pos).sub(V([0, h / 2, 0]).applyQuaternion(person.root.quaternion));   // centred on pos
    person.pose(...P.spread);
  }
  // arms flailing inside water, from time t0
  function struggle(t, t0) {
    const Wv = P.wave, k = K.seg(t, t0, t0 + 0.3), arm = K.lerp(P.stand[0], P.struggle[0], k) + Wv.amp * k * Math.sin((t - t0) * Wv.rate);
    for (const m of [person, coat, coatDepth]) m.pose(arm, K.lerp(P.stand[1], P.struggle[1], k));
  }
  // the water film: pad m thick on a figure h tall, faded by alpha
  function wet(h, pad, alpha) {
    if (alpha <= 0) return;
    coat.root.visible = coatDepth.root.visible = true;
    const local = Math.max(pad / h, CFG.water.minPad);
    coat.inflate(local); coatDepth.inflate(local);
    coat.parts[0].material.uniforms.fade.value = alpha;
  }
  // where the ant stands: beside the shrunk figure at the origin
  function antHome() {
    const h = tinyH(), [ax, , az] = CFG.ant.at;
    return V([ax * h, 0, az * h]);
  }
  function showAnt(pos = antHome(), spin = 0, tilt = 0) {
    const s = D.antMm / 1000;
    ant.visible = true; ant.position.copy(pos); ant.scale.setScalar(s);
    ant.rotation.set(tilt, CFG.ant.face + spin, 0);
    if (pos.y <= 0) placeDecal(antDecal, pos.x, pos.z, s);
  }
  // a drop of water on the ground around the origin, `land` seconds after it touched down (null:
  // still falling, `fallP` of the way down); grow scales it up from nothing
  function showDrop(h, { land = null, fallP = 1, grow = 1 } = {}) {
    const Dp = CFG.drop, r = Dp.radius * h * grow;
    drop.visible = grow > 0;
    if (land === null) {
      const rf = r * Dp.freeScale;
      drop.scale.setScalar(rf); drop.position.set(0, rf + (1 - fallP) * Dp.from * h, 0);
      return;
    }
    const Wb = Dp.wobble, s = 1 + Wb.amp * Math.exp(-Wb.decay * land) * Math.sin(Wb.rate * land);
    const ry = r * Dp.squash * s, rx = r * Dp.spread / Math.sqrt(s);
    drop.scale.set(rx, ry, rx); drop.position.set(0, ry * Dp.rise, 0);
  }

  // ---------- camera ----------
  function view(anchor, s, h) {
    const target = anchor.clone().add(V(s.look).multiplyScalar(h)), cp = Math.cos(s.pitch), dist = s.dist * h;
    camera.position.copy(target).add(V([Math.sin(s.yaw) * cp, Math.sin(s.pitch), Math.cos(s.yaw) * cp]).multiplyScalar(dist));
    camera.up.set(0, 1, 0); camera.lookAt(target);
    SPACE.clip(camera, dist * CFG.clip.near, Math.max(dist * CFG.clip.far, CFG.clip.farMin));
  }
  const mix = (a, b, p) => ({ look: a.look.map((v, i) => K.lerp(v, b.look[i], p)), dist: Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)),
                              yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) });
  const ORIGIN = V([0, 0, 0]);
  const column = y => V([CFG.fall.x, y, CFG.fall.z]);

  // ---------- 2D annotations ----------
  // rushing air past a fast fall: streaks that climb the frame as the body drops (y: metres fallen)
  function streaks(y, alpha) {
    if (alpha <= 0.01) return;
    const St = CFG.streaks, r = K.rng(St.seed), c = K.ctx;
    c.save(); c.strokeStyle = "#ffffff"; c.lineWidth = St.width; c.lineCap = "round";
    for (let i = 0; i < St.count; i++) {
      const x = r() * K.W, len = K.lerp(St.len[0], St.len[1], r()), off = r() * (K.H + len);
      const top = ((off + y * St.pxPerM) % (K.H + len) + K.H + len) % (K.H + len) - len;
      c.globalAlpha = alpha * St.alpha * (0.4 + 0.6 * r());
      c.beginPath(); c.moveTo(x, top); c.lineTo(x, top + len); c.stroke();
    }
    c.restore();
  }
  // an arrow from (x, y) running len px down (dir 1) or up (dir -1), its label beyond the tip
  function arrow(x, y, len, dir, color, label, alpha) {
    if (alpha <= 0 || len <= 0) return;
    const A = CFG.arrow, c = K.ctx, y0 = y + dir * A.gap, y1 = y0 + dir * len;
    c.save(); c.globalAlpha = alpha; c.fillStyle = c.strokeStyle = K.color(color);
    c.shadowColor = K.color("shadow"); c.shadowBlur = 10;
    c.lineWidth = A.width; c.lineCap = "round";
    c.beginPath(); c.moveTo(x, y0); c.lineTo(x, y1 - dir * A.head * 0.6); c.stroke();
    c.beginPath(); c.moveTo(x - A.head * 0.7, y1 - dir * A.head); c.lineTo(x + A.head * 0.7, y1 - dir * A.head); c.lineTo(x, y1); c.closePath(); c.fill();
    c.restore();
    K.text(label, x, y1 + dir * A.labelGap, { font: "label", color, alpha });
  }
  // a beam balance: you on the left pan, the clinging water on the right, tipped by k (0 level, 1 full tilt)
  function balance(alpha, k) {
    if (alpha <= 0) return;
    const B = CFG.balance, c = K.ctx, cx = K.W / 2, cy = K.H * B.y, a = B.tilt * k, half = B.beam / 2;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("text"); c.fillStyle = K.color("text"); c.lineWidth = 6;
    c.shadowColor = K.color("shadow"); c.shadowBlur = 12;
    c.beginPath(); c.moveTo(cx, cy); c.lineTo(cx - 36, cy + B.post); c.lineTo(cx + 36, cy + B.post); c.closePath(); c.fill();
    const ends = [-1, 1].map(s => [cx + s * half * Math.cos(a), cy + s * half * Math.sin(a)]);
    c.beginPath(); c.moveTo(...ends[0]); c.lineTo(...ends[1]); c.stroke();
    ends.forEach(([x, y]) => {
      c.beginPath(); c.moveTo(x, y); c.lineTo(x, y + B.hang); c.stroke();
      c.beginPath(); c.arc(x, y + B.hang, B.pan, 0, Math.PI); c.stroke();
    });
    const [[lx, ly], [rx, ry]] = ends;
    c.fillStyle = K.color("label");                                   // you: a small figure
    c.beginPath(); c.arc(lx, ly + B.hang + B.pan * 0.25 - B.icon * 1.7, B.icon * 0.35, 0, TAU); c.fill();
    c.fillRect(lx - B.icon * 0.25, ly + B.hang + B.pan * 0.25 - B.icon * 1.3, B.icon * 0.5, B.icon * 1.3);
    c.fillStyle = K.color("accent");                                  // the water: a big drop
    c.beginPath(); c.arc(rx, ry + B.hang + B.pan * 0.5 - B.drop, B.drop * 1.6, Math.PI, 0); c.lineTo(rx + B.drop * 1.6, ry + B.hang + B.pan * 0.5);
    c.lineTo(rx - B.drop * 1.6, ry + B.hang + B.pan * 0.5); c.closePath(); c.fill();
    c.restore();
    K.text("You", lx, ly + B.hang + B.pan + 50, { font: "label", alpha });
    K.text("Water", rx, ry + B.hang + B.pan + 50, { font: "label", color: "accent", alpha });
  }
  // a dimension line beside world points a (bottom) and b (top), pushed gap px right, text beyond it
  function dimension(a, b, text, alpha) {
    if (alpha <= 0) return;
    const Dm = CFG.dim, c = K.ctx, [ax, ay] = project(a), [bx, by] = project(b), x = Math.max(ax, bx) + Dm.gap;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = Dm.width;
    c.shadowColor = K.color("shadow"); c.shadowBlur = 8;
    c.beginPath(); c.moveTo(x, ay); c.lineTo(x, by);
    for (const y of [ay, by]) { c.moveTo(x - Dm.tick, y); c.lineTo(x + Dm.tick, y); }
    c.stroke(); c.restore();
    const w = K.measure(text, "title") / 2;
    K.text(text, Math.min(K.W - CFG.edge - w, x + w + Dm.tick * 2), (ay + by) / 2, { font: "title", color: "highlight", alpha });
  }
  function pillAt(p, text, alpha, dy = 0) {
    if (alpha <= 0) return;
    const [x, y] = project(p), w = K.measure(text, "label") / 2 + 40;
    K.pill(text, K.clamp(x, CFG.edge + w, K.W - CFG.edge - w), y + dy, { font: "label", alpha });
  }
  const stat = (big, small, alpha, smallAlpha = alpha) => {
    K.text(big, K.W / 2, K.H * CFG.statY, { font: "stat", color: "highlight", alpha });
    if (small) K.pill(small, K.W / 2, K.H * CFG.statY + CFG.pillGap, { font: "label", alpha: smallAlpha });
  };
  const title = (text, alpha, row = 0, color = "text") =>
    K.text(text, K.W / 2, K.H * CFG.titleY + row * CFG.rowGap, { font: "title", color, alpha });
  const out = (t, t1, d = 0.3) => 1 - K.seg(t, t1 - d, t1);

  // a falling shot of the figure, from y0 at speed(t), tracked by the camera; returns its position
  function falling(t, y0, speed, h, shot) {
    const pos = column(fallen(y0, speed, t));
    prone(h, pos); view(pos, shot, h);
    return pos;
  }

  // ---------- scenes ----------
  window.SCENES = {
    // Shrink yourself 1,000 times, and falling from any height would never hurt you. But 1 drop of water could hold you until you die.
    hook(t, sc) {
      reset();
      const t1k = at(sc, "1,000", 1.2), tf = at(sc, "falling", 2.27), th = at(sc, "hurt", 4.5),
            tb = at(sc, "But", 5.13), td = at(sc, "drop", 5.56);
      const shrink = K.ease(K.seg(t, t1k - 0.35, tf - 0.15)), h = heightAt(shrink);
      if (t < tf - 0.05) {
        const speed = s => Math.exp(K.lerp(Math.log(vYou()), Math.log(vAnt()), K.ease(K.seg(s, t1k - 0.35, tf))));
        const pos = falling(t, CFG.fall.hookY, speed, h, S.fallSide);
        R.render(scene, camera);
        streaks(pos.y, speed(t) / vYou());
        K.pill(`÷ ${group(D.shrink)}`, K.W / 2, K.H * CFG.titleY, { font: "title", alpha: K.seg(t, t1k - 0.1, t1k + 0.2) * out(t, tf - 0.05) });
        return;
      }
      const tiny = tinyH(), landed = th - 0.1;
      showAnt();
      if (t < tb) {
        const y = (1 - K.seg(t, tf, landed)) * CFG.land.from * tiny;           // a steady fall at its terminal speed
        const lower = K.seg(t, landed, landed + CFG.land.arms);
        stand(tiny, [K.lerp(P.spread[0], P.stand[0], lower), K.lerp(P.spread[1], P.stand[1], lower)], [0, y, 0]);
        view(ORIGIN, mix(S.ground, S.groundNear, K.ease(K.seg(t, tf, tb))), tiny);
      } else {
        stand(tiny);
        const landAt = td + CFG.drop.fallS;
        if (t < landAt) showDrop(tiny, { land: null, fallP: K.seg(t, td - 0.05, landAt) ** 2 });
        else { showDrop(tiny, { land: t - landAt }); struggle(t, landAt); }
        view(ORIGIN, mix(S.groundNear, S.dropView, K.ease(K.seg(t, tb, td + 0.6))), tiny);
      }
      R.render(scene, camera);
    },

    // Watch. At under 2 millimeters, you are ant-sized.
    shrink(t, sc) {
      reset();
      const t2 = at(sc, "2", 0.93), ta = at(sc, "ant-sized.", 2.25), tiny = tinyH();
      stand(tiny); showAnt();
      view(ORIGIN, mix(S.close, S.side, K.ease(K.seg(t, 0, t2 + 0.4))), tiny);
      R.render(scene, camera);
      dimension(ORIGIN, V([0, tiny, 0]), mm(tiny), K.seg(t, t2 - 0.15, t2 + 0.15));
      title(`${D.personM} m → ${mm(tiny)}`, K.seg(t, t2 - 0.15, t2 + 0.15));
      pillAt(antHome().add(V([0, D.antMm / 1000 * 0.45, 0])), "Ant", K.seg(t, ta - 0.15, ta + 0.15), -90);
    },

    // Your skin area shrinks 1 million times. Your weight, 1 billion.
    scale(t, sc) {
      reset();
      const ts = at(sc, "skin", 0.35), tm = at(sc, "million", 1.75), tw = at(sc, "weight,", 3.1), tb = at(sc, "billion.", 3.8), tiny = tinyH();
      stand(tiny); showAnt();
      const skin = K.seg(t, ts - 0.15, ts + 0.2) * out(t, tw), weight = K.seg(t, tw - 0.15, tw + 0.2);
      personMat.emissive.copy(new THREE.Color(K.color("accent"))).multiplyScalar(P.skinTint * skin)
        .add(new THREE.Color(K.color("highlight")).multiplyScalar(P.weightTint * weight));
      view(ORIGIN, mix(S.side, S.orbit, K.ease(K.seg(t, 0, sc.duration))), tiny);
      R.render(scene, camera);
      title(`Height ÷ ${group(D.shrink)}`, K.seg(t, 0, 0.3), 0);
      title(`Skin ÷ ${group(D.shrink ** 2)}`, K.seg(t, tm - 0.15, tm + 0.15), 1, "accent");
      title(`Weight ÷ ${group(D.shrink ** 3)}`, K.seg(t, tb - 0.15, tb + 0.15), 2, "highlight");
    },

    // Gravity pulls on weight. Air pushes on skin. Now the air wins.
    air(t, sc) {
      reset();
      const ta = at(sc, "Air", 1.67), tn = at(sc, "Now", 3.06), A = CFG.arrow;
      const shrink = K.ease(K.seg(t, tn - 0.1, tn + 0.6)), h = heightAt(shrink);
      const before = s => vYou() * K.lerp(0.45, 0.9, K.clamp(s / tn));                    // still speeding up
      const speed = s => (s < tn ? before(s) : Math.max(terminal(heightAt(K.ease(K.seg(s, tn - 0.1, tn + 0.6)))),
        before(tn) * Math.exp(-(s - tn) / CFG.tau)));
      const pos = falling(t, CFG.fall.airY, speed, h, S.airSide);
      R.render(scene, camera);
      streaks(pos.y, speed(t) / vYou());
      const ratio = Math.min(A.maxRatio, (speed(t) / terminal(h)) ** 2), [x, y] = project(pos);
      arrow(x, y, A.len, 1, "highlight", "Gravity", K.seg(t, 0, 0.3));
      arrow(x, y, A.len * ratio, -1, "accent", "Air", K.seg(t, ta - 0.15, ta + 0.15));
    },

    // Full size, you fall at about 200 kilometers an hour. An ant that small, about 2. Slower than you walk.
    fall(t, sc) {
      reset();
      const t200 = at(sc, "200", 2.1), tan = at(sc, "An ant", 3.78), t2 = at(sc, "2.", 5.58), tw = at(sc, "walk.", 6.96);
      if (t < tan - 0.05) {
        const pos = falling(t, CFG.fall.fullY, () => vYou(), fullH(), S.fallTop);
        R.render(scene, camera);
        streaks(pos.y, 1);
        stat(`${D.fallKmh.you} km/h`, "Full size", K.seg(t, t200 - 0.15, t200 + 0.15) * out(t, tan - 0.05));
        return;
      }
      person.root.visible = false;
      const land = tw + CFG.antLand, y = Math.max(0, vAnt() * (land - t)), tumble = Math.min(t, land) - tan;
      const pos = antHome().setY(y);
      showAnt(pos, y > 0 ? tumble * CFG.ant.spin * TAU : 0, y > 0 ? CFG.ant.tilt * Math.sin(tumble * 3) : 0);
      view(pos, S.antFall, tinyH());
      R.render(scene, camera);
      stat(`${Math.round(D.fallKmh.ant)} km/h`, "Ant", K.seg(t, t2 - 0.15, t2 + 0.15));
      K.pill(`Walking: about ${D.walkKmh} km/h`, K.W / 2, K.H * CFG.statY + 2 * CFG.pillGap, { font: "label", alpha: K.seg(t, tw - 0.15, tw + 0.15) });
    },

    // But water grabs skin too. Out of a bath, about half a kilo clings to you.
    bath(t, sc) {
      reset();
      const tg = at(sc, "grabs", 0.6), to = at(sc, "Out", 1.56), th = at(sc, "half", 2.87), tc = at(sc, "clings", 3.63), H = fullH();
      stand(H);
      wet(H, filmM(), K.seg(t, tg - 0.2, tg + 0.3));
      const Pu = CFG.puddle, grow = K.easeOut(K.seg(t, to - 0.2, to + 0.6));
      puddle.visible = grow > 0; puddle.scale.setScalar(Math.max(1e-4, Pu.radius * grow)); puddle.position.set(0, Pu.lift, 0);
      view(ORIGIN, S.bath, H);
      R.render(scene, camera);
      stat(`≈ ${D.bathKg} kg`, "of water", K.seg(t, th - 0.15, th + 0.15), K.seg(t, th + 0.2, th + 0.5));
      const shoulder = V([CFG.person.body.arm.x * H, CFG.person.body.arm.at * H, 0]);
      const [sx, sy] = project(shoulder), a = K.seg(t, tc - 0.15, tc + 0.15);
      K.leader(sx, sy, sx + 170, sy - 120, a);
      K.pill(`Film: ${D.filmMm} mm`, Math.min(K.W - CFG.edge - 150, sx + 170), sy - 150, { font: "label", alpha: a });
    },

    // Ant-sized, the water that clings outweighs you many times over. Stuck in 1 drop, you could drown.
    trap(t, sc) {
      reset();
      const to = at(sc, "outweighs", 2.02), ts = at(sc, "Stuck", 3.93), Dp = CFG.drop;
      const shrink = K.ease(K.seg(t, 0.05, Math.min(1.6, to - 0.2))), h = heightAt(shrink), tiny = tinyH();
      const grow = K.easeOut(K.seg(t, ts - 0.1, ts - 0.1 + Dp.growS));
      stand(h); showAnt();
      wet(h, filmM(), 1 - grow);
      if (grow > 0) { showDrop(tiny, { land: t - ts + 0.1, grow }); struggle(t, ts); }
      view(ORIGIN, mix(S.bath, S.trap, shrink), h);
      R.render(scene, camera);
      K.pill(`Same ${D.filmMm} mm film`, K.W / 2, K.H * CFG.titleY, { font: "label", alpha: K.seg(t, 0.2, 0.5) * out(t, to - 0.1) });
      balance(K.seg(t, to - 0.15, to + 0.15) * out(t, ts - 0.1), K.easeBack(K.seg(t, to, to + 0.6)));
    },

    // Size decides what can kill you. It flips the moment you
    loop(t, sc) {
      reset();
      const ti = at(sc, "It", 1.98), tiny = tinyH();
      if (t < ti - 0.05) {
        stand(tiny); showAnt(); showDrop(tiny, { land: t + 2 }); struggle(t, -1);
        view(ORIGIN, mix(S.dropView, S.wide, K.ease(K.seg(t, 0, ti))), tiny);
        R.render(scene, camera);
        title("Size decides", K.seg(t, 0.1, 0.4) * out(t, ti - 0.1), 0, "highlight");
        return;
      }
      // the opening shot, timed so the last frame is the hook's first: the video loops
      const pos = falling(0, CFG.fall.hookY + vYou() * (sc.duration - t), () => vYou(), fullH(), S.fallSide);
      R.render(scene, camera);
      streaks(pos.y, 1);
    },
  };
})();
