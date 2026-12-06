# 227 — Lot 1 (phase 123) : `near` SHC de l'ASK

_Chantier de `specs/122-near-4/`, lot 1. 12 fichiers de `tests/mwshc/shc/` (liste `lot1.txt`, ASK).
Méthode : forme saine d'abord (P8.2500), `permute.py` depuis elle, réduction au seul changement utile.
Pistes nouvelles : versions de SHC, ordre des fonctions, autos en pile par une adresse prise (P9.346).
Mission annexe : doublons d'`ask_number.c`. 2026-12-06. Brouillon : `scratch-1/` (non versionné)._

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` du lot (adresses distinctes, hors `ask_romaji_parse` sous `#if 0`) | 17 |
| Prouvées (`@addr`) | **0** |
| Écart réduit | 0 |
| Doublons retirés | `ask_number.c` (fichier entier : 4 `near`, 0 `@addr`) ; copie `near` d'`ask_dic_parse_words` dans `ask_dic_words.c` |
| Preuves perdues | 0 |
| Recherches `permute.py` | 10 (`--jobs 4`, 10 min chacune, deux files, graine 123) : ~100 minutes |
| Balayage des versions SHC | 12 fichiers × 10 versions = 120 compilations |
| Variantes écrites | 73 (toutes fonctions confondues) |
| Pattern versé | P9.1220 |

- `tools/run_proofs.sh` sur les 11 fichiers restants : 11 conformes, 0 échec, 131 fonctions identiques
  (inchangé). `check_proofs_symbols.py` : 0 contradiction.
- Aucun début nouveau, `symbols/` intact.

## 1. Doublons (mission annexe)

- **`ask_number.c` retiré.** Il ne portait aucune `@addr` : ses quatre fonctions (8C1F8D02
  `ask_learning_enabled`, 8C1F8D08 `ask_number_word`, 8C1F8D4C `ask_number_format`, 8C1F8ECE
  `ask_number_candidates`) et la fonction de 4 octets 8C1F8F60 sont recopiées à l'identique (texte
  égal, `diff` vide pour `ask_number_format`) en fin d'`ask_sysdic.c`, qui prouve 8C1F8D02, 8C1F8D08 et
  8C1F8ECE et garde 8C1F8D4C `near` (177 octets contre 178 seule). Compilé seul, l'objet commence à 0
  modulo 4 et décale le pool commun (P9.860) : il ne pouvait rien prouver. Aucune ligne de
  `symbols/proofs.csv` ne le cite. Son en-tête (description d'`ask_number_format`, pool 8C1F8F18,
  fonction 8C1F8F60) est reporté dans le commentaire d'`ask_sysdic.c`, qui ne nomme plus le fichier.
- **`ask_dic_words.c`** : la copie `near` d'`ask_dic_parse_words` (8C1F7ECC, même texte, mêmes
  32 octets) est retirée ; un commentaire renvoie à `ask_sysdic.c`. Les cinq `@addr` du fichier
  (feuilles sans pool, prouvées aussi dans `ask_sysdic.c`) restent : `proofs.csv` cite ce fichier
  pour elles (point 2 du § 4).

## 2. Pistes nouvelles

- **Versions de SHC** (P9.1220). Les douze fichiers passés par les dix autres versions de
  `tools/shc.sh`. De 5.1r04 à 5.1r13, mêmes octets partout. 5.1r03 fait tomber
  `ask_number_candidates` (8C1F8ECE) dans `ask_sysdic.c` : l'ASK est compilé par 5.1r04 au moins.
  Seul effet favorable : `ask_can_connect` à 66 octets avec 5.1r03 (68), version exclue. Aucune
  `near` levée ; aucun changement de compilateur.
- **Ordre des fonctions dans l'objet.** Les fichiers suivent déjà l'ordre de l'image ; déplacer une
  fonction décale les `bsr` et les pools des preuves voisines. Un essai sur `ask_can_connect`
  (`ask_conj_index` définie après elle, pour tester si SHC connaît les registres de l'appelée en
  `bsr`) : mêmes registres. Hypothèse rejetée.
