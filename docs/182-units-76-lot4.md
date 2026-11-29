# Phase 79, lot 4 : suites de TObjWarpBoss_8C1E7C88 et TWindowDD

Sous-agent du lot 4 (spec `specs/078-units-96/`). Fonctions jamais tentées des deux unités.
Fichiers : `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp`, `tests/mwshc/units/TWindowDD.cpp`.

## Bilan

| Unité | Avant | Après | Nouvelles |
| --- | --- | --- | --- |
| `TObjWarpBoss_8C1E7C88` | 225/283 | **255/283** | 30 |
| `TWindowDD` | 68/92 | **69/92** | 1 |

Toutes à l'octet (mw_compare). Aucune fonction déjà prouvée n'est recopiée.
`symbols/proofs.csv` non modifié (consigne).

### TObjWarpBoss_8C1E7C88 (30)

- TObjWarpBoss : `update_warp_permission` (8C1E86E4), `state_party_warp` (8C1E8B04).
- Répartiteur : `player_phase_dispatch` (8C1E92F4), en fin de fichier sous `inline_depth(0)`.
- Marche et course : `walk_handle_input`, `send_walk_6x40`, `walk_update`,
  `compute_walk_velocity`, `run_handle_input`, `send_run_6x42`, `run_update`.
- Attaques : `attack_update_weapon_type8`, `get_pressed_special_attack_slot`,
  `send_attack_hits_6x46`, `sub6x46_handler`, `attack_spawn_flash_effects`,
  `attack2_handle_input`.
- Techniques : `tech_cast_conditions_met` (8C1ECE98, remise à sa place d'adresse ; 8C1ED378 garde
  son `jsr`), `can_cast_technique`, `cast_technique_send_6x48`.
- Coups et mort : `sub6x4B_handler`, `send_major_hit_6x4C`, `sub6x4C_handler`,
  `die_and_send_6x89_6x4D`, `sub6x4E_handler`, `npc_motion_reset_callback`.
- Réanimation, états, téléportation : `revive_local_update`, `revive_remote_update`,
  `sub6x52_handler`, `sub6x55_handler`, `warp_update`.

### TWindowDD (1)

- `word_select_append_capitalized_word` (8C20BEBC). `text_count_chars_since_newline` est placé
  sous `#pragma auto_inline off` pour garder son `jsr` (P8.1203).

## Réglages qui ont compté

- Pragmas d'inlining locaux : `inline_depth(0)` autour du répartiteur (P8.1200) ; `inline_depth(1)`
  pour 8C1EB2E0, `inline_depth(2)` pour 8C1EBCCC (P8.1201). Le fichier revient à `inline_depth(8)`.
- Accesseurs inline `Attack::get_flags()` et `Attack::targets()` : adresse de sous-champ en deux
  additions (P8.1202).
- `else return;` dans la branche courte : `bra` morts (P7.45) dans 8C1E9B98.
- Constructeurs de message : champs remis à zéro dans l'ordre inverse (`z = 0; x = 0;`) ; deux
  `char` locaux déclarés dans l'ordre inverse des adresses (8C1ED0A8, P8.406).
- `if ((f -= 1.0f) < 0.0f)` (P8.1204) ; `float s = p->f_564;` avant `njSin` (P8.1205) ; fin
  d'aide `if (x < 0) return 0; return 1;` (P8.1206).
- Paramètre de rappel `void *arg` converti dans le corps (P2.17) : 8C1EFB2C. L'appel de
  8C1EFAD8 passe par `(PlayerFn)`.
- Ternaire à constante en tête `f_190 <= 0 ? 1 : all_players_in_range()` (P8.840) ; `case -1` écrit
  en dernier (ordre des blocs).
- Champs ajoutés (décalages vus dans le code) : TObjPlayer `f_332`, `f_3BC`, `f_3CC`, `f_564`
  (devenu `float`), `f_5D8`, `f_5DC`, `f_5E0`, `f_766`, `f_76C`, `f_784` (`IdList10`), `name_7E4`,
  `f_BC4`, `f_BCC` ; virtuelles `v65..v78` (slots 76 et 78 typés) ; TObjWarpBoss `names`
  +0x114, `in_range` +0x174, `count` +0x184, `in_range_count` +0x188, `any_on_floor` +0x18C,
  `f_190`, `f_1A0`.
- Patterns nouveaux : **P8.1200 à P8.1206** (docs/45).

## Impasses (formes essayées)

