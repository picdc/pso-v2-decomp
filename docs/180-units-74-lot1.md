# Phase 77, lot 1 : TBoss4Type3 (neuve) et TQuestVmDownLoadServer (suite)

Spec : `specs/076-units-92/`. Worktree `../wt/p77-1` (branche `phase77-units-1`).
Compilateur : `r3ide`, `-O4`. Aucun script Ghidra.

## Bilan

| Unité | Avant | Après | Nouvelles preuves | Gardées en `near` | Non tentées |
| --- | --- | --- | --- | --- | --- |
| TBoss4Type3 (8C1B6B94-8C1BB638) | 21/109 | 105/109 | 84 | 3 | 1 |
| TQuestVmDownLoadServer (8C22C354-8C22EFEC) | 51/70 | 56/70 | 5 | 0 | 10 |

Total : 89 fonctions prouvées (`@addr`). `tools/run_proofs.sh` : 1 218 fichiers, 0 échec
(11 770 fonctions identiques à l'octet dans ce worktree). `check_proofs_symbols.py -v` : 0
contradiction (il lit `symbols/proofs.csv`, non mis à jour ici).

## TBoss4Type3

Fichier créé : `tests/mwshc/units/TBoss4Type3.cpp` (`@unit-partial`, 84 `@confirms`).

L'unité contient trois groupes de code, dans l'ordre des adresses :

- **États de `TBoss4DarkFalz`** (8C1B6B94-8C1B76F8) : 30 fonctions (entrées, décisions du
  meneur, mises à jour de la table 8C332B50). Le pool de chaînes de l'unité (8C332EA8) commence
  par les 16 noms d'états ; `"dark1.adx"` est à +0x91. Le tableau `darkfalz_state_names[16]` placé
  en tête du fichier redonne ce déplacement (P1.7).
- **`TObjBs4CutAtk`** : constructeur 8C1B775C et `run_task` 8C1B781C (coup de slot 25 aux joueurs
  dont l'angle autour de (10000, z) tombe dans un secteur de 0x71C, six images).
- **`TBoss4Type3`** : 52 fonctions (destructeur, mort, rendu, animation, actions 6x19, radar,
  capture, dix-sept états). Encodage des actions sur 32 bits : action (5 bits), main précédente et
  courante (5 + 5), secteur précédent et courant (4 + 4), cible (4), joueur capturé (4).
  Trois aides inline : `send_action_to(a, slot, facing)`, `send_action(a)` (champs courants deux
  fois) et `send_action_target(a, cible)`.

Formes notables (voir docs/45) :

- `player_id = target_player_id = 0xFFFF;` (P8.594 confirmé) dans `host_bura`, `update_libera`,
  `host_wait_next` : constante chargée avant le déplacement du champ.
- `set_action` déclaré `inline` (déplié dans `recv_actions_6x19` et les fins d'états, copie hors
  ligne gardée).
- Branches dans l'ordre de l'image : souvent la condition inverse en premier (`player_id != 0xFFFF`,
  `entity_flags & 0x800`, `left_hand_slot != 17`).
- Locales dans l'ordre inverse de la pile : la dernière déclarée est la plus basse (`s, t, d` dans
  `transfer_damage_to_captured` ; `b, a` puis tableau `seg[2]` pour `update_cut_attack`).
- `long hard = 0; if (difficulty) hard = 1;` pour `bt.s ; mov #0 ; mov #1` (P8.282).

### Impasses

- **8C1B84D8 `draw`** (43 octets) : la base de la table d'animation (+8) est chargée avant les
  mouvements (+0x430) dans l'image. Essais : locale pour le mouvement, locale pour la ligne de
  table ; `permute.py` (2 841 essais, 3 min) : 43 → 43. Même impasse que `draw_model` de
  `TBoss4Type1`.
- **8C1B7F50 `run_task`** (61 octets) : appel de `MotionPointTable::fill` (P8.988). Essais :
  locales `dat_model` / mouvement, fonction placée à son adresse, aides inline pour le centre et
  les collisions ; `permute.py` (2 430 essais) : 61 → 61.
- **8C1BA168 `update_homing_attack`** (~850 octets) : l'image garde 0xFFFF en r9 et a 24 octets de
  pile ; mwshc empile r8 et prend 32 octets. Essais : sans locales `id` et `t`, branches dans l'ordre
  de l'image, `1 > n`, création en `if ((*e = …) != 0)` ; `permute.py` (2 651 essais) : 339 octets,
  mais seulement par des formes qui changent le sens (`short id` comparé à 0xFFFF), donc sans valeur.
- **Non tenté** : constructeur 8C1B798C (824 octets).

## TQuestVmDownLoadServer

Fichier modifié : `tests/mwshc/units/TQuestVmDownLoadServer.cpp` (5 `@confirms` ajoutés). Champ
`drive_ok[8]` (+0x34) à la place du bourrage ; classes `TAdQuestVM` (0x108), `TAdTitle` (0xAC),
`TAdBack` (0x40) déclarées pour les `new`.

Nouvelles preuves : `compute_file_sizes` 8C22DDF0 (P8.986), `update` 8C22DEBC (disque prêt en
premier, `if (free < 0) return;`), `open_drive_select` 8C22DFC0 (`switch (drive_problem)`),
`open_drive_select_direct` 8C22E104 (P8.987), `handle_save_confirm` 8C22E32C.

Impasses connues (docs/179) non reprises : 8C22C74C, 8C22CD70, 8C22CE04, 8C22D9CC.
Toujours non tentées : 8C22CA04, 8C22CB5C, 8C22D3E4, 8C22D620, 8C22DBDC, 8C22E230 (menu oui/non
avec un flottant 251.0 écrit en deux demi-mots), 8C22E45C, 8C22E558, 8C22E760, 8C22E990.

## permute.py

| Adresse | Départ | Meilleur | Essais | Résultat |
| --- | --- | --- | --- | --- |
| 8C1B8EC4 `update_8C1B8EC4` | 27 | 5 | 3 002 | indice (calcul de `t` avant `c[i]`), puis preuve à la main (P8.984) |
| 8C1B84D8 `draw` | 43 | 43 | 2 841 | aucun gain |
| 8C1B94FC `host_wait_next` | 0 | 0 | 0 | déjà prouvée entre-temps |
| 8C1B7F50 `run_task` | 61 | 61 | 2 430 | aucun gain |
| 8C1BA168 `update_homing_attack` | ~850 | 339 | 2 651 | formes qui changent le sens : rejetées |

## Patterns versés dans docs/45

P8.980 à P8.988 (plage réservée P8.980-P8.999), avec leurs lignes d'index :
P8.980 `return;` en fin de branche `then` ; P8.981 aide inline à paramètre `u16` ; P8.982
`if ((*p = f()) != 0)` ; P8.983 tableau `Vec3f seg[2]` ; P8.984 deux compteurs déclarés ensemble ;
P8.985 adresse au milieu d'une table ; P8.986 erreur après le chemin normal ; P8.987 `new` dans
une aide inline ; P8.988 argument en pile (observé, non résolu).

## Points à vérifier par l'agent principal

- `hud_hide_for_event` (8C1ADF7C) est déclaré ici avec un paramètre (`this` passé dans le délai
  du `jsr` de `enter_intro_demo`) ; `units/TBoss4DarkFalz.cpp` le déclare `(void)`. Les deux
  correspondent (la fonction ne lit pas r4) ; à garder en tête pour `proof-signatures`.
- `@sym` ajoutés pour des adresses de données sans nom dans `globals.csv` : 8C332E9C, 8C333630,
  8C333658, 8C333664, 8C333670, 8C33367C, 8C33368C, 8C333698, 8C3336A4, 8C3336B0 (morceaux de
  `TBoss4Type3_camera_position_table`), 8C332F50 (nom de `TObjBs4CutAtk`).
- Le stub 8C1AE70C (`TBoss4DarkFalz_force_advance_stub`) est appelé comme méthode `long
  force_advance()` (r4 = `this`, résultat testé).
- `symbols/proofs.csv` non mis à jour (consigne).

## Auto-contrôle (graine 2026)

20 preuves tirées parmi les 89 (`random.seed(2026)`), chacune relue : compilée identique à
l'octet (`mw_compare.py`) et nom de méthode présent dans le nom de `functions.csv` à la même
adresse (8C1B70B0, 8C1B8834, 8C1B9D70, 8C1B9DF0, 8C1BB418, 8C1B7004, 8C1B76C8, 8C1BAA50, 8C1BB174,
8C1BA750, 8C1B9390, 8C1BA5C4, 8C1BA538, 8C1B9B18, 8C1BAA1C, 8C1B9604, 8C1B775C, 8C1B6B94,
8C1BB014, 8C1B6E78). Résultat : **20/20**.
