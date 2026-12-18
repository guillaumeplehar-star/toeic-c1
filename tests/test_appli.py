# -*- coding: utf-8 -*-
"""Test de Cap 945 : vocabulaire, Part 5, Part 2, dictée, Progrès, Réglages, sauvegarde, reprise, hors ligne.

    py tests\\test_appli.py

Banque de test figée (tests/donnees/banque) : 10 mots en deux thèmes, 12 questions de Part 5, 8 de Part 2.
Captures d'écran dans tests/sortie/captures.
"""
import json
import os
import re

from playwright.sync_api import sync_playwright

from commun import CAPTURES, check, finish, fresh_copy, new_page, nb, serve, shot, state, wait_ready


def today(page):
    return page.evaluate("() => dayNum()")


def vocab(page, errors):
    print("\n— vocabulaire")
    check(page.evaluate("() => current") == "mots", "l'appli s'ouvre sur Mots")
    check(page.evaluate("() => WORDS.length") == 10, "10 mots chargés", page.evaluate("() => WORDS.length"))
    counts = "".join(nb(page.inner_text("#counts")).split())
    check("0àrevoir" in counts and "10nouveaux" in counts, "compteurs : 0 à revoir, 10 nouveaux", counts)
    check(page.is_visible("#v-turn") and page.is_hidden("#v-grades"), "carte face anglaise, bouton « Voir la réponse »")
    said = page.evaluate("() => window.__said.length")
    shot(page, "mots-recto")
    page.click("#v-turn")
    check(page.is_visible("#v-grades") and page.is_visible(".v-back"), "la réponse s'affiche avec × et √")
    check(page.is_visible(".v-back mark"), "le mot est surligné dans l'exemple")
    shot(page, "mots-verso")
    first = page.evaluate("() => vstudy.cur")
    page.click('.grade[data-g="1"]')
    c = state(page)["words"][first]
    check(c["b"] == 1 and c["d"] == today(page) + 1, "√ : seau 1, revient demain", c)
    # × then four other cards: the missed word comes back
    missed = page.evaluate("() => vstudy.cur")
    page.click("#v-turn")
    page.click('.grade[data-g="0"]')
    c = state(page)["words"][missed]
    check(c["b"] == 0 and "k" in c, "× : seau 0, à reprendre", c)
    seen = []
    for _ in range(4):
        seen.append(page.evaluate("() => vstudy.cur"))
        page.click("#v-turn")
        page.click('.grade[data-g="1"]')
    check(missed not in seen, "le mot raté ne revient pas tout de suite", seen)
    check(page.evaluate("() => vstudy.cur") == missed, "il revient après quatre autres cartes", page.evaluate("() => vstudy.cur"))
    check("À reprendre" in page.inner_text(".v-meta"), "étiquette « À reprendre »", page.inner_text(".v-meta"))
    # keyboard
    page.keyboard.press("Space")
    check(page.is_visible("#v-grades"), "Espace tourne la carte")
    page.keyboard.press("2")
    check(state(page)["words"][missed]["b"] == 1, "la touche 2 note √")
    cur = page.evaluate("() => WBYID.get(vstudy.cur).en")
    page.wait_for_function("en => window.__said.some(s => s.text === en)", arg=cur, timeout=3000)
    check(page.evaluate("() => window.__said.length") > said, "le mot est lu à voix haute")
    voices = {s["voice"] for s in page.evaluate("() => window.__said")}
    check(not voices & {"Zarvox", "Thomas"}, "ni voix fantaisie ni voix française", voices)
    # French first
    page.click('.tab[data-view="reglages"]')
    page.click('[data-set="firstSide"][data-v="fr"]')
    page.click('.tab[data-view="mots"]')
    w = page.evaluate("() => WBYID.get(vstudy.cur)")
    check(nb(w["fr"]).split(";")[0].strip() in nb(page.inner_text(".v-front")), "face française d'abord", page.inner_text(".v-front"))
    page.click("#v-turn")
    check(page.is_visible(".v-back .v-en"), "l'anglais au verso")
    page.click('.tab[data-view="reglages"]')
    page.click('[data-set="firstSide"][data-v="en"]')
    # word list
    page.click('.tab[data-view="mots"]')
    page.click("#v-browse")
    page.fill("#w-q", "factur")
    check(page.locator(".wrow").count() == 1 and "invoice" in page.inner_text(".wrow"), "recherche en français sans accent")
    page.click(".wrow")
    check(page.is_visible(".wmore .v-ex"), "un mot de la liste s'ouvre sur son exemple")
    shot(page, "mots-liste")
    page.keyboard.press("Escape")
    check(page.is_hidden("#sheet"), "Échap ferme la feuille")


def part5(page, errors):
    print("\n— Part 5")
    page.click('.tab[data-view="lecture"]')
    check(page.is_visible("#p5-home") and "Part 5" in page.inner_text("#p5-home"), "accueil de la Part 5")
    page.click('[data-set="p5Size"][data-v="10"]')
    page.click('#p5-home [data-act="start"]')
    check(page.is_visible("#p5-run"), "la série commence")
    check(page.is_visible("#p5-text .gap"), "la phrase montre le trou")
    shot(page, "p5-question")
    q = page.evaluate("() => curQ('p5')")
    page.click('#p5-opts .opt[data-c="%d"]' % q["ans"])
    check(page.is_visible("#p5-fb") and "Bonne réponse" in page.inner_text("#p5-fb"), "bonne réponse : correction affichée")
    check(page.is_visible("#p5-text .fill.ok"), "le trou est rempli par la bonne réponse")
    shot(page, "p5-correction")
    page.click('#p5-fb [data-act="next"]')
    q2 = page.evaluate("() => curQ('p5')")
    wrong = (q2["ans"] + 1) % 4
    page.keyboard.press(str(wrong + 1))
    check("Raté" in page.inner_text("#p5-fb"), "mauvaise réponse au clavier : « Raté »")
    s = state(page)["q"][q2["id"]]
    check(s["e"] == 1 and s["d"] == today(page) + 1 and s["f"] == 0, "la question ratée entre au carnet d'erreurs (demain)", s)
    page.keyboard.press("Enter")
    check(page.evaluate("() => state.runs.p5.i") == 2, "Entrée passe à la suivante")
    # reload in the middle: the series is offered again, the answered question is not asked twice
    q3 = page.evaluate("() => curQ('p5')")
    page.click('#p5-opts .opt[data-c="%d"]' % q3["ans"])
    page.reload()
    wait_ready(page)
    check(page.evaluate("() => current") == "lecture", "rechargée sur Lecture")
    check("Série en cours" in page.inner_text("#p5-home"), "la série en cours est proposée")
    page.click('#p5-home [data-act="resume"]')
    check(page.is_visible("#p5-fb") and page.locator("#p5-opts .opt[aria-disabled=\"true\"]").count() == 4, "la question déjà répondue reste corrigée")
    check(len(state(page)["runs"]["p5"]["ans"]) == 3, "trois réponses gardées")
    page.click('#p5-fb [data-act="next"]')
    while page.evaluate("() => !!state.runs.p5"):
        q = page.evaluate("() => curQ('p5')")
        page.click('#p5-opts .opt[data-c="%d"]' % q["ans"])
        page.click('#p5-fb [data-act="next"]')
    done = nb(page.inner_text("#p5-done"))
    check("Série terminée" in done and "9 / 10" in done, "résultat : 9 / 10", done[:120])
    check(page.locator("#p5-done .errlist details").count() == 1, "une erreur à revoir")
    shot(page, "p5-resultat", full=True)
    page.click('#p5-done [data-act="home"]')
    check("Carnet d’erreurs" in page.inner_text("#p5-home"), "le carnet d'erreurs est annoncé")
    # the mistake due comes first in the next series
    page.evaluate("id => { state.q[id].d = dayNum(); save(); }", q2["id"])
    ids = page.evaluate("() => pickSeries('p5', 10, '')")
    check(q2["id"] in ids, "l'erreur due revient dans la série suivante")
    page.evaluate("id => { state.q[id].d = dayNum() + 1; save(); }", q2["id"])
    # exam mode
    page.click('[data-set="p5Mode"][data-v="exam"]')
    page.click('#p5-home [data-act="start"]')
    check(page.evaluate("() => state.runs.p5.left") == 10 * 20000, "examen : 20 s par question")
    check(":" in page.inner_text("#p5-clock"), "le chronomètre décompte", page.inner_text("#p5-clock"))
    for k in range(3):
        page.click('#p5-opts .opt[data-c="0"]')
        page.wait_for_function("k => state.runs.p5.i === k", arg=k + 1)
    check(page.is_hidden("#p5-fb"), "pas de correction pendant l'examen")
    page.evaluate("() => { state.runs.p5.left = 800; live.p5.resumedAt = Date.now(); }")
    page.wait_for_selector("#p5-done:not([hidden])", timeout=4000)
    done = nb(page.inner_text("#p5-done"))
    check("Temps écoulé" in done and "/ 10" in done, "temps écoulé : les questions restantes comptent fausses", done[:120])
    page.click('#p5-done [data-act="home"]')
    page.click('[data-set="p5Mode"][data-v="train"]')
    # one skill only
    page.click('#p5-home [data-tag="prep"]')
    page.click('#p5-home [data-act="start"]')
    tags = page.evaluate("() => state.runs.p5.ids.map(id => QBYID.get(id).tag)")
    check(tags and set(tags) == {"prep"}, "filtre par compétence", tags)
    page.click("#p5-stop")
    check("Série arrêtée" in page.inner_text("#p5-done") or "Aucune réponse" in page.inner_text("#p5-done"), "Arrêter montre le bilan")
    page.click('#p5-done [data-act="home"]')
    page.click('#p5-home [data-tag=""]')


def part2(page, errors):
    print("\n— Part 2")
    page.click('.tab[data-view="ecoute"]')
    check("voix" in page.inner_text("#p2-home") and "Accent" in page.inner_text("#p2-home"), "les voix trouvées sont annoncées", page.inner_text("#p2-home"))
    page.click('[data-set="p2Size"][data-v="10"]')
    page.evaluate("() => { window.__said.length = 0; }")
    page.click('#p2-home [data-act="start"]')
    page.wait_for_function("() => window.__said.length >= 4 && !document.querySelector('#p2-replay').hidden", timeout=6000)
    said = page.evaluate("() => window.__said")
    q = page.evaluate("() => curQ('p2')")
    check(said[0]["text"] == q["text"] and said[1]["text"].startswith("A. ") and said[3]["text"].startswith("C. "),
          "la question puis les réponses A, B, C sont lues", [s["text"] for s in said[:4]])
    check(said[0]["voice"] != said[1]["voice"], "deux voix différentes", (said[0]["voice"], said[1]["voice"]))
    check(page.is_hidden("#p2-fb") and q["text"] not in page.inner_text("#p2-run"), "rien n'est écrit avant la réponse")
    shot(page, "p2-ecoute")
    page.click("#p2-replay")
    page.wait_for_function("() => window.__said.length >= 8", timeout=6000)
    check(True, "Réécouter relit la question et les réponses")
    page.click('#p2-opts .opt[data-c="%d"]' % ((q["ans"] + 1) % 3))
    check(page.is_visible("#p2-fb .tr-opts") and q["text"] in page.inner_text("#p2-fb"), "après la réponse : texte, correction et explication")
    check(page.locator("#p2-fb .tr-opts li.ok").count() == 1 and page.locator("#p2-fb .tr-opts li.ko").count() == 1, "bonne et mauvaise réponses marquées")
    shot(page, "p2-correction", full=True)
    check(state(page)["q"][q["id"]]["e"] == 1, "erreur notée au carnet")
    page.click("#p2-stop")
    page.click('#p2-done [data-act="home"]')
    # exam: no answer within 5 s counts wrong, then the next item
    page.click('[data-set="p2Mode"][data-v="exam"]')
    page.click('#p2-home [data-act="start"]')
    q = page.evaluate("() => curQ('p2')")
    page.wait_for_selector("#p2-window:not([hidden])", timeout=6000)
    check(page.is_hidden("#p2-replay"), "examen : pas de réécoute")
    page.wait_for_function("() => state.runs.p2 && state.runs.p2.i === 1", timeout=9000)
    s = state(page)["q"][q["id"]]
    check(s["l"] >= 1 and s["a"] == -1, "sans réponse en 5 s : compté faux, question suivante", s)
    page.click("#p2-stop")
    check("Pas de réponse" in page.inner_text("#p2-done") or "/ 1" in nb(page.inner_text("#p2-done")), "bilan de l'examen")
    page.click('#p2-done [data-act="home"]')
    page.click('[data-set="p2Mode"][data-v="train"]')


def reading_sets(page, errors):
    print("\n— Parts 6 et 7")
    page.click('.tab[data-view="lecture"]')
    page.click('#p5-home [data-part="p6"]')
    check(page.is_visible("#p6-home") and "Part 6" in page.inner_text("#p6-home"), "Lecture : on passe à la Part 6")
    page.click('#p6-home [data-act="start"]')
    check(page.locator("#p6-run .blank[data-b]").count() == 4, "texte à quatre trous")
    s = page.evaluate("() => curSet('p6')")
    for i, q in enumerate(s["qs"]):
        page.click('#p6-run .opt[data-qi="%d"][data-c="%d"]' % (i, q["ans"] if i else (q["ans"] + 1) % 4))
    first = s["qs"][0]
    check(first["opts"][(first["ans"] + 1) % 4] in page.inner_text('#p6-run .doc'), "le mot choisi s'écrit dans le trou")
    shot(page, "p6-texte", full=True)
    page.click('#p6-run [data-act="check"]')
    check(page.locator("#p6-run .sqfb:not([hidden])").count() == 4, "correction de chaque trou")
    check(page.locator("#p6-run .blank.ko").count() == 1 and page.locator("#p6-run .blank.ok").count() == 3, "trous corrigés dans le texte")
    st = state(page)["q"]
    check(st["6t-001-1"]["e"] == 1 and st["6t-001-2"]["f"] == 1, "chaque question du texte a sa fiche (carnet d'erreurs)")
    shot(page, "p6-correction", full=True)
    page.click('#p6-run [data-act="next"]')
    check("Série terminée" in page.inner_text("#p6-done") and "3 / 4" in nb(page.inner_text("#p6-done")), "bilan du texte : 3 / 4")
    page.click('#p6-done [data-act="home"]')

    page.click('#p6-home [data-part="p7"]')
    page.click('#p7-home [data-tag="multiple"]')
    page.click('#p7-home [data-act="start"]')
    check(page.locator("#p7-run .doc").count() == 2 and page.locator("#p7-run .tbl").count() == 1, "lot double avec un tableau")
    s = page.evaluate("() => curSet('p7')")
    for q in s["qs"]:
        page.keyboard.press(str(q["ans"] + 1))
    check(page.locator("#p7-run .opt.sel").count() == 5, "au clavier : une réponse par question, dans l'ordre")
    page.reload()
    wait_ready(page)
    check("Série en cours" in page.inner_text("#p7-home"), "Part 7 : série reprise après un rechargement")
    page.click('#p7-home [data-act="resume"]')
    check(page.locator("#p7-run .opt.sel").count() == 5, "les choix faits sont gardés")
    page.keyboard.press("Enter")
    check("Documents croisés" in page.inner_text("#p7-run") and page.locator("#p7-run .opt.ok").count() == 5, "Entrée valide : tout juste, types affichés")
    shot(page, "p7-correction", full=True)
    page.keyboard.press("Enter")
    check("5 / 5" in nb(page.inner_text("#p7-done")), "bilan 5 / 5")
    page.click('#p7-done [data-act="home"]')
    page.click('#p7-home [data-tag=""]')
    page.click('[data-set="p7Mode"][data-v="exam"]')
    page.click('#p7-home [data-act="start"]')
    nq = page.evaluate("() => state.runs.p7.ids.reduce((n, id) => n + SBYID.get(id).qs.length, 0)")
    check(page.evaluate("() => state.runs.p7.left") == nq * 60000, "Part 7 examen : une minute par question")
    page.click('#p7-run .opt[data-qi="0"][data-c="0"]')
    page.evaluate("() => { state.runs.p7.left = 600; live.p7.resumedAt = Date.now(); }")
    page.wait_for_selector("#p7-done:not([hidden])", timeout=4000)
    check("Temps écoulé" in page.inner_text("#p7-done"), "temps écoulé : le lot en cours compte avec ce qui est coché")
    page.click('#p7-done [data-act="home"]')
    page.click('[data-set="p7Mode"][data-v="train"]')
    page.click('#p7-home [data-part="p5"]')


