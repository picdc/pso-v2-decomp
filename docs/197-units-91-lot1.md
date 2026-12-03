# Phase 94, lot 1 : SHC, `dricas_auth`, fonctions jamais tentées

Spec : `specs/093-near-1/`. Worktree `phase94-1`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single -macsave=0`. Mission : 62 fonctions de `dricas_auth` dont l'adresse n'apparaissait
dans aucun fichier de `tests/mwshc/`.

## 0. Résumé

| Objet (fichier) | Fonctions écrites | Prouvées | Near | Dont du brief |
|---|---|---|---|---|
| X.509/ASN.1, début 8C2301C8-8C2311EB (`dricas_x509.c`, nouveau) | 20 | **3** | 17 | 18 écrites : 2 prouvées, 16 near |

- **2 fonctions du brief prouvées** à l'octet : `x509_name_append` 8C2301F2 et
  `asn1_get_ia5string` 8C230932. `ssl_memchr` 8C2301C8 (déjà prouvée dans `dricas_ssl_leaf.c`)
  est recomparée en tête de l'objet.
- **17 near** (16 du brief et `asn1_get_length`, hors brief) : écarts au §3. Cinq d'entre elles
  ont un code identique à l'image ; seuls diffèrent des déplacements de pool ou de bsr, à cause
  des 6 octets de trop d'`asn1_time_to_seconds` (P9.503).
- **44 fonctions du brief non écrites** (§3, fin).
- docs/45 : **P9.500 à P9.504** (3 patterns observés ou prouvés, 1 méthode, 1 impasse) et 5 lignes
  d'index après la ligne P9.486.
- `symbols/proofs.csv` non touché. Aucune valeur de dump utilisée. Aucun script Ghidra.

## 1. Objets et îlots

- **Recensement** (P9.446) au brouillon sur 8C22F000-8C23A200 : pools lus et `bsr` sortants de
  chaque fonction. Résultats utiles :
  - objet X.509/ASN.1 : de `ssl_memchr` 8C2301C8 à `x509_parse_certificate` (fin 8C23184F).
    Tout y passe par `bsr` vers `asn1_get_tlv` 8C2305B2, `asn1_next` 8C230652 et
    `asn1_get_integer` 8C2306AC ; `asn1_get_printablestring` et `x509_parse_name` appellent
    `ssl_memchr` par `bsr`. Il faut donc l'objet entier, dans l'ordre.
  - poignée de main SSL 2, 8C2356B8-8C235DD3 : aucun `bsr` sortant (seul `ssl2_send_client_master_key`
    appelle `ssl2_generate_key_material` par `bsr`) ; le `bsr 8C235618` lu en 8C235914 est un mot
    de pool. Îlot autonome, à écrire d'un bloc (6 fonctions du brief, ~1,6 Ko).
  - dérivation de clés 8C235DD4 : `ssl_sha1_final_bytes` et `ssl3_generate_master_secret`, pool
    commun 8C235F46-8C235F6F.
  - couche d'enregistrement SSL 3, 8C236AB4-8C23781F : un seul objet (21 fonctions, `bsr`
    croisés), appels externes par `jsr`.
  - poignée de main SSL 3, 8C234A34-8C2352B1 : `ssl_client_handshake` appelle par `bsr`
    `ssl_handshake_init` 8C235570 : objet commun avec `dricas_ssl3_client.c` et
    `dricas_ssl_setup.c`.
  - miniwave : `waveMail_strcmp_nocase` (`bsr waveMail_tolower`), `waveMail_isalnum` (`bsr`
    vers `isalpha` et `isdigit`) imposent tout l'objet depuis 8C2387E4, donc la fonction absente
    de `functions.csv` en 8C238FEA (~1 420 octets).
- **Katana R10.1** : aucune bibliothèque SSL/X.509 dans le SDK. Seul `miniwave.obj` (libwave.a)
  guide la fin de miniwave : `waveMail_strcmp` et `waveMail_strcmp_nocase` y ont la même forme
  (l'image appelle `tolower` par `bsr`, R10.1 par `jsr`) ; `waveMail_strncmp` de l'image n'a pas
  l'assertion de R10.1.
- **Lecteur TLV** (`asn1_tlv`, 16 octets) : étiquette, taille totale (en-tête compris), longueur,
  pointeur de contenu. Longueur maximale 0x80000000 = sans borne. Erreurs : 0x105 (format),
  0x106 (valeur non reconnue, entier négatif), 0x107 (tampon trop court), 0x101 (nom).
- **Temps** : `asn1_time_to_seconds` accepte UTCTime de 11, 13, 15 ou 17 caractères (Z ou ±hhmm),
  années < 70 + 100, secondes depuis 1970 avec la table `int[2][12]` des jours avant le mois en
  8C2ED130 (nom proposé `x509_days_before_month`, absent de `globals.csv`). Bizarreries de
  l'image reproduites : la boucle finale contrôle s[0..10] (donc refuse le format de 11
  caractères), la boucle de 17 caractères lit jusqu'à s+18, et `+hhmm` est **ajouté**.
- **Clés RSA** au format RSAREF : `bits`, module 128, exposant public 128, exposant 128,
  `prime[2][64]`, `primeExponent[2][64]`, `coefficient[64]` (les `add #64` le montrent). Le
  nombre de bits vient des zéros de tête puis des décalages de l'octet de poids fort.
