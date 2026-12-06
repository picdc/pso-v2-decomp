# 228 — `near` SHC, lot 5 (phase 124) : SSL, UA, miniwave, modem, PPP, DHCP

_Chantier de `specs/123-near-5/`, US2, lot 5. Sous-agent SHC ; l'agent principal intègre. 2026-12-06._

Fichiers du lot : les 16 fichiers de `tests/mwshc/shc/` de la liste `lot5.txt` (mêmes fichiers que le
lot 3 de la phase 123, docs/227-near-4-lot3.md). 27 lignes `near`, 25 adresses. Deux sont déjà prouvées par
la bibliothèque du kit (8C1FEA7C `ppp_recv`, 8C239576 `waveMail_guess_kanji_code`) : hors cible.

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **3** : 8C234D9C `ssl3_get_server_hello`, 8C234E86 `ssl3_get_server_certificate`, 8C234A34 `ssl_client_handshake` |
| `near` en baisse | 3 : `ssl_send_client_hello` 103 → 22 ; `ssl2_get_server_hello` 41 → 8 (taille juste) ; `ssl2_send_client_master_key` 325 → 236 (taille juste) |
| Preuves perdues | 0 (`run_proofs.sh` sur les 16 fichiers : voir l'auto-contrôle) |
| Recherches `permute.py` (`--jobs 2`, deux au plus en même temps) | 6 (`ssl3_get_server_hello` 3 s ; `ssl3_get_server_certificate` 10 min ; `ssl_send_client_hello` 6 + 4 min ; `ssl2_get_server_hello` 10 min ; `ssl2_send_client_master_key` 10 min) |
| Patterns versés | P9.1300, P9.1301 (prouvés), P9.1302 (prouvé en partie), P9.1303 (essai) |
| Début de fonction nouveau | aucun (les trois adresses sont dans `functions.csv`) |

Les trois gains sont dans le même objet (`dricas_ssl3_client.c`, 10/11 fonctions prouvées au lieu de 7/11).
`ssl_client_handshake` passe sans changement de source : ses sept `bsr` tombent juste dès que ses deux
appelées ont la taille de l'image.

## Locales de bloc (P8.2580) : sans effet en SHC

Les fichiers SHC du lot sont en C89 : une seule locale de bloc dans les 24 `near` (dans
`waveMail_guess_kanji_code`, hors cible). La piste inverse (descendre une locale dans le bloc qui l'utilise) a
été essayée là où elle a un sens :

- `ssl_send_client_hello` : `need`, `rb`, `t` dans le bloc de la boucle du défi, 15 combinaisons : code identique.
- `ssl3_mac_md5` : `p`, `q`, `q2` dans un bloc autour des huit écritures de la séquence, 4 variantes : identique.
- `ssl2_get_server_hello` : `m` dans un bloc (2 types) : identique ou pire.

SHC 5.1r13 ne tient pas compte de la portée ; l'ordre des déclarations ne change rien non plus (18 ordres
pour `ssl_send_client_hello`). Versé en P9.1303. Ce qui a marché à la place : la copie d'une locale (curseur
ou champ, P9.1302), la forme des boucles (P9.1300) et la fusion de cas (P9.1301).

## Gains

### 8C234D9C `ssl3_get_server_hello` (95 → MATCH)

Deux écarts : la boucle `conn_random` (SHC la réduisait en pointeur, l'image recalcule `s + 76 + i` avec 28 dans
r5 ; 4 octets de moins) et, une fois la boucle juste, `s` et le curseur échangés (r13/r14).

- `for (i = 0; i < 28; i++, q++) s->conn_random[i] = *q;` : le pas du pointeur dans la clause d'incrément
  suffit. 22 formes de boucle avant elle (`while`, `do`, `i <= 27`, `sizeof`, casts de l'indice, `*(base + i)`,
  `*p` puis `p++` dans le corps) : 228 à 238 octets.
- Copie `q = p;` juste avant `waveMail_memcpy(s->conn_id, q, 4)`, puis `q` seul : `s` reprend r14. Trouvée
  par `permute.py` en 51 essais (3 s) depuis la boucle à virgule, réduite à la main (`p = p + 4` inutile).
- Même sens : copie d'un pointeur et même parcours.

### 8C234E86 `ssl3_get_server_certificate` (256 → MATCH, 494 → 490 octets)

