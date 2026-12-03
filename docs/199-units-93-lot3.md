# Phase 96, lot 3 : balayage mwshc des formes des phases 94 et 95

Spec : `specs/095-unblock-2/`. Worktree `phase96-3`. Mission « déblocages ciblés » : appliquer aux
`near` du jeu les formes qui ont levé des `near` aux phases 94 et 95, quel que soit l'écart.
Compilateur `r3ide`, `-O4`, sans pragma `opt_*`. Aucun script Ghidra. Aucun nom ni type tiré des
dumps (6x7C touche aux défis, 6x47 au réseau, TNpcPlayer aux PNJ : rien n'en vient).

## 0. Résumé

- **3 `near` passent en `@addr`** : 1 460 octets (tailles de `mw_compare.py`).
- **1 unité devient complète** : `TObjEnePanarms` (47/47 fonctions, 8 794 octets), `@unit`.
- **3 `near` réduites** (gardées) : 8C0790B4 97 → 45, 8C1EC938 48 → 33, 8C06718C 61 → 55.
- Environ 60 `near` essayées ; commentaires mis à jour (ligne « Phase 96 … sans gain »).
- docs/45 : **P8.2000** et **P8.2001**, deux lignes d'index après celle de P8.1982.
- `symbols/proofs.csv` non touché (consigne).

## 1. Candidates par forme

Recherche par grep dans le corps des `near` (script de brouillon, non versionné).

| Forme | Motif cherché | Candidates essayées |
|---|---|---|
| accesseurs `texlist(k)` / `object(k)` (P8.168, P8.221) | `->entry[k].object`, `->entry->texlist` | 8C065F80, 8C065928, 8C0FE010, 8C0C901C, 8C0BC898, 8C11AEAC, 8C0790B4, 8C0CDCF0, 8C0F491C |
| `void *` recopié (P8.1981) | `sub6x*_handler`, `cmd_*_handler` | 8C253C5C, 8C024E5C, 8C02A624, 8C1EC938 ; déjà `void *` : 8C2630E4, 8C1ED4DC, 8C1ED880 |
| `for (long k …)` (P8.1963) | `for (x = ` avec `x` déclaré hors du `for` | 22 `near` (script : chaque boucle seule, puis toutes) |
| aide inline / locale flottante (P8.1942, P8.1940) | `njCos`, `njSin`, `if ((x += …)` | 8C0A1D54 (seule candidate plausible ; aucun `(1 - cos) * 0.5f`) |
| variables mortes (P8.1980) | dernière boucle aux registres permutés | 8C02525C, 8C0C901C, 8C06718C, 8C0F491C, 8C13A18C |
| argument oublié (P8.1961) | commentaire « r6 gardé jusqu'à l'appel » | aucune candidate trouvée |
| locale copiée d'un champ (P8.1965 étendu, devenu P8.2001) | `T x = champ;` | 36 locales dans 30 `near` (script : locale remplacée par sa source) |

## 2. Bilan par fonction

| Adresse | Fonction | Fichier | Octets | Avant | Après | Forme |
|---|---|---|---:|---:|---|---|
| 8C253C5C | `sub6x7C_handler` | `TObjTombstone.cpp` | 280 | 37 | **MATCH** | `void *pkt`, locale typée affectée après le test `cmode_active()` (P8.1981 + P8.2000) |
| 8C0A1D54 | `TCameraCtrl::update_quake` | `TCameraCtrl.cpp` | 132 | 101 | **MATCH** | `quake_frames` relu dans les deux expressions (P8.2001) |
| 8C11AEAC | `TObjEnePanarms` (ctor) | `TObjEnePanarms.cpp` | 1 048 | 72 | **MATCH** | accesseurs inline de `PanarmsModel` (P8.168, P8.221, comme PanBARA) |
| 8C0790B4 | `TObjEneDarkGunner` (ctor) | `TObjEneDarkGunner.cpp` | 768 | 97 | 45 | accesseurs de `DgModel` (P8.168) ; reste `this` relu en dernier (§9 de docs/45) |
| 8C1EC938 | `sub6x47_handler` | `TObjWarpBoss_8C1E7C88.cpp` | 392 | 48 | 33 | `c->tech` relu (36), `lv` déclaré avant `idx` (33) ; rotation r11/r12/r13 restante |
| 8C06718C | `TBoss1Dragon::pick_fireball_target` | `TBoss1Dragon.cpp` | 392 | 61 | 55 | dernière boucle en `for (long k …)` |

Tailles : 280 + 132 + 1 048 = 1 460 octets (sections avec réservoir, valeurs de `mw_compare.py`).

Par unité (`mw_compare.py`, fichier entier) : TObjTombstone 82/82 (+1), TCameraCtrl 40/40 (+1),
TObjEnePanarms 44/44 (+1, unité complète avec families_p8 et families_p14), TObjEneDarkGunner 23/23,
TObjWarpBoss 202/202, TBoss1Dragon 83/83. TObjTombstone et TCameraCtrl restent `@unit-partial`
(`near` restantes).

Remarques :
- 6x7C : avec `void *` et la locale initialisée à la déclaration, 5 octets (copie dans le créneau
  du `bt`). La forme gagnante déclare la locale seule et l'affecte après le retour anticipé.
- update_quake : la locale `unsigned long f` fait convertir avant de multiplier. Relire le champ
  laisse la CSE faire une seule lecture dans l'ordre de la source.
- Panarms : le commentaire de la phase 76 décrivait déjà le symptôme de P8.168 (adresse du modèle
  en r4 au lieu de r7). PanBARA (même modèle) l'avait levé en phase 95.

## 3. Formes essayées sans gain (principales)

| Adresse | Écart | Essais phase 96 |
|---|---:|---|
| 8C065F80 | 24 | accesseurs P8.168 : 37 |
| 8C065928 | 169 | accesseur `object(0)` : 167 mais écart dès +0x61 |
| 8C0FE010 | 116 | accesseurs : 112 (non gardés) ; `current_floor` relu : 143 |
| 8C0C901C | 21 | `for (long i)`, `i` mort repris pour `k2`, accesseurs : 21 |
| 8C024E5C | 37 | `void *` recopié : 47 |
| 8C02A624 | 113 | `void *` recopié : 113 (l'image déplie `player_by_id`) |
| 8C0A24A8, 8C0A25E0 | 58 | `camera_system.mode` relu : 58 (l'image duplique le rangement de `mode` dans le délai d'un `bra`) |
| 8C02525C | 20 | `n` ou `lvl` morts repris (compteur ou drapeau) : 20 à 47 |
| 8C10EE24 | 16 | champs relus : 16 à 187 |
| 8C0BC898 | 34 | accesseurs : 34 ; `entry_param6` en argument : 649 |
| 8C0CDCF0 | 595 | accesseurs : 591, 628 |
| 8C0F491C | 10 | accesseur : 481 ; `n` repris : 15 ; `for (long)` : 12 à 25 |
| 8C1E7C88 | 58 | `m` propre à chaque branche (3 formes) : 58 |
| 8C13A18C | 79 | `i` repris, copie typée du `void *`, `for (long)` : 79 à 85 |
| 8C0A1D54 (avant) | 101 | aide inline `deg_sin(k)` (P8.1942) : 102 ; `unsigned long k`, ordre, locale `s` : 101 à 114 |
| 8C1EC938 (avant) | 48 | ordres des déclarations, `c` affecté après, `(short)` à l'index, `flags & 0x8200`, `long` : 45 à 261 |

Balayages automatiques (une ligne ajoutée au commentaire de chaque `near`) :
- `for (long …)` : 22 `near`, aucun gain hors 8C06718C ; pires : 8C02DF90 (13), 8C15231C (11 à 52).
- locale remplacée par sa source : 36 locales, aucun gain hors 8C1EC938 (36) ; réductions non gardées
  sur de gros écarts : 8C1254F0 838 → 779, 8C0B5BAC 592 → 560.

Non repris : famille fneg/float de `TObjAction` (P8.1121) et `receive_player_attack` (consigne) ;
le blocage « `this` relu tôt » (8C057FDC, 8C065F80 : P8.1805) n'est pas touché par ces formes.

## 4. permute.py

Un lancement (`--jobs 2 --max-minutes 3`, sous `timeout 240`, graine 96) :
- 8C1EC938 (`sub6x47_handler`, forme à 33 octets) : 1 959 essais, 33, rien.

## 5. Points à vérifier par l'agent principal

- `TObjEnePanarms.cpp` passe en `// @unit TObjEnePanarms` : `match_units.py --check` le dit complet
  (47/47 ; 8C11ADA0 dans families_p8.cpp, 8C11AE8C dans families_p14.cpp, 8C11BF58 dans entities.cpp).
- `sub6x7C_handler` prend `void *pkt` : vérifier `check_types` et les signatures dérivées.
- `update_quake` : sémantique inchangée (lecture double d'un champ, sans écriture entre).
- `PanarmsModel` et `DgModel` gagnent des accesseurs inline : noms de preuve, pas de symboles.
- Trois lignes à ajouter à `symbols/proofs.csv` : 8C253C5C, 8C0A1D54, 8C11AEAC.
- `tools/run_proofs.sh` : 1 355 fichiers, 0 échec ; `check_proofs_symbols.py -v` : 0 contradiction.

## 6. Auto-contrôle (graine 2026)

31 éléments (3 `@addr`, 3 réductions, 25 `near` aux écarts écrits ici), 20 tirés par
`random.seed(2026)` et recompilés un à un (`mw_compare.py`, la fonction seule en `@addr`) :
- `@addr` 8C11AEAC : MATCH, 1/1.
- réductions 8C06718C (55), 8C1EC938 (33) : conformes, 2/2.
- `near` 8C0CE0CC 5, 8C252058 217, 8C1AD360 12, 8C2630E4 16, 8C0A25E0 58, 8C168A54 5, 8C126A18 8,
  8C0FE010 116, 8C13A18C 79, 8C1B4E78 46, 8C111048 183, 8C10EE24 16, 8C1ED880 26, 8C02525C 20,
  8C0C901C 21, 8C02DF90 6, 8C0F491C 10 : conformes, 17/17.
Résultat : **20/20**.
