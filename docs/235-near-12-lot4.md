# 235 — `near` SHC restantes, lot 4 (phase 131)

_Chantier de `specs/130-near-12/`, US4, lot 4. Sous-agent SHC (5.1r13) ; l'agent principal intègre. 2026-12-09._

Cibles : les 24 fichiers de `tests/mwshc/shc/` qui portent une `// near` (31 étiquettes, 30 adresses : 8C239A76
est dans `dricas_miniwave.c` et dans `dricas_wave_keyword.c`). Mesure : copie du fichier où la `near` devient
`@addr`, `tools/mw_compare.py` (pool compris). Les mesures de départ sont égales aux en-têtes
(`mesures_depart.txt`). Scripts, notes et formes dans `../scratch/p131/lot4/`
(hors dépôt) : `m.sh` (mesure), `v.py` (variantes), `rsweep.py` (balayage de `register`), `queue.sh` (files de
`permute.py`).

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **0** |
| `near` en baisse | **2** : `ssl2_send_client_master_key` 236 → **135** ; `ssl_read_data` 7 → **5** |
| Décisions du coordinateur appliquées | 3 sur 3 (voir plus bas) |
| Preuves perdues | 0 (`run_proofs.sh` sur les 2 fichiers touchés : 0 échec) |
| Patterns versés | P9.1540 (observé), P9.1541 (observé), P9.1542 (observé) ; index rapide (3 lignes) |
| `permute.py` | 19 fonctions, 10 min chacune (20 pour `ssl_read_data` et `ssl2_send_client_master_key`) ; ~200 min ; un seul gain (`ssl2_send_client_master_key`), un résultat refusé (`ssl_send_client_hello`, voir Impasses) |
| Balayage de `register` (`rsweep.py`) | 28 fonctions, chaque ligne de déclaration seule et par paires : 762 essais (au plus 120 par fonction), aucun gain |
| Variantes écrites à la main | ~150 au total, au plus 31 par fonction (`ssl_read_data`) ; balayages : 70 (`ssl2_send_client_master_key`), 30 (`ask_codes_to_sjis`), 10 versions de SHC (`ppp_is_abort`) |

## Décisions du coordinateur

