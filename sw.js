const V="8.59",C="entregas-v"+V,T="entregas-tiles",TH=["server.arcgisonline.com","basemaps.cartocdn.com","tile.openstreetmap.org"];let puts=0;
const isTile=u=>TH.some(h=>u.host==h||u.host.endsWith("."+h))||((u.host=="api.tomtom.com"||u.host.endsWith(".api.tomtom.com"))&&u.pathname.startsWith("/map/"));
self.addEventListener("install",e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(["./","./index.html"])).then(()=>self.skipWaiting()))});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n!=C&&n!=T&&n!="entregas-voz").map(n=>caches.delete(n)))).then(()=>self.clients.claim()))});
self.addEventListener("message",e=>{if(e.data=="ver"&&e.source)e.source.postMessage({ver:V});if(e.data=="skip")self.skipWaiting()});
self.addEventListener("fetch",e=>{const r=e.request;if(r.method!="GET")return;const u=new URL(r.url);
if(u.origin==location.origin){/* v8.58: página de erro do GitHub (404, 429, 5xx) nunca aparece no lugar do app nem fica guardada: vale a cópia do celular */
e.respondWith(fetch(r).then(async x=>{if(x.status>=400){const m=await caches.match(r,{ignoreSearch:true})||(r.mode=="navigate"?await caches.match("./index.html"):null);return m||x}const y=x.clone();caches.open(C).then(c=>c.put(r,y));return x}).catch(()=>caches.match(r,{ignoreSearch:true}).then(m=>m||caches.match("./index.html"))))}
else if(u.host=="cdnjs.cloudflare.com"){e.respondWith(caches.match(r).then(m=>m||fetch(r).then(x=>{const y=x.clone();caches.open(C).then(c=>c.put(r,y));return x})))}
else if(isTile(u)){e.respondWith(caches.open(T).then(async c=>{const m=await c.match(u.href);if(m)return m;
try{const x=await fetch(u.href,{mode:"cors"});if(x.ok){c.put(u.href,x.clone());if(++puts%40==0)c.keys().then(k=>{if(k.length>900)k.slice(0,200).forEach(q=>c.delete(q))})}return x}catch(err){try{return await fetch(r)}catch(e2){return Response.error()}}}))}});
