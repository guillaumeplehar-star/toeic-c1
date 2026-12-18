/* Cap 945 : service worker.
   Réseau d’abord (4 s au plus), copie locale sinon : l’appli marche hors ligne et prend d’elle-même
   la banque de questions mise à jour dans banque/ dès qu’il y a du réseau. */
const VERSION = "a117ff13dc";
const CACHE = "cap945-" + VERSION;
const CORE = ["index.html", "manifest.webmanifest", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "icon-maskable-512.png"];
const EXTRA = ["fonts/andika-400-ext.woff2", "fonts/andika-400-latin.woff2", "fonts/andika-700-ext.woff2", "fonts/andika-700-latin.woff2", "banque/banque.json", "banque/mots-bureau.tsv", "banque/mots-rh.tsv", "banque/mots-finance.tsv", "banque/mots-commerce.tsv", "banque/mots-production.tsv", "banque/mots-voyages.tsv", "banque/mots-locaux.tsv", "banque/mots-loisirs.tsv", "banque/mots-pieges.tsv", "banque/mots-liens.tsv", "banque/part5-a.tsv", "banque/part5-b.tsv", "banque/part5-c.tsv", "banque/part5-d.tsv", "banque/part5-e.tsv", "banque/part2-a.tsv", "banque/part2-b.tsv", "banque/part2-c.tsv", "banque/part3-a.json", "banque/part3-b.json", "banque/part3-c.json", "banque/part3-d.json", "banque/part4-a.json", "banque/part4-b.json", "banque/part4-c.json", "banque/part6-a.json", "banque/part6-b.json", "banque/part7-a.json", "banque/part7-b.json", "banque/part7-c.json", "banque/part7-d.json", "banque/part7-e.json", "banque/part2-xa.tsv", "banque/part3-xa.json", "banque/part4-xa.json", "banque/part5-xa.tsv", "banque/part6-xa.json", "banque/part7-xa.json", "banque/part2-xb.tsv", "banque/part3-xb.json", "banque/part4-xb.json", "banque/part5-xb.tsv", "banque/part6-xb.json", "banque/part7-xb.json", "banque/part2-xc.tsv", "banque/part3-xc.json", "banque/part4-xc.json", "banque/part5-xc.tsv", "banque/part6-xc.json", "banque/part7-xc.json", "banque/familles-a.tsv", "banque/reformulations-a.tsv", "banque/collocations-a.tsv", "banque/fiches.json"];

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(async cache => {
    await cache.addAll(CORE.map(u => new Request(u, { cache: "reload" })));
    await Promise.all(EXTRA.map(u => cache.add(new Request(u, { cache: "reload" })).catch(() => {})));
  }).then(() => self.skipWaiting()));
});

self.addEventListener("activate", event => {
  event.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith("cap945-") && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

function keyOf(url) {
  const u = new URL(url);
  u.search = ""; u.hash = "";
  if (u.pathname.endsWith("/")) u.pathname += "index.html";
  return u.href;
}
function clean(res) {   // a redirected response cannot answer a page navigation
  return res.redirected ? res.blob().then(b => new Response(b, { status: res.status, statusText: res.statusText, headers: res.headers })) : res;
}

/* Le rappel chaque jour (Réglages › Rappel) : le serveur de synchronisation l’envoie à l’heure choisie, sans connaître le
   plan du jour ; l’appli a laissé les textes d’aujourd’hui et des jours suivants dans un cache à part (remindNote). Le
   document du serveur dit ce que les autres appareils ont fait aujourd’hui. */
self.addEventListener("push", event => {
  event.waitUntil(reminder().then(t => self.registration.showNotification(t.title, {
    body: t.body, tag: "cap945-rappel", lang: "fr", icon: "icon-192.png" })));
});
async function reminder() {
  let text = { title: "Plan du jour", body: "Mots, lecture et écoute\u202f: le plan du jour t’attend." };
  try {
    const note = await (await (await caches.open("rappel-cap945")).match("note.json")).json();
    const d = new Date(Date.now() - 4 * 3600e3);   // the day starts at 4:00, as in the app (dayNum)
    const today = Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5), i = today - note.day;
    text = note.texts[i] || text;
    const here = i ? {} : note.log;
    if (here.plan) return text;
    const res = await fetch(`${note.url}/p/${note.key}`, { cache: "no-store", signal: AbortSignal.timeout(6000) });
    const there = (await res.json()).data.log[today] || {};
    if (there.plan) return { ...text, body: "Plan du jour terminé sur un autre appareil\u202f: bravo\u202f!" };
    if (Object.keys(there).some(k => there[k] > (here[k] || 0)))
      return { ...text, body: "Tu as déjà travaillé sur un autre appareil\u202f: la suite du plan t’attend." };
  } catch (e) {}                                   // no note, offline: what is known here
  return text;
}
self.addEventListener("notificationclick", event => {
  event.notification.close();
  event.waitUntil(openPlan());
});
async function openPlan() {                        // in the app's window if it is open (形音义 has the same origin), otherwise in a new one
  const wins = (await self.clients.matchAll({ type: "window", includeUncontrolled: true })).filter(w => w.url.startsWith(self.registration.scope));
  const w = wins.find(x => x.focused) || wins[0];
  if (!w) return self.clients.openWindow("./#plan");
  w.postMessage({ plan: true });
  return w.focus().catch(() => {});
}

self.addEventListener("fetch", event => {
  const req = event.request;
  if (req.method !== "GET" || new URL(req.url).origin !== self.location.origin) return;
  const key = keyOf(req.url);
  const network = fetch(req.url, { cache: "no-cache", credentials: "same-origin" });
  // keep a copy of every good answer, even when it arrives after the 4 s fallback
  event.waitUntil(network.then(res => {
    if (!res.ok) return;
    const copy = res.clone();
    return caches.open(CACHE).then(cache => cache.put(key, copy));
  }).catch(() => {}));
  event.respondWith(answer(req, key, network));
});

async function answer(req, key, network) {
  const cached = await caches.open(CACHE).then(cache => cache.match(key));
  const net = network.then(res => (req.mode === "navigate" ? clean(res) : res));
  if (!cached) return net.catch(() => Response.error());
  return new Promise(resolve => {
    const timer = setTimeout(() => resolve(cached), 4000);
    net.then(res => { clearTimeout(timer); resolve(res.ok ? res : cached); },
             () => { clearTimeout(timer); resolve(cached); });
  });
}
