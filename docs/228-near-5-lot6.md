# 228 — Phase 124, lot 6 : `sdk_text` englobant, `_log10`, lignes `sdk-island`, recensement (US3)

_Lot outilleur de la phase 124. Worktree `wt/p124-6`, branche `phase124-6`, base `060a5e56`.
2026-12-06. Brouillon : `scratch-6/` (non versionné : scripts de recensement et de contrôle)._

## Bilan

| Mesure | Avant | Après |
|---|---:|---:|
| `sdk_matched` (coverage.py `--no-append`) | 3 380/4 894 | **3 799/4 894** |
| `sdk_matched_bytes_pct` | 78,37 % | **88,18 %** (566 912 octets sur 642 904) |
| Rejet `englobe` | 93 | **0** |
| Étiquettes en tranche | 0 | 415 (93 fonctions de membre : 93 entrées + 322 statiques) |
| Autres rejets | borne 1, nom différent 18, relocation 7, trop court 454 | inchangés |
| Lignes de `proofs.csv` | — | +419, 0 changée, 0 disparue |
| `matched`, `shc_matched` | 13 879 ; 1 115/1 174 | inchangés |
| `run_proofs.sh` (suite entière) | — | 1 397 fichiers conformes, **0 échec** ; bibliothèque 3 874 (3 799 + 75) |
| `check_bodies --check` (journal du dépôt + journal `sdk/` de ce lot) | — | **OK** : 0 corps tronqué nouveau, 0 début coupé |
| `check_proofs_symbols.py --check` | 0 | **0 contradiction** |
| `function_bounds.py --check` | OK | OK |
| Patterns versés dans docs/45 | — | aucun (pas de séquence de compilateur) |

Les +419 : 415 étiquettes en tranche et 4 entrées `njTexMemCopy8/4/2/1`. Ces quatre débuts viennent
du lot 7 de la phase 123 ; le générateur les prend tels quels (`njTexMemCopy32` et `16` restent
`trop-court` ou `borne`).

## 1. Membres englobants : preuve par tranches

### Le problème

93 fonctions de `sdk_text` sont identiques à l'octet à une fonction de membre du kit, du même nom.
Mais le symbole ELF du membre court jusqu'au symbole suivant de sa section. Il couvre aussi des
fonctions statiques sans symbole, qui sont des débuts distincts dans `symbols/functions.csv`.
Exemple : `_at_commands__Fv` 8C3DE398 couvre `atcom_parse_command` 8C3DE3BC. Prouver toute
l'étendue coupait ces débuts (`check_bodies` en échec en phase 123). Le générateur les rejetait.

### Le mécanisme : étiquette de tranche

`tools/mw_compare.py` accepte une étiquette `// @addr ADDR sym[0xS:0xE]` :

- compare les octets S à E (décalages hexadécimaux depuis le symbole) de la fonction `sym` du
  membre, à l'adresse ADDR ; le symbole est donc en ADDR − S ;
- toutes les tranches d'un même symbole doivent donner la même adresse de symbole (sinon erreur 2) ;
- relocations : seules celles dont le mot tient dans la tranche ; les relocations internes
  (`@rel`) se résolvent contre l'adresse du symbole ; une étiquette en tranche résout aussi les
  appels au symbole (adresse ADDR − S) ;
- la ligne `MATCH` porte la taille de la tranche (E − S). `check_bodies` voit donc une étendue
  qui s'arrête au début suivant : pas de début coupé.

Fonctions ajoutées : `parse_slice()`, `slice_func()`. Les étiquettes simples ne changent pas.

### Le générateur

`tools/sdk_library_proofs.py` :

1. Mêmes règles qu'en phase 123 pour l'entrée : même nom, 8 octets au moins, membre au moins aussi
   long que la taille de `functions.csv`, relocations d'accord avec l'image.
2. Si l'étendue du membre contient d'autres débuts de `functions.csv`, elle est découpée : une
   tranche par début, de ce début au suivant ; la dernière finit avec la fonction du membre.
