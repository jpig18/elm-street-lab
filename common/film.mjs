// Pictures and video of a project page, in a headless browser on this machine.
//   node common/film.mjs shot  heat media/share.jpg 1200x630 ["js to run first"] [seconds to wait]
//   node common/film.mjs frame heat media/walk.jpg 1280x800 4.5        one frame of the film, at 4.5 seconds
//   node common/film.mjs film  heat media/walk.mp4 1280x800 [fps] [start end]    the whole film
//   node common/film.mjs check heat                                   opens the page, prints errors and what the panel says
import { chromium } from 'playwright-core'; import { spawn, execFileSync } from 'node:child_process'; import { createServer } from 'node:http'; import { readFile } from 'node:fs/promises'; import { existsSync, readdirSync } from 'node:fs'; import { homedir } from 'node:os'; import { dirname, extname, join, normalize } from 'node:path'; import { fileURLToPath } from 'node:url';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), [mode, id, out, size = '1280x800', a, b, c] = process.argv.slice(2), [width, height] = size.split('x').map(Number);
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.woff2': 'font/woff2', '.mp4': 'video/mp4', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.wasm': 'application/wasm' };
const OPEN = process.env.OS3D_OPEN || join(ROOT, '.cache/openstreet3d');
const server = createServer(async (q, r) => { let p = decodeURIComponent(new URL(q.url, 'http://x').pathname); if (p.endsWith('/')) p += 'index.html'; try { const d = await readFile(normalize(join(ROOT, p))); r.writeHead(200, { 'Content-Type': TYPE[extname(p)] || 'application/octet-stream' }).end(d); } catch { r.writeHead(404).end(); } }); await new Promise(r => server.listen(0, '127.0.0.1', r));
const shells = join(homedir(), '.cache/ms-playwright'), dir = readdirSync(shells).filter(q => /^chromium-/.test(q)).sort().at(-1);
const browser = await chromium.launch({ executablePath: join(shells, dir, ['chrome-linux64', 'chrome-linux'].find(q => existsSync(join(shells, dir, q))), 'chrome'), args: ['--headless=new', '--use-angle=gl-egl', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-unsafe-webgpu', '--hide-scrollbars', '--autoplay-policy=no-user-gesture-required'] });
const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 }), errors = [];
page.on('pageerror', e => errors.push(e.message)); page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
// The street library and files come from the local copy of the open repo, so pages can keep their public addresses.
await page.route('https://openstreet3d.org/**', async route => { const p = new URL(route.request().url()).pathname.replace(/^\/v1\//, '/data/'), f = join(OPEN, p); if (!existsSync(f)) return route.continue(); route.fulfill({ body: await readFile(f), contentType: TYPE[extname(f)] || 'application/octet-stream', headers: { 'access-control-allow-origin': '*' } }); });
const done = async code => { if (errors.length) console.log('PAGE ERRORS\n' + [...new Set(errors)].join('\n')); await browser.close(); server.close(); process.exit(code ?? (errors.length ? 1 : 0)); };
try {
  await page.goto(`http://127.0.0.1:${server.address().port}/${id}/${mode === 'film' || mode === 'frame' ? '?film' : ''}`); await page.waitForSelector('body[data-ready]', { timeout: 120000, state: 'attached' }); await page.waitForTimeout(600);
  const settle = () => page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  if (mode === 'check') { console.log(await page.evaluate(() => { const gl = document.querySelector('canvas').getContext('webgl2'), d = gl?.getExtension('WEBGL_debug_renderer_info'); return `${d ? gl.getParameter(d.UNMASKED_RENDERER_WEBGL) : ''}\nfilm ${window.film?.seconds ?? 0} s\n${document.querySelector('aside').innerText}`; })); await done(); }
  if (mode === 'shot') { if (a) await page.evaluate(a); await page.waitForTimeout(1000 * (b ?? 1)); await page.screenshot({ path: join(ROOT, id, out), type: out.endsWith('png') ? 'png' : 'jpeg', ...(out.endsWith('png') ? {} : { quality: 88 }) }); await done(); }
  if (mode === 'frame') { await page.evaluate(t => window.film.at(t), +a); await page.waitForTimeout(300); await settle(); await page.screenshot({ path: join(ROOT, id, out), type: 'jpeg', quality: 88 }); await done(); }
  const fps = +(a || 30), from = +(b || 0), to = +(c || await page.evaluate(() => window.film.seconds)), ffmpeg = execFileSync(join(ROOT, '.venv/bin/python'), ['-c', 'import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())']).toString().trim();
  const ff = spawn(ffmpeg, ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', String(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '23', '-maxrate', '3.1M', '-bufsize', '6M', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', join(ROOT, id, out)], { stdio: ['pipe', 'inherit', 'inherit'] }), n = Math.round((to - from) * fps), t0 = Date.now();
  for (let i = 0; i < n; i++) { await page.evaluate(t => window.film.at(t), from + i / fps); await settle(); const f = await page.screenshot({ type: 'jpeg', quality: 93 }); if (!ff.stdin.write(f)) await new Promise(r => ff.stdin.once('drain', r)); if (i === 30) console.log(`${n} frames, about ${Math.round((Date.now() - t0) / 31 * n / 1000)} s`); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await done();
} catch (e) { console.log(e.message); await done(1); }
