# 152 — Globales, quatorzième lot : noms de position, tables (phase 49)

_2026-10-24. Suite de [150](150-globals-13.md) et [148](148-globals-rename.md) : formats, provenance `analysis`, contrôles et règle des dumps patchés ([84](84-newserv-patched-dumps.md), [85](85-dumps-audit.md)) inchangés._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 5 337 | **5 435** (+98) |
| noms de position restants (« role precis non etabli ») | 128 | **81** (47 renommées) |
| jetons `DAT_8c…` (hors commentaires) | 1 318 (854 adresses) | **1 122 (746 adresses)** |
| accès `DAT_` couverts (base 45 109 jetons) | 97,08 % | **97,51 %** |
| `check_globals.py` / `data_tables.py --check` / `check_proofs_symbols.py` | OK | **OK / OK / 0 contradiction** |
| `ApplyGlobals` (copie `build/ghidra-p49-2`) | — | 5 435 appliquées, 0 ignorée |
| `ExportDecomp` | 0 échec | **0 échec (20 009 fonctions)** |

Objectif (≥ 40 renommées, ≥ +60 globales, ≥ 97,5 %) : **atteint**.

## 1. Noms de position (US1)

- 47 lignes renommées par `build/p49-us1/mods.txt` ; la mention « role precis non etabli » est remplacée par l'indice qui fonde le nom, l'ancien nom est gardé dans la note.
- `*_zero_const` (14) : mot nul converti en flottant dans l'unique lecteur. `*_zero_vec3` (9) : trois premiers mots nuls copiés dans un vecteur flottant local. Rôle faible (une constante zéro), mais seul fait lisible.
- Tables et tampons (24) : `draw_polygon_vertex_buffer`, `sjmem_method_table`, `sjuni_method_table`, `mpvdec_window_quad_table`, `dp_dtmf_tone_table`, `ppp_dial_isp_flags`, `ask_dic_index_read_state`, `njDrawPolygon2D_outline_vertex_buffer`, etc.
- Les 81 restants : constantes locales sans rôle visible (échelles, coordonnées d'écran), tables entrelacées, champs d'enregistrements.
- Le fichier `symbols/globals.csv` porte les nouveaux noms ; la copie `ghidra-p49-2` conserve les anciens noms `IMPORTED` (« nom conserve »), comme pour [148] : ils changent à la prochaine reconstruction complète.

## 2. Nouvelles globales (US2)

- 98 lignes par `build/p49-us1/game.txt` + `gen.py`. Noms de rôle seulement, aucune adresse de `data-tables.csv`.
- Familles : tables de clavier matériel (11 tables `u8[102]` et 4 `u16[138]`) ; tables DES (`des_sp_table_0..7`, `des_pc2_table`) ; OID X.509/X.520 et préfixe DigestInfo SHA-1 ; tables du modem et de VMS (`modem_tci_speed_table` `u32[60]`, `dp_tx_level_gain_table`, `vmsphys_*_to_*_table`) ; `gddec_crc16_table` ; tables de boss 2 ; drapeaux `kmi_*` et `ask_*` ; chaînes `lobby_empty_string`, `sy_dds_app_dir` (`u8[16]`).
- Retypage : `ask_word_refs` `u8` → `u8[1024]` (128 entrées de pas 8 vues en `DAT_8c500585/586/588/58a`).
- Tailles corrigées après relecture : `modem_tci_speed_table` (60 entrées, monotone jusqu'à 921 600), `shortcut_icon_pair_table` (22 paires).

## 3. Impasses

- `team_name_buffer` (8C34D6A4, 9 jetons) : tampon rempli à l'exécution, `check_globals` refuse un tableau constant différent de la baserom. Non ajouté.
- Interleavés (`8C292E08/0C`, `8C2FBB0C/10`, `8C30AB7C…84`, `8C321158…64`), tampons du modem (`8C5D…`), vtables (`8C271578`, `8C27156C`, `8C271DE4`, `8C27B6E4`, `8C26D21C`) : inchangé ([150] § 3).
- Écritures seules sans lecteur lisible (`8C4809DC`, `8C428D4C`, `8C42D828/38`, `8C51532C` mêlant 4 et 1 octet) : non nommées.
- `adxt_talk_pool` (8C40B9F0) : toujours écartée (écrite par `memset`, différente de la baserom).
- `8C32464F` (5 jetons) : comparé sur 0x18 octets à un champ de fichier de personnage, contenu non établi.
- Rôle faible assumé : les 23 `zero_const` / `zero_vec3`.

## 4. Auto-contrôle (graine 2026, 20 tirées parmi 98 + 47)

18 conformes sur 20 au code relu (export `decomp-g3`). Deux écarts de taille corrigés : `shortcut_icon_pair_table` (`u8[1]` par écart à la prochaine adresse citée, 44 octets réels) et `modem_tci_speed_table` (`u32[256]` plafonné, 60 entrées réelles). Limite : les `zero_const` ne reposent que sur la valeur nulle et la conversion en flottant.

## Outils (non versionnés)

`build/p49-us1/` : `game.txt`, `mods.txt`, `gen.py`, `retype.py`, `apply.sh`, `l2.py` (lecteurs d'un nom), `sh.py` et `fx.py` (contextes).
