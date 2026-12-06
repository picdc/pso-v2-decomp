# 228 — Lot 4 (phase 124) : `near` SHC de l'ASK, des grands entiers, du DES, du MD5 et du X.509

_Chantier de `specs/123-near-5/`, lot 4. Vingt fichiers de `tests/mwshc/shc/` (liste `lot4.txt`). Quatrième passage
sur ces `near` (phases 119, 120, 122, 123). Piste principale : locales de bloc remontées en tête, ou descendues dans
leur bloc (P8.2580). Puis `permute.py` (graine nouvelle 1240, `--jobs 2`, 10 minutes). 2026-12-06, 21 h 34 à 23 h 10.
Brouillon : `scratch-4/` (non versionné)._

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` du lot (adresses distinctes, hors `ask_romaji_parse` sous `#if 0`) | 36 |
| Prouvées (`@addr`) | **0** |
| Écart réduit | 0 |
| Forme changée à écart égal | 1 (`ask_codes_to_sjis`, 6 → 6) |
| Preuves perdues | 0 |
| Balayage portée des locales (script `sweep.py`) | 1 532 compilations sur 36 `near` (lancé deux fois, mêmes résultats), plus 63 sur une `@addr` témoin |
| Variantes écrites | 53 sur les `near` (plus 2 sur la témoin) |
| Recherches `permute.py` | 16 de 10 minutes (deux files de `--jobs 2`, graine 1240) : 160 minutes |
| Pattern versé | P9.1280 |

## 1. Piste principale : portée des locales (P8.2580 en SHC)

- **Constat** : ces vingt fichiers n'ont aucune locale déclarée dans un bloc. Les passages précédents ont tout déclaré
  en tête. La remontée est donc sans objet ; j'ai essayé l'inverse : descendre chaque locale de tête dans un bloc qui
  contient tous ses usages.
- **Balayage** (`sweep.py`, brouillon) : pour chaque `near`, chaque locale de tête descendue dans chacun des blocs
  candidats (du plus large au plus profond), puis toutes les combinaisons de locales descendues au plus profond
  (plafond 300 par fonction, atteint pour `ask_analyze`, `ssl_bn_mul` et `ask_reading_to_form`). **1 532 variantes,
  0 octet changé**, sur les 36 fonctions. La mesure est sensible : échanger deux affectations dans
  `ask_codes_to_sjis` donne 10 octets au lieu de 6 ; une locale inutilisée ajoutée ne change rien.
- **Contre-épreuve sur une `@addr` à locales de bloc** : `x509_get_context_bitstring` (8C2313C8, deux blocs à
  `data`, `bits`, `c`). Remonter les locales d'un bloc en tête, en fin ou en début des déclarations : 62 variantes
  compilables, toutes justes. Fusionner les deux blocs en un seul jeu de locales (adresse prise) : cadre de 236 au
  lieu de 240, 181 octets faux. SHC donne une case de pile à chaque locale dont l'adresse est prise, sans recouvrir
  les blocs.
- **Couper une locale en deux** (`r` puis `r2` après la boucle, `ask_seg_find_phrases`) : mêmes octets.
- **Lecture** (P9.1280) : SHC 5.1r13 alloue les registres par plages de vie. La portée et l'identité des variables
  n'y comptent pas, au contraire de mwshc (P8.2580). Piste close pour SHC.

## 2. Autres essais

- **`ask_codes_to_sjis`** (6) : `for (i = 0, p = dst; i < n; )` met `i = 0` entre les deux rangements de paramètres et
  la relecture de `dst` dans le créneau du `bra`, comme l'image. Reste `mov r4,r12` (`s = src`) rangé en fin de
  prologue. 22 ordres de tête et formes du `for`, 6 jeux de `register` : 6 au mieux. Forme gardée (même sens, même
  écart, autre reste) et `permute.py` lancé depuis elle : 6.