3. Chaque tranche doit être au moins aussi longue que la taille de son début dans `functions.csv`.
   Sinon : rejet `englobe-borne` de tout le membre (aucun cas aujourd'hui).
4. Un début couvert qui a sa propre preuve (symbole d'un autre membre) la garde : pas de tranche
   pour lui. Deux cas : `_njCnkInterpolatesF3` 8C396A92 (copie statique, dans l'étendue de
   8C396806) et `kmytex_FBEnQueueEntry` 8C3C0A56 (dans celle de 8C3BFC6E). Il borne quand même
   les tranches voisines.
5. Les tranches d'un membre tiennent ou tombent ensemble : la preuve est la fonction entière du
   membre à l'entrée, chaque tranche n'en est qu'un morceau. Aucune n'est prouvée seule.
6. Les débuts couverts gardent leur nom de `functions.csv`.

Une tranche courte (moins de 8 octets) est admise : l'identité porte sur toute la fonction du
membre, à l'entrée de même nom ; la règle « unicité ou même nom » est tenue par l'entrée.

Par bibliothèque (tranches) : libmodem 160, libninja 93, libshinobi 86, libtcp 45, libsofdec 30,
libsg_sd 7.

### Noms

- Aucun symbole local à l'offset d'une tranche interne dans les membres (322 vérifiées, table des
  symboles du membre lue en entier) : **aucune proposition de nom**. Les statiques gardent leurs
  noms d'analyse.
- `tools/check_proofs_symbols.py` : une tranche `sym[0x0:…]` nomme `sym` ; une tranche à S > 0 est
  `preuve-generique` (la preuve ne nomme pas la statique). Sans cela, 14 contradictions
  `nom-generique` (statiques encore `FUN_…`, par exemple 8C377DB8 dans `pdInitPeripheralEx`).

Ces 14 `FUN_` sont maintenant prouvées à l'octet mais sans nom : voir points à trancher.
Liste : 8C377DB8, 8C37980A, 8C39914C, 8C3C1400, 8C3C14E0, 8C3D2BDC, 8C3E1462, 8C3E7378, 8C3ED536,
8C3EFDFA, 8C3F0DC4, 8C3F0FDC, 8C3F1016, 8C3F48F0.

### Contrôles

- `tools/run_proofs.sh -v tests/mwshc/sdk/*.c` : 13 fichiers, 3 799/3 799, 2,4 s.
- Suite entière : 1 397 fichiers, 0 échec, 0 erreur (recompilées 15 036, bibliothèque 3 874).
- `check_bodies --check --proofs-log` sur le journal de référence du dépôt
  (`build/logs/00-proofs.log`, même base) suivi du journal `-v` de `sdk/` : OK, 18 832 fonctions,
  0 début non prouvé dans une étendue, 1 tronquée (reste admis déjà listé).
- `check_proofs_symbols.py --check` : 0 contradiction (`nom` : 2 225 `preuve-generique`).
- Génération déterministe : deux `--write` donnent les mêmes fichiers (md5 identique).
- Sans le kit : inchangé (fichiers SKIPPED par `run_proofs.sh`).

## 2. `_log10` à 8C12BA18

| Adresse | Nom actuel | Membre du kit identique (`Gnu/libsh4nlfzn.a`) | Symbole ELF |
|---|---|---|---|
| 8C12BA18 | `log10f` | `log10.obj` **et** `log10f.obj` (80 octets, les deux identiques à l'image) | `_log10` / `_log10f` |
| 8C12F050 | `_log10` | `_log10.obj` (744 octets) | `__log10` |

- Les octets ne tranchent pas : les deux membres sont identiques (`-fpu=single` : `double` = `float`).
- Seule référence à 8C12BA18 dans l'image : le pool de `sdPstmCalcHzToBaseNote` 8C350A74
  (mot 8C350ADC). Dans le membre `libsg_sd`, cette relocation vise `_log10`, c'est-à-dire la
  fonction C `log10`. Rien n'appelle `log10f`.
- 8C12F050 est l'aide interne `_log10` (C) de la libc SHC, symbole `__log10`. Son nom est juste.
- Nom établi : **`log10`** (C) pour 8C12BA18. Ligne proposée pour `symbols/analysis-names.csv`
  (remplace la ligne `log10f`) :

```
8C12BA18,log10,analysis,probable,libc Hitachi SHC: _in_log10s puis errno 0x44C/0x44D; seul appelant sdPstmCalcHzToBaseNote (libsg_sd) par la relocation _log10 (fonction C log10); membres log10.obj et log10f.obj identiques a l octet; phase 124 docs/228-near-5-lot6.md
```

- **Non appliqué** : ce n'est pas sûr dans mon périmètre. Il faut aussi changer la preuve SHC
  `tests/mwshc/shc/hitachi_libc_2.c` (`float log10f(float)` → `double log10(double)`, mêmes octets
  attendus en `-fpu=single`, à vérifier). Et `known_names()` du générateur normalise `log10` et
  `_log10` au même nom : le `@sym` resterait ambigu, donc masqué, sans gain. Mêmes doutes possibles
  pour `floorf`, `frexpf`, `logf` voisines (non étudiées).

## 3. Lignes `sdk-island` : garde explicite

- 138 lignes `sdk-island` dans `symbols/sdk-analysis-names.csv`. 123 portent la note générée
  (fin `; tools/match_sdk_libs.py --islands`). 15 sont écrites à la main dans `sdk_text` : les 13
  du lot 7 de la phase 123 et `njFadeDisable`, `njFadeEnable` (phase 122).
- `write_islands()` remplaçait tout le bloc : il aurait effacé les 15.
- Changement dans `tools/match_sdk_libs.py` (aucun CSV touché) :
  - `ISLAND_TAG` : fin de note des lignes générées (la génération l'utilise) ;
  - `HAND_ISLAND_ROWS` : les 15 adresses, avec leur origine ;
  - `hand_island()` : `write_islands()` garde ces lignes telles quelles ; `--check` les ignore et
    les traite comme des lignes à la main (elles masquent une ligne générée à la même adresse) ;
  - garde : une ligne `sdk-island` sans `ISLAND_TAG` et absente de la liste arrête `--islands`
    avec un message (pas d'effacement silencieux).
- Essai (brouillon) : `write_islands()` avec les 123 lignes générées actuelles sur une copie du CSV.
  Les 15 lignes restent. Seule différence : 22 notes d'autres provenances entre guillemets, dont
  `write_islands()` remplace la virgule par `;` (comportement d'avant, hors de ce lot).
  Garde testée : liste privée d'une adresse → arrêt avec le message.
- `--islands` ne tourne pas sur cette machine : `tools/external/katana-sdk-r11b` est absent. La
  régénération réelle n'a donc pas été essayée.
- Non changé : la note générée par `function_bounds.py` pour ces débuts (« place dans un ilot
  SHC ») reste inexacte dans `sdk_text` ; la changer modifierait `function-bounds.csv`.

## 4. Fonctions sans occurrence au début

Après ce lot : **619** fonctions de `sdk_text` ni prouvées ni rejetées (937 en phase 123 ; les
tranches en absorbent 322). Recensement sans rien changer (brouillon `census.py`).

Population entière, par indice simple :

| Indice | Fonctions |
|---|---:|
| Nom présent dans un membre Gnu R10.1, octets différents (autre version) | 341 |
| Aucun nom du kit ; 12 premiers octets trouvés dans une fonction de membre à +k | 53 |
| Aucun nom ni octets du kit | 225 |

Échantillon de 60 (graine 2026), relu :

| Catégorie | Nombre | Exemples |
|---|---:|---|
| Membre d'une autre version (même nom, octets différents) | 25 | `mwSfdDestroy` (écart +0xE), `syRtcCountToDate` (+0x14E), `OS_Htonl` (+0) ; 9 portent un nom `r11.libX.a.` (version R11 nommée en phase 14) |
| Statique sans nom du kit (nom d'analyse) dans une bibliothèque du kit | 28 | `fm_memcpy`, `bl_clear_all`, `dl_eeprom_write`, `cvFsOpen`, `gdci_make_err_msg`, `free9` |
| Octets vus dans une fonction de membre à +k | 7 | 2 nets (une seule occurrence) : `gdfs_dirrec_set_current` dans `_gdFsReadWG` +0x66, `njsetlightintens_scale_color` dans `_njLightOverhauserMotionF` +0x360 ; 5 bruit (séquences communes, 14 à 336 occurrences) |
| Données | 0 | — |
| Code du jeu lié | 0 | — |

Lecture : l'essentiel est une autre version des bibliothèques (même nom, écart tôt), et des
statiques de ces mêmes membres. Aucun début ne tombe sur des données dans l'échantillon. Les deux
cas « à +k » nets ne prouvent pas un faux début : 12 octets suffisent à une coïncidence de code
recopié (fonction en ligne).

Suite proposée :

1. Comparer les 341 « autre version » à R11b et SEGA Library 2.00J (absents de cette machine), au
   même début, par la même méthode. Un membre identique d'une autre version serait une preuve.
2. Pour les statiques sans nom : chercher le membre englobant par les voisines prouvées (même
   membre de part et d'autre), puis la tranche correspondante, dans la version qui correspond.
3. Pour les cas « à +k » nets : relire les bornes (début faux ou code en ligne).

## Points à trancher

1. **Intégrer les 419 lignes** de `scratch/p124/lot6-rows.csv` dans `symbols/proofs.csv` (même
   format que les lignes `sdk/` de la phase 123 ; les tranches le disent dans l'hypothèse).
   Aucune ligne existante ne change ni ne disparaît.
2. **Syntaxe `sym[0xS:0xE]`** dans `@addr` : seul `check_proofs_symbols.py` lit le symbole des
   fichiers `sdk/` en plus de `mw_compare.py` ; `proof_signatures.py` ne lit que les `.cpp`.
   D'autres lecteurs futurs du second champ devront retirer la tranche (`mw_compare.parse_slice`).
3. **14 statiques `FUN_…`** désormais prouvées sans nom (liste : `check_proofs_symbols.py` avant le
   correctif, § 1) : à nommer par analyse, ou laisser.
4. **`_log10`** (§ 2) : renommer 8C12BA18 en `log10` avec la preuve SHC, ou garder `log10f`.
5. **Notes à virgule** : `write_islands()` réécrit 22 notes entre guillemets d'autres provenances
   (virgule → `;`). Hors de ce lot ; à corriger dans les notes ou dans l'outil.
6. **Note « place dans un ilot SHC »** de `function_bounds.py` pour les 15 débuts `sdk_text` (§ 3).

## Fichiers modifiés

- `tools/mw_compare.py` : étiquette de tranche (`parse_slice`, `slice_func`, docstring).
- `tools/sdk_library_proofs.py` : tranches à la place du rejet `englobe`, lignes `--rows` et
  `--report`, en-tête des fichiers générés.
- `tools/check_proofs_symbols.py` : tranche interne = `preuve-generique`.
- `tools/match_sdk_libs.py` : `ISLAND_TAG`, `HAND_ISLAND_ROWS`, `hand_island()`.
- `tests/mwshc/sdk/` régénérés : `katana_libmodem.c`, `katana_libninja.c`, `katana_libsg_sd.c`,
  `katana_libshinobi.c`, `katana_libsofdec.c`, `katana_libtcp.c`.
- Ce document. Aucun fichier de `symbols/` touché.

## Auto-contrôle

20 étiquettes en tranche tirées au hasard (graine 2026), vérifiées sans `mw_compare.py` :
`sh-elf-ar x`, `sh-elf-objdump -t/-r`, `sh-elf-objcopy --dump-section`, octets S à E de la
section depuis le symbole, mots relogés exclus, contre l'image à ADDR ; puis tranche ≤ début
suivant et taille de `functions.csv` ≤ E − S. Résultat : **20/20 conformes** (dont 12 tranches
internes, par exemple `_vmsfs_xdefrag[0xB8C:0xBC4]`, `_ICMP_Send[0x1E0:0x296]`).
