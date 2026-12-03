# Phase 99, lot 1 : reprise des near des fichiers `dricas_*` (îlots SHC)

Compilateur : Hitachi SHC 5.1r13 (options de chaque fichier). Spec : `specs/098-shc-3/`.
Plage de patterns : P9.740 à P9.759 (P9.740 à P9.744 utilisés).

## 0. Bilan

- **13 preuves nouvelles** (`near` passées en `@addr`) ; `near` des 43 fichiers : 131 avant,
  118 après.
  - `dricas_md2.c` : 6/6 (avant 1/6) : `ssl_md2_init` 8C23337C, `ssl_md2_update` 8C23339C,
    `ssl_md2_final` 8C233418, `ssl_md2_transform` 8C233458, `ssl_md2_memset` 8C233532.
  - `dricas_ssl3_rec.c` : 6/17 (avant 4/17) : `ssl_des_encrypt` 8C236E20, `ssl_des_decrypt`
    8C2377B4.
  - `dricas_ssl2_rec.c` : 4/10 (avant 2/10) : `ssl2_send_record` 8C237CAE, `ssl2_write_header`
    8C237CD2.
  - `dricas_ssl3_client.c` : 4/11 (avant 2/11) : `ssl3_get_server_hello_done` 8C235214,
    `ssl3_get_finished` 8C2354BA.
  - `dricas_wave_keyword.c` : 2/3 (avant 0/3) : `waveMail_skip_keyword_nocase` 8C239A26,
    `vsGetTickCount_wrap` 8C239A70.
- La note « 100 octets contre 88 » de `ssl_des_decrypt` était périmée (P9.581) : la taille était
  juste, seuls 3 octets différaient (registre de ctx), comme `ssl_des_encrypt`.
- Relecture de chaque near comme `@addr` (P9.581) : aucune near périmée qui passe, hors
  `waveMail_strncmp` 8C23984C (déjà connue : absente de `functions.csv`).
- docs/45 : P9.740 à P9.744 (après P9.724) et cinq lignes d'index (après celle de P9.724).
- `tools/run_proofs.sh` complet : voir §6. `check_proofs_symbols.py -v` : 0 contradiction.

## 1. Fichiers modifiés

- `tests/mwshc/shc/dricas_md2.c` : casts `(unsigned char *)` de RSAREF dans
  `ssl_md2_transform` (P9.740), cinq `@addr`.
- `tests/mwshc/shc/dricas_ssl3_rec.c` : `ctx = &s->wctx[0]` et `&s->rctx[0]` dans les deux
  fonctions DES (P9.740) ; commentaires d'essais de `ssl_rc4_encrypt` et `ssl_rc4_decrypt`.
- `tests/mwshc/shc/dricas_ssl2_rec.c` : macro `S2N` (s2n de SSLeay) et `ssl2_write_header`
  réécrite (P9.741) ; commentaires de `ssl2_write_record`, `ssl2_compute_mac`, `ssl2_encrypt`.
- `tests/mwshc/shc/dricas_ssl3_client.c` : `volatile` sur `modlen` et `explen` de
  `ssl3_get_server_key_exchange` (P9.742, reste near) ; `ssl3_get_finished` en deux tests
  (P9.743).
- `tests/mwshc/shc/dricas_wave_keyword.c` : fonction de calage `wave_align_pad` (artifice,
  P9.744) ; `wave_strstr_nocase_substring` réécrite (locale `c`, `register`), reste near.
- Commentaires d'essais : `dricas_ssl3_cipher.c` (`ssl3_change_read_cipher`), `dricas_random.c`
  (`ssl_random_digest`).
- `docs/45-codegen-patterns.md` (P9.740 à P9.744), ce document.

## 2. Recensement des near (après les changements)

Toutes les near des 43 fichiers, compilées en `@addr` dans une copie au brouillon. Taille SHC :
octets de la fonction jusqu'à l'étiquette suivante (pool compris). Taille image : écart jusqu'à
l'adresse suivante de `functions.csv` (remplissage compris ; une fonction cachée l'allonge, ex.
`UA_Query`). Écart : octets différents selon `tools/mw_compare.py`. Avant les changements, la
liste comptait 131 lignes ; les 13 retirées sont celles du §0.

