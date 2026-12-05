// 3D overlay for the Earth video: a lit globe built from NASA maps (day surface, night lights,
// clouds) with a thin atmosphere, and a basketball, filmed by a camera that follows the narration.
// Layout, camera poses and look live in CFG; facts come from topic.json "data".
"use strict";
(() => {
  const CFG = {
    fov: 35,
    sun: [-0.45, 0.3, 0.85],                  // direction the sunlight comes from (world space)
    earth: { segments: 192, spin: 0.035, phase: -1.75, tilt: 0.41, atmosphere: 1.022, cloudDrift: 0.004 },
    look: { exposure: 1.0, nightGain: 0.8, oceanShine: 0.55, rim: 0.85, cloudOpacity: 0.85, haze: [0.025, 0.06, 0.15] },
    stars: { count: 1400, seed: 5, radius: 40, size: 0.05, brightness: 0.55 },
    hook: { from: [0.0, 0.62, 1.04], to: [0.0, 0.58, 0.98], target: [0.0, 1.35, -0.6], roll: 0.06 },
    wide: { distance: 3.7, height: 0.05, aimY: -0.22 },
    stack: { earthY: 0.52, ballY: -0.42, radius: 0.33, swap: 0.35 },
    ball: { size: [2048, 1024], pebble: 220, seam: 0.012, color: [214, 98, 36], roughness: 0.62, bump: 0.012 },
  };
  let K, D, R, scene, camera, earth, earthMat, atmosphere, ball, stars;
  const V = (a) => new THREE.Vector3(...a);
  const sunDir = V(CFG.sun).normalize();

  // ---------- materials ----------
  function mapTexture(name, color = true) {
    const img = K.image(name);
    if (!img) return null;
    const tex = new THREE.Texture(img);
    tex.colorSpace = color ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    tex.anisotropy = R.capabilities.getMaxAnisotropy();
    tex.wrapS = THREE.RepeatWrapping;
    tex.needsUpdate = true;
    return tex;
  }

  function earthMaterial() {
    const blank = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
    blank.needsUpdate = true;
    return new THREE.ShaderMaterial({
      uniforms: {
        dayMap: { value: mapTexture("earth") || blank },
        nightMap: { value: mapTexture("earth_night") || blank },
        cloudMap: { value: mapTexture("earth_clouds", false) || blank },
        sunDir: { value: sunDir },
        cloudShift: { value: 0 },
        nightGain: { value: CFG.look.nightGain },
        oceanShine: { value: CFG.look.oceanShine },
        rim: { value: CFG.look.rim },
        haze: { value: new THREE.Vector3(...CFG.look.haze) },
        cloudOpacity: { value: CFG.look.cloudOpacity },
      },
      vertexShader: `
        varying vec3 vNormal; varying vec3 vPos; varying vec2 vUv;
        void main() {
          vUv = uv;
          vNormal = normalize(mat3(modelMatrix) * normal);
          vec4 wp = modelMatrix * vec4(position, 1.0);
          vPos = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }`,
      fragmentShader: `
        uniform sampler2D dayMap, nightMap, cloudMap;
        uniform vec3 sunDir, haze; uniform float cloudShift, nightGain, oceanShine, rim, cloudOpacity;
        varying vec3 vNormal; varying vec3 vPos; varying vec2 vUv;
        vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
        void main() {
          vec3 n = normalize(vNormal), v = normalize(cameraPosition - vPos);
          float ndl = dot(n, sunDir), lit = max(ndl, 0.0);
          float day = smoothstep(-0.12, 0.22, ndl);
          vec3 albedo = lin(texture2D(dayMap, vUv).rgb);
          float cloud = texture2D(cloudMap, vUv + vec2(cloudShift, 0.0)).r * cloudOpacity;
          float water = smoothstep(0.02, 0.08, albedo.b - max(albedo.r, albedo.g));
          vec3 col = albedo * (0.015 + 1.15 * lit) + haze * lit;
          vec3 h = normalize(sunDir + v);
          col += vec3(1.0, 0.92, 0.8) * pow(max(dot(n, h), 0.0), 70.0) * water * oceanShine * lit * (1.0 - cloud);
          col = mix(col, vec3(0.92, 0.94, 1.0) * (0.01 + 1.05 * lit), cloud);
          col += lin(texture2D(nightMap, vUv).rgb) * vec3(1.0, 0.78, 0.5) * nightGain * (1.0 - day) * (1.0 - cloud * 0.8);
          float f = pow(1.0 - max(dot(n, v), 0.0), 2.5);
          col += vec3(0.25, 0.5, 1.0) * f * rim * (0.08 + smoothstep(-0.3, 0.6, ndl));
          gl_FragColor = vec4(col, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }

  // glow from how close each view ray passes to the planet: brightest just above the surface,
  // fading to nothing at the top of the shell, so the air has no hard upper edge
  function atmosphereMaterial() {
    return new THREE.ShaderMaterial({
      uniforms: { sunDir: { value: sunDir }, center: { value: new THREE.Vector3() }, inner: { value: 1 }, outer: { value: CFG.earth.atmosphere } },
      side: THREE.BackSide, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,
      vertexShader: `
        varying vec3 vPos;
        void main() {
          vec4 wp = modelMatrix * vec4(position, 1.0); vPos = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }`,
      fragmentShader: `
        uniform vec3 sunDir, center; uniform float inner, outer; varying vec3 vPos;
        void main() {
          vec3 rd = normalize(vPos - cameraPosition), oc = center - cameraPosition;
          vec3 closest = cameraPosition + rd * dot(oc, rd) - center;
          float d = length(closest);
          float h = clamp((d - inner) / (outer - inner), 0.0, 1.0);
          float density = pow(1.0 - h, 2.2);
          float ndl = dot(normalize(closest), sunDir);
          float lit = smoothstep(-0.3, 0.4, ndl);
          float dusk = smoothstep(-0.25, 0.05, ndl) * (1.0 - smoothstep(0.05, 0.4, ndl));
          vec3 col = mix(vec3(0.32, 0.58, 1.0), vec3(1.0, 0.5, 0.22), dusk * 0.75) * density * (0.04 + 1.5 * lit);
          gl_FragColor = vec4(col, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }

  // a basketball's colour and pebbled bump, painted once onto equirectangular canvases
  function basketballMaps() {
    const B = CFG.ball, [w, h] = B.size;
    const col = document.createElement("canvas"), bump = document.createElement("canvas");
    col.width = bump.width = w; col.height = bump.height = h;
    const ci = col.getContext("2d").createImageData(w, h), bi = bump.getContext("2d").createImageData(w, h);
    for (let j = 0; j < h; j++) {
      const lat = (0.5 - (j + 0.5) / h) * Math.PI, cl = Math.cos(lat), y = Math.sin(lat);
      for (let i = 0; i < w; i++) {
        const lon = ((i + 0.5) / w - 0.5) * 2 * Math.PI, x = cl * Math.sin(lon), z = cl * Math.cos(lon);
        const seam = Math.abs(y) < B.seam || Math.abs(x) < B.seam || Math.abs(Math.abs(z) - 0.62 - 0.18 * y * y) < B.seam * 1.2;
        const p = K.vnoise(x * B.pebble, y * B.pebble, z * B.pebble), o = (j * w + i) * 4;
        const shade = 0.88 + 0.12 * p;
        ci.data[o] = seam ? 18 : B.color[0] * shade; ci.data[o + 1] = seam ? 14 : B.color[1] * shade;
        ci.data[o + 2] = seam ? 12 : B.color[2] * shade; ci.data[o + 3] = 255;
        const b = seam ? 40 : 140 + 115 * p;
        bi.data[o] = bi.data[o + 1] = bi.data[o + 2] = b; bi.data[o + 3] = 255;
      }
    }
    col.getContext("2d").putImageData(ci, 0, 0); bump.getContext("2d").putImageData(bi, 0, 0);
    const map = new THREE.CanvasTexture(col); map.colorSpace = THREE.SRGBColorSpace;
    return { map, bumpMap: new THREE.CanvasTexture(bump) };
  }

  function starField() {
    const S = CFG.stars, r = K.rng(S.seed), pos = new Float32Array(S.count * 3);
    for (let i = 0; i < S.count; i++) {
      const u = r() * 2 - 1, a = r() * Math.PI * 2, s = Math.sqrt(1 - u * u);
      pos.set([S.radius * s * Math.cos(a), S.radius * u, S.radius * s * Math.sin(a)], i * 3);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    return new THREE.Points(g, new THREE.PointsMaterial({ size: S.size, color: new THREE.Color(S.brightness, S.brightness, S.brightness), sizeAttenuation: true }));
  }

  // ---------- world ----------
  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    R = new THREE.WebGLRenderer({ canvas: K.glCanvas, antialias: true, preserveDrawingBuffer: true });
    R.setPixelRatio(1); R.setSize(K.W, K.H, false);
    R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = CFG.look.exposure;
    R.outputColorSpace = THREE.SRGBColorSpace;
    scene = new THREE.Scene(); scene.background = new THREE.Color(0x000000);
    camera = new THREE.PerspectiveCamera(CFG.fov, K.W / K.H, 0.001, 100);

    earthMat = earthMaterial();
    earth = new THREE.Mesh(new THREE.SphereGeometry(1, CFG.earth.segments, CFG.earth.segments), earthMat);
    atmosphere = new THREE.Mesh(new THREE.SphereGeometry(CFG.earth.atmosphere, CFG.earth.segments, CFG.earth.segments), atmosphereMaterial());
    earth.add(atmosphere);
    earth.rotation.z = CFG.earth.tilt;
    scene.add(earth);

    const { map, bumpMap } = basketballMaps();
    ball = new THREE.Mesh(new THREE.SphereGeometry(1, 128, 128),
      new THREE.MeshStandardMaterial({ map, bumpMap, bumpScale: CFG.ball.bump, roughness: CFG.ball.roughness }));
    ball.visible = false;
    scene.add(ball);
    const light = new THREE.DirectionalLight(0xfff4e6, 3.2); light.position.copy(sunDir);
    scene.add(light, new THREE.HemisphereLight(0x8fb4ff, 0x1a1008, 0.35));

    stars = starField(); scene.add(stars);
  };

  // ---------- helpers ----------
  const lerpV = (a, b, t) => V(a).lerp(V(b), t);
  function project(v) {
    const p = v.clone().project(camera);
    return [(p.x * 0.5 + 0.5) * K.W, (-p.y * 0.5 + 0.5) * K.H];
  }
  function frame(T) {
    const u = atmosphere.material.uniforms;
    u.center.value.copy(earth.position); u.inner.value = earth.scale.x; u.outer.value = earth.scale.x * CFG.earth.atmosphere;
    earth.rotation.y = CFG.earth.phase + T * CFG.earth.spin;
    earthMat.uniforms.cloudShift.value = T * CFG.earth.cloudDrift;
    ball.rotation.y = T * 0.6; ball.rotation.x = 0.35;
    R.render(scene, camera);
  }
  const gapY = () => (CFG.stack.earthY + CFG.stack.ballY) / 2;
  function wide(t) {
    camera.position.set(0, CFG.wide.height, CFG.wide.distance);
    camera.up.set(0, 1, 0);
    camera.lookAt(0, CFG.wide.aimY, 0);
  }
  function hookPose(p) {
    const H = CFG.hook;
    camera.position.copy(lerpV(H.from, H.to, p));
    camera.up.set(Math.sin(H.roll * (1 - p)), Math.cos(H.roll * (1 - p)), 0);
    camera.lookAt(V(H.target));
  }

  // ---------- scenes ----------
  window.SCENES = {
    hook(t, sc, T) {
      ball.visible = false; earth.scale.setScalar(1); earth.position.set(0, 0, 0);
      hookPose(K.ease(t / sc.duration));
      frame(T);
      K.text("IF EARTH WERE A", 540, 230, { font: "kicker", color: "label", alpha: K.easeOut(t / 0.5) });
      K.text("basketball…", 540, 300, { font: "title", alpha: K.easeOut((t - 0.2) / 0.5) });
    },

    shrink(t, sc, T) {
      const S = CFG.stack, tb = K.wordAt(sc, "basketball") ?? sc.duration * 0.6;
      const pull = K.ease(K.seg(t, 0, Math.min(2.2, tb)));
      if (pull < 1) {                                   // pull back from the horizon to the whole planet
        const H = CFG.hook, from = V(H.to), to = V([0, CFG.wide.height, CFG.wide.distance]);
        camera.position.copy(from.lerp(to, pull));
        camera.up.set(0, 1, 0);
        camera.lookAt(V(H.target).lerp(V([0, CFG.wide.aimY, 0]), Math.min(1, pull * 1.4)));
      } else wide(t);
      const s = K.ease(K.seg(t, tb - 0.3, tb + 0.5));      // Earth makes room, the ball arrives
      earth.scale.setScalar(K.lerp(1, S.radius, s)); earth.position.set(0, K.lerp(0, S.earthY, s), 0);
      ball.visible = t > tb - 0.1;
      ball.scale.setScalar(S.radius * K.easeBack(K.seg(t, tb, tb + 0.55))); ball.position.set(0, S.ballY, 0);
      frame(T);
      if (ball.visible) {
        const [x, y] = project(V([0, gapY(), 0]));
        K.pill(`≈ ${D.ballMm / 10} cm across`, x, y, { alpha: K.seg(t, tb + 0.4, tb + 0.8) });
      }
    },

    numbers(t, sc, T) {
      const S = CFG.stack;
      wide(t);
      camera.position.x = Math.sin(t * 0.25) * 0.35;
      camera.lookAt(0, CFG.wide.aimY, 0);
      earth.scale.setScalar(S.radius); earth.position.set(0, S.earthY, 0);
      ball.visible = true; ball.scale.setScalar(S.radius); ball.position.set(0, S.ballY, 0);
      frame(T);
      // one label in the gap between the spheres: the planet's size, then the ball's as it is said
      const km = Math.round(D.earthKm * K.easeOut(K.seg(t, 0.1, 1.8))), [x, y] = project(V([0, gapY(), 0]));
      const tc = K.wordAt(sc, "twenty-four") ?? sc.duration * 0.6, b = K.easeOut(K.seg(t, tc, tc + S.swap));
      K.text(`${km.toLocaleString("en-US")} km`, x, y, { font: "title", alpha: K.seg(t, 0, 0.3) * (1 - b) });
      K.text(`${D.ballMm / 10} cm`, x, y, { font: "title", alpha: b });
    },
  };
})();
