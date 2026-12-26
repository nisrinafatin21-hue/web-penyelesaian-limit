const CACHE = "limitsolution-v2";
const SCOPE = new URL("./", self.location.href).pathname;
const PRECACHE = [
  SCOPE,
  SCOPE + "static/css/style.css",
  SCOPE + "static/js/app.js",
  SCOPE + "static/js/pyodide-bridge.js",
  SCOPE + "static/vendor/katex/katex.min.css",
  SCOPE + "static/vendor/katex/katex.min.js",
  SCOPE + "static/manifest.webmanifest",
  SCOPE + "static/icons/icon-192.png",
  SCOPE + "static/icons/icon-512.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CACHE)
      .then((cache) => cache.addAll(PRECACHE))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key)))
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith(SCOPE + "api/") || url.pathname === SCOPE + "healthz") return;
  if (req.mode === "navigate") {
    event.respondWith(fetch(req).catch(() => caches.match(SCOPE)));
    return;
  }
  event.respondWith(
    caches.match(req).then((cached) => {
      if (cached) return cached;
      return fetch(req).then((resp) => {
        if (resp && resp.ok) {
          const copy = resp.clone();
          caches.open(CACHE).then((cache) => cache.put(req, copy));
        }
        return resp;
      });
    })
  );
});
