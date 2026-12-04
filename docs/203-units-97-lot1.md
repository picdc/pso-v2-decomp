# Phase 100, lot 1 : reprise des near des fichiers `dricas_*` (îlots SHC, suite)

Compilateur : Hitachi SHC 5.1r13 (options de chaque fichier). Spec : `specs/099-shc-4/`.
Plage de patterns : P9.800 à P9.819 (P9.800 à P9.804 utilisés).

## 0. Bilan

- **7 near passées en `@addr`**, dont 5 preuves nouvelles et 2 secondes preuves :
  - `dricas_x509.c` : 22/26 (avant 20/26) : `x509_parse_rdn` 8C2310A4, `x509_parse_name` 8C231102.
  - `dricas_ua.c` : 17/18 (avant 15/18) : `ua_header_value` 8C238388, `ua_close` 8C2387B0.
  - `dricas_des.c` : 5/16 étiquetées (avant 4) : `des_initial_permutation` 8C2329A4.
  - `dricas_bn.c` : 9/11 (avant 7/11) : `ssl_bn_copy` 8C22FC64 et `ssl_bn_cmp_words` 8C22FC7E.
    Elles étaient déjà prouvées dans `dricas_bn_base.c` : forme recopiée, aucune adresse nouvelle.
- `near` des 43 fichiers (lignes `// near ADDR nom`) : 116 avant, 109 après.
- Écarts réduits (restent near) : `des_pc2` 161 → 47 octets (taille du code juste), `des_pc1`
  190 → 127, `UA_Query` 276 → 194 (taille juste), `ssl_verify_cert_chain` 19 → 17.
- Relecture de chaque near comme `@addr` (P9.581) : aucune near périmée hors `waveMail_strncmp`
  8C23984C (déjà connue : absente de `functions.csv`).
- docs/45 : P9.800 à P9.804 (après P9.785) et cinq lignes d'index (après celle de P9.785).
- `tools/run_proofs.sh` : 0 échec ; `check_proofs_symbols.py -v` : 0 contradiction (§6).

## 1. Fichiers modifiés

- `tests/mwshc/shc/dricas_x509.c` : `x509_parse_name` (`if ((r = f()) != 0)` dans les tests,
  `if (rem - 1 == 0)` P9.800, test 0x107 imbriqué P9.801) ; deux `@addr` ; commentaires de
  `asn1_get_utctime` et `x509_parse_algorithm_id`.
- `tests/mwshc/shc/dricas_ua.c` : `else if` après le `return -1` de `ua_header_value` (P9.620) ;
  retour ternaire de `UA_Query` (P9.804, taille seulement) ; deux `@addr`.
- `tests/mwshc/shc/dricas_des.c` : `register` sur t de `des_initial_permutation` (P9.802) ;
  `des_pc2` (P9.803), `des_pc1` (appels avant les écritures), `des_encrypt_rounds` (i += 2) :
  formes plus proches, restent near ; commentaires de `des_set_key`.
- `tests/mwshc/shc/dricas_bn.c` : formes de `dricas_bn_base.c` pour `ssl_bn_copy` et
  `ssl_bn_cmp_words`.
- `tests/mwshc/shc/dricas_x509_verify.c` : `default: break;` dans les quatre `switch` (P9.723).
- Commentaires d'essais : `dricas_random.c`, `dricas_bn_bytes.c`, `dricas_bn_dword.c`.
- `docs/45-codegen-patterns.md` (P9.800 à P9.804), ce document.

## 2. Recensement des near (après les changements)

Toutes les near des 43 fichiers, compilées en `@addr` dans une copie au brouillon. Taille SHC :
octets jusqu'à l'étiquette suivante (pool compris). Octets différents : `tools/mw_compare.py`.

