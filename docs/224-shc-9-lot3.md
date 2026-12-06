# 224 — SHC, second passage sur les `near`, lot 3 (phase 120, US1)

_Chantier de `specs/119-shc-9/`, US1, lot 3. Sous-agent SHC ; l'agent principal intègre. 2026-12-06._

Fichiers du lot : `dricas_miniwave.c`, `dricas_ssl2.c`, `dricas_ssl2_rec.c`, `dricas_ssl3_cipher.c`,
`dricas_ssl3_client.c`, `dricas_ssl3_kdf.c`, `dricas_ssl3_rec.c`, `dricas_ssl_io.c`, `dricas_ua.c`,
`dricas_wave_keyword.c`, `dricas_x509.c`, `dricas_x509_verify.c` (`tests/mwshc/shc/`). 28 lignes `near`
au départ (27 adresses : `wave_strstr_nocase_substring` figure dans deux fichiers).

## Bilan

| Mesure | Avant | Après |
|---|---:|---:|
| Lignes `near` du lot | 28 | 23 |
| Fonctions prouvées en plus | | 5 |
| Preuves perdues | | 0 |
| `mw_compare.py` sur les 12 fichiers | 134 fonctions | 139 fonctions, 0 échec |
| `check_proofs_symbols.py -v` | | 0 contradiction |
| Octets faux des `near` restantes (somme) | 1 959 | 1 507 |

**Fonctions gagnées** :

