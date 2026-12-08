// 3D overlay for "what if your eyes could see Wi-Fi": a cut-away two-room home at dusk, a router on a
// shelf just behind the wall and a faceless mannequin in front of it. In "Wi-Fi vision" every floor and
// wall is painted by the router's field (falling off with distance, halved by each wall, blocked by the
// body, its crests at the true wavelength rippling outwards slowed down), first blurred to fog as a
// real pupil would see it, then sharp; one wave leaving the router; an eyeball beside one wave; the
// pupil grown to the size that would see Wi-Fi sharply, standing beyond the home next to the radio
// dish. The last shot is the first one, so the video loops. Sizes come from topic.json data (1 world
// unit = 1 m); framing, look and timing live in CFG. No shadow maps: the body's Wi-Fi shadow is
// computed in the field shader.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    sky: { top: [0.012, 0.022, 0.05], horizon: [0.16, 0.22, 0.32] },   // linear colours of the dusk sky
    fog: { near: 1.5, far: 6 },                    // fog distances as multiples of the camera's distance
    light: { dir: [-0.45, 0.85, 0.55], power: 1.6, sky: 0xaabbe0, floor: 0x2a2622, ambient: 0.9 },
    shade: { ambient: 0.32, diffuse: 0.75 },        // the plain look of floors and walls
    ground: { size: 40000, color: [0.03, 0.035, 0.04], y: -0.03 },   // y: a little under the floors, which win at any distance
    home: { size: [6, 8], wallH: 2.6, wallT: 0.12, partitionZ: 0,
            floor: [0.34, 0.23, 0.14], wall: [0.6, 0.58, 0.55], partition: [0.66, 0.64, 0.6], seeThrough: 0.42 },
    router: { at: [0.35, 1.4, -0.2], shelf: { size: [0.5, 0.03, 0.28], color: 0x2c241d },   // at: on the shelf, just behind the wall
              body: { size: [0.26, 0.045, 0.17], color: 0x16181b }, antenna: { r: 0.008, len: 0.17, x: 0.1, tilt: 0.12 },
              led: { size: [0.012, 0.006, 0.004], n: 4, gap: 0.025, color: 0x4dff9a },
              glow: { color: [94, 200, 255], size: 2.8 }, emissive: 0x5ec8ff },
    person: { at: [-0.25, 0, 1.4], height: 1.75, color: 0x9aa3ad, rough: 0.6, dark: [0.012, 0.012, 0.016],
              body: { head: { r: 0.065, y: 0.925 }, torso: { r: 0.1, len: 0.22, y: 0.68 },
                      arm: { r: 0.032, len: 0.3, x: 0.15, at: 0.82 }, leg: { r: 0.045, len: 0.4, x: 0.06, at: 0.5 } },
              pose: [0.08, 0.03], shadowR: 0.2 },  // pose: [arm, leg] spread (radians); shadowR: the body's radius in the field
    // Wi-Fi vision: field strength gain / (d^2 + near^2); tone 1 - exp(-strength); palette dark to bright
    field: { gain: 1.3, near: 0.35, crest: 0.5, speed: 0.06,    // crest: how strongly the crests show; speed: m/s, slowed down
             palette: [[0.004, 0.008, 0.025], [0.02, 0.09, 0.3], [0.08, 0.62, 0.95], [0.85, 1.0, 1.0]] },
    giant: { at: [-230, -900], iris: 1.18, lift: 0.02, pupil: 0x030304, gloss: 0.22,
             irisColors: [[60, 96, 128], [32, 56, 80], [14, 20, 28]], px: 512, streaks: 64,
             spark: { at: [-0.17, 0.17], size: 0.14, color: [235, 245, 255] }, compare: { width: 0.025, color: 0xffd84d } },
    dish: { at: [300, -820], curvature: 300, segments: 96, rings: 24, color: 0xb9c0c8, metal: 0.3, rough: 0.55,
            panels: [64, 14], line: "#59616b", px: [1024, 256], rise: 0.5 },
    eye: { radius: 0.012, iris: 0.006, look: 0.75, background: 0x07090c,   // look: radians from +z towards +x the eye faces
           sclera: [236, 232, 226], px: [1024, 512], limbus: 0.12,
           wave: { length: 0.5, amp: 0.028, speed: 0.05, bracketAt: 0.05 }, pillGap: 60 },   // bracketAt: m from the eye
    clip: { near: 0.04, far: 60 },                  // near and far planes as multiples of the camera's distance
    blur: { scale: 8, radius: 9, overscan: 24,      // the fog: downscale factor, blur radius (small px), margin against dark edges
            hunt: { depth: 0.4, period: 1.7 } },    // the blur eases off and back like a lens hunting for focus (fraction, s)
    // shots: look (aim point, m), dist (m), yaw (radians to the right of +z), pitch (radians up)
    shot: {
      open: { look: [0.1, 1.15, -0.5], dist: 8.2, yaw: -0.1, pitch: 0.05 },
      over: { look: [0.1, 1.15, -0.5], dist: 7.4, yaw: -0.07, pitch: 0.06 },
      top: { look: [0.0, 0.2, 0.6], dist: 9.5, yaw: -0.3, pitch: 0.82 },
      near: { look: [0.24, 1.45, -0.2], dist: 2.0, yaw: 3.36, pitch: 0.1 },        // from the back room, the wall behind the router
      nearIn: { look: [0.24, 1.45, -0.2], dist: 1.75, yaw: 3.34, pitch: 0.08 },
      far: { look: [-170, 330, -860], dist: 3300, yaw: -0.02, pitch: 0.1 },
      skyEye: { look: [-40, 280, -860], dist: 4400, yaw: 0.03, pitch: 0.2 },
      eyeNear: { look: [0, 0, 0], dist: 0.085, yaw: 0.55, pitch: 0.12 },
      eyeFar: { look: [0.085, 0, 0], dist: 0.72, yaw: 0.12, pitch: 0.05 },
    },
    line: { width: 7, glow: 16, step: 0.002, taper: 0.03 },   // a drawn wave: px, px, m between points, m it takes to swell
    routerWave: { from: 0.14, length: 1.4, amp: 0.05, bracketAt: 0.26, crest: 0.1, gain: 0.06, lamp: 0.3 },   // gain, lamp: the field and
                                                    // the router's glow dimmed so the line shows; from: m out from the router's centre   // m: the wave leaving the router, its swing, where the bracket starts
    ratioStep: 100000,                              // the wave-to-green ratio is shown rounded down to this
    roundM: 5,                                      // the needed pupil is shown rounded to this many metres
    dip: 0.3,                                       // seconds of a dip to black at a cut
    titleY: 0.13, statGap: 120, pillY: 0.7, edge: 70,
    dim: { tick: 16, width: 4, gap: 40, textGap: 50 },
    ring: { width: 5, min: 22, pad: 10, pulse: 5 },
  };
  let K, D, L, R, camera, sky, skyCam, world, fog, shared, partition, router, person, personMat, giant, dish, eye;
  const { V } = SPACE;
  const TAU = Math.PI * 2;

  // ---------- sizes from the data ----------
  const HZ_PER_GHZ = 1e9, M_PER_NM = 1e-9, M_PER_MM = 1e-3, CM_PER_M = 100;
  const lambda = () => D.lightMetersPerSecond / (D.wifiGHz * HZ_PER_GHZ);               // m
  const ratio = () => lambda() / (D.greenNm * M_PER_NM);
  const pupilM = () => D.pupilMm * M_PER_MM;
  const neededM = () => pupilM() * ratio();                                              // the pupil that sees Wi-Fi as sharply
  const fmt = n => Math.round(n).toLocaleString("en-US");
  const lambdaText = () => `${(lambda() * CM_PER_M).toFixed(1)} cm`;
  const ratioText = () => `${fmt(Math.floor(ratio() / CFG.ratioStep) * CFG.ratioStep)}+`;
  const neededText = () => `≈ ${fmt(Math.round(neededM() / CFG.roundM) * CFG.roundM)} m`;

  // ---------- textures ----------
  function canvasTexture(w, h, paint, color = true) {
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    paint(cv.getContext("2d"), w, h);
    const tex = new THREE.CanvasTexture(cv);
    if (color) tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  // an equirectangular eyeball map: sclera, a streaked iris with a dark rim, the pupil, all centred
  // on +z (u = 0.25 on a SphereGeometry)
  function eyeTexture() {
    const E = CFG.eye, [w, h] = E.px, P = CFG.giant.irisColors;
    const irisA = Math.asin(E.iris / E.radius), pupilA = Math.asin(pupilM() / 2 / E.radius);
    return canvasTexture(w, h, (c) => {
      const img = c.createImageData(w, h);
      for (let j = 0; j < h; j++) {
        const th = (j + 0.5) / h * Math.PI;
        for (let i = 0; i < w; i++) {
          const ph = (i + 0.5) / w * TAU, x = -Math.cos(ph) * Math.sin(th), y = Math.cos(th), z = Math.sin(ph) * Math.sin(th);
          const a = Math.acos(K.clamp(z, -1, 1)), o = (j * w + i) * 4;
          let col = E.sclera;
          if (a < pupilA) col = [0, 0, 0];
          else if (a < irisA) {
            const k = (a - pupilA) / (irisA - pupilA), streak = K.vnoise(Math.atan2(y, x) * 9, k * 3, 1.7);
            const base = P[0].map((v, n) => K.lerp(v, P[1][n], k) * (0.7 + 0.6 * streak));
            const rim = K.seg(k, 1 - E.limbus, 1);
            col = base.map((v, n) => K.lerp(v, P[2][n], rim));
          }
          img.data[o] = col[0]; img.data[o + 1] = col[1]; img.data[o + 2] = col[2]; img.data[o + 3] = 255;
        }
      }
      c.putImageData(img, 0, 0);
    });
  }

  // the giant pupil's iris ring: radial streaks darkening towards the rim
  function irisTexture() {
    const G = CFG.giant, s = G.px, P = G.irisColors;
    return canvasTexture(s, s, (c) => {
      const img = c.createImageData(s, s);
      for (let j = 0; j < s; j++) for (let i = 0; i < s; i++) {
        const x = (i + 0.5) / s - 0.5, y = (j + 0.5) / s - 0.5, r = Math.hypot(x, y) * 2;
        const k = K.seg(r, 1 / G.iris, 1), streak = K.vnoise(Math.atan2(y, x) * G.streaks / TAU, k * 2, 3.1), o = (j * s + i) * 4;
        for (let n = 0; n < 3; n++) img.data[o + n] = K.lerp(P[0][n], P[2][n], k) * (0.65 + 0.7 * streak);
        img.data[o + 3] = 255;
      }
      c.putImageData(img, 0, 0);
    });
  }

  function panelTexture() {
    const Dc = CFG.dish, [w, h] = Dc.px, [nu, nv] = Dc.panels, col = new THREE.Color(Dc.color).getStyle();
    const tex = canvasTexture(w, h, (c) => {
      c.fillStyle = col; c.fillRect(0, 0, w, h);
      c.strokeStyle = Dc.line; c.lineWidth = 2; c.beginPath();
      for (let i = 0; i <= nu; i++) { c.moveTo(i * w / nu, 0); c.lineTo(i * w / nu, h); }
      for (let j = 0; j <= nv; j++) { c.moveTo(0, j * h / nv); c.lineTo(w, j * h / nv); }
      c.stroke();
    });
    return tex;
  }

  // ---------- the Wi-Fi field on floors, walls and ground ----------
  const FIELD_VERT = `
    varying vec3 vPos; varying vec3 vN;
    #include <fog_pars_vertex>
    void main() {
      vPos = (modelMatrix * vec4(position, 1.0)).xyz; vN = normalize(mat3(modelMatrix) * normal);
      vec4 mvPosition = viewMatrix * vec4(vPos, 1.0);
      gl_Position = projectionMatrix * mvPosition;
      #include <fog_vertex>
    }`;
  const FIELD_FRAG = `
    uniform vec3 router, base, lightDir, pal[4], hole; uniform vec4 house; uniform vec2 body;
    uniform float bodyR, bodyH, wallZ, wallPass, bodyPass, gain, near, lambda, phase, crest, wifi, alpha, ambient, diffuse;
    varying vec3 vPos; varying vec3 vN;
    #include <fog_pars_fragment>
    // how much of the router's power reaches p: halved by each wall crossed, cut where the body is in the way
    float reach(vec3 p) {
      float k = 1.0;
      bool inside = p.x > house.x && p.x < house.y && p.z > house.z && p.z < house.w;
      if (!inside) k *= wallPass;
      else if ((p.z - wallZ) * (router.z - wallZ) < 0.0) k *= wallPass;
      vec2 a = router.xz, ab = p.xz - a;
      float s = clamp(dot(body - a, ab) / max(dot(ab, ab), 1e-6), 0.0, 1.0);
      float miss = length(a + ab * s - body), h = mix(router.y, p.y, s);
      float hit = (1.0 - smoothstep(bodyR * 0.7, bodyR * 1.3, miss)) * step(h, bodyH) * step(0.02, s);
      return k * mix(1.0, bodyPass, hit);
    }
    vec3 ramp(float x) {
      x = clamp(x, 0.0, 1.0) * 3.0;
      vec3 c = mix(pal[0], pal[1], clamp(x, 0.0, 1.0));
      c = mix(c, pal[2], clamp(x - 1.0, 0.0, 1.0));
      return mix(c, pal[3], clamp(x - 2.0, 0.0, 1.0));
    }
    void main() {
      if (hole.z > 0.0 && length(vPos.xz - hole.xy) < hole.z) discard;
      vec3 n = normalize(vN);
      vec3 col = base * (ambient + diffuse * max(dot(n, lightDir), 0.0));
      float d = distance(vPos, router);
      float w = 0.5 + 0.5 * cos(6.2831853 * (d - phase) / lambda);
      float sharp = crest * (1.0 - smoothstep(0.12, 0.35, fwidth(d) / lambda));   // crests fade before they alias
      float strength = gain / (d * d + near * near) * reach(vPos);
      col = mix(col, ramp(1.0 - exp(-strength)) * mix(1.0, 0.4 + 1.0 * w, sharp), wifi);
      gl_FragColor = vec4(col, alpha);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      #include <fog_fragment>
    }`;

  function fieldUniforms() {
    const H = CFG.home, [sx, sz] = H.size, F = CFG.field, P = CFG.person;
    return {
      router: { value: V([0, 0, 0]) }, body: { value: new THREE.Vector2(P.at[0], P.at[2]) }, bodyR: { value: P.shadowR },
      bodyH: { value: P.height }, wallZ: { value: H.partitionZ }, house: { value: new THREE.Vector4(-sx / 2, sx / 2, -sz / 2, sz / 2) },
      wallPass: { value: D.wallPass }, bodyPass: { value: D.bodyPass }, gain: { value: F.gain }, near: { value: F.near },
      lambda: { value: lambda() }, phase: { value: 0 }, crest: { value: F.crest }, wifi: { value: 0 },
      lightDir: { value: V(CFG.light.dir).normalize() }, ambient: { value: CFG.shade.ambient }, diffuse: { value: CFG.shade.diffuse },
      pal: { value: F.palette.map(V) }, hole: { value: V([0, 0, 0]) },
    };
  }

  function fieldMaterial(base, transparent = false) {
    const uniforms = Object.assign(THREE.UniformsUtils.clone(THREE.UniformsLib.fog), shared,
      { base: { value: V(base) }, alpha: { value: 1 } });
    return new THREE.ShaderMaterial({ uniforms, fog: true, transparent, vertexShader: FIELD_VERT, fragmentShader: FIELD_FRAG });
  }

  // ---------- builders ----------
  function box([w, h, d], [x, y, z], mat) {        // a box standing on y, centred on x and z
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y + h / 2, z);
    return m;
  }

  function makeHome(scene) {
    const H = CFG.home, [sx, sz] = H.size, t = H.wallT, h = H.wallH;
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(sx, sz), fieldMaterial(H.floor));
    floor.rotation.x = -Math.PI / 2; floor.position.y = 0.002;
    const wall = fieldMaterial(H.wall);
    partition = box([sx, h, t], [0, 0, H.partitionZ], fieldMaterial(H.partition, true));
    scene.add(floor, partition,
      box([sx + t, h, t], [0, 0, -sz / 2], wall), box([t, h, sz], [-sx / 2, 0, 0], wall), box([t, h, sz], [sx / 2, 0, 0], wall));
    const G = CFG.ground, ground = new THREE.Mesh(new THREE.PlaneGeometry(G.size, G.size), fieldMaterial(G.color));
    ground.rotation.x = -Math.PI / 2; ground.position.y = G.y;
    scene.add(ground);
  }

  function makeRouter(scene) {
    const Ro = CFG.router, [x, top, z] = Ro.at, Sh = Ro.shelf, B = Ro.body, g = new THREE.Group();
    g.add(box(Sh.size, [x, top - Sh.size[1], z], new THREE.MeshStandardMaterial({ color: Sh.color, roughness: 0.8 })));
    const shell = new THREE.MeshStandardMaterial({ color: B.color, roughness: 0.4, emissive: Ro.emissive, emissiveIntensity: 0 });
    g.add(box(B.size, [x, top, z], shell));
    const A = Ro.antenna;
    for (const s of [-1, 1]) {
      const a = new THREE.Mesh(new THREE.CylinderGeometry(A.r, A.r, A.len, 12), shell);
      a.position.set(x + s * A.x, top + B.size[1] + A.len / 2, z - B.size[2] / 2 + A.r); a.rotation.z = -s * A.tilt;
      g.add(a);
    }
    const Le = Ro.led, ledMat = new THREE.MeshBasicMaterial({ color: Le.color });
    for (let i = 0; i < Le.n; i++) g.add(box(Le.size, [x + (i - (Le.n - 1) / 2) * Le.gap, top + B.size[1] * 0.4, z + B.size[2] / 2], ledMat));
    const glow = SPACE.glow(Ro.glow.color, 1.6);
    const centre = V([x, top + B.size[1] / 2, z]);
    glow.position.copy(centre); glow.scale.setScalar(Ro.glow.size); glow.material.opacity = 0;
    g.add(glow);
    scene.add(g);
    return { shell, glow, centre };
  }

  function makePerson(scene) {
    const P = CFG.person;
    personMat = new THREE.MeshStandardMaterial({ color: P.color, roughness: P.rough });
    const m = SPACE.mannequin(personMat, P.body);
    m.pose(...P.pose);
    m.root.scale.setScalar(P.height); m.root.position.set(...P.at); m.root.rotation.y = Math.PI;
    scene.add(m.root);
    return m;
  }

  // a pupil of unit diameter facing +z with its iris ring, a glint, and a ring the size of another
  // circle (the dish) to compare against it
  function makeGiant(scene) {
    const G = CFG.giant, g = new THREE.Group(), r = 0.5;
    const disk = new THREE.Mesh(new THREE.CircleGeometry(r, 128), new THREE.MeshStandardMaterial({ color: G.pupil, roughness: G.gloss }));
    const iris = new THREE.Mesh(new THREE.RingGeometry(r, r * G.iris, 128), new THREE.MeshBasicMaterial({ map: irisTexture() }));
    iris.position.z = -0.001;
    const spark = SPACE.glow(G.spark.color, 2.4);
    spark.position.set(...G.spark.at, 0.01); spark.scale.setScalar(G.spark.size);
    const C = G.compare, compareMat = new THREE.MeshBasicMaterial({ color: C.color, transparent: true, opacity: 0, depthWrite: false });
    const compare = new THREE.Mesh(new THREE.RingGeometry(1 - C.width, 1, 160), compareMat);
    compare.position.z = 0.02;
    g.add(disk, iris, spark, compare);
    scene.add(g);
    return { group: g, compare, compareMat };
  }

  // the radio dish: a spherical cap with its rim at ground level, sunk into a hole in the ground
  function makeDish(scene) {
    const Dc = CFG.dish, a = D.skyEyeM / 2, Rc = Dc.curvature, depth = Rc - Math.sqrt(Rc * Rc - a * a), pts = [];
    for (let i = 0; i <= Dc.rings; i++) {
      const x = a * i / Dc.rings;
      pts.push(new THREE.Vector2(x, Rc - Math.sqrt(Rc * Rc - x * x) - depth));
    }
    const tex = panelTexture();
    const m = new THREE.Mesh(new THREE.LatheGeometry(pts, Dc.segments),
      new THREE.MeshStandardMaterial({ map: tex, color: 0xffffff, metalness: Dc.metal, roughness: Dc.rough, side: THREE.DoubleSide }));
    m.position.set(Dc.at[0], 0, Dc.at[1]);
    scene.add(m);
    return m;
  }

  function makeEye() {
    const E = CFG.eye, scene = new THREE.Scene();
    scene.background = new THREE.Color(E.background);
    const Li = CFG.light, key = new THREE.DirectionalLight(0xffffff, Li.power * 1.4);
    key.position.set(0.4, 0.8, 1);
    scene.add(key, new THREE.HemisphereLight(Li.sky, Li.floor, Li.ambient));
    const ball = new THREE.Mesh(new THREE.SphereGeometry(E.radius, 96, 64),
      new THREE.MeshStandardMaterial({ map: eyeTexture(), roughness: 0.18 }));
    ball.rotation.y = E.look;
    scene.add(ball);
    return { scene, dir: V([Math.sin(E.look), 0, Math.cos(E.look)]) };
  }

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
          gl_FragColor = vec4(mix(horizon, top, pow(k, 0.6)), 1.0);
          #include <colorspace_fragment>
        }`,
    })));
    return s;
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data; L = data.labels;
    let scene;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.01, far: 100000 }));
    R.autoClear = false;
    sky = skyBackdrop(); skyCam = new THREE.PerspectiveCamera(CFG.fov, K.W / K.H, 0.1, 10);
    world = new THREE.Scene();
    fog = new THREE.Fog(new THREE.Color().setRGB(...CFG.sky.horizon, THREE.LinearSRGBColorSpace), 1, 10); world.fog = fog;
    const Li = CFG.light, key = new THREE.DirectionalLight(0xfff1dc, Li.power);
    key.position.set(...Li.dir);
    world.add(key, new THREE.HemisphereLight(Li.sky, Li.floor, Li.ambient));
    shared = fieldUniforms();
    makeHome(world);
    router = makeRouter(world);
    shared.router.value.copy(router.centre);
    person = makePerson(world);
    giant = makeGiant(world);
    dish = makeDish(world);
    eye = makeEye();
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
    SPACE.clip(camera, p.dist * CFG.clip.near, p.dist * CFG.clip.far);
    fog.near = p.dist * CFG.fog.near; fog.far = p.dist * CFG.fog.far;
  }
  const glide = (a, b, p) => view(mix(a, b, K.ease(p)));
  // a pull-back from a to b: distance grows exponentially with p and the aim point moves in step with
  // the distance, so the home stays in frame until the wide shot takes over
  function pullBack(a, b, p) {
    const m = mix(a, b, p), q = (m.dist - a.dist) / (b.dist - a.dist);
    view({ ...m, look: a.look.map((v, i) => K.lerp(v, b.look[i], q)) });
  }

  // ---------- staging ----------
  // wifi 0..1: the plain look turns into Wi-Fi vision; size: the giant pupil's diameter (m, 0 hides
  // it); dishK: the dish's scale; compare 0..1: the dish's ring on the pupil; crest, gain: how strongly
  // the field's crests and the field show; see: the wall's opacity in Wi-Fi vision; lamp: the router's glow
  function stage(T, { wifi = 0, size = 0, dishK = 0, compare = 0, crest = CFG.field.crest, gain = CFG.field.gain,
                     see = CFG.home.seeThrough, lamp = 1 } = {}) {
    shared.wifi.value = wifi; shared.phase.value = T * CFG.field.speed; shared.crest.value = crest; shared.gain.value = gain;
    partition.material.uniforms.alpha.value = K.lerp(1, see, wifi);
    router.shell.emissiveIntensity = wifi; router.glow.material.opacity = wifi * lamp;
    const P = CFG.person, base = new THREE.Color(P.color);
    personMat.color.setRGB(K.lerp(base.r, P.dark[0], wifi), K.lerp(base.g, P.dark[1], wifi), K.lerp(base.b, P.dark[2], wifi));
    const G = CFG.giant;
    giant.group.visible = size > 0;
    giant.group.scale.setScalar(Math.max(size, 1e-6));
    giant.group.position.set(G.at[0], size * (G.iris / 2 + G.lift), G.at[1]);
    giant.compare.scale.setScalar(D.skyEyeM / 2 / Math.max(size, 1e-6));
    giant.compareMat.opacity = compare;
    dish.visible = dishK > 0;
    dish.scale.setScalar(Math.max(dishK, 1e-6));
    shared.hole.value.set(CFG.dish.at[0], CFG.dish.at[1], dishK > 0 ? D.skyEyeM / 2 * dishK : 0);
  }
  function frame() {
    const look = V([0, 0, -1]).applyQuaternion(camera.quaternion);
    sky.children[0].material.uniforms.tilt.value = look.y * 0.9;
    R.clear(); R.render(sky, skyCam); R.clearDepth(); R.render(world, camera);
  }
  function eyeFrame() { R.clear(); R.render(eye.scene, camera); }
  // the giant pupil's diameter while it grows from a real pupil (p = 0) to the size needed (p = 1)
  const grown = p => Math.exp(K.lerp(Math.log(pupilM()), Math.log(neededM()), p));

  // ---------- 2D drawing over the 3D picture ----------
  const small = document.createElement("canvas"), smallCtx = small.getContext("2d");
  // the frame as a pupil far smaller than the wave would see it: blurred into fog (amount 0..1)
  function fogBlur(amount) {
    if (amount <= 0) return;
    const B = CFG.blur, w = Math.round(K.W / B.scale), h = Math.round(K.H / B.scale), m = B.overscan;
    small.width = w; small.height = h;
    smallCtx.filter = `blur(${B.radius * amount}px)`;
    smallCtx.drawImage(K.glCanvas, -m, -m, w + 2 * m, h + 2 * m);
    const c = K.ctx;
    c.save(); c.globalAlpha = K.clamp(amount * 2); c.imageSmoothingQuality = "high"; c.drawImage(small, 0, 0, K.W, K.H); c.restore();
  }
  // the blur amount t s into a stretch that started at t0, easing off and back but never clearing
  const hunting = (t, t0) => 1 - CFG.blur.hunt.depth * (0.5 - 0.5 * Math.cos(TAU * Math.max(0, t - t0) / CFG.blur.hunt.period));
  function dip(alpha) {
    if (alpha <= 0) return;
    const c = K.ctx; c.save(); c.globalAlpha = Math.min(1, alpha); c.fillStyle = "#000"; c.fillRect(0, 0, K.W, K.H); c.restore();
  }
  const dipAround = (t, tc) => 1 - K.seg(Math.abs(t - tc), 0, CFG.dip);
  const inFrame = (x, text, font = "small") => {
    const w = K.measure(text, font) / 2 + 40;
    return K.clamp(x, CFG.edge + w, K.W - CFG.edge - w);
  };
  // a pill above a world point with a leader down to it
  function tag(p, text, alpha, { lift = 150, color = "text" } = {}) {
    if (alpha <= 0) return;
    const [x, y] = project(p), px = inFrame(x, text);
    K.leader(x, y, px, y - lift + 34, alpha);
    K.pill(text, px, y - lift, { alpha, color });
  }
  // a dimension line between world points a and b, pushed `gap` px off to one side, text beyond it
  function dimension(a, b, text, alpha, { side = 1, color = "highlight", font = "title" } = {}) {
    if (alpha <= 0) return;
    const [ax, ay] = project(a), [bx, by] = project(b), Dm = CFG.dim, c = K.ctx;
    const len = Math.hypot(bx - ax, by - ay) || 1, nx = -(by - ay) / len * side, ny = (bx - ax) / len * side;
    const p1 = [ax + nx * Dm.gap, ay + ny * Dm.gap], p2 = [bx + nx * Dm.gap, by + ny * Dm.gap];
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color(color); c.lineWidth = Dm.width;
    c.shadowColor = K.color("shadow"); c.shadowBlur = 8;
    c.beginPath(); c.moveTo(...p1); c.lineTo(...p2);
    for (const [x, y] of [p1, p2]) { c.moveTo(x - nx * Dm.tick, y - ny * Dm.tick); c.lineTo(x + nx * Dm.tick, y + ny * Dm.tick); }
    c.stroke(); c.restore();
    const tx = (p1[0] + p2[0]) / 2 + nx * (Dm.textGap + 20), ty = (p1[1] + p2[1]) / 2 + ny * (Dm.textGap + 20);
    K.text(text, inFrame(tx, text, font), ty, { font, color, alpha });
  }
  function ring(x, y, r, alpha, t) {
    if (alpha <= 0) return;
    const G = CFG.ring, c = K.ctx;
    c.save(); c.globalAlpha = alpha; c.strokeStyle = K.color("highlight"); c.lineWidth = G.width;
    c.beginPath(); c.arc(x, y, Math.max(G.min, r + G.pad) + G.pulse * Math.sin(t * TAU), 0, TAU); c.stroke(); c.restore();
  }
  const title = (text, alpha, { line = 0, font = "title", color = "highlight" } = {}) =>
    K.text(text, K.W / 2, K.H * CFG.titleY + line * CFG.statGap, { font, color, alpha });
  // the stat and its caption: a big figure with a pill under it
  function stat(figure, caption, alpha, captionAlpha = alpha) {
    title(figure, alpha, { font: "stat" });
    K.pill(caption, K.W / 2, K.H * CFG.titleY + CFG.statGap, { alpha: captionAlpha, font: "label" });
  }

  // a wave train along dir, from `from` to `length` m out from origin, swinging along side at its true
  // wavelength; shift (m) moves the crests (positive: outwards), and the swing swells over the first few cm
  function waveLine(origin, dir, side, { from = 0, length, amp, shift, alpha }) {
    if (alpha <= 0) return;
    const Ln = CFG.line, c = K.ctx, col = K.color("accent"), pts = [];
    for (let s = from; s <= length; s += Ln.step) {
      const y = amp * Math.cos(TAU * (s - shift) / lambda()) * K.seg(s, from, from + Ln.taper);
      pts.push(project(origin.clone().addScaledVector(dir, s).addScaledVector(side, y)));
    }
    c.save(); c.globalAlpha = alpha; c.strokeStyle = col; c.lineWidth = Ln.width; c.lineCap = c.lineJoin = "round";
    c.shadowColor = col; c.shadowBlur = Ln.glow;
    c.beginPath(); c.moveTo(...pts[0]); for (const p of pts.slice(1)) c.lineTo(...p); c.stroke(); c.restore();
  }
  // a bracket under one wavelength of a wave line, starting `from` m along it
  function waveBracket(origin, dir, side, from, amp, alpha) {
    const off = side.clone().multiplyScalar(-amp * 1.4);
    const a = origin.clone().addScaledVector(dir, from).add(off), b = a.clone().addScaledVector(dir, lambda());
    dimension(a, b, lambdaText(), alpha, { side: 1 });
  }

  // ---------- scenes ----------
  window.SCENES = {
    // Wi-Fi is light your eyes never see. But even if they could, the blur lasts until your pupil is almost 700 meters wide.
    hook(t, sc, T) {
      const tb = at(sc, "But", 2.9), tc = at(sc, "could,", 4.1), t7 = at(sc, "700", 7.6), end = sc.duration;
      glide(S.open, S.over, K.seg(t, 0, end));
      const on = K.seg(t, tb, tc);
      stage(T, { wifi: on });
      frame();
      fogBlur(on * hunting(t, tc));
      tag(router.centre, L.hidden, K.seg(t, 0.4, 0.8) * (1 - K.seg(t, tb - 0.3, tb)));
      stat(neededText(), L.pupilNeeded, K.seg(t, t7 - 0.15, t7 + 0.15), K.seg(t, t7 + 0.2, t7 + 0.5));
    },

    // Picture it sharp: your router glows through the wall like a lamp, and your watery body casts a shadow.
    glow(t, sc, T) {
      const ts = at(sc, "sharp:", 0.7), tr = at(sc, "router", 1.4), tw = at(sc, "wall", 2.9), tl = at(sc, "lamp,", 3.6),
            tb = at(sc, "body", 5.0);
      glide(S.over, S.top, K.seg(t, tl, tb + 0.3));
      stage(T, { wifi: 1 });
      frame();
      fogBlur(1 - K.seg(t, ts - 0.2, ts + 0.4));
      const H = CFG.home;
      const front = 1 - K.seg(t, tl, tl + 0.4);
      tag(router.centre, L.router, K.seg(t, tr - 0.1, tr + 0.2) * front, { lift: 120, color: "accent" });
      tag(V([0, H.wallH, H.partitionZ]), L.wall, K.seg(t, tw - 0.1, tw + 0.2) * front, { lift: 200 });
      const P = CFG.person;
      tag(V([P.at[0], P.height, P.at[2]]), L.body, K.seg(t, tb - 0.1, tb + 0.2), { lift: 200 });
    },

    // But each wave is 12.5 centimeters long, over 200,000 times longer than green light.
    wave(t, sc, T) {
      const tn = at(sc, "12.5", 1.4), to = at(sc, "over", 3.2), tg = at(sc, "green", 5.6);
      glide(S.near, S.nearIn, K.seg(t, 0, sc.duration));
      const W = CFG.routerWave;
      stage(T, { wifi: 1, crest: W.crest, gain: W.gain, see: 1, lamp: W.lamp });   // crests on a surface are spread wider than one wave: the line shows its length
      frame();
      const dir = V([1, 0, 0]).applyQuaternion(camera.quaternion).setY(0).normalize();
      const side = V([0, 1, 0]).applyQuaternion(camera.quaternion), shift = T * CFG.field.speed;   // swing up the screen, bracket below
      waveLine(router.centre, dir, side, { from: W.from, length: W.length, amp: W.amp, shift, alpha: K.seg(t, 0.4, 1.0) });
      const shown = K.seg(t, tn - 0.15, tn + 0.15) * (1 - K.seg(t, to - 0.3, to));
      waveBracket(router.centre, dir, side, W.bracketAt, W.amp, shown);
      K.pill(L.slowed, K.W / 2, K.H * CFG.pillY, { alpha: shown });
      stat(ratioText(), `${L.longer} ${L.green}`, K.seg(t, to + 0.2, to + 0.5), K.seg(t, tg - 0.2, tg + 0.1));
      dip(1 - K.seg(t, 0, CFG.dip));
    },

    // A 3 millimeter pupil cannot tell where waves that big come from. It all melts into fog.
    fog(t, sc, T) {
      const t3 = at(sc, "3", 0.2), tw = at(sc, "waves", 2.5), cut = at(sc, "It", 4.1) - 0.15;
      if (t < cut) {
        glide(S.eyeNear, S.eyeFar, K.seg(t, t3 + 0.8, tw + 0.6));
        eyeFrame();
        const E = CFG.eye, W = E.wave, start = V([E.radius, 0, 0]), dir = V([1, 0, 0]), up = V([0, 1, 0]);
        waveLine(start, dir, up, { length: W.length, amp: W.amp, shift: -T * W.speed, alpha: K.seg(t, 1.0, 1.6) });
        const centre = eye.dir.clone().multiplyScalar(E.radius), [x, y] = project(centre), [, ey] = project(V([0, 0, 0]));
        const r = SPACE.screenRadius(K, camera, centre, pupilM() / 2), a = K.seg(t, t3 - 0.1, t3 + 0.2);
        ring(x, y, r, a, t);
        const label = `${L.pupil} · ${D.pupilMm} mm`, top = ey - SPACE.screenRadius(K, camera, V([0, 0, 0]), E.radius);
        K.pill(label, inFrame(x, label), Math.min(top, y - CFG.ring.min) - E.pillGap, { alpha: a, color: "highlight" });
        waveBracket(start, dir, up, W.bracketAt, W.amp, K.seg(t, tw - 0.15, tw + 0.15));
        K.pill(L.wave, K.W / 2, K.H * CFG.titleY, { alpha: K.seg(t, tw, tw + 0.3), color: "accent" });
      } else {
        view(S.over);
        stage(T, { wifi: 1 });
        frame();
        fogBlur(hunting(t, cut));
        K.pill(L.fog, K.W / 2, K.H * CFG.titleY, { alpha: K.seg(t, cut + 0.3, cut + 0.6) });
      }
      dip(Math.max(1 - K.seg(t, 0, CFG.dip), dipAround(t, cut)));
    },

    // To see it as sharply as this screen, your pupil must grow just as much: almost 700 meters.
    size(t, sc, T) {
      const ts = at(sc, "sharply", 1.0), tp = at(sc, "pupil", 3.1), t7 = at(sc, "700", 5.7);
      const p = K.ease(K.seg(t, tp - 0.4, t7 - 0.2));
      pullBack(S.over, S.far, p);
      stage(T, { wifi: 1, size: grown(p) });
      frame();
      fogBlur(1 - K.seg(t, ts - 0.2, ts + 0.5));
      const G = CFG.giant, n = neededM(), cy = n * (G.iris / 2 + G.lift), a = K.seg(t, t7 - 0.15, t7 + 0.15);
      dimension(V([G.at[0] - n / 2, cy, G.at[1]]), V([G.at[0] + n / 2, cy, G.at[1]]), neededText(), a, { side: 1 });
      tag(V([0, CFG.home.wallH, 0]), L.home, K.seg(t, t7 - 0.6, t7 - 0.3), { lift: 220, color: "accent" });
    },

    // Even China's Sky Eye, a radio dish 500 meters wide, is too small.
    sky(t, sc, T) {
      const te = at(sc, "Sky", 1.0), t5 = at(sc, "500", 2.8), ts = at(sc, "too", 4.4);
      glide(S.far, S.skyEye, K.seg(t, 0, te + 0.6));
      const rise = K.easeBack(K.seg(t, te - 0.2, te - 0.2 + CFG.dish.rise));
      stage(T, { wifi: 1, size: neededM(), dishK: rise, compare: K.seg(t, ts - 0.2, ts + 0.2) });
      frame();
      const Dc = CFG.dish, a = D.skyEyeM / 2;
      const named = K.seg(t, te, te + 0.3), sized = K.seg(t, t5 - 0.15, t5 + 0.15);
      dimension(V([Dc.at[0] - a, 0, Dc.at[1]]), V([Dc.at[0] + a, 0, Dc.at[1]]), sized > 0 ? `${L.skyEye} · ${D.skyEyeM} m` : L.skyEye,
        named, { side: 1 });
      const G = CFG.giant, n = neededM(), cy = n * (G.iris / 2 + G.lift);
      dimension(V([G.at[0] - n / 2, cy, G.at[1]]), V([G.at[0] + n / 2, cy, G.at[1]]), neededText(), 1 - K.seg(t, te - 0.3, te), { side: 1 });
    },

    // So that glow stays hidden from you, because
    loop(t, sc, T) {
      const p = K.ease(K.seg(t, 0, sc.duration));
      pullBack(S.open, S.skyEye, 1 - p);
      stage(T, { wifi: 1 - K.seg(t, sc.duration * 0.5, sc.duration), size: grown(1 - p), dishK: 1 - K.seg(t, 0, 0.6) });
      frame();
    },
  };
})();
