# 226 — Lot 1 (phase 122) : `near` SHC de l'ASK, du DNS, des grands entiers, du DES, du MD5 et de l'aléa

_Chantier de `specs/121-near-3/`, lot 1. 24 fichiers de `tests/mwshc/shc/` (liste `lot1.txt`). Méthode de la
phase 121 : forme saine d'abord, `permute.py` depuis elle, réduction au seul changement utile. 2026-12-06.
Brouillon : `scratch-1/` (non versionné)._

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` du lot (hors doublons d'`ask_number.c` et `dricas_kanji_code.c`, hors `ask_romaji_parse` sous `#if 0`) | 33 adresses |
| Prouvées (`@addr`) | **3** : 8C233D5A `ssl_random_seed`, 8C233DCE `ssl_random_stir`, 8C2323E6 `ssl_castore_find_cert` |
| Dues à la forme saine | **3 sur 3** |
| Écart réduit, toujours `near` | 2 : `mp_add` 43 → 26, `ssl_bn_mul_word` 20 → 18 |
| Forme plus saine au même écart | 2 : `ask_phrase_candidates` (2), `ask_sysdic_lookup_exact` (5) |
| Preuves perdues | 0 |
| Recherches `permute.py` | 20 (`--jobs 4`, 10 min chacune, deux files) : ~200 minutes |
| Patterns versés | P9.1160, P9.1161, P9.1162 ; P9.124 nuancé |

- `dricas_memfile.c` est entier : 18/18 fonctions de l'objet 8C231F14-8C2326E3.
- `dricas_random.c` : 6/6 fonctions à `@addr` ; l'objet garde 8C233D52 (`ssl_random_clear`), absent de
  `functions.csv`, sans `@addr` (inchangé).
- Les trois adresses prouvées sont dans `symbols/functions.csv`. Aucun début nouveau.
- `tools/run_proofs.sh` sur les 24 fichiers : 24 conformes, 0 échec, 204 fonctions identiques.
  `check_proofs_symbols.py` : 0 contradiction.

## 1. Ce qui a marché

- **`ssl_random_seed` et `ssl_random_stir`** (2 et 10 octets) : la forme à appel imbriqué
  `tm = wave_localtime((t = wave_time_now(0), &t));` (P9.124, phase 110) était une astuce. Forme saine :
  `t = wave_time_now(0); tm = wave_localtime(&t);` (3 octets). `permute.py` depuis elle : MATCH en 15
  essais, avec `long tick;` au lieu d'`unsigned long tick;`. `tick` n'est lu que comme 4 octets (`&tick`)
  puis remis à 0 : même sens. Le pool commun (adresses de `wave_time_now` et de
  `vsGetTickCount_wrap_wrap`) prend l'ordre de l'image, et `ssl_random_stir` passe avec (P9.1160). Le
  `long` seul, avec l'ancienne forme imbriquée : 2 et 9 octets.
- **`ssl_castore_find_cert`** (4 octets) : retirer la copie `n = str.len;` de la phase 119 et relire
  `str.len` donne MATCH sans autre changement (P9.1161). La copie ne sert plus depuis que les voisines sont
  justes.
- **`mp_add`** (43 → 26) : forme saine `x = *sp++; y = *lp++; x += y;` (45), puis `permute.py` (26), réduit sur
  128 combinaisons à quatre changements liés : `y` lu avant `x`, copie `yy = y` pour la somme et la retenue,
  `sp = a;` avant `lp = b;`, `*r++ = s;` avant la retenue (P9.1162).
- **`ssl_bn_mul_word`** (20 → 18) : forme saine sans `register` ni copies de `hi` et `c` (30), puis
  `permute.py` : deux copies chaînées `r0 = r; rr = r0;` pour `ssl_bn_fix_len`. Remplace trois copies et un
  `register`.
- **Formes plus saines au même écart** : `ask_phrase_candidates` garde 2 octets avec un seul `register`
  (`t`) et `t = ask_candidate_text;` après `head = tail = 0;` (avant : trois `register` et une copie).
  `ask_sysdic_lookup_exact` garde 5 octets sans `long kl` ni sa copie (seule `hi = q` reste).

## 2. Tableau par `near`

Écart en octets faux (`mw_compare.py`, la `near` passée en `@addr` dans une copie). « Écrites » : variantes
écrites à la main ou par petit script ; « Bal. » : balayages automatiques ; « Perm. » : minutes de
`permute.py` ; « Saine » : recherche lancée depuis une forme saine. Cause : registres, délai, ordre,
constante partagée, autre.

