#!/usr/bin/env node
/**
 * Rendert das 22,5-Sekunden-Launch-Video fuer Floskel Sans deterministisch
 * ueber ~/.cache/agenturos-browser/headless-shell (1280x720 @ 30fps) -> MP4.
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawn } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const HEADLESS_SHELL = "/Users/alexandersmyslowski/.cache/agenturos-browser/headless-shell";
const HTML = path.join(ROOT, "scripts", "launch_video.html");
const AUDIO = path.join(ROOT, ".cache", "launch_audio.m4a");
const OUT_MP4 = path.join(ROOT, "docs", "floskel-sans-launch.mp4");

const FPS = 30;
const DURATION = 22.5;
const TOTAL_FRAMES = Math.ceil(DURATION * FPS);
const WIDTH = 1280;
const HEIGHT = 720;

const port = 19400 + Math.floor(Math.random() * 400);
const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), "floskel-vid-"));

const browser = spawn(
  HEADLESS_SHELL,
  [
    "--headless",
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${userDataDir}`,
    `--window-size=${WIDTH},${HEIGHT}`,
    "--hide-scrollbars",
    "--disable-background-networking",
    "--no-first-run",
    "--no-default-browser-check",
    "about:blank",
  ],
  { stdio: ["ignore", "pipe", "pipe"] }
);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function waitForWsUrl() {
  for (let i = 0; i < 60; i++) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/json/list`);
      const targets = await res.json();
      const page = targets.find((t) => t.type === "page" && t.webSocketDebuggerUrl);
      if (page) return page.webSocketDebuggerUrl;
    } catch {}
    await sleep(150);
  }
  throw new Error("headless-shell CDP nicht bereit");
}

class CDP {
  constructor(ws) {
    this.ws = ws;
    this.id = 0;
    this.pending = new Map();
    ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message));
        else resolve(msg.result);
      }
    });
  }
  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
}

try {
  const wsUrl = await waitForWsUrl();
  const ws = new WebSocket(wsUrl);
  await new Promise((resolve, reject) => {
    ws.addEventListener("open", resolve);
    ws.addEventListener("error", reject);
  });

  const cdp = new CDP(ws);
  await cdp.send("Page.enable");
  await cdp.send("Emulation.setDeviceMetricsOverride", {
    width: WIDTH,
    height: HEIGHT,
    deviceScaleFactor: 1,
    mobile: false,
  });

  await cdp.send("Page.navigate", { url: pathToFileURL(HTML).href });
  await sleep(700);
  // Wait for custom webfont to be fully loaded!
  await cdp.send("Runtime.evaluate", {
    expression: "document.fonts.ready",
    awaitPromise: true,
  });

  const ffmpeg = spawn(
    "ffmpeg",
    [
      "-y",
      "-f", "image2pipe",
      "-vcodec", "mjpeg",
      "-framerate", String(FPS),
      "-i", "pipe:0",
      "-i", AUDIO,
      "-c:v", "libx264",
      "-preset", "medium",
      "-crf", "18",
      "-pix_fmt", "yuv420p",
      "-c:a", "copy",
      "-movflags", "+faststart",
      "-shortest",
      OUT_MP4,
    ],
    { stdio: ["pipe", "ignore", "pipe"] }
  );

  let err = "";
  ffmpeg.stderr.on("data", (d) => { err += d.toString(); });

  const t0 = Date.now();
  for (let f = 0; f < TOTAL_FRAMES; f++) {
    const t = f / FPS;
    await cdp.send("Runtime.evaluate", { expression: `window.renderAt(${t.toFixed(4)})` });
    const { data } = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 93 });
    const buf = Buffer.from(data, "base64");
    if (!ffmpeg.stdin.write(buf)) {
      await new Promise((r) => ffmpeg.stdin.once("drain", r));
    }
    if (f % 150 === 0 || f === TOTAL_FRAMES - 1) {
      console.log(`  frame ${f + 1}/${TOTAL_FRAMES} (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
    }
  }

  ffmpeg.stdin.end();
  const code = await new Promise((r) => ffmpeg.on("close", r));
  ws.close();
  if (code !== 0) throw new Error(`ffmpeg code ${code}: ${err.slice(-600)}`);
  console.log(`DONE: ${OUT_MP4} (${(fs.statSync(OUT_MP4).size / 1024 / 1024).toFixed(2)} MB)`);
} finally {
  try { browser.kill("SIGTERM"); } catch {}
}
