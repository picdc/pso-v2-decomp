# Phase 96, lot 2 : déblocages SHC ciblés (ASK, options par objet d'access_ppp_tcp)

Spec : `specs/095-unblock-2/`. Compilateur : Hitachi SHC 5.1r13. Plage de patterns : P9.600 à
P9.619 (P9.600 à P9.605 utilisés).

## 0. Bilan

- **9 preuves nouvelles** (`@addr` MATCH) :
  - `ask_match_attached_chain` 8C1FA160 et `ask_match_affix_table` 8C1FA088 (`ask_phrases.c`,
    6/6, avant 4/4) ;
  - `ask_build_candidates` 8C1F3C04 (`ask_candidates.c`, 23/23, avant 22/22) ;
  - `ask_seg_clear_range` 8C1F95C4 (`ask_seg.c`, 4/4, avant 3/3) ;
  - `pppcall` 8C1FF208, `ppp_call_close` 8C1FF804, `ppp_close_sub` 8C1FF82C,
    `ppp_call_get_status` 8C1FF8E6, `ppp_call_get_statistics` 8C1FF91C (`ppp_pppapi.c`, 8/8, avant
    3/3).
- Balayage des options : 37 fichiers (`ask_*`, `ppp_*`, `mdm_*`, `dns.c`), 72 combinaisons par
  fichier. Une seule combinaison gardée : `ppp_pppapi.c` sans `-size` (+5).
- Le `register` sur des locales (P9.602) lève l'impasse P9.567 et une `near` d'`ask_seg.c`.
- docs/45 : P9.600 à P9.605 (après P9.567), six lignes d'index après celle de P9.567.

## 1. Fichiers modifiés

- `tests/mwshc/shc/ask_phrases.c` : nouvelle `ask_match_attached_chain`, structure `ASK_AFX`,
  deux `near` passées en `@addr`, en-tête.
- `tests/mwshc/shc/ask_candidates.c` : `register` dans `ask_build_candidates`, `@addr`.
- `tests/mwshc/shc/ask_seg.c` : `register` dans `ask_seg_clear_range`, `@addr`.
- `tests/mwshc/shc/ppp_pppapi.c` : `@flags -fpu=single -macsave=0`, cinq `near` en `@addr`,
  commentaires de `ppp_open_sub` et `ppp_is_abort`.
- `docs/45-codegen-patterns.md` (P9.600 à P9.605), ce document.

## 2. `ask_match_attached_chain` (P9.600 à P9.603, P9.605)

Étapes, de 470 octets à la preuve (444) :

| Forme | Taille | Octets différents |
|---|---|---|
| premier jet (phase 93) | 470 | 446 |
| structure `ASK_AFX`, octets lus en `char`, `n->cls = n->ecls` | 452 | 351 |
| premier parcours en `do/while` entré par `goto next1` | 432 | 322 |
| `register` sur e | 444 | 3 |
| `if (!ask_is_punct_byte(…)) goto next1;` à part | 444 | 0 |

- Dès la deuxième ligne, `ask_match_affix_table` passe : seul le début d'`ask_match_attached_chain`
  place le pool 8C1FA198.
- `char back` est nécessaire (`unsigned char` : 80 octets d'écart). Le cast `(char *)` sur
  `ask_segment_word_buffers` aussi (sans lui : 448 octets).
- Sans effet ou pire : variable `nocls` ; `while (e)` après le `if` (préambule, `cls == 0` en
  pile) ; `if/else` autour du parcours (la table sort dans r8) ; goto aussi sur le second parcours
  (428) ; pointeur de fonction local pour `ask_node_alloc` (cadre de 12) ; prototype
  `ask_node_alloc(void)` ou type de retour ; deux blocs d'allocation (fusionnés, table toujours
  sortie) ; tests du cas vide en `&&` imbriqués, `!cls`, `!= 0`, `goto make`.

## 3. Balayage des options (tâche 2)

Combinaisons : `-size`, rien ou `-speed` ; avec ou sans `-macsave=0` ; plus un ajout parmi
rien, `-loop`, `-noinline`, `-goptimize`, `-case=table`, `-debug` (36), puis `-rtnext`,
`-inline`, `-align16`, `-abs16=all`, `-string=data`, `-division=peripheral` (36). Les `near`
sont compilées en `@addr` dans une copie au brouillon ; le script reste hors dépôt.

