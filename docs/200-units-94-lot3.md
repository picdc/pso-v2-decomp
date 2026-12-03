# Phase 97, lot 3 : objet DHCP entier et pppcon (access_ppp_tcp)

Compilateur : Hitachi SHC 5.1r13 (`-fpu=single -size -macsave=0`). Plage de patterns : P9.660 à
P9.679 (P9.660 à P9.670 utilisés).

## 0. Bilan

- **16 preuves nouvelles** (`@addr` MATCH) :
  - `ppp_dhc.c` : 17/17 (avant 6/6) ; 11 nouvelles : `dhc_init` 8C1FA4CC, `dhc_get_mac_address`
    8C1FA56C, `dhc_start` 8C1FA648, `dhc_acquire` 8C1FA698, `dhc_start_release` 8C1FA6EC,
    `dhc_release` 8C1FA700, `dhc_cleanup` 8C1FA72E, `dhc_get_domain_dns` 8C1FA922,
    `dhc_get_router` 8C1FA968, `dhc_parse_lease_times` 8C1FAAFC, `dhc_set_hostname` 8C1FAD4C ;
  - `ppp_pppcon.c` : 10/10 (avant 5/5) ; 5 nouvelles : `go_dial` 8C200860, `go_wait` 8C200A7A,
    `go_delay` 8C200B88, `WaitString` 8C200C28, `get_ppp_info` 8C200E50.
- `ppp_dhc.c` couvre tout l'objet 8C1FA4CC-8C1FBB37 dans l'ordre de l'image : 30 fonctions,
  dont 13 `near`. Dix `near` ont la taille de l'image ; les écarts restants sont en fin d'objet.
- L'impasse P9.52 est levée (`dhc_get_mac_address`, P9.663). L'impasse P9.346 reste
  (`dhc_build_*`) : `register` (P9.602) est sans effet.
- `go_wait` et `WaitStringConnect` ont la bonne taille : l'objet pppcon retombe en place.
- docs/45 : P9.660 à P9.670 (après P9.605) et onze lignes d'index (après celle de P9.605).
- Tâche 3 (near à quelques octets hors DHCP et pppcon) : non faite, faute de temps.

## 1. Fichiers modifiés

- `tests/mwshc/shc/ppp_dhc.c` : réécrit, objet entier. Deux sections : `dhcinit` (`dhc_init`,
  `dhc_get_mac_address`) et `dhc` (le reste). Il remplace l'ancienne section `dhcdisc` et l'îlot.
  Il ajoute un en-tête, les `@sym` des appelés et des globales, et le type `AT_UDPPRM`.
- `tests/mwshc/shc/ppp_pppcon.c` : pointeur local dans `go_wait` et boucle `for (;;)` dans
  `WaitStringConnect`. Cinq `near` passent en `@addr`.
- `docs/45-codegen-patterns.md` (P9.660 à P9.670), ce document.

## 2. Objet DHCP (`ppp_dhc.c`)

| Fonction | Adresse | Résultat | Écart |
|---|---|---|---|
| `dhc_init` | 8C1FA4CC | MATCH | P9.664 (volatile) |
| `dhc_get_mac_address` | 8C1FA56C | MATCH | P9.663 (K&R short) |
| `dhc_start` | 8C1FA648 | MATCH | P9.660, P9.665 |
| `dhc_acquire` | 8C1FA698 | MATCH | P9.660 |
| `dhc_start_release` | 8C1FA6EC | MATCH | P9.660 |
| `dhc_release`, `dhc_cleanup` | 8C1FA700, 8C1FA72E | MATCH | |
| `dhc_udp_callback` | 8C1FA75C | near, 454 = 454 | rotation r0/r1 des cas 2, 4, 5 ; P9.670 |
| `dhc_get_domain_dns`, `dhc_get_router` | 8C1FA922, 8C1FA968 | MATCH | |
| `dhc_find_option` | 8C1FA98C | near, 104 = 104 | ordre `extu.b` et écriture de `*val` (4 octets) |
| îlot (6 fonctions, phase 92) | 8C1FA9F4-8C1FAAFB | MATCH | |
| `dhc_parse_lease_times` | 8C1FAAFC | MATCH | |
| `dhc_poll` | 8C1FABFE | near, 278 = 278 | P9.669 (`exts.w` au lieu du `nop`) ; rotation |
| `dhc_get_state` | 8C1FAD14 | near, 56 = 56 | fonction cachée (P9.668) ; r3 contre r2 |
| `dhc_set_hostname` | 8C1FAD4C | MATCH | |
| `dhc_state_discover` | 8C1FAD78 | near, 364 = 364 | relecture de `dhc_udp_socket` dans r3 ; P9.666, P9.667 |
| `dhc_state_request` | 8C1FAEE4 | near, 316 = 316 | now et `&dhc_socket_open` permutés r9/r10 |
| `dhc_state_renew` | 8C1FB020 | near, 388 contre 390 | `dhc_ack_packet + 236` replié en un littéral |
| `dhc_state_rebind` | 8C1FB1A6 | near, 410 contre 420 | même repli ; sortie en échec non fusionnée |
| `dhc_state_release` | 8C1FB34A | near, 342 = 342 | 0 et -1 permutés r12/r13 |
| `dhc_build_discover` | 8C1FB4A0 | near, 408 contre 412 | P9.346 |
| `dhc_build_request` | 8C1FB63C | near, 450 contre 454 | P9.346 |
| `dhc_build_release` | 8C1FB802 | near, 322 contre 326 | P9.346 |
| `dhc_parse_ack` | 8C1FB948 | near, 492 contre 496 | adresse de `dhc_domain_name` dans r9 chez l'image |

