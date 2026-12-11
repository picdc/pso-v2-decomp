# 243 — Bilan du projet (phases 1 à 139)

_Phase 139 (`specs/138-cloture/`, US4). Écrit le 2026-12-11, à la clôture de l'enchaînement des phases.
Public : l'utilisateur, et un agent neuf qui reprendrait le dépôt sans autre contexte. Sources :
`docs/journal.md` (en entier), `README.md`, `CLAUDE.md`, `symbols/coverage-history.csv`, les bilans de
phase (docs/1xx et docs/2xx sans « lot »), `docs/45-codegen-patterns.md` (index), `docs/arch/README.md`,
`docs/19-open-points.md`, `docs/75-open-points.md`. Chaque chiffre cite le fichier ou la commande qui le
redonne._

## 0. En bref

- **But** : une décompilation documentée de PSO Ver.2 Dreamcast USA (`2OEF`), non-matching au départ.
  Chaque fonction est nommée, typée et rangée ; la recompilation à l'octet sert de preuve.
- **Durée** : du 2026-10-16 au 2026-12-11, 139 phases (la première sans spec, puis `specs/001-…` à `specs/138-cloture/`),
  596 commits au lancement de la phase 139. Pause du 2026-10-30 au 2026-11-27 (changement de machine).
- **Résultat** : 20 087 fonctions, 99,9 % nommées. Fonctions du jeu recompilées à l'octet : 13 886 sur
  13 928 (98,84 % des octets). Îlots SHC : 1 157 sur 1 188. `sdk_text` : 4 756 identiques à une
  bibliothèque du kit et 137 prouvées par une source C, sur 4 924.
- **Contrôles** : 0 échec de preuve, 0 contradiction preuves ↔ symboles, 0 décompilation en échec,
  point fixe de la reconstruction.
- **Ce qui reste** : 40 `near` du jeu, 31 `near` SHC, 31 `near` de `sdk_text`, 2 fonctions en assembleur,
  25 `FUN_`, 589 fonctions sans signature. Presque tout bute sur l'allocation de registres du compilateur.
- **Pour patcher le jeu** : `docs/arch/` (phase 138), index `docs/arch/00-index-modifier.md`.

## 1. État chiffré final

Mesure du 2026-12-11 (worktree de la phase 139, `symbols/` du commit `b132827d`), par
`python3 tools/coverage.py --no-append` (sans `--no-append`, l'outil ajoute une ligne à
`symbols/coverage-history.csv` : ne pas la versionner). Le tableau d'avancement de `README.md` donne les
mêmes valeurs.

### 1.1 Noms, types, données

| Indicateur | Valeur | Source |
|---|---:|---|
| Fonctions détectées (jeu + SDK + îlots) | **20 087** | `symbols/functions.csv` (20 087 lignes) |
| … nommées (tout sauf `FUN_`) | **20 062** (99,9 %, 99,9 % des octets) | `coverage.py` `named` |
| … dont nom sémantique | **20 023** (99,7 %) | `semantic` ; 39 noms structurels `Classe_vNN` |
| … `FUN_` restants | **25** | `functions.csv`, colonne `source` = `DEFAULT` |
| … avec signature | **19 498** (97,1 %) | `symbols/signatures.csv` ; 589 sans |
| Vtables nommées | **1 138 / 1 147** | `vtables_named` |
| Globales | **6 014** lignes (après la clôture) | `symbols/globals.csv` ; 98,3 % des accès `DAT_` couverts (docs/156) |
| Champs nommés | **6 679** (README) ; 6 676 lignes | `symbols/field-names.csv` ; réservoir épuisé (docs/121) |
| Tables de données typées | **77** | `symbols/data-tables.csv` |
| Tables de saut | **525** lignes | `symbols/jump-tables.csv` (docs/217, docs/218) |

### 1.2 Recompilation à l'octet

Indicateurs séparés : l'outil ne les additionne jamais.

| Zone | Prouvées | Total | Octets | Indicateur |
|---|---:|---:|---:|---|
| Jeu (mwshc, r3, r3ide) | **13 886** | 13 928 | **98,84 %** | `matched`, `matched_bytes_pct` |
| Unités de traduction complètes | **1 174** | — | — | `units_complete` ; `symbols/translation-units.csv` (1 301 lignes) |
| Îlots SHC (PPP/TCP, Dricas/SSL, libc Hitachi, SCIF, divers) | **1 157** | 1 188 | **92,50 %** | `shc_matched` |
| `sdk_text`, identiques à un membre de bibliothèque | **4 756** | 4 924 | **96,76 %** | `sdk_matched` |
| `sdk_text`, prouvées par une source C (SHC 5.1r13) | **137** | 4 924 | 1,67 % | `sdk_src` |
| `sdk_text`, identiques à appels et littéraux près (vérifiés par nom) | 12 | 4 924 | 0,24 % | `sdk_equiv` (jamais compté comme prouvé) |
| Assembleur écrit à la main | 2 | — | — | `handwritten_asm`, `symbols/handwritten-asm.csv` |