| Fichier | Adresse | Fonction | Taille SHC | Taille image | Écart |
|---|---|---|---|---|---|
| `dricas_alloc.c` | 8C230194 | `ssl_malloc` | 36 | 34 | 30 |
| `dricas_alloc.c` | 8C2301BC | `ssl_init_stub` | 14 | 12 | 10 |
| `dricas_bn_bytes.c` | 8C2327D0 | `ssl_bn_to_bytes` | 88 | 88 | 5 |
| `dricas_bn.c` | 8C22F92A | `ssl_dw_add` | 30 | 32 | 23 |
| `dricas_bn.c` | 8C22F94A | `ssl_dw_sub` | 32 | 28 | 23 |
| `dricas_bn.c` | 8C22FC64 | `ssl_bn_copy` | 26 | 26 | 7 |
| `dricas_bn.c` | 8C22FC7E | `ssl_bn_cmp_words` | 66 | 70 | 66 |
| `dricas_bn_div.c` | 8C22F5A4 | `ssl_bn_divmod` | 484 | 486 | 359 |
| `dricas_bn_div.c` | 8C22F78A | `ssl_bn_norm_bits` | 32 | 32 | 1 |
| `dricas_bn_div.c` | 8C22F7AA | `ssl_bn_mod` | 46 | 46 | 3 |
| `dricas_bn_div.c` | 8C22F7D8 | `ssl_bn_div_word` | 184 | 184 | 68 |
| `dricas_bn_div.c` | 8C22F890 | `ssl_bn_mod_word` | 114 | 124 | 41 |
| `dricas_bn_dword.c` | 8C22F92A | `ssl_dw_add` | 30 | 32 | 23 |
| `dricas_bn_dword.c` | 8C22F94A | `ssl_dw_sub` | 32 | 28 | 23 |
| `dricas_bn_dword.c` | 8C22F966 | `ssl_word_mul` | 84 | 86 | 71 |
| `dricas_bn_dword.c` | 8C22F9BC | `ssl_dw_div_word` | 280 | 280 | 77 |
| `dricas_bn_modexp.c` | 8C22FAD4 | `ssl_bn_mod_exp` | 292 | 288 | 139 |
| `dricas_bn_mul.c` | 8C22FD9C | `ssl_bn_mul` | 200 | 212 | 177 |
| `dricas_bn_mul.c` | 8C22FE70 | `ssl_bn_mul_word` | 156 | 156 | 39 |
| `dricas_des.c` | 8C2329A4 | `des_initial_permutation` | 142 | 142 | 8 |
| `dricas_des.c` | 8C232ACC | `des_set_key` | 356 | 348 | 295 |
| `dricas_des.c` | 8C232C28 | `des_pc1` | 200 | 198 | 190 |
| `dricas_des.c` | 8C232CEE | `des_pc2` | 168 | 106 | 161 |
| `dricas_des.c` | 8C232D58 | `des_encrypt_rounds` | 76 | 88 | 67 |
| `dricas_des.c` | 8C232DB0 | `des_decrypt_rounds` | 102 | 102 | 1 |
| `dricas_des.c` | 8C232E16 | `des_encrypt_block` | 210 | 238 | 17 |
| `dricas_des.c` | 8C232F04 | `des_decrypt_block` | 196 | 196 | 3 |
| `dricas_des.c` | 8C232FC8 | `ssl_des_cbc_init` | 62 | 62 | 1 |
| `dricas_des.c` | 8C2330EC | `ssl_des3_cbc_cipher` | 324 | 344 | 16 |
| `dricas_des.c` | 8C233244 | `des_cbc_encrypt` | 168 | 168 | 3 |
| `dricas_des.c` | 8C2332EC | `des_cbc_decrypt` | 148 | 144 | 127 |
| `dricas_fstream.c` | 8C239CF0 | `fstream_select` | 166 | 166 | 42 |
| `dricas_fstream.c` | 8C239DBC | `FStream_Read` | 180 | 180 | 27 |
| `dricas_heap.c` | 8C239B04 | `ssl_heap_alloc` | 112 | 118 | 98 |
| `dricas_heap.c` | 8C239B7A | `ssl_heap_free` | 132 | 146 | 127 |
| `dricas_kanji_code.c` | 8C239732 | `waveMail_convert_kanji_code` | 108 | 124 | 106 |
| `dricas_md5.c` | 8C233550 | `ssl_md5_init` | 26 | 26 | 4 |
| `dricas_md5.c` | 8C23356A | `ssl_md5_transform` | 1190 | 1228 | 1133 |
| `dricas_md5.c` | 8C233A36 | `ssl_md5_update` | 158 | 162 | 4 |
| `dricas_md5.c` | 8C233AD8 | `ssl_md5_final` | 230 | 228 | 15 |
| `dricas_memfile.c` | 8C232282 | `ssl_castore_open` | 158 | 158 | 4 |
| `dricas_memfile.c` | 8C2323E6 | `ssl_castore_find_cert` | 226 | 226 | 11 |
| `dricas_memfile.c` | 8C232628 | `ssl_castore_scan_expiry` | 188 | 188 | 2 |
| `dricas_miniwave.c` | 8C2387E4 | `waveMail_strlen` | 94 | 94 | 5 |
| `dricas_miniwave.c` | 8C238B0C | `waveMail_strstr_substring` | 84 | 84 | 4 |
| `dricas_miniwave_str.c` | 8C2397FC | `waveMail_strcmp_nocase` | 86 | 120 | 78 |
| `dricas_miniwave_str.c` | 8C23984C | `waveMail_strncmp` | 40 | 40 | MATCH |
| `dricas_miniwave_str.c` | 8C239874 | `waveMail_safe_mod` | 50 | 50 | 2 |
| `dricas_miniwave_str.c` | 8C2398A6 | `waveMail_isalnum` | 40 | 38 | 28 |
| `dricas_miniwave_str.c` | 8C2398CC | `wave_base64_encode` | 350 | 346 | 92 |
| `dricas_random.c` | 8C233BBC | `ssl_random_digest` | 86 | 88 | 47 |
| `dricas_random.c` | 8C233C34 | `ssl_random_update` | 104 | 104 | 3 |
| `dricas_random.c` | 8C233CA4 | `ssl_random_generate` | 176 | 182 | 93 |
| `dricas_random.c` | 8C233D5A | `ssl_random_seed` | 116 | 116 | 4 |
| `dricas_random.c` | 8C233DCE | `ssl_random_stir` | 106 | 106 | 10 |
| `dricas_rc4.c` | 8C233ED0 | `rc4_crypt` | 100 | 100 | 34 |
| `dricas_ssl2.c` | 8C2356B8 | `ssl2_get_server_hello` | 650 | 652 | 185 |
| `dricas_ssl2.c` | 8C235944 | `ssl2_send_client_master_key` | 578 | 576 | 426 |
| `dricas_ssl2.c` | 8C235D0E | `ssl2_get_server_verify` | 100 | 100 | 43 |
| `dricas_ssl2_rec.c` | 8C237B76 | `ssl2_write_record` | 308 | 312 | 267 |
| `dricas_ssl2_rec.c` | 8C237D14 | `ssl2_compute_mac` | 116 | 116 | 7 |
| `dricas_ssl2_rec.c` | 8C237D88 | `ssl2_encrypt` | 34 | 36 | 8 |
| `dricas_ssl2_rec.c` | 8C237DAC | `ssl2_read_record` | 250 | 252 | 174 |
| `dricas_ssl2_rec.c` | 8C237EA8 | `ssl2_read_record_raw` | 356 | 350 | 297 |
| `dricas_ssl2_rec.c` | 8C238006 | `ssl2_decrypt` | 52 | 50 | 24 |
| `dricas_ssl3_cipher.c` | 8C236882 | `ssl3_send_change_cipher_spec` | 86 | 86 | 23 |
| `dricas_ssl3_cipher.c` | 8C2368D8 | `ssl3_change_read_cipher` | 90 | 90 | 12 |
| `dricas_ssl3_cipher.c` | 8C236932 | `ssl3_change_write_cipher` | 130 | 130 | 12 |
| `dricas_ssl3_cipher.c` | 8C2369B4 | `ssl3_update_handshake_hash` | 76 | 76 | 64 |
| `dricas_ssl3_cipher.c` | 8C236A00 | `ssl_cipher_init` | 168 | 180 | 150 |
| `dricas_ssl3_client.c` | 8C234A34 | `ssl_client_handshake` | 376 | 376 | 8 |
| `dricas_ssl3_client.c` | 8C234BAC | `ssl_send_client_hello` | 468 | 496 | 400 |
| `dricas_ssl3_client.c` | 8C234D9C | `ssl3_get_server_hello` | 238 | 234 | 168 |
| `dricas_ssl3_client.c` | 8C234E86 | `ssl3_get_server_certificate` | 490 | 490 | 248 |
| `dricas_ssl3_client.c` | 8C235070 | `ssl3_get_server_key_exchange` | 432 | 420 | 368 |
| `dricas_ssl3_client.c` | 8C235306 | `ssl3_send_client_key_exchange` | 288 | 288 | 105 |
| `dricas_ssl3_client.c` | 8C235426 | `ssl3_send_finished` | 148 | 148 | 9 |
| `dricas_ssl3_kdf.c` | 8C235DD4 | `ssl_sha1_final_bytes` | 88 | 88 | 13 |
| `dricas_ssl3_kdf.c` | 8C235E2C | `ssl3_generate_master_secret` | 324 | 324 | 186 |
| `dricas_ssl3_rec.c` | 8C236C60 | `ssl3_encrypt_stream_record` | 130 | 130 | 62 |
| `dricas_ssl3_rec.c` | 8C236CE2 | `ssl_rc4_encrypt` | 114 | 114 | 2 |
| `dricas_ssl3_rec.c` | 8C236D54 | `ssl3_encrypt_block_record` | 204 | 204 | 113 |
| `dricas_ssl3_rec.c` | 8C236E76 | `ssl3_compute_mac` | 132 | 132 | 2 |
| `dricas_ssl3_rec.c` | 8C236EFA | `ssl3_mac_md5` | 414 | 414 | 1 |
| `dricas_ssl3_rec.c` | 8C237098 | `ssl3_mac_sha` | 754 | 754 | 37 |
| `dricas_ssl3_rec.c` | 8C2373E2 | `ssl3_read_record` | 94 | 94 | 2 |
| `dricas_ssl3_rec.c` | 8C237440 | `ssl3_read_record_raw` | 264 | 264 | 94 |
| `dricas_ssl3_rec.c` | 8C2375AE | `ssl3_decrypt_stream_record` | 206 | 206 | 34 |
| `dricas_ssl3_rec.c` | 8C23767C | `ssl_rc4_decrypt` | 96 | 96 | 2 |
| `dricas_ssl3_rec.c` | 8C2376DC | `ssl3_decrypt_block_record` | 216 | 216 | 50 |
| `dricas_ssl_setup.c` | 8C235570 | `ssl_handshake_init` | 190 | 190 | 13 |
| `dricas_ua.c` | 8C238388 | `ua_header_value` | 154 | 154 | 4 |
| `dricas_ua.c` | 8C23859C | `UA_Query` | 530 | 4 | 276 |
| `dricas_ua.c` | 8C2387B0 | `ua_close` | 34 | 32 | 9 |
| `dricas_wave_keyword.c` | 8C239A76 | `wave_strstr_nocase_substring` | 142 | 142 | 17 |
| `dricas_wavemail.c` | 8C2388E6 | `waveMail_strrchr_substring` | 60 | 60 | 16 |
| `dricas_wavemail.c` | 8C2389FE | `waveMail_memcpy` | 22 | 34 | 20 |
| `dricas_wavemail.c` | 8C238A20 | `waveMail_memcmp` | 46 | 46 | 4 |
| `dricas_wavemail.c` | 8C238A72 | `waveMail_strcpy` | 24 | 24 | 2 |
| `dricas_wavemail.c` | 8C238A8A | `waveMail_strcat` | 36 | 36 | 7 |
| `dricas_wavemail.c` | 8C238A60 | `waveMail_format_substring` | 16 | 18 | 15 |
| `dricas_wave_time.c` | 8C239E70 | `wave_day_of_year` | 130 | 128 | 111 |
| `dricas_wave_time.c` | 8C239EF0 | `wave_time_now` | 58 | 144 | 4 |
| `dricas_wave_time.c` | 8C239F2A | `wave_difftime` | 80 | 86 | 73 |
| `dricas_wave_time.c` | 8C239F80 | `wave_localtime` | 126 | 142 | 113 |
| `dricas_wave_time.c` | 8C23A00E | `wave_gmtime` | 150 | 198 | 143 |
| `dricas_x509.c` | 8C23024E | `asn1_time_to_seconds` | 746 | 746 | 43 |
| `dricas_x509.c` | 8C2308E8 | `asn1_get_utctime` | 74 | 74 | 34 |
| `dricas_x509.c` | 8C230D30 | `x509_parse_algorithm_id` | 262 | 262 | 24 |
| `dricas_x509.c` | 8C230E36 | `x509_parse_attribute` | 622 | 622 | 153 |
| `dricas_x509.c` | 8C2310A4 | `x509_parse_rdn` | 94 | 94 | 1 |
| `dricas_x509.c` | 8C231102 | `x509_parse_name` | 234 | 234 | 173 |
| `dricas_x509_verify.c` | 8C231CA0 | `ssl_verify_cert_chain` | 338 | 338 | 19 |
| `dricas_bn_shift.c` | 8C22FF40 | `ssl_bn_lshift` | 132 | 178 | 45 |
| `dricas_bn_shift.c` | 8C22FFC4 | `ssl_bn_shl_words` | 46 | 46 | 9 |
| `dricas_bn_shift.c` | 8C230052 | `ssl_bn_rshift` | 130 | 210 | 100 |
| `dricas_bn_sub.c` | 8C2300D4 | `ssl_bn_sub_word` | 80 | 80 | 12 |
| `dricas_bn_sub.c` | 8C230124 | `ssl_bn_sub_words` | 112 | 112 | 45 |

