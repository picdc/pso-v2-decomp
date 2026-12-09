# 233 — `near` SHC, lot 4 : ASK, PPP, modem, libc Hitachi (phase 129)

_Chantier de `specs/128-near-10/`, US2, lot 4. Sous-agent SHC (5.1r13) ; l'agent principal intègre. 2026-12-09._

Cibles : 26 `near` dans 16 fichiers de `tests/mwshc/shc/`. Mesure : copie du fichier où la `near` devient
`@addr` (`tools/mw_compare.py`, pool compris). Les 26 mesures de départ sont égales aux en-têtes.
Essais dans le brouillon ; formes et scripts gardés hors dépôt dans
`../scratch/p129/lot4/` (`forms/`, `scripts/`, `notes.txt`).

## Point d'étape : consigne du coordinateur en cours de lot

À 09:25, le coordinateur a signalé que 17 adresses de mes fichiers sont prouvées par NETSDK104 (lot 5,
`// @library netsdk104:`) et qu'il passera lui-même leurs `// near` en `// doublon`. J'ai donc **retiré mes deux
gains de forme** sur ces adresses (`ask_can_connect`, `ask_dic_parse_words`) pour ne pas créer de conflit :
`ask_conn.c` et `ask_sysdic.c` sont revenus à l'état de la branche. Les formes sont gardées hors dépôt
(`forms/ask_conn_54.c`, `forms/ask_sysdic_parse_words_25.c`) et décrites ci-dessous (P9.1480, P9.1481).
`caseD_14` est identique à `_api_movekh` (module `api68k` d'`ASK.LIB`, 0 octet faux) : le lot 5 le prouvera.

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **0** |
| Gains de forme (hors dépôt, adresses prouvées par NETSDK104) | 2 : `ask_can_connect` 64 → **54**, `ask_dic_parse_words` 32 → **25** (forme saine, sans `&n`, `&maxp` ni copie `k`) |
| Fichiers de `tests/mwshc/shc/` modifiés | **aucun** (les deux modifications ont été retirées, voir le point d'étape) |
| Preuves perdues | 0 |
| Patterns versés | P9.1480 (observé), P9.1481 (observé), P9.1482 (lecture) |
| `permute.py` | 9 recherches depuis des formes **différentes** de celle du fichier (P8.2801), voir le tableau |
| Balayages par script | ~620 variantes au total, au plus 192 par fonction |

## Tableau

« Var. » : variantes écrites ou générées par petit script (balayages compris). « perm. » : `permute.py`.

| Adresse | Fonction | Avant | Après | Var. | perm. | Cause lue |
|---|---|---:|---:|---:|---|---|
| 8C1F560C | `ask_can_connect` | 64 | 54 (hors dépôt) | 90 | 25 min depuis la forme à 54 : 54 | `v` : octet en r12, `exts.w` dans r3 pour le seul test (P9.1480) ; restent `pos` brut en r14 (ici r5, pas vivant à travers l'appel) et `p` qui reprend r13 de `cls` |
| 8C1F7ECC | `ask_dic_parse_words` | 32 | 25 (hors dépôt, forme saine) | 130 | 5 min depuis la forme à 25 : 25 (arrêtée, adresse prouvée) | `b[1] * 256 + b[0]` (P9.1481) ; restent liste/l/fin en rotation (image r9/r13/r8, ici r8/r9/r13) et 11/32 échangés ; 48 ordres de déclarations : sans effet |
| 8C1F79E4 | `ask_codes_to_sjis` | 6 | 6 | 24 | 2 recherches (3,5 + 20 min) depuis la forme sans `s` (20) : 12 | `mov r4,r12` après les rangements des paramètres ; 12 ordres K&R × ordres des `&` : 6 ; la bibliothèque a une autre version (P9.1482) |
| 8C1FA75C | `dhc_udp_callback` | 5 | 5 | 6 | 25 min : 5 | cas 4 : adresse de `dhc_reply_pending` en r1 (image r0) ; bloc imbriqué, `!= 0`, `== 1`, suffixes `L` : 5 ou 6 |
| 8C1FB948 | `dhc_parse_ack` | 21 | 21 | 132 | 25 min : 21 | temporaires des masques (r2/r3 contre r3/r2, r1) et 0 tiré de r14 ; 128 jeux de suffixes `L` : 21 ; ternaire imbriqué : 21 ; if/else : 367 ; copie `k` : 58 ; `(long)m >= 0` : 114 |
| 8C1FF362 | `ppp_is_abort` | 8 | 8 | 11 | 14 s depuis la forme `&&` (15) : mutations épuisées | r1/r3 échangés après l'appel ; `1000L`, `1000U`, `1000UL`, `1000 *` : 8 ; NETSDK104 `_ppp_is_abort` : 2 octets faux contre l'image (pool), à voir par le lot 5 |
| 8C1FE684 | `pp_hdlc_encode` | 30 | 30 | 14 | 0 | `len` constant propagé (`mov #4,r2`, image `mov r8,r2`) ; `long len`, `4L`, deux calculs séparés : 30 ; prouvée par NETSDK104 |
| 8C2056D4 | `mdm_scif_get_comm_state2` | 9 | 9 | 18 | 0 | temporaires r2/r3, r14/r3, r0/r1 ; suffixes `L` sur les quatre masques, `smr` long/short : 9 ; `_mdmGetCommState2` de NETSDK104 est une autre fonction (176 octets, autre code) |
| 8C205774 | `mdm_scif_get_comm_state` | 9 | 9 | (même macro) | 0 | idem |
| 8C1F9674 | `ask_analyze` | 7 | 7 | 5 | (form `blk` préparée, non lancée) | `e = end` dans le bloc de `sg->words == 0` : `bf` juste mais `sg->words` en r2 (9) ; `j` du second bloc en r12 (image r11, même registre que `j` de la boucle) ; prouvée par NETSDK104 |
| 8C1F9DD4 | `ask_seg_find_phrases` | 6 | 6 | 1 | 6 min depuis la forme sans `else` (9) : 9 | prologue (`mov #0,r11` et `mov r5,r10`) ; prouvée par NETSDK104 |
| 8C201A6E | `pp_ipcp_check` | 2 | 2 | 1 | 5 min depuis la forme au second `pullchar` dans le test (25) : 10 | adresse de l'octet de `pullchar` en r3 (image r2) ; prouvée par NETSDK104 |
| 8C1F80A2 | `ask_sysdic_lookup_exact` | 5 | 5 | 14 | 0 | `q[0] * 256 + p[0]` (7 places) : 5 ; sans `hi` : 17 ; prouvée par NETSDK104 |
| 8C1F7D88 | `ask_sysdic_lookup` | 33 | 33 | 3 | 0 | `* 256` : 33 ; prouvée par NETSDK104 |
| 8C1F8D4C | `ask_number_format` | 60 | 60 | 6 | 0 | formes saines (sans `um`, sans `k`, sans `r`) : 166 à 334 ; prouvée par NETSDK104 |
| 8C1F3CF8 | `ask_phrase_candidates` | 2 | 2 | 0 | 0 | relu : `first` relu dans r2 (image r3) ; prouvée par NETSDK104 |
| 8C1F9034 | `comkan_kouho_kind` | 8 | 8 | 1 | 0 | relu : adresse en r0, `add #6,r7` avant le test ; forme `if/else` simple : 58 (taille 70) ; prouvée par NETSDK104 |
| 8C1F5E2C | `caseD_14` | 7 | 7 | 1 | 0 | relu (r1 au lieu de r2) ; identique à `_api_movekh` d'`ASK.LIB` |
| 8C1FF410 | `ppp_open_sub` | 622 | 622 | 0 | 0 | non repris : `_ppp_open_sub` de NETSDK104 fait 1 016 octets (image 1 012), autre version |
| 8C12FF50 | `_xtostr` | 347 | 347 | 0 | 0 | non repris : déjà prouvée par le membre `_xtostr.obj` du kit (en-tête) |
| autres | `ask_connection_score`, `ask_reading_to_form`, `comkan_henkan`, `ask_extend_phrases`, `ask_romaji_parse` | — | — | 0 | 0 | lues seulement ; prouvées par NETSDK104 |


## Formes trouvées et leur sens

### `ask_can_connect` (64 → 54, P9.1480)

- Lecture : l'image lit `ask_conn_pos_base[pos]` dans r12 (`extu.b`), fait `exts.w r12,r3` et compare r3 à 0xFF ;
  r12 sert ensuite tel quel (`add r12,r4`). Avec `register short v`, le registre de `v` reçoit l'`exts.w`.
- Forme : `int v;` et `if ((short)v == 0xFF)`. Sens : `v` vaut 0 à 255, le cast ne change rien. Le bloc de `v`
  devient juste. 32 combinaisons type × forme du test : 54 au mieux (`int` ou `long`, sans `register`).
- Restent : `pos` brut. L'image garde `pos` (paramètre) dans r14 ; SHC le met en r5, car il n'est pas vivant à
  travers l'appel d'`ask_conj_index`. `p` de l'image reprend r13 de `cls`. Essais : `pos` sans copie, `register`,
  `int`, copie tardive, paramètre `int hin` (54 à 143) ; formes de `p` (if/else inversé 59, ternaire 138 à 143,
  `table + k` 54). La forme « juste » à 122 de la phase 127 n'a plus la taille (184) avec ces changements.

### `ask_dic_parse_words` (32 → 25, forme saine, P9.1481)

- Départ : la forme saine de P9.1360 (le paramètre `n` sert de compteur ; ni `&n`, ni `&maxp`, ni `k`) à 41.
- Lecture : l'image calcule la fin du bloc dans r8 à partir de `b[1] << 8`, puis ajoute `b[0]` ; SHC chargeait
  `b[0]` dans le registre du résultat.
- Forme : `end = b + (unsigned short)(b[1] * 256 + b[0]);` (même valeur), `register` sur `p`, `end` et `b`
  (`b` peut être le paramètre lui-même, `register unsigned char *b`), `l` sans `register`. 25 octets, ordre du
  prologue et cadre justes ; seule la rotation des registres sauvés reste. 96 jeux `register` × 6 écritures de
  la taille, puis 48 ordres de déclarations × 2 formes du test `<= 11` : 25 au mieux.

## Recherches `permute.py`

Toutes lancées depuis une forme différente de celle du fichier (méthode P8.2801), `--jobs 2`, machine chargée
(charge 35 à 45 sur 16 cœurs, autres lots).

| Fonction | Forme de départ | Durée | Essais | Meilleur |
|---|---|---:|---:|---:|
| `ask_codes_to_sjis` | sans copie `s` (20) | 3,5 min | 3 000 | 12 (copie de `dst` pour le retour) |
| `ask_codes_to_sjis` | idem, autre graine | 20 min | 10 037 | 12 |
| `ask_seg_find_phrases` | sans `else` après `goto fail` (9) | 6 min | 3 001 | 9 |
| `pp_ipcp_check` | second `pullchar` dans le test (25) | 5 min | 3 002 | 10 |
| `ask_can_connect` | forme à 54 | 25 min | ~3 000 | 54 |
| `ask_dic_parse_words` | forme saine à 25 | 5 min | ~900 | 25 (arrêtée : adresse prouvée par NETSDK104) |
| `ppp_is_abort` | `&&` en une condition (15) | 14 s | 23 | 15 (mutations épuisées) |
| `dhc_parse_ack` | masque dans une copie `k` (58) | 25 min | 11 919 | 21 (retour à la forme du fichier) |
| `dhc_udp_callback` | cas 4 en bloc imbriqué (5) | 25 min | 11 225 | 5 |

## Angles neufs essayés (consigne de la mission)

- **P9.1440 (suffixe `L`, type `long`)** : `dhc_parse_ack` (128 jeux sur les constantes du masque), `mdm_scif_*`
  (16 jeux), `ppp_is_abort` (`1000L`, `1000UL`), `pp_hdlc_encode` (`long len`, `4L`), `dhc_udp_callback`,
  `ask_analyze` (`0L`) : aucun effet, sauf `ask_analyze` qui empire (13). Sur SH, `long` et `int` ont la même
  taille : le suffixe n'agit que là où une lecture convertie se sépare d'une lecture du même élément (P9.1440) ;
  aucun de ces écarts n'est une lecture fusionnée.
- **P9.1441 (comparaison non signée)** : aucune des 26 `near` n'a d'écart `cmp/hs`/`cmp/hi` contre `cmp/ge`/`cmp/gt`
  (balayage des lignes fausses de tous les diffs).
- **P9.1442 (calcul dans la seule branche)** : `ask_analyze` (`e = end` dans le bloc du test : `bf` juste mais
  registre de `sg->words` faux, 9).
- **P8.2801** : voir le tableau des recherches : aucun gain ; chaque recherche revient à la forme du fichier ou
  reste au-dessus.
- **Bibliothèques NETSDK104** (lues par `tools/sysrof.py` du lot 5, en lecture seule) : comparaison des cibles
  restantes à tous les membres d'ASK, PPP, MODEM, MDMAPI, NT_UTL, DNS, SOCKET et TCP. `caseD_14` = `_api_movekh`
  (0 faux) ; `ppp_is_abort` ≈ `_ppp_is_abort` (2 octets faux, pool) ; `ask_codes_to_sjis` ≠ `_meantosjis` (182
  octets, autre version : P9.1482) ; `ppp_open_sub` ≠ `_ppp_open_sub` (1 016 octets) ;
  `mdm_scif_get_comm_state(2)` ≠ `_mdmGetCommState(2)` (autre code) ; aucun membre pour `dhc_*`.

## Impasses

- **`ask_codes_to_sjis`** : le jeu a une version de `_meantosjis` différente de NETSDK104 (P9.1482). Les deux
  paramètres en pile ne s'obtiennent que par `&n; &dst;` ; l'ordre de la copie `s = src` reste après les
  rangements, quel que soit l'ordre des paramètres K&R ou des `&`.
- **`dhc_udp_callback`**, **`dhc_parse_ack`**, **`mdm_scif_get_comm_state(2)`**, **`ppp_is_abort`** : temporaires
  seulement (r0/r1, r1/r3, r2/r3). Aucun angle neuf n'agit ; aucune version de bibliothèque utilisable.
- **`ask_can_connect`** (si l'on veut une source C hors bibliothèque) : `pos` en registre sauvé non obtenu.

## Dépassements

- Variantes : au plus 132 par fonction (`dhc_parse_ack`, dont 128 par balayage de suffixes) et 130 pour
  `ask_dic_parse_words` (balayages), sous le plafond de 300 pour les balayages ; variantes écrites à la main : au
  plus ~15 par fonction.
- `permute.py` : au plus 25 min par fonction. Aucun dépassement.

## Points à trancher

1. Les deux formes hors dépôt (`ask_can_connect` 54, `ask_dic_parse_words` 25) : sans objet si les `near` passent
   en `doublon` ; la forme saine d'`ask_dic_parse_words` retire `&n; &maxp;` et la copie `k` (meilleure source C).
   À reporter si l'on garde le code C de ces adresses comme contexte.
2. `ppp_is_abort` : le membre `_ppp_is_abort` de NETSDK104 ne diffère que de 2 octets (pool) ; à voir avec le lot 5.
3. `caseD_14` = `_api_movekh` : à prouver par le lot 5.

## Auto-contrôle

- `tools/run_proofs.sh` sur les 16 fichiers du lot : 16/16, 214 fonctions identiques, 0 échec (aucun fichier de
  `tests/` modifié à la fin du lot).
- Tirage de 20 cibles au hasard (graine 2026) parmi les 25 mesurables, remesurées sur la branche : **20/20** égales
  à la colonne « Avant » et à l'en-tête.
- Les deux formes gardées hors dépôt remesurées : 54 (`ask_can_connect`) et 25 (`ask_dic_parse_words`), autres
  `@addr` de leurs fichiers intactes.
- Sens relu : `(short)v` sur `int v` entre 0 et 255 ; `b[1] * 256 + b[0]` égal à `(b[1] << 8) + b[0]` pour des
  octets ; compteur `n` rendu comme la copie `k` qu'il remplace.
