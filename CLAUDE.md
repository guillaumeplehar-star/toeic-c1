# Cap 945 : guide pour Claude Code

Appli d’entraînement au **TOEIC Listening & Reading**, objectif **C1** (≈ 945/990). Utilisateur : Guillaume,
francophone, niveau B2 solide, examen début 2028. Usage principal sur iPhone, appli installée depuis Safari sur
l’écran d’accueil, hors ligne. Ordinateur sous Windows (PowerShell ; Python s’y appelle `py`, ou `python`). Réponds
en français. Petite sœur de 形音义 (dépôt `xingyinyi`, flashcards de chinois) : même façon de faire, même planning
en seaux pour le vocabulaire.

**Ce dépôt est le site publié** (GitHub Pages, branche `main`, racine) : dépôt
https://github.com/guillaumeplehar-star/toeic-c1, site https://guillaumeplehar-star.github.io/toeic-c1/. Pas de
framework, pas de compilation : `index.html` contient tout le HTML, le CSS et le JavaScript. Publier : `git add -A`,
`git commit`, `git push` (une à deux minutes).

Version 1 : vocabulaire, Part 5, Part 2. Version 2 : Parts 3-4 (conversations et exposés, questions écrites lues
avant l’audio) et Parts 6-7 (textes à trous ; lecture simple, double, triple). Version 3 : examens blancs (onglet
Examen, score estimé sur 990 et niveau CECRL) et tirage selon les points faibles ; puis séries B des Parts 3, 4 et
6, puis installation sur ordinateur et synchronisation entre appareils (serveur de 形音义), puis séries C
(documents simples) et D (doubles et triples) de la Part 7, séries C des Parts 3 et 4, dictée, familles de mots et reformulations (exercices de l’onglet Lecture), plan du jour
et régularité (Progrès), relecture des 1 466 mots (décembre 2026 : exemples, traductions, notes), réplique et preuve
(Parts 3, 4, 7), série D de la Part 3 et série E de la Part 7 (documents simples), collocations (troisième exercice de Lecture), fiches de règles,
score estimé au jour le jour (Progrès), rappel chaque jour (notification), mes mots (un mot touché dans une correction
devient une carte), trois examens blancs réservés (questions absentes des séries).
La Part 1 (photos)
est laissée de côté.

## Fichiers

| Chemin | Rôle |
|---|---|
| `index.html` | L’appli entière. |
| `sw.js` | Service worker : réseau d’abord (4 s au plus), sinon copie locale (caches `cap945-…`). Rappel chaque jour : `push` (`reminder`), `notificationclick` (`openPlan`). |
| `manifest.webmanifest`, `*.png` | Installation sur l’écran d’accueil ; icônes dessinées par `outils/icones.py`. |
| `fonts/` | Andika (police `"AndikaX"`, sous-ensembles latins, licence OFL), reprise de 形音义. |
| `banque/` | Le contenu : `banque.json` (liste des fichiers : `id`, `type` = `mots` / `part2` … `part7` / `familles` / `reformulations` / `collocations` / `fiches`, `nom`, `fichier`, `actif` facultatif, `examen` : n pour les six fichiers `part…-xa`, `-xb`, `-xc` de l’examen réservé n), un `.tsv` par fichier de mots, de Parts 2 et 5, de familles de mots, de reformulations ou de collocations, un `.json` de lots (`{"sets": […]}`) par fichier des Parts 3, 4, 6, 7, et `fiches.json` (`{"fiches": […]}`, fiches de règles). |
| `outils/consignes.md` | Format exact des fichiers et règles de rédaction et de relecture (à donner aux agents qui écrivent du contenu). |
| `outils/banque.py` | `verifier` (dont la preuve `ev` des Parts 3, 4, 7 : chaque extrait une seule fois dans le lot ; une question sans preuve est signalée ; fiches de règles : chaque question de Part 5 dans une fiche et une seule ; examens réservés : six parties, au format du test, `check_exams`), `stats`, `corriger` (apostrophes droites), `doublons` (questions trop proches entre séries : à lancer après tout ajout de questions). |
| `outils/version_appli.py` | À lancer après toute modification de l’appli : `const BUILD` et `VERSION`/`EXTRA` de `sw.js`. |
| `outils/icones.py` | Refait les icônes (Pillow). |
| `tests/test_appli.py`, `tests/commun.py` | Test Playwright complet ; `tests/donnees/banque` : banque figée des tests (ne pas la synchroniser avec `banque/` ; lots JSON écrits par `tests/donnees/fabrique_lots.py`, preuves dans son `EV`, 7t-002 question 4 volontairement sans). Voix simulée : `window.__said` (Samantha et Karen voix de femme, Daniel voix d’homme ; `speech_script` accepte aussi un identifiant `voiceURI` et une voix en ligne, `CHOSEN_VOICES` du test `voice_choice`). L’examen de Part 3 tourne sur une horloge simulée (`page.clock`). |
| `tests/test_sync.py` | Deux appareils (iPhone et ordinateur) et le serveur de synchronisation local ; bouton Installer et critères d’installation de Chrome ; compare `outils/sync` au dépôt xingyinyi s’il est sur l’ordinateur (variable `XINGYINYI`). `reminder` : le rappel (abonnement fabriqué dans la page, `FAKE_PUSH`, dont l’adresse est le faux service de notifications du serveur local, `/__push`, `/__cron` ; envoi remis à `sw.js` par le protocole DevTools, dans le Chromium complet). |
| `outils/sync/` | Copie du serveur de synchronisation de 形音义 (`worker.mjs`, `serveur_local.mjs`, `cles_vapid.mjs`), pour les tests. Le serveur en ligne est celui de 形音义 : toute modification se fait d’abord dans le dépôt `xingyinyi`. |
| `LISEZMOI.md` | Guide de l’utilisateur, à tenir à jour quand une fonction visible change. |

