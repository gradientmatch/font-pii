// Draws demo-video.html frame by frame in a headless Chromium and writes PNG files.
// Usage: node record.mjs <path to chrome-headless-shell> <folder for frames>
import { spawn } from "node:child_process";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const [browser, out] = process.argv.slice(2);
const FPS = 30, PORT = 9377;
const here = dirname(fileURLToPath(import.meta.url));
mkdirSync(out, { recursive: true });
const chrome = spawn(browser, [`--remote-debugging-port=${PORT}`, `--user-data-dir=${mkdtempSync(join(tmpdir(), "pii-video-"))}`,
  "--allow-file-access-from-files", "--hide-scrollbars", "about:blank"], { stdio: "ignore" });
try {
  let pages;
  for (let i = 0; i < 50 && !pages; i++) {
    await new Promise((r) => setTimeout(r, 200));
    pages = await fetch(`http://127.0.0.1:${PORT}/json/list`).then((r) => r.json()).catch(() => null);
  }
  const ws = new WebSocket(pages.find((p) => p.type === "page").webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));
  let id = 0; const waiting = new Map();
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && waiting.has(d.id)) { waiting.get(d.id)(d); waiting.delete(d.id); } };
  const send = (method, params = {}) => new Promise((r) => { waiting.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
  const run = async (expression) => (await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true })).result.result.value;
  await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 720, deviceScaleFactor: 1.5, mobile: false });
  await send("Page.enable");
  await send("Page.navigate", { url: pathToFileURL(join(here, "demo-video.html")).href });
  await new Promise((r) => setTimeout(r, 1500));
  const loaded = await run(`document.fonts.load('30px "PII Mono"').then(() => document.fonts.check('30px "PII Mono"'))`);
  if (!loaded) throw new Error("the font did not load: run the build first");
  const frames = Math.round((await run("window.TOTAL")) * FPS);
  for (let f = 0; f < frames; f++) {
    await run(`window.setFrame(${f / FPS}); new Promise((r) => requestAnimationFrame(() => r(1)))`);
    const shot = await send("Page.captureScreenshot", { format: "png" });
    writeFileSync(join(out, `f${String(f).padStart(4, "0")}.png`), Buffer.from(shot.result.data, "base64"));
  }
  console.log(`${frames} frames`);
  ws.close();
} finally {
  chrome.kill();
}
