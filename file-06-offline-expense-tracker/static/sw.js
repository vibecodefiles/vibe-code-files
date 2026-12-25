// Keeps a copy of the page, so it opens without internet.
const CACHE = "expenses-1", FILES = ["/", "/static/app.js", "/static/style.css"];
self.addEventListener("install", e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== CACHE).map(x => caches.delete(x)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  if (e.request.method === "GET") e.respondWith(fetch(e.request).catch(() => caches.match(e.request, { ignoreSearch: true })));
});