## Commandes (PowerShell : une commande par ligne)

```powershell
py -m http.server 8000           # puis http://localhost:8000
py tests\test_appli.py           # tout le parcours, téléphone et ordinateur, clair et sombre, hors ligne (≈ 1 min)
py tests\test_sync.py            # deux appareils synchronisés par le serveur local (Node 22.13 ou plus)
py outils\banque.py verifier     # contrôle de banque/
py outils\banque.py stats        # répartition des réponses, compétences, niveaux, types
py outils\version_appli.py       # après une modification de index.html, sw.js, des icônes ou des polices
```

## Repères dans index.html

- **Avant le premier rendu** (`<script>` du `<head>`) : `applyLook(settings)` pose `data-theme` (`light`/`dark`,
  absent : Automatique), `data-text` (`m`, `l`, `xl` → `--tz`) et la couleur des `<meta name="theme-color">`.
- **Constantes** : `KEY = "cap945.v1"` (état ; **ne jamais renommer**), `DELAYS = [1,3,7,14,30,60]` (seaux 1 à 6),
  `TOP`, `GAP = 4` (un mot raté revient après au moins 4 autres cartes), `ERR_DELAYS = [1,7,30]` (carnet d’erreurs),
  `P5_SECONDS = 20`, `P6_SECONDS = 40`, `P7_SECONDS = 60` (rythme visé par question, et chronomètre de l’examen : `pace` de
  `KINDS`),
  `P2_WINDOW = 5000`, `P34_WINDOW = 8000` (par question, +4 s avec un graphique), `PREREAD = 3000` (lecture des
  questions avant l’audio, par question), `MIN_N = 5` (premières réponses pour donner un taux), `C1_MARK = 95` (% de bonnes réponses, le premier qui donne 945 avec `SCALE_L` et `SCALE_R` : un test le vérifie ; trait et vert des barres, `weakTags`, gains du score estimé), `P5_TAGS`, `P2_TYPES`, `P34_TYPES`, `P6_TYPES`, `P7_TYPES`,
  **`KINDS`** (les six parties `p2` … `p7` et les exercices `fm` familles de mots, `rf` reformulations, `co` collocations : onglet, nom,
  types de questions, `filtre` (titre du filtre), `sets` pour les parties par lots, `listen`, `unit`, `pace`, `extra`
  pour un exercice hors du test), `TAB_KINDS` (les parties de chaque onglet), `TAB_EXTRAS` (les exercices : Lecture
  `fm`, `rf`, `co` ; Écoute `dic`), `FM_TAGS`, `RF_TAGS`, `CO_TAGS`, `SET_FILTERS` (Part 7 : un document ou plusieurs), `ACCENTS`, `ODD_VOICES`
  (voix fantaisie d’Apple écartées), `FEMALE_VOICES`/`MALE_VOICES` (sexe d’une voix d’après son nom), `SIZES`,
  `DEFAULTS` (`pNMode`, `pNSize`, `pNTag` par partie, de même `fm…`, `rf…`, `co…`, `dicSize`, `dicTag`, `readPart`, `listenPart`, `proofFind`), `BUILD`.
- **État** : `{v:1, settings, words, q, lists, log, seq, runs, mock, mocks, plan, mine}`. `words[id]` = carte de vocabulaire (absente = jamais
  vue) `{b seau, d jour dû (b ≥ 1), k valeur de seq au ×, r, l oublis, t, s}`. `q[id]` = question
  `{r réponses, ok, l, f 1 si réussie au premier essai, s jour de cette première réponse (`firstDay`), e étape du carnet (0 dehors), d jour de retour, t, ms, a choix}`.
  `lists[id] = {on}` (thème activé ou non par l’utilisateur ; sinon `actif` de banque.json). `log[jour] = {n nouveaux
  mots, r révisions, <partie> questions, <partie>ok, <partie>ms (lecture), <partie>lots (lots corrigés : Parts 3, 4, 6,
  7), p7w (mots des documents de ces lots de Part 7 : `readSpeed`), dic, plan (plan du jour fini)}`. `plan` : plan du jour, propre à l’appareil (hors de `SHARED`, gardé par
  `applyDoc`), `{day, items [{k "mots" ou partie, tag, n, why}], done}` (`cleanPlan` : `done[i]` va avec `items[i]`, retirés ensemble). `mine[id]` : un mot de l’utilisateur `{en, fr, ex ({mot} marqué), exfr, note, at (dernier changement, ms)}`, ou `{at, del: 1}` une fois supprimé
  (gardé un an, pour que la fusion ne le fasse pas revenir) ; nettoyé par `cleanMine` (longueurs `MINE_MAX`). `seq` : compteur de notes de vocabulaire. `runs.p5` / `runs.p2` :
  série en cours `{mode, tag, ids, i, ans [{id, c (-1 sans réponse), ok, ms}], start, left (Part 5 examen, ms), el}`,
  enregistrée à chaque réponse. `el` (parties de lecture) : ms déjà passées sur la question ou le lot à l’écran avant une
  pause ; `pauseClock(kind)` l’écrit si le chronomètre de l’item tourne (`live[kind].tick`, remis à 0 par
  `choose` et `stopTimers`), avec `left` en examen ; appelée par `suspend` (`store(true)` : écriture qui ne lance ni
  synchronisation ni rappel) et par `showLive`, qui ouvre l’item suivant ou le même de nouveau (`showQuestion`,
  `showSet`) en repartant de `shownAt = now - el` ; `next` l’efface. `normalizeState` nettoie tout (sauvegardes importées comprises).
