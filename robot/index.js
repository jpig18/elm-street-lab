// A robot that learned in a flat world delivers there, and then on Elm Street next to one that learned with real curbs.
// The deliveries were driven in MuJoCo (src/drive.py). When you click, the same two policies drive live here, in the light simulator they learned in.
import { shell, load } from '../common/shell.js';

const bin = async f => new Int16Array(await (await fetch(f)).arrayBuffer());
const [data, paths, weights, buildings] = await Promise.all([load('results/page.json'), bin('results/paths.bin'), bin('results/policies.bin'), load('../common/data/buildings.json')]);
const NAME = { flat: 'Learned in the flat world', plain: 'Learned in the flat world', street: 'Learned with real curbs' }, COLOR = { plain: '#ff5a1f', street: '#1769ff' }, SHORT = { flat: 'Learned here', plain: 'Learned flat', street: 'Learned curbs' }, WHO = ['plain', 'street'];
const ui = await shell({
  title: 'Delivery Robot RL on a Real-World Mesh', lead: 'A delivery robot learns to drive in simulation. Then it meets a 3D mesh of a real street.',
  note: 'A simulation, not a road test, at 3 times real speed. Every robot is tested on a part of the street it never practiced on. <a href="https://github.com/jpig18/elm-street-lab/tree/main/robot">How it works</a>', eye: [-46, 4.6, 1.5], look: [-37, .4, -5.5],
});
const { street, say } = ui, { THREE, scene } = street;

// ---- The robot: a cooler on six wheels, merged into one shape so hundreds can drive at once
function body(color) {
  const parts = [], add = (g, c, x, y, z, turn = 0) => { g = g.index ? g.toNonIndexed() : g; if (turn) g.rotateX(turn); g.translate(x, y, z); parts.push([g, new THREE.Color(c)]); };
  const slab = (x, y, z, r) => { const s = new THREE.Shape(), a = x / 2, b = y / 2; s.moveTo(-a + r, -b); s.lineTo(a - r, -b); s.quadraticCurveTo(a, -b, a, -b + r); s.lineTo(a, b - r); s.quadraticCurveTo(a, b, a - r, b); s.lineTo(-a + r, b); s.quadraticCurveTo(-a, b, -a, b - r); s.lineTo(-a, -b + r); s.quadraticCurveTo(-a, -b, -a + r, -b); const g = new THREE.ExtrudeGeometry(s, { depth: z - .06, bevelSize: .03, bevelThickness: .03, bevelSegments: 3 }); g.translate(0, 0, -(z - .06) / 2); return g; };
  add(slab(.72, .3, .5, .09), color, 0, .38, 0); add(slab(.66, .05, .46, .02), '#15171a', 0, .58, 0); add(slab(.74, .06, .52, .02), '#f4f5f6', 0, .27, 0); add(new THREE.CylinderGeometry(.075, .075, .09, 16), '#15171a', .16, .66, 0); add(slab(.03, .12, .34, .01), '#15171a', .375, .42, 0);
  for (const z of [-.12, .12]) add(new THREE.SphereGeometry(.028, 10, 8), '#ffffff', .395, .42, z);
  for (const x of [-.25, 0, .25]) for (const z of [-.29, .29]) { add(new THREE.CylinderGeometry(.12, .12, .09, 18), '#15171a', x, .12, z, Math.PI / 2); add(new THREE.CylinderGeometry(.05, .05, .1, 10), '#c9ccd1', x, .12, z, Math.PI / 2); }
  add(new THREE.CylinderGeometry(.008, .008, .62, 6), '#c9ccd1', -.3, .87, .17); add(new THREE.BoxGeometry(.2, .13, .012), color, -.41, 1.11, .17);
  const n = parts.reduce((a, [g]) => a + g.attributes.position.count, 0), p = new Float32Array(n * 3), q = new Float32Array(n * 3), c = new Float32Array(n * 3); let i = 0;
  for (const [g, k] of parts) { p.set(g.attributes.position.array, i * 3); q.set(g.attributes.normal.array, i * 3); for (let j = 0; j < g.attributes.position.count; j++) k.toArray(c, (i + j) * 3); i += g.attributes.position.count; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(q, 3)); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); return g;
}
const MAX = data.deliveries.length, fleet = {}, M = new THREE.Matrix4(), Q = new THREE.Quaternion(), EU = new THREE.Euler(), P = new THREE.Vector3(), S = new THREE.Vector3();
for (const who of WHO) { const m = fleet[who] = new THREE.InstancedMesh(body(COLOR[who]), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .42 }), MAX); m.count = 0; m.frustumCulled = false; m.layers.enable(3); scene.add(m); }

