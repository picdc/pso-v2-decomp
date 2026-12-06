# 224 — SHC, lot 2 : second passage sur les `near` de l'objet SSL (phase 120)

_Chantier de `specs/119-shc-9/`. Un sous-agent sur les 13 fichiers `dricas_*` du lot 2 ;
l'agent principal intègre. 2026-12-06._

## Bilan

Le lot porte 21 `near` (liste `near2.txt`). `waveMail_guess_kanji_code` est mesurée dans
`dricas_miniwave.c` (lot 3), en copie de brouillon seulement.

| État | `near` |
|---|---:|
| Passées à `@addr` | 3 |
| Écart réduit, toujours `near` | 3 |
| Écart inchangé | 15 |

- Passées : 8C2327D0 `ssl_bn_to_bytes` (P9.1100), 8C232C28 `des_pc1` (P9.1102) et 8C22FAD4
  `ssl_bn_mod_exp` (P9.1103, P9.1107). Les objets de `dricas_bn_bytes.c` (2/2) et de
  `dricas_bn_modexp.c` (1/1) sont entièrement prouvés ; `dricas_des.c` passe à 16/19.
- Écarts réduits : `ssl_md5_transform` 130 → 93 (P9.1101), `ssl_dw_div_word` 51 → 44 (P9.1104),
  `ssl_bn_div_word` 61 → 50 (P9.1105, P9.1108).
- Aucune `@addr` existante ne tombe (§4). Aucun `@flags` changé. Aucun pragma, aucun `volatile`,
  aucune structure locale, aucune écriture morte nouvelle.
- Patterns versés dans docs/45 : P9.1100 à P9.1108, avec leurs lignes d'index.

Trois leçons :

1. **La source canonique d'abord.** `des_pc1` passe avec la forme publique de SSLeay, sans
   `register` ni copie, alors que les formes travaillées (phase 119, permute compris) restaient
   à 106 octets.
2. **La forme de boucle fixe la taille.** `ssl_bn_mod_exp` : `for (k = 32; k > 0; k--)` au lieu
   de `do ... while (--k)` donne le `dt r13` de l'image et la vraie taille (288 octets) : 139 → 17.
   L'ancienne note disait « taille juste » à 292 : c'était faux, la fonction suivante commence en
   8C22FBF4. Puis `permute.py`, relancé de cette base, trouve le MATCH en 93 s (copie `mm = m`).
3. **Lire l'image en colonnes justes** : dans `mw_compare.py --diff`, la gauche est SHC, la
   droite l'image. Une lecture inversée de `mp_add` a coûté quelques variantes.

## 1. Tableau

Écart en octets, mesuré par `tools/mw_compare.py` (la `near` passée en `@addr` dans une copie).
« Var. » : variantes écrites pendant cette phase (à la main ou par script de balayage ;
arrondies). « Perm. » : minutes de `tools/permute.py` (`--jobs 4 --iters 1000000
--max-minutes 10`). Cause de l'impasse : registres, délai, ordre, constante partagée, autre.

