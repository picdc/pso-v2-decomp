# Phase 100, lot 2 : near des fichiers `ask_*.c` (IME ASK, îlots SHC), suite

Compilateur : Hitachi SHC 5.1r13, `-fpu=single -macsave=0 -size`. Plage de patterns : P9.820 à P9.839
(P9.820 à P9.828 utilisés). Lot terminé (pas de point de reprise).

## 0. Bilan

- **15 preuves nouvelles** (`near` passées en `@addr`) :
  - `ask_kana.c` : `ask_jis_to_hankaku` 8C1F38D4 (P9.820) ;
  - `ask_display.c` (7 near, 1 après) : `ask_learn_segment` 8C1F4D12, `ask_learn_compound` 8C1F4E18,
    `ask_learn_conversion` 8C1F4E76, `ask_compound_clear` 8C1F4F44, `ask_compound_append` 8C1F4F8C,
    `ask_make_learn_entry` 8C1F5008 ;
  - `ask_reading.c` : `ask_engine_reset` 8C1F497C (P9.825) ;
  - `ask_dicfile.c` (10 near, 4 après) : `ask_dic_block_get` 8C1F74FC, `ask_word_ref_get` 8C1F7626,
    `ask_word_refs_max_flag` 8C1F7654, `ask_word_ref_release` 8C1F76DE, `ask_word_refs_drop_page`
    8C1F7702, `ask_word_refs_drop` 8C1F772E ;
  - `ask_sysdic.c` : `ask_dic_reset_freq` 8C1F86A8 (P9.828).
- `near` des fichiers `ask_*.c` : 94 avant, 79 après (78 recompilées, plus `ask_romaji_parse` hors
  compilation).
- `near` rapprochées sans passer : `ask_fix_segment` 8 → 6 octets (rend l'ordre du pool commun qui fait
  passer `ask_learn_segment`) ; `ask_page_fit_count` 17 → 13 ; `ask_number_format` taille juste (386,
  396 avant), 186 octets (345 avant) ; `ask_number_candidates` 116 → 113.
- `near` volontairement moins proche : `ask_word_refs_set_flag` 46 → 57 octets (66 contre 68). Sa forme
  `continue` vide le pool commun au bon endroit (8C1F76A8), ce qui fait passer `ask_word_ref_get` et les
  trois fonctions suivantes.
- docs/45 : P9.820 à P9.828 (après P9.785), neuf lignes d'index (après celle de P9.785).

## 1. Fichiers modifiés

- `tests/mwshc/shc/ask_kana.c` : `ask_jis_to_hankaku` (chaque branche retourne).
- `tests/mwshc/shc/ask_display.c` : `ask_cmd_lock` (8C4F40C0, `@sym`) et cinq globales de champs
  (`ask_learn_entry_word` 8C4F421C, `dat_8c4f421e`, `ask_learn_entry_byte` 8C4F421F, `dat_8c4f4220`,
  `ask_learn_entry_ptr` 8C4F4224 ; noms de symbols/globals.csv ou de position) ; `ask_learn_conversion`,
  `ask_fix_segment` (`cur` sans `register`), `ask_compound_append`, `ask_make_learn_entry`.
- `tests/mwshc/shc/ask_reading.c` : `ask_cmd_lock` (`@sym`), `ask_engine_reset`.
- `tests/mwshc/shc/ask_dicfile.c` : `ask_dic_block_get`, `ask_word_ref_get`, `ask_word_refs_max_flag`,
  `ask_word_refs_set_flag`, `ask_word_ref_release`, `ask_word_refs_drop_page`, `ask_word_refs_drop`.
- `tests/mwshc/shc/ask_sysdic.c` : `ask_dic_reset_freq`.
- `tests/mwshc/shc/ask_candidates.c` : `ask_page_fit_count` (near).
- `tests/mwshc/shc/ask_number.c` : `ask_number_format` (near).
- `docs/45-codegen-patterns.md` (P9.820 à P9.828), ce document.

## 2. Recensement des near restantes

