# Phase 98, lot 2 : dictionnaire système de l'IME ASK (SHC 5.1r13)

Lot terminé (pas de point de reprise). Spécification : `specs/097-shc-2/`. Compilateur : SHC 5.1r13,
`-cpu=sh4 -endian=little -fpu=single -macsave=0 -size`. Patterns : P9.700 à P9.709.

## Objets

| Objet | Fichier | Fonctions | Prouvées (`@addr`) | near |
|---|---|---|---|---|
| Dictionnaire 8C1F7B64–8C1F8CFB (entier) | `tests/mwshc/shc/ask_sysdic.c` | 28 (+1 cachée) | 15 | 13 |
| Segments 8C1F9674–8C1FA31B | `tests/mwshc/shc/ask_segwords.c` | 7 | 0 | 7 |

Avant la phase, `ask_sysdic.c` prouvait 1 fonction (`ask_dic_close`). L'objet est maintenant écrit en
entier dans l'ordre de l'image, jusqu'au pool final 8C1F8CDE.

## Résultats

### Dictionnaire

- **Étape 1 (pools partagés)** :
  - `ask_dic_lookup` fait maintenant 358 octets avec le pool 8C1F7D7A (390 avant). La taille est juste
    grâce à `strncpy(b = buf, …)`, à `sr` volatile et au prototype ANSI.
  - `ask_dic_parse_words` fait maintenant 178 octets (198 avant), avec n et maxp volatile et la
    sous-classe en if / else.
  - Le pool 8C1F7FCC tombe après `ask_skip_coded_word` comme dans l'image, une fois que
    `ask_sysdic_lookup` (near, 324 octets) a la forme finale : `short kl`, temporaires t et q (P9.708).
- **Prouvées dans l'objet (15)** :
  - `ask_dic_close`, `ask_word_list_has`, `ask_skip_coded_word`, `ask_dic_lookup_exact`
  - `ask_dic_best_word`, `ask_entry_best_word`, `ask_word_out`, `ask_dic_all_words`
  - `ask_word_list_insert`, `ask_entry_clear_freq`, `ask_entry_max_freq`, `ask_block_end`
  - `ask_block_shift`, `ask_is_digit_string`, `ask_word_ref_release_wrap`
- **Fonction cachée** : 8C1F8CCC (`ask_set_learning`, nom local, 54 octets avec le pool) correspond à
  l'image octet pour octet mais n'est pas taguée : elle n'a pas d'entrée dans `functions.csv` (P9.668).
- **near à taille juste (12)** : elles replacent les suivantes.

  | near | Taille | Octets différents |
  |---|---|---|
  | `ask_dic_open` | – | 2 |
  | `ask_dic_lookup` | – | 166 |
  | `ask_sysdic_lookup` | – | 71 |
  | `ask_dic_parse_words` | – | 88 |
  | `ask_sysdic_lookup_exact` | – | 10 |
  | `ask_entry_collect_words` | – | 14 |
  | `ask_dic_learn_word` | – | 38 |
  | `ask_dic_reset_freq` | – | 38 |
  | `ask_dic_add_word` | 350, avec l'artifice `(char *)&buf[0]` | 174 |
  | `ask_dic_delete_word` | 338 | 212 |
  | `ask_udic_learn_word` | – | 4 |
  | `ask_udic_learn_candidate` | – | 3 |

- **near à taille fausse (1)** : `ask_entry_remove_word` fait 252 octets contre 244 dans l'image.
- **`ask_dic_words.c`** : la near de `ask_dic_parse_words` y est remplacée par la forme à taille juste.
  Les 5 preuves existantes passent toujours.

### Segments