// ---- Paths. A run is one robot's drive: { who, end, d: delivery, p: Float32Array of x, z, height, turn, pitch, roll }
const unpack = (at, n) => { const p = new Float32Array(n * 6); for (let i = 0; i < n * 6; i++) p[i] = paths[at * 6 + i] / (i % 6 < 3 ? 100 : 1e4); return p; };
const runs = data.runs.map(([who, d, end, at, n]) => ({ who, d, end, dt: data.dt, p: unpack(at, n) }));
const late = (r, n) => { const p = new Float32Array(r.p.length + n * 6); for (let i = 0; i < n; i++) p.set(r.p.subarray(0, 6), i * 6); p.set(r.p, n * 6); return { ...r, p, hold: n * r.dt }; };                  // leaves a moment later, so two robots don't start inside each other
const long = r => (r.p.length / 6 - 1) * r.dt, turn = (a, b, f) => a + Math.atan2(Math.sin(b - a), Math.cos(b - a)) * f;
function pose(r, t) { const n = r.p.length / 6, u = Math.max(0, Math.min(n - 1, t / r.dt)), i = Math.min(n - 2, u | 0), f = n < 2 ? 0 : u - i, a = Math.max(0, i) * 6, b = Math.min(n - 1, i + 1) * 6, p = r.p, m = k => p[a + k] + (p[b + k] - p[a + k]) * f; return { x: m(0), z: m(1), y: m(2), yaw: turn(p[a + 3], p[b + 3], f), pitch: m(4), roll: m(5) }; }
let showing = [], clock = 0, speed = 3, playing = true;
function draw() {
  const n = { plain: 0, street: 0 };
  for (const r of showing) {
    const t = clock - (r.wait ?? 0); if (t < (r.hold ?? 0)) continue; const q = pose(r, t), over = t - long(r); let s = ui.state.show === 'all' ? 1.7 : 1; if (r.fade && r.end === 'arrived') s *= Math.max(0, 1 - Math.max(0, over - 1) / 2); if (s <= 0) continue; r.at = q;
    EU.set(q.roll, q.yaw, -q.pitch, 'YZX'); M.compose(P.set(q.x, q.y + (plainWorld.visible ? 0 : .005), q.z), Q.setFromEuler(EU), S.setScalar(s)); { const w = r.who === 'street' ? 'street' : 'plain'; fleet[w].setMatrixAt(n[w]++, M); };
  }
  for (const who of WHO) { fleet[who].count = n[who]; fleet[who].instanceMatrix.needsUpdate = true; }
}

// ---- The flat world: outlines raised to one height, boxes on a flat floor
let boxes; const plainWorld = new THREE.Group(); plainWorld.visible = false; scene.add(plainWorld); const real = scene.children.filter(o => o.isMesh && o !== plainWorld && !Object.values(fleet).includes(o) && o.geometry.type !== 'SphereGeometry');
{ const mat = c => new THREE.MeshStandardMaterial({ color: c, roughness: 1 }), put = (g, m) => { const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; plainWorld.add(o); return o; }, wall = mat('#b9b6ae'), box = mat('#565d69');
  const floor = put(new THREE.PlaneGeometry(400, 300), mat('#cfccc4')); floor.rotation.x = -Math.PI / 2; floor.position.y = -.01; const grid = new THREE.GridHelper(200, 100, '#a9a69f', '#bbb8b0'); grid.position.y = .004; plainWorld.add(grid);
  for (const b of buildings) if (b.ring.some(([x, y]) => Math.abs(x + 22) < 130 && Math.abs(y) < 60)) { const s = new THREE.Shape(b.ring.map(p => new THREE.Vector2(...p))); s.holes = b.holes.map(h => new THREE.Path(h.map(p => new THREE.Vector2(...p)))); const m = put(new THREE.ExtrudeGeometry(s, { depth: Math.max(3, b.top - b.foot), bevelEnabled: false }), wall); m.rotation.x = -Math.PI / 2; }
  boxes = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), box, Math.max(...data.boxes.map(b => b.length))); boxes.frustumCulled = false; plainWorld.add(boxes); }