- **Autos en pile par une adresse prise (P9.346).** `ask_number_format` : `&len;`, `&t;`, `&i;` et
  leurs paires : 289 à 360 octets (177 avant) ; `&len; &t;` donne la taille juste (386) mais
  314 octets. `ask_can_connect` : l'image garde `conj` en octet à `@r15` ; `&conj;` le met à
  `@(3,r15)` (paramètre K&R vu comme un `int`), ANSI ou copie locale `&cj` : 110 à 157 octets
  (68 avant). `ask_reading_to_codes` : `&out;` (l'image relit `d = out` depuis la pile) : 299
  octets. Aucune de ces formes n'aide : la pile de l'image vient de la pression sur les registres,
  pas d'une adresse prise.
- **`permute.py` depuis la forme actuelle, graine nouvelle** (123 au lieu du défaut des phases 120 et
  122) pour huit `near`, et depuis une forme plus saine pour `ask_extend_phrases`.

## 3. Tableau par `near`

Écart en octets faux (`mw_compare.py`, la `near` passée en `@addr` dans une copie). « Écrites » :
variantes écrites à la main ou par petit script ; « Bal. » : compilations de balayage (versions) ;
« Perm. » : minutes de `permute.py` ; « Saine » : forme de départ saine. Cause classée : registres,
délai, ordre, constante partagée, pile, autre.

| Adresse | Nom | Avant → après | Écrites | Bal. | Perm. | Saine | Forme essayée, cause de l'impasse |
|---|---|---|---:|---:|---:|---|---|
| 8C1F3CF8 | `ask_phrase_candidates` | 2 → 2 | 0 | 10 | 10 | non (saine en phase 122) | registres : r3 au lieu de r2 pour relire `first` (5 600 essais) |
| 8C1F80A2 | `ask_sysdic_lookup_exact` | 5 → 5 | 0 | 10 | 10 | non (saine en phase 122) | registres : len et kl échangés (r8/r9) (5 632 essais) |
| 8C1F79E4 | `ask_codes_to_sjis` | 6 → 6 | 0 | 10 | 10 | non | ordre : `i = 0` entre les deux rangements de paramètres (9 099 essais) |
| 8C1F9DD4 | `ask_seg_find_phrases` | 6 → 6 | 0 | 10 | 10 | déjà saine | ordre : zéro de r11 avant `mov r5,r10` (6 957 essais) |
| 8C1F5E2C | `caseD_14` | 7 → 7 | 6 | 10 | 10 | déjà saine | registres : r1 au lieu de r2 pour b et la queue commune (7 965 essais) |
| 8C1F7A96 | `ask_sjis_to_jis` | 7 → 7 | 3 | 10 | 10 | non | ordre : la copie `lo = w` est propagée (9 697 essais) |
| 8C1F9674 | `ask_analyze` | 7 → 7 | 0 | 10 | 10 | non | registres et délai : r12 au lieu de r11, `bf.s` au lieu de `bf` (6 912 essais) |
| 8C1F9034 | `comkan_kouho_kind` | 8 → 8 | 9 | 10 | 10 | déjà saine | registres et délai : adresse en r0, `add #6` hors créneau (7 308 essais) |
| 8C1F7ECC | `ask_dic_parse_words` | 32 → 32 | 0 | 10 | 10 | non (taille fausse saine) | registres et pile : permute.py sans gain (7 492 essais) |
| 8C1F9E7E | `ask_extend_phrases` | 32 → 32 | 18 | 10 | 10 | oui (sans artifice, 95) | autre : lecture `mov #3 ; add ; mov.b` puis `jsr ; nop` ; permute.py depuis la forme saine : 38 au mieux (8 548 essais) |
| 8C1F7D88 | `ask_sysdic_lookup` | 33 → 33 | 9 | 10 | 0 | non | registres : rotation r9/r10/r11 et cases de pile |
| 8C1F49BE | `ask_reading_to_codes` | 36 → 36 | 1 | 10 | 0 | non | constante partagée (pool du milieu plus grand dans l'image) et pile (`out` relu en pile) |
| 8C1F91A8 | `comkan_henkan` | 68 → 68 | 0 | 10 | 0 | non | pile (P9.346) |
| 8C1F560C | `ask_can_connect` | 68 → 68 | 20 | 10 | 0 | partiellement | registres et pile : `hin` brut en r14, `conj` en octet à `@r15` ; `&conj` le met à `@(3,r15)` |
| 8C1F46FC | `ask_reading_to_form` | 92 → 92 | 0 | 10 | 0 | non | registres |
| 8C1F8D4C | `ask_number_format` | 177 → 177 | 7 | 10 | 0 | non | pile et registres : sept cases de pile par pression (r8 à r14 pris) ; `&len; &t;` taille juste, 314 |
| 8C1F332C | `ask_connection_score` | 271 → 271 | 0 | 10 | 0 | non | registres et constante |
| 8C1F50B0 | `ask_romaji_parse` (`#if 0`) | — | 0 | 0 | 0 | — | non compilée ; pile (P9.346), inchangé |

## 4. Points à trancher

1. **Retrait d'`ask_number.c`** : sûr selon moi (aucune preuve, copie identique dans l'objet entier
   d'`ask_sysdic.c`). Les documents anciens (docs/193, 199, 202 à 204, 213, 223, 224, 226) le citent
   encore : ils datent d'avant, laissés tels quels.
2. **Doubles preuves d'`ask_dic_words.c`** : 8C1F7F7E, 8C1F7FB2, 8C1F8900, 8C1F891E et 8C1F8C9A sont
   prouvées dans `ask_dic_words.c` (hors objet) et dans `ask_sysdic.c` (objet entier). `proofs.csv`
   cite `ask_dic_words.c` pour ces cinq lignes. Retirer le fichier demanderait de réécrire ces lignes
   vers `ask_sysdic.c` : laissé à l'agent principal.
3. **`ask_extend_phrases`** : l'image passe l'octet du tampon sans `extu.b`
   (`mov.b @(r0,r8),r4` dans le créneau du `bsr`) ; `((char *)ask_segment_word_buffers)[p]` le
   reproduit (forme déjà admise ailleurs dans le fichier, ligne 343). Il manque ensuite une
   instruction : l'image lit `conj` et `cls` par `mov #3,r3 ; add r12,r3 ; mov.b @r3,r5` puis
   `jsr ; nop`. Non reproduit (14 formes d'accès, aides en ligne).

## 5. Écarts aux consignes

- `permute.py` relancé depuis la forme actuelle (et non depuis une forme saine) pour huit `near` :
  les recherches depuis la forme saine ont été faites en phase 122 (docs/226-near-3-lot1.md) ; seule
  la graine change. `ask_extend_phrases` part d'une forme plus saine (sans l'artifice `(&w->cls)[1]`).
- Plafonds respectés : 10 minutes de `permute.py` par `near`, au plus deux recherches en parallèle,
  au plus 21 variantes écrites par fonction, 10 compilations de balayage par fonction.
- Aucun pragma, aucun `volatile`, aucun `@flags` ni compilateur changé.
- Mission annexe étendue à la copie `near` d'`ask_dic_parse_words` dans `ask_dic_words.c` (même
  nature : copie sans preuve d'une fonction d'`ask_sysdic.c`).

## 6. Auto-contrôle

- 20 éléments tirés au hasard (graine 2026, `random.Random(2026).sample`) parmi les `@addr` et `near`
  des 11 fichiers : 20/20 (18 `@addr` justes, 2 `near` à l'écart noté en tête).
- Contrôle complet ensuite : les 17 `near` compilées ont l'écart mesuré en tête de leur commentaire
  (17/17). Chaque commentaire `near` porte une ligne « Phase 123 » avec les essais.

## 7. Coût

Environ 110 appels d'outils de 17 h 33 à 18 h 35, plus 10 recherches `permute.py` (~100 minutes de
calcul en deux files).
