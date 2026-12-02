# Phase 90, lot 1 : ASK restant (access_ppp_tcp, première moitié) et `comkan_henkan`

Spec : `specs/089-mix-7/` (US1). Worktree `phase90-1`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single -macsave=0 -size`.

## 0. Résumé

- **17 fonctions prouvées à l'octet** : 15 dans 4 fichiers nouveaux de `tests/mwshc/shc/`
  (`@unit-partial access_ppp_tcp`), 1 dans un 5e fichier nouveau sans autre preuve (`ask_number.c`
  : 0), et `caseD_1` ajoutée à `ask_cmd.c`.
- **Objet entier écrit** : `ask_code.c`, codes de caractères 8C1F775C-8C1F7B63, **9/14**.
- Nouvel objet borné et écrit en entier sans preuve : nombres 8C1F8D02-8C1F8F63 (`ask_number.c`).
- `comkan_henkan` : effort borné, toujours `near` (branche réordonnée comme l'image, cadre 108
  contre 120). `comkan_nextkouho` et `comkan_prevkouho` restent bloquées.
- docs/45 : **P9.340 à P9.346** et 7 lignes d'index (après la ligne P9.324).

## 1. Fichiers

| Fichier | Objet | Prouvées | near |
|---|---|---:|---:|
| `ask_code.c` (nouveau) | codes de caractères 8C1F775C-8C1F7B63, entier | 9 | 5 |
| `ask_dic_words.c` (nouveau) | feuilles sans pool du dictionnaire (8C1F7B64-8C1F8CFB) | 5 | 1 |
| `ask_sysdic.c` (nouveau) | début du dictionnaire système | 1 | 2 |
| `ask_score_leaf.c` (nouveau) | feuilles sans pool des scores (8C1F30F8-8C1F3833) | 1 | 1 |
| `ask_number.c` (nouveau) | nombres 8C1F8D02-8C1F8F63, entier (+ 8C1F8F60 sans ligne) | 0 | 4 |
| `ask_cmd.c` (modifié) | ajout de `caseD_1` en tête | 1 | 2 (inchangé) |
| `ask_comkan.c` (modifié) | forme et note de `comkan_henkan` | 5 (inchangé) | 4 |
| **Total nouveau** | | **17** | **13** |

Prouvées : `ask_is_sjis_lead`, `ask_is_sjis_char`, `ask_set_code_flags`, `ask_sjis_row_class`,
`ask_string_to_codes`, `ask_jis_to_byte`, `ask_is_katakana_code`, `ask_is_kanji_code`,
`ask_is_symbol_code` ; `ask_word_list_has`, `ask_skip_coded_word`, `ask_block_end`,
`ask_block_shift`, `ask_is_digit_string` ; `ask_dic_close` ; `ask_score_rule_nouns` ; `caseD_1`.

Noms : ceux de `functions.csv`, sans renommage. `symbols/proofs.csv` n'est pas touché.
Nom local aux preuves : `ask_number_tables` (8C2961E4, trois pointeurs de tables).

## 2. Faits établis

- **Bornes** : l'objet des codes commence après le pool de `ask_word_refs_drop` et finit avant
  `ask_dic_open` (pools 8C1F7832, 8C1F7928, 8C1F7A1E dans `ask_codes_to_sjis`, 8C1F7B24 dans
  `ask_jis_to_sjis`). L'objet du dictionnaire système va de 8C1F7B64 au pool 8C1F8CF8 de
  `ask_word_ref_release_wrap`. L'objet des nombres va de 8C1F8D02 à 8C1F8F63 : pool commun 8C1F8F18
  dans `ask_number_candidates`, et une fonction de 4 octets sans ligne en 8C1F8F60 (`rts ; mov
  #3,r0`). Scores : un seul objet 8C1F30F8-8C1F3833 (pools 8C1F3208 à 8C1F382E, appels par bsr).
  Lecture : 8C1F46B8-8C1F4B0F (pool 8C1F47B6 dans `ask_reading_to_form`). Romaji : 8C1F50B0-8C1F55AF.
- **Codes** : un code ASK sur 16 bits a les drapeaux dans le quartet haut ; octet de ligne 3
  (SJIS lignes 0x80/0x85/0x86<0x9E), 7 (autre SJIS) ou 5 (JIS), +0x100 pour le second octet ;
  0x2474 devient 0x2574.