| Fichier | Adresse | Fonction | Taille SHC | Octets différents |
|---|---|---|---|---|
| `dricas_alloc.c` | 8C230194 | `ssl_malloc` | 36 | 30 |
| `dricas_alloc.c` | 8C2301BC | `ssl_init_stub` | 14 | 10 |
| `dricas_bn.c` | 8C22F92A | `ssl_dw_add` | 30 | 23 |
| `dricas_bn.c` | 8C22F94A | `ssl_dw_sub` | 32 | 23 |
| `dricas_bn_bytes.c` | 8C2327D0 | `ssl_bn_to_bytes` | 88 | 5 |
| `dricas_bn_div.c` | 8C22F5A4 | `ssl_bn_divmod` | 484 | 359 |
| `dricas_bn_div.c` | 8C22F78A | `ssl_bn_norm_bits` | 32 | 1 |
| `dricas_bn_div.c` | 8C22F7AA | `ssl_bn_mod` | 46 | 3 |
| `dricas_bn_div.c` | 8C22F7D8 | `ssl_bn_div_word` | 184 | 68 |
| `dricas_bn_div.c` | 8C22F890 | `ssl_bn_mod_word` | 114 | 41 |
| `dricas_bn_dword.c` | 8C22F92A | `ssl_dw_add` | 30 | 23 |
| `dricas_bn_dword.c` | 8C22F94A | `ssl_dw_sub` | 32 | 23 |
| `dricas_bn_dword.c` | 8C22F966 | `ssl_word_mul` | 84 | 71 |
| `dricas_bn_dword.c` | 8C22F9BC | `ssl_dw_div_word` | 280 | 77 |
| `dricas_bn_modexp.c` | 8C22FAD4 | `ssl_bn_mod_exp` | 292 | 139 |
| `dricas_bn_mul.c` | 8C22FD9C | `ssl_bn_mul` | 200 | 177 |
| `dricas_bn_mul.c` | 8C22FE70 | `ssl_bn_mul_word` | 156 | 39 |
| `dricas_bn_shift.c` | 8C22FF40 | `ssl_bn_lshift` | 132 | 45 |
| `dricas_bn_shift.c` | 8C230052 | `ssl_bn_rshift` | 130 | 100 |
| `dricas_bn_sub.c` | 8C230124 | `ssl_bn_sub_words` | 112 | 45 |
| `dricas_des.c` | 8C232ACC | `des_set_key` | 356 | 295 |
| `dricas_des.c` | 8C232C28 | `des_pc1` | 200 | 127 |
| `dricas_des.c` | 8C232CEE | `des_pc2` | 144 | 47 |
| `dricas_des.c` | 8C232D58 | `des_encrypt_rounds` | 76 | 67 |
| `dricas_des.c` | 8C232DB0 | `des_decrypt_rounds` | 102 | 1 |
| `dricas_des.c` | 8C232E16 | `des_encrypt_block` | 210 | 17 |
| `dricas_des.c` | 8C232F04 | `des_decrypt_block` | 196 | 3 |
| `dricas_des.c` | 8C232FC8 | `ssl_des_cbc_init` | 62 | 1 |
| `dricas_des.c` | 8C2330EC | `ssl_des3_cbc_cipher` | 324 | 16 |
| `dricas_des.c` | 8C233244 | `des_cbc_encrypt` | 168 | 3 |
| `dricas_des.c` | 8C2332EC | `des_cbc_decrypt` | 148 | 127 |
| `dricas_fstream.c` | 8C239CF0 | `fstream_select` | 166 | 42 |
| `dricas_fstream.c` | 8C239DBC | `FStream_Read` | 180 | 27 |
| `dricas_heap.c` | 8C239B04 | `ssl_heap_alloc` | 112 | 98 |
| `dricas_heap.c` | 8C239B7A | `ssl_heap_free` | 132 | 127 |
| `dricas_kanji_code.c` | 8C239732 | `waveMail_convert_kanji_code` | 108 | 106 |
| `dricas_md5.c` | 8C233550 | `ssl_md5_init` | 26 | 4 |
| `dricas_md5.c` | 8C23356A | `ssl_md5_transform` | 1190 | 1133 |
| `dricas_md5.c` | 8C233A36 | `ssl_md5_update` | 158 | 4 |
| `dricas_md5.c` | 8C233AD8 | `ssl_md5_final` | 230 | 15 |
| `dricas_memfile.c` | 8C232282 | `ssl_castore_open` | 158 | 4 |
| `dricas_memfile.c` | 8C2323E6 | `ssl_castore_find_cert` | 226 | 11 |
| `dricas_memfile.c` | 8C232628 | `ssl_castore_scan_expiry` | 188 | 2 |
| `dricas_miniwave.c` | 8C2387E4 | `waveMail_strlen` | 94 | 5 |
| `dricas_miniwave.c` | 8C238B0C | `waveMail_strstr_substring` | 84 | 4 |
| `dricas_miniwave_str.c` | 8C2397FC | `waveMail_strcmp_nocase` | 86 | 78 |
| `dricas_miniwave_str.c` | 8C23984C | `waveMail_strncmp` | 40 | MATCH |
| `dricas_miniwave_str.c` | 8C239874 | `waveMail_safe_mod` | 50 | 2 |
| `dricas_miniwave_str.c` | 8C2398A6 | `waveMail_isalnum` | 40 | 28 |
| `dricas_miniwave_str.c` | 8C2398CC | `wave_base64_encode` | 350 | 92 |
| `dricas_random.c` | 8C233BBC | `ssl_random_digest` | 86 | 47 |
| `dricas_random.c` | 8C233C34 | `ssl_random_update` | 104 | 3 |
| `dricas_random.c` | 8C233CA4 | `ssl_random_generate` | 176 | 93 |
| `dricas_random.c` | 8C233D5A | `ssl_random_seed` | 116 | 4 |
| `dricas_random.c` | 8C233DCE | `ssl_random_stir` | 106 | 10 |
| `dricas_rc4.c` | 8C233ED0 | `rc4_crypt` | 100 | 34 |
| `dricas_ssl2.c` | 8C2356B8 | `ssl2_get_server_hello` | 650 | 185 |
| `dricas_ssl2.c` | 8C235944 | `ssl2_send_client_master_key` | 578 | 426 |
| `dricas_ssl2.c` | 8C235D0E | `ssl2_get_server_verify` | 100 | 43 |
| `dricas_ssl2_rec.c` | 8C237B76 | `ssl2_write_record` | 308 | 267 |
| `dricas_ssl2_rec.c` | 8C237D14 | `ssl2_compute_mac` | 116 | 7 |
| `dricas_ssl2_rec.c` | 8C237D88 | `ssl2_encrypt` | 34 | 8 |
| `dricas_ssl2_rec.c` | 8C237DAC | `ssl2_read_record` | 250 | 174 |
| `dricas_ssl2_rec.c` | 8C237EA8 | `ssl2_read_record_raw` | 356 | 297 |
| `dricas_ssl2_rec.c` | 8C238006 | `ssl2_decrypt` | 52 | 24 |
| `dricas_ssl3_cipher.c` | 8C236882 | `ssl3_send_change_cipher_spec` | 86 | 23 |
| `dricas_ssl3_cipher.c` | 8C2368D8 | `ssl3_change_read_cipher` | 90 | 12 |
| `dricas_ssl3_cipher.c` | 8C236932 | `ssl3_change_write_cipher` | 130 | 12 |
| `dricas_ssl3_cipher.c` | 8C2369B4 | `ssl3_update_handshake_hash` | 76 | 64 |
| `dricas_ssl3_cipher.c` | 8C236A00 | `ssl_cipher_init` | 168 | 150 |
| `dricas_ssl3_client.c` | 8C234A34 | `ssl_client_handshake` | 376 | 8 |
| `dricas_ssl3_client.c` | 8C234BAC | `ssl_send_client_hello` | 468 | 400 |
| `dricas_ssl3_client.c` | 8C234D9C | `ssl3_get_server_hello` | 238 | 168 |
| `dricas_ssl3_client.c` | 8C234E86 | `ssl3_get_server_certificate` | 490 | 248 |
| `dricas_ssl3_client.c` | 8C235070 | `ssl3_get_server_key_exchange` | 432 | 368 |
| `dricas_ssl3_client.c` | 8C235306 | `ssl3_send_client_key_exchange` | 288 | 105 |
| `dricas_ssl3_client.c` | 8C235426 | `ssl3_send_finished` | 148 | 9 |
| `dricas_ssl3_kdf.c` | 8C235DD4 | `ssl_sha1_final_bytes` | 88 | 13 |
| `dricas_ssl3_kdf.c` | 8C235E2C | `ssl3_generate_master_secret` | 324 | 186 |
| `dricas_ssl3_rec.c` | 8C236C60 | `ssl3_encrypt_stream_record` | 130 | 62 |
| `dricas_ssl3_rec.c` | 8C236CE2 | `ssl_rc4_encrypt` | 114 | 2 |
| `dricas_ssl3_rec.c` | 8C236D54 | `ssl3_encrypt_block_record` | 204 | 113 |
| `dricas_ssl3_rec.c` | 8C236E76 | `ssl3_compute_mac` | 132 | 2 |
| `dricas_ssl3_rec.c` | 8C236EFA | `ssl3_mac_md5` | 414 | 1 |
| `dricas_ssl3_rec.c` | 8C237098 | `ssl3_mac_sha` | 754 | 37 |
| `dricas_ssl3_rec.c` | 8C2373E2 | `ssl3_read_record` | 94 | 2 |
| `dricas_ssl3_rec.c` | 8C237440 | `ssl3_read_record_raw` | 264 | 94 |
| `dricas_ssl3_rec.c` | 8C2375AE | `ssl3_decrypt_stream_record` | 206 | 34 |
| `dricas_ssl3_rec.c` | 8C23767C | `ssl_rc4_decrypt` | 96 | 2 |
| `dricas_ssl3_rec.c` | 8C2376DC | `ssl3_decrypt_block_record` | 216 | 50 |
| `dricas_ssl_setup.c` | 8C235570 | `ssl_handshake_init` | 190 | 13 |
| `dricas_ua.c` | 8C23859C | `UA_Query` | 532 | 172 |
| `dricas_wave_keyword.c` | 8C239A76 | `wave_strstr_nocase_substring` | 142 | 17 |
| `dricas_wave_time.c` | 8C239E70 | `wave_day_of_year` | 130 | 111 |
| `dricas_wave_time.c` | 8C239EF0 | `wave_time_now` | 58 | 4 |
| `dricas_wave_time.c` | 8C239F2A | `wave_difftime` | 80 | 73 |
| `dricas_wave_time.c` | 8C239F80 | `wave_localtime` | 126 | 113 |
| `dricas_wave_time.c` | 8C23A00E | `wave_gmtime` | 150 | 143 |
| `dricas_wavemail.c` | 8C2388E6 | `waveMail_strrchr_substring` | 60 | 16 |
| `dricas_wavemail.c` | 8C2389FE | `waveMail_memcpy` | 22 | 20 |
| `dricas_wavemail.c` | 8C238A20 | `waveMail_memcmp` | 46 | 4 |
| `dricas_wavemail.c` | 8C238A72 | `waveMail_strcpy` | 24 | 2 |
| `dricas_wavemail.c` | 8C238A8A | `waveMail_strcat` | 36 | 7 |
| `dricas_wavemail.c` | 8C238A60 | `waveMail_format_substring` | 16 | 15 |
| `dricas_x509.c` | 8C23024E | `asn1_time_to_seconds` | 746 | 43 |
| `dricas_x509.c` | 8C2308E8 | `asn1_get_utctime` | 74 | 34 |
| `dricas_x509.c` | 8C230D30 | `x509_parse_algorithm_id` | 262 | 24 |
| `dricas_x509.c` | 8C230E36 | `x509_parse_attribute` | 622 | 153 |
| `dricas_x509_verify.c` | 8C231CA0 | `ssl_verify_cert_chain` | 338 | 17 |

