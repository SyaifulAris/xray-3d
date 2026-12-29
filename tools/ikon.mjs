// Jana ikon PNG daripada public/icon.svg
import sharp from 'sharp';
for (const [n, z, k] of [['icon-180', 180, 1], ['icon-192', 192, 1], ['icon-512', 512, 1], ['icon-mask', 512, .8]]) {
  const s = Math.round(z * k), i = await sharp('public/icon.svg', { density: 144 }).resize(s, s).png().toBuffer();
  await sharp({ create: { width: z, height: z, channels: 3, background: '#dfe7ea' } }).composite([{ input: i, gravity: 'centre' }]).png().toFile(`public/${n}.png`);
}