def listening_sets(page, errors):
    print("\n— Parts 3 et 4")
    page.click('.tab[data-view="ecoute"]')
    page.click('#p2-home [data-part="p3"]')
    page.click('[data-set="p3Size"][data-v="3"]')
    page.evaluate("() => { window.__said.length = 0; }")
    page.click('#p3-home [data-act="start"]')
    s = page.evaluate("() => curSet('p3')")
    page.wait_for_function("n => window.__said.length >= n && !document.querySelector('#p3-replay').hidden", arg=len(s["lines"]), timeout=8000)
    said = page.evaluate("() => window.__said")
    check([x["text"] for x in said[:len(s["lines"])]] == [l[1] for l in s["lines"]], "toute la conversation est lue, réplique après réplique")
    sex = {"Samantha": "f", "Karen": "f", "Daniel": "m"}
    good = all(sex.get(said[i]["voice"]) == s["speakers"][l[0]] for i, l in enumerate(s["lines"]))
    check(good, "voix de femme pour la femme, voix d'homme pour l'homme", [(l[0], said[i]["voice"]) for i, l in enumerate(s["lines"])])
    if "M2" in s["speakers"]:
        m1 = next(said[i] for i, l in enumerate(s["lines"]) if l[0] == "M")
        m2 = next(said[i] for i, l in enumerate(s["lines"]) if l[0] == "M2")
        check(m1["pitch"] != m2["pitch"] or m1["voice"] != m2["voice"], "deux hommes : deux voix ou deux hauteurs")
    check(page.locator("#p3-run .sq").count() == 3 and s["lines"][0][1] not in page.inner_text("#p3-run"), "les questions sont écrites, la conversation non")
    for i, q in enumerate(s["qs"]):
        page.click('#p3-run .opt[data-qi="%d"][data-c="%d"]' % (i, q["ans"]))
    page.click('#p3-run [data-act="check"]')
    check(s["lines"][0][1] in page.inner_text("#p3-fb") and "Homme" in page.inner_text("#p3-fb"), "après la réponse : la transcription, avec qui parle")
    shot(page, "p3-correction", full=True)
    while page.evaluate("() => !!state.runs.p3"):
        if page.is_visible('#p3-run [data-act="next"]'):
            page.click('#p3-run [data-act="next"]')
            continue
        s = page.evaluate("() => curSet('p3')")
        if s["graphic"]:
            check(page.locator("#p3-run .tbl").count() == 1, "le graphique s'affiche avec les questions")
        page.wait_for_function("() => !document.querySelector('#p3-replay').hidden", timeout=8000)
        for i, q in enumerate(s["qs"]):
            page.click('#p3-run .opt[data-qi="%d"][data-c="%d"]' % (i, q["ans"]))
        page.click('#p3-run [data-act="check"]')
    check("6 / 6" in nb(page.inner_text("#p3-done")), "bilan de la Part 3")
    page.click('#p3-done [data-act="home"]')
    page.click('#p3-home [data-part="p4"]')
    page.click('#p4-home [data-act="start"]')
    page.wait_for_function("() => !document.querySelector('#p4-replay').hidden", timeout=8000)
    page.click('#p4-run [data-act="check"]')
    check("Pas de réponse" in page.inner_text("#p4-run") and "Femme" not in page.inner_text("#p4-fb"), "Part 4 : un seul locuteur, réponses manquantes comptées")
    page.click('#p4-run [data-act="next"]')
    page.click('#p4-done [data-act="home"]')
    page.click('#p4-home [data-part="p2"]')


UNIT_WITH = """([sel, f]) => { const el = [...document.querySelectorAll(sel + ' .u')].find(e => e.textContent.includes(f)); return el ? el.dataset.u : null; }"""


def evidence(page, errors):
    print("\n— réplique réécoutée et preuve")
    page.click('.tab[data-view="ecoute"]')
    page.click('#p2-home [data-part="p3"]')
    page.click('#p3-home [data-act="start"]')
    page.wait_for_function("() => !document.querySelector('#p3-replay').hidden", timeout=8000)
    s = page.evaluate("() => curSet('p3')")
    for i, q in enumerate(s["qs"]):
        page.click('#p3-run .opt[data-qi="%d"][data-c="%d"]' % (i, (q["ans"] + 1) % 4 if i == 0 else q["ans"]))
    page.click('#p3-run [data-act="check"]')
    check(page.locator("#p3-fb .lines button.line").count() == len(s["lines"]), "Part 3 : chaque réplique de la transcription se touche")
    check(page.locator("#p3-run .sqfb .evq").count() == sum(1 for q in s["qs"] if q["ev"]), "la preuve est citée sous chaque correction")
    marked = page.evaluate("""qs => qs.every(q => q.ev.every(f => [...document.querySelectorAll('#p3-run .ev')].some(el => el.textContent.includes(f))))""", s["qs"])
    check(marked and page.locator("#p3-run .ev .evn").count() >= len(s["qs"]), "la preuve est surlignée dans la transcription, avec le numéro de la question")
    quote = page.text_content('#p3-run .sq[data-qi="0"] .evq')
    check(all(f in quote for f in s["qs"][0]["ev"]), "la citation reprend la phrase", quote)
    page.evaluate("() => { window.__said.length = 0; }")
    page.click('#p3-fb .line[data-li="1"]')
    page.wait_for_function("() => window.__said.length >= 1", timeout=4000)
    page.wait_for_timeout(300)
    said = page.evaluate("() => window.__said")
    sex = {"Samantha": "f", "Karen": "f", "Daniel": "m"}
    check(len(said) == 1 and said[0]["text"] == s["lines"][1][1] and sex.get(said[0]["voice"]) == s["speakers"][s["lines"][1][0]],
          "une réplique touchée est relue seule, avec la voix de son locuteur", said)
    page.click('#p3-fb [data-act="slowline"]')
    check(page.get_attribute('#p3-fb [data-act="slowline"]', "aria-pressed") == "true", "« Plus lentement » s'allume")
    page.evaluate("() => { window.__said.length = 0; }")
    page.click('#p3-fb .line[data-li="1"]')
    page.wait_for_function("() => window.__said.length >= 1", timeout=4000)
    slow = page.evaluate("() => window.__said[0].rate")
    check(abs(slow - said[0]["rate"] * page.evaluate("() => DIC_SLOW")) < 1e-6, "plus lentement : la même réplique, plus lente", (slow, said[0]["rate"]))
    page.click('#p3-run [data-ev="0"]')
    check(page.locator("#p3-run .ev.flash").count() >= 1, "« Voir dans la transcription » montre la preuve")
    page.wait_for_timeout(700)
    shot(page, "p3-preuve", full=True)
    while page.evaluate("() => !!state.runs.p3"):
        if page.is_visible('#p3-run [data-act="next"]'):
            page.click('#p3-run [data-act="next"]')
            continue
        page.wait_for_function("() => !document.querySelector('#p3-replay').hidden", timeout=8000)
        page.click('#p3-run [data-act="check"]')
    check(all(f in (page.text_content("#p3-done .errlist") or "") for f in s["qs"][0]["ev"]), "bilan : la preuve sous chaque question à revoir")
    page.click('#p3-done [data-act="home"]')
    page.click('#p3-home [data-part="p2"]')

    print("\n— Part 7 : trouver la preuve")
    page.click('.tab[data-view="lecture"]')
    page.click('#p5-home [data-part="p7"]')
    page.click('#p7-home [data-tag="multiple"]')
    sw = '#p7-home .switch[data-flag="proofFind"]'
    check(page.get_attribute(sw, "aria-checked") == "false", "Part 7 : « Trouver la preuve » proposé, éteint")
    page.click('[data-set="p7Mode"][data-v="exam"]')
    check(page.locator(sw).count() == 0, "pas en mode examen")
    page.click('[data-set="p7Mode"][data-v="train"]')
    page.click('#p7-home [data-act="start"]')
    page.click('#p7-run .doc .u')
    check(page.evaluate("() => state.runs.p7.pv") is None and page.locator("#p7-run .pvl").count() == 0, "éteint : toucher le texte ne fait rien")
    page.click('#p7-run [data-act="stop"]')
    page.click('#p7-done [data-act="home"]')
    page.click(sw)
    check(page.get_attribute(sw, "aria-checked") == "true" and page.evaluate("() => state.settings.proofFind"), "allumé")
    page.click('#p7-home [data-act="start"]')
    s = page.evaluate("() => curSet('p7')")
    check(s["id"] == "7t-002" and page.locator("#p7-run .pvl").count() == 5 and page.locator("#p7-run.finding").count() == 1, "une ligne « Preuve » sous chaque question")
    keys = [page.evaluate(UNIT_WITH, ["#p7-run", f]) for f in ("offers free workshops", "online banking.", "Weekend workshops")]
    page.click('#p7-run .opt[data-qi="0"][data-c="%d"]' % s["qs"][0]["ans"])
    page.click('#p7-run .u[data-u="%s"]' % keys[0])
    check(page.evaluate("() => state.runs.p7.pv[0]") == keys[0] and page.locator('#p7-run .pvl.on[data-pq="1"]').count() == 1,
          "la phrase touchée prouve la question choisie, puis on passe à la suivante")
    page.click('#p7-run .pvl[data-pq="0"]')
    page.click('#p7-run .u[data-u="%s"]' % keys[0])
    check(page.evaluate("() => state.runs.p7.pv[0]") == "", "touchée de nouveau : retirée")
    page.click('#p7-run .u[data-u="%s"]' % keys[0])
    page.click('#p7-run .opt[data-qi="1"][data-c="%d"]' % s["qs"][1]["ans"])
    page.click('#p7-run .u[data-u="%s"]' % keys[1])
    page.click('#p7-run .opt[data-qi="2"][data-c="%d"]' % ((s["qs"][2]["ans"] + 1) % 4))
    page.click('#p7-run .u[data-u="%s"]' % keys[2])
    for i in (3, 4):
        page.click('#p7-run .opt[data-qi="%d"][data-c="%d"]' % (i, s["qs"][i]["ans"]))
    check(page.locator("#p7-run .u.mine").count() == 3 and "Weekend workshops" in page.text_content('#p7-run .pvl[data-pq="2"]'),
          "les phrases choisies sont marquées et citées sous leur question")
    shot(page, "p7-trouver-preuve", full=True)
    page.reload()
    wait_ready(page)
    page.click('#p7-home [data-act="resume"]')
    check(page.locator("#p7-run .u.mine").count() == 3 and page.locator("#p7-run .pvn").count() == 3, "les preuves choisies sont gardées après un rechargement")
    page.click('#p7-run [data-act="check"]')
    ans = page.evaluate("() => state.runs.p7.ans[0]")
    check([a.get("pv") for a in ans] == [1, 1, 0, None, 0], "preuve trouvée ou non, pour chaque question qui en a une", ans)
    fb = [nb(page.text_content('#p7-run .sq[data-qi="%d"] .sqfb' % i)) for i in range(5)]
    check("Preuve trouvée" in fb[0] and "Ta preuve n’était pas la bonne : Weekend workshops" in fb[2] and "Pas de preuve choisie" in fb[4] and "Preuve" not in fb[3],
          "la correction le dit", fb)
    check(page.locator("#p7-run .pvl").count() == 0 and page.locator("#p7-run.finding").count() == 0 and page.locator("#p7-run .evq").count() == 4,
          "après Valider : la preuve citée sous les quatre questions qui en ont une")
    check(page.locator("#p7-run tr.ev").count() == 1 and page.locator("#p7-run .ev .evn").count() == 5 and page.locator("#p7-run .pvn, #p7-run .mine").count() == 0,
          "preuves surlignées, une ligne du tableau comprise ; les choix quittent le texte")
    two = page.evaluate(UNIT_WITH, ["#p7-run", "photography class"])
    check([nb(x) for x in page.locator('#p7-run .u[data-u="%s"] .evn' % two).all_text_contents()] == ["3", "5"], "une phrase qui prouve deux réponses porte deux numéros")
    page.click('#p7-run [data-ev="1"]')
    check(page.locator("#p7-run .ev.flash").count() >= 1, "« Voir dans le texte » montre la preuve")
    page.wait_for_timeout(700)
    shot(page, "p7-preuve", full=True)
    page.click('#p7-run [data-act="next"]')
    done = nb(page.inner_text("#p7-done"))
    check("Preuves trouvées : 2 sur 4" in done, "bilan : preuves trouvées", done)
    check("photography class" in (page.text_content("#p7-done .errlist") or ""), "bilan : la preuve sous la question ratée")
    page.click('#p7-done [data-act="home"]')
    page.click(sw)
    page.click('#p7-home [data-tag=""]')
    page.click('#p7-home [data-part="p5"]')


