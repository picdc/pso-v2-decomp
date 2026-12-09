# 233 — Phase 129, lot 6 : bornes et noms de `sdk_text` (US4)

_Worktree `wt/p129-6`, branche `phase129-6`, base `28930422`. 2026-12-09. Brouillon durable :
`../scratch/p129/lot6/` (scripts `bin/layout.py`, `bin/flowsize.py`,
`dis.sh` ; recensement `layout2.txt` ; lignes `lot6-rows.csv`)._

## Bilan

| Mesure | Avant | Après |
|---|---:|---:|
| Fonctions de `sdk_text` (`functions.csv`) | 4 894 | **4 912** (+20 débuts, −2 faux débuts) |
| `sdk_matched` | 4 712 | **4 743** (+31 : +32 prouvées, −1 fusionnée) |
| Octets prouvés (R10.1 + R11b, mesure du générateur) | 619 846 / 642 904 (96,41 %) | **622 642 / 644 612 (96,59 %)** |
| Prouvées par R10.1 / R11b | 4 294 / 418 | 4 325 / 418 |
| `run_proofs.sh tests/mwshc/sdk/*` | 21 fichiers | 21 fichiers, **4 743/4 743**, 0 échec |
| `check_proofs_symbols.py --check` | 0 | **0 contradiction** |
| `function_bounds.py --check` | OK | **OK** (2 356 lignes : +23 `create`, +2 `delete`, 1 `split` devenu `delete`) |
| `check_bodies.py --check` (journal du dépôt principal, partie `sdk/` remplacée par `-v`) | OK | **OK** |
| Point fixe R10.1 → R11b → R10.1 → R11b | — | atteint (md5 des 21 fichiers identique) |
| `match_sdk_libs.py --out COPIE` | — | identique (`cmp`) |
| Lignes pour `proofs.csv` | — | 32 à ajouter, 7 à remplacer, 1 à retirer |

Cible de la mission : +15 (12 fmMng + 3 débuts). Obtenu : fmMng +13 (12 + `fm_mem_equal` entier),
6 débuts de tête au lieu de 3, et 13 autres débuts trouvés par la même méthode ; −1 par la fusion
de 8C39914C dans `njCreateLight`.

## 1. Faux début 8C3856F0 (`fm_mem_equal`)

- Code : 8C3856E0 `bra 8C3856F0 ; nop`, corps 8C3856E4-8C3856EF (`rts ; mov #0,r0` au milieu),
  test 8C3856F0 `cmp/pl r6 ; bt.s 8C3856E4`. Boucle tournée de mwshc/gcc : 8C3856F0 n'est pas une
  entrée. Aucune référence (ni littéral, ni `bsr`, ni mot de données).
- La règle `thunk` (phase 113, cas « après un rts du corps ») le voit déjà. Elle l'écartait parce que
  la source de 8C3856F0 est `ANALYSIS` (nom de `sdk-analysis-names.csv`) et non `DEFAULT`.
- Changement : la règle admet `DEFAULT` et `ANALYSIS`. Les noms `IMPORTED` / `USER_DEFINED` restent
  exclus (essai : seules trois fonctions `IMPORTED` s'y ajouteraient, de vrais symboles du kit atteints
  par un `bra` terminal). Effet mesuré : une seule ligne nouvelle, 8C3856F0.
- Ligne : `8C3856F0,delete,…,faux debut: cible du bra d'entree de 8C3856E0 (rotation de boucle) apres
  un rts du corps; branchement de retour vers 8C3856E4; sans autre reference`.
- `ApplyBounds` (post) ne supprime que les fonctions `DEFAULT`. Le nom est donc déplacé :
  `sdk-analysis-names.csv` perd la ligne 8C3856F0 et gagne `8C3856E0,fm_mem_equal`. Au moment
  d'`ApplyBounds` post, 8C3856F0 est `FUN_` (les noms viennent après, par `ApplyFunctionNames`).
