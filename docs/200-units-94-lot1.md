# Phase 97, lot 1 : fonctions jamais tentées de `dricas_auth`

Compilateur : SHC 5.1r13, `-cpu=sh4 -endian=little -fpu=single`, plus `-size` / `-macsave=0` selon
l'objet. Plage de patterns : P9.620 à P9.639 (docs/45 ; utilisés : P9.620 à P9.623).

## Résultats

Quatorze fonctions prouvées de plus : onze de la liste et trois hors liste, qui complètent un objet.
Sept fonctions de la liste restent `near` avec leur écart noté. Dix-neuf n'ont pas été tentées.

| Objet (fichier) | Plage | Prouvées | `near` | Options |
|---|---|---|---|---|
| X.509 fin (`dricas_x509.c`, complété) | 8C2311EC-8C23184F | 6/6 (dont `x509_parse_certificate`, hors liste) | 0 | `-fpu=single -macsave=0 -size` (inchangées) |
| magasin CA (`dricas_x509_verify.c`, nouveau) | 8C2318F8-8C231F13 | 7/8 | 1 (`ssl_verify_cert_chain`) | `-fpu=single -macsave=0 -size` |
| poignée de main SSL 3 (`dricas_ssl3_client.c`, complété) | 8C234A34-8C23556F | 2/11 (`ssl3_send_change_cipher_step` en plus) | 9 | `-fpu=single -size` (`-size` ajouté) |
| dérivation de clés (`dricas_ssl3_kdf.c`, nouveau) | 8C235DD4-8C235F6F | 0/2 | 2 | `-fpu=single` |

`dricas_x509.c` passe de 14 à 20 preuves. Les 6 `near` anciennes restent `near`.

Fonctions prouvées de la liste :
- `x509_parse_version`, `x509_parse_spki`, `x509_parse_validity`, `x509_get_context_bitstring`,
  `x509_parse_tbs_certificate` ;
- `x509_verify_signature`, `x509_verify_issued_by`, `x509_parse_certificate_status`,
  `ssl_verify_with_ca_store`, `ssl_castore_add_cert`, `ssl_ca_earliest_expiry`.

Prouvées hors liste : `x509_parse_certificate`, `ssl_set_ca_store`, `ssl3_send_change_cipher_step`.

Pas tentées (manque de temps) :
- couche d'enregistrement SSL 3 : 12 fonctions de 8C236BF0 à 8C2376DC ;
- fin de miniwave : 8C238FEA, `guess_kanji_code`, `strcmp_nocase`, `safe_mod`, `isalnum`,
  `wave_base64_encode` ;
- `ua_auth_query` 8C2385A0, `wave_gmtime` 8C23A00E.

## Objet poignée de main

- L'objet va de 8C234A34 à 8C2356B7. Il est écrit en entier dans `dricas_ssl3_client.c`.
- La fin de l'objet (`ssl_handshake_init`, `ssl_setup`, `ssl_set_options`) est recopiée sans
  étiquette depuis `dricas_ssl_setup.c` (P9.486), pour les `bsr` et les pools.
- La structure SSL du fichier est refaite : champs 0x24 à 0x4E3C (aléa, clé du serveur, empreintes
  MD5 et SHA-1, tampon, rappel de vérification).
- `-size` donne à `ssl_client_handshake` sa taille juste (376 octets ; 406 sans `-size`).
  `ssl3_send_cke_step` reste prouvée.
- `ssl3_get_server_hello_done` a le même code que l'image (forme `if (*p != 14) { ... } return 0`).
  Seul le pool partagé diffère, à cause de `ssl3_get_server_key_exchange`.
  Ce gain de 4 octets rapproche toute la suite : `ssl3_send_change_cipher_step` est prouvée,
  et `ssl3_send_finished` / `ssl3_get_finished` n'ont plus que 9 et 6 octets faux (déplacements).

## Impasses (formes essayées)

- `ssl_verify_cert_chain` :
  - taille juste (338) ; l'image range `asn1_skip_tlv`, `n` et `x509_parse_certificate` dans
    r12, r13 et r9 ; SHC donne r13, r9, r12 ;
  - formes essayées : `register` sur `len` (donne r14 et r11), `register` sur `n`, `n` déclaré
    en tête, deux variables, `q - p` en ligne, `else`.
- `ssl_send_client_hello` (468 octets contre 496) :
  - l'image garde 2 et 0 dans r10/r12, `msg` et `lenp` en pile, avec un cadre de 24 ;
  - `register` sur `p`, `len` et `i` essayés, sans effet.
