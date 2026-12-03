# Phase 91, lot 2 : ASK jamais tenté (lecture, romaji)

Spec : `specs/090-target-1/`. Worktree `phase91-2`. SHC 5.1r13, `-cpu=sh4 -endian=little
-fpu=single -macsave=0 -size`. Choix de l'utilisateur : seulement des fonctions jamais tentées, pas de
reprise d'impasse.

## 0. Résumé

- **7 fonctions prouvées à l'octet** dans 2 fichiers nouveaux de `tests/mwshc/shc/`
  (`@unit-partial access_ppp_tcp`) : 2 dans l'objet de la lecture, 5 dans l'objet du romaji.
- **Deux objets écrits en entier** : lecture 8C1F46B0-8C1F4B0F (2/5, 3 `near`) et romaji
  8C1F50B0-8C1F55AF (5/6 nommées ; `ask_romaji_parse` en `near` hors compilation ; 8C1F5536 sans ligne,
  écrite sans étiquette).
- Non tentés (usage) : objet des candidats (29 fonctions), `caseD_13` à `caseD_25`, reste du
  dictionnaire système, scores hors feuilles. Raisons au §3.
- docs/45 : **P9.400 à P9.410** et 11 lignes d'index (après la ligne P9.367).

## 1. Fichiers

| Fichier | Objet | Prouvées | near |
|---|---|---:|---:|
| `ask_reading.c` (nouveau) | lecture 8C1F46B0-8C1F4B0F, entier | 2 | 3 |
| `ask_romaji.c` (nouveau) | romaji 8C1F50B0-8C1F55AF, entier | 5 | 1 (+1 sans ligne) |
| **Total** | | **7** | **4** |

Prouvées : `ask_reading_reset`, `ask_conversion_reset` ; `ask_romaji_upper`,
`ask_romaji_special_lookup`, `ask_romaji_table_lookup`, `ask_set_reading`, `ask_reading_byte_length`.

`near` : `ask_reading_to_form`, `ask_engine_reset`, `ask_reading_to_codes`, `ask_romaji_parse`.

Noms : ceux de `functions.csv`. `symbols/proofs.csv` n'est pas touché. Noms locaux aux preuves (`@sym`,
absents de `globals.csv`) : `ask_rcode_end` (8C4F4314), `ask_rcode_start` (8C4F4318),
`ask_rcode_cursor` (8C4F431C), `ask_rcode_mark` (8C4F4320), `ask_reading_cursor` (8C4F445C),
`ask_reading_end` (8C4F4460), `ask_segword_p0` (8C4F4490), `ask_segword_p1` (8C4F4494),
`ask_romaji_special_table` (8C2959CC), `ask_romaji_kana_table` (8C295750).

## 2. Faits établis

- **Bornes** : `ask_engine_reset` appelle `ask_get_line_width` par `bsr` : les largeurs (8C1F46B0,
  déjà prouvées dans `ask_width.c`) sont dans l'objet de la lecture. Elles sont recopiées sans étiquette.
  Pools de la lecture : 8C1F47B6 (premier `bra` de `ask_reading_to_form`), 8C1F49F6 (premier `bra` de
  `ask_reading_to_codes`), 8C1F4AFC (fin). Pools du romaji : 8C1F51C4, 8C1F539A, 8C1F5484, 8C1F5590.
- **Dépendances** : `ask_reading_reset` et `ask_conversion_reset` ne tiennent qu'à la taille du début de
  `ask_reading_to_form` (reproduite). `ask_romaji_upper` et `ask_romaji_special_lookup` lisent le pool de
  `ask_romaji_table_lookup`, qui lit celui de `ask_set_reading` ; `ask_reading_byte_length` lit le pool
  de fin, placé après 8C1F5536.