function layout(k) { const b = data.boxes[k]; b.forEach(([x, z, a, c], i) => boxes.setMatrixAt(i, M.makeScale(a * 2, .9, c * 2).setPosition(x, .45, z))); boxes.count = b.length; boxes.instanceMatrix.needsUpdate = true; if (plainWorld.visible) sun.shadow.needsUpdate = true; }
const sun = scene.children.find(o => o.isDirectionalLight);
function world(plain) { if (plainWorld.visible === plain) return; plainWorld.visible = plain; for (const o of real) o.visible = !plain; sun.shadow.needsUpdate = true; street.redraw(); }

// ---- The live robot: the same sensors, the same policy and the same light simulator as src/env.py
const D = (x, z) => Math.max(0, street.free(x, z) - .03), G = street.height, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), RINGS = [.5, .8, 1.2, 1.7, 2.4], MIDDLE = data.middle;
function net(name, o) {                                                 // three layers: 92 numbers in, speed and turn out
  const L = data.nets[name]; for (let i = 0; i < 6; i += 2) { const [at, rows, cols, k] = L[i], [bias, , scale] = L[i + 1], y = new Float64Array(rows); for (let r = 0; r < rows; r++) { let s = weights[bias + r] * scale; for (let c = 0, w = at + r * cols; c < cols; c++) s += weights[w + c] * k * o[c]; y[r] = i < 4 ? Math.tanh(s) : clamp(s, -1, 1); } o = y; }
  return o;
}
function sense(s, route) {
  const o = [], { x, z, th } = s; for (let k = 0; k < 36; k++) { const a = th + Math.PI * k / 18, c = Math.cos(a), q = Math.sin(a); let d = 0; for (let i = 0; i < 40; i++) { const f = D(x + c * d, z + q * d); if (f < .03) break; d += Math.max(f - .02, .02); if (d >= 6) { d = 6; break; } } o.push(d / 6); }
  const h = G(x, z); for (const r of RINGS) for (let p = -4; p <= 4; p++) { const a = th + p * Math.PI / 8; o.push(clamp((G(x + Math.cos(a) * r, z + Math.sin(a) * r) - h) * 5, -1.5, 1.5)); }
  for (const go of [0, 3]) { const [a, b] = along(route, s.goal + go), dx = a - x, dz = b - z, t = Math.atan2(dz, dx) - th; o.push(Math.min(Math.hypot(dx, dz), 8) / 4, Math.cos(t), Math.sin(t)); }
  o.push(Math.min(route.long - s.goal, 10) / 5, s.v / 1.5, s.w / 1.5, s.a, s.b); return o;
}
function along(r, d) { d = clamp(d, 0, r.long); let i = 0; while (i < r.length - 2 && r.sum[i + 1] < d) i++; const f = (d - r.sum[i]) / Math.max(1e-6, r.sum[i + 1] - r.sum[i]); return [r[i][0] + (r[i + 1][0] - r[i][0]) * f, r[i][1] + (r[i + 1][1] - r[i][1]) * f]; }
const measure = r => { r.sum = [0]; for (let i = 1; i < r.length; i++) r.sum.push(r.sum[i - 1] + Math.hypot(r[i][0] - r[i - 1][0], r[i][1] - r[i - 1][1])); r.long = r.sum.at(-1); return r; };
const middle = (x, s) => { const u = clamp(x + 90, 0, 135.99), i = u | 0, m = MIDDLE[s]; return m[i] + (m[i + 1] - m[i]) * (u - i); };
let reach;                                                              // squares of 25 cm a robot can get to from a door, so nobody sends one into a fenced patio
const square = (x, z) => Math.round((x + 90) * 4) * 128 + Math.round((z + 16) * 4);
function reachable(x, z) {
  if (!reach) { reach = new Set(); const todo = data.deliveries.slice(0, 1).map(d => square(...d.a)); todo.forEach(c => reach.add(c)); while (todo.length) { const c = todo.pop(); for (const n of [c - 128, c + 128, c - 1, c + 1]) { const u = (n >> 7) / 4 - 90, v = (n & 127) / 4 - 16; if (!reach.has(n) && Math.abs(u) < 88 && Math.abs(v) < 15 && street.free(u, v) >= .45) { reach.add(n); todo.push(n); } } } }
  return reach.has(square(x, z));
}
function directions(a, b) {                                              // the middle of the sidewalk, and over the road at a crosswalk
  const s = Math.sign(a[1]), t = Math.sign(b[1]), walk = (u, v, k) => { const n = Math.max(1, Math.round(Math.abs(v - u) / 2)); return Array.from({ length: n + 1 }, (_, i) => { const x = u + (v - u) * i / n; return [x, middle(x, k)]; }); }, all = s === t ? [[a, ...walk(a[0], b[0], s), b]] : data.crossings.map(c => [a, ...walk(a[0], c, s), ...walk(c, b[0], t), b]);
  return all.map(r => measure(r.filter((p, i) => !i || Math.hypot(p[0] - r[i - 1][0], p[1] - r[i - 1][1]) > .05))).sort((p, q) => p.long - q.long)[0];
}
const hits = (x, z, th) => { const c = Math.cos(th), s = Math.sin(th); if (D(x + .04 * c, z + .04 * s) < .335 || D(x - .04 * c, z - .04 * s) < .335) return true; for (const a of [-.37, .37]) for (const b of [-.335, .335]) if (D(x + a * c - b * s, z + a * s + b * c) < .02) return true; return false; };
const WX = [-.25, 0, .25, -.25, 0, .25], WZ = [-.29, -.29, -.29, .29, .29, .29];
function drive(who, route, th = Math.atan2(route[1][1] - route[0][1], route[1][0] - route[0][0])) {
  const s = { x: route[0][0], z: route[0][1], th, v: 0, w: 0, a: 0, b: 0, goal: 0 }, out = []; let still = 0, ax = s.x, az = s.z, end = 'late';
  const note = () => { const c = Math.cos(s.th), q = Math.sin(s.th), h = WX.map((a, i) => G(s.x + a * c - WZ[i] * q, s.z + a * q + WZ[i] * c)); out.push(s.x, s.z, (h[0] + h[1] + h[2] + h[3] + h[4] + h[5]) / 6, -s.th, Math.atan((h[0] + h[3] - h[2] - h[5]) / 1), Math.atan((h[0] + h[1] + h[2] - h[3] - h[4] - h[5]) / 1.74)); };
  const lead = () => { while (s.goal < route.long) { const [a, b] = along(route, s.goal); if (Math.hypot(a - s.x, b - s.z) > 3) break; s.goal = Math.min(route.long, s.goal + .1); } }; lead(); note();
  for (let k = 0; k < (60 + 2 * route.long) / .2; k++) {
    const [a, b] = net(`${who}_${s.x < data.split ? 'east' : 'west'}`, sense(s, route)); s.a = a; s.b = b; const tv = -.5 + (a + 1), tw = b * 1.5; let hit = false;      // on each half, the policy that learned on the other one
    for (let i = 0; i < 4 && !hit; i++) {
      s.v += clamp(tv - s.v, -.15, .075); s.w += clamp(tw - s.w, -.3, .3); const t2 = s.th + s.w * .05, nx = s.x + Math.cos(s.th) * s.v * .05, nz = s.z + Math.sin(s.th) * s.v * .05, c = Math.cos(s.th), q = Math.sin(s.th), c2 = Math.cos(t2), q2 = Math.sin(t2); let stop = false;
      for (let j = 0; j < 6 && !stop; j++) { const px = s.x + WX[j] * c - WZ[j] * q, pz = s.z + WX[j] * q + WZ[j] * c, qx = nx + WX[j] * c2 - WZ[j] * q2, qz = nz + WX[j] * q2 + WZ[j] * c2, L = Math.hypot(qx - px, qz - pz); if (L > 1e-5 && G(px + (qx - px) / L * .14, pz + (qz - pz) / L * .14) - G(px, pz) > .11) stop = true; }
      if (stop) s.v = s.w = 0; else { s.x = nx; s.z = nz; s.th = t2; } hit = hits(s.x, s.z, s.th);
    }
    lead(); note(); const g = route.at(-1); if (Math.hypot(s.x - ax, s.z - az) > .5) { ax = s.x; az = s.z; still = 0; } else still++;
    if (Math.hypot(g[0] - s.x, g[1] - s.z) < .5) { end = 'arrived'; break; } if (hit) { end = 'hit'; break; } if (still * .2 >= 15) { end = 'stuck'; break; }
  }
  return { who, end, dt: .2, p: new Float32Array(out), live: true };
}