- `fm_mem_equal_wrap` (nom du graphe d'appels sur 8C3856E0) disparaît de lui-même.

## 2. Débuts absents : têtes et tables du kit

### Méthode (point 4 de la mission)

Script `bin/layout.py` (brouillon). Pour chaque membre placé par une étiquette de
`tests/mwshc/sdk/` (base de section = adresse − offset du symbole, ou − S pour `@head:`), si
**toute** la section exécutable est égale à l'image (mots relogés masqués) :

1. chaque relocation `R_SH_DIR32` du membre vers sa section de code (symbole de section + addende,
   addende en place lu dans le mot) donne une adresse ; si ce n'est ni un symbole ni un début de
   `functions.csv`, elle est listée ;
2. chaque début de `functions.csv` dans la section qui n'est ni symbole, ni cible de relocation, ni
   cible de `bsr`, est listé (faux début possible).

Liste 1 : 50 adresses. Revue une à une (désassemblage et usage du littéral) :

| Source de la relocation | Adresses | Décision |
|---|---|---|
| mot de `DSG` (table de pointeurs de fonctions) | 11 : 8C397314, 8C397334, 8C39A9B4, 8C39AA00, 8C39B4FC, 8C39B548, 8C39BD66, 8C39D300, 8C39D34C, 8C39E1D4, 8C39E3A6 | **débuts** |
| littéral rangé comme rappel par défaut (`kmiInitCallback`) | 7 : 8C3C3492, 8C3C3496, 8C3C349A, 8C3C34C0, 8C3C34C4, 8C3C34C8, 8C3C34CC (`rts ; nop`) | **débuts** |
| littéral écrit dans la table de VBR (gestionnaire d'interruption) | 2 : 8C37B76C, 8C37B790 (`sh4tmr_`) | **débuts** |
| littéral suivi de `jmp` dans la même fonction (saut en P2, asm des fibres, cas de `switch`) | 30 : `adx_fcch`, `syCache_`, `syhw_`, `sg_syf2_`, `gdctl_` (R11b, `CSG`), `tcprecv` | étiquettes internes : rien |

Liste 2 : 34 adresses. 31 sont des statiques atteintes par un `bra` terminal d'une autre fonction
(atcom, v25ter, roc_k56…) : vrais débuts. Restent :

- **8C3856F0** (§ 1) ;
- **8C39914C** (§ 3) : faux début ;
- 8C3C1400, 8C3C14E0 (dans le symbole `_kmiFBGarbageCollect`) : prologue complet après bourrage et pool
  propres, sans référence. Statiques non référencées plausibles : **gardés** (pas certain) ;
- 8C38B6E8 `njSetFadeColor` (`rts ; nop` dans le symbole `_njSetCameraDepth`) : sans référence,
  gardé (déjà noté au lot 5 de la phase 128).

### Têtes (mission : 3 attendus, 6 trouvés)

Chacune des trois têtes de 0x98 / 0xBC octets contient **deux** fonctions de 0x4C : la seconde suit
le `rts ; fmov @r15+,fr15` de la première. Le prologue `fmov fr15,@-r15 ; sts.l pr,@-r15` n'est pas un
prologue strict : la règle `prologue` ne le voit pas. Les tables `DSG` des trois membres pointent les
deux.

### Mécanisme

Liste `MANUAL` de `tools/function_bounds.py` (même forme que `njTexMemCopy16…` de la phase 123), une
note par début : membre, offset dans `PSG`, mot qui le référence. Lignes `create`, `certain`.
Raison : la règle `data` est limitée à `game_text` ; l'étendre à `sdk_text` donnerait 1 400 cibles, la
plupart des étiquettes (essai `relax`, rejeté).

## 3. Faux début 8C39914C (suite de `njCreateLight`)

- `njCreateLight` 8C399134 : `bf.s 8C39914C` puis `rts ; nop` (retour anticipé) et pool. 8C39914C
  empile r14/PR puis lit r0, r1, r2, r3 posés par 8C399134. Membre `njCreateLight_.obj.elf` : un seul
  symbole `_njCreateLight` (0x90-0x210) sur les deux.
- Ligne venue de la règle `prologue` (`split`, « prologue apres rts en 8C399142 »), collante.
- Mécanisme neuf, petit : `EARLY_RETURN_STARTS` (même forme que `PATCHED_STARTS`). `candidates()` écrit
  la ligne `delete` ; `main()` la fait passer devant la ligne collante (comme la règle `tail`) ;
  `check()` l'admet si l'adresse suit un `rts` et qu'un `bt/bf(.s)` des 0x40 octets avant y saute
  (`early_return()`), sinon erreur. Docstring : règle `early`.
- Effet : `njCreateLight` est prouvée entière (`@addr 8C399134 _njCreateLight`) ; 8C39914C sort du
  dénominateur et du numérateur.

## 4. Noms

| Adresse | Avant | Après | Fichier |
|---|---|---|---|
| 8C356BD8 | `r8.libsofdec.a._ADXB_CheckAiff` (CRC) | `adxb_parse_aiff_header` | `manual-labels.txt` |
| 8C3856E0 | `fm_mem_equal_wrap` | `fm_mem_equal` (déplacé de 8C3856F0) | `sdk-analysis-names.csv` |
| 8C397314 / 8C397334 | — | `njmotsrc_motion_data0` / `_data1` | idem |
| 8C39A9B4 / 8C39AA00 | — | `njdrawline2d_start_color` / `_start_tex` | idem |
| 8C39B4FC / 8C39B548 | — | `njdrawpolygon2d_start_color` / `_start_tex` | idem |
| 8C39D300 / 8C39D34C | — | `njdrawtriangle2d_start_color` / `_start_tex` | idem |
| 8C39BD66 | — | `njdrawpolygon2d_outline_tex` | idem |
| 8C39E3A6 / 8C39E1D4 | — | `njdrawtriangle2d_fill_fan_color` / `_fill_fan_tex` | idem |
| 8C37B76C / 8C37B790 | — | `sh4tmr_tmu1_isr` / `sh4tmr_tmu2_isr` | idem |
| 8C3C3492 … 8C3C34CC | — | `kmcalbac_null_callback_<adresse>` (7, nom de position) | idem |

- **8C356BD8** : statique de tête d'`adx_baif.obj.elf` (preuve `@head:_ADXB_CheckAiff[0x0:0x2E2]`).
  Le nom CRC vient de `DreamcastRE.java` : le symbole r8 de 790 octets = cette statique (0x2E2) +
  le vrai `_ADXB_CheckAiff` (0x34). Le vrai `_ADXB_CheckAiff` est bien 8C356EBA (`sdk-matches.csv`
  exact, preuve `@addr 8C356EBA _ADXB_CheckAiff`) : **vérifié, juste**. Seul appelant de 8C356BD8 :
  `bsr` en 8C356F1A dans `ADXB_CheckAiff`. Il lit des champs 32 bits gros-boutistes à r4 : nom
  descriptif, confiance `probable`.
- Pourquoi `manual-labels.txt` : `DreamcastRE` ne renomme que les `FUN_` ; `ImportLabels` (pré-script)
  passe avant, donc le nom CRC n'est plus posé. `sdk-crc-overrides.txt` ne sert pas ici (il demande une
  ligne exacte de `sdk-matches.csv`, absente pour une statique).
- Noms des débuts neufs : rôle lu dans le code et l'ordre des tables (`start_*` : `njSetkmColorMode`
  puis `njStartVertex{NonTex,Tex}{Trans,Opaque}` ; `fill_fan_*` : ordre liste/éventail/bande des
  voisines de la table 8C40CE18). Confiance `probable`.
