# Phase 95, lot 1 : déblocages SHC (X.509, îlot SSL 2, division des grands entiers)

Spec : `specs/094-unblock-1`. Compilateur : SHC 5.1r13, `-cpu=sh4 -endian=little -fpu=single`.
Plage de patterns : P9.540 à P9.550 (docs/45).

## Résultats

| Fichier | Avant | Après | Remarque |
|---|---|---|---|
| `tests/mwshc/shc/dricas_x509.c` | 3/20 | 14/20 | objet passé en `-size` (P9.540) |
| `tests/mwshc/shc/dricas_ssl2.c` (nouveau) | — | 3/6 | îlot 8C2356B8-8C235DD3 écrit d'un bloc |
| `tests/mwshc/shc/dricas_bn_div.c` | 0/5 | 0/5 | commentaire `near` précisé |

Soit **14 fonctions prouvées de plus** (11 en X.509, 3 en SSL 2).

### 1. `asn1_time_to_seconds` (X.509)

- Taille juste : 746 octets (752 avant). Les cinq fonctions visées sont prouvées :
  `asn1_get_tlv`, `asn1_skip_tlv`, `asn1_next`, `asn1_get_bitstring`, `x509_get_attr_oid`.
- Six autres suivent : `asn1_get_length`, `asn1_get_integer`, `asn1_get_t61string`,
  `asn1_get_printablestring`, `x509_parse_rsa_pubkey`, `x509_parse_rsa_privkey`.
- La clé : l'objet est compilé avec `-size`. Sans lui, SHC sort les invariants de la boucle
  des années avant la garde (366 = 365 + 1), et r10 n'est jamais sauvé.
- `asn1_time_to_seconds` reste near : registres de la fin seulement (case de la table en r2 au
  lieu de r4, 60 en r7 et décalage en r3 au lieu de r4 et r14).
- Formes utiles : affectation dans la condition (P9.541), boucles d'indice réduites (P9.542),
  `goto bad` vers le bloc d'erreur du cas 15 (P9.543), `goto out` (P9.544), ordre des
  structures (P9.545), `else if` pour la rotation des temporaires (P9.442).

### 2. Îlot SSL 2 (`dricas_ssl2.c`)

- Six fonctions écrites d'un bloc dans l'ordre de l'image. Prouvées :
  `ssl2_generate_key_material`, `ssl2_send_client_finished`, `ssl2_get_server_finished`.
- `ssl2_get_server_hello` : 650 octets contre 652 (taille réelle, pool compris).
- `ssl2_send_client_master_key` : 578 contre 576.
- `ssl2_get_server_verify` : taille juste (100) ; len et clen permutés en pile.
- Les tailles de `functions.csv` (612 et 506) excluent les pools. Le pool de
  `ssl2_generate_key_material` est placé dans `ssl2_send_client_finished` (P9.549).
- Pas de bsr sortant. Le seul bsr interne va de `ssl2_send_client_master_key` à
  `ssl2_generate_key_material`.

### 3. `ssl_bn_divmod` (`dricas_bn_div.c`)

- Pas de progrès : 484 contre 486. Les drapeaux `-size` et `-macsave=0` ne changent rien.
- Diagnostic précisé : l'image range q en @20 et a en @16, puis réutilise l'emplacement de a
  pour ds.d ; qn va en @44, et l'adresse de `ssl_bn_sub_words` est gardée en r8. Ici, q est en
  @16, a en @20, qn dans l'emplacement de a, et dd dans r8. Le cadre fait 76 octets contre 80.
- `ssl_bn_norm_bits` et `ssl_bn_mod` restent donc bloquées (pool et bsr seuls).

## Formes essayées sans succès

- `asn1_time_to_seconds` : `&min;` (+12 octets), étiquette dans la boucle finale (+10), variable
  `leap`, expressions en ligne, type de t, réutilisation de `days` pour le décalage, ordre de
  l'expression. Aucune ne rend les registres de la fin.
