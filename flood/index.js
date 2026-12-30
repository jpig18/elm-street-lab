// Rain on Davis Square, twice. The water was simulated in ANUGA (src/simulate.py). This page only draws it.
import { Block, loadBlock, openStreet } from 'https://openstreet3d.org/lib/openstreet3d.js';
import { shell, load } from '../common/shell.js';

const NAMES = { map10: 'National map', map1: 'Federal 1 m map', scan: 'LiDAR scan' };
const phone = innerWidth < 700, film = new URLSearchParams(location.search).has('film');
const info = await load('results/water.json'), { n, step, side, grounds, minutes } = info, N = n * n, T = minutes.length;
const water = fetch('results/water.bin.gz').then(async r => { if (!r.ok) throw Error('The water did not load.'); return new Uint8Array(await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); });

const data = await water, ground = new Int16Array(data.buffer, 0, N), kind = data.subarray(N * 2, N * 3), top = g => data.subarray(N * (3 + g), N * (4 + g)), at = (g, t) => data.subarray(N * (3 + grounds.length + g * T + t), N * (4 + grounds.length + g * T + t));
const cell = (x, y) => { const i = Math.floor((x + side) / step), j = Math.floor((y + side) / step); return i < 0 || j < 0 || i >= n || j >= n ? -1 : j * n + i; };

// The scan without the trees, traffic and shop interiors, so the ground can be seen.
async function clear() {
  const all = await loadBlock('davis-square', { max: phone ? 9e5 : 2e6 }), keep = [];
  for (let i = 0; i < all.count; i++) {
    const x = all.xyz[i * 3], y = all.xyz[i * 3 + 1], c = cell(x, y), k = all.kind[i]; if (c < 0 || x * x + y * y > side * side || k === 16) continue; const up = all.xyz[i * 3 + 2] - ground[c] / 1000, f = kind[c];
    if (k !== 1 ? abs(up) < .3 : f & 8 ? up > .1 : (f & 3) === 1 ? false : up < 2.4 && up > .1) keep.push(i);
  }
  const xyz = new Float32Array(keep.length * 3), rgb = new Uint8Array(keep.length * 3), type = new Uint8Array(keep.length); keep.forEach((i, m) => { type[m] = all.kind[i]; for (let a = 0; a < 3; a++) { xyz[m * 3 + a] = all.xyz[i * 3 + a]; rgb[m * 3 + a] = all.rgb[i * 3 + a]; } });
  return new Block({ info: { ...all.info, points: keep.length }, xyz, rgb, kind: type });
}
const { abs } = Math;
const ui = await shell({
  title: 'Making Flood Detection Maps From 2 cm Accuracy Point Clouds', lead: 'The same cloudburst, twice: on the national elevation map, with a height every 10 metres, and on a LiDAR point cloud that can see the curbs.',
  note: 'A simulation, not a measurement or a forecast. Storm drains are left out in every version. Trees and traffic are hidden so you can see the ground. <a href="https://github.com/jpig18/elm-street-lab/tree/main/flood">How it works</a>. Water: <a href="https://github.com/anuga-community/anuga_core">ANUGA</a>.',
  open: async canvas => openStreet(canvas, { block: await clear(), target: 0, size: .8, fov: 40 }),
});
if (!new URLSearchParams(location.search).has('film')) document.querySelector('main').append(Object.assign(document.createElement('div'), { id: 'lidar', textContent: 'LiDAR point cloud of Davis Square' }));
const { street, state } = ui, { THREE, scene, camera, renderer, block, points } = street, night = points.material.uniforms.night;
night.value = .5; points.material.uniforms.lift.value = .86; points.material.vertexShader = points.material.vertexShader.replace('1.2,14.', '1.2,9.');                                     // an overcast evening