1. **`ssl_read_data`** : la forme à deux copies (`t0 = s->nread` avant le premier test, `u = len` avant
   `s->nread = n - u` dans la branche SSL 2) est versée. Elle ne passe pas : **5 octets** (7 avant). La `near` reste
   et son en-tête est à jour. `u` sert aussi dans `ssl_read_memmove(s->rbuf, s->rbuf + u, s->nread)` : sans cela,
   97 octets. Restent `t0` dans r4 (l'image lit `s->nread` dans r3 comme une temporaire) et `s->rbuf` de fin dans
   r11 (image r10). P9.1542.
2. **`ppp_is_abort`** : pas de masque dans `mw_compare.py`. Reste `near` (8 octets). 15 formes de source de plus
   (constantes `1000L` et `1000UL`, `(&ppp_call_config)->p1`, `>` puis `return 1`, `else` final, ternaire,
   produit à gauche, définition K&R, retour `int16`, prototypes de `PP_GetTimeLow` et type de
   `ppp_open_start_time`) : 8 à 75. Les dix versions de SHC de `tools/external/shc` (5.0r10 refuse le fichier) :
   8 partout. Aucune forme ne rend les octets de NETSDK104.
3. **Copies dans des locales, y compris chaînées** : formes ordinaires. Appliqué : `t0`, `u` (`ssl_read_data`),
   `e = enclen` et `p2 = p; pe = p2;` (`ssl2_send_client_master_key`).

## Tableau

« Var. » : variantes écrites à la main ; « Bal. » : essais de balayage (`register`, ordres, versions) ; « Perm. » :
minutes de `permute.py` (graines 13101 à 13153).

| Adresse | Fonction | Avant | Après | Var. | Bal. | Perm. | Cause lue |
|---|---|---:|---:|---:|---:|---:|---|
| 8C235944 | `ssl2_send_client_master_key` | 236 | **135** | 26 | 70 | 20 | tête dans un bloc `if (s->state == 11) { … } else return -1;` (224, P9.1540), puis copies `e = enclen` et `p2 = p; pe = p2;` (135, P9.1541) ; restent l'ordre des cases de pile et des registres sauvés |
| 8C237968 | `ssl_read_data` | 7 | **5** | 31 | 15 | 20 | forme acceptée (P9.1542) ; `t0` dans r4 au lieu de r3, `s->rbuf` de fin dans r11 |
| 8C1FF362 | `ppp_is_abort` | 8 | 8 | 15 | 10 | 0 | décision 2 ; r1/r3 échangés après l'appel, cause dans la fonction |
| 8C1F79E4 | `ask_codes_to_sjis` | 6 | 6 | 19 | 45 | 10 | copie `d = dst` pour le seul `return` à la place de `&dst;` : 12 (les cases de `n` et de la copie s'échangent) ; copies chaînées de `dst` et `n` : 16 à 169 |
| 8C1FA75C | `dhc_udp_callback` | 5 | 5 | 9 | 6 | 10 | cas 4 : r1/r0 au lieu de r0/r1 ; 9 écritures du cas 4 seul (comparaison inversée, `!= 0`, `== 1`, `return 0`, bloc imbriqué, conditions groupées, `opt[0]`, indice) : 5 à 310 |
| 8C1FB948 | `dhc_parse_ack` | 21 | 21 | 6 | 10 | 10 | `0` final du masque en `#0` (image : r14) ; `0UL`, `0U`, `(unsigned long)0`, `if`/`else` : 21 ou pire |
| 8C236882 | `ssl3_send_change_cipher_spec` | 11 | 11 | 8 | 10 | 10 | `buf[5]` par r14 dans l'image ; `*p++`, `s2n` avec une locale, `p[2]`, `p += 2`, `buf[3 + 2]`, `*(buf + 5)` : 23 à 77 |
| 8C234BAC | `ssl_send_client_hello` | 20 | 20 | 6 | 78 | 10 | écriture du défi : affectations chaînées `s->challenge[t] = *p++ = rb` (109), `*p = rb` puis relecture (173 à 175) |
| 8C239A76 | `wave_strstr_nocase_substring` (`dricas_miniwave.c`) | 7 | 7 | 6 | 56 | 10 | copies chaînées de `p`, `q`, `end`, `s` ou `r` à la place de `&r;` : 36 à 86 |
| 8C236EFA | `ssl3_mac_md5` | 1 | 1 | 5 | 78 | 0 | `&((SEQ *)q)->lo`, `1 + q`, `q2 = q` puis `q2[1]`, `q = q2 - 1`, ordre : 1 à 247 |
| 8C2356B8 | `ssl2_get_server_hello` | 4 | 4 | 0 | 91 | 10 | `add #72,r4` hors du créneau du `jsr` (inchangé après la nouvelle forme de la voisine) |
| 8C22FE70 | `ssl_bn_mul_word` | 6 | 6 | 0 | 10 | 10 | — |
| 8C2056D4 | `mdm_scif_get_comm_state2` (et `mdm_scif_get_comm_state`) | 9 | 9 | 0 | 0 | 0 | corps dans une macro : `permute.py` n'a aucune mutation (0 essai) |
| 8C232CEE | `des_pc2` | 9 | 9 | 0 | 3 | 10 | — |
| 8C2330EC | `ssl_des3_cbc_cipher` | 16 | 16 | 0 | 3 | 10 | — |
| 8C23024E | `asn1_time_to_seconds` | 14 | 14 | 0 | 21 | 10 | — |
| 8C231CA0 | `ssl_verify_cert_chain` | 13 | 13 | 0 | 0 | 10 | adresses hissées de `asn1_skip_tlv` et `x509_parse_certificate` échangées (r12/r9) |
| 8C22FF40 | `ssl_bn_lshift` | 24 | 24 | 0 | 6 | 10 | — |
| 8C22F530 | `mp_add_word` | 20 | 20 | 0 | 0 | 10 | somme et retenue échangées (r14/r4) |
| 8C22F966 | `ssl_word_mul` | 37 | 37 | 0 | 21 | 10 | — |
| 8C22F498 | `mp_add` | 22 | 22 | 0 | 0 | 10 | — |
| 8C236114 | `ssl3_generate_key_block` | 36 | 36 | 0 | 120 | 10 | — |
| 8C230052 | `ssl_bn_rshift` | 97 | 97 | 0 | 10 | 0 | impasse P9.123 (relues de `a->d` et `r->d` dans la boucle) |
| autres | `ssl3_mac_sha` (1), `wave_strstr_nocase_substring` de `dricas_wave_keyword.c` (12), `ssl_bn_div_word` (31), `ssl_dw_div_word` (40), `ssl2_write_record` (22), `ssl_md5_transform` (93) | — | inchangés | 0 | 21 à 91 | 0 | balayage de `register` seul |
| — | `UA_Query` (137), `_xtostr` (347), `ppp_open_sub` (622) | — | — | 0 | 0 | 0 | lus seulement : `UA_Query` demande `-size` (P9.1401) ; `_xtostr` déjà prouvée par le kit ; `ppp_open_sub` : autre version que NETSDK104 |

## Formes versées et leur sens

- **`ssl2_send_client_master_key`** (`dricas_ssl2.c`) :
  1. `if (s->state == 11) { msg = s->buf; p = msg; *p++ = 2; switch (s->rcipher_next) { case 4: *p++ = 1; break;
     case 3: *p++ = 2; break; default: return -1; } *p++ = 0; *p++ = 0x80; } else return -1;` à la place de
     `if (s->state != 11) return -1;` en tête et de `*p = …; … p++;`. Même chemin pour chaque état ; le reste de la
     fonction est hors du bloc. La tête devient juste (le `return -1` commun est posé après les octets 0 et 0x80,
     comme dans l'image). 236 → 224.
  2. `unsigned int e; … lenp[0] = enclen >> 8; e = enclen; lenp[1] = e;` : copie de même type, lue aussitôt.
  3. `unsigned char *p2; … p2 = p; pe = p2;` à la place de `pe = p;` (copie chaînée de même type, décision 3).
  Les deux copies ensemble : 135 (seules : 142 et 209). Trouvées par `permute.py` (graine 13141), réduites à la
  main (7 combinaisons). Le reste du résultat de `permute.py` (`11 == s->state`, `1 != r`, `p = p + 2`,
  copies de `enc` et `iv`) est sans effet et n'est pas versé.
- **`ssl_read_data`** (`dricas_ssl_io.c`) : `int t0, u;`, `t0 = s->nread; if ((unsigned int)t0 >= len)`, et
  `u = len; s->nread = n - u; ssl_read_memmove(s->rbuf, s->rbuf + u, s->nread);` dans la branche SSL 2. Copies de
  même valeur, lues aussitôt ; aucune n'est relue après une écriture de `s->nread` ou de `len`.
- Aucun pragma, aucun `volatile`, aucune structure locale, aucun `@flags` changé, aucune écriture ni lecture morte
  ajoutée.

## Impasses (lectures nouvelles)

- **`ssl2_send_client_master_key`** (135) : l'image range `n2, n1, i, rp, enclen, keylen, secretlen, lenp, msg` dans
  cet ordre (@0 à @32) ; ici `rp` puis `n2, n1, i`. Les 23 autres ordres des déclarations `n2 n1 i rp` sont sans
  effet (135) : SHC ne suit pas l'ordre des déclarations pour ces cases. Dans l'image, `p` reste dans r13 jusqu'au
  dernier `waveMail_memcpy` (pas de `pe`) ; sans `pe` la fonction fait 580 octets (288 faux). Lectures mortes des
  adresses `ssl_random_*` et `ssl_cipher_iv_len` (P9.1380, 24 jeux) : sans effet. `*p++ = 0; *p++ = 0x80;` écrits
  `p[0] = 0; p[1] = 0x80; p += 2;`, `0x80 >> 8`, ou dans chaque cas : 224 ou pire (avant les copies).
- **`ask_codes_to_sjis`** : l'image relit `dst` en pile pour `p = dst` et pour le `return`. Une copie `d = dst`
  pour le seul `return` (avec `&n;`) donne 12 : `d` et `n` prennent des cases échangées ; `d` aussi dans le `for` :
  156. Paramètre `src` en `register` : 39.
- **`ssl_read_data`** : sans `t0`, les écritures de la comparaison (`len <= …`, `!(… < len)`, casts) : 7 à 10 ;
  `t0` `register` : 164. La temporaire de l'image n'est pas une variable de la source.
- **`dhc_parse_ack`** : le `0` final du masque vient de r14 dans l'image (constante 0 partagée) ; aucune écriture
  de la constante ne la rattache à r14.
- **`ssl_send_client_hello`** : `permute.py` (graine 13151, 5 381 essais) donne 15 par `short t` (copie de
  l'indice du défi) ; c'est la forme déjà refusée aux phases 123 à 129 (type court sans raison, extension de trop
  par rapport à l'image). Refusée, non versée.
- **`ppp_is_abort`** : voir décision 2.

## Points à trancher

1. **`ssl2_send_client_master_key`** : tête dans un bloc `if (s->state == 11) { … } else return -1;` (forme
   ordinaire, P9.1540) et deux copies (`e = enclen`, `p2 = p; pe = p2;`). 236 → 135. La copie `pe` date de la
   phase 124 ; elle reste nécessaire (sans elle : 580 octets). À relire.
2. **`ssl_read_data`** : forme acceptée versée, 5 octets ; la `near` reste.

## Dépassements

- Variantes écrites à la main : au plus 31 par fonction (`ssl_read_data`) ; balayages : au plus 120 essais par
  fonction (`ssl3_generate_key_block`, `register` par paires). Aucun dépassement.
- `permute.py` : 20 min au plus par fonction (`ssl_read_data`, `ssl2_send_client_master_key`). Aucun dépassement.

## Auto-contrôle

- `tools/run_proofs.sh` sur les 2 fichiers touchés (`dricas_ssl2.c`, `dricas_ssl_io.c`) : 0 échec ; 6 fonctions
  identiques (4 + 2), comme avant. Aucune `@addr` perdue.
- `python3 tools/check_proofs_symbols.py --check` : 0 contradiction.
- Tirage d'étiquettes : les deux fichiers touchés n'ont que 6 `@addr` ; les 6 relues dans la sortie de
  `mw_compare.py` : **6/6 MATCH** (tirage de 20 sans objet).
- `near` remesurées après modification : `ssl2_send_client_master_key` 135, `ssl2_get_server_hello` 4 (inchangée),
  `ssl_read_data` 5 ; en-têtes à jour (écart en tête, ligne « Phase 131 » ajoutée).
- Sens relu : bloc `if (s->state == 11) { … } else return -1;` (mêmes chemins) ; copies `e`, `p2`, `t0`, `u` de même
  valeur, lues aussitôt, aucune lue avant d'être écrite.
- Aucun début de fonction nouveau ; `symbols/` non modifié. Lignes pour `proofs.csv` : aucune.
- Fichiers modifiés : `tests/mwshc/shc/dricas_ssl2.c`, `tests/mwshc/shc/dricas_ssl_io.c`,
  `docs/45-codegen-patterns.md` (P9.1540 à P9.1542 et 3 lignes d'index), `docs/235-near-12-lot4.md`.
