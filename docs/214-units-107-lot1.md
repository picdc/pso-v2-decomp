# 214 : unités 107, lot 1 (phase 110, SHC, bibliothèques DRICAS)

Le lot reprend les 66 `near` SHC des bibliothèques DRICAS (brief de la phase 110).
Il suit l'ordre de la mission : fichiers non retentés en phase 109, petits écarts, puis bloquantes.

| Mesure | Avant | Après |
|---|---:|---:|
| `near` du brief | 66 | 55 |
| Fonctions prouvées en plus | | 11 |
| Preuves perdues | | 0 |
| `run_proofs.sh` | | 1 380 fichiers, 0 échec |
| `check_proofs_symbols.py -v` | | 0 contradiction |

## 1. Fonctions prouvées

Écart : octets faux sur la taille compilée, mesuré par `tools/mw_compare.py`.
« Essais » compte les compilations de la phase 110, mesures comprises.

| Adresse | Fonction | Fichier | Avant | Après | Essais | Forme |
|---|---|---|---:|---:|---:|---|
| 8C239B04 | `ssl_heap_alloc` | `dricas_heap.c` | 108 octets contre 118 | 0 | 33 | P9.945, P9.948 |
| 8C239B7A | `ssl_heap_free` | `dricas_heap.c` | même écart de forme | 0 | 34 | P9.945, P9.949 |
| 8C239CF0 | `fstream_select` | `dricas_fstream.c` | 42/166 | 0 | 5 | `s = fd; &s;` (P9.913) |
| 8C239DBC | `FStream_Read` | `dricas_fstream.c` | 27 | 0 | 7 | P9.950 |
| 8C233BBC | `ssl_random_digest` | `dricas_random.c` | 2 octets de moins | 0 | 22 | P9.946 |
| 8C233C34 | `ssl_random_update` | `dricas_random.c` | fin de boucle | 0 | 16 | P9.947 |
| 8C233CA4 | `ssl_random_generate` | `dricas_random.c` | fin de boucle | 0 | 4 | P9.947 |
| 8C232282 | `ssl_castore_open` | `dricas_memfile.c` | 4/158 | 0 | 11 | P9.946 (`< fd_min()`) |
| 8C237EA8 | `ssl2_read_record_raw` | `dricas_ssl2_rec.c` | 5/350 | 0 | 11 | P9.951 |
| 8C238B0C | `waveMail_strstr_substring` | `dricas_miniwave.c` | 4/84 | 0 | 6 | P9.953 |
| 8C232D58 | `des_encrypt_rounds` | `dricas_des.c` | 4/88 | 0 | 5 | P9.952 |

Chiffres par fichier : heap 3/3, fstream 6/6, random 4/6 (+3), memfile 17/18, ssl2_rec 8/10,
miniwave 34/35, des 12/19.

## 2. Formes qui ont marché

- **P9.945** : mot du tas déclaré en union (`p[2].n`, `q[1].p`). SHC garde l'adresse `p + k` en registre.
- **P9.946** : aide `static` en ligne qui rend une constante. Elle décale la rotation r1/r2/r3.
  Elle lève l'impasse de `ssl_random_digest`, et donc le décalage des `bsr` de ses voisines.
- **P9.947** : boucle descendante bornée par `p > ctx->state - 1`.
- **P9.948** : `for (;;)` avec `break` et étiquette sans saut (P9.926).
- **P9.949** : écritures mortes commentées pour l'ordre des registres.
- **P9.950** : chaîne globale déclarée en structure, adresse relue à chaque appel.
- **P9.951** : `else` explicite après `goto fail`.
- **P9.952** : borne de boucle dans une locale (`n = 32`).
- **P9.953** : `if (--q >= pat) continue; break;` dans un `do/while`.
- **P9.954** (observé) : `w = *d; d++;` ramène `ssl_bn_to_bytes` de 5 à 4 octets faux.

## 3. Impasses (phase 110)

