const C='fph-v6',SH='fph-share',LIB='fph-lib';
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(C).then(c=>c.addAll(['./','index.html','app.js','manifest.json','icon-192.png']).catch(()=>{})))});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C&&k!==SH&&k!==LIB).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
/* Android share sheet: screenshots, statement PDFs or a family link shared into the installed app */
async function takeShare(req){const fd=await req.formData();const c=await caches.open(SH);for(const k of await c.keys())await c.delete(k);
  const files=fd.getAll('files').filter(f=>f&&f.size&&f.size<25e6).slice(0,10);let i=0;
  for(const f of files)await c.put(new Request('shared/'+(i++)),new Response(f,{headers:{'content-type':f.type||'application/octet-stream','x-name':encodeURIComponent(f.name||'shared')}}));
  const text=[fd.get('title'),fd.get('text'),fd.get('url')].filter(Boolean).join(' ').slice(0,40000);if(text)await c.put(new Request('shared/text'),new Response(text));
  return Response.redirect(new URL('./#shared',self.registration.scope).href,303)}
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);
  if(e.request.method==='POST'&&u.origin===location.origin&&u.pathname.endsWith('/share-target')){e.respondWith(takeShare(e.request).catch(()=>Response.redirect(new URL('./',self.registration.scope).href,303)));return}
  /* screenshot & PDF readers (pinned versions on jsDelivr): keep a copy so import works offline after first use */
  if(e.request.method==='GET'&&u.hostname==='cdn.jsdelivr.net'&&/\/npm\/(tesseract|pdfjs-dist|@tesseract)/.test(u.pathname)){e.respondWith(caches.open(LIB).then(c=>c.match(e.request).then(m=>m||fetch(e.request).then(r=>{if(r.ok||r.type==='opaque')c.put(e.request,r.clone());return r}))));return}
  if(e.request.method!=='GET'||u.origin!==location.origin)return;
  /* network first; offline: the same file ignoring ?v=…, and the page itself only for page loads (never HTML in place of a script) */
  const nav=e.request.mode==='navigate';
  e.respondWith(fetch(e.request).then(r=>{if(r.ok){const cp=r.clone();caches.open(C).then(c=>c.put(e.request,cp))}return r}).catch(()=>caches.match(e.request,{ignoreSearch:!nav}).then(m=>m||(nav?caches.match('index.html',{ignoreSearch:true}).then(x=>x||caches.match('./')):Response.error()))))});