def dictation(page, errors):
    print("\n— dictée")
    page.click('.tab[data-view="ecoute"]')
    page.click('#p2-home [data-part="dic"]')
    check(page.is_visible("#dic-home") and "Dictée" in page.inner_text("#dic-home"), "Écoute : la dictée à côté des Parts 2 à 4")
    n = page.evaluate("() => dicPool().length")
    check(n >= 6, "des phrases tirées des conversations et des exposés", n)
    split = page.evaluate("() => sentencesOf('Hello, Mr. Lindholm. It opens at ten A.M. sharp! Is that OK?')")
    check(split == ["Hello, Mr. Lindholm.", "It opens at ten A.M. sharp!", "Is that OK?"], "découpage en phrases : Mr. et A.M. ne coupent pas", split)
    fit = page.evaluate("() => [dicFit('We need it by the end of the week.'), dicFit('Call Ms. Okafor at extension 4.'), dicFit('Thanks.')]")
    check(fit == [True, False, False], "phrases gardées : ni nom propre, ni chiffre, ni phrase trop courte", fit)
    shot(page, "dictee-accueil", full=True)
    page.click('[data-set="dicSize"][data-v="5"]')
    page.evaluate("() => { window.__said.length = 0; }")
    page.click('#dic-home [data-act="start"]')
    check(page.evaluate("() => state.runs.dic.ids.length") == 5, "dictée de 5 phrases")
    d = page.evaluate("() => { const d = DICBYID.get(state.runs.dic.ids[0]); return {id: d.id, text: d.text, sex: d.sex}; }")
    page.wait_for_function("t => window.__said.some(s => s.text === t)", arg=d["text"], timeout=5000)
    said = page.evaluate("() => window.__said.slice(-1)[0]")
    sex = {"Samantha": "f", "Karen": "f", "Daniel": "m"}
    check(sex.get(said["voice"]) == d["sex"], "la phrase est lue par une voix du sexe de celui qui parle", (said, d["sex"]))
    check(d["text"] not in page.inner_text("#dic-run"), "la phrase n'est pas écrite avant la réponse")
    page.click('#dic-run [data-act="slow"]')
    page.wait_for_function("() => window.__said.length >= 2", timeout=5000)
    # the app sent to the background while the sentence plays: the voice stops, and its end never comes
    held = page.evaluate("""() => { window.__speechMs = 60000; dicPlay(); const on = $("#dic-wave").classList.contains("on");
      suspend("dic"); window.__speechMs = null;
      return [on, $("#dic-wave").classList.contains("on"), $("#dic-msg b").textContent, live.dic.playing]; }""")
    check(held == [True, False, "À toi", False], "dictée en arrière-plan pendant la lecture : plus de « Écoute… » au retour", held)
    page.evaluate("() => { live.dic.plays--; }")   # that play not counted in the « 2 écoutes » below
    rate = page.evaluate("() => [window.__said.slice(-1)[0].rate, state.settings.rate]")
    check(abs(rate[0] - rate[1] * 0.7) < 1e-6, "« Plus lentement » : 0,7 fois le débit réglé", rate)
    page.fill("#dic-input", d["text"].upper().replace(",", ""))
    page.keyboard.press("Enter")
    fb = nb(page.inner_text("#dic-fb"))
    check("Sans faute" in fb and "2 écoutes" in fb, "phrase juste (majuscules et ponctuation ignorées) : sans faute, deux écoutes", fb)
    s = state(page)["q"][d["id"]]
    check(s["r"] == 1 and s["f"] == 1 and s["a"] == 100, "la phrase est comptée juste", s)
    page.keyboard.press("Enter")
    check(page.evaluate("() => state.runs.dic.i") == 1, "Entrée : phrase suivante")
    # a word left out and a misspelt word
    d2 = page.evaluate("() => { const d = DICBYID.get(state.runs.dic.ids[1]); return {id: d.id, text: d.text}; }")
    words = d2["text"].split()
    long = max(range(len(words)), key=lambda i: len(words[i].strip(".,!?\u201c\u201d")))
    w = words[long].strip(".,!?\u201c\u201d")
    typed = [x for i, x in enumerate(words) if i != 0]
    typed[long - 1] = w[:2] + w[3] + w[2] + w[4:] if len(w) > 4 else w
    page.fill("#dic-input", " ".join(typed))
    page.click('#dic-run [data-act="check"]')
    check(page.locator("#dic-fb .dic-diff .dw.miss").count() == 1, "le mot oublié est marqué", page.inner_html("#dic-fb .dic-diff"))
    check(len(w) <= 4 or page.locator("#dic-fb .dic-diff .dw.near").count() == 1, "la faute d'orthographe est marquée à part", page.inner_html("#dic-fb .dic-diff"))
    s = state(page)["q"][d2["id"]]
    check(s["f"] == 0 and s["e"] == 1 and s["d"] == today(page) + 1, "phrase ratée : dans le carnet d'erreurs, à refaire demain", s)
    check(page.is_visible("#dic-fb .trad"), "la traduction de la réplique s'affiche")
    shot(page, "dictee-correction", full=True)
    page.keyboard.press("r")
    page.wait_for_function("t => window.__said.slice(-1)[0].text === t", arg=d2["text"], timeout=5000)
    check(True, "R : la phrase est relue après la correction")
    page.click('#dic-run [data-act="next"]')
    page.fill("#dic-input", "something else")
    page.reload()
    wait_ready(page)
    check("Dictée en cours" in page.inner_text("#dic-home") and "Phrase 3 sur 5" in nb(page.inner_text("#dic-home")), "rechargée : la dictée en cours est proposée")
    page.click('#dic-home [data-act="resume"]')
    page.click('#dic-run [data-act="stop"]')
    done = nb(page.inner_text("#dic-done"))
    check("Dictée arrêtée" in done and "1 sur 2 phrases sans faute" in done and "À refaire" in done, "Arrêter : le bilan des phrases faites", done)
    first = words[0].strip(".,!?“”\"")
    first = first if page.evaluate("w => DIC_CAPS.test(w)", first) else first[0].lower() + first[1:]
    check("échappé : " + first in done, "mot oublié : écrit comme dans la phrase", (first, done[done.find("échappé"):][:80]))
    spelled = page.evaluate("""() => { const d = { id: "x-test", text: "Please send the email today." }; DICBYID.set(d.id, d);
      const run = { ids: [d.id], i: 1, ans: [{ id: d.id, ok: false, pct: 50, typed: "please send the today", plays: 1 }] };
      const t = dicDoneHTML(run, "stop"); DICBYID.delete(d.id); return t.match(/échappé[^<]*<span[^>]*>([^<]*)/)[1]; }""")
    check(spelled == "email", "« email » manqué : un seul mot, écrit comme dans la phrase", spelled)
    page.evaluate("() => { window.__said.length = 0; }")
    page.click("#dic-done [data-say-dic]")
    page.wait_for_function("() => window.__said.length >= 1", timeout=5000)
    check(page.evaluate("() => window.__said[0].text") == d2["text"], "« Écouter » relit une phrase ratée")
    shot(page, "dictee-bilan", full=True)
    page.evaluate("id => { state.q[id].d = dayNum(); }", d2["id"])
    check(page.evaluate("() => dicPick(5, '')[0]") == d2["id"], "une phrase ratée à refaire passe en premier")
    check(page.evaluate("() => dicPick(40, 'p4').every(id => DICBYID.get(id).tag === 'p4')"), "« Exposés » : seulement des phrases de la Part 4")
    page.click('#dic-done [data-act="home"]')
    page.click('#dic-home [data-act="start"]')
    page.click('#dic-run [data-act="stop"]')
    check(page.is_visible("#dic-home") and not page.evaluate("() => state.runs.dic"), "Arrêter sans réponse : retour à l'accueil")
    costs = page.evaluate("""() => [wordCost("meetings", "meeting"), wordCost("don't", "dont"), wordCost("than", "then"),
      wordCost("accommodation", "acommodation"), wordCost("receive", "recieve"), wordCost("cat", "dog"), wordCost("a", "the")]""")
    check(costs == [2, 1, 2, 1, 1, 3, 3], "écart entre deux mots : mal entendu 2, faute d'orthographe 1, autre mot 3", costs)
    res = page.evaluate("""() => [["It's okay to send the email today.", "it's ok to send the e-mail today"],
      ["We don't need it now.", "we dont need it now"], ["We need it now.", "we really need it now"]]
      .map(([text, typed]) => { const r = dicCheck({ text }, typed); return [r.ok, r.pct, r.n.near, r.n.extra]; })""")
    check(res[0] == [True, 100, 0, 0], "okay = OK, email = e-mail", res[0])
    check(res[1] == [True, 100, 1, 0], "apostrophe oubliée : faute d'orthographe, la phrase reste juste", res[1])
    check(res[2] == [False, 80, 0, 1], "un mot en trop : phrase ratée", res[2])
    html = page.evaluate("() => dicDiffHTML({ text: 'We need it now.' }, 'we really need it now').html")
    check("<del>" in html and "really" in html and "en trop" in html, "le mot en trop est barré", html)
    later = page.evaluate("""() => { const P = dicPool(), id = P.find(d => !state.q[d.id]).id;
      state.q[id] = { r: 1, ok: 0, l: 1, e: 1, f: 0, d: dayNum() + 5, t: dayNum() };
      const all = dicPick(P.length, ""); delete state.q[id]; return [id, all.at(-1), all.length === P.length]; }""")
    check(later[0] == later[1] and later[2], "une phrase ratée pas encore à refaire passe en dernier", later)
    page.click('#dic-home [data-act="start"]')
    page.evaluate("() => { live.dic = {}; renderDic(); }")   # back on the home, the dictation under way
    page.click('#dic-runbtns [data-act="drop"]')
    check("Abandonner cette dictée" in nb(page.inner_text("#dic-runbtns")), "Abandonner demande confirmation")
    page.click('#dic-runbtns [data-act="home"]')
    check(page.evaluate("() => !!state.runs.dic") and page.is_visible('#dic-runbtns [data-act="resume"]'), "Garder : la dictée reste")
    page.click('#dic-runbtns [data-act="drop"]')
    page.click('#dic-runbtns [data-act="drop-yes"]')
    check(page.evaluate("() => state.runs.dic") is None and page.is_visible('#dic-home [data-act="start"]'), "Abandonner : plus de dictée en cours")
    page.click('#dic-home [data-act="start"]')
    d3 = page.evaluate("() => DICBYID.get(state.runs.dic.ids[0]).text")
    page.wait_for_function("t => window.__said.some(s => s.text === t)", arg=d3, timeout=5000)
    n = page.evaluate("() => window.__said.length")
    page.focus("#dic-input")
    page.keyboard.press("Escape")
    page.wait_for_function("n => window.__said.length > n", arg=n, timeout=5000)
    check(page.evaluate("() => window.__said.at(-1).text") == d3, "Échap dans la case : la phrase est relue")
    page.fill("#dic-input", d3)
    page.click('#dic-run [data-act="check"]')
    n = page.evaluate("() => window.__said.length")
    page.keyboard.press("l")
    page.wait_for_function("n => window.__said.length > n", arg=n, timeout=5000)
    said = page.evaluate("() => [window.__said.at(-1).text, window.__said.at(-1).rate, state.settings.rate]")
    check(said[0] == d3 and abs(said[1] - said[2] * 0.7) < 1e-6, "L après la correction : relue plus lentement", said)
    gone = page.evaluate("""() => { const r = state.runs.dic; r.ids.splice(1, 0, "d:disparu:0:0"); store();
      return r.ids.length; }""")
    page.click('#dic-run [data-act="next"]')
    left = page.evaluate("() => [state.runs.dic.ids.includes('d:disparu:0:0'), state.runs.dic.ids.length, state.runs.dic.i]")
    check(left == [False, gone - 1, 1] and "Phrase 2 sur 5" in page.inner_text("#dic-run"), "une phrase sortie de la banque est sautée", left)
    page.click('#dic-run [data-act="stop"]')
    page.click('#dic-done [data-act="home"]')
    page.click('.tab[data-view="progres"]')
    check("Écoute · Dictée" in page.inner_text("#view-progres"), "Progrès : la dictée")
    page.click('.tab[data-view="ecoute"]')
    page.click('#dic-home [data-part="p2"]')


def listening_exam(browser, url, errors):
    print("\n— Part 3, examen (horloge simulée)")
    ctx, page = new_page(browser, errors)
    page.clock.install()
    page.goto(url)
    page.wait_for_function("() => typeof BANK !== 'undefined' && BANK && current", timeout=15000)
    page.click('.tab[data-view="ecoute"]')
    page.click('#p2-home [data-part="p3"]')
    page.click('[data-set="p3Mode"][data-v="exam"]')
    page.click('#p3-home [data-act="start"]')
    check("Lis les questions" in page.inner_text("#p3-msg"), "examen : d'abord le temps de lire les questions")
    check(page.evaluate("() => window.__said.filter(s => s.text.trim()).length") == 0, "rien n'est lu pendant ce temps")
    page.clock.run_for(10000)
    page.clock.run_for(5000)
    check(page.is_visible("#p3-window") and page.is_hidden("#p3-replay"), "après une seule écoute : le temps de répondre, sans réécoute")
    page.click('#p3-run .opt[data-qi="0"][data-c="0"]')
    page.clock.run_for(30000)
    check(page.evaluate("() => state.runs.p3 ? state.runs.p3.i : -1") == 1, "le temps écoulé valide le lot et passe au suivant")
    check(page.locator("#p3-run .sqfb:not([hidden])").count() == 0, "pas de correction pendant l'examen")
    ctx.close()


def reading_time(browser, url, errors):
    print("\n— temps de lecture (horloge simulée)")
    ctx, page = new_page(browser, errors)
    page.clock.install()
    page.goto(url)
    wait_ready(page)
    n = page.evaluate("""() => setWords({ docs: [{ title: "A b", text: "One [1] two $450 — e-mail.", table: { title: "T", rows: [["x y", "z"], ["w", ""]] } }] })""")
    check(n == 11, "mots d'un document : titre, texte sans les [1], tableau", n)
    page.click('.tab[data-view="lecture"]')
    page.click('#p5-home [data-part="p7"]')
    page.click('#p7-home [data-act="start"]')
    page.clock.run_for(1200)
    page.click('.tab[data-view="mots"]')
    el = page.evaluate("() => state.runs.p7.el")
    check(el is not None and 1100 <= el < 3000, "une pause garde le temps passé sur le lot", el)
    page.clock.run_for(3000)
    page.click('.tab[data-view="lecture"]')
    check(page.is_visible("#p7-run") and int(page.inner_text("#p7-clock").split(":")[1]) >= 1, "le chrono repart de là", page.inner_text("#p7-clock"))
    words = page.evaluate("() => setWords(curSet('p7'))")
    w0 = page.evaluate("() => (state.log[dayNum()] || {}).p7w || 0")
    answer_current(page, "p7")
    ms = page.evaluate("() => state.runs.p7.ans[0].reduce((t, a) => t + a.ms, 0)")
    check(1100 <= ms < 3500, "le temps du lot : avant et après la pause, pas pendant", ms)
    check(page.evaluate("() => state.log[dayNum()].p7w") == w0 + words, "les mots du lot comptent pour la vitesse du jour")
    page.click('#p7-run [data-act="next"]')
    check(page.evaluate("() => state.runs.p7.el") is None, "puis le temps gardé s'efface")
    answer_current(page, "p7")
    page.click('#p7-run [data-act="next"]')
    text = nb(page.inner_text("#p7-done"))
    check("Vitesse de lecture" in text and text.count("mots/min") == 2 and "mots par minute en moyenne" in text
          and page.locator("#p7-done .brow", has_text="mots/min").count() == 2, "bilan : la vitesse de chaque lot", text[:900])
    first = page.evaluate("""() => { const r = speedRows(live.p7.done.run.ans); return r.map(x => x.ms / x.target); }""")
    lots = [t for t in text.split("\n") if t.startswith("Lot ")]
    check(len(lots) == 2 and (first[0] >= first[1]) == lots[0].startswith("Lot 1"), "les lots les plus lents d'abord", (lots, first))
    shot(page, "p7-vitesse", full=True)
    page.click('#p7-done [data-act="home"]')
    page.click('.tab[data-view="progres"]')
    check("mots par minute (7 jours)" in nb(page.inner_text("#view-progres")), "Progrès : vitesse de lecture en Part 7")
    ctx.close()


def answer_current(page, kind):
    """Répond juste à la question ou au lot à l'écran (mode examen : passe ensuite tout seul)."""
    if kind in ("p2", "p5", "fm", "rf"):
        q = page.evaluate("k => curQ(k)", kind)
        page.click('#%s-opts .opt[data-c="%d"]' % (kind, q["ans"]))
    else:
        s = page.evaluate("k => curSet(k)", kind)
        for i, q in enumerate(s["qs"]):
            page.click('#%s-run .opt[data-qi="%d"][data-c="%d"]' % (kind, i, q["ans"]))
        page.click('#%s-run [data-act="check"]' % kind)


def mock_reading(page, errors):
    print("\n— examen blanc : lecture")
    page.click('.tab[data-view="examen"]')
    check("Examen blanc" in page.inner_text("#view-examen"), "onglet Examen")
    page.click('#view-examen [data-set="mockFormat"][data-v="read"]')
    check("75 minutes de lecture" in nb(page.inner_text("#view-examen")), "format Lecture : 75 minutes")
    page.click('#view-examen [data-act="mock-start"]')
    check(page.evaluate("() => current") == "lecture" and page.is_visible("#p5-run"), "l'examen commence par la Part 5")
    check("Examen blanc" in page.inner_text("#p5-pos") and page.inner_text("#p5-stop") == "Pause", "Part 5 en examen blanc, bouton Pause")
    check(page.evaluate("() => state.runs.p5.left") == 75 * 60000, "une seule horloge de 75 minutes pour la lecture")
    while page.evaluate("() => state.mock && state.mock.stages[state.mock.stage].kind === 'p5'"):
        i = page.evaluate("() => state.runs.p5 ? state.runs.p5.i : -1")
        answer_current(page, "p5")
        page.wait_for_function("i => !state.runs.p5 || state.runs.p5.i > i", arg=i)
    check(page.is_visible("#p6-run"), "puis la Part 6, sans bilan entre les deux")
    left = page.evaluate("() => state.runs.p6.left")
    check(0 < left < 75 * 60000, "le temps restant passe de la Part 5 à la Part 6", left)
    page.click('#p6-run [data-act="stop"]')
    check(page.evaluate("() => current") == "examen" and "Examen en cours" in page.inner_text("#view-examen"), "Pause : retour à l'onglet Examen")
    page.click('.tab[data-view="lecture"]')
    check("Examen blanc en cours" in page.inner_text("#p6-home"), "la partie en pause renvoie à l'examen")
    page.click('#p6-home [data-act="to-exam"]')
    page.click('#view-examen [data-act="mock-resume"]')
    check(page.is_visible("#p6-run"), "Reprendre : on revient au texte en cours")
    while page.evaluate("() => !!state.mock"):
        kind = page.evaluate("() => state.mock.stages[state.mock.stage].kind")
        n = page.evaluate("k => state.runs[k] ? state.runs[k].ans.length : -1", kind)
        answer_current(page, kind)
        page.wait_for_function("([k, n]) => !state.mock || !state.runs[k] || state.runs[k].ans.length > n", arg=[kind, n])
        page.wait_for_timeout(350)
    text = nb(page.inner_text("#view-examen"))
    check(page.evaluate("() => current") == "examen" and "495" in text and "C1" in text, "résultat : 495 en lecture, niveau C1", text[:160])
    m = page.evaluate("() => state.mocks[0]")
    check(m["R"]["ok"] == m["R"]["n"] and m["total"] is None and m["format"] == "read", "examen enregistré (lecture seule, pas de total)", m)
    pm = m.get("partMs") or {}
    check(sorted(pm) == ["p5", "p6", "p7"] and abs(sum(pm.values()) - m["readMs"]) < 5, "temps de lecture de chaque partie, leur somme fait le total", (pm, m["readMs"]))
    times = [t for t in page.locator("#view-examen .brow .v").all_inner_texts() if re.fullmatch(r"\d+:\d\d / \d+:\d\d", t.strip())]
    check(len(times) >= 3 and "Part 7 : " in text and "mots par minute" in text and "pour tenir une minute par question" in text,
          "résultat : temps de chaque partie face à son objectif, vitesse en Part 7", (times, text[:400]))
    page.locator("#view-examen details.more summary", has_text="Part 7").click()
    check("Vitesse de lecture" in page.inner_text("#view-examen"), "le détail par lot dans les corrections de la Part 7")
    shot(page, "examen-resultat")
    page.click('#view-examen [data-act="mock-close"]')
    check("Tes examens blancs" in page.inner_text("#view-examen"), "l'examen apparaît dans l'historique")
    # the clock runs out in Part 5: Parts 6 and 7 count as unanswered
    page.click('#view-examen [data-act="mock-start"]')
    answer_current(page, "p5")
    page.wait_for_function("() => state.runs.p5 && state.runs.p5.i === 1")
    page.evaluate("() => { state.runs.p5.left = 500; live.p5.resumedAt = Date.now(); }")
    page.wait_for_function("() => !state.mock", timeout=5000)
    m = page.evaluate("() => state.mocks[0]")
    total_q = page.evaluate("() => P5.length + QS.p6.length + QS.p7.length")
    check(m["R"]["n"] == total_q and m["R"]["ok"] == 1, "temps écoulé : tout ce qui reste compte faux", (m["R"], total_q))
    check(nb(page.inner_text("#view-examen")).count("pas eu le temps") == 2 and set(m["partMs"]) == {"p5"},
          "temps écoulé : Parts 6 et 7 sans temps", m.get("partMs"))
    page.click('#view-examen [data-act="mock-close"]')