- **`ssl_bn_sub_word`** (12) : 13 formes de boucle (incrément à virgule, `*p = y = x - c`, `goto` vers l'appel,
  `do`/`while`, `i <= 71`, ordre des déclarations) : 12 au mieux. `permute.py` retrouve les 10 octets de la phase 123
  par une temporaire lue avant d'être écrite : rejeté.
- **`ask_sjis_to_jis`** (7) : sept formes d'affectation en chaîne (`lo = (w = c)`, `h = (w = c) >> 8`, …) pour que
  `lo` soit lu dans la copie : 7 au mieux.
- **`ask_phrase_candidates`** (2) : `int k` inutilisée retirée, copie de `first`, tableau `fl[2]` pour `first` et
  `last` (cadre changé, 214) : rien.
- **Ordre des fonctions dans l'objet** : non repris (lot 1 de la phase 123 : sans effet ; les fichiers suivent
  l'ordre de l'image).
- **Autos en pile (P9.346)** : non repris ; le lot 1 de la phase 123 l'a balayé sans gain.

## 3. Tableau par `near`

Écart en octets faux (`mw_compare.py`, la `near` passée en `@addr` dans une copie). « Écrites » : variantes écrites à
la main ou par petit script ; « Bal. » : compilations du balayage de portée ; « Perm. » : minutes de `permute.py` de
cette phase ; « Saine » : point de départ de `permute.py` ; « Remontée » : descente essayée (aucune locale de bloc à
remonter). Cause classée : registres, délai, ordre, constante partagée, pile, autre.