- Somme des fonctions identiques à l'octet : 13 886 + 1 157 + 4 756 + 137 = **19 936**.
- Jeu : 13 928 − 13 886 = 42 non prouvées = 40 `near` + 2 en assembleur.
- `sdk_text` : 4 924 − 4 756 − 137 = 31 non prouvées ; les 12 `sdk_equiv` en font partie.
- Fichiers de preuve : 1 427, 0 échec (`tools/run_proofs.sh`, journal du 2026-12-11).
  `symbols/proofs.csv` : 20 348 lignes.
- Patterns du compilateur : `docs/45-codegen-patterns.md`, 26 739 lignes, 2 007 sections `### P…`
  (1 155 en P8 pour mwshc, 608 en P9 pour SHC).
- Documentation : 519 fichiers `.md` dans `docs/` à la clôture (515 au tirage de ce document, dont 278 documents de lot), 20 dans
  `docs/arch/`.

## 2. Courbe d'avancement

`symbols/coverage-history.csv` ne garde une ligne par passe que jusqu'à la phase 37 (2026-10-22), puis
un seul instantané (2026-12-06, phase 123) : depuis la phase 37, la ligne ajoutée par chaque passe n'est
plus versionnée (règle de `docs/agents/common.txt`). Les lignes marquées « journal » viennent des bilans de
phase de `docs/journal.md` ; la dernière vient de `coverage.py --no-append`.

| Date | Phase | Étape | Fonctions | Nommées | Signatures | Jeu recompilé (fonctions ; octets) | Unités | Îlots SHC | `sdk_text` | Source |
|---|---:|---|---:|---:|---:|---|---:|---|---|---|
| 10-16 | 1 | import, vtables, SDK reconnu | 16 298 | 36,8 % | 0 | — | — | — | — | CSV `phase1-baseline` |
| 10-16 | 2 | hiérarchie, types réseau | 16 407 | 42,6 % | 592 | — | — | — | — | CSV |
| 10-16 | 4 | SDK R10.1 apparié, `TObject` = 0x20 | 19 276 | 55,6 % | 592 | — | — | — | — | CSV |
| 10-16 | 6 | recompilation à grande échelle | 19 276 | 61,9 % | 592 | 771 ; 1,87 % | — | — | — | CSV |
| 10-17 | 10 | slots, retour des preuves | 19 436 | 82,0 % | 7 397 | 3 037 ; 6,94 % | 254 | — | — | CSV |
| 10-19 | 16 | signatures par flot | 20 019 | 95,2 % | 14 200 | 4 633 ; 13,15 % | 493 | — | — | CSV |
| 10-19 | 21 | nommage presque fini | 20 010 | 99,3 % | 15 573 | 5 317 ; 18,69 % | 663 | — | — | CSV |
| 10-20 | 24 | signatures 91 % | 20 009 | 99,4 % | 18 263 | 6 515 ; 25,32 % | 791 | — | — | CSV |
| 10-22 | 37 | dernière ligne de phase du CSV | 20 009 | 99,8 % | 19 129 | 7 447 ; 33,49 % | 883 | — | — | CSV |
| 10-30 | 66 | un sous-agent par phase | — | — | — | 8 591 ; 45,11 % | 954 | — | — | journal |
| 11-28 | 69 | six sous-agents en worktrees | — | — | — | +711 ; 53,48 % | 995 | — | — | journal |
| 11-29 | 78 | grosses unités | — | — | — | 73,91 % | — | — | — | journal |
| 11-29 | 82 | SHC outillé | — | — | — | 81,20 % | — | 32 prouvées | — | journal |
| 12-03 | 93 | plus de fonction du jeu jamais tentée | — | — | — | 87,41 % | — | 33,70 % des octets | — | journal |
| 12-04 | 105 | anciennes impasses réécrites | — | — | — | 95,96 % | — | — | — | journal |
| 12-05 | 111 | dernières `near` du jeu (1ᵉʳ tour) | — | — | — | 98,27 % | — | 74,54 % (ph. 110) | — | journal |
| 12-06 | 123 | `sdk_text` par la bibliothèque | 20 045 | 99,8 % | 19 472 | 13 879 ; 98,68 % | 1 168 | 1 115/1 174 ; 84,85 % | 3 380/4 894 ; 78,37 % | CSV `snapshot` |
| 12-09 | 129 | NETSDK104 | — | — | — | 13 882 ; 98,77 % | — | 1 148/1 177 ; 92,66 % | 4 752/4 912 ; 96,77 % | journal |
| 12-11 | 137–139 | fin | 20 087 | 99,9 % | 19 498 | 13 886 ; 98,84 % | 1 174 | 1 157/1 188 ; 92,50 % | 4 756/4 924 ; 96,76 % (+137 `sdk_src`) | `coverage.py` |