- **Identifiants** : mot = `<id du fichier>:<anglais>` (`#2` pour un doublon dans le même fichier) ; mot de l’utilisateur =
  `m-…` (l’heure et cinq caractères au hasard) ; question = colonne `id` (`5a-001`, `2c-042`). `mine` est l’id réservé de la
  liste « Mes mots » : aucun fichier de la banque ne peut le prendre. **Ne jamais les changer** : la progression y est attachée. Pour un format qui
  doit évoluer, ajoute une migration dans `normalizeState`.
- **Banque** : `loadBank` → `buildBank` (`parseTSV` par noms de colonnes) → `VLISTS`, `WORDS`, `WBYID`, `P5`, `P2`,
  `QBYID`, `missingFiles` ; une série enregistrée perd les questions disparues. `listOn`, `buildOrder` → `ORDER`
  (mots des thèmes actifs ; `newOrder` `mix` : trié par `hash`, toujours le même ordre).
- **Vocabulaire** : `lineOf()` = mots ratés reposés (`seq - k > GAP`), mots dus, nouveaux (ordre `ORDER`), ratés
  encore au repos. `applyGrade(id, ok)` : √ seau + 1 et `d = aujourd’hui + DELAYS[b-1]`, × seau 0 et `k = seq`.
  `vstudy {cur, turned}`, `vShow`, `vNext`, `renderVocab(fresh)` (lit le mot si `autoAudio`), `vTurn`, `vGrade`,
  `browseSheet`. Exemple : `{mot}` → `<mark>` (`exHTML`) ; texte français : `*anglais*` → `<i lang="en">` (`frHTML`,
  avec `frTypo`).
- **Mes mots** (section « own words ») : `buildOrder` refait la liste `mine` en tête de `VLISTS` et ses mots (`mine: true`) en tête de
  `WORDS` et du premier passage ; le reste (planning, « Tous les mots », interrupteur de Réglages) les traite comme les autres.
  *Mot touché* : `onWordTap` sur `#main`, à la **capture** (sinon le toucher qui répond à une question ouvrirait la fiche), si
  `inCorrection(el)` : `.feedback`, `.v-ex`, `.eb` (bilans), `.dic-diff`, et le texte d’une série corrigée en entraînement ; les
  propositions corrigées sont `aria-disabled` (`lockOpt`), pas `disabled` (un bouton désactivé n’émet pas de clic) ; une réplique de
  transcription se relit, sauf avec la puce « Sens d’un mot » (`data-act="wordline"`, `live[kind].wordLine`, `lineHint`). `wordAt(el, x, y)`
  (le mot le plus proche, à 12 px au plus, par `Range.getClientRects`) rend sa phrase, sa place et l’exemple de la carte (la phrase, sinon la
  ligne entière, sinon celle de la question) avec sa traduction. `lex()` (paresseux, remis à `null` par `loadBank`, 100 ms) : `fr` phrase
  anglaise → traduction pour toute la banque (`sentenceKey`, phrase par phrase quand il y en a autant des deux côtés, `frUnits`), `gloss` sens donnés
  par les familles, les collocations et les notes, `seen` mots vus en minuscules. `wordHits(texte, place)` : les mots des listes à cet
  endroit, à toutes leurs formes (`formsOf`, `IRREGULAR` ; `spanIn` : expressions, *a* = *the* = *their*, *someone*, *one’s*), les plus longs d’abord ;
  `wordDraft`, `baseForm`, `markWord` (met les accolades). *Feuilles* : `wordSheet` (sens, exemple, « En faire une carte »), `mineSheet`
  (formulaire `#mf` ; `mineForm` : la carte en cours et ce qu’on montre après, `back`), `mineLive` (pendant la saisie), `mineSave` (mot ou traduction
  manquant, carte en double, même sens qu’un thème : refusés), suppression confirmée dans la feuille ; un seul écouteur, `onMine` (`data-mine`).
- **Séries** (Part 5 `p5`, Part 2 `p2`, familles de mots `fm`, reformulations `rf`, collocations `co` : même code ; tout ce qui n’est
  pas `p2` se lit, quatre propositions) : `qStats(pool)`, `pickSeries(kind, size, tag)` (erreurs dues
  d’abord, la moitié au plus tant qu’il reste du neuf, puis nouvelles, puis les plus anciennes, puis les erreurs pas
  encore dues : `drawOrder`, partagé avec la dictée), `startRun` (`startBlocked` : partie d’écoute en examen sans voix),
  `showQuestion` (une question déjà répondue revient corrigée, jamais posée deux fois), `choose`, `recordAnswer`
  (carnet : × → `e = 1`, `d` = demain ; √ dans le carnet → 7 puis 30 jours, puis sortie), `showFeedback`, `next`,
  `finish(kind, why)` (`end`, `stop`, `time`) → `doneHTML`, `suspend` (onglet quitté ou appli en arrière-plan :
  chronomètre arrêté, voix coupée, temps passé gardé dans `run.el` ; au retour `showQuestion`). `live[kind]` : ce qui est à l’écran (minuteries,
  voix de l’item, `done` = résultats de la dernière série). Panneaux `#p5-home`/`#p5-run`/`#p5-done` (`panel`) ; ceux
  de série de `p5`, `fm`, `rf` et `co` sont écrits par `soloRunHTML` au démarrage (`bind`). `tabOf(kind)`, `setPart(kind)`
  (partie montrée dans son onglet), `openPart(kind, on)`. Accueil : `chipsHTML` (filtres), `segHTML`, `dropAskHTML`
  (confirmation « Abandonner », aussi pour la dictée et l’examen blanc) ; `onKindClick` traite `data-set` et `data-tag`
  pour toutes les parties et la dictée.
  `questionHTML(q, done)` : phrase à trou (`sentenceHTML`), ou pour `rf` le contexte `.rf-ctx`, la phrase de départ
  `.rf-src` avec un bouton `[data-say-text]` (`sayText` : une voix de `voicePair`) et la question `.rf-ask`.
  `famHTML(q)` : la famille du mot (colonne `famille`) ou « À retenir » pour `co` (colonne `expressions`), les deux
  dans `q.fam`, dans la correction et le bilan ; `ruleHTML(q)` : la fiche de règle d’une question ratée. Sélecteur : `partSelHTML`
  (parties en `seg`, exercices en puces `.exsel`).
