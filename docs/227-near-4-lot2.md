# 227 — Lot 2 (phase 123) : `near` SHC des grands entiers, du DES, du MD5 et du X.509

_Chantier de `specs/122-near-4/`, lot 2. Dix fichiers de `tests/mwshc/shc/` (liste `lot2.txt`) : `dricas_bn_add.c`,
`dricas_bn_div.c`, `dricas_bn_dword.c`, `dricas_bn_mul.c`, `dricas_bn_shift.c`, `dricas_bn_sub.c`, `dricas_des.c`,
`dricas_md5.c`, `dricas_x509.c`, `dricas_x509_verify.c`. Troisième passage sur ces `near` (phases 119, 120, 122).
Méthode : forme saine d'abord (P8.2500), `permute.py` depuis elle, réduction au seul changement utile. Pistes
nouvelles : versions de SHC, options, ordre du pool commun. 2026-12-06. Brouillon : `scratch-2/` (non versionné)._

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` du lot | 19 adresses (10 fichiers) |
| Prouvées (`@addr`) | **0** |
| Écart réduit, toujours `near` | 4 : `ssl_word_mul` 50 → 37, `ssl_dw_div_word` 44 → 40, `asn1_get_utctime` 34 → 31, `ssl_bn_mul_word` 18 → 16 |
| Preuves perdues | 0 (`run_proofs.sh` : 10/10 fichiers conformes, 60 fonctions identiques) |
| Recherches `permute.py` | 14 de 10 minutes (deux files de `--jobs 4`) : 140 minutes |
| Variantes écrites | 155 |
| Balayages de script | 768 compilations (versions et options : 190 ; ordres d'instructions et formes : 578) |
| Patterns versés | P9.1240, P9.1241, P9.1242 |

- Aucun gain de preuve. Quatre baisses : ordre d'instructions indépendantes (deux, dont `ssl_word_mul`
  complété par `permute.py` depuis le nouvel ordre), copie d'une locale (`ssl_dw_div_word`) et `return` déplacé
  dans le bloc d'un test (`asn1_get_utctime`). Ce sont des formes ordinaires, de même sens (copies dans des locales, `int` → `unsigned int` sur
  un booléen 0/1).
- **Versions de SHC** : 5.1r03 à 5.1r11 donnent les mêmes octets que 5.1r13 sur les dix fichiers (sauf 5.1r03
  sur `dricas_des.c` et `dricas_x509.c`, pires). 5.0r26 à 5.1r01 sont nettement pires partout. 5.0r10 ne
  compile pas ces fichiers (sortie vide). Aucune raison de changer `@compiler`.
- **Options** : `-size`, `-speed`, `-macsave=0/1`, `-inline=0`, `-rtnext` ajoutées une à une : rien de mieux ;
  `-speed` et `-macsave=1` cassent les objets. `-loop`, `-noinline`, `-nosave_cont_reg` sont refusées par SHC.
  Aucun `@flags` changé.
- **Résultats de `permute.py`** : deux retenus après réduction (`ssl_word_mul` 45 → 38, réduit à quatre
  changements, 37 ; `ssl_dw_div_word` 44 → 20, réduit à la seule copie valide `qc = ql`, 40 : le reste lisait
  une copie périmée de `ml` dans le test de boucle). Les autres sont rejetés : temporaire lue avant d'être écrite (`ssl_bn_sub_word`,
  `mp_add_word`), `if` sans accolades autour d'une temporaire et `goto` déplacé (`asn1_get_utctime`), casts qui
  tronquent (`des_set_key`, `ssl_md5_transform`). P9.1125 se confirme.

- **Recherches `permute.py`** (seed 11 ou 31, 10 minutes chacune) : `ssl_bn_sub_word` 12 → 10 (rejeté),
  `ssl_des3_cbc_cipher` 16, `ssl_bn_lshift` 24, `mp_add_word` 22 → 8 (rejeté), `des_set_key` 192 → 130
  (rejeté), `ssl_md5_transform` 93 → 72 (rejeté), `asn1_get_utctime` 31 → 14 (rejeté), `des_pc2` 9,
  `x509_parse_attribute` 4, `ssl_verify_cert_chain` 13, `ssl_word_mul` 45 → 38 (retenu, réduit à 37),
  `ssl_bn_mul_word` 16, `ssl_dw_div_word` 44 → 20 (réduit à 40), `ssl_bn_mul` 27.

## Tableau par `near`

Écart en octets faux (`mw_compare.py`, la `near` passée en `@addr` dans une copie). « Écrites » : variantes écrites
à la main ou par petit script ; « Bal. » : balayages automatiques (versions et options de SHC comprises) ;
« Perm. » : minutes de `permute.py` de cette phase ; « Saine » : recherche lancée depuis une forme saine.

| Adresse | Nom | Avant → après | Écrites | Bal. | Perm. | Saine | Forme qui a marché, ou cause |
|---|---|---|---:|---:|---:|---|---|
| 8C230E36 | `x509_parse_attribute` | 4 → 4 | 5 | 19 | 10 | non (`&n` structurel) | registres : t.len relu pour l'appel au lieu de `mov r2,r5` ; passer `n` déplace les cases de pile (P9.873) |
| 8C232CEE | `des_pc2` | 9 → 9 | 19 | 19 | 10 | déjà saine | registres : l'image saute r13 et r10 (deux registres fantômes), 0 dans r1 |
| 8C2300D4 | `ssl_bn_sub_word` | 12 → 12 | 11 | 19 | 10 | déjà saine | délai : ordre du prologue (72, 1, `a->d`, `w`, adresse, 0) |
| 8C231CA0 | `ssl_verify_cert_chain` | 13 → 13 | 1 | 37 | 10 | non (phase 122 : 17) | registres : adresses de `asn1_skip_tlv` et `x509_parse_certificate` échangées (r9/r12) |
| 8C23024E | `asn1_time_to_seconds` | 14 → 14 | 0 | 139 | 0 | déjà saine | ordre : cases de pile de `mon`, `day`, `hour` (P9.1026) |
| 8C2330EC | `ssl_des3_cbc_cipher` | 16 → 16 | 4 | 19 | 10 | déjà saine | délai : 0x80 chargé avant l'empilement de l'IV au 2e appel |
| 8C22FE70 | `ssl_bn_mul_word` | 18 → **16** | 0 | 139 | 10 | oui (phase 122) | `lo = 0;` en tête, avant `rp = r; len = an + 1;` (balayage de 120 ordres) ; reste : constante partagée (pool commun de `ssl_bn_mul`, P9.1240) |
| 8C22F530 | `mp_add_word` | 22 → 22 | 10 | 35 | 10 | non (`register` nécessaire) | registres : w et le compteur échangés (r14/r0) |
| 8C22FF40 | `ssl_bn_lshift` | 24 → 24 | 6 | 163 | 10 | déjà saine (z nécessaire) | registres : `p` dans r13 au lieu de r6, `words` dans r12 |
| 8C230D30 | `x509_parse_algorithm_id` | 24 → 24 | 13 | 19 | 0 | non (`&n` structurel) | ordre : la copie de t.len pour `waveMail_memcmp` a sa propre case (@12) ; l'image la met dans celle de `n` (@8) |
| 8C22F498 | `mp_add` | 26 → 26 | 11 | 19 | 0 | oui (phase 122) | registres : seconde boucle (compteur r7, `s` dans r12), r10 sauté |
| 8C22FD9C | `ssl_bn_mul` | 27 → 27 | 26 | 111 | 10 | oui (43) | constante partagée : `ssl_dw_add` hissée dans r8 par l'image, ici `ssl_word_mul` (P9.1240) |
| 8C2308E8 | `asn1_get_utctime` | 34 → **31** | 15 | 19 | 10 | = | `== 0 return 0; out: return r;` dans le bloc (P9.1241) ; reste : t.len relu (délai) |
| 8C22F9BC | `ssl_dw_div_word` | 44 → **40** | 3 | 35 | 10 | non (phase 120) | copie `qc = ql` pour la seconde moitié (réduction de `permute.py`) ; reste : registres ch/cl (r10/r11) et cases de pile |
| 8C22F966 | `ssl_word_mul` | 50 → **37** | 20 | 55 | 10 | oui (56 sans `register`) | `l += v;` avant `h = ah * bh;`, `al` avant `bh` en tête (45), puis `permute.py` réduit à trois copies (`ac = a` pour `ah`, `alc = al`, `blc = bl` pour les produits) et `unsigned int c` (P9.1242) ; reste : registres (ah/al échangés, `v` en pile) |
| 8C22F7D8 | `ssl_bn_div_word` | 50 → 50 | 5 | 39 | 0 | non (phase 120) | registres : `p` en pile et `qp` dans r8 dans l'image (inverse ici) |
| 8C23356A | `ssl_md5_transform` | 93 → 93 | 1 | 19 | 10 | = | ordre : cases de pile de `aa` et `cc`, pas 1 et 4 de la première boucle |
| 8C230052 | `ssl_bn_rshift` | 97 → 97 | 0 | 19 | 0 | — | autre : l'image ne réduit pas les indices en pointeurs (P9.123) |
| 8C232ACC | `des_set_key` | 192 → 192 | 5 | 19 | 10 | déjà saine | autre : l'image relit `eshift[i]` deux fois pour d ; `*p` et `*p++` le donnent mais changent la taille (301 à 307) |

« Bal. » compte, pour chaque `near`, les 19 compilations de versions et d'options de son fichier, plus ses
balayages propres (ordres d'instructions, formes de `ssl_bn_mul`). Les écarts sont mesurés après intégration.

## Constats

- **L'ordre d'instructions indépendantes compte encore.** Deux baisses partent d'un balayage d'ordres
  (`ssl_bn_mul_word` : 120 ordres de la tête ; `ssl_word_mul` : place du produit haut et 24 ordres de la tête). `permute.py` mute l'ordre
  aussi, mais sa recherche locale ne les avait pas trouvés en 10 minutes (phase 122). Un balayage exhaustif
  d'un petit bloc d'affectations indépendantes coûte peu (120 compilations en ~1 minute avec six processus).
  Ailleurs (`ssl_bn_div_word`, `ssl_dw_div_word`, `ssl_bn_lshift`, `mp_add_word`, `asn1_time_to_seconds`,
  `ssl_verify_cert_chain`, tête de boucle de `ssl_bn_mul`), la forme actuelle est déjà la meilleure.
- **Pool commun `ssl_bn_mul` / `ssl_bn_mul_word`** (P9.1240) : avec l'ordre du pool de l'image, la voisine passe de
  18 à 9 octets (mesure faite avant le nouvel ordre de sa tête). Le choix de l'adresse hissée par `ssl_bn_mul` est la
  clé des deux `near`. La forme saine le donne, mais seulement sans la copie `n = bn; &n;` qui fixe la taille.
- **Cases de pile** (`x509_parse_algorithm_id`) : la copie de `t.len` pour `waveMail_memcmp` prend une case
  à part ; l'image la range dans celle de `n`, morte à ce point. SHC 5.1r13 ne partage pas cette case.
- **Registres fantômes** (`des_pc2`, `mp_add`) : l'image saute des registres sauvés (r13 et r10 ; r10). Aucune
  forme essayée ne les reproduit (variables de plus, `register` sur les paramètres, bornes en locale).

## Points à trancher

1. **Ordres d'instructions et copies versés** (`ssl_word_mul`, `ssl_bn_mul_word`, `ssl_dw_div_word`),
   `unsigned int c` sur un booléen 0/1 (`ssl_word_mul`) et `return` déplacé (`asn1_get_utctime`) : même sens,
   formes ordinaires, dans des `near`. Gardés.
2. **Copie d'une adresse de fonction dans une locale** (`add = ssl_dw_add;` puis `add(...)`) : donne l'ordre du
   pool de l'image et 9 octets à `ssl_bn_mul_word`, mais `ssl_bn_mul` passe à 34. Non versée. À trancher si une
   telle copie est admise un jour (elle n'oriente que l'allocation).
3. **5.0r10** ne compile pas ces fichiers (sortie vide de `tools/shc.sh`). Non diagnostiqué ; les autres 5.0 sont
   bien pires, la piste semble close.

## Écarts aux consignes

- Aucun. Plafonds tenus : 26 variantes écrites au plus par `near` (`ssl_bn_mul`, avec les essais sur
  `ssl_bn_mul_word`), 10 minutes de `permute.py` par `near` au plus, deux recherches en parallèle au plus,
  163 compilations de balayage au plus par fonction (`ssl_bn_lshift`).
- Aucun pragma, aucun `volatile`, aucun `@flags` ni `@compiler` changé, aucun `-lang=cpp`, aucune structure
  locale, aucune écriture morte nouvelle. Rien de `symbols/` touché.

## Auto-contrôle

20 éléments tirés au hasard (graine 2026, `random.Random(2026).sample`) parmi les 19 écarts en tête des
commentaires `near` et les 19 écarts « après » du tableau, comparés à la mesure finale de `mw_compare.py` :
**20/20**. Contrôle complet ensuite : 19/19 commentaires ont l'écart mesuré en tête. `run_proofs.sh` sur les
dix fichiers : 10/10 conformes, 0 échec.

## Fichiers modifiés

- `tests/mwshc/shc/dricas_bn_dword.c` (`ssl_word_mul` : ordre et copies ; `ssl_dw_div_word` : copie), `tests/mwshc/shc/dricas_bn_mul.c`
  (`ssl_bn_mul_word` : ordre), `tests/mwshc/shc/dricas_x509.c` (`asn1_get_utctime`) ; commentaires `near` des
  dix fichiers (écart en tête, note de phase 123).
- `docs/45-codegen-patterns.md` : P9.1240, P9.1241, P9.1242 et trois lignes d'index.
- `docs/227-near-4-lot2.md` (ce document).
