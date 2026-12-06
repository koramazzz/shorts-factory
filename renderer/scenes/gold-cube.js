// 3D overlay for "all the gold ever mined in one cube": a liter of gold beside a grey mannequin's
// feet, the cube growing to hold every tonne, a tennis court laid out in front of it, the cube cut
// into layers by what the gold is used for, then by what was mined since 1950, and the thin layer
// the mines add each year. Sizes come from topic.json data (1 world unit = 1 m); camera framing,
// look and timing live in CFG. No shadow maps: a soft dark decal grounds each object instead.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.05,
    sky: { top: [0.035, 0.06, 0.13], horizon: [0.32, 0.3, 0.33] },
    fog: { near: 1.6, far: 14 },                  // fog distances as multiples of the camera's distance
    ground: { size: 6000, tile: 2, px: 512, base: [92, 90, 92], line: [78, 76, 80], lineWidth: 2, grain: 12, rough: 0.92 },
    light: { key: [0.6, 0.9, 0.75], power: 2.2, sky: 0xb8c8ff, floor: 0x3a3430, ambient: 0.65 },
    // reflections for the metal: an equirectangular strip of sky, a warm horizon band and soft boxes
    env: { px: [1024, 512], top: "#121c38", horizon: "#fff0d0", floor: "#4a3a2c", band: [0.46, 0.54],
           boxes: [[0.1, 0.18, 0.12, 0.2, "#ffffff"], [0.45, 0.3, 0.2, 0.1, "#fff2d8"], [0.8, 0.14, 0.08, 0.26, "#ffffff"],
                   [0.3, 0.62, 0.25, 0.06, "#8a6a40"]] },
    gold: { color: [1.0, 0.66, 0.22], metal: 1.0, rough: 0.2, env: 1.5, grain: 0.06, px: 256,
            old: [0.62, 0.47, 0.22], glow: [1.0, 0.42, 0.04] },
    decal: { px: 256, spread: 1.35, opacity: 0.55 },  // the soft dark patch under an object, as a multiple of its size
    person: { height: 1.75, at: [-0.7, 0, 0.9], color: 0x9aa3ad, rough: 0.6, fromCube: 3 },  // shown once the cube is fromCube m wide
    court: { gap: 2.0, apron: 3.2, px: [1400, 800], surface: "#2f5d8f", apron_color: "#3d6e55", line: "#f2f2f2",
             lineM: 0.05, net: { post: 0.1, color: 0x1a1a1a, band: 0xf2f2f2 }, rise: 0.6 },
    // shots: look (aim point, m), dist (m), yaw (radians to the right), pitch (radians up)
    shot: {
      hook: { look: [-0.2, 1.35, 0.6], dist: 6.2, yaw: -0.42, pitch: 0.02 },
      hookUp: { look: [0.2, 3.6, 0.6], dist: 12.5, yaw: -0.5, pitch: -0.2 },
      liter: { look: [0.05, 0.12, 0.15], dist: 1.25, yaw: -0.35, pitch: 0.32 },
      literNear: { look: [0.05, 0.06, -0.05], dist: 0.62, yaw: -0.3, pitch: 0.34 },
      cube: { look: [13.5, 10.5, -11.3], dist: 120, yaw: -0.55, pitch: 0.28 },
      court: { look: [11.9, 5.0, 2.5], dist: 100, yaw: 0.0, pitch: 0.52 },
      uses: { look: [11.8, 13.2, -11.3], dist: 110, yaw: -0.3, pitch: 0.12 },
      recent: { look: [12.4, 11.6, -11.3], dist: 104, yaw: -0.38, pitch: 0.18 },
      top: { look: [20.6, 22.4, 0], dist: 14, yaw: -0.3, pitch: 0.1 },
    },
    explode: 1.6,                                 // m between the use layers when they come apart
    layerDrop: 3.0,                               // the yearly layer falls this far (m) as it lands
    layerGlow: 1.2, layerLabel: 200, layerStat: 120, // the yearly layer's glow; its pill this far (px) above it, the figure higher
    pillY: 0.7, titleY: 0.13, labelGap: 40, edge: 70,
    dim: { tick: 16, width: 4, gap: 46, textGap: 26 },
    stagger: 0.25,                                // seconds between the use layers coming apart
  };
  let K, D, R, ground, sky, skyCam, camera, focus, fog, envMap;
  let liter, cube, person, court, net, uses, eras, yearLayer, decals, goldMats;
  const { V } = SPACE;
  const TAU = Math.PI * 2;

  // ---------- sizes from the data ----------
  const LITER_M3 = 0.001;                         // unit conversion: 1 liter in cubic meters
  const side = () => Math.cbrt(D.tonnes / D.densityTPerM3);
  const literM = () => Math.cbrt(LITER_M3);
  const literKg = () => D.densityTPerM3;           // t per m3 is kg per liter
  const layerM = () => D.annualTonnes / D.densityTPerM3 / (side() * side());
  const group = n => Math.round(n).toLocaleString("en-US");
  const metres = m => `${m.toFixed(1)} m`;
  const pct = s => `${Math.round(s * 100)}%`;

  // ---------- textures ----------
  function canvasTexture(w, h, paint, color = true) {
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    paint(cv.getContext("2d"), w, h);
    const tex = new THREE.CanvasTexture(cv);
    if (color) tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = R.capabilities.getMaxAnisotropy();
    return tex;
  }

  function groundTexture() {
    const G = CFG.ground, r = K.rng(3);
    const tex = canvasTexture(G.px, G.px, (c, w, h) => {
      const img = c.createImageData(w, h);
      for (let k = 0; k < w * h; k++) {
        const n = (r() - 0.5) * G.grain, o = k * 4;
        img.data[o] = G.base[0] + n; img.data[o + 1] = G.base[1] + n; img.data[o + 2] = G.base[2] + n; img.data[o + 3] = 255;
      }
      c.putImageData(img, 0, 0);
      c.strokeStyle = `rgb(${G.line})`; c.lineWidth = G.lineWidth; c.strokeRect(0, 0, w, h);
    });
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(G.size / G.tile, G.size / G.tile);
    return tex;
  }

  // a blurred sky strip for the metal to reflect, prefiltered once
  function environment() {
    const E = CFG.env, [w, h] = E.px;
    const tex = canvasTexture(w, h, (c) => {
      const g = c.createLinearGradient(0, 0, 0, h);
      g.addColorStop(0, E.top); g.addColorStop(E.band[0], E.horizon); g.addColorStop(E.band[1], E.floor); g.addColorStop(1, E.floor);
      c.fillStyle = g; c.fillRect(0, 0, w, h);
      c.filter = "blur(12px)";
      for (const [x, y, bw, bh, col] of E.boxes) { c.fillStyle = col; c.fillRect(x * w, y * h, bw * w, bh * h); }
    });
    tex.mapping = THREE.EquirectangularReflectionMapping;
    const pm = new THREE.PMREMGenerator(R), out = pm.fromEquirectangular(tex).texture;
    pm.dispose(); tex.dispose();
    return out;
  }

  // faint cast-metal grain so the big faces do not read as flat plastic
  function grainTexture() {
    const G = CFG.gold, r = K.rng(21);
    const tex = canvasTexture(G.px, G.px, (c, w, h) => {
      const img = c.createImageData(w, h);
      for (let k = 0; k < w * h; k++) {
        const v = 255 * (1 - G.grain * r()), o = k * 4;
        img.data[o] = img.data[o + 1] = img.data[o + 2] = v; img.data[o + 3] = 255;
      }
      c.putImageData(img, 0, 0);
    }, false);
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

  // the court seen from above: apron, playing surface and the lines of Rule 1, length along x
  function courtTexture() {
    const C = CFG.court, [L, Wd] = D.courtM, S = D.courtSinglesM, [pw, ph] = C.px;
    const totalL = L + 2 * C.apron, totalW = Wd + 2 * C.apron, sx = pw / totalL, sy = ph / totalW;
    return canvasTexture(pw, ph, (c) => {
      c.fillStyle = C.apron_color; c.fillRect(0, 0, pw, ph);
      const x0 = C.apron * sx, y0 = C.apron * sy, cw = L * sx, ch = Wd * sy;
      c.fillStyle = C.surface; c.fillRect(x0, y0, cw, ch);
      c.strokeStyle = C.line; c.lineWidth = Math.max(2, C.lineM * sx);
      c.strokeRect(x0, y0, cw, ch);
      const ins = (Wd - S) / 2 * sy;
      c.beginPath();
      c.moveTo(x0, y0 + ins); c.lineTo(x0 + cw, y0 + ins); c.moveTo(x0, y0 + ch - ins); c.lineTo(x0 + cw, y0 + ch - ins);
      const service = (L / 2 - D.courtServiceM) * sx;
      for (const x of [x0 + service, x0 + cw - service]) { c.moveTo(x, y0 + ins); c.lineTo(x, y0 + ch - ins); }
      c.moveTo(x0 + service, y0 + ch / 2); c.lineTo(x0 + cw - service, y0 + ch / 2);
      c.stroke();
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

  function goldMaterial(tint = CFG.gold.color) {
    const G = CFG.gold, grain = grainTexture();
    const m = new THREE.MeshStandardMaterial({ color: new THREE.Color().setRGB(...tint, THREE.LinearSRGBColorSpace),
      metalness: G.metal, roughness: G.rough, envMap, envMapIntensity: G.env, roughnessMap: grain, bumpMap: grain, bumpScale: 0.002 });
    m.userData.tint = tint;
    goldMats.push(m);
    return m;
  }

  // a unit box standing on its bottom face at the origin's corner, grown along +x, +y and -z
  function cornerBox(material) {
    const geo = new THREE.BoxGeometry(1, 1, 1); geo.translate(0.5, 0.5, -0.5);
    const m = new THREE.Mesh(geo, material);
    return m;
  }

  function decalFor(w, d, x, z) {
    const s = CFG.decal.spread, m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1),
      new THREE.MeshBasicMaterial({ map: decals.tex, transparent: true, opacity: CFG.decal.opacity, depthWrite: false }));
    m.rotation.x = -Math.PI / 2; m.renderOrder = 1;
    m.userData.place = (sw, sd, cx, cz) => { m.scale.set(sw * s, sd * s, 1); m.position.set(cx, 0.003, cz); };
    m.userData.place(w, d, x, z);
    return m;
  }

  // a faceless grey mannequin, for scale
  function makePerson() {
    const P = CFG.person, s = P.height, g = new THREE.Group();
    const mat = new THREE.MeshStandardMaterial({ color: P.color, roughness: P.rough });
    const part = (geo, x, y, z = 0, rz = 0) => {
      const m = new THREE.Mesh(geo, mat); m.position.set(x * s, y * s, z * s); m.rotation.z = rz; g.add(m);
    };
    part(new THREE.SphereGeometry(0.065 * s, 32, 24), 0, 0.925);
    part(new THREE.CapsuleGeometry(0.1 * s, 0.22 * s, 8, 24), 0, 0.68);
    for (const k of [-1, 1]) {
      part(new THREE.CapsuleGeometry(0.045 * s, 0.4 * s, 8, 16), k * 0.06, 0.27);
      part(new THREE.CapsuleGeometry(0.032 * s, 0.32 * s, 8, 16), k * 0.15, 0.6, 0, k * 0.08);
    }
    g.position.set(...P.at);
    g.add(decalFor(0.5, 0.5, 0, 0));
    return g;
  }

  function makeCourt() {
    const C = CFG.court, [L, Wd] = D.courtM, g = new THREE.Group();
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(L + 2 * C.apron, Wd + 2 * C.apron),
      new THREE.MeshStandardMaterial({ map: courtTexture(), roughness: 0.9 }));
    floor.rotation.x = -Math.PI / 2; floor.position.set(L / 2, 0.01, Wd / 2);
    const N = C.net, netMesh = new THREE.Group();
    const span = Wd + 2 * N.post * 4;
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(0.02, D.courtNetM, span),
      new THREE.MeshStandardMaterial({ color: N.color, roughness: 0.9, transparent: true, opacity: 0.8 }));
    const band = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.07, span), new THREE.MeshStandardMaterial({ color: N.band, roughness: 0.8 }));
    mesh.position.y = D.courtNetM / 2; band.position.y = D.courtNetM;
    netMesh.add(mesh, band); netMesh.position.set(L / 2, 0, Wd / 2);
    g.add(floor, netMesh);
    g.position.set(0, 0, C.gap + C.apron);
    return g;
  }

  // boxes stacked from the ground up, one per fraction of the cube's height
  function makeSlabs(fractions, tints) {
    return fractions.map((f, i) => {
      const m = cornerBox(goldMaterial(tints ? tints[i] : undefined));
      m.userData.fraction = f; ground.add(m);
      return m;
    });
  }

  function makeGround() {
    const s = new THREE.Scene();
    fog = new THREE.Fog(new THREE.Color(...CFG.sky.horizon), 1, 10); s.fog = fog;
    const G = CFG.ground, floor = new THREE.Mesh(new THREE.PlaneGeometry(G.size, G.size),
      new THREE.MeshStandardMaterial({ map: groundTexture(), roughness: G.rough }));
    floor.rotation.x = -Math.PI / 2;
    const L = CFG.light, key = new THREE.DirectionalLight(0xfff1dc, L.power);
    key.position.set(...L.key);
    s.add(floor, key, new THREE.HemisphereLight(L.sky, L.floor, L.ambient));
    return s;
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data; goldMats = [];
    let scene;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.01, far: 10000 }));
    R.autoClear = false;
    envMap = environment();
    decals = { tex: decalTexture() };
    ground = makeGround();
    sky = skyBackdrop(); skyCam = new THREE.PerspectiveCamera(CFG.fov, K.W / K.H, 0.1, 10);
    liter = cornerBox(goldMaterial()); cube = cornerBox(goldMaterial());
    decals.cube = decalFor(1, 1, 0, 0);
    person = makePerson(); court = makeCourt();
    uses = makeSlabs(D.uses.map(u => u.share));
    const G = CFG.gold;
    eras = makeSlabs([1 - D.since1950, D.since1950], [G.old, G.color]);
    yearLayer = cornerBox(goldMaterial());
    ground.add(liter, cube, decals.cube, person, court, yearLayer);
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
    camera.up.set(0, 1, 0); camera.lookAt(target); focus = target;
    SPACE.clip(camera, Math.max(0.005, p.dist * 0.01), p.dist * 80);
    fog.near = p.dist * CFG.fog.near; fog.far = p.dist * CFG.fog.far;
  }
  const glide = (a, b, p) => view(mix(a, b, K.ease(p)));
  // a pull-back from a to b: distance grows exponentially with p and the aim point moves in step
  // with the distance, so something growing at the same rate stays framed
  function zoomOut(a, b, p) {
    const dist = Math.exp(K.lerp(Math.log(a.dist), Math.log(b.dist), p)), q = (dist - a.dist) / (b.dist - a.dist);
    view({ look: a.look.map((v, i) => K.lerp(v, b.look[i], q)), dist, yaw: K.lerp(a.yaw, b.yaw, p), pitch: K.lerp(a.pitch, b.pitch, p) });
  }

  // ---------- staging ----------
  function reset() {
    for (const o of [liter, cube, decals.cube, court, yearLayer, ...uses, ...eras]) o.visible = false;
    person.visible = true;
    for (const m of goldMats) { m.emissive.setRGB(0, 0, 0); m.color.setRGB(...m.userData.tint, THREE.LinearSRGBColorSpace); }
  }
  function place(mesh, s, y = 0, h = s) {
    mesh.visible = true; mesh.scale.set(s, Math.max(1e-4, h), s); mesh.position.set(0, y, 0);
  }
  function showCube(s) {
    place(cube, s);
    decals.cube.visible = true; decals.cube.userData.place(s, s, s / 2, -s / 2);
  }
  // slabs stacked over the cube's footprint, pulled apart by `gap` m between neighbours
  function stack(slabs, s, gap) {
    let y = 0;
    slabs.forEach((m, i) => { const h = m.userData.fraction * s; place(m, s, y + gap * i, h); y += h; });
    decals.cube.visible = true; decals.cube.userData.place(s, s, s / 2, -s / 2);
  }
  function glow(mesh, k) {
    if (k > 0) mesh.material.emissive.setRGB(...CFG.gold.glow, THREE.LinearSRGBColorSpace).multiplyScalar(k);
  }
  function frame() {
    const look = V([0, 0, -1]).applyQuaternion(camera.quaternion);
    sky.children[0].material.uniforms.tilt.value = look.y * 0.9;
    R.clear(); R.render(sky, skyCam); R.clearDepth(); R.render(ground, camera);
  }

  // ---------- 2D annotations ----------
  // a dimension line between world points a and b, pushed `gap` px off to one side, text beyond it
  function dimension(a, b, text, alpha, { side = 1, color = "highlight", font = "title", textAlong = 0.5 } = {}) {
    if (alpha <= 0) return;
    const [ax, ay] = project(a), [bx, by] = project(b), Dm = CFG.dim, c = K.ctx;
    const len = Math.hypot(bx - ax, by - ay) || 1, nx = -(by - ay) / len * side, ny = (bx - ax) / len * side;
    const o = Dm.gap, p1 = [ax + nx * o, ay + ny * o], p2 = [bx + nx * o, by + ny * o];
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color); c.lineWidth = Dm.width;
    c.shadowColor = K.color("shadow"); c.shadowBlur = 8;
    c.beginPath(); c.moveTo(...p1); c.lineTo(...p2);
    for (const [x, y] of [p1, p2]) { c.moveTo(x - nx * Dm.tick, y - ny * Dm.tick); c.lineTo(x + nx * Dm.tick, y + ny * Dm.tick); }
    c.stroke(); c.restore();
    const tx = K.lerp(p1[0], p2[0], textAlong) + nx * (Dm.textGap + K.measure("0", font) * 0.6);
    const ty = K.lerp(p1[1], p2[1], textAlong) + ny * (Dm.textGap + 30);
    const w = K.measure(text, font), cx = K.clamp(tx, CFG.edge + w / 2, K.W - CFG.edge - w / 2);
    K.text(text, cx, ty, { font, color, alpha });
  }
  // a pill centred on a world point, kept inside the frame
  function pillAt(p, text, alpha, color) {
    if (alpha <= 0) return;
    const [x, y] = project(p), w = K.measure(text, "small") / 2 + 40;
    K.pill(text, K.clamp(x, CFG.edge + w, K.W - CFG.edge - w), y, { alpha, color });
  }
  const title = (text, alpha, y = CFG.titleY) => K.text(text, K.W / 2, K.H * y, { font: "title", color: "highlight", alpha });

  // ---------- scenes ----------
  window.SCENES = {
    // Gold never dies. You could still hold almost every gram ever mined, over 220,000 tonnes in 1 cube. But how big?
    hook(t, sc) {
      reset();
      const tn = at(sc, "220,000", 6.1), tb = at(sc, "big?", 8.9);
      glide(S.hook, S.hookUp, K.seg(t, 0.4, sc.duration));
      showCube(side());
      frame();
      title(`${group(D.tonnes)} tonnes`, K.seg(t, tn - 0.1, tn + 0.2) * (1 - K.seg(t, tb - 0.3, tb)));
      K.pill("every gram ever mined", K.W / 2, K.H * CFG.titleY + 90, { font: "label", alpha: K.seg(t, tn + 0.3, tn + 0.6) * (1 - K.seg(t, tb - 0.3, tb)) });
      K.text("?", K.W / 2, K.H * CFG.titleY + 40, { font: "stat", color: "highlight", alpha: K.seg(t, tb - 0.1, tb + 0.2) });
    },

    // Here is 1 liter of gold. It already weighs over 19 kilograms.
    liter(t, sc) {
      reset();
      const tl = at(sc, "liter", 0.8), tw = at(sc, "19", 3.6), u = literM();
      glide(S.liter, S.literNear, K.seg(t, 0, tw + 0.4));
      const land = K.easeOut(K.seg(t, 0, 0.5));
      place(liter, u, (1 - land) * u * 2);
      frame();
      dimension(V([0, 0, 0]), V([u, 0, 0]), `${Math.round(u * 100)} cm`, K.seg(t, tl - 0.1, tl + 0.2), { side: -1, font: "label", color: "label" });
      title("1 liter of gold", K.seg(t, tl - 0.1, tl + 0.2));
      const [x, y] = project(V([u / 2, u, -u / 2]));
      K.text(`${literKg().toFixed(1)} kg`, x, y - 170, { font: "stat", color: "highlight", alpha: K.seg(t, tw - 0.15, tw + 0.15) });
    },

    // Now melt down all of it. Each side of the cube: about 23 meters.
    cube(t, sc) {
      reset();
      const ta = at(sc, "all", 1.0), te = at(sc, "Each", 1.8), t23 = at(sc, "23", 3.9);
      const grow = K.ease(K.seg(t, ta - 0.2, te + 0.9)), s = Math.exp(K.lerp(Math.log(literM()), Math.log(side()), grow));
      zoomOut(S.literNear, S.cube, grow);
      showCube(s);
      person.visible = s >= CFG.person.fromCube;
      frame();
      const tonnes = D.densityTPerM3 * s * s * s;
      title(tonnes < 1 ? `${Math.round(tonnes * 1000)} kg` : `${group(tonnes)} tonnes`, K.seg(t, ta - 0.3, ta));
      const a = K.seg(t, t23 - 0.15, t23 + 0.15), S0 = side();
      dimension(V([S0, 0, 0]), V([S0, S0, 0]), metres(S0), a, { side: 1 });
      dimension(V([0, 0, 0]), V([S0, 0, 0]), "", a, { side: -1 });
    },

    // Not even the length of a tennis court.
    court(t, sc) {
      reset();
      const tt = at(sc, "tennis", 1.3), [L] = D.courtM, S0 = side(), C = CFG.court;
      glide(S.cube, S.court, K.seg(t, 0, tt + 0.3));
      showCube(S0);
      const rise = K.easeOut(K.seg(t, 0.1, 0.1 + C.rise));
      court.visible = true; court.scale.set(1, 1, Math.max(1e-3, rise));
      frame();
      const zc = C.gap + C.apron + D.courtM[1];
      dimension(V([0, 0, 0]), V([S0, 0, 0]), metres(S0), K.seg(t, 0, 0.3), { side: -1, font: "label" });
      dimension(V([0, 0, zc]), V([L, 0, zc]), `Tennis court ${L} m`, K.seg(t, tt - 0.15, tt + 0.15), { side: 1, font: "label", color: "label" });
    },

    // Nearly half of it is jewelry. Central banks hold less than a fifth.
    uses(t, sc) {
      reset();
      const tj = at(sc, "jewelry.", 1.3), tc = at(sc, "Central", 1.9), S0 = side();
      glide(S.court, S.uses, K.seg(t, 0, 1.2));
      const apart = K.ease(K.seg(t, 0.2, 1.2));
      stack(uses, S0, CFG.explode * apart);
      const keys = { jewelry: tj, banks: tc };
      let y = 0;
      uses.forEach((m, i) => {
        const u = D.uses[i], hot = keys[u.id] !== undefined ? K.seg(t, keys[u.id] - 0.2, keys[u.id] + 0.2) : 0;
        glow(m, 0.35 * hot);
        m.userData.mid = y + CFG.explode * apart * i + m.userData.fraction * S0 / 2; y += m.userData.fraction * S0;
      });
      frame();
      uses.forEach((m, i) => {
        const u = D.uses[i], hot = keys[u.id] !== undefined;
        pillAt(V([S0 / 2, m.userData.mid, 0]), `${u.name} · ${pct(u.share)}`, K.seg(t, 0.8 + i * CFG.stagger, 1.1 + i * CFG.stagger),
          hot && t > keys[u.id] - 0.2 ? "highlight" : "text");
      });
    },

    // And 2 thirds of the cube was dug up since 1950.
    recent(t, sc) {
      reset();
      const t2 = at(sc, "2", 0.3), ty = at(sc, "1950.", 3.3), S0 = side();
      glide(S.uses, S.recent, K.seg(t, 0, 1.0));
      stack(eras, S0, CFG.explode * (1 - K.ease(K.seg(t, 0, 0.6))) + CFG.explode * 0.6 * K.ease(K.seg(t, t2, t2 + 0.5)));
      glow(eras[1], 0.4 * K.seg(t, t2, t2 + 0.4));
      frame();
      const old = eras[0].userData.fraction * S0, gap = CFG.explode * 0.6 * K.ease(K.seg(t, t2, t2 + 0.5));
      pillAt(V([S0 / 2, old / 2, 0]), "Before 1950", K.seg(t, ty - 0.2, ty + 0.1), "text");
      pillAt(V([S0 / 2, old + gap + (S0 - old) / 2, 0]), `Since 1950 · ${Math.round(D.since1950 * 3)} of 3`,
        K.seg(t, ty - 0.2, ty + 0.1), "highlight");
      title("2 thirds", K.seg(t, t2 - 0.1, t2 + 0.2) * (1 - K.seg(t, ty - 0.3, ty)));
    },

    // Each year, mines add a layer just 37 centimeters thick. And it stays, because
    loop(t, sc) {
      reset();
      const tl = at(sc, "layer", 1.6), t37 = at(sc, "37", 2.35), ta = at(sc, "And", 3.8), S0 = side(), h = layerM();
      if (t < ta) glide(S.recent, S.top, K.seg(t, 0, tl));
      else glide(S.top, S.hook, K.seg(t, ta, sc.duration));
      showCube(S0);
      const land = K.easeOut(K.seg(t, tl - 0.4, tl + 0.3));
      place(yearLayer, S0, S0 + (1 - land) * CFG.layerDrop, h);
      glow(yearLayer, CFG.layerGlow * (1 - K.seg(t, ta, sc.duration)));
      frame();
      const a = K.seg(t, t37 - 0.15, t37 + 0.15) * (1 - K.seg(t, ta, ta + 0.4));
      const [x, y] = project(V([S.top.look[0], S0 + h, 0])), ly = y - CFG.layerLabel;
      K.leader(x, y, x, ly + CFG.labelGap, a);
      K.pill("every year", x, ly, { font: "label", alpha: a });
      K.text(`+${Math.round(h * 100)} cm`, x, ly - CFG.layerStat, { font: "stat", color: "highlight", alpha: a });
    },
  };
})();
