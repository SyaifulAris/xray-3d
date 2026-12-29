// Langkah 1: nyahmampat model Anatomy 3D kepada tatasusunan mentah. node tools/01_buka.mjs <data anatomi-3d> <raw>
import fs from 'fs'; import { MeshoptDecoder as D } from 'meshoptimizer';
const [SRC, OUT] = process.argv.slice(2); await D.ready; fs.mkdirSync(OUT, { recursive: true });
const A = JSON.parse(fs.readFileSync(SRC + '/atlas.json'));
for (const [n, m] of Object.entries(A.files)) {
  if (!fs.existsSync(`${SRC}/${n}.bin`)) continue; const b = new Uint8Array(fs.readFileSync(`${SRC}/${n}.bin`));
  const P = new Uint8Array(m.nv * 8), I = new Uint8Array(m.ni * 4);
  D.decodeGltfBuffer(P, m.nv, 8, b.subarray(0, m.a), 'ATTRIBUTES'); D.decodeGltfBuffer(I, m.ni, 4, b.subarray(m.a + m.b), 'TRIANGLES');
  fs.writeFileSync(`${OUT}/${n}.p`, P); fs.writeFileSync(`${OUT}/${n}.i`, I); console.log(n, m.nv, m.ni / 3);
}