- **Fiches de règles** (`banque/fiches.json`, type `fiches` ; liste des questions dans chaque fiche, les TSV n’en savent rien) :
  `addFiche` remplit `FICHES` et `FICHE` (id d’une question, ou `fm:` + nature du mot, → sa fiche ; une question de Part 5 ajoutée
  doit y entrer, sinon `verifier` la signale). `ficheBtnHTML` (`[data-fiche]`), `ruleHTML(q)` (sous l’explication d’une question
  ratée : Part 5, Part 6, familles de mots ; correction et bilan), `ficheSheet(F)` (règle, tableau, exemples, piège, réflexe,
  « S’entraîner » `[data-fiche-run]` absent pendant une série de Part 5), `fichesSheet(from)` (liste par compétence, bouton
  `[data-fiches]` de l’accueil de la Part 5 ; `from` : la fiche d’où l’on vient), `weakRulesHTML` (Progrès : dans la compétence la plus
  faible de la Part 5, les trois fiches aux premières réponses les plus ratées) ; un seul écouteur, `onFiche`, sur `#main` et
  `#sheet`. `startRun("p5", {only})` : une série tirée des questions données, toujours en entraînement.
  `openSheet(titre, html, focus)` : une feuille ouverte depuis une autre la remplace, le focus revient au premier bouton.
- **Lots** (Parts 3, 4, 6, 7) : `addSet` (chaque question prend l’id du lot et son rang, `3a-001-2`, et entre dans
  `QBYID`, `QS[kind]`), `SETS[kind]`, `SBYID`, `pool(kind)` (questions d’une partie). Série : `ids` = ids de lots,
  `ans` = un tableau de réponses par lot, `sel` = choix en cours (enregistrés, repris après un rechargement).
  `pickSeries` traite un lot comme un tout (dû si une de ses questions est due). `showSet` (dessine le lot :
  `docsHTML` avec `docTextHTML`/`docLine` (textos, en-têtes de courriel, marques `[1]`), trous de Part 6 `blankHTML`,
  `tableHTML`, `setQuestionsHTML`), `markSel`, `pickSel`, `setPlay` (Parts 3-4 : `castVoices(speakers)` une voix par
  personne, de son sexe, sinon une autre hauteur ; examen : `PREREAD`, une écoute, fenêtre `P34_WINDOW`, validation
  d’office), `checkSet(kind, last)` (enregistre chaque question ; `last` : temps de l’examen écoulé),
  `showSetFeedback` (transcription `transcriptLinesHTML`, traductions), `onSetClick`, `onSetKey`. Un seul moteur pour
  les deux sortes de parties : `show(kind)`, `tick(kind)` (chronomètre), `next`, `finish`, `suspend`, `doneHTML`
  (réponses aplaties, `setErrTitle` ; Part 7 : `speedHTML(run.ans)`). Vitesse de lecture (Part 7) : `setWords(set)`
  (mots des titres, textes sans les marques [1], tableaux), `perMin`, `speedRows(ans)` (un lot
  par tableau de réponses : `{n rang, set, ms somme des ms de ses questions, target pace × questions, words}`),
  `speedLine`, `speedHTML` (lots les plus lents d’abord), `timeBarHTML(label, ms, target, value)` (une ligne `browHTML`, comme `barHTML` et `sectionBars` ; trait à 2/3,
  barre jusqu’à 1,5 × l’objectif, `.bt i.good` ou `.bt i.over` en `--warn`) ; `checkSet` ajoute `log.p7w`. Panneaux `#pN-home/run/done` ; `panel` ne montre que ceux de la partie
  choisie (`partOf(onglet)`, sélecteur `partSelHTML`, `data-part`).
- **Preuve** (Parts 3, 4, 7) : chaque question de la banque porte `ev`, extraits exacts qui donnent la réponse
  (`addSet` garde les chaînes non vides). Les textes sont découpés en unités `.u[data-u]` : `unitsOf` (phrases ; Mr.,
  A.M., 4.50 ne coupent pas), `unitsHTML(text, key)`, `docUnitsHTML` (Part 7 : une ligne d’en-tête de courriel entière,
  dans un message de discussion seul le message, `CHAT_LINE`, `HEAD_LINE`) ; clés `l{réplique}.{n}` (Parts 3-4), `g{r}`
  (ligne du graphique, `tableHTML(t, key)` met la clé sur le `tr`), Part 7 `{doc}t` (titre), `{doc}.{n}`, `{doc}r{r}`.
  `evEls(root, q)` : les unités qui contiennent un extrait ; `evRoot(set)` (copie détachée, `WeakMap` par lot) et
  `evQuotes(q)` pour citer, `evHTML(q, qi)` (`.evq`, bouton `data-ev` « Voir dans la transcription / le texte » →
  `showEv`, `.flash`). Correction (`showSetFeedback`) : transcription en boutons `.line[data-li]` (`playLine` : la
  réplique seule, voix de `setLines`, `L.slowLine` → `DIC_SLOW`, puce `data-act="slowline"`), unités `.ev` numérotées
  `.evn`, et `evHTML` sous chaque explication ; `doneHTML` cite la preuve des ratés. « Trouver la preuve »
  (`settings.proofFind`, Part 7 en entraînement hors examen blanc, interrupteur `.switch[data-flag]` de l’accueil) :
  `run.pv` (une clé d’unité par question, `""` sans choix ; créé par `showSet`, effacé par `next`), `finding(kind)`,
  boutons `.pvl[data-pq]` (`live.pq` : question active, aussi posée par `pickSel`), `pickPv` (touche une unité :
  choisie ou retirée, puis question suivante sans preuve), `unitAt`, `markPv` (`.finding`, `.mine`, `.pvn`, textes
  des `.pvl`) ; `checkSet` met `pv` (1 ou 0) dans la réponse des questions qui ont `ev`, la correction dit
  « Preuve trouvée » ou cite la preuve choisie (`.pvres`), le bilan « Preuves trouvées : x sur y ».
