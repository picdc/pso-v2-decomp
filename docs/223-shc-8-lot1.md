# 223 — SHC 8, lot 1 (phase 119, US2 : `near` ASK)

_Chantier de `specs/118-shc-8/`, US2, lot 1. 14 fichiers `ask_*.c` de `tests/mwshc/shc/`, 36 `near`.
2026-12-06. Brouillon : `scratch-1/` (non versionné)._

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` du lot | 36 (dont 7 doublons d'une preuve d'un autre fichier) |
| Prouvées (`@addr`) | 11 (dont `ask_seg_find_words`, déjà juste : `near` périmée) |
| Améliorées, encore `near` | 11 distinctes (12 `near`, `ask_dic_parse_words` est dans deux fichiers) |
| Sans gain | 13 (dont 6 doublons d'une fonction prouvée ailleurs) |
| Preuves perdues | 0 |
| Recherches `permute.py` | 26, ~195 minutes (10 minutes au plus chacune, `--jobs 4`) |
| Patterns versés | P9.1000 à P9.1006 |

Les copies dans une locale déclarée en dernier (P9.1000) font 6 des 10 preuves nouvelles. `permute.py` a
trouvé 8 des 10 correspondances ; `caseD_19` et `ask_dic_lookup` ont été écrites à la main. Les grosses
`near` ont beaucoup baissé (`comkan_henkan` 481 → 68, `ask_reading_to_form` 193 → 111), mais aucune n'est
passée. Durée : environ 3 h 30 (02 h 40 à 04 h 25), dont ~195 minutes de `permute.py` en deux files.

## 1. Fonctions prouvées

Écart en octets faux (sortie de `mw_compare.py`). « Écrites » : variantes écrites à la main ou par script
(hors `permute.py` et hors balayage des copies, voir §4). « Permute » : minutes de `permute.py`.

| Adresse | Nom | Fichier | Écart avant → après | Écrites | Permute | Forme |
|---|---|---|---|---:|---:|---|
| 8C1F3876 | `ask_symbol_to_jis` | `ask_kana.c` | 26 → 0 | 8 | 0 | test `!(c & 0x100)` dans la condition, sans locale drapeau (P9.1004) |
| 8C1F3A84 | `ask_seg_first_candidate` | `ask_candidates.c` | 8 → 0 | 4 | 6,5 | `bf = 0` après `sg = …` ; copie `n = len` avant `ask_raw_candidate(n)` (P9.1000) |
| 8C1F56C0 | `ask_can_end_phrase` | `ask_conn.c` | 8 → 0 | 2 | 0 | copie `c = p`, tests sur `c` (P9.1000) |
| 8C1F5C4E | `caseD_f` | `ask_cmd.c` | 6 → 0 | 1 | 0,1 | `register unsigned short c` (P9.1001) |
| 8C1F5FE4 | `caseD_19` | `ask_cmd.c` | 4 → 0 | 6 | 10 | copie `sl = ask_cur_segment_len` déclarée en dernier (P9.1000), à la main |
| 8C1F7C22 | `ask_dic_lookup` | `ask_sysdic.c` | 21 → 0 | 3 | 0 | `short sl;` en dernier, `sl = s.len; if ((l = sl) > u.len)` (P9.1000) |
| 8C1F87A2 | `ask_dic_add_word` | `ask_sysdic.c` | 16 → 0 | 2 | 0,8 | `t = w->text;` avant `strncpy` (P9.1000) |
| 8C1F894E | `ask_dic_delete_word` | `ask_sysdic.c` | 16 → 0 | 1 | 4,4 | `b = p;` avant `ask_block_end(b)` (P9.1000) |
| 8C1F8AA0 | `ask_entry_remove_word` | `ask_sysdic.c` | 36 → 0 | 2 | 0,4 | copie `e = p` avant les lectures de taille (P9.1003) |
| 8C1F99D0 | `ask_seg_find_words` | `ask_phrases.c` | 6 (commentaire) → 0 | 0 | 0 | déjà juste à la mesure : `near` périmée, étiquette seulement |
| 8C1F9CD0 | `ask_make_word_nodes` | `ask_phrases.c` | 4 → 0 | 6 | 2,2 | `w` sans `register`, copie `r = ref` (P9.1000) |

`ask_dic_lookup` : écart avant tiré du commentaire de départ (prouvée avant le relevé de `baseline.txt`).

## 2. `near` améliorées

| Adresse | Nom | Fichier | Écart avant → après | Écrites | Permute | Forme, puis cause du reste |
|---|---|---|---|---:|---:|---|
| 8C1F332C | `ask_connection_score` | `ask_score_rules.c` | 354 → 271 | 23 | 10 | `register int c`, `nx->word` relu (P9.1002). Reste : taille 340 contre 348 ; la variante de `permute.py` à 126 octets lit des locales non affectées et perd des accolades (sens changé) |
| 8C1F3CF8 | `ask_phrase_candidates` | `ask_candidates.c` | 17 → 2 | 17 | 10 | `len` register copié de `ph->len` pour `ask_raw_candidate`. Reste : r3 au lieu de r2 dans `tail->next = first` |
| 8C1F46FC | `ask_reading_to_form` | `ask_reading.c` | 193 → 111 | 2 | 10 | `prev` en tête, `n` register, copies `k = kind`, `rl = rp->len`, `uc = c`. Reste : registres de la boucle `kind < 5` |
| 8C1F49BE | `ask_reading_to_codes` | `ask_reading.c` | 38 → 36 | 13 | 10 | `d = out` avant `at = 0`. Reste : ordre du pool |
| 8C1F560C | `ask_can_connect` | `ask_conn.c` | 70 → 68 | 19 | 10 | copie `pos = hin` modifiée par `ask_conj_index`. Reste : `hin` brut dans r14 et `extu.b` à chaque usage dans l'image |
| 8C1F7A96 | `ask_sjis_to_jis` | `ask_code.c` | 19 → 7 | 33 | 10 | copie `unsigned short w = c` modifiée à sa place (P9.1006). Reste : `lo` lu dans la copie, `h` dans `c` |
| 8C1F7D88 | `ask_sysdic_lookup` | `ask_sysdic.c` | 35 → 33 | 3 | 10 | `d->plen` avant `d->len`, `&klen;` au lieu de `volatile` (P9.1005). Reste : rotation des registres sauvés |
| 8C1F7ECC | `ask_dic_parse_words` | `ask_sysdic.c`, `ask_dic_words.c` | 70 → 32 | 12 | 10 | `&n; &maxp;` au lieu de `volatile` (P9.1005), copies `b = e`, `k = n`. Reste : rotation des registres sauvés |
| 8C1F80A2 | `ask_sysdic_lookup_exact` | `ask_sysdic.c` | 10 → 5 | 12 | 10 | `long kl`, copie `hi = q`. Reste : un registre |
| 8C1F8D4C | `ask_number_format` | `ask_sysdic.c` | 185 → 177 | 2 | 10 | copie `unsigned long um = m`, retour par copie `register`. La variante de `permute.py` à 117 octets écrit par un pointeur non initialisé : écartée |
| 8C1F91A8 | `comkan_henkan` | `ask_comkan.c` | 481 → 68 | 7 | 10 | `cnt` en `unsigned char`, `best` `long`, copies de `a` et de `ret`. Reste : la copie de `a` en pile |

## 3. `near` sans gain

| Adresse | Nom | Fichier | Écart | Écrites | Permute | Cause |
|---|---|---|---:|---:|---:|---|
| 8C1F426C | `ask_candidate_width` | `ask_candlist.c` | 3 | 0 | 0 | doublon : prouvée dans `ask_candidates.c` (pool commun) ; ligne de renvoi ajoutée |
| 8C1F42C2 | `ask_candidate_nth` | `ask_candlist.c` | 41 | 0 | 0 | doublon, idem |
| 8C1F5E2C | `caseD_14` | `ask_cmd.c` | 7 | 0 (balayage des copies) | 10 | r1 au lieu de r2 pour `b` |
| 8C1F79E4 | `ask_codes_to_sjis` | `ask_code.c` | 6 | 10 | 10 | place de `i` (registre) |
| 8C1F9034 | `comkan_kouho_kind` | `ask_comkan.c` | 8 | 9 | 10 | l'image charge l'adresse dans r0 |
| 8C1F9674 | `ask_analyze` | `ask_phrases.c` | 26 | 0 (balayage des copies) | 10 | registres de boucle |
| 8C1F9DD4 | `ask_seg_find_phrases` | `ask_phrases.c` | 6 | 7 | 10 | registres |
| 8C1F9E7E | `ask_extend_phrases` | `ask_phrases.c` | 32 | 8 | 10 | l'image fait `mov #3; add; mov.b` |
| 8C1F50B0 | `ask_romaji_parse` | `ask_romaji.c` | ~492 (sous `#if 0`) | 7 | 0 | autos en pile dans l'image ; structures à un champ et `&x;` sans effet |
| 8C1F8D02 | `ask_learning_enabled` | `ask_number.c` | 1 | 0 | 0 | doublon : prouvée dans `ask_sysdic.c` |
| 8C1F8D08 | `ask_number_word` | `ask_number.c` | 1 | 0 | 0 | doublon, idem |
| 8C1F8D4C | `ask_number_format` | `ask_number.c` | 186 | 0 | 0 | doublon de la `near` de `ask_sysdic.c` (177) ; ligne de renvoi ajoutée |
| 8C1F8ECE | `ask_number_candidates` | `ask_number.c` | 71 | 0 | 0 | doublon : prouvée dans `ask_sysdic.c` |