Lecture :

- **Nommage** : 36,8 % → 99,3 % en 21 phases (quatre jours). Ensuite, plus que des reliquats.
- **Recompilation du jeu** : lente jusqu'à la phase 66 (45 % en deux semaines, un ou deux sous-agents par phase à partir de la phase 26),
  rapide avec des sous-agents parallèles en worktrees (phases 67 à 81 : 45 % → 80 % en trois jours),
  puis par paliers : impasses de registres (phases 88 à 101), réécriture depuis l'image (phases 104 à
  106 : 88,3 % → 97,2 %), puis quasi-arrêt (phases 121 à 137 : +22 fonctions en 17 phases, 13 864 → 13 886).
- **Îlots SHC** : outillés en phase 82 ; 10,7 % (phase 83) → 92,50 %.
- **`sdk_text`** : preuves générées depuis les bibliothèques du kit à partir de la phase 123 :
  0 → 4 756 en sept phases.

## 3. Méthode

### 3.1 Chaîne d'outils

| Maillon | Rôle | Où |
|---|---|---|
| Image de référence | dump RAM vierge `pso-ram.bin` (sha1 `3a017973…`) ; le code est identique à l'exécutable décodé du disque EP | `tools/make_baserom.py`, `docs/01-source-image.md`, `docs/15-disc-image.md` |
| Ghidra **12.1.2** headless + `dc-re-ghidra` | import, analyse, application des symboles, export C | `tools/rebuild.sh`, 20 scripts dans `tools/ghidra/` |
| Générateurs Python | vtables, classes, bornes, noms, signatures, champs, globales, tables, unités | `tools/*.py` (`find_vtables`, `class_hierarchy`, `function_bounds`, `name_functions`, `infer_signatures`, `class_layouts`, `data_tables`, `translation_units`, `gen_sources`…) |
| `mwshc` 2.4 (21 mars 2000) sous `wibo` | compilateur du jeu, défaut des preuves | `tools/mwshc.sh`, `docs/11-mwshc-verification.md` |
| `r3` (mwshc du 12 mai 2000) et `r3ide` (plug-in IDE du 2 juin 2000) | choisis par fichier (`// @compiler`) ; `r3ide` passe par `tools/cw_plugin_host` | `docs/50-toolchain-search.md`, `docs/64-units-7.md` |
| Hitachi SHC 5.1r13 sous `wibo` | îlots et `sdk_text` (`-cpu=sh4 -endian=little -fpu=single`, `-size` par objet) ; comparaison par listing `-show=object` | `tools/shc.sh`, `tests/mwshc/shc/`, `tests/mwshc/sdksrc/`, docs/45 P9 |
| Kits | Katana SDK R10.1 et R11b, NETSDK104 : appariement des noms et preuves `// @library` | `tools/match_sdk_libs.py`, `tools/sdk_library_proofs.py`, `tools/sysrof.py`, `tests/mwshc/sdk/`, `tests/mwshc/netsdk/` |
| Comparateur | une section par fonction, relocations masquées ou vérifiées par `@sym` | `tools/mw_compare.py` (`--diff`) |
| Recherche locale | variantes à règles, ~100 par seconde, sans coût d'usage | `tools/permute.py` |

Tout ce qui est propriétaire reste hors dépôt, dans `tools/external/` (liste et provenance : `CLAUDE.md`,
« Mise en place », et le journal du 2026-11-27).

### 3.2 Preuves identiques à l'octet

- Une preuve est un fichier source de `tests/mwshc/` : `// @addr ADDR symbole` devant chaque fonction
  prouvée, `// near ADDR …` devant une fonction presque juste (écart noté), `// @compiler`, `// @unit`,
  `// @sym` pour les cibles de relocation vérifiées.
- `tools/run_proofs.sh` recompile tout ; un fichier passe si chaque `@addr` est identique à
  `build/baserom.bin`. Les contre-épreuves (`// @expect-fail`) doivent échouer.
- Une fonction prouvée fixe son nom, sa signature (`tools/proof_signatures.py`), ses champs et son unité.
  Les générateurs passent à `certain` ce qu'une preuve confirme (depuis la phase 3).
- Artifices : `#pragma opt_*` interdits ; pragmas d'inlining admis ; quelques formes « qui n'orientent
  que les registres » admises si un commentaire les signale (§5.5).

### 3.3 Contrôle preuves ↔ symboles

`tools/check_proofs_symbols.py` (phase 20, `docs/89-proof-consistency.md`) compare chaque preuve aux symboles : nom, `this`,
unité, prototype. Il tourne en fin de `tools/rebuild.sh`. **0 contradiction ouverte depuis la phase 20.**
Autres contrôles de la reconstruction : `check_types.py` (compilation des en-têtes avec `gcc -m32`),
`check_globals.py` (sur les 23 dumps), `class_layouts.py --check`, `data_tables.py --check`,
`check_bodies.py` (corps Ghidra contre preuves, phase 114), `sdk_equiv.py --check` (phase 132).

