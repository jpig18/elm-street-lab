// The page every project shares: Elm Street in 3D, a panel on the left, and a film mode for making videos.
import { openModel } from 'https://openstreet3d.org/lib/model.js';

const $ = (s, el = document) => el.querySelector(s), make = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
export const RAMPS = {
  viridis: [[68, 1, 84], [59, 82, 139], [33, 145, 140], [94, 201, 98], [253, 231, 37]], inferno: [[0, 0, 4], [87, 16, 110], [188, 55, 84], [249, 142, 9], [252, 255, 164]],
  heat: [[49, 80, 160], [120, 170, 205], [250, 235, 190], [240, 140, 70], [170, 20, 40]], water: [[222, 240, 252], [130, 190, 240], [50, 120, 215], [15, 50, 140]],
  gap: [[178, 24, 43], [239, 138, 98], [247, 247, 247], [103, 169, 207], [33, 102, 172]], paired: [[33, 102, 172], [103, 169, 207], [247, 247, 247], [239, 138, 98], [178, 24, 43]],
};
export const blend = (ramp, t) => { t = Math.max(0, Math.min(.9999, t)) * (ramp.length - 1); const i = t | 0; return ramp[i].map((a, k) => (a + (ramp[i + 1][k] - a) * (t - i)) / 255); };
export const css = ramp => `linear-gradient(90deg, ${ramp.map(q => `rgb(${q})`)})`;
export const load = async f => { const r = await fetch(f); if (!r.ok) throw Error(`${f} did not load.`); return r.json(); };
const ease = t => t * t * (3 - 2 * t), mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);