## 4. Méthode

- `permute.py` a tourné en deux files (au plus deux recherches à la fois pour le lot), `--jobs 4 --iters
  1000000 --max-minutes 10`, une fois par `near`. Une seconde recherche prévue sur trois `near` améliorées a
  été arrêtée dès son départ (plafond de 10 minutes déjà atteint).
- Chaque MATCH a été relu, réduit au minimum (retrait de chaque mutation une à une), puis la temporaire
  `_tNNN` renommée. Une meilleure variante de `permute.py` qui change le sens a été écartée
  (`ask_can_connect` : temporaire lue sans être affectée quand le test est faux).
- Balayage des copies (P9.1000) : un petit script (`cpv.py`, brouillon) insère `T _cpy; _cpy = e;` avant
  chaque instruction qui lit `e`, pour une liste d'expressions et de types donnée à la main. Une compilation
  par essai. Il a trouvé `caseD_19` après l'échec de `permute.py` ; il n'a rien rendu ailleurs.
- Mesure : `mw_compare.py` sur une copie du fichier où les `near` voulues deviennent des `@addr`.

## 5. Points à trancher

1. **Copies qui n'orientent que les registres** (P9.1000, P9.1003, P9.1006) : `n = len;`, `sl = s.len;`,
   `pa = a;`… Même sens, aucune écriture morte : je les ai intégrées sans commentaire d'exception. Elles font
   la moitié des preuves. À confirmer par l'utilisateur, comme les écritures mortes (décision du 2026-12-04).
