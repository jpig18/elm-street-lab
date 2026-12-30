// Exhaust on Elm Street, live. Turn the wind, park the van, move the person. The wind is OpenFOAM's (src/simulate.py); the specks are in field.js.
import { shell, load, blend } from '../common/shell.js';
import { makeField, makeSpecks } from './field.js';
import { makeHaze, makeTrails } from './draw.js';

const [data, raw] = await Promise.all([load('results/page.json'), fetch('results/wind.bin').then(r => r.arrayBuffer())]), phone = innerWidth <= 600, MPH = 2.237, FAST = 2;
const ui = await shell({ title: 'Where the Exhaust Goes', lead: 'An engine idles on Elm Street. Turn the wind, drag the van, drag yourself. See who breathes the exhaust.', eye: phone ? [20, 7, -5] : [18.6, 4.2, -6.7], look: phone ? [1, -5, 5.2] : [0, 1.2, 4.4],
  note: 'A simulation, not a measurement. Sixteen winds were solved with OpenFOAM; between two of them the page blends. Shown at twice real speed. <a href="https://github.com/jpig18/elm-street-lab/tree/main/air">How it works</a>' });
const { street, say, state, main } = ui, { THREE, scene, camera } = street, canvas = main.querySelector('canvas'), still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const field = makeField(data.grid, new Uint8Array(raw)), air = makeSpecks(field), haze = makeHaze(THREE, scene, air), trails = makeTrails(THREE, scene, data.grid, field);

