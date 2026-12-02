# Phase 89, lot 1 : access_ppp_tcp, ASK (première moitié) et `ppp_open_sub`

Spec : `specs/088-mix-6/` (US1). Worktree `phase89-1`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single -macsave=0 -size`. Lot interrompu une fois par la limite d'usage, puis repris (le
brouillon a été perdu entre-temps ; `ask_display.c` a été réécrit depuis les formes notées).

## 0. Résumé

- **12 fonctions prouvées à l'octet** en 4 fichiers nouveaux `tests/mwshc/shc/` (`@unit-partial
  access_ppp_tcp`), plus une nouvelle forme pour `ppp_open_sub` (toujours `near`).
- **Objet entier** : `ask_reading_span.c` (8C1F55B0-8C1F55D3, 1/1).
- **Découverte** (P9.300) : un cast sur l'adresse d'une globale, même vers son propre type, la sort
  des constantes gardées en registre. Elle donne la recharge du nom de fichier de `ppp_open_sub` et
  la recopie en pile de `ask_learn_segment`.
- docs/45 : **P9.300 à P9.304** et 5 lignes d'index (après la ligne P9.287).

## 1. Fichiers

| Fichier | Objet | Prouvées | near |
|---|---|---:|---:|
| `ask_reading_span.c` | `ask_reading_span` 8C1F55B0-8C1F55D3 | 1 | 0 |
| `ask_conn.c` | connexions 8C1F55D4-8C1F581F | 1 | 2 (+1 sans ligne) |
| `ask_comkan.c` | API comkan 8C1F8F64-8C1F9577 | 5 | 4 |
| `ask_display.c` | affichage, apprentissage 8C1F4B10-8C1F50AF | 5 | 7 |
| `ppp_pppapi.c` (modifié) | `pppapi` | 3 (inchangé) | 7 (inchangé) |
| **Total** | | **12** | **13** |

Prouvées : `ask_reading_span` ; `ask_conj_index` ; `comkan_is_reading`, `comkan_next_kanji`,
`comkan_prev_kanji`, `comkan_get_kouho`, `comkan_init` ; `ask_build_display_line`,
`ask_current_candidate_codes`, `ask_segment_codes`, `ask_get_converted_text`, `ask_get_text_range`.

Noms : ceux de `functions.csv`. Fonction sans ligne : 8C1F55D4 (test de bit de la matrice de
connexion), écrite `static FUN_8C1F55D4` sans `@addr` ; son code est identique à l'image.
`symbols/proofs.csv` n'est pas touché.

Noms locaux aux preuves (`@sym`, absents de `globals.csv`) : `ask_conn_pos_base` (8C295418),
`ask_conn_class_table` (8C295250, deux lignes de 63 entrées), `ask_learn_entry` (8C4F4218),
`ask_learn_entry_sjis` (8C4F41A8).

## 2. Faits établis

- **Bornes** : `ask_reading_span` vide son pool juste après elle (8C1F55D0) ; 8C1F55D4 lit le pool
  8C1F56B0 de `ask_can_connect` (P9.166). comkan : pool des cinq premières fonctions en 8C1F9164,
  appels aux commandes ASK par `jsr`, entre fonctions par `bsr`. Affichage : `ask_compound_append`
  saute à `ask_compound_clear` par `bra` ; `ask_candidate_to_codes` est appelée par `jsr` (autre
  fichier) ; pools en 8C1F4D2C (au premier `bra` de `ask_learn_segment`), 8C1F4F4C, 8C1F5070.
- **Connexions** : table de classes en 8C295250, ligne 0 pour 0xC0.., ligne 1 (à +0xFC) pour
  0x80.. ; entrée {base, base des conjugaisons} ; matrice de bits 8C294E70, masques 8C295518.
- **comkan** : `comkan_kind_index` est le nombre de sortes, `comkan_mode` la sorte courante ;
  `comkan_init` appelle `ask_init_cmd("Dummy", "")` puis `ask_dic_open_cmd`. `strlen` rend un
  non signé (`cmp/hi`).
- **Segments** (0x1C octets en 8C500AA0) : +8 phrases, +12 candidats, +21 et +22 octets comparés par
  `ask_learn_conversion`. `ask_candidate_page_format_buffer[11]` vaut 3 en mode composé.
- **Apprentissage** : entrée {texte, longueur u16, 0, classe 25, 0, lecture SJIS} en 8C4F4218 ;
  le mot composé a la classe 40 par défaut.

## 3. Impasses et formes essayées

- **`ask_can_connect`, `ask_can_end_phrase`** (P9.304) : paramètre `unsigned char` gardé brut dans
  un registre sauvé. Essais : `register` ou non, K&R ou ANSI, prototype + K&R, copie locale,
  `int`, versions 5.0r26 à 5.1r13, sans `-size`, `-speed`. `ask_can_connect` a la taille juste
  (forme 2D), `ask_can_end_phrase` 6 octets de moins.
- **`comkan_kouho_kind`** (P9.303) : forme à `goto` de la taille juste ; 8 octets (r0/r3, `add #6`
  hors créneau). `permute.py` deux fois 3 minutes : 22 puis 8 octets au mieux.
