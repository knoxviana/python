// Service worker: permite instalar o app e mostrar notificações.
const CACHE = "leiloes-v2";
const BASE = ["/", "/manifest.webmanifest", "/icone-192.png", "/icone-512.png"];

self.addEventListener("install", e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(BASE))); self.skipWaiting(); });
self.addEventListener("activate", e => { e.waitUntil(self.clients.claim()); });

// Dados sempre da rede; a tela, do cache se estiver sem conexão.
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.pathname.startsWith("/api/")) return;
  e.respondWith(fetch(e.request).then(r => { const copia = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copia)); return r; })
                               .catch(() => caches.match(e.request)));
});

// Clique na notificação: abre o app no imóvel (ou na lista de alertas).
self.addEventListener("notificationclick", e => {
  e.notification.close();
  const destino = e.notification.data?.url || "/?alertas=1";
  e.waitUntil(self.clients.matchAll({type: "window", includeUncontrolled: true}).then(abas => {
    for (const a of abas) if (new URL(a.url).origin === self.location.origin) { a.focus(); a.postMessage({abrirAlertas: true}); return; }
    return self.clients.openWindow(destino);
  }));
});

// Push vindo do servidor (chega mesmo com o app fechado).
self.addEventListener("push", e => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch { d = {corpo: e.data && e.data.text()}; }
  e.waitUntil(self.registration.showNotification(d.titulo || "Scanner de Leilões", {
    body: d.corpo || "Há novidades nos seus alertas.", icon: "/icone-192.png", badge: "/icone-192.png",
    tag: "leiloes", renotify: true, data: {url: d.url || "/?alertas=1"}}));
});
