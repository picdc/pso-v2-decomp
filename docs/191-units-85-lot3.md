# Phase 88, lot 3 : TLockOnCursor, TObjEneRe2Flower, TPlayerBattleCtrl

Point d'étape : lot arrêté par économie d'usage. Trois unités sur six avancent. TObjEneMe3Shinowa,
TObjEneBm5Wolf et TTecCtrl ne sont pas tentées (fonctions de 700 à 1 900 octets).

## Bilan

| Unité | Avant | Après | Octets prouvés (tailles functions.csv) |
|---|---|---|---|
| `TLockOnCursor` | 22/36 | 29/36 | 2 668 |
| `TObjEneRe2Flower` | 30/38 | 35/38 | 2 226 |
| `TPlayerBattleCtrl` | 61/72 | 62/72 | 390 |
| `TObjEneMe3Shinowa` | 72/78 | 72/78 | non tentée |
| `TObjEneBm5Wolf` | 32/41 | 32/41 | non tentée |
| `TTecCtrl` | 8/11 | 8/11 | non tentée |

+13 fonctions, 5 284 octets. Aucune unité complétée. Deux quasi-correspondances nouvelles.

## TLockOnCursor (8C0D8FA4-8C0DB228)

Prouvées (7) :

- 8C0DA48C `lockon_candidates_partition` : partition de Hoare sur `dist`, pivot `c[hi]`. Échanges
  par une vue `{long, long}` (P8.1700). Rend l'indice.
- 8C0DA204 `lockon_candidates_quicksort` : récursion simple, `#pragma inline_depth(3)` et retour
  anticipé (P8.1701). La profondeur 4 du fichier est remise après.
- 8C0DA808 `LockOn_target_in_angle_cone` et 8C0DA958 `LockOn_target_in_direction_cone` : cônes
  par `njInnerProduct`. Le premier tableau déclaré est le plus haut en pile.
- 8C0DAABC constructeur de `TMainCursor` (`this` en pile, P3.5). Couleur copiée de
  `action_marker_colors[k]` ou `[4]`. Le test du drapeau passe par une aide inline (`subc`).
- 8C0DAE20 `TMainCursor_draw_target_marker` : trois branches à 0x2AAA, 0x7FFF et 0xD554. Il sauve et
  restaure le matériau et les attributs constants.
- 8C0DAFF4 `TMainCursor_check_action_usable` : égalité de `LockOnRef` par aides inline. Le
  pointeur `&tg->action` est gardé (P8.1323). Le `switch` a 8 cas (P8.1702).

Quasi-correspondance :

- 8C0D9708 `LockOn_select_targets_from_candidates` : 400 octets contre 396, 217 octets d'écart.
  Les registres sont décalés d'un rang : `c` en r14 au lieu de r9. Essais : ordres de déclaration,
  copies des paramètres en locales, aide inline du mode, `if (sel_id != 0xFFFF)` d'abord (gain de
  82 octets). `permute.py` (2 × 3 min) : 220 puis 181 octets.

Impasse :

- 8C0D8FA4 constructeur de `TLockOnCursor` : 480 octets contre 348, non retenu. L'image range le
  sous-objet +0x28 (compte, pointeur, `LockOnSlot[4]`) dans un pointeur en pile, `@(4,r15)`.
  Formes essayées : membre à constructeur inline, puis ce membre en base ; `inline_depth(4)`
  (sans lui, le bloc est appelé). Les membres +0x430..+0x468 (deux initialisations de suite des
  `LockOnRef`) ne sont pas réglés.

Non tentées : 8C0D98CC (1 150), 8C0DA570 (576). Les quasi-correspondances connues 8C0D91E8,
8C0DA074 et 8C0DA538 ne sont pas reprises.

## TObjEneRe2Flower (8C05CC54-8C05EFB4)

Prouvées (5) :

- 8C05EB1C constructeur de `TObjEneRe2Flower_Bomb`. Base `TObjEneDD_Damage(src, src)`
  (8C0F37C4). Rayon de sphère `flt_8C290140[2]` ; vitesses `sin/cos × 4` et `× 7`. La classe
  dérive maintenant de `TObjEneDD_Damage`, et `shadow` est un `Vec3f` (le rendu 8C05EFB4 passe
  `&shadow`).
- 8C05ED1C `TObjEneRe2Flower_Bomb::run_task` : chute, `csnVector`, sol par `csnVecterUnder` et
  frappe. `on_bomb_finished` reste un `jsr` grâce à `#pragma dont_inline` (P8.1703).
- 8C05D96C `state_shoot_bomb` : bombe par `new`, ou `TTecMegid_create` en Ultimate
  (`re2_flower_bp_movement->+0x18`). Les cas vides 1 et 2 forment la table (P8.170).
- 8C05DBC0 `state_melee_attack` : `switch` sur le compteur (P8.1704). Virtuels de la cible
  +0x60, +0x68 et +0x74 (`vt022`, `vt024`, `vt027`).
- 8C05E400 `state_burst` : teinte qui va et vient, rotation par paliers, décrément relu (P8.1705).

Champs ajoutés : `entity_id` +0x20, `motion_frame` +0xF8, `motion_speed` +0x100, `burst_tint`
+0x3F4, `charge_pos` +0x404, `melee_end_count` +0x434 et `burst_spin` +0x43C.

Restes : 8C05CD44 constructeur (562) et 8C05E738 rendu (568), non tentés. 8C05D6A8 (562) n'est pas
tenté non plus : il vise la cible par `atan2f` (risque P8.885).

## TPlayerBattleCtrl (8C24CF9C-8C25016C)

- 8C24CFF4 `TObjHotEyeLine::run_task` : prouvée (P8.1707). Le bloc manette est lu à plat par une
  seconde déclaration à l'adresse 8C42D6A0 (`hot_eye_pad`, `+0x28`), car le type `pad_system` du
  fichier est différent.
- 8C24D2AC `TObjHotEyeLine::update` : quasi-correspondance. La taille est exacte (592 octets) ;
  l'écart vient des registres du tri par sélection (73 octets). Le tri compare `hits[n]` à
  lui-même, un défaut de la source d'origine (P8.1706). `permute.py` (3 min) : 70 octets.

Non tentées : 8C24F1F8, 8C24E8E0, 8C24DBC4, 8C24DFE0, ainsi que `mode_init` et
`battle_show_score_and_start` (pool de chaînes, docs/190).

## Patterns versés (docs/45)

P8.1700 à P8.1707 : vue `{long, long}` pour échanger ; tri rapide sous `inline_depth(3)` ; dernier
cas d'un `switch` distinct du défaut ; `dont_inline` autour d'un appelant ; `switch` sur un
compteur ; décrément relu ; tri qui compare un élément à lui-même ; ordre de deux pointeurs de
joueur.

## permute.py

| Adresse | Départ | Meilleur | Essais |
|---|---|---|---|
| 8C0D9708 (première forme) | — | 220 octets | 3 001 |
| 8C0D9708 (forme finale) | — | 181 octets | 3 001 |
| 8C24D2AC | 73 octets | 70 octets | 3 001 |

Aucune correspondance, aucune sous pragma.

## Points à vérifier

- `@confirms` ajoutés : TLockOnCursor (7), TObjEneRe2Flower (5), TPlayerBattleCtrl (1).
  `symbols/proofs.csv` n'est pas mis à jour.
- Symboles nommés par `@addr` : `__ct__11TMainCursorFP7TObjectUssssf`,
  `__ct__21TObjEneRe2Flower_BombFP16TObjEneRe2FlowerP5Vec3fl`,
  `run_task__21TObjEneRe2Flower_BombFv` et `run_task__14TObjHotEyeLineFv`. Les autres sont des
  méthodes ou fonctions C déjà nommées.
- Noms locaux de globales (`@sym`) : `flt_8C290140`, `re2flower_bomb_name` 8C2FF290,
  `re2flower_burst_attack` 8C290108, `main_cursor_name` 8C312D8C, `hot_eye_hit_color` 8C34793C
  et `hot_eye_pad` (8C42D6A0, alias de `pad_system`).
- Le rendu de la bombe 8C05EFB4 a été retouché (`&shadow`) ; il correspond toujours.
- `tools/run_proofs.sh` : 1 305 fichiers, 0 échec. `check_proofs_symbols.py -v` : 0 contradiction.

## Auto-contrôle (graine 2026)

23 éléments : 13 fonctions prouvées, 2 quasi-correspondances et 8 patterns. On en tire 20, que
l'on relit contre le code : MATCH dans mw_compare, `// near` sans `@addr`, section et ligne
d'index dans docs/45 avec l'adresse dans le fichier cité. Résultat : 20/20.