// ---- What is on screen
const SAID = { arrived: 'Arrived', hit: 'Hit something', stuck: 'Stuck', tipped: 'Tipped over', late: 'Ran out of time' }, score = document.createElement('div'); score.className = 'score';
score.innerHTML = [['flat', 'in the flat world'], ['plain', 'on the real street'], ['street', 'after learning on real curbs']].map(([w, t]) => `<div class="${w}"><b>${data.average[w]}%</b><span>${t}</span></div>`).join('');
const cell = w => score.querySelector('.' + w), here = () => ui.state.place === 'flat' ? ['flat'] : WHO, half = MAX / 2, LAYOUT = d => d % half % data.boxes.length; let tags = {}, trail = {}, current = 0, told = false, round = 0;
function tag(who, text) { let t = tags[who]; if (!t) { t = tags[who] = street.label([0, 0, 0], ''); Object.assign(t.e.style, { background: who === 'street' ? COLOR.street : '#d9480f', color: '#fff' }); } if (t.e.textContent !== text) t.e.textContent = text; return t; }
function clear() { street.clear(); tags = {}; trail = {}; }
function route(r) { clear(); street.line(r, { color: ui.state.place === 'flat' ? '#6b7280' : '#ffffff', width: .16, alpha: .55 }); const g = r.at(-1); street.line(Array.from({ length: 33 }, (_, i) => [g[0] + .5 * Math.cos(i * Math.PI / 16), g[1] + .5 * Math.sin(i * Math.PI / 16)]), { color: '#0aa37f', width: .1, order: 4 }); street.label([g[0], street.height(...g) + .15, g[1]], 'Deliver here'); }
function trails() { for (const r of showing) { const pts = []; for (let i = 0; i < r.p.length; i += 6) pts.push([r.p[i], r.p[i + 1]]); if (pts.length > 1) { const m = street.line(pts, { color: COLOR[r.who === 'street' ? 'street' : 'plain'], width: .13, order: 5, alpha: .9 }); trail[r.who] = [m, pts.length]; m.geometry.setDrawRange(0, 0); } } }
function start(text) { chase = true; cam = null; clock = 0; told = false; playing = true; say.textContent = text; }
function race(i) { current = i; const q = data.deliveries[i], w = here(); world(w[0] === 'flat'); layout(LAYOUT(i)); showing = w.map(k => runs.find(r => r.d === i && r.who === k)).map(r => r.who === 'street' ? late(r, 6) : r); route(q.route); trails(); start(w[0] === 'flat' ? 'Flat ground, building outlines and boxes in random places. This is where it learned.' : 'Same door, same directions. Now with curbs, ramps, poles, planters and benches.'); }
function all() { const w = here(), flat = w[0] === 'flat', k = round++ % data.boxes.length; clear(); world(flat); layout(k); showing = runs.filter(r => w.includes(r.who) && (!flat || LAYOUT(r.d) === k)).map(r => ({ ...r, fade: true, wait: (r.d * 79 % MAX) / MAX * 25 })); start(flat ? 'Twenty deliveries in one flat test world. Robots are drawn larger than life.' : `The same ${MAX} deliveries for both robots. The ones that stop have failed. Robots are drawn larger than life.`); }