const mat = (color, roughness = .5, metalness = 0) => new THREE.MeshStandardMaterial({ color, roughness, metalness });
const shadow = (w, l) => { const c = document.createElement('canvas'); c.width = 256; c.height = 96; const t = c.getContext('2d'); t.filter = 'blur(9px)'; t.fillRect(22, 20, 212, 56); const m = new THREE.Mesh(new THREE.PlaneGeometry(l, w).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, opacity: .7, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3 })); m.position.y = .12; m.renderOrder = 35; return m; };
// ---- The bus, the same size as in the simulation, standing at the painted stop and facing down the street
const bus = new THREE.Group(); {
  const put = (geo, m, x, y, z) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); bus.add(o); return o; }, L = 12.2, H = 3.05, W = 2.5;
  const paint = mat('#e9e6df', .35, .1), band = mat('#1f6bff', .4), glass = mat('#10151b', .08, .3), tyre = mat('#141416', .9), rim = mat('#b9bec4', .35, .7), dark = mat('#23272c', .7), lamp = new THREE.MeshBasicMaterial({ color: '#fff3d0' }), tail = new THREE.MeshBasicMaterial({ color: '#ff3b2a' });
  const s = new THREE.Shape(), r = .32, a = -L / 2, b = L / 2; s.moveTo(a + .12, .34); s.lineTo(a, .9); s.lineTo(a + .1, H - r); s.quadraticCurveTo(a + .14, H, a + r + .16, H); s.lineTo(b - r, H); s.quadraticCurveTo(b, H, b, H - r); s.lineTo(b, .34); s.closePath();
  put(new THREE.ExtrudeGeometry(s, { depth: W - .16, bevelSize: .08, bevelThickness: .08, bevelSegments: 5, curveSegments: 10 }).translate(0, 0, -(W - .16) / 2), paint, 0, 0, 0);
  for (const k of [-1, 1]) {
    put(new THREE.BoxGeometry(L - .1, .16, .02), band, .05, 1.0, k * (W / 2 + .005)); const doors = k < 0 ? [-4.85, .55] : [];
    for (let i = 0; i < 8; i++) { const x = -4.85 + i * 1.32; if (doors.some(d => Math.abs(d - x) < .8)) continue; put(new THREE.BoxGeometry(1.2, .98, .03), glass, x, 1.95, k * (W / 2 + .005)); }
    for (const d of doors) for (const e of [-.31, .31]) put(new THREE.BoxGeometry(.56, 2.05, .03), glass, d + e, 1.42, k * (W / 2 + .008));
    for (const x of [-3.35, 3.05]) { put(new THREE.CylinderGeometry(.62, .62, .04, 32, 1, false, -Math.PI / 2, Math.PI).rotateX(Math.PI / 2 * k), dark, x, .48, k * (W / 2 - .005)); put(new THREE.CylinderGeometry(.48, .48, .28, 32).rotateX(Math.PI / 2), tyre, x, .48, k * (W / 2 - .12)); put(new THREE.CylinderGeometry(.27, .27, .3, 24).rotateX(Math.PI / 2), rim, x, .48, k * (W / 2 - .12)); }
    put(new THREE.BoxGeometry(.05, .16, .32), lamp, a - .06, .72, k * .92); put(new THREE.BoxGeometry(.05, .34, .16), tail, b + .06, 1.15, k * 1.05);
  }
  put(new THREE.BoxGeometry(.05, 1.35, W - .24), glass, a - .06, 1.78, 0).rotation.z = -.045; put(new THREE.BoxGeometry(.05, .8, W - .7), glass, b + .07, 2.2, 0); put(new THREE.BoxGeometry(3.4, .22, 1.7), paint, 1.5, H + .1, 0); put(new THREE.BoxGeometry(.03, .5, 1.7), dark, b + .075, .95, 0); put(new THREE.CylinderGeometry(.07, .07, .3, 16).rotateZ(Math.PI / 2), rim, b + .12, .5, .95);
  const c = document.createElement('canvas'); c.width = 512; c.height = 72; const t = c.getContext('2d'); t.fillStyle = '#15181c'; t.fillRect(0, 0, 512, 72); t.fillStyle = '#ffb52e'; t.font = '600 46px Inter, sans-serif'; t.textAlign = 'center'; t.fillText('ELM STREET', 256, 53); const sign = new THREE.Mesh(new THREE.PlaneGeometry(1.75, .25), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c) })); sign.material.map.colorSpace = THREE.SRGBColorSpace; sign.rotation.y = -Math.PI / 2; sign.position.set(a - .06, 2.72, 0); bus.add(sign);
  bus.add(shadow(W * 1.7, L * 1.17));
  bus.position.set(-38.1, -.1, -4.625); scene.add(bus);
}
// ---- The van you can park, facing the same way, with its pipe low at the back
const van = new THREE.Group(); {
  const put = (geo, m, x, y, z) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); van.add(o); return o; }, body = mat('#2f6fd6', .35, .1), glass = mat('#10151b', .08, .3), tyre = mat('#141416', .9), rim = mat('#b9bec4', .35, .7), dark = mat('#23272c', .7), W = 1.9;
  const s = new THREE.Shape(); s.moveTo(-3, .42); s.lineTo(-3.05, 1.05); s.quadraticCurveTo(-3, 1.3, -2.6, 1.4); s.lineTo(-1.75, 2.3); s.quadraticCurveTo(-1.6, 2.5, -1.3, 2.5); s.lineTo(2.8, 2.5); s.quadraticCurveTo(3, 2.5, 3, 2.3); s.lineTo(3, .42); s.closePath();
  put(new THREE.ExtrudeGeometry(s, { depth: W - .16, bevelSize: .06, bevelThickness: .08, bevelSegments: 4, curveSegments: 8 }).translate(0, 0, -(W - .16) / 2), body, 0, 0, 0);
  const shield = put(new THREE.PlaneGeometry(1.6, 1.12), glass, -2.27, 1.9, 0); shield.rotation.set(0, -Math.PI / 2, 0); shield.rotateX(-.755);
  const pane = new THREE.Shape(); pane.moveTo(-2.35, 1.45); pane.lineTo(-1.7, 2.16); pane.lineTo(-1.1, 2.16); pane.lineTo(-1.1, 1.45); pane.closePath();
  for (const k of [-1, 1]) {
    const p = put(new THREE.ShapeGeometry(pane), glass.clone(), 0, 0, k * (W / 2 + .012)); p.material.side = THREE.DoubleSide; put(new THREE.BoxGeometry(5.7, .1, .02), dark, 0, .62, k * (W / 2 + .005));
    for (const x of [-2, 1.95]) { put(new THREE.CylinderGeometry(.46, .46, .04, 28).rotateX(Math.PI / 2), dark, x, .42, k * (W / 2 - .01)); put(new THREE.CylinderGeometry(.36, .36, .24, 28).rotateX(Math.PI / 2), tyre, x, .36, k * (W / 2 - .09)); put(new THREE.CylinderGeometry(.2, .2, .26, 20).rotateX(Math.PI / 2), rim, x, .36, k * (W / 2 - .09)); }
    put(new THREE.BoxGeometry(.06, .16, .3), new THREE.MeshBasicMaterial({ color: '#fff3d0' }), -3.06, .95, k * .68); put(new THREE.BoxGeometry(.05, .5, .12), new THREE.MeshBasicMaterial({ color: '#d8301f' }), 3.06, 1.2, k * .84);
  }
  put(new THREE.BoxGeometry(.03, 1.7, .03), dark, 3.07, 1.45, 0); put(new THREE.CylinderGeometry(.06, .06, .35, 14).rotateZ(Math.PI / 2), rim, 3.12, .4, .5); van.add(shadow(3.3, 7)); scene.add(van);
}
// ---- The person. The body turns from white to plum with what they breathe
const person = new THREE.Group(), coat = mat('#ffffff', .6), ring = new THREE.Mesh(new THREE.RingGeometry(.52, .66, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#fff', transparent: true, depthWrite: false, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -6 })); {
  const put = (geo, m, x, y, z) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); person.add(o); return o; }, jeans = mat('#2b3445', .8), skin = mat('#b98a68', .7);
  for (const k of [-1, 1]) { put(new THREE.CapsuleGeometry(.085, .62, 6, 14), jeans, 0, .42, k * .1); put(new THREE.CapsuleGeometry(.06, .5, 6, 12), coat, 0, 1.12, k * .27).rotation.x = k * -.12; }
  put(new THREE.CapsuleGeometry(.2, .42, 8, 20), coat, 0, 1.12, 0); put(new THREE.SphereGeometry(.13, 24, 18), skin, 0, 1.62, 0); put(new THREE.SphereGeometry(.138, 24, 12, 0, 6.3, 0, 1.5), mat('#2a211c', .9), .012, 1.64, 0);
  ring.position.y = .03; ring.renderOrder = 42; person.add(ring); scene.add(person);
}
// Dim the street a little, so the air is what you see. Drawn after the street and before the air.
const dim = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ vertexShader: 'void main(){ gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: 'void main(){ gl_FragColor = vec4(.03, .045, .075, .36); }', transparent: true, depthTest: false, depthWrite: false, toneMapped: false })); dim.frustumCulled = false; dim.renderOrder = 38; scene.add(dim);

