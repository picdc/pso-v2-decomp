# Phase 92, lot 1 : SHC, `dricas_auth`, fonctions jamais tentées

Spec : `specs/091-target-2/`. Worktree `phase92-1`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single` (`-size` pour `ssl_build_digest_info`). Mission « ciblé » : 129 fonctions de
`dricas_auth` dont l'adresse n'apparaissait dans aucun fichier de `tests/mwshc/`.

## 0. Résumé

| Objet (fichier) | Fonctions écrites | Prouvées | Near |
|---|---|---|---|
| miniwave, tests d'octet kanji 8C238F6C-8C238FE9 (`dricas_kanji.c`) | 6 | **6** | 0 |
| poignée de main SSL 2 8C2364C8-8C2365F3 (`dricas_ssl2_hs.c`) | 4 | **4** | 0 |
| DigestInfo 8C231850-8C2318F7 (`dricas_digest_info.c`) | 1 | **1** | 0 |
| enregistrements SSL 2 8C237B3C-8C2380DF (`dricas_ssl2_rec.c`) | 10 | **2** (dont 1 hors liste) | 8 |
| fin du protocole SSL 3 8C236830-8C236AB3 (`dricas_ssl3_cipher.c`) | 6 | **1** | 5 |
| `ssl_memmove` 8C2365F4 (`dricas_ssl_leaf.c`, near devenu preuve) | 1 | **1** (hors liste) | 0 |

- **13 fonctions de la liste prouvées** à l'octet (relocations vérifiées par `@sym`) :
  `waveMail_sjis_first_byte`, `waveMail_sjis_second_byte`, `waveMail_euc_first_byte`,
  `waveMail_euc_second_byte`, `waveMail_kanji_first_byte`, `waveMail_kanji_second_byte`,
  `ssl2_read_handshake`, `ssl2_write_handshake`, `ssl2_send_error`, `ssl2_activate_cipher`,
  `ssl_build_digest_info`, `ssl2_verify_mac`, `ssl3_send_alert`.
- **2 preuves hors liste** : `ssl_memmove` 8C2365F4 (near de la phase 83, levé par P9.422) et
  `ssl2_memmove` 8C237B3C (même source, en tête de l'objet SSL 2).
- **13 near** documentés (§3) ; 116 fonctions de la liste restent non écrites.
- docs/45 : **P9.420 à P9.426** (5 patterns prouvés, 2 impasses) et 7 lignes d'index (après la
  ligne P9.410).
- `symbols/proofs.csv` non touché. Aucune valeur de dump utilisée.

## 1. Objets

- **Repérage** : un `bsr` relie deux fonctions du même objet ; un `jsr` vers une fonction proche
  indique un autre objet (ou une cible hors de portée de `bsr`, ±4 Ko). Les pools sont vidés au
  milieu des objets (après un `bra`, ou après une fonction) : un fichier peut commencer juste après
  un pool vidé si aucun `bsr` ne remonte avant lui.
- **Tests d'octet kanji** (miniwave) : six fonctions sans appel externe ; un seul pool de mots en
  8C238FDE, après `waveMail_kanji_second_byte` ; `kanji_first_byte`/`kanji_second_byte` sont des
  appels terminaux (`bra`) vers les tests Shift-JIS. 8C238FEA (fonction suivante) n'est pas dans
  `functions.csv`.
- **Poignée de main SSL 2** (8C2364C8) : enveloppes de `ssl2_read_record`/`ssl2_write_record`,
  message d'erreur (type 0, code sur deux octets, tampon de 260 octets), bascule des clés en
  attente puis `ssl_cipher_init` pour les deux sens. Un pool à la fin de `ssl2_activate_cipher`.
- **DigestInfo** (8C231850) : seule entre le pool de `x509_parse_certificate` (8C231838) et
  `x509_verify_signature`, qui l'appelle par `jsr` (donc autre objet). Préfixes MD2/MD5 (14 octets)
  ou SHA-1 (11) en 8C343FD0/8C343FDE/8C343FEC.
- **Enregistrements SSL 2** (8C237B3C-8C2380DF) : memmove, écriture (`write_record`,
  `send_record`, `write_header`, `compute_mac`, `encrypt`), lecture (`read_record`,
  `read_record_raw`, `decrypt`, `verify_mac`). MAC MD5 : secret (`keylen` 16 ou 8), données après
  la MAC, numéro de séquence gros-boutiste. Pools en 8C237C12 (milieu de `write_record`),
  8C237D06, 8C237DF2 (milieu de `read_record`), 8C237F2E (milieu de `read_record_raw`), 8C23802A,
  8C2380D0.
- **Protocole SSL 3** : objet 8C2365F4 (memmove, `get_handshake_message`,
  `send_handshake_message`, pool 8C236826) puis alerte, ChangeCipherSpec, bascules lecture et
  écriture, empreintes de poignée de main, `ssl_cipher_init` (pools 8C23698E et 8C236A90). Le
  fichier commence en 8C236830 : les `bsr` restants sont internes.
- **Champs du contexte SSL** (déduits du code) : `fd` en 0 ; suites `wcipher_next` 0x6C,
  `wcipher` 0x6E, `rcipher_next` 0x70, `rcipher` 0x72 (shorts) ; 0x74/0x75 ; clés 0x78-0xD7,
  IV 0xD8-0x107, MAC 0x108-0x177 ; contextes RC4/DES 0x178 et 0x280 ; séquences 0x388-0x397 ;
  version 0x4FC/0x4FD ; taille du tampon 0x4E2C ; octets lus 0x4E34 ; MD5 0x56C, SHA-1 0x5C4.

## 2. Ce qui a fait correspondre

- `return a && b;` au lieu de `if (…) return 1; return 0;` (P9.420, r2 au lieu de r1).
- `-size`, tampon `char *` et copie locale `dg = digest` pour `ssl_build_digest_info` (P9.421).
- `d = d + n - 1;` dans memmove (P9.422).
- Pointeur copié `q = seq` (tableau `seq[8]`) et boucle sur une copie `m = p`, test `*d != *m`
  (P9.423).
- Structure à champs (accès `mov #112,r0 ; mov.w @(r0,r14)`) plutôt que des macros d'offset.
- `p = buf + 1; p[0] = …; p[1] = …;` pour `ssl2_send_error` (`mov.b r0,@(1,r6)`).
- Near de taille juste pour les bascules SSL 3 (`return s->rseq_hi;`) : garde la place du pool de
  8C23698E et prouve `ssl3_send_alert`.

