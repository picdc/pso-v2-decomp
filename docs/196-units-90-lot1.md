# Phase 93, lot 1 : SHC, `dricas_auth`, fonctions jamais tentées

Spec : `specs/092-target-3/`. Worktree `phase93-1`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single` (`-macsave=0` pour l'objet miniwave). Mission « ciblé » : 96 fonctions de
`dricas_auth` dont l'adresse n'apparaissait dans aucun fichier de `tests/mwshc/`.

## 0. Résumé

| Objet (fichier) | Fonctions écrites | Prouvées | Near | Dont du brief |
|---|---|---|---|---|
| miniwave, début 8C2387E4-8C238FE9 (`dricas_miniwave.c`) | 35 (+4 hors functions.csv) | **32** | 3 | 15 prouvées, 1 near |
| miniwave, code kanji 8C239732-8C2397CF (`dricas_kanji_code.c`) | 2 | **1** | 1 | 1 prouvée, 1 near |
| miniwave, fin 8C239A26-8C239B03 (`dricas_wave_keyword.c`) | 3 (+1) | 0 | 3 | 1 near |
| poignée de main SSL 3, 8C2352B2-8C23556F (`dricas_ssl3_client.c`) | 5 | **1** | 4 | 1 prouvée, 4 near |
| protocole SSL, initialisation 8C235570-8C2356B7 (`dricas_ssl_setup.c`) | 3 (+1) | **2** | 1 | 1 near |
| grands entiers, division 8C22F5A4-8C22F90B (`dricas_bn_div.c`) | 5 | 0 | 5 | 4 near |

- **17 fonctions du brief prouvées** à l'octet : `waveMail_strncmp_nocase`, `waveMail_isxdigit`,
  `waveMail_format_int`, `waveMail_memmove`, `waveMail_inet_addr_substring`,
  `waveMail_skipwhite_substring`, `waveMail_findwhite_substring`, `wave_month_index`,
  `waveMail_atotime_substring`, les six enveloppes `waveMail_*_a` (strchr, strrchr, skipwhite, atoui,
  findwhite, atotime), `waveMail_isalpha`, `ssl3_send_client_key_exchange_step`.
- **Preuves hors brief** (adresses déjà citées ailleurs) : `waveMail_atoui_substring` et `ssl_setup`
  (jamais écrites jusqu'ici), et cinq near anciens levés : `waveMail_strrchr_substring`,
  `waveMail_memcmp`, `waveMail_format_substring`, `waveMail_strcpy`, `waveMail_strcat`
  (`dricas_wavemail.c`, phase 83). Les autres fonctions de miniwave déjà prouvées sont recomparées.
- **12 near du brief** documentés (§3) ; 67 fonctions du brief restent non écrites (§3, fin).
- docs/45 : **P9.460 à P9.464** (5 patterns) et 5 lignes d'index après la ligne P9.446.
- `symbols/proofs.csv` non touché. Aucune valeur de dump utilisée.

## 1. Objets et îlots

- **Recensement des îlots** (P9.446) au brouillon : désassemblage de 8C22F400-8C23A200, pour chaque
  fonction les mots de pool lus (`mov.l/mov.w @(disp,pc)`, mots de pool exclus du décodage) et les
  `bsr`/`bra` sortants. Îlots contenant du brief : 8C22F5A4-8C22F90B (division), 8C2301F2-8C2306AB
  (début X.509), 8C2318F8-8C231B5B (magasin), 8C235070-8C2352B1, 8C2352B2-8C23556F,
  8C235570-8C2356B7, 8C2356B8-8C235DD3 (SSL 2), 8C235DD4-8C235F6F, 8C236D54-8C237817 (enregistrement
  SSL 3), 8C2387E4-8C238C99 (miniwave), 8C239576, 8C239732, 8C2397AE, 8C239A26-8C239B03.
- **libwave.a du Katana R10.1** (`Gnu/libwave.a`, `miniwave.obj.elf`) est la conversion ELF de
  l'objet SHC : mêmes membres dans le même ordre, plusieurs fonctions identiques à l'image
  (`waveMail_guess_kanji_code` 208/208 mots, `waveMail_convert_kanji_code`, `waveMail_isalpha`,
  `waveMail_memmove`). Lu comme guide de structure seulement (rien copié).
- **miniwave** s'étend de 8C2387E4 à 8C239B03 (un seul objet : `waveMail_skip_keyword_nocase` appelle
  `waveMail_strlen` par `jsr` car la cible est à plus de 4 Ko, comme dans la R10.1). Fonctions
  absentes de `functions.csv` : 8C238EF4 (`waveMail_strncmp_a` dans la R10.1), 8C238F1C
  (`waveMail_format_substring_a`), 8C238F20 (`waveMail_strstr_substring_a`), 8C238F34
  (`waveMail_strncmp_nocase_a`), 8C238FEA-8C239575 (sans doute `waveMail_convert_to_internal_text`,
  ~1 400 octets), 8C239A6C (fonction vide). Comparées au brouillon avec une étiquette, les quatre
  premières correspondent ; elles restent sans `@addr` dans le fichier.
- **Début de miniwave écrit d'un bloc** (P9.461) : du début de l'objet au pool des tests kanji.
  Les pools tombent seuls aux places de l'image ; il a suffi de tailles justes.
- **Table des mois** : `char *wave_month_names[12]` en 8C345700 (`@sym`, nom proposé : absent de
  `globals.csv`). `waveMail_atotime_substring` reconnaît trois formats (« Jour, JJ-Mmm-AA »,
  « Jour, JJ Mmm AAAA », asctime) et rend des secondes depuis 1990 avec des années de 366 jours et
  des mois de 31 jours (constantes 31 622 400 et 2 678 400 de l'image), ou -1.
- **Contexte SSL** (complète docs/195 §1) : `state` en 4, `options` en 8, liste de suites `short`
  en 0x0C (nombre) et 0x0E (8 suites par défaut : 0, 1, 2, 3, 4, 5, 8, 9), premiers mots des secrets
  MAC 0x108/0x124/0x140/0x15C, clé publique du serveur 0x398, copie du secret premaître 0x4CC
  (48 octets), aléa 0x544, tampon 0x4E24 (2e argument de `ssl_setup`), taille 0x4E2C, rappel 0x4E3C,
  compteurs 0x4E20-0x4E38. `ssl_setup_state[0]` (8C344B48) : initialisation unique.
- **ClientKeyExchange** : secret premaître 3, 0 puis 46 octets aléatoires (brassage tant que le
  générateur demande de la graine), chiffrement RSA (nouvel essai si 0x12C, sinon -11), longueur
  sur 3 octets.

## 2. Ce qui a fait correspondre

- Objet entier dans l'ordre de l'image, near de taille juste compris (P9.461) : 32 fonctions de
  miniwave dont `waveMail_atotime_substring` (528 octets) du premier coup.
- `&n;` pour garder un paramètre en pile (P9.460, `waveMail_format_substring`).
- `while (*s != 0)` (P9.462), ternaire, paramètre réutilisé, `*d = *s; d++; s++;`, ordre des
  branches (P9.463).
- `p = addr; end = addr + 3; for (; p < end; p++)` (ordre `add #3` puis copie) ; `int v` pour un
  `cmp/gt` signé ; `s++` avant `len--` (P9.362).