// title, lead, note (html, under the panel), eye, look. Pass open: async canvas => street to use another viewer than the 3D model.
export async function shell({ title, lead, note = '', eye = [-62, 12, 2], look = [-32, 4.5, 0], open }) {
  document.title = title; const canvas = make('canvas'), aside = make('aside'), main = make('main', {}, canvas, aside, make('div', { id: 'badge' }), make('div', { id: 'caption' })); document.body.append(main); canvas.setAttribute('aria-label', 'Elm Street in 3D');
  const film = new URLSearchParams(location.search).has('film'); if (film) document.body.classList.add('film');
  const actions = make('div', { className: 'actions' }), say = make('output', { textContent: 'Loading the street…' }), legend = make('div'); say.setAttribute('aria-live', 'polite');
  aside.append(make('h1', { textContent: title }), make('p', { textContent: lead }), actions, legend, say, make('small', { innerHTML: note + (note ? '<br>' : '') + '3D street: <a href="https://openstreet3d.org">OpenStreet3D</a>, built by Cyvl and contributors, CC BY 4.0' }));
  const street = open ? await open(canvas) : await openModel(canvas, { eye, look, progress: p => { if (p < 1) say.textContent = `Loading the street, ${Math.round(p * 100)}%`; } }), { THREE, scene, camera } = street;

  // The viewer keeps the camera between the buildings. fly() lifts that; land() gives it back.
  let free = null; const lookAt = camera.lookAt; camera.lookAt = function (...a) { if (!free) return lookAt.apply(this, a); this.position.set(...free.eye); lookAt.call(this, ...free.look); };
  const ui = {
    street, say, state: {}, main, film: null, isFilm: film,
    fly(e, l) { free = { eye: e, look: l }; street.redraw?.(); }, land() { free = null; street.redraw?.(); },
    // Buttons in a row, one pressed at a time: choose('show', [['plain', 'Buildings'], ['full', '3D street']], onChange)
    choose(key, options, change, first = options[0][0]) { const row = make('div', { className: 'row' }); ui.state[key] = first; const set = v => { ui.state[key] = v; for (const b of row.children) b.setAttribute('aria-pressed', b.dataset.v === String(v)); change?.(v); }; for (const [v, text] of options) { const b = make('button', { textContent: text, onclick: () => set(v) }); b.dataset.v = v; b.setAttribute('aria-pressed', v === first); row.append(b); } actions.append(row); return set; },
    button(text, onclick) { const b = make('button', { className: 'go', textContent: text, onclick }); actions.append(b); return b; },
    slide(key, text, { min = 0, max = 1, step = .01, value = min, show = v => v }, change) { const b = make('b', { textContent: show(value) }), i = make('input', { type: 'range', min, max, step, value }); ui.state[key] = +value; const set = v => { i.value = v; ui.state[key] = +v; b.textContent = show(+v); change?.(+v); }; i.oninput = () => set(i.value); actions.append(make('label', { className: 'slide' }, text, b, i)); return set; },
    legend(ramp, left, right) { legend.innerHTML = ''; if (!ramp) return; const k = make('div', { className: 'key' }); k.style.background = css(ramp); legend.append(k, make('div', { className: 'ends' }, make('span', { textContent: left }), make('span', { textContent: right }))); },
    dots(list) { legend.innerHTML = ''; const d = make('div', { className: 'dots' }); for (const [color, text] of list) { const i = make('i'); i.style.background = color; d.append(make('span', {}, i, text)); } legend.append(d); },
    html(html) { const d = make('div', { innerHTML: html }); actions.after(d); return d; },
    // Colored squares lying on the street, one per cell: sheet({ x, z, size }).paint(i => [r, g, b] or null). Colors are 0 to 1, sRGB.
    sheet({ x, z, size = 1, up = .04, opacity = .82, gap = .03 }) {
      const n = x.length, pos = new Float32Array(n * 12), color = new Float32Array(n * 16), index = [], h = street.height ?? (() => 0), g = gap * size;
      for (let i = 0; i < n; i++) { [[g, g], [g, size - g], [size - g, size - g], [size - g, g]].forEach(([a, b], k) => pos.set([x[i] + a, h(x[i] + a, z[i] + b) + up, z[i] + b], i * 12 + k * 3)); const k = i * 4; index.push(k, k + 1, k + 2, k, k + 2, k + 3); }
      const geo = new THREE.BufferGeometry(), c = new THREE.Color(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('color', new THREE.BufferAttribute(color, 4)); geo.setIndex(index);
      const mesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity, depthWrite: false, toneMapped: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4 })); mesh.renderOrder = 40; mesh.frustumCulled = false; scene.add(mesh);
      const at = new Map(); for (let i = 0; i < n; i++) at.set(`${Math.round(x[i] / size)},${Math.round(z[i] / size)}`, i);
      return { mesh, find: (px, pz) => at.get(`${Math.floor(px / size + 1e-6)},${Math.floor(pz / size + 1e-6)}`), paint(f) { for (let i = 0; i < n; i++) { const q = f(i); if (q) c.setRGB(q[0], q[1], q[2], THREE.SRGBColorSpace); for (let k = 0; k < 4; k++) { const o = i * 16 + k * 4; if (q) { color[o] = c.r; color[o + 1] = c.g; color[o + 2] = c.b; color[o + 3] = q[3] ?? 1; } else color[o + 3] = 0; } } geo.attributes.color.needsUpdate = true; street.redraw?.(); } };
    },
    // Say it is ready, and describe the film. shots: [{ s: seconds, eye: [from, to], look: [from, to], caption, badge, start() {}, at(u, t) {} }]. common/film.mjs plays them frame by frame.
    ready(shots = []) {
      const total = shots.reduce((a, q) => a + q.s, 0); let now = -1;
      window.film = { seconds: total, at(t) {
        let k = 0, t0 = 0; while (k < shots.length - 1 && t >= t0 + shots[k].s) t0 += shots[k++].s; const q = shots[k], u = Math.min(1, (t - t0) / q.s), pair = v => Array.isArray(v[0]) ? v : [v, v];
        if (k !== now) { now = k; $('#caption').textContent = q.caption ?? ''; $('#badge').textContent = q.badge ?? ''; q.start?.(); }
        const [a, b] = pair(q.eye), [c, d] = pair(q.look), e = q.linear ? u : ease(u); ui.fly(mix(a, b, e), mix(c, d, e)); q.at?.(u, t - t0); street.redraw?.();
      } }; document.body.dataset.ready = '1'; return ui;
    },
  };
  return ui;
}
