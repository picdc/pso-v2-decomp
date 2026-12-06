# 227 — `near` SHC, lot 3 (phase 123) : SSL, UA, miniwave, modem, PPP, DHCP

_Chantier de `specs/122-near-4/`, US1, lot 3. Sous-agent SHC ; l'agent principal intègre. 2026-12-06._

Fichiers du lot : 16 fichiers de `tests/mwshc/shc/` (liste `lot3.txt`). 29 lignes `near` au départ.
Deux sont déjà prouvées par la bibliothèque (`katana_libppp.c`, `katana_libwave.c`, phase 122) :
8C1FEA7C `ppp_recv` et 8C239576 `waveMail_guess_kanji_code`. Elles ne sont pas des cibles. Restent
27 lignes, 25 adresses (`wave_strstr_nocase_substring` figure dans deux fichiers ; les deux
`mdm_scif_get_comm_state*` partagent une macro).

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **1** (8C2387E4 `waveMail_strlen`) |
| `near` en baisse | 2 : `ssl_send_client_hello` 239 → 103 (taille juste), `ssl_client_handshake` 7 → 1 |
| Preuves perdues | 0 (`run_proofs.sh` sur les 16 fichiers : voir l'auto-contrôle) |
| Recherches `permute.py` (10 min, `--jobs 4`, `--seed 123`, deux à la fois) | 13 |
| Patterns versés | P9.1260 (prouvé), P9.1261 (observé) (docs/45, avec lignes d'index) |
| Début de fonction nouveau | aucun (8C2387E4 est dans `functions.csv`) |

**Gain** : 8C2387E4 `waveMail_strlen` (5 octets → MATCH, 45/45 dans `dricas_miniwave.c`). La boucle de
mots s'écrit `for (;;) { x = *w++; if (((x + 0xFEFEFEFF) & 0x80808080) != 0) { p = (char *)(w - 1);
quatre tests } }`. Avant : `do { x = *w++; } while (... == 0);` puis les quatre tests dans un `for (;;)`.
Même sens. SHC donne alors r5 à la constante et r6 au mot lu, comme l'image (P9.1260). Trouvé à la
4e forme d'un balayage de la forme des boucles, après la comparaison avec le membre du kit (même
code que l'image : l'écart venait donc de la source).

## Membres du kit (piste nouvelle)

Comparaison de l'image et du membre ELF de même nom (`tools/external/katana-sdk-r10.1/Gnu/`, extrait
dans le brouillon par `ar x`, désassemblé par `sh-elf-objdump`). Rien du membre n'est copié dans le
dépôt.

| Fonction | Membre | Différence membre / image | Conséquence |
|---|---|---|---|
| 8C2048D4 `mdmOpen` | `libmdmapi.a mdmAPI_.obj.elf` (+0xD8, même place dans l'objet) | un `bsr` vers `mdmSetCommState` (objet de l'image plus court : `mdmRead` et `mdmWrite` sans la boucle d'arrêt) ; pool identique hors relocations | le membre a exactement le code de l'image, `mov #1` rechargé trois fois ; l'écart de SHC (1 gardé en registre sauvé) ne vient pas d'une autre version du source |
| 8C2387E4 `waveMail_strlen` | `libwave.a miniwave.obj.elf` (+0) | deux `mov.l` vers le pool : le pool commun tombe après `waveMail_tolower` dans le membre, après `waveMail_memcpy` dans l'image (ordre des fonctions différent) | code identique ; l'écart venait de la forme de la boucle (gagné) |
| 8C1FF362 `ppp_is_abort` | `libppp.a pppapi.obj.elf` (+0x15E) | déplacements des `mov.l` (pool commun de l'objet, une entrée de plus dans le membre) | code identique ; reste r1/r3 échangés après l'appel |
| 8C1FF410 `ppp_open_sub` | idem (+0x210) | r10 et r11 échangés (format et `PP_OS_CriticalLock`), une écriture de globale en plus vers la fin, ~44 octets de fin en plus dans le membre ; pools aux mêmes places | le membre est presque l'image ; notre compilation diffère surtout par les registres sauvés (voir le tableau) |

Lecture : pour ces quatre fonctions, la version du membre n'explique pas l'écart. Le membre sert de
contrôle : s'il a le code de l'image, l'écart est dans la source ou dans l'allocation de SHC.

## Autres versions de SHC

`tools/shc.sh` connaît 5.0r10 à 5.1r13. Balayage de l'objet entier (toutes les `near` passées en
`@addr` dans une copie) :

