# 224 — SHC 9, lot 4 (phase 120) : PPP, modem, DNS, libc Hitachi

_Lot 4 de la phase 120. 13 fichiers de `tests/mwshc/shc/` et 20 `near`. Compilateur : SHC 5.1r13.
Date : 2026-12-06._

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` du lot | 20 |
| Prouvées (`@addr`) | 5 (`_in_exps`, `_its`, `copyPhoneNumber`, `PP_pkd_lcp_open`, `DPD_get_rcv_mode`) |
| Sans gain | 15 |
| Preuves perdues | 0 (13/13 fichiers OK, 174 fonctions identiques) |
| Patterns versés | P9.1140, P9.1141, P9.1142, P9.1143, P9.1144 |

Méthode :

- **Variantes à la main.** Outil `v.py` du brouillon : il copie le fichier, passe la `near` en `@addr`, lance `mw_compare.py`, puis
  affiche le diff aligné.
- **Balayage `arr.py` (nouveau).** Chaque global scalaire `extern` est déclaré en tableau d'un élément, un global à la fois.
  Ce balayage est né du gain sur `DPD_get_rcv_mode`.
- **Deux files `permute.py`.** Deux recherches à la fois, avec `--jobs 4 --iters 1000000 --max-minutes 10`. Les files partent
  de la meilleure forme écrite quand elle diffère de la source.

## 1. Tableau par `near`

Les colonnes :

- « Variantes » : variantes écrites à la main pendant cette phase. Le balayage `arr.py` n'est pas compté ; il est signalé.
- « Permute » : minutes et nombre d'essais de `permute.py`.

| Adresse | Nom | Fichier | Écart avant → après | Variantes | Permute (min, essais) | Forme qui a marché / cause |
|---|---|---|---|---:|---|---|
| 8C12EB10 | _in_exps | hitachi_libc_inf.c | 2 → **MATCH** | 7 | 0 | constante log2(e) déclarée `extern const float` scalaire dans la fonction, après les locales (P9.1140) |
| 8C12EF20 | _its | hitachi_libc_xcvt3.c | 47 → **MATCH** | 2 | 0 | `*--p = d + '0'` écrit dans chaque branche du test de f (P9.1141) |
| 8C23E404 | copyPhoneNumber | ntinf_us.c | 2 → **MATCH** | 9 | 10 (5 206) | `area = open && (strncmp(...) \|\| us->sameArea);` sans `? 1 : 0` ni `!= 0` final (P9.1142) |
| 8C1FD7EA | PP_pkd_lcp_open | ppp_pk_drv.c | 4 → **MATCH** | 19 | 0,1 (14) | copie `pdv = fsm_p->pdv` sans la locale `auth` ; trouvé par permute depuis la forme sans `auth` (P9.1143) |
| 8C1FDD62 | DPD_get_rcv_mode | ppp_pk_drv.c | 4 → **MATCH** | 14 | 0 | `extern char dpd_rcv_mode[1]` et `dpd_rcv_mode[0]` (P9.1144) |
| 8C2048D4 | mdmOpen | mdm_api.c | 2 → 2 | 16 + balayage | 10 (10 259) | constante partagée : 1 dans un registre sauvé. Permute, parti de `ret = 1` (215), arrive à 8 |
| 8C12F7C0 | _rnd | hitachi_libc_xcvt3.c | 6 → 6 | 20 + balayage | 10 (8 332) | délai : l'image laisse vide le créneau du `bf` |
| 8C12F950 | _setsbit | hitachi_libc_xcvt.c | 3 → 3 | 46 | 10 (10 654) | registres : r1 dans l'image, r4/r3 ici |
| 8C2056D4 | mdm_scif_get_comm_state2 | mdm_scif_api.c | 9 → 9 | 34 + balayage | 10 (8 667) | registres : `t` partage r14 avec `zero` (r3 dans l'image) |
| 8C205774 | mdm_scif_get_comm_state | mdm_scif_api.c | 9 → 9 | (même macro) | (ci-dessus) | idem |
| 8C201A6E | pp_ipcp_check | ppp_pppipcp.c | 2 → 2 | 6 + balayage | 10 (8 365) | registres : adresse de l'octet en r3 (r2 dans l'image) |
| 8C1FA75C | dhc_udp_callback | ppp_dhc.c | 5 → 5 | 2 + balayage (31 globaux) | 10 (9 118) | registres : r0/r1 dans le cas 4 |
| 8C200CDC | WaitStringConnect | ppp_pppcon.c | 7 → 7 | 39 | 10 (7 748) | ordre : `mov #48` sorti de la boucle. Avec `z = '0'` en locale `int`, la sortie est bonne mais le début change (88) |
| 8C1FF362 | ppp_is_abort | ppp_pppapi.c | 8 → 8 | 25 + balayage | 10 (12 066) | registres : p1 et 1000 en r1 (r3 dans l'image) |
| 8C1FB948 | dhc_parse_ack | ppp_dhc.c | 21 → 21 | 5 + balayage | 10 (8 662) | registres |
| 8C1FE684 | pp_hdlc_encode | ppp_ppp.c | 58 → 58 | 0 (analyse) | 0 | constante 4 de `len` non propagée dans l'image (`mov r8,r2`) |
| 8C12E4A0 | _in_atans | hitachi_libc_inf.c | 59 → 59 | 37 | 10 (11 702) | constante partagée : l'image partage 1 (r6) et recharge 0x7f800000. Ici, 0x7f800000 est partagé |
| 8C1FEA7C | ppp_recv | ppp_ppp.c | 360 → 360 | 4 | 0 | registres : l'image garde &rp, &escape et &mbuf en registres sauvés. Le commentaire disait 349 ; la mesure donne 360 |
| 8C1FF410 | ppp_open_sub | ppp_pppapi.c | 622 → 622 | 0 | 0 | non tenté (gros écart, pas de piste nouvelle) |
| 8C12FF50 | _xtostr | hitachi_libc_xtostr.c | 353 → 353 | 0 | 0 | non tenté |

## 2. Formes qui ont marché

- **`_in_exps` (P9.1140).**
  - Avant, `in_exp_log2e[1]` était un tableau déclaré au niveau du fichier.
  - Il devient un `extern const float in_exp_log2e;` scalaire, déclaré dans la fonction après `int k, e;`.
  - x prend fr1 et la constante prend fr3, comme dans l'image ; 10/10 relocations sont vérifiées.
  - Un `static const float` local donne aussi MATCH, mais sa relocation est masquée. La forme `extern` est retenue.
- **`_its` (P9.1141).**
  - L'écriture `*--p = d + '0'` était faite une fois, avant `if (f == 0)`.
  - Elle est maintenant recopiée en tête de la branche `f == 0` (avant la boucle de remplissage) et après le `if`.
  - Associée aux copies `o = off` et `l = len` de la phase 119, elle donne les registres p r11 et w r10 de l'image.
- **`copyPhoneNumber` (P9.1142).**
  - Il suffit d'enlever `!= 0` après `us->sameArea` et le `? 1 : 0` final.
  - `&&` et `||` rendent déjà 0 ou 1, donc le sens ne change pas.
  - L'adresse de `strncmp` passe de r3 à r2.
  - Le `!= 0` après `strncmp` est sans effet. Dans une condition de `if`, `!= 0` ne change rien non plus (essais sur 5 autres `near`).
- **`PP_pkd_lcp_open` (P9.1143).**
  - Point de départ : la forme sans `auth` (6 octets d'écart).
  - Permute trouve en 14 essais : `_t2 = fsm_p->pdv; side_p = &((struct lcp_s *)_t2)->remote;`.
  - Après nettoyage : la locale s'appelle `pdv`, elle est déclarée en dernier, et le test garde l'ordre `side_p->work.authentication == 0xC023`.
  - Même sens.
- **`DPD_get_rcv_mode` (P9.1144).**
  - Le global d'un octet est déclaré en tableau d'un élément.
  - L'adresse passe en r2 et l'octet en r1, comme dans l'image.
  - Même objet et même accès ; `DPD_set_rcv_mode` (`dpd_rcv_mode[0] = mode`) reste identique.
  - Les 26 autres fonctions du fichier ne bougent pas.

## 3. Impasses notables

- **Balayage `arr.py` (tableau d'un élément).** Chaque global scalaire est essayé seul. Résultat : rien sur `dhc_udp_callback`,
  `dhc_parse_ack`, `mdmOpen`, `mdm_scif_get_comm_state2`, `ppp_is_abort`, `WaitStringConnect`, `pp_ipcp_check` et `_rnd`.
  Pour `ppp_is_abort`, la structure `ppp_call_config` en tableau donne 10 octets, donc pire.
- **`_in_atans`.**
  - L'image contient une copie morte `mov r4,r5` (kr jamais lu) et teste k directement. Les tests réécrits sur k, avec
    `kr = k` mort, donnent 95 octets : 1 est alors partagé, mais 0x7f800000 aussi.
  - Les types du masque (`UL`, `unsigned long *`) et une aide en ligne qui rend le masque (P9.946) ne changent rien ou font pire.
    L'aide émise décale aussi la fonction (488 octets).
- **`WaitStringConnect`.**
  - `int z = '0'` en locale sort bien `mov #48` de la boucle, mais l'allocation du début change (88 octets).
  - Avec `z` en `char`, `short` ou `const`, l'écart reste à 7. Les formes `while` donnent 61.
- **`ppp_is_abort`.** Les locales `now`, `d`, `p1`, `start` et `lim` donnent 14 à 16 octets ; la comparaison inversée en donne 13.
  L'aide en ligne pour 1000 décale la fonction.
- **`mdmOpen`.** La constante 1 de `ret = 1` reste dans un registre sauvé, quelle que soit la forme : static, retours dans
  les branches, `register`, sans `!= 0`.
- **`_rnd`.** Les autres versions de SHC (de 5.0r10 à 5.1r11), `-size` et `-speed` ne remplissent pas le créneau comme l'image.
  Les `@flags` restent inchangés.

## 4. Points à trancher

- **`_in_exps`.** La forme retenue est une déclaration `extern` d'une constante de bibliothèque à l'intérieur de la fonction.
  C'est du C ordinaire. Le `static const float` local donne aussi MATCH, mais sa relocation est masquée. Quelle forme garder ?
- **`_its`.** Le chiffre est écrit dans les deux branches au lieu d'une fois avant le test. Le sens est le même.
  L'en-tête du fichier (« toutes near ») est corrigé : « _rnd encore near ».
- **`DPD_get_rcv_mode`.** `dpd_rcv_mode` passe de `char` à `char[1]`. `symbols/globals.csv` le décrit comme `u8`, ce qui
  reste vrai. À voir si la colonne type doit noter le tableau.
- **`PP_pkd_lcp_open`.** La locale `pdv` vient de permute (temporaire renommée). C'est une forme ordinaire.
- `symbols/proofs.csv` n'est pas mis à jour (c'est le rôle de l'agent principal). Aucun nouveau début de fonction : les 5
  adresses sont déjà dans `symbols/functions.csv`.

## 5. Écarts aux consignes

- Aucun `#pragma opt_*`, aucun `volatile` ajouté, `@flags` inchangés (`git diff` relu).
- Aucune écriture morte, aucune aide en ligne ni aucune structure à un champ dans les 5 preuves.
- Plafond de 100 variantes par `near` respecté. Le plus haut est `_setsbit` : 46 variantes, plus une forme de départ pour permute.
- Le balayage `arr.py` compile une variante par global (31 dans `ppp_dhc.c`). Il n'est pas compté dans la colonne « Variantes ».
- `pp_hdlc_encode`, `ppp_open_sub` et `_xtostr` sont peu ou pas travaillés. Les gros écarts ont été laissés après les petits,
  comme demandé.
- Une file de permute a été arrêtée puis relancée à 06:46, pour partir des meilleures formes écrites. La recherche
  `PP_pkd_lcp_open` alors en cours a été coupée au bout de 11 s ; la nouvelle a trouvé MATCH. Aucun processus n'est
  laissé en arrière-plan.

## 6. Auto-contrôle

Script `auto.py` (brouillon) : il tire 20 lignes de `near4.txt` avec `random.seed(2026)`. Le lot compte 20 lignes, donc
toutes sont tirées. Pour chaque ligne, l'écart « après » est remesuré :

- si la fonction est `@addr` : `mw_compare.py` sur le fichier ;
- sinon : copie du fichier avec la `near` passée en `@addr`.

Résultats :

- 20 lignes tirées : 1 à 20.
- 19 conformes du premier coup : 5 MATCH et 14 écarts identiques au tableau.
- 1 écart corrigé : pour `ppp_recv`, le commentaire `near` disait 349 octets et la mesure donne 360. Le tableau et le
  commentaire sont corrigés (« ecart mesure 360 octets (349 note avant) »).

Autres contrôles :

- `tools/run_proofs.sh` sur les 13 fichiers : 13/13 OK, 174 fonctions identiques, 0 échec.
- `check_proofs_symbols.py -v` : 0 contradiction.
- Aucune `@addr` perdue.
