# 213 : unités 106, lot 2 (phase 109, DRICAS)

Le lot reprend les `near` des bibliothèques DRICAS compilées par SHC 5.1r13.

| Mesure | Valeur |
|---|---:|
| `near` du brief | 90 |
| Prouvées dans le brief | 26 |
| Prouvées hors du brief (`waveMail_strncmp`, `wave_difftime`) | 2 |
| Octets prouvés en plus | 3 984 |
| Preuves perdues | 0 |

## 1. Fonctions prouvées

Écart : octets faux sur la taille compilée. « - » : aucun compte à part, la fonction est devenue juste avec une autre.
« Essais » compte les variantes passées par l'outil du lot. Les petits essais à part n'y sont pas.

| Adresse | Fonction | Fichier | Avant | Après | Essais | Forme |
|---|---|---|---:|---:|---:|---|
| 8C230194 | `ssl_malloc` | `dricas_alloc.c` | 30/36 | 0/34 | 27 | P9.913 |
| 8C2301BC | `ssl_init_stub` | `dricas_alloc.c` | 2/14 | 0/12 | - | voisine remise en place (P9.883) |
| 8C230124 | `ssl_bn_sub_words` | `dricas_bn_sub.c` | 45/112 | 0/112 | 10 | P9.910 |
| 8C2332EC | `des_cbc_decrypt` | `dricas_des.c` | 123/148 | 0/144 | 3 | P9.911 |
| 8C233AD8 | `ssl_md5_final` | `dricas_md5.c` | 3/230 | 0/228 | - | voisine remise en place (P9.883) |
| 8C23984C | `waveMail_strncmp` | `dricas_miniwave_str.c` | exacte, `near` | 0/40 | - | déjà exacte, étiquette posée |
| 8C237D14 | `ssl2_compute_mac` | `dricas_ssl2_rec.c` | 7/116 | 0/116 | - | voisine remise en place (P9.883) |
| 8C237D88 | `ssl2_encrypt` | `dricas_ssl2_rec.c` | 8/34 | 0/36 | 6 | P9.908 |
| 8C238006 | `ssl2_decrypt` | `dricas_ssl2_rec.c` | 12/52 | 0/50 | 3 | P9.908 |
| 8C2368D8 | `ssl3_change_read_cipher` | `dricas_ssl3_cipher.c` | 12/90 | 0/90 | 8 | P9.907 |
| 8C236932 | `ssl3_change_write_cipher` | `dricas_ssl3_cipher.c` | 12/130 | 0/130 | - | P9.907 |
| 8C235070 | `ssl3_get_server_key_exchange` | `dricas_ssl3_client.c` | 364/432 | 0/420 | 4 | P9.905 |
| 8C235306 | `ssl3_send_client_key_exchange` | `dricas_ssl3_client.c` | 105/288 | 0/288 | 9 | P9.905 |
| 8C235426 | `ssl3_send_finished` | `dricas_ssl3_client.c` | 5/148 | 0/148 | - | voisine remise en place (P9.883) |
| 8C235DD4 | `ssl_sha1_final_bytes` | `dricas_ssl3_kdf.c` | 13/88 | 0/88 | 4 | P9.912 |
| 8C236C60 | `ssl3_encrypt_stream_record` | `dricas_ssl3_rec.c` | 62/130 | 0/130 | 15 | P9.916 |
| 8C236D54 | `ssl3_encrypt_block_record` | `dricas_ssl3_rec.c` | 113/204 | 0/204 | 7 | P9.916 |
| 8C236E76 | `ssl3_compute_mac` | `dricas_ssl3_rec.c` | 2/132 | 0/132 | 6 | `if`/`else` au lieu du ternaire |
| 8C2373E2 | `ssl3_read_record` | `dricas_ssl3_rec.c` | 2/94 | 0/94 | 1 | voisine remise en place (P9.883) |
| 8C237440 | `ssl3_read_record_raw` | `dricas_ssl3_rec.c` | 94/264 | 0/264 | 6 | P9.914 |
| 8C2375AE | `ssl3_decrypt_stream_record` | `dricas_ssl3_rec.c` | 34/206 | 0/206 | 4 | P9.916 |
| 8C2376DC | `ssl3_decrypt_block_record` | `dricas_ssl3_rec.c` | 50/216 | 0/216 | 17 | P9.916 |
| 8C235570 | `ssl_handshake_init` | `dricas_ssl_setup.c` | 13/190 | 0/190 | - | P9.907 |
| 8C239E70 | `wave_day_of_year` | `dricas_wave_time.c` | 111/130 | 0/128 | 4 | condition bissextile écrite dans la boucle |
| 8C239EF0 | `wave_time_now` | `dricas_wave_time.c` | 4/58 | 0/58 | - | voisine remise en place (P9.883) |
| 8C239F2A | `wave_difftime` | `dricas_wave_time.c` | 53/80 | 0/86 | 6 | P9.915 |
| 8C239F80 | `wave_localtime` | `dricas_wave_time.c` | 113/126 | 0/142 | ~38 | P9.909 |
| 8C23A00E | `wave_gmtime` | `dricas_wave_time.c` | 119/150 | 0/198 | - | P9.909 |

