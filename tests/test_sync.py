# -*- coding: utf-8 -*-
"""Progression partagée entre deux appareils (un iPhone et un ordinateur) par le serveur de synchronisation
(outils/sync/worker.mjs, lancé ici par outils/sync/serveur_local.mjs, base SQLite en mémoire), et bouton Installer.

Code trop court, code inconnu (Créer ou Annuler), créer un code, le rejoindre autrement écrit (seuls ses lettres et
chiffres comptent), mots et questions transmis, réglages partagés ou propres à l'appareil, changements des deux côtés
(dernière réponse gardée, compteurs et historique additionnés), pas d'aller-retour sans fin, réponse du serveur perdue
(rien compté deux fois), hors ligne puis de retour, examens blancs des deux appareils gardés, mots ajoutés par
l'utilisateur (créés, corrigés, supprimés des deux côtés, document d'une version d'avant), version plus récente refusée, arrêt, bouton Installer et critères d'installation de Chrome. Rappel chaque jour : abonnement (faux service de
notifications du serveur local), heure, texte laissé à sw.js, travail fait sur un autre appareil, notification touchée.
Lancer depuis la racine du dépôt :  py tests\\test_sync.py      (demande Node 22.13 ou plus)
"""
import hashlib
import json
import os
import re
import socket
import subprocess
import time
import unicodedata
import urllib.error
import urllib.request

from playwright.sync_api import sync_playwright

from commun import REPO, check, finish, fresh_copy, nb, new_page, serve, shot, state, wait_ready

CODE = "Tigre violet 2028"
CODE_REMIND = "Rappel du soir 2028"

