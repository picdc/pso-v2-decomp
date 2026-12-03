# Phase 97, lot 2 : SHC, ASK (aiguillage `caseD_*`, segments ; dictionnaire non écrit)

Spec : `specs/096-shc-1/`. Worktree `phase97-2`. SHC 5.1r13, `-cpu=sh4 -endian=little -fpu=single
-macsave=0 -size`. Mission : 31 fonctions ASK jamais tentées. Aucun script Ghidra.

## 0. Bilan

- **13 preuves nouvelles** (`@addr` MATCH), toutes dans `tests/mwshc/shc/ask_cmd.c` : l'objet de
  l'aiguillage 8C1F5C28-8C1F6673, écrit d'un bloc dans l'ordre de l'image (P9.461).
  `caseD_13` 8C1F5D54, `ask_get_segment_text` 8C1F5DE4, `caseD_16` 8C1F5EEC, `caseD_18` 8C1F5F56,
  `caseD_1c` 8C1F609C, `caseD_1d` 8C1F60D2, `ask_pos_from_user` 8C1F626C, `caseD_20` 8C1F6290,
  `caseD_21` 8C1F6338, `caseD_22` 8C1F6456, `caseD_23` 8C1F64D8, `caseD_24` 8C1F6560,
  `caseD_25` 8C1F65D8. `caseD_1` (déjà prouvée) est recomparée à sa place (14/14 MATCH).
- **3 near du brief dans l'objet**, tailles et pools justes : `caseD_14` (9 octets), `caseD_19`
  (8 octets), `caseD_1e` (182 octets). `ask_dispatch` et `caseD_f` restent near (inchangées).
- **Segments** : nouvel objet `tests/mwshc/shc/ask_segwords.c` (8C1F9674-8C1F9D87), 7 fonctions en near,
  aucune preuve. 4 du brief (`ask_seg_bracket_span`, `ask_seg_match_affixes`, `ask_seg_find_words`,
  `ask_make_word_nodes`) plus `ask_analyze` (jamais écrite) et deux copies d'`ask_phrases.c`.
- **Dictionnaire** (13 fonctions du brief, 8C1F7D88-8C1F8B93) : **non écrit** (§3.2).
- Par lot : 13/31 prouvées, 7 near écrites, 13 non écrites (dont `caseD_14`, `caseD_19`,
  `caseD_1e` comptées en near).
- docs/45 : **P9.640 à P9.646** (après P9.605) et 7 lignes d'index (après celle de P9.605).

## 1. Fichiers

| Fichier | Objet | `@addr` | dont nouvelles | near |
|---|---|---:|---:|---:|
| `ask_cmd.c` (complété) | aiguillage 8C1F5C28-8C1F6673, entier | 14 | 13 | 5 |
| `ask_segwords.c` (nouveau) | segments 8C1F9674-8C1F9D87 | 0 | 0 | 7 |

`caseD_1` est déplacée de la tête du fichier à sa place (8C1F663C, avant le pool final).

## 2. Faits établis

- **Pools de l'aiguillage** : 8C1F5D2E (fin de `caseD_f`), 8C1F5F6A (créneau du `rts` de `caseD_18`,
  sert `caseD_13` à `caseD_18`), 8C1F61C6 (premier `bra` de `caseD_1e`), 8C1F6286 (après
  `ask_pos_from_user`), 8C1F636C (premier `bra` de `caseD_21`, sert `caseD_20` et `caseD_21`),
  8C1F6640 (fin). `caseD_f` (near) a 8 octets de moins (4 de code, 4 de pool) : écart multiple de 4,
  pool vide avant `caseD_13`, rien n'est décalé.
- **Formes** (P9.640 à P9.645) : aucune locale `register` dans cet objet ; l'ordre des déclarations
  des locales non `register` fixe parfois la pile (`caseD_25`, `caseD_23`) ; les commandes multiples
  sont des `switch` ; `t = f(); strcpy(d, t);` ; `else return 0;` (caseD_14) ; `g++;` puis `f(…, g)`.