- `ask_analyze_mode` est maintenant déclarée `extern volatile`. L'adresse est relue par le pool comme
  dans l'image.
  - `ask_analyze` passe de 570 à 582 octets (592 dans l'image) et de 542 à 479 octets différents.
- `ask_seg_find_words` n'a pas été retravaillée : 786 octets contre 768, faute de temps. Les pools
  8C1F991C et 8C1F9A90 ne sont donc toujours pas placés.

## Impasses (formes essayées)

- **`ask_dic_lookup`** :
  - Le cadre fait 132 au lieu de 136 : l'image garde aussi l'adresse de buf en @12.
  - Essais : `register` sur b, len et les compteurs ; une variante sans b (4 octets de moins) ;
    `buf[88]` (ancienne forme, 390 octets).
- **`ask_sysdic_lookup`** :
  - L'ordre des emplacements de pile ne suit pas l'ordre de déclaration des volatiles scalaires.
  - Seuls les tableaux et structs locaux sont placés à rebours de leur déclaration.
- **`ask_dic_parse_words`** : la permutation de registres résiste. Avec un ternaire pour la sous-classe,
  p est rangé en pile.
- **`ask_sysdic_lookup_exact`** :
  - Rotation r8 / r9 / r13.
  - Essais : 30 combinaisons register / ordre / types. `volatile` coûte 38 octets (P9.709).
- **`ask_entry_collect_words`** :
  - L'image ne remonte pas `*w` dans le créneau du `bt`.
  - Le ternaire coûte 208 octets.
- **`ask_dic_learn_word`** :
  - L'image fait un double `extu.b`.
  - `if (*e == 0 || *e != mx)` donne 312 octets.
- **`ask_dic_reset_freq`** : l'image garde n en pile, ce que SHC 5.1r13 ne fait pas sans volatile
  (P9.346).
- **`ask_dic_add_word`** :
  - L'image garde l'adresse de buf en @0.
  - Essais : `register` (340 octets), copie volatile de buf (346 octets), ordre des appels
    `index_search` / `block_get`, `for (; p < end;)`, `end > blk + (0x3fe - sz)` (346 octets).
- **`ask_entry_remove_word`** : une copie volatile de w donne 258 octets.
- **Autres versions de SHC** (5.0r10 à 5.1r11) : pas de gain.
- **`ask_analyze`** : end volatile n'a aucun effet.

## Points à vérifier

1. `ask_dic_add_word` n'a la bonne taille que grâce à l'artifice `(char *)&buf[0]`. La forme de l'image
   (adresse de buf en pile) reste inconnue.
2. Le pool 8C1F8970 manque dans `ask_dic_delete_word`, et `ask_entry_remove_word` est trop longue de
   8 octets. Les adresses des `bsr` qui suivent ces fonctions dans l'objet sont donc décalées.
   Les fonctions suivantes passent quand même, grâce au masquage des relocations.
3. Nom à ajouter : 8C1F8CCC (`ask_set_learning`) n'est pas dans `functions.csv`.
4. Les fonctions `ask_word_list_has`, `ask_skip_coded_word`, `ask_block_end`, `ask_block_shift` et
   `ask_is_digit_string` sont prouvées deux fois : dans `ask_dic_words.c` et dans `ask_sysdic.c`.
   `ask_dic_words.c` peut être retiré quand l'objet entier sera adopté. `symbols/proofs.csv` n'a pas
   été mis à jour.
5. Le segment `ask_seg_find_words` et les pools 8C1F991C / 8C1F9A90 restent à placer.

## Contrôle de 20 éléments au hasard (graine 2026)

Tirage avec `random.seed(2026)` parmi les 29 lignes de résultat (`ask_sysdic.c` et `ask_analyze`) et les
10 patterns. Chaque élément a été revérifié par `mw_compare.py` et par grep de `docs/45`.

| Élément | Constat |
|---|---|
| 8C1F7FE4 ask_dic_lookup_exact | 190 octets, MATCH, `@addr` |
| 8C1F8900 ask_block_end | 30 octets, MATCH, `@addr` |
| P9.703 | titre et ligne d'index présents |
| P9.707 | titre et ligne d'index présents |
| 8C1F7FB2 ask_skip_coded_word | 50 octets, MATCH, `@addr` |
| 8C1F84A2 ask_word_list_insert | 100 octets, MATCH, `@addr` |
| 8C1F8C9A ask_is_digit_string | 36 octets, MATCH, `@addr` |
| P9.702 | titre et ligne d'index présents |
| 8C1F8B94 ask_udic_learn_word | 126 octets, 4 différents, near |
| P9.701 | titre et ligne d'index présents |
| 8C1F8744 ask_entry_max_freq | 94 octets, MATCH, `@addr` |
| P9.704 | titre et ligne d'index présents |
| P9.709 | titre et ligne d'index présents |
| 8C1F7B64 ask_dic_open | 132 octets, 2 différents, near |
| 8C1F87A2 ask_dic_add_word | 350 octets, 174 différents, near |
| 8C1F7C22 ask_dic_lookup | 358 octets, 166 différents, near |
| 8C1F7D88 ask_sysdic_lookup | 324 octets, 71 différents, near |
| 8C1F816A ask_dic_best_word | 206 octets, MATCH, `@addr` |
| 8C1F894E ask_dic_delete_word | 338 octets, 212 différents, near |
| 8C1F8CBE ask_word_ref_release_wrap | 14 octets, MATCH, `@addr` |

Résultat : 20 sur 20 conformes à ce document.

## Vérifications finales

- `tools/run_proofs.sh` : 1358 fichiers, 0 échec, 0 erreur.
- `tools/check_proofs_symbols.py -v` : 0 contradiction.