- `ssl3_get_server_hello` (238 contre 234) : l'image loge le pool de la fonction précédente après
  le `bra` du -8.
- `ssl3_get_server_certificate` (490, taille juste) :
  - l'image copie le pointeur du tampon (`cp`) dans r4 et ne sauve pas r10 ;
  - variable `cp` séparée essayée (248 octets faux), `p` réutilisé comme curseur essayé (437,
    pire).
- `ssl3_get_server_key_exchange` (426 contre 420) : registres sauvés r8/r9 en trop, rangs en pile
  différents (même famille que P9.550, non rouverte).
- `ssl3_get_server_hello_done` : `else if`, retours affectés à `r`, `switch` sur l'état, `k` local,
  `if` imbriqués et chaîne `&&` essayés avant la forme gardée.
- `ssl_sha1_final_bytes` : taille juste ; il ne reste qu'une rotation r4/r5/r6 (13 octets).
  Formes essayées : les 24 ordres de déclaration, `p++` séparé, `sh` dans le corps,
  `out[i*4+j]`, `p` dans l'en-tête du `for` (forme gardée), `register` sur `p`.
- `ssl3_generate_master_secret` : logique, cadre et appels justes ; l'image garde les adresses
  `salt`, `salt + 1` et `salt + 2` en pile. Une seule forme essayée.

## Points à vérifier

- Les noms des champs de la structure SSL (0x388-0x4FD) viennent du code. Ce sont des
  hypothèses (`key_bits`, `premaster`, `sid`).
- `x509_cert` (0x36C octets) est déclaré deux fois, dans `dricas_x509.c` et `dricas_x509_verify.c`.
  Il faut garder les deux en accord.
- `ssl3_get_server_key_exchange` fixe le pool partagé avec `ssl3_get_server_hello_done`.
  La prouver prouverait sans doute aussi `ssl3_get_server_hello_done`.
- `dricas_ssl3_kdf.c` n'a pas de preuve. `run_proofs.sh` le compile quand même.

## Auto-contrôle (20 éléments, graine 2026)

Tirage `random.seed(2026)` puis `random.sample` sur les 27 fonctions écrites ou reprises dans ce lot.
Pour chacune, l'étiquette du fichier (`@addr` ou `near`) doit dire la même chose que
`mw_compare.py` sur une copie où toutes les `near` sont devenues des `@addr`.

| Adresse | Fonction | Résultat | Étiquette | Accord |
|---|---|---|---|---|
| 8C2311EC | `x509_parse_version` | MATCH | `@addr` | oui |
| 8C23128A | `x509_parse_spki` | MATCH | `@addr` | oui |
| 8C2313C8 | `x509_get_context_bitstring` | MATCH | `@addr` | oui |
| 8C2314B8 | `x509_parse_tbs_certificate` | MATCH | `@addr` | oui |
| 8C231A62 | `x509_verify_issued_by` | MATCH | `@addr` | oui |
| 8C231AE2 | `x509_parse_certificate_status` | MATCH | `@addr` | oui |
| 8C231B5C | `ssl_verify_with_ca_store` | MATCH | `@addr` | oui |
| 8C231CA0 | `ssl_verify_cert_chain` | DIFF | `near` | oui |
| 8C231E9E | `ssl_ca_earliest_expiry` | MATCH | `@addr` | oui |
| 8C234A34 | `ssl_client_handshake` | DIFF | `near` | oui |
| 8C234BAC | `ssl_send_client_hello` | DIFF | `near` | oui |
| 8C234D9C | `ssl3_get_server_hello` | DIFF | `near` | oui |
| 8C234E86 | `ssl3_get_server_certificate` | DIFF | `near` | oui |
| 8C235214 | `ssl3_get_server_hello_done` | DIFF | `near` | oui |
| 8C2352B2 | `ssl3_send_cke_step` | MATCH | `@addr` | oui |
| 8C2352EA | `ssl3_send_change_cipher_step` | MATCH | `@addr` | oui |
| 8C235306 | `ssl3_send_client_key_exchange` | DIFF | `near` | oui |
| 8C2354BA | `ssl3_get_finished` | DIFF | `near` | oui |
| 8C235DD4 | `ssl_sha1_final_bytes` | DIFF | `near` | oui |
| 8C235E2C | `ssl3_generate_master_secret` | DIFF | `near` | oui |

20 accords sur 20.
