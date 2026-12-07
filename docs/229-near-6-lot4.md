# 229 — Phase 125, lot 4 : garde-fous de `permute.py`, mesure unique, noms des `near`, `log10` (US2)

_Lot outilleur de la phase 125. Worktree `wt/p125-4`, branche `phase125-4`, base `4e41f96f`.
2026-12-06/07. Brouillon : `scratchpad/p125/scratch-4/` (non versionné : test, scripts de
recensement et de mesure)._

## Bilan

| Point | Résultat |
|---|---|
| 1. Garde-fous de sens | 4 garde-fous dans `tools/permute.py` ; test de 21 cas : 0 échec (12 échecs avec le `permute.py` d'avant) |
| 2. Mesure unique | cause : `permute.py` retirait les autres `@addr` ; corrigé (`--raw` garde l'ancienne mesure). 8C226054 : 43 pour les deux outils |
| 3. Noms des `near` | 123 `near` recensées ; 5 noms corrigés (comme demandé, plus 8C0BFBC8) ; 1 absente admise (`#if 0`) |
| 4. 8C12BA18 | renommée `log10` (ligne de nom et preuve SHC) ; `run_proofs` 0 échec, `check_proofs_symbols` 0 contradiction |

Aucun pattern nouveau pour docs/45. Aucune `@addr` ajoutée ni retirée. Aucun code de preuve changé
hors du nom de `log10`.

## 1. Garde-fous de sens dans `permute.py`

Cas écartés à la main aux phases 122 à 124 (docs/228-near-5-lot1.md, table du § 3 et point 3) :

| Adresse | Forme écartée | Mutation en cause | Garde-fou |
|---|---|---|---|
| 8C168D64 | `info.amount = …` passe sous `if (!e)` sans accolades : le `continue` devient inconditionnel | `m_swap_lines` | pas d'échange de l'instruction contrôlée par un `if`/`else`/boucle sans accolades |
| 8C168D64 | `_t662++` : la boucle n'avance plus | `m_hoist` (copie réutilisée jusqu'à l'incrément) | réutilisation arrêtée avant une écriture ; `_temps_ok` refuse toute écriture d'une `_tN` après la première |
| 8C121E6C | `hi--` sur une copie | `m_hoist` | idem |
| 8C0AF604 | copie `_t45` de `techs` déclarée dans un `case`, lue non initialisée dans un autre | `m_hoist` (réutilisation) | réutilisation arrêtée à un `case` ; `_temps_ok` refuse une lecture dans un autre `case` ou un autre bloc |
| 8C0D1594 | copie de `i` non initialisé | `m_hoist` | pas de copie d'un opérande écrit ni depuis un en-tête de boucle ; `_temps_ok` refuse une lecture avant l'écriture |
| (règle commune) | temporaire sous un `if` sans accolades | `m_hoist` | pas d'insertion après un en-tête sans accolades ; `_temps_ok` le refuse aussi |

Changements (`tools/permute.py`) :

- `_prev_code`, `_braceless_header` : la ligne de code précédente ouvre-t-elle une instruction sans
  accolades (`if (…)`, `else`, boucle, `do`, ou toute ligne finie par `)`, par prudence).
- `_temps_ok(body)` : contrôle de chaque variante dans `mutate()` (toutes mutations). Pour chaque
  temporaire `_tN` nouvelle (absente de la forme de départ) : une seule écriture, `_tN = e` en tête
  d'instruction, pas sous un en-tête sans accolades, avant toute lecture ; lectures dans le même bloc,
  sans `case`/`default` de ce bloc entre les deux ; jamais `++`, `--`, `op=`, `=` ni `&`.
- `m_hoist` : candidats refusés si l'opérande est écrit (`x++`, `x += …`, `&x`), si la ligne est un
  en-tête de boucle ou un `else`, si l'occurrence est dans la partie contrôlée d'un `if (c) instr;`,
  ou à droite de `&&`, `||`, `?` (la copie lirait ce que la condition garde). Réutilisation
  (`_rest_end`) : jusqu'à la fin du bloc de la ligne, arrêt à un `case`, avant une écriture de
  l'expression ou d'un nom qu'elle lit, et avant un appel si l'expression n'est pas une locale
  déclarée dans le corps (membre, globale, paramètre : « lecture avant l'appel qui écrit »). Une
  coupure dans une instruction imbriquée remonte à sa première ligne.
- `m_swap_lines` : pas d'échange si la première ligne est contrôlée par un en-tête sans accolades.
- `m_increment` : `i++` ↔ `++i` ↔ `i += 1` seulement si la valeur est inutilisée (instruction seule,
  pas d'un `for`). `a = i++` → `a = ++i` changeait `a`.
- Les autres mutations sont inchangées. Aide : docstring et `--help` (épilogue) ;
  docs/223-shc-8-tools.md § « Garde-fous de sens et mesure unique ».

Test : `scratchpad/p125/scratch-4/test_guards.py WORKTREE` (charge `tools/permute.py`, 3 000 graines
par mutation et par cas, plus des corps écrits à la main pour `_temps_ok`).

| Cas | Nouveau | Avant |
|---|---|---|
| 8C168D64 échange sous `if (!e)` | ok | ÉCHEC |
| 8C168D64 copie sous `if (!e)` | ok | ÉCHEC |
| 8C168D64 / 8C121E6C temporaire incrémentée (2 122 variantes) | ok | ÉCHEC |
| copie depuis un en-tête `while` | ok | ÉCHEC |
| 8C0AF604 copie lue dans un autre `case` (1 936 variantes) | ok | ÉCHEC |
| 8C0D1594 compteur de boucle copié avant ou à travers son `for` (mwshc, C89) | ok | ÉCHEC (2) |
| `if (p) x = p->a;` et `q && q->a` | ok | ÉCHEC |
| copie d'un membre réutilisée après un appel | ok | ÉCHEC |
| `a = i++`, `f(k--)` gardés | ok | ÉCHEC |
| `_temps_ok` : 6 refus et 2 acceptations écrits à la main | ok | — |
| copies saines encore produites (1 853), `s++;` encore réécrit, autres échanges | ok | ok |

Total : 21 contrôles, 0 échec ; avec le `permute.py` de la base, 12 échecs (les deux contrôles
d'acceptation de `_temps_ok` tombent aussi, la fonction n'existant pas).

Essais réels : 8C168D64 (mwshc, 2 minutes, `--jobs 4`) : 332 → 330, 2 518 essais ; 8C239A76
(SHC, 72 s) : 7, 1 426 essais. La variante à 330 échange `info.type = 9;` et l'appel qui lit `info` :
échange de deux instructions dépendantes, non couvert (point à trancher 1).

## 2. Une seule mesure d'écart (8C226054 : 39 ou 43)

- Cause : `prepare()` de `permute.py` retirait toutes les autres `@addr` du fichier. Sans elles,
  `mw_compare.py` ne connaît plus l'adresse de `clamp_scroll__17TWindowMessageLog` (8C2260C0, `@addr`
  du même fichier) et masque la relocation de l'appel. Avec le fichier complet, il la vérifie :
  `reloc +0x68 _clamp_scroll__17TWindowMessageLogFv: expected 8C2260C0, image has 41C00000`
  (l'image a 24.0 à cet endroit : ordre du pool). Ces 4 octets font 43 contre 39.
- Correction : `prepare()` garde les autres `@addr` (elle ne retire que celle de la cible, s'il y en a
  une). Le score est l'écart de `mw_compare.py` sur le fichier complet. `--raw` rend l'ancienne mesure.
  Si le fichier complet ne se compare pas (étiquette introuvable), l'outil retombe sur `--raw` et
  l'écrit.
- Vérifié : `permute.py … 8C226054` donne « départ 43 », `--raw` « départ 39 ».
- Recensement des 123 `near` (fichier complet contre autres étiquettes retirées,
  `scratch-4/two_measures.py`) : deux seulement diffèrent.

| Adresse | Nom | `mw_compare.py` (et `permute.py` désormais) | ancienne mesure (`--raw`) |
|---|---|---:|---:|
| 8C226054 | `scroll_to_current__17TWindowMessageLog` | 43 | 39 |
| 8C026984 | `_player_data_6x70_init` | 198 | 194 |

  8C026984 : trois relocations vérifiées (`_vec3_ctor_zero`, `___construct_array`,
  `_ItemData_clear`) tombent sur des mots décalés du pool. Le tableau du lot 1 de la phase 124
  (194 → 121) suivait l'ancienne mesure.
- Coût : aucun mesurable (même compilation ; la comparaison des autres fonctions est négligeable).
- Auto-contrôle de la correction : 20 `@addr` tirées au hasard (graine 2026, jeu et SHC, fichiers
  `@library` et contre-épreuves exclus) passées dans `permute.py` avec les autres étiquettes : 20/20
  « la forme de départ correspond déjà ».

## 3. Noms ELF dans les `// near`

Recensement par script (`scratch-4/near_names.py`) : chaque fichier de tests/mwshc/units et
tests/mwshc/shc qui a une `near` est compilé une fois ; le nom de chaque `// near ADDR nom` est
cherché comme `mw_compare.py` le fait (symbole exact ou sous-chaîne unique). Contrôle de plus : pour
les noms trouvés, le symbole contient l'identifiant de la définition qui suit le commentaire.

- Avant : 123 `near`, 117 trouvées, 5 absentes, 1 ambiguë. Les 117 désignent bien la fonction qui
  suit.
- Après : 122 trouvées, 1 absente admise.

| Adresse | Fichier | Ancien nom | Nouveau nom | Écart remesuré avec le nouveau nom |
|---|---|---|---|---:|
| 8C105264 | `units/TRelFileHolder.cpp` | `load_rel_file` (ambigu : `_load_rel_file`, `_load_rel_file_into`) | `_load_rel_file` | 19 (note : 19) |
| 8C01E920 | `units/TObjPlayer_8C01E5C0.cpp` | `TObjPlayer_ctor` | `__ct__14TObjPlayerBaseFP7TObjectUlUlPUc` | 28 (note : 28) |
| 8C01EF50 | idem | `TObjPlayer_ctor2` | `__ct__14TObjPlayerBaseFP7TObjectPUs` | 28 (note : 28) |
| 8C01F4F0 | idem | `TObjPlayer_ctor3` | `__ct__14TObjPlayerBaseFP7TObjectP12VisualConfig` | 28 (note : 28) |
| 8C0BFBC8 | `units/TObjEneNanoDrago.cpp` | `constructeur` (« constructeur de TObjEneNanoDrago ») | `__ct__16TObjEneNanoDragoFPvPvPv` (suivi de « (constructeur) ») | 38 (note : 38) |

- Constructeurs de `TObjPlayerBase` : attribués par la taille. Les écarts entre débuts de
  `functions.csv` (1 552, 1 440 et 1 320 octets) égalent les tailles compilées des trois
  constructeurs, dans l'ordre des définitions du fichier.
- Seul le commentaire change. Le code (prototypes `TObjPlayer_ctor…`, `@sym` des appelants) n'est
  pas touché.
- Absente admise : 8C1F50B0 `ask_romaji_parse` (`shc/ask_romaji.c`) est hors compilation (`#if 0`,
  écrit dans sa note). Le nom est juste ; rien à corriger.
- Aucun de ces fichiers n'est dans les listes des lots 1 à 3 (`lot1.txt`, `lot2.txt`, `lot3.txt`).
- `tools/run_proofs.sh` sur les trois fichiers et `hitachi_libc_2.c` : 4/4 conformes, 412 fonctions
  identiques, 0 échec.

## 4. 8C12BA18 : `log10f` → `log10`

Appliqué. Changements :

- `symbols/analysis-names.csv`, ligne de 8C12BA18 :
  `8C12BA18,log10,analysis,probable,libc Hitachi SHC: _in_log10s puis errno 0x44C/0x44D; seul appelant sdPstmCalcHzToBaseNote (libsg_sd) par la relocation _log10 (fonction C log10); membres log10.obj et log10f.obj identiques a l octet; phase 124 docs/228-near-5-lot6.md et phase 125 docs/229-near-6-lot4.md`
- `tests/mwshc/shc/hitachi_libc_2.c` : `#pragma section log10`, `// @addr 8C12BA18 log10`,
  `float log10(float x)` avec un commentaire (en `-fpu=single`, `double` vaut `float` : même code ;
  type `float` gardé pour ne pas changer la signature `f32 (f32)` déjà prouvée).

Contrôles :

- `tools/run_proofs.sh tests/mwshc/shc/hitachi_libc_2.c` : conforme, 27 fonctions identiques,
  37/37 relocations vérifiées.
- `python3 tools/check_proofs_symbols.py` : 0 contradiction. Avant la passe, `functions.csv` dit
  encore `log10f` : la paire compte en `preuve-generique` (14 106 identiques au lieu de 14 107).
  Avec `--names` sur la nouvelle ligne : `identique` 14 107, 0 contradiction.
- Aucun autre fichier ne nomme 8C12BA18 : `hitachi_libc_xti.c` et `hitachi_libc_log10.c` visent
  8C12F050 (`_log10`, symbole ELF `__log10`), inchangé.

Reste à la passe et à l'agent principal :

- Fichiers régénérés par `tools/rebuild.sh` : `functions.csv`, `function-names.csv`,
  `analysis-signatures.csv`, `signatures.csv` (`f32 log10(f32 arg1)`), `build/decomp`, `build/src`.
- `symbols/proofs.csv` ligne 13697 : colonne du nom `log10f` → `log10` (je n'y ai pas touché).
- Générateur `tools/sdk_library_proofs.py` : `norm()` retire tous les `_` de tête. Après la passe,
  `known_names()["log10"]` aura deux adresses (8C12BA18 `log10`, 8C12F050 `_log10`) : la relocation
  `_log10` de `sdPstmCalcHzToBaseNote` reste masquée, sans gain mais sans erreur (avant : prise pour
  8C12F050, contredite par l'image, puis masquée). Correctif proposé, non appliqué (il change les
  fichiers générés de tests/mwshc/sdk/) : dans `sym_candidates()`, essayer d'abord le nom C exact
  (un `_` de moins que le symbole ELF) sur une table non normalisée de `functions.csv` :

```python
        c = n[1:] if n.startswith("_") else None          # ELF "_log10" -> C "log10"
        if c and len(exact.get(c, ())) == 1:               # exact = {nom de functions.csv: {adresses}}
            syms.setdefault(n, (next(iter(exact[c])), c))
            continue
```

  `compare()` vérifie chaque `@sym` contre l'image et retire un faux : le risque est nul, mais il faut
  régénérer et relire `tests/mwshc/sdk/` après la passe.
- Voisines de même forme (`floorf`, `frexpf`, `logf`, `modff`…) : non étudiées. Le nom `f` n'est sûr
  que si un appelant le désigne par une relocation `_xxxf`.

## Points à trancher

1. **Échange de deux instructions dépendantes** (`m_swap_lines`) : non couvert (consigne : ne pas
   changer les autres mutations). Exemple réel de ce lot : 8C168D64, `info.type = 9;` passé après
   l'appel qui lit `info`. Garde-fou possible : refuser l'échange si une ligne écrit un nom que l'autre
   lit, ou si les deux contiennent un appel.
2. **`m_inline_local`** remplace une locale par son initialiseur sans vérifier qu'aucune écriture
   n'intervient entre les deux (même risque de sens). Non touché.
3. **Correctif du générateur** pour `log10` (§ 4) : à appliquer après la passe, avec une
   régénération relue de tests/mwshc/sdk/.
4. **8C026984** : la note de la `near` ne donne pas d'écart (« voir docs/185 ») ; mesure unique 198.
5. **Notes des `near`** qui citent l'ancienne mesure de `permute.py` (8C226054 : « 39 octets
   differents ») : la tête de la note reste à 39 (le fichier n'est dans aucune liste de lot ; ma
   consigne ne visait que le nom). À remettre à 43 à l'intégration si la mesure unique est retenue.

## Auto-contrôle

- 20 `@addr` tirées au hasard (graine 2026) dans `permute.py` modifié : 20/20 reconnues à l'octet
  (§ 2).
- Test des garde-fous : 21/21 (§ 1).
- Noms corrigés : 5/5 remesurés avec `mw_compare.py`, écarts égaux aux notes (§ 3).

## Fichiers modifiés

- `tools/permute.py` : garde-fous (`_prev_code`, `_braceless_header`, `_is_write`, `_temps_ok`,
  `_hoist_site`, `_rest_end`), `m_hoist`, `m_swap_lines`, `m_increment`, `mutate()`, `prepare()`
  (étiquettes gardées), `--raw`, docstring et épilogue de `--help`.
- `docs/223-shc-8-tools.md` : § « Garde-fous de sens et mesure unique (phase 125) ».
- `tests/mwshc/units/TRelFileHolder.cpp`, `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp`,
  `tests/mwshc/units/TObjEneNanoDrago.cpp` : nom dans la ligne `// near` seulement.
- `tests/mwshc/shc/hitachi_libc_2.c` : `log10f` → `log10` (section, étiquette, nom de la fonction).
- `symbols/analysis-names.csv` : ligne de 8C12BA18.
- `docs/229-near-6-lot4.md` : ce document.
