# Phase 93, lot 2 : SHC, `access_ppp_tcp` (ASK, DHCP) et `hitachi_libc` jamais tentés

Spec : `specs/092-target-3/`. Worktree `phase93-2`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single` (`-macsave=0 -size` pour les fichiers ASK). Mode « ciblé » : seulement des fonctions
jamais tentées, pas de reprise des near connues. Aucun script Ghidra.

## 0. Résumé

- **6 fonctions prouvées à l'octet**, toutes dans `ask_score_rules.c` (complété) : 5 du brief et
  `ask_select_phrase` (8C1F30F8, hors brief : son adresse est citée dans `ask_score_leaf.c`).
- L'objet des scores 8C1F30F8-8C1F3833 est maintenant entier dans un seul fichier : 7 `@addr`
  (avec `ask_score_rule_affix`, déjà prouvée), 3 near.
- **1 fichier nouveau sans preuve** : `ask_phrases.c`, îlot de l'analyse 8C1F9D88-8C1FA31B,
  entier, 9 near dont 5 à code identique (seuls des déplacements vers un pool ou hors de l'îlot
  diffèrent).
- `hitachi_libc` : 0 sur 6. `_in_fmods` tenté (impasse, §3.1) ; les autres non tentés.
- docs/45 : **P9.480 à P9.486** et 7 lignes d'index (après la ligne P9.446).

## 1. Fichiers et chiffres

| Fichier | Plage | Prouvées | near |
|---|---|---:|---:|
| `ask_score_rules.c` (complété) | scores 8C1F30F8-8C1F3833 | 6 nouvelles (7 `@addr`) | 3 |
| `ask_phrases.c` (nouveau) | analyse 8C1F9D88-8C1FA31B | 0 | 9 |
| **Total** | | **6** | **12** |

Prouvées : `ask_select_phrase` 8C1F30F8, `ask_phrase_pair_score` 8C1F3168,
`ask_phrase_lookahead` 8C1F31C8, `ask_phrase_scores_reset` 8C1F3262,
`ask_score_next_phrases` 8C1F329A, `ask_score_rule_conj` 8C1F3488.

Par objet du brief : `access_ppp_tcp` 5/82 (+1 hors brief) ; `hitachi_libc` 0/6.

near de `ask_score_rules.c` : `ask_is_bracket_phrase` 8C1F330C (copie de la near
d'`ask_score_leaf.c`), `ask_connection_score` 8C1F332C (nouvelle, §3.2),
`ask_score_rule_attached` (ancienne, inchangée). `ask_score_rule_nouns` est recopiée sans étiquette.

## 2. Faits établis

- `mw_compare.py` compare fonction par fonction. Une near de mauvaise taille ne décale pas les
  suivantes, sauf par les `bsr`/`bra` vers d'autres fonctions, les pools placés hors de sa plage
  et l'alignement mod 4. C'est ce qui permet 7 `@addr` justes autour de trois near.
- Structures des scores (en-tête du fichier) : mot `{short len; uchar cls, conj; long ref;}`,
  phrase `{short len; uchar cls, conj; mot *; ushort score, base; suivant}`, segment de
  28 octets (phrases à +8, octets d'état à +20..+27), table `ask_segment_table` 8C500AA0.
- Îlot de l'analyse : il commence après le pool 8C1F9D58-8C1F9D87 et finit avant
  `ask_is_split_char`. Pools internes 8C1F9FB0 (milieu d'`ask_phrase_merge`, littéraux des trois
  fonctions qui précèdent), 8C1FA0D6 (premier `bra` d'`ask_match_affix_table`), puis trois pools
  dans `ask_match_attached_chain`. Deux appels sortent de l'îlot (P9.486).
- Formes retenues : P9.480 à P9.485. Aussi : `register` sur le pointeur de parcours et
  `sg = &ask_segment_table[seg]` (select, reset) ; boucle `for (p = *pp; p; p = *pp)`
  (keep_length) ; `if (f22 == 0) { if (f20 != 0) … }` (save_length).

## 3. Impasses

### 3.1 `_in_fmods` 8C12E79C (`hitachi_libc`)

Cadre de l'image : x@24, y@20, r@16, z@12, s@8, t@4, u@0 ; pointeurs r6 = &x, r14 = &y,
r7 = &r ; y relu en mémoire aux 2e et 3e tests ; conversion non signée explicite
(`z > 2^31 ? z - 2^32`). Formes essayées : unions volatiles, casts `*(long *)&x`, pointeurs
xp/yp/rp (aussi `register`), s/t/u volatiles, unions FL, options `-size`/`-speed`/`-macsave`.
Meilleur résultat : 240 octets différents. Non gardé en near (trop loin). P9.346 probable (locales
en pile).

### 3.2 `ask_connection_score` 8C1F332C

380 octets contre 348. L'image garde la classe brute et l'étend à chaque test ; SHC 5.1r13
garde une copie étendue (famille P9.304). Prototype ANSI `unsigned char` des appelés retenu
(octets passés bruts, P9.485). Note dans le fichier.

### 3.3 Îlot de l'analyse (`ask_phrases.c`)

- `ask_match_affix_table` 8C1FA088 bloque l'îlot : 222 octets contre 216, registres différents
  (l'image : 1 dans r12, meilleur dans r13, entrée dans r11, compteur r10, longueur r9 ; jamais r8
  ni r14). Sans elle, le pool 8C1FA0D6 n'est pas vidé au bon endroit et `ask_phrase_merge`,
  `ask_seg_keep_length`, `ask_seg_length`, `ask_seg_save_length` (code identique) ne se prouvent
  pas. Essais : `register` sur cinq locales, deux ordres, `c` en registre, table signée.
- `ask_add_class_word` : code identique, `bra` vers `ask_word_list_append` (hors îlot).
- `ask_seg_find_phrases` : 170 octets justes ; zéro de r11 chargé plus tôt, r2/r3, `bsr` hors
  îlot. Essais : `register`, ordre des déclarations, locale zéro, formes du test.
- `ask_extend_phrases` : 226 contre 230 ; l'image garde end et la liste en pile.
- `ask_match_attached_chain` : premier jet (470 contre 444).
- `ask_is_punct_byte`, prouvée dans `ask_analysis.c`, change dans cet îlot (pool après les
  copies de fin) : `ask_analysis.c` n'est donc pas touché, ses 3 preuves restent.

### 3.4 Non tentés

- `__in_coss`, `_in_exps`, objet `__log10` (avec deux statiques), `_xti` : faute d'usage, après
  l'échec de `_in_fmods` (même cadre de flottants en pile attendu).
- Candidats 8C1F3A84-8C1F46AF (29 fonctions, pools et `bsr` partagés) : trop gros pour un îlot.
- `caseD_*` : cas du switch d'`ask_dispatch`, non prouvables seuls.
- DHCP `build_request`/`build_release` : même adresse MAC en pile que `dhc_build_discover`
  (P9.346, near connue).

## 4. Points à vérifier à l'intégration

- `symbols/proofs.csv` non touché : 6 lignes nouvelles pour `ask_score_rules.c`
  (`tools/missing_proofs.py`). `ask_select_phrase` est hors brief.
- `ask_phrases.c` n'a aucun `@addr` (0/0) : il documente l'îlot. Trois globales sans nom dans
  `symbols/globals.csv` y sont écrites `dat_8c4f40c0`, `dat_8c295aeb`, `dat_8c296260`, sans
  `@sym`.
- docs/45 : sections P9.480 à P9.486 insérées après P9.446, index après la ligne P9.446.
- `BRIEF-p93.txt` et le lien `tools/external` ne sont pas à commiter.

## 5. Autocontrôle (graine 2026, 20 tirages parmi les 36 `@addr`/near/`@sym` des deux fichiers)

Tirés : near 8C1F330C, 8C1FA034, 8C1FA062, 8C1F9DD4, 8C1FA160, 8C1F9F94, 8C1F9D88, 8C1F9E7E ;
`@addr` 8C1F329A, 8C1F30F8 ; `@sym` 8C296260, 8C4F4468, 8C295AEB, 8C500AA0 (deux fois),
8C2959F8, 8C1F560C, 8C4F40C0, 8C1F5B26, 8C4F4464.

- 17 sur 20 : nom identique à `symbols/functions.csv` ou `globals.csv`.
- 3 écarts (8C296260, 8C295AEB, 8C4F40C0) : globales sans nom ; noms inventés retirés (voir §4).
- Les 2 `@addr` tirés sont MATCH à `mw_compare.py`. Les 8 near ont bien leur écart noté.

## 6. Vérifications

- `tools/run_proofs.sh` complet : 1 346 fichiers conformes, 0 échec, 0 erreur ; 14 052 fonctions
  identiques. `ask_score_rules.c` 7/7, `ask_analysis.c` 3/3, `ask_phrases.c` 0/0.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction.

Usage approximatif : ~180 appels d'outils, ~1,2 M jetons, ~3 h.
