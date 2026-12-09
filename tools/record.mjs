// Record a page in the signed-in recorder Chrome (port 9333) with a scripted cursor, at Retina sharpness.
//   node record.mjs <shot.json> <out.mp4>
// shot.json: {"url": "/inspiration", "w": 1440, "h": 900, "scale": 2, "settle": 2500,
//             "steps": [["wait", 600], ["move", x, y, ms], ["click"], ["scroll", dy, ms], ["clickText", "Retro warm", ms],
//                       ["type", "a plant app", msPerChar], ["key", "Enter"], ["hover", "selector", ms]]}
// The cursor is drawn into the page (a real macOS-style arrow) so it is in the frames; moves are eased
// slow-fast-slow. Frames come from Chrome's screencast with their own timestamps, then become a 60 fps MP4.
// The recorder window must be in front, or Chrome stops painting it.
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const [, , shotPath, out] = process.argv;
const shot = JSON.parse(fs.readFileSync(shotPath, 'utf8'));
const W = shot.w || 1440, H = shot.h || 900, S = shot.scale || 2;
const SITE = shot.site || 'https://appshells-site.vercel.app';
const tmp = out.replace(/\.mp4$/, '') + '.frames';
fs.rmSync(tmp, { recursive: true, force: true }); fs.mkdirSync(tmp, { recursive: true });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

const b = await puppeteer.connect({ browserURL: 'http://127.0.0.1:9333', defaultViewport: null });
const p = (await b.pages())[0];
await p.bringToFront();
const cdp = await p.createCDPSession();
await cdp.send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: S, mobile: false });
await p.goto(SITE + shot.url, { waitUntil: 'domcontentloaded', timeout: 30000 }).catch(() => {});
await wait(shot.settle ?? 2500);

// The drawn cursor: a black arrow with a white edge, and a soft ring on click.
await p.evaluate(() => {
  const c = document.createElement('div');
  c.id = '__cur';
  c.innerHTML = '<svg width="26" height="26" viewBox="0 0 26 26"><path d="M4 2 L4 21 L9 16.5 L12.5 24 L16 22.5 L12.6 15.2 L19 15.2 Z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg><i></i>';
  Object.assign(c.style, { position: 'fixed', left: '0', top: '0', zIndex: 2147483647, pointerEvents: 'none', transform: 'translate(-100px,-100px)', filter: 'drop-shadow(0 2px 3px rgba(0,0,0,.25))' });
  const ring = c.querySelector('i');
  Object.assign(ring.style, { position: 'absolute', left: '-14px', top: '-14px', width: '36px', height: '36px', borderRadius: '50%', background: 'rgba(0,0,0,.12)', transform: 'scale(0)', transition: 'transform .18s ease-out, opacity .3s', opacity: '0' });
  document.documentElement.appendChild(c);
  window.__curAt = (x, y) => { c.style.transform = `translate(${x - 4}px,${y - 2}px)`; };
  window.__curClick = () => { ring.style.transform = 'scale(1)'; ring.style.opacity = '1'; setTimeout(() => { ring.style.transform = 'scale(0)'; ring.style.opacity = '0'; }, 220); };
});

let cx = shot.from?.[0] ?? W * 0.62, cy = shot.from?.[1] ?? H * 0.7;
await p.evaluate((x, y) => window.__curAt(x, y), cx, cy);
// The cursor glides inside the page (one call per move, drawn by requestAnimationFrame), so moves run at full
// speed while Chrome records; the real mouse only jumps to the end point, for hover states.
const moveTo = async (x, y, ms = 700) => {
  await p.evaluate((x0, y0, x1, y1, ms) => new Promise((done) => {
    const t0 = performance.now(), ez = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
    const step = (now) => { const k = Math.min(1, (now - t0) / ms), e = ez(k);
      window.__curAt(x0 + (x1 - x0) * e, y0 + (y1 - y0) * e); k < 1 ? requestAnimationFrame(step) : done(); };
    requestAnimationFrame(step);
  }), cx, cy, x, y, ms);
  await p.mouse.move(x, y).catch(() => {});
  cx = x; cy = y;
};
const centerOf = async (text) => p.evaluate((t) => {
  const els = [...document.querySelectorAll('a,button,[role=tab],h1,h2,h3,span,div,p,img')];
  const el = els.find((e) => e.innerText?.trim() === t) || els.find((e) => e.innerText?.trim().startsWith(t));
  if (!el) return null; el.scrollIntoView({ block: 'nearest' }); const r = el.getBoundingClientRect();
  return [r.x + Math.min(r.width / 2, 60), r.y + r.height / 2];
}, text);