- `mdm_api.c`, `dricas_miniwave.c`, `ppp_pppapi.c`, `dricas_ssl3_client.c` : 5.1r13, 5.1r11, 5.1r08,
  5.1r04, 5.1r03 donnent les mêmes écarts ; 5.1r01 et 5.0r3x autant ou pire ; 5.0r28 et 5.0r26 cassent
  l'objet ; 5.0r10 refuse la source.
- Les 11 autres fichiers, à 5.1r08 et 5.0r32 : mêmes écarts ou pires.
- `mdmOpen` avec la forme saine `ret = 1` : 215 octets à toutes les versions. Options (`-speed`,
  `-macsave=0`, `-noinline`, `-loop`, `-rtnext`, sans `-size`) : 215 ou pire.

Aucune raison de changer de compilateur : `@compiler` et `@flags` inchangés.

## Tableau par `near`

Écart en octets (`mw_compare.py`, `near` passée en `@addr` dans une copie). « Var. » : variantes écrites
à la main ; « Bal. » : variantes de balayage par script (versions, options) ; « Perm. » : minutes de
`permute.py` ; « Saine » : la recherche est partie de la forme saine (oui), de la forme gardée parce
qu'elle est déjà saine (=), ou non. Cause : registres, délai, ordre, constante partagée, version du
membre, autre.