| Adresse | Nom | Avant → après | Écrites | Bal. | Perm. | Saine | Remontée | Cause de l'impasse |
|---|---|---|---:|---:|---:|---|---|---|
| 8C1F3CF8 | `ask_phrase_candidates` | 2 → 2 | 3 | 34 | 10 (8013 essais) | non (forme gardée) | descente : oui ; remontée : sans objet | registres : r3 au lieu de r2 pour relire `first` ; `k` retiré, copie de `first`, tableau `fl[2]` (214, cadre changé) : rien |
| 8C230E36 | `x509_parse_attribute` | 4 → 4 | 0 | 2 | 10 (6186 essais) | non (forme gardée) | descente : oui ; remontée : sans objet | registres : `t.len` relu pour l'appel (inchangé) |
| 8C1F80A2 | `ask_sysdic_lookup_exact` | 5 → 5 | 0 | 19 | 10 (6770 essais) | non (forme gardée) | descente : oui ; remontée : sans objet | registres : `len` et l'octet `p[2]` étendu échangés (r9/r8) |
| 8C1F79E4 | `ask_codes_to_sjis` | 6 → 6 | 28 | 5 | 10 (9065 essais) | non (forme gardée) | descente : oui ; remontée : sans objet | ordre : `for (i = 0, p = dst; ...)` place `i = 0` et la relecture de `dst` comme l'image (gardée) ; reste `s = src` en fin de prologue |
| 8C1F9DD4 | `ask_seg_find_phrases` | 6 → 6 | 2 | 4 | 10 (7327 essais) | déjà saine | descente : oui ; remontée : sans objet | ordre : zéro de r11 avant `mov r5,r10` ; couper `r` en deux locales : rien |
| 8C1F5E2C | `caseD_14` | 7 → 7 | 0 | 18 | 10 (8282 essais) | déjà saine | descente : oui ; remontée : sans objet | registres : r1 au lieu de r2 pour `b` et la queue commune |
| 8C1F7A96 | `ask_sjis_to_jis` | 7 → 7 | 7 | 1 | 10 (9443 essais) | non (forme gardée) | descente : oui ; remontée : sans objet | registres : la copie `lo = w` est propagée ; 7 formes d'affectation en chaîne : 7 au mieux |
| 8C1F9674 | `ask_analyze` | 7 → 7 | 0 | 300 | 10 (7797 essais) | non (forme gardée) | descente : oui ; remontée : sans objet | registres et délai : r12 au lieu de r11, `bf.s` au lieu de `bf` |
| 8C1F9034 | `comkan_kouho_kind` | 8 → 8 | 0 | 1 | 10 (9055 essais) | déjà saine | descente : oui ; remontée : sans objet | registres et délai : adresse en r0, `add #6` hors créneau |
| 8C232CEE | `des_pc2` | 9 → 9 | 0 | 4 | 10 (9226 essais) | déjà saine | descente : oui ; remontée : sans objet | registres : deux registres sauvés sautés par l'image (r13, r10) |
| 8C2300D4 | `ssl_bn_sub_word` | 12 → 12 | 13 | 4 | 10 (10362 essais) | déjà saine | descente : oui ; remontée : sans objet | délai : ordre du prologue (72, 1, `a->d`, `w`, adresse, 0) ; 13 formes de boucle : 12 au mieux ; `permute.py` : 10 par une temporaire lue avant d être écrite, rejeté |
| 8C231CA0 | `ssl_verify_cert_chain` | 13 → 13 | 0 | 4 | 10 (9247 essais) | non (forme gardée) | descente : oui ; remontée : sans objet | registres : adresses d'`asn1_skip_tlv` et `x509_parse_certificate` échangées (r9/r12) |
| 8C23024E | `asn1_time_to_seconds` | 14 → 14 | 0 | 2 | 10 (7563 essais) | déjà saine | descente : oui ; remontée : sans objet | ordre : cases de pile (P9.1026) |
| 8C22FE70 | `ssl_bn_mul_word` | 16 → 16 | 0 | 2 | 10 (14571 essais) | non (forme gardée) | descente : oui ; remontée : sans objet | constante partagée : pool commun de `ssl_bn_mul` (P9.1240) |
| 8C2330EC | `ssl_des3_cbc_cipher` | 16 → 16 | 0 | 1 | 10 (11787 essais) | déjà saine | descente : oui ; remontée : sans objet | délai : 0x80 chargé avant l'empilement de l'IV |
| 8C22F530 | `mp_add_word` | 22 → 22 | 0 | 2 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | registres : w et le compteur échangés |
| 8C22FF40 | `ssl_bn_lshift` | 24 → 24 | 0 | 2 | 0 | déjà saine | descente : oui ; remontée : sans objet | registres : `p` dans r13, `words` dans r12 |
| 8C230D30 | `x509_parse_algorithm_id` | 24 → 24 | 0 | 1 | 10 (8144 essais) | non (forme gardée) | descente : oui ; remontée : sans objet | pile : copie de `t.len` dans sa propre case ; le 15 de `permute.py` est faux (copie `_t = r` avant le `return` : fonction coupée, 22 octets compilés au lieu de 262), rejeté |
| 8C22F498 | `mp_add` | 26 → 26 | 0 | 2 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | registres : seconde boucle, r10 sauté |
| 8C22FD9C | `ssl_bn_mul` | 27 → 27 | 0 | 300 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | constante partagée : adresse hissée (P9.1240) |
| 8C2308E8 | `asn1_get_utctime` | 31 → 31 | 0 | 1 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | délai : `t.len` relu |
| 8C1F9E7E | `ask_extend_phrases` | 32 → 32 | 0 | 1 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | autre : lecture `mov #3 ; add ; mov.b` puis `jsr ; nop` |
| 8C1F7ECC | `ask_dic_parse_words` | 32 → 32 | 0 | 1 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | registres et pile (P9.346) |
| 8C1F7D88 | `ask_sysdic_lookup` | 33 → 33 | 0 | 132 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | registres : rotation r9/r10/r11 |
| 8C1F49BE | `ask_reading_to_codes` | 36 → 36 | 0 | 7 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | constante partagée et pile |
| 8C22F966 | `ssl_word_mul` | 37 → 37 | 0 | 1 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | registres : ah/al échangés, `v` en pile |
| 8C22F9BC | `ssl_dw_div_word` | 40 → 40 | 0 | 1 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | registres et pile |
| 8C22F7D8 | `ssl_bn_div_word` | 50 → 50 | 0 | 2 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | registres : `p` en pile, `qp` dans r8 |
| 8C1F91A8 | `comkan_henkan` | 68 → 68 | 0 | 137 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | pile (P9.346) |
| 8C1F560C | `ask_can_connect` | 68 → 68 | 0 | 1 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | registres et pile (`conj` en octet à `@r15`) |
| 8C1F46FC | `ask_reading_to_form` | 92 → 92 | 0 | 300 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | registres |
| 8C23356A | `ssl_md5_transform` | 93 → 93 | 0 | 1 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | ordre : cases de pile de `aa` et `cc` |
| 8C230052 | `ssl_bn_rshift` | 97 → 97 | 0 | 2 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | autre : indices non réduits en pointeurs (P9.123) |
| 8C1F8D4C | `ask_number_format` | 177 → 177 | 0 | 35 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | pile et registres (P9.346) |
| 8C232ACC | `des_set_key` | 192 → 192 | 0 | 3 | 0 | déjà saine | descente : oui ; remontée : sans objet | autre : `eshift[i]` relu deux fois |
| 8C1F332C | `ask_connection_score` | 271 → 271 | 0 | 1 | 0 | non (forme gardée) | descente : oui ; remontée : sans objet | registres et constante |