- **Dictionnaire** : entrée {taille u16 en deux octets, longueur de clé, clé, mots} ; mot {classe,
  fréquence, sous-classe si < 12, mot codé en paires d'octets > 56}. Liste de mots de 6 octets
  {classe, sous-classe, drapeau, -, fréquence u16}, 32 au plus. Résultat de recherche de 16 octets
  {page, décalage, longueur, préfixe, -, entrée}.
- **Nombres** : `ask_number_tables[0]` chiffres pleine chasse, `[1]` chiffres kanji, `[2]` unités
  (indice n / 4 + 6 par groupes de 4) ; `kind` vaut au plus 3, et `ask_dic_header_word` donne le
  premier essai.
- **Formes** : P9.340 (appel hors du `&&`), P9.341 (`register unsigned char lo = c;`), P9.342
  (`switch (c & 0xFF00)`), P9.343 (`while (a) { if (!b) break; }`), P9.344 (retours séparés),
  P9.345 (taille du cadre et place du pool).

## 3. Impasses et formes essayées

- **Autos en pile** (P9.346) : dans l'image, des autos et paramètres restent en pile alors que des
  registres sont libres, et la boucle est entrée par `bra`. SHC 5.1r13 leur donne un registre et
  inverse la boucle. Touchées : `ask_codes_to_sjis` (180 contre 178 ; `volatile` sur n et dst donne
  la taille juste, mais les registres sont permutés), `ask_dic_parse_words` (198 contre 178),
  `comkan_henkan`, `ask_number_format` (396 contre 386). Essais : `register` sur diverses
  variables, copies locales, `for` ou `while`, `-debug`, `-goptimize`, `-optimize=0`, versions
  5.0r26 à 5.1r08, `permute.py`.
- **`ask_char_to_codes`** : taille juste ; ordre du prologue seulement (6 octets). Essais : six
  ordres d'affectation, `permute.py` (3 000 variantes).
- **`ask_is_jis_code`** : r6/r7 et r0/r1 (7 octets). Essais : sept formes (locale char ou int,
  int avec casts, ANSI, tests inversés, `register`).
- **`ask_sjis_to_jis`** : taille juste, r4/r5/r6 permutés. `ask_jis_to_sjis` : CSE de
  `(unsigned char)c` dans r6 non obtenue (locale l rangée en pile).
- **`ask_dic_open`** : 2 octets (r2/r3 pour l'appel de `ask_dic_read_header`). Essais : `&&`, if
  imbriqués, `goto`, affectations dans les conditions, `permute.py`.
- **`ask_dic_lookup`** : 390 contre 358. `buf[88]` reproduit le cadre (136) et la place du pool ;
  l'image a `buf[80]` et deux copies de `exts.w len` en pile.
- **`ask_is_bracket_phrase`** : r4/r5 (3 octets). Essais : condition unique, if imbriqués, sans
  locale.
- **`comkan_henkan`** (effort borné) : la branche d'extension est maintenant en premier, comme dans
  l'image, et un cast `(char *)` est mis sur `comkan_input` (P9.300). Restent : compteur et bestret
  en pile, `strcpy` dans r8, 0 dans r10 (P9.346). Taille 642 contre 656. Sans effet : `volatile`,
  `register` sur le compteur, sans `register` sur n.
- **`caseD_f`** : non repris. Son pool contient la fin de `ask_candidate_text` (8C4F4080) comme
  constante séparée, et la base est rechargée (forme P9.300 à essayer).
- **Non tentés** (usage) : lecture (`ask_reading_to_form`, 536 octets, porte le pool des deux
  premières), romaji (`ask_romaji_parse`, 518 octets, en tête), candidats (8C1F3A84, 29 fonctions,
  aucune autre feuille sans pool), scores hors feuilles, `caseD_13` à `caseD_25` (pools dans
  `caseD_1e`), dictionnaire système après `ask_dic_lookup`.

## 4. Points à vérifier par l'agent principal

- `functions.csv` : 8C1F8F60 (4 octets, rend 3) n'a pas de ligne. Elle est écrite sans `@addr` dans
  `ask_number.c`.
- `globals.csv` : 8C2961E4 (table de trois pointeurs : chiffres pleine chasse 8C2961F0, chiffres
  kanji 8C296208, unités 8C2961D0) n'a pas de nom.
- `ask_sysdic.c` : `buf[88]` est un choix de cadre (P9.345), pas la taille vue dans l'image (80).
- `ask_cmd.c` : `caseD_1` est en tête du fichier pour que la comparaison s'arrête à l'étiquette
  suivante. Les notes `near` de `ask_dispatch` et `caseD_f` sont inchangées : un décalage de 4
  garde les pools alignés.
- Signatures : `ask_jis_to_byte` reçoit un `unsigned short` K&R `register` ; `ask_is_symbol_code`,
  `ask_is_sjis_char`, `ask_char_to_codes` (2e paramètre) et `ask_sjis_row_class` sont écrites avec
  un `int`. Les retours sont `int` ou `unsigned char`.

## 5. Contrôles finaux

Voir §7.

## 6. Auto-contrôle (graine 2026)

On a tiré 20 éléments parmi les 49 `@addr`, `near` et `@sym` des cinq fichiers nouveaux
(`random.seed(2026)`, `random.sample`), puis on les a relus contre `functions.csv` et `globals.csv`.
Résultat : **20/20 conformes**. `strncpy` (8C12B538) correspond à
`r11.libsh4nlfzn.a._strncpy`.

## 7. Contrôles finaux

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1320 as expected: 1320 failed: 0
  errors: 0` ; `recompiled 13951` ; 30 contre-épreuves ; relocations 63 719 / 65 167.
- `python3 tools/check_proofs_symbols.py -v` : 13 910 fonctions prouvées, **0 contradiction**,
  0 exception périmée. Les lignes « À RELIRE » sont hors de ce lot (TAdHunLicence,
  TObjTailsTailsMove, TObjDeadListWin, TObjCMCheck).
- Aucun processus laissé en cours : les cinq passes de `permute.py` sont terminées.

## 8. Usage

Environ 1 M jetons (estimation). L'essentiel est allé aux essais de formes sur l'objet des codes,
puis aux tentatives sur `ask_codes_to_sjis`, `ask_number_format`, `ask_dic_parse_words` et
`comkan_henkan`. Cinq passes de `permute.py`, de 3 minutes chacune, n'ont rien trouvé.