Chaque `near` est compilée en `@addr` dans une copie au brouillon (fichier entier, après les
changements). Taille SHC : octets de la fonction et de son pool. Octets différents : sortie de
`tools/mw_compare.py`. `ask_romaji_parse` (8C1F50B0) est hors compilation (`#if 0`).

| Fichier | Adresse | Fonction | Taille SHC | Octets différents |
|---|---|---|---|---|
| `ask_candidates.c` | 8C1F3A84 | `ask_seg_first_candidate` | 222 | 8 |
| `ask_candidates.c` | 8C1F3CF8 | `ask_phrase_candidates` | 206 | 71 |
| `ask_candidates.c` | 8C1F402E | `ask_pop_best_source` | 100 | 10 |
| `ask_candidates.c` | 8C1F42F8 | `ask_format_candidate_page` | 202 | 95 |
| `ask_candidates.c` | 8C1F4424 | `ask_candidate_to_codes` | 104 | 65 |
| `ask_candidates.c` | 8C1F44D0 | `ask_page_fit_count` | 156 | 13 |
| `ask_candlist.c` | 8C1F426C | `ask_candidate_width` | 86 | 3 |
| `ask_candlist.c` | 8C1F42C2 | `ask_candidate_nth` | 52 | 41 |
| `ask_cmd.c` | 8C1F5C28 | `ask_dispatch` | 38 | 1 |
| `ask_cmd.c` | 8C1F5C4E | `caseD_f` | 254 | 178 |
| `ask_cmd.c` | 8C1F5E2C | `caseD_14` | 192 | 9 |
| `ask_cmd.c` | 8C1F5FE4 | `caseD_19` | 184 | 8 |
| `ask_cmd.c` | 8C1F60FC | `caseD_1e` | 368 | 182 |
| `ask_code.c` | 8C1F775C | `ask_is_jis_code` | 40 | 7 |
| `ask_code.c` | 8C1F77DE | `ask_char_to_codes` | 134 | 6 |
| `ask_code.c` | 8C1F79E4 | `ask_codes_to_sjis` | 180 | 122 |
| `ask_code.c` | 8C1F7A96 | `ask_sjis_to_jis` | 90 | 27 |
| `ask_code.c` | 8C1F7AF0 | `ask_jis_to_sjis` | 116 | 87 |
| `ask_comkan.c` | 8C1F9034 | `comkan_kouho_kind` | 74 | 8 |
| `ask_comkan.c` | 8C1F91A8 | `comkan_henkan` | 654 | 599 |
| `ask_comkan.c` | 8C1F9438 | `comkan_nextkouho` | 148 | 64 |
| `ask_comkan.c` | 8C1F94CE | `comkan_prevkouho` | 170 | 85 |
| `ask_conn.c` | 8C1F560C | `ask_can_connect` | 180 | 70 |
| `ask_conn.c` | 8C1F56C0 | `ask_can_end_phrase` | 346 | 320 |
| `ask_dicfile.c` | 8C1F722C | `ask_dic_short_word_deleted` | 150 | 22 |
| `ask_dicfile.c` | 8C1F72C2 | `ask_dic_mark_short_word` | 88 | 25 |
| `ask_dicfile.c` | 8C1F7598 | `ask_word_ref_add` | 140 | 54 |
| `ask_dicfile.c` | 8C1F769A | `ask_word_refs_set_flag` | 66 | 57 |
| `ask_dic_words.c` | 8C1F7ECC | `ask_dic_parse_words` | 178 | 88 |
| `ask_display.c` | 8C1F4BEE | `ask_fix_segment` | 150 | 6 |
| `ask_kana.c` | 8C1F3876 | `ask_symbol_to_jis` | 80 | 26 |
| `ask_number.c` | 8C1F8D02 | `ask_learning_enabled` | 6 | 1 |
| `ask_number.c` | 8C1F8D08 | `ask_number_word` | 68 | 2 |
| `ask_number.c` | 8C1F8D4C | `ask_number_format` | 386 | 186 |
| `ask_number.c` | 8C1F8ECE | `ask_number_candidates` | 148 | 113 |
| `ask_phrases.c` | 8C1F9D88 | `ask_add_class_word` | 76 | 4 |
| `ask_phrases.c` | 8C1F9DD4 | `ask_seg_find_phrases` | 170 | 17 |
| `ask_phrases.c` | 8C1F9E7E | `ask_extend_phrases` | 226 | 122 |
| `ask_reading.c` | 8C1F46FC | `ask_reading_to_form` | 640 | 193 |
| `ask_reading.c` | 8C1F49BE | `ask_reading_to_codes` | 338 | 38 |
| `ask_score_rules.c` | 8C1F332C | `ask_connection_score` | 380 | 354 |
| `ask_segwords.c` | 8C1F9674 | `ask_analyze` | 582 | 479 |
| `ask_segwords.c` | 8C1F98C4 | `ask_seg_bracket_span` | 138 | 81 |
| `ask_segwords.c` | 8C1F9944 | `ask_seg_tail_length` | 64 | 57 |
| `ask_segwords.c` | 8C1F997E | `ask_seg_match_affixes` | 88 | 80 |
| `ask_segwords.c` | 8C1F99D0 | `ask_seg_find_words` | 786 | 707 |
| `ask_segwords.c` | 8C1F9CD0 | `ask_make_word_nodes` | 108 | 22 |
| `ask_segwords.c` | 8C1F9D3C | `ask_word_list_append` | 78 | 68 |
| `ask_sysdic.c` | 8C1F7B64 | `ask_dic_open` | 132 | 2 |
| `ask_sysdic.c` | 8C1F7C22 | `ask_dic_lookup` | 358 | 166 |
| `ask_sysdic.c` | 8C1F7D88 | `ask_sysdic_lookup` | 324 | 71 |
| `ask_sysdic.c` | 8C1F7ECC | `ask_dic_parse_words` | 178 | 88 |
| `ask_sysdic.c` | 8C1F80A2 | `ask_sysdic_lookup_exact` | 200 | 10 |
| `ask_sysdic.c` | 8C1F8506 | `ask_dic_learn_word` | 334 | 2 |
| `ask_sysdic.c` | 8C1F87A2 | `ask_dic_add_word` | 350 | 174 |
| `ask_sysdic.c` | 8C1F894E | `ask_dic_delete_word` | 338 | 212 |
| `ask_sysdic.c` | 8C1F8AA0 | `ask_entry_remove_word` | 244 | 36 |
| `ask_udic.c` | 8C1F6694 | `ask_udic_flush` | 16 | 1 |
| `ask_udic.c` | 8C1F66DE | `ask_udic_clear_pages` | 46 | 14 |
| `ask_udic.c` | 8C1F672C | `ask_udic_node_alloc` | 30 | 1 |
| `ask_udic.c` | 8C1F6784 | `ask_udic_page_alloc` | 62 | 3 |
| `ask_udic.c` | 8C1F67C2 | `ask_udic_find` | 128 | 70 |
| `ask_udic.c` | 8C1F6846 | `ask_udic_recycle_page` | 240 | 180 |
| `ask_udic.c` | 8C1F6958 | `ask_udic_ref_to_ptr` | 28 | 18 |
| `ask_udic.c` | 8C1F6974 | `ask_udic_load` | 258 | 185 |
| `ask_udic.c` | 8C1F6A6A | `ask_udic_save` | 46 | 4 |
| `ask_udic.c` | 8C1F6A98 | `ask_udic_entry_size` | 56 | 1 |
| `ask_udic.c` | 8C1F6AD0 | `ask_udic_word_size` | 80 | 45 |
| `ask_udic.c` | 8C1F6B24 | `ask_udic_write_entry` | 112 | 1 |
| `ask_udic.c` | 8C1F6B94 | `ask_udic_append_word` | 128 | 1 |
| `ask_udic.c` | 8C1F6C14 | `ask_udic_learn` | 170 | 152 |
| `ask_udic.c` | 8C1F6CB8 | `ask_udic_lookup_prefix` | 216 | 192 |
| `ask_udic.c` | 8C1F6D86 | `ask_udic_lookup_exact` | 150 | 73 |
| `ask_udic.c` | 8C1F6E1C | `ask_udic_touch` | 162 | 141 |
| `ask_udic.c` | 8C1F6EC0 | `ask_udic_set_dirty` | 8 | 1 |
| `ask_udic.c` | 8C1F6EC8 | `ask_coded_length` | 44 | 1 |
| `ask_udic.c` | 8C1F6EF4 | `ask_encode_word` | 56 | 9 |
| `ask_udic.c` | 8C1F6F2C | `ask_decoded_length` | 60 | 49 |

