# 207 — Unités (phase 103), lot 3 : `near` du jeu restantes

_Sous-agent mwshc du lot 3 (`specs/102-cw-2/`), worktree `phase103-3`. 14 fichiers, 39 `near`.
Formes de la phase 102, puis recettes CodeWarrior, puis grosses `near`. 2026-12-04._

## Bilan

- **+8 fonctions** recompilées (`near` → `@addr`) sur 39 : 2 112 octets comparés (pool
  compris : 76 + 72 + 520 + 400 + 196 + 220 + 396 + 232).
- **Patterns** : P8.2120 à P8.2127 (8 nouveaux, tous prouvés).
- Toutes les autres preuves des unités touchées restent justes. `tools/run_proofs.sh` (worktree) :
  1 364 fichiers, 0 échec, 14 365 fonctions identiques, 30 contre-épreuves ;
  `check_proofs_symbols.py -v` : 0 contradiction.
- Point notable : quatre `near` « jamais reprises » de 180 à 320 octets sont tombées d'une seule
  forme (ordre d'une instruction, ternaire en if, `while (e[++i] …)`). Une grosse `near` de taille
  juste vaut d'être relue sur la structure avant les registres.

## Par fichier

| Fichier | `near` du lot | Levées | Reste |
|---|---:|---:|---:|
| `TNpcPlayer.cpp` | 7 | 2 (8C10F630, 8C111048) | 5 |
| `TCMCharacter.cpp` | 6 | 2 (8C09BC58, 8C09BF70) | 4 |
| `TBoss4Type1.cpp` | 5 | 2 (8C1B53A8, 8C1B5074) | 3 |
| `TBoss3VoloptCore.cpp` | 4 | 1 (8C13A18C) | 3 |
| `TLockOnCursor.cpp` | 1 | 1 (8C0D9708) | 0 |
| `TObjEneBalClawClaw.cpp` | 3 | 0 | 3 |
| `TObjEneDubchik.cpp` | 2 | 0 | 2 |
| `TObjEneMe1Canadin.cpp` | 2 | 0 | 2 |
| `TObjEneBm3FlyNest.cpp` | 2 | 0 | 2 |
| `TPhotonLine.cpp` | 1 | 0 | 1 |
| `TObjEneSaver.cpp` | 1 | 0 | 1 |
| `TObjEnePanBARA.cpp` | 1 | 0 | 1 |
| `TObjEneRe4Bit.cpp` | 1 | 0 | 1 |
| `action_palette.cpp` | 1 | 0 | 1 |
| **Total** | **39** | **8** | **31** |

## Tableau des `near` (écart mesuré avant / après)

Écart = octets différents donnés par `tools/mw_compare.py` (relocations masquées). « — » : pas de
forme nouvelle essayée dans ce lot (impasse confirmée deux fois ou plus avant).

| Adresse | Fonction | Avant | Après | Forme essayée |
|---|---|---:|---:|---|
| 8C09BC58 | `chara_making_set_preview_motion` | 62 | **0** | `(void)c;` dans le second retour (P8.2045) : 9 ; `k` déclaré en tête (CW18) : 0 |
| 8C09BF70 | `chara_proportion_cell_models` | 63 | **0** | ternaire à branches égales (P8.2120) |
| 8C1B53A8 | `adjust_camera_near_points` | 318 | **0** | `r = facteur + 50` en tête du corps (P8.2121) |
| 8C1B5074 | `choose_attack` | 298 | **0** | `(void)a;` après l'affectation du else (P8.2122) |
| 8C13A18C | `volopt_shuffle_monitor_order` | 79 | **0** | `long t` (25), puis `order[n++] = i` (P8.2123) |
| 8C10F630 | `npc_target_list_partition` | 187 | **0** | `while (e[++i].dist < pivot);` (P8.2124) |
| 8C0D9708 | `LockOn_select_targets_from_candidates` | 217 | **0** | ternaires 2/1 en if/else (79, P8.2125), `l2 = &e->list2` (29, puis 0, P8.2126) |
| 8C111048 | `npc_players_send_stop_at_6x3E` | 183 | **0** | `moving = 0; if (…) moving = 1;` (P8.2127) |
| 8C09CA88 | `chara_model_cache_request` | 37 | 37 | aides inline sur le `e` externe par référence (37 à 57), `afs` déclaré en tête (4 ordres), permute.py 3 000 essais |
| 8C09B4FC | `cm_character_parts_reset` | 122 | 122 | ordres de `y`, `i` en tête, `y` déclaré avant `z` : aucun effet (piles sp+8/sp+16 inversées) |
| 8C1B4324 | `draw_model` | 268 | 268 | case 5 avec `i` et `k = i - 2` : début juste mais 332 (décalage 0x430 hissé au lieu de 0x3E8) ; permute.py 3 001 essais : 241 (forme non retenue) |
| 8C1B4E78 | `add_radar_markers` | 46 | 46 | `Vec3f p = pos;`, blocs séparés (61), `i != 2` (51), `p` hors boucle (46) |
| 8C1B5A54 | `update_move_stand_pos` | 38 | 38 | `from` en ligne dans l'appel puis relu (387, 411) |
| 8C110E3C | `TNpcPlayer_set_mode` | 204 | 204 | `case 16` sans default (211 à 214), `if (m > 8) … else switch` (210 à 212) |
| 8C13B8C8 | `volopt_core_sector_slot` | 192 | 192 | `&=` à part, `% 10922`, masque `static const`, aide inline, masque en locale : extu.w toujours |
| 8C05A9F8 | `enemy_compute_step_slide_wall` | 405 | 405 | `Vec3f t` en tête ou avant le compteur : trame 40 inchangée |
| 8C0CDCF0 | `__ct__14TObjEneDubchik` | 591 | 591 | `entry_param6 = 0; if (…) = 1` (744), texlist par défaut puis if (628, 732) |
| 8C126A18 | `TObjEneBalClawBody_set_form` | 8 | 8 | champ de bits (pire), résultat du `&` en locale (8) |
| 8C11133C | `TNpcPlayer_send_attack` | 2 | 2 | — |
| 8C10ECC4 | `npc_ctrl_update_low_hp_flags` | 8 | 8 | — (même famille que 8C10DB58 : rapport PM, fr1/fr2) |
| 8C10DB58 | `TNpcPlayer_choose_attack` | 24 | 24 | — |
| 8C10FCD4 | `npc_find_detour` | 131 | 131 | — (taille juste, registres flottants) |
| 8C09BB50 | `state_update_parts` | 11 | 11 | — |
| 8C09C04C | `chara_proportion_blend_vertices` | 561 | 561 | — (code plus court de 16 octets) |
| 8C1383A0 | `__ct__12TBoss3VoloptFPv` | 7 | 7 | — |
| 8C13B130 | `state_ram_player` | 19 | 19 | — |
| 8C124EC4 | `__ct__18TObjEneBalClawBody` | 486 | 486 | — (`this` en pile) |
| 8C1254F0 | `select_phase` (BalClaw) | 838 | 838 | — |
| 8C0CE0CC | `TObjEneDubchik_load_assets` | 5 | 5 | — |
| 8C0931C0 | `state_chase` (Canadin) | 12 | 12 | — (P8.1803) |
| 8C093D80 | `state_strafe` (Canadin) | 6 | 6 | — (temporaires de constantes) |
| 8C057FDC | `__ct__17TObjEneBm3FlyNest` | 28 | 28 | — |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 | 5 | — |
| 8C0BC898 | `__ct__12TObjEneSaver` | 34 | 34 | — |
| 8C15F3D0 | `update_wait` (PanBARA) | 585 | 585 | — |
| 8C0C901C | `init_enemy_params` (Re4Sorcerer) | 21 | 21 | — |
| 8C1ACF0C | `action_palette_entry_can_use_now` | 386 | 386 | — (pools après chaque `bra`) |

Les dix `near` essayées sans gain ont une ligne « Phase 103 » ajoutée à leur commentaire ; les
commentaires des huit fonctions levées décrivent la forme retenue. Ces ajouts (commentaires seuls)
suivent la passe complète de `run_proofs.sh` ; les sept fichiers touchés ont été recompilés après
coup (toutes leurs preuves justes).

## Bilan forme par forme

| Forme | Essais | Gains |
|---|---:|---:|
| `{ (void)v; return; }` (P8.2045) et sa variante après une affectation (P8.2122) | 3 | 2 |
| CW18 (ordre des déclarations) | 7 | 1 (en second, après P8.2045) |
| Ternaire réécrit (en if/else ou défaut + if) | 5 | 3 (P8.2125, P8.2127 ; P8.2120 à l'inverse) |
| Ordre des instructions dans une boucle | 3 | 2 (P8.2121, P8.2124) |
| Type réel d'une locale (`long t`) et `n++` en indice | 3 | 1 |
| Pointeur local sur une sous-structure | 2 | 1 |
| Affectation dans les deux branches (P8.2043) | 2 | 0 |
| permute.py 3 min | 2 | 0 |

## Impasses

- **Rapport PM** (8C10ECC4, 8C10DB58) : l'image lit le numérateur d'abord et le garde en fr1 ;
  mwshc lit le diviseur d'abord (sous-expression commune avec le test `!= 0`).
- **Masque 0xFFFF par `and`** (8C13B8C8) : mwshc le convertit toujours en `extu.w`.
- **Temporaires de pile** (8C05A9F8, 8C09B4FC) : places des copies inversées ou partagées entre deux
  instances d'une aide inline ; ni l'ordre ni la portée des déclarations n'y changent rien.
- **Pools après chaque `bra`** (8C1ACF0C) : déclencheur inconnu.
- **Constante hissée** (8C1B4324) : l'image hisse le décalage 0x3E8 (`anim_frame`), mwshc 0x430.

## Points à vérifier par l'agent principal

- `proofs.csv` : +8 lignes (8C09BC58, 8C09BF70, 8C1B53A8, 8C1B5074, 8C13A18C, 8C10F630, 8C0D9708,
  8C111048), non ajoutées ici.
- Écritures mortes signalées par un commentaire : `(void)c;` (8C09BC58), `(void)a;` (8C1B5074),
  ternaire `cell >= 0 ? cell : cell` (8C09BF70, sans effet sémantique).
- `lockon_candidate_mode` (aide inline, deux ternaires réécrits en if/else) : même sens.

## Usage

~0,6 M jetons (estimation), ~150 appels d'outils, ~1 h 30.

## Auto-contrôle (graine 2026)

20 lignes du tableau des `near` tirées au hasard (`random.seed(2026)`, `random.sample`), chacune
recompilée (`mw_compare.py`, la `near` seule passée en `@addr` pour les autres) : **20/20
conformes** (4 `MATCH` attendus, 16 écarts identiques à la colonne « Après » : 8C111048, 8C10DB58,
8C168A54, 8C15F3D0, 8C0D9708, 8C13B8C8, 8C0CE0CC, 8C10ECC4, 8C0931C0, 8C126A18, 8C110E3C, 8C13B130,
8C11133C, 8C1254F0, 8C05A9F8, 8C1383A0, 8C057FDC, 8C1ACF0C, 8C09BC58, 8C1B53A8).
