# Phase 95, lot 2 : déblocages SHC de l'IME ASK (docs/198)

Spec : `specs/094-unblock-1/`. Compilateur : Hitachi SHC 5.1r13 (`-cpu=sh4 -endian=little
-fpu=single -macsave=0 -size`). Mission : trois `near` qui bloquent des groupes.

## 0. Bilan

- **5 preuves nouvelles** (`@addr` MATCH) :
  - `ask_score_rule_attached` 8C1F35F6 (`ask_score_rules.c`, 8/8) ;
  - `ask_phrase_merge` 8C1F9F94, `ask_seg_keep_length` 8C1F9FF8, `ask_seg_length` 8C1FA034,
    `ask_seg_save_length` 8C1FA062 (`ask_phrases.c`, 4/4, avant 0/0).
- **2 near ramenées à leur taille juste** :
  - `ask_match_affix_table` 8C1FA088 : 222 → 216 octets (image 216). Code et registres
    identiques. Restent 2 octets : les déplacements vers le pool 8C1FA198.
  - `ask_seg_first_candidate` 8C1F3A84 : 242 → 222 octets (image 222). Restent 8 octets : sg et bf
    permutés (r10/r11).
- Pool 8C1F3C62 en place : `ask_build_candidates` a maintenant sa taille et son pool justes, mais
  reste near (25 octets, voir §2.3).
- docs/45 : **P9.560 à P9.567**, insérées après P9.525 ; 8 lignes d'index après celle de P9.525.

## 1. Fichiers modifiés

- `tests/mwshc/shc/ask_phrases.c` : nouvelle `ask_match_affix_table`, 4 `near` passées en
  `@addr`, en-tête mis à jour.
- `tests/mwshc/shc/ask_candidates.c` : nouvelle `ask_seg_first_candidate`, commentaires des deux
  near mis à jour (22/22 inchangé).
- `tests/mwshc/shc/ask_score_rules.c` : `ask_score_rule_attached` prouvée (8/8).
- `docs/45-codegen-patterns.md` (P9.560 à P9.567), ce document.

## 2. Formes trouvées et essais

### 2.1 `ask_match_affix_table` (P9.560 à P9.563)

- La taille venait de la boucle interne. `m = *t++ - 1` en tête, `m--` en dernier dans le pas :
  l'en-tête tombe dans le test. Avec `for (m = …; ; m--)`, SHC fusionne les deux décréments (un
  `bra` de plus). Avec `--m`, il émet `dt`.
- `k++` et le test des octets dans un `else` après `if (r == 0)`. Cela règle la rotation r2/r3
  et le créneau `bt.s`.
- `register` sur t et q seulement : ils prennent r7 et r1, r prend r0. Les cinq autres locales
  vont dans r9 à r13, comme dans l'image.
- En-tête `t, m, q, k, r`, pas `q++, t++, r--, m--`. Constante 1 écrite telle quelle, sans
  locale `one`.
- Sans effet : ordre des déclarations, blocs locaux, types de m, r et k (pire), boucle `while`
  avec le succès après la boucle (163 octets d'écart).
- Écart restant : le pool 8C1FA198 est au milieu d'`ask_match_attached_chain` (premier jet,
  470 octets contre 444). La preuve de cette fonction attend celle d'`ask_match_attached_chain`.

### 2.2 `ask_seg_first_candidate` (P9.565, P9.566)

- La cause de w en pile n'était pas le partage de r14. C'était l'affectation dans la condition
  `best == 0 || (w = best->word) == 0 || …`. Écrite en instruction à part, w prend r14.
- Ensuite, SHC sortait l'adresse de `ask_candidate_text` dans un registre sauvé (+2 octets). Les
  appels écrits dans une condition `||` / `else if` l'en empêchent.
- `register` sur p, w et len, et `bf = f` avant `best = p` : seuls sg et bf restent permutés.
- Sans effet sur sg/bf : six ordres des trois initialisations ; `register` sur toutes les parties
  de {p, best, f, bf, w, q, sg} (128 compilations) ; ordre des déclarations ; `if/else` ou
  affectation de q à part pour la fréquence ; `if (sg->cands)`. Pire : raw en fin de fonction
  (226 octets), `ask_segment_table[seg]` au lieu de sg (238), c commun (224), boucle depuis
  `sg->phrases` (224).

### 2.3 `ask_build_candidates` (P9.567, hors mission directe)

- La taille et le pool sont justes. Écarts : r8 (adresse de `ask_cur_segment_len` ici,
  `ask_node_alloc` dans l'image), puis c et last permutés.
- La lecture `*(volatile long *)&ask_cur_segment_len` donne r8 juste (12 octets restent). Le
  pointeur de fonction local aussi (15 octets restent). Ces deux formes sont artificielles : non
  retenues. `volatile` sur la déclaration casse dix fonctions du fichier.

### 2.4 `ask_score_rule_attached` (P9.564)

- Le groupe C1/E1 s'écrit `return (k == 2) ? s + 5 : s;`. Le groupe C4 suit par un `if` simple
  (un `else if` décale les temporaires). L'étiquette `plus5` disparaît.

## 3. Points à vérifier par l'agent principal

- `symbols/proofs.csv` non touché : 5 preuves à ajouter (8C1F35F6, 8C1F9F94, 8C1F9FF8, 8C1FA034,
  8C1FA062).
- `ask_phrases.c` passe de 0 à 4 `@addr` : son `@unit-partial` reste justifié (5 near).
- `ask_match_affix_table` serait prouvée si `ask_match_attached_chain` 8C1FA160 avait sa taille
  juste (pool 8C1FA198).
- P9.565 à P9.567 ne sont observées que sur des near.
- Le lien `tools/external` n'est pas à commiter.

## 4. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1354 as expected: 1354 failed: 0
  errors: 0` ; 14 133 fonctions recompilées identiques ; 30 contre-épreuves.
- `python3 tools/check_proofs_symbols.py -v` : 14 072 fonctions prouvées, **0 contradiction**.
- Aucun processus laissé en cours.

## 5. Auto-contrôle (graine 2026)

20 éléments tirés (`random.seed(2026)`, `random.sample`) parmi les 95 `@addr`, `near` et `@sym`
des trois fichiers. Chacun a été relu contre `symbols/functions.csv` et `globals.csv` : **20/20
conformes** (10 `@addr`, 5 near, 5 `@sym`). Les `@addr` tirés sont MATCH à `mw_compare.py`.

Usage approximatif : ~115 appels d'outils, ~0,9 M jetons, ~1 h 30.