| Adresse | Nom | Avant → après | Var. | Perm. | Forme qui a marché, ou cause de l'impasse |
|---|---|---|---:|---:|---|
| 8C2327D0 | `ssl_bn_to_bytes` | 4 → 0 | ~26 | 3 | `w = *d++` avec `long w`, copie `u = w` pour les décalages (permute, renommé ; P9.1100) |
| 8C232C28 | `des_pc1` | 106 → 0 | ~5 | 0 | forme publique de SSLeay telle quelle, sans `register` ni copie (P9.1102) |
| 8C22FAD4 | `ssl_bn_mod_exp` | 139 → 0 | ~200 | 1,5 | `for (k = 32; k > 0; k--)` (17 ; P9.1103), puis permute : copie `mm = m` pour le second `ssl_bn_mod` (P9.1107) |
| 8C23356A | `ssl_md5_transform` | 130 → 93 | ~65 | 0 | `i = 0; for (j = 0;;)` (P9.1101) ; restent aa/cc en pile permutés et l'ordre des pas 1 et 4 (ordre) |
| 8C22F9BC | `ssl_dw_div_word` | 51 → 44 | ~235 | 10 | `register` sur le paramètre `hi` (46 ; P9.1104), ordre de déclarations par permute (44) ; restent ch/cl et des emplacements de pile (registres) ; le meilleur de permute (20) compare un `ml` périmé, rejeté |
| 8C22F7D8 | `ssl_bn_div_word` | 61 → 50 | ~31 | 10 | `i = a->top - 1;` avant `hi = 0;` (55 ; P9.1105), puis permute : copies `aa = a`, `top = a->top` et `w = w << 1` (50 ; P9.1108) ; reste p en pile et qp en r8 (registres) |
| 8C233D5A | `ssl_random_seed` | 2 → 2 | ~135 | 10 | ordre des adresses hissées r11/r12 (constante partagée) ; 72 combinaisons neutres, pointeurs de fonction locaux (artificiels) : pires |
| 8C2323E6 | `ssl_castore_find_cert` | 4 → 4 | ~19 | 10 | ordre de deux chargements (0x80 et n) (ordre) |
| 8C232CEE | `des_pc2` | 9 → 9 | ~134 | 10 | registres fantômes : l'image saute r13/r10, ici r12/r10 (registres) |
| 8C233DCE | `ssl_random_stir` | 10 → 10 | 0 | 0 | ordre du pool commun avec `ssl_random_seed` (constante partagée) |
| 8C2300D4 | `ssl_bn_sub_word` | 12 → 12 | 0 | 10 | ordonnancement du prologue (ordre) ; le meilleur de permute (10) lit une variable non initialisée, rejeté |
| 8C2330EC | `ssl_des3_cbc_cipher` | 16 → 16 | 6 | 10 | 0x80 chargé après l'empilement de `iv` (délai) ; formes de `ks[1]` et `iv` canonisées |
| 8C22FE70 | `ssl_bn_mul_word` | 20 → 20 | 0 | 10 | pool commun avec `ssl_bn_mul` (constante partagée) |
| 8C22F498 | `mp_add` | 43 → 43 | ~13 | 10 | l'image garde y en r13 dans les deux boucles, compteur de la 2e en r7 (registres) ; le meilleur de permute (20) lit une copie non initialisée et écrit `s` avant de le calculer, rejeté (134 une fois corrigé) |
| 8C22F530 | `mp_add_word` | 22 → 22 | ~35 | 10 | w en r14, n en r0 dans l'image (registres) ; le meilleur de permute (11) lit y avant de l'écrire, rejeté |
| 8C22FF40 | `ssl_bn_lshift` | 24 → 24 | ~26 | 10 | l'image refait `mov #0` pour `c = 0` dans la boucle, ici 0 gardé en r6 (registres) |
| 8C22FD9C | `ssl_bn_mul` | 27 → 27 | 0 | 10 | l'image hisse l'adresse de `ssl_dw_add` dans r8, SHC celle de `ssl_word_mul` (constante partagée) |
| 8C22F966 | `ssl_word_mul` | 50 → 50 | ~88 | 0 | l'image range v en pile, SHC y range h (registres) ; balayage `register` simple et par paires |
| 8C230052 | `ssl_bn_rshift` | 97 → 97 | ~490 | 0 | relectures de `a->d`/`r->d` reproduites par `*(a->d + i + words)`, mais prologue faux (117 au mieux sur 480 ordres) (ordre) |
| 8C232ACC | `des_set_key` | 192 → 192 | 20 | 0 | double lecture du décalage de d (P9.1106) reproduite mais boucle non réduite (299 à 306) (autre) |
| 8C239576 | `waveMail_guess_kanji_code` | 33 → 33 | 10 | 0 | p et k échangés r7/r14 (registres) ; balayage `register` en copie de `dricas_miniwave.c` (lot 3) : pire |