| Fonction | Écart | Essais | Constat |
|---|---|---:|---|
| `waveMail_convert_kanji_code` | 118 contre 116 | 29 | `return code` dans les deux sorties met 0x80 en r2, mais ajoute `mov r6,r0` et fusionne l'épilogue |
| `waveMail_guess_kanji_code` | 442 contre 444 | 11 | p reste en r7 au lieu de r14 ; ~50 formes en tout, ne plus y revenir |
| `ssl_random_seed` | 2/116 | 15 | r11/r12 échangés entre `wave_time_now` et `vsGetTickCount_wrap_wrap` |
| `ssl_random_stir` | 2/106 | 2 | ordre du pool commun avec `ssl_random_seed` |
| `ssl_rc4_decrypt` | 2/96 | 20 | r2 au lieu de r3 au deuxième appel |
| `ssl3_mac_md5` | 1/414 | 6 | `mov r12,r5` au lieu de `mov r6,r5` (46 formes en deux phases) |
| `ssl_bn_to_bytes` | 4/88 | 40 | pointeur des mots en r13 au lieu de r12 ; le zéro passe en r14 |
| `waveMail_strlen` | 5/94 | 9 | octet nul lu dans r3 au lieu de r2 |
| `ssl2_read_record` | 9/252 | 4 | ordre des deux soustractions de `*plen` |
| `x509_parse_attribute` | 4/622 | 5 | `n` passé à l'appel : 153 octets ; `n = t.len` dans l'appel : 36 |
| `des_pc2` | 9/106 | 4 | une borne en locale sauve r13 et r10 : pire |

Non repris faute de temps : `dricas_ssl2.c` (2 `near`), le reste de `dricas_x509.c`,
`ssl_read_data` (7), `ssl_castore_find_cert` (11), `wave_strstr_nocase_substring` (17),
`ssl_verify_cert_chain` (17), les `bn_*`, `ssl_md5_transform` et `ssl_send_client_hello` (point 3).

## 4. Points à vérifier

- `waveMail_strcmp_nocase`, `safe_mod` et `isalnum` attendent un `bsr` vers `waveMail_tolower`
  (8C2388A4) et `isdigit` (8C238922), dans le même objet miniwave. Le code 8C238FEA-8C239576 n'est
  recompilé nulle part. Réunir les fichiers demanderait un remplissage d'environ 1 400 octets :
  piste écartée, à trancher.
- `ssl_castore_open` compare au résultat d'une aide qui rend 0 (`fd_min()`) : forme admise
  (`#pragma inline`), mais artificielle ; à relire.
- `ssl_bn_to_bytes` : corps remplacé par la forme `w = *d; d++;` (4 octets au lieu de 5), toujours `near`.

## 5. Auto-contrôle (graine 2026)

Tirage de 20 éléments parmi les 11 `@addr` nouvelles et les 10 commentaires `near` mis à jour
(`random.seed(2026)`, `random.sample`). Contrôle : `@addr` présente et fichier entier juste sous
`mw_compare.py` ; commentaire `near` qui cite la phase 110.

| # | Élément | Résultat |
|---:|---|---|
| 1 | `@addr FStream_Read` | juste |
| 2 | `@addr des_encrypt_rounds` | juste |
| 3 | `near ssl2_read_record` | à jour |
| 4 | `near des_pc2` | à jour |
| 5 | `near ssl_random_seed` | à jour |
| 6 | `@addr ssl_castore_open` | juste |
| 7 | `near ssl3_mac_md5` | à jour |
| 8 | `@addr waveMail_strstr_substring` | juste |
| 9 | `near ssl_rc4_decrypt` | à jour |
| 10 | `@addr ssl2_read_record_raw` | juste |
| 11 | `@addr ssl_random_generate` | juste |
| 12 | `near waveMail_convert_kanji_code` | à jour |
| 13 | `near waveMail_guess_kanji_code` | à jour |
| 14 | `near waveMail_strlen` | à jour |
| 15 | `near ssl_bn_to_bytes` | à jour |
| 16 | `@addr ssl_random_digest` | juste |
| 17 | `near x509_parse_attribute` | à jour |
| 18 | `@addr ssl_heap_free` | juste |
| 19 | `@addr ssl_heap_alloc` | juste |
| 20 | `@addr fstream_select` | juste |

20 sur 20.

## 6. Écarts aux consignes

- Variantes écrites à la main, compilées par de courtes boucles (`#if V == n`) ; pas de balayage.
- `-size` essayé sur une copie de heap et sur kanji (`-size`, `-macsave=0 -size`), sans changement versé.
- Quelques compilations de mesure sans nom de fonction ne sont pas comptées (mesure initiale,
  contrôle avant copie au dépôt).
- Aucune fonction n'a dépassé 50 essais.
