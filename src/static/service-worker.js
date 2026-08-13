// Минимальный service worker. Стратегия "network-first" — данные всегда свежие;
// при оффлайне отдаём из кэша. Меняйте версию CACHE при обновлении статики.
const CACHE = "oklejka-v1";
const STATIC_ASSETS = [
  "/static/manifest.json",
  "/static/icons/icon-192.png",
  "/static/icons/icon-512.png",
];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(CACHE).then((c) => c.addAll(STATIC_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (e) => {
  // POST/PUT/DELETE НЕ кэшируем — это изменения данных.
  if (e.request.method !== "GET") return;
  // Не кэшируем API/HTMX-запросы (Accept не html).
  const accept = e.request.headers.get("accept") || "";
  const isStatic = e.request.url.includes("/static/");

  if (isStatic) {
    // Статика: cache-first
    e.respondWith(
      caches.match(e.request).then((r) => r || fetch(e.request).then((resp) => {
        const copy = resp.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copy));
        return resp;
      }))
    );
    return;
  }

  if (accept.includes("text/html")) {
    // HTML-страницы: network-first с фоллбеком на кэш
    e.respondWith(
      fetch(e.request)
        .then((resp) => {
          const copy = resp.clone();
          caches.open(CACHE).then((c) => c.put(e.request, copy));
          return resp;
        })
        .catch(() => caches.match(e.request))
    );
  }
});