| Adresse | Nom | Avant → après | Var. | Bal. | Perm. | Saine | Forme qui a marché ou cause de l'impasse |
|---|---|---|---:|---:|---:|---|---|
| 8C2387E4 | `waveMail_strlen` | 5 → **MATCH** | 4 | 7 | 0 | = | ordre (forme de la boucle) : une boucle `for (;;)` avec `if` au lieu de `do/while` puis tests (P9.1260) |
| 8C236EFA | `ssl3_mac_md5` | 1 → 1 | 0 | 2 | 10 | = | registres : `&seq.lo` tiré de r12 (image : de la copie r6) |
| 8C237098 | `ssl3_mac_sha` | 1 → 1 | 0 | 0 | 10 | = | registres : même octet que md5 |
| 8C2048D4 | `mdmOpen` | 2 → 2 | 3 | 25 | 0 | non (215) | constante partagée ; membre identique à l'image hors `bsr` (pas de version en cause) ; versions et options sans effet |
| 8C201A6E | `pp_ipcp_check` | 2 → 2 | 0 | 2 | 10 | = | registres |
| 8C238FEA | `waveMail_convert_to_internal` | 2 → 2 | 3 | 7 | 10 | = | constante partagée : 0x80 en r2 (image r3) |
| 8C1FA75C | `dhc_udp_callback` | 5 → 5 | 0 | 2 | 10 | = | registres |
| 8C239A76 | `wave_strstr_nocase_substring` (deux fichiers) | 7 → 7 | 5 | 7 | 0 | = | registres : n et end échangés (r9/r10) |
| 8C237968 | `ssl_read_data` | 7 → 7 | 3 | 2 | 10 | = | ordre : `permute.py` retrouve la forme à deux temporaires (5), non versée |
| 8C234A34 | `ssl_client_handshake` | 7 → **1** | 0 | 0 | 0 | — | ordre (tailles des voisines) : `ssl_send_client_hello` à la bonne taille ; reste le `bsr` vers `ssl3_get_server_certificate` (`ssl3_get_server_hello` fait 230 contre 234) |
| 8C1FF362 | `ppp_is_abort` | 8 → 8 | 11 | 9 | 0 | = | registres : r1/r3 après l'appel ; membre identique à l'image |
| 8C2056D4 | `mdm_scif_get_comm_state2` | 9 → 9 | 0 | 2 | 0 | — | registres (macro, non reprise) |
| 8C205774 | `mdm_scif_get_comm_state` | 9 → 9 | 0 | (idem) | 0 | — | idem |
| 8C236882 | `ssl3_send_change_cipher_spec` | 11 → 11 | 16 | 0 | 20 | oui (20) et = | ordre ; forme saine améliorée 23 → 20 ; `permute.py` : 8 par `p[0]` écrit avant `p = buf + 3` (rejet) ; depuis la forme saine (19 927 essais) : 15 par `p[0]` écrit avant `p += 3` (rejet) |
| 8C1FB948 | `dhc_parse_ack` | 21 → 21 | 7 | 2 | 10 | = | registres (r2/r3 des masques, 0 pris dans r14 par l'image) |
| 8C237B76 | `ssl2_write_record` | 30 → 30 | 0 | 2 | 10 | = | ordre des créneaux de pile |
| 8C1FE684 | `pp_hdlc_encode` | 30 → 30 | 0 | 2 | 0 | — | non repris (permute trois fois aux phases 119 à 122) |
| 8C236114 | `ssl3_generate_key_block` | 36 → 36 | 0 | 2 | 10 | = | ordre des adresses de `cr` et `sr` |
| 8C2356B8 | `ssl2_get_server_hello` | 41 → 41 | 0 | 2 | 10 | = | registres ; `permute.py` : 4 par `short idlen` (rejet : l'image fait `extu.w`) |
| 8C234D9C | `ssl3_get_server_hello` | 95 → 95 | 5 | 0 | 0 | = | ordre : SHC réduit `conn_random[i]` en pointeur, pas l'image ; copie `t = i` : 236 octets contre 234 |
| 8C23859C | `UA_Query` | 137 → 137 | 0 | 2 | 0 | — | non repris (fins d'erreur non fusionnées) |
| 8C234BAC | `ssl_send_client_hello` | 239 → **103** | 22 | 4 | 10 | = | copie de l'indice `t = i; s->challenge[t] = rb;` et `len` en `unsigned int` (P9.1261, versé) : taille juste ; reste s et p échangés (r13/r14) |
| 8C234E86 | `ssl3_get_server_certificate` | 256 → 256 | 0 | 2 | 0 | — | place du pool (suit `ssl3_get_server_hello`) |
| 8C235944 | `ssl2_send_client_master_key` | 325 → 325 | 0 | 2 | 0 | — | non repris |
| 8C1FF410 | `ppp_open_sub` | 622 → 622 | 3 | 9 | 0 | = | registres sauvés pris dans un autre ordre ; membre presque identique à l'image (piste ouverte) |

## `ssl_client_handshake` et ses voisines

- Les 7 octets de 8C234A34 `ssl_client_handshake` sont sept `bsr`, tous décalés de 4 : seule la taille
  de `ssl_send_client_hello` (500 contre 496) les fausse ; `ssl3_get_server_hello` (-4) et
  `ssl3_get_server_certificate` (+4) se compensent avant les appelées suivantes.
- Les 4 octets venaient de `i` gardé en pile : SHC réduit `s->challenge[i]` en pointeur (r10) ; l'image
  garde `i` en r9 et recalcule `s + 36 + i` à chaque tour. 18 formes à la main (ordre des écritures,
  `i++` dans l'indice, `while`, deux compteurs, `unsigned`, `register`, `msg + 2` en variable, boucle
  d'aléa en `for (;;)`) : 500 octets ou plus.
- `permute.py` (12 520 essais) : 28 octets et 496 avec un indice `unsigned short` et une écriture
  déplacée. Réduction à la main : la copie `int t = i` seule donne 496 octets et 120 faux ; avec `len` en
  `unsigned int`, 103. Forme versée (P9.1261). `ssl_client_handshake` tombe à 1 octet.
- Reste le `bsr` vers `ssl3_get_server_certificate` : `ssl3_get_server_hello` fait 230 octets contre 234.
  Sa boucle `conn_random[i]` est réduite en pointeur par SHC, pas par l'image ; la même copie de l'indice
  y donne 236. Non résolu dans le temps du lot.

## `ssl3_send_change_cipher_spec` : forme saine meilleure

La forme saine notée en phase 122 (`buf[5] = 1;` sans la copie `q`) donne 23 octets. Avec `p = buf;`
avant les trois premières écritures et `p += 3;` après, elle donne **20** : `add #3` et `mov #0` sont
alors dans l'ordre de l'image ; il reste `p` en r4 au lieu de r5. La forme gardée (copie `q = buf;
q[5] = 1;`, 11 octets) reste meilleure. `permute.py` est reparti de la forme à 20 (voir le tableau).

## Points à trancher

1. Gain : la forme de `waveMail_strlen` est ordinaire (une boucle et un `if`), sans copie ni lecture
   morte. Baisse versée : `ssl_send_client_hello` avec la copie `t = i` et `len` en `unsigned int`
   (formes ordinaires, même sens) ; à garder ou retirer selon la règle sur les copies de `permute.py`.
2. `ppp_open_sub` : le membre R10.1 est presque l'image. Une reprise par blocs, en lisant le membre
   comme guide de structure (comme pour `miniwave`), pourrait réduire les 622 octets. Hors du temps du
   lot.
3. Les `near` de 1 à 9 octets restantes (`ssl3_mac_md5`, `ssl3_mac_sha`, `mdmOpen`, `pp_ipcp_check`,
   `waveMail_convert_to_internal`, `dhc_udp_callback`, `wave_strstr_nocase_substring`, `ssl_read_data`,
   `ppp_is_abort`, `mdm_scif_get_comm_state*`) sont des impasses confirmées trois à cinq fois (phases 109
   à 123). Le membre du kit, quand il existe, a le code de l'image.

## Écarts aux consignes

- Aucun pragma `opt_*`, aucun `volatile`, aucun `@flags` ni `@compiler` changé, aucune structure, aucune
  écriture ni lecture morte ajoutée, aucun `-lang=cpp`.
- Plafonds : au plus 22 variantes écrites par `near` ; 10 minutes de `permute.py` par recherche. Balayages
  comptés à part (versions et options) : 25 au plus par fonction.
- Deux recherches `permute.py` au plus en même temps. Fichier de départ temporaire
  `tests/mwshc/shc/_p123_ccs.c` (forme saine de `ssl3_send_change_cipher_spec`) retiré à la fin.
  Aucun processus laissé en arrière-plan.

## Auto-contrôle

Tirage de 20 lignes `@addr`/`near` des 16 fichiers (graine 2026, `random.sample`), chaque fichier compilé
avec toutes ses `near` passées en `@addr` : 19 `@addr` (8C238F8E, 8C235426, 8C2047FC, 8C204854, 8C205948,
8C238F60, 8C202228, 8C237CD2, 8C2022BC, 8C2050E8, 8C20561E, 8C204E7E, 8C2380E0, 8C1FE980, 8C205030,
8C204D84, 8C1FF9DC, 8C1FAD4C, 8C1FE61C) : toutes `MATCH` ; 1 `near` (8C201A6E : 2 octets, comme noté).
20/20 conformes. `run_proofs.sh` sur les 16 fichiers : 16/16, 214 fonctions identiques (213 avant), 0
échec.
