// 3D overlay for "all the water on Earth in one ball": a NASA-mapped globe whose oceans drain to
// bare seabed, then three blue spheres rise from North America at true scale (all water, liquid
// fresh water, lakes and rivers), with the Moon beside them for size. Diameters and places come
// from topic.json data; camera moves and look live in CFG.
"use strict";
(() => {
  const CFG = {
    fov: 35, exposure: 1.0,
    sun: [-0.35, 0.45, 0.85],
    earth: { segments: 160, atmosphere: 1.022, phase: 0.0, spin: 0.08 },
    look: { nightGain: 0.5, oceanShine: 0.6, rim: 0.85, cloudOpacity: 0.85, haze: [0.025, 0.06, 0.15], seabed: [0.06, 0.055, 0.05] },
    stars: { count: 1400, seed: 21, radius: 40, size: 0.05, brightness: 0.5 },
    water: { deep: [0.02, 0.16, 0.45], shallow: [0.25, 0.62, 1.0], shine: 90, rise: 0.8 },
    moon: { gap: 0.06, size: [512, 256] },
    // camera: distance from the globe's centre and where it aims, per shot
    wide: { distance: 6.4, aimY: -0.22 },
    near: { distance: 2.0, lift: 0.18 },          // over North America, the water balls in frame
    compare: { distance: 4.6, lift: 0.1 },        // pulled back far enough to fit the Moon below the ball
    macro: { distance: 1.25, lift: 0.0 },         // close on the lakes-and-rivers drop
    pair: { distance: 2.3, lift: 0.12 },          // both the all-water and the fresh-water balls
    settle: [0.2, 2.0],                           // seconds over which a shot glides to its next pose
    labelGap: 46,
  };
  let K, D, R, scene, camera, earth, earthMat, syncAir, stars, balls, moon;
  const { V } = SPACE;
  const sunDir = V(CFG.sun).normalize();
  const ratio = km => km / D.earthKm;              // a diameter as a fraction of Earth's (= radius in Earth radii)

  // a point on the unit globe for a latitude and longitude, matching the equirectangular map
  function surface(lat, lon) {
    const la = THREE.MathUtils.degToRad(lat), phi = THREE.MathUtils.degToRad(lon + 180);
    return V([-Math.cos(phi) * Math.cos(la), Math.sin(la), Math.sin(phi) * Math.cos(la)]);
  }

  // deep blue body, lighter toward the rim, with a soft sun glint
  function waterMaterial() {
    const W = CFG.water;
    return new THREE.ShaderMaterial({
      uniforms: { sunDir: { value: sunDir }, deep: { value: V(W.deep) }, shallow: { value: V(W.shallow) }, shine: { value: W.shine } },
      vertexShader: `
        varying vec3 vN; varying vec3 vP;
        void main() {
          vN = normalize(mat3(modelMatrix) * normal); vec4 wp = modelMatrix * vec4(position, 1.0); vP = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }`,
      fragmentShader: `
        uniform vec3 sunDir, deep, shallow; uniform float shine; varying vec3 vN; varying vec3 vP;
        void main() {
          vec3 n = normalize(vN), v = normalize(cameraPosition - vP);
          float lit = max(dot(n, sunDir), 0.0), f = pow(1.0 - max(dot(n, v), 0.0), 2.0);
          vec3 col = mix(deep, shallow, f) * (0.25 + 0.9 * lit);
          col += vec3(1.0) * pow(max(dot(n, normalize(sunDir + v)), 0.0), shine) * 0.8;
          gl_FragColor = vec4(col, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }

  window.SCENE_SETUP = (k, { data }) => {
    K = k; D = data;
    ({ R, scene, camera } = SPACE.world(K, { fov: CFG.fov, exposure: CFG.exposure, near: 0.001, far: 100 }));
    earthMat = SPACE.earthMaterial(K, R, CFG.look, sunDir);
    const p = SPACE.planetWithAir(earthMat, SPACE.atmosphereMaterial(sunDir, CFG.earth.atmosphere), CFG.earth.atmosphere, CFG.earth.segments);
    earth = p.body; syncAir = p.sync;
    const mat = waterMaterial();
    balls = Object.fromEntries(D.spheres.map(s => {
      const r = ratio(s.km), m = new THREE.Mesh(new THREE.SphereGeometry(1, 96, 96), mat);
      const n = surface(s.lat, s.lon);
      earth.add(m);
      return [s.id, { ...s, r, n, mesh: m }];
    }));
    moon = new THREE.Mesh(new THREE.SphereGeometry(1, 96, 96),
      SPACE.paintedPlanet(K, { seed: 3, size: CFG.moon.size, ...SPACE.palettes.Moon }));
    stars = SPACE.starField(K, CFG.stars);
    const light = new THREE.DirectionalLight(0xfff4e6, 3.0); light.position.copy(sunDir);
    scene.add(earth, p.air, moon, stars, light, new THREE.AmbientLight(0x404a5a, 0.25));
  };

  // ---------- helpers ----------
  const at = (sc, phrase, fallback) => SPACE.at(K, sc, phrase, fallback);
  const project = v => SPACE.project(K, camera, v);
  const fmt = n => Math.round(n).toLocaleString("en-US");

  function reset(T) {
    earthMat.uniforms.dry.value = 0;
    for (const b of Object.values(balls)) b.mesh.visible = false;
    moon.visible = false;
    earth.rotation.set(0, CFG.earth.phase, 0);
  }
  // a ball rises out of the ground at its place: p 0..1
  function rise(id, p) {
    const b = balls[id], s = Math.max(0.0001, K.easeBack(p)) * b.r;
    b.mesh.visible = p > 0;
    b.mesh.scale.setScalar(s);
    b.mesh.position.copy(b.n).multiplyScalar(1 + s);
  }
  function worldOf(id) { earth.updateMatrixWorld(); return balls[id].mesh.getWorldPosition(new THREE.Vector3()); }
  // camera on the line from the globe's centre through a place, at a distance, nudged up
  function over(id, pose) { aim(balls[id].n, pose); }
  function between(a, b, pose) { aim(balls[a].n.clone().add(balls[b].n).normalize(), pose); }
  function aim(normal, { distance, lift }) {
    const n = normal.clone().applyQuaternion(earth.quaternion);
    camera.position.copy(n).multiplyScalar(distance).add(V([0, lift, 0]));
    camera.up.set(0, 1, 0);
    camera.lookAt(n);
  }
  function wide() {
    camera.position.set(0, 0, CFG.wide.distance); camera.up.set(0, 1, 0); camera.lookAt(0, CFG.wide.aimY, 0);
  }
  function blend(a, b, p) {                         // camera between two poses already applied by callbacks
    a(); const pa = camera.position.clone(), qa = camera.quaternion.clone();
    b(); camera.position.lerpVectors(pa, camera.position.clone(), p); camera.quaternion.slerpQuaternions(qa, camera.quaternion.clone(), p);
  }
  function label(id, title, value, alpha) {
    const b = balls[id], w = worldOf(id), [x, y] = project(w);
    const r = SPACE.screenRadius(K, camera, w, b.mesh.scale.x);
    K.text(title, x, y - r - CFG.labelGap - 44, { font: "label", alpha });
    K.text(value, x, y - r - CFG.labelGap, { font: "title", alpha });
  }
  function frame(T) {
    syncAir();
    earthMat.uniforms.cloudShift.value = T * 0.004;
    R.render(scene, camera);
  }

  // ---------- scenes ----------
  window.SCENES = {
    // You would die without it, but all of it fits in one small ball. How big is all the water on Earth?
    hook(t, sc, T) {
      reset(T); wide();
      earth.rotation.y = CFG.earth.phase - CFG.earth.spin * (sc.duration - t);    // turns to face America by the cut
      const th = at(sc, "How big", sc.duration * 0.7);
      camera.position.z = CFG.wide.distance - 0.4 * K.ease(K.seg(t, th, sc.duration));
      frame(T);
    },

    // Take every drop: the oceans, the ice, the groundwater, even the water inside you.
    drain(t, sc, T) {
      reset(T); wide();
      earthMat.uniforms.dry.value = K.ease(K.seg(t, 0.6, sc.duration - 0.4));
      frame(T);
      const words = [["oceans,", "oceans"], ["ice,", "ice"], ["groundwater,", "groundwater"], ["inside", "inside you"]];
      words.forEach(([w, text], i) => {
        const tw = at(sc, w, 1 + i);
        K.pill(text, K.W / 2, K.H * (0.05 + 0.04 * i), { alpha: K.seg(t, tw - 0.1, tw + 0.2) });
      });
    },

    // Roll it into one ball and it is only 1,385 kilometers across.
    size(t, sc, T) {
      reset(T); earthMat.uniforms.dry.value = 1;
      const tr = at(sc, "Roll", 0.1), tn = at(sc, "1,385", sc.duration * 0.6);
      rise("all", K.seg(t, tr, tr + CFG.water.rise));
      blend(wide, () => over("all", CFG.near), K.ease(K.seg(t, 0, tn)));
      frame(T);
      label("all", "All of Earth's water", `${fmt(D.spheres[0].km * K.easeOut(K.seg(t, tn - 0.3, tn + 0.6)))} km`, K.seg(t, tn - 0.3, tn));
    },

    // That is smaller than the Moon, which is 3,475 kilometers wide.
    moon(t, sc, T) {
      reset(T); earthMat.uniforms.dry.value = 1; rise("all", 1);
      blend(() => over("all", CFG.near), () => over("all", CFG.compare), K.ease(K.seg(t, 0, 1.2)));
      const tm = at(sc, "Moon,", sc.duration * 0.4), r = ratio(D.moonKm), grown = r * Math.max(0.0001, K.easeBack(K.seg(t, tm - 0.3, tm + 0.4)));
      moon.visible = t > tm - 0.3;
      moon.scale.setScalar(grown);
      const down = V([0, -1, 0]).applyQuaternion(camera.quaternion);     // screen-down, so the Moon hangs below the ball
      moon.position.copy(worldOf("all")).addScaledVector(down, balls.all.r + CFG.moon.gap + r);
      frame(T);
      label("all", "All water", `${fmt(D.spheres[0].km)} km`, 1);
      const [x, y] = project(moon.position), rr = SPACE.screenRadius(K, camera, moon.position, moon.scale.x);
      const tn = at(sc, "3,475", sc.duration * 0.7);
      K.text("Moon", x, y + rr + 50, { font: "label", alpha: K.seg(t, tm, tm + 0.3) });
      K.text(`${fmt(D.moonKm)} km`, x, y + rr + 100, { font: "title", alpha: K.seg(t, tn - 0.2, tn + 0.1) });
    },

    // All the liquid fresh water makes a ball just 273 kilometers wide.
    fresh(t, sc, T) {
      reset(T); earthMat.uniforms.dry.value = 1; rise("all", 1);
      blend(() => over("all", CFG.compare), () => between("all", "fresh", CFG.pair), K.ease(K.seg(t, ...CFG.settle)));
      const tf = at(sc, "fresh", 0.5), tn = at(sc, "273", sc.duration * 0.6);
      rise("fresh", K.seg(t, tf, tf + CFG.water.rise));
      frame(T);
      label("fresh", "Liquid fresh water", `${fmt(D.spheres[1].km)} km`, K.seg(t, tn - 0.3, tn));
    },

    // And every lake and river on the planet? 56 kilometers.
    lakes(t, sc, T) {
      reset(T); earthMat.uniforms.dry.value = 1; rise("all", 1); rise("fresh", 1);
      const tl = at(sc, "lake", 0.5), tn = at(sc, "56", sc.duration * 0.7);
      rise("lakes", K.seg(t, tl, tl + CFG.water.rise));
      blend(() => between("all", "fresh", CFG.pair), () => over("lakes", CFG.macro), K.ease(K.seg(t, ...CFG.settle)));
      frame(T);
      label("lakes", "Lakes and rivers", `${Math.round(D.spheres[2].km)} km`, K.seg(t, tn - 0.3, tn));
    },

    // Most of the water we use every day comes from that tiny drop.
    payoff(t, sc, T) {
      reset(T); earthMat.uniforms.dry.value = 1; rise("all", 1); rise("fresh", 1); rise("lakes", 1);
      blend(() => over("lakes", CFG.macro), () => between("all", "fresh", CFG.pair), K.ease(K.seg(t, sc.duration * 0.55, sc.duration)));
      frame(T);
      const w = worldOf("lakes"), [x, y] = project(w), c = K.ctx;
      c.save(); c.globalAlpha = 1 - K.seg(t, sc.duration * 0.6, sc.duration); c.strokeStyle = K.color("highlight"); c.lineWidth = 4;
      c.beginPath(); c.arc(x, y, 30 + 6 * Math.sin(t * 6), 0, Math.PI * 2); c.stroke(); c.restore();
    },

    // Follow for more.
    close(t, sc, T) {
      reset(T); earthMat.uniforms.dry.value = 1 - K.seg(t, 0, sc.duration); rise("all", 1); rise("fresh", 1); rise("lakes", 1);
      blend(() => between("all", "fresh", CFG.pair), wide, K.ease(K.seg(t, 0, sc.duration)));
      frame(T);
      K.pill("Follow for more", K.W / 2, K.H * 0.1, { alpha: K.seg(t, 0, 0.3), font: "label" });
    },
  };
})();