| Fichier | near | Preuves | Gardée | Gain | Remarque |
|---|---|---|---|---|---|
| `ask_udic.c` | 21 | 8 | non | 0 | sans `-size` : 8C1F6CB8 de 216 à 208 octets (image 206), 160 octets d'écart |
| `ask_dicfile.c` | 18 | 15 | non | 0 | aucun effet |
| `ppp_pppcon.c` | 10 | 5 | non | 0 | voir §4 (`get_ppp_info` par coïncidence d'alignement) |
| `mdm_scif_api.c` | 10 | 11 | non | 0 | aucun effet |
| `ppp_pppchap.c` | 9 | 3 | non | 0 | `-speed -case=table` : `PP_chap_local` passe mais 3 preuves tombent |
| `ppp_pppapi.c` | 7 | 3 | **oui** (sans `-size`) | **+5** | P9.604 ; `ppp_open_sub` 1012/1012 |
| `ask_display.c` | 7 | 5 | non | 0 | `-speed` : 8C1F4E18 passe mais 5 preuves tombent |
| `ask_candidates.c` | 7 | 22 | non | 0 | (+1 par `register`, §5) |
| `mdm_api.c` | 6 | 12 | non | 0 | aucun effet |
| `ask_code.c`, `ppp_ppplcp.c` | 5 | 9, 19 | non | 0 | aucun effet |
| `ask_number.c` | 4 | 0 | non | 0 | `-speed`, `-loop` : 2 octets de moins sur 345 |
| `ask_comkan.c` | 4 | 5 | non | 0 | `-division=peripheral` : 4 octets de moins sur 599 |
| `ppp_pk_drv.c`, `ppp_mbuf.c`, `dns.c` | 4 | 23, 3, 14 | non | 0 | aucun effet |
| `ppp_ppp.c`, `ask_reading.c`, `ppp_pppipcp.c` | 3 | 7, 2, 21 | non | 0 | aucun effet |
| `ask_conn.c` | 2 | 1 | non | 0 | sans `-size` : 8C1F56C0 de 320 à 249 octets d'écart, taille fausse |
| `ask_candlist.c`, `ask_cmd.c` | 2 | 4, 1 | non | 0 | `-abs16=all` seulement (non pertinent) |
| `ppp_tcphdr.c` | 1 | 1 | non | 0 | `-rtnext` : taille juste (364) mais 44 octets d'écart contre 28 |
| 18 autres fichiers (1 ou 2 near) | 25 | — | non | 0 | aucun effet |
| `ask_romaji.c` | 1 | 5 | — | — | la near est en `#if 0` ; compilée, aucun effet |
| `ask_phrases.c` | 3 | 6 | non | 0 | aucun effet après la tâche 1 |

Retouche à la main : aucune `near` n'a été rapprochée à quelques octets par une option.

## 4. Impasses

- `ppp_pppcon.c` sans `-macsave=0` : `get_ppp_info` passe, aucune preuve ne tombe, mais
  `WaitString` passe de 2 à 169 octets d'écart et trois near changent de taille. Le gain vient de
  l'alignement de son pool (dernière fonction) : la somme des écarts de taille devient multiple de
  4. Combinaison **non gardée** (critère formel rempli, gain fortuit). La vraie cause : `go_wait`,
  `go_delay` et `WaitStringConnect` font 2 octets de trop chacune (pool interne placé ailleurs).
  Corriger l'une d'elles replacerait `get_ppp_info` et les bsr de `go_dial`.
- `ppp_open_sub` : taille juste sans `-size`, mais 622 octets d'écart (allocation différente).
- Balayage de `register` (P9.602) sur 37 autres near de taille juste (ASK, PPP, modem, DNS ;
  au plus 63 combinaisons par fonction) : seuls `ask_build_candidates` et `ask_seg_clear_range`
  passent. Rien dans la pile PPP ni le modem (sources R10.1).

## 5. Formes `register` (P9.602)

- `ask_build_candidates` : `register` sur p, s, first, c et sg (pas last). Avec sg seul : 8 octets ;
  sans : 25 (impasse P9.567 de la phase 95).
- `ask_seg_clear_range` : `register` sur p. Les r6/r7 échangés de l'image (9 octets) disparaissent.

## 6. Points à vérifier par l'agent principal

- `symbols/proofs.csv` non touché : 9 preuves à ajouter (8C1FA160, 8C1FA088, 8C1F3C04, 8C1F95C4,
  8C1FF208, 8C1FF804, 8C1FF82C, 8C1FF8E6, 8C1FF91C).
- P9.567 est contredite par P9.602 (impasse levée) ; consigne de mission : je n'ai pas modifié sa
  ligne. À corriger à l'intégration (section et ligne d'index).
- `ppp_pppapi.c` déroge à P9.62 (`-size` pour access_ppp_tcp) : P9.604.
- `ask_phrases.c` garde son `@unit-partial` (3 near : `ask_add_class_word`,
  `ask_seg_find_phrases`, `ask_extend_phrases`).
- Le lien `tools/external` n'est pas à commiter.

## 7. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1355 as expected: 1355 failed: 0
  errors: 0` ; 14 162 fonctions recompilées identiques ; 30 contre-épreuves.
- `python3 tools/check_proofs_symbols.py -v` : 14 101 fonctions prouvées, **0 contradiction**.
- Aucun processus laissé en cours.

## 8. Auto-contrôle (graine 2026)

20 éléments tirés (`random.seed(2026)`, `random.sample`) parmi les 52 étiquettes `@addr` et
`near` des quatre fichiers modifiés. Chacun a été relu contre `symbols/functions.csv` (nom à
l'adresse) et, pour les `@addr`, contre `mw_compare.py` (MATCH) : **20/20 conformes** (17 `@addr`,
3 `near`).

Usage approximatif : ~95 appels d'outils, ~1,1 M jetons, ~1 h 30.