## 4. Points à trancher

1. **`ask_codes_to_sjis`** : forme `for (i = 0, p = dst; i < n; )` gardée à écart égal (6). Même sens. Elle déplace
   le reste vers `s = src` ; à garder ou à rendre selon la préférence de l'agent principal.
2. **Piste « portée des locales » close pour SHC** (P9.1280). Le balayage de la mutation prévue en US1 pour SHC ne
   devrait rien donner sur ces fichiers ; à vérifier sur les autres lots SHC avant de l'y lancer.
3. **`permute.py` depuis la forme gardée** et non depuis une forme saine : les recherches depuis la forme saine ont
   été faites en phases 122 et 123 ; seule la graine change (1240).

## 5. Écarts aux consignes

- Aucun pragma, aucun `volatile`, aucune structure locale, aucune écriture morte, aucun `@flags` ni `@compiler`
  changé. Rien de `symbols/` touché. Aucun début nouveau.
- Plafonds tenus : 28 variantes écrites au plus (`ask_codes_to_sjis`), 10 minutes de `permute.py` par `near` au
  plus, deux recherches en parallèle, 300 compilations de balayage au plus par fonction (le balayage a été relancé une
  fois pour compter les scores ; même résultat, non compté deux fois).
- 20 `near` sans recherche `permute.py` cette phase (temps) : les plus grands écarts, déjà cherchés en phases 122 et
  123.

## 6. Auto-contrôle

- 20 éléments tirés au hasard (graine 2026, `random.Random(2026).sample`) parmi les 36 `near` : écart en tête du
  commentaire, écart du tableau et mesure finale de `mw_compare.py` égaux : **20/20**. Contrôle complet ensuite :
  36/36 écarts inchangés par rapport à la liste de départ.
- `tools/run_proofs.sh` sur les vingt fichiers : 20/20 conformes, 0 échec, 186 fonctions identiques.

## 7. Fichiers modifiés

- `tests/mwshc/shc/ask_code.c` : forme du `for` d'`ask_codes_to_sjis` ; commentaires `near`.
- Commentaires `near` (ligne « Phase 124 ») : `ask_candidates.c`, `ask_cmd.c`, `ask_code.c`, `ask_comkan.c`,
  `ask_conn.c`, `ask_phrases.c`, `ask_reading.c`, `ask_score_rules.c`, `ask_sysdic.c`, `dricas_bn_add.c`,
  `dricas_bn_div.c`, `dricas_bn_dword.c`, `dricas_bn_mul.c`, `dricas_bn_shift.c`, `dricas_bn_sub.c`,
  `dricas_des.c`, `dricas_md5.c`, `dricas_x509.c`, `dricas_x509_verify.c` (`ask_romaji.c` inchangé).
- `docs/45-codegen-patterns.md` : P9.1280 et sa ligne d'index.
- `docs/228-near-5-lot4.md` (ce document).