const frames = [];
cdp.on('Page.screencastFrame', async (f) => {
  frames.push({ t: f.metadata.timestamp, data: f.data });
  cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
});
await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 88, maxWidth: W * S, maxHeight: H * S, everyNthFrame: 1 });
// Keep frames coming while nothing moves (Chrome only sends a frame when the page repaints).
const tick = setInterval(() => p.evaluate(() => { document.documentElement.style.outlineColor = `rgba(0,0,0,${Math.random() / 1000})`; }).catch(() => {}), 33);

for (const [op, ...a] of shot.steps) {
  if (op === 'wait') await wait(a[0]);
  else if (op === 'move') await moveTo(a[0], a[1], a[2]);
  else if (op === 'click') { await p.evaluate(() => window.__curClick()); await p.mouse.down(); await wait(70); await p.mouse.up(); await wait(120); }
  else if (op === 'clickText') { const at = await centerOf(a[0]); if (at) { await moveTo(at[0], at[1], a[1] ?? 700); await p.evaluate(() => window.__curClick()); await p.mouse.click(at[0], at[1]); await wait(150); } else console.warn('not found:', a[0]); }
  else if (op === 'moveText') { const at = await centerOf(a[0]); if (at) await moveTo(at[0], at[1], a[1] ?? 700); }
  // Scroll in the page itself, eased: Chrome stalls mouse-wheel events while it screencasts at 2x (12-03).
  else if (op === 'scroll') { await p.evaluate((dy, ms) => new Promise((done) => {
      const el = [...document.querySelectorAll('*')].find((e) => e.scrollHeight > e.clientHeight + 50 && /(auto|scroll)/.test(getComputedStyle(e).overflowY) && e.clientHeight > innerHeight * 0.6) || document.scrollingElement;
      const y0 = el.scrollTop, t0 = performance.now(), ez = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
      const step = (now) => { const k = Math.min(1, (now - t0) / ms); el.scrollTop = y0 + dy * ez(k); k < 1 ? requestAnimationFrame(step) : done(); };
      requestAnimationFrame(step);
    }), a[0], a[1] ?? 900); }
  else if (op === 'type') { for (const ch of a[0]) { await p.keyboard.type(ch); await wait(a[1] ?? 45); } }
  else if (op === 'key') await p.keyboard.press(a[0]);
  else if (op === 'goto') { await p.goto(SITE + a[0], { waitUntil: 'domcontentloaded' }).catch(() => {}); await wait(a[1] ?? 2000); }
}
await wait(300);
clearInterval(tick);
await cdp.send('Page.stopScreencast');
await cdp.send('Emulation.clearDeviceMetricsOverride');
b.disconnect();

// Frames to a 60 fps MP4, each frame held until the next one's timestamp.
let list = '';
frames.forEach((f, i) => {
  const file = path.join(tmp, `${String(i).padStart(5, '0')}.jpg`);
  fs.writeFileSync(file, Buffer.from(f.data, 'base64'));
  const d = i + 1 < frames.length ? frames[i + 1].t - f.t : 0.1;
  list += `file '${file.replace(/'/g, "'\\''")}'\nduration ${d.toFixed(4)}\n`;
});
fs.writeFileSync(path.join(tmp, 'list.txt'), list);
// Low priority and four threads: a full-speed 2880x1800 encode was running when the Mac crashed on 12-03.
execFileSync('nice', ['-n', '19', 'ffmpeg', '-v', 'error', '-y', '-threads', '4', '-f', 'concat', '-safe', '0', '-i', path.join(tmp, 'list.txt'),
  '-vf', `fps=60,scale=${W * S}:${H * S}:flags=lanczos,format=yuv420p`, '-c:v', 'libx264', '-crf', '16', '-preset', 'fast', '-threads', '4', out]);
const span = frames.length > 1 ? frames.at(-1).t - frames[0].t : 0;
console.log(`${out}: ${frames.length} frames over ${span.toFixed(1)} s (${(frames.length / Math.max(span, 0.01)).toFixed(0)} fps captured)`);
fs.rmSync(tmp, { recursive: true, force: true });