def mock_listening(browser, url, errors):
    print("\n— examen blanc : écoute (horloge simulée)")
    ctx, page = new_page(browser, errors)
    page.clock.install()
    page.goto(url)
    page.wait_for_function("() => typeof BANK !== 'undefined' && BANK && current", timeout=15000)
    page.click('.tab[data-view="examen"]')
    page.click('#view-examen [data-set="mockFormat"][data-v="listen"]')
    page.click('#view-examen [data-act="mock-start"]')
    check(page.evaluate("() => current") == "ecoute" and page.is_visible("#p2-run"), "l'examen d'écoute commence par la Part 2")
    for _ in range(12):
        if not page.evaluate("() => !!state.mock"):
            break
        page.clock.run_for(30000)
    check(not page.evaluate("() => !!state.mock"), "sans réponse, les Parts 2, 3 et 4 s'enchaînent jusqu'au bout")
    m = page.evaluate("() => state.mocks[0]")
    expected = page.evaluate("() => P2.length + QS.p3.length + QS.p4.length")
    check(m["L"]["n"] == expected and m["L"]["ok"] == 0 and m["L"]["score"] == 5, "score d'écoute : 5 pour aucune bonne réponse", m["L"])
    check(page.evaluate("() => current") == "examen" and "Écoute" in page.inner_text("#view-examen"), "résultats dans l'onglet Examen")
    ctx.close()


def scores_and_draw(page, errors):
    print("\n— score estimé et tirage")
    r = page.evaluate("""() => {
      const steps = Array.from({length: 101}, (_, i) => i / 100);
      const mono = t => steps.every((x, i) => !i || scaled(t, x) >= scaled(t, steps[i - 1]));
      return {l0: scaled(SCALE_L, 0), l1: scaled(SCALE_L, 1), r1: scaled(SCALE_R, 1), r9: scaled(SCALE_R, 0.9), l9: scaled(SCALE_L, 0.9),
        mono: mono(SCALE_L) && mono(SCALE_R), c1: cefr(CEFR_L, 490), b2: cefr(CEFR_L, 489), rc1: cefr(CEFR_R, 455),
        mark: [C1_MARK - 1, C1_MARK].map(p => scaled(SCALE_L, p / 100) + scaled(SCALE_R, p / 100))}; }""")
    check(r["mark"][0] < 945 <= r["mark"][1], "repère C1 : le premier taux de réussite qui donne 945", r["mark"])
    check(r["l0"] == 5 and r["l1"] == 495 and r["r1"] == 495 and r["mono"], "échelle de 5 à 495, toujours croissante", r)
    check(r["r9"] < r["l9"], "la lecture est notée plus sévèrement que l'écoute", r)
    check(r["c1"] == "C1" and r["b2"] == "B2" and r["rc1"] == "C1", "niveaux CECRL d'ETS (C1 : 490 en écoute, 455 en lecture)", r)
    share = page.evaluate("""() => { let a = 0; for (let k = 0; k < 4000; k++) if (weightedShuffle(['a', 'b'], x => x === 'a' ? 3 : 1)[0] === 'a') a++; return a / 4000; }""")
    check(0.7 < share < 0.8, "tirage pondéré : un poids 3 passe devant un poids 1 trois fois sur quatre", share)
    w = page.evaluate("""() => { const save = JSON.stringify(state.q);
      for (const q of P5) state.q[q.id] = { r: 1, ok: q.tag === 'prep' ? 0 : 1, l: q.tag === 'prep' ? 1 : 0, f: q.tag === 'prep' ? 0 : 1, e: 0, t: dayNum() };
      const w = tagWeights('p5'); state.q = JSON.parse(save); return w; }""")
    check(w["prep"] > 1.3 and w["forme"] < 0.8, "une compétence ratée pèse plus qu'une compétence réussie", w)


def progress_settings(page, errors):
    print("\n— Progrès et Réglages")
    page.click('.tab[data-view="progres"]')
    text = nb(page.inner_text("#view-progres"))
    check("Vocabulaire" in text and "Part 5" in text and "Part 2" in text, "Progrès : les trois parties")
    check("Règle la date" in text, "invite à régler la date de l'examen")
    check(page.locator("#view-progres .brow").count() >= 3, "barres par compétence")
    shot(page, "progres", full=True)
    page.click('.tab[data-view="reglages"]')
    page.fill("#exam-date", "2028-01-15")
    page.dispatch_event("#exam-date", "change")
    page.click('.tab[data-view="progres"]')
    check("avant l’examen, le 15 janvier 2028" in nb(page.inner_text("#view-progres")), "compte à rebours de l'examen")
    page.click('.tab[data-view="reglages"]')
    page.click('[data-set="theme"][data-v="dark"]')
    check(page.evaluate("() => document.documentElement.dataset.theme") == "dark", "thème sombre")
    page.click('[data-set="textSize"][data-v="l"]')
    check(page.evaluate("() => document.documentElement.dataset.text") == "l", "texte agrandi")
    shot(page, "reglages-sombre", full=True)
    page.click('[data-set="theme"][data-v="auto"]')
    page.click('[data-set="textSize"][data-v="m"]')
    before = page.evaluate("() => ORDER.length")
    page.click('.switch[data-list="t2"]')
    check(page.evaluate("() => ORDER.length") == before - 4, "un thème désactivé quitte la file")
    page.click('.switch[data-list="t2"]')
    page.click('.switch[data-acc="gb"]')
    check("gb" not in state(page)["settings"]["accents"], "un accent se retire")
    page.click('.switch[data-acc="gb"]')
    check(page.locator('.switch[data-acc="ca"][disabled]').count() == 1, "accent sans voix sur l'appareil : grisé")


CHOSEN_VOICES = [
    ("Samantha", "en-US", "com.apple.voice.compact.en-US.Samantha"),
    ("Samantha", "en-US", "com.apple.voice.enhanced.en-US.Samantha"),
    ("Ava (Premium)", "en-US", "com.apple.voice.premium.en-US.Ava"),
    ("Evan (Enhanced)", "en-US", "com.apple.voice.enhanced.en-US.Evan"),
    ("Daniel", "en-GB", "com.apple.voice.compact.en-GB.Daniel"),
    ("Nora", "en-US", "com.apple.eloquence.en-US.Nora"),
    ("Google UK English Male", "en-GB", "Google UK English Male", False),
    ("Moira (Enhanced)", "en-IE", "com.apple.voice.enhanced.en-IE.Moira"),
    ("Vaisseau", "en-US", "com.apple.speech.synthesis.voice.Trinoids"),
    ("Bulles", "en-US", "Bulles"),
]


def voice_choice(browser, url, errors):
    print("\n— choix des voix")
    ctx, page = new_page(browser, errors, voices=CHOSEN_VOICES)
    page.goto(url)
    wait_ready(page)
    page.wait_for_function("() => speech.voices.length > 0")
    keys = page.evaluate("() => speech.voices.map(x => x.key)")
    check(len(keys) == 10, "toutes les voix anglaises sont gardées", keys)
    flags = page.evaluate("() => Object.fromEntries(speech.voices.map(x => [x.key, (x.odd ? 'odd' : x.twin ? 'twin' : 'ok') + (voiceOn(x) ? '+' : '-')]))")
    check(flags["com.apple.voice.enhanced.en-US.Samantha"] == "ok+" and flags["com.apple.voice.compact.en-US.Samantha"] == "twin-",
          "deux versions d'une voix : la plus naturelle allumée, l'autre coupée", flags)
    check(flags["com.apple.eloquence.en-US.Nora"] == "odd-" and flags["com.apple.speech.synthesis.voice.Trinoids"] == "odd-" and flags["Bulles"] == "odd-",
          "voix robotiques reconnues (Eloquence, identifiant, nom français) et coupées", flags)
    pool = lambda: page.evaluate("() => speech.pool().map(x => x.key)")
    check("com.apple.voice.compact.en-GB.Daniel" not in pool() and len(pool()) == 4, "assez de voix naturelles : la voix standard coupée d'office", pool())
    page.click('.tab[data-view="reglages"]')
    page.click("details.vlist summary")
    check(page.locator("details.vlist .switch[data-voice]").count() == 10, "Réglages : une ligne par voix, sans exception")
    text = nb(page.inner_text("#view-reglages"))
    check("1 coupée" in text and "très naturelle" in text and "en ligne seulement" in text, "Réglages : voix coupées, qualité, voix en ligne")
    check("Anglais (Irlande)" in text and "(Irlande), accents absents du TOEIC" in text, "autres accents : montrés, avec leur pays", text)
    check("Voix une par une (10)" in text and "robotique ou fantaisie" in text and "une version plus naturelle est là" in text,
          "voix coupées d'office : la raison est dite", text)
    report = page.evaluate("() => voicesReport()")
    check("10 anglaises" in report and "com.apple.eloquence.en-US.Nora | locale | robotique, coupée" in report
          and "com.apple.voice.compact.en-US.Samantha | locale | autre version, coupée" in report, "liste des voix à copier", report)
    page.click("#voices-copy")
    page.wait_for_function("() => !document.querySelector('#toast').hidden || !document.querySelector('#sheet').hidden")
    if not page.is_hidden("#sheet"):
        check("Nora" in page.input_value("#sheet textarea"), "liste des voix : à copier à la main si le presse-papiers refuse")
        page.click("#sheet .close")
    check("com.apple.voice.enhanced.en-IE.Moira" not in pool(), "autres accents : pas tirés d'office")
    page.click('.switch[data-acc="autres"]')
    check("com.apple.voice.enhanced.en-IE.Moira" in pool(), "autres accents : tirés une fois choisis")
    page.click('.switch[data-acc="autres"]')
    daniel, ava = "com.apple.voice.compact.en-GB.Daniel", "com.apple.voice.premium.en-US.Ava"
    page.click('.switch[data-voice="%s"]' % daniel)
    check("com.apple.voice.compact.en-GB.Daniel" in pool() and state(page)["settings"]["voiceChoice"] == {"com.apple.voice.compact.en-GB.Daniel": True},
          "une voix standard remise")
    check(page.locator("details.vlist[open]").count() == 1, "la liste reste ouverte")
    check(page.evaluate("() => document.activeElement.dataset.voice") == daniel, "le focus reste sur l'interrupteur")
    page.click('.switch[data-voice="%s"]' % ava)
    check("com.apple.voice.premium.en-US.Ava" not in pool(), "une voix coupée n'est plus tirée")
    n = page.evaluate("() => window.__said.length")
    page.click('[data-hear="%s"]' % ava)
    page.wait_for_function("n => window.__said.length > n", arg=n)
    check(page.evaluate("() => window.__said.at(-1).uri") == "com.apple.voice.premium.en-US.Ava", "Écouter : la voix choisie, même coupée")
    page.click('.tab[data-view="mots"]')
    page.click('.tab[data-view="reglages"]')
    page.click('.switch[data-voice="%s"]' % ava)
    check(state(page)["settings"]["voiceChoice"] == {"com.apple.voice.compact.en-GB.Daniel": True}, "un choix revenu à la valeur d'office est oublié")
    check("Google UK English Male" in pool(), "en ligne : la voix en ligne est tirée")
    ctx.set_offline(True)
    check("Google UK English Male" not in pool(), "hors ligne : la voix en ligne est écartée", (page.evaluate("navigator.onLine"), pool()))
    ctx.set_offline(False)
    # a network voice that fails: the same words again with a local voice of the same sex, then local voices only
    n = page.evaluate("() => { window.__netFails = true; return window.__said.length; }")
    page.evaluate("() => speech.say('Network test.', speech.voices.find(x => x.net).v)")
    page.wait_for_function("n => window.__said.length >= n + 2", arg=n)
    said = page.evaluate("n => window.__said.slice(n)", n)
    check(said[0]["voice"] == "Google UK English Male" and said[1]["text"] == "Network test." and said[1]["uri"] != "Google UK English Male"
          and page.evaluate("() => speech.voices.find(x => x.key === %s).sex" % json.dumps(said[1]["uri"])) == "m",
          "voix en ligne en échec : la phrase redite par une voix locale du même sexe", said)
    check("Google UK English Male" not in pool(), "voix en ligne en échec : voix locales pendant un moment")
    page.reload()
    wait_ready(page)
    check(state(page)["settings"]["voiceChoice"] == {"com.apple.voice.compact.en-GB.Daniel": True}, "choix gardés au rechargement")
    page.click("details.vlist summary")
    shot(page, "reglages-voix", full=True)
    ctx.close()


def backup(page, errors):
    print("\n— sauvegarde")
    page.click('.tab[data-view="reglages"]')
    with page.expect_download() as dl:
        page.click("#backup-save")
    path = os.path.join(CAPTURES, "..", "sauvegarde.json")
    dl.value.save_as(path)
    data = json.load(open(path, encoding="utf-8"))
    check(data["app"] == "cap945" and data["state"]["words"], "sauvegarde exportée")
    words = len(data["state"]["words"])
    page.evaluate("() => { state.words = {}; save(); }")
    page.set_input_files("#backup-file", path)
    page.wait_for_selector("#imp-yes")
    page.click("#imp-yes")
    check(len(state(page)["words"]) == words, "sauvegarde réimportée")