Par fichier (near avant / après) : `ask_candidates.c` 6/6, `ask_candlist.c` 2/2, `ask_cmd.c` 5/5,
`ask_code.c` 5/5, `ask_comkan.c` 4/4, `ask_conn.c` 2/2, `ask_dic_words.c` 1/1, `ask_dicfile.c` 10/4,
`ask_display.c` 7/1, `ask_kana.c` 2/1, `ask_number.c` 4/4, `ask_phrases.c` 3/3, `ask_reading.c` 3/2,
`ask_romaji.c` 1/1, `ask_score_rules.c` 1/1, `ask_segwords.c` 7/7, `ask_sysdic.c` 10/9, `ask_udic.c`
21/21. `ask_dic_parse_words` (8C1F7ECC) est near dans deux fichiers (`ask_dic_words.c`, `ask_sysdic.c`).

## 3. Formes trouvées

- **P9.820** : `if (…) { …; return 2; } else if (…) { …; return 2; } else return 1;`.
- **P9.821** : locales sans `register` dans la seule fonction en cause (fichier K&R à `register`).
- **P9.822** : étiquette dans le premier bloc d'une chaîne, `goto` depuis les `else`.
- **P9.823** : `t = d = g; … strlen(t)` (copie rangée en pile et relue).
- **P9.824** : champs d'une structure globale écrits comme globales séparées.
- **P9.825** : globale propre (`ask_cmd_lock`) au lieu de `tableau[11]` (inverse de P9.785).
- **P9.826** : deux gardes et `p = &tab[i]` (l'indice devient le pointeur).
- **P9.827** : boucle par indice, `tab[i].c` lu et écrit, sans locale (deux pointeurs, base en pile).
- **P9.828** : `continue` dans un `for` : boucle non tournée (bra vers le test du bas), pool vidé après
  ce bra ; troisième source de P9.102. Elle lève l'écart de `ask_dic_reset_freq` attribué à P9.346.
- Applications : P9.602 (`register` sur `prev`) et P9.620 (`else if` après le retour) pour
  `ask_dic_block_get` ; P9.764 (`w += …` dans le test) pour `ask_page_fit_count` ; P9.623 (voisines de
  taille juste) pour `ask_learn_compound`, `ask_compound_clear`, `ask_learn_segment`.

## 4. Impasses (formes essayées)

- **`caseD_14` (9 → 7 octets en essai, non retenu)** : `break` après `ask_candidate_cursor--` rend le r2
  de l'adresse d'`ask_prev_page`, mais b, `cursor--` et `cursor++` gardent r1 (image r2). Essais : 20
  combinaisons de formes des cas 20 et 21, ordre des cases, déclaration `r` ôtée (sans effet),
  `register` sur n, b ou cmd, ordre des chargements de a/b/cmd, `switch (p[-1])`, retour dans le if,
  `-= 1`, accolades, casts de `p[1]`. La forme à 7 octets n'est pas versée (gain sans preuve).
- **`caseD_19` (8)** : non repris (720 ordres déjà essayés).
- **`ask_dic_open` (2)** : retirer `r =` de `ask_dic_read_header` (sans effet), `r = …` sur
  `ask_dic_read_index`, `r = f(); if (r)` à part, `if (r != -1) return -8; return -7;`, ternaire, `else`
  sur le `return -8` (12 octets, P9.767).
- **`ask_dic_learn_word` (2)** : `w <= 3` seul ou `w < 4` (273 octets), parenthèses, casts, `-1L`,
  ordre `-1 == ref`, `else if` sur l'appel, deux `if` avec `return 3`, `page = …` à part, locale `r`.
- **`ask_fix_segment` (6)** : adresse d'`ask_dispatch_state` dans r0 et 3 dans r1 chez l'image. Essais :
  32 formes `register` (i, keep, p, cur, next), `> 2`, `3 <=`, ordre des tests, `!(a && b)`, casts.
  Tableau à indice constant (P9.785) non essayé ici (le même test passe dans `ask_learn_conversion`).
- **`ask_word_refs_set_flag` (57)** : base dans r14 et p dans r13 (image : r13, r14). Essais : 32 formes
  `register` (list, n, flag, i, k), `!= 0`, `0 <`, locale `r = 0` rendue, pointeur `r = &tab[k]`.
- **`ask_word_ref_add` (54)** : boucle par indice (pas de réduction en pointeur, 154 octets), 1 920
  formes ordre × `register` de p, i, free, base (53 octets au mieux).
- **`ask_pop_best_source` (10)** : `n` `volatile` (deux formes), affectation directe sans `f`, `f = n->w1`,
  `best->cands->w1`.
- **`ask_page_fit_count` (13)** : `mov #9,r12` avant `mov r11,r13`. 24 ordres des déclarations × 4
  initialisations, `while`, `++n`, `n++` dans le `for`, `3 + f()`, sans `lim`. Le reste est le pool
  commun 8C1F4530, décalé par `ask_format_candidate_page` et `ask_candidate_to_codes` (near).
- **`ask_udic_find` (70)** : copie `unsigned char c` (`c = e[2]; klen = c;` ou `klen = c = e[2]`,
  `register` ou non, `int`), `b` `volatile` (49 octets, rend le retour juste), `b` dans l'indice du
  `for`, `table + b`, 96 combinaisons `register` ; SHC fusionne toujours `c` et `klen`.
- **`ask_udic_ref_to_ptr` (18)**, **`ask_udic_clear_pages` (14)** : neuf et sept formes (expression
  unique, `&tab[page][off]`, casts, pointeur de parcours, locale zéro) sans gain.
- **`ask_sysdic_lookup_exact` (10)**, **`ask_char_to_codes` (6)**, **`ask_is_jis_code` (7)** : non repris.
- **`ask_symbol_to_jis` (26)** : 15 formes des deux comparaisons (ordre, `c & 0xFF`, cast) : l'ordre des
  invariants sortis ne change pas.
- **`comkan_kouho_kind` (8)** : `comkan_tab[0]` (P9.785, 0/6 dans le fichier), `(&g)[0]`, `*&g`.
- **`ask_number_format`** : la forme retenue (taille juste) garde un cadre de 24 (image 28) ; 2 et 1 ne
  sont pas gardés dans r8 et r12.
- **`ask_seg_first_candidate` (8)** : 64 combinaisons `register` (len, p, best, bf, w, sg) sans gain.
- **`ask_dic_short_word_deleted` (22)** : l'image vide le pool long après le premier `bra` ; non repris.

## 5. Points à vérifier par l'agent principal

- `symbols/proofs.csv` non touché : 15 preuves à ajouter (§0).
- `ask_cmd_lock` (8C4F40C0) est un nom local d'`ask_cmd.c`, repris en `@sym` dans `ask_display.c` et
  `ask_reading.c` ; `ask_phrases.c` l'appelle `dat_8c4f40c0`. Pas de nom dans symbols/globals.csv.
- `dat_8c4f421e` et `dat_8c4f4220` : noms de position (octets sans nom dans globals.csv). Les champs
  de `ask_learn_entry` (8C4F4218) sont lus ailleurs comme une structure : à garder en tête si l'on
  type la globale.
- P9.828 corrige la lecture de l'écart d'`ask_dic_reset_freq` (attribué à P9.346 en phase 99) ; la
  ligne de P9.346 n'est pas modifiée (consigne).
- `ask_word_refs_set_flag` reste near avec plus d'octets différents qu'avant, à dessein (§0).

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : 1 362 fichiers, 0 échec, 0 erreur ; 14 306
  fonctions recompilées identiques.
- `python3 tools/check_proofs_symbols.py -v` : 14 238 fonctions prouvées, 0 contradiction.
- `mw_compare.py` : `ask_kana.c` 7/7, `ask_display.c` 11/11, `ask_reading.c` 3/3, `ask_dicfile.c` 29/29,
  `ask_sysdic.c` 19/19, `ask_candidates.c` 23/23.

## 7. Auto-contrôle (graine 2026)

Tirage de 20 étiquettes parmi les 119 des sept fichiers modifiés (`random.seed(2026)`). Contrôle :
nom égal à celui de `symbols/functions.csv` ; `@addr` en MATCH ; `near` hors MATCH (« ? » : non
compilée en `@addr`).

| Fichier | Étiquette | Adresse | Nom du C | Nom de functions.csv | mw_compare | Verdict |
|---|---|---|---|---|---|---|
| ask_candidates.c | @addr | 8C1F420A | `ask_candidate_next_b` | `ask_candidate_next_b` | MATCH | OK |
| ask_dicfile.c | @addr | 8C1F716C | `ask_dic_write_header` | `ask_dic_write_header` | MATCH | OK |
| ask_display.c | @addr | 8C1F4BD2 | `ask_segment_codes` | `ask_segment_codes` | MATCH | OK |
| ask_display.c | near | 8C1F4BEE | `ask_fix_segment` | `ask_fix_segment` | ? | OK |
| ask_number.c | near | 8C1F8D02 | `ask_learning_enabled` | `ask_learning_enabled` | ? | OK |
| ask_sysdic.c | near | 8C1F87A2 | `ask_dic_add_word` | `ask_dic_add_word` | ? | OK |
| ask_candidates.c | @addr | 8C1F40F0 | `ask_append_unique_candidate` | `ask_append_unique_candidate` | MATCH | OK |
| ask_sysdic.c | near | 8C1F894E | `ask_dic_delete_word` | `ask_dic_delete_word` | ? | OK |
| ask_candidates.c | @addr | 8C1F465E | `ask_prev_candidate_wrap` | `ask_prev_candidate_wrap` | MATCH | OK |
| ask_sysdic.c | near | 8C1F8AA0 | `ask_entry_remove_word` | `ask_entry_remove_word` | ? | OK |
| ask_kana.c | @addr | 8C1F38C6 | `ask_kana_code` | `ask_kana_code` | MATCH | OK |
| ask_kana.c | @addr | 8C1F39C8 | `ask_takes_handakuten` | `ask_takes_handakuten` | MATCH | OK |
| ask_display.c | @addr | 8C1F4F44 | `ask_compound_clear` | `ask_compound_clear` | MATCH | OK |
| ask_dicfile.c | @addr | 8C1F7562 | `ask_dic_cache_flush` | `ask_dic_cache_flush` | MATCH | OK |
| ask_sysdic.c | @addr | 8C1F816A | `ask_dic_best_word` | `ask_dic_best_word` | MATCH | OK |
| ask_display.c | @addr | 8C1F5008 | `ask_make_learn_entry` | `ask_make_learn_entry` | MATCH | OK |
| ask_display.c | @addr | 8C1F4E76 | `ask_learn_conversion` | `ask_learn_conversion` | MATCH | OK |
| ask_sysdic.c | @addr | 8C1F8654 | `ask_entry_clear_freq` | `ask_entry_clear_freq` | MATCH | OK |
| ask_sysdic.c | near | 8C1F7C22 | `ask_dic_lookup` | `ask_dic_lookup` | ? | OK |
| ask_sysdic.c | near | 8C1F80A2 | `ask_sysdic_lookup_exact` | `ask_sysdic_lookup_exact` | ? | OK |

Résultat : 20/20.