const again = ui.button('Another delivery', () => show(true)), setPlace = ui.choose('place', [['flat', 'Flat world'], ['street', 'Real street in 3D']], () => ui.state.show && show(), 'street'), setShow = ui.choose('show', [['race', 'One delivery'], ['all', 'All of them']], () => show());
ui.dots(WHO.map(w => [COLOR[w], NAME[w]])); say.before(score); if (ui.isFilm) ui.main.append(score);
const telling = data.deliveries.map((q, i) => i).filter(i => { const e = Object.fromEntries(runs.filter(r => r.d === i).map(r => [r.who, r.end])); return e.flat === 'arrived' && e.plain !== 'arrived' && e.street === 'arrived'; });
function show(step) {
  again.style.display = ui.state.show === 'race' ? '' : 'none'; if (ui.state.show === 'race') { ui.land(); if (step) current = (current + 37) % MAX; race(current); } else { all(); ui.fly([-97, 34, 0], [-38, -4, 0]); }
}
street.onClick((x, z) => {
  if (ui.state.show !== 'race') setShow('race'); if (ui.state.place === 'flat') setPlace('street'); if (Math.abs(x) > 86) return; if (street.road(x, z)) { say.textContent = 'That is the road. Pick a spot on a sidewalk.'; return; } const ring = [0, .4, .8, 1.2, 1.6, 2, 2.5].flatMap(q => Array.from({ length: 16 }, (_, i) => [x + q * Math.cos(i * Math.PI / 8), z + q * Math.sin(i * Math.PI / 8)])).find(p => street.free(...p) >= .55 && !street.road(...p) && reachable(...p)); if (ring) [x, z] = ring; else { say.textContent = 'The robot can\'t fit there. Pick a spot with more room.'; return; }
  const from = showing.find(r => r.who === 'street')?.at ?? { x: -37, z: -7.4 }, near = [clamp(from.x, -84, 42), from.z], a = street.free(...near) < .5 || street.road(...near) ? data.deliveries[current].a : near, r = directions(a, [x, z]); if (r.long < 2) return;
  showing = WHO.map(w => drive(w, r)).map(q => q.who === 'street' ? late(q, 12) : q); route(r); trails(); const c = cam; start('Both robots are driving live now, on what they learned.'); cam = c;
});
// The camera rides behind whichever robot is still going, until you take over
let chase = true, cam = null; const idle = r => r.end === 'stuck' ? long(r) - 13.5 : long(r);
const smooth = (r, t, w = 1.6) => { let x = 0, z = 0; for (let i = -4; i <= 4; i++) { const q = pose(r, t + i * w / 4); x += q.x / 9; z += q.z / 9; } return [x, z]; };
function ride(dt) {
  const r = showing.find(q => clock < idle(q)) ?? showing.at(-1), t = Math.max(0, Math.min(clock, idle(r))), [x, z] = smooth(r, t), [a, b] = smooth(r, Math.max(0, t - 3), 3), [c, d] = smooth(r, Math.min(idle(r), t + 5), 3), l = Math.hypot(c - a, d - b); if (l < .3 && cam) return ui.fly(...cam);
  const u = (c - a) / (l || 1), v = (d - b) / (l || 1), eye = [x - u * 4.4, innerWidth < 700 ? 2.7 : 2.2, clamp(z - v * 4.4 - Math.sign(z) * 1.3, -6.6, 6.6)], look = [x + u * 1.5, innerWidth < 700 ? -1.1 : .5, z + v * 1.5], f = cam ? 1 - Math.exp(-dt * 1.8) : 1;
  cam = cam ? cam.map((p, k) => p.map((q, i) => q + ((k ? look : eye)[i] - q) * f)) : [eye, look]; ui.fly(...cam);
}
const canvas = document.querySelector('canvas'); canvas.addEventListener('pointermove', e => { if (e.buttons && chase && ui.state.show === 'race' && Math.hypot(e.movementX, e.movementY) > 2) release(); }); canvas.addEventListener('wheel', () => chase && ui.state.show === 'race' && release(), { passive: true });
function release() { chase = false; if (cam) street.view(...cam); ui.land(); }
function tick(dt) {
  clock += dt * speed; draw();
  if (ui.state.show === 'race') {
    let x = 0, z = 0, n = 0, over = true; const done = showing.every(q => clock >= long(q));
    for (const r of showing) { if (!r.at) continue; const t = clock - idle(r); tag(r.who, t >= 0 ? SAID[r.end] : SHORT[r.who]).at.set(r.at.x, r.at.y + (r.who === 'street' ? 1.4 : 1.75), r.at.z); if (clock < long(r)) over = false; const w = done || t < 0 ? 1 : .05; x += r.at.x * w; z += r.at.z * w; n += w; const [m, k] = trail[r.who] ?? []; if (m) m.geometry.setDrawRange(0, Math.max(0, Math.min(k - 1, clock / r.dt | 0)) * 6); }
    if (n) street.follow(x / n, .4, z / n); if (chase && !ui.isFilm) ride(dt); if (over && !told) { told = true; say.textContent = showing.map(r => `${NAME[r.who]}: ${SAID[r.end].toLowerCase()}.`).join(' ') + (showing[0].live ? ' Click somewhere else to go again.' : ui.state.place === 'flat' ? ' Now try the real street.' : ' Click any sidewalk to send them there.'); }
  } else if (clock > Math.max(...showing.map(r => r.wait + long(r))) + 6 && !ui.isFilm) all();
}
street.onFrame(dt => { if (ui.isFilm) return false; tick(playing ? dt : 0); });
window.lab = { check() { const ok = data.deliveries.filter(d => reachable(...d.a) && reachable(...d.b)).length; document.title = `${ok} of ${data.deliveries.length}, ${reach.size} squares`; say.textContent = document.title; }, freeze(c) { playing = chase = false; cam = c; ui.fly(...c); }, show: setShow, place: setPlace, race, all, data, runs, telling, drive, directions, tick, set clock(v) { clock = v; }, get clock() { return clock; }, get showing() { return showing; }, street, ui, cell };
current = data.pick ?? telling[0] ?? 0; show();

