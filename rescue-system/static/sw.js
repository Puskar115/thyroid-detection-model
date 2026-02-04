const CACHE_NAME = "rescue-v1";
const ASSETS = [
  "/",
  "/static/style.css",
  "/static/script.js",
  "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css",
];
self.addEventListener("install", (e) =>
  e.waitUntil(caches.open(CACHE_NAME).then((c) => c.addAll(ASSETS))),
);
self.addEventListener("fetch", (e) => {
  if (e.request.url.includes("/api/")) return;
  e.respondWith(
    caches
      .match(e.request)
      .then((r) => r || fetch(e.request).catch(() => caches.match("/"))),
  );
});