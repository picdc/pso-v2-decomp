# Phase 74, lot 2 : TWindowKeyBoardBase, TItemWeapon, TObjEnePanarms, TObjEneSaver

Sous-agent du lot 2 (worktree `../wt/p74-2`, branche `phase74-units-2`). Compilateur `r3ide`, `-O4`.
Aucune unité complétée. Deux unités neuves ouvertes (`@unit-partial`).

## 1. Bilan par unité

| Unité | Avant | Après | Nouvelles | Fichier |
|---|---|---|---|---|
| `TWindowKeyBoardBase` (8C1E1490-8C1E3E50) | 52/65 | **57/65** | 5 | `tests/mwshc/units/TWindowKeyBoardBase.cpp` |
| `TItemWeapon` (8C0756F4-8C077B6C) | 54/58 | 54/58 | 0 | `tests/mwshc/units/TItemWeapon.cpp` (forme proche de 8C077880) |
| `TObjEnePanarms` (8C11ADA0-8C11D970) | 3/47 | **38/47** | 35 | `tests/mwshc/units/TObjEnePanarms.cpp` (neuf) |
| `TObjEneSaver` (8C0BC898-8C0BFBBC) | 4/39 | **25/39** | 21 | `tests/mwshc/units/TObjEneSaver.cpp` (neuf) |

Total : 61 fonctions nouvelles.

### TWindowKeyBoardBase

- Prouvées : `segment_store` 8C1E2138, `append_segment` 8C1E21E8, `segment_insert` 8C1E2284,
  `segment_remove` 8C1E2334, `input_char` 8C1E2B7C.
- Clés : écritures d'octets `*p++ = v` (P8.761) ; octet final `*p++ = 0` puis `0x50 - (p - base)`
  (P8.760) ; `long len = p[1]` ; locaux `char prev; char len;` sans initialisation (P8.766) ;
  `segment_remove` : premier octet lu avant l'avance (`char c = *p; p += len + 3; *p = c;`), `len += 3`
  réutilisé pour la place et la fin.
- `input_char` : retours anticipés, champ `ime_mode` (+0x6C) passé en `unsigned char` et comparé par
  `(unsigned char)ime_mode` (double `extu.b`, P8.762), `(long)c` pour le test de lettre majuscule
  (P8.763). Le champ n'a pas d'autre usage dans le fichier.
- Restent (8) : 8C1E1938, 8C1E1B68, 8C1E1E3C, 8C1E1F08, 8C1E1FD4, 8C1E23AC, 8C1E261C, 8C1E2A2C.

### TItemWeapon

- 8C077880 `add_segment` (576) : premier jet ajouté au fichier sans `@addr`. Prologue, tests, appels et
  boucle `for (i = 1; i != 2; i++)` identiques ; restent l'ordre des flottants sur la pile et
  l'affectation fr12-fr15 (444 octets d'écart).
- 8C076948, 8C076E50 (impasses de la phase 73) et 8C076A54 `fire_shot` (840) : non repris.

### TObjEnePanarms

- Base `TObjEnemy` (destructeur 8C0120F4), vtable 8C275594, fondu `TMaterialFadeAlpha` en +0x41C.
  Table d'états 8C31C5E8 : 14 × (entrée, mise à jour), pointeurs de méthode de 12 octets.
- Prouvées (35) : chargement, destructeur, destruction des particules, tâche, rendu, corps, changement
  d'état, test de séparation forcée, mort, coup, entrée/attente/saut, choix d'action, mort lente,
  attaques des bras 1 et 2 (préparation, entrée, mise à jour), pré-séparation (2), séparation,
  fusion (2), recombinaison (2), demi-tour (2).
- Le changement d'état 8C11B7A4 déplie `destroy_parts` ; dans ses appelants (`update_start`,
  `on_death`, mises à jour) il est déplié à son tour mais `destroy_parts` reste un appel : un seul
  niveau de dépliage, avec l'ordre des adresses comme ordre du fichier.
