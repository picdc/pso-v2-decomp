# Phase 99, lot 2 : near des fichiers `ask_*.c` (IME ASK, îlots SHC)

Compilateur : Hitachi SHC 5.1r13, `-fpu=single -macsave=0 -size`. Plage de patterns : P9.760 à P9.779
(P9.760 à P9.767 utilisés). Lot terminé (pas de point de reprise).

## 0. Bilan

- **13 preuves nouvelles** (`near` passées en `@addr`) :
  - `ask_sysdic.c` : 18/18 (avant 15/15) ; `ask_entry_collect_words` 8C1F83DE,
    `ask_udic_learn_word` 8C1F8B94, `ask_udic_learn_candidate` 8C1F8C12 ;
  - `ask_dicfile.c` : 23/23 (avant 15/15) ; `ask_dic_init_caches` 8C1F7080, `ask_dic_index_search`
    8C1F731A, `ask_dic_index_match` 8C1F73B4, `ask_dic_index_prefix_len` 8C1F73E8,
    `ask_dic_cache_init` 8C1F7446, `ask_dic_block_read` 8C1F74C8, `ask_dic_block_dirty` 8C1F7558,
    `ask_dic_cache_flush` 8C1F7562 ;
  - `ask_score_leaf.c` (1/1 de plus) et `ask_score_rules.c` : `ask_is_bracket_phrase` 8C1F330C, prouvée
    dans les deux fichiers (une seule fonction, deux étiquettes justes).
- `near` des fichiers `ask_*.c` : 107 avant, 94 après (93 recompilées, plus `ask_romaji_parse` hors
  compilation).
- `near` rapprochées sans passer :
  - `ask_entry_remove_word` : 252 octets contre 244 avant ; taille juste maintenant (36 octets
    différents, 178 avant). Les deux fonctions suivantes (8C1F8B94, 8C1F8C12) passent.
  - `ask_dic_block_get` : taille juste (92 ; 94 avant), 15 octets (84 avant). Quatre voisines passent.
  - `ask_dic_learn_word` : 2 octets (38 avant).
- docs/45 : P9.760 à P9.767 (après P9.724), huit lignes d'index (après celle de P9.724).

## 1. Fichiers modifiés

- `tests/mwshc/shc/ask_sysdic.c` : gardes `if (!ask_learning_flag) return 3;` (P9.724) dans
  `ask_udic_learn_word`, `ask_udic_learn_candidate` et `ask_dic_learn_word` ; `ask_entry_remove_word`
  réécrite (paramètre `p`, P9.760 ; `n = p - s;` à part, P9.762) ; `ask_entry_collect_words` (P9.761) ;
  `if (c && c == mx)` (P9.766) ; commentaires de `ask_dic_delete_word` (essais).
- `tests/mwshc/shc/ask_dicfile.c` : `ask_dic_cache_init` (P9.765), `ask_dic_block_get` (`for (;;)`,
  P9.662), `ask_dic_index_search` (`else if`, P9.767), `ask_dic_index_match` (P9.763),
  `ask_dic_index_prefix_len` (P9.764).
- `tests/mwshc/shc/ask_score_leaf.c`, `tests/mwshc/shc/ask_score_rules.c` : `ask_is_bracket_phrase`
  (P9.764).
- `docs/45-codegen-patterns.md` (P9.760 à P9.767), ce document.

## 2. Recensement des near restantes

Chaque `near` est compilée en `@addr` dans une copie au brouillon (fichier entier, après les
changements). Taille SHC : octets de la fonction et de son pool. Octets différents : sortie de
`tools/mw_compare.py`. `ask_romaji_parse` (8C1F50B0) est hors compilation (`#if 0`) et n'est pas
mesurée.

