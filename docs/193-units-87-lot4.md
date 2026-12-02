# Phase 90, lot 4 : unités mwshc (TObjEneMe1Canadin, TObjEnePanBARA, TWindowKeyBoardSoft, TObjWarpBoss)

Sous-agent du lot 4 (spec `specs/089-mix-7/`, patterns P8.1800 à P8.1819). Grosses fonctions
jamais tentées. Bilan final.

## 1. Bilan

| Unité | Avant | Après | Fonctions ajoutées | Octets |
|---|---|---|---|---|
| TObjEneMe1Canadin | 52/56 | 53/56 | 8C0927F4 `state_discharge_attack` (2 508) | 2 508 |
| TObjEnePanBARA | 54/56 | 54/56 | aucune ; 8C15F3D0 `update_wait` en near | 0 |
| TWindowKeyBoardSoft | 16/20 | 16/20 | aucune ; 8C1DEBB0 `draw_keys` en near | 0 |
| TObjWarpBoss_8C1E7C88 | 267/283 | 267/283 | aucune ; 8C1ED880 `sub6x49_handler` en near | 0 |
| TWindowSubComCard, TBoss2DeRolLe | — | inchangées | non tentées (voir §4) | 0 |

Total : 1 fonction, 2 508 octets. Quatre nouvelles `near` écrites en entier (6 896 octets d'image) :
8C0931C0 (12 octets d'écart), 8C1DEBB0 (13), 8C1ED880 (26), 8C15F3D0 (585, registres seulement).
Aucune unité complète.

`tools/run_proofs.sh` : 1 315 fichiers, 0 échec, 13 935 fonctions identiques.
`check_proofs_symbols.py -v` : 0 contradiction.

## 2. Par unité

### TObjEneMe1Canadin (`tests/mwshc/units/TObjEneMe1Canadin.cpp`)

- **8C0927F4** `state_discharge_attack` : **MATCH**. `switch (ev)` dans l'ordre 4, 3, 0, 5 ; cinq
  pointeurs de tête (étape, minuterie, cible du rayon, effet, particules) en r14..r10 ; prédicat de
  cible choisi par l'étape (P8.1800) ; lueur par `pack_color_inline` ; `new CanadinEffLine(this,
  node_positions, b)` (0x4C, 8C0CB834) rangé dans `beam_effect` (+0x4B8, ancien `f_04B8`) ;
  `new CanadinEffDischarge(...)` (0x6C, 8C0CBA04) non rangé ; seuils `((long *)group_params)[6..9]`.
  Réglage décisif : `find_alternate_target` (near, sans `@addr`) était déplié ; il est encadré par
  `#pragma auto_inline off` / `reset` (P8.1203). Seul appelant : cette fonction.
- **8C0931C0** `state_chase` : **near, 12 octets**, taille exacte (3 008). Même plan (case 4, 3, 0,
  5 ; étapes 0 à 4, `case 4: break;` vide pour la table). Classe locale `CanadinTarget` pour les
  appels virtuels sur la cible (emplacements 22, 24, 27, 58, 81), prédicat `canadin_hover_low`
  (movt/tst). Réglages trouvés : `float z` déclaré avant `float x` (ordre des chargements),
  `s *= -1.0f; *side = 0;` (P8.1802), masque après le calcul de l'écart (P8.1807, trouvé par
  permute.py). Écart restant : rotation du cap (P8.1803).

### TObjEnePanBARA (`tests/mwshc/units/TObjEnePanBARA.cpp`)

- **8C15F3D0** `update_wait` : **near, 585 octets**, 1 912 contre 1 916. Corps identique hors
  registres : l'image met `this` en r13 et l'identifiant du joueur (puis le côté) en r14 (P8.1805).
  Il manque aussi un `nop` après un `bra`. Formes justes : aides `pb_attacking` (9/11),
  `pb_hunts_enemies`, `pb_find_target(e, side)` avec la `Vec3f` de recherche, `long id` (extension
  unique), `if (!(njScalor(&d) > 0.01f))`, `angle_y += -0x208`, `long s = side;` avant les prédicats
  (P8.1804). `PanTarget` reçoit `pos` (+0x3C).

### TWindowKeyBoardSoft (`tests/mwshc/units/TWindowKeyBoardSoft.cpp`)

- **8C1DEBB0** `draw_keys` : **near, 13 octets**, taille exacte (1 372). Glyphes (`switch` des codes 15
  à 18, P8.1801), touches spéciales (`KeyEntry` de 8 octets, `KeyboardLayout` +0x00 case de mode,
  +0x02 nombre, +0x0C liste), touche de mode sur 12 cases. Écart : compteur, indice et couleurs
  hissées de la troisième boucle en ordre inverse (P8.1806).

### TObjWarpBoss_8C1E7C88 (`tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp`)

- **8C1ED880** `sub6x49_handler` : **near, 26 octets**, taille exacte (600). Commande et drapeaux
  permutés (r13/r11), joueur et joueur local justes (P8.1805). Le corps suit l'image, pas Ghidra :
  locale de drapeaux (4, 1, 8 si salle différente), boucle de 4 tours qui relit le même identifiant
  (+0x490) et sort au premier, `else` mort vers `photon_chain_register_blast`. Accesseurs à deux
  additions (P8.1202) : `Sub418::get_targets()`, `get_chain()`, `slot(i)`. `Sub418` reçoit `member`
  (+0x4, `short`) et `chain` devient `unsigned short`.