## 3. Formes trouvées

- **P9.800** : `if (rem - 1 == 0)` donne `dt r3` (valeur jetée) ; `rem == 1` donne `cmp/eq #1`.
- **P9.801** : deux `if` imbriqués au lieu de `&&` changent le registre de la constante du second
  test (r4 au lieu de r2). Pendant de P9.743.
- **P9.802** : `register` sur la temporaire t remet les deux pointeurs de sortie dans l'ordre des
  emplacements de pile de l'image.
- **P9.803** (observé) : l'affectation dans le test `if ((t = tab[i]) <= 28)` ne sort que 28 de la
  boucle, comme l'image ; la forme en deux instructions sort aussi 56.
- **P9.804** : retour ternaire de `UA_Query` : taille de l'image (532), `ua_close` passe.
- Formes connues appliquées : P9.620 (`ua_header_value`), P9.602 (`register`), P9.723
  (`ssl_verify_cert_chain`, partiel), P9.623 (voisine replacée).

## 4. Impasses (formes essayées)

- **`des_encrypt_rounds`** (P9.123) : boucle de l'image (i += 2 jusqu'à 32, `ks[i]`, `ks[i + 1]`)
  réduite quand même en pointeur ; casts `(unsigned)`, `1u`, `i <= 30`, `i != 32`, `32 > i`,
  types char, short, long, unsigned ; options `-size`, `-nospeed`, `-optimize=0` ; versions 5.1r08
  et 5.1r11. Elle bloque la chaîne DES (bsr de `des_decrypt_rounds`, `des_*_block`,
  `ssl_des_cbc_init`, `des_cbc_encrypt` : 1 à 3 octets chacune).