- **Dictée** (`dic`, pas dans `KINDS` : `listenPart` peut valoir `"dic"`, `partSelHTML` ajoute le bouton dans Écoute,
  `panel`, `renderKind`, `suspend`, `renderCounts`, `onKindClick`, `onKey` l’aiguillent) : `dicPool()` (paresseux,
  remis à `null` par `buildBank`) tire de chaque réplique des Parts 3 et 4 ses phrases (`sentencesOf` : Mr., A.M. ne
  coupent pas) qui passent `dicFit` (5 à 18 mots, ni chiffre, ni symbole, ni majuscule après le premier mot hors
  `DIC_CAPS` : I, jours, mois…) ; id `d:<lot>:<réplique>:<phrase>` (**ne pas changer** : la progression y est, dans
  `state.q` comme une question, `a` = pourcentage) ; `DICBYID`. Correction : `dicTokens` (minuscules, ’ → ', tirets
  coupés, `DIC_SAME` : okay, email), `dicAlign` (alignement de coût minimal, `wordCost` : même mot 0, faute
  d’orthographe 1 (apostrophe oubliée, une lettre dans un mot long), mot proche 2 (meeting pour meetings, then pour
  than), autre mot 3 ; oubli, ajout 3), `dicCheck` (`ok` sans mot mal compris, oublié
  ni ajouté ; `pct` = mots entendus / (mots + ajouts)), `dicDiffHTML` (classes `.dw.near/.bad/.miss`, saisi barré en
  `<del>`, texte pour lecteur d’écran en `.sr` ; rend `{html, res}`). `dicPick(n, tag)` : `drawOrder` comme `pickSeries`, les
  phrases nouvelles dans l’ordre de `dicPool` (mêlé une fois par `hash(id)`), sans mélange final. `dicVoice(d)`. `state.runs.dic = {ids, i, ans
  [{id, typed, pct, ok, plays}], start, tag}` (sur l’appareil, `cleanDicRun`), `live.dic = {on, id, shownAt, plays,
  draft, cast, playing}` ou `{done}`. `renderDic`, `dicStart`, `dicShow`, `dicPlay(slow)` (`DIC_SLOW` : la partie `rate` de
  `speech.seq` ; `dicIdle` à la fin de la lecture, ou par `suspend` qui coupe la voix, `speech.stop` ne rappelant pas la fin), `dicSubmit` (`recordAnswer` : carnet d’erreurs, `log.dic`/`dicok`), `dicNext`, `dicFinish`,
  `dicDoneHTML`, `onDicClick`, `dicKey`. Réglages `dicSize` (`DIC_SIZES`), `dicTag`.
- **Tirage selon les points faibles** (`settings.adaptive`, vrai par défaut) : dans `pickSeries`, sans filtre de
  compétence, les questions ou lots nouveaux sont mélangés par `weightedShuffle` avec le poids `tagWeights(kind)` de
  leur type (0,4 + 2,5 × taux d’échec au premier essai, ramené vers 80 % de réussite quand il y a peu de réponses ;
  moyenne des types pour un lot) ; les erreurs dues passent toujours d’abord. `weakTags(kind)` : les types sous `C1_MARK`
  avec `MIN_N` premières réponses, du plus faible au moins faible (`[tag, %]`) ; les deux premiers à l’accueil de la
  partie, le premier pour le plan du jour.
- **Examens réservés** (`examen` : n dans banque.json) : leurs questions portent `q.exam`, sont dans `QBYID`/`SBYID` (réponses,
  corrections, `state.q`) mais ni dans `P2`/`P5`/`SETS`/`QS`, donc ni dans `pool(kind)` (séries, erreurs à revoir, comptes, plan du
  jour, examen de la banque), ni dans la dictée, ni dans les fiches affichées (`FICHE` les connaît, pour la correction).
  `EXAMS` (n → `{p2: [ids], p3: [ids de lots]…}`), `examReady(n)` (les six parties au complet : un fichier pas encore
  arrivé cache l’examen), `examList()`, `examQs(kind)`, `unitQs(kind, id)`, `examEntry(n)` (dernier passage dans `state.mocks`),
  `mockFrom()` (choix de `#view-examen` : `settings.mockFrom`, sinon le premier examen pas encore fait, sinon la banque),
  `mockStages(format, exam)`, `examReview(n)` (« Revoir les corrections » : refait l’écran des résultats d’après `state.q`,
  donc sur tous les appareils). `state.mocks[i].exam` = n, `again` = déjà passé avant ; `mockName(m)`. Le score estimé du
  jour compte leurs réponses (`estimator`). **Ne jamais reprendre leurs questions dans une série, ni changer un examen publié.**
