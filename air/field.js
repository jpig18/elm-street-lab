// The air, without any drawing: OpenFOAM's wind on a grid, and specks of exhaust that ride it. src/check_page.mjs runs this same file to test it.
// Each speck moves with the average wind at its spot, plus random steps the size of the turbulence OpenFOAM found there.
// Time here is counted in metres of wind: 1 unit is the time a wind measured at 10 m height takes to travel 1 m. Twice the wind is the same picture twice as fast, and half the exhaust.
export function makeField(grid, raw, winds = 16) {
  const { x0, dx, nx, y0, dy, ny, z: Z, max, dmax } = grid, nz = Z.length, N = nx * ny * nz, C = 7, now = new Float32Array(N * C), solid = new Uint8Array(N), dec = new Float32Array(256), up = new Uint8Array(17 * 16 + 1), out = new Float32Array(C);
  for (let i = 0; i < 256; i++) { const s = i > 127 ? i - 256 : i; dec[i] = s === -128 ? 0 : Math.sign(s) * (s / 127) ** 2; }
  for (let i = 0, k = 0; i < up.length; i++) { while (k < nz - 2 && i / 16 >= Z[k + 1]) k++; up[i] = k; }
  for (let i = 0; i < N; i++) solid[i] = raw[i * 4 + 3] === 128 ? 1 : 0;
  // Between two simulated winds, 22.5 degrees apart, the page mixes the two
  function turn(t) {
    t = (t % winds + winds) % winds; const a = Math.floor(t), f = t - a, A = a * N * 4, B = (a + 1) % winds * N * 4;
    for (let i = 0; i < N; i++) { const o = i * C, p = A + i * 4, q = B + i * 4; now[o] = max * (dec[raw[p]] * (1 - f) + dec[raw[q]] * f); now[o + 1] = max * (dec[raw[p + 1]] * (1 - f) + dec[raw[q + 1]] * f); now[o + 2] = max * (dec[raw[p + 2]] * (1 - f) + dec[raw[q + 2]] * f); now[o + 3] = dmax * Math.abs(dec[raw[p + 3]] * (1 - f) + dec[raw[q + 3]] * f); }
    const D = (i, j, k, or) => { const q = (k * ny + j) * nx + i; return solid[q] ? or : now[q * C + 3]; };      // how fast the mixing changes from spot to spot. Specks drift towards more mixing
    for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      const q = (k * ny + j) * nx + i; if (solid[q]) continue; const o = q * C, d = now[o + 3], i0 = Math.max(0, i - 1), i1 = Math.min(nx - 1, i + 1), j0 = Math.max(0, j - 1), j1 = Math.min(ny - 1, j + 1), k0 = Math.max(0, k - 1), k1 = Math.min(nz - 1, k + 1);
      now[o + 4] = (D(i1, j, k, d) - D(i0, j, k, d)) / ((i1 - i0) * dx); now[o + 5] = (D(i, j1, k, d) - D(i, j0, k, d)) / ((j1 - j0) * dy); now[o + 6] = (D(i, j, k1, d) - D(i, j, k0, d)) / (Z[k1] - Z[k0]);
    }
  }
  // The air at a point in the library's axes (x along the street, y up, z across), or false outside the grid. out: wind along, to the left, up, mixing, and its slopes
  function at(x, y, z) {
    const a = (x - x0) / dx, b = (-z - y0) / dy; if (!(a >= 0 && b >= 0 && a < nx - 1 && b < ny - 1 && y < 16)) return false; const h = y < 0 ? 0 : y;
    const i = a | 0, j = b | 0, k = up[h * 16 | 0], fa = a - i, fb = b - j, t = (h - Z[k]) / (Z[k + 1] - Z[k]), fc = t < 0 ? 0 : t, o = ((k * ny + j) * nx + i) * C, sy = nx * C, sz = nx * ny * C, w = [(1 - fa) * (1 - fb), fa * (1 - fb), (1 - fa) * fb, fa * fb], d = 1 - fc;
    for (let c = 0; c < C; c++) { const p = o + c; out[c] = d * (w[0] * now[p] + w[1] * now[p + C] + w[2] * now[p + sy] + w[3] * now[p + sy + C]) + fc * (w[0] * now[p + sz] + w[1] * now[p + sz + C] + w[2] * now[p + sz + sy] + w[3] * now[p + sz + sy + C]); }
    if (h < Z[0]) { const s = Math.max(.3, h / Z[0]); out[0] *= s; out[1] *= s; out[2] *= s; } return true;
  }
  const hard = (x, y, z) => { const i = Math.round((x - x0) / dx), j = Math.round((-z - y0) / dy); if (i < 0 || j < 0 || i >= nx || j >= ny) return 0; let k = up[Math.max(0, Math.min(255, y * 16 | 0))]; if (y - Z[k] > (Z[k + 1] - Z[k]) / 2) k++; return solid[(k * ny + j) * nx + i]; };
  return { turn, at, out, hard };
}

