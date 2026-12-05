// Renders the transparent overlay of every scene to overlay_XX.mov (PNG frames, alpha kept).
//   node render.js <timeline.json> <outDir> <channel.json> [sceneId:t ...]
// With sceneId:t arguments it writes still PNGs instead, for checking a layout.
const fs = require("fs");
const path = require("path");
const { spawn } = require("child_process");
const puppeteer = require("puppeteer-core");

const CHROME = process.env.CHROME_PATH || "/usr/bin/google-chrome";
const SHARED_SCENES = "doc";   // scenes/doc.js: data-driven graphics every topic can use

function fontFaces(fonts) {
  const dir = path.join(path.dirname(require.resolve(`${fonts.package}/package.json`)), "files");
  const family = fonts.family.toLowerCase();
  return fonts.weights.map(weight => ({
    weight,
    data: fs.readFileSync(path.join(dir, `${family}-latin-${weight}-normal.woff2`)).toString("base64"),
  }));
}

function dataUrl(file) {
  if (!file) return null;
  const ext = path.extname(file).slice(1).toLowerCase();
  const mime = ext === "png" ? "image/png" : "image/jpeg";
  return `data:${mime};base64,${fs.readFileSync(file).toString("base64")}`;
}

async function openPage(timeline, channel) {
  const { width, height } = channel.video;
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: channel.renderer.chrome_args });
  const page = await browser.newPage();
  await page.setViewport({ width, height, deviceScaleFactor: 1 });
  page.on("pageerror", e => console.error("page error:", e.message));
  page.on("console", m => m.type() === "error" && console.error("console:", m.text()));
  await page.goto("file://" + path.join(__dirname, "overlay.html"));
  await page.addScriptTag({ path: path.join(__dirname, "vendor", "three.js") });
  await page.addScriptTag({ path: path.join(__dirname, "core.js") });
  await page.addScriptTag({ path: path.join(__dirname, "space.js") });   // shared 3D kit
  await page.addScriptTag({ path: path.join(__dirname, "scenes", `${SHARED_SCENES}.js`) });
  if (timeline.overlay !== SHARED_SCENES) {
    await page.addScriptTag({ path: path.join(__dirname, "scenes", `${timeline.overlay}.js`) });
  }
  const textures = Object.fromEntries(Object.entries(timeline.textures || {}).map(([k, v]) => [k, dataUrl(v)]));
  await page.evaluate((payload) => window.K.setup(payload),
    { timeline, video: channel.video, style: channel.style, fonts: fontFaces(channel.style.fonts), textures });
  return { browser, page };
}

const frame = (page, index, t) =>
  page.evaluate((i, tt) => window.K.renderFrame(i, tt), index, t)
    .then(() => page.screenshot({ type: "png", omitBackground: true }));

async function renderScene(page, timeline, index, outDir, fps) {
  const scene = timeline.scenes[index];
  const frames = Math.round(scene.duration * fps);
  const final = path.join(outDir, `overlay_${String(index).padStart(2, "0")}.mov`);
  const tmp = final.replace(/\.mov$/, ".tmp.mov");
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps),
    "-c:v", "png", "-i", "-", "-c:v", "copy", tmp], { stdio: ["pipe", "inherit", "inherit"] });
  const done = new Promise((res, rej) => ff.on("close", c => (c === 0 ? res() : rej(new Error(`ffmpeg exited ${c}`)))));
  for (let f = 0; f < frames; f++) {
    const buf = await frame(page, index, f / fps);
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r));
  }
  ff.stdin.end();
  await done;
  fs.renameSync(tmp, final);
  console.log(`overlay ${index} (${scene.id}): ${frames} frames`);
}

async function main() {
  const [timelinePath, outDir, channelPath, ...stills] = process.argv.slice(2);
  const timeline = JSON.parse(fs.readFileSync(timelinePath, "utf8"));
  const channel = JSON.parse(fs.readFileSync(channelPath, "utf8"));
  fs.mkdirSync(outDir, { recursive: true });
  const { browser, page } = await openPage(timeline, channel);
  try {
    if (stills.length) {
      for (const spec of stills) {
        const [id, t] = spec.split(":");
        const index = timeline.scenes.findIndex(s => s.id === id);
        fs.writeFileSync(path.join(outDir, `${id}_${t}.png`), await frame(page, index, Number(t)));
      }
    } else {
      for (let i = 0; i < timeline.scenes.length; i++) await renderScene(page, timeline, i, outDir, channel.video.fps);
    }
  } finally {
    await browser.close();
  }
}

main().catch(e => { console.error(e); process.exit(1); });