- `is_detached()` (état 7 ou 8 d'une moitié `TObjEnePanBARA`, +0x394) est une méthode inline ; le
  booléen matérialisé (`mov #1 ; cmp/eq #7 ; bt ; cmp/eq #8 ; bt ; mov #0`) correspond tel quel.
- Restent (9) : constructeur 8C11AEAC (816), `draw_shadow` 8C11B638 (270), `move_toward` 8C11B848
  (346), `place_between_halves` 8C11B9D8 (420), `path_has_floor` 8C11BBB8 (180),
  `floor_around_point` 8C11BC80 (232), `update_choose_action` 8C11C3D4 (1112), `update_dying`
  8C11CAE4 (260, garde d'initialisation d'un flottant statique 8C4E8E64/68), `update_split` 8C11D380
  (462). Non tentés, faute d'usage.

### TObjEneSaver

- Base `TObjEnemy`, vtable 8C271854, fondu `TMaterialFadeColorAlpha` en +0x3C0 (slots 4, 5, 8),
  trois traînées (+0x3DC..+0x3E4).
- Prouvées (21) : destructeur, libération, rappel de nœud, rotation bornée, paralysie, gel, repos,
  masquage, déplacement, attente de cible, apparition, attaque, coup manqué, coup reçu, recul avant
  et arrière, mort (2), niveau de dégâts, effet de dégâts (niveau déplié), traînée d'épée.
- `ai_move` et `ai_attack` : `default:` écrit en tête du `switch` (P7.33), cas dans l'ordre des blocs
  de l'image (P7.13) ; dans `ai_attack`, `case 0: default:` en tête puis `case 2` avant `case 1`.
- Restent (14) : constructeur 8C0BC898 (708), chargement 8C0BCD04 (450), tâche 8C0BD024 (358), rendu
  8C0BD234 (368), recherche de cible 8C0BD4CC (634), mise à jour 8C0BDA7C (394), poursuite 8C0BDF28
  (422), portée 8C0BE148 (262), coups 8C0BE3D4 (156), fente 8C0BE488 (926), 8C0BEA08 (596), saut
  8C0BED20 (722), `was_missed` 8C0BF11C (290), après un manqué 8C0BF2CC (382). Non tentés.

## 2. Impasses et formes essayées

- **8C1E2A2C** `commit_conversion` : l'image garde l'octet brut (`exts.b`) et refait `extu.w` à chaque
  usage (même écart que 8C1E1938) ; elle garde aussi un compteur mort `r1` incrémenté à chaque
  caractère. Essais : `unsigned short v`, indice `buf[i++]` (pire : 244 octets), boucle de longueur
  `while (*d) { d++; n++; }`. La forme de la phase 73 reste dans le fichier.
- **8C077880** : voir §1 (premier jet).
- Non repris : 8C1E1938, 8C1E1B68, 8C1E1E3C, 8C1E1F08, 8C1E1FD4, 8C1E23AC, 8C1E261C, 8C076948,
  8C076E50, 8C076A54 (formes de docs/176).

## 3. Patterns versés dans docs/45

P8.760 à P8.766 (plage réservée P8.760-P8.779), avec lignes d'index :

- P8.760 octet final `*p++ = 0` puis `p - base` (copie du pointeur).
- P8.761 octets écrits à la suite `*p++ = v` ; `long len = p[1]`.
- P8.762 double `extu.b` : `(unsigned char)` d'un champ `unsigned char`.
- P8.763 paramètre `unsigned short` comparé en signé : `(long)c`.
- P8.764 `switch` à retours : `if (a || b) { f(); return 1; } return 0;` ; `if (f()) { …; return 1; }
  return 0;`.
- P8.765 `!(x > 0)` d'un `short` : `cmp/pl`.
- P8.766 locaux sans initialisation : ordre des registres des affectations.

Confirmés sans nouvel identifiant : P7.33 et P7.13 (`default:` en tête, ordre des cas ;
`ai_move`, `ai_attack`, `ai_idle`), P8.686 (branche positive en premier : `update_turn`,
`enter_dying`), P8.683 (`return;` en fin de branche : `enter_state`), P8.420 (ordre du fichier).

## 4. permute.py

| Fonction | Essais | Résultat |
|---|---|---|
| 8C1E2138 | 3 000 (175 s) | 62 → 11 octets, sans correspondance ; la meilleure variante change la sémantique (`*p = 0` avant `p += n`) mais montrait la queue à revoir : la forme `*p++ = 0` (P8.760) a ensuite correspondu à la main |

## 5. Points à vérifier par l'agent principal

- Noms : méthodes à noms de travail (`TObjEnePanarms::enter_state`, `TObjEneSaver::ai_move`, …) pour
  les `TObjEnePanarms_*` / `TObjEneSaver_*` de `functions.csv` ; lignes `@confirms` ajoutées ;
  `symbols/proofs.csv` non mis à jour.
- Champs : `TWindowKeyBoardBase` +0x6C devient `unsigned char` (P8.762). `TObjEnePanarms` : vitesse de
  saut `Vec3f` +0x394, points de nœuds `Vec3f[5]` +0x3BC, centre +0x324, vie +0x330 (`short`),
  hauteur `stats` +0x184 (+0x10). `TObjEneSaver` : cible +0x334, vitesse +0x318, vie précédente
  +0x35A, index d'attaque +0x398 (`short`), mouvement `next_motion_speed` +0x108.
- Globales : `panarms_arm_a_values` 8C2912B0 / `nodes` 8C2912B8, `panarms_arm_b_values` 8C2912C0 /
  `nodes` 8C2912C8 (sens valeurs / nœuds déduit de l'ordre des arguments de `TParticleCtrl_create`) ;
  `delsaber_bp_movement` 8C47FEAC ; les trois tables de points 8C47FED0..D8 sont des globales
  distinctes (accès `mov.l @r0` sans déplacement).
- Classes de forme : `TObjEnePanBARA` (+0x330 vie, +0x394 état), `FadeColorAlpha` (slots 4, 5, 8)
  déclarées localement.

## 6. Usage

Environ 165 appels d'outils (dont ~40 pour les deux unités à finir), un lancement de permute.py.

## 7. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 61 nouvelles (`random.seed(2026)`), recompilées et comparées une à une, et
leur nom de rôle relu dans `functions.csv` : 20/20 `MATCH`, rôles concordants (destroy_parts,
update_hop, update_pre_split, update_damage_level, release_assets, state_flinch_back, destructeur
Panarms, on_hit, enter_turn, update_turn, update_merge_halves, update_arm_attack1, enter_recombine,
state_appear, ai_idle, enter_pre_split, update_recombine, update_arm_attack2_windup, enter_start,
input_char). `tools/run_proofs.sh` : 1 200 fichiers, 0 échec (11 054 fonctions identiques) ;
`check_proofs_symbols.py -v` : 0 contradiction.