// ---- The water: a sheet a few centimetres above the scanned ground, as deep as the simulation says at every pixel.
const depth = new Uint16Array(N * 2), half = THREE.DataUtils.toHalfFloat, HALF = Float32Array.from({ length: 256 }, (_, v) => half(v * .002)), depths = new THREE.DataTexture(depth, n, n, THREE.RGFormat, THREE.HalfFloatType); depths.minFilter = depths.magFilter = THREE.LinearFilter;
const flags = new Uint8Array(N * 4), marks = new THREE.DataTexture(flags, n, n); marks.minFilter = marks.magFilter = THREE.LinearFilter;
const mirror = new THREE.WebGLRenderTarget(8, 8, { samples: 0 }), u = { depths: { value: depths }, marks: { value: marks }, mirror: { value: mirror.texture }, size: { value: new THREE.Vector2() }, time: { value: 0 }, rain: { value: 0 }, split: { value: -1 }, blend: { value: 1 }, gap: { value: 0 }, side: { value: side }, night };
const pos = new Float32Array(N * 3), index = []; for (let c = 0; c < N; c++) { const i = c % n, j = Math.floor(c / n); pos.set([(i + .5) * step - side, (j + .5) * step - side, ground[c] / 1000], c * 3); if (i < n - 1 && j < n - 1 && kind[c] && kind[c + 1] && kind[c + n] && kind[c + n + 1]) index.push(c, c + 1, c + n + 1, c, c + n + 1, c + n); }
const shape = new THREE.BufferGeometry(); shape.setAttribute('position', new THREE.BufferAttribute(pos, 3)); shape.setIndex(index);
const sheet = new THREE.Mesh(shape, new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthWrite: false, side: THREE.DoubleSide,
  vertexShader: `varying vec3 p;uniform sampler2D depths;uniform float side;
    void main(){p=position;vec2 d=texture2D(depths,(p.xy+side)/(2.*side)).rg;p.z+=max(d.r,d.g)+.02;vec4 m=modelViewMatrix*vec4(p,1.);m.xyz*=1.-min(.02,.22/-m.z);gl_Position=projectionMatrix*m;}`,
  fragmentShader: `varying vec3 p;uniform sampler2D depths,marks,mirror;uniform vec2 size;uniform float time,rain,split,blend,gap,side,night;
    float h(vec2 q){return fract(sin(dot(q,vec2(127.1,311.7)))*43758.5453);}
    float s(vec2 q){vec2 i=floor(q),f=fract(q);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
    float swell(vec2 q){return s(q*1.7+time*vec2(.5,.3))+.6*s(q*3.9-time*vec2(.4,.7))+.35*s(q*8.3+time*vec2(.9,-.6));}
    vec2 drops(vec2 q){vec2 g=vec2(0.);for(int k=0;k<2;k++){vec2 w=q*(k==0?2.1:3.3)+float(k)*17.3,c=floor(w),f=fract(w)-.5;float t=time*1.35+h(c+float(k)*5.)*7.,a=fract(t),r=h(c+floor(t)*3.7);if(r<rain){vec2 o=(vec2(h(c+floor(t)),h(c-floor(t)))-.5)*.4,v=f-o;float l=length(v),e=(l-a*.42)*26.;g+=v/max(l,.02)*sin(e)*exp(-e*e*.12)*(1.-a);}}return g;}
    void main(){vec2 uv=(p.xy+side)/(2.*side);vec2 two=texture2D(depths,uv).rg;vec4 m=texture2D(marks,uv);float screen=gl_FragCoord.x/size.x,d=split>=0.?(screen<split?two.r:two.g):mix(two.r,two.g,blend);
      float edge=smoothstep(57.5,54.,length(p.xy));vec3 e=normalize(cameraPosition-p);float far=length(cameraPosition-p),calm=exp(-far*.018);
      float film=smoothstep(.0025,.012,d),deep=smoothstep(.042,.056,d);
      vec2 o=vec2(.05,0.);vec2 g=vec2(swell(p.xy+o)-swell(p.xy-o),swell(p.xy+o.yx)-swell(p.xy-o.yx))*(.22+.25*deep)+drops(p.xy)*.34*step(far,60.);g*=calm*(.35+.65*deep);
      vec3 q=normalize(vec3(-g,1.));float fr=.03+.97*pow(1.-max(dot(q,e),0.),5.);
      vec3 r=reflect(-e,q);vec3 sky=mix(mix(vec3(.80,.87,.94),vec3(.42,.58,.80),r.z),mix(vec3(.40,.47,.57),vec3(.16,.21,.30),r.z),night);
      vec4 b=texture2D(mirror,clamp(gl_FragCoord.xy/size+g*vec2(.035,.05),.002,.998));vec3 back=mix(sky,b.rgb,b.a*.92);
      vec3 body=mix(vec3(.13,.40,.58),vec3(.02,.15,.34),smoothstep(.05,.28,d));float line=smoothstep(.034,.05,d)*(1.-smoothstep(.052,.075,d));
      vec3 c=mix(body,back,clamp(fr*1.25+.10,0.,.85))+line*vec3(.10,.15,.17)+pow(max(dot(r,normalize(vec3(-.4,.55,.55))),0.),60.)*.35*deep;
      vec3 thin=mix(vec3(.10,.13,.17),back,clamp(fr*1.6+.06,0.,.8));float a=mix(film*.34,.90,deep);vec3 z=mix(thin,c,deep);
      if(gap>0.){float both=m.r,miss=m.g,extra=m.b;vec3 k=both>.5?vec3(.13,.45,.78):miss>.5?vec3(.86,.12,.33):vec3(.98,.72,.16);float on=smoothstep(.35,.6,max(both,max(miss,extra)));vec3 w=mix(k,back,fr*.35);z=mix(z,w,gap);a=mix(a,on*(both>.5?.62:.88),gap);}
      a*=edge;
      if(a<.01)discard;gl_FragColor=vec4(z,a);}` }));