// ---- Nose height, painted on the ground where the specks have been
const { W, H, X0, Z0 } = air, px = new Uint8Array(W * H * 4), tex = new THREE.DataTexture(px, W, H); tex.magFilter = tex.minFilter = THREE.LinearFilter; tex.colorSpace = THREE.SRGBColorSpace;
const ground = (() => { const pos = [], uv = [], id = [], a0 = 9, nx = 131, z0 = 2, nz = 20; for (let b = 0; b <= nz * 2; b++) for (let a = 0; a <= nx; a++) { const x = X0 + a0 + a, z = Z0 + z0 + b / 2; pos.push(x, street.height(x, z) + .04, z); uv.push((a0 + a) / W, (z0 + b / 2) / H); if (a < nx && b < nz * 2) { const k = b * (nx + 1) + a; id.push(k, k + nx + 1, k + 1, k + 1, k + nx + 1, k + nx + 2); } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(id); const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, toneMapped: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4 })); m.renderOrder = 40; m.frustumCulled = false; scene.add(m); return m; })();
const PLUM = [[196, 150, 205], [184, 96, 180], [156, 44, 140], [104, 14, 92]], soft = new Float32Array(W * H);
// How much is a lot? c is exhaust in the air for each unit that leaves the pipe, times 1,000,000. 0 to 1 on a log scale from 300 to 60,000
const LOW = 300, HIGH = 60000, part = c => Math.max(0, Math.min(1, Math.log(Math.max(c, 1) / LOW) / Math.log(HIGH / LOW))), WORDS = [[400, 'Almost none'], [1500, 'A little'], [5000, 'Some'], [20000, 'A lot'], [1e12, 'Way too much']], word = c => WORDS.find(w => c < w[0])[1], speed = () => state.mph / MPH;
function paint() {
  const n = air.nose, k = 1e6 / air.rate / speed(); for (let b = 0; b < H; b++) for (let a = 0; a < W; a++) { let s = 0, w = 0; for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const p = b + j, q = a + i; if (p < 0 || q < 0 || p >= H || q >= W) continue; const f = (2 - Math.abs(i)) * (2 - Math.abs(j)); s += f * n[p * W + q]; w += f; } soft[b * W + a] = s / w * k; }
  for (let i = 0; i < W * H; i++) { const t = part(soft[i]), c = blend(PLUM, t); px[i * 4] = c[0] * 255; px[i * 4 + 1] = c[1] * 255; px[i * 4 + 2] = c[2] * 255; px[i * 4 + 3] = 190 * Math.min(1, t * (.35 + t)); } tex.needsUpdate = true;
}