| Adresse | Fonction | Écart | Formes essayées |
| --- | --- | --- | --- |
| 8C1E978C | `sub6x3E_handler` | `tst ; bf corps ; bra fin ; nop` contre `bt fin` | `&& ... return`, `if (a) { if (b) return; }`, `if (!(a && b)) {corps}`, `else return`, `goto`, then vide ; toutes donnent `bt fin` |
| 8C1EC02C | `attack2_enter` | 189 octets | l'image relit `lit(0x754)` à chaque usage, notre mwshc le garde dans r13 après dépliage de 8C1EB9B0 ; `permute.py` sans gain |
| 8C1EC4B8 | `attack3_enter` | non compilée | même corps que 8C1EC02C (paramètres 2, 2), même cause |
| 8C1EF9DC | `Player_state_enter_dead_A` | 146 à 411 octets | 8C1EF724 déplié mais son appel à 8C1EF790 reste `jsr` dans l'image ; `inline_depth(8)` et `(2)` déplient tout, `(1)` sort `is_local` hors ligne (P8.1201, limite) |
| 8C1F12BC | `Player_state_enter_dead_B` | non compilée | déplie 8C1EF9DC : même limite |
| 8C1F105C | `set_position_enter` | 25 octets | ordonnancement du littéral `0x320` après dépliage de 8C1E9A24 ; corps écrit en clair : même écart ; `permute.py` sans gain |
| 8C1E8C1C | `state_single_warp` | non tentée | `f_112` u16 en `shlr ; shll` sans `extu` : même cause que l'impasse 8C1E9090 |

Non tentées (grosses ou dépendantes) : 8C1E7C88, 8C1E7DF8, 8C1E8218, 8C1E8328, 8C1E8890,
8C1E8D0C, 8C1EB5B0, 8C1EC764 (deux messages, boucle de cibles), 8C1EC938, 8C1ECAC0, 8C1ECC64,
8C1ED190, 8C1ED718, 8C1ED880, 8C1EDAD8, 8C1EDC54 ; TWindowDD : `resolve_selection_jp/en/es/de/fr`
(les quatre de 606 octets ont le même code, tables de sauts à part : bon candidat pour la suite),
`TWindowDD_ctor`, `run_task`, `open_list`, `return_to_parent_list`, `data_load`, `append_word`,
`build_text_*`, `TWindowDD_WS_Func_render`. Impasses `near` connues (docs/181) non reprises.

## permute.py

- 8C1EC02C (`attack2_enter`) : 189 octets, inchangé après 3 001 essais (176 s).
- 8C1F105C (`set_position_enter`) : 25 octets, inchangé après 2 793 essais (180 s).

## Points à vérifier par l'agent principal

- P8.1202 pourrait lever l'impasse P8.1085 (8C1EAADC, 8C1EBDB4) : non retenté (consigne).
- `@sym` locaux sans nom de functions.csv/globals.csv : `warp_boss_model_8C4F3C4C`,
  `warp_boss_motion_8C4F3C54`, `__ct__7IdEntryFv` pour 8C01EF30 (`entity_id_pair_ctor`),
  `TLightFlash::__ct` (8C0B66F8). check_proofs_symbols : 0 contradiction.
- Signatures vues par le code : `npc_motion_reset_callback(void *)` (rappel, P2.17) ;
  `TObjPlayer_get_equipped_item` reçoit `p + 0xBCC` (pas le joueur) ; `angle_smooth_step` second
  paramètre `u16` ; `player_reset_motion_speed_scale` rend un flottant ; `local_player_if_within_dist_xz`
  reçoit `this` en r4 dans 8C1E8B04 (r4 non rechargé).
- TObjPlayer +0x564 est un `float` (vitesse de marche), +0x784 une `IdList10` (copie de
  `attack + 0x30`), +0x7E4 le nom du personnage (copié par `__strcpy` dans TObjWarpBoss +0x114).
- Les numéros de phase de 8C1E92F4 : 16 `animation_state`, 18 `revive`, 17 sans gestionnaire.
- Dumps patchés : aucun nom ni type n'en vient.

## Contrôles

- `tools/mw_compare.py` : TObjWarpBoss 189/189, TWindowDD 61/61.
- `python3 tools/check_proofs_symbols.py -v` : 12 609 fonctions prouvées, 0 contradiction.
- `tools/run_proofs.sh` complet depuis le worktree : 1 226 fichiers, 0 échec, 0 erreur, 12 644 fonctions recompilées.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 31 nouvelles (`random.seed(2026)`), relues contre mw_compare et
functions.csv : **20/20** MATCH et nom conforme (8C1E86E4, 8C1E8B04, 8C1E9B98, 8C1EA434,
8C1EA808, 8C1EAF44, 8C1EB3A8, 8C1EB4B8, 8C1EBA54, 8C1EBCCC, 8C1ECE98, 8C1ECF7C, 8C1ED0A8,
8C1EE970, 8C1EED48, 8C1EEE2C, 8C1EF8B4, 8C1EFB2C, 8C1F0A68, 8C20BEBC).

## Usage

Environ 200 appels d'outils ; deux lancements de permute.py (3 minutes chacun). Brouillon :
dossier scratch-4 du lot (formes en impasse `near_*.cpp`).
