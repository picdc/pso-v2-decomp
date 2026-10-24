# 154 — Globales, quinzième lot : noms des unités, drapeaux modem et ASK (phase 51)

_2026-10-24. Suite de [152](152-globals-14.md) : formats, provenance `analysis`, contrôles et règle des dumps patchés ([84](84-newserv-patched-dumps.md), [85](85-dumps-audit.md)) inchangés. Outils : `build/p51-us1/` (`u1.py` à `u4.py`, `gen.py`, `game.txt`, `cnt.py`)._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 5 435 | **5 801** (+366) |
| dont reportées des unités (US1) | — | **326** |
| dont nouvelles par le code (US2) | — | **40** |
| jetons `DAT_8c…` (hors commentaires) | 1 123 (746 adresses) | **903 (661 adresses)** |
| accès `DAT_` couverts (base 45 109 jetons) | 97,51 % | **97,998 %** |
| `check_globals.py` / `data_tables.py --check` / `check_proofs_symbols.py` | OK | **OK / OK / 0 contradiction** |
| `ApplyGlobals` (copie `build/ghidra-p51-2`) | — | 5 801 appliquées, 0 ignorée |
| `ExportDecomp` | 0 échec | **0 échec (20 009 fonctions)** |

Objectif (≥ 40 reportées, ≥ +40 nouvelles, ≥ 97,8 %) : **atteint**.

## 1. Noms des unités (US1)

- Source : les `// @sym ADRESSE nom` des `tests/mwshc/units/*.cpp` avec leur `extern` ; exclus : adresses de `functions.csv`, `@stringBase0`, noms déjà pris, adresses de `data-tables.csv`.
- Types traduits vers le vocabulaire de `globals.h` : `float` → `f32`, `long` → `s32`, `unsigned long` → `u32`, `Vec2`/`Size2f` → `f32[2]`, `Vec3`/`Vec3f` → `f32[3]`, `Argb`/`Color4` → `f32[4]`, `char *` conservé. Les noms en double dans deux fichiers reçoivent le suffixe `_ADRESSE`.
- Familles : noms de classe `T…_name` (`char *`, environ 250), positions et tailles de fenêtres (`f32[2]`), vecteurs et couleurs d'effets, quelques scalaires.
- Le fait est « nom et type de la source prouvée » ; la note cite le fichier source, la valeur de `pso-ram.bin` et la première fonction qui lit l'adresse (ancre de code).
- Déjà couvertes : 8C3170D4, 8C3170DC, 8C32584C, 8C325854 tombent dans les tableaux `u32[N]` existants (`TShopEquipmentSellWindow_window_rect_table`, `TShopItemListWindow_window_rect_table`) ; 119 adresses au total dans une globale existante, non ajoutées.
- Non reportées : 25 dans `data-tables.csv`, tous les tableaux sans taille (`T[]`, 190 environ), les `char[]` (chaînes, contrôle de dump), les structures non réduites à des flottants (`NjTexList`, `SphereSet`, `HitInfo`…).
- `balclaw_shadow_scale` (8C31CF00) écartée : aucun lecteur lisible, fait des seuls dumps patchés.

## 2. Nouvelles globales (US2)

- 40 lignes par `game.txt` + `gen.py` ; noms de rôle, aucune adresse de `data-tables.csv`.
- Drapeaux et états du modem (`modem_dte_tx_cmd_active`, `modem_v34_train_flags`, `modem_dce_rx_flags`, `modem_v42_state`, `modem_v42_timer`, `v25ter_output_index`…), du clavier ASK (`ask_dic_status`, `ask_seg_word_count`, `ask_node_pool_busy`, `ask_romaji_enable_flag`…), de `kmi_*`, des éditeurs de lumière (4 drapeaux `light_editor_group*_init_done`), `shinowa_capture_origin` (`f32[3]`).
- Largeurs contrôlées par `check_globals` : `ppp_com_read_ready` corrigé en `u16` ; `mdm_scif_comm_state_byte` (8C515420) retiré (accès mêlés 1 et 4 octets).

## 3. Impasses

- Enregistrements du modem à pas fixe (`8C5D2748`, `3068`, `3182`, `4068`, `40EC`, `44C8`, `454C`…) : champs d'un tableau d'enregistrements de 0x8C ou 0x124 octets, nombre d'éléments non établi.
- Cluster ISP (`8C47281C` à `8C472A6C`) : pas de 0x124, bornes non établies.
- Inchangés : `team_name_buffer`, entrelacés, vtables, écritures seules ([152] § 3) ; `8C4794F0` et `8C528028` n'apparaissent que dans des commentaires.

## 4. Auto-contrôle

20 lignes tirées (graine 2026) parmi les 366 : nom et adresse vérifiés dans la source `@sym` (US1) ou dans l'export après application (US2) : **20 / 20**.
