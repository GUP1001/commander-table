const HERE = self.registration.scope, NAME = "table " + new URL(HERE).pathname;
let cur = null;
const at = async (p) => (await caches.open(NAME)).match(HERE + "~" + p);
const list = async () => { const r = await at("current"); return (cur = r ? await r.json() : null); };
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("message", (e) => { if (e.data === "handed" && e.ports[0]) e.waitUntil((async () => { let v = ""; try { const c = await self.cookieStore.get({ name: "table-key", url: HERE + "~key/" }); v = c ? c.value : ""; } catch (x) { } e.ports[0].postMessage(v); })()); });
self.addEventListener("fetch", (e) => {
  const u = new URL(e.request.url); if (e.request.method !== "GET" || !u.href.startsWith(HERE)) return;
  const p = decodeURIComponent(u.pathname.slice(new URL(HERE).pathname.length));
  if (p === "version.json" || p === "sw.js" || p === "robots.txt" || p.startsWith("x/") || p.startsWith("splash/")) return;
  if (p.startsWith("~")) return e.respondWith(new Response("", { status: 404 }));
  if (e.request.mode === "navigate") return e.respondWith(page(e.request, p, u));
  e.respondWith(file(p, e.request));
});
async function page(q, p, u) {
  try { await list(); } catch (e) { cur = null; }
  if (cur && !u.searchParams.has("start") && (p === "" || p === "index.html")) { const r = await at("f/" + cur.files["index.html"][0]); if (r) return r; }
  const g = cur && cur.files[p === "decks" || p === "decks/" ? "decks/index.html" : p];
  if (g && p !== "decks") { const r = await at("f/" + g[0]); if (r) return r; }
  if (p === "decks") return Response.redirect(HERE + "decks/", 302);
  try { return await fetch(q); } catch (e) {
    return new Response('<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Commander Table</title><body style="margin:0;height:100vh;display:grid;place-items:center;background:#1d1815;color:#eee6d8;font:17px/1.5 system-ui;text-align:center"><div style="padding:24px"><h1 style="font-size:24px">No connection</h1><p>The app has not been loaded completely yet.<br>Connect to the internet once, then it works without.</p><button onclick="location.reload()" style="font:inherit;font-weight:700;min-height:48px;padding:0 24px;border:0;border-radius:14px;background:#2f6b52;color:#fff">Try again</button></div>', { status: 200, headers: { "content-type": "text/html; charset=utf-8" } });
  }
}
async function file(p, q) {
  if (!cur) await list();
  if (!cur) return fetch(q);
  const f = cur.files[p]; if (!f) return new Response("not part of this app", { status: 404, headers: { "content-type": "text/plain" } });
  const r = await at("f/" + f[0]); if (r) return r;
  if (cur.later && cur.later[p]) return (await (going[p] = going[p] || late(p, f[0], cur.later[p]).finally(() => delete going[p]))).clone();
  return cur.lock ? new Response("missing", { status: 503 }) : fetch(q);
}
const going = {}, no = (status) => new Response("", { status });
const key = () => new Promise((ok) => { const r = indexedDB.open("table-app", 1); r.onupgradeneeded = () => r.result.createObjectStore("kv"); r.onerror = r.onblocked = () => ok(null); r.onsuccess = () => { const q = r.result.transaction("kv").objectStore("kv").get("key"); q.onsuccess = () => { r.result.close(); ok(q.result && q.result.key); }; q.onerror = () => { r.result.close(); ok(null); }; }; });
async function late(p, hash, [name, iv]) {
  try {
    const r = await fetch(HERE + (name ? "x/" + name : p), { cache: "no-cache" }); if (!r.ok) return no(r.status === 404 ? 410 : 503); let b = await r.arrayBuffer();
    if (name) { b = await crypto.subtle.decrypt({ name: "AES-GCM", iv: Uint8Array.from(atob(iv), (c) => c.charCodeAt(0)), additionalData: new TextEncoder().encode(p) }, await key(), b); b = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer(); }
    if (![...new Uint8Array(await crypto.subtle.digest("SHA-256", b))].map((x) => x.toString(16).padStart(2, "0")).join("").startsWith(hash)) return no(410);
    const res = new Response(b, { headers: { "content-type": p.endsWith(".json") ? "application/json" : "application/octet-stream" } });
    try { await (await caches.open(NAME)).put(HERE + "~f/" + hash, res.clone()); } catch (e) { /* no room: it is used and fetched again next time */ }
    return res;
  } catch (e) { return no(503); }
}
