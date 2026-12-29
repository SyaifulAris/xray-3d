import { defineConfig } from 'vite';
import { VitePWA } from 'vite-plugin-pwa';
export default defineConfig({
  base: './', build: { target: 'es2022', chunkSizeWarningLimit: 900 },
  plugins: [VitePWA({ registerType: 'autoUpdate', injectRegister: 'auto',
    manifest: { id: './', name: 'X-Ray 3D', short_name: 'X-Ray 3D', lang: 'en', start_url: './', scope: './', display: 'standalone', orientation: 'any', background_color: '#050910', theme_color: '#dfe7ea', categories: ['education', 'medical'], description: 'A 3D X-ray of the human body you can turn and peel layer by layer. Normal first, then abnormal.',
      icons: [{ src: 'icon-192.png', sizes: '192x192', type: 'image/png' }, { src: 'icon-512.png', sizes: '512x512', type: 'image/png' }, { src: 'icon-mask.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' }] },
    workbox: { globPatterns: ['**/*.{js,css,html,svg,png,webp,woff2,bin,json}'], maximumFileSizeToCacheInBytes: 12e6, runtimeCaching: [{ urlPattern: ({ url }) => url.hostname.endsWith('wikimedia.org'), handler: 'CacheFirst', options: { cacheName: 'filem-sebenar', expiration: { maxEntries: 60, maxAgeSeconds: 31536000 }, cacheableResponse: { statuses: [0, 200] } } }] } })]
});