// ---- Where things stand. Bump-outs, corners and the bus are no place to park
const VAN = 4.7, fits = (x, side) => { for (let a = -3.2; a <= 3.4; a += .6) for (const z of [VAN - 1, VAN + 1]) if (!street.road(x + a, side * z) || street.free(x + a, side * z) < .1) return false; return side > 0 || x + 4 < -44.4 || x - 4 > -31.8; };
function park(x, z) { const side = z < 0 ? -1 : 1; x = Math.max(-80, Math.min(37, x)); for (let d = 0; d < 40; d += .25) for (const q of [x + d, x - d]) if (q > -81 && q < 38 && fits(q, side)) { van.position.set(q, -.1, side * VAN); pipes(); return; } }
function stand(x, z) { x = Math.max(-84, Math.min(42, x)); const side = z < 0 ? -1 : 1; let best = null; for (let r = 0; r < 6 && !best; r += .25) for (let t = 0; t < 6.28; t += .5) { const a = x + r * Math.cos(t), b = z + r * Math.sin(t); if (Math.abs(b) < 10 && street.free(a, b) > .28) { best = [a, b]; break; } } if (best) person.position.set(best[0], street.height(...best), best[1]); }
const PIPE = { bus: () => ({ min: [-31.9, .2, -4], max: [-31.3, .8, -3.4] }), van: () => { const { x, z } = van.position; return { min: [x + 3.1, .2, z - .05], max: [x + 3.7, .8, z + .55] }; }, traffic: () => ({ min: [-88, .02, -.1], max: [44, 1, 1.9] }) };
function pipes() { air.pipes(state.off ? [] : [PIPE[state.engine]()]); }