- Cas 1 et 4 à 8 fondus dans `default:` (même corps `b = 0; a = 0;`) : SHC partage le bloc comme l'image
  (-4 octets) ; 15 octets.
- `b = 1; a = 1;` et `b = 0; a = 0;` dans cet ordre : écritures dans l'ordre de l'image ; 11.
- `n = (q[0] << 16) + …;` lu avant `total -= 3;` dans la boucle des certificats : ordre des chargements ; 3.
- `break;` après le dernier cas du `switch` : le pointeur `s->verify_cb` est testé dans r3 comme l'image ; MATCH.
  La même forme (cas fondus et `break`) est déjà celle de la preuve voisine `ssl2_get_server_hello` du lot SSL 2.
- `permute.py` 10 min (6 908 essais) depuis la forme à 3 octets : rien ; trouvé à la main ensuite (5 formes de
  fin de `switch`).

### 8C234A34 `ssl_client_handshake` (1 → MATCH)

Aucun changement de source. Les sept `bsr` vers les appelées de l'objet tombent juste quand
`ssl3_get_server_hello` (234) et `ssl3_get_server_certificate` (490) ont leur taille.

## Baisses

- **8C234BAC `ssl_send_client_hello`** (103 → 22, taille juste) : copie `o = s->options;` pour le premier test
  des options (`s` passe en r14 et `p` en r13 comme l'image : 40) ; `len++;` avant `*p++ = 1;` (deux instructions
  indépendantes : la constante 1 n'est plus chargée en tête : 22). Restent `o` en r4 (image r3), l'écriture du
  défi (`s + 36` dans r0 chez l'image) et deux créneaux de pile échangés (`msg + 2` et `need`). `permute.py`
  (6 + 4 min) : 23 octets avec `lenp = ++p` (change le sens : rejeté), puis 17 avec `t = (unsigned short)i`
  (même valeur, `i` < 32, mais cast sans raison : non versé).
- **8C2356B8 `ssl2_get_server_hello`** (41 → 8, 654 → 652 octets) : copie du curseur `cur = p;` après le premier
  test, copie `cid = s->conn_id;` pour l'appel final, sans la locale `m`. Trouvé par `permute.py` (10 min,
  8 639 essais, départ sans `m`, 44 octets), réduit à ces deux copies ; son meilleur (5) passait `cl` en
  `unsigned char` (tronque `ciphlen` : rejeté). Restent `add #72,r4` avancé par la copie `cid` et une entrée de
  pool commun placée par la voisine.
- **8C235944 `ssl2_send_client_master_key`** (325 → 236, 578 → 576 octets) : copie du curseur `pe = p;` après
  `p += secretlen;`, `pe` seul ensuite. Trouvée par un balayage de la copie devant chaque instruction de premier
  niveau (38 positions ; seule celle-ci donne la taille juste). `permute.py` (10 min, 5 290 essais) depuis elle :
  133 octets avec `n2` en `char` (écrit comme `int` par `ssl_random_bytes_needed`) et `ssl_random_generate`
  déplacé après `rp++` (sens changé) : rejeté ; ses changements sûrs (ordre d'une somme, copies de `keylen`) : 237.

## Membre du kit : `ppp_open_sub`

Comparaison de l'image (8C1FF410, 1 012 octets) et du membre `libppp.a pppapi.obj.elf` (+0x210, 1 062
octets), désassemblés dans le brouillon. Rien du membre n'est copié dans le dépôt.

- Le membre a le code de l'image au début (342 lignes différentes sur ~506, surtout des registres r10/r11 échangés
  et la fin plus longue). Les relocations du membre nomment les valeurs hissées à l'entrée : `dbPrint` (r8),
  `PP_OS_CriticalUnLock` (r9), `PP_OS_CriticalLock` (r10 dans l'image), la chaîne du fichier (r11), `.data`
  (`ppp_ctx_state`, r12), 3 dans r13, `&ppp_call_config` dans r14.
- Notre compilation n'en hisse que deux à l'entrée ; `cfg->p0` prend r13 (l'image le range en pile et le relit
  deux fois), `mov #3,r13` descend devant la boucle d'attente. Les registres sauvés sont tous pris par des
  invariants dans l'image : c'est la cause des 622 octets.
- Essais : `p0` en locale gardée en pile (`&p0;`) : 981 ; copie de `cfg` placée devant chaque instruction de
  premier niveau (39 positions) : 622 au mieux. Impasse : il faudrait la forme de source qui fait de l'entrée le
  dominateur commun de ces usages ; non trouvée.

## Tableau par `near`

Écart en octets (`mw_compare.py`, toutes les `near` du fichier passées en `@addr` dans une copie). « Var. » :
variantes écrites à la main ; « Bal. » : variantes de balayage par script (combinaisons, copie de curseur
placée partout, `tools/permute.py` exclu) ; « Perm. » : minutes de `permute.py` ; « Saine » : forme saine au
départ (oui), forme gardée déjà saine (=), non ; « Rem. » : locale de bloc remontée ou descendue essayée.
Cause : registres, délai, ordre, constante partagée, version du membre, autre.

| Adresse | Nom | Avant → après | Var. | Bal. | Perm. | Saine | Rem. | Forme qui a marché ou cause de l'impasse |
|---|---|---|---:|---:|---:|---|---|---|
| 8C234D9C | `ssl3_get_server_hello` | 95 → **MATCH** | 41 | 0 | 0,05 | = | non (aucune locale de bloc) | ordre (forme de boucle) puis registres : `for (…; i++, q++)` et copie `q = p;` (P9.1300, P9.1302) |
| 8C234E86 | `ssl3_get_server_certificate` | 256 → **MATCH** | 32 | 0 | 10 | = | non (aucune) | autre (fusion de cas dans `default` + `break`, P9.1301), ordre (`n` avant `total -= 3`, `b` avant `a`) |
| 8C234A34 | `ssl_client_handshake` | 1 → **MATCH** | 0 | 0 | 0 | = | — | ordre (tailles des appelées) : rien à changer |
| 8C234BAC | `ssl_send_client_hello` | 103 → 22 | 30 | 65 | 10 | = | oui (descente, 15 : nul) | registres : copie `o = s->options;` et `len++;` avant `*p++ = 1;` ; reste `o` en r4, défi, deux créneaux de pile |
| 8C2356B8 | `ssl2_get_server_hello` | 41 → 8 | 32 | 0 | 10 | oui (sans `m`, 44) | oui (descente, nul) | registres : copies `cur = p;` et `cid = s->conn_id;` ; reste `add #72,r4` avancé et une entrée de pool |
| 8C235944 | `ssl2_send_client_master_key` | 325 → 236 | 12 | 79 | 10 | = | non | registres : copie `pe = p;` (taille juste) ; reste le bloc d'erreur placé autrement et l'allocation |
| 8C236EFA | `ssl3_mac_md5` | 1 → 1 | 4 | 45 | 0 | = | oui (descente, 4 : nul) | registres : `&seq.lo` tiré de r12 (image : copie r6) |
| 8C237098 | `ssl3_mac_sha` | 1 → 1 | 0 | 42 | 0 | = | non | registres : même octet que md5 |
| 8C2048D4 | `mdmOpen` | 2 → 2 | 0 | 0 | 0 | = | non | constante partagée (1 dans un registre sauvé avec `ret = 1`) ; lu seulement |
| 8C201A6E | `pp_ipcp_check` | 2 → 2 | 0 | 2 | 0 | = | non | registres (r2/r3 d'une adresse) |
| 8C238FEA | `waveMail_convert_to_internal` | 2 → 2 | 0 | 0 | 0 | = | non | constante partagée (0x80 en r2, image r3) ; lu seulement |
| 8C1FA75C | `dhc_udp_callback` | 5 → 5 | 0 | 11 | 0 | = | non | registres (r0/r1) |
| 8C239A76 | `wave_strstr_nocase_substring` | 7 → 7 (17 dans `dricas_wave_keyword.c`) | 7 | 0 | 0 | = | non | registres : `n` et `end` échangés (r9/r10) ; 7 formes de la borne : 7 à 100 |
| 8C237968 | `ssl_read_data` | 7 → 7 | 8 | 30 | 0 | = | non | registres : `s->rbuf` du cas SSL 2 en r11 (image r10, `buf` mort) ; copies : 25 à 117 |
| 8C1FF362 | `ppp_is_abort` | 8 → 8 | 0 | 0 | 0 | = | non | registres r1/r3 après l'appel ; lu seulement |
| 8C2056D4 | `mdm_scif_get_comm_state2` | 9 → 9 | 0 | 0 | 0 | = | non | registres : `t` partage r14 avec `zero` (macro) ; lu seulement |
| 8C205774 | `mdm_scif_get_comm_state` | 9 → 9 | 0 | 0 | 0 | = | non | idem (même macro) |
| 8C236882 | `ssl3_send_change_cipher_spec` | 11 → 11 | 0 | 22 | 0 | = | non | ordre : `add #3` et `mov #0` ; 12 places de `p = buf + 3` × 3 fins : 11 à 27 |
| 8C1FB948 | `dhc_parse_ack` | 21 → 21 | 0 | 13 | 0 | = | non | constante partagée : 0 gardé dans r14 par l'image |
| 8C237B76 | `ssl2_write_record` | 30 → 30 | 0 | 24 | 0 | = | non | ordre des créneaux de pile ; copies de `buf` ou `s` : 34 à 277 |
| 8C1FE684 | `pp_hdlc_encode` | 30 → 30 | 0 | 26 | 0 | = | non | registres (constante 4 non propagée) |
| 8C236114 | `ssl3_generate_key_block` | 36 → 36 | 8 | 26 | 0 | = | non | ordre : adresses de `cr` et `sr` ; 8 ordres de `cr`, `sr`, `ss` : 166 à 197 |
| 8C23859C | `UA_Query` | 137 → 137 | 0 | 0 | 0 | = | non | autre : 4 premiers octets patchés dans l'image (ne peut pas passer tel quel) |
| 8C1FF410 | `ppp_open_sub` | 622 → 622 | 2 | 39 | 0 | = | non | registres sauvés : invariants hissés à l'entrée dans l'image et le membre (voir plus haut) |

## Points à trancher

1. Les trois gains reposent sur des formes ordinaires : une boucle à deux pas, une copie de curseur, des
   étiquettes de cas fondues, l'ordre de deux affectations indépendantes, un `break` final. Aucune lecture ou
   écriture morte ajoutée, aucun cast.
2. `ssl_send_client_hello` (22) et `ssl2_get_server_hello` (8) gardent des copies (`o`, `cur`, `cid`) versées
   dans une `near` : à garder (elles rapprochent) ou à retirer selon la règle sur les copies de `permute.py`.
3. `ssl2_send_client_master_key` (236, taille juste) garde aussi une copie de curseur (`pe`).
4. `ppp_open_sub` : le membre R10.1 montre que l'image hisse sept invariants à l'entrée ; la forme qui le
   provoque reste à trouver (une boucle autour du corps a été essayée en phase 109).

## Écarts aux consignes

- Aucun pragma `opt_*`, aucun `volatile`, aucun `@flags` ni `@compiler` changé, aucune structure, aucune
  écriture ni lecture morte ajoutée, aucun `-lang=cpp`.
- Plafonds : au plus 41 variantes écrites par `near` (`ssl3_get_server_hello`) ; 10 minutes de `permute.py` par
  fonction au plus ; balayages comptés à part (79 au plus, `ssl2_send_client_master_key`).
- Deux recherches `permute.py` au plus en même temps. Une commande `pkill -f` visant ma propre recherche a tué
  le shell de la commande (sans toucher aux recherches des autres lots, vérifié par `pgrep`). Fichiers de
  départ temporaires `tests/mwshc/shc/_p124_*.c` retirés à la fin.

## Auto-contrôle

Tirage de 20 lignes `@addr`/`near` des 16 fichiers (graine 2026, `random.sample`). Chaque fichier est compilé
avec toutes ses `near` passées en `@addr`. 18 `@addr` (8C238F8E, 8C235426, 8C2047FC, 8C204854, 8C205948,
8C238F60, 8C202228, 8C237CD2, 8C2022BC, 8C2050E8, 8C20561E, 8C204E7E, 8C2380E0, 8C205030, 8C204D84, 8C1FF0B8,
8C1FAD4C, 8C1FF290) : toutes `MATCH`. 2 `near` (8C201A6E : 2 octets ; 8C1FF410 : 622) : comme noté. 20/20
conformes. `run_proofs.sh` sur les 16 fichiers : 16/16, 217 fonctions identiques (214 avant), 0 échec.
