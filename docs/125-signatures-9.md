# 125 — Signatures, neuvième passe (phase 32, US2)

_Rédigé le 2026-10-22. User story 2 de `specs/031-units-signatures-9/` (tâche T003)._

**Point d'étape** : chantier terminé, **objectif SC-002 atteint**. `symbols/signatures.csv` passe
de **18 609 à 18 887** prototypes (93,0 % → **94,4 %** des 20 009 fonctions ; seuil : 18 860).
`symbols/analysis-signatures.csv` passe de 17 759 à 18 113 lignes. **Aucune signature perdue.
Aucune arité de preuve changée.** `check_types` : 0 erreur. `symbols/types/` inchangé. Point fixe
au deuxième tour (`infer_signatures` + `gen_types` rejoués sur leurs propres sorties : identiques ;
`--check` des deux outils : identiques). `check_proofs_symbols` : 0 contradiction, 0 exception
périmée. Copie Ghidra `build/ghidra-p32-2` : 20 009 décompilées, 0 échec (§6). Échantillon de 20 (graine 2026) : 20/20.

Suite de [119](119-signatures-8.md) (W1–W6) et [107](107-signatures-7.md) (V1–V9).

## 1. Méthode

Comme en [119](119-signatures-8.md) §2 : `synth.py` ignore les preuves ; chaque règle est mesurée
contre les prototypes `def` non triviaux de `symbols/proof-signatures.csv` et, pour le code
SHC/SDK, contre les en-têtes Katana (`symbols/sdk-prototypes.csv`, passe sans en-têtes pour voir
le verdict du flot). Seuil : 95 %. Outillage de travail (non versionné) : `build/p32-us2/`
(`final.sh`, `fast.sh`, `ghidra.sh`, `fbroad2.py`, `v6cal.py`, `indbroad.py`, `hdrcal.py`,
`hdrind.py`, `stubcal.py`, `opqbroad.py`, `perrule.py`).

Changement du flot (`flow.py`) : l'état porte un drapeau « fr0 écrit et non relu depuis »
(`f[16]`, comme `g[17]` pour r0) ; `rts_ffresh` le relève à chaque `rts`. Sorties inchangées sans
les nouvelles règles (vérifié : 18 609 identiques).

## 2. Règles ajoutées

| Règle | Où | Calibrage | Lignes qui la citent (nouvelles) |
|---|---|---:|---:|
| X1 fraîcheur de fr0 au lieu de « un flottant peut atteindre fr0 » (V6) | `synth.py` | preuves du jeu sans r0 frais : 36 `f32` dont 34 à fr0 frais, 2 à fr0 d'un appelé ; 0 `f32` sur ~2 400 sans fr0 frais ; preuves citant X1 : 18/19 | 36 |
| X2 V6 admet le r0 d'un appel indirect | `synth.py` | 214/214 preuves `void` (jeu, sans r0 frais) ; citant X2 : 18/18 | 27 |
| X3 V6 admet le r0 d'un appelé à pointeur typé | `synth.py` | 132/132 preuves `void` ; citant X3 : 8/8 | 33 |
| X4 registre vivant à un appel indirect au-delà de l'arité lue, quand la fonction lit ses propres paramètres (hors `jmp` indirect) | `synth.py` | preuves du jeu 234/235, en-têtes 10/10 ; citant X4 : 5/6 | 88 |
| X6 bibliothèque C sous nom qualifié (`r11.libsh4nlfzn.a._strncpy`) : prototype ISO ; `memcmp` ajouté | `synth.py` | norme ISO, registres lus vérifiés | 8 |
| X7 fonctions C++ décorées du runtime Metrowerks (`what__9exceptionCFv`, `__nwa__FUl`) : convention standard, arité de W1 | `synth.py` | W1 559/562 ; `runtime_lib.c` prouve les octets | 18 |
| X8 souche SHC/SDK accesseur (lit aucun registre, sans appelant direct, r0 écrit avant `rts`) : aucun paramètre | `synth.py` | en-têtes 8/8 | 75 |
| X9 flottants seulement transmis à des appelés dont le prototype ne les prend pas : non paramètres | `synth.py` | 19/19 preuves `on_draw_node` | 28 |
| X10 routines `fschg` du SDK : flottants de l'en-tête Katana (arité entière vérifiée) | `synth.py` (`header_one`) | en-tête, source indépendante | 8 |
| X11 X1 étendu à R19 et R27 (chemins void sans appelant, familles de slots) | `synth.py` | même base que X1 ; citant X11 : 8/8 | 49 |

