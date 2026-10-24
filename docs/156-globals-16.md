# 156 — Globales, seizième lot : reports bornés et constantes de fenêtres (phase 53)

_2026-10-24. Suite de [154](154-globals-15.md) : formats, provenance `analysis`, contrôles et règle des dumps patchés ([84](84-newserv-patched-dumps.md), [85](85-dumps-audit.md)) inchangés. Outils : `build/p53-us1/` (`u1.py` à `u4.py`, `un.py`, `un2.py`, `game.txt`, `addg.py`, `cnt.py`, `sc.py`)._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 5 801 | **5 899** (+98) |
| dont reportées des unités (US1) | — | **11** |
| dont nouvelles par le code (US2) | — | **87** |
| jetons `DAT_8c…` (hors commentaires) | 903 (661 adresses) | **759 (561 adresses)** |
| accès `DAT_` couverts (base 45 109 jetons) | 97,998 % | **98,317 %** |
| `check_globals.py` / `data_tables.py --check` / `check_proofs_symbols.py` | OK | **OK / OK / 0 contradiction** |
| `ApplyGlobals` (copie `build/ghidra-p53-2`) | — | 5 899 appliquées, 0 ignorée |
| `ExportDecomp` | 0 échec | **0 échec (20 009 fonctions)** |

Objectif (≥ +60, ≥ 98,3 %) : **atteint**.

## 1. Reports (US1)

- Reste après [154] : 238 adresses candidates des `@sym` ; 119 déjà dans une globale, 25 dans `data-tables.csv`, 14 conflits de noms, 1 chevauchement ; les nouvelles unités de [155] n'ajoutent aucune donnée non couverte (leurs `@sym` de données sont déjà dans une globale ou sont des `char[]`).
- Tableaux sans taille (~45 hors `char[]`) : taille = écart à la voisine suivante (globale, table, fonction ou autre `@sym`) divisé par le pas, acceptée seulement si l'écart est exact, ≤ 0x400 et le pas connu (primitifs, pointeurs, structures de flottants).
- 11 reportés : `computer_model_index` `s16[4]`, `shop_tech_disks_8C292B70` `s32[20]`, `shortcut_preview_pos`, `shortcut_list_create_params`, `shortcut_type_icons`, `mag_blast_icon_order`, `mag_blast_cursor_parts`, `slime_anim_defs2`, `npc_items_hard` / `_very_hard` / `_ultimate` (`void *[64]`).
- Écartés : `dragon_bullet_params_*` (non nuls dans les dumps patchés seuls), tableaux dont la borne couvre peut-être des octets sans nom (`shortcut_icon_uv`, `enemy_assets`, `env_sound_tables`, `unit_name_tables`, `status_glyph_uv`, `object_assets`), structures non réduites à des flottants, `char[]`.

## 2. Nouvelles globales (US2)

- 87 lignes (`game.txt` + `addg.py`) : drapeaux d'initialisation (scène, personnage, fog, capteurs), état `kmi_*` / `gdfs_*` / modem / ASK, copies de paramètres d'ennemis (`lappy`, `dubchik`, `garanzo`), constantes flottantes de fenêtres et de boss (`window_outline_*`, `shop_judgment_*_const`, `volopt_p02_*`).
- Tableaux à pas lu dans le code : `door_plate_colors` (`f32[36]`, pas 0x10), `window_frame_uv_table` (`f32[6]`, pas 8), `photon_magic_square_colors` (`f32[24]`, pas 0x10).
- Les noms `_const_*` ne disent que la fonction lectrice : le rôle exact (x ou y) n'est pas établi.

## 3. Impasses

- `adxt_handle_pool` (8C40B9F0, 8 × 0xa4) : non nul dans les 23 dumps, retiré. `mdm_scif_init_flag` (8C51532C) : accès 1 et 4 octets mêlés. `modem_dp_tx_level`, `modem_dp_analyzer_timer`, `modem_v34_monitor_rate_b` : faits des seuls dumps patchés.
- Pointeurs de vtable (`8C271578`, `8C27156C`, `8C271DE4`, `8C27B6E4`, `8C27DD38`) ; modem à pas fixe (`8C5D…`), cluster ISP (`8C472…`) ; `8C2FBB0C` / `8C2FBB10` tombent dans le tableau `window_eff_textures_8C2FB918` (conflit de noms entre unités).

## 4. Auto-contrôle

20 lignes tirées (graine 2026) parmi les 98 : nom présent dans l'export après application et fonction citée existante : **19 / 20** (`shortcut_type_icons` : report indexé seulement dans la source prouvée, aucun accès dans l'export).
