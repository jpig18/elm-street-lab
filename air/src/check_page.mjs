// Runs the page's specks without a page, for src/check_page.py: node src/check_page.mjs <wind 0 to 15> [blend]
import { readFileSync } from 'node:fs'; import { makeField, makeSpecks } from '../field.js';
const at = f => new URL(`../${f}`, import.meta.url), [k, blend] = process.argv.slice(2), { want, pipes, x, z } = JSON.parse(readFileSync(at('build/check.json'))), { grid } = JSON.parse(readFileSync(at('results/page.json'))), raw = readFileSync(at('results/wind.bin')), out = {};
// blend: leave this wind out and mix its two neighbours, 45 degrees apart. The page only ever mixes winds 22.5 degrees apart, so it should do better than this
const size = raw.length / 16, field = blend ? makeField(grid, Buffer.concat([0, 2, 4, 6, 8, 10, 12, 14].map(i => raw.subarray(i * size, (i + 1) * size))), 8) : makeField(grid, raw); field.turn(blend ? k / 2 : +k);
for (const s of want[k]) { const air = makeSpecks(field, { memory: 1200 }); air.pipes([pipes[s]]); air.step(500); air.nose.fill(0); air.step(4800); out[s] = x.map((a, i) => air.near(a + .5, z[i] + .5)); }
console.log(JSON.stringify(out));
