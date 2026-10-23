# 150 — Globales, treizième lot : types flottants, noms de rôle (phase 47)

_2026-10-23. Suite de [146](146-globals-12.md) et [148](148-globals-names.md) : formats, provenance `analysis`, contrôles et règle des dumps patchés ([84](84-newserv-patched-dumps.md), [85](85-dumps-audit.md)) inchangés._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 5 257 | **5 337** (+80) |
| types retypés `u32` → `f32` | — | **31** (32 tentés, 1 annulé) |
| jetons `DAT_8c…` (hors commentaires) | 1 601 (936 adresses) | **1 318 (854 adresses)** |
| accès `DAT_` couverts (base 45 109 jetons) | 96,45 % | **97,08 %** |
| `check_globals.py` / `data_tables.py --check` / `check_proofs_symbols.py` | OK | **OK / OK / 0 contradiction** |
| `ApplyGlobals` (copie `build/ghidra-p47-2`) | — | 5 337 appliquées, 0 ignorée |
| `ExportDecomp` | 0 échec | **0 échec (20 009 fonctions)** |

Objectif (≥ +80 globales, ≥ 97 %) : **atteint**.

## 1. Types flottants (US1)

- Méthode : `build/p47-us1/fl.py` lit le désassemblage complet, suit chaque `mov.l @(pc),Rn` qui charge une adresse dans une globale `u32` ou `u32[N]` (alias `mov`, `add #k`, `add Rm,Rn`), puis classe les accès : `fmov`/`fmov.s` (flottant), `mov.l` (entier ; flottant si lié à `lds … fpul` / `sts fpul`), autre. Les adresses d'une globale qui apparaissent aussi hors pool de chargement sont écartées.
- Strictement flottantes (aucun accès entier) : 6 candidates seulement ; les structures mixtes (`_nj_*`, `*_window_def`, `_nj_cnk_*_dst_`) sont écartées.
- Les tables copiées par `mov.l` vers la pile (cas de 8C345FD0) sont retypées si **tous** les mots non nuls ont un entier ≥ 0x20000000 (invraisemblable comme entier) et une valeur flottante « ronde » (représentable à 2 ou 3 décimales) dans `pso-ram.bin`, et si au moins un accès est un chargement.
- Résultat : 32 retypages dont 8C345FD0 (`41 128 99`), 8C316D4C (`200 172 150 129 …`), 8C30C710 (`1,05 1,58`), 8C3143A0 (`98 364 444`). Taille inchangée. Note de chaque ligne complétée (`retype f32 (phase 47)`).
- Annulé après relecture : 8C3170CC `TShopEquipmentSellWindow_window_rect_table`, dont l'export affectait les mots à un pointeur `TObject *` (rectangles mélangés, cf. [148]).
- Les accès `io` (copie par `mov.l` puis passage en argument) restent des indices indirects : confiance `probable`, pas `certain`.

## 2. Nouvelles globales (US2)

- 80 lignes par `build/p47-us1/game.txt` + `gen.py` (outil de [146] ; `[?]` = écart jusqu'à la prochaine adresse citée, plafonné à 256 éléments). Noms de rôle seulement, aucune adresse de `data-tables.csv`.
- Familles : tampons et tables du moteur IME `ask_*` ; tables de clavier (`keyboard_*`) ; couleurs de pas 0x10 (`NjsArgb`) ; tables de bibliothèques (CRC PPP, S de MD2, `pacing_rate_table`, `tcp_rto_table`) ; drapeaux de modem ; noms de jeu VMU (`u8[16]`, non `char` : pas de chaîne terminée) ; tables d'ennemis et de bosses.
- Écartées en cours de route : `mdm_scif_comm_state` (accès 4 et 1 octet mêlés), `adxt_talk_pool` (écrit par `memset` à l'exécution, différent de la baserom), `ppp_qdata_mbuf_data` et `pktdrv_send_buffer` (audit des dumps patchés), `mw_ply_sfd_fx_work` (chevauche `mwsfd_obj_pool`).
- Corrigés après export : `keyboard_port_index_table` `u32[?]` (accès `+ 4*i`), `ask_reading_code_buffer` `u16[?]`.
- Note : Ghidra remplace par `""` ou par un littéral les tables `s8`/`u8` constantes (`modem_eeprom_*`, `kd_trigger_device_table`, `ois_high_nibble_table`) : le nom existe dans la table des symboles mais n'apparaît pas dans l'export.

## 3. Impasses

- Interleavés non fusionnés (`8C292E08/0C` u et v, `8C2FBB0C/10`, `8C30AB7C…84`, `8C321158…64`) : pas et taille inconnus.
- Structures de tampons du modem (`8C5D4068…`, `8C5D44C8…`, `8C5D3068…`) : champs d'un enregistrement de pas 0x8C ou 0x124, non nommés faute de structure.
- Vtables `8C271578`, `8C27156C`, `8C271DE4`, `8C27B6E4`, `8C26D21C` : affectées à des champs de vptr, classe non établie (docs/45 P4.29).
- Les autres drapeaux `kmi*` et `ask_*` (rôle d'un seul test) : non nommés.

## 4. Auto-contrôle (graine 2026, 20 tirées parmi 32 + 80)

19 conformes sur 20 au code relu (export de la passe 2). Le cas partiel, 8C3170CC, est une table de deux rectangles que l'export affecte à un `TObject *` : son retypage en `f32[5]` est annulé (`u32[5]`). Limite : 28 des 31 retypages reposent sur la valeur dans pso-ram.bin et des copies par `mov.l`, sans accès `fmov` vu (confiance `probable`).

## Outils (non versionnés)

`build/p47-us1/` : `fl.py` (classement des accès), `ret.py` (retypage), `game.txt`, `gen.py`, `apply.sh`, `dossier.txt`.