- **Lecture** : caractère de 8 octets {code u16, drapeaux u16, longueur d'origine}. Tampon des codes en
  cours (8C4F424C) avec quatre pointeurs : fin 8C4F4314, début 8C4F4318, curseur 8C4F431C, 8C4F4320 ;
  lecture (8C4F4324) avec curseur 8C4F445C et fin 8C4F4460 ; mots des segments 8C4F4468 avec deux
  pointeurs 8C4F4490/8C4F4494. Formes 1 à 4 depuis la lecture, 5/6 depuis la saisie (`ask_reading_to_form`).
  36 caractères et 78 octets au plus (`ask_set_reading`).
- **Romaji** : table spéciale 8C2959CC {longueur, lettres majuscules, kana…, 0} terminée par 0 ; table
  par initiale 8C295960 (pointeurs, entrées de 11 octets {seconde lettre, kana…}) ; 8C295750 sert aux
  voyelles seules. 8C1F5536 retire n octets d'origine avant le curseur et rend la nouvelle longueur.
- **Formes** : P9.400 (paramètre `int` K&R pour une différence de pointeurs), P9.401 (`lead = 0;` avant
  les lectures), P9.402 (`(c = f()) != 0`), P9.403 (locale `short` recomposée), P9.404 (chaîne
  d'affectations), P9.405, P9.406, P9.407, P9.409 (formes de boucles et de retours).

## 3. Impasses et formes essayées

- **`ask_reading_to_form`** (P9.408) : même taille (640 octets avec le pool), même suite. Restent les
  numéros de registres de la boucle kind < 5 (p/prev, c/0xFF00) et r4/r7 pour le pointeur de la branche
  kind >= 5. Essais : `register` sur 7 locales (128 combinaisons), ordre des déclarations, `prev = 0` dans
  le `for`, types de c, compteurs séparés, définition ANSI.
- **`ask_engine_reset`** : même taille, ordre de la fin seulement. Essais : locale, ordre, cast P9.300,
  `volatile`, `long`, `mode` au lieu de 1, retour anticipé, virgule.
- **`ask_reading_to_codes`** (P9.410) : code identique sauf `add r5,r4` et l'ordre du pool (38 octets).
  Essais : boucle par indice, `count + start`, pointeur de fin, ordre des initialisations.
- **`ask_romaji_parse`** : même taille (518 octets). Dans l'image, la classe, kind, len et n sont en pile
  et les registres sauvés tiennent des constantes (P9.346). Hors compilation (`#if 0`) : compilée dans le
  fichier, ses pools (51A8, 526C) décalent ceux des fonctions suivantes. Essais : `register` sur 9
  variables (512 combinaisons).
- **8C1F5536** : p et k permutés (r5/r6). Essais : ordre du `for`, `while`, `--p`, déclarations.
- **Non tentés, raisons** : candidats (8C1F3A84, ~3 Ko, appels par `bsr` et pools partagés : une fonction
  ne se prouve que si tout le code entre elle et son pool est juste) ; `caseD_13` à `caseD_1e` lisent le
  pool de `caseD_1e` et `caseD_f` (near, P9.346) précède ; scores : 7 pools mais appels par `bsr` vers des
  fonctions plus loin ; `ask_pos_from_user` (8C1F626C) a son pool juste après elle, mais derrière une
  entrée de `caseD_1e`.

## 4. Points à vérifier par l'agent principal

- `functions.csv` : 8C1F5536 (90 octets, retrait avant le curseur) n'a pas de ligne ; écrite
  `FUN_8C1F5536` sans étiquette dans `ask_romaji.c`.
- `globals.csv` : les dix adresses du §1 n'ont pas de nom.
- `ask_romaji.c` : `ask_romaji_parse` est dans un bloc `#if 0` (première fois dans `tests/mwshc/shc/`) ;
  sa note `near` est juste au-dessus. Les `@sym` de ses appelés restent dans l'en-tête.
- `ask_reading.c` : `ask_get_page_width` et `ask_get_line_width` y sont redéfinies sans étiquette
  (prouvées dans `ask_width.c`), en K&R : la forme `(void)` change le code de `ask_reading_to_form`.
- Signatures : `ask_romaji_table_lookup(short *, int)` (second paramètre `int`, P9.400) ;
  `ask_romaji_upper` rend un `unsigned char` ; `ask_set_reading` rend la longueur ou -1.

## 5. Contrôles finaux

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1326 as expected: 1326 failed: 0 errors: 0` ;
  `recompiled 13975` ; 30 contre-épreuves ; relocations 63 889 / 65 339.
- `python3 tools/check_proofs_symbols.py -v` : 13 934 fonctions prouvées, **0 contradiction**,
  0 exception périmée. Les lignes « À RELIRE » sont hors de ce lot.
- Aucun processus laissé en cours ; aucun fichier temporaire dans `tests/mwshc/shc/`.

## 6. Auto-contrôle (graine 2026)

20 éléments tirés parmi les 54 `@addr`, `near` et `@sym` des deux fichiers (`random.seed(2026)`,
`random.sample`), relus contre `functions.csv` et `globals.csv`. Résultat : **16/20 conformes**, 4 noms
locaux attendus (`ask_reading_cursor`, `ask_reading_end`, `ask_rcode_end`, `ask_romaji_special_table`,
absents de `globals.csv`, listés au §1), 0 écart.

## 7. Usage

Environ 0,8 M jetons (estimation). L'essentiel : `ask_reading_to_form` et `ask_set_reading` (registres),
puis `ask_romaji_table_lookup` (forme du second paramètre). Pas de `permute.py` ; balayages `register`
au brouillon (au plus 512 compilations).
