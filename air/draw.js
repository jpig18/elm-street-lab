// Drawing the air: soft puffs for the exhaust, thin trails for the wind.
import { random as r } from './field.js';
const quad = THREE => { const q = new THREE.InstancedBufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); q.setIndex([0, 1, 2, 0, 2, 3]); return q; };
function layer(THREE, scene, n, attrs, vertexShader, fragmentShader, order) {
  const geo = quad(THREE), a = {}; for (const [k, size] of Object.entries(attrs)) { a[k] = new THREE.InstancedBufferAttribute(new Float32Array(n * size), size); a[k].setUsage(THREE.DynamicDrawUsage); geo.setAttribute(k, a[k]); } geo.instanceCount = n;
  const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ vertexShader, fragmentShader, uniforms: { gain: { value: 1 } }, transparent: true, depthWrite: false, toneMapped: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, side: THREE.DoubleSide })); m.frustumCulled = false; m.renderOrder = order; scene.add(m); return { m, a, geo };
}

// The haze: every speck is a soft, ragged puff that grows as it ages. Grayer up high, dustier where people breathe
export function makeHaze(THREE, scene, air) {
  const l = layer(THREE, scene, air.S, { p: 3, q: 3 }, `attribute vec3 p, q; varying vec2 u, w; varying float k, low; void main(){ u = position.xy; float t = q.z * 6.283; w = mat2(cos(t), sin(t), -sin(t), cos(t)) * u * 1.7 + q.z * 91.; k = q.y; low = 1. - smoothstep(1.6, 4.5, p.y); vec4 c = viewMatrix * vec4(p, 1.); c.xy += position.xy * q.x; k *= smoothstep(.8, 3.5, -c.z); gl_Position = projectionMatrix * c; }`,
    `uniform float gain; varying vec2 u, w; varying float k, low; float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f *= f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1., 0.)), f.x), mix(h(i + vec2(0., 1.)), h(i + 1.), f.x), f.y); }
    void main(){ float d = dot(u, u); if (d > 1.) discard; float a = (1. - d) * (1. - d) * smoothstep(.2, .85, n(w) * .65 + n(w * 2.3) * .35) * k * gain; vec3 c = mix(vec3(.74, .76, .80), vec3(.79, .77, .73), low); gl_FragColor = vec4(c * a, a); }`, 56);
  return { mesh: l.m, draw(gain) {
    const P = l.a.p.array, Q = l.a.q.array; let n = 0;
    for (let i = 0; i < air.S; i++) { const t = air.age[i]; if (t < 0) continue; const o = i * 3, e = n++ * 3; P[e] = air.P[o]; P[e + 1] = air.P[o + 1]; P[e + 2] = air.P[o + 2]; const g = Math.min(1, t / 90), h = air.heavy[i]; Q[e] = .22 + 1.15 * Math.sqrt(g); Q[e + 1] = (.05 + .22 * h * h) * Math.min(1, .25 + t / 12) * (1 - .82 * g) * Math.min(1, (1 - t / air.life) * 4); Q[e + 2] = h * 7.31 % 1; }
    l.geo.instanceCount = n; l.m.material.uniforms.gain.value = gain; l.a.p.needsUpdate = l.a.q.needsUpdate = true;
  } };
}

// The wind: trails that follow the air, bright at the head and fading behind
export function makeTrails(THREE, scene, grid, field) {
  const W = 230, M = 34, GAP = .7, { x0, dx, nx, y0, dy, ny } = grid, l = layer(THREE, scene, W * (M - 1), { p: 3, v: 3, o: 2 }, `attribute vec3 p, v; attribute vec2 o; varying float k, e; void main(){ e = position.y; float t = position.x * .5 + .5; k = mix(o.x, o.y, t); vec4 a = viewMatrix * vec4(p, 1.), b = viewMatrix * vec4(v, 1.); vec2 d = b.xy / max(.1, -b.z) - a.xy / max(.1, -a.z); d = length(d) > 1e-6 ? normalize(d) : vec2(1., 0.); vec4 c = mix(a, b, t); c.xy += vec2(-d.y, d.x) * position.y * (.005 + .0008 * -c.z); k *= smoothstep(1., 5., -c.z); gl_Position = projectionMatrix * c; }`,
    `uniform float gain; varying float k, e; void main(){ float a = (1. - e * e) * k * gain; gl_FragColor = vec4(vec3(.72, .87, 1.) * a, a * .5); }`, 54);
  l.m.material.uniforms.gain.value = .42;
  const T = new Float32Array(W * M * 3), age = new Float32Array(W), life = new Float32Array(W), out = field.out; let tick = 0;
  const sow = i => { const o = i * M * 3, x = x0 + 1 + r() * (nx - 3) * dx, y = .4 + r() * 14, z = -(y0 + .5 + r() * (ny - 2.5) * dy); for (let k = 0; k < M; k++) { T[o + k * 3] = x; T[o + k * 3 + 1] = y; T[o + k * 3 + 2] = z; } age[i] = 0; life[i] = 30 + r() * 30; };
  function step(dt) {
    tick += dt; const roll = tick > GAP; if (roll) tick %= GAP;
    for (let i = 0; i < W; i++) {
      const o = i * M * 3; age[i] += dt; if (age[i] > life[i] || !field.at(T[o], T[o + 1], T[o + 2]) || age[i] > 2 && Math.hypot(out[0], out[1], out[2]) < .015) { sow(i); if (!field.at(T[o], T[o + 1], T[o + 2])) continue; }
      if (roll) T.copyWithin(o + 3, o, o + (M - 1) * 3); T[o] += out[0] * dt; T[o + 1] = Math.max(.1, T[o + 1] + out[2] * dt); T[o + 2] -= out[1] * dt;
      const t = age[i] / life[i], h = Math.min(1, t * 6, (1 - t) * 4) * Math.min(1, .35 + Math.hypot(out[0], out[1], out[2]) * 2), P = l.a.p.array, V = l.a.v.array, O = l.a.o.array;
      for (let k = 0; k < M - 1; k++) { const q = i * (M - 1) + k; for (let c = 0; c < 3; c++) { V[q * 3 + c] = T[o + k * 3 + c]; P[q * 3 + c] = T[o + k * 3 + 3 + c]; } O[q * 2 + 1] = h * (1 - k / (M - 1)) ** 1.5; O[q * 2] = h * (1 - (k + 1) / (M - 1)) ** 1.5; }
    }
    for (const a of Object.values(l.a)) a.needsUpdate = true;
  }
  for (let i = 0; i < W; i++) { sow(i); age[i] = r() * life[i]; }
  return { mesh: l.m, step, warm() { for (let i = 0; i < 90; i++) step(.4); } };
}