// ---- The film: the flat world, the real street, the curb, and the robot that has met one before
const run = who => runs.find(r => r.d === current && r.who === who);
const behind = (r, t, back, up, side) => { const [x, z] = smooth(r, t), [a, b] = smooth(r, t - 4, 3), [c, d] = smooth(r, t + 3, 3), l = Math.hypot(c - a, d - b) || 1, ux = (c - a) / l, uz = (d - b) / l; ui.fly([x - ux * back - uz * side, up, z - uz * back + ux * side], [x + ux * 1.2, .45, z + uz * 1.2]); };
const still = [[0, 5, 0], [1, 0, 0]], A = data.average, play = t => { clock = t; tick(0); score.classList.toggle('off', ui.state.show !== 'all' || ui.state.place === 'flat'); }, film = data.film;
const scene2 = (place, show, i) => () => { ui.state.place = place; if (i != null) current = i; round = film.layout; setShow(show); };
ui.ready(ui.isFilm ? [                                                 // the numbers stay hidden until the last shot
  { s: 4.5, ...film.flat, caption: 'This delivery robot learned in a flat, simple world.', start: scene2('flat', 'all'), at(u, t) { showing.forEach(r => { r.wait = 0; }); play(1 + t * 1.8); } },
  { s: 4, eye: still, look: still, caption: `There, it finishes ${A.flat} of 100 deliveries.`, start: scene2('flat', 'race', film.easy), at(u, t) { const r = run('flat'), k = Math.max(0, long(r) - 8.5) + t * 2.2; play(k); behind(r, Math.min(k, long(r) - 1), 3.6, 1.9, -.9); } },
  { s: 5.5, ...film.stuck, caption: `On a real street, only ${A.plain}. This time it can't get back up the curb.`, start: scene2('street', 'race', data.pick), at(u, t) { play(film.stuck.from + t * film.stuck.speed); } },
  { s: 5.5, ...film.ramp, caption: 'This one practiced with real curbs. It takes the ramp.', start: scene2('street', 'race', data.pick), at(u, t) { play(film.ramp.from + t * film.ramp.speed); } },
  { s: 5, eye: [[-92, 27, 0], [-80, 21, 0]], look: [[-40, -3, 0], [-30, -3, 0]], caption: `It finishes ${A.street} of 100.`, start: scene2('street', 'all'), at(u, t) { play(6 + t * 5); } },
] : []);