- **`comkan_henkan`** : 642 octets contre 656 ; l'image garde strcpy dans r8, 0 dans r10, le
  compteur en pile et recopie les tableaux en pile (cadre 120 contre 108). Essais : `register` ou
  non, ordre des tableaux, prototypes ANSI. Bloque `comkan_nextkouho` et `comkan_prevkouho`
  (structure identique, pool commun et `bsr` décalés).
- **`ask_fix_segment`** : taille juste, ordre de ask_candidate_next / ask_node_free inversé dans
  les registres et le pool. Essais : `while` avec `break`, `for`, `&&`, appel imbriqué, copie.
  Cet ordre de pool décale `ask_learn_segment` (sinon à code identique) et la suite.
- **`ask_learn_conversion`, `ask_compound_append`, `ask_make_learn_entry`** : premiers jets
  (non poursuivis, usage).
- **`ppp_open_sub`** (effort borné) : nouvelle forme `(char *)` sur le nom de fichier (P9.300) :
  841 octets différents au lieu de 952, recharge du fichier conforme ; restent `cfg->p0` dans r13
  (l'image le range à @0 du cadre et garde 3 dans r13) et 1014 octets contre 1012. Sans effet :
  boucle de porteuse en `while`, `do`, `goto`, tests séparés ; format littéral et fichier `extern`
  (et l'inverse) ; locale `p0` ; ordre des `extern`. Les 5 `near` à code identique restent `near`.
- **Non tentés** (usage) : scores (8C1F30F8), candidats (8C1F3A84, objet de 29 fonctions),
  lecture (8C1F46B8), romaji (8C1F50B0), `caseD_*`, dictionnaire système (8C1F7B64).

## 4. Points à vérifier par l'agent principal

- `functions.csv` : 8C1F55D4 (30 octets, bit de la matrice de connexion) n'a pas de ligne ;
  appelée par `bra` depuis `ask_can_connect`.
- `globals.csv` : 8C295250 et 8C295418 sans nom ; `ask_candidate_text` (8C4F3C80) sert de tableau
  de `long` dans `ask_learn_segment` ; 8C4F4218..8C4F4227 est une structure d'entrée
  d'apprentissage (16 octets), pas des globales séparées ; 8C4F41A8 est la lecture SJIS de cette
  entrée (pas `ask_dispatch_work_words + 3`).
- `ask_segments` (8C500AA8) recouvre `ask_segment_table` (8C500AA0) décalé de 8 : les accès par
  8C500AAC sont le champ +12 de `ask_segment_table`.
- Signatures : `ask_get_converted_text`, `ask_get_text_range` rendent `char *` ; `ask_conj_index`
  rend `unsigned char` ; `comkan_*` K&R int.
- `ppp_pppapi.c` modifié : macro `DBG` avec cast et note du `near` complétée ; les trois preuves
  restent vertes.

## 5. Résultats des contrôles

Voir §7.

## 6. Auto-contrôle (graine 2026)

20 éléments tirés parmi les 68 `@addr` et `@sym` des quatre fichiers nouveaux
(`random.seed(2026)`, `random.sample`), relus contre `functions.csv` et `globals.csv` :
**20/20 conformes**. 17 noms identiques aux csv ; 3 noms locaux (`ask_conn_class_table`,
`ask_learn_entry`, `ask_learn_entry_sjis`) absents des csv, adresses relues dans les pools de
l'image (8C1F56BC, 8C1F5098, 8C1F5094).

## 7. Contrôles finaux

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1315 as expected: 1315 failed: 0
  errors: 0` ; `recompiled 13904` ; 30 contre-épreuves ; relocations 63 317 / 64 760.
- `python3 tools/check_proofs_symbols.py -v` : 13 863 fonctions prouvées, **0 contradiction**,
  0 exception périmée (4 lignes « À RELIRE » hors de ce lot, TObjDeadListWin et TObjCMCheck).
- Aucun processus laissé en cours (`permute.py` sous `timeout`, terminé).

## 8. Usage

Environ 1,2 M jetons (estimation), en deux séances. Dominé par les désassemblages annotés et les
essais de formes (comkan, affichage, `ppp_open_sub`).