- `#pragma section` par fonction pour isoler une feuille du pool de la précédente
  (`waveMail_isalpha`).
- Champs de structure explicites ; deux `jsr` vers `ssl_init_once`/`ssl_set_ca_store` dans un `if`
  sur `ssl_setup_state[0]`.

## 3. Impasses et near (formes essayées)

- **`waveMail_strstr_substring`** (4 octets) : `&r;` donne la pile et le créneau `bt.s`, mais r3 au
  lieu de r2 pour `r--`. Essayé : `volatile` (créneau perdu), tableau d'un élément, paramètre réutilisé
  (`slen`), `r--` séparé, ordre des déclarations, fonctions placées avant (P9.82), `-size/-speed`.
- **`waveMail_strlen`** (hors brief) : taille juste ; l'image recharge les deux constantes dans la
  boucle des mots et range 0x80808080 avant 0xFEFEFEFF dans le pool. Essayé : `goto` de reprise,
  `do/while`, constantes en variables, ordre des opérandes. Laisse `waveMail_memcpy` near par le pool.
- **`waveMail_convert_kanji_code`** (100 contre 116) : l'image garde l'octet haut dans r14 avec une
  copie en pile jamais relue et relit l'octet bas en pile (cadre de 8). Essayé : `char`/`unsigned
  char`, `&c1`/`&c2` (seuls ou ensemble), forme en instructions.
- **`ssl_handshake_init`** : numéros de séquence remis à zéro par `mov #0,r3 ; mov r3,r2` alors que
  r13 vaut déjà 0 : même impasse que P9.425 (deuxième cas). Essayé : affectations simples, `0UL`,
  casts, variables `z`/`z2`, chaînes dans les deux sens. Near de taille juste (relecture de
  `wseq_hi`) qui garde le pool et prouve `ssl_setup`.
