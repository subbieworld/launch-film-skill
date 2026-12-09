// Render the launch demo stage frame by frame in several headless Chromes, then add the audio.
//   node render.mjs <scenes.json> <out.mp4> [--from 0] [--to 6.5] [--fps 60] [--workers 3] [--audio mix.mp3]
// scenes.json: {"scenes": [{"type": "hook", "start": 0, "end": 6.45, ...}]}; picture paths are relative to its folder.
// Workers default to 3 and the encode runs at low priority (the Mac crashed under a full-speed encode, 12-03).
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const [specPath, out] = args;
const from = +opt('from', 0), fps = +opt('fps', 60), workers = +opt('workers', 3), audio = opt('audio');
const dir = path.dirname(path.resolve(specPath));
const raw = fs.readFileSync(specPath, 'utf8');
// Relative picture paths become file:// URLs.
const spec = JSON.parse(raw, (k, v) => (typeof v === 'string' && /\.(png|jpe?g|webp|svg|mp4|mov)$|^art\/(icon|sparkle|ai3d)$|^clips-k4\/[\w-]+$/i.test(v) && !v.startsWith('file:') ? 'file://' + path.resolve(dir, v) : v));
const to = +opt('to', Math.max(...spec.scenes.map((s) => s.end)));
const W = 1920, H = 1080, total = Math.round((to - from) * fps);
const here = path.dirname(fileURLToPath(import.meta.url));
const stage = 'file://' + path.join(here, 'stage.html');
// Frames are big: set LD_SCRATCH to a roomy drive if the main disk is tight.
const SCRATCH = process.env.LD_SCRATCH || path.dirname(path.resolve(out));
const tmp = path.join(SCRATCH, '.frames-' + path.basename(out, '.mp4') + '-' + process.pid);
fs.rmSync(tmp, { recursive: true, force: true }); fs.mkdirSync(tmp, { recursive: true });
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const PORT0 = 9500 + (process.pid % 100) * 8;

async function worker(k) {
  const port = PORT0 + k, prof = path.join(SCRATCH, `.ld-chrome-${process.pid}-${k}`);
  const c = spawn(CHROME, ['--headless=new', '--allow-file-access-from-files', '--hide-scrollbars', `--remote-debugging-port=${port}`,
    `--window-size=${W},${H}`, `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' });
  let tabs;
  for (let i = 0; i < 60 && !tabs; i++) { await new Promise((r) => setTimeout(r, 250)); try { tabs = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); } catch {} }
  const ws = new WebSocket(tabs.find((t) => t.type === 'page').webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
  let id = 0; const p = {};
  ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && p[m.id]) { p[m.id](m); delete p[m.id]; } };
  const send = (method, params = {}) => new Promise((r) => { const i = ++id; p[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
  const ev = async (expression) => { const m = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (m.result?.exceptionDetails) throw new Error(JSON.stringify(m.result.exceptionDetails).slice(0, 500)); return m.result?.result?.value; };
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url: stage });
  for (let i = 0; i < 60; i++) { if (await ev('typeof window.setup === "function"').catch(() => false)) break; await new Promise((r) => setTimeout(r, 150)); }
  await ev(`window.setup(${JSON.stringify(spec)})`);
  for (let f = k; f < total; f += workers) {
    await ev(`window.seek(${from + f / fps})`);
    const m = await send('Page.captureScreenshot', { format: 'jpeg', quality: 93, clip: { x: 0, y: 0, width: W, height: H, scale: 1 } });
    fs.writeFileSync(path.join(tmp, `g${String(f + 1).padStart(6, '0')}.jpg`), Buffer.from(m.result.data, 'base64'));
  }
  ws.close(); c.kill();
  try { fs.rmSync(prof, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch {}
}

const t0 = Date.now();
await Promise.all([...Array(workers).keys()].map(worker));
const ff = ['-v', 'error', '-y', '-threads', '4', '-framerate', String(fps), '-i', path.join(tmp, 'g%06d.jpg')];
if (audio) ff.push('-ss', String(from), '-t', String(to - from), '-i', path.resolve(dir, audio));
ff.push('-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-pix_fmt', 'yuv420p', '-threads', '4');
if (audio) ff.push('-c:a', 'aac', '-b:a', '192k', '-shortest');
ff.push('-movflags', '+faststart', out);
const enc = spawn('nice', ['-n', '19', 'ffmpeg', ...ff], { stdio: 'inherit' });
await new Promise((r) => enc.on('close', r));
fs.rmSync(tmp, { recursive: true, force: true });
console.log(`${total} frames in ${((Date.now() - t0) / 1000).toFixed(1)} s -> ${out}`);