def exercises(page, errors):
    print("\n— Lecture : familles de mots, reformulations et collocations (vraie banque)")
    page.click('.tab[data-view="lecture"]')
    check(page.locator('#p5-home .exsel [data-part]').count() == 3, "trois exercices sous les Parts 5 à 7")
    page.click('#p5-home [data-part="fm"]')
    home = page.inner_text("#fm-home")
    check(page.is_visible("#fm-home") and "Familles de mots" in home and "Nature du mot" in home, "accueil des familles de mots", home[:200])
    page.click('#fm-home [data-tag="adverbe"]') if page.is_visible('#fm-home [data-tag="adverbe"]') else None
    page.click('#fm-home [data-act="start"]')
    ids = page.evaluate("() => state.runs.fm.ids")
    check(len(ids) == 10, "série de 10 phrases", len(ids))
    check(page.is_visible("#fm-text .gap") and page.locator("#fm-opts .opt").count() == 4, "phrase à trou, quatre formes")
    q = page.evaluate("() => curQ('fm')")
    page.click('#fm-opts .opt[data-c="%d"]' % q["ans"])
    fb = page.inner_text("#fm-fb")
    check("Bonne réponse" in fb and page.is_visible("#fm-fb .fam") and "La famille" in fb, "correction avec toute la famille", fb[:200])
    check(page.locator("#fm-fb .fam i[lang=en]").count() >= 4, "les mots de la famille en italique, en anglais")
    shot(page, "familles-correction", full=True)
    page.click('#fm-fb [data-act="next"]')
    q = page.evaluate("() => curQ('fm')")
    page.keyboard.press(str((q["ans"] + 1) % 4 + 1))
    check("Raté" in page.inner_text("#fm-fb"), "mauvaise réponse au clavier")
    page.click('#fm-stop')
    done = nb(page.inner_text("#fm-done"))
    check("1 / 2" in done and "Par nature du mot" in done, "bilan partiel par nature du mot", done[:200])
    check(page.locator("#fm-done .errlist .fam").count() == 1, "l'erreur à revoir montre la famille")
    page.click('#fm-done [data-act="home"]')

    page.click('#fm-home [data-part="rf"]')
    check(page.is_visible("#rf-home") and "Reformulations" in page.inner_text("#rf-home"), "accueil des reformulations")
    page.click('#rf-home [data-act="start"]')
    check(page.is_visible("#rf-text .rf-src") and page.is_visible("#rf-text .rf-ctx"), "phrase de départ et son contexte")
    check(page.locator("#rf-text .gap").count() == 0, "pas de trou")
    said = page.evaluate("() => window.__said.length")
    page.click('#rf-text [data-say-text]')
    page.wait_for_function("n => window.__said.length > n", arg=said)
    q = page.evaluate("() => curQ('rf')")
    check(page.evaluate("() => window.__said.at(-1).text") == q["text"],
          "« Écouter » lit la phrase de départ")
    shot(page, "reformulations-question", full=True)
    page.click('#rf-opts .opt[data-c="%d"]' % ((q["ans"] + 2) % 4))
    fb = page.inner_text("#rf-fb")
    check("Raté" in fb and q["tr"][:20] in fb, "correction avec la traduction", fb[:200])
    check(page.locator("#rf-text .fill").count() == 0, "le texte de départ reste tel quel")
    shot(page, "reformulations-correction", full=True)
    page.click('#rf-stop')
    done = nb(page.inner_text("#rf-done"))
    check("Par type de reformulation" in done and nb(page.inner_text("#rf-done .errlist summary")) == nb(q["text"]),
          "bilan : la phrase de départ de l'erreur", done[:200])
    page.click('#rf-done [data-act="home"]')
    page.click('#rf-home [data-set="rfMode"][data-v="exam"]')
    check("30 s par question au chronomètre" in nb(page.inner_text("#rf-home")), "reformulations en examen : 30 s par question")
    page.click('#rf-home [data-set="rfMode"][data-v="train"]')
    page.click('#rf-home [data-part="fm"]')
    page.click('#fm-home [data-set="fmMode"][data-v="exam"]')
    page.click('#fm-home [data-act="start"]')
    check(page.evaluate("() => state.runs.fm.left") == 10 * 15000, "familles en examen : 15 s par question, une seule horloge")
    answer_current(page, "fm")
    page.wait_for_function("() => state.runs.fm.i === 1")
    check(page.is_hidden("#fm-fb"), "pas de correction pendant l'examen")
    page.click("#fm-stop")
    done = nb(page.inner_text("#fm-done"))
    check("1 / 1" in done and "objectif : 15 s" in done, "bilan de l'examen, avec l'allure visée", done[:200])
    page.click('#fm-done [data-act="home"]')
    page.click('#fm-home [data-set="fmMode"][data-v="train"]')

    page.click('#fm-home [data-part="co"]')
    home = page.inner_text("#co-home")
    check(page.is_visible("#co-home") and "Collocations" in home and "Type d’expression" in home, "accueil des collocations", home[:200])
    check(page.locator('#co-home [data-tag]').count() == 6, "un filtre par type d'expression (et Tous)")
    shot(page, "collocations-accueil", full=True)
    page.click('#co-home [data-tag="locution"]')
    page.click('#co-home [data-act="start"]')
    tags = page.evaluate("() => state.runs.co.ids.map(id => QBYID.get(id).tag)")
    check(len(tags) == 10 and set(tags) == {"locution"}, "série de 10 locutions", tags)
    page.evaluate("() => { state.settings.coTag = ''; save(); }")
    q = page.evaluate("() => curQ('co')")
    check(page.is_visible("#co-text .gap") and page.locator("#co-opts .opt").count() == 4, "phrase à trou, quatre propositions")
    page.click('#co-opts .opt[data-c="%d"]' % ((q["ans"] + 1) % 4))
    fb = page.inner_text("#co-fb")
    check("Raté" in fb and "À retenir" in fb and "La famille" not in fb, "correction avec les expressions à retenir", fb[:200])
    check(page.locator("#co-fb .fam i[lang=en]").count() >= 2, "les expressions en italique, en anglais")
    check(nb(page.inner_text("#co-text .fill")) == q["opts"][q["ans"]], "le trou est rempli par la bonne réponse")
    shot(page, "collocations-correction", full=True)
    page.click('#co-stop')
    done = nb(page.inner_text("#co-done"))
    check("0 / 1" in done and "Par type d’expression" in done and page.locator("#co-done .errlist .fam").count() == 1,
          "bilan : par type d'expression, l'erreur avec ses expressions", done[:200])
    page.click('#co-done [data-act="home"]')
    words = page.evaluate("() => { const bad = []; for (const q of QS.co) { const said = [...(q.fam + ' ' + q.expl).matchAll(/\\*([^*]+)\\*/g)].map(m => m[1].toLowerCase()).join(' | ');"
                          " if (!said.includes(q.opts[q.ans].toLowerCase())) bad.push(q.id); } return bad; }")
    check(words == [], "chaque collocation est écrite avec la bonne réponse dans la correction", words)
    page.click('.tab[data-view="progres"]')
    prog = page.inner_text("#view-progres")
    check("Familles de mots" in prog and "Reformulations" in prog and "Collocations" in prog, "Progrès compte les trois exercices")
    page.click('.tab[data-view="reglages"]')
    app = nb(page.inner_text("#view-reglages"))
    n = page.evaluate("() => [QS.fm.length, QS.rf.length, QS.co.length]")
    check("familles de mots : %d" % n[0] in app and "reformulations : %d" % n[1] in app and "collocations : %d" % n[2] in app,
          "Réglages › Appli compte les trois exercices", n)


def run_with(page, kind, qid):
    """Une série d'une seule question (ou du lot qui la contient), à l'écran."""
    page.evaluate("""([kind, id]) => { const q = QBYID.get(id); state.runs = {}; state.settings[kind + "Mode"] = "train";
      state.runs[kind] = { mode: "train", tag: "", ids: [KINDS[kind].sets ? q.set : id], i: 0, ans: [], start: Date.now(), left: null };
      save(); showView("mots"); openPart(kind, true); }""", [kind, qid])


def fiches(page, errors):
    print("\n— fiches de règles (vraie banque)")
    got = page.evaluate("() => ({ n: FICHES.length, left: P5.filter(q => !FICHE.get(q.id)).map(q => q.id), "
                        "fm: Object.keys(FM_TAGS).filter(t => !FICHE.get('fm:' + t)), lost: FICHES.flatMap(F => F.qs).filter(id => !QBYID.get(id)) })")
    check(got["n"] >= 40 and got["left"] == [] and got["fm"] == [] and got["lost"] == [],
          "chaque question de Part 5 et chaque nature de mot a sa fiche", got)

    # from the correction of a missed question
    run_with(page, "p5", "5a-004")
    q = page.evaluate("() => curQ('p5')")
    page.click('#p5-opts .opt[data-c="%d"]' % q["ans"])
    check(page.locator("#p5-fb [data-fiche]").count() == 0, "bonne réponse : pas de fiche proposée")
    miss = page.evaluate("() => FICHES.find(F => F.id === 'concession').qs.find(id => QBYID.get(id).tag === 'lien')")
    run_with(page, "p5", miss)
    q = page.evaluate("() => curQ('p5')")
    page.click('#p5-opts .opt[data-c="%d"]' % ((q["ans"] + 1) % 4))
    b = page.locator("#p5-fb [data-fiche]")
    check(b.count() == 1 and "Although" in b.inner_text() and "*" not in b.inner_text(), "question ratée : sa fiche sous l'explication", page.inner_text("#p5-fb"))
    shot(page, "fiche-correction", full=True)
    b.click()
    text = nb(page.inner_text("#sheet"))
    check(page.is_visible("#sheet") and nb(page.inner_text("#sheet-title")) == "Although, despite ou however ?" and "Connecteurs" in text
          and "Le piège" in text and "Le réflexe" in text, "la fiche s'ouvre : règle, piège, réflexe", text[:300])
    check(page.locator("#sheet .ftab dt").count() >= 3 and page.locator("#sheet .fex mark").count() >= 2, "tableau et exemples, le mot surligné")
    check("0 sur 1 au premier essai" in text, "la réussite sur les questions de la règle", text[:120])
    check(page.locator("#sheet [data-fiche-run]").count() == 0, "pas de nouvelle série pendant une série de Part 5")
    shot(page, "fiche")
    page.keyboard.press("Escape")
    check(page.is_hidden("#sheet") and page.evaluate("() => document.activeElement.dataset.fiche") == "concession", "Échap : retour sur le bouton de la correction")
    page.click('#p5-fb [data-act="next"]')
    check(page.is_visible("#p5-done") and page.locator("#p5-done .errlist [data-fiche]").count() == 1, "bilan : la fiche de chaque erreur")

    # Part 6, words families
    run_with(page, "p6", "6a-001-1")
    qs = page.evaluate("() => curSet('p6').qs.map(q => [q.ans, !!FICHE.get(q.id)])")
    for i, (ans, _) in enumerate(qs):
        page.click('#p6-run .sq[data-qi="%d"] .opt[data-c="%d"]' % (i, (ans + 1) % 4 if i else ans))
    page.click('#p6-run [data-act="check"]')
    check(page.locator("#p6-run .sqfb [data-fiche]").count() == sum(1 for _, f in qs[1:] if f), "Part 6 : une fiche sous chaque mot raté", qs)
    run_with(page, "fm", page.evaluate("() => QS.fm.find(q => q.tag === 'participe').id"))
    q = page.evaluate("() => curQ('fm')")
    page.click('#fm-opts .opt[data-c="%d"]' % ((q["ans"] + 1) % 4))
    check(page.get_attribute("#fm-fb [data-fiche]", "data-fiche") == "ing-ed", "familles de mots : la fiche de la nature ratée")

    # a series on the rule, from the sheet, while another exercise is on screen
    page.click("#fm-fb [data-fiche]")
    page.evaluate("() => { state.settings.p5Mode = 'exam'; save(); }")
    page.click("#sheet [data-fiche-run]")
    run = state(page)["runs"]["p5"]
    ok = page.evaluate("() => state.runs.p5.ids.every(id => FICHE.get(id).id === 'ing-ed')")
    check(page.is_visible("#p5-run") and page.is_hidden("#sheet") and 3 <= len(run["ids"]) <= 10 and ok and run["mode"] == "train",
          "« S'entraîner » : une série de Part 5 sur cette règle, corrigée au fur et à mesure", run)
    page.evaluate("() => { state.settings.p5Mode = 'train'; state.runs = {}; save(); showView('mots'); openPart('p5'); }")

    # the list on the home of Part 5
    page.click("#p5-home [data-fiches]")
    check(page.locator("#sheet .flist [data-fiche]").count() == got["n"] and page.locator("#sheet-body h3").count() == 7, "toutes les fiches, par compétence")
    check("0 / 1" in nb(page.inner_text('#sheet [data-fiche="concession"]')), "la réussite à droite de chaque fiche")
    shot(page, "fiches-liste")
    page.click('#sheet [data-fiche="comparer"]')
    page.click("#sheet [data-fiches]")
    check(page.evaluate("() => document.activeElement.dataset.fiche") == "comparer", "retour à la liste, sur la fiche lue")
    page.click("#sheet .close")
    check(page.is_hidden("#sheet") and page.evaluate("() => document.activeElement.matches('#p5-home [data-fiches]')"), "la feuille fermée, retour au bouton")

    # Progrès: the weakest skill of Part 5
    page.evaluate("""() => { state.q = {}; const d = dayNum();
      P5.filter(q => q.tag === "lien").slice(0, 60).forEach(q => { state.q[q.id] = { r: 1, ok: 0, l: 1, e: 1, d: d + 1, t: Date.now(), f: FICHE.get(q.id).id === "cause" ? 0 : 1 }; });
      P5.filter(q => q.tag === "forme").slice(0, 30).forEach(q => { state.q[q.id] = { r: 1, ok: 1, l: 0, e: 0, t: Date.now(), f: 1 }; });
      save(); }""")
    page.click('.tab[data-view="progres"]')
    weak = page.evaluate("() => weakTags('p5')")
    edge = page.evaluate("""() => { const was = JSON.stringify(state.q), out = [];
      for (const bad of [2, 1]) {
        state.q = {}; P5.filter(q => q.tag === "forme").slice(0, 20).forEach((q, i) => { state.q[q.id] = { r: 1, ok: 1, l: 0, e: 0, t: Date.now(), f: i < bad ? 0 : 1 }; });
        const div = document.createElement("div"); div.innerHTML = barHTML("x", 20 - bad, 20);
        out.push([weakTags("p5"), div.querySelector("i").className, div.querySelector("u").style.left]);
      }
      state.q = JSON.parse(was); return out; }""")
    check(edge == [[[["forme", 90]], "", "95%"], [[], "good", "95%"]], "repère C1 : 90 % reste à travailler, 95 % l'atteint (barre verte)", edge)
    box = page.locator("#view-progres .box", has_text="Les règles à relire")
    check(box.count() == 1 and "connecteurs" in box.inner_text() and box.locator("[data-fiche]").first.get_attribute("data-fiche") == "cause",
          "Progrès : la règle la plus ratée de la compétence la plus faible", (weak, box.all_inner_texts()))
    box.scroll_into_view_if_needed()
    shot(page, "fiches-progres")
    box.locator("[data-fiche]").first.click()
    check(page.is_visible("#sheet .ftab"), "la fiche s'ouvre depuis Progrès")
    page.keyboard.press("Escape")

    # no line of a sheet wider than the phone
    wide = page.evaluate("""() => { const out = []; for (const F of FICHES) { ficheSheet(F); const b = $("#sheet-body");
      if (b.scrollWidth > b.clientWidth + 1) out.push(F.id); } closeSheet(); return out; }""")
    check(wide == [], "aucune fiche ne déborde en largeur", wide)


SEED_ANSWERS = """([kinds, n, from, to, rate]) => {
      // n first answers in each part, spread evenly from `from` to `to` days ago, right at that rate
      const today = dayNum();
      for (const k of kinds) pool(k).slice(0, n).forEach((q, j) => {
        const ok = Math.floor((j + 1) * rate + 1e-9) > Math.floor(j * rate + 1e-9) ? 1 : 0, d = today - from + Math.floor((from - to + 1) * j / n);
        state.q[q.id] = { r: 1, ok, l: 1 - ok, f: ok, e: 0, t: d, s: d, at: Date.now(), ms: 9000, a: 0 }; });
      save(); showView("mots"); showView("progres"); }"""