- Collisions CRC de `DreamcastRE` sur les 21 débuts nommés : aucune (calcul sur `sdk-symbols.txt`).

## 5. Ajout du coordinateur : ASK (NETSDK104, lot 5)

- Trois débuts absents (îlot SHC de `game_text`), même mécanisme (`MANUAL`, `create`, `certain`) :
  8C1F5536 `del_kana_buf`, 8C1F55D4 `ask_connect_bit_test` (statique de tête du module `connect_` :
  bit n d'une table de bits, `probable`), 8C1F8CCC `dic_setgaku`. Chacun suit un `rts` + pool.
- Nom : 8C1F5E2C `caseD_14` → `api_movekh` (`sdk-analysis-names.csv`, `certain`). Sans le `_` de tête,
  comme `syMalloc_default_malloc` (phase 127). `caseD_14` est `ANALYSIS` : `ApplyFunctionNames` le
  remplace.
- `functions.csv` : 3 lignes et le nom, état attendu après les passes.
- À signaler (non touchés) : `tests/mwshc/shc/ask_romaji.c` (`FUN_8C1F5536`, l. 306) et
  `tests/mwshc/shc/ask_conn.c` (`FUN_8C1F55D4`, l. 26) écrivent ces fonctions sans étiquette ; leurs
  commentaires disent « sans ligne dans functions.csv », ce qui ne sera plus vrai. Ils passent toujours
  (`run_proofs.sh` : 23 fichiers, 0 échec ; `check_proofs_symbols` : 0 contradiction).
- `pending_ask.c` n'est pas vérifiable ici (le lecteur SYSROF est dans le worktree du lot 5). Les noms
  posés correspondent aux symboles de ses étiquettes ; la tête donnera `preuve-generique`.
- Les lignes de `proofs.csv` de ces 4 preuves sont au lot 5.

## 6. `functions.csv` : édité à la main (état attendu des passes)

Le générateur lit `functions.csv` : sans l'éditer, aucun gain. Changements : 23 lignes neuves, 2
retirées (8C3856F0, 8C39914C), tailles 8C3856E0 4 → 28 et 8C399134 18 → 342, 3 noms. Les tailles sont
estimées comme Ghidra (octets d'instructions atteints par le flot, appels non suivis : `bin/flowsize.py`,
contrôlé sur 11 fonctions voisines, 10 identiques). Ghidra n'a pas été lancé.

## 7. Effet attendu aux passes

- `ApplyBounds` pré : crée les 23 débuts. Post : supprime 8C3856F0 et 8C39914C (tous deux `FUN_` à ce
  moment) et recalcule par le flot les corps de 8C3856E0 (28 o.) et 8C399134 (342 o.).
- `ImportLabels` : `adxb_parse_aiff_header` (USER_DEFINED) ; `DreamcastRE` n'y touche plus.
- `name_functions.py` : essayé puis remis en état ; diff attendu de `function-names.csv` : 23 lignes
  neuves de `sdk-analysis-names.csv`, 8C3856E0 `fm_mem_equal` (au lieu de `fm_mem_equal_wrap`),
  8C3856F0 retiré, plus les 4 lignes ASK.
- `signatures.csv` / `analysis-signatures.csv` : 8C356BD8 suit le nouveau nom ; les débuts neufs
  reçoivent une signature ; 8C39914C disparaît.
- Décompilation : `fm_mem_equal` devient une boucle entière (plus un appel à une « fonction » test) ;
  `njCreateLight` est entière ; les 20 statiques de `sdk_text` sont décompilées comme fonctions au lieu
  de code non attribué. Les corps voisins ne changent pas (ils finissaient déjà avant ces débuts).
- Couverture : `sdk_text` 4 894 → 4 912 fonctions ; `sdk_matched` 4 712 → 4 743.
- Risque : si Ghidra donne une taille plus grande que la tranche (`englobe-borne` / `tete-borne`),
  relancer `tools/sdk_library_proofs.py` (R10.1 puis `--sdk-version r11b`) et `function_bounds.py`.
  Si l'export diffère de mon édition, l'export gagne (il régénère `functions.csv`).

## 8. Preuves régénérées

`katana_libninja.c` et `katana_libshinobi.c` seulement. Relu : nouvelles tranches
(`_njMotionObjScale`, `_syTmrInt1Cancel`, `_kmSetPALEXTCallback`, têtes de `_njDrawLine2D`,
`_njDrawPolygon2D`, `_njDrawTriangle2D`, `_fmMngInit` 12 tranches), `_njCreateLight` entière. R11b :
inchangé (418).

## Lignes pour `symbols/proofs.csv`

`../scratch/p129/lot6/lot6-rows.csv`, première colonne `action`
(`ajouter` 32, `remplacer` 7, `retirer` 1), puis le format de `proofs.csv`. À remplacer : 8C356BD8
(nom), 8C37B716, 8C3972F6, 8C399134, 8C39BC8E, 8C39E0EC, 8C3C3478 (bornes de tranche). À retirer :
8C39914C.

## Points à trancher

1. **Mécanismes** : règle `thunk` élargie à `ANALYSIS` ; liste `EARLY_RETURN_STARTS` (1 entrée) ;
   21 + 3 entrées `MANUAL`. Alternative pour les tables : une règle « relocations du kit » dans
   `function_bounds.py` (lirait les archives du kit ; non fait).
2. **`functions.csv` édité à la main** avant les passes (§ 6).
3. **Noms `probable`** des statiques (§ 4) et nom de position des 7 rappels vides.
4. **Gardés sans preuve de fausseté** : 8C3C1400, 8C3C14E0, 8C38B6E8 (§ 2).
5. **ASK** : commentaires de `ask_romaji.c` / `ask_conn.c` à aligner (lot des sources SHC).

## Fichiers modifiés

- `tools/function_bounds.py` : règle `thunk` (`ANALYSIS`), `EARLY_RETURN_STARTS`, `early_return()`,
  garde dans `check()`, remplacement de la ligne collante, 24 entrées `MANUAL`, docstring.
- `symbols/function-bounds.csv` (régénéré), `symbols/functions.csv`, `symbols/sdk-analysis-names.csv`,
  `symbols/manual-labels.txt`.
- `tests/mwshc/sdk/katana_libninja.c`, `tests/mwshc/sdk/katana_libshinobi.c` (régénérés).
- Ce document. Pas touché : `tools/mw_compare.py`, `tools/sdk_library_proofs.py`,
  `tools/match_sdk_libs.py`, `sdk-matches.csv`, `function-names.csv`.