- 8C1EB5B0 (1 024 octets réels) : lu, non écrit (usage). Trois tables de facteurs (8C2F2E0C,
  8C2F2E18, 8C2F2E24), facteur 0 ou 0,1 selon le signe de +0x1B2 quand l'objet 6 n'est pas « actif »,
  appels virtuels de l'entité (+0x7C, +0x68, +0x70, +0x74, +0x80). Le Ghidra omet ces tables.
- Petites fonctions de la liste (8C1EC268, 8C1EBDB4, 8C1EF9DC, 8C1F105C, 8C1EC02C, 8C1EC4B8,
  8C1E978C, 8C1F12BC) : déjà tentées (docs/181, docs/184), non reprises.

## 3. Impasses et formes essayées

| Adresse | Écart | Formes essayées |
|---|---|---|
| 8C0931C0 | 12 | rotation : 16 ordres d'opérandes, champs relus, une seule locale, `nx`, pointeur, aides inline `float *` et `Vec3f *`, déclaration puis affectation |
| 8C15F3D0 | 585 | `id` déclaré premier, `id` réutilisé pour le côté, `short s` (397 octets mais extension en plus), aide à paramètre `side` |
| 8C1DEBB0 | 13 | compteur et indice en tête, avant `origin`, en bloc, dans le `for`, ordres inverses |
| 8C1ED880 | 26 | 72 combinaisons ordre × forme de la commande (`void *` initialisé, affecté, paramètre typé), 6 types de drapeaux |

## 4. Non tentées

- TWindowSubComCard `run_task` 8C1D2C04 (3 418) : trop gros pour l'usage restant ;
  `show_search_result_info` 8C1D49F4 est une near connue (docs/174).
- TBoss2DeRolLe constructeur 8C143A54 (2 596 réels, six classes filles) ; les petites fonctions de la
  liste sont des near connues (docs/182).
- TObjEnePanBARA constructeur (near connue, 21 octets, non reprise).
- TWindowKeyBoardSoft `update_cursor` 8C1DF814 (1 636) ; 8C1E0158 et 8C1E01F8 sont des near connues.

## 5. permute.py

| Adresse | Essais | Résultat |
|---|---|---|
| 8C15F3D0 | 2 593 (180 s) | 585 → 397 octets (`short s`), non retenu |
| 8C1ED880 | 1 895 (180 s) | 26 octets, sans gain |
| 8C1DEBB0 | 3 001 (157 s) | 13 octets, sans gain |
| 8C0931C0 | 2 605 (180 s) | 79 → 14 octets (masque déplacé, P8.1807, retenu) ; 12 ensuite à la main |

## 6. Patterns (docs/45)

- P8.1800 prédicat de cible choisi par l'étape : deux `if (!f()) break;` (prouvé, 8C0927F4).
- P8.1801 codes testés un à un : `switch` plutôt que `if … else if` (essai, 8C1DEBB0).
- P8.1802 écriture de drapeau après le calcul flottant de la branche (essai, 8C0931C0).
- P8.1803 rotation 2D : copies avant le premier produit (observé, non résolu).
- P8.1804 champ lu une fois par un prédicat inline : `long s = side;` (essai, 8C15F3D0).
- P8.1805 paramètre au deuxième rang des registres conservés (observé, non résolu).
- P8.1806 constantes hissées contre compteur et indice (observé, 8C1DEBB0).
- P8.1807 masque écrit après le calcul flottant (essai, permute.py, 8C0931C0).

Confirmation de P8.1203 (non modifié) : `auto_inline off` autour d'une near appelée par `jsr`.

## 7. Points à vérifier

- symbols/proofs.csv non mis à jour (consigne) : ajouter 8C0927F4 (`TObjEneMe1Canadin.cpp`).
- Champs nouveaux : Canadin +0x4B8 `beam_effect` (pointeur d'effet ; ancien `f_04B8`) ; PanBARA cible
  +0x3C pos ; `Sub418` +0x4 `member` (short), +0x78 `chain` (u16) ; `KeyboardLayout` +0x00/+0x01
  case de la touche de mode, +0x02 nombre, +0x0C liste de `KeyEntry` (8 octets : x, y, largeur, u16 u,
  u16 v).
- Classes d'effets 8C0CB834 (0x4C) et 8C0CBA04 (0x6C) nommées localement `CanadinEffLine` /
  `CanadinEffDischarge` : déjà prouvées dans `TObjEneMe1Canadin_EffDischarge.cpp`.
- `find_alternate_target` (near) est maintenant entre `#pragma auto_inline off/reset`.

## 8. Usage

Environ 200 appels d'outils ; compilations longues (fichiers de 1 900 à 4 800 lignes).

## 9. Vérifications finales

- `tools/run_proofs.sh` (worktree complet) : 1 315 fichiers, 0 échec, 0 erreur ; 13 935 fonctions
  recompilées identiques, 30 contre-preuves en échec attendu.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction (0 ouverte, 0 exception périmée).

## 10. Auto-contrôle (graine 2026)

20 éléments tirés parmi 36 (adresses `@sym`, `near`, `@addr`, `@confirms`, champs, patterns),
relus contre les fichiers, functions.csv, globals.csv et le désassemblage : **20/20 conformes**
(les `@sym` tirés sont aussi vérifiés par les relocations de `mw_compare.py`).