| Adresse | Nom | Avant → après | Écrites | Bal. | Perm. | Saine | Forme qui a marché, ou cause |
|---|---|---|---:|---:|---:|---|---|
| 8C233D5A | `ssl_random_seed` | 2 → **0** | 3 | 0 | 0 (15 essais) | oui | forme saine + `long tick` (P9.1160) |
| 8C233DCE | `ssl_random_stir` | 10 → **0** | 0 | 0 | 0 | oui | passe avec la précédente (pool commun) |
| 8C2323E6 | `ssl_castore_find_cert` | 4 → **0** | 2 | 0 | 0 | oui | copie `n = str.len` retirée (P9.1161) |
| 8C22F498 | `mp_add` | 43 → 26 | 7 | 128 | 20 | oui | P9.1162 ; reste : registres de la 2e boucle (compteur r7 dans l'image), r10 sauté |
| 8C22FE70 | `ssl_bn_mul_word` | 20 → 18 | 3 | 16 | 20 | oui | copies chaînées de `r` ; reste : registres et pile (r, a) |
| 8C1F3CF8 | `ask_phrase_candidates` | 2 → 2 | 1 | 24 | 10 | oui | forme plus saine ; reste r3 au lieu de r2 (registres) |
| 8C1F80A2 | `ask_sysdic_lookup_exact` | 5 → 5 | 3 | 0 | 10 | oui | forme plus saine ; reste len/kl r9/r8 (registres) |
| 8C1F79E4 | `ask_codes_to_sjis` | 6 → 6 | 3 | 8 | 10 | oui (41) | 12 au mieux depuis la forme saine ; `&n; &dst;` nécessaires à la taille (ordre) |
| 8C1F9DD4 | `ask_seg_find_phrases` | 6 → 6 | 0 | 16 | 10 | déjà saine | ordre (zéro de r11 avant `mov r5,r10`) |
| 8C1F5E2C | `caseD_14` | 7 → 7 | 3 | 36 | 10 | déjà saine | registres (r1 au lieu de r2) ; types et place dans le fichier sans effet |
| 8C1F7A96 | `ask_sjis_to_jis` | 7 → 7 | 2 | 80 | 10 | oui (16) | permute revient à la forme actuelle ; ordre (copie `lo = w` propagée) |
| 8C1F9674 | `ask_analyze` | 7 → 7 | 3 | 0 | 10 | sans copies (9) | `register i` nécessaire à la taille ; 9 au mieux (registres, délai) |
| 8C1F9034 | `comkan_kouho_kind` | 8 → 8 | 3 | 0 | 10 | déjà saine | registres (adresse en r0) et délai |
| 8C232CEE | `des_pc2` | 9 → 9 | 6 | 0 | 10 | déjà saine | registres fantômes (l'image saute r13 et r10) |
| 8C2300D4 | `ssl_bn_sub_word` | 12 → 12 | 0 | 12 | 0 | déjà saine | ordre du prologue (72, 1, adresse) |
| 8C2330EC | `ssl_des3_cbc_cipher` | 16 → 16 | 9 | 0 | 0 | déjà saine | ordre des arguments du 2e appel seulement (délai) |
| 8C22F530 | `mp_add_word` | 22 → 22 | 10 | 64 | 0 | taille fausse sans `register` | registres (w en r14, n en r0 dans l'image) |
| 8C22FF40 | `ssl_bn_lshift` | 24 → 24 | 2 | 0 | 0 | — | registres (0 non gardé dans l'image) |
| 8C22FD9C | `ssl_bn_mul` | 27 → 27 | 5 | 48 | 10 | oui (43) | 21 avec cinq copies forcées : non retenu ; constante partagée (adresse hissée dans r8) |
| 8C1F7ECC | `ask_dic_parse_words` (2 fichiers) | 32 → 32 | 3 | 0 | 0 | taille fausse (174) | registres et pile (P9.346) |
| 8C1F9E7E | `ask_extend_phrases` | 32 → 32 | 10 | 0 | 0 | — | autre : lecture `mov #3 ; add ; mov.b` et `jsr ; nop` non reproduits |
| 8C1F7D88 | `ask_sysdic_lookup` | 33 → 33 | 3 | 0 | 0 | taille fausse | registres et cases de pile |
| 8C1FBEEC | `ADNS_Initialize` | 34 → 34 | 3 | 0 | 0 | déjà saine | autre (P9.346 : p en pile, paramètre gardé en r4) |
| 8C1F49BE | `ask_reading_to_codes` | 36 → 36 | 0 | 12 | 0 | — | constante partagée (ordre du pool, P9.410) |
| 8C22F9BC | `ssl_dw_div_word` | 44 → 44 | 2 | 0 | 10 | oui (74) | meilleur de permute (22) à sens changé, corrigé 115 : registres |
| 8C22F7D8 | `ssl_bn_div_word` | 50 → 50 | 1 | 0 | 10 | oui (55) | meilleur de permute (32) à sens changé : registres et pile |
| 8C22F966 | `ssl_word_mul` | 50 → 50 | 3 | 0 | 10 | oui (56) | meilleur de permute (37) à sens changé ; forme SSLeay : 62 octets |
| 8C1F91A8 | `comkan_henkan` | 68 → 68 | 0 | 0 | 0 | — | autre (P9.346) |
| 8C1F560C | `ask_can_connect` | 68 → 68 | 3 | 0 | 0 | — | registres (hin brut en r14, P9.304) |
| 8C1F46FC | `ask_reading_to_form` | 92 → 92 | 2 | 0 | 0 | 193 sans copies | registres |
| 8C23356A | `ssl_md5_transform` | 93 → 93 | 0 | 16 | 0 | — | ordre et pile |
| 8C230052 | `ssl_bn_rshift` | 97 → 97 | 1 | 0 | 10 | oui (100) | meilleur de permute (75) à sens changé : ordre |
| 8C1F8D4C | `ask_number_format` (2 fichiers) | 177 → 177 | 0 | 0 | 0 | — | autre (P9.346) |
| 8C232ACC | `des_set_key` | 192 → 192 | 0 | 0 | 0 | — | registres |
| 8C1F332C | `ask_connection_score` | 271 → 271 | 0 | 0 | 0 | — | registres et constante |

Doublons non traités : `ask_number.c` (quatre fonctions d'`ask_sysdic.c`, 1, 1, 178, 71 octets) et
`dricas_kanji_code.c` (`waveMail_guess_kanji_code` 416, `waveMail_convert_kanji_code` 100 ; objets prouvés ou
mesurés dans `dricas_miniwave.c`, lot 2). Leurs commentaires portent désormais l'écart mesuré en tête.
`ask_romaji_parse` reste sous `#if 0`.

## 3. Constats

- **La forme saine a fait les trois gains.** Pour `ssl_random_seed`, la forme travaillée (P9.124) bloquait
  `permute.py` depuis deux phases ; depuis la forme saine, 15 essais. Pour `ssl_castore_find_cert`, la forme
  saine correspond seule. Leçon : remesurer la forme sans astuce avant toute variante.
- **La forme saine n'est pas toujours à la bonne taille** : `&n; &dst;` (`ask_codes_to_sjis`), `register i`
  (`ask_analyze`), `register` (`mp_add_word`), `t = klen` (`ask_sysdic_lookup`), `b = e`
  (`ask_dic_parse_words`), `(w < w)` (`mp_add_word`) restent nécessaires. Pour celles-là, la forme saine
  retenue garde ces seuls éléments.
- **`permute.py` change encore le sens** : 4 meilleurs résultats sur 20 rejetés (écriture avant l'appel qui
  écrit, copie périmée dans un test de boucle, champ écrit avant le calcul, `char`/`short`/`int` qui tronquent
  ou changent le signe).
- **Le type d'une locale déplace le pool** (P9.1160) : essayé ensuite sur `ssl_bn_mul`, `ssl_bn_mul_word`,
  `ask_reading_to_codes`, `caseD_14`, `ssl_bn_sub_word`, `ssl_md5_transform` (balayages de types) : sans gain.

## 4. Points à trancher

1. **`long tick`** dans `ssl_random_seed` : la valeur vient d'une fonction `unsigned long`. Elle n'est lue
   que par `&tick` (4 octets hachés) puis remise à 0 : même sens. Accepté selon moi ; signalé dans le
   commentaire de la preuve.
2. **`dricas_memfile.c`** : 18/18 fonctions de l'objet, en-tête laissé `@unit-partial` (îlot `dricas_auth`
   partiel, comme `dricas_bn_bytes.c` en phase 120).
3. **`ssl_bn_mul` à 21 octets** avec cinq copies forcées : non intégré (27 gardé). À reprendre si une
   forme plus simple apparaît.
4. **Doublons** `ask_number.c` et `dricas_kanji_code.c` : toujours à dédoublonner (point déjà noté en
   phase 120).

## 5. Écarts aux consignes

- **Plafond de 10 minutes de `permute.py` dépassé** pour `mp_add` et `ssl_bn_mul_word` : une seconde
  recherche de 10 minutes depuis la forme améliorée (graine 23), sans gain. 20 minutes chacune.
- Balayages de script sous 300 par fonction (128 au plus, `mp_add`).
- Aucun pragma, aucun `volatile`, aucun `@flags` changé, aucun `-lang=cpp`, aucune structure locale,
  aucune écriture morte nouvelle. Les copies ajoutées (`yy = y`, `r0 = r; rr = r0;`) sont des formes
  ordinaires, dans des `near`.

## 6. Auto-contrôle

20 lignes de `final.txt` tirées au hasard (graine 2026, `random.Random(2026).sample`) : écart en tête du
commentaire `near` contre la mesure finale. Premier tirage : 17/20 ; les trois écarts (`des_set_key`,
`waveMail_guess_kanji_code`, `ask_number_word`) venaient de commentaires sans écart en tête. Corrigés, avec
`waveMail_convert_kanji_code`, `ask_learning_enabled` et `ask_number_candidates`. Contrôle complet ensuite :
39/39 `near` des fichiers du lot ont l'écart mesuré en tête. `run_proofs.sh` : 24/24 fichiers conformes.

## 7. Coût

Environ 190 appels d'outils en 2 h 10 (13 h 20 à 15 h 30), plus 20 recherches `permute.py` (~200 minutes
de calcul en deux files).