| Fichier | Adresse | Fonction | Taille SHC | Octets différents |
|---|---|---|---|---|
| `ask_candidates.c` | 8C1F3A84 | `ask_seg_first_candidate` | 222 | 8 |
| `ask_candidates.c` | 8C1F3CF8 | `ask_phrase_candidates` | 206 | 71 |
| `ask_candidates.c` | 8C1F402E | `ask_pop_best_source` | 100 | 10 |
| `ask_candidates.c` | 8C1F42F8 | `ask_format_candidate_page` | 202 | 95 |
| `ask_candidates.c` | 8C1F4424 | `ask_candidate_to_codes` | 104 | 65 |
| `ask_candidates.c` | 8C1F44D0 | `ask_page_fit_count` | 156 | 17 |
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
| `ask_dic_words.c` | 8C1F7ECC | `ask_dic_parse_words` | 178 | 88 |
| `ask_dicfile.c` | 8C1F722C | `ask_dic_short_word_deleted` | 150 | 22 |
| `ask_dicfile.c` | 8C1F72C2 | `ask_dic_mark_short_word` | 88 | 25 |
| `ask_dicfile.c` | 8C1F74FC | `ask_dic_block_get` | 92 | 15 |
| `ask_dicfile.c` | 8C1F7598 | `ask_word_ref_add` | 140 | 54 |
| `ask_dicfile.c` | 8C1F7626 | `ask_word_ref_get` | 56 | 41 |
| `ask_dicfile.c` | 8C1F7654 | `ask_word_refs_max_flag` | 96 | 89 |
| `ask_dicfile.c` | 8C1F769A | `ask_word_refs_set_flag` | 68 | 46 |
| `ask_dicfile.c` | 8C1F76DE | `ask_word_ref_release` | 40 | 26 |
| `ask_dicfile.c` | 8C1F7702 | `ask_word_refs_drop_page` | 38 | 38 |
| `ask_dicfile.c` | 8C1F772E | `ask_word_refs_drop` | 42 | 42 |
| `ask_display.c` | 8C1F4BEE | `ask_fix_segment` | 150 | 8 |
| `ask_display.c` | 8C1F4D12 | `ask_learn_segment` | 262 | 12 |
| `ask_display.c` | 8C1F4E18 | `ask_learn_compound` | 94 | 5 |
| `ask_display.c` | 8C1F4E76 | `ask_learn_conversion` | 208 | 118 |
| `ask_display.c` | 8C1F4F44 | `ask_compound_clear` | 74 | 67 |
| `ask_display.c` | 8C1F4F8C | `ask_compound_append` | 122 | 100 |
| `ask_display.c` | 8C1F5008 | `ask_make_learn_entry` | 142 | 94 |
| `ask_kana.c` | 8C1F3876 | `ask_symbol_to_jis` | 80 | 26 |
| `ask_kana.c` | 8C1F38D4 | `ask_jis_to_hankaku` | 176 | 2 |
| `ask_number.c` | 8C1F8D02 | `ask_learning_enabled` | 6 | 1 |
| `ask_number.c` | 8C1F8D08 | `ask_number_word` | 68 | 2 |
| `ask_number.c` | 8C1F8D4C | `ask_number_format` | 396 | 345 |
| `ask_number.c` | 8C1F8ECE | `ask_number_candidates` | 150 | 116 |
| `ask_phrases.c` | 8C1F9D88 | `ask_add_class_word` | 76 | 4 |
| `ask_phrases.c` | 8C1F9DD4 | `ask_seg_find_phrases` | 170 | 17 |
| `ask_phrases.c` | 8C1F9E7E | `ask_extend_phrases` | 226 | 122 |
| `ask_reading.c` | 8C1F46FC | `ask_reading_to_form` | 640 | 193 |
| `ask_reading.c` | 8C1F497C | `ask_engine_reset` | 66 | 14 |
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
| `ask_sysdic.c` | 8C1F86A8 | `ask_dic_reset_freq` | 156 | 38 |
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
`ask_code.c` 5/5, `ask_comkan.c` 4/4, `ask_conn.c` 2/2, `ask_dic_words.c` 1/1, `ask_dicfile.c` 18/10,
`ask_display.c` 7/7, `ask_kana.c` 2/2, `ask_number.c` 4/4, `ask_phrases.c` 3/3, `ask_reading.c` 3/3,
`ask_romaji.c` 1/1, `ask_score_leaf.c` 1/0, `ask_score_rules.c` 2/1, `ask_segwords.c` 7/7,
`ask_sysdic.c` 13/10, `ask_udic.c` 21/21 (22 lignes `near` dans le fichier, dont une dans un texte).

Les écarts de 1 à 4 octets d'`ask_udic.c`, `ask_number.c`, `ask_cmd.c`, `ask_candlist.c`,
`ask_phrases.c` et `ask_display.c` sont des déplacements de pool ou de `bsr` : ils dépendent de
voisines de taille fausse (`ask_udic_find` 4 octets de moins, `ask_udic_recycle_page` 4 de plus,
`ask_number_format` 10 de plus, etc.).

## 3. Formes trouvées

- **P9.760** : `ask_entry_remove_word` prend le paramètre `p` et fait `e = p;` après la lecture de la
  taille. La copie du paramètre et le pointeur `e + 2` gardé en pile sont ceux de l'image.
- **P9.761** : `s = *p; p++;` et `cls == *w` (`ask_entry_collect_words`).
- **P9.762** : `n = p - s;` avant le test : `n` passe en registre, `w` en pile comme dans l'image.
- **P9.763** : `if (s[k] == 0) return 0; return 1;`.
- **P9.764** : affectation dans le test (`if ((k = f()) >= 4)`, `if ((w = ph->word) != 0)`).
- **P9.765** : `tete = tableau; for (p = tableau; …)`.
- **P9.766** : `if (c && c == mx)` (double `extu.b`).
- **P9.767** : chaque `else` après un `return` inverse l'alternance r2/r3 des adresses d'appel qui
  suivent (grille de 16 formes sur `ask_dic_open`).