- **Examens blancs** (onglet `#view-examen`, `renderExam`) : `MOCK_FORMATS` (`full`, `half`, `listen`, `read` :
  nombre de questions ou de lots par partie, `p7s` questions de documents simples, `p7m` lots doubles et triples,
  `reading` minutes de lecture). `state.mock` `{format, stages [{kind, ids}], stage, res, leftR, partMs {pN: ms de lecture passées}, saved}` : chaque
  étape est une série `exam` de sa partie marquée `mock` (`startStage`, qui met de côté dans `saved` une série en
  cours de la même partie) ; `finish` la passe à `mockNext` (temps de lecture restant transmis d’une partie à
  l’autre ; plus de temps : les parties suivantes comptent sans réponse) ; `mockFinish` → `state.mocks` (50 au plus,
  `{at, format, parts {pN: [questions, justes]}, L, R {n, ok, score}, total, readMs, partMs}` ; `partMs` absent avant
  le temps par partie : le total seul), `mockDone` pour l’écran de résultats (`mockResultsHTML`, `readTimeHTML` : temps
  de chaque partie de lecture face à `parts[k][0] × pace`, vitesse en Part 7 d’après `M.res` ; corrections par
  `doneHTML(…, embedded)`). `mockPick` : jamais vues d’abord, puis les plus
  anciennes. `stopRun` : « Pause » pendant un examen (`suspend`, retour à l’onglet Examen), `mockResume`, `mockDrop`.
  Score : `scaled(SCALE_L|SCALE_R, taux)` (interpolation, arrondi à 5, de 5 à 495 ; estimation, ETS ne publie pas ses
  tables), `cefr(CEFR_L|CEFR_R, score)` (seuils ETS : C1 = 490 en écoute, 455 en lecture).
- **Voix** : `speech` (`load(last)` : voix anglaises par accent (`ACCENTS`, dont `autres` en dernier : irlandais,
  indien…, absent de `DEFAULTS.accents` ; `regionOf`, `accentName`) ; toutes gardées et montrées dans « Voix une par
  une » sous leur nom exact, mais `x.odd` (`voiceOdd` : `ODD_VOICES`, noms anglais et français, identifiant Eloquence
  ou `com.apple.speech.synthesis.voice.*` hors `OLD_APPLE_VOICES`) et `x.twin` (version moins bonne d’une voix présente) sont
  coupées d’office et jamais prises par `pool()` en secours ; `voicesReport`/`copyVoices` (« Copier la liste des
  voix » : nom, langue, identifiant, locale ou en ligne, ce qu’en fait l’appli ; feuille à copier à la main si le
  presse-papiers refuse) ; `speech.load()` aussi à l’ouverture de Réglages et au retour sur l’appli. Constaté sur
  l’iPhone de Guillaume (iOS 18.7, novembre 2026) : Safari ne donne que 68 voix, dont 6 voix anglaises réelles, toutes
  `com.apple.voice.super-compact.*` (Samantha en-US, Daniel en-GB, Karen en-AU, Moira, Rishi, Tessa), plus les voix
  fantaisie aux noms traduits (« Mauvaises nouvelles », « Cloches »…) ; aucune voix téléchargée, ni Siri, ni
  Eloquence. Seul l’ordinateur (Edge) a des voix naturelles ; avec
  leur sexe `voiceSex`, leur nom court `voiceBase` et leur qualité `voiceTier` (1 standard, 2 améliorée ou Google,
  3 premium ou « Natural » d’Edge, `TIERS`) ; une seule version d’une même voix, la meilleure (sur iPhone, la version
  compacte et l’améliorée portent le même nom), locale à qualité égale ; `x.def` : allumée d’office, sauf une voix
  standard quand l’appareil a trois voix meilleures dans les accents du TOEIC (pas `autres`), dont une de femme et
  une d’homme, `speech.rich` ; `x.key` =
  `voiceURI`, clé de `settings.voiceChoice` (les seuls choix qui diffèrent de `def`), `voiceOn(x)` ; `usable()` sans
  les voix en ligne hors ligne ou après un échec (`netDown`, `netOk()` : dix minutes) ; une voix en ligne qui échoue
  (`onerror` ou minuterie de secours) fait redire la phrase par une voix locale du même sexe (`localFor`) ; `pool()` :
  voix allumées des accents choisis, puis des accents du TOEIC avant `autres` (coupé tant qu’il n’est pas choisi),
  jamais une voix robotique ; les lignes d’accent de Réglages ne comptent pas les voix robotiques ;
  Réglages › Voix : `#voice-box` (`voiceBoxHTML`, redessiné seul par `renderVoiceBox` quand les voix ou un choix
  changent), « Voix une par une » `details.vlist`, `data-hear` et `.switch[data-voice]` portant `x.key` (`voiceByKey`),
  `voicesOpen` ; `voicesChanged` → `renderVoiceBox` ou `refreshView` ;
  `seq(parts, done, btn)` enchaîne des phrases avec pauses, jeton contre les rappels périmés,
  minuterie de secours car Safari ne signale pas toujours la fin ; `stop`). `wordVoice(id)` (une voix fixe par mot),
  `voicePair()` (deux voix différentes pour la Part 2, sinon hauteur plus basse), `p2Parts`, `p2Play` (sans voix :
  texte dans `#p2-read`), `replayItem`.
- **Score estimé au jour le jour** (Progrès › Examen, section « the estimated score, day by day ») : rien de plus dans
  l’état, tout est recalculé depuis `f` et `s` de chaque question (`firstDay(s)` : le jour de la première réponse ; pour une
  réponse d’une version d’avant, sans `s`, au plus tard possible d’après `t` et `ERR_DELAYS`). `estimator()` →
  `part(kind, jour)` `{n, need, rate}` : les `EST_LAST` (60) dernières premières réponses de la partie jusqu’à ce jour, prises
  compétence par compétence dans les proportions de la banque (les séries visent les points faibles : sans cela, la
  partie serait tirée vers le bas), une compétence peu faite ramenée vers l’ensemble ; `at(jour)` `{L, R, margin,
  total}` : moyenne des parties selon `EST_PARTS` (questions du vrai test), puis `scaled` comme un examen blanc ; `null`
  tant qu’une partie a moins de `EST_MIN` (10) premières réponses ; `margin` : hasard des réponses comptées et des 100
  questions du jour J (deux fois sur trois dedans) ; `gains` : points gagnés si une partie passait à `C1_MARK`.
  `estimateHTML` (boutons `data-est` des parties qui manquent), `curveHTML` (`#est-curve`, `role="slider"`, `EST_DAYS` = 90
  jours au plus, objectif en pointillé), `estShow(i)`, `estPoint` (doigt, souris), `estKey` (flèches, Début, Fin).
  `sectionBars` : barres écoute et lecture, communes avec `mockResultsHTML`. Les exercices (`extra`) et la dictée ne comptent pas.