let seed = 11; const r = () => (seed = seed * 16807 % 2147483647) / 2147483647, g = () => (r() + r() + r() + r() - 2) * 1.732;
export { r as random };
// Specks leave the pipes at a steady rate. The count at nose height, square metre by square metre, says how much a person there breathes
export function makeSpecks(field, { rate = 28, life = 340, memory = 70 } = {}) {
  const S = Math.ceil(rate * life), P = new Float32Array(S * 3), age = new Float32Array(S).fill(-1), heavy = new Float32Array(S), out = field.out, W = 148, H = 24, X0 = -96, Z0 = -12, nose = new Float32Array(W * H), hit = new Float32Array(W * H); let next = 0, owed = 0, pipes = [], keep = memory;
  const step1 = dt => {
    if (pipes.length) for (owed += rate * dt; owed >= 1; owed--) { const p = pipes[r() * pipes.length | 0], o = next * 3; for (let k = 0; k < 3; k++) P[o + k] = p.min[k] + r() * (p.max[k] - p.min[k]); age[next] = 0; heavy[next] = r(); next = (next + 1) % S; }
    hit.fill(0);
    for (let i = 0; i < S; i++) {
      if (age[i] < 0) continue; const o = i * 3; let x = P[o], y = P[o + 1], z = P[o + 2]; if (!field.at(x, y, z) || (age[i] += dt) > life) { age[i] = -1; continue; }
      const s = Math.sqrt(2 * out[3] * dt), X = x + (out[0] + out[4]) * dt + g() * s, Z = z - (out[1] + out[5]) * dt + g() * s; let Y = y + (out[2] + out[6]) * dt + g() * s; if (Y < .02) Y = Math.min(1, .04 - Y);
      if (!field.hard(X, Y, Z)) { x = X; y = Y; z = Z; } else if (!field.hard(x, Y, z)) y = Y; else if (!field.hard(X, y, z)) x = X; else if (!field.hard(x, y, Z)) z = Z;
      P[o] = x; P[o + 1] = y; P[o + 2] = z; if (y > 1 && y < 2) { const a = x - X0 | 0, b = z - Z0 | 0; if (a >= 0 && b >= 0 && a < W && b < H) hit[b * W + a]++; }
    }
    const f = 1 - Math.exp(-dt / keep); for (let i = 0; i < nose.length; i++) nose[i] += (hit[i] - nose[i]) * f;
  };
  return { P, age, heavy, S, life, nose, W, H, X0, Z0, rate, step(dt) { const n = Math.ceil(dt / .45); for (let i = 0; i < n; i++) step1(dt / n); }, pipes(p) { pipes = p; }, recall(m = memory) { keep = m; }, clear() { age.fill(-1); nose.fill(0); },
    // Exhaust within reach of a person's breath, in seconds per cubic metre times metres per second, the same unit as src/report.py before its factor of a million
    near(x, z, R = 1.5) { let s = 0, w = 0; for (let b = Math.floor(z - R - Z0); b <= z + R - Z0; b++) for (let a = Math.floor(x - R - X0); a <= x + R - X0; a++) if (a >= 0 && b >= 0 && a < W && b < H) { const cx = X0 + a + .5, cz = Z0 + b + .5, d = Math.hypot(cx - x, cz - z); if (d > R || field.hard(cx, 1.5, cz)) continue; const q = 1 - d / (R + .5); s += q * nose[b * W + a]; w += q; } return w ? s / w / rate : 0; } };
}