# a push subscription made in the page (the browser's push service cannot be reached here): its address is the fake push
# service of the local server
FAKE_PUSH = r"""() => {
  const P = window.__push = { cur: null, n: 0 };
  const b64 = buf => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  PushManager.prototype.getSubscription = async () => P.cur;
  PushManager.prototype.subscribe = async opt => {
    const pair = await crypto.subtle.generateKey({ name: "ECDH", namedCurve: "P-256" }, true, ["deriveBits"]);
    const p256dh = b64(await crypto.subtle.exportKey("raw", pair.publicKey)), auth = b64(crypto.getRandomValues(new Uint8Array(16)));
    const endpoint = SYNC_URL + "/__push/c" + (++P.n), key = new Uint8Array(opt.applicationServerKey).slice().buffer;
    P.key = b64(key);
    return P.cur = { endpoint, options: { applicationServerKey: key }, toJSON: () => ({ endpoint, keys: { p256dh, auth } }),
      unsubscribe: async () => { P.cur = null; return true; } };
  };
}"""


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def start_server():
    port = free_port()
    proc = subprocess.Popen(["node", os.path.join(REPO, "outils", "sync", "serveur_local.mjs"), "--port", str(port)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = "http://127.0.0.1:%d" % port
    for _ in range(100):
        try:
            if json.loads(urllib.request.urlopen(url + "/sante", timeout=1).read()) == "ok":
                return proc, url
        except Exception:
            time.sleep(0.1)
    raise SystemExit("le serveur de synchronisation ne démarre pas (Node 22.13 ou plus ?)")


def key_of(code):
    """Comme l'appli : seuls les lettres et chiffres du code comptent (codeKey)."""
    k = "".join(c for c in unicodedata.normalize("NFKD", code) if not unicodedata.combining(c)).lower()
    return hashlib.sha256(("cap945:" + re.sub(r"[^a-z0-9]", "", k)).encode("utf-8")).hexdigest()


def call(url, path, method="GET", data=None):
    req = urllib.request.Request(url + path, method=method, data=None if data is None else json.dumps(data).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(req).read())
    except urllib.error.HTTPError as e:
        return {"status": e.code, **json.loads(e.read())}


def server_doc(url, code=CODE):
    return call(url, "/p/" + key_of(code))


def server_put(url, v, data, code=CODE):
    return call(url, "/p/" + key_of(code), "PUT", {"v": v, "data": data})


def sync_now(page):
    """« Synchroniser » dans Réglages, puis attendre la fin de l'échange."""
    page.click('.tab[data-view="reglages"]')
    page.click('[data-sync="now"]')
    page.wait_for_function("() => !syncing", timeout=10000)
    return page.evaluate("() => sync && sync.err")


def doc(page):
    return page.evaluate("() => canon(docOf(state))")


def same_server():
    """outils/sync est une copie du serveur de 形音义 : la comparer au dépôt xingyinyi s'il est sur cet ordinateur
    (variable XINGYINYI, sinon Documents\\Chinois_App\\xingyinyi-appli à côté de ce dépôt)."""
    print("\n— copie du serveur")
    xing = os.environ.get("XINGYINYI") or os.path.join(REPO, "..", "..", "Chinois_App", "xingyinyi-appli")
    read = lambda p: open(p, encoding="utf-8").read().replace("\r\n", "\n")
    for f in ("worker.mjs", "serveur_local.mjs", "cles_vapid.mjs"):
        theirs = os.path.join(xing, "outils", "sync", f)
        if not os.path.exists(theirs):
            print("  (dépôt xingyinyi introuvable : %s non comparé)" % f)
            continue
        check(read(theirs) == read(os.path.join(REPO, "outils", "sync", f)), "outils/sync/%s identique à celui du dépôt xingyinyi" % f)


def reminder(p, url, sync_url, errors):
    print("\n— rappel chaque jour : réglage")
    browser = p.chromium.launch(channel="chromium")   # the full Chromium: its service worker may show notifications
    ctx, page = new_page(browser, errors, offline_ok=True)
    ctx.grant_permissions(["notifications"])
    page.goto(url)
    wait_ready(page)
    page.evaluate(FAKE_PUSH)
    page.click('.tab[data-view="reglages"]')
    sw, info = page.locator('[data-remind="on"]'), lambda: nb(page.inner_text("#remind-info"))
    check(sw.is_disabled() and "Il faut d’abord un code commun" in info(), "sans code commun : pas de rappel, et pourquoi", info())
    why = page.evaluate("""() => { const P = window.PushManager, out = []; delete window.PushManager;
      renderRemind(); out.push($("#remind-info").textContent);
      Object.defineProperty(navigator, "userAgent", { get: () => "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)", configurable: true });
      renderRemind(); out.push($("#remind-info").textContent);
      delete navigator.userAgent; window.PushManager = P; renderRemind(); return out; }""")
    check("Ce navigateur ne reçoit pas" in why[0] and "sur l’écran d’accueil" in why[1], "sans notifications possibles : pourquoi (Safari sur iPhone : installer l'appli)", why)
    page.fill("#sync-code", CODE_REMIND)
    page.press("#sync-code", "Enter")
    page.click('[data-sync="create"]')
    page.wait_for_function("() => sync && !syncing && sync.at > 0")
    check(sw.is_enabled() and sw.get_attribute("aria-checked") == "false" and page.locator("#remind-at").count() == 0, "avec un code : l'interrupteur, éteint")

    settled = lambda: page.wait_for_function("() => !remindBusy")

    def wait_async(js):                              # (wait_for_function does not wait for a promise)
        for _ in range(80):
            if page.evaluate(js):
                return True
            page.wait_for_timeout(100)
        return False

    page.evaluate("""() => { window.__ask = Notification.requestPermission;
      Object.defineProperty(Notification, "permission", { get: () => window.__perm, configurable: true });
      window.__perm = "default"; Notification.requestPermission = async () => window.__perm = "denied"; }""")
    sw.click()
    settled()
    check(page.evaluate("() => !remind.on") and "Échec : notifications refusées" in info() and "Cap 945" in info(), "notifications refusées : dit, rien d'allumé", info())
    page.evaluate("""() => { window.__perm = "default"; Notification.requestPermission = async () => window.__perm = "granted"; }""")
    sw.click()
    page.wait_for_function("() => remind.on && !remindBusy")
    r = page.evaluate("() => ({ ...remind, cur: __push.cur.endpoint, key64: __push.key, zone: timeZone(), kept: readJSON('cap945.rappel') })")
    check(r["ep"] == r["cur"] and r["at"] == 1080 and r["key"] == key_of(CODE_REMIND) and r["tz"] == r["zone"] and not r["err"] and r["kept"]["ep"] == r["ep"],
          "allumé : abonné, 18 h, gardé sur l'appareil", r)
    check(r["key64"] == call(sync_url, "/__push")["key"], "abonné avec la clé publique du serveur")
    check(sw.get_attribute("aria-checked") == "true" and page.input_value("#remind-at") == "1080" and "Rappel chaque jour à 18 h 00" in nb(page.inner_text("#toast")),
          "l'heure se choisit, le message la dit", page.inner_text("#toast"))
    check("plan" not in server_doc(sync_url, CODE_REMIND)["data"], "le document partagé ne change pas")
    page.locator("#remind-box").scroll_into_view_if_needed()
    shot(page, "rappel")
    page.focus("#remind-at")
    page.select_option("#remind-at", "450")
    page.wait_for_function("() => remind.at === 450 && !remindBusy")
    check(page.evaluate("() => document.activeElement.id") == "remind-at" and "7 h 30" in nb(page.inner_text("#toast")), "7 h 30 : le serveur le sait, le focus reste sur l'heure")
    at = page.evaluate("() => [15, 30, 45].map(m => { const d = new Date(); d.setDate(d.getDate() + 1); d.setHours(7, m, 0, 0); return d.getTime(); })")
    sent = [call(sync_url, "/__cron", "POST", {"at": t})["sent"] for t in at]
    got = call(sync_url, "/__push")["got"]
    check(sent == [0, 1, 0] and len(got) == 1 and r["ep"].endswith("/" + got[0]["to"]), "demain : rien à 7 h 15, un envoi à 7 h 30, pas de second", (sent, len(got)))
    page.click('[data-remind="test"]')
    settled()
    check(len(call(sync_url, "/__push")["got"]) == 2 and "Rappel envoyé" in page.inner_text("#toast"), "Essayer : un envoi tout de suite", page.inner_text("#toast"))
    n = page.evaluate("""async () => { const calls = [], f = window.fetch; window.fetch = (u, o) => { calls.push(String(u)); return f(u, o); };
      await remindCheck(); const quiet = calls.length; remind.tz = "Asia/Tokyo"; await remindCheck(); window.fetch = f;
      return [quiet, calls.length, remind.tz === timeZone()]; }""")
    check(n == [0, 2, True], "à l'ouverture : rien si tout va bien, réabonné si le fuseau horaire a changé", n)

    print("\n— rappel chaque jour : textes")
    texts = page.evaluate("""() => {
      const t = dayNum(), out = {}, S = state.settings, first = () => { const n = remindNote(); return [n.texts[0], n.texts[1]]; };
      const iso = n => new Date((t + n) * 864e5).toISOString().slice(0, 10);
      state.words = {}; state.log = {}; state.plan = null; S.exam = "";
      out.fresh = first();
      const [a, b, c] = ORDER;
      state.words[a] = { b: 2, d: t + 1, r: 2, l: 0, t }; state.words[b] = { b: 1, d: t + 3, r: 1, l: 0, t }; state.words[c] = { b: 0, k: 1, r: 1, l: 0, t };
      state.log = { [t - 1]: { p5: 10 }, [t - 2]: { n: 4 } };
      S.exam = iso(2);
      const n = remindNote();
      out.days = n.texts.slice(0, 4); out.count = n.texts.length;
      state.plan = { day: t, done: [], items: [{ k: "mots", tag: "", n: 0, why: "" }, { k: "p5", tag: "", n: 10, why: "" }, { k: "fm", tag: "", n: 10, why: "" }] };
      out.start = first();
      state.log[t] = { p5: 10 }; out.half = first();
      state.log[t] = { p5: 10, fm: 10 }; state.words[c] = { b: 1, d: t + 1, r: 2, l: 0, t }; out.done = first();
      state.plan = null; state.log[t] = { plan: 1, p5: 10 }; out.other = first();
      return out; }""")
    body = lambda x: nb(x["body"])
    check([body(x) for x in texts["fresh"]] == ["Nouveaux mots, lecture et écoute."] * 2 and texts["fresh"][0]["title"] == "Plan du jour", "rien de commencé : les grandes lignes", texts["fresh"])
    check([body(x) for x in texts["days"]] == ["1 mot à revoir, puis lecture et écoute. Série en cours : 2 jours.", "2 mots à revoir, puis lecture et écoute.",
          "2 mots à revoir, puis lecture et écoute.", "3 mots à revoir, puis lecture et écoute."] and texts["count"] == 14, "les mots à revoir de chacun des 14 jours", texts["days"])
    check([nb(x["title"]) for x in texts["days"]] == ["Plan du jour · examen dans 2 jours", "Plan du jour · examen demain", "Plan du jour", "Plan du jour"],
          "l'examen : dans 2 jours, demain, puis plus rien", texts["days"])
    check(body(texts["start"][0]) == "Environ 10 min : Mots, Part 5, Familles de mots. Série en cours : 2 jours.", "plan du jour à faire : sa durée, ce qu'il contient", texts["start"])
    check(body(texts["half"][0]) == "Il reste environ 5 min : Mots, Familles de mots. Série en cours : 3 jours." and "Série en cours : 3 jours" in body(texts["half"][1]),
          "plan commencé : ce qui reste ; la série tient encore demain", texts["half"])
    check(all("Plan du jour terminé" in body(texts[k][0]) and "à revoir" in body(texts[k][1]) for k in ("done", "other")), "plan terminé, ici ou ailleurs", (texts["done"], texts["other"]))

    print("\n— rappel chaque jour : notification")
    page.evaluate("""() => { const t = dayNum(); state.log = { [t]: { p5: 4 } }; state.plan = null; state.words = {}; state.settings.exam = ""; save(); }""")
    check(wait_async("async () => (await (await (await caches.open('rappel-cap945')).match('note.json')).json()).log.p5 === 4"),
          "un changement : le texte est récrit de lui-même")
    sync_now(page)
    cdp = ctx.new_cdp_session(page)
    regs = []
    cdp.on("ServiceWorker.workerRegistrationUpdated", lambda e: regs.extend(e["registrations"]))
    cdp.send("ServiceWorker.enable")
    for _ in range(50):
        if any(not g["isDeleted"] for g in regs):
            break
        page.wait_for_timeout(100)
    reg = [g for g in regs if not g["isDeleted"]][-1]["registrationId"]

    def notified():
        """Un envoi arrive, comme du service de notifications : [titre, texte, étiquette] de ce que sw.js montre."""
        page.evaluate("async () => { for (const n of await (await navigator.serviceWorker.ready).getNotifications()) n.close(); }")
        cdp.send("ServiceWorker.deliverPushMessage", {"origin": url.rstrip("/"), "registrationId": reg, "data": "{}"})
        for _ in range(90):
            out = page.evaluate("async () => (await (await navigator.serviceWorker.ready).getNotifications()).map(n => [n.title, n.body, n.tag])")
            if out:
                return [nb(x) for x in out[0]] if len(out) == 1 else out
            page.wait_for_timeout(100)
        return ["", "", ""]

    day = page.evaluate("() => dayNum()")

    def other_device(log):
        s = server_doc(sync_url, CODE_REMIND)
        s["data"]["log"][str(day)] = log
        server_put(sync_url, s["v"], s["data"], CODE_REMIND)

    n = notified()
    check(n == ["Plan du jour", "Nouveaux mots, lecture et écoute.", "cap945-rappel"], "sw.js montre le texte du jour laissé par l'appli", n)
    other_device({"p5": 9})
    n = notified()
    check("déjà travaillé sur un autre appareil : la suite" in n[1], "travail fait sur un autre appareil : dit", n)
    other_device({"p5": 9, "plan": 1})
    n = notified()
    check("terminé sur un autre appareil : bravo !" in n[1], "plan terminé sur un autre appareil : dit", n)
    page.evaluate("""async () => { const c = await caches.open("rappel-cap945"), n = await (await c.match("note.json")).json();
      window.__note = JSON.stringify(n); n.day -= 1; n.url = "http://127.0.0.1:9"; n.texts[1].body = "Texte de demain"; await c.put("note.json", new Response(JSON.stringify(n))); }""")
    n = notified()
    check(n[1] == "Texte de demain", "appli pas ouverte depuis hier, serveur injoignable : le texte prévu pour ce jour", n)
    page.evaluate("async () => { await caches.delete('rappel-cap945'); }")
    n = notified()
    check(n[:2] == ["Plan du jour", "Mots, lecture et écoute : le plan du jour t’attend."], "sans texte laissé : un texte général", n)
    page.click('.tab[data-view="mots"]')
    ctx.service_workers[-1].evaluate("() => openPlan()")
    page.wait_for_function("() => current === 'progres'")
    check(True, "notification touchée, appli ouverte : Progrès")
    page.click('.tab[data-view="mots"]')
    page.goto(url + "#plan")
    page.reload()                                    # (only the hash changed: a new window loads the page)
    wait_ready(page)
    check(page.evaluate("() => current + location.hash") == "progres", "notification touchée, appli fermée : elle s'ouvre sur Progrès", page.evaluate("() => current + location.hash"))

    print("\n— rappel chaque jour : couper")
    page.evaluate(FAKE_PUSH)
    page.click('.tab[data-view="reglages"]')
    page.evaluate("() => remindCheck()")             # the page was loaded again: its fake subscription is gone
    settled()
    ep = page.evaluate("() => remind.on && !remind.err && __push.cur.endpoint === remind.ep && remind.ep")
    check(bool(ep) and page.input_value("#remind-at") == "450", "abonnement perdu par l'appareil : refait à l'ouverture, même heure", ep)
    call(sync_url, "/__push", "PUT", {"status": {ep.rsplit("/", 1)[1]: 410}})
    page.click('[data-remind="test"]')
    settled()
    check("Échec : abonnement expiré" in info(), "abonnement expiré : dit", info())
    sw.click()
    check(wait_async("async () => !remind.on && !__push.cur && !(await caches.has('rappel-cap945'))") and page.locator("#remind-at").count() == 0 and "Rappel coupé" in page.inner_text("#toast"), "coupé : désabonné, texte effacé")
    sw.click()
    page.wait_for_function("() => remind.on && !remindBusy")
    check(page.evaluate("() => [remind.at, remind.err]") == [450, ""], "rallumé : nouvel abonnement, même heure")
    page.click('[data-sync="stop"]')
    page.wait_for_function("() => !remind.on && !__push.cur")
    page.wait_for_timeout(400)
    cron = call(sync_url, "/__cron", "POST", {"at": at[1] + 864e5})
    check(sw.is_disabled() and cron == {"due": 0, "sent": 0}, "synchronisation arrêtée : le rappel aussi, le serveur a oublié l'appareil", cron)
    ctx.close()
    browser.close()


def main():
    errors = []
    same_server()
    proc, sync_url = start_server()
    site = fresh_copy("sync")
    path = os.path.join(site, "index.html")
    html = open(path, encoding="utf-8").read()
    html = re.sub(r'const SYNC_URL = "[^"]*";', 'const SYNC_URL = "%s";' % sync_url, html)
    open(path, "w", encoding="utf-8").write(html)
    httpd, url = serve(site)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx_a, a = new_page(browser, errors, offline_ok=True)                                         # the iPhone
            ctx_b, b = new_page(browser, errors, size=(1366, 768), mobile=False, offline_ok=True)         # the computer
            for page in (a, b):
                page.goto(url)
                wait_ready(page)

            print("\n— créer un code")
            a.click('.tab[data-view="reglages"]')
            a.fill("#sync-code", "abc-12")
            a.click('[data-sync="join"]')
            check("au moins 8" in a.inner_text("#sync-box"), "code trop court refusé")
            a.fill("#sync-code", "personne-ne-l-utilise")
            a.click('[data-sync="join"]')
            a.wait_for_selector('[data-sync="create"]')
            a.click('[data-sync="cancel"]')
            check(a.locator("#sync-code").count() == 1 and a.evaluate("() => sync") is None, "code inconnu : rien n'est créé sans « Créer »")
            ids = a.evaluate("() => ORDER.slice(0, 3)")
            a.evaluate("""ids => { applyGrade(ids[0], true); applyGrade(ids[1], false); recordAnswer(P5[0], true, 9000, P5[0].ans);
              state.settings.exam = '2028-01-15'; state.settings.theme = 'dark'; save(); }""", ids)
            a.fill("#sync-code", CODE)
            a.press("#sync-code", "Enter")
            a.wait_for_selector('[data-sync="create"]')
            a.click('[data-sync="create"]')
            a.wait_for_function("() => sync && !syncing && sync.at > 0", timeout=10000)
            s = server_doc(sync_url)
            check(s["v"] > 0 and s["data"]["app"] == "cap945" and ids[0] in s["data"]["words"], "code créé : la progression est sur le serveur")
            check("theme" not in s["data"]["settings"] and s["data"]["settings"]["exam"] == "2028-01-15", "réglages : le thème reste sur l'appareil, la date d'examen part")
            check("Synchronisé aujourd’hui" in nb(a.inner_text("#sync-box")), "état affiché", a.inner_text("#sync-box"))
            shot(a, "sync-iphone", full=True)

            print("\n— rejoindre le code")
            b.click('.tab[data-view="reglages"]')
            b.fill("#sync-code", "tigre-VIOLET 2028")
            b.click('[data-sync="join"]')
            b.wait_for_function("() => sync && !syncing && sync.at > 0", timeout=10000)
            sb = state(b)
            check(sb["words"].get(ids[0], {}).get("b") == 1 and sb["words"].get(ids[1], {}).get("b") == 0, "le code autrement écrit : les mots arrivent")
            check(sb["q"].get(a.evaluate("() => P5[0].id"), {}).get("r") == 1, "les questions arrivent")
            check(sb["settings"]["exam"] == "2028-01-15" and sb["settings"]["theme"] == "auto", "date d'examen reçue, thème inchangé")
            check(doc(a) == doc(b), "les deux appareils ont la même progression")
            v0 = server_doc(sync_url)["v"]
            check(not sync_now(a) and not sync_now(b) and server_doc(sync_url)["v"] == v0, "rien de nouveau : aucun envoi, pas d'aller-retour")

            print("\n— changements des deux côtés")
            r0 = sb["words"][ids[0]]["r"]
            log0 = a.evaluate("() => state.log[dayNum()]")
            a.evaluate("ids => { applyGrade(ids[0], false); applyGrade(ids[2], true); save(); }", ids)
            b.evaluate("ids => { applyGrade(ids[0], true); recordAnswer(P5[1], false, 7000, (P5[1].ans + 1) % 4); save(); }", ids)
            log_a, log_b = a.evaluate("() => state.log[dayNum()]"), b.evaluate("() => state.log[dayNum()]")
            check(not sync_now(a) and not sync_now(b) and not sync_now(a), "trois échanges sans erreur")
            check(doc(a) == doc(b), "après échange : la même progression des deux côtés")
            w = state(a)["words"][ids[0]]
            check(w["r"] == r0 + 2, "un mot révisé des deux côtés : révisions additionnées", w)
            check(state(a)["words"].get(ids[2], {}).get("b") == 1 and state(b)["q"].get(b.evaluate("() => P5[1].id"), {}).get("l") == 1
                  and state(a)["q"].get(b.evaluate("() => P5[1].id"), {}).get("l") == 1, "changements d'un seul côté : gardés")
            log = state(a)["log"][str(a.evaluate("() => dayNum()"))]
            check(all(log.get(k, 0) == log_a.get(k, 0) + log_b.get(k, 0) - log0.get(k, 0) for k in ("n", "r", "p5", "p5ok")),
                  "historique du jour additionné", (log, log_a, log_b, log0))
            v1 = server_doc(sync_url)["v"]
            check(not sync_now(b) and not sync_now(a) and server_doc(sync_url)["v"] == v1, "plus rien à échanger")

            print("\n— réponse du serveur perdue")
            r1 = state(b)["words"][ids[2]]["r"]
            b.evaluate("ids => { applyGrade(ids[2], true); save(); }", ids)

            def lose(route):
                if route.request.method == "PUT":
                    route.fetch()            # the server gets it…
                    route.abort()            # …but the answer never comes back
                else:
                    route.continue_()
            b.route(sync_url + "/p/**", lose)
            err = sync_now(b)
            check(bool(err), "réponse perdue : échec affiché", err)
            b.unroute(sync_url + "/p/**")
            check(not sync_now(b), "nouvel essai réussi")
            check(state(b)["words"][ids[2]]["r"] == r1 + 1 and server_doc(sync_url)["data"]["words"][ids[2]]["r"] == r1 + 1, "rien n'est compté deux fois")

            print("\n— réponse perdue, puis fusion par l'autre appareil")
            r2 = state(b)["words"][ids[2]]["r"]
            today = str(b.evaluate("() => dayNum()"))
            lr = state(b)["log"][today].get("r", 0)
            b.evaluate("ids => { applyGrade(ids[2], true); save(); }", ids)
            b.route(sync_url + "/p/**", lose)
            check(bool(sync_now(b)), "réponse perdue de nouveau")
            b.unroute(sync_url + "/p/**")
            a.evaluate("ids => { applyGrade(ids[1], true); save(); }", ids)
            check(not sync_now(a) and state(a)["words"][ids[2]]["r"] == r2 + 1, "l'autre appareil reçoit l'envoi arrivé et le fusionne avec le sien")
            check(not sync_now(b) and not sync_now(a), "nouvel essai, puis échange")
            check(state(b)["words"][ids[2]]["r"] == r2 + 1 and state(a)["words"][ids[2]]["r"] == r2 + 1 and doc(a) == doc(b),
                  "envoi perdu puis fusionné ailleurs : rien n'est compté deux fois", (state(b)["words"][ids[2]], r2))
            check(state(b)["log"][today]["r"] == state(a)["log"][today]["r"] == lr + 2, "… ni dans l'historique du jour (une révision de chaque côté)",
                  (state(b)["log"][today], lr))

            print("\n— même mot, le même jour, sur les deux appareils")
            b.evaluate("ids => { applyGrade(ids[0], true); save(); }", ids)           # the earlier review
            b.wait_for_timeout(30)
            a.evaluate("ids => { applyGrade(ids[0], false); save(); }", ids)          # the later one
            wa = state(a)["words"][ids[0]]
            check(not sync_now(a) and not sync_now(b) and not sync_now(a), "échanges réussis")
            w1, w2 = state(a)["words"][ids[0]], state(b)["words"][ids[0]]
            check(w1["b"] == w2["b"] == wa["b"] == 0 and w1["at"] == w2["at"] == wa["at"], "la révision la plus récente l'emporte, même le même jour", (wa, w1, w2))

            print("\n— hors ligne")
            ctx_a.set_offline(True)
            a.evaluate("() => { recordAnswer(P5[2], true, 8000, P5[2].ans); save(); }")
            err = sync_now(a)
            check(err and "réseau" in err, "hors ligne : échec expliqué", err)
            check("Échec" in a.inner_text("#sync-box"), "hors ligne : échec affiché")
            ctx_a.set_offline(False)
            check(not sync_now(a) and not sync_now(b), "réseau revenu : échange réussi")
            check(state(b)["q"].get(a.evaluate("() => P5[2].id"), {}).get("r") == 1, "la réponse donnée hors ligne arrive")

            print("\n— même question, pour la première fois sur les deux appareils")
            b.evaluate("""() => { const q = P5[3]; recordAnswer(q, true, 8000, q.ans); state.q[q.id].s = state.q[q.id].t = dayNum() - 3; state.q[q.id].at -= 3 * 864e5; save(); }""")
            a.evaluate("() => { const q = P5[3]; recordAnswer(q, false, 8000, (q.ans + 1) % 4); save(); }")
            check(not sync_now(a) and not sync_now(b) and not sync_now(a), "échanges réussis")
            q = [page.evaluate("() => { const s = state.q[P5[3].id], t = dayNum(); return [s.r, s.f, s.s - t, s.t - t]; }") for page in (a, b)]
            check(q[0] == q[1] == [2, 0, -3, 0], "le jour de la première réponse est le plus ancien des deux", q)

            print("\n— examens blancs")
            for page, t in ((a, 1000), (b, 2000)):
                page.evaluate("""t => { state.mocks.unshift({ at: Date.now() - t, format: 'half', parts: {}, L: { score: 400 }, R: { score: 380 },
                  total: 780, readMs: 0, ...(t > 1500 ? { exam: 1, partMs: { p5: 6e5, p6: 5e5, p7: 3e6 } } : {}) }); save(); }""", t)
            check(not sync_now(a) and not sync_now(b) and not sync_now(a), "échanges réussis")
            check(len(state(a)["mocks"]) == 2 and len(state(b)["mocks"]) == 2, "les examens blancs des deux appareils sont gardés")
            check([m.get("exam") for m in state(a)["mocks"]] == [None, 1], "un examen réservé garde son numéro sur l'autre appareil")
            check(state(a)["mocks"][1].get("partMs") == {"p5": 600000, "p6": 500000, "p7": 3000000}, "et son temps de lecture par partie")

            print("\n— mes mots")
            card = """([id, en, fr, at]) => { state.mine[id] = { en, fr, ex: "", exfr: "", note: "", at: Date.now() + at }; save(); buildOrder(); }"""
            drop = """([id, at]) => { state.mine[id] = { at: Date.now() + at, del: 1 }; delete state.words[id]; save(); buildOrder(); }"""
            mine = lambda page: {k: (w.get("en"), w.get("fr")) for k, w in state(page)["mine"].items()}
            lone, both, gone = "m-aaaaaaaa1", "m-bbbbbbbb2", "m-cccccccc3"
            a.evaluate(card, [lone, "laptop", "ordinateur portable", 0])
            b.evaluate(card, [both, "booth", "stand", 0])
            b.evaluate("id => { applyGrade(id, true); save(); }", both)
            b.evaluate(card, [gone, "venue", "lieu", 0])
            check(not sync_now(a) and not sync_now(b) and not sync_now(a), "échanges réussis")
            check(mine(a) == mine(b) and set(mine(a)) == {lone, both, gone} and state(a)["words"][both]["b"] == 1, "les cartes créées de chaque côté sont sur les deux, avec leur progression", mine(a))
            check(a.evaluate("() => [VLISTS[0].id, VLISTS[0].ids.length, ORDER.filter(isMine).length]".replace("isMine", "id => id.startsWith('m-')")) == ["mine", 3, 3],
                  "elles se révisent sans rouvrir l'appli")
            b.evaluate(card, [both, "booth", "stand, cabine", 2000])
            a.evaluate(card, [both, "booth", "isoloir", 1000])
            a.evaluate(drop, [gone, 1000])
            b.evaluate("id => { applyGrade(id, true); save(); }", gone)
            check(not sync_now(a) and not sync_now(b) and not sync_now(a), "échanges réussis")
            check(mine(a)[both] == mine(b)[both] == ("booth", "stand, cabine"), "corrigée des deux côtés : la dernière correction", (mine(a), mine(b)))
            check(all(state(page)["mine"][gone].get("del") == 1 and gone not in state(page)["words"] and page.evaluate("id => !WBYID.has(id)", gone) for page in (a, b)),
                  "supprimée d'un côté : elle ne revient pas, même révisée de l'autre", (state(a)["mine"][gone], state(b)["mine"][gone]))
            a.click('.tab[data-view="mots"]')
            a.evaluate("id => { vstudy.cur = id; vstudy.turned = true; renderVocab(); }", lone)
            b.evaluate(drop, [lone, 3000])
            b.click('.tab[data-view="reglages"]')
            check(not sync_now(b), "supprimée sur l'ordinateur…")
            a.evaluate("() => syncNow()")
            a.wait_for_function("() => !syncing", timeout=10000)
            check(a.evaluate("id => !WBYID.has(id) && vstudy.cur !== id && !vstudy.turned", lone) and "laptop" not in a.inner_text("#vcard"),
                  "… pendant qu'elle est retournée sur l'iPhone : la carte suivante prend sa place")
            b.evaluate(card, [lone, "laptop", "ordinateur portable", 4000])
            check(not sync_now(b) and not sync_now(a), "échanges réussis")
            s = server_doc(sync_url)
            older = {k: v for k, v in s["data"].items() if k != "mine"}
            check(server_put(sync_url, s["v"], older).get("v"), "document d'une version d'avant, sans « mine »")
            check(not sync_now(a) and not sync_now(b) and set(mine(a)) == set(mine(b)) == {lone, both, gone} and "mine" in server_doc(sync_url)["data"] and doc(a) == doc(b),
                  "les cartes restent, et reviennent sur le serveur", (mine(a), mine(b)))
            v2 = server_doc(sync_url)["v"]
            check(not sync_now(a) and not sync_now(b) and server_doc(sync_url)["v"] == v2, "plus rien à échanger")

            print("\n— double appui sur « Synchroniser »")
            a.click('[data-sync="stop"]')
            a.fill("#sync-code", CODE)
            a.evaluate("() => { const b = document.querySelector('[data-sync=\"join\"]'); b.click(); b.click(); }")   # two taps at once
            try:
                a.wait_for_function("() => sync && sync.at > 0 && !syncing", timeout=10000)
                joined = True
            except Exception:
                joined = False
            check(joined and not a.evaluate("() => sync.err") and doc(a) == doc(b), "double appui : le code est rejoint quand même")

            print("\n— version plus récente")
            s = server_doc(sync_url)
            newer = dict(s["data"], fmt=99)
            check(server_put(sync_url, s["v"], newer).get("v"), "document d'une version future écrit sur le serveur")
            a.evaluate("() => { state.settings.p5Size = 10; save(); }")
            err = sync_now(a)
            check(err and "plus récente" in err, "document d'une version plus récente : refusé, sans rien changer", err)
            check(state(a)["settings"]["p5Size"] == 10, "progression d'ici intacte")

            print("\n— arrêt")
            a.click('[data-sync="stop"]')
            check(a.evaluate("() => sync") is None and a.evaluate("() => localStorage.getItem('cap945.sync-base')") is None
                  and a.locator("#sync-code").count() == 1, "arrêt : le code est oublié sur cet appareil")
            check(len(state(a)["words"]) >= 3, "arrêt : la progression reste")

            print("\n— installer sur l'ordinateur")
            b.evaluate("""() => { const e = new Event('beforeinstallprompt', { cancelable: true });
              e.prompt = () => { window.__prompted = true; }; e.userChoice = Promise.resolve({ outcome: 'accepted' }); window.dispatchEvent(e); }""")
            b.click('.tab[data-view="reglages"]')
            check(b.locator("#app-install").count() == 1, "Réglages : bouton Installer")
            shot(b, "sync-ordinateur", full=True)
            b.click("#app-install")
            b.wait_for_function("() => !document.querySelector('#app-install')")
            check(b.evaluate("() => window.__prompted") is True, "Installer : la demande du navigateur s'ouvre")
            b.evaluate("() => navigator.serviceWorker.ready")
            cdp = ctx_b.new_cdp_session(b)
            errs = cdp.send("Page.getInstallabilityErrors").get("installabilityErrors", [])
            check(errs == [], "Chrome : l'appli remplit les critères d'installation", errs)
            ctx_a.close()
            ctx_b.close()
            browser.close()
            reminder(p, url, sync_url, errors)
    finally:
        proc.terminate()
        httpd.shutdown()
    # a 409 is the server's normal answer to an old version, a 410 to a subscription that has expired; Chromium has no push
    # service in the tests' windows
    errors[:] = [e for e in errors if not re.search(r"409 \(Conflict\)|410 \(Gone\)|Push API in incognito", e)]
    finish(errors)


if __name__ == "__main__":
    main()