def estimated_score(page, errors):
    print("\n— score estimé au jour le jour (vraie banque)")
    parts = ["p2", "p3", "p4", "p5", "p6", "p7"]
    view = lambda: nb(page.inner_text("#view-progres"))
    page.click('.tab[data-view="progres"]')
    check(page.locator("#view-progres [data-est]").count() == 6 and page.locator(".score.est").count() == 0 and "Part 7 : 10 questions" in view(),
          "aucune réponse : pas de score, les six parties à commencer")
    page.click('[data-est="p3"]')
    check(page.evaluate("() => [current, partOf(current)]") == ["ecoute", "p3"], "une partie qui manque s'ouvre d'ici")

    page.evaluate(SEED_ANSWERS, [["p5", "p6"], 100, 30, 0, 0.8])
    page.evaluate(SEED_ANSWERS, [["p7"], 9, 2, 0, 1])
    check(page.locator(".score.est").count() == 0 and "Part 7 : 1 question" in view().replace("\n", " "), "une partie à 9 réponses : pas encore de score")
    page.evaluate(SEED_ANSWERS, [["p7"], 100, 30, 0, 0.8])
    r = page.evaluate("() => { const x = estimator().at(dayNum()); return { L: x.L, R: x.R.score, total: x.total, want: scaled(SCALE_R, 0.8) }; }")
    check(r["L"] is None and r["total"] is None and abs(r["R"] - r["want"]) <= 10, "la lecture seule : son score, sans total", r)
    check("en lecture, sur 495" in view() and page.locator("#view-progres [data-est]").count() == 3 and page.locator("#est-curve").count() == 0,
          "les trois parties d'écoute manquent, pas de courbe")

    # sixty bad answers, then sixty good ones: only the latest count, and the curve goes up
    page.evaluate("() => { state.q = {}; }")
    page.evaluate(SEED_ANSWERS, [parts, 100, 40, 0, 0.5])
    before = page.evaluate("() => estimator().at(dayNum()).total")
    page.evaluate("""kinds => { for (const k of kinds) for (const q of pool(k).slice(100)) { const d = dayNum(); state.q[q.id] = { r: 1, ok: 1, l: 0, f: 1, e: 0, t: d, s: d }; }
      save(); showView("mots"); showView("progres"); }""", parts)
    r = page.evaluate("""() => { const E = estimator(), t = dayNum(), x = E.at(t); return { total: x.total, margin: x.margin, yesterday: E.at(t - 1).total, n: E.part("p7", t).n,
      rates: ["p2", "p3", "p4", "p5", "p7"].map(k => E.part(k, t).rate), pts: estPts.length, last: estPts[estPts.length - 1].total, first: estPts[0].day - t }; }""")
    check(430 <= before <= 500, "la moitié de réponses justes : vers 465 sur 990", before)
    check(r["total"] >= 900 and min(r["rates"]) > 0.97 and 55 <= r["n"] <= 65, "seules les 60 dernières questions nouvelles de chaque partie comptent", r)
    check(abs(r["yesterday"] - before) <= 60 and r["last"] == r["total"] and 30 <= r["pts"] <= 41, "la courbe garde l'estimation de chaque jour", r)
    check(10 <= r["margin"] <= 40, "marge d'erreur", r)

    # the weak skill practised alone does not drag the whole part down
    w = page.evaluate("""() => { const q = state.q, t = dayNum(); state.q = {};
      const add = (x, f, d) => { state.q[x.id] = { r: 1, ok: f, l: 1 - f, f, e: 0, t: d, s: d }; };
      for (const tag of Object.keys(P5_TAGS)) P5.filter(x => x.tag === tag).slice(0, 8).forEach(x => add(x, tag === "prep" ? 0 : 1, t - 5));
      P5.filter(x => x.tag === "prep").slice(8, 68).forEach(x => add(x, 0, t));
      const p = estimator().part("p5", t), share = P5.filter(x => x.tag === "prep").length / P5.length; state.q = q;
      return { rate: p.rate, raw: 48 / 116, want: 1 - share }; }""")
    check(abs(w["rate"] - w["want"]) < 0.1, "une compétence ratée puis travaillée seule ne compte que pour sa part", w)

    # days of first answers: noted, kept, and worked out for the records of a version before
    d = page.evaluate("""() => { const keep = state.q, t = dayNum(), q = P5[0]; state.q = {};
      recordAnswer(q, false, 5000, 0);
      const one = state.q[q.id].s;
      state.q[q.id].s = t - 12; recordAnswer(q, true, 5000, 0);
      const two = { ...state.q[q.id] };
      state.q[q.id] = { r: 2, ok: 1, l: 1, f: 0, e: 2, t: t - 3, d: t + 4 }; recordAnswer(q, true, 5000, 0);
      const old = state.q[q.id]; state.q = keep;
      return [one - t, two.s - t, two.f, two.t - t, old.s - t, firstDay({ r: 1, t: 50 })]; }""")
    check(d == [0, -12, 0, 0, -4, 50], "jour de la première réponse : noté, gardé, retrouvé pour une réponse d'avant", d)

    # the curve: read with the finger, the mouse or the keys
    page.evaluate("() => { state.q = {}; }")
    page.evaluate(SEED_ANSWERS, [parts, 100, 40, 0, 0.8])
    check("Aujourd’hui : " in nb(page.inner_text("#est-read")), "la courbe donne le score d'aujourd'hui")
    page.evaluate("() => document.querySelector('#est-read').scrollIntoView()")
    box = page.locator("#est-curve").bounding_box()
    page.mouse.move(box["x"] + 1, box["y"] + box["height"] / 2)
    first = page.evaluate("() => [document.querySelector('#est-curve').getAttribute('aria-valuenow'), document.querySelector('#est-read').textContent.includes(dateText(estPts[0].day))]")
    check(first == ["0", True], "le début de la courbe : le premier jour", first)
    page.focus("#est-curve")
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowLeft")
    at = page.evaluate("() => { const e = document.querySelector('#est-curve'); return [e.getAttribute('aria-valuenow'), e.getAttribute('aria-valuetext').includes(String(estPts[1].total))]; }")
    check(at == ["1", True], "au clavier, un jour à la fois", at)
    page.keyboard.press("End")
    check(page.evaluate("() => Number(document.querySelector('#est-curve').getAttribute('aria-valuenow')) === estPts.length - 1"), "Fin : retour à aujourd'hui")
    wide = page.evaluate("() => document.querySelector('#main').scrollWidth <= document.querySelector('#main').clientWidth")
    check(wide, "rien ne dépasse de l'écran")
    check("Le plus de points à gagner" in view() and "objectif : 945" in view(), "la partie qui rapporterait le plus, et l'objectif")
    page.click("#view-progres details.more summary")
    check(page.locator("#view-progres details[open] .brow").count() == 6, "le détail du calcul, partie par partie")
    page.evaluate("() => document.querySelector('.score.est').scrollIntoView()")
    shot(page, "score-estime")


