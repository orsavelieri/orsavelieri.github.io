/* Sfidora - service worker minimo (v3g, 19/12/2026).
   SOLO RETE, NESSUNA CACHE: non salva niente, così non tornano mai versioni vecchie.
   Serve solo perché Android/Chrome offra "Installa l'app". */
self.addEventListener("install",()=>self.skipWaiting());
self.addEventListener("activate",e=>e.waitUntil((async()=>{
  try{for(const k of await caches.keys())await caches.delete(k)}catch(_){}
  await self.clients.claim();
})()));
self.addEventListener("fetch",e=>{
  const r=e.request;
  if(r.method!=="GET"||new URL(r.url).origin!==self.location.origin)return;
  e.respondWith(fetch(r));
});