- **Plan du jour** (section « the plan of the day », en tête de Progrès) : `makePlan(today)` (mots : `vocabCounts`, nouveaux
  selon la date d’examen, 5 à 30 ; `p5` sur `weakTags("p5")[0]` ; `p7` ;
  `weakKind` parmi p2/p3/p4 puis fm/rf/co/p6 : une partie sans taux d’abord, à tour de rôle selon le jour, sinon la plus
  faible ; tailles : la plus petite de `SIZES`), `planToday` (refait quand le jour change ; `planTick(true)` : plan fini sans réponse ici, par la synchronisation, noté sans message), `planState` (fait d’après `log` du jour),
  `planNext`, `planName`, `planTick(quiet)` (après `recordAnswer` et `applyGrade` : toast des mots faits dans Mots, plan fini :
  `log.plan` s’il manque, toast ; aucun pendant un examen blanc ; vrai quand il vient de noter `log.plan`), `planGo(i)` (`openPart`, puis `startRun(kind, {tag, size, plan: true})` sauf `startBlocked`, ou reprend
  la série en cours ; examen blanc en cours : onglet Examen), `planHTML` (`PLAN_SECONDS` pour la durée annoncée), `doneBtns(run)` et `#v-empty` (« Suite du
  plan » : `planBtnHTML`, `data-plan`, un seul écouteur sur `#main`), `dayCount(L)`, `regularityHTML` (`.cal`, quatre semaines
  du lundi, `.l1`-`.l3`, `.pl`, `.today` ; `.legend` ; jours actifs et plans finis comptés sur les jours de la grille).
- **Vues** : `showView`, `renderView`, `renderCounts`, `renderHome(kind)`, `renderProgress`, `renderSettings`,
  `setSetting` ; sauvegarde `exportBackup` (partage de fichier, sinon téléchargement), `importBackup` (confirmation
  dans une feuille) ; `openSheet`/`closeSheet`, `toast`, `updateApp`. Clavier : `onKey`. Écran d’ordinateur
  (≥ 900 × 500) : menu à gauche, bloc CSS « computer screen » à la fin du `<style>`. Installation (Chrome, Edge) :
  `beforeinstallprompt` → `installEvt`, bouton `#app-install` dans Réglages › Appli ; manifeste avec `id`, sans
  `orientation`.
- **Synchronisation** (section « sync between devices ») : serveur `SYNC_URL` (celui de 形音义 :
  https://xingyinyi-sync.guillaume-plehar.workers.dev, `MAX_CODES` codes au plus, toutes applis comprises ; un 403 le
  dit), clé = SHA-256 de `"cap945:"` + `codeKey(code)` (lettres et chiffres). Stockage : `cap945.sync` (`{code, key,
  at, err, n}`, jamais dans les sauvegardes), `cap945.sync-base` (`{key, v, doc, h}` : dernier document échangé, base de la
  fusion, `h` = `hash(canon(doc))` ; `syncBase`, `setBase`, `resetSync`), `cap945.device` (identifiant de l’appareil, `DEVICE`), `cap945.sync-pending`
  (`{key, n, doc}` : l’envoi en cours, effacé dès qu’une réponse arrive ; resté là, sa réponse s’est perdue). Chaque
  envoi porte une marque `marks[DEVICE] = n` (croissante, `sync.n`) que les fusions des autres appareils gardent
  (maximum par appareil) ; au prochain échange, un envoi en attente est d’abord demandé au serveur (`GET`) : si le
  document du serveur porte sa marque, l’envoi y est (tel quel ou fusionné ailleurs) et sert de base à la fusion,
  rien n’est compté deux fois. `h` et la comparaison avec l’état ignorent `marks` (`contentText`). `docOf(state)` : `SHARED` (`words`, `q`, `lists`, `log`, `seq`,
  `mocks`, `mine`), réglages `sharedSetting` (tous sauf `DEVICE_SETTINGS` (thème, taille, vitesse, `voiceChoice`, onglets) ; un changement qui reste sur
  l’appareil passe par `store()`, les autres par `save()`) ; `runs` et `mock` restent
  sur l’appareil ; `SYNC_FMT` (un document plus récent est refusé, `checkDoc`). `canon` : JSON aux clés triées (sinon
  deux appareils se renverraient le même contenu sans fin) ; `eq` : égalité des entrées plates d’une table (carte,
  question, jour, liste). `mergeDocs(base, ici, serveur)` : changé d’un seul côté →
  ce côté ; des deux → la carte ou la question à la révision la plus récente (`at`, heure en ms écrite par `applyGrade` et `recordAnswer` ;
  pour une entrée d’avant, `t` puis `r`), `r`, `l`, `ok`
  additionnés depuis la base, `f` de la base, historique additionné par jour, `seq` additionné, examens blancs réunis
  (par `at`), mots de l’utilisateur réunis, chacun à son dernier `at` (suppression comprise ; un document d’une version d’avant, sans
  `mine`, n’en retire aucun), réglages d’ici ; sans base (premier code sur un appareil, ou code rejoint de nouveau) : maximum, union, réglages du serveur ; la somme
  compterait deux fois l’historique déjà sur le serveur.
  `syncNow` (`GET ?have=v` sans changement ici, sinon `PUT {v}` ; un 409 apporte le document du serveur : fusion,
  `applyDoc`, nouvel envoi ; les changements faits pendant l’échange restent ; six tours sans accord, ou une base qui ne s’écrit pas, `FULL`,
  sont un échec affiché ; `writeJSON` rend `false` quand la mémoire est pleine ; un échange demandé pendant un autre,
  ou un code changé entre-temps (double appui sur « Synchroniser »), en relance un 500 ms après ; erreurs affichées
  par `frTypo`), `applyDoc` (via `normalizeState`, puis
  `refreshView` : l’écran suit sans toucher à une carte retournée, à une série en cours ni à ses résultats ; aussi
  après l’écriture d’une autre fenêtre, événement `storage`), `syncSoon(ms)` (jamais plus tard qu’une
  synchronisation prévue) : `save()` 2 min, démarrage, retour au premier plan, réseau retrouvé, toutes les 5 min ;
  mise en arrière-plan et `pagehide` : tout de suite si `syncPending()` (`changes`, compté par `store()`, a bougé
  depuis `syncedChanges`, la dernière fois que l’appareil était à jour). Réglages : `#sync-box` (`syncBoxHTML`,
  `data-sync` = `join`, `create`, `cancel`, `now`, `stop` ; un code inconnu du serveur demande « Créer ce code »,
  `syncAsk`), `keepTyped` garde un code en cours de frappe quand Réglages se redessine.
