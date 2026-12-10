const STATIC_CACHE = 'todo-static-v2';
const API_CACHE = 'todo-api-v1';


const APP_SHELL = [
  '/',
  '/static/css/styles.css',
  '/static/js/app.js',
  '/static/js/api.js',
  '/static/manifest.json',
  '/static/icons/icon-192.png',
  '/static/icons/icon-512.png',
];


self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(STATIC_CACHE)
      .then((cache) => cache.addAll(APP_SHELL))
      .then(() => self.skipWaiting()), 
  );
});


self.addEventListener('activate', (event) => {
  const actual = [STATIC_CACHE, API_CACHE];
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((key) => !actual.includes(key)).map((key) => caches.delete(key))))
      .then(() => self.clients.claim()), 
  );
});

self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);

  
  if (request.method !== 'GET' || url.origin !== self.location.origin) return;

  if (url.pathname.startsWith('/api/')) {
    event.respondWith(networkFirst(request));
  } else {
    event.respondWith(cacheFirst(request));
  }
});


async function networkFirst(request) {
  const cache = await caches.open(API_CACHE);
  try {
    const response = await fetch(request);
    if (response.ok) cache.put(request, response.clone());
    return response;
  } catch {
    const cached = await cache.match(request);
    if (cached) return cached;
    return new Response(
      JSON.stringify({ error: { code: 503, message: 'Нет сети, а эти данные ещё не сохранены для офлайна' } }),
      { status: 503, headers: { 'Content-Type': 'application/json' } },
    );
  }
}


async function cacheFirst(request) {
  try {
    const response = await fetch(request);
    if (response.ok) (await caches.open(STATIC_CACHE)).put(request, response.clone());
    return response;
  } catch {
    const cached = await caches.match(request, { ignoreSearch: true });
    if (cached) return cached;
    if (request.mode === 'navigate') return caches.match('/');
    return Response.error();
  }
}