# 91 — Unités recompilées, lot 13 (phase 20, US3)

Phase 20, chantier US3 (spec `019-consistency-signatures-units`, critère SC-003). Ce document garde la
chronologie, les recettes et les impasses. La synthèse des patterns est dans
[45](45-codegen-patterns.md) (P2.25, P3.15, P5.13, P7.19 ajoutés ; P8.23 complété ; §9).

## 1. Bilan

| Mesure | Avant (phase 19) | Après | Écart |
|---|---:|---:|---:|
| Fonctions recompilées à l'octet | 4 961 | 5 114 | +153 |
| Octets du jeu recompilés | 16,01 % (287 748) | **17,47 %** (314 062 / 1 797 822) | +26 314 octets (objectif ≥ 17 %) |
| Unités complètes (`match_units.py`, sans les trous) | 611 | 615 | +4 |
| Unités complètes, trous compris (`match_units.py --gaps`) | 671 | 703 | **+32** (objectif ≥ 30) |
| Fichiers de preuve (`run_proofs.sh`) | 672 | 706 | +34 nouveaux |

Les 32 unités nouvelles comptent 4 unités de classe (`TObjTank`, `TOCapsuleAncient01`,
`TObjNpcFemale`, `TMaterialFadeAlphaSaved`) et 28 trous (`gap;…` dans
`symbols/translation-units.csv`). Les trous ne comptent dans `coverage.py` (`units_complete`)
qu'après régénération de `translation-units.csv` (non lancée, consigne). La plus grosse part des
octets vient d'une unité partielle : `TAdVmuSaveCheck`, 56 fonctions sur 59, 20 088 octets sur
24 604.

Commandes de fin (toutes vertes) :

- `tools/run_proofs.sh` : 706 fichiers, 0 échec, 5 114 fonctions à l'octet ;
- `python3 tools/match_units.py --check` : code 0 ;
- `python3 tools/coverage.py --no-append` : 17,47 %, 5 114 fonctions.

## 2. Méthode

1. Choisir les unités presque prouvées : trous et unités de classe à une à huit fonctions
   manquantes (classement par octets manquants, `match_units.status(gaps=True)`).
2. Écrire la source d'après le désassemblage DC (jamais d'après les noms de l'export Ghidra) ;
   relocations vérifiées par `@sym`.
3. Compiler avec les trois builds (mars, R3 du 12 mai, plug-in R3 du 2 juin) ; garder le premier qui
   correspond (`@compiler`).
4. Sur un écart de registres : permuter les déclarations et les blocs (script de permutation,
   métrique de distance par suite d'instructions avec pool).
5. Lignes de `symbols/proofs.csv` ajoutées à leur place (ordre des adresses), sans réordonner le
   reste du fichier.

Builds retenus : 81 fonctions avec le build de mars, 72 avec le plug-in R3 (`TAdVmuSaveCheck`,
`lock_on`, `gap_8C105898`, `motion_point_table`, `photon_8C13F524`, `TOCapsuleAncient01`).

## 3. Unités ajoutées

### 3.1 Complètes

| Unité | Début | Fonctions | Octets | Nature |
|---|---|---:|---:|---|
| `chara` | 8C0355FC | 2 | 232 | trou |
| `player_8C03B5D4` | 8C03B5D4 | 3 | 182 | trou |
| `gap_8C04C98C` | 8C04C98C | 4 | 156 | trou |
| `str_TItemMag` | 8C07D290 | 2 | 170 | trou |
| `TObjTank` | 8C0803AC | 8 | 412 | classe (ctor, rendu) |
| `all_players` | 8C0A4DDC | 4 | 122 | trou |
| `lock_on` | 8C0DB2A0 | 4 | 246 | trou |
| `window_parts` | 8C0E1CD0 | 4 | 352 | trou |
| `TOCapsuleAncient01` | 8C0F2364 | 8 | 566 | classe (ctor, libération, rendu) |
| `gap_8C105898` | 8C105898 | 3 | 216 | trou |
| `motion_point_table` | 8C11926C | 2 | 216 | trou |
| `TObjNpcFemale` | 8C1241E0 | 5 | 172 | classe |
| `photon_8C13F524` | 8C13F524 | 4 | 300 | trou |
| `item_8C158E08` | 8C158E08 | 2 | 166 | trou |
| `node_effect_list` | 8C161FC0 | 3 | 136 | trou |
| `gap_8C1696A4` | 8C1696A4 | 2 | 170 | trou |
| `gap_8C172FB4` | 8C172FB4 | 6 | 134 | trou (P5.13) |
| `photon_8C185888` | 8C185888 | 4 | 114 | trou |
| `str_judgemes0` | 8C187EEC | 3 | 224 | trou (P2.25) |
| `window_main_menu` | 8C18BF9C | 3 | 188 | trou |
| `dragon_colli_parts` | 8C1991D8 | 3 | 252 | trou |
| `text_label_8C19A088` | 8C19A088 | 7 | 130 | trou |
| `text_label_8C19A37C` | 8C19A37C | 4 | 240 | trou |
| `symbol_chat_8C1A69A4` | 8C1A69A4 | 4 | 136 | trou |
| `str_j_bin` | 8C1A7530 | 1 | 76 | trou |
| `player_8C1A7808` | 8C1A7808 | 4 | 232 | trou (P8.23) |
| `player_8C1A7A98` | 8C1A7A98 | 3 | 98 | trou |
| `gap_8C1AA108` | 8C1AA108 | 3 | 172 | trou |
| `item_shoot_model` | 8C1ABEC4 | 2 | 178 | trou |
| `TMaterialFadeAlphaSaved` | 8C1F1A50 | 2 | 66 | classe (levée de l'exception 8C1F1A50) |
| `gap_8C2076FC` | 8C2076FC | 3 | 258 | trou |
| `quest_counter` | 8C25BE3C | 2 | 272 | trou |

Le nombre de fonctions compte celles de l'unité ; une partie était déjà prouvée ailleurs
(familles, créations d'objets).

### 3.2 Partielles

| Unité | Prouvé | Manque |
|---|---|---|
| `TAdVmuSaveCheck` (8C17C53C-8C184B10) | 56/59 fonctions, 20 088/24 604 octets | 8C18055C, 8C1813EC, `run_task` 8C1838D8 (2 242 octets, non tenté) |
| `offline_quest` | 8C22F434, 8C22F460 | `mp_add`, `mp_add_word` |

`TAdVmuSaveCheck` couvre les fichiers de personnage et de cartes de guilde : allocation des blocs
dans un ordre tiré de l'horloge (`char_files_init`, 6 070 octets, 24 permutations), CRC, chiffrement
et déchiffrement, images VMU, chargement et sauvegarde, mise à niveau du format 0x1550, écran de
vérification de sauvegarde.

## 4. Blocages

### 4.1 Levés

| Cible | Recette |
|---|---|
| `char_files_init` 8C17C53C | `new` de placement sans `new` (P4.26), corps des constructeurs inline écrits à la main, `(void)(p ? 1 : 0)` (P7.19), `#pragma inline_depth(3)`, ordre des trois dernières écritures par permutation |
| fonctions recopiées en ligne de `TAdVmuSaveCheck` | `#pragma auto_inline off` et copies `inline` explicites (P3.15) |
| `angle16_add_wrap` 8C172FF0 | `int *` au lieu de `long *` (P5.13) |
| `set_evt_op_stop` 8C187EEC | paramètre transmis à l'appelée (P2.25) |
| 8C1A7808 | `&tab[c][i]` puis `->champ` (complément de P8.23) |
| 8C1F1A50, 8C1F1A5C | prouvés dans `units/TMaterialFadeAlphaSaved.cpp` ; ligne retirée de `symbols/proof-exceptions.csv` |

Autres recettes utiles du lot : ordre des `case` (P7.13) et `case 0: case 1: break;` pour une table
qui commence à 0 ; une seule sortie ou des retours anticipés selon les blocs `mov rN,r0` ; prédicats
matérialisés (`movt` par une inline, `subc` par `long x = y != 0`) ; tableau local déclaré tard
(P8.21) ; pool de chaînes dans l'ordre (P1.7) ; type `long` ou `short` du paramètre de l'appelée
(`exts.w` dans le délai) ; statique locale à garde (P4.17).

### 4.2 Restants

| Cible | Écart |
|---|---|
| `char_file_save_to_vmu` 8C18055C | mêmes instructions, pool vidé ailleurs (8 octets de moins) |
| `vmu_begin_save_guild_card_file` 8C1813EC | résultat en r11 au lieu de r14, trois constantes sorties de boucle |
| `player_scaled_camera_update` 8C03B778 | ordre des chargements des constantes flottantes |
| `draw_network_wait_indicator` 8C228584 | ordre d'évaluation des arguments des appels 3 et 4 |
| `TObjNewFloorWin::run_task` 8C25E710 | `bra ; nop` mort de l'image |
| `mp_add`, `mp_add_word` | retenue et registres |
| `TAdVmuSaveCheck::run_task` 8C1838D8 | non tenté (2 242 octets) |
| `TQuestListOnline` | héritage multiple, non tenté |
| `gap_8C23FCA0`, `gap_8C23A0D4` | code SHC, hors mwshc |

Ces cas sont aussi au §9 de [45](45-codegen-patterns.md). Les essais ratés
(`player_8C03B778.cpp`, `draw_network_wait_indicator.cpp`) ne sont pas versionnés.

## 5. Contradictions entre preuves et symboles

`python3 tools/check_proofs_symbols.py -v` : 14 contradictions ouvertes, 0 exception.

- **Du lot (3)** : `nom-generique` en 8C17EC58, 8C181708 et 8C182D74. `functions.csv` garde
  `FUN_…` ; les preuves nomment `char_file_save_reload_check`, `char_file_force_save` et
  `char_file_save_inventory_only`. À appliquer par `name_functions` (agent principal).
- **8C1F1A50** : la première version mettait les deux méthodes dans `vt8C2834DC.cpp`. Cela donnait
  une contradiction `hors-unite` (la ligne `TMaterialFadeAlphaSaved` est séparée de `vt8C2834DC` par
  `gap_8C1F1A00` et `TObjColli`). Elles sont maintenant dans leur propre fichier ;
  `vt8C2834DC.cpp` est inchangé.
- **Hors du lot (11)** : 8C03059C, 8C08079C (`TObjBattery_8C0806BC.cpp`, nom `TObjContainerBase`
  signalé par US1 ; fichier non touché), 8C187DC4/8C187DC8 (`caseD_*`), trois `this`
  (8C193188, 8C1D6088, 8C1F1A1C), quatre frontières (8C10773C, 8C1F1A00, 8C25480C, 8C26BD30).

## 6. Auto-contrôle (20 fonctions, graine 2026)

Tirage : `random.seed(2026); random.sample(lignes, 20)` sur les 153 lignes `symbols/functions.csv`
du lot dans `symbols/proofs.csv`. Chaque fichier est recompilé (`tools/mw_compare.py`) et la ligne
de l'adresse doit dire `MATCH`.

| Adresse | Nom | Fichier | Résultat |
|---|---|---|---|
| 8C1058CC | `rel_relocate_received_code` | `gap_8C105898.cpp` | MATCH |
| 8C181050 | `char_file_update_vmu_image` | `TAdVmuSaveCheck.cpp` | MATCH |
| 8C1A69C8 | `symbol_chat_view_set_entry` | `symbol_chat_8C1A69A4.cpp` | MATCH |
| 8C1A7530 | `quest_set_file_names` | `str_j_bin.cpp` | MATCH |
| 8C0F2364 | `TOCapsuleAncient01_ctor` | `TOCapsuleAncient01.cpp` | MATCH |
| 8C17E8E0 | `char_file_vmu_buffer_alloc` | `TAdVmuSaveCheck.cpp` | MATCH |
| 8C1ABEC4 | `item_shoot_model_create_with_two_particles` | `item_shoot_model.cpp` | MATCH |
| 8C184A00 | `game_mode_vmu_save_check_release` | `TAdVmuSaveCheck.cpp` | MATCH |
| 8C2076FC | `mag_anim_channel_update` | `gap_8C2076FC.cpp` | MATCH |
| 8C1AA1A4 | `memcpy_wrap_8C1AA1A4` | `gap_8C1AA108.cpp` | MATCH |
| 8C19A3B0 | `text_label_setup` | `text_label_8C19A37C.cpp` | MATCH |
| 8C22F460 | `offline_quest_all_flags_set` | `offline_quest.cpp` | MATCH |
| 8C1858E0 | `photon_chain_member_get_blast_type` | `photon_8C185888.cpp` | MATCH |
| 8C17E9C0 | `char_file_init_new` | `TAdVmuSaveCheck.cpp` | MATCH |
| 8C0355FC | `chara_preview_model_release` | `chara.cpp` | MATCH |
| 8C0DB2F0 | `lockon_entry_clear` | `lock_on.cpp` | MATCH |
| 8C0F2564 | `TOCapsuleAncient01_render` | `TOCapsuleAncient01.cpp` | MATCH |
| 8C17F910 | `char_file_decrypt_1550` | `TAdVmuSaveCheck.cpp` | MATCH |
| 8C0E1FAC | `window_parts_render` | `window_parts.cpp` | MATCH |
| 8C1881B4 | `shop_messages_release` | `str_judgemes0.cpp` | MATCH |

Résultat : **20/20**.

## 7. Points pour l'agent principal

1. Régénérer `symbols/translation-units.csv` (`tools/rebuild.sh`) : les 28 trous prouvés deviennent
   des unités prouvées ; `units_complete` attendu vers 615 + 28 = 643 (à confirmer, des trous
   voisins peuvent fusionner).
2. Appliquer les trois noms de `TAdVmuSaveCheck` (8C17EC58, 8C181708, 8C182D74) par
   `name_functions`.
3. `symbols/proof-exceptions.csv` ne garde que son en-tête (exception 8C1F1A50 levée).
4. `map_objects.cpp` et `TObjBattery_8C0806BC.cpp` ne sont pas touchés (8C08079C reste ouvert).
5. `symbols/coverage-history.csv` : une ligne ajoutée par erreur (`coverage.py --help`), retirée
   (`git checkout`) ; fichier inchangé.

## 8. Fichiers touchés

- `tests/mwshc/units/` : 34 fichiers nouveaux (32 unités complètes, `TAdVmuSaveCheck.cpp` et
  `offline_quest.cpp` partiels).
- `symbols/proofs.csv` : 155 lignes (153 fonctions, 2 lignes `class-hierarchy.csv` pour `TObjTank`
  et `TOCapsuleAncient01`), insérées à leur adresse.
- `symbols/proof-exceptions.csv` : ligne 8C1F1A50 retirée.
- `docs/45-codegen-patterns.md` : P2.25, P3.15, P5.13, P7.19, complément de P8.23, quatre lignes
  d'index, six lignes au §9.
- `docs/91-units-13.md` : ce document.