Tailles avec le pool. Aucune preuve ne suit les quatre derniers écarts (fin d'objet) : pas de
`#if 0`.

## 3. pppcon (`ppp_pppcon.c`)

- `go_wait` : `timeout = *(int16 *)argp[1]` passe par un pointeur local (P9.661). La fonction fait
  2 octets de moins. Elle est prouvée, et `go_delay` aussi, sans changement.
- `WaitStringConnect` : la boucle des chiffres s'écrit `for (;;)` avec `break` (P9.662). La
  taille devient juste (372). `go_dial` (bsr), `WaitString` et `get_ppp_info` passent.
- `WaitStringConnect` reste near : les adresses `buf+N` sont dans d'autres registres (r8..r12).

## 4. Impasses (formes essayées)

- **P9.346, `dhc_build_*`** : l'image range l'adresse de `dhc_mac_address` en @(4,r15) et la relit
  au second `memcpy`. Elle réutilise ce créneau pour `n + 1`. Essais :
  - `register` sur p, n, pkt, toutes combinaisons (P9.602) : sans effet ;
  - `&w;` (P9.460) : w va en @r15 et ip en @4, ordre inverse ; ip déclaré avant : pire ;
  - variable unique pour l'adresse et `n + 1` : 412 octets justes, mais dans r10 ;
  - `volatile` : pire ;
  - SHC 5.0r26 à 5.1r11, `-speed`, `-size`, `-macsave=0` : rien.
- **`dhc_poll`** : sans cast, SHC met la lecture de `dhc_state` dans le créneau du `rts` (276 octets).
  Essais : `else if`, `goto`, locale, `return dhc_get_state()`.
- **`dhc_state_renew`/`rebind`** : SHC replie `dhc_ack_packet + 236` en un littéral. Essais : casts
  `(unsigned char *)`, `(unsigned long)`, `(short)236`, `&tab[236]`, pointeur local (+16 octets).
- **`dhc_state_discover`** : relecture de `dhc_udp_socket`. Essais : affectation dans la condition,
  casts `short`/`int`, `<= -1`, `volatile`, `unsigned short` (10/30 et 11/30 : gardé non).
- **`dhc_find_option`** : essais : variable c, cast `int`, virgule, `*val = ++p`.
- **Rotation r2/r3** : la plupart des near à taille juste ne diffèrent que par la rotation des
  temporaires. Elle semble propre au compilateur de l'image.

## 5. Points à vérifier par l'agent principal

- `symbols/proofs.csv` non touché : 16 preuves à ajouter (liste au §0).
- 8C1FAD14 `dhc_get_state` manque à `symbols/functions.csv` (comptée dans `dhc_poll`, aucun appel
  direct). Son étiquette est `near`, donc pas de contradiction.
- Les tailles de functions.csv pour le DHCP excluent les pools (brief : 76 pour
  `dhc_get_mac_address`, 220 avec le pool).
- `volatile` sur `dhc_retry_state` et `dhc_reply_pending` (P9.664) : hypothèse de forme, à
  confirmer par d'autres fonctions.
- `dhc_start`/`dhc_acquire` prennent 8 paramètres et `dhc_release` 3 (K&R) : à reporter dans
  `symbols/signatures.csv` si besoin.
- P9.52 est contredite par P9.663 (impasse levée). Selon la consigne, sa ligne n'est pas modifiée.
- Le brief disait que `go_delay` avait 2 octets de trop. Ce n'est pas le cas : il était seulement
  décalé par `go_wait`.

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1355 as expected: 1355 failed: 0
  errors: 0` ; 14 186 fonctions recompilées identiques ; 30 contre-épreuves.
- `python3 tools/check_proofs_symbols.py -v` : 14 125 fonctions prouvées, **0 contradiction**.
- Aucun processus laissé en cours.

## 7. Auto-contrôle (graine 2026)

20 éléments tirés (`random.seed(2026)`, `random.sample`) parmi les 45 étiquettes `@addr` et `near`
de `ppp_dhc.c` et `ppp_pppcon.c` (27 `@addr`, 18 `near`). Chacun est relu contre
`symbols/functions.csv` (nom à l'adresse) et, pour les `@addr`, contre `mw_compare.py` (MATCH).

- 19/20 conformes. Trois noms sont sous la forme `r10.libppp.a._get_line` (étiquettes
  existantes, acceptées par le contrôle).
- 1 écart attendu : `dhc_get_state` (8C1FAD14) manque à functions.csv (§5).
