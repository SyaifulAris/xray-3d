// Simpan salinan kecil filem sebenar (lesen terbuka) daripada Wikimedia Commons ke public/filem.
// Pencipta dan lesen setiap filem disenaraikan dalam src/klinik.js dan dipaparkan dalam app.
import fs from 'fs'; import sharp from 'sharp'; import { FILEM } from '../src/klinik.js';
fs.mkdirSync('public/filem', { recursive: true }); const tunggu = ms => new Promise(r => setTimeout(r, ms)); let gagal = [];
for (const [k, [n]] of Object.entries(FILEM)) {
  const o = `public/filem/${k}.webp`; if (fs.existsSync(o)) continue; let ok = false;
  for (let c = 0; c < 5 && !ok; c++) {
    const r = await fetch('https://commons.wikimedia.org/wiki/Special:FilePath/' + encodeURIComponent(n.replace(/ /g, '_')) + '?width=960', { headers: { 'User-Agent': 'xray-3d build (https://github.com/SyaifulAris/xray-3d)' } }).catch(e => ({ ok: false, status: e.message }));
    if (r.ok) { await sharp(Buffer.from(await r.arrayBuffer())).resize({ width: 960, height: 1200, fit: 'inside', withoutEnlargement: true }).flatten({ background: '#000' }).webp({ quality: 80 }).toFile(o); ok = true; }
    else { console.log(k, r.status); const s = +(r.headers?.get?.('retry-after') ?? 0); await tunggu(Math.min(60, Math.max(s, 6 * (c + 1))) * 1000); }
  }
  if (!ok) gagal.push(k); await tunggu(1500);
}
console.log('filem', fs.readdirSync('public/filem').length, 'gagal', gagal);