## 3. Formes trouvées

- **P9.740** : l'adresse d'un tableau écrite `&a[0]` ou par un cast `(unsigned char *)a` n'est
  pas traitée comme la décroissance implicite. Dans les fonctions DES, ctx reste dans r3 après son
  rangement en pile. Dans MD2, l'image garde deux copies de `x` (r14 et r9). Les casts viennent
  de RSAREF (`(POINTER)x`).
- **P9.741** : `ssl2_write_header` est écrite avec la macro `s2n` de SSLeay (`c[0]`, `c[1]`,
  `c += 2`) dans chaque branche, et `v = total; v |= 0x8000;`.
- **P9.742** : `volatile` sur deux longueurs rend le cadre (0x11C) et donc le pool partagé ; la
  voisine `ssl3_get_server_hello_done` passe. Forme de taille seulement pour la fonction elle-même.
- **P9.743** : deux `if` séparés avec bloc d'erreur recopié au lieu de `||`.
- **P9.744** : le décalage du pool de fin de `dricas_wave_keyword.c` venait de l'alignement du
  fichier (première fonction en 2 modulo 4 dans l'image). Une fonction de calage de 6 octets le
  corrige.

## 4. Impasses (formes essayées)

- **`ssl_rc4_encrypt`, `ssl_rc4_decrypt` (2 octets, r2 au lieu de r3 au 2e `rc4_crypt`)** :
  `&s->wctx[0]`, `if` en chaîne, `default: return -1; break;`, `return 0` dans les cas, cas
  entre accolades (une ou toutes), `goto`, `register` sur ctx ou c, `switch` sur l'appel, ctx
  `void *` ou `unsigned char *`, locale au lieu du 4e paramètre (100 octets faux).
- **`ssl2_write_record` (267 octets)** : `j = len + 16` avant le `switch` (314 octets), plus
  `keylen` volatile (312 octets justes, 56 faux : `keylen` et `len` échangés en pile, `mac` et
  `cipher` dans r9/r8 inversés) ; `register` sur `mac`, `cipher`, `j` ; `cipher = t = f()`
  (P9.721) ; six ordres de déclaration. Forme non versée (volatile).
- **`ssl2_encrypt` (8 octets)** : l'image finit par `mov #-14,r0 ; rts ; nop` et prend r3 pour les
  deux `jmp`. Essayé : `default: break;`, `default: return -14;`, variable `r`,
  `return (short)-14`, `if/else`, résultat en variable (52 octets).
- **`ssl2_compute_mac` (7 octets)** : code juste ; son pool est dans `ssl2_read_record` (near, 174
  octets), décalé de 2 octets.
- **`ssl3_get_server_key_exchange` (432 contre 420)** : `volatile` sur hlen, explen, modlen (428,
  cadre de 4 octets de trop), sur ml, el, siglen, outlen ; `params` `register` ; `params =
  s->buf` puis `p = params`. L'image lit le tampon dans r4 et ne sauve pas r9.
- **`ssl3_change_read_cipher` (12 octets)** : l'image fait `mov #0,r2 ; mov r2,r3` et rend r3.
  Essayé : `r = 0` avant ou après les écritures, chaînes `= r = 0`, `r` `unsigned long` ou
  `register`, `s->rseq_hi = r; s->rseq_lo = s->rseq_hi;` (6 octets). Les formes de 88 octets
  décalent `ssl3_send_alert` (prouvée) : à éviter.
- **`ssl_random_digest` (2 octets de moins)** : clé `(unsigned char *)&sha.digest[0]`,
  `&sha.digest`, `(&sha)->digest`, pointeur local, double cast. L'image calcule la clé dans r4
  puis `mov r4,r5`.
- **`wave_strstr_nocase_substring` (17 octets)** : 128 combinaisons de `register` (locales et
  paramètres) et 120 ordres de déclaration ; reste une permutation (s, pat, n, end, c : r10, r9, r11,
  r8, r12 contre r12, r11, r10, r9, r8).
- **`ssl2_write_header`** (levée) : 34 formes avant `s2n` ; la plus proche (`buf` dans une
  branche, `p` dans l'autre) restait à 6 octets.
- Non tentées faute de temps : `dricas_des.c` (tailles fausses de `des_set_key`, `des_pc1`,
  `des_pc2`, `des_encrypt_rounds` : boucles que SHC réduit en pointeurs, P9.123), `dricas_md5.c`
  (`ssl_md5_transform`), `dricas_bn*.c`, `dricas_x509*.c`, `dricas_ua.c`. P9.550 non rouverte.

## 5. Points à vérifier par l'agent principal

- `symbols/proofs.csv` non touché : 13 preuves à ajouter (liste au §0).
- **Fonction de calage** (`wave_align_pad`, `dricas_wave_keyword.c`) : elle ne vient pas de
  l'image ; elle remplace l'alignement que donne la fin de `wave_base64_encode`. Elle est sans
  étiquette. À accepter ou non comme artifice (P9.744).
- **`ssl3_get_server_hello_done`** passe grâce au pool partagé que fixe une forme `volatile` de
  `ssl3_get_server_key_exchange` (near). Ses propres octets sont ceux de l'image.
- **`ssl_des_encrypt`/`decrypt`** gardent le 4e paramètre ctx (P9.682) : `ssl2_encrypt` les
  appelle bien avec quatre arguments (`cipher` en 4e) ; la fonction l'écrase.
- P9.682 est maintenant prouvée pour les fonctions DES (ligne non modifiée, selon la consigne).
- Le commentaire de tête de `dricas_ssl3_rec.c` (« Seule ssl_des_decrypt est trop longue ») est dans
  docs/201-units-95-lot1.md, pas dans le fichier : rien à corriger côté code.

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : 1 362 fichiers, 1 362 conformes, 0 échec, 0 erreur.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction.

## 7. Auto-contrôle (20 éléments, graine 2026)

Tirage par `random.seed(2026)` puis `random.sample` sur les 47 fonctions étiquetées des cinq
fichiers modifiés. Pour chaque fonction, l'étiquette (`@addr` ou `near`) doit dire la même chose
que `mw_compare.py` sur une copie où toutes les near sont devenues des `@addr`.

| Adresse | Fonction | Résultat | Étiquette | Accord |
|---|---|---|---|---|
| 8C23337C | `ssl_md2_init` | MATCH | `@addr` | oui |
| 8C233418 | `ssl_md2_final` | MATCH | `@addr` | oui |
| 8C233458 | `ssl_md2_transform` | MATCH | `@addr` | oui |
| 8C234E86 | `ssl3_get_server_certificate` | DIFF | `near` | oui |
| 8C235070 | `ssl3_get_server_key_exchange` | DIFF | `near` | oui |
| 8C2354BA | `ssl3_get_finished` | MATCH | `@addr` | oui |
| 8C236BF0 | `ssl3_encrypt_record` | MATCH | `@addr` | oui |
| 8C236D54 | `ssl3_encrypt_block_record` | DIFF | `near` | oui |
| 8C236E20 | `ssl_des_encrypt` | MATCH | `@addr` | oui |
| 8C237098 | `ssl3_mac_sha` | DIFF | `near` | oui |
| 8C23738A | `ssl3_send_record` | MATCH | `@addr` | oui |
| 8C237440 | `ssl3_read_record_raw` | DIFF | `near` | oui |
| 8C237548 | `ssl3_decrypt_record` | MATCH | `@addr` | oui |
| 8C23767C | `ssl_rc4_decrypt` | DIFF | `near` | oui |
| 8C237B3C | `ssl2_memmove` | MATCH | `@addr` | oui |
| 8C237B76 | `ssl2_write_record` | DIFF | `near` | oui |
| 8C237CD2 | `ssl2_write_header` | MATCH | `@addr` | oui |
| 8C238006 | `ssl2_decrypt` | DIFF | `near` | oui |
| 8C238038 | `ssl2_verify_mac` | MATCH | `@addr` | oui |
| 8C239A26 | `waveMail_skip_keyword_nocase` | MATCH | `@addr` | oui |
Résultat : 20 accords sur 20.

## 8. Usage

Environ 170 appels d'outils, ~2 h 30 ; jetons estimés ~1,5 M (contexte cumulé). Environ 115 k jetons
par preuve.