sheet.frustumCulled = false; sheet.renderOrder = 30; scene.add(sheet);

// Plain boxes behind the scanned fronts.
const plain = new THREE.ShaderMaterial({ uniforms: { night }, vertexShader: 'varying vec3 q,w;void main(){q=normal;w=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec3 q,w;uniform float night;void main(){float s=.62+.2*q.z+.1*q.x-.06*q.y;vec3 c=vec3(.80,.80,.79)*s*mix(.8,1.,smoothstep(0.,6.,w.z));gl_FragColor=vec4(mix(c,c*vec3(.42,.50,.68),night),1.);}' }), boxes = new THREE.Group();
for (const b of info.buildings) { const g = new THREE.ExtrudeGeometry(new THREE.Shape(b.ring.map(p => new THREE.Vector2(...p))), { depth: b.top + 2, bevelEnabled: false }).translate(0, 0, -2); boxes.add(new THREE.Mesh(g, plain)); } scene.add(boxes);

// What the water reflects: the walls, trees and poles, drawn upside down at half size.
const keep = []; for (let i = 0; i < block.count && keep.length < (phone ? 2.4e5 : 9e5); i++) if (block.xyz[i * 3 + 2] > .35) keep.push(i);
const up = new THREE.BufferGeometry(), ux = new Float32Array(keep.length * 3), uc = new Uint8Array(keep.length * 3); keep.forEach((i, k) => { for (let a = 0; a < 3; a++) { ux[k * 3 + a] = block.xyz[i * 3 + a]; uc[k * 3 + a] = block.rgb[i * 3 + a]; } }); up.setAttribute('position', new THREE.BufferAttribute(ux, 3)); up.setAttribute('tint', new THREE.BufferAttribute(uc, 3, true));
const above = new THREE.Points(up, points.material); above.frustumCulled = false; const under = new THREE.Scene(); under.add(above); const flip = new THREE.Matrix4().makeScale(1, 1, -1).setPosition(0, 0, -.4), eye = new THREE.PerspectiveCamera(); eye.matrixAutoUpdate = eye.matrixWorldAutoUpdate = false;
function reflect() {
  renderer.getDrawingBufferSize(u.size.value); const w = u.size.value.x >> 1, h = u.size.value.y >> 1; if (mirror.width !== w || mirror.height !== h) mirror.setSize(w, h);
  camera.updateMatrixWorld(); eye.projectionMatrix.copy(camera.projectionMatrix); eye.matrixWorldInverse.copy(camera.matrixWorldInverse).multiply(flip); eye.matrixWorld.copy(eye.matrixWorldInverse).invert();
  renderer.setRenderTarget(mirror); renderer.setClearColor(0, 0); renderer.clear(); renderer.render(under, eye); renderer.setRenderTarget(null);
}