- `asn1_get_utctime` : l'image garde t.len dans r5 (CSE) ; ici rechargé ou en r14.
- `x509_parse_algorithm_id` : cadre de 48 contre 44 avec `&n;`.
- `x509_parse_attribute` : 650 contre 622, non repris sous `-size`.
- `ssl2_get_server_verify` : bloc interne pour clen, affectation dans la condition, ordre des
  déclarations, `&clen;` avant l'appel. clen reste en @0.
- `ssl2_get_server_hello` : sept variantes du premier `switch` (corps séparés, `a = b = 0`,
  `case 0`, chaîne `if`). Aucune ne rend le `bra` de `default` de l'image. `q = p; p += certlen;`
  avant l'appel décale tout le cadre.
- `ssl2_send_client_master_key` : `while ((r = …) != 1)` (boucle retournée, +12), ordre des
  scalaires en déclaration (sans effet sur leur rang).

## Points à vérifier

- `-size` vaut sans doute pour d'autres objets `dricas_auth` : à essayer sur les near SHC
  de cet îlot (gain immédiat en X.509).
- Le rang en pile des scalaires reste inexpliqué (P9.550). C'est la cause commune des trois
  near SSL 2 et de `ssl_bn_divmod`.
- `dricas_ssl2.c` déclare sa propre structure `SSL` (champs 0x24 à 0x4E3C). Les noms des champs
  (challenge, conn_id, wkey, rkey, wiv, riv) viennent du rôle dans SSL 2 ; ils sont à rapprocher
  de `dricas_ssl_setup.c` (rcipher_next en 0x70 y est `short`, ici `unsigned short` : le
  `extu.w` de `ssl2_send_client_master_key` l'exige).
- `ssl_cipher_bulk` est déclaré avec un paramètre `unsigned short` (pas d'`extu.w` avant l'appel).

## Auto-contrôle (graine 2026, 20 éléments sur 31 étiquettes)

Tirage `random.seed(2026); random.sample(étiquettes, 20)` sur les étiquettes `@addr` et `near`
des trois fichiers, puis comparaison avec `mw_compare.py`.

| Fichier | Adresse | Fonction | Étiquette | Taille | Résultat |
|---|---|---|---|---|---|
| x509 | 8C230538 | asn1_get_length | @addr | 122 | MATCH |
| x509 | 8C2308E8 | asn1_get_utctime | near | 74 | DIFF |
| x509 | 8C230D30 | x509_parse_algorithm_id | near | 262 | DIFF |
| bn_div | 8C22F7AA | ssl_bn_mod | near | 46 | DIFF |
| ssl2 | 8C2356B8 | ssl2_get_server_hello | near | 650 | DIFF |
| bn_div | 8C22F890 | ssl_bn_mod_word | near | 114 | DIFF |
| x509 | 8C2306AC | asn1_get_integer | @addr | 128 | MATCH |
| x509 | 8C231102 | x509_parse_name | near | 234 | DIFF |
| ssl2 | 8C235C96 | ssl2_send_client_finished | @addr | 120 | MATCH |
| x509 | 8C230E36 | x509_parse_attribute | near | 650 | DIFF |
| x509 | 8C2309FC | asn1_get_printablestring | @addr | 140 | MATCH |
| x509 | 8C2310A4 | x509_parse_rdn | near | 94 | DIFF |
| ssl2 | 8C235944 | ssl2_send_client_master_key | near | 578 | DIFF |
| x509 | 8C230B58 | x509_parse_rsa_privkey | @addr | 472 | MATCH |
| x509 | 8C230A88 | x509_parse_rsa_pubkey | @addr | 208 | MATCH |
| ssl2 | 8C235D0E | ssl2_get_server_verify | near | 100 | DIFF |
| x509 | 8C2301C8 | ssl_memchr | @addr | 42 | MATCH |
| x509 | 8C230786 | x509_get_attr_oid | @addr | 354 | MATCH |
| x509 | 8C2301F2 | x509_name_append | @addr | 92 | MATCH |
| x509 | 8C23098C | asn1_get_t61string | @addr | 112 | MATCH |

20 sur 20 cohérents : chaque `@addr` correspond, chaque `near` diffère, et sa taille est celle
de son commentaire.