def plan_du_jour(page, errors):
    print("\n— Progrès : plan du jour et régularité (vraie banque)")
    page.click('.tab[data-view="progres"]')
    text = nb(page.inner_text("#view-progres"))
    items = page.evaluate("() => state.plan.items.map(it => it.k)")
    check("Aujourd’hui" in text and "selon tes points faibles" in text and page.locator("#view-progres .prow").count() == len(items),
          "Progrès commence par le plan du jour", text[:200])
    check(items[:3] == ["mots", "p5", "p7"] and items[3] in ("p2", "p3", "p4") and items[4] in ("fm", "rf", "p6"),
          "plan : mots, Part 5, Part 7, une partie d'écoute, un exercice", items)
    page.click('#view-progres [data-plan="1"]')
    run = page.evaluate("() => state.runs.p5")
    check(page.evaluate("() => current") == "lecture" and len(run["ids"]) == 10 and run.get("plan") is True, "Part 5 du plan : série de 10", run["ids"])
    for i in range(10):
        answer_current(page, "p5")
        page.click('#p5-fb [data-act="next"]')
    btn = page.locator('#p5-done [data-plan]')
    check(btn.count() == 1 and "Suite du plan : Mots" in nb(btn.inner_text()), "fin de série : suite du plan", page.inner_text("#p5-done")[-200:])
    btn.click()
    check(page.evaluate("() => current") == "mots", "la suite du plan ouvre les mots")
    for i in range(10):
        page.click("#v-turn")
        page.click('#v-grades .grade[data-g="1"]')
    check("Mots du jour faits" in page.inner_text("#toast"), "mots du jour faits : message", page.inner_text("#toast"))
    page.click('.tab[data-view="progres"]')
    text = nb(page.inner_text("#view-progres"))
    check(page.locator("#view-progres .prow.done").count() == 2 and "2 faits sur 5" in text, "Progrès : deux éléments faits", text[:300])
    page.click('#view-progres [data-plan="2"]')
    run = page.evaluate("() => state.runs.p7")
    check(len(run["ids"]) == 2 and run.get("plan") is True, "Part 7 du plan : deux lots", run["ids"])
    answer_current(page, "p7")
    check(page.evaluate("() => state.log[dayNum()].p7lots") == 1, "un lot corrigé compte pour le plan")
    plan = page.evaluate("() => JSON.stringify(state.plan.items)")
    page.click('.tab[data-view="progres"]')
    check(page.evaluate("() => JSON.stringify(state.plan.items)") == plan, "le plan reste le même toute la journée")
    check("Reprendre" in page.inner_text('#view-progres .prow:nth-child(3)'), "série du plan en cours : Reprendre")
    view = page.evaluate("""() => { const r = state.runs.p7; state.runs.p7 = { ...r, mock: true };
      planGo(2); state.runs.p7 = r; return current; }""")
    check(view == "examen", "suite du plan pendant un examen blanc : l'onglet Examen")
    m = page.evaluate("""() => { const S = state.settings, t = dayNum(), was = S.exam;
      S.exam = new Date((t + 130) * 864e5).toISOString().slice(0, 10);
      const it = makePlan(t).items[0], fresh = vocabCounts().fresh; S.exam = was; return { n: it.n, why: it.why, fresh }; }""")
    check(m["n"] == min(m["fresh"], max(5, min(30, -(-m["fresh"] // 100)))) and "un mois avant" in m["why"],
          "examen dans 130 jours : assez de nouveaux mots par jour pour les voir tous un mois avant", m)

    # the weak points: a Part 5 skill below the C1 mark, the weakest part of listening
    page.evaluate("""() => {
      const t = dayNum(); let i = 0;
      for (const q of P5.filter(q => q.tag === "prep").slice(0, 8)) state.q[q.id] = { r: 1, ok: 0, l: 1, e: 0, f: i++ < 2 ? 1 : 0, t: t - 2 };
      for (const q of P2.slice(0, 10)) state.q[q.id] = { r: 1, ok: 1, l: 0, e: 0, f: 1, t: t - 2 };
      for (const q of QS.p3.slice(0, 10)) state.q[q.id] = { r: 1, ok: 1, l: 0, e: 0, f: 1, t: t - 2 };
      for (const q of QS.p4.slice(0, 10)) state.q[q.id] = { r: 1, ok: 0, l: 1, e: 0, f: 0, t: t - 2 };
      state.plan = null; renderProgress();
    }""")
    it = page.evaluate("() => state.plan.items")
    check(it[1]["tag"] == "prep" and "prépositions" in nb(it[1]["why"]), "Part 5 sur la compétence la plus faible", it[1])
    check(it[3]["k"] == "p4" and "la plus faible" in it[3]["why"], "écoute : la partie la plus faible", it[3])
    page.evaluate("() => planGo(1)")                 # the Part 5 of the plan is already done: no button left
    check(page.evaluate("() => state.runs.p5 && state.runs.p5.tag") == "prep", "la série du plan suit la compétence choisie")
    page.click('.tab[data-view="progres"]')

    # the plan done, and the four weeks
    page.evaluate("""() => {
      const t = dayNum(), L = state.log[t];
      for (const it of state.plan.items) if (it.k === "mots") L.n = Math.max(L.n || 0, it.n);
        else L[KINDS[it.k].sets ? it.k + "lots" : it.k] = it.n;
      state.log[t - 1] = { p5: 30 }; state.log[t - 2] = { n: 5 }; delete state.log[t - 3];
      state.log[t - (dateOfDay(t).getDay() + 6) % 7 - 22] = { n: 9 };   // the day before the first one shown
      planTick(); renderProgress();
    }""")
    text = nb(page.inner_text("#view-progres"))
    shown = page.evaluate("() => { const t = dayNum(); return (dateOfDay(t).getDay() + 6) % 7 + 22; }")
    check("3 jours actifs sur les %d derniers" % shown in text, "régularité : seuls les jours de la grille comptent",
          text[text.find("Régularité"):][:200])
    check(page.evaluate("() => state.log[dayNum()].plan") == 1 and "Plan du jour terminé" in nb(page.inner_text("#toast")), "plan terminé : noté et annoncé")
    check("Plan du jour terminé" in text and page.locator("#view-progres .prow .btn").count() == 0, "Progrès : plan terminé")
    check("Série en cours : 3 jours" in text and "1 plan du jour fini" in text, "régularité : série de jours, plans finis", text[text.find("Régularité"):][:200])
    check(page.locator(".cal i").count() == 28 and page.locator(".cal i.today.pl").count() == 1, "quatre semaines, aujourd'hui en vert")
    shot(page, "plan-du-jour", full=True)
    # done without an answer here (the other device's work, through the sync): noted when Progrès is shown, quietly
    quiet = page.evaluate("""() => { delete state.log[dayNum()].plan; state.plan.done = []; $("#toast").hidden = true;
      renderProgress(); return [state.log[dayNum()].plan, $("#toast").hidden]; }""")
    check(quiet == [1, True], "plan fini par la synchronisation : noté à l'ouverture de Progrès, sans message", quiet)
    mock = page.evaluate("""() => { delete state.log[dayNum()].plan; state.plan.done = []; $("#toast").hidden = true;
      const m = state.mock; state.mock = { stages: [] }; planTick(); state.mock = m;
      return [state.log[dayNum()].plan, $("#toast").hidden]; }""")
    check(mock == [1, True], "plan fini pendant un examen blanc : noté, sans message", mock)
    big = page.evaluate("() => plural(3, 'jour', 'jours', 'big num')")
    check(big == '<span class="big num">3</span> jours', "plural : le nombre dans une classe donnée", big)


def plan_after_words(page, errors):
    print("\n— plan du jour : la suite depuis « Tout est revu »")
    page.evaluate("""() => { const t = dayNum();
      for (const w of WORDS) state.words[w.id] = { b: 1, d: t + 1, r: 1, l: 0, t, s: t };
      state.plan = { day: t, items: [{ k: "mots", tag: "", n: 0, why: "" }, { k: "p5", tag: "", n: 10, why: "" }], done: [false, false] };
      save(); }""")
    page.reload()
    wait_ready(page)
    page.click('.tab[data-view="mots"]')
    btn = page.locator('#v-empty [data-plan="1"]')
    check(page.is_visible("#v-empty") and "Tout est revu" in page.inner_text("#v-empty") and btn.count() == 1, "mots finis : la suite du plan",
          page.inner_text("#v-empty"))
    btn.click()
    run = page.evaluate("() => state.runs.p5")
    check(page.evaluate("() => current") == "lecture" and run and run.get("plan") is True and len(run["ids"]) == 10, "elle lance la Part 5 du plan")


WORD_POS = """([sel, word]) => {
  for (const el of document.querySelectorAll(sel)) {
    if (!el.getClientRects().length) continue;
    const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n; (n = walk.nextNode());) {
      const i = n.data.indexOf(word);
      if (i < 0 || n.parentElement.closest("s, del, sup, .sr")) continue;
      n.parentElement.scrollIntoView({ block: "center" });
      const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + word.length);
      const c = r.getClientRects()[0];
      return [c.left + c.width / 2, c.top + c.height / 2];
    }
  }
  return null;
}"""


def tap_word(page, sel, word):
    """Touche un mot, là où il est à l'écran ; rend le texte de la feuille ouverte (« » sans feuille)."""
    if page.is_visible("#sheet"):
        page.keyboard.press("Escape")
    pos = page.evaluate(WORD_POS, [sel, word])
    if pos is None:
        raise AssertionError("mot introuvable : %s dans %s" % (word, sel))
    page.mouse.click(*pos)
    return nb(page.inner_text("#sheet-body")) if page.is_visible("#sheet") else ""


def own_words(page, errors):
    print("\n— mes mots : un mot touché dans une correction")
    mine = lambda: [w for w in state(page)["mine"].values() if not w.get("del")]
    sheet = lambda: nb(page.inner_text("#sheet-body"))
    run_with(page, "p5", "5t-001")
    check(tap_word(page, "#p5-text", "software") == "", "avant la réponse : un mot touché ne dit rien")
    page.click('#p5-opts .opt[data-c="1"]')
    check(page.is_visible("#p5-fb") and page.is_hidden("#sheet"), "répondre n'ouvre pas la fiche d'un mot")
    check("Touche un mot anglais" in page.inner_text("#p5-fb"), "correction : on dit que les mots se touchent")
    t = tap_word(page, "#p5-text", "software")
    check("software" in t and "pas encore dans tes listes" in t and "more efficiently than before" in t and "plus efficacement qu’avant" in t
          and page.inner_text("#sheet mark") == "software", "mot inconnu : la phrase complétée, le mot marqué, la traduction", t)
    said = page.evaluate("() => window.__said.length")
    page.click('#sheet [data-mine="say"]')
    page.wait_for_function("n => window.__said.slice(n).some(s => s.text === 'software')", arg=said, timeout=3000)
    check(True, "le mot se lit à voix haute")
    t = tap_word(page, "#p5-opts .opt", "efficiency")
    check("efficiency" in t and "Dans ce texte".upper() not in t.upper() and len(state(page)["runs"]["p5"]["ans"]) == 1, "un autre choix : le mot seul, la réponse ne change pas", t)
    t = tap_word(page, "#p5-fb .expl", "submit")
    check("submit" in t and "submit their expense reports" in t, "un mot anglais de l'explication : la phrase de la question pour exemple", t)
    check(tap_word(page, "#p5-fb .expl", "adverbe") == "", "un mot français ne s'ouvre pas")
    check(page.evaluate("""() => { const el = $("#p5-text"), r = document.createRange(); r.selectNodeContents(el); getSelection().removeAllRanges(); getSelection().addRange(r);
      el.dispatchEvent(new MouseEvent("click", { bubbles: true, clientX: el.getBoundingClientRect().left + 60, clientY: el.getBoundingClientRect().top + 30 }));
      const out = $("#sheet").hidden; getSelection().removeAllRanges(); return out; }"""), "un texte sélectionné n'est pas un mot touché")

    print("\n— mes mots : une carte")
    tap_word(page, "#p5-text", "reports")
    page.click('#sheet [data-mine="new"]')
    check(page.evaluate("() => [document.activeElement.id, $('#mf-en').value, $('#mf-fr').value]") == ["mf-fr", "reports", ""], "le mot est écrit, reste la traduction")
    page.keyboard.press("Enter")
    check("Écris sa traduction" in sheet() and not mine(), "sans traduction : rien n'est créé, et pourquoi")
    page.fill("#mf-en", "expense report")
    check(page.inner_text("#mf-ctx mark") == "expense reports", "l'expression entière : marquée dans l'exemple", page.inner_html("#mf-ctx"))
    page.fill("#mf-fr", "note de frais")
    shot(page, "mes-mots-carte")
    page.keyboard.press("Enter")
    w = mine()
    wid = next(iter(state(page)["mine"]))
    check(len(w) == 1 and w[0]["en"] == "expense report" and w[0]["fr"] == "note de frais" and "{expense reports}" in w[0]["ex"] and w[0]["exfr"].startswith("Le nouveau logiciel"),
          "carte créée avec la phrase, le mot marqué et la traduction", w)
    check(page.is_hidden("#sheet") and "Carte créée" in page.inner_text("#toast") and page.evaluate("() => ORDER[0]") == wid, "la fiche se ferme, la carte passe en premier", page.evaluate("() => ORDER"))
    t = tap_word(page, "#p5-text", "expense")
    check("note de frais" in t and "nouveau" in t and "Mes mots" in t and "Faire une autre carte" in t, "touché de nouveau : la carte, son sens, son état", t)
    page.click("#sheet .close")
    page.click('#p5-fb [data-act="next"]')

    print("\n— mes mots : dans chaque partie")
    run_with(page, "p2", "2t-004")
    page.wait_for_function("() => !document.querySelector('#p2-replay').hidden", timeout=8000)
    page.click('#p2-opts .opt[data-c="1"]')
    t = tap_word(page, "#p2-fb .tq", "invoice")
    check("facture" in t and "Thème un" in t and "Please send the invoice" in t and "Tu n’as pas envoyé la facture hier" in t, "Part 2 : un mot des thèmes, son sens et la phrase traduite", t)
    check("Touche un mot" not in page.inner_text("#p2-fb"), "le conseil s'efface après la première carte")
    page.click("#sheet .close")
    page.click('#p2-fb [data-act="next"]')
    page.click("#p2-done .errlist summary")
    t = tap_word(page, "#p2-done .tr-opts", "morning")
    check("I sent it this morning" in t and "Je l’ai envoyée ce matin" in t, "bilan : les mots d'une erreur se touchent aussi", t)
    page.click("#sheet .close")

    run_with(page, "p3", page.evaluate("() => [...SBYID.values()].find(s => s.kind === 'p3').qs[0].id"))
    page.click('#p3-run [data-act="check"]')
    page.wait_for_timeout(400)
    n = page.evaluate("() => window.__said.length")
    check(tap_word(page, "#p3-fb .line", "booth") == "", "Part 3 : une réplique touchée…")
    page.wait_for_function("n => window.__said.length > n", arg=n, timeout=3000)
    check("réécouter" in page.inner_text("#p3-linehint"), "… est relue")
    page.click('#p3-fb [data-act="wordline"]')
    page.wait_for_timeout(200)
    n = page.evaluate("() => window.__said.length")
    t = tap_word(page, "#p3-fb .line", "booth")
    check("The booth rental went up" in t and "La location du stand a augmenté" in t and page.evaluate("() => window.__said.length") == n
          and "Touche un mot" in page.inner_text("#p3-linehint"), "« Sens d'un mot » : le mot, sa phrase et sa traduction, sans relire", t)
    t = tap_word(page, "#p3-fb .line", "Daniel")
    check("Did you get a chance" in t, "phrase trop courte : la réplique entière pour exemple", t)
    page.click("#sheet .close")

    run_with(page, "p6", page.evaluate("() => QS.p6[0].id"))
    page.click('#p6-run [data-act="check"]')
    t = tap_word(page, "#p6-run .doc", "entrance")
    check("will be closed for repairs" in t and "sera fermée pour travaux" in t, "Part 6 : la phrase avec la bonne réponse, sa traduction", t)
    page.click("#sheet .close")
    run_with(page, "p7", page.evaluate("() => QS.p7[0].id"))
    page.click('#p7-run [data-act="check"]')
    t = tap_word(page, "#p7-run .doc", "dock")
    check("Construction of a second dock at the airport begins in March." in t and "La construction d’un second quai" in t, "Part 7 : la phrase sans les repères [1] à [4]", t)
    t = tap_word(page, "#p7-run .doc", "Ferry")
    check("Harbor City Expands Ferry Service" in t and t.startswith("ferry"), "un mot d'un titre : sans la majuscule du titre", t)
    page.click("#sheet .close")

    page.evaluate("() => { state.runs = {}; live.dic = {}; openPart('dic'); }")
    page.click('#dic-home [data-act="start"]')
    word = page.evaluate("() => { const t = DICBYID.get(state.runs.dic.ids[0]).text; return t.match(/[A-Za-z]{5,}/)[0]; }")
    page.fill("#dic-input", "nothing")
    page.click('#dic-run [data-act="check"]')
    t = tap_word(page, "#dic-fb .dic-diff", word)
    check(word.lower() in t.lower() and page.locator("#sheet .trad, #sheet .w-fr").count() > 0, "dictée : un mot de la correction", t)
    page.click("#sheet .close")
    page.evaluate("() => { state.runs = {}; live.dic = {}; save(); }")

    print("\n— mes mots : réviser, modifier, supprimer")
    page.click('.tab[data-view="mots"]')
    check("expense report" in page.inner_text("#vcard") and "Mes mots" in page.inner_text("#vcard"), "la carte vient avant les nouveaux mots des thèmes", page.inner_text("#vcard"))
    page.click("#v-turn")
    check("note de frais" in page.inner_text("#vcard") and page.inner_text("#vcard mark") == "expense reports", "au dos : le sens et la phrase")
    t = tap_word(page, "#vcard .v-ex", "software")
    check("pas encore dans tes listes" in t, "un mot de l'exemple se touche aussi", t)
    page.click("#sheet .close")
    page.click('#vcard [data-mine="edit"]')
    check(page.input_value("#mf-en") == "expense report" and "{" not in page.input_value("#mf-ex"), "Modifier : la carte dans le formulaire")
    page.evaluate("() => { $('#mf details').open = true; }")
    page.fill("#mf-note", "Aussi *expense claim*, l'anglais {britannique}")
    page.click('#mf [type="submit"]')
    w = mine()[0]
    check(w["note"] == "Aussi *expense claim*, l’anglais britannique" and "{expense reports}" in w["ex"] and page.is_visible("#v-grades")
          and "expense claim" in page.inner_text("#vcard .v-note"), "enregistrée : la carte à l'écran change, toujours retournée", w)
    page.click('.grade[data-g="1"]')
    check(state(page)["words"][wid]["b"] == 1 and page.evaluate("() => vstudy.cur") != wid, "elle suit les seaux comme les autres")
    page.click("#v-browse")
    page.fill("#w-q", "note de")
    page.click("#w-list .wrow")
    check("seau 1" in page.inner_text("#w-list") and page.locator('#w-list [data-mine="edit"]').count() == 1, "Tous les mots : la carte, son état, Modifier", page.inner_text("#w-list"))
    shot(page, "mes-mots-liste")
    page.fill("#w-q", "shareholding")
    page.click('#sheet [data-mine="add"]')
    check(page.evaluate("() => [$('#mf-en').value, $('#mf details').open, document.activeElement.id]") == ["shareholding", True, "mf-fr"], "Ajouter un mot : ce qu'on cherchait est déjà écrit")
    page.fill("#mf-en", "invoice")
    check("Déjà dans le thème Thème un : facture" in nb(page.inner_text("#mf-known")), "un mot des thèmes : son sens est rappelé", page.inner_text("#mf-known"))
    page.fill("#mf-fr", "Facture")
    page.click('#mf [type="submit"]')
    check("avec ce sens" in sheet() and len(mine()) == 1, "même mot, même sens : refusé")
    page.fill("#mf-en", "Expense report")
    page.click('#mf [type="submit"]')
    check("déjà une carte" in sheet() and len(mine()) == 1, "deux cartes pour le même mot : refusé")
    page.fill("#mf-en", "reports")
    page.click('#mf-base [data-mine="base"]')
    check(page.input_value("#mf-en") == "report", "la forme de base se prend d'un toucher")
    page.fill("#mf-en", "renovated")
    page.fill("#mf-ex", "The old lobby was renovated last spring.")
    page.fill("#mf-fr", "rénové")
    page.click('#mf [type="submit"]')
    check(len(mine()) == 2 and page.input_value("#w-q") == "shareholding" and "{renovated}" in mine()[1]["ex"], "carte ajoutée depuis la liste : retour à la liste", mine())
    page.keyboard.press("Escape")
    page.click('.tab[data-view="reglages"]')
    check("Mes mots" in page.inner_text("#view-reglages") and "2 mots, 1 vus" in nb(page.inner_text("#view-reglages")) and "10 mots ;" in nb(page.inner_text("#view-reglages")),
          "Réglages : la liste Mes mots, à part des mots de l'appli", nb(page.inner_text("#view-reglages"))[:200])
    page.click('.switch[data-list="mine"]')
    check(page.evaluate("() => ORDER.length") == 10, "la liste se désactive comme un thème")
    page.click('.switch[data-list="mine"]')
    page.reload()
    wait_ready(page)
    check(page.evaluate("() => [ORDER.length, WORDS.length, VLISTS[0].nom]") == [12, 12, "Mes mots"], "les cartes reviennent à l'ouverture")
    page.click('.tab[data-view="mots"]')
    page.click("#v-browse")
    page.fill("#w-q", "expense")
    page.click("#w-list .wrow")
    page.click('#w-list [data-mine="edit"]')
    page.click('#sheet [data-mine="del"]')
    page.click('#sheet [data-mine="keep"]')
    page.click('#sheet [data-mine="del"]')
    check("et sa progression" in sheet() and len(mine()) == 2, "Supprimer demande confirmation")
    page.click('#sheet [data-mine="del-yes"]')
    s = state(page)
    check(len(mine()) == 1 and s["mine"][wid]["del"] == 1 and wid not in s["words"] and page.evaluate("id => !WBYID.has(id) && !ORDER.includes(id)", wid)
          and page.input_value("#w-q") == "expense" and page.locator("#w-list .wrow").count() == 0, "carte et progression supprimées", s["mine"])
    page.keyboard.press("Escape")

    print("\n— mes mots : recherche des formes")
    r = page.evaluate("""() => {
      const hit = (t, w) => wordHits(t, t.indexOf(w)).map(x => x.en);
      return [hit("They met the revised deadline.", "met"), hit("They met their deadline.", "met"), hit("We are meeting a deadline today.", "deadline"),
        hit("The survey was carried out online.", "out"), hit("I called on behalf of my manager.", "on"), hit("Invoices are due.", "Invoices"),
        hit("It was reimbursed promptly.", "reimbursed"), hit("Please carry the box.", "carry"),
        [...formsOf("planned")].includes("plan"), [...formsOf("studies")].includes("study"), [...formsOf("shelves")].includes("shelf"), [...formsOf("its")].length,
        baseForm("wrote"), baseForm("invoices"), baseForm("table"),
        spanFrom("Please keep all of us posted.", "keep someone posted"), markWord("She sent her regrets.", "send one’s regrets"),
        frUnits("M. Diallo est là. Il dit : « Non. » Mme Roy part."), norm("  x ")];
      function norm(en) { const s = normalizeState({ mine: { "m-abcdefgh": { en: "a", fr: "b", ex: 3, at: "x" }, "m-abcdefgi": { en: "", fr: "b" }, zz: { en: "a", fr: "b" },
        "m-abcdefgj": { at: Date.now(), del: 1 }, "m-abcdefgk": { at: 5, del: 1 }, "m-abcdefgl": "x" }, words: { "m-abcdefgj": { b: 1, d: 3, r: 1, l: 0, t: 1 }, "m-abcdefgh": { b: 1, d: 3, r: 1, l: 0, t: 1 } } });
        return [s.mine, Object.keys(s.words)]; }
    }""")
    check(r[0] == [] and r[1] == r[2] == ["meet a deadline"], "une expression se trouve à toutes ses formes, a = the = their", r[:3])
    check(r[3] == ["carry out"] and r[4] == ["on behalf of"] and r[5] == ["invoice"] and r[6] == ["reimburse"] and r[7] == [], "expressions et formes, sans deviner", r[3:8])
    check(r[8] and r[9] and r[10] and r[11] == 1 and r[12:15] == ["write", "invoice", ""], "formes de base", r[8:15])
    check(r[15] == [7, 28] and r[16] == "She {sent her regrets}.", "someone, one's", r[15:17])
    check(r[17] == ["M. Diallo est là.", "Il dit : « Non. »", "Mme Roy part."], "phrases françaises", r[17])
    m, w = r[18]
    check(sorted(m) == ["m-abcdefgh", "m-abcdefgj"] and m["m-abcdefgh"]["ex"] == "" and m["m-abcdefgh"]["at"] == 0 and w == ["m-abcdefgh"], "cartes abîmées retirées, suppression gardée un an", r[18])


def own_words_real(page, errors):
    r = page.evaluate("""() => {
      const X = lex(), bad = [];
      for (const set of SBYID.values()) {
        const texts = set.lines.map(l => l[1]).concat(set.docs.map(d => d.text), set.text.replace(/\\[([1-4])\\]/g, (m, n) => set.qs[n - 1] ? set.qs[n - 1].opts[set.qs[n - 1].ans] : ""));
        for (const t of texts) for (const line of t.replace(/\\s*\\[[1-4]\\]/g, "").split("\\n")) {
          const all = sentenceKey(line);
          if (all && !X.fr.has(all) && unitsOf(all).some(u => !X.fr.has(u))) bad.push(set.id + " : " + all.slice(0, 60));
        }
      }
      return [bad, X.gloss.size, VLISTS.some(L => L.id === "mine"), [...X.gloss.values()].filter(g => !g.fr || /[*{}]/.test(g.en + g.fr)).map(g => g.en)];
    }""")
    check(not r[0], "vraie banque : chaque phrase d'un texte a sa traduction", (len(r[0]), r[0][:5]))
    check(r[1] > 700 and not r[3], "vraie banque : sens donnés dans les notes et les familles", (r[1], r[3][:8]))
    check(not r[2], "aucune liste de la banque ne s'appelle « mine »")


def reserved_exams(page, errors):
    """Examens réservés, sur la vraie banque : leurs questions hors des séries, l'examen, ses corrections."""
    print("\n— examens réservés")
    r = page.evaluate("""() => {
      const list = examList(), all = [...QBYID.values()].filter(q => q.exam), free = Object.keys(KINDS).flatMap(k => pool(k));
      const counts = list.map(n => Object.keys(EST_PARTS).map(k => examQs(k).filter(q => q.exam === n).length));
      dicPool();
      return { list, counts, leak: free.filter(q => q.exam).length, sets: Object.values(SETS).flat().filter(s => s.qs[0].exam).length,
        dic: [...DICBYID.keys()].filter(id => /^[34]x/.test(id)).length, rules: FICHES.flatMap(ficheP5).filter(q => q.exam).length,
        ruled: all.filter(q => q.kind === "p5" && !FICHE.has(q.id)).length,
        bank: mockStages("full").flatMap(s => s.ids).filter(id => (QBYID.get(id) || SBYID.get(id).qs[0]).exam).length };
    }""")
    check(r["list"] and r["list"] == list(range(1, len(r["list"]) + 1)), "les examens réservés sont complets", r["list"])
    check(all(c == [25, 39, 30, 30, 16, 54] for c in r["counts"]), "chacun a 194 questions, au format du test", r["counts"])
    check([r[k] for k in ("leak", "sets", "dic", "rules", "bank")] == [0] * 5,
          "leurs questions : ni dans les séries, ni dans la dictée, ni dans les fiches, ni dans l'examen de la banque", r)
    check(r["ruled"] == 0, "chaque phrase réservée a pourtant sa fiche, pour la correction")
    page.click('.tab[data-view="examen"]')
    box = "#view-examen "
    check(page.get_attribute(box + '[data-set="mockFrom"][data-v="1"]', "aria-pressed") == "true" and page.locator(box + '[data-set="mockFormat"]').count() == 0
          and "194 questions écrites pour cet examen" in nb(page.inner_text("#view-examen")), "l'examen 1 est proposé d'office, sans choix de format")
    shot(page, "examen-reserve")
    size = page.viewport_size
    page.set_viewport_size({"width": 320, "height": 568})
    page.evaluate("() => { state.settings.textSize = 'xl'; applyLook(state.settings); }")
    over = page.evaluate("() => [...document.querySelectorAll('#view-examen .seg, #view-examen .seg button')].filter(e => e.scrollWidth > e.clientWidth).map(e => e.textContent)")
    check(page.locator(box + '[data-set="mockFrom"]').count() == len(r["list"]) + 1 and over == [], "petit écran et gros texte : les choix tiennent dans le cadre", over)
    page.evaluate("() => { state.settings.textSize = 'm'; applyLook(state.settings); }")
    page.set_viewport_size(size)
    page.click(box + '[data-set="mockFrom"][data-v="bank"]')
    check(page.locator(box + '[data-set="mockFormat"]').count() == 4 and "carnet d’erreurs" in page.inner_text("#view-examen"), "Banque : les quatre formats, comme avant")
    page.click(box + '[data-set="mockFrom"][data-v="1"]')
    page.click(box + '[data-act="mock-start"]')
    m = page.evaluate("() => [state.mock.exam, state.mock.format, state.mock.stages.map(s => s.ids.length), state.mock.stages[0].ids[0], current]")
    check(m == [1, "full", [25, 13, 10, 30, 4, 15], "2xa-001", "ecoute"], "l'examen part avec ses questions, dans l'ordre", m)
    page.evaluate("() => { const q = curQ('p2'); recordAnswer(q, false, 900, (q.ans + 1) % 3); save(); stopRun('p2'); }")
    check("Examen 1 · Part 2" in page.inner_text("#view-examen"), "en pause : l'examen a son nom")
    page.click(box + '[data-act="mock-drop"]')
    page.click(box + '[data-act="mock-drop-yes"]')
    check("Déjà commencé : tu as vu 1 de ses questions" in nb(page.inner_text("#exam-state")), "abandonné : les questions déjà vues sont annoncées")
    # tout juste, sauf la première question de chaque partie ; les deux derniers lots de lecture sans réponse
    page.evaluate("""() => {
      delete state.q["2xa-001"];
      startMock("1");
      const M = state.mock; stopTimers("p2"); speech.stop(); state.runs.p2 = null; live.p2 = {};
      for (const S of M.stages) {
        const K = KINDS[S.kind], ids = S.kind === "p7" ? S.ids.slice(0, -2) : S.ids;
        const ans = ids.map((id, i) => unitQs(S.kind, id).map((q, j) => {
          const c = i + j ? q.ans : (q.ans + 1) % q.opts.length;
          recordAnswer(q, c === q.ans, 20000, c);
          return { id: q.id, c, ok: c === q.ans, ms: 20000 };
        }));
        M.res.push({ kind: S.kind, ids: S.ids, ans: K.sets ? ans : ans.flat(), why: S.kind === "p7" ? "time" : "" });
      }
      M.leftR = 0; M.stage = M.stages.length;
      mockFinish();
    }""")
    e = page.evaluate("() => state.mocks[0]")
    check([e["exam"], e.get("again"), e["L"]["n"], e["L"]["ok"], e["R"]["n"], e["R"]["ok"]] == [1, None, 94, 91, 100, 87], "résultat : 94 questions d'écoute, 100 de lecture", e)
    text = nb(page.inner_text("#view-examen"))
    check("Examen 1" in text and page.locator("#view-examen > details.more").count() == 6, "résultats au nom de l'examen, une correction par partie",
          (text[:200], page.locator("#view-examen > details.more").count()))
    page.click("#view-examen details.more summary >> nth=0")
    check("ne reviennent pas dans tes séries" in page.inner_text("#view-examen"), "les erreurs d'un examen réservé ne reviennent pas en série")
    check(page.evaluate("() => Object.entries(state.q).filter(([id, s]) => s.e || s.d).length") == 0, "rien dans le carnet d'erreurs")
    check(page.evaluate("() => { const E = estimator(); return Object.keys(EST_PARTS).map(k => E.part(k, dayNum()).need); }") == [0] * 6
          and page.evaluate("() => estimator().at(dayNum()).total") > 850, "ses réponses comptent dans le score estimé du jour")
    before = page.evaluate("() => $('#view-examen').textContent")
    page.click(box + '[data-act="mock-close"]')
    nx = page.evaluate("() => mockFrom()")
    check(nx == "1", "le choix fait reste à l'écran", nx)
    page.evaluate("() => { state.settings.mockFrom = ''; renderExam(); }")
    check(page.evaluate("() => mockFrom()") == ("2" if len(r["list"]) > 1 else "bank"), "sans choix, l'examen suivant pas encore fait est proposé")
    page.click(box + '[data-set="mockFrom"][data-v="1"]')
    text = nb(page.inner_text("#view-examen"))
    check("Fait le" in text and "%d sur 990" % e["total"] in text and "trop flatteur" in text and "Refaire l’examen" in text, "examen fait : date, score, avertissement", text[:300])
    shot(page, "examen-reserve-fait")
    page.reload()
    wait_ready(page)
    page.click('.tab[data-view="examen"]')
    page.click(box + '[data-act="mock-review"]')
    after = page.evaluate("() => $('#view-examen').textContent")
    check(after == before, "les corrections se relisent plus tard, à l'identique", next((before[i - 80:i + 80], after[i - 80:i + 80]) for i in range(len(before)) if before[i:i + 1] != after[i:i + 1]) if after != before else "")
    check("Pas eu le temps" in page.inner_html("#view-examen"), "les questions laissées sans réponse y sont aussi")
    page.click(box + '[data-act="mock-close"]')
    page.evaluate("() => { startMock('1'); stopTimers('p2'); speech.stop(); state.runs.p2 = null; live.p2 = {}; state.mock.res = []; mockFinish(); }")
    check(page.evaluate("() => [state.mocks[0].again, mockName(state.mocks[0])]") == [1, "Examen 1, refait"], "un second passage est noté comme tel")
    r = page.evaluate("""() => { const n = s => normalizeState(s), m = { L: {}, R: {}, at: 1, format: "full" };
      return [n({ mocks: [{ ...m, exam: "x" }, { ...m, exam: 2 }] }).mocks.map(x => x.exam), ["9", "bank", "", "zz"].map(v => n({ settings: { mockFrom: v } }).settings.mockFrom)]; }""")
    check(r == [[None, 2], ["9", "bank", "", ""]], "état abîmé : examen ou choix inconnus écartés", r)


def damaged_state(page, errors):
    print("\n— état enregistré abîmé")
    r = page.evaluate("""() => {
      const norm = (dic, plan) => { const s = normalizeState({ runs: { dic }, plan }); return [s.runs.dic, s.plan]; };
      return [norm({ ids: ["a"], i: 3, ans: [] })[0], norm({ ids: [1, 2], i: 0, ans: [] })[0],
        norm({ ids: ["a", "b"], i: 1, ans: [{ id: "a", typed: "x", pct: 50, ok: false }, "junk"] })[0],
        norm({ ids: ["a", "b"], i: 1, ans: ["junk"] })[0],
        norm(null, { day: 5, items: [{ k: "zz", n: 1 }, { k: "p5", n: 10 }, { k: "mots", n: -1 }, "x"], done: [1, 0] })[1],
        norm(null, "plan")[1], norm(null, { day: 5.5, items: [] })[1]];
    }""")
    check(r[0] is None and r[1] is None, "dictée en cours mal formée : oubliée", r[:2])
    check(r[2] is not None and len(r[2]["ans"]) == 1 and "mode" not in r[2], "dictée en cours : les réponses abîmées retirées", r[2])
    check(r[3] is None, "dictée sans la réponse d'une phrase passée : oubliée", r[3])
    check(r[4] == {"day": 5, "items": [{"k": "p5", "n": 10}], "done": [False]}, "plan du jour : les éléments inconnus retirés, avec leur état", r[4])
    check(r[5] is None and r[6] is None, "plan du jour mal formé : refait", r[5:])


def on_new_page(browser, url, errors, test, **kw):
    """Le test sur une page neuve (appli prête), fermée ensuite."""
    ctx, page = new_page(browser, errors, **kw)
    page.goto(url)
    wait_ready(page)
    test(page, errors)
    ctx.close()


def main():
    errors = []
    site = fresh_copy("site")
    httpd, url = serve(site)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx, page = new_page(browser, errors)
        page.goto(url)
        wait_ready(page)
        vocab(page, errors)
        part5(page, errors)
        part2(page, errors)
        reading_sets(page, errors)
        listening_sets(page, errors)
        evidence(page, errors)
        dictation(page, errors)
        mock_reading(page, errors)
        scores_and_draw(page, errors)
        progress_settings(page, errors)
        backup(page, errors)
        damaged_state(page, errors)
        print("\n— hors ligne")
        page.evaluate("() => navigator.serviceWorker.ready")
        page.reload()
        wait_ready(page)
        page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=10000)
        ctx.set_offline(True)
        page.reload()
        wait_ready(page)
        check(page.evaluate("() => P5.length") == 12 and page.evaluate("() => WORDS.length") == 10, "hors ligne : l'appli et la banque se chargent")
        ctx.close()

        listening_exam(browser, url, errors)
        mock_listening(browser, url, errors)
        voice_choice(browser, url, errors)
        on_new_page(browser, url, errors, plan_after_words)
        on_new_page(browser, url, errors, own_words)
        reading_time(browser, url, errors)

        print("\n— sans voix")
        ctx, page = new_page(browser, errors, voices=[])
        page.goto(url)
        wait_ready(page)
        page.click('.tab[data-view="ecoute"]')
        page.wait_for_timeout(3300)
        check("Aucune voix anglaise" in page.inner_text("#p2-home"), "sans voix : message")
        page.click('[data-set="p2Mode"][data-v="exam"]')
        check(page.is_disabled('#p2-home [data-act="start"]'), "sans voix : pas de mode examen")
        page.click('#p2-home [data-part="dic"]')
        check("Aucune voix anglaise sur cet appareil. La dictée en demande une." in page.inner_text("#dic-home")
              and page.is_disabled('#dic-home [data-act="start"]'), "sans voix : pas de dictée", page.inner_text("#dic-home")[-200:])
        page.click('#dic-home [data-part="p2"]')
        page.click('[data-set="p2Mode"][data-v="train"]')
        page.click('#p2-home [data-act="start"]')
        check(page.is_visible("#p2-read") and page.evaluate("() => curQ('p2').text") in page.inner_text("#p2-read"), "sans voix : le texte à lire")
        ctx.close()

        print("\n— écrans")
        for scheme in ("light", "dark"):
            ctx, page = new_page(browser, errors, scheme=scheme, size=(1366, 768), mobile=False)
            page.goto(url)
            wait_ready(page)
            shot(page, "ordinateur-mots-" + scheme)
            page.click('.tab[data-view="lecture"]')
            page.click('#p5-home [data-act="start"]')
            shot(page, "ordinateur-p5-" + scheme)
            ctx.close()
        ctx, page = new_page(browser, errors, scheme="dark")
        page.goto(url)
        wait_ready(page)
        page.click("#v-turn")
        shot(page, "mots-verso-sombre")
        page.click('.tab[data-view="ecoute"]')
        page.click('#p2-home [data-act="start"]')
        page.wait_for_function("() => !document.querySelector('#p2-replay').hidden", timeout=6000)
        page.click('#p2-opts .opt[data-c="0"]')
        shot(page, "p2-correction-sombre", full=True)
        ctx.close()

        print("\n— vraie banque")
        real = fresh_copy("site-reel", real_bank=True)
        httpd2, url2 = serve(real)
        expected = {"mots": 0, "part2": 0, "part3": 0, "part4": 0, "part5": 0, "part6": 0, "part7": 0, "familles": 0, "reformulations": 0, "collocations": 0, "fiches": 0}
        config = json.load(open(os.path.join(real, "banque", "banque.json"), encoding="utf-8"))
        for entry in config["listes"]:
            path = os.path.join(real, "banque", entry["fichier"])
            if not os.path.exists(path) or entry.get("examen"):   # les examens réservés : reserved_exams
                continue
            if entry["type"] == "fiches":
                expected["fiches"] += len(json.load(open(path, encoding="utf-8-sig"))["fiches"])
            elif entry["fichier"].endswith(".json"):   # sets: their questions
                expected[entry["type"]] += sum(len(s["questions"]) for s in json.load(open(path, encoding="utf-8-sig"))["sets"])
            else:
                lines = open(path, encoding="utf-8-sig").read().splitlines()[1:]
                expected[entry["type"]] += sum(1 for l in lines if l.strip() and not l.startswith("#"))
        ctx, page = new_page(browser, errors)
        page.goto(url2)
        wait_ready(page)
        got = page.evaluate("() => ({mots: WORDS.length, part2: P2.length, part3: QS.p3.length, part4: QS.p4.length, part5: P5.length, "
                            "part6: QS.p6.length, part7: QS.p7.length, familles: QS.fm.length, reformulations: QS.rf.length, collocations: QS.co.length, fiches: FICHES.length, missing: missingFiles})")
        check(got["missing"] == [], "tous les fichiers de la banque sont lus", got["missing"])
        check({k: got[k] for k in expected} == expected, "chaque ligne de la banque devient une carte ou une question", (got, expected))
        n = page.evaluate("""() => { const q = {}; for (const s of mockStages('full'))
          q[s.kind] = KINDS[s.kind].sets ? s.ids.reduce((n, id) => n + SBYID.get(id).qs.length, 0) : s.ids.length; return q; }""")
        listen, read = n.get("p2", 0) + n.get("p3", 0) + n.get("p4", 0), n.get("p5", 0) + n.get("p6", 0) + n.get("p7", 0)
        check(listen == 94 and 98 <= read <= 106, "examen complet sur la vraie banque : 94 questions d'écoute, environ 100 de lecture", n)
        page.click('.tab[data-view="lecture"]')
        page.click('#p5-home [data-part="p5"]') if page.is_visible('#p5-home [data-part="p5"]') else None
        page.click('#p5-home [data-act="start"]')
        check(page.is_visible("#p5-text .gap"), "une série de Part 5 démarre sur la vraie banque")
        shot(page, "vraie-banque-p5")
        bad = page.evaluate("""() => { const out = [];
          for (const set of SBYID.values()) {
            if (!["p3", "p4", "p7"].includes(set.kind)) continue;
            const units = [...evRoot(set).querySelectorAll(".u")].map(el => el.textContent);
            for (const q of set.qs) {
              if (!q.ev.length) out.push(q.id + " : pas de preuve");
              for (const f of q.ev) { const n = units.filter(u => u.includes(f)).length; if (n !== 1) out.push(q.id + " : " + n + " × " + f); }
            }
          }
          return out; }""")
        check(not bad, "vraie banque : chaque question des Parts 3, 4 et 7 a sa preuve, dans une seule phrase du texte", (len(bad), bad[:8]))
        ctx.close()
        on_new_page(browser, url2, errors, own_words_real)
        on_new_page(browser, url2, errors, reserved_exams)
        on_new_page(browser, url2, errors, exercises)
        on_new_page(browser, url2, errors, fiches)
        on_new_page(browser, url2, errors, estimated_score)
        on_new_page(browser, url2, errors, plan_du_jour)
        httpd2.shutdown()
        browser.close()
    httpd.shutdown()
    finish(errors)


if __name__ == "__main__":
    main()
