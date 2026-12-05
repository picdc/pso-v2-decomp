# 213 : unités 106, lot 1 (phase 109, bibliothèque ASK en SHC)

Le lot reprend les 49 `near` de la bibliothèque ASK, l'IME japonais. Quelques fonctions y figurent deux fois,
dans deux fichiers.

| Mesure | Résultat |
|---|---:|
| Fonctions prouvées en plus | 19 |
| `near` rapprochées | 17 |
| `near` sans gain, dont deux non retravaillées | 13 |
| `run_proofs.sh` | 14 856 fonctions, 0 échec |
| `check_proofs_symbols.py -v` | 0 contradiction |

Aucun `@flags` ne change. Aucune preuve n'est perdue.

## 1. Fonctions prouvées

Écart : octets faux avant et après. « - » : aucun essai propre, la fonction est juste depuis que ses voisines
ont leur taille.

| Adresse | Fonction | Fichier | Avant | Après | Essais | Forme |
|---|---|---|---:|---:|---:|---|
| 8C1F9438 | `comkan_nextkouho` | `ask_comkan.c` | 5 | 0 | - | `comkan_henkan` à sa taille (P9.883) |
| 8C1F94CE | `comkan_prevkouho` | `ask_comkan.c` | 27 | 0 | - | `comkan_henkan` à sa taille (P9.883) |
| 8C1F60FC | `caseD_1e` | `ask_cmd.c` | 182 | 0 | 25 | étiquette dans un `if` (P9.886) |
| 8C1F77DE | `ask_char_to_codes` | `ask_code.c` | 6 | 0 | 10 | paramètres modifiés sur place |
| 8C1F7AF0 | `ask_jis_to_sjis` | `ask_code.c` | 87 | 0 | 8 | deux `if` au lieu d'un `\|\|` (P9.880) |
| 8C1F7B64 | `ask_dic_open` | `ask_sysdic.c` | 2 | 0 | 14 | bloc d'erreur écrit deux fois (P9.888) |
| 8C1F8506 | `ask_dic_learn_word` | `ask_sysdic.c` | 2 | 0 | 28 | `goto end;` avant `else` (P9.888) |
| 8C1F722C | `ask_dic_short_word_deleted` | `ask_dicfile.c` | 22 | 0 | 6 | P9.891 |
| 8C1F72C2 | `ask_dic_mark_short_word` | `ask_dicfile.c` | 25 | 0 | 9 | P9.891 |
| 8C1F7598 | `ask_word_ref_add` | `ask_dicfile.c` | 8 | 0 | 7 | P9.889 |
| 8C1F769A | `ask_word_refs_set_flag` | `ask_dicfile.c` | 10 | 0 | 15 | P9.889 |
| 8C1F4BEE | `ask_fix_segment` | `ask_display.c` | 6 | 0 | 8 | P9.893 |
| 8C1F42F8 | `ask_format_candidate_page` | `ask_candidates.c` | 95 | 0 | 32 | P9.890 |
| 8C1F44D0 | `ask_page_fit_count` | `ask_candidates.c` | 13 | 0 | 7 | initialisations dans le `for` |
| 8C1F98C4 | `ask_seg_bracket_span` | `ask_phrases.c` | 81 | 0 | 17 | P9.892 |
| 8C1F9944 | `ask_seg_tail_length` | `ask_phrases.c` | 57 | 0 | - | fusion des deux fichiers |
| 8C1F997E | `ask_seg_match_affixes` | `ask_phrases.c` | 80 | 0 | 10 | `break` au lieu de `return` dans la boucle |
| 8C1F9D3C | `ask_word_list_append` | `ask_phrases.c` | 68 | 0 | - | fusion des deux fichiers |
| 8C1F9D88 | `ask_add_class_word` | `ask_phrases.c` | 4 | 0 | - | fusion des deux fichiers |

`ask_dicfile.c` (33 sur 33) et `ask_display.c` (12 sur 12) n'ont plus de `near`.

## 2. Fonctions encore proches

Toutes sont à leur taille, sauf `ask_connection_score`.

