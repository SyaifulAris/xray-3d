// Langkah 3: kuantum + mampat. node tools/03_mampat.mjs <mentah> <public/data>
import fs from 'fs'; import { MeshoptEncoder as E } from 'meshoptimizer';
const [IN, OUT] = process.argv.slice(2); await E.ready; fs.mkdirSync(OUT, { recursive: true });
const M = JSON.parse(fs.readFileSync(IN + '/meta.json')), rd = (f, C) => { const b = fs.readFileSync(IN + '/' + f); return new C(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };
const FN = ['asas', 'otot', 'salur', 'kes'], R = {}; const lo = [9, 9, 9], hi = [-9, -9, -9];
for (const f of FN) { const r = R[f] = { p: rd(f + '.p', Float32Array), n: rd(f + '.n', Float32Array), w: rd(f + '.w', Float32Array), l: rd(f + '.l', Uint32Array), i: rd(f + '.i', Uint32Array) }; r.p.forEach((x, k) => { lo[k % 3] = Math.min(lo[k % 3], x); hi[k % 3] = Math.max(hi[k % 3], x); }); }
const span = Math.max(...hi.map((h, k) => h - lo[k])), files = {}; let T = 0;
for (const f of FN) {
  const r = R[f], nv = r.w.length, ps = M.parts.map((p, i) => i).filter(i => M.parts[i].f === f);
  // susun semula bucu setiap bahagian untuk mampatan lebih baik
  const map = new Uint32Array(nv).fill(0xffffffff), ord = []; const I = new Uint32Array(r.i.length);
  for (const i of ps) { const [s, n] = M.parts[i].i; const u = r.i.slice(s, s + n); let mn = Infinity, mx = 0; for (const x of u) { mn = Math.min(mn, x); mx = Math.max(mx, x); } for (let k = 0; k < n; k++) u[k] -= mn; const rm = E.reorderMesh(u, true, false)[0], b = ord.length; for (let k = 0; k < rm.length; k++) if (rm[k] !== 0xffffffff) ord[b + rm[k]] = mn + k; for (let k = 0; k < n; k++) I[s + k] = u[k] + b; }
  const n = ord.length, a = new Uint8Array(n * 8), u = new Uint16Array(a.buffer), b = new Uint8Array(n * 4), sb = new Int8Array(b.buffer);
  ord.forEach((o, i) => { for (let k = 0; k < 3; k++) { u[i * 4 + k] = Math.round((r.p[o * 3 + k] - lo[k]) / span * 65535); sb[i * 4 + k] = Math.round(r.n[o * 3 + k] * 127); } u[i * 4 + 3] = r.l[o]; b[i * 4 + 3] = Math.round(Math.max(0, Math.min(1, r.w[o])) * 255); });
  const A = E.encodeGltfBuffer(a, n, 8, 'ATTRIBUTES'), B = E.encodeGltfBuffer(b, n, 4, 'ATTRIBUTES'), C = E.encodeGltfBuffer(new Uint8Array(I.buffer), I.length, 4, 'TRIANGLES');
  fs.writeFileSync(`${OUT}/${f}.bin`, Buffer.concat([A, B, C])); files[f] = { nv: n, ni: I.length, a: A.length, b: B.length, c: C.length }; T += A.length + B.length + C.length; console.log(f, n, I.length / 3, ((A.length + B.length + C.length) / 1048576).toFixed(2), 'MB');
}
for (const p of M.parts) { for (const k of ['ms', 'la', 's', 'kes']) if (p[k] == null) delete p[k]; delete p.vol; delete p.wt; }
fs.writeFileSync(OUT + '/model.json', JSON.stringify({ lo, span, files, ...M })); console.log('jumlah', (T / 1048576).toFixed(2), 'MB');
