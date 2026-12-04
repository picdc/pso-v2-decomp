# Phase 101, lot 1 : near des fichiers `ask_*.c` (IME ASK, îlots SHC), un lot

Compilateur : Hitachi SHC 5.1r13, `-fpu=single -macsave=0 -size`. Plage de patterns : P9.860 à P9.889
(P9.860 à P9.862 utilisés). Lot terminé (pas de point de reprise).

## 0. Bilan

- **8 preuves nouvelles** :
  - `ask_sysdic.c` (19 → 22) : `ask_learning_enabled` 8C1F8D02, `ask_number_word` 8C1F8D08,
    `ask_number_candidates` 8C1F8ECE (P9.860 : les fonctions de `ask_number.c` sont dans l'objet de
    `ask_sysdic.c`, recopiées en fin de fichier ; `ask_number_format` y est near) ;
  - `ask_cmd.c` (14 → 15) : `ask_dispatch` 8C1F5C28 (P9.861, forme de `caseD_f`) ;
  - `ask_udic.c` (8 → 12) : `ask_udic_set_dirty` 8C1F6EC0, `ask_coded_length` 8C1F6EC8,
    `ask_encode_word` 8C1F6EF4, `ask_decoded_length` 8C1F6F2C (P9.862, P9.47).
- Étiquettes `near` des fichiers `ask_*.c` : 79 avant, 75 après (5 passées, 1 nouvelle :
  `ask_number_format` dans `ask_sysdic.c`). Les trois `near` de `ask_number.c` prouvées dans
  `ask_sysdic.c` restent `near` dans `ask_number.c` (seul, l'objet y commence à 0 modulo 4).
- `near` rapprochées sans passer : `caseD_f` 178 → 135 octets ; `ask_number_candidates` (dans
  `ask_number.c`) 113 → 71 ; `ask_is_jis_code` 7 → 3 ; `ask_udic_touch` 141 → 135 (168 octets, image
  164, voir §4).
- docs/45 : P9.860 à P9.862 (après P9.842), trois lignes d'index (après celle de P9.842).
- Rendement : 8 fonctions, 516 octets ; environ 230 appels d'outils, ~6 M jetons d'entrée cumulés
  (estimation, cache compris), environ 3 h.

## 1. Fichiers modifiés

- `tests/mwshc/shc/ask_sysdic.c` : fin de fichier = recopie de `ask_number.c` (trois `@addr`, une
  `near`) ; ligne de `@hypothesis` ajoutée.
- `tests/mwshc/shc/ask_number.c` : `ask_number_candidates` (locales sans `register` P9.821,
  `continue` P9.828, `if (r = f())` P9.842) ; commentaires ; ligne de `@hypothesis`.
- `tests/mwshc/shc/ask_cmd.c` : `caseD_f` (borne `(unsigned short *)ask_candidate_text + 512`),
  `ask_dispatch` en `@addr`.
- `tests/mwshc/shc/ask_udic.c` : `ask_udic_touch` (`volatile long page`, `register int klen`),
  `ask_encode_word` (`register unsigned char *q`), quatre `@addr` ; commentaires de `ask_udic_load`,
  `ask_udic_find`, `ask_udic_recycle_page`.
- `tests/mwshc/shc/ask_code.c` : `ask_is_jis_code` (retour de l'expression, near à 3 octets).
- `tests/mwshc/shc/ask_display.c`, `tests/mwshc/shc/ask_candidates.c` : commentaires (essais).
- `docs/45-codegen-patterns.md` (P9.860 à P9.862), ce document.

## 2. Recensement des near avec écart (après)

Fichiers modifiés seulement ; les autres fichiers gardent le tableau de docs/203-units-97-lot2.md §2.
Taille SHC : octets compilés (pool compris). Octets différents : `tools/mw_compare.py` sur une copie où
chaque `near` devient `@addr`.

| Fichier | Adresse | Fonction | Taille SHC | Octets différents |
|---|---|---|---|---|
| `ask_cmd.c` | 8C1F5C4E | `caseD_f` | 258 | 135 |
| `ask_cmd.c` | 8C1F5E2C | `caseD_14` | 192 | 9 |
| `ask_cmd.c` | 8C1F5FE4 | `caseD_19` | 184 | 8 |
| `ask_cmd.c` | 8C1F60FC | `caseD_1e` | 368 | 182 |
| `ask_code.c` | 8C1F775C | `ask_is_jis_code` | 40 | 3 |
| `ask_code.c` | 8C1F77DE | `ask_char_to_codes` | 134 | 6 |
| `ask_code.c` | 8C1F79E4 | `ask_codes_to_sjis` | 180 | 122 |
| `ask_code.c` | 8C1F7A96 | `ask_sjis_to_jis` | 90 | 27 |
| `ask_code.c` | 8C1F7AF0 | `ask_jis_to_sjis` | 116 | 87 |
| `ask_number.c` | 8C1F8D02 | `ask_learning_enabled` | 6 | 1 (prouvée dans `ask_sysdic.c`) |
| `ask_number.c` | 8C1F8D08 | `ask_number_word` | 68 | 1 (prouvée dans `ask_sysdic.c`) |
| `ask_number.c` | 8C1F8D4C | `ask_number_format` | 386 | 186 |
| `ask_number.c` | 8C1F8ECE | `ask_number_candidates` | 144 | 71 (prouvée dans `ask_sysdic.c`) |
| `ask_sysdic.c` | 8C1F7B64 | `ask_dic_open` | 132 | 2 |
| `ask_sysdic.c` | 8C1F7C22 | `ask_dic_lookup` | 358 | 166 |
| `ask_sysdic.c` | 8C1F7D88 | `ask_sysdic_lookup` | 324 | 71 |
| `ask_sysdic.c` | 8C1F7ECC | `ask_dic_parse_words` | 178 | 88 |
| `ask_sysdic.c` | 8C1F80A2 | `ask_sysdic_lookup_exact` | 200 | 10 |
| `ask_sysdic.c` | 8C1F8506 | `ask_dic_learn_word` | 334 | 2 |
| `ask_sysdic.c` | 8C1F87A2 | `ask_dic_add_word` | 350 | 174 |
| `ask_sysdic.c` | 8C1F894E | `ask_dic_delete_word` | 338 | 212 |
| `ask_sysdic.c` | 8C1F8AA0 | `ask_entry_remove_word` | 244 | 36 |
| `ask_sysdic.c` | 8C1F8D4C | `ask_number_format` | 386 | 185 |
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
| `ask_udic.c` | 8C1F6E1C | `ask_udic_touch` | 168 | 135 |

Par fichier (near avant / après) : `ask_cmd.c` 5/4, `ask_number.c` 4/4 (3 prouvées ailleurs),
`ask_sysdic.c` 9/10, `ask_udic.c` 21/17 ; les autres inchangés (total 79 → 75).

Chaînes de dépendance relevées dans `ask_udic.c` (les écarts d'une octet sont des `bsr`/`bra` ou des
`mov.l` vers un pool, fixés par les tailles des near) : `ask_udic_node_alloc` et `ask_udic_page_alloc`
dépendent de `ask_udic_find` (−4) ; `ask_udic_flush` de `find` + `recycle_page` + `load` (−4, +4, +12) ;
`ask_udic_entry_size`, `write_entry`, `append_word` de `learn` + `lookup_prefix` + `touch` (+6, +10,
+4) ; `ask_udic_save` du pool de `ask_udic_word_size`, qui dépend de `load`. `ask_udic_init` (prouvée)
ne passe que parce que les écarts de `find` (−4) et `recycle_page` (+4) se compensent.

## 3. Formes trouvées

- **P9.860** : fichier qui commence à 2 modulo 4 = suite de l'objet précédent (`ask_number.c` dans
  l'objet de `ask_sysdic.c`). Seul, le pool 8C1F8F18 perd le bourrage `0x0000`.
- **P9.861** : borne `(unsigned short *)tab + 512` au lieu de `(unsigned short *)(tab + 1024)` : plus
  de mot `0x0400` dans le pool commun, `ask_dispatch` passe.
- **P9.862** : somme des écarts de taille des near multiple de 4 : le pool interne de
  `ask_decoded_length` s'aligne ; quatre fonctions passent (avec P9.47 pour `ask_encode_word`).
- Applications : P9.821, P9.828, P9.842 (`ask_number_candidates`) ; P9.703 (`page` `volatile`,
  `ask_udic_touch`) ; P9.47 (`unsigned char *q`, `ask_encode_word`).
- Observé, non versé : `register int klen` (avec `(short)klen` aux usages) rend `extu.b` une fois puis
  `exts.w` à chaque usage, comme l'image, dans `ask_udic_load`, `ask_udic_touch`,
  `ask_udic_recycle_page` ; mais SHC 5.1r13 garde alors `(short)klen` dans un registre sauvé ou en
  pile (CSE à travers l'appel de `strncpy`), l'image refait `exts.w`. C'est l'écart commun de ces
  quatre near.

## 4. Impasses (formes essayées)

- **`ask_udic_find` (70)** : b `volatile` et c (`unsigned char`) / klen (`short`) séparés : taille juste
  (132, 88 octets), `node_alloc` et `page_alloc` passent mais `ask_udic_init` casse (il faut aussi
  `recycle_page` à 236) : non retenu. `kl` short puis `klen = kl` (forme de
  `ask_sysdic_lookup_exact`) : 16 combinaisons `register`/`volatile`, 60 octets au mieux (130).
- **`ask_udic_recycle_page` (180)** : seul écart, `(short)klen` gardé dans r9 (r8 sauvé en plus).
- **`ask_udic_load` (185)** : `int klen` et 15 ordres/`register` : 250 octets, 178 différents ;
  `if (0) ask_udic_dirty = 0;` (piste 2 du coordinateur) donne la taille juste (246) et fait passer
  `flush` et `save` mais casse `ask_udic_entry_ref` (prouvée) : non retenu.
- **`ask_udic_touch`** : forme retenue à 168 octets (image 164) : `(short)klen` rangé en pile (cadre
  96 contre 92). Essais : `short klen` sans cast, klen non `register`, `char buf`, `*(buf + klen)`,
  `int len` avec cast, `register ref`. La forme non `volatile` (162) a la somme des écarts à 2 modulo 4.
- **`caseD_f` (135)** : `unsigned short ask_candidate_text[512]` (même code), `n` sans `volatile`
  (193), `&ask_candidate_text[1024]`, `(unsigned char *)d < …` (178), `if (0) … = 1;` une et deux fois
  (152, 221), `(void)&n` (208).
- **`ask_fix_segment` (6)** : `(&ask_dispatch_state)[0]`, `*&`, `(int)`, `3L`, `+ 0`, `!(a != 1 && b <
  3)` sans effet ; tableau fictif à 8C4F96E0 (P9.785) : 15 octets et quatre voisines cassées.
- **`ask_is_jis_code` (3)** : retour de l'expression retenu (l'octet bas dans r0) ; reste `extu.b
  r5,r5` (image r7). Essais : if imbriqués, locale h (`unsigned short`, `unsigned char`, `int`,
  `register`), h et l, `c & 0xFF` (44 octets), ternaire (3), tests inverses.
- **`ask_pop_best_source` (10)** : `(void)&n` en tête ou après l'appel : sans effet.
- **`ask_add_class_word` (4)**, **`ask_seg_find_phrases` (17)** : `bra`/`bsr` vers
  `ask_word_list_append` 8C1F9D3C et `ask_seg_tail_length` 8C1F9944 (`ask_segwords.c`) : même objet que
  `ask_segwords.c`, dont les near sont loin (−10 à +18 octets) ; non repris.
- **`caseD_19` (8)**, **`ask_dic_open` (2)**, **`ask_dic_learn_word` (2)**,
  **`ask_sysdic_lookup_exact` (10)** : relus, non repris (essais de phase 100 déjà nombreux).
- **Libc** : `FUN_8c12f09a` (objet `__log10`) : `(void)&h` (199 octets contre 248, `_log10` à 1
  octet), `(void)&p` sans effet, `(void)&p; (void)&h;` (312), avec `&b` (312). `__in_coss`, `_in_exps`,
  `_xti` non tentés (temps).

### Pistes du coordinateur (autres décompilations SHC)

1. Options, sur `ask_udic.c`, `ask_code.c`, `ask_cmd.c`, `ask_candidates.c`, `ask_display.c`,
   `ask_dicfile.c` (near en `@addr`) : `-aggressive=2`, `-noloop`, `-string=const`, `-round=nearest` :
   sans effet (mêmes comptes). `-extra=a=400` et `-extra=a=800` : tout casse (4/29, 0/29…).
   `-inline=10` : casse `ask_dicfile.c` (2/33). Le coordinateur confirme que l'image n'a aucune marque
   de `-extra=a=400` (0 `nop` sur 824 `mov Rm,r0` dans `access_ppp_tcp`). `-optimize=0` : 0/29 et 0/14. Versions : 5.1r08 et
   5.1r11 identiques à 5.1r13 sur `ask_udic.c` et `ask_code.c` ; 5.0r26 et 5.0r32 pires.
2. Formes : écriture morte `if (0) g = …;` (voir `ask_udic_load`, `caseD_f`) : change l'allocation,
  sans gain net ; aucune écriture morte n'est dans le C (consigne : en `near` seulement, jamais en
  `@addr`) ; `(void)&x` : voir `caseD_f`, `ask_pop_best_source`, `FUN_8c12f09a`.
3. Fonction à 2 modulo 4 : `ask_char_to_codes` (8C1F77DE, écart de prologue) est déjà à 2 modulo 4
   dans l'objet compilé (objet à 0 modulo 4) : rien à gagner. Le bourrage `0x0000` avant un pool est
   confirmé par P9.860 et P9.862.

## 5. Points à vérifier par l'agent principal

- `symbols/proofs.csv` non touché : 8 preuves à ajouter (§0). Trois d'entre elles
  (`ask_learning_enabled`, `ask_number_word`, `ask_number_candidates`) sont prouvées dans
  `ask_sysdic.c` et restent `near` dans `ask_number.c`.
- Le découpage en unités : `ask_number.c` (`@unit-partial access_ppp_tcp`) n'est plus un objet borné ;
  son `@hypothesis` le dit, sans retirer le fichier.
- P9.862 est fragile : une near de `ask_udic.c` qui change de taille de 2 modulo 4 casse les quatre
  preuves (le message de `run_proofs.sh` le montrerait).
- `ask_udic_touch` est plus grande que l'image (168 contre 164) : choix assumé (forme plus proche :
  `page` en pile comme l'image), voir §4.

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : 1 364 fichiers, 0 échec, 0 erreur ; 14 322
  fonctions recompilées identiques.
- `python3 tools/check_proofs_symbols.py -v` : 14 252 fonctions prouvées, 0 contradiction.
- `mw_compare.py` : `ask_sysdic.c` 22/22, `ask_cmd.c` 15/15, `ask_udic.c` 12/12, `ask_code.c` 9/9,
  `ask_display.c` 11/11, `ask_candidates.c` 23/23, `ask_number.c` 0/0.

## 7. Auto-contrôle (graine 2026)

Tirage de 20 étiquettes parmi les 139 des sept fichiers modifiés (`random.seed(2026)`). Contrôle : nom
égal à celui de `symbols/functions.csv` ; `@addr` en MATCH ; `near` hors MATCH (« ? » : non compilée en
`@addr`).

| Fichier | Étiquette | Adresse | Nom du C | Nom de functions.csv | mw_compare | Verdict |
|---|---|---|---|---|---|---|
| ask_cmd.c | near | 8C1F5C4E | `caseD_f` | `caseD_f` | ? | OK |
| ask_sysdic.c | near | 8C1F7D88 | `ask_sysdic_lookup` | `ask_sysdic_lookup` | ? | OK |
| ask_udic.c | near | 8C1F6B94 | `ask_udic_append_word` | `ask_udic_append_word` | ? | OK |
| ask_udic.c | near | 8C1F6D86 | `ask_udic_lookup_exact` | `ask_udic_lookup_exact` | ? | OK |
| ask_candidates.c | @addr | 8C1F456C | `ask_next_page` | `ask_next_page` | MATCH | OK |
| ask_code.c | @addr | 8C1F79B2 | `ask_is_kanji_code` | `ask_is_kanji_code` | MATCH | OK |
| ask_sysdic.c | @addr | 8C1F8D08 | `ask_number_word` | `ask_number_word` | MATCH | OK |
| ask_udic.c | near | 8C1F6A98 | `ask_udic_entry_size` | `ask_udic_entry_size` | ? | OK |
| ask_udic.c | @addr | 8C1F66A4 | `ask_udic_init_nodes` | `ask_udic_init_nodes` | MATCH | OK |
| ask_code.c | near | 8C1F7AF0 | `ask_jis_to_sjis` | `ask_jis_to_sjis` | ? | OK |
| ask_candidates.c | near | 8C1F3A84 | `ask_seg_first_candidate` | `ask_seg_first_candidate` | ? | OK |
| ask_candidates.c | @addr | 8C1F42C2 | `ask_candidate_nth` | `ask_candidate_nth` | MATCH | OK |
| ask_candidates.c | @addr | 8C1F465E | `ask_prev_candidate_wrap` | `ask_prev_candidate_wrap` | MATCH | OK |
| ask_display.c | @addr | 8C1F5008 | `ask_make_learn_entry` | `ask_make_learn_entry` | MATCH | OK |
| ask_candidates.c | near | 8C1F44D0 | `ask_page_fit_count` | `ask_page_fit_count` | ? | OK |
| ask_udic.c | @addr | 8C1F670C | `ask_udic_bucket` | `ask_udic_bucket` | MATCH | OK |
| ask_candidates.c | @addr | 8C1F3C04 | `ask_build_candidates` | `ask_build_candidates` | MATCH | OK |
| ask_sysdic.c | near | 8C1F7C22 | `ask_dic_lookup` | `ask_dic_lookup` | ? | OK |
| ask_code.c | @addr | 8C1F7884 | `ask_sjis_row_class` | `ask_sjis_row_class` | MATCH | OK |
| ask_sysdic.c | near | 8C1F8AA0 | `ask_entry_remove_word` | `ask_entry_remove_word` | ? | OK |

Résultat : 20/20.