- **`des_set_key`** (295 octets) : 63 combinaisons de `register` (au mieux 230).
- **`des_pc1`** (127 octets) : c reste dans r14 ; l'image n'a aucun registre sauvé et garde d et le
  premier résultat en pile. Paramètres recopiés (l, r), `register` sur t, c ou d, cinq fins.
- **`des_pc2`** (47 octets, dont le pool) : 28 dans r13 au lieu de r12, zéro dans r0 au lieu de r1 ;
  31 combinaisons de `register`, pointeur de table, six initialisations.
- **`asn1_get_utctime`** (34 octets) : les retours anticipés (`tag != 23 || len < 13`) donnent
  l'ordre des blocs de l'image mais 76 octets (t.len relu) ; locale n `int` (cmp/ge), `unsigned`
  ou `register` (80), n dans le test (78). Forme d'origine gardée (74, taille juste).
- **`x509_parse_algorithm_id`** (24 octets, cadre 48 contre 44) : `&n;` déplacé, `*&n`,
  `(&n)[0]`, sept ordres de déclarations, structure locale `{rem, cur, n}`.
- **`ssl_random_digest`** (2 octets) : clé affectée dans l'argument, virgule, `(long)`,
  `(unsigned long)&sha`, `&(...)[0]`, `sha.digest + 0`, `sizeof(long)`. Bloque `seed`, `update`,
  `stir`.
