# Phase 94, lot 2 : SHC, `access_ppp_tcp` (candidats ASK) et `hitachi_libc` jamais tentés

Spec : `specs/093-near-1/`. Worktree `phase94-2`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single -macsave=0 -size`. Mission : fonctions jamais tentées (brief de 66 fonctions
d'`access_ppp_tcp` et 4 objets C de `hitachi_libc`), pas de reprise des near connues. Aucun script
Ghidra.

## 0. Résumé

- **15 fonctions nouvelles prouvées à l'octet**, toutes dans un fichier nouveau,
  `tests/mwshc/shc/ask_candidates.c` : l'objet des candidats ASK 8C1F3A84-8C1F46AF, écrit d'un bloc
  dans l'ordre de l'image (P9.461).
  - 12 du brief : `ask_candidate_seek`, `ask_free_candidate_sources`, `ask_make_kana_form`,
    `ask_set_kana_form`, `ask_merge_candidates`, `ask_snapshot_candidates`,
    `ask_append_unique_candidate`, `ask_format_count3`, `ask_candidate_text_codes`, `ask_next_page`,
    `ask_prev_page`, `ask_prev_candidate_wrap`.
  - 3 hors brief : `ask_candidate_seen` (8C1F418C, jamais prouvée ; son adresse était citée dans
    `ask_candlist.c`), `ask_candidate_width` et `ask_candidate_nth` (near de `ask_candlist.c`,
    prouvées ici car le pool 8C1F42CE retombe à sa place).
- 7 preuves anciennes recomparées dans le même fichier (`ask_raw_candidate`, `ask_new_candidate`,
  `ask_copy_sjis_n`, `ask_candidate_next_b`, `ask_candidate_next`, `ask_list_last`,
  `ask_candidate_count`) : 22 `@addr`, 22 MATCH.
- **7 near** documentés (5 du brief), plus une fonction absente de `functions.csv` (8C1F4634).
- Par objet du brief : `access_ppp_tcp` 12/66 ; `hitachi_libc` 0/4 (non tentés, §3.3).
- docs/45 : **P9.520 à P9.525** et 6 lignes d'index (après la ligne P9.486).

## 1. Objet et chiffres

| Fichier | Plage | `@addr` (MATCH) | dont nouvelles | near |
|---|---|---:|---:|---:|
| `ask_candidates.c` (nouveau) | candidats 8C1F3A84-8C1F46AF, objet entier | 22 | 15 | 7 (+1 sans nom) |

near : `ask_seg_first_candidate` 8C1F3A84 (hors brief), `ask_build_candidates` 8C1F3C04,
`ask_phrase_candidates` 8C1F3CF8, `ask_pop_best_source` 8C1F402E, `ask_format_candidate_page`
8C1F42F8, `ask_candidate_to_codes` 8C1F4424 (hors brief), `ask_page_fit_count` 8C1F44D0. Écarts au
§3.1.

## 2. Faits établis

- **Objet** : de 8C1F3A84 (après le pool de `ask_kana`) à 8C1F46AF (pool final avant
  `ask_get_page_width`). Pools : 8C1F3C62 (après le premier `bra` de `ask_build_candidates`),
  8C1F3DE4, 8C1F3F46, 8C1F41A0 (premier `bra` de `ask_candidate_seen`), 8C1F42CE (premier `bra` de
  `ask_candidate_nth`), 8C1F4528, 8C1F46A4. Les écarts de `functions.csv` (8C1F3CB6, 8C1F41D2,
  8C1F42EA…) sont des fins de fonctions, pas des fonctions. 8C1F4634-8C1F465D est une fonction
  absente de `functions.csv` : candidat suivant (`cursor + 1 >= index` : appel terminal de
  `ask_next_page`, sinon `cursor++`).
- **Structures** : segment de 28 octets (phrases +8, candidats +12) ; phrase {len, cls, conj, mot +4,
  …, suivante +12} ; mot de phrase {len, cls, conj, ref +4 (-1 avec cls 0x1F : nombre), id `short`
  +8} ; source {phrase, fréquence u16 +4, candidats +8, suivante +12} ; candidat de 20 octets, le
  mot +14 est un `short` (passé sans `extu.w`).
- **Tampon `ask_candidate_text`** (8C4F3C80, 1 024 octets, limite 8C4F4080 = `ask_page_width`) :
  mots rendus par le dictionnaire ({w0, w1, cls, texte, alignement pair}), puis empreintes des
  candidats déjà vus (longueur, SJIS) pour l'unicité (`ask_candidate_seen`).
- **Format de page** : 8C4F4094 contient `"  1."` sans zéro final (chiffre en +2), 8C4F4098 la chaîne
  `"  残    "` (compte sur 3 caractères en 8C4F409D, `ask_format_count3`). L'image charge quatre
  littéraux distincts (P9.525) : deux tableaux. Le second porte ici le nom local
  `ask_candidate_count_text`.
- **Page** : `ask_candidate_seek(pos, rebuild)` reconstruit la liste si `rebuild == 1`, largeur 80
  si `ask_dispatch_state > 0`, sinon `ask_get_page_width()` ; avance de page en page
  (`ask_page_fit_count` : au plus 9 candidats, largeur + 3 chacun, dans `largeur - 9`).
- **Fréquences** : `ask_phrase_freq(phrase, mot->id)` ; meilleure source par fréquence décroissante,
  candidat suivant par `ask_candidate_next_b`.
- **Pool et taille** : le pool 8C1F3C62 sert les littéraux de `ask_seg_first_candidate` (dès
  8C1F3A96). Sa place suit la taille du code qui précède (near trop long : pool déplacé), d'où
  l'importance des tailles justes (P9.461).

## 3. Impasses et near (formes essayées)

### 3.1 near de `ask_candidates.c`

- **`ask_seg_first_candidate`** (242 contre 222) : le mot de la meilleure phrase reste en pile ;
  l'image le met dans r14, registre de la boucle (p mort après la boucle). Essais : `register`,
  bloc local, `p` réutilisé par cast, `best->word` relu, appels sans `c`/`n`, repli `raw` avant ou
  après la boucle. Un petit fichier de test montre que SHC partage bien r14 entre deux variables
  disjointes : la cause est ailleurs (non trouvée).
- **`ask_build_candidates`** : le pool 8C1F3C62 n'est pas à sa place (taille de la précédente) ;
  `ask_node_alloc` dans r8 dans l'image, l'adresse de `ask_cur_segment_len` ici.
- **`ask_phrase_candidates`** (taille juste) : t et head permutés (r13/r14). Boucle en `goto`
  retenue (P9.520). Essais : `register` sur chaque variable, ordres des déclarations, formes
  du test `k <= 0`.
- **`ask_pop_best_source`** (taille juste) : l'image relit n en pile et fait `extu.w` dans r0.
  Essais : `&n;`, ternaire, casts, `if/else`, `f` `int` ou `unsigned short`.
- **`ask_format_candidate_page`** (taille juste) : SHC garde `codes + n` en pile entre deux appels,
  l'image le recalcule. Essais : ordres des déclarations, formes de l'adresse.
- **`ask_candidate_to_codes`** (taille juste, blocs inversés) : l'image range `c->len` en pile
  (@8) et commence par l'appel terminal. `&off;` casse l'appel terminal ; `volatile`, bloc local,
  types de `off` sans effet.
- **`ask_page_fit_count`** (taille juste) : largeur et constante 9 permutées (r12/r11). Essais :
  `register`, 9 dans une variable, ordre du test.
- **8C1F4634** (sans étiquette) : 3 octets (r3 au lieu de r2 pour `cursor++`). Essais : `++`,
  `+= 1`, formes du test.

### 3.2 Reste d'`access_ppp_tcp` non tenté (49 fonctions du brief)

Faute d'usage, après l'objet des candidats : `caseD_*` et deux aides voisines (16 ; cas du switch
d'`ask_dispatch`, non prouvables seuls), dictionnaire 8C1F7D88-8C1F8B93 (15 fonctions, pools partagés), segments
8C1F98C4-8C1F9D3B (4), DHCP 8C1FA56C-8C1FBAD9 (14 ; `build_request`/`build_release` ont l'adresse
MAC en pile, P9.346).

### 3.3 `hitachi_libc` non tenté

`__in_coss`, `_in_exps`, objet `__log10` (avec `FUN_8c12f09a`/`FUN_8c12f218`), `_xti` : non tentés
faute d'usage. Les impasses de docs/194 et docs/196 (§3.1) sur les mêmes cadres de flottants en pile
restent la difficulté attendue.

## 4. Points à vérifier par l'agent principal

- `symbols/proofs.csv` non touché : 15 preuves nouvelles (adresses du §0) ; les 7 autres `@addr`
  sont des recomparaisons (`ask_candnew.c`, `ask_candlist.c`).
- `ask_candlist.c` garde ses near `ask_candidate_width` et `ask_candidate_nth`, désormais prouvées
  ici (même source) : à laisser ou à retirer.
- `globals.csv` décrit 8C4F4094 comme `u32[13]` : ce sont deux tableaux de caractères (8C4F4094
  `"  1."`, 8C4F4098 la ligne du compte). Nom local `ask_candidate_count_text` (sans `@sym`).
- `functions.csv` : 8C1F4634 manque (candidat suivant, 42 octets) ; plusieurs tailles d'ANALYSIS
  s'arrêtent avant la fin réelle (8C1F3C04, 8C1F418C, 8C1F42C2…).
- Le mot +14 du candidat est un `short` ici (unsigned dans `ask_candnew.c`, sans effet sur ses
  preuves).
- docs/45 : P9.520 à P9.525 insérées après P9.486, index après la ligne P9.486. P9.520, P9.521 et
  P9.525 ne sont observées que sur des near.
- `BRIEF-p94.txt` et le lien `tools/external` ne sont pas à commiter.

## 5. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1353 as expected: 1353 failed: 0
  errors: 0` ; 14 112 fonctions recompilées identiques ; 30 contre-épreuves.
- `python3 tools/check_proofs_symbols.py -v` : 14 052 fonctions prouvées, **0 contradiction**.
- `ask_candidates.c` : 22/22 MATCH.
- Aucun processus laissé en cours.

## 6. Auto-contrôle (graine 2026)

20 éléments tirés (`random.seed(2026)`, `random.sample`) parmi les 62 `@addr`, `near` et `@sym` du
fichier, relus contre `functions.csv` et `globals.csv` : **20/20 conformes** (8 `@addr` ou near,
12 `@sym`). Les 22 `@addr` sont MATCH à `mw_compare.py`.

Usage approximatif : ~210 appels d'outils, ~1,6 M jetons, ~2 h 30.