## 2. Fonctions encore proches, retravaillées

| Fonction | Avant | Après | Essais | Ce qui manque |
|---|---:|---:|---:|---|
| `ssl_md5_transform` | 1129/1190 | 1062/1224 | plus de 50 | 4 octets de taille, première boucle |
| `ssl_md5_update` | 4/158 | 2/162 | - | suit `transform` |
| `ssl_send_client_hello` | 400/468 | 372/496 | 50 | registres, place du pool |
| `ssl3_get_server_certificate` | 240/490 | 137/490 | 28 | place du pool, ordre de deux registres |
| `ssl3_get_server_hello` | 132/238 | 137/238 | 34 | pool de `ssl_send_client_hello` |
| `ssl_client_handshake` | 8/376 | 7/376 | - | `bsr` vers les voisines |
| `ssl2_write_record` | 259/308 | 127/312 | 14 | cadre et registres |
| `ssl2_read_record` | 150/250 | 9/252 | 11 | r2 et r3 permutés |
| `ssl2_read_record_raw` | 293/356 | 5/350 | 19 | r2 et r3 permutés |

## 3. Impasses

Aucun gain sur ces fonctions :

| Fonction | Essais | Ce qui manque |
|---|---:|---|
| `ssl3_mac_md5` | 40 | un argument copié de r12 au lieu de r6 |
| `ssl_rc4_encrypt`, `ssl_rc4_decrypt` | 24 et 2 | registre du deuxième appel |
| `ssl_random_digest` | 18 | `&sha` calculé dans r4 puis copié. Un test mort donne 11 octets faux ; non versé |
| `ssl3_mac_sha` | 15 | r5 et r6 échangés |
| `ssl_random_update` | 5 | borne de la boucle descendante |
| `ssl3_send_change_cipher_spec` | 5 | r4 au lieu de r5 |
| `rc4_crypt`, `ssl_dw_add` | 4 chacune | registres |
| `des_encrypt_rounds`, `des_pc2` | 4 chacune | ordre de deux chargements, registre du zéro |
| `ssl3_generate_master_secret` | 3 | adresses gardées en pile |
| `ssl_bn_to_bytes`, `waveMail_strstr_substring` | 3 chacune | un registre |
| `ssl_castore_open` | 2 | r1 et r2 permutés |

Les autres `near` du brief n'ont pas été retentées. C'est le cas de `ssl_heap_alloc`, `ssl_heap_free`, `dricas_ssl2.c`,
`dricas_kanji_code.c`, `dricas_fstream.c`, `dricas_ua.c`, `dricas_x509.c`, `dricas_x509_verify.c`, `dricas_ssl_io.c`,
`dricas_wave_keyword.c` et des autres fonctions `ssl_bn_*`.

## 4. Écarts aux consignes

- **Plafond de 50 dépassé** sur `ssl_md5_transform`. Le compteur dit 50. Il oublie deux compilations en `-lang=cpp`
  et des petits essais répétés.
- **Comptes incomplets** : les compilations de mesure et les petits essais à part ne sont pas comptés.
  Pour `wave_localtime`, environ 38 compilations, petits essais compris.
- **Balayages**, malgré la consigne :
  - `-lang=cpp` essayé deux fois sur les 32 fichiers du brief, sur des copies. Un seul fichier en a profité.
  - Une boucle de 8 options du compilateur sur un petit essai.
- **Variantes générées** : un petit script a écrit une partie des variantes de `ssl_send_client_hello`.
  Elles comptent dans les 50.
- **Modifications par script** : les étiquettes et les commentaires `near` ont été mis à jour par de petits scripts,
  avec un remplacement explicite par fonction.

## 5. Points à vérifier

- `dricas_ssl3_client.c` : `@flags` gagne `-lang=cpp`. Le code est dans un bloc `extern "C"`.
- `ssl_malloc` : expression morte `&size;`, signalée par un commentaire.
- `ssl3_read_record_raw` et `ssl3_get_server_key_exchange` : tests morts à corps vide, signalés.
- `ssl2_encrypt` et `ssl2_decrypt` : `return 0;` inaccessible, signalé.
- `wave_gmtime` : 4 relocations sur 14 vérifiées par l'outil. Les 10 autres visent les deux `tm` statiques locales.
  Relues à la main dans l'image, elles donnent bien 8C51D840 et 8C51D864. Les deux `@sym` sont retirés.
- Preuves fragiles : dans `dricas_ssl2_rec.c`, `dricas_ssl3_rec.c`, `dricas_ssl3_client.c` et `dricas_md5.c`,
  des fonctions dépendent de la taille de `near` voisines (P9.883).
- P9.425 reste écrit « impasse ». P9.907 le résout ; l'ancienne section n'a pas été modifiée.
- `symbols/proofs.csv` n'est pas mis à jour.

## 6. Auto-contrôle

Tirage de 20 fonctions parmi les 28 (graine 2026), recompilées : 20 sur 20 identiques. Les relocations sont
toutes vérifiées pour 19 d'entre elles. L'exception est `wave_gmtime` (4/14).

`run_proofs.sh` : 1 381 fichiers, 0 échec. `check_proofs_symbols.py -v` : 0 contradiction.