- **`ssl_random_update`** : `i != -1`, `--i >= 0`, `0 <= i`, `i + 1 > 0`.
- **`ssl_dw_add`** : sommes réordonnées, `c` avant `*lo` (taille juste 32, 14 octets : l dans r1,
  h dans r5), paramètres réutilisés, retour par affectation.
- **`ssl_bn_to_bytes`** : `register` sur p, w, i, un octet nul.
- **`ssl_verify_cert_chain`** : permutation r9/r12/r13 (asn1_skip_tlv, n, x509_parse_certificate) ;
  `default: return 1`, ordre `q = next`, `else` après retour.
- **`ssl_bn_divmod`, `ssl_md5_transform`** : non rouvertes (P9.123, pool du milieu) ; `ssl_md5_init`,
  `update`, `final`, `ssl_bn_norm_bits`, `ssl_bn_mod` en dépendent.
- **`ssl3_compute_mac`, `ssl3_mac_md5`, `ssl3_read_record`** : pools vidés par l'image à d'autres
  places (P9.461) ; non travaillées.

## 5. Points à vérifier par l'agent principal

- `symbols/proofs.csv` non touché : 5 preuves nouvelles (`x509_parse_rdn` 8C2310A4,
  `x509_parse_name` 8C231102, `ua_header_value` 8C238388, `ua_close` 8C2387B0,
  `des_initial_permutation` 8C2329A4) ; 2 secondes preuves dans `dricas_bn.c` (8C22FC64, 8C22FC7E).