Une ligne peut citer plusieurs règles. 29 nouvelles signatures n'en citent aucune (propagation :
appelés devenus `void`, types reçus). Accord des lignes citant une règle X avec les preuves
(lignes prouvées comprises, car la preuve l'emporte ensuite) : **76/78 (97 %)**. Les deux écarts
sont des lectures minimales d'une famille de preuves : `TObjDoorKey_update_switch` 8C081FB8
(`this` de la vtable contre `tail6_*(void)`) et `TBoss1DragonEffTail_hit_target` 8C07C520
(arité 3 de la famille R15 contre 2 dans la preuve).

**X1 — fr0 frais** ([45 P2.44](45-codegen-patterns.md)). V6 refusait toute fonction où un
flottant calculé pouvait rester dans fr0. Or mwshc ne laisse pas d'écriture morte : une fonction
`float` écrit fr0 sans le relire avant `rts`. `fr0_value_possible` : fr0 frais sur un chemin, ou
fr0 d'un appelé `f32` (ou sans prototype, récursivement). Le fr0 d'un appel indirect ne compte pas.

**X4 — appel indirect.** Garde : la fonction lit au moins r4 elle-même. Les relais purs
(`gdFsInitOvl`, arité lue 0, en-tête 4) restent refusés. Exclusion `jmp` indirect : premier essai
sans elle, `ask_dispatch` 8C1F5C28 (switch par `jmp @r0`) devenait `void` et faisait perdre 12
signatures `ask_*` (r0 lu par les appelants). Avec l'exclusion : 0 perte.

**X9 / X10** ([45 P2.45](45-codegen-patterns.md)). `njRotateZ` (assembleur : `fschg`, `frchg`,
banque XF) « lit » fr4..fr11 pour le flot ; l'en-tête dit `(void * m, s32 ang)`. Ces lectures
remontaient chez les appelants (`njMotionIntRotateZXY` recevait 8 flottants fantômes dans un
premier essai ; corrigé : `(void * arg1)`).

## 3. Règles essayées et rejetées

- **X5 constructeur relayant son dernier registre écrit à chaque site** : 247/255 sur l'ensemble
  des preuves, mais **7/13 (54 %)** sur ses propres cas (`TQuadSprite*_ctor` : preuves
  `(this, parent)`, cf. R18). Retirée.
- **« rN fixé à tous les sites »** (192 jeu, 104 SDK) : à chaque site le registre est écrit pour
  l'appel (`mov r14,r5` en délai de `jsr`, `mov #1,r5`) ; l'appelée ne le lit pas. Les preuves
  `def` gardent tantôt la lecture minimale (32), tantôt le paramètre (14) ; les `decl` des appelants
  prouvés le gardent (`TTecFoie.cpp` : `check_hits_ex(long n)` contre `def` `check_hits_ex()`).
  Arité « des sites » contre les en-têtes : 9/11 à 10/11. Sous le seuil ; impasse confirmée.
- **Retours SDK `return g()` avec g à valeur** (101) : en-têtes 43 `void` / 22 valeurs (66 %).
  Avec g sans prototype : 23/25 (92 %). Non traité.
- **Souches SDK vides ou à écriture mémoire** : en-têtes 4/6 sans paramètre. **Souches à saut
  terminal** : 11/12. Non traitées.
- **Dernier paramètre seulement relayé** (opaque) : 435/460 (94,6 %), 188/205 hors constructeurs.
  Non traité.

## 4. Chiffres

| | Début | Fin |
|---|---:|---:|
| `signatures.csv` | 18 609 (93,0 %) | **18 887 (94,4 %)** |
| `analysis-signatures.csv` | 17 759 | 18 113 |
| nouvelles signatures (`analysis` / `proof`) | — | 278 (273 / 5) |
| dont cœur (< 8C1F0000) / jeu au-delà / SDK et îlots | — | 98 / 25 / 155 |
| perdues | — | 0 |

Rejets restants principaux : 192 « r4..r7 fixé » (jeu), 147 retours indéterminés (SDK), 104
« fixé » (SDK), 65 runtime (SDK), 55 « vivant à un appel indirect » (SDK), 45 `fschg`.

## 5. Lignes existantes touchées

- 157 signatures changent de texte (surtout types propagés), 4 de forme :
  - `camera_set_mode` 8C0A24A8 et `camera_push_override_mode` 8C0A25E0 : preuves `decl`
    (`void` du site prouvé, qui ignore r0) ; le retour passe à `int` par le flot (r0 lu par 1/33
    appelants ; constante écrite avant `rts`). Arité de la preuve inchangée. **À vérifier** par
    l'agent principal (une `decl` ne prouve pas le retour).
  - `njInvertMatrix` 8C391550 : `void` (decl, W6) → `s32 (NjsMatrix *)`, retour de l'en-tête
    Katana (X10 lève le blocage `fschg`).
  - `TObjEneRe4Sorcerer_node_callback` 8C0CB2E8 (analyse) : flottants fantômes retirés (X9).

## 6. Ghidra

Copie `build/ghidra-p32-2` : `ApplyTypes` (types, `signatures.csv`, `this-only.csv` de la sortie
finale), `ApplyFpscrConvention`, `ApplyIndirectFpscr`, puis `ExportDecomp` vers
`build/p32-us2/g1/decomp` (hors `build/decomp`). Résultat : `ApplyTypes` 19 056 appliqués
(signatures et `this`), 0 échec ; **`ExportDecomp` : 20 009 décompilées, 0 échec**.

## 7. Auto-contrôle (20 nouvelles signatures, graine 2026)

| # | Adresse | Signature | Règle | Verdict |
|---|---|---|---|---|
| 1 | 8C13E7A4 | `void TOMineIcon03_spawn_explosion_particles(TOMineIcon03 *)` | X3 | juste (r4 seul ; deux appels, r0 non relu) |
| 2 | 8C360FD4 | `void mwRnaSetSfreq(void *, int)` | X4 | juste (r4, r5 ; r6, r7 vivants à l'appel `@(36,vtbl)`) |
| 3 | 8C3A50C8 | `void njCnkEasyMultiShapeLinearPoint(void *)` | X4 | conforme (r4 seul lu ; rappel interne sans en-tête) |
| 4 | 8C3BE966 | `int kmiProcessVertex_15(void)` | X8 | juste (`rts ; mov #10,r0`) |
| 5 | 8C12B538 | `char * strncpy(char *, char *, u32)` | X6 | juste (ISO) |
| 6 | 8C259A58 | `void TWindowDuelResult_show_results_page(TWindowDuelResult *)` | X1, X3 | juste (r4 seul ; aucun fr0 frais) |
| 7 | 8C36E932 | `int SFMPS_Start(void)` | X8 | juste (`rts ; mov #0,r0`) |
| 8 | 8C396806 | `void njMotionIntRotateZXY(void *)` | X9 | juste (fr4 écrit avant lecture ; flottants fantômes retirés) |
| 9 | 8C372E4A | `int SFVOM_Destroy(void)` | X8 | juste |
| 10 | 8C28FAB8 | `void sinit_choice_search_results(void)` | X11 | juste (initialiseur statique ; `__construct_array`) |
| 11 | 8C010F34 | `int TUdpSocket_on_recv(s16, void *)` | X4 | juste (`exts.w r4`, `@r5` ; `mov #1,r0`) |
| 12 | 8C0E6CEC | `void TObjEneDimedian_update_vanish(TObjEneDimedian *)` | X4 | juste (r0 relu par `cmp/eq`) |
| 13 | 8C12BB60 | `void * memcpy(void *, void *, u32)` | X6 | juste (ISO) |
| 14 | 8C35B8BA | `char * ADXSJE_GetVerStr(void)` | X8 | juste (`mov.l lit,r0 ; rts`) |
| 15 | 8C12B4C0 | `char * strncat(char *, char *, u32)` | X6 | juste (ISO) |
| 16 | 8C372F56 | `int SFVOM_Seek(void)` | X8 | juste |
| 17 | 8C041C08 | `void async_file_reader_queue_bml(int, char *)` | propagation | juste (r4 rangé, r5 transmis ; r6 propre r6 des appelants) |
| 18 | 8C360DA0 | `void mwRnaGetTime(MwRnaObj *, void *, void *)` | X11 | juste (deux sorties `@r5`, `@r6` ; API Mw) |
| 19 | 8C2047CC | `int mdmDSPCodeOpen(void)` | X8 | juste (adresse rendue) |
| 20 | 8C36D95C | `int SFHDS_GetPketLenField(void)` | X8 | juste (`rts ; mov #2,r0`) |

**20/20** justes en arité et en retour au sens des règles. N° 3 : lecture minimale (rappel sans
en-tête). Types imprécis : n° 2, 3, 17 (`void *` / `int`) ; n° 19 rend une adresse typée `int`.

## 8. Impasses et points ouverts

- « rN fixé à tous les sites » : la politique P2.9 (forme minimale) contredit les `decl` des
  appelants prouvés. À trancher par l'agent principal (cf. [119](119-signatures-8.md) §8).
- Retours SHC `return g()`, souches SDK vides, paramètres opaques : sous 95 % (§3).
- Paramètres par valeur sur la pile (`pile atypique [0]`, 51 : `kmSetBorderColor`,
  `*_receive_attack`) : structures passées par valeur, non traitées.
- Les signatures variadiques (`gen_types`) rendent `void` par défaut : elles ne sont pas
  utilisées comme verdict (`chain_void`) ; 16 fonctions SDK en dépendraient.
