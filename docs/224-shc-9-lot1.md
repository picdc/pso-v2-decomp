# 224 — SHC 9, lot 1 (phase 120 : `near` ASK et DNS)

_Chantier de la phase 120, lot 1. 13 fichiers de `tests/mwshc/shc/` (`ask_*.c`, `dns.c`), 21 `near`
(liste `near1.txt`). 2026-12-06. Brouillon : `scratch-1/` (non versionné)._

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` du lot | 21 (19 fonctions : `ask_dic_parse_words` et `ask_number_format` sont dans deux fichiers) |
| Prouvées (`@addr`) | 0 |
| Améliorées, encore `near` | 3 : `ask_analyze` 26 → 7, `ask_reading_to_form` 111 → 92, `ask_number_format` (copie d'`ask_number.c`) 186 → 178 |
| Sans gain | 18 |
| Preuves perdues | 0 |
| Recherches `permute.py` | 16 (une seule par `near`), ~162 minutes (10 visées chacune, une à 11,6 ; `--jobs 4`, deux files) |
| Patterns versés | P9.1080 |

Aucune `near` n'est passée. Durée : environ 2 h (06 h 00 à 07 h 50), dont ~162 minutes de `permute.py` en
deux files. Les écarts restants sont des numéros de registres (temporaires r1/r2/r3 ou
rotation des registres sauvés), l'ordre de deux instructions du prologue, ou des autos gardées en pile
par l'image (P9.346). `permute.py` a fait deux des trois gains (`ask_analyze` 9 → 7, `ask_reading_to_form`).

## 1. Tableau par `near`

Écart en octets faux (sortie de `mw_compare.py`). « Écrites » : variantes écrites à la main ou par un petit
script (ordre des déclarations, jeux de `register`) ; les balayages automatiques sont comptés à part (§4).
« Permute » : minutes de `permute.py` dans cette phase. Cause : registres, délai, ordre, constante partagée,
autre.

| Adresse | Nom | Fichier | Écart avant → après | Écrites | Permute | Forme ou cause |
|---|---|---|---|---:|---:|---|
| 8C1F9674 | `ask_analyze` | `ask_phrases.c` | 26 → 7 | 80 | 10 | `(off = i * 28) + base` (P9.1080), puis copies `e = end`, `cd = sg->cands` (P9.1000, `permute.py`). Reste : registres (j dans r12, image r11) et délai (`bf.s`) |
| 8C1F46FC | `ask_reading_to_form` | `ask_reading.c` | 111 → 92 | 10 | 10 | `permute.py` : `k` register, `n` sans register, copies `st = start` et `cv = code` (P9.1000). Reste : registres de la boucle `kind < 5` |
| 8C1F8D4C | `ask_number_format` | `ask_number.c` | 186 → 178 | 1 | 0 | corps repris d'`ask_sysdic.c`. Reste : autre (autos en pile, P9.346 ; doublon) |
| 8C1F3CF8 | `ask_phrase_candidates` | `ask_candidates.c` | 2 → 2 | 8 | 10 | registres (r2 au lieu de r3) |
| 8C1F5E2C | `caseD_14` | `ask_cmd.c` | 7 → 7 | 0 | 10 | registres (r1 au lieu de r2) |
| 8C1F79E4 | `ask_codes_to_sjis` | `ask_code.c` | 6 → 6 | 77 | 10 | ordre (`i = 0` entre les rangements de paramètres) et délai |
| 8C1F7A96 | `ask_sjis_to_jis` | `ask_code.c` | 7 → 7 | ~65 (+416 balayées) | 10 | ordre (copie `lo = w` propagée) |
| 8C1F9034 | `comkan_kouho_kind` | `ask_comkan.c` | 8 → 8 | 6 | 10 | registres (adresse en r0) et délai |
| 8C1F91A8 | `comkan_henkan` | `ask_comkan.c` | 68 → 68 | 6 | 10 | autre (compteur `int` en pile, P9.346) |
| 8C1F560C | `ask_can_connect` | `ask_conn.c` | 68 → 68 | 14 | 10 | registres (`hin` brut dans r14) ; meilleure variante de `permute.py` à sens changé |
| 8C1F7ECC | `ask_dic_parse_words` | `ask_dic_words.c` | 32 → 32 | (voir `ask_sysdic.c`) | 0 | registres et pile |
| 8C1F7ECC | `ask_dic_parse_words` | `ask_sysdic.c` | 32 → 32 | ~60 (+320 balayées) | 10 | registres et pile (P9.346 : `n`, `maxp`) |
| 8C1F8D4C | `ask_number_format` | `ask_sysdic.c` | 177 → 177 | 0 | 0 | autre (P9.346 : `len` relu en pile) |
| 8C1F9DD4 | `ask_seg_find_phrases` | `ask_phrases.c` | 6 → 6 | 13 | 10 | ordre (zéro de r11 avant la copie de `end`) |
| 8C1F9E7E | `ask_extend_phrases` | `ask_phrases.c` | 32 → 32 | 19 | 11,6 | autre (`mov #3 ; add ; mov.b @r3` non reproduit) |
| 8C1F49BE | `ask_reading_to_codes` | `ask_reading.c` | 36 → 36 | 41 | 10 | ordre (pool) et registres |
| 8C1F50B0 | `ask_romaji_parse` | `ask_romaji.c` | sous `#if 0` | 0 | 0 | autre (autos en pile, P9.346) ; non mesurable |
| 8C1F332C | `ask_connection_score` | `ask_score_rules.c` | 271 → 271 | ~40 (+256 balayées) | 0 | registres (7 sauvés dans l'image, 6 ici) et constante (mot gardé en r6) |
| 8C1F7D88 | `ask_sysdic_lookup` | `ask_sysdic.c` | 33 → 33 | 7 | 10 | registres (r9/r10/r11) et cases de pile échangées |
| 8C1F80A2 | `ask_sysdic_lookup_exact` | `ask_sysdic.c` | 5 → 5 | 25 | 10 | registres (`len`/`kl` en r9/r8) |
| 8C1FBEEC | `ADNS_Initialize` | `dns.c` | 34 → 34 | 12 | 10 | autre (P9.346) ; meilleure variante de `permute.py` (9) à sens changé |

## 2. Ce qui a marché

- **`ask_analyze`** (26 → 9 → 7) : dans la seconde boucle, l'image calcule le décalage `i * 28` dans le
  registre du pointeur, le range en pile, puis ajoute la base. La forme
  `sg = (ASK_SEG *)((off = i * sizeof(ASK_SEG)) + (char *)ask_segment_table);` le donne ; à la fin,
  `off + (char *)ask_segment_table` (décalage à gauche) relit `off` avant la base, comme l'image (P9.1080).
  Puis `permute.py`, relancé depuis cette forme, a trouvé deux copies (`e = end` avant le test de
  `sg->words`, `cd = sg->cands` avant `ask_free_list_10`) : 7 octets, `sg->words` lu dans r3 comme l'image.
  Reste le résultat d'`ask_select_phrase` dans r12 (image r11) et un `bf.s`.
  `continue` au lieu de `goto test` corrige r3 mais fait tourner les registres de la seconde boucle et
  l'ordre du pool partagé avec `ask_seg_bracket_span` (31 octets, une preuve voisine tombe) : non retenu.
- **`ask_reading_to_form`** (111 → 92) : variante de `permute.py`, relue : `k` register, `n` sans
  register, copies `st = start` (borne de la première boucle) et `cv = code` (test `0xFF00`). Même sens ;
  les mutations sans effet (`++rp`, opérandes commutés, déclarations éclatées) ont été retirées une à une.
- **`ask_number_format` dans `ask_number.c`** (186 → 178) : corps repris de la forme plus avancée
  d'`ask_sysdic.c` (phase 119). Le fichier reste un doublon (point 4 du §5).

## 3. Constats sans gain

- **Lecture du `--diff`** : `mw_compare.py --diff` met les lignes côte à côte sans réaligner. Une ligne de
  pool écrite en deux mots `.word` d'un côté et en un mot de l'autre décale tout le reste de l'affichage.
  `ask_analyze` semblait avoir 12 octets de pool en trop dans l'image ; l'image a en fait le même pool et le
  même code au registre près. Un petit script (`adiff.py`, brouillon) réaligne les deux colonnes par
  `difflib` : à utiliser avant de conclure sur une `near`.
- **`ask_sjis_to_jis`** (7) : `h = (unsigned short)c >> 8` lit bien `h` dans `c` (`extu.w r4,r5` comme
  l'image), mais `lo = w` reste propagé en `extu.b r4,r14` (image : `mov r4,r6` puis `extu.b r6,r14`) ; 8
  octets. Ni l'ordre des déclarations ni `register` (balayage) n'empêchent la propagation de la copie.
- **`ask_codes_to_sjis`** (6) : l'image fait `i = 0` entre les deux rangements de paramètres et met
  `p = dst` dans le créneau du `bra`. 48 ordres des cinq initialisations (`&n;`, `&dst;`, `s = src`,
  `i = 0`, `p = dst`) : 10 octets au mieux ; `for (i = 0, p = dst; …)` : 6 octets, autre ordre.
- **`ask_connection_score`** (271) : une locale de bloc `ASK_WORD *w = nx->word` garde le mot dans un
  temporaire dans un fichier d'essai, mais dans la fonction elle donne 305 à 336 octets ; 256 jeux de
  `register` : aucune taille juste (336 partout).
- **`ask_extend_phrases`** (32) : l'image lit les deux octets par `mov #3,r3 ; add r12,r3 ; mov.b @r3,r5`
  et les passe sans `extu.b` ; toutes les lectures `char` essayées donnent `mov.b @(disp,r12),r0` et une
  taille fausse (96 octets). Un prototype de bloc entre en conflit avec celui du fichier.
- **`ask_reading_to_codes`** (36) : la forme `count += start` avec `d = out` dans le `for` donne l'`add`
  et la relecture de `d` de l'image, mais l'ordre du pool et les registres sauvés tournent (246 octets).
- **`ADNS_Initialize`** (34) : l'image garde `in_def_domain` dans r4 (la boucle prend r5) et range `p` en
  pile sans le relire ; même cause que P9.346.
- **`caseD_14`** (7), **`ask_phrase_candidates`** (2), **`ask_sysdic_lookup_exact`** (5),
  **`ask_seg_find_phrases`** (6), **`comkan_kouho_kind`** (8), **`ask_sysdic_lookup`** (33) : registres ou
  ordre du prologue seulement ; aucune variante ni `permute.py` ne descend sous l'écart de départ.
- **`ask_dic_parse_words`** (32, deux fichiers) : la variante qui a les bons registres et la bonne pile
  (`k` gardé, somme castée `(unsigned short)`) laisse SHC propager r6 (45 octets) ; `permute.py` depuis
  elle : voir le tableau.
- **`ask_can_connect`**, **`comkan_henkan`** (68) : `hin` brut dans r14 et compteur `int` en pile dans
  l'image (P9.346) ; quelques essais, sans gain.
- **`permute.py` à sens changé** : `ADNS_Initialize` (9 octets : la boucle n'avance plus, locales lues sans
  être affectées) et `ask_can_connect` (53 : copie lue sans affectation quand le test `0x2D` est faux ; une
  fois corrigée, 151) : écartées.
- **`ask_number_format`** (177 dans `ask_sysdic.c`) : rien de nouveau. **`ask_romaji_parse`** : sous `#if 0`, impasse connue (autos en pile).

## 4. Méthode

- Mesure : `mw_compare.py` sur une copie du fichier où la `near` voulue devient `@addr` (`m.py`, `var.py`).
- `permute.py` en deux files (au plus deux recherches à la fois), `--jobs 4 --iters 1000000
  --max-minutes 10`, une fois par `near` au plus. Pour `ask_dic_parse_words`, la recherche part de la
  variante aux bons registres (`pw_kcm`, 45 octets, 41 au mieux), et pour `ask_reading_to_codes` de la
  forme `count += start` (42 au mieux). L'entrée prévue pour `ask_connection_score` (depuis une variante
  à 336) a été retirée de la file avant son tour. `ask_extend_phrases` a tourné 11,6 minutes (le script
  finit son tour en cours après 10 minutes).
- Chaque meilleure variante de `permute.py` a été relue (diff contre la source) avant usage.
- Balayages automatiques (hors colonne « Écrites ») : `ask_sjis_to_jis` 384 (ordre × `register` des
  quatre locales) et 32 en début de phase, `ask_connection_score` 256 (`register` sur huit locales),
  `ask_dic_parse_words` 320 (240 ordres et 80 `register`), `ask_analyze` 30 ordres.

## 5. Points à trancher

1. **Forme `(off = i * 28) + base`** (P9.1080) et **copies** (P9.1000) dans `ask_analyze` et
   `ask_reading_to_form` : même sens, aucune écriture morte. Gardées sans commentaire d'exception, comme en
   phase 119.
2. **`ask_sjis_to_jis`** : la forme `h = (unsigned short)c >> 8` est plus proche de l'image (bonne source
   de `h`) mais mesure 8 octets contre 7 ; je garde la forme à 7.
