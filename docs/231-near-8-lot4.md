# 231 — `near` SHC à grand écart, lot 4 : lecture de structure (phase 127)

_Chantier de `specs/126-near-8/`, US2, lot 4. Sous-agent SHC ; l'agent principal intègre. 2026-12-07._

Cibles : quinze `near` SHC de 22 à 1 790 octets (`t4.txt`), dans douze fichiers (`lot4.txt`). Méthode : carte de
l'image contre celle de la compilation (`tools/mw_compare.py --diff`, aligné par adresse), différence de structure
nommée, puis réécriture. Mesure : copie du fichier où la `near` devient `@addr`, `mw_compare.py` (pool compris).

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **0** |
| `near` en baisse | 5 : `ssl2_get_server_hello` 8 → **4**, `mp_add_word` 22 → **20**, `ask_connection_score` 271 → **234**, `ask_can_connect` 68 → **64**, `_xtostr` 353 → **347** ; en-tête de `ssl_send_client_hello` remis à 22 (lisait 103) |
| Écarts de `t4.txt` faux | 3 : `ssl2_get_server_hello` (654 : c'est la taille ; écart 8 au départ), `_xtostr` (1 790 : taille ; écart 353), `ssl_send_client_hello` (103 : écart 22 depuis la phase 124) |
| Preuves perdues | 0 (`run_proofs.sh` : 12/12 fichiers, 61 fonctions identiques) |
| Recherches `permute.py` (`--jobs 2`, `--no-scope`, deux au plus) | 4 (43 min) : `ssl2_get_server_hello` 12 min (graine 12701), `ask_connection_score` 15 min (12702), `ask_can_connect` 6 min (12703, arrêtée par PID), `mp_add_word` 10 min (12704) |
| Variantes écrites à la main | ~185 (détail par fonction) ; balayages de script : 640 (au plus 128 par fonction : `ssl_dw_div_word`) |
| Patterns versés | P9.1400 à P9.1405 (observés ; aucun prouvé par un MATCH) |
| Début de fonction nouveau | aucun |

## Gains partiels

### 8C2356B8 `ssl2_get_server_hello` (8 → 4)

- Structure lue : tout est juste sauf l'ordre de trois instructions avant l'appel final `waveMail_memcpy`. L'image
  met `add #72,r4` (adresse de `s->conn_id`) dans le créneau du `jsr` ; la forme gardée y met `mov r14,r5`.
- Hypothèse : l'ordre des copies avant l'appel. Balayage des ordres de `e = idlen`, `cid = s->conn_id`,
  `s->conn_id_len = e` et d'une copie de `cur` (11 ordres valides) : 4 octets avec `e` copiée avant `cid`.
  `e` était déclarée sans usage. Même sens (`idlen` ≤ 32, `conn_id_len` est un `int`). P9.1403.
- Essais sans gain : appel sans `cid` ou par `&s->conn_id[0]` (480 et plus : toute l'allocation change),
  `cid` de type `void *` ou `char *` (4), longueur relue dans le champ (506), affectation dans l'argument (47),
  prototypes de `waveMail_memcpy` (`const`, `unsigned`, sans prototype : 8 ou pire). `permute.py` 12 min depuis la
  forme à 4 : 4.

### 8C1F332C `ask_connection_score` (271 → 234)

- Structure lue : l'image appelle `ask_score_rule_affix` deux fois (deux `bsr`, chacun suivi de sa sortie) ; la
  forme gardée posait les arguments dans chaque branche puis sautait vers un seul `bsr` (appels fusionnés). L'image
  garde aussi `nx->word` dans r6 pour les trois tests (relu ici), `c` dans r9 (registre sauvé) et sept registres
  sauvés contre six.
- Forme versée : `c = w ? w->conj : 0;` puis `return ask_score_rule_affix(c, cls, conj, s, 2);`. Même sens : la
  valeur tient dans un octet. Les deux appels restent séparés (P9.1404). Taille 344 contre 348.
- Essais (24 écrits) : `s = f(...); return s;` sur l'un ou l'autre appel (245 à 261), sur les deux (refusionnés),
  `switch` sur `c` (245), `w = nx->word` partagé (323 à 372 : `w` passe en pile), `c` sans `register`, `unsigned`,
  `short`, `unsigned char` (235 à 311). `permute.py` 15 min : 199, mais par `signed char s` et une copie
  `signed char` de `w->cls` (types artificiels) ; sans eux 243 à 249 : rejeté.

### 8C1F560C `ask_can_connect` (68 → 64)

- Structure lue : l'image garde `pos` **brut** dans un registre sauvé (r14) à travers l'appel de
  `ask_conj_index`, l'étend à chaque usage et le passe brut (`mov r14,r4` dans le créneau du `bsr`) ; le pointeur
  de table reprend le registre de `cls` ; trois registres sauvés. La forme gardée met `pos` dans r5.
- Forme versée (64) : affectation dans le test, `if (0 == (pos = ask_conj_index(pos)))`, même sens.
- Forme de structure juste (P9.1400), non versée : paramètre K&R `int hin` (la copie `unsigned char pos = hin`
  reste brute), prototype ANSI de bloc `unsigned char ask_conj_index(unsigned char);` (passage brut, `pos` en
  registre sauvé), pointeur en ternaire (il partage alors le registre de `cls`). 122 octets, taille 184 : restent
  `pos` et `cls` échangés (r13/r14) et le ternaire qui passe par r2 dans une branche. En `if/else` : quatre
  registres sauvés (170). 96 jeux de `register` et d'ordres de déclarations, 6 ordres des paramètres K&R, place de
  `pos = hin`, `int cls`, `int conj` : sans effet. `permute.py` 6 min depuis 122 : 95 par des copies sans sens
  (arrêté par PID). Environ 30 variantes écrites.

### 8C12FF50 `_xtostr` (353 → 347 ; lecture et plan)

- Déjà prouvée par le membre `_xtostr.obj` du kit (docs/226) ; la source C reste `near`.
- Structure lue : (1) partie `f`, branche `d[0] == '0'` : l'image saute vers le `bra` de la branche `else`
  (créneau `nop`) au lieu d'aller au test de la boucle `while (e > 0)` ; ici le créneau de la branche `else` prend
  `n++`. Ce décalage de 2 octets court jusqu'au pool de 8C130336 (125 demi-mots). (2) `va_arg` du début : la
  constante 3 gardée en r6 et `ap + 4` rangé en `@(12,r15)`. (3) 8C1304D4 : ordre des incréments de `i` et `cnt`.
- Gain : `n++` avant `e++` dans la branche `else` (24 ordres balayés). Essais : `for` et `while` sur la boucle
  (sans effet), `do-while` sous `if` (1 062), `-size` (1 215), `-speed` (1 766).
- Plan : (1) est la fusion des fins de P9.1401 ; chercher une forme qui garde un bloc de jonction devant la boucle.
  (2) demande la forme exacte de la macro `va_arg` de Hitachi.

## Impasses et lectures

Écart mesuré au début de la phase. « Var. » : variantes écrites à la main ; « Script » : balayages ; « Perm. » :
minutes de `permute.py`.

| Adresse | Nom | Avant → après | Var. | Script | Perm. | Différence de structure lue, cause de l'impasse |
|---|---|---|---:|---:|---|---|
| 8C2356B8 | `ssl2_get_server_hello` | 8 → **4** | 35 | 11 | 12 | ordre avant l'appel (P9.1403) |
| 8C1F332C | `ask_connection_score` | 271 → **234** | 24 | 0 | 15 | appels fusionnés (P9.1404) ; reste allocation (7 contre 6 registres sauvés) |
| 8C1F560C | `ask_can_connect` | 68 → **64** | 30 | 102 | 6 | `pos` brut en registre sauvé (P9.1400) : forme juste à 122, non versée |
| 8C12FF50 | `_xtostr` | 353 → **347** | 5 | 24 | 0 | saut vers un `bra` non raccourci (P9.1401) |
| 8C23859C | `UA_Query` | 137 → 137 | 2 | 0 | 0 | fins d'erreur fusionnées après allocation dans l'image ; SHC ne le fait qu'avec `-size` (P9.1401) ; 4 octets patchés |
| 8C230052 | `ssl_bn_rshift` | 97 → 97 | 16 | 0 | 0 | `a->d` et `r->d` relus à chaque tour dans l'image (P9.1402) |
| 8C22FF40 | `ssl_bn_lshift` | 24 → 24 | 0 | 20 | 0 | non reprise ; même cause probable (constante 0 non hissée dans l'image) |
| 8C22F530 | `mp_add_word` | 22 → **20** | 6 | 96 | 10 | `rp` en `register` déclaré en dernier ; restent `w` et `carry` échangés (r14/r4) |
| 8C22F498 | `mp_add` | 26 → 26 | 0 | 55 | 0 | registre fantôme r10, seconde boucle ; `register` sur une ou deux locales : 33 au mieux |
| 8C22F966 | `ssl_word_mul` | 37 → 37 | 0 | 0 | 0 | lecture : l'image range `v` en pile, ici `h` |
| 8C22F9BC | `ssl_dw_div_word` | 40 → 40 | 2 | 66 | 0 | `ch`/`cl` échangés et cases de `mh`/`ml` ; ordres sans effet |
| 8C22F7D8 | `ssl_bn_div_word` | 50 → 50 | 5 | 16 | 0 | `p` en pile et `qp` dans r8 dans l'image ; ordres sans effet |
| 8C234BAC | `ssl_send_client_hello` | 22 → 22 | 15 | 0 | 0 | adresse du défi (`s + 36` dans r0) et deux cases de pile |
| 8C1F46FC | `ask_reading_to_form` | 92 → 92 | 0 | 0 | 0 | lecture : registres seulement (même suite de blocs, même cadre) |
| 8C23356A | `ssl_md5_transform` | 93 → 93 | 0 | 0 | 0 | non reprise (consigne) |

### Détail des lectures

- **`UA_Query`** (137). L'image fusionne les fins d'erreur deux à deux : `mov #-7,r2 ; bra L ; nop` où `L` est la
  fin de la sortie `-2` (`bra fin ; mov.l r2,@(12,r14)`), `-4` vers `-3` de même. L'ordre source est donc
  `ua_abort(); q->reject_cause = -N;`. Avec cet ordre, SHC 5.1r13 laisse chaque fin en ligne (145) ; avec `-size`
  il fusionne comme l'image, mais l'objet casse ailleurs (`ua_tcp_connect` 2 octets, `ua_header_value` 4) et le
  pool de `UA_Query` se déplace (266). Les 4 premiers octets sont patchés (`rts ; mov #0,r0`) : jamais MATCH.
  Forme gardée.
- **`ssl_bn_rshift`** (97). L'image relit `a->d` et `r->d` à chaque tour mais réduit `4 * i` (r6) et hisse
  `4 * words` (r10). SHC les sort de la boucle. Diagnostic : une écriture dans la boucle ne les retient pas
  (`r->top = len` dans la boucle ; écriture par `int *`, `char **`, `unsigned long **`) ; l'aliasing n'explique
  pas l'image. Six formes de boucle (100 à 132), deux en `goto` (94, 103), six casts (100 à 138), quatre options.
- **`mp_add_word`** (22 → 20). L'image garde la somme dans le registre de `w` (r14) et le compteur dans r0. 32 jeux
  de `register` (dont `w` paramètre `register`) : 22 au mieux ; `w` et `x` en `register` donnent le compteur dans
  r0 mais `carry` dans r14 (32). `permute.py` 10 min depuis cette forme (graine 12704) : 20, réduit à un seul
  changement : `register unsigned long *rp = r;` déclaré en dernier (une locale par ligne, `carry`, `n`, `y` sans
  `register`). Forme versée (P9.1405). 64 jeux de `register` et 4 formes de la somme autour : 20 au mieux. Restent `w` et
  `carry` échangés dans la boucle et la lecture de `w` après `*ap`. Même idée essayée sur `ssl_bn_lshift`,
  `ssl_bn_div_word`, `ssl_dw_div_word` (chaque locale déclarée en dernier, avec ou sans `register`) : sans effet.
- **`ssl_dw_div_word`** (40). Deux écarts : `ch`/`cl` échangés (image r11/r10) et cases de `mh`/`ml` (image `mh`
  `@0`). 24 ordres de déclarations : 40 partout ; 16 ordres d'instructions : 40 au mieux ; `m[2]` et `tt[2]` :
  264 et 281.
- **`ssl_bn_div_word`** (50). `hi = rm` avant `*qp-- = qw`, `p--` ou `qp--` à part, `p` avant `qp` : 50 à 107.
- **`ssl_send_client_hello`** (22). Défi : `s->challenge[i]` sans `t` (211 : la boucle passe en pointeur),
  `*(s->challenge + t)`, `t + s->challenge`, `&s->challenge[0]`, copie dans une locale (120 et 122), `p[-1]`,
  écriture avant `*p++`, `p++` dans l'incrément, `while` : 22 ou pire. `t = (unsigned short)i` : 17, mais ajoute
  un `extu.w` absent de l'image : non retenu.

## Points à trancher

1. `ask_can_connect` : garder la forme à 64 (structure fausse) ou verser la forme juste à 122 (P9.1400), qui
   change le paramètre K&R `hin` en `int` et ajoute un prototype de bloc. Je garde 64 ; la forme à 122 est décrite
   dans le commentaire du fichier.
2. `mp_add_word` : `rp` en `register`, déclaré en dernier ; forme ordinaire. À accepter.
3. `ask_connection_score` : `c` sert au ternaire de l'argument ; même sens. À accepter.
4. `ssl2_get_server_hello` : `e` (déclarée sans usage avant) reçoit `idlen`. À accepter.
5. P9.1401 : l'image des îlots `dricas_ua` et `hitachi_libc` fusionne des fins que SHC 5.1r13 ne fusionne qu'avec
   `-size`. À relier aux réglages par objet (P9.540) : un objet d'une seule fonction ?

## Écarts aux consignes

- Aucun. Aucun pragma, aucun `volatile`, aucun `@flags` changé, aucune structure locale, aucune écriture morte.
- Les copies d'essai sont dans le brouillon (`scratch-4/`), jamais dans `tests/`.

## Auto-contrôle

- `tools/run_proofs.sh` sur les 12 fichiers du lot : 12/12 comme attendu, 61 fonctions identiques, 0 échec ; aucune
  `@addr` touchée.
- `python3 tools/check_proofs_symbols.py --check` : 0 contradiction.
- Tirage de 20 étiquettes `@addr` au hasard (graine 2026) parmi les 61 des 12 fichiers, chacune lue dans la sortie
  de `mw_compare.py` : **20/20 MATCH**.
- Relecture du sens des formes versées : `rp` reste la copie de `r` ; `e = idlen` puis `e` en longueur (valeur identique) ; `c` reçoit
  `w->conj` ou 0 avant l'appel, `c` n'est plus lu ensuite ; `pos` affecté dans le test, puis testé à 0.
