# 226 — `near` SHC, lot 2 (phase 122) : SSL, X.509, UA, miniwave, libc Hitachi, modem, PPP

_Chantier de `specs/121-near-3/`, lot 2. Sous-agent SHC ; l'agent principal intègre. 2026-12-06._

Fichiers du lot : 23 fichiers de `tests/mwshc/shc/` (liste `lot2.txt`). 37 lignes `near` au départ
(36 adresses : `wave_strstr_nocase_substring` figure dans deux fichiers ; les deux
`mdm_scif_get_comm_state*` partagent une macro).

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **0** |
| `near` en baisse | 7 (voir ci-dessous ; plus `_in_atans`, forme simplifiée au même écart) |
| Preuves perdues | 0 (`run_proofs.sh` sur les 23 fichiers : 23/23, 279 fonctions identiques) |
| Recherches `permute.py` (10 min, `--jobs 4`, deux à la fois) | 33 |
| Patterns versés | P9.1180, P9.1181 (docs/45, avec lignes d'index) |
| Début de fonction nouveau | aucun |

**Baisses versées** (formes valides, relues ; aucune ne passe) :

| Adresse | Fonction | Avant → après | Forme |
|---|---|---|---|
| 8C236114 | `ssl3_generate_key_block` | 167 → **36** | copie `ss = s` après `cr` et `sr`, pour tous les usages suivants de `s` (P9.1181) |
| 8C23859C | `UA_Query` | 172 → **137** | `q->reject_cause` posé avant `ua_abort()` dans les quatre sorties d'erreur (`ua_abort` ne touche que des globales), copies `qq = q` et `rr = r` |
| 8C1FEA7C | `ppp_recv` | 360 → **261** | copie `unsigned char cc = c` avant l'écriture dans la trame, `c` en `unsigned char`, deux écritures indépendantes réordonnées |
| 8C1FE684 | `pp_hdlc_encode` | 58 → **30** | cinq changements de `permute.py`, tous utiles : `fcs` déclaré avant `lcp`, `register` sur `lcp`, `len` et `hdr_len` affectés après les déclarations, `hdr_len = hdr_len - 2`, copie `fr` du tampon de trame |
| 8C231CA0 | `ssl_verify_cert_chain` | 14 → **13** | depuis la forme saine (sans la copie `e`) : `register int r` et copie `c = cert` avant le premier `waveMail_memcpy` |
| 8C237B76 | `ssl2_write_record` | 31 → **30** | depuis la forme saine (sans `q = buf`) : copie `int h = hdr; p = buf + h;` |
| 8C239576 | `waveMail_guess_kanji_code` | 33 → **32** | copie `t = p; last = t + len;` |
| 8C12E4A0 | `_in_atans` | 59 → 59 | forme plus simple au même écart : `register unsigned int k` remplace la copie `register int kr = k` |

## Méthode

- Outils de brouillon (`scratch-2/`, non versés) : `vt.py` (copie, `near` passée en `@addr`, `mw_compare.py`),
  `var.py` (remplacements dans la fonction), `body.py` (corps remplacé), `bd.py` (écart aligné par `difflib`),
  `note.py` (ligne « Phase 122 » dans le commentaire `near`), `reduce.py` (chaque changement de `permute.py`
  seul, puis tous moins un), `pm.sh` et `runq.sh` (files `permute.py`, `--jobs 4 --iters 1000000
  --max-minutes 10 --seed 122`).
- Forme saine d'abord (P8.2500) : copies et lectures mortes retirées quand le reste ne bouge pas (taille et
  cadre justes). Quand le retrait change la taille ou le cadre (`&n` de `x509_parse_attribute`, `&r` de
  `wave_strstr_nocase_substring`, `register` sur le paramètre `len` de `ssl_verify_cert_chain`, `k` et `last`
  de `waveMail_guess_kanji_code`), l'astuce est structurelle : gardée.
- Chaque meilleur résultat relu, puis réduit (`reduce.py` ou combinaisons écrites à la main).
- Ordre : plus petits écarts d'abord, puis les grosses fonctions jamais passées par `permute.py`
  (`ssl3_generate_key_block`, `ppp_recv`, `_xtostr`, `ppp_open_sub`…) : ce sont elles qui ont rendu.

## Tableau par `near`