- **Rappel chaque jour** (section « the daily reminder », Réglages › `#remind-box`, `data-remind` = `on`, `test`, `#remind-at`) :
  Web Push envoyé par le serveur de 形音义 tel qu’il est (`GET`/`PUT /p/<clé>/rappel`, `POST /p/<clé>/rappel/essai`, cron tous
  les quarts d’heure ; voir l’en-tête de `worker.mjs`). Le serveur ne connaît que 形音义 : son texte n’est pas montré.
  L’appli laisse le sien dans le cache `rappel-cap945` (`note.json`, hors de `cap945-…` que `sw.js` vide) : `remindNote()`
  = `{day, texts: [{title, body}] (14 jours), log du jour connu ici, url, key}`, récrit par `remindSave` 2 s après tout
  `store()` (`remindSoon`) et à la mise en arrière-plan. `sw.js` (`reminder`) prend le texte du jour, demande au serveur le
  document partagé (6 s au plus) et dit si un autre appareil a travaillé (`log` du jour plus grand) ou fini le plan
  (`log.plan`) ; sans note, un texte général ; il montre toujours une notification (sinon iOS coupe l’abonnement). Touchée :
  message `{plan: true}` à la fenêtre ouverte (celles de la portée de Cap 945 : 形音义 a la même origine), ou `./#plan` (`init`) → Progrès.
  État de l’appareil : `remind`, `cap945.rappel` (`{on, at minutes après minuit, ep adresse d’abonnement, key, tz, err}`,
  jamais dans les sauvegardes ni le document). `remindDo(job)` : un échange à la fois, son échec dans `err` ;
  `remindAsk` (autorisation, au toucher), `remindSub` (clé du serveur, abonnement, `PUT`), `remindOn`, `remindOff` (aussi par
  `syncStop`), `remindAt`, `remindTest`, `remindCheck` (démarrage, réseau retrouvé : abonnement perdu, code ou fuseau
  horaire changé). `renderRemind` ne redessine que si le contenu change (la liste des heures reste ouverte). `planLeft(P, st)` : ce
  qui reste du plan et sa durée, commun avec `planHTML` ; `streakOf(today)`, commun avec `regularityHTML`.

## Conventions

- Textes de l’interface en français, tutoiement, majuscule en début de phrase seulement. Typographie : espace fine
  insécable (`NB`) avant `: ; ! ?` (les données gardent une espace ordinaire : `frTypo` à l’affichage), apostrophe
  `’`, guillemets « », nombre et nom liés (`plural(n, un, plusieurs, html)` : html `true` met le nombre en gras, une chaîne le met dans un `<span>` de cette classe ; jamais de pluriel écrit
  à la main).
- Couleurs uniquement par jetons CSS définis dans chaque bloc de thème (`:root`, `prefers-color-scheme` sur
  `:root:not([data-theme])`, `:root[data-theme="dark"]`) ; texte courant d’au moins 4,5 : 1 sur `--page` et `--bg`.
- Tailles de police en `calc(Npx * var(--tz))` (sauf en-tête et menu) ; champs en 16 px au moins (sinon Safari zoome).
- iPhone : pas de `alert`/`confirm`/`prompt`, zones de sécurité `env(safe-area-inset-*)`, cibles tactiles de 34 px
  au moins, animations réduites respectées.
- JavaScript sans dépendance, dans `index.html`. Pas de `console.log` laissé.
- Contenu : original seulement (jamais de questions ETS ni de manuels), format et règles dans `outils/consignes.md`.

## Vérifier un changement

1. `py tests\test_appli.py` (ajoute un test pour toute nouvelle fonction) et `py outils\banque.py verifier` ; si la
   synchronisation ou l’état changent, `py tests\test_sync.py` (un nouveau champ de l’état : le mettre dans `docOf` et
   `mergeDocs`, ou le laisser sur l’appareil).
2. Regarde les captures dans `tests/sortie/captures` (téléphone 390 × 844 et ordinateur 1366 × 768, clair et sombre).
3. `py outils\version_appli.py`, mise à jour de `LISEZMOI.md` si l’usage change, puis commit et push.
