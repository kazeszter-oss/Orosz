// Előbb a hálózat, hogy a frissítés azonnal megjöjjön; net nélkül a mentett példány.
const C='orosz-16',F=['./','index.html','words.json','lessons.json','basics.json','olvas.json','manifest.webmanifest','ikon-192.png','ikon-512.png','katya.mp3','proba.json','tippek.json','nem.json','kis.json','heti.json','alak.json'];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const r=e.request,u=new URL(r.url);if(r.method!=='GET'||/hangok\.(ohp|json)$/.test(u.pathname))return;
 const own=u.origin===location.origin,font=/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname);if(!own&&!font)return;
 e.respondWith((async()=>{const c=await caches.open(C),hit=await c.match(r,{ignoreSearch:own});if(font&&hit)return hit;
  try{const ctl=new AbortController,t=setTimeout(()=>hit&&ctl.abort(),4000),n=await fetch(r.mode==='navigate'?r.url:r,{signal:ctl.signal,cache:own?'no-cache':'default'});clearTimeout(t);if(n.ok)e.waitUntil(c.put(own?u.origin+u.pathname:r,n.clone()));return n}catch(x){if(hit)return hit;throw x}})())});
