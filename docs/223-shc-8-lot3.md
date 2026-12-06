# 223 — SHC, `near` restantes, lot 3 (phase 119, US2)

_Chantier de `specs/118-shc-8/`, US2, lot 3. Sous-agent SHC ; l'agent principal intègre. 2026-12-06._

Fichiers du lot : `dricas_kanji_code.c`, `dricas_memfile.c`, `dricas_miniwave.c`, `dricas_miniwave_str.c`,
`dricas_ssl2.c`, `dricas_ssl2_rec.c`, `dricas_ssl3_cipher.c`, `dricas_ssl3_client.c`, `dricas_ssl3_kdf.c`,
`dricas_ssl3_rec.c`, `dricas_ssl_io.c`, `dricas_ua.c`, `dricas_wave_keyword.c`, `dricas_wavemail.c`
(`tests/mwshc/shc/`). 32 `near` au départ.

## Bilan

| Mesure | Avant | Après |
|---|---:|---:|
| Adresses en `near` non prouvées | 27 (32 lignes, dont 4 de `dricas_wavemail.c` déjà prouvées) | 22 (34 lignes : les 9 lignes des adresses prouvées renvoient à `dricas_miniwave.c`, guess et strstr y sont reprises) |
| Fonctions prouvées en plus (adresses nouvelles) | | 5 |
| `@addr` ajoutées dans `dricas_miniwave.c` | 34 | 44 |
| Preuves perdues | | 0 |
| `mw_compare.py` sur les 14 fichiers | 123 fonctions | 133 fonctions, 0 échec |
| `check_proofs_symbols.py -v` | | 0 contradiction |

**Fonctions gagnées** (toutes dans `dricas_miniwave.c`, objet miniwave réuni) :

| Adresse | Fonction | Avant | Forme |
|---|---|---|---|
| 8C239732 | `waveMail_convert_kanji_code` | 118 octets contre 116 (124 avec pool) | corps dans les cas du switch, `unsigned char c2` (P9.1041) |
| 8C2397FC | `waveMail_strcmp_nocase` | `jsr` au lieu de `bsr` (86 contre 80) | objet entier (P9.1043) |
| 8C239874 | `waveMail_safe_mod` | 2 octets (pool décalé) | objet entier (P9.1043) |
| 8C2398A6 | `waveMail_isalnum` | `jsr` au lieu de `bsr` | objet entier (P9.1043) |
| 8C2398CC | `wave_base64_encode` | fin en `if`, tampon décalé | `switch` et `p[-1] = p[-2] = '='` (P9.1042) |

Recomparées dans `dricas_miniwave.c` (déjà prouvées ailleurs, rien à compter en plus) : 8C2397AE
`waveMail_isalpha`, 8C2397D0 `waveMail_strcmp`, 8C23984C `waveMail_strncmp`, 8C239A26
`waveMail_skip_keyword_nocase`, 8C239A70 `vsGetTickCount_wrap`.

Les quatre `near` de `dricas_wavemail.c` (8C2388E6, 8C2389FE, 8C238A8A, 8C238A60) étaient déjà prouvées
dans `dricas_miniwave.c` : seul leur commentaire change.

## Méthode

- Outils de brouillon (`scratch-3/`, non versés) : `nd.sh` (copie d'un fichier avec une `near` passée en
  `@addr`, puis `mw_compare.py --diff`), `fv.py` (remplace une fonction dans un fichier et compare),
  `bd.py` (écart aligné par `difflib`, insensible au décalage des pools), `pm.sh`/`runq.sh` (permute,
  deux recherches à la fois, `--jobs 4 --iters 1000000 --max-minutes 10`).
- **Miniwave** : le point à trancher de docs/216 §3 est levé. `dricas_miniwave.c` + `dricas_kanji_code.c`
  (sans `#pragma section`) + `dricas_miniwave_str.c` + `dricas_wave_keyword.c` (sans la fonction de calage)
  sont réunis, en `-macsave=0 -size`. Il restait à remettre les deux fonctions kanji à leur taille en `-size` :
  `waveMail_guess_kanji_code` 440 → 444 (P9.1040), `waveMail_convert_kanji_code` 110 → 124 avec pool en place
  (P9.1041). Ensuite `waveMail_strcmp_nocase`, `waveMail_isalnum` et `waveMail_safe_mod` passent seules ;
  `wave_base64_encode` passe avec la fin en `switch` (l'ancienne objection, « le switch change les
  registres de la boucle », venait de la constante `'='` mise en commun, P9.1042).
