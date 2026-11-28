# Phase 70 — lot 4 : unités sans fichier (TObjBoss1MokoHill_SoloM, TWindowKeyBoardSoft, TObjEneLappy, TWindowSubComCard)

## Point d'étape (fin du lot)

- Travail terminé pour cette passe (reprise après une limite d'usage : `TObjBoss1MokoHill_SoloM.cpp`
  revérifié d'abord, 13 fonctions, 0 échec).
- **+71 fonctions** prouvées à l'octet, quatre fichiers neufs, tous en `@unit-partial`, `r3ide`.
- Restent : les grosses fonctions (tâches, constructeurs, maillages, 400 à 3 400 octets) et
  9 quasi-correspondances gardées sans `@addr` (§3).

## 1. Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| `TObjBoss1MokoHill_SoloM` | 3/24 | 13 | 16/24 | `tests/mwshc/units/TObjBoss1MokoHill_SoloM.cpp` |
| `TWindowKeyBoardSoft` | 1/20 | 14 | 15/20 | `tests/mwshc/units/TWindowKeyBoardSoft.cpp` |
| `TObjEneLappy` | 7/31 | 17 | 24/31 | `tests/mwshc/units/TObjEneLappy.cpp` |
| `TWindowSubComCard` | 5/34 | 27 | 32/34 | `tests/mwshc/units/TWindowSubComCard.cpp` |

Fonctions prouvées :

- **TObjBoss1MokoHill_SoloM** : 8C0CC220 `mound_slope_normal`, 8C0CC2AC `Belt_update`, 8C0CC3C8
  `mound_belt_fill_strip`, 8C0CCA98 `boss1_mound_mesh_release` (destructeur inline du tampon de
  maillage), 8C0CD03C constructeur de `SoloM`, 8C0CD124 `Solo_create`, 8C0CD174, 8C0CD17C (activation),
  8C0CD188 `moko_hill_is_above_ground`, 8C0CD4AC `SoloM::render`, 8C0CD740 `target_pos`,
  8C0CD74C `Solo::run_task`, 8C0CD7EC `Solo::render`.
- **TWindowKeyBoardSoft** : constructeur 8C1DE6A0, `run_task` 8C1DE758, `render` 8C1DE7B4,
  `draw_texture` 8C1DE7FC, `draw_line` 8C1DEA9C, modes de saisie 8C1DF10C, 8C1DF138, 8C1DF1BC,
  boutons de page 8C1DF270, 8C1DF40C, conversion 8C1E0040, effacement 8C1E0098, case d'origine
  8C1E00EC, curseur 8C1E0280.
- **TObjEneLappy** : `load_assets` 8C05028C, `release_assets` 8C0503DC, `ai_idle` 8C050900,
  `ai_move` 8C050C4C, `ai_attack` 8C051198, `on_miss` 8C051468, `state_after_miss` 8C051498,
  `on_hit` 8C051518, `state_flinch` 8C0515D0, `state_death` 8C0517AC, `start_random_run` 8C051850,
  `render` 8C0518D8, `play_run_se` 8C051AB4, `steer_around_obstacles` 8C051B0C,
  `apply_variant_params` 8C051CC8, `send_entry_cleared_once` 8C051D24, `snap_to_floor` 8C051DA8.
- **TWindowSubComCard** : constructeur 8C1D2A3C, destructeur 8C1D2AD4, menus 8C1D3D5C, 8C1D3E88,
  8C1D3F1C, 8C1D3FE4, 8C1D40DC, 8C1D4148, 8C1D42C8, 8C1D430C, 8C1D440C, 8C1D44D8, 8C1D45F8,
  8C1D4734, 8C1D481C, clavier 8C1D48E4, 8C1D497C, 8C1D49B4, 8C1D4A9C, 8C1D4AE4, 8C1D4B10, 8C1D4B20,
  8C1D4B34, 8C1D4B50, 8C1D4B90, 8C1D4CB0, 8C1D4CE4.

## 2. Enseignements

- **L'export Ghidra de ces unités est vide** : les corps des `if` et des boucles sont absents de
  `build/decomp` (tests flottants surtout). Tout a été écrit d'après le désassemblage.
- **Ordre des déclarations en tête** (P8.406, confirmé six fois) : déclarer sans initialiseur, en
  tête, les locales dans l'ordre des registres conservés de l'image (r14 d'abord) règle la plupart
  des permutations de registres. Même pour une fonction feuille (8C1D4B50).
- **`#pragma auto_inline off`** dans `TObjBoss1MokoHill_SoloM.cpp` : l'image appelle
  `mound_slope_normal` et `mound_solo_scroll_uv` définies plus haut ; réglage de fichier (P3.9).
- **Indice non signé d'un accesseur inline** (P8.280) pour `language_text[11][v + 0x103]`
  (8C1D4B34, 8C1D49B4, 8C1D4B90).
- **Prédicats inline** (P7.31) : `difficulty == 3` (8C05028C), `player_type == 6` et `== 3`
  (8C1D3FE4), `!(window_flags & 1)` (8C1DE758).
- **Argument par adresse** : `entity_is_view_blocked(this, &p)` avec `p` en bas de pile ; r5 reste
  r15 depuis la copie (8C0515D0). Ghidra ne montrait pas r5.
- **`lappy_params`** : 8C2FE910 et 8C2FE930 de `globals.csv` sont deux champs (+0x68, +0x88) d'un
  bloc 8C2FE8A8 (un seul littéral, P8.297).
- Patterns versés : P8.465 à P8.469 (dont deux observés) et une confirmation de P8.406.

## 3. Impasses et quasi-correspondances (sans `@addr`)

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C0CD610 | `TObjBoss1MokoHill_Solo` constructeur | 4 octets (r3/r5 permutés au `ftrc` du champ +0x40) | locale `long d` (P6.16), en tête, sans locale, `zero` partagé ; permute 3 min : 4 |
| 8C0CCB60 | `mound_belt_scroll_uv` | 65 (permute : 15) | ordre des lectures x/z, `short`/`long` pour les décalages |
| 8C0CCC20 | `mound_solo_scroll_uv` | 58 (permute : 47) | ordre de Ghidra, conversions dans la boucle |
| 8C0CCD04 | `Belt::run_task` | 39 (pool) | P8.465 |
| 8C0CCEE4 | `Belt::render` | 24 à 28 (permute : 8, avec des temporaires artificielles) | ordre des déclarations, `-n` en ligne |
| 8C0CD1A0 | `SoloM::run_task` | ~6 utiles (écriture de `dir.y` par `@(r0,r15)` au lieu de `add r15,r2`) | pointeur local, ordre `p, dir` ; permute : 105 |
| 8C1E0158, 8C1E01F8 | recherche des touches de mode et de page | 11 et 6 (r5/r7) | 8 ordres de déclarations ; permute : 7 et 6 |
| 8C0516EC | `TObjEneLappy::on_death` | `bra ; nop` (P8.469) | voir P8.469 ; permute : 17 |
| 8C1D49F4 | `show_search_result_info` | adresse de `user_search_current` gardée en r14 dans l'image | pointeur local (propagé par mwshc) |

`tools/permute.py` : 9 lancements (`--jobs 2`, 3 minutes), aucune correspondance. Seule variante
utile : l'ordre des déclarations de 8C0CCEE4 (de 28 à 24 octets en source ordinaire).

Non tentées (taille) : 8C0CC454 (418), 8C0CC604 (936), 8C1DEBB0 (1140), 8C1DF508 (650),
8C1DF814 (1636), 8C04FE4C (776), 8C050480 (470), 8C050700 (436), 8C0509C4 (534), 8C050D10 (842),
8C05122C (482), 8C1D2C04 (3418).

## 4. Points à vérifier

- Noms des fonctions membres posés par les `@addr` (P4.29) : `TObjBoss1MokoHill_Solo::target_pos`
  (8C0CD740, reçoit `this` en r4), méthodes `static` de `TObjEneLappy` (`load_assets`,
  `release_assets`) et de `TWindowSubComCard` (`open_mail_card`), fonctions C pour les menus de
  `TWindowSubComCard` et `TWindowComCard_sync_preview_with_menu`.
- Globales posées par `@sym` absentes de `globals.csv` : `boss1_moko_hill_solo_m_angle` (8C48056C,
  `TObjBoss1MokoHill_SoloM_ctor_arg4_object_ptr` dans `globals.csv`), `mound_belt_u`/`_v`
  (8C480520, 8C480536, dans `mound_belt_scroll_uv_state`), `keyboard_soft_texlist` (8C480900),
  `keyboard_soft_key_uv`/`_cursor` (8C294A68, 8C294A88), `lappy_params` (8C2FE8A8),
  `lappy_files`/`_ultimate`/`lappy_strings` (8C2FE854, 8C2FE898, 8C2FE9C8), `com_card_strings`
  (8C3353E4), noms des fenêtres.

## 5. Vérifications et auto-contrôle

- `tools/run_proofs.sh` (suite complète) : 1 165 fichiers, 0 échec, 9 981 fonctions recompilées.
- `python3 tools/check_proofs_symbols.py -v` : 9 946 fonctions prouvées, 0 contradiction ; une ligne
  « à relire » de ce lot : 8C0CD740 `target_pos` (nom de l'analyse : `boss1_moko_hill_solo_m_get`).
- Auto-contrôle (graine 2026) : 20 fonctions tirées parmi les 71, recompilées et comparées une à une
  au nom et à la taille de `functions.csv` : **20/20** correspondent.