- **caseD_20** (commande 32) : initialisation de l'IME. Efface deux tampons de 80 octets
  (`ask_compound_text`, `ask_compound_learn_text`), copie le nom du dictionnaire `p[0]` en 8C4F40C8
  (`"Dummy"` dans l'image), remet une vingtaine de globales, recopie `"  1."` et `"  残      "`
  (8C29573C, 8C295744) dans 8C4F4094 / 8C4F4098. 8C4F419C, 8C4F41A0 et 8C4F41A4 sont trois globales
  distinctes (littéraux séparés ; écrites en tableau, SHC partage la base dans r6).
- **ask_pos_from_user** : table d'octets en 8C29571C indexée par `n - 1` (1 à 30), -1 sinon.
- **caseD_1e** (commandes 30, 31) : convertit un mot SJIS en octets (`ask_is_sjis_char`,
  `ask_sjis_to_jis`, `ask_jis_to_byte`) dans `ask_learn_entry_text`, remplit une entrée {texte,
  longueur u16, 0, partie du discours, 0, valeur} et appelle `ask_dic_add_word` (30) ou
  `ask_dic_delete_word` (31). Codes : 0 succès, 1 drapeau invalide, 2 partie invalide, 3 caractère,
  4 refus, -1 absent.
- **Objet des segments** : `ask_analyze` appelle `ask_seg_find_phrases` (8C1F9DD4) et
  `ask_seg_find_words` appelle `ask_add_class_word` (8C1F9D88) par `bsr` : 8C1F9674-8C1FA31B est un
  seul objet ; le pool 8C1F9D58 n'est pas une fin de fichier (P9.646, nuance P9.166). Les copies
  d'`ask_seg_tail_length` et d'`ask_word_list_append` en fin d'`ask_phrases.c` compensent ce découpage.
- **Résultat du dictionnaire** en 8C50136C (`ask_seg_word_count` dans globals.csv, u16) : c'est une
  structure ASK_LOOKUP (longueur, référence +4, longueur de préfixe +8, nombre +12, mots +14).

## 3. Impasses (formes essayées)

### 3.1 near de l'aiguillage

- **caseD_14** : r1 au lieu de r2 pour cinq temporaires. Essais : ordres des déclarations,
  `switch (p[-1])`, `--`/`-=`, `++`/`+=`, `default`, accolades, `*p`.
- **caseD_19** : adresse d'`ask_get_text_range` chargée avant celle d'`ask_cur_segment` dans
  l'image, puis r3/r2 permutés pour deux appels. Essais : 720 ordres des déclarations (aucun effet),
  5 places de `cursor = n - 1`, locale t, `if` inversé, `+=` écrit long. L'ordre inverse des
  lectures de p[2..4] (`cnt`, `b`, `a`) a ramené l'écart de 18 à 8 octets.
- **caseD_1e** : SHC copie p dans r13 et met pos dans r9 ; l'image garde p dans r4, pos et v en pile
  (cadre de 24) et met les adresses des appels de la boucle dans r8 / r13. Essais : 128 parties
  `register`, 60 ordres des déclarations, `&pos; &v;` (cadre juste, p toujours copié), `if`
  englobant, octet de résultat en locale.

### 3.2 Dictionnaire non écrit

Les 13 fonctions (8C1F7D88-8C1F8B93) sont dans l'objet 8C1F7B64-8C1F8CFB. Aucune n'est un fragment
prouvable seul : `ask_word_list_insert` porte un pool dans son corps (8C1F84AC), les autres lisent un
pool partagé ou font `bsr` vers `ask_skip_coded_word`. Leur preuve suppose les tailles justes des near
qui précèdent : `ask_dic_lookup` (390 contre 358) et `ask_dic_parse_words` (198 contre 178). Faute
d'usage, aucune n'est écrite. `ask_sysdic_lookup` (324 octets) garde dix valeurs en pile : impasse
P9.346 attendue.

### 3.3 Segments

- `ask_analyze` : 570 octets contre 576 (+16 de pool). L'image garde end en pile, start dans r9, len
  dans r13 et relit `ask_analyze_mode` par le pool ; SHC garde son adresse dans r8. 122 parties
  `register` essayées (meilleur : 493 octets d'écart).
- `ask_seg_find_words` : premier jet (786 contre 768), `jsr` au lieu de `bsr` vers
  `ask_add_class_word`.
- `ask_seg_bracket_span`, `ask_seg_match_affixes`, `ask_seg_tail_length` : leurs pools (8C1F991C,
  8C1F9A90) dépendent des deux précédentes.
- `ask_make_word_nodes` : taille juste (108), 22 octets : zéro et tête permutés (r11/r12).

## 4. Points à vérifier par l'agent principal

- `symbols/proofs.csv` non touché : 13 preuves à ajouter (adresses du §0).
- `ask_cmd.c` : `caseD_1` déplacée (même adresse, même nom).
- P9.166 : nuance à porter (P9.646). Les bornes d'`ask_phrases.c` et d'`ask_segwords.c` sont à
  fusionner un jour en un seul fichier 8C1F9674-8C1FA31B.
- globals.csv : 8C50136C est une structure, pas un u16 ; 8C4F40C0, 8C4F40C4, 8C4F40C8, 8C4F96E4,
  8C4F96EC, 8C4F41A0, 8C4F41A4, 8C4F4098, 8C29571C sans nom (noms locaux sans `@sym` dans
  `ask_cmd.c`). 8C4F419C (`ask_dispatch_work_words`, `u32[4]`) n'est qu'un mot.
- `BRIEF-p97.txt` et le lien `tools/external` ne sont pas à commiter.

## 5. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1356 as expected: 1356 failed: 0
  errors: 0` ; 14 183 fonctions recompilées identiques ; 30 contre-épreuves.
- `python3 tools/check_proofs_symbols.py -v` : 14 122 fonctions prouvées, **0 contradiction**.
- Aucun processus laissé en cours.

## 6. Auto-contrôle (graine 2026)

20 éléments tirés (`random.seed(2026)`, `random.sample`) parmi les 110 `@addr`, `near` et `@sym` des
deux fichiers, relus contre `functions.csv` et `globals.csv`, les `@addr` contre `mw_compare.py` :
**20/20 conformes** (5 `@addr`, 2 near, 13 `@sym`).

Usage approximatif : ~125 appels d'outils, ~1,3 M jetons, ~2 h.
