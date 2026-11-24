/**
 * record-showcase.mjs - records one continuous take of the real app.
 *
 * The video is the app being used, not a mock-up: Chromium drives the live
 * Flask page against the live llama-server, and every frame comes from the
 * browser's own compositor via a CDP screencast.
 *
 *   - the drawn cursor (showcase-overlay.js) follows the pointer along an
 *     eased path, so movement reads as a hand rather than a teleport
 *   - the page photo is chosen, read, and its page identity shown
 *   - every click and the reading transition is timestamped into events.json,
 *     which the audio step turns into a synced sound bed
 *
 * Usage:
 *   OUT_DIR=<dir> APP_URL=http://127.0.0.1:18090 node record-showcase.mjs
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "..", "..");

const APP_URL = process.env.APP_URL ?? "http://127.0.0.1:18090";
const OUT_DIR = process.env.OUT_DIR ?? path.join(here, "showcase-out");
const IMAGE =
  process.env.DEMO_IMAGE ?? path.join(root, "webui", "fixtures", "D_CHEM_86e0e8cb.png");
// The app centres its layout in a 1240 px shell, so a 1920 frame would leave
// wide empty margins. The overlay scales the shell instead: it lays out for the
// same window and renders at full 1080p.
const CSS_WIDTH = 1920;
const CSS_HEIGHT = 1080;
const WIDTH = 1920;
const HEIGHT = 1080;
const APP_ZOOM = 1.4;
const CAPTURE_HZ = 30; // the capture clock; it matches the output rate
const OUT_FPS = 30;

fs.mkdirSync(OUT_DIR, { recursive: true });

// ---------------------------------------------------------------- helpers
const delay = (ms) => new Promise((r) => setTimeout(r, ms));
const events = [];
let t0 = Date.now() / 1000;
function logEvent(kind, extra = {}) {
  events.push({ t: Date.now() / 1000 - t0, kind, ...extra });
}

// ---------------------------------------------------------------- browser
const browser = await chromium.launch({
  headless: false,
  channel: "chromium",
  args: [
    "--window-size=1920,1080",
    "--window-position=0,0",
    "--disable-gpu-vsync",
    "--disable-frame-rate-limit",
    "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding",
    "--disable-backgrounding-occluded-windows",
    "--force-device-scale-factor=1",
    "--autoplay-policy=no-user-gesture-required",
  ],
});
const context = await browser.newContext({
  viewport: { width: CSS_WIDTH, height: CSS_HEIGHT },
  deviceScaleFactor: 1,
  locale: "en-US",
});
await context.addInitScript({ path: path.join(here, "showcase-overlay.js") });
const page = await context.newPage();

// ---------------------------------------------------------------- screencast
const frames = [];
let captureStarted = false;
const client = await context.newCDPSession(page);
client.on("Page.screencastFrame", async (frame) => {
  frames.push({ ts: frame.metadata.timestamp, buf: Buffer.from(frame.data, "base64") });
  client.send("Page.screencastFrameAck", { sessionId: frame.sessionId }).catch(() => {});
});

await page.goto(APP_URL, { waitUntil: "domcontentloaded" });
await page.waitForSelector("#dropZone", { timeout: 30000 });
// the engine line has to be ready before anything is recorded, or the take
// opens on an offline banner
await page.waitForSelector("#enginePill.is-up", { timeout: 40000 });
// the overlay has to be alive before anything is recorded, or the take is a
// silent, static screen
await page.waitForFunction(() => window.__showcase && window.__showcase.ready === true, {
  timeout: 10000,
});
// lay the app out for a narrower window and render it at full resolution
await page.evaluate((zoom) => window.__showcase.setZoom(zoom), APP_ZOOM);
await page.waitForTimeout(1200); // let the first paint settle before we start recording

// The frames go to disk as they are captured and are encoded afterwards.
// Encoding inside the capture loop puts the encoder on the critical path, and
// at 1080p it cannot keep up with the browser - the picture then drifts
// further and further behind the sound. Wipe the directory before the clock
// starts: deleting thousands of files on the first tick would put the pacer
// behind from the very first frame.
const framesDir = path.join(OUT_DIR, "frames");
fs.rmSync(framesDir, { recursive: true, force: true });
fs.mkdirSync(framesDir, { recursive: true });

await client.send("Page.startScreencast", {
  format: "jpeg",
  quality: 82,
  maxWidth: WIDTH,
  maxHeight: HEIGHT,
  everyNthFrame: 1,
});
captureStarted = true;
// the clock the sound track is measured against starts with the video, not
// with the browser launch
t0 = Date.now() / 1000;

// ---------------------------------------------------------------- pacer
// One JPEG per 1/30 s of wall-clock time, because the encode is a flat 30 fps.
// If the loop oversleeps, the same frame is written again for each missed
// slot, so the picture stays locked to real time instead of running ahead of
// the sound. Never a busy-spin: every pass still awaits at least 1 ms.
const MAX_CATCHUP = 12;
let capturing = true;
let framesWritten = 0;
const pacer = (async () => {
  const tick = 1 / CAPTURE_HZ;
  let next = Date.now() / 1000;
  let last = null;
  let reported = false;
  while (capturing) {
    const now = Date.now() / 1000;
    while (frames.length && frames[0].ts <= now) last = frames.shift();
    // if the browser cannot deliver fast enough, drop the backlog instead of
    // letting the picture drift later and later behind the sound
    if (frames.length > 10) frames.splice(0, frames.length - 10);
    if (last) {
      const due = Math.floor((now - t0) * CAPTURE_HZ) + 1;
      let missing = due - framesWritten;
      if (missing > MAX_CATCHUP) missing = MAX_CATCHUP;
      for (let k = 0; k < missing; k += 1) {
        framesWritten += 1;
        const name = `f${String(framesWritten).padStart(6, "0")}.jpg`;
        fs.writeFileSync(path.join(framesDir, name), last.buf);
      }
    }
    const behind = now - t0 - framesWritten / CAPTURE_HZ;
    if (!reported && behind > 2.5) {
      console.log(`  !! capture is ${behind.toFixed(1)}s behind real time`);
      reported = true;
    }
    next += tick;
    const waitMs = (next - Date.now() / 1000) * 1000;
    // never busy-spin: if the loop is behind, drop the deficit and yield
    if (waitMs < 1) next = Date.now() / 1000 + tick;
    await delay(Math.max(1, waitMs));
  }
})();

// ---------------------------------------------------------------- driving
const timeline = [];
let fatal = null;
async function step(name, fn, { timeout = 20000, critical = false } = {}) {
  if (fatal) return; // a critical step already broke the take
  const started = Date.now() / 1000 - t0;
  try {
    await Promise.race([
      fn(),
      new Promise((_, reject) =>
        setTimeout(() => reject(new Error(`step timed out after ${timeout}ms`)), timeout),
      ),
    ]);
    timeline.push({ name, started, ended: Date.now() / 1000 - t0 });
    console.log(`  ${started.toFixed(1).padStart(5)}s  ${name}`);
  } catch (error) {
    timeline.push({ name, started, ended: Date.now() / 1000 - t0, error: String(error) });
    console.log(`  ${started.toFixed(1).padStart(5)}s  ${name}  FAILED: ${error}`);
    if (critical) fatal = `${name}: ${error}`;
  }
}

async function glide(x, y, ms = 650) {
  // The drawn cursor eases to the target on its own (the overlay animates it),
  // so the driver only has to move the real pointer to keep hover states in
  // step. One evaluate plus a handful of moves keeps a glide at its intended
  // length instead of three times it.
  const from = await page.evaluate(() => ({
    x: window.__showcase.__x ?? 960,
    y: window.__showcase.__y ?? 540,
  }));
  const steps = Math.max(8, Math.round(ms / 45));
  const started = Date.now();
  for (let i = 1; i <= steps; i += 1) {
    const t = i / steps;
    const eased = 1 - Math.pow(1 - t, 3);
    const arc = Math.sin(Math.PI * t) * 12 * (1 - t);
    const nx = from.x + (x - from.x) * eased - arc * 0.3;
    const ny = from.y + (y - from.y) * eased - arc;
    await page.mouse.move(nx, ny);
    const spent = Date.now() - started;
    const waitMs = (ms * t) - spent;
    if (waitMs > 0) await delay(waitMs);
  }
  await page.evaluate(([px, py]) => window.__showcase.setCursorTarget(px, py), [x, y]);
}

async function clickAt(x, y, ms = 650) {
  await glide(x, y, ms);
  await page.mouse.down();
  await delay(70);
  await page.mouse.up();
  logEvent("click");
  await delay(90);
}

async function boxOf(locator) {
  const box = await locator.boundingBox();
  if (!box) throw new Error("element has no box");
  return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
}

async function clickElement(locator, ms = 650) {
  await locator.scrollIntoViewIfNeeded().catch(() => {});
  const { x, y } = await boxOf(locator);
  await clickAt(x, y, ms);
}

async function glideTo(locator, ms = 700) {
  const { x, y } = await boxOf(locator);
  await glide(x, y, ms);
}

async function dwell(ms) {
  await delay(ms);
}

async function scrollTo(y, ms = 900) {
  await page.evaluate(([target, duration]) => window.__showcase.scrollTo(target, duration), [y, ms]);
}

async function scrollToElement(locator, margin = 90, ms = 900) {
  const y = await locator.evaluate(
    (el, m) => Math.max(0, el.getBoundingClientRect().top + window.scrollY - m),
    margin,
  );
  await scrollTo(y, ms);
}

// ---------------------------------------------------------------- the take
console.log("== recording the showcase take ==");

await step("the cursor arrives", async () => {
  await page.evaluate(() => window.__showcase.setCursor(1500, 780));
  await glideTo(page.locator("#dropZone"), 1100);
});

await step("choose the page image", async () => {
  const [chooser] = await Promise.all([
    page.waitForEvent("filechooser"),
    clickElement(page.locator("#dropZone"), 600),
  ]);
  await chooser.setFiles(IMAGE);
  await page.waitForFunction(
    (name) => document.querySelector("#fileName").textContent === name,
    path.basename(IMAGE),
    { timeout: 10000 },
  );
  await page.waitForSelector("#runBtn:not([disabled])", { timeout: 10000 });
  await page.waitForTimeout(900);
  await glideTo(page.locator("#runBtn"), 600);
});

await step("run the page", async () => {
  await clickElement(page.locator("#runBtn"), 650);
  await page.waitForSelector("#result:not([hidden])", { timeout: 120000 });
  logEvent("nav", { to: "report" });
  await page.waitForTimeout(1200);
}, { timeout: 150000, critical: true });

await step("the result arrives", async () => {
  await glideTo(page.locator("#pageTitle"), 900);
  await dwell(1300);
}, { critical: true });

await step("read the page identity", async () => {
  await scrollToElement(page.locator("#pageCard"), 120, 900);
  await dwell(700);
  await glideTo(page.locator("#statusCard"), 700);
  await dwell(1100);
});

await step("read the transcription", async () => {
  await scrollToElement(page.locator("#transcription"), 120, 900);
  await dwell(700);
  await glide(820, 640, 700);
  await dwell(900);
});

await step("back to the result", async () => {
  await scrollTo(0, 1100);
  await dwell(600);
  await glideTo(page.locator("#pageTitle"), 950);
  await dwell(1700);
});

await step("the recording ends", async () => {
  await dwell(600);
});

if (fatal) {
  console.log(`\nABORTED: ${fatal}`);
}

// ---------------------------------------------------------------- stop
// the clock stops with the picture, not with the browser teardown
const takeSeconds = Date.now() / 1000 - t0;
capturing = false;
await pacer;
await client.send("Page.stopScreencast").catch(() => {});
await context.close();
await browser.close();

fs.writeFileSync(
  path.join(OUT_DIR, "events.json"),
  JSON.stringify({ t0, events, timeline }, null, 2),
);
console.log(
  `\nframes: ${framesDir} (${framesWritten} frames, ` +
    `${(framesWritten / takeSeconds).toFixed(1)}/s against a wanted ${CAPTURE_HZ})`,
);
console.log(`take:   ${takeSeconds.toFixed(1)}s`);
console.log(`events: ${path.join(OUT_DIR, "events.json")} (${events.length})`);
