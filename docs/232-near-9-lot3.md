# 232 — `near` SHC petites et « taille juste », en-têtes douteux, lot 3 (phase 128)

_Chantier de `specs/127-near-9/`, lot 3 (US2). Sous-agent SHC ; l'agent principal intègre. 2026-12-07._

Fichiers : 26 fichiers de `tests/mwshc/shc/` (liste de la mission). Compilateur : SHC 5.1r13.

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **0** |
| Artifice retiré | `ask_extend_phrases` : forme saine versée, 18 → 63 octets, taille juste, voisines intactes |
| Effet sur `shc_matched` | **aucun** : 1 122/1 174 avant et après |
| En-têtes douteux relus | 17 : 10 de la mission, plus 7 trouvés (`// near` d'une adresse déjà prouvée ailleurs) |
| En-têtes corrigés (`// near` → `// doublon`) | 17, dans 12 fichiers |
| Preuves perdues | 0 (`tools/run_proofs.sh` sur les fichiers touchés : voir « Vérification ») |
| Recherches `permute.py` | 12 recherches de 25 min (`--jobs 2`, `--types`), plus une épuisée en 47 s : 1 gain de forme (`ask_extend_phrases`, sans artifice) |
| Variantes écrites (main et petits scripts) | ~90, au plus 26 par fonction (`ssl3_mac_md5`) |
| Patterns versés | P9.1420 (outil : comptage par adresse), P9.1421 (impasse : octet lu par adresse calculée) |
| Début de fonction nouveau | aucun |

## 1. En-têtes douteux

### Comment `shc_matched` compte

`tools/coverage.py` (`shc_functions`) prend les adresses des îlots SHC dans `symbols/functions.csv` et compte
celles qui sont dans les étiquettes des preuves (`match_units.status()`). Le compte est **par adresse** : une
adresse prouvée par une `@addr` (ou une `@library`) dans un fichier compte, quelle que soit la forme du même code
dans un autre fichier. Une `// near` en double n'enlève rien et n'ajoute rien. Aucun outil ne lit les lignes
`// near` sauf `permute.py` (cible désignée à la main). Pattern P9.1420.

### Constat

Les dix en-têtes de la mission désignent des adresses déjà prouvées, à la même adresse, dans le fichier de l'objet
entier. Elles sont déjà comptées. Les copies diffèrent ici parce que le fichier est partiel : registres et pool
dépendent des voisines (P9.82) et de la place du pool commun. Mesure : `near` passée en `@addr` dans une copie de
brouillon.

| Adresse | Fonction | Fichier de la copie | Écart de la copie | Preuve existante |
|---|---|---|---:|---|
| 8C1F426C | `ask_candidate_width` | ask_candlist.c | 3 | `@addr` dans ask_candidates.c |
| 8C1F42C2 | `ask_candidate_nth` | ask_candlist.c | 41 | `@addr` dans ask_candidates.c |
| 8C2388E6 | `waveMail_strrchr_substring` | dricas_wavemail.c | 16 | `@addr` dans dricas_miniwave.c |
| 8C2389FE | `waveMail_memcpy` | dricas_wavemail.c | 20 | idem |
| 8C238A8A | `waveMail_strcat` | dricas_wavemail.c | 7 | idem |
| 8C238A60 | `waveMail_format_substring` | dricas_wavemail.c | 15 | idem |
| 8C2397FC | `waveMail_strcmp_nocase` | dricas_miniwave_str.c | 78 | idem |
| 8C239874 | `waveMail_safe_mod` | dricas_miniwave_str.c | 2 | idem |
| 8C2398A6 | `waveMail_isalnum` | dricas_miniwave_str.c | 28 | idem |
| 8C2398CC | `wave_base64_encode` | dricas_miniwave_str.c | 92 | idem |

`ask_candidate_width` : « code identique » est juste hors déplacements de pool. Les 3 octets faux sont les
`mov.l @(disp,pc)` : dans l'image, le pool commun est vidé en 8C1F42CE, au milieu d'`ask_candidate_nth`, avec une
entrée de plus (strncmp d'`ask_candidate_seen`). Le fichier partiel ne peut pas placer ce pool. Elle ne peut donc pas
être `@addr` ici ; elle l'est déjà dans ask_candidates.c.

Sept autres `// near` de mes fichiers sont dans le même cas, prouvées par le code de la bibliothèque du kit (fichiers
`katana_lib*.c` et `hitachi_libc_asm.c`). Trois sont des « taille juste » de la mission (`_rnd`, `_setsbit`,
`WaitStringConnect`) : déjà comptées.

| Adresse | Fonction | Fichier de la copie | Preuve existante |
|---|---|---|---|
| 8C12F950 | `_setsbit` | hitachi_libc_xcvt.c | `@addr` `__setsbit`, hitachi_libc_asm.c |
| 8C12F7C0 | `_rnd` | hitachi_libc_xcvt3.c | `@addr` `__rnd`, hitachi_libc_asm.c |
| 8C12E4A0 | `_in_atans` | hitachi_libc_inf.c | `@addr` `__in_atans`, hitachi_libc_asm.c |
| 8C1FBEEC | `ADNS_Initialize` | dns.c | `@addr` `_ADNS_Initialize`, katana_libdns.c |
| 8C200CDC | `WaitStringConnect` | ppp_pppcon.c | `@addr` `_WaitStringConnect`, katana_libppp.c |
| 8C239576 | `waveMail_guess_kanji_code` | dricas_miniwave.c | `@addr` `_waveMail_guess_kanji_code`, katana_libwave.c |
| 8C1FEA7C | `ppp_recv` | ppp_ppp.c | `@addr` `_ppp_recv`, katana_libppp.c |


### Correction

- Chaque ligne `// near ADDR nom : …` devient `// doublon ADDR nom : deja prouvee par @addr dans F (…comptee dans
  shc_matched)`, suivie de l'écart de la copie. L'historique des essais reste dessous.
- Le code des copies reste : il sert de contexte aux `@addr` voisines du fichier partiel (prototypes, `bsr`,
  registres des fonctions suivantes, P9.82). Les retirer n'apporte rien au compte.
- Point à trancher : dricas_wavemail.c, dricas_miniwave_str.c et ask_candlist.c ne prouvent plus rien qui ne le
  soit déjà dans dricas_miniwave.c et ask_candidates.c (toutes leurs `@addr` y sont aussi). On peut les garder
  (historique des preuves partielles) ou les retirer de `tests/mwshc/shc/` et de `symbols/proofs.csv`.

## 2. Fonctions reprises

Mesure : `near` passée en `@addr` dans une copie, `tools/mw_compare.py --diff`. Petit script de remplacements
(`sub.py` de la phase 127, borné à la fonction visée).

| Adresse | Fonction | Écart avant | Après | Cause lue |
|---|---|---:|---:|---|
| 8C236EFA | `ssl3_mac_md5` | 1 | 1 | `&seq.lo` tiré de r12 (`&seq`), image de la copie r6 de `q` ; forme `q[1]` : dérivation juste mais r5/r6 échangés (37) |
| 8C237098 | `ssl3_mac_sha` | 1 | 1 | même octet que `ssl3_mac_md5` (pas d'essai à part) |
| 8C1F3CF8 | `ask_phrase_candidates` | 2 | 2 | `tail->next = first` : `first` relu dans r2 (image r3) |
| 8C2356B8 | `ssl2_get_server_hello` | 4 | 4 | relu seulement : `add #72,r4` hors du créneau du `jsr` (historique de la phase 127 complet) |
| 8C22FE70 | `ssl_bn_mul_word` | 6 | 6 | `mov #0` / `add #1` et deux rangements de tête échangés |
| 8C1F79E4 | `ask_codes_to_sjis` | 6 | 6 | `mov r4,r12` (s = src) après les rangements des paramètres |
| 8C1F9DD4 | `ask_seg_find_phrases` | 6 | 6 | relu : `mov #0,r11` et `mov r5,r10` échangés autour du `bt.s` |
| 8C1F9674 | `ask_analyze` | 7 | 7 | relu : résultat d'`ask_select_phrase` dans r12 (image r11), `bf.s` |
| 8C1F7A96 | `ask_sjis_to_jis` | 7 | 7 | `lo` tiré de la copie, `h` de `c` : inversés |
| 8C1F5E2C | `caseD_14` | 7 | 7 | temporaire de `b`, `cursor--`, `cursor++` en r1 (image r2) |
| 8C239A76 | `wave_strstr_nocase_substring` | 7 | 7 | `n` et `end` échangés (r9/r10) |
| 8C237968 | `ssl_read_data` | 7 | 7 | temporaire `s->rbuf` de fin en r11 (image r10, `buf` mort) ; chargements du prologue |
| 8C1F9034 | `comkan_kouho_kind` | 8 | 8 | adresse de `comkan_kind_index` dans r0 (ici r3), `add #6,r7` hors créneau |
| 8C1FA75C | `dhc_udp_callback` | 5 | 5 | cas 4 : adresse r1 / valeur r0 (image r0 / r1, comme le cas 5) |
| 8C1FF362 | `ppp_is_abort` | 8 | 8 | après l'appel, r1 et r3 échangés |
| 8C201A6E | `pp_ipcp_check` | 2 | 2 | relu seulement : adresse du premier `pullchar` en r3 (image r2) |
| 8C238FEA | `waveMail_convert_to_internal` | 2 | 2 | relu seulement : 0x80 en r2 (image r3) |
| 8C1F9E7E | `ask_extend_phrases` | 18 (artifice) | 63 (saine) | §3 |

## 3. `ask_extend_phrases` : l'artifice `(&w->conj)[-1]` retiré (18 → 63 octets, taille juste)

- Forme saine directe `ask_can_end_phrase(w->cls, w->conj)` : 224 octets au lieu de 230, **95 octets faux**.
  La taille change, le pool du milieu (8C1F9FB0) se déplace et **`ask_phrase_merge` (`@addr` 8C1F9F94) tombe**.
  Formes partielles (`w->cls` seul : 101 / 228 ; `w->conj` seul : 97 / 226 ; locales `c`, `j` en tête : 206 /
  234) : toutes cassent `ask_phrase_merge`.
- Hypothèses de structure : champ tableau `unsigned char cc[2]` au lieu de `cls`/`conj` (tous les accès du
  fichier réécrits) : 232 octets, la seconde lecture reste en `@(disp,r12)` ; prototype K&R : 224 (pas
  d'`extu.b`, l'image n'en a pas non plus) ; paramètres `char` ou `int` avec casts `(char)` : 224.
- `permute.py --types` 25 minutes depuis la forme saine (graine 12831, 20 580 essais) : **63 octets, taille
  juste**, toutes les `@addr` du fichier gardées. Réduit à trois changements sûrs : `register ASK_AN *list;`,
  copie `cj = w->conj;` passée au premier appel (même valeur), ordre `last = 0; head = 0;`. Sans `register` ou
  sans la copie, la taille retombe à 224 ; sans l'ordre : 64.
- **Forme versée** (consigne de la mission) : sans artifice, 63 octets au lieu de 18, taille juste, voisines
  intactes (`ask_phrase_merge` prouvée, `ask_analyze` 7 et `ask_seg_find_phrases` 6 inchangées).
- Reste : l'image lit les deux octets du second appel par `mov #3,r3 ; add r12,r3 ; mov.b @r3,r5` puis
  `mov #2,r3 ; add r12,r3 ; mov.b @r3,r4`, et laisse `nop` dans le créneau du `jsr`. Le premier appel lit les
  mêmes champs par `mov.b @(3,r12),r0`. Aucune forme C saine connue ne donne cette lecture (P9.1421).
- Seconde recherche `permute.py --types` 25 min depuis la forme versée (graine 12846, 20 120 essais) : 63.

## 4. Impasses (détail)

Toutes les fonctions du tableau restent des impasses de registres ou d'ordonnancement, déjà notées deux à six
fois. Essais nouveaux de cette phase (détail dans chaque en-tête, ligne « Phase 128 ») :

- `ssl3_mac_md5` : 17 formes (q2 = q + 1 ailleurs, ordres, `register` sur q, q2, p : 42 à 85 ; forme `q[1]` avec
  déclarations, ordre, `q++`, `seqb` direct : 37 à 382) ; `permute --types` 25 min : 1. Rien à typer (aucun
  emplacement admis).
- `ask_phrase_candidates` : 6 formes du lien ; `permute --types` 25 min : 2.
- `wave_strstr_nocase_substring` : `end` remplacé par `s + slen` (121), place de `end` (8) ; permute : 7.
- `caseD_14` : 8 formes (tests inverses, préfixes, `x = x + 1`, ordre de lecture) : 7 à 140 ; permute : 7.
- `ssl_read_data` : 4 formes de la branche SSL 2 : 96 à 118.
- `ask_extend_phrases` : 12 formes de structure (§3).
- `permute.py --types` 25 min sans gain : `ssl_bn_mul_word` (6), `ask_codes_to_sjis` (6), `ask_sjis_to_jis` (7),
  `comkan_kouho_kind` (8), `dhc_udp_callback` (5) ; `ppp_is_abort` : mutations épuisées en 47 s (8).
- Non repris (historique complet, aucune hypothèse neuve) : `ssl3_mac_sha`, `ssl2_get_server_hello`,
  `ask_seg_find_phrases`, `ask_analyze`, `pp_ipcp_check`, `waveMail_convert_to_internal`.

## Points à trancher

1. Fichiers devenus redondants : dricas_wavemail.c, dricas_miniwave_str.c, ask_candlist.c (§1).
2. `ask_extend_phrases` : forme saine versée (63 octets au lieu de 18). Si l'agent principal préfère l'écart
   le plus petit, l'ancienne forme à artifice reste dans l'historique git (§3).

## Dépassements

Aucun. Au plus 26 variantes écrites par fonction ; `permute.py` : 25 minutes par fonction au plus (deux
recherches pour `ask_extend_phrases`, 50 minutes en tout, chacune sous le plafond de 30). Six recherches en même
temps au plus (`--jobs 2`, et 4 pour la première d'`ask_extend_phrases`).

## Vérification

- `tools/run_proofs.sh` sur les 20 fichiers `.c` touchés : 20/20, 253 fonctions identiques, 0 échec.
- `tools/coverage.py --no-append` : `shc_matched` 1 122/1 174 (86,19 %), inchangé.
- `tools/check_proofs_symbols.py -v` : rien de neuf (deux « À RELIRE » anciens sur `TObjCMCheck.cpp`, hors lot).
- docs/45 : P9.1420 et P9.1421 ajoutés (sections et index).

## Auto-contrôle

- Les 17 lignes `// doublon` relues par script contre le fichier cité : 17/17 ont une `@addr` à la même adresse.
- Les 18 lignes du tableau du §2 remesurées sur les fichiers finaux (`near` passées en `@addr` dans une copie,
  `mw_compare.py`) : 18/18 conformes (écart et taille). Avec les 17 doublons : 35 éléments relus, dont les 20 du
  tirage (graine 2026) ; 35/35 conformes.
