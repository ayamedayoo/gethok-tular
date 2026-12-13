import { createHash } from 'node:crypto'
import type { Plugin } from 'vite'

/** Simpan kerangka aplikasi dan aset statis untuk kunjungan tanpa koneksi. */
export function offlineShell(): Plugin {
  let base = '/'
  return {
    name: 'kerangka-luring',
    configResolved(config) {
      base = config.base
    },
    enforce: 'post',
    apply: 'build',
    generateBundle(_, bundle) {
      const files = [
        'index.html',
        'manifest.webmanifest',
        'brand/ikon-32.png',
        'brand/mark.png',
        'brand/mark-terang.png',
        ...Object.keys(bundle).filter((name) => /\.(js|css|woff2)$/.test(name)),
      ].map((name) => base + name)
      const version = createHash('sha256')
        .update(files.join('|'))
        .digest('hex')
        .slice(0, 12)
      const source = `
const CACHE = 'gethok-tular-shell-${version}';
const FILES = ${JSON.stringify(files)};
self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(FILES)));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('gethok-tular-shell-') && key !== CACHE).map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || url.origin !== self.location.origin || url.pathname.includes('/api/')) return;
  if (event.request.mode === 'navigate') {
    event.respondWith(fetch(event.request).catch(() => caches.match(FILES[0])));
  } else if (FILES.includes(url.pathname)) {
    event.respondWith(caches.open(CACHE).then(cache => cache.match(url.pathname, { ignoreVary: true })).then(cached => cached || fetch(event.request)));
  }
});`
      this.emitFile({ type: 'asset', fileName: 'sw.js', source })
    },
  }
}