// ---- The panel: a dial to drag, a speed, an engine, and both sidewalks
const dial = ui.html('<div class="dial"><svg viewBox="-72 -72 144 144" role="slider" tabindex="0" aria-label="Where the wind comes from" aria-valuemin="0" aria-valuemax="359"></svg><p></p></div>'), svg = dial.querySelector('svg'), rad = Math.PI / 180, STREET = data.sectors[0].compass, most = Math.max(...data.sectors.map(s => s.share)), spot = (r, a) => `${(r * Math.sin(a * rad)).toFixed(1)} ${(-r * Math.cos(a * rad)).toFixed(1)}`;
svg.innerHTML = `<circle r="70" fill="#f0f0ee"/>${data.sectors.map(s => `<path d="M0 0L${spot(16 + 34 * s.share / most, s.compass - 10)}A60 60 0 0 1 ${spot(16 + 34 * s.share / most, s.compass + 10)}Z" fill="#c9d6ea"/>`).join('')}<path d="M${spot(56, STREET)}L${spot(56, STREET + 180)}" stroke="#111" stroke-width="9" opacity=".12" stroke-linecap="round"/>${[['N', 0], ['E', 90], ['S', 180], ['W', 270]].map(([t, a]) => { const [x, y] = spot(62, a).split(' '); return `<text x="${x}" y="${+y + 4}">${t}</text>`; }).join('')}<g class="hand"><path d="M0 -52L0 -8" stroke="#1f6bff" stroke-width="5" stroke-linecap="round"/><path d="M-10 -14L0 4L10 -14Z" fill="#1f6bff"/><circle cy="-52" r="12" fill="#1f6bff" stroke="#fff" stroke-width="3"/></g>`;
const POINTS = ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest'], from = () => POINTS[Math.round(state.compass / 45) % 8];
function turn(c) { state.compass = (c % 360 + 360) % 360; const t = (state.compass - STREET) / 22.5, s = data.sectors[(Math.round(t) % 16 + 16) % 16]; field.turn(t); svg.querySelector('.hand').setAttribute('transform', `rotate(${state.compass})`); svg.setAttribute('aria-valuenow', Math.round(state.compass)); svg.setAttribute('aria-valuetext', `From the ${from()}`); dial.querySelector('p').innerHTML = `<b>Wind from the ${from()}</b>Drag to turn it. ${phone ? '' : `At the airport it blows from around here ${Math.round(s.share * 100)}% of the time.`}`; settle = 0; }
let want = null, settle = 0; const aim = e => { const r = svg.getBoundingClientRect(); want = Math.atan2(e.clientX - r.left - r.width / 2, -(e.clientY - r.top - r.height / 2)) / rad; };
svg.onpointerdown = e => { svg.setPointerCapture(e.pointerId); aim(e); }; svg.onpointermove = e => { if (e.buttons) aim(e); }; svg.onkeydown = e => { const d = { ArrowRight: 5, ArrowUp: 5, ArrowLeft: -5, ArrowDown: -5 }[e.key]; if (d) { e.preventDefault(); turn(state.compass + d); street.redraw(); } };
state.off = false; const setSpeed = ui.slide('mph', 'Wind speed', { min: 5, max: 25, step: 1, value: 10, show: v => `${v} mph` }, () => { settle = Math.min(settle, 20); });
const setEngine = ui.choose('engine', [['van', 'Van'], ['bus', 'Bus'], ['traffic', 'Traffic']], () => { pipes(); settle = 0; labels(); });
const key = ui.button('Turn the engine off', () => { state.off = !state.off; key.textContent = state.off ? 'Turn the engine on' : 'Turn the engine off'; pipes(); settle = 0; read(); });
const bars = ui.html('<div class="bars"><div><span>Bus stop side</span><i><b></b></i></div><div><span>Other side</span><i><b></b></i></div></div>'), fill = [...bars.querySelectorAll('b')]; dial.after(bars); main.querySelector('.actions').before(dial);

// ---- What it all says
const tags = {}, tag = (k, at, text) => { if (!tags[k]) tags[k] = street.label(at, text); tags[k].at.set(...at); if (tags[k].e.textContent !== text) tags[k].e.textContent = text; }, sides = [data.walk.filter(c => c[1] < 0), data.walk.filter(c => c[1] >= 0)].map(l => l.map(([x, z]) => (z - Z0) * W + x - X0)); let moved = false;
function labels() { const p = person.position, v = van.position; if (state.claim) return tag('you', [p.x, p.y + 2.15, p.z], state.claim); tag('you', [p.x, p.y + 2.15, p.z], state.engine ? `You: ${word(here()).toLowerCase()}` : 'You'); if (state.engine === 'van' && !moved && !ui.isFilm) tag('van', [v.x, 3.05, v.z], 'Drag me'); else if (tags.van) { tags.van.e.remove(); tags.van.at.set(0, -50, 0); delete tags.van; } }
const here = () => air.near(person.position.x, person.position.z) * 1e6 / speed(), side = k => sides[k].reduce((s, i) => s + air.nose[i], 0) / sides[k].length * 1e6 / air.rate / speed();
const across = () => Math.sin((STREET - state.compass) * rad);                    // above 0 the wind comes over the bus stop side
function sentence() {
  if (state.off) return here() + side(0) + side(1) > 900 ? 'Engine off. Watch the air clear.' : 'Engine off, and the air is clear.';
  if (settle < 60) return 'The air is still settling…';
  const [a, b] = [side(0), side(1)], up = Math.abs(across()) < .3 ? null : across() > 0 ? 0 : 1, worse = a > b ? 0 : 1, r = Math.max(a, b) / Math.max(Math.min(a, b), 1), name = ['bus stop side', 'other side'];
  if (r < 1.5) return 'Both sidewalks get about the same.';
  if (up == null) return `The wind runs along the street. The ${name[worse]} gets more.`; const home = state.engine === 'traffic' ? null : state.engine === 'bus' || van.position.z < 0 ? 0 : 1;
  if (worse !== up) return `The wind carries more of it to the ${name[worse]}.`;
  return home === up ? `The wind comes over the ${name[up]}, but the exhaust stays there.` : `The wind comes over the ${name[up]}, and the exhaust rolls back to that side${home == null ? `: about ${Math.max(2, Math.round(r))} times as much` : ''}.`;
}
function read() { const v = [side(0), side(1)]; v.forEach((c, k) => { fill[k].style.width = `${Math.max(1.5, part(c * 2) * 100)}%`; }); const t = part(here()), c = blend([[255, 255, 255], ...PLUM.slice(1)], t); coat.color.setRGB(...c, THREE.SRGBColorSpace); ring.material.color.setRGB(...c, THREE.SRGBColorSpace); labels(); const s = sentence(); if (say.textContent !== s) say.textContent = s; }