### 3.4 Point fixe

- La reconstruction relit les noms de la passe précédente. Une phase se clôt quand le md5 de `symbols/`
  (hors `coverage-history.csv`) ne change plus : au plus trois passes, 0 échec, 0 contradiction
  (`tools/phase_passes.sh`).
- Règle tirée de la phase 7 (sept passes, quatre interactions entre chantiers) : toute sortie doit être
  indépendante des noms affichés par l'export ; on fusionne par adresse ou par vtable, jamais par nom.
  Depuis la phase 8, le point fixe tient en deux ou trois passes.
- Oscillation connue, sans effet sur `symbols/` : `TBoss1Dragon` et une fonction de Ninja
  (`_DAT_8c290188` contre `0.0`, phase 25).

### 3.5 Sous-agents par lots

- Phases 2 à 25 : quatre à six sous-agents par phase, chacun sur une copie Ghidra (build/ghidra-pN-k).
- Phases 26 à 42 : deux sous-agents (économie demandée par l'utilisateur) ; phases 43 à 66 : un seul
  (unités sur Opus, globales sur Sonnet).
- Phases 67 à 138 : trois à sept lots en parallèle, **un worktree git par lot**, fichiers disjoints,
  plage de patterns P8/P9 propre à chaque lot. L'agent principal intègre `proofs.csv`, fusionne docs/45 à
  trois voies, relit un tirage (graine 11), lance les passes. Recette : `CLAUDE.md`, « Boucle d'une phase ».
- Consigne commune versionnée : `docs/agents/common.txt`.

### 3.6 Ce qui a bien marché

| Levier | Effet mesuré | Source |
|---|---|---|
| Objets vivants des dumps pour apparier classe et vtable | 185 classes dès la session 1 ; 858/1 150 vtables nommées en phase 2 | journal 2026-10-16 |
| Appariement exact aux bibliothèques Katana R10.1 | 4 056 correspondances, zone SDK nommée de 36 % à 85 % (phase 4) | journal, docs/16 |
| Preuves `mwshc` dès la phase 2 | compilateur passé à `certain` (3 fonctions de `TItemObj`, 144 octets) ; `TObject` = 0x20 prouvé (phase 4) | docs/11, docs/17 |
| Plug-in IDE R3 (`r3ide`) | lève des impasses de registres ; 416/424 en phase 12 | docs/50, journal phase 67 |
| Sous-agents parallèles en worktrees | phase 68 : +498 fonctions, ~6 k jetons par fonction ; phase 69 : +711, ~5,0 k ; phase 78 : +548, 3,3 k | docs/171, docs/172, docs/181 |
| Relire la structure de l'image d'abord, réessayer les vieilles impasses | phase 104 : +56 ; phase 105 : +237 (95,96 %) ; phase 106 : +70 | docs/208 à docs/210 |
| SHC téléchargé (accord du 2026-11-29) | îlots de 0 à 1 157 ; `-size` par objet et « taille d'abord » | docs/185, docs/198, P9.540, P9.883 |
| Preuves générées par les bibliothèques (`sdk_library_proofs.py`) | `sdk_matched` 0 → 3 380 (phase 123) → 4 141 (R11b, phase 126) → 4 608 (ancrage, phase 127) → 4 756 | docs/227 à docs/233 |
| NETSDK104 (accord du 2026-12-07), lecteur SYSROF | +22 SHC identiques ; noms de 242 fonctions SHC et 86 globales | docs/233, docs/234 |
| Phases d'outillage du décompilateur | tables de saut (corps tronqués 62 → 3), mutabilité, bruit FPSCR retiré (97 093 lignes), délais de code mort | docs/217 à docs/222 |
| Lots de champs (phases 5 à 30) et de globales (phases 3 à 53, Sonnet depuis la phase 43) | 6 679 champs ; 5 899 globales à 98,3 % des accès `DAT_` | docs/121, docs/156 |

### 3.7 Ce qui a peu rendu

| Essai | Mesure | Source |
|---|---|---|
| Budget d'appels imposé aux unités | +6 fonctions avec budget (phase 46) contre +43 sans (phase 48) ; levé par l'utilisateur | journal phases 46, 48 |
| Sonnet sur les unités | +3 fonctions (phase 44) contre +56 à +86 pour Opus | journal phase 44 |
| Reprises de `near` à répétition | ~91 k jetons par fonction (phase 93), ~150 k (94), ~170 k (95), ~310 k (100) ; phase 111 : ~100 appels et ~80 k jetons par fonction | journal |
| Phases 121 à 137 sur le jeu | +7, +3, +5, 0, +1, +2, 0, 0, 0, 0, +1, +1, 0, +1, +1, 0, 0 | docs/225 à docs/241 |
| `permute.py` en reprise | 0 correspondance sur 21 quasi-correspondances (phase 69, US2) ; utile seulement depuis la forme saine | docs/172, docs/226 |
| Recettes de l'autre décompilation PSO | 9 usages sur 31 `near` levées (phase 102) ; formes nouvelles plus rentables | docs/205, docs/206 |
| Balayage des options SHC | épuisé en phase 96 : seul `-size` compte | docs/199 |
| Autres builds de `mwshc` | aucun build public de plus (phase 128, P8.2680) | docs/232 |
| LLM local pour `permute.py` | ~30 s par appel contre ~100 variantes par seconde aux règles : écarté | journal phase 68 |
| Lots de signatures | trois cibles manquées de suite (phases 38, 40, 41) : arrêtés | journal |
| Lots de globales après la phase 53 | moins d'un demi-point d'accès par lot, noms plus faibles | journal phase 53 |
| Séance Flycast (dumps hors ligne) | jamais tenue (utilisateur indisponible) ; les faits `dumps-patched` restent | journal phases 13 à 69 |
| Ghidra 12.2 | le décompilateur meurt sur 11 fonctions ; on reste en 12.1.2 | journal 2026-11-27 |

## 4. Ce qui reste, par catégorie

| Catégorie | Nombre | Cause connue | Où lire |
|---|---:|---|---|
| `near` du jeu | **40** | allocation de registres (registres conservés permutés, `this` chargé en dernier, P8.1805), ordonnancement, constructeurs à début commun ; écart : 13 de 8 octets au plus, 11 de 9 à 32, 12 de 33 à 100, 4 au-delà | `grep -rn '^// near' tests/mwshc/units` ; docs/238 « Restes » ; docs/45 §9 |
| Assembleur à la main | 2 | pas de source C (`ocbp`, `clrt ; bf`) | `symbols/handwritten-asm.csv`, docs/45 P1.9 |
| `near` des îlots SHC | **31** | variables gardées en pile (P9.346), registres r2/r3, pools ; 32 étiquettes pour 31 adresses ; écart : 9 de 8 octets au plus, 14 de 9 à 32, 5 de 33 à 100, 4 au-delà | `grep -rn '^// near' tests/mwshc/shc` ; docs/224, docs/238 |
| `near` de `sdk_text` | **31** (dont 12 `sdk_equiv`) | Sofdec : cadre de pile que SHC ne reproduit pas ; gdfs, `dl_*`, TCP : registres r2/r3 ; Shinobi : source ou build absent (P9.1800) | docs/241 « Restes et pistes » ; `tests/mwshc/sdksrc/` |
| `FUN_` | **25** | talons vides, statiques libc, `switch` sur flottant illisible, modem (registres DSP non documentés, 8 fonctions) ; pas de rôle sûr | docs/133 §5 (30 à l'époque) |
| Signatures manquantes | **589** | 442 dans `sdk_text`, 147 sous 8C26C140 ; règles d'analyse épuisées ; `proof_signatures.py` ne lit pas les `.c` SHC (signatures manuelles dans `tools/gen_types.py`) | docs/143, docs/241 |
| Vtables sans nom | **9** | 5 jamais construites, 4 tables de fonctions C (à sortir du dénominateur) | docs/133 §4 |
| Noms de position des globales | 128 | `<lecteur>_data_<adresse>` sans rôle établi | docs/148 |
| Champs anonymes | 546 (phase 30) | écrits sans lecteur (333) ou jamais accédés (102) | docs/121 |
| Artifices signalés | **60** lignes (48 dans des `@addr`) | voir §4.1 | §4.1 |
| Points ouverts de `docs/arch/` | 14 sections « inconnus », ~77 puces ; 5 corrections de `symbols/` | voir §4.2 | `docs/arch/README.md` |

### 4.1 Artifices signalés encore présents

Décompte du 2026-12-11 par `pso/scratch/p139/lot4/count_artifices.py` (grep des lignes de code signalées
dans `tests/mwshc/`, classées par l'étiquette `@addr` ou `near` qui gouverne la fonction ; liste détaillée
dans `pso/scratch/p139/lot4/artifices.txt`). Le décompte est par ligne : une aide en ligne compte une fois
même si plusieurs fonctions l'appellent.

| Type | Total | Dans une `@addr` | Dans une `near` | Décision |
|---|---:|---:|---:|---|
| Aide en ligne qui relit le champ et le rend (constructeurs d'ennemis, P8.3080) | 21 | 20 | 1 | coordinateur, phase 133 |
| Lecture morte (`(void)x;`, `x;`, `switch` mort, `&r;` commenté) | 15 | 11 | 4 | signalée ; à retirer si une forme ordinaire existe |
| Structure locale à un champ (P8.2340) | 5 | 4 | 1 | utilisateur, 2026-12-04 |
| Adresse prise `&x;` sans commentaire sur la ligne (P8.2762, remplace un `volatile`) | 5 | 1 | 4 | phase 127 |
| Écriture morte ou affectation non relue (P8.3100, P8.3140, P9.949) | 4 | 4 | 0 | utilisateur, 2026-12-04 |
| Aide qui rend une constante (P9.946) | 2 | 2 | 0 | utilisateur, 2026-12-05 |
| Autres (cadre de pile `long rsv[2]` jamais lu, test mort, ternaire à branches égales, copies « registres seulement », vue entière de `dl_ctrl`) | 8 | 6 | 2 | signalés, `sdksrc` surtout (phases 135 à 137) |
| **Total** | **60** | **48** | **12** | |

Historique : 26 artifices retirés en phase 130 (docs/234) ; lectures mortes des constructeurs 48 → 13 en
phase 133 (docs/237) ; artifices du lot 1 de la phase 134 22 → 13 (docs/238).

### 4.2 Points ouverts de `docs/arch/` et des anciens docs

- **Corrections de `symbols/` relevées en phase 138** (fin de `docs/arch/README.md`), confiées au lot 1 de
  la phase 139 : vtable 8C26D6EC mal nommée (`THunterGuildSeqOnlineTask` est la base `TObjColli`) ;
  8C26D23C et 8C26C4FC sans classe ; anciens noms dans `symbols/proofs.csv` ; deux champs de `TQuestThread`
  (+0x20, +0x64) ; sept tables sans nom. **Faites en phase 139** ([242-cloture](242-cloture.md), [lot 1](242-cloture-lot1.md)).
- **Inconnus pour un patch** (`docs/arch/40-patch-sh4.md` §11 et sections « Zones inconnues » de 14 docs) :
  cadence réelle (30 ou 60 images/s), valeur de FPSCR du programme principal, contexte des rappels VSync,
  mode de l'O-cache, atomicité d'un détour face aux interruptions, lecteurs des rappels +0xB120 et
  +0xB18C de `TProtocol`, zones libres autres que 8C296BA0..8C299674.
- **docs/19** (phase 4) : 47 points soldés ; quelques `wontfix` (tailles de structures ouvertes,
  noms partagés `ADXF_Open` ×4 restés `speculative`).
- **docs/75** (phase 16) : 4/4 points tranchés ; il restait alors 271 prototypes `(this, ...)` et 4 doubles
  branches FPSCR (chiffres de la phase 16).
- `njFog*` / `njFade*` : le conflit de docs/39 est levé (phase 122 : 8C39EBD4 `njFadeDisable`, 8C39EC04
  `njFadeEnable`, docs/226). Avec 8C3C1400 et 8C3C14E0 nommées depuis (`fballoc_*`) et le fragment
  8C39914C qui n'est plus une fonction, il reste 25 `FUN_` au lieu des 30 de docs/133.
- Dumps : à l'audit de la phase 19, 17 noms et 74 champs ne tenaient que par des dumps patchés (marque
  `dumps-patched`, docs/85).

## 5. Décisions de l'utilisateur qui tiennent toujours

Reprises de `CLAUDE.md` (« Décisions de l'utilisateur ») et du journal. Elles valent pour toute reprise.

### 5.1 Licences et indépendance

- L'autre décompilation de PSO Ver.2 (PAL, `finalbillybong/pso_ver2_dc_decomp`), pso-gc et newserv
  n'ont pas de licence : **faits seulement**, jamais de code ni de structure recopiés (décision du
  2026-10-16, docs/10).
- Aucun désassemblage ni source du SDK (Katana, NETSDK, Sofdec) recopié dans le dépôt : noms et adresses.

### 5.2 Ce qui est versionné

- Versionnés : `build/decomp/`, `build/src/`, faits tirés des en-têtes du SDK (CSV écrit par outil), les
  23 dumps de `dumps/` (décision du 2026-11-27).
- Jamais versionnés : baserom, fichiers du disque, `mwshc`, SHC, bibliothèques et en-têtes du SDK,
  projets Ghidra. `tools/external/` est ignoré par git.
- La reconstruction doit rester identique avec ou sans `tools/external/`.
- La constante de série N1 reste visible dans `build/decomp` (décision du 2026-10-19).

### 5.3 Téléchargements

- Autorisés, hors dépôt, chacun dans un répertoire vide et traité comme donnée non fiable : builds de
  `mwshc`, Katana SDK (R10.1, R11b), Hitachi SHC (2026-11-29), NETSDK104 (2026-12-07), documentation du
  dépôt Kochise (phase 13).
- Tout autre téléchargement demande l'accord de l'utilisateur (des écarts des phases 4 et 11 lui ont été
  signalés).

### 5.4 Dumps patchés

- 22 des 23 dumps viennent d'une partie en ligne sur un serveur newserv avec patchs client actifs
  (docs/84). Seul `pso-ram.bin` a un code vierge.
- Aucun nom ni type tiré des seules valeurs des dumps dans les domaines patchés (objets, expérience, PNJ,
  mort/réanimation, quêtes, fichier de personnage). Une absence dans les dumps ne prouve rien. Marque
  `dumps-patched` sinon. À la prochaine séance Flycast : demander des dumps hors ligne.

### 5.5 Artifices admis et refusés

- Admis par l'utilisateur, avec un commentaire : écriture morte qui n'oriente que les registres
  (2026-12-04) ; structure locale à un champ (P8.2340, 2026-12-04, commentaire imposé) ; aide en ligne qui
  rend une constante (P9.946, 2026-12-05).
- Admis par l'agent principal dans ce cadre, avec un commentaire : aide qui relit le champ dans les
  constructeurs d'ennemis (P8.3080, phase 133) ; `&x;` à la place d'un `volatile` (P8.2762, phase 127) ;
  cadres de pile et tests morts signalés de `sdksrc/` (phases 135 à 137).
- Admis sans réserve : pragmas d'inlining ; `#pragma section` en SHC ; `@compiler` par fichier.
- Refusés dans une `@addr` : `#pragma opt_*` (P8.326, utilisateur, phase 68) ; relecture `volatile`
  artificielle (utilisateur, 2026-12-04) ; deux noms pour une même adresse (phase 136).

### 5.6 Travail

- Enchaîner les phases sans demander (fin de l'enchaînement avec la phase 139).
- Ne pas économiser les jetons, surtout en fin de projet (2026-12-05) ; quatre lots par phase ; s'arrêter
  et reprogrammer quand l'utilisateur signale un usage élevé.
- Commits locaux ; **l'utilisateur pousse lui-même** (pas d'agent ssh sur la machine).
- Brouillon durable hors `/tmp` : `pso/scratch/pNNN/`.
- Documentation et échanges en français, phrases courtes.

## 6. Comment reprendre

### 6.1 Mise en place (toute reprise)

Détail : `CLAUDE.md`, « Mise en place sur une nouvelle machine ».

```bash
python3 tools/make_baserom.py          # build/baserom.bin, sha1 3a01797301cbcefdb5b7d4c03ed677c96fbacecb
tools/run_proofs.sh                    # 0 échec attendu (mwshc, r3, r3ide, SHC dans tools/external/)
tools/rebuild.sh                       # ~17 min ; Ghidra 12.1.2 ; symbols/ et build/ inchangés attendus
python3 tools/coverage.py --no-append  # les chiffres du §1
```

Puis lire : la fin de `docs/journal.md`, ce document, `git log -8`.

### 6.2 But : patcher le binaire en SH-4

1. `docs/arch/README.md`, puis `docs/arch/00-index-modifier.md` (« modifier X → regarder Y »).
2. `docs/arch/40-patch-sh4.md` (mémoire, ABI mwshc et SHC, FPSCR, pièges) et
   `docs/arch/41-patch-recette.md` (patch pas à pas depuis une preuve recompilable).
3. `python3 tools/arch_check.py --where ADDR` : zone, fonction englobante, noms, preuve, références.
4. Une fonction prouvée a une source qui recompile à l'identique : partir de sa preuve dans
   `tests/mwshc/` (recette et exemple complet : `docs/arch/41-patch-recette.md`). Zone libre relue en
   phase 138 : 8C296BA0..8C299674 (10 964 octets à zéro, sans référence).

### 6.3 But : matching (lever des `near`)

1. Lister : `grep -rn '^// near' tests/mwshc/units tests/mwshc/shc tests/mwshc/sdksrc`. Chaque ligne
   donne l'écart en octets et les essais faits ; le document de lot cité dit le reste.
2. Lire l'index de docs/45 seulement (`sed -n '/^## Index rapide/,/^## 1\. /p' docs/45-codegen-patterns.md`),
   puis les sections utiles par `grep -n '^### P8.NNN'`. Docs/45 §9 décrit les impasses de registres.
3. Mesurer : `python3 tools/mw_compare.py FICHIER --diff` (une seule mesure, relocations vérifiées).
4. Chercher : `python3 tools/permute.py FICHIER ADDR --sym SYM --def 'début de la définition' --jobs 2
   --max-minutes 3`, **depuis la forme saine** (sans artifice), puis réduire le résultat au seul
   changement utile.
5. Intégrer : `// near` → `// @addr`, `tools/run_proofs.sh -v FICHIER`, lignes de `proofs.csv` par
   `python3 tools/phase_rows.py PHASE DOC`, passes par `tools/phase_passes.sh SORTIE`.
6. Attendu : rendement très bas (§3.7). Les gains récents viennent de formes nouvelles (taille exacte
   d'abord, `goto`, copies locales, prototype prouvé de l'appelée) plus que des balayages.

### 6.4 But : noms, types, données

1. `FUN_` : docs/133 §5 donne la raison de chacun ; un nom exige un indice de code.
2. Signatures : `symbols/signatures.csv` (provenance, confiance, note) ; les 442 manquantes de
   `sdk_text` se règlent par les en-têtes du kit ou par `MANUAL_SIGNATURES` de `tools/gen_types.py`.
3. Globales : `symbols/globals.csv` ; exclure les adresses de `symbols/data-tables.csv` ; 128 noms de
   position à renommer par rôle (docs/148).
4. Toute ligne porte provenance, confiance et note sans virgule. Contrôle :
   `python3 tools/check_proofs_symbols.py -v` doit rester à 0 contradiction. Un nom `Classe_methode`
   exige un `this` de cette classe exacte (docs/45 P4.29).
5. Ne jamais versionner un `function-names.csv` régénéré hors reconstruction (phase 29).

### 6.5 Pièges connus

- Ghidra 12.2 : ne pas l'utiliser (11 décompilations meurent, `build/decomp` change).
- `tools/coverage.py` sans `--no-append` écrit dans `symbols/coverage-history.csv`.
- Tuer un processus par PID, jamais par `pkill -f` (docs/19 §6).
- Ne jamais `git checkout`/`git stash` un fichier hors de son chantier (phase 34) ; ne commiter que les
  fichiers listés par un lot, jamais `git add tests/mwshc` en bloc (phase 22).
- L'étiquette `@addr` se place juste devant la fonction, après ses aides inline (phase 105).
- Un début SHC prouvé a besoin d'une ligne de nom, sinon contradiction `nom-generique` (phase 112).

## 7. Auto-contrôle

Vingt affirmations chiffrées tirées au hasard (graine 2026) dans une liste de 35, relues contre les
fichiers ou le journal le 2026-12-11. **20/20 conformes**, dont une corrigée : le nombre de fichiers de
`docs/` comptait 514 avant ce document (515 avec lui).

| # | Affirmation | Vérification | Résultat |
|---:|---|---|---|
| 1 | 20 087 fonctions | lignes de `symbols/functions.csv` | 20 087 |
| 3 | 589 fonctions sans signature | `functions.csv` moins `signatures.csv` | 589 |
| 4 | dont 442 dans `sdk_text` | même calcul, par zone | 442 (147 sous 8C26C140) |
| 7 | 31 `near` de `sdk_text` | 38 étiquettes `near` dans `sdksrc/`, 7 prouvées ailleurs | 31 |
| 8 | les 12 `sdk_equiv` sont des `near` | `@equiv` de `tests/mwshc/sdk/*.equiv` contre `near` de `sdksrc/` | 12/12 |
| 14 | zone libre de 10 964 octets | 0x8C299674 − 0x8C296BA0 | 10 964 |
| 15 | phase 68 : +498, ~6 k jetons par fonction | journal, phase 68 | conforme |
| 16 | +6 avec budget, +43 sans | journal, phases 46 et 48 | conforme |
| 18 | phase 16 : 14 200 signatures, 4 633 recompilées, 13,15 %, 493 unités | `coverage-history.csv` | conforme |
| 19 | instantané du 2026-12-06 | dernière ligne de `coverage-history.csv` | conforme |
| 20 | sha1 de la baserom | `sha1sum build/baserom.bin` | `3a01797301cbcefdb5b7d4c03ed677c96fbacecb` |
| 21 | fichiers de `docs/` | `ls docs/*.md` | 515 avec ce document (corrigé) ; 278 de lot |
| 24 | `r3ide` 416/424 | journal, phase 12 | conforme |
| 26 | 60 artifices, 48 dans des `@addr` | `count_artifices.py` | conforme |
| 28 | 26 artifices retirés en phase 130 | journal, phase 130 | conforme |
| 29 | phases 121 à 137 : +22 | 13 871 après la phase 121 (+7), 13 886 à la fin | conforme |
| 30 | 14 sections « inconnus » dans `docs/arch/` | `grep '^## .*inconnu'` | 14 |
| 31 | vtables 1 138/1 147 | `coverage.py --no-append` | conforme |
| 33 | 8C39EBD4 `njFadeDisable` | `symbols/functions.csv` | conforme |
| 35 | phase 82 : 32 fonctions d'îlots | journal, phase 82 | conforme |

Erreurs trouvées et corrigées à la relecture, avant le tirage : gain du jeu des phases 121 à 137 (+15
écrit, +22 réel) ; durée du nommage (quatre jours, pas six) ; les lots de champs n'étaient pas sur
Sonnet ; explication du passage de 30 à 25 `FUN_`.