- Les anciens fichiers restent (leurs `@addr` tiennent toujours) ; leurs `near` renvoient à
  `dricas_miniwave.c`.

## Tableau par `near`

Écart : octets faux mesurés par `mw_compare.py` (`near` passée en `@addr` dans une copie). « Var. » :
variantes écrites à la main (compilées une à une) ; « Perm. » : minutes de `permute.py`.

| Adresse | Nom | Avant → après | Var. | Perm. | Forme qui a marché, ou cause de l'impasse |
|---|---|---|---:|---:|---|
| 8C239732 | `waveMail_convert_kanji_code` | 118/116 → **MATCH** | 21 | 0 | P9.1041 (objet entier) |
| 8C2397FC | `waveMail_strcmp_nocase` | `jsr` → **MATCH** | 0 | 0 | objet entier (P9.1043) |
| 8C239874 | `waveMail_safe_mod` | 2 → **MATCH** | 0 | 0 | objet entier |
| 8C2398A6 | `waveMail_isalnum` | `jsr` → **MATCH** | 0 | 0 | objet entier |
| 8C2398CC | `wave_base64_encode` | 84 → **MATCH** | 7 | 0 | P9.1042 |
| 8C239576 | `waveMail_guess_kanji_code` | 442/444 → 444, 33 | 23 | 10 | taille par P9.1040 ; p et k échangés (r7/r14), impasse connue (P9.869) |
| 8C239A76 | `wave_strstr_nocase_substring` | 17 → 7 | 8 | 10 | permute : `c` unsigned, sans `register` sur n et c, copie `m = n` ; reste n/end r10/r9 |
| 8C2387E4 | `waveMail_strlen` | 5 → 5 | 5 | 10 | constante et mot lu échangés r5/r6 (registre de p mort) |
| 8C238FEA | `waveMail_convert_to_internal` | 19 → 19 (2 au brouillon) | 5 | 10 | permute : une seconde variable pour c dans la branche EUC, remplie par deux copies en chaîne, laisse 2 octets (0x80 en r2 au lieu de r3) ; une copie : 4 ; forme non versée |
| 8C236EFA | `ssl3_mac_md5` | 1 → 1 | 21 | 10 | `&seq.lo` copié de r12 (`&seq`) au lieu de `q` ; `q2 = q + 1` replié par SHC |
| 8C237098 | `ssl3_mac_sha` | 37 → 1 (forme non versée) | 1 | 10 | permute : temporaire pour `pad1` ; reste le même octet que md5 |
| 8C236CE2 | `ssl_rc4_encrypt` | 2 → 2 | 4 | 10 | registre du 2e appel `rc4_crypt` (r2 contre r3) |
| 8C23767C | `ssl_rc4_decrypt` | 2 → 2 | 0 | 10 | même écart |
| 8C237968 | `ssl_read_data` | 7 → 7 (5 au brouillon) | 8 | 10 | permute : `t = s->nread;` et `rec` par temporaire, 5 octets ; forme à deux temporaires non versée |
| 8C237DAC | `ssl2_read_record` | 9 → 2 | 17 | 10 | P9.1044 (`unsigned int len`, `(int *)&len`) ; reste pad en r3 au lieu de r2 |
| 8C2323E6 | `ssl_castore_find_cert` | 11 → 4 | 23 | 10 | `n = str.len; if (n >= 0x80)` (P9.1045) ; reste l'ordre de deux chargements |
| 8C237B76 | `ssl2_write_record` | 127 → 52 | 15 | 0 | `&keylen;` (P9.460) met cipher en r8 ; restent l'ordre des créneaux de pile et buf/hdr |
| 8C236882 | `ssl3_send_change_cipher_spec` | 23 → 23 | 10 | 10 | p = buf + 3 en r4 au lieu de r5 ; le meilleur de permute (9) lit un pointeur avant de le poser : rejeté |
| 8C23662E | `ssl3_get_handshake_message` | 42 → 4 | 10 | 10 | second pointeur `q = p; q += len + 4;` pour la suite des messages (versé) ; reste 3 en r3 au lieu de r4 ; le meilleur de permute (3) lisait `s->nmsg` en `char` : rejeté |
| 8C2356B8 | `ssl2_get_server_hello` | 41 → 41 | 6 | 10 | m en r10 puis r6 ; le meilleur de permute (6) met `idlen` en `short` : rejeté (l'image fait `extu.w`, et le sens change) |
| 8C235944 | `ssl2_send_client_master_key` | 281 | 0 | 0 | non retentée : ordre des scalaires en pile (9 créneaux) |
| 8C234A34 | `ssl_client_handshake` | 7 | 0 | 0 | seuls les `bsr` : dépend de `ssl_send_client_hello` (490 octets contre 496) |
| 8C234BAC | `ssl_send_client_hello` | 350 (490/496) | 0 | 0 | non retentée (50 formes en phase 109) ; s/p échangés r13/r14 |
| 8C234D9C | `ssl3_get_server_hello` | 153 | 0 | 0 | pool de `ssl_send_client_hello` mal placé |
| 8C234E86 | `ssl3_get_server_certificate` | 256 | 0 | 0 | idem, plus deux registres |
| 8C235E2C | `ssl3_generate_master_secret` | 186 | 0 | 0 | adresses de `salt` gardées en pile par l'image (temporaires du compilateur) |
| 8C236114 | `ssl3_generate_key_block` | 167 | 0 | 0 | non retentée |
| 8C23859C | `UA_Query` | 172 | 0 | 0 | non retentée (fins d'erreur fusionnées, P9.623) |
| 8C2388E6, 8C2389FE, 8C238A8A, 8C238A60 | `dricas_wavemail.c` | déjà prouvées | 0 | 0 | prouvées dans `dricas_miniwave.c` (objet entier, `-size`) |

Durée de permute : 15 recherches de 10 minutes (deux à la fois, ~150 min), aucune correspondance. Trois
meilleurs résultats changeaient le sens ou lisaient une valeur non posée (ccs, hsmsg, s2gsh) : rejetés.

Patterns versés dans docs/45 : P9.1040 à P9.1045.

## Points à trancher

1. **Miniwave réuni** : `dricas_miniwave.c` contient désormais l'objet entier (44 `@addr`, 2 `near`). Les
   fichiers `dricas_kanji_code.c`, `dricas_miniwave_str.c`, `dricas_wave_keyword.c` et `dricas_wavemail.c`
   gardent leurs preuves (doublons) ; on peut les retirer plus tard, mais `symbols/proofs.csv` les cite.
   Les cinq lignes nouvelles de `proofs.csv` pointent vers `dricas_miniwave.c`.
2. **Formes non versées** (temporaires de permute) : `ssl3_mac_sha` à 1 octet (temporaire pour `pad1`),
   `ssl_read_data` à 5 octets (deux temporaires), `waveMail_convert_to_internal` à 2 octets (copies en chaîne). Elles ne prouvent rien ; décrites dans les commentaires
   `near`.
3. **Formes versées sans correspondance** (meilleur point de départ) : `ssl2_read_record` (`unsigned int
   len`), `ssl_castore_find_cert` (`n = str.len;` à part), `ssl2_write_record` (`&keylen;`),
   `ssl3_get_handshake_message` (second pointeur `q`),
   `wave_strstr_nocase_substring` (forme de permute, temporaire renommée `m`). Sens inchangé.
4. `ssl3_mac_md5` et `ssl3_mac_sha` butent sur le même octet : SHC replie `q + 1` sur `&seq + 4`. Il faudrait
   une forme où `q` n'est pas connu égal à `&seq` ; aucune trouvée sans artifice interdit.

## Écarts aux consignes

- Aucun pragma `opt_*`, aucun `volatile`, aucune structure ajoutée. `&keylen;` (P9.460) est une forme
  admise du projet.
- Les `@flags` de `dricas_miniwave.c` sont inchangés (`-fpu=single -macsave=0 -size`) ; les fonctions venues
  des autres fichiers (`-fpu=single` seul) y sont compilées en `-size`, ce que l'image demande (un objet, une
  ligne de commande).
- Au-delà du plafond de 10 minutes : aucune recherche (une seconde recherche préparée pour md5, sha et
  strstr n'a pas été lancée).
- Une recherche (`ssl2_read_record`) est repartie de la forme améliorée à la main au lieu de l'originale.

## Auto-contrôle

Tirage de 20 lignes `@addr`/`near` des 14 fichiers (graine 2026) : les 16 `@addr` tirées sont `MATCH`
(dont 8C2397FC, nouvelle) ; les 4 `near` tirées (8C238A8A, 8C239576 deux fois, 8C235E2C) sont hors des
fonctions comparées, comme attendu. 20/20.
