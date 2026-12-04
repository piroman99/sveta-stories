/* Заглушка service worker: движок регистрирует sw.js, кэш нам пока не нужен. */
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