2. **`&x;` au lieu de `volatile`** (P9.1005, P9.460) : `ask_sysdic_lookup` et `ask_dic_parse_words` avaient
   un paramètre ou une locale `volatile` artificiel, retiré. Ce sont deux `near`.
3. **Prototype de bloc dans `ask_can_end_phrase`** : il garde `unsigned char ask_conj_index(unsigned char);`
   (phase 110) face à une définition K&R. `ask_can_connect` n'en a plus besoin.
4. **`comkan_henkan`** : `cnt` passe en `unsigned char`. Même valeur tant que l'entrée fait moins de 41
   octets (une passe par caractère au plus), ce que la fonction vérifie en tête.
5. **Doublons** : `ask_number.c` (4 `near`) et `ask_candlist.c` (2) répètent des fonctions prouvées ou plus
   avancées ailleurs. À retirer du décompte des `near` ou à supprimer.
6. **Commentaires de `near` anciens** : les phrases sur les registres d'avant la phase 119 restent dans
   `ask_reading_to_form` et `comkan_henkan` ; la ligne « Phase 119 » ajoutée donne l'état courant.

## 6. Écarts aux consignes

- Scripts de brouillon (`m.py`, `var.py`, `cpv.py`, `runq.sh`, `skip.sh`) dans `scratch-1/`, hors dépôt.
- Le balayage automatique des copies (`cpv.py`) a compilé plusieurs centaines de variantes en plus des
  variantes écrites. Elles ne sont pas comptées dans la colonne « Écrites » (plafond de 100 respecté pour
  celles-ci ; le plus haut est 33 pour `ask_sjis_to_jis`).
- J'ai ajouté des lignes aux files de `permute.py` pendant qu'elles tournaient. Trois secondes recherches
  (`ask_phrase_candidates`, `ask_sjis_to_jis`, `ask_sysdic_lookup_exact`) ont été arrêtées au départ pour
  rester sous 10 minutes par `near`.
- `ask_number.c` et `ask_candlist.c` : seule une ligne de renvoi a été ajoutée (aucun code changé).
- Aucun `@flags` changé, aucun pragma, aucun `volatile` ajouté (deux retirés).

## 7. Auto-contrôle

Tirage de 20 `near` sur 36 (graine 2026) : 8C1F332C, 8C1F3876, 8C1F3A84, 8C1F426C, 8C1F49BE, 8C1F5FE4,
8C1F79E4, 8C1F7C22, 8C1F7D88, 8C1F7ECC (deux fichiers), 8C1F87A2, 8C1F894E, 8C1F8D02, 8C1F8D4C (deux
fichiers), 8C1F8ECE, 8C1F9674, 8C1F99D0, 8C1F9E7E. Pour chacune, la mesure finale (toutes les `near` passées
en `@addr` dans une copie) donne l'écart écrit dans son commentaire et dans les tableaux ci-dessus ; les
`@addr` donnent MATCH. `tools/run_proofs.sh` sur les 12 fichiers de preuve touchés : 12 passent, 0 échec,
138 fonctions identiques. Aucun `@addr` perdu (`git diff` : 11 lignes `@addr` ajoutées, aucune retirée).