| Adresse | Fonction | Fichier | Avant | Après | Essais |
|---|---|---|---:|---:|---:|
| 8C1F91A8 | `comkan_henkan` | `ask_comkan.c` | 502 | 481 | 18 |
| 8C1F9034 | `comkan_kouho_kind` | `ask_comkan.c` | 8 | 8 | 32 |
| 8C1F5C4E | `caseD_f` | `ask_cmd.c` | 135 | 6 | 50 |
| 8C1F5E2C | `caseD_14` | `ask_cmd.c` | 9 | 7 | 26 |
| 8C1F5FE4 | `caseD_19` | `ask_cmd.c` | 8 | 4 | 29 |
| 8C1F79E4 | `ask_codes_to_sjis` | `ask_code.c` | 122 | 6 | 50 |
| 8C1F775C | `ask_is_jis_code` | `ask_code.c` | 3 | 3 | 25 |
| 8C1F7A96 | `ask_sjis_to_jis` | `ask_code.c` | 27 | 19 | 45 |
| 8C1F7C22 | `ask_dic_lookup` | `ask_sysdic.c` | 166 | 21 | 17 |
| 8C1F7D88 | `ask_sysdic_lookup` | `ask_sysdic.c` | 71 | 35 | 24 |
| 8C1F7ECC | `ask_dic_parse_words` | `ask_sysdic.c`, `ask_dic_words.c` | 88 | 70 | 19 |
| 8C1F80A2 | `ask_sysdic_lookup_exact` | `ask_sysdic.c` | 10 | 10 | 42 |
| 8C1F87A2 | `ask_dic_add_word` | `ask_sysdic.c` | 174 | 16 | 26 |
| 8C1F894E | `ask_dic_delete_word` | `ask_sysdic.c` | 212 | 16 | 19 |
| 8C1F8AA0 | `ask_entry_remove_word` | `ask_sysdic.c` | 36 | 36 | 6 |
| 8C1F8D4C | `ask_number_format` | `ask_sysdic.c`, `ask_number.c` | 185 | 185 | 6 |
| 8C1F3A84 | `ask_seg_first_candidate` | `ask_candidates.c` | 8 | 8 | 31 |
| 8C1F3CF8 | `ask_phrase_candidates` | `ask_candidates.c` | 71 | 17 | 43 |
| 8C1F9674 | `ask_analyze` | `ask_phrases.c` | 479 | 26 | 40 |
| 8C1F99D0 | `ask_seg_find_words` | `ask_phrases.c` | 707 | 6 | 46 |
| 8C1F9CD0 | `ask_make_word_nodes` | `ask_phrases.c` | 22 | 8 | 39 |
| 8C1F9DD4 | `ask_seg_find_phrases` | `ask_phrases.c` | 17 | 6 | 15 |
| 8C1F9E7E | `ask_extend_phrases` | `ask_phrases.c` | 122 | 38 | 41 |
| 8C1F3876 | `ask_symbol_to_jis` | `ask_kana.c` | 26 | 26 | 5 |
| 8C1F560C | `ask_can_connect` | `ask_conn.c` | 70 | 70 | 8 |
| 8C1F56C0 | `ask_can_end_phrase` | `ask_conn.c` | 320 | 320 | 2 |
| 8C1F332C | `ask_connection_score` | `ask_score_rules.c` | 354 | 354 | 5 |
| 8C1F49BE | `ask_reading_to_codes` | `ask_reading.c` | 38 | 38 | 9 |
| 8C1F46FC | `ask_reading_to_form` | `ask_reading.c` | 193 | 193 | 0 |

Deux fonctions n'ont pas été retravaillées :

- `ask_reading_to_form` a seulement été relue. Aucune variante n'a été compilée.
- `ask_romaji_parse` (8C1F50B0, `ask_romaji.c`) reste hors compilation (`#if 0`). Ses pools décalent les
  fonctions suivantes.

## 3. Ce qui a marché

- **Réunir un objet coupé en deux.** `ask_phrases.c` contient maintenant tout l'objet 8C1F9674-8C1FA31B. Quatre
  fonctions passent dès que leurs voisines ont leur taille.
- **Enlever les `volatile`.** `ask_dic_lookup`, `ask_dic_add_word` et `ask_dic_delete_word` sont bien plus
  proches avec `strncpy(s = buf, …)` (P9.887).
- **Déplacer un seul `else` à la fois.** Chaque `else` après un `return`, un `goto` ou un `break` échange r2 et r3
  dans la suite (P9.888).

Patterns ajoutés dans `docs/45` : P9.885 à P9.893.

## 4. Impasses

- **Caractère gardé brut dans un registre sauvé.** L'image garde l'octet tel quel et l'étend à chaque test. SHC
  garde ici une copie étendue. Cela bloque `ask_can_connect`, `ask_can_end_phrase` et `ask_connection_score`.
  `l` dans `ask_dic_lookup` semble être le même cas.
- **Ordre des cases de pile.** Dans `ask_sysdic_lookup`, ni les noms des locales ni l'ordre des déclarations ne
  le changent.
- **Rotation de registres sauvés.** C'est tout ce qui reste dans `ask_dic_add_word`, `ask_dic_delete_word`,
  `ask_make_word_nodes` et `ask_sysdic_lookup_exact`.
- **Table en structure** (P9.885) dans `ask_number_format` : la taille devient fausse.

## 5. Points à vérifier

- `ask_segwords.c` fait double emploi avec `ask_phrases.c`. Il n'a que des `near`. Il est resté en place, car
  `docs/45` le cite : à retirer avec cette citation.
- `ask_extend_phrases` n'a sa taille que par artifice : `(&w->cls)[0]` et un cast. Le commentaire le dit.
- Plusieurs preuves dépendent de la taille des `near` voisines (P9.883). Changer une de ces tailles les casse.
- `ask_sysdic_lookup` et `ask_dic_parse_words` gardent des locales `volatile`. Elles restent `near`.

## 6. Auto-contrôle

Graine 2026, 20 éléments : les 19 fonctions prouvées, dans un ordre tiré au hasard, puis l'écart d'une `near`
(`ask_sysdic_lookup`, 35 octets). `mw_compare.py` donne 19 identités sur 19, et l'écart est confirmé : 20 sur 20.
