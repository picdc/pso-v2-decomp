# Phase 95, lot 3 : déblocages ciblés (sept `near` mwshc)

Spec : `specs/094-unblock-1/`. Worktree `phase95-3`. Mission : les sept `near` mwshc que le lot 4 de
la phase 94 n'a pas repris. Compilateur `r3ide`, `-O4`, sans pragma `opt_*`. Aucun script Ghidra.
Aucun nom ni type tiré des dumps (6x69 touche aux PNJ : rien n'en vient).

## 0. Résumé

- **5 des 7 `near` passent en `@addr`**, plus une hors brief (8C13A6A0 `sub6x16_handler`, même
  forme que 6x84) : **6 fonctions, 3 844 octets** (tailles de `mw_compare.py`).
- 2 `near` restent (8C065F80, 24 octets ; 8C1ED880, 26 octets) ; commentaires mis à jour.
- Aucune unité ne devient complète (voir §1).
- docs/45 : **P8.1980 à P8.1982**, trois lignes d'index après celle de P8.1965.
- `symbols/proofs.csv` non touché (consigne).

## 1. Bilan par fonction

| Adresse | Fonction | Fichier | Octets | Avant | Après | Forme |
|---|---|---|---:|---:|---|---|
| 8C13A854 | `sub6x84_handler` | `TBoss3VoloptCore.cpp` | 140 | 4 | **MATCH** | paramètre `void *` recopié dans une locale typée (P8.1981) |
| 8C13A6A0 | `sub6x16_handler` (hors brief) | `TBoss3VoloptCore.cpp` | 136 | 3 | **MATCH** | même forme (P8.1981) |
| 8C1DEBB0 | `TWindowKeyBoardSoft::draw_keys` | `TWindowKeyBoardSoft.cpp` | 1 372 | 13 | **MATCH** | 3e boucle : `col` (compteur de la boucle 1) et `mode` (mort) repris (P8.1980) |
| 8C15E12C | `TObjEnePanBARA` (ctor) | `TObjEnePanBARA.cpp` | 1 160 | 21 | **MATCH** | accesseurs inline `texlist(k)` / `object(k)` de `PanarmsModel` (P8.168, P8.221) |
| 8C110984 | `sub6x69_handler` | `TNpcPlayer.cpp` | 548 | 24 | **MATCH** | `void *` recopié (P8.1981) |
| 8C1ED190 | `sub6x48_handler` | `TObjWarpBoss_8C1E7C88.cpp` | 488 | 24 | **MATCH** | `f_404[(short)tech]` et `switch ((long)tech)` ensemble (P8.1982) |
| 8C065F80 | `TBoss1Dragon` (ctor) | `TBoss1Dragon.cpp` | 2 132 | 24 | 24 | impasse (§2) |
| 8C1ED880 | `sub6x49_handler` | `TObjWarpBoss_8C1E7C88.cpp` | 600 | 26 | 26 | impasse (§2) |

Fichiers après le lot (`mw_compare.py`) : TBoss3VoloptCore 55/55 (+2), TWindowKeyBoardSoft 16/16 (+1),
TObjEnePanBARA 53/53 (+1), TNpcPlayer 55/55 (+1), TObjWarpBoss_8C1E7C88 202/202 (+1), TBoss1Dragon
83/83 (inchangé). Toutes les unités restent `@unit-partial` : TWindowKeyBoardSoft n'a plus de `near`
mais trois fonctions de sa plage ne sont écrites nulle part (8C1DF814, 8C1E0158, 8C1E01F8) ; les
autres fichiers gardent des `near`.

Remarques :
- draw_keys : les déclarations `unsigned long j; long idx;` sont retirées. Le choix `col`/`mode` est
  arbitraire parmi les paires qui passent (`row`, `col` ou `i` avec `mode` ou `shift`).
- PanBARA : le commentaire de la phase 88 disait « aide inline de l'entrée (pire) » ; c'était un
  accesseur qui rend `&entry[k]` (pire selon P8.168). Les accesseurs qui rendent le champ passent.
- 6x16 : la « copie locale de cmd » de la phase 94 gardait le paramètre typé ; seul `void *` passe.

## 2. Formes nouvelles essayées sans gain

| Adresse | Écart | Essais phase 95 |
|---|---:|---|
| 8C065F80 | 24 | aide inline `boss1_init_bp(this)` (tableaux lus dedans) ; aides aux paramètres permutés (`resist, attack, stats, this`, `this` en 3e) ; aide à indices `long` ; prototype au premier paramètre `void *`, `TBoss1Dragon *`, `TObject *`, `*const`, `const` |
| 8C1ED880 | 26 | `d`/`s`/`n`/`e` déclarés en tête ; `for (long k …)` pour l'une ou l'autre boucle ; `flags & 4` au lieu de `flag_set` (pire) ; `flags = flags \| k` (42) ; `flags = 0` déplacé (39 à 45) ; `goto` vers `flags \|= 8` ; `arg` réutilisé pour la source de la copie (pire) |
| 8C13A854 (avant la forme retenue) | 4 | `i = 0` explicite pour le premier élément ; toutes les locales en tête et `if ((n = …) != 0)` ; `while` ; second `m2` |
| 8C1DEBB0 (avant) | 13 | `color`/`p` en tête de boucle ou de fonction ; `idx++` dans l'en-tête du `for` ; `idx` initialisé dans le `for` (39) ; `if (idx++ == origin)` (80) ; couleurs en locales `hi`/`lo` (deux ordres) ; seul `mode`/`shift` repris (13) ; seul le compteur repris (8) |
| 8C110984 (avant) | 24 | `long i` en tête ; `Entity *pl` en tête (avec ou sans `i`) ; `id` déclaré puis affecté ; `if` imbriqués ; `unsigned long i` (25) ; `id` au lieu de `p->a` (pire) |
| 8C1ED190 (avant) | 24 | `switch ((short)tech)` ; `tech` déclaré puis affecté ; `long t = tech` (index et switch) ; `lv` déclaré puis affecté ; pointeur `signed char *lvs` ; `(long)` à l'index ; `(short)` seul à l'index ou aux deux (autre forme) |

8C065F80 reste le blocage « `this` relu tôt » de 8C057FDC (P8.1805, §9 de docs/45) : l'image
réserve r4 pendant le calcul des arguments, mwshc y met l'indice puis relit `this` dans le délai.

## 3. permute.py

Deux lancements (`--jobs 2 --max-minutes 3`, sous `timeout 240`) :
- 8C13A854 : 4 → 4 (2 869 essais), avant la découverte de P8.1981.
- 8C1ED880 (graine 95) : 26 → 26 (1 987 essais).

## 4. Patterns versés dans docs/45

- P8.1980 : dernière boucle, variables mortes reprises comme compteur et indice (8C1DEBB0).
- P8.1981 : gestionnaire de paquet, paramètre `void *` recopié dans une locale typée (8C13A6A0,
  8C13A854, 8C110984).
- P8.1982 : `short` index et `switch`, casts `(short)` à l'index et `(long)` au `switch` (8C1ED190).
- Index : trois lignes après celle de P8.1965. Aucune ligne existante modifiée.

## 5. Points à vérifier par l'agent principal

- Signatures changées : `sub6x16_handler`, `sub6x84_handler` et `sub6x69_handler` prennent
  `void *` (paquet recopié en `Pkt6x16 *` / `Pkt6x84 *` / `Pkt6x69 *`). Vérifier `check_types` et
  les signatures dérivées (`tools/proof_signatures.py`).
- `TWindowKeyBoardSoft.cpp` : pas de `@confirms` ajouté pour 8C1DEBB0 (functions.csv le nomme
  `TWindowKeyBoardSoft_draw_texture_8C1DEBB0`, la preuve `draw_keys`) ; à trancher à l'intégration.
- `PanarmsModel` gagne deux accesseurs inline (sans effet sur les 52 autres preuves du fichier).
- 8C1ED190 : les casts `(short)` / `(long)` sont des artifices de forme ; la sémantique est inchangée.
- Six lignes à ajouter à `symbols/proofs.csv` (8C13A6A0, 8C13A854, 8C1DEBB0, 8C15E12C, 8C110984,
  8C1ED190).

## 6. Auto-contrôle (graine 2026)

24 éléments (6 `@addr`, 2 `near`, 3 sections et 3 lignes d'index de docs/45, 6 décomptes de
fichiers, 4 points de source), 20 tirés par `random.seed(2026)` et relus :
- `@addr` 8C13A6A0, 8C1DEBB0, 8C15E12C, 8C110984 : MATCH (`mw_compare.py`), 4/4.
- `near` 8C1ED880 : 26 octets, conforme au commentaire, 1/1.
- Sections P8.1980, P8.1981, P8.1982 présentes ; lignes d'index de P8.1981 et P8.1982 présentes, 5/5.
- Décomptes TNpcPlayer 55, TBoss3VoloptCore 55, TObjEnePanBARA 53, TWindowKeyBoardSoft 16,
  TBoss1Dragon 83, TObjWarpBoss 202 : conformes, 6/6.
- draw_keys sans `j`/`idx` ; PanBARA appelle `texlist(…)`/`object(…)` ; 6x69 prend `void *pkt` ;
  TWindowKeyBoardSoft reste `@unit-partial` (3 fonctions absentes), 4/4.
Résultat : 20/20.