| Adresse | Fonction | Fichier | Avant | Forme |
|---|---|---|---:|---|
| 8C236CE2 | `ssl_rc4_encrypt` | `dricas_ssl3_rec.c` | 2 | `return 0;` dans les cas 0 et 4, `break;` dans le cas 5 (P9.1120) |
| 8C23767C | `ssl_rc4_decrypt` | `dricas_ssl3_rec.c` | 2 | même forme (P9.1120) |
| 8C237DAC | `ssl2_read_record` | `dricas_ssl2_rec.c` | 2 | `else if` après le premier `return r;` (P9.1121) |
| 8C23662E | `ssl3_get_handshake_message` | `dricas_ssl3_cipher.c` | 4 | borne 3 dans une locale `nmax` déclarée en dernier (P9.966) |
| 8C235E2C | `ssl3_generate_master_secret` | `dricas_ssl3_kdf.c` | 186 | compteur `long i` (réduction en pointeurs comme l'image) et `q = md` dans l'argument du premier `memcpy` (P9.1122) |

Les cinq adresses sont dans `symbols/functions.csv` (début exact). Aucun début de fonction nouveau.

**Baisses versées sans correspondance** :

| Adresse | Fonction | Avant → après | Forme |
|---|---|---|---|
| 8C237098 | `ssl3_mac_sha` | 37 → 1 | temporaire `t = pad1;` avant `sha1_update` (P9.1123) |
| 8C236882 | `ssl3_send_change_cipher_spec` | 23 → 11 | temporaire `q = buf; q[5] = 1;` (P9.1123) |
| 8C238FEA | `waveMail_convert_to_internal` | 19 → 2 | forme de `permute.py` de la phase 119 : `e2 = c; e = e2;` (P9.1029) |
| 8C234BAC | `ssl_send_client_hello` | 350 → 239 | `&chlen;` (lecture morte signalée, P9.460, P9.1124) |
| 8C234D9C | `ssl3_get_server_hello` | 153 → 95 | effet de `&chlen;` sur la place du pool |
| 8C234A34 | `ssl_client_handshake` | 8 → 7 | effet de `&chlen;` (tailles des appelées, `bsr`) |
| 8C237B76 | `ssl2_write_record` | 52 → 31 | `permute.py` : `unsigned int hdr` (valeurs 2 ou 3) et temporaire `q = buf; p = q + hdr;` (P9.1123) |

## Méthode

- Outils de brouillon (`scratch-3/`, non versés) : `vt.sh` (copie d'un fichier, `near` passées en `@addr`,
  `mw_compare.py`), `sub.py` (remplacements après un repère, une variante par appel), `bd.py` (écart
  aligné), `regsweep.py` (`register` sur une locale à la fois), `typesweep.py` (nouveau : `int` → `long`
  une locale à la fois), `pm.sh`/`runq.sh` (permute, deux recherches à la fois, `--jobs 4 --iters 1000000
  --max-minutes 10 --seed 120`).
- Ordre : plus petits écarts d'abord ; lecture du code de l'image (flux des registres, créneaux de pile,
  place du pool) avant les variantes.
- `permute.py` : 14 recherches de 10 minutes, deux à la fois. Chaque meilleur résultat relu : deux
  rejetés pour six fonctions (temporaire ou pointeur lu avant d'être posé, `if` sans accolades autour d'une
  temporaire ajoutée, `short` à la place d'`unsigned short` : P9.1125). Le résultat
  rejeté de `ssl3_send_change_cipher_spec` contenait une temporaire valide pour `buf` : isolée, elle donne
  11 octets (versée).
- Balayage `int` → `long` sur 10 fonctions : sans effet hors des boucles. Dans
  `ssl3_generate_master_secret`, le compteur `long` *donne* la réduction en pointeurs (l'inverse de
  P9.906) : 186 → 4 octets, puis 0 avec l'affectation dans l'argument.

## Tableau par `near`

Écart : octets faux mesurés par `mw_compare.py` (`near` passée en `@addr` dans une copie), au début du lot
puis à la fin. « Var. » : variantes écrites et compilées ; « Perm. » : minutes de `permute.py` en phase 120.
Cause : registres, délai, ordre, constante partagée, autre.

| Adresse | Nom | Avant → après | Var. | Perm. | Cause ou forme |
|---|---|---|---:|---:|---|
| 8C236CE2 | `ssl_rc4_encrypt` | 2 → **MATCH** | 13 | 0 | P9.1120 |
| 8C23767C | `ssl_rc4_decrypt` | 2 → **MATCH** | 1 | 0 | P9.1120 |
| 8C237DAC | `ssl2_read_record` | 2 → **MATCH** | 12 | 0 | P9.1121 |
| 8C23662E | `ssl3_get_handshake_message` | 4 → **MATCH** | 13 | 0 | P9.966 |
| 8C235E2C | `ssl3_generate_master_secret` | 186 → **MATCH** | 24 | 0 | P9.1122 |
| 8C236EFA | `ssl3_mac_md5` | 1 → 1 | 36 | 10 | registres : `&seq.lo` copié de r12 (`&seq`) et non de `q` ; SHC replie `q + 1` |
| 8C237098 | `ssl3_mac_sha` | 37 → 1 | 4 | 10 | registres : même octet que md5 (P9.1123 pour le reste) |
| 8C238FEA | `waveMail_convert_to_internal` | 19 → 2 | 20 | 10 | constante partagée : 0x80 en r2 au lieu de r3 au dernier test de la recherche |
| 8C230E36 | `x509_parse_attribute` | 4 → 4 | 11 | 10 | registres : t.len relu en r2 puis copié en r5 dans l'image |
| 8C2387E4 | `waveMail_strlen` | 5 → 5 | 13 | 10 | registres : constante et mot lu échangés r5/r6 ; l'ordre du pool partagé casse `waveMail_memcpy` |
| 8C239A76 | `wave_strstr_nocase_substring` | 7 → 7 | 22 | 10 | registres : n et end échangés r9/r10 ; 6 par permute, rejeté (P9.1125) |
| 8C237968 | `ssl_read_data` | 7 → 7 | 5 | 10 | ordre : deux chargements au prologue ; 5 par deux temporaires (même forme qu'en phase 119), non versée |
| 8C231CA0 | `ssl_verify_cert_chain` | 14 → 14 | 10 | 10 | registres : adresses de fonction et n permutés r9/r12/r13 |
| 8C23024E | `asn1_time_to_seconds` | 14 → 14 | 24 | 10 | ordre : créneaux de pile de mon/day/hour (image @4/@8/@12, ici @8/@12/@4), tri par usages (P9.1026) |
| 8C236882 | `ssl3_send_change_cipher_spec` | 23 → 11 | 31 | 10 | `q = buf; q[5] = 1;` (versé) ; reste du délai : ordre de `add #3,r5` et `mov #0,r3`, adresse de l'appel chargée plus tôt dans l'image |
| 8C2308E8 | `asn1_get_utctime` | 34 → 34 | 31 | 10 | registres : l'image charge t.len une fois dans r5 (test et argument) ; les formes à retours anticipés ont l'ordre des blocs mais rechargent t.len (76 octets) ; `max` réutilisé : 80 ; 14 par permute, rejeté (P9.1125) |
| 8C230D30 | `x509_parse_algorithm_id` | 24 → 24 | 19 | 10 | ordre : n rangé en @8 par l'image ; avec `&n` le cadre est juste mais n va en @0 (plus d'usages, P9.1026) ; 15 par permute, rejeté (P9.1125) |
| 8C2356B8 | `ssl2_get_server_hello` | 41 → 41 | 33 | 10 | registres : l'image garde idlen converti en r6 (temporaire), SHC met m en r10 ; 4 par permute avec `short idlen`, rejeté (l'image fait `extu.w`) |
| 8C237B76 | `ssl2_write_record` | 52 → 31 | 24 | 10 | `unsigned int hdr` et `q = buf;` (permute, versé) ; reste l'ordre : créneaux de pile et registres sauvés (image : buf r10, hdr r11, mac r9, pad r12, total r14, cipher r8 ; pile len@0, p@4, keylen@8) |
| 8C239576 | `waveMail_guess_kanji_code` | 33 → 33 | 17 | 0 | registres : p et k échangés r7/r14, deux r2/r3 (permute 10 min en phase 119) |
| 8C236114 | `ssl3_generate_key_block` | 167 → 167 | 14 | 0 | ordre : adresses de cr et sr, emplacements de kp et cipher |
| 8C235944 | `ssl2_send_client_master_key` | 325 → 325 | 22 | 0 | ordre : 9 scalaires en pile ; `default` au milieu du `switch` rend la tête juste mais 314 octets faux en tout |
| 8C234BAC | `ssl_send_client_hello` | 350 → 239 | 31 | 0 | registres : cadre 28 contre 24, s/p échangés, boucle du défi réduite en pointeur (P9.1124) |
| 8C234D9C | `ssl3_get_server_hello` | 153 → 95 | 0 | 0 | autre : place du pool de la fonction précédente |
| 8C234A34 | `ssl_client_handshake` | 8 → 7 | 0 | 0 | autre : seuls les `bsr` (tailles des appelées) |
| 8C234E86 | `ssl3_get_server_certificate` | 256 → 256 | 9 | 0 | autre : place du pool et deux registres ; le commentaire disait « taille juste, 137 » (phase 109) : mesure refaite, 494 contre 490 |
| 8C23859C | `UA_Query` | 172 → 172 | 0 | 0 | autre : fins d'erreur fusionnées autrement (P9.623), non retentée |
| 8C239A76 | `wave_strstr_nocase_substring` (`dricas_wave_keyword.c`) | 17 | 0 | 0 | doublon : travail fait dans `dricas_miniwave.c` |

Appels : 14 recherches `permute.py` de 10 minutes (deux à la fois, environ 70 minutes de temps réel).
Variantes : environ 500 compilées à la main ou par balayage (au plus 36 pour une `near`).

Patterns versés dans docs/45 : P9.1120 à P9.1125 (avec lignes d'index).

## Points à trancher

1. **Formes à temporaire versées sans correspondance** : `ssl3_mac_sha` (`t = pad1;`, 37 → 1),
   `ssl3_send_change_cipher_spec` (`q = buf;`, 23 → 11) et `ssl2_write_record` (`q = buf;` et
   `unsigned int hdr`, 52 → 31). Le sens est inchangé. La phase 119 n'avait pas
   versé la première ; ici la baisse est nette, elle est versée. À garder ou à retirer selon la règle
   retenue pour les formes de `permute.py`.
2. **`&chlen;` dans `ssl_send_client_hello`** : lecture morte signalée (P9.460). Elle baisse trois `near`
   de l'objet client (511 → 341 octets en tout), mais la taille de `ssl_send_client_hello` passe de 490 à
   500 (image 496) et le cadre de 24 à 28. Gain net en octets, pas en structure.
3. **`ssl_read_data`** : la forme à deux temporaires (5 octets) n'est toujours pas versée (gain faible,
   temporaires sans rôle dans la source).
4. **`ssl3_mac_md5` et `ssl3_mac_sha`** : même octet, `q + 1` replié sur `&seq + 4`. Aucune forme admise
   ne l'empêche.
5. `ssl3_get_server_certificate` : le commentaire de la phase 109 était faux (taille et écart) ; corrigé
   d'après la mesure.

## Écarts aux consignes

- Aucun pragma `opt_*`, aucun `volatile`, aucune structure ajoutée. `&chlen;` est une lecture morte
  signalée par un commentaire.
- Aucun `@flags` changé (balayage de drapeaux sur `dricas_ssl3_kdf.c` au brouillon : `-macsave=0` sans
  effet, sans `-size` pire).
- Plafonds tenus : au plus 36 variantes et 10 minutes de `permute.py` par `near`.
- `waveMail_guess_kanji_code`, `ssl3_generate_key_block`, `ssl2_send_client_master_key` et l'objet client
  n'ont pas eu de recherche `permute.py` (déjà faite en phase 119 pour la première ; fonctions longues
  pour les autres, où une recherche de 10 minutes n'avance pas).

## Auto-contrôle

Tirage de 20 lignes `@addr`/`near` des 12 fichiers (graine 2026, `random.sample`) : 18 `@addr`
(8C238F8E, 8C235426, 8C2301C8, 8C230538, 8C238F60, 8C237CD2, 8C23176E, 8C230A88, 8C2380E0, 8C2310A4,
8C23098C, 8C239A26, 8C231342, 8C2381B8, 8C237EA8, 8C231AE2, 8C238C54, 8C238F68) : toutes `MATCH` et
présentes dans `symbols/functions.csv` avec le même nom. 2 `near` (8C231CA0 : 14 octets, 8C2387E4 :
5 octets) : l'écart du commentaire est celui mesuré au départ de `permute.py`. 20/20.