- **`UA_Query`** : le retour ternaire est retenu pour sa taille (P9.804). La fonction n'est pas
  prouvable (octets patchés) ; `ua_close` en dépend. À accepter comme forme de taille.
- `des_pc2`, `des_pc1`, `des_encrypt_rounds` changent de forme sans passer (plus proches de l'image).
- Les en-têtes `@unit-partial` de `dricas_x509.c`, `dricas_ua.c`, `dricas_des.c`, `dricas_bn.c` sont
  mis à jour.

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : 1 362 fichiers, 1 362 conformes, 0 échec, 0 erreur.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction.

## 7. Auto-contrôle (20 éléments, graine 2026)

Tirage par `random.seed(2026)` puis `random.sample` sur les fonctions étiquetées des cinq fichiers
modifiés par une preuve (`dricas_des.c`, `dricas_x509.c`, `dricas_ua.c`, `dricas_bn.c`,
`dricas_x509_verify.c`). L'étiquette doit dire la même chose que `mw_compare.py` sur une copie où
toutes les near sont devenues des `@addr`.

| Fichier | Adresse | Fonction | Résultat | Étiquette | Accord |
|---|---|---|---|---|---|
| `dricas_bn.c` | 8C22F92A | `ssl_dw_add` | DIFF | `near` | oui |
| `dricas_bn.c` | 8C22FC5A | `ssl_bn_set_word` | MATCH | `@addr` | oui |
| `dricas_bn.c` | 8C22FC64 | `ssl_bn_copy` | MATCH | `@addr` | oui |
| `dricas_bn.c` | 8C22FC7E | `ssl_bn_cmp_words` | MATCH | `@addr` | oui |
| `dricas_bn.c` | 8C22FFF2 | `ssl_bn_lshift_words` | MATCH | `@addr` | oui |
| `dricas_x509.c` | 8C23098C | `asn1_get_t61string` | MATCH | `@addr` | oui |
| `dricas_x509.c` | 8C230A88 | `x509_parse_rsa_pubkey` | MATCH | `@addr` | oui |
| `dricas_x509.c` | 8C2311EC | `x509_parse_version` | MATCH | `@addr` | oui |
| `dricas_x509.c` | 8C2314B8 | `x509_parse_tbs_certificate` | MATCH | `@addr` | oui |
| `dricas_x509_verify.c` | 8C2318F8 | `x509_verify_signature` | MATCH | `@addr` | oui |
| `dricas_x509_verify.c` | 8C231AA8 | `ssl_set_ca_store` | MATCH | `@addr` | oui |
| `dricas_des.c` | 8C232828 | `des_reverse_bits` | MATCH | `@addr` | oui |
| `dricas_des.c` | 8C232CEE | `des_pc2` | DIFF | `near` | oui |
| `dricas_des.c` | 8C232F04 | `des_decrypt_block` | DIFF | `near` | oui |
| `dricas_des.c` | 8C2330EC | `ssl_des3_cbc_cipher` | DIFF | `near` | oui |
| `dricas_des.c` | 8C233244 | `des_cbc_encrypt` | DIFF | `near` | oui |
| `dricas_des.c` | 8C2332EC | `des_cbc_decrypt` | DIFF | `near` | oui |
| `dricas_ua.c` | 8C2382DC | `ua_find_header` | MATCH | `@addr` | oui |
| `dricas_ua.c` | 8C238388 | `ua_header_value` | MATCH | `@addr` | oui |
| `dricas_ua.c` | 8C238516 | `ua_abort` | MATCH | `@addr` | oui |

Résultat : 20 accords sur 20 (79 fonctions étiquetées dans les cinq fichiers).

## 8. Usage

Environ 175 appels d'outils, ~2 h 30 ; jetons estimés ~1,5 M (contexte cumulé). Environ 300 k jetons
par preuve nouvelle.