// Rain you can see: short streaks around the camera, as many as it is raining.
const DROPS = phone ? 1500 : 4200, dp = new Float32Array(DROPS * 6), seed = Float32Array.from({ length: DROPS * 3 }, (_, i) => { const v = Math.sin(i * 127.1 + 3.3) * 43758.5453; return v - Math.floor(v); }), rainShape = new THREE.BufferGeometry(); rainShape.setAttribute('position', new THREE.BufferAttribute(dp, 3));
const streaks = new THREE.LineSegments(rainShape, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { rain: u.rain }, vertexShader: 'varying float a;void main(){vec4 m=modelViewMatrix*vec4(position,1.);a=smoothstep(1.5,6.,-m.z)*smoothstep(46.,16.,-m.z);gl_Position=projectionMatrix*m;}', fragmentShader: 'varying float a;uniform float rain;void main(){gl_FragColor=vec4(.86,.92,1.,a*(.10+.22*rain));}' })); streaks.frustumCulled = false; streaks.renderOrder = 50; scene.add(streaks);
const aim = new THREE.Vector3();
function fall(t) {
  camera.getWorldDirection(aim); const cx = camera.position.x + aim.x * 20, cy = camera.position.y + aim.y * 20, cz = camera.position.z + aim.z * 12, wrap = (v, c, w) => c + ((v - c) % w + w * 1.5) % w - w / 2, many = Math.round(DROPS * Math.min(1, u.rain.value * 1.1));
  for (let i = 0; i < many; i++) { const z = wrap(seed[i * 3 + 2] * 26 - t * (15 + 5 * seed[i * 3]), cz, 26), x = wrap(seed[i * 3] * 52 + z * .06, cx, 52), y = wrap(seed[i * 3 + 1] * 52, cy, 52), l = .34; dp[i * 6] = x; dp[i * 6 + 1] = y; dp[i * 6 + 2] = z; dp[i * 6 + 3] = x + l * .06; dp[i * 6 + 4] = y; dp[i * 6 + 5] = z + l; }
  rainShape.setDrawRange(0, many * 2); rainShape.attributes.position.needsUpdate = true;
}

// ---- Time and which ground. The left number in the texture is one ground, the right number another.
const id = g => grounds.indexOf(g); let now = 0, pair = ['map10', 'scan'];
function paint() {
  const f = Math.min(T - 1.001, Math.max(0, now / (minutes[1] - minutes[0]))), i = Math.floor(f), w = f - i;
  pair.forEach((g, k) => { const a = at(id(g), i), b = at(id(g), i + 1); for (let c = 0; c < N; c++) depth[c * 2 + k] = a[c] || b[c] ? half((a[c] * (1 - w) + b[c] * w) * .002) : 0; }); depths.needsUpdate = true;
}
const mm = t => info.rain_mm_per_hour[Math.floor(t / 5)] ?? 0; const power = t => Math.min(1, Math.sqrt(mm(Math.min(59.9, Math.max(0, t))) / 120)) * (t < 60 ? 1 : 0);
function setTime(t) { now = t; u.rain.value = power(t); paint(); }
function gapMarks(g) { const a = top(id(g)), b = top(id('scan')), wet = 25; for (let c = 0; c < N; c++) { const x = kind[c] & 4 && a[c] > wet, y = kind[c] & 4 && b[c] > wet; flags[c * 4] = x && y ? 255 : 0; flags[c * 4 + 1] = y && !x ? 255 : 0; flags[c * 4 + 2] = x && !y ? 255 : 0; flags[c * 4 + 3] = 255; } marks.needsUpdate = true; }
gapMarks('map10'); setTime(0);