## 3. Impasses et near (formes essayées)

- **`ssl2_write_record`** (308 contre 312 octets) : l'image recopie le code de suite
  (`mov r0,r8 ; mov r8,r0`) et calcule `len + 16` avant le `switch`. Essayé : ordre des
  affectations dans les cas, `long`, `register`, `if`/`else if` au lieu du `switch`, `default`,
  six écritures de `total`, `total = len + mac`. Le décalage amont fausse les pools de toutes les
  fonctions suivantes sauf `verify_mac`.
- **`ssl2_write_header`** (62 contre 58) : P9.426, une quinzaine de formes.
- **`ssl2_send_record`, `compute_mac`, `encrypt`, `read_record`, `read_record_raw`, `decrypt`** :
  forme juste ou presque ; seuls les déplacements de pool et les `bsr` vers memmove diffèrent, par
  le décalage de `write_record`/`write_header`. `-size` n'aide pas.
- **`ssl3_change_read_cipher` / `ssl3_change_write_cipher`** : P9.425 (deux zéros distincts).
- **`ssl3_send_change_cipher_spec`** (taille juste) : `p = buf + 3` dans r4 au lieu de r5. Essayé :
  ordre des affectations, paramètres en plus, `register`, `p[2] = 1`.
- **`ssl3_update_handshake_hash`** : l'image garde `len` (écriture morte) et `n` en pile ; SHC
  donne r13 à `n` (P9.346). `-size` sans effet.
- **`ssl_cipher_init`** : structure juste ; l'image garde `ctx`, `mac`, `iv` dans r11-r13, SHC
  range `dir` en pile.
- **Non écrits** : objet X.509/ASN.1 8C2301C8-8C231838 (une trentaine de fonctions liées par
  `bsr`, trop gros pour le lot) ; objet du magasin 8C2318F8-8C231EF6 (`x509_verify_signature` a un
  cadre de 216 octets à locales superposées, pool partagé jusqu'en 8C231B24) ; poignée de main
  SSL 3 8C234A34-8C2356B7 et dérivation de clés 8C235DD4-8C236448 (grosses fonctions) ; couche
  d'enregistrement SSL 3 8C236AB4-8C23780B (un seul objet de 21 fonctions) ; grands entiers
  8C22F498 (bloqué par `mp_add`, docs/192 §3) ; reste de miniwave (appels `bsr` vers tout
  l'objet).

## 4. Points à vérifier par l'agent principal

- `symbols/proofs.csv` : 15 preuves nouvelles (13 de la liste + `ssl_memmove` 8C2365F4 +
  `ssl2_memmove` 8C237B3C) dans `dricas_kanji.c`, `dricas_ssl2_hs.c`, `dricas_digest_info.c`,
  `dricas_ssl2_rec.c`, `dricas_ssl3_cipher.c`, `dricas_ssl_leaf.c`.
- `dricas_ssl_leaf.c` modifié : le near de `ssl_memmove` devient `@addr` (en-tête : 4/4).
- `@sym` de globales : 8C343FD0 `ssl_md2_digest_info_prefix` et 8C343FDE
  `ssl_md5_digest_info_prefix` ne sont pas dans `globals.csv` (8C343FEC y est, nom
  `ssl_sha1_digest_info_prefix`) : noms proposés par analogie.
- Signature : `ssl3_write_record(s, buf)` à deux paramètres (P9.424).
- 8C238FEA (après le pool des tests kanji) n'est pas dans `functions.csv`.
- docs/45 : P9.420-P9.426 après P9.410, index après la ligne P9.410.

## 5. Contrôles et auto-contrôle (graine 2026)

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1335 as expected: 1335 failed: 0
  errors: 0` ; `recompiled 14015` ; 30 contre-épreuves.
- `python3 tools/check_proofs_symbols.py -v` : 13 974 fonctions prouvées, **0 contradiction** ;
  aucune ligne « à relire » pour ces fichiers.
- Auto-contrôle : 20 éléments tirés (`random.seed(2026)`, `random.sample`) parmi 35 (15 `@addr`,
  13 near, 7 patterns). Noms relus contre `functions.csv` (13 fonctions tirées, noms identiques),
  `@addr` recomparés (`MATCH`), near recomparés (écart annoncé), patterns P9.420, P9.421, P9.422,
  P9.424, P9.426 relus contre le désassemblage : **20/20** conformes.

## 6. Usage

Environ 1,1 M jetons (estimation), ~125 appels d'outils, ~2 h. Coût dominé par l'objet des
enregistrements SSL 2 (dix fonctions, deux prouvées) et les bascules SSL 3.