// ---- Drag the van or the person. Anywhere else, the street turns as usual
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2(), plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), hit = new THREE.Vector3(); let held = null, grip = [0, 0];
const point = e => { const r = canvas.getBoundingClientRect(); mouse.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); ray.setFromCamera(mouse, camera); return ray.ray.intersectPlane(plane, hit); };
const near = (g, up, reach) => { const v = g.position.clone().setY(up).project(camera), r = canvas.getBoundingClientRect(); return Math.hypot((v.x - mouse.x) * r.width / 2, (v.y - mouse.y) * r.height / 2) < reach; };
const under = e => { point(e); const pad = e.pointerType === 'touch' ? 34 : 24; if (ray.intersectObject(person, true).length || near(person, 1, pad)) return person; if (ray.intersectObject(van, true).length || near(van, 1.2, pad)) return van; return null; };
main.addEventListener('pointerdown', e => { if (e.target !== canvas || !(held = under(e))) return; e.stopPropagation(); e.preventDefault(); canvas.setPointerCapture(e.pointerId); const p = point(e); grip = p ? [held.position.x - p.x, held.position.z - p.z] : [0, 0]; if (Math.hypot(...grip) > 4) grip = [0, 0]; canvas.style.cursor = 'grabbing'; }, true);
main.addEventListener('pointermove', e => { if (e.target !== canvas) return; if (!held) { if (!e.buttons) canvas.style.cursor = under(e) ? 'grab' : ''; return; } e.stopPropagation(); const p = point(e); if (!p || Math.abs(p.x - camera.position.x) > 90) return; if (held === van) { moved = true; if (state.engine !== 'van') setEngine('van'); park(p.x + grip[0], p.z); settle = 0; } else stand(p.x + grip[0], p.z + grip[1]); read(); street.redraw(); }, true);
for (const k of ['pointerup', 'pointercancel']) main.addEventListener(k, e => { if (!held) return; e.stopPropagation(); held = null; canvas.style.cursor = ''; }, true);
street.onClick((x, z) => { stand(x, z); read(); street.redraw(); });

// ---- Every frame
let beat = 0; function tick(dt) { if (want != null) { turn(want); want = null; } const m = dt * FAST * speed(); air.recall(state.off ? 15 : settle < 80 ? 28 : undefined); air.step(m);   // forget faster while the air is changing
  settle += m; trails.step(m); haze.draw(Math.min(1.8, Math.sqrt(4.5 / speed()))); beat += dt; if (beat > .12) { beat = 0; paint(); read(); } }