// ---- The panel
let playing = !film, blendTo = 1, clock = 0; const cm = v => v < .5 ? 'dry' : v < 1.5 ? '1 cm' : `${Math.round(v)} cm`, C = info.compare.map10.all;
const pinned = document.createElement('div'); let spot = null;
const pin = new THREE.Mesh(new THREE.ConeGeometry(.42, 1.7, 24).rotateX(-Math.PI / 2).translate(0, 0, .95), new THREE.MeshBasicMaterial({ color: 0xff4d3d })); pin.visible = false; pin.renderOrder = 60; scene.add(pin);
const clockText = t => `${Math.round(t)} min`, clockLabel = words => { const b = document.querySelector('.slide b'); if (b) b.textContent = words; };
const pick = v => { state.show = v; if (v === 'gap') { u.gap.value = 1; playing = false; play.textContent = 'Play the storm'; clockLabel('Worst moment'); ui.dots([['#2173c7', 'Both flood'], ['#db1f54', 'The map misses it'], ['#fab829', 'Only on the map']]); } else { u.gap.value = 0; clockLabel(clockText(now)); if (v === 'scan') { pair = [pair[blendTo], 'scan']; u.blend.value = 0; blendTo = 1; } else { pair = [v, 'scan']; u.blend.value = 1; blendTo = 0; } if (film) u.blend.value = blendTo; paint(); ui.legend([[92, 104, 118], [60, 130, 180], [16, 96, 156], [5, 51, 117]], 'Wet', 'Over 25 cm deep'); } talk(); };
const choose = ui.choose('show', [['map10', 'National map'], ['map1', '1 m map'], ['scan', 'LiDAR scan'], ['gap', 'Difference']], pick, 'scan');
const slide = ui.slide('time', 'Minutes into the storm', { min: 0, max: 60, step: .5, value: 0, show: clockText }, v => { setTime(v); if (state.show === 'gap') choose('scan'); talk(); });
const play = ui.button('Pause', () => { playing = !playing; if (playing && now >= 60) slide(0); if (playing && state.show === 'gap') choose('scan'); play.textContent = playing ? 'Pause' : 'Play the storm'; });
ui.say.after(pinned);
function talk() {
  if (!spot) { pinned.innerHTML = ''; ui.say.textContent = state.show === 'gap' ? `The national map misses ${Math.round(C.missed_pct)}% of the ground that floods on the LiDAR scan. ${Math.round(C.false_pct)}% of the flooding it does show lands on ground that stays drier.` : `${info.rain_mm} mm of rain in an hour. Click the street to see how deep it gets.`; return; }
  const c = spot, d = grounds.map((_, g) => top(g)[c] * .2), where = (kind[c] & 3) === 2 ? 'sidewalk' : 'road';
  const worst = v => v < .5 ? 'stays dry' : `gets ${cm(v)} deep`; ui.say.textContent = `At the worst moment this bit of ${where} ${worst(d[id('map10')])} on the national map, and ${worst(d[id('scan')])} on the LiDAR scan.`;
  const most = Math.max(8, ...d) * 1.12, X = t => 26 + t / 60 * 250, Y = v => 84 - v / most * 74, line = g => 'M' + minutes.map((t, i) => `${X(t).toFixed(1)},${Y(at(id(g), i)[c] * .2).toFixed(1)}`).join('L');
  pinned.innerHTML = `<svg class="chart" viewBox="0 0 284 116" role="img" aria-label="Depth through the storm"><line x1="26" x2="276" y1="84" y2="84"/><line x1="26" x2="276" y1="${Y(5)}" y2="${Y(5)}" stroke-dasharray="3 3"/><text x="0" y="${Y(5) + 4}">5 cm</text><line class="now" x1="${X(now)}" x2="${X(now)}" y1="8" y2="84"/><path d="${line('map10')}" stroke="#e08a00"/><path d="${line('scan')}" stroke="#1766c2"/><text x="26" y="98">0 min</text><text x="276" y="98" text-anchor="end">60 min</text><circle cx="30" cy="110" r="4" fill="#e08a00"/><text x="38" y="114">National map</text><circle cx="126" cy="110" r="4" fill="#1766c2"/><text x="134" y="114">LiDAR scan</text></svg>`;
}
street.onClick(p => { const c = cell(p.x, p.y); if (c < 0 || !kind[c] || p.z > ground[c] / 1000 + 1.2) return; spot = c; pin.position.set(p.x, p.y, ground[c] / 1000 + .05); pin.visible = true; talk(); });