- **Nom distingué** : `x509_parse_attribute` écrit `CN="`, `L="`, `ST="`, `O="`, `OU="`, `C="`,
  `STREET="`, `Email="` (8C2ED190-8C2ED1C0), la valeur (PrintableString, IA5String ou T61String),
  puis `"` ; `x509_parse_name` sépare les RDN par `, ` (8C2ED1CC). Jeu PrintableString en
  8C343F85 (nom proposé `x509_printable_charset`).
- **Signatures** déduites de l'ordre des paramètres en pile : `asn1_get_bitstring(p, max, data,
  bits)`, `asn1_get_ia5string(p, max, maxlen, out)`, `x509_parse_attribute(p, max, rem, buf)` (les
  deux derniers passés par adresse à `x509_name_append`), `asn1_next(pp, int *rem)`.

## 2. Ce qui a fait correspondre

- Objet écrit d'un bloc dans l'ordre (P9.461).
- Retrait de `&x;` : SHC range seul les paramètres vivants à travers un `bsr` en bas du cadre
  (P9.500). `x509_name_append` correspond dès ce retrait ; dans les deux branches, le code de
  retour est affecté après la longueur dans le source (émission à rebours, P9.68).
- `if ((r = f()) != 0) return r;` (P9.501) ; `if ((ret = f()) == 0) { … } return ret;` (P9.502,
  `asn1_get_ia5string`).
- `*bits = --t.len * 8 - *t.data++;` (une seule expression) ; `out += n;` avant le second appel
  d'`asn1_get_integer` (taille juste).
- `asn1_next` : `int *rem` et champ `size` signé donnent le code de l'image (88 octets ici, 90
  dans l'image par le seul bourrage, P9.503).

## 3. Impasses et near (formes essayées)

- **`asn1_time_to_seconds`** (752 contre 746) : l'image sauve r10, range le caractère de fuseau
  en pile (`mov.l r0,@r15`, jamais relu) et partage des emplacements de pile entre variables
  (minute, caractère de fuseau, minutes du décalage ; mois et heures du décalage). Essayé :
  retours directs au lieu de `goto` (gagne 56 octets), variable de chiffre séparée, réemploi des
  variables, `? 1 : 0` pour l'année bissextile, boucles `for (…; p++)` à double lecture (764),
  `&c;` (758), `register` sur `p`, `d`, `tz` ou `sec` (742 à 760 ; `tz` donne 750, `sec` 742, mais
  le pool partagé avec `asn1_get_length` change alors). Cause de tous les écarts de position
  qui suivent.
- **Near de position** (code identique, P9.503) : `asn1_get_tlv`, `asn1_skip_tlv`, `asn1_next`,
  `asn1_get_bitstring`, `x509_get_attr_oid`. À relancer dès que la taille amont est juste.
- **`asn1_get_length`** (hors brief, taille juste) : la constante 4 du test est sortie de la
  boucle (étiquette dans le corps sans effet) et son pool porte les constantes de la fonction
  précédente.
- **`asn1_get_integer`** (taille juste) : r2 au lieu de r3 pour le test de l'octet nul.
- **`asn1_get_utctime`** (76 contre 74) : l'image garde `t.len` dans r5 pour l'appel et met le
  `return r` juste après l'appel. Essayé : retours plats (84), imbriqués (76), `!= 0` final (84).
- **`x509_parse_rdn`** (94, taille juste) : même écart de placement du `return r` ; `&&` entre
  les deux appels (94, ordre des paramètres en pile inversé), dernier test plat (102).
- **`x509_parse_attribute`** (676 contre 622) : l'image garde 0x107 dans r14 et partage les fins
  de cas deux à deux. Essayé : test après le `switch` (510), test par cas (694), variable
  `trunc = 0x107` (664), affectation dans la condition (676).
- **`asn1_get_t61string`** (110/112), **`asn1_get_printablestring`** (144/140),
  **`x509_parse_rsa_pubkey`** (212/208), **`x509_parse_rsa_privkey`** (472/472),
  **`x509_parse_algorithm_id`** (260/262), **`x509_parse_name`** (250/234) : structure juste,
  écrites une fois ; registres, temporaires de SHC en pile et positions à reprendre.
- **`waveMail_guess_kanji_code`** (8C239576, identique au membre R10.1) : essais au brouillon
  seulement (P9.504) ; non versé, car il faut aussi la fonction absente 8C238FEA (~1 420 octets)
  pour garder les `bsr` de la fin de miniwave.
- **Non écrits** (44 du brief) : fin de l'objet X.509 (`x509_parse_version`, `x509_parse_spki`,
  `x509_parse_validity`, `x509_get_context_bitstring`, `x509_parse_tbs_certificate`) ; magasin
  8C2318F8-8C231EF6 (6) ; poignée de main SSL 3 (5) et SSL 2 (6) ; `ssl_sha1_final_bytes`,
  `ssl3_generate_master_secret` ; couche d'enregistrement SSL 3 (13) ; `ua_auth_query` ;
  miniwave (`guess_kanji_code`, `strcmp_nocase`, `safe_mod`, `isalnum`, `wave_base64_encode`) ;
  `wave_gmtime`.

## 4. Points à vérifier par l'agent principal

- `symbols/proofs.csv` : 2 preuves nouvelles (`x509_name_append` 8C2301F2,
  `asn1_get_ia5string` 8C230932) et une recomparaison (`ssl_memchr` 8C2301C8) dans
  `tests/mwshc/shc/dricas_x509.c`.
- Globales proposées (absentes de `globals.csv`) : `x509_days_before_month` 8C2ED130 (`int[2][12]`),
  `x509_printable_charset` 8C343F85. Les chaînes `STREET="` 8C2ED1B4 et `Email="` 8C2ED1C0 n'ont
  pas de nom ; le fichier écrit les chaînes en littéraux (relocations masquées).
- Signatures : `asn1_get_bitstring(p, max, data, bits)` (ordre inverse de l'intuition),
  `asn1_next(pp, int *rem)`.
- Piste de reprise : la taille d'`asn1_time_to_seconds` (746) débloquerait cinq preuves d'un
  coup (P9.503) ; puis l'îlot SSL 2 8C2356B8-8C235DD3, autonome.
- docs/45 : P9.500-P9.504 après P9.486, index après la ligne P9.486.

## 5. Contrôles et auto-contrôle (graine 2026)

- `tools/run_proofs.sh` complet depuis le worktree et `python3 tools/check_proofs_symbols.py -v` :
  1353 fichiers attendus, **0 échec**, 0 erreur (14093 fonctions recompilées identiques) ;
  `dricas_x509.c` : 3/3. `check_proofs_symbols.py -v` : **0 contradiction**.
- Auto-contrôle : 20 éléments tirés (`random.seed(2026)`, `random.sample`) parmi 25 (3 `@addr`,
  17 near, 5 patterns). Noms relus contre `functions.csv` : 15/15 identiques ; `@addr` recomparés
  (`MATCH`, 3/3) ; tailles des near relues contre la sortie de `mw_compare.py` (12/12) ; P9.500,
  P9.501, P9.502 relus contre le désassemblage (8C230624, 8C23062E, 8C230946) et P9.504 contre les
  essais : **20/20** conformes.

## 6. Usage

Environ 1,3 M jetons (estimation), ~140 appels d'outils, ~2 h 30. Coût dominé par
`asn1_time_to_seconds` et `x509_parse_attribute` (formes essayées sans atteindre la taille).