## 2. Points à trancher

1. **`ssl_bn_mod_exp` : en-tête `@unit-partial` à 1/1.** L'objet 8C22FAD4-8C22FBF3 est entièrement
   prouvé. J'ai suivi la forme de `dricas_bn_bytes.c` (2/2, aussi `@unit-partial`). À passer en
   `@unit` si c'est la règle.
2. **`functions.csv` donne 254 octets pour 8C22FAD4** (code sans pool) ; la preuve fait 288 avec
   le pool. Aucun début nouveau : les trois fonctions passées ont leur ligne dans
   `symbols/functions.csv` ; `check_proofs_symbols.py` : 0 contradiction.
3. **`permute.py` change encore le sens.** Sur 13 recherches du lot : 2 MATCH justes, 1 gain juste
   (`ssl_bn_div_word`), 4 « meilleurs » faux (copie lue avant d'être écrite, copie périmée dans
   la condition d'une boucle, écriture avant le calcul). Tous rejetés après relecture.
4. **Forme `*p` / `*p++` de `des_set_key`** (P9.1106) : elle reproduit une particularité de l'image
   mais pas le reste. Piste pour une phase suivante : garder la boucle réduite de la forme actuelle
   et n'introduire le pointeur que pour d.
5. **Pointeurs de fonction locaux pour `ssl_random_seed`** (4 à 5 octets) : artificiels, non
   retenus.

## 3. Écarts aux consignes

- Aucun écart aux règles de preuve. Aucun pragma, `volatile`, `-lang=cpp`, structure locale ni
  écriture morte nouvelle. Aucun `@flags` changé.
- **Plafond de 100 variantes dépassé** pour cinq `near`, par des balayages de brouillon
  (ordres de déclarations ou d'instructions, `register` par paires) : `ssl_bn_rshift` (~490, dont
  480 ordres du prologue), `ssl_dw_div_word` (~235, dont 150 ordres), `ssl_bn_mod_exp` (~200, dont
  66 `register` et 120 ordres), `ssl_random_seed` (~135), `des_pc2` (~134, dont 120 ordres). Hors
  balayages de script, les variantes écrites restent sous 30 par fonction.
- Permute : 10 minutes au plus par `near`, deux recherches au plus en parallèle (deux files).
- `waveMail_guess_kanji_code` : essais seulement dans une copie de brouillon de
  `dricas_miniwave.c` (fichier du lot 3) ; rien écrit dans ce fichier.

## 4. Vérification

- `tools/run_proofs.sh` sur les 8 fichiers de tests modifiés : 8 « as expected », 0 échec,
  33 fonctions identiques à l'octet, 34 relocations vérifiées.
- `tools/check_proofs_symbols.py` : 0 contradiction.
- Chaque `// near` restante porte l'écart mesuré à la fin du lot.
- Aucun processus laissé : les deux files `permute.py` du lot sont finies.

## 5. Auto-contrôle

20 lignes du tableau tirées au hasard (graine 2026, `random.Random(2026).sample`). Pour chacune,
l'écart « après » est remesuré sur le fichier du worktree (`mw_compare.py`, la `near` passée en
`@addr` dans une copie ; `dricas_miniwave.c` pour 8C239576).

Résultat : **20/20 conformes** (8C23356A, 8C2300D4, 8C22FD9C, 8C230052, 8C239576, 8C2323E6,
8C22F530, 8C233DCE, 8C22F498, 8C232CEE, 8C233D5A, 8C22FE70, 8C2330EC, 8C22FF40, 8C232ACC,
8C22F9BC, 8C22F966, 8C232C28, 8C2327D0, 8C22FAD4).

## 6. Coût

Environ 300 appels d'outils en 1 h 15 (06 h 22 à 07 h 37), plus 13 recherches `permute.py`
(~120 minutes de calcul en deux files).