- Application de P9.724 : la garde `if (!flag) return 3;` rend le r2 de l'adresse de `ask_dic_file`
  (`ask_udic_learn_word`, `ask_udic_learn_candidate`).
- Application de P9.662 : `ask_dic_block_get` en `for (;;)` avec `return` dans le cas trouvé et `break`
  vers le cas absent, placé après la boucle.

## 4. Impasses (formes essayées)

- **`ask_dic_open` (2 octets)** : r2 attendu pour le seul appel de `ask_dic_read_header`. Grille de 16
  formes (`else` sur quatre sites), ternaires et `goto` dans la condition, `r = …` dans la condition,
  nouvelle variable : chaque forme inverse soit aucun appel, soit toute la suite (P9.767).
- **`ask_entry_remove_word` (36 octets)** : `sz` dans r10 et `s` dans r8 (image : r8 et r10) ; `e[0]`
  lu avant `e[1]`. Essais : `register` sur six locales (64 combinaisons, toutes plus mauvaises), ordre
  des déclarations (sans effet), `for (;;)`, `for (prev = p; …; prev = p)`, `(sz - n) % 256`,
  `skip(s, end)`, `p[0] + p[1] * 256`, `(p[1] << 8) + p[0]`.
- **`ask_dic_delete_word` (212 octets)** : cadre 88 contre 84. L'image garde le résultat
  d'`ask_entry_remove_word` dans r12 (le registre du 0 de la boucle) et l'adresse de `buf` dans r8.
  Essais : variable séparée pour ce résultat, `b = buf` ou `strncpy(b = buf, …)`, `register` sur six
  locales (64 combinaisons).
- **`ask_sysdic_lookup_exact` (10 octets)** : sans `q`, copie `short l = len`, ordre de `q`, `kl`
  `unsigned char` ou `int` : aucun gain.
- **`ask_dic_block_get` (15 octets)** : adresse de la tête dans r4 et `prev` dans r5 (image : r5, r4).
  Essais : place et forme de `prev = 0`, `for (p = tete;; p = p->next)`, `while (1)`, test
  `p->next != 0` avec `else break` ; versions 5.0r26 à 5.1r13 (aucune ne fait mieux).
- **`ask_dic_learn_word` (2 octets)** : r2/r3 de l'adresse d'`ask_word_ref_get`. Essais : `else` après
  les retours (quatre sites), `else if` sur l'appel, `return 3;` en fin du cas `ref == -1`, `page = …`
  à part.
- **`ask_word_ref_add` (54 octets)** : l'image saute r12 et garde la base en pile. Essais : locale
  `register` inutilisée, base `volatile` (146 octets), base `register`.
