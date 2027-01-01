// Pip service worker: the app shell and fonts are cached so Pip opens and works with no connection.
// Bump VERSION when you deploy a new version so old files are replaced.
const VERSION = 'pip-v12';
const FONTS = 'pip-fonts-v1';
const ASSETS = [
  './', './index.html', './app.js', './manifest.webmanifest',
  './icons/icon-192.png', './icons/icon-512.png', './icons/apple-touch-icon.png', './icons/favicon-32.png'
];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== VERSION && k !== FONTS).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

function staleWhileRevalidate(e, cacheName, fallback){
  const req = e.request;
  e.respondWith(
    caches.open(cacheName).then(cache => cache.match(req, { ignoreSearch: true }).then(hit => {
      const refresh = fetch(req).then(res => {
        if(res && (res.ok || res.type === 'opaque')) cache.put(req, res.clone());
        return res;
      }).catch(() => null);
      if(hit){ e.waitUntil(refresh); return hit; }
      return refresh.then(res => res || fallback(req));
    }))
  );
}

self.addEventListener('fetch', e => {
  const req = e.request;
  if(req.method !== 'GET') return;
  const url = new URL(req.url);
  if(url.origin === location.origin){
    if(url.pathname.startsWith('/api/')) return;
    staleWhileRevalidate(e, VERSION, r => r.mode === 'navigate' ? caches.match('./index.html') : Response.error());
  } else if(url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com'){
    staleWhileRevalidate(e, FONTS, () => Response.error());
  }
});