let shownAt = 0;
street.onFrame((dt, t) => {
  if (!film) {
    clock = t; if (playing) { const next = now + dt * 2.6; if (next >= 60) { playing = false; play.textContent = 'Play the storm'; } setTime(Math.min(60, next)); if (t - shownAt > .15) { shownAt = t; const i = document.querySelector('input[type=range]'); i.value = now; i.parentElement.querySelector('b').textContent = clockText(now); state.time = now; if (spot) talk(); } }
    u.blend.value += (blendTo - u.blend.value) * Math.min(1, dt * 5);
  }
  u.time.value = clock; fall(clock); reflect();
});
street.controls.target.set(phone ? 12 : 4, -10, 0); camera.position.set(phone ? 0 : -20, phone ? -72 : -64, phone ? 56 : 41); street.controls.update(); choose('scan');
if (film) { const bar = document.createElement('div'); bar.style.cssText = 'position:absolute;top:0;bottom:0;width:3px;background:#fff;box-shadow:0 0 12px #0008;pointer-events:none'; ui.main.append(bar); street.onFrame(() => { const v = u.split.value; bar.style.display = v > 0 && v < 1 ? 'block' : 'none'; bar.style.left = `calc(${v * 100}% - 1px)`; }); }
window.flood = { ui, u, choose, slide, setTime, camera, controls: street.controls, spot(x, y) { spot = cell(x, y); pin.position.set(x, y, ground[spot] / 1000 + .05); pin.visible = true; talk(); }, stop() { playing = false; play.textContent = 'Play the storm'; } };

// ---- The film. Everything moves by the shot's own clock, so every frame can be made again.
const ground2 = (a, b, blend = 1, split = -1, gap = 0) => () => { pair = [a, b]; u.blend.value = blend; u.split.value = split; u.gap.value = gap; pin.visible = false; }, storm = (from, to, base) => (k, t) => { clock = base + t; setTime(from + (to - from) * k); }, slowly = v => v * v * (3 - 2 * v), P = v => Math.round(v);
ui.ready([
  { s: 5, eye: [[-24, -72, 50], [-14, -64, 42]], look: [[6, -8, 0], [9, -10, 0]], badge: 'National map', caption: 'Davis Square as a LiDAR point cloud, in a cloudburst. First, the water on the national map: a height every 10 metres, and no curbs.', start: ground2('map10', 'scan', 0), at: storm(6, 31, 0) },
  { s: 5, eye: [[-14, -64, 42], [-6, -58, 36]], look: [[9, -10, 0], [12, -10, 0]], badge: 'LiDAR point cloud', caption: 'The same rain on the LiDAR point cloud. Now the curbs hold the water, and it collects.', start: ground2('map10', 'scan', 1), at: storm(6, 31, 10) },
  { s: 5, eye: [[1, 1, 4.6], [9, -3, 4.2]], look: [[38, -15, 0], [40, -17, 0]], badge: 'LiDAR point cloud', caption: "A curb is about 15 cm tall. The national map can't show it.", start: ground2('map10', 'scan', 1), at: storm(27, 32, 20) },
  { s: 5, eye: [[6, -24, 66], [8, -22, 62]], look: [[9, -6, 0], [10, -5, 0]], badge: 'Left: national map. Right: LiDAR point cloud', caption: 'Same storm, same street, same minute.', start: ground2('map10', 'scan', 1, 1.02), at(k, t) { clock = 30 + t; setTime(31); u.split.value = 1.02 - 1.04 * slowly(Math.min(1, Math.max(0, (k - .06) / .8))); } },
  { s: 5, eye: [[8, -22, 62], [0, -48, 50]], look: [[10, -5, 0], [9, -8, 0]], badge: 'Red: the national map misses it', caption: `The national map misses ${P(C.missed_pct)}% of the ground that floods on the LiDAR scan.`, start: ground2('map10', 'scan', 1), at(k, t) { clock = 40 + t; setTime(31); u.gap.value = slowly(Math.min(1, t / 1.2)); } },
]);