- **`ask_udic_find` (70 octets)** : l'image garde `e[2]` (r10) et sa copie `short` (r13), `b` en pile non
  décalé. Essais : copie `unsigned char c` (`register` ou non, trois formes d'affectation), `b` `short`
  (43 octets mais 132 octets de long), `int klen`, sans `klen`, `register int b`, test
  `if ((r = strncmp(…)) == 0)`.
- **`ask_is_jis_code` (7 octets)** : `register unsigned char h = c >> 8` donne 4 octets (octet bas dans
  r1 au lieu de r0) ; 50 formes (`h`, `l` en `char`, `short`, `int`, affectations dans le test, masque
  `& 0xFF`). Non retenu : forme `register` sans preuve.
- **`comkan_kouho_kind` (8 octets)** : `comkan_kind_index` `volatile` casse tout le fichier (0/9).
- **`ask_fix_segment` (8 octets)** : `ask_dispatch_state` `volatile` sans effet.
- **`ask_entry_collect_words`** : 32 formes du test `*p <= 11` avant la forme juste (P9.761).
- **`ask_seg_find_words` (786 contre 768)** : non réécrite. Constats : l'appel d'`ask_add_class_word`
  est un `bsr` ; écrire cette fonction dans `ask_segwords.c` (après `ask_word_list_append`) donne
  782 octets. L'image garde `sg` dans r8 et appelle `ask_char_attr_80` par le pool à chaque tour ; SHC
  met l'adresse d'`ask_char_attr_80` (puis celle d'`ask_reading_buffer`) dans r8 et range `sg` en
  pile. La boucle de `k` utilise r4/r5 puis recopie `k` dans r10 ; ici `k` est dans r10 et `q` en pile.
  `n == 0` est un `cmp/hi` sur 0 dans l'image (`n <= 0` non signé, 786 octets). `register` sur `sg`
  donne 838 octets. Les pools 8C1F991C et 8C1F9A90 restent mal placés.
- **`ask_dic_short_word_deleted`, `ask_dic_mark_short_word`** : non reprises (pool vidé plus tôt dans
  l'image).

## 5. Points à vérifier par l'agent principal

- `symbols/proofs.csv` non touché : 13 preuves à ajouter (§0). `ask_is_bracket_phrase` 8C1F330C a deux
  fichiers de preuve.
- Le recensement de docs/201-units-95-lot2.md disait le pool 8C1F8970 « absent » dans
  `ask_dic_delete_word`. C'est un effet d'affichage : `mw_compare.py --diff` aligne les deux colonnes
  ligne à ligne, et un pool de longueur différente décale la suite. Le pool est bien à 8C1F8970.
- P9.760 et P9.762 sont des formes « taille seulement » (near de 36 octets).
- P9.767 précise P9.100 et P9.620 : leurs lignes ne sont pas modifiées (consigne).
- `ask_dic_block_get` et `ask_entry_remove_word` gardent une forme de taille juste : leurs voisines
  passent grâce à elles.

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : 1 362 fichiers, 0 échec, 0 erreur ; 14 264
  fonctions recompilées identiques.
- `python3 tools/check_proofs_symbols.py -v` : 14 196 fonctions prouvées, 0 contradiction.
- `mw_compare.py` : `ask_sysdic.c` 18/18, `ask_dicfile.c` 23/23, `ask_score_leaf.c` 2/2,
  `ask_score_rules.c` 9/9.

## 7. Auto-contrôle (graine 2026)

Tirage de 20 étiquettes parmi les 73 des quatre fichiers modifiés (`random.seed(2026)`). Contrôle :
nom égal à celui de `symbols/functions.csv` ; `@addr` en MATCH ; `near` hors MATCH (« ? » : non
compilée en `@addr`).

| Fichier | Étiquette | Adresse | Nom du C | Nom de functions.csv | mw_compare | Verdict |
|---|---|---|---|---|---|---|
| ask_dicfile.c | @addr | 8C1F73E8 | `ask_dic_index_prefix_len` | `ask_dic_index_prefix_len` | MATCH | OK |
| ask_score_rules.c | @addr | 8C1F330C | `ask_is_bracket_phrase` | `ask_is_bracket_phrase` | MATCH | OK |
| ask_sysdic.c | near | 8C1F7C22 | `ask_dic_lookup` | `ask_dic_lookup` | ? | OK |
| ask_sysdic.c | near | 8C1F7D88 | `ask_sysdic_lookup` | `ask_sysdic_lookup` | ? | OK |
| ask_dicfile.c | @addr | 8C1F731A | `ask_dic_index_search` | `ask_dic_index_search` | MATCH | OK |
| ask_dicfile.c | near | 8C1F7654 | `ask_word_refs_max_flag` | `ask_word_refs_max_flag` | ? | OK |
| ask_sysdic.c | @addr | 8C1F83DE | `ask_entry_collect_words` | `ask_entry_collect_words` | MATCH | OK |
| ask_sysdic.c | @addr | 8C1F8CBE | `ask_word_ref_release_wrap` | `ask_word_ref_release_wrap` | MATCH | OK |
| ask_sysdic.c | @addr | 8C1F8744 | `ask_entry_max_freq` | `ask_entry_max_freq` | MATCH | OK |
| ask_dicfile.c | near | 8C1F76DE | `ask_word_ref_release` | `ask_word_ref_release` | ? | OK |
| ask_dicfile.c | @addr | 8C1F6FC8 | `ask_file_open` | `ask_file_open` | MATCH | OK |
| ask_score_rules.c | @addr | 8C1F329A | `ask_score_next_phrases` | `ask_score_next_phrases` | MATCH | OK |
| ask_dicfile.c | @addr | 8C1F6FEC | `ask_set_dic_name` | `ask_set_dic_name` | MATCH | OK |
| ask_dicfile.c | @addr | 8C1F7020 | `ask_dic_file_close` | `ask_dic_file_close` | MATCH | OK |
| ask_dicfile.c | @addr | 8C1F7476 | `ask_dic_block_write` | `ask_dic_block_write` | MATCH | OK |
| ask_sysdic.c | @addr | 8C1F832C | `ask_dic_all_words` | `ask_dic_all_words` | MATCH | OK |
| ask_dicfile.c | @addr | 8C1F6FF8 | `ask_dic_file_open` | `ask_dic_file_open` | MATCH | OK |
| ask_sysdic.c | near | 8C1F80A2 | `ask_sysdic_lookup_exact` | `ask_sysdic_lookup_exact` | ? | OK |
| ask_sysdic.c | near | 8C1F86A8 | `ask_dic_reset_freq` | `ask_dic_reset_freq` | ? | OK |
| ask_sysdic.c | @addr | 8C1F8900 | `ask_block_end` | `ask_block_end` | MATCH | OK |

Résultat : 20/20.