- **`ssl3_send_client_key_exchange`** : cadre juste ; l'image vide le pool après le premier `bra`
  (8C235340) et garde `ssl_random_stir`/`ssl_random_bytes_needed` dans r10/r12 ; SHC garde ici
  l'adresse de `pms` dans r10 et vide le pool plus loin. Essayé : boucle de graine en `for(;;)` puis
  en condition à virgule (meilleure), `&pms[0]`, `pms + 0`. Les trois suivantes (`change_cipher_step`
  1 octet, `send_finished`, `get_finished`) dépendent de ces pools.
- **`ssl_bn_divmod`** (484 contre 486) : registres et emplacements de pile (`ds.d` dans l'emplacement
  du paramètre `a`, `ssl_bn_sub_words` dans r8). Essayé : deux restes distincts, pointeurs `t1d/t2d`,
  `*(dd + dn - 1)`. `ssl_bn_norm_bits` (1 octet de pool) et `ssl_bn_mod` (3) suivent ;
  `ssl_bn_div_word` : taille juste, pointeurs de `a`/`q` permutés (pile/r8) ; essayé `while (i-- >= 0)`
  (meilleur), ordre des déclarations et des affectations, `hi` séparé.
- **`waveMail_skip_keyword_nocase`** : 1 octet de pool, faute de `wave_strstr_nocase_substring`
  (128 octets de code contre 126 ; permute.py 3 000 essais, 51 octets au mieux).
- **Non écrits** (67 du brief) : objet X.509/ASN.1 8C2301C8-8C231838 et magasin 8C2318F8-8C231EF6
  (îlots repérés, grosses fonctions à pile superposée) ; reste de la poignée de main SSL 3
  (8C234BAC-8C2352B1) et SSL 2 (8C2356B8-8C235DD3) ; dérivation de clés 8C235DD4-8C236448 ; couche
  d'enregistrement SSL 3 8C236AB4-8C23780B (un seul îlot de 13 fonctions) ; `ua_auth_query` ;
  `waveMail_guess_kanji_code` (416, identique à la R10.1, à tenter) ; `waveMail_strcmp_nocase`,
  `waveMail_isalnum`, `waveMail_safe_mod`, `wave_base64_encode` (bsr vers le début de l'objet à
  travers la fonction absente 8C238FEA) ; `wave_gmtime`.

## 4. Points à vérifier par l'agent principal

- `symbols/proofs.csv` : 36 `@addr` correspondants dans les nouveaux fichiers, dont 24 preuves
  nouvelles (17 du brief, `waveMail_atoui_substring`, `ssl_setup`, cinq near levés de
  `dricas_wavemail.c`) ; les 12 autres sont des recomparaisons de preuves existantes
  (`dricas_wavemail.c`, `dricas_kanji.c`, `dricas_ssl_leaf.c`).
- `dricas_wavemail.c` garde ses near pour `strrchr`, `memcmp`, `format_substring`, `strcpy`, `strcat` :
  désormais prouvées dans `dricas_miniwave.c` (formes différentes ; à harmoniser ou laisser).
- Étiquette raccourcie `ssl3_send_cke_step` pour `ssl3_send_client_key_exchange_step` (P9.464) :
  la ligne de preuve doit porter le nom de `functions.csv`.
- Fonctions absentes de `functions.csv` : 8C238EF4, 8C238F1C, 8C238F20, 8C238F34, 8C238FEA (gros
  trou), 8C239A6C, 8C235682 (`return 0`). Globale proposée : `wave_month_names` 8C345700.
- docs/45 : P9.460-P9.464 après P9.446, index après la ligne P9.446.

## 5. Contrôles et auto-contrôle (graine 2026)

- `tools/run_proofs.sh` complet depuis le worktree : code de sortie 0, aucun échec.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction (seulement des « À RELIRE » préexistants).
- Auto-contrôle : 20 éléments tirés (`random.seed(2026)`, `random.sample`) parmi 58 (36 `@addr`,
  17 near, 5 patterns). Noms relus contre `functions.csv` : 18 identiques, 1 étiquette raccourcie
  documentée (`ssl3_send_cke_step`) ; `@addr` recomparés (`MATCH`) ; near recomparés (écarts
  annoncés : `ssl3_send_finished` et `ssl3_get_finished` corrigés en octets après relecture) ;
  P9.462 relu contre le désassemblage (`mov #0,r1` en 8C238A82). **20/20** conformes après ces deux
  corrections de commentaire.