Écart en octets (`mw_compare.py`, `near` passée en `@addr` dans une copie). « Var. » : variantes écrites à la
main ; « Bal. » : variantes de balayage par script ; « Perm. » : minutes de `permute.py` ; « Saine » : la
recherche est partie de la forme saine (oui), de la forme gardée parce qu'elle est déjà saine (=), ou non.
Cause : registres, délai, ordre, constante partagée, autre.

| Adresse | Nom | Avant → après | Var. | Bal. | Perm. | Saine | Forme qui a marché ou cause de l'impasse |
|---|---|---|---:|---:|---:|---|---|
| 8C236EFA | `ssl3_mac_md5` | 1 → 1 | 30 | 0 | 10 | oui (37) | registres : la forme saine `q[1]` donne la copie de `q` et `q + 4` tirée d'elle, comme l'image, mais r5/r6 échangés ; `permute.py` : 22 par une temporaire `unsigned char *` lue à la place de `*q` (rejet) |
| 8C237098 | `ssl3_mac_sha` | 1 → 1 | 2 | 0 | 10 | oui (37) | registres : même octet que md5 ; même temporaire fautive (rejet) |
| 8C2048D4 | `mdmOpen` | 2 → 2 | 24 | 0 | 10 | oui (215) | constante partagée : 1 dans r11 pour trois usages ; seul `unsigned char ret` coupe le partage (8), mais rend 255 au lieu de -1 (P9.1180, rejet) |
| 8C201A6E | `pp_ipcp_check` | 2 → 2 | 0 | 0 | 10 | = | registres : adresse de l'octet de `pullchar` en r3 (image r2) |
| 8C238FEA | `waveMail_convert_to_internal` | 2 → 2 | 7 | 0 | 10 | oui (7) | constante partagée : 0x80 en r2 (image r3) ; depuis la forme saine, une copie de `dst` rend aussi 2 (même reste) |
| 8C12F950 | `_setsbit` | 3 → 3 | 12 | 0 | 10 | oui (14) | registres : octet écrit en r3/r4 (image r1) ; `*s = *s \| mask` : 4 |
| 8C230E36 | `x509_parse_attribute` | 4 → 4 | 6 | 0 | 10 | non (`&n` structurel) | registres : t.len rechargé au lieu de `mov r2,r5` |
| 8C1FA75C | `dhc_udp_callback` | 5 → 5 | 5 | 0 | 10 | = | registres : r1/r0 du premier des cas 4 et 5 (corps identiques, ordre sans effet) |
| 8C2387E4 | `waveMail_strlen` | 5 → 5 | 0 | 0 | 10 | = | registres : constante et mot lu r5/r6 |
| 8C12F7C0 | `_rnd` | 6 → 6 | 0 | 0 | 10 | = | délai : l'image laisse vide le créneau du `bf` |
| 8C239A76 | `wave_strstr_nocase_substring` | 7 → 7 | 3 | 0 | 10 | oui (9) | registres : `permute.py` retrouve la copie `m = n` gardée |
| 8C237968 | `ssl_read_data` | 7 → 7 | 0 | 0 | 10 | = | ordre : la forme à deux temporaires (5) revient, non versée |
| 8C200CDC | `WaitStringConnect` | 7 → 7 | 4 | 0 | 10 | = | ordre : `mov #48` après l'addition de `p` |
| 8C234A34 | `ssl_client_handshake` | 7 → 7 | 0 | 0 | 0 | — | autre : seuls les `bsr` (tailles des voisines) |
| 8C1FF362 | `ppp_is_abort` | 8 → 8 | 2 | 0 | 10 | = | registres : r3 au lieu de r1 après l'appel |
| 8C2056D4 | `mdm_scif_get_comm_state2` | 9 → 9 | 10 | 0 | 0 | oui (62) | registres : SCSMR2 dans r14 avec `zero` (image r3) ; corps dans une macro, pas de `permute.py` |
| 8C205774 | `mdm_scif_get_comm_state` | 9 → 9 | (macro) | 0 | 0 | — | idem |
| 8C236882 | `ssl3_send_change_cipher_spec` | 11 → 11 | 2 | 0 | 10 | oui (23) | ordre ; `permute.py` : 8 avec `p[0]` écrit avant `p = buf + 3` (rejet) |
| 8C231CA0 | `ssl_verify_cert_chain` | 14 → **13** | 6 | 0 | 10 | oui (17) | `register int r` et copie `c = cert` (versé) ; reste r9/r12/r13 |
| 8C23024E | `asn1_time_to_seconds` | 14 → 14 | 0 | 0 | 10 | = | ordre (créneaux de pile, P9.1026) ; `permute.py` : 6 par deux temporaires lues avant d'être écrites (rejet) |
| 8C1FB948 | `dhc_parse_ack` | 21 → 21 | 0 | 0 | 10 | = | registres |
| 8C230D30 | `x509_parse_algorithm_id` | 24 → 24 | 2 | 0 | 10 | non (`&n` structurel) | ordre : cadre 48 contre 44 ; `permute.py` : 15 par un `if` sans accolades (rejet) |
| 8C237B76 | `ssl2_write_record` | 31 → **30** | 3 | 0 | 10 | oui (40) | copie `h = hdr` (versé) ; reste l'ordre des créneaux de pile |
| 8C239576 | `waveMail_guess_kanji_code` | 33 → **32** | 4 | 0 | 10 | non (`k`, `last` structurels) | copie `t = p` (versé) ; reste p/k r7/r14 |
| 8C2308E8 | `asn1_get_utctime` | 34 → 34 | 9 | 0 | 10 | = | registres : t.len rechargé ; la forme `== 0 return 0; return r;` donne l'ordre des blocs à 35 ; `permute.py` : 14 par une étiquette renommée (rejet) |
| 8C2356B8 | `ssl2_get_server_hello` | 41 → 41 | 14 | 0 | 10 | = | registres : `m` en r10 ; `permute.py` : 6 avec `short idlen` (rejet : l'image fait `extu.w`) |
| 8C1FE684 | `pp_hdlc_encode` | 58 → **30** | 1 | 64 | 10 | = | cinq changements de `permute.py` (versé) |
| 8C12E4A0 | `_in_atans` | 59 → 59 | 2 | 0 | 10 | oui (95) | constante partagée ; `register` sur `k` rend la forme à copie (versé, plus simple) |
| 8C234D9C | `ssl3_get_server_hello` | 95 → 95 | 0 | 0 | 0 | — | autre : place du pool de la voisine |
| 8C236114 | `ssl3_generate_key_block` | 167 → **36** | 5 | 28 | 10 | = | copie `ss = s` (versé, P9.1181) ; reste l'ordre des adresses de `cr` et `sr` |
| 8C23859C | `UA_Query` | 172 → **137** | 0 | 7 | 10 | = | trois changements valides de `permute.py` (versé) ; reste les fins d'erreur non fusionnées |
| 8C234BAC | `ssl_send_client_hello` | 239 → 239 | 0 | 16 | 10 | = | `permute.py` : 25 par `*t++` sur une copie de `p` (p n'avance plus) : rejet |
| 8C234E86 | `ssl3_get_server_certificate` | 256 → 256 | 2 | 5 | 10 | = | `permute.py` : 44 par un `if` sans accolades (rejet) |
| 8C1FEA7C | `ppp_recv` | 360 → **261** | 0 | 100 | 10 | = | copie `cc = c` et trois changements sûrs (versé) ; `permute.py` : 179 avec `*++ppp_recv_rp` (rejet) |
| 8C235944 | `ssl2_send_client_master_key` | 325 → 325 | 0 | 12 | 10 | = | `permute.py` : 253 avec `p` avancé avant la copie et des temporaires lues avant d'être écrites (rejet) |
| 8C12FF50 | `_xtostr` | 353 → 353 | 0 | 56 | 10 | = | `permute.py` : 86 par deux temporaires lues avant d'être écrites ; sans elles 298 avec des déplacements à relire : rejeté |
| 8C1FF410 | `ppp_open_sub` | 622 → 622 | 0 | 26 | 10 | = | `permute.py` : 440 avec `timeout` en `short` (produit tronqué) et des appels déplacés (rejet) |
| 8C239A76 | `wave_strstr_nocase_substring` (`dricas_wave_keyword.c`) | 17 | 0 | 0 | 0 | — | doublon : travail fait dans `dricas_miniwave.c` |

## Grosses fonctions

- Neuf grosses fonctions sont passées pour la première fois par `permute.py` (10 minutes chacune).
- Quatre baissent avec des formes valides : `ssl3_generate_key_block` (167 → 36), `ppp_recv` (360 → 261),
  `UA_Query` (172 → 137), `pp_hdlc_encode` (58 → 30).
- Cinq meilleurs résultats changent le sens : `_xtostr` (86), `ppp_open_sub` (440),
  `ssl2_send_client_master_key` (253), `ssl3_get_server_certificate` (44), `ssl_send_client_hello` (25). Pour
  les deux derniers, la baisse tient entièrement à la faute (sans elle : pas de gain). Formes inchangées.
- `reduce.py` a servi à chaque fois : chaque changement seul, puis tous moins un. Les changements utiles
  sont ensuite réécrits proprement (noms, types exacts) et rebalayés par combinaisons.

## Méthode de la forme saine : bilan

- Parties de la forme saine : 10 recherches. Gains : `ssl_verify_cert_chain` (14 → 13) et
  `ssl2_write_record` (31 → 30), un octet chacun ; `_in_atans` garde son écart avec une forme plus simple.
- Sur `ssl3_mac_md5`, la forme saine (`q[1]`) donne exactement la chaîne de copies de l'image, mais avec
  r5/r6 échangés : 37 octets, contre 1 pour la forme gardée. `permute.py` n'en sort que par un changement de
  type qui change le sens.
- Les vrais gains viennent des grosses fonctions jamais passées par `permute.py` : une copie de
  paramètre (`ssl3_generate_key_block`), une copie d'octet (`ppp_recv`), des réordonnancements
  (`pp_hdlc_encode`). Leur forme de départ était déjà saine.
- Résultats de `permute.py` rejetés : 14 sur 33 (temporaire lue avant d'être écrite, `if` sans accolades,
  étiquette renommée, `*p++` devenu `*++p`, `short` pour `unsigned short`, `unsigned char` pour un résultat
  qui vaut -1).

## Points à trancher

1. **Formes à copies versées sans correspondance** (`ss = s`, `cc = c`, `qq = q`, `rr = r`, `h = hdr`,
   `t = p`, `c = cert`, `fr = …`) et `register` (`lcp`, `r`, `k`). Même sens, formes ordinaires ; elles baissent l'écart sans faire
   passer la fonction. À garder ou à retirer selon la règle retenue pour les formes de `permute.py` (même
   question qu'en phase 120).
2. **`pp_hdlc_encode`** : cinq changements à la fois pour 58 → 30. Aucun n'a de rôle dans la source d'origine
   connue ; ils ne servent qu'aux registres.
3. **`ppp_recv`** : `c` passe d'`int` à `unsigned char`. `c` reçoit `uchar(*p++)` et `c ^= 0x20` reste dans
   un octet : même valeurs. À valider.
4. **`UA_Query`** : les quatre `q->reject_cause = …` passent avant `ua_abort()`. `ua_abort` ne lit ni
   n'écrit `*q` (globales seulement) : même effet. À valider.
5. **`mdmOpen`** : la constante partagée dépend du type du résultat (P9.1180). Aucune forme admise.

## Écarts aux consignes

- Aucun pragma `opt_*`, aucun `volatile`, aucun `@flags` changé, aucune structure, aucune écriture ni
  lecture morte ajoutée, aucun `-lang=cpp`.
- Plafonds : au plus 30 variantes écrites par `near` ; 10 minutes de `permute.py` par `near`. Balayages
  comptés à part (`reduce.py` et combinaisons) : `ppp_recv` 100, `pp_hdlc_encode` 64, `_xtostr` 56,
  `ssl3_generate_key_block` 28, `ppp_open_sub` 26, `ssl_send_client_hello` 16, `ssl2_send_client_master_key`
  12, `UA_Query` 7, `ssl3_get_server_certificate` 5. Tous sous 300.
- Deux recherches `permute.py` au plus en même temps. Aucun processus laissé en arrière-plan.

## Auto-contrôle

Tirage de 20 lignes `@addr`/`near` des 23 fichiers (graine 2026, `random.sample`) : 18 `@addr`
(8C237DAC, 8C1FF804, 8C235D0E, 8C238242, 8C2022D6, 8C200766, 8C20519C, 8C20188C, 8C200598, 8C1FB020,
8C2020E6, 8C2058D2, 8C238552, 8C238842, 8C2023D0, 8C23984C, 8C237CAE, 8C231102) : toutes `MATCH`.
2 `near` (8C12E4A0 : 59 octets mesurés, comme noté ; 8C1FB948 : 21, comme noté). 20/20 conformes.
`run_proofs.sh` sur les 23 fichiers : 23/23, 279 fonctions identiques, 0 échec. Aucune `@addr` ajoutée ni
retirée (`git diff`).
