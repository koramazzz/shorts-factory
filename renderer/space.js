// Shared 3D kit for the WebGL overlays: the renderer and camera, a NASA-mapped planet shader with
// its atmosphere, procedural planets painted from a palette, a basketball, glows, stars, a faceless
// mannequin for scale, and projection back to screen pixels for 2D labels. Scene files keep their layout and look in their
// own CFG and pass it in; nothing here is tuned for one video.
"use strict";
(() => {
  const V = a => new THREE.Vector3(...a);

  // renderer, scene and camera on the overlay's WebGL canvas
  function world(K, { fov, exposure, near = 0.001, far = 100 }) {
    const R = new THREE.WebGLRenderer({ canvas: K.glCanvas, antialias: true, preserveDrawingBuffer: true });
    R.setPixelRatio(1); R.setSize(K.W, K.H, false);
    R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = exposure;
    R.outputColorSpace = THREE.SRGBColorSpace;
    const scene = new THREE.Scene(); scene.background = new THREE.Color(0x000000);
    const camera = new THREE.PerspectiveCamera(fov, K.W / K.H, near, far);
    return { R, scene, camera };
  }

  // keep depth precision on shots whose subjects range from millimeters to hundreds of meters
  function clip(camera, near, far) {
    camera.near = near; camera.far = far; camera.updateProjectionMatrix();
  }

  function texture(K, R, name, color = true) {
    const img = K.image(name);
    if (!img) return null;
    const tex = new THREE.Texture(img);
    tex.colorSpace = color ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    tex.anisotropy = R.capabilities.getMaxAnisotropy();
    tex.wrapS = THREE.RepeatWrapping;
    tex.needsUpdate = true;
    return tex;
  }

  // Earth from NASA maps: day surface, city lights on the night side, drifting clouds, sun glint on
  // water and a blue rim. `dry` (0..1) swaps the oceans for bare seabed and clears the clouds.
  function earthMaterial(K, R, look, sunDir, maps = { day: "earth", night: "earth_night", clouds: "earth_clouds" }) {
    const blank = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
    blank.needsUpdate = true;
    return new THREE.ShaderMaterial({
      uniforms: {
        dayMap: { value: texture(K, R, maps.day) || blank },
        nightMap: { value: texture(K, R, maps.night) || blank },
        cloudMap: { value: texture(K, R, maps.clouds, false) || blank },
        sunDir: { value: sunDir },
        cloudShift: { value: 0 },
        nightGain: { value: look.nightGain },
        oceanShine: { value: look.oceanShine },
        rim: { value: look.rim },
        haze: { value: V(look.haze) },
        cloudOpacity: { value: look.cloudOpacity },
        dry: { value: 0 },
        seabed: { value: V(look.seabed || [0, 0, 0]) },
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
        uniform vec3 sunDir, haze, seabed; uniform float cloudShift, nightGain, oceanShine, rim, cloudOpacity, dry;
        varying vec3 vNormal; varying vec3 vPos; varying vec2 vUv;
        vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
        void main() {
          vec3 n = normalize(vNormal), v = normalize(cameraPosition - vPos);
          float ndl = dot(n, sunDir), lit = max(ndl, 0.0);
          float day = smoothstep(-0.12, 0.22, ndl);
          vec3 tex = texture2D(dayMap, vUv).rgb, albedo = lin(tex);
          float water = smoothstep(0.02, 0.08, albedo.b - max(albedo.r, albedo.g));
          float sea = smoothstep(0.008, 0.025, tex.b - max(tex.r, tex.g));     // dark navy oceans included
          albedo = mix(albedo, seabed, sea * dry);
          float cloud = texture2D(cloudMap, vUv + vec2(cloudShift, 0.0)).r * cloudOpacity * (1.0 - dry);
          vec3 col = albedo * (0.015 + 1.15 * lit) + haze * lit * (1.0 - dry);
          vec3 h = normalize(sunDir + v);
          col += vec3(1.0, 0.92, 0.8) * pow(max(dot(n, h), 0.0), 70.0) * water * (1.0 - dry) * oceanShine * lit * (1.0 - cloud);
          col = mix(col, vec3(0.92, 0.94, 1.0) * (0.01 + 1.05 * lit), cloud);
          col += lin(texture2D(nightMap, vUv).rgb) * vec3(1.0, 0.78, 0.5) * nightGain * (1.0 - day) * (1.0 - cloud * 0.8);
          float f = pow(1.0 - max(dot(n, v), 0.0), 2.5);
          col += vec3(0.25, 0.5, 1.0) * f * rim * (0.08 + smoothstep(-0.3, 0.6, ndl)) * (1.0 - 0.7 * dry);
          gl_FragColor = vec4(col, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }

  // glow from how close each view ray passes to the planet: brightest just above the surface,
  // fading to nothing at the top of the shell, so the air has no hard upper edge
  function atmosphereMaterial(sunDir, ratio) {
    return new THREE.ShaderMaterial({
      uniforms: { sunDir: { value: sunDir }, center: { value: new THREE.Vector3() }, inner: { value: 1 },
                  outer: { value: ratio }, strength: { value: 1 } },
      side: THREE.BackSide, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,
      vertexShader: `
        varying vec3 vPos;
        void main() {
          vec4 wp = modelMatrix * vec4(position, 1.0); vPos = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }`,
      fragmentShader: `
        uniform vec3 sunDir, center; uniform float inner, outer, strength; varying vec3 vPos;
        void main() {
          vec3 rd = normalize(vPos - cameraPosition), oc = center - cameraPosition;
          vec3 closest = cameraPosition + rd * dot(oc, rd) - center;
          float d = length(closest);
          float h = clamp((d - inner) / (outer - inner), 0.0, 1.0);
          float density = pow(1.0 - h, 2.2);
          float ndl = dot(normalize(closest), sunDir);
          float lit = smoothstep(-0.3, 0.4, ndl);
          float dusk = smoothstep(-0.25, 0.05, ndl) * (1.0 - smoothstep(0.05, 0.4, ndl));
          vec3 col = mix(vec3(0.32, 0.58, 1.0), vec3(1.0, 0.5, 0.22), dusk * 0.75) * density * (0.04 + 1.5 * lit) * strength;
          gl_FragColor = vec4(col, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }

  // a planet with its air: the shell follows the body's position and size every frame
  function planetWithAir(material, airMaterial, ratio, segments) {
    const body = new THREE.Mesh(new THREE.SphereGeometry(1, segments, segments), material);
    const air = new THREE.Mesh(new THREE.SphereGeometry(ratio, segments, segments), airMaterial);
    const sync = () => {
      air.visible = body.visible;
      air.position.copy(body.position); air.scale.copy(body.scale);
      const u = air.material.uniforms;
      u.center.value.copy(body.position); u.inner.value = body.scale.x; u.outer.value = body.scale.x * ratio;
    };
    return { body, air, sync };
  }

  // equirectangular colour map painted from a palette: latitude bands (gas giants) plus fractal
  // noise (rocky worlds); spec = { size: [w, h], seed, palette: [[r,g,b]...], bands, bandWarp,
  // noise: { scale, octaves, weight } }
  function paintedPlanet(K, spec) {
    const [w, h] = spec.size, cv = document.createElement("canvas");
    cv.width = w; cv.height = h;
    const ctx = cv.getContext("2d"), img = ctx.createImageData(w, h), P = spec.palette, N = spec.noise;
    const fbm = (x, y, z) => {
      let s = 0, a = 0.5, f = N.scale;
      for (let o = 0; o < N.octaves; o++, a *= 0.5, f *= 2) s += a * K.vnoise(x * f + spec.seed, y * f, z * f);
      return s;
    };
    for (let j = 0; j < h; j++) {
      const lat = (0.5 - (j + 0.5) / h) * Math.PI, cl = Math.cos(lat), y = Math.sin(lat);
      for (let i = 0; i < w; i++) {
        const lon = ((i + 0.5) / w) * 2 * Math.PI, x = cl * Math.cos(lon), z = cl * Math.sin(lon);
        const n = fbm(x, y, z);
        const band = spec.bands ? 0.5 + 0.5 * Math.sin(lat * spec.bands + spec.bandWarp * (n - 0.5) * 6) : 0.5;
        const v = THREE.MathUtils.clamp(band * (1 - N.weight) + n * N.weight, 0, 0.9999) * (P.length - 1);
        const k = Math.floor(v), f = v - k, o = (j * w + i) * 4;
        for (let c = 0; c < 3; c++) img.data[o + c] = P[k][c] + (P[k + 1][c] - P[k][c]) * f;
        img.data[o + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
    const map = new THREE.CanvasTexture(cv); map.colorSpace = THREE.SRGBColorSpace;
    return new THREE.MeshStandardMaterial({ map, roughness: spec.roughness ?? 0.95 });
  }

  // a basketball's colour and pebbled bump, painted once onto equirectangular canvases
  function basketball(K, B) {
    const [w, h] = B.size;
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
    return new THREE.Mesh(new THREE.SphereGeometry(1, 128, 128),
      new THREE.MeshStandardMaterial({ map, bumpMap: new THREE.CanvasTexture(bump), bumpScale: B.bump, roughness: B.roughness }));
  }

  // a soft additive halo (a star seen from far away, or the glow around one)
  function glow(color, falloff = 2.0) {
    const s = 256, cv = document.createElement("canvas"); cv.width = cv.height = s;
    const c = cv.getContext("2d"), g = c.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2);
    const [r, gr, b] = color;
    for (let i = 0; i <= 10; i++) g.addColorStop(i / 10, `rgba(${r},${gr},${b},${Math.pow(1 - i / 10, falloff)})`);
    c.fillStyle = g; c.fillRect(0, 0, s, s);
    return new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(cv), blending: THREE.AdditiveBlending,
      depthWrite: false, transparent: true }));
  }

  function starField(K, S) {
    const r = K.rng(S.seed), pos = new Float32Array(S.count * 3);
    for (let i = 0; i < S.count; i++) {
      const u = r() * 2 - 1, a = r() * Math.PI * 2, s = Math.sqrt(1 - u * u);
      pos.set([S.radius * s * Math.cos(a), S.radius * u, S.radius * s * Math.sin(a)], i * 3);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    return new THREE.Points(g, new THREE.PointsMaterial({ size: S.size, color: new THREE.Color(S.brightness, S.brightness, S.brightness), sizeAttenuation: true }));
  }

  function project(K, camera, v) {
    const p = v.clone().project(camera);
    return [(p.x * 0.5 + 0.5) * K.W, (-p.y * 0.5 + 0.5) * K.H];
  }

  // the radius in pixels a sphere of radius r at p appears with
  function screenRadius(K, camera, p, r) {
    const d = camera.position.distanceTo(p);
    return (r / (d * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2))) * (K.H / 2);
  }

  // colour recipes for painted planets (paintedPlanet), shared by every video that shows them
  const palettes = {
    Mercury: { palette: [[80, 78, 75], [132, 128, 122], [176, 171, 164]], noise: { scale: 3, octaves: 5, weight: 1 } },
    Venus: { palette: [[196, 160, 108], [224, 196, 146], [240, 222, 182]], bands: 6, bandWarp: 0.6, noise: { scale: 2, octaves: 4, weight: 0.5 } },
    Mars: { palette: [[110, 52, 30], [176, 92, 52], [206, 142, 96]], noise: { scale: 2.5, octaves: 5, weight: 1 } },
    Jupiter: { palette: [[140, 100, 72], [202, 170, 134], [236, 222, 202], [176, 128, 92]], bands: 22, bandWarp: 0.35, noise: { scale: 3, octaves: 4, weight: 0.25 } },
    Saturn: { palette: [[182, 150, 102], [218, 192, 142], [236, 216, 172]], bands: 18, bandWarp: 0.2, noise: { scale: 3, octaves: 3, weight: 0.15 } },
    Uranus: { palette: [[140, 194, 206], [168, 214, 222]], bands: 4, bandWarp: 0.1, noise: { scale: 2, octaves: 2, weight: 0.1 } },
    Neptune: { palette: [[44, 74, 164], [66, 104, 196], [100, 140, 222]], bands: 8, bandWarp: 0.3, noise: { scale: 2, octaves: 3, weight: 0.3 } },
    Moon: { palette: [[70, 70, 70], [128, 126, 122], [170, 168, 164]], noise: { scale: 3, octaves: 5, weight: 1 } },
  };

  const at = (K, sc, phrase, fallback) => K.wordAt(sc, phrase) ?? fallback;

  // a point on the unit globe for a latitude and longitude (degrees), matching the equirectangular
  // Earth maps on a SphereGeometry
  function surface(lat, lon) {
    const la = THREE.MathUtils.degToRad(lat), phi = THREE.MathUtils.degToRad(lon + 180);
    return V([-Math.cos(phi) * Math.cos(la), Math.sin(la), Math.sin(phi) * Math.cos(la)]);
  }

  // camera poses { eye, target, up, fov }: a blend slides the aim point and changes the distance and
  // the field of view on a log scale, so a deep zoom reads as one even move
  function blendPose(a, b, p) {
    if (p <= 0) return a;
    if (p >= 1) return b;
    const lerpLog = (x, y) => Math.exp(Math.log(x) + (Math.log(y) - Math.log(x)) * p);
    const target = a.target.clone().lerp(b.target, p);
    const da = a.eye.clone().sub(a.target), db = b.eye.clone().sub(b.target);
    const dir = da.clone().normalize().lerp(db.clone().normalize(), p).normalize();
    return { eye: target.clone().add(dir.multiplyScalar(lerpLog(da.length(), db.length()))), target,
             up: a.up.clone().lerp(b.up, p).normalize(), fov: lerpLog(a.fov, b.fov) };
  }

  function aimCamera(camera, pose) {
    camera.position.copy(pose.eye); camera.up.copy(pose.up); camera.fov = pose.fov;
    camera.lookAt(pose.target); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  }

  // a faceless mannequin 1 unit tall, standing on the origin and facing +z. B gives the parts:
  // { head: { r, y }, torso: { r, len, y }, arm and leg: { r, len, x, at } } with limbs hanging
  // from pivots at height `at`, `x` off centre. pose(arm, leg) spreads the limbs sideways (radians);
  // inflate(pad) thickens every part by pad units, so a copy in another material can coat the first.
  function mannequin(material, B) {
    const root = new THREE.Group(), parts = [];
    const part = (parent, r, len, x, y) => {
      const m = new THREE.Mesh(len ? new THREE.CapsuleGeometry(r, len, 8, 24) : new THREE.SphereGeometry(r, 32, 24), material);
      m.position.set(x, y, 0); m.userData.size = [r, len];
      parent.add(m); parts.push(m);
    };
    const limbs = L => [-1, 1].map(side => {
      const pivot = new THREE.Group(); pivot.position.set(side * L.x, L.at, 0); pivot.userData.side = side;
      root.add(pivot); part(pivot, L.r, L.len, 0, -(L.len / 2 + L.r));
      return pivot;
    });
    part(root, B.head.r, 0, 0, B.head.y);
    part(root, B.torso.r, B.torso.len, 0, B.torso.y);
    const arms = limbs(B.arm), legs = limbs(B.leg);
    return {
      root, parts,
      pose(arm, leg) {
        for (const p of arms) p.rotation.z = p.userData.side * arm;
        for (const p of legs) p.rotation.z = p.userData.side * leg;
      },
      inflate(pad) {
        for (const m of parts) {
          const [r, len] = m.userData.size, k = (r + pad) / r;
          m.scale.set(k, len ? (len + 2 * r + 2 * pad) / (len + 2 * r) : k, k);
        }
      },
    };
  }

  window.SPACE = { V, world, clip, texture, earthMaterial, atmosphereMaterial, planetWithAir, paintedPlanet,
                   basketball, glow, starField, project, screenRadius, at, palettes, surface, blendPose, aimCamera,
                   mannequin };
})();