3. **P9.346** (autos en pile dans l'image) couvre encore `ADNS_Initialize`, `comkan_henkan`,
   `ask_can_connect`, `ask_number_format`, `ask_romaji_parse` : sans idiome connu, ces `near` ne bougeront
   pas par variantes de source.
4. **Doublons** : `ask_number.c` répète quatre fonctions d'`ask_sysdic.c` (une prouvée, trois `near`) ;
   le pool y est placé autrement (relogements décalés). À retirer du décompte ou à supprimer.
5. **`mw_compare.py --diff`** : un réalignement (comme `adiff.py`) dans l'outil éviterait les fausses
   pistes de lecture.

## 6. Écarts aux consignes

- Les balayages automatiques du §4 dépassent le plafond de 100 variantes pour `ask_sjis_to_jis` (environ
  60 écrites + 416 balayées), `ask_connection_score` (environ 40 + 256) et `ask_dic_parse_words` (environ
  60 + 320). Ce sont des boucles plus grandes que la règle commune ne le veut ; elles n'ont rien rendu.
- J'ai réécrit en place deux lignes des files de `permute.py` pendant qu'elles tournaient (chemin rendu
  invalide, même longueur). Une seule a pris effet (`ask_connection_score`) ; l'autre recherche avait déjà
  démarré.
- `ask_codes_to_sjis` et `ask_analyze` frôlent le plafond (77 et 80 écrites).
- Scripts de brouillon (`m.py`, `var.py`, `t.sh`, `t2.sh`, `adiff.py`, `runq.sh`, `mkfull.sh`) dans
  `scratch-1/`, hors dépôt.
- Aucun `@flags` changé, aucun pragma, aucun `volatile`, aucune structure à un ou deux champs.

## 7. Auto-contrôle

Tirage de 20 `near` sur 21 (graine 2026, `random.sample` sur `near1.txt`) : toutes sauf `comkan_henkan`.
Liste : 8C1F7A96, 8C1F9DD4, 8C1F7D88, 8C1F80A2, 8C1FBEEC,
8C1F7ECC (`ask_dic_words.c` et `ask_sysdic.c`), 8C1F50B0, 8C1F9674, 8C1F49BE, 8C1F8D4C (deux fichiers),
8C1F560C, 8C1F46FC, 8C1F9E7E, 8C1F332C, 8C1F9034, 8C1F5E2C, 8C1F3CF8, 8C1F79E4. Pour chacune, l'écart en
tête du commentaire `near` égale la mesure finale (toutes les `near` du fichier passées en `@addr` dans une
copie) : 20/20 (`ask_romaji_parse`, sous `#if 0`, n'est pas mesurable ; son commentaire donne la taille).
`tools/run_proofs.sh` sur les 12 fichiers de preuve touchés : 12 passent, 0 échec, 143 fonctions
identiques. Aucune ligne `@addr` ajoutée ni retirée (`git diff`). Aucun début de fonction nouveau.