function warm(m = 260) { air.recall(); for (let i = 0; i < m; i += 4) air.step(4); settle = m; paint(); read(); haze.draw(Math.sqrt(4.5 / speed())); trails.warm(); }
park(-4, 1); stand(6, 7); turn(64); pipes(); warm(); if (phone) document.querySelector('aside').scrollTop = 0;
street.onFrame(dt => { if (ui.isFilm) return false; if (still) { if (want == null && settle > 200) return false; if (want != null) { turn(want); want = null; } warm(204); return; } tick(Math.min(dt, .05)); });
Object.assign(ui, { park, stand, turn, setSpeed, setEngine, warm, tick, key, air, field, van, person, side, here, trails }); window.air = ui;

// ---- The film
const arrow = (() => { const g = new THREE.Group(), m = new THREE.MeshBasicMaterial({ color: '#5fa8ff', toneMapped: false, transparent: true, opacity: .92 }), bar = new THREE.Mesh(new THREE.BoxGeometry(1.1, .3, 5), m), tip = new THREE.Mesh(new THREE.ConeGeometry(1.7, 2.6, 4).rotateY(Math.PI / 4).rotateX(Math.PI / 2).scale(1, .3, 1), m); tip.position.z = 4; g.add(bar, tip); g.renderOrder = 60; g.visible = false; scene.add(g); return g; })();
const point3 = (x, y, z) => { arrow.visible = true; arrow.position.set(x, y, z); const a = (STREET - state.compass) * rad; arrow.rotation.y = Math.atan2(-Math.cos(a), Math.sin(a)); };     // flies the way the wind blows, at roof height
let last = 0; const run = (u, t) => { for (let d = t - last; d > 1e-4; d -= .034) tick(Math.min(d, .034)); last = t; };
const set = o => () => { last = 0; state.claim = o.claim; arrow.visible = false; van.visible = o.engine !== 'traffic'; state.off = false; setSpeed(10); if (o.van) park(...o.van); if (o.you) stand(...o.you); turn(o.wind); air.clear(); setEngine(o.engine ?? 'van'); if (o.warm) warm(o.warm); else { paint(); read(); trails.warm(); } if (o.arrow) point3(...o.arrow); };
const corner = { eye: [[17.6, 3.6, -6.9], [16.2, 3.4, -6.7]], look: [[0, 1.5, 4.2], [0, 1.5, 3.4]] }, home = { van: [-4, 1], you: [6, 7] };
ui.ready([
  { s: 4.6, ...corner, caption: 'A van idles on Elm Street. You can’t see what you’re breathing.', start: () => { set({ ...home, wind: 64 })(); }, at: run },
  { s: 4.6, eye: [[16.2, 3.4, -6.7], [12.5, 3.1, -4.6]], look: [[0, 1.5, 3.4], [0, 1.4, 3.6]], caption: 'So I put real wind physics on the real street. Purple is where people breathe it.', badge: 'Wind from the northeast', start: () => { set({ ...home, wind: 64, warm: 240 })(); }, at: run },
  { s: 5.6, eye: [[12.5, 4.1, -4.6], [15.5, 5.6, -4.6]], look: [[0, 1.2, 3.4], [0, .8, 1.4]], caption: 'Turn the wind, and it goes somewhere else.', badge: 'Wind from the southwest', start: () => { last = 0; arrow.visible = false; }, at: (u, t) => { const q = Math.min(1, t / 2), to = 64 + 180 * q * q * (3 - 2 * q); if (state.compass !== to) turn(to); run(u, t * 2.6); } },
  { s: 6, eye: [[34, 19, 1.5], [30, 21, .5]], look: [[8, 0, 0], [7, 0, -.3]], caption: 'With traffic, the side the wind comes from gets more. It rolls over the roofs and brings the exhaust back.', badge: 'Wind from the west', start: () => { set({ engine: 'traffic', wind: data.sectors[13].compass, warm: 300, you: [3.5, -7], claim: 'This side: several times as much' })(); }, at: (u, t) => { point3(6, 9.5, -4 + 6 * (t % 2 / 2)); run(u, t); } },
  { s: 4.8, ...corner, caption: 'Or turn the key.', badge: 'Engine off, sped up', start: () => { set({ ...home, wind: 64, warm: 240 })(); state.off = true; pipes(); }, at: (u, t) => run(u, t * 5) },
]);
