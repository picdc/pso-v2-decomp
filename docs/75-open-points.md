# 75 — Points ouverts et rendu (phase 16, chantier US4)

_2026-10-19. Chantier US4 de `specs/015-signatures-units-residue/` (SC-004). Copie Ghidra de
mesure : `build/ghidra-p16-4`._

Ce chantier tranche les quatre points ouverts de la phase 15, réduit les prototypes
`(this, ...)` et les doubles branches FPSCR restants, et remplace des noms structurels
(`Classe_vNN`, `vt8C…_`). Les patterns nouveaux sont rangés dans [45](45-codegen-patterns.md).

## Bilan

| Mesure | Avant | Après | Objectif |
|---|---:|---:|---|
| Points ouverts de la phase 15 tranchés | 0 / 4 | **4 / 4** | 4 / 4 |
| Prototypes `(this, ...)` (copie, `ListThisVarargs`) | 545 (551 au journal) | **271** | < 400 |
| … dont parmi les 545 de départ, d'après `this-only.csv` | 545 | 286 | — |
| Fonctions à doubles branches FPSCR (`fpscr_render.py`, export complet) | 20 (303 tests) | **4** (98 tests) | classer, corriger |
| Artefacts `in_r4..7`, `in_frN`, `in_stack` (export complet) | 2 258 | 1 369 | — |
| Noms structurels (`_vNN`, `vt8C…_`) | 138 | **104** (106 dans la copie) | ≥ 30 remplacés |
| Vtables anonymes (`unnamed` + `orphan`) | 38 | **30** | — |
| Vtables (`vtables.csv`) | 1 150 | 1 147 | — |
| Globales nommées (`globals.csv`) | 423 | 449 (2 renommées) | — |
| Auto-contrôle noms, globales, champs, vtables (20, graine 2026) | — | **20 / 20** | ≥ 18 / 20 |
| Auto-contrôle prototypes déclarés (20, graine 2026) | — | **20 / 20** | ≥ 18 / 20 |

Contrôles : `function_bounds.py --check` OK ; `class_layouts.py && --check` OK (75 383
assertions, 0 erreur) ; `check_globals.py` OK (0 erreur) ; `this_only.py` déterministe (deux
exécutions identiques ; `--r4-only` inchangé, 11 617 lignes) ; `class_hierarchy.py --validate`
OK (0 violation, accord phase 1 inchangé). Mesures : copie `build/ghidra-p16-4`, chaîne
`ApplyHierarchy`, `ApplyMethodNames`, `ApplyTypes` (signatures de HEAD, pour isoler ce chantier
de l'US1), `ApplyGlobals`, `ApplyDataTables`, `ApplyFpscrConvention`, `ApplyIndirectFpscr`, puis
`ExportDecomp` complet dans le scratchpad. `build/decomp` n'est pas modifié.

## 1. Bornes de 8C38631C et 8C3864CA : vt8C386530 n'est pas une vtable

**Cause.** `ApplyVtables.java` crée une fonction à chaque slot de `symbols/vtables.csv`.
`find_vtables.py` y mettait 8C386530 : deux mots nuls suivis de trois adresses de code, et une
instruction qui charge l'adresse par le literal pool (8C3864E6). Or ce sont deux variables de
l'assembleur des fibres de Shinobi (`sg_syf2_.obj`, R10.1) : le SSR et le SPC sauvés par
`syFbrDelayedSwitchToFiber2`, rangés juste avant son literal pool. Les trois « slots » sont ce
pool : 8C38630C (`syFbrSwitchToFiber_ISR_START`), 8C38631C et 8C3864CA, deux étiquettes
internes atteintes par `jmp @r0` ([45] P1.14).

- 8C38631C est la suite de `syFbrSwitchToFiber_ISR_START` (taille 0x19C dans `sdk-matches.csv`,
  8C38630C..8C3864A8). `syFbrSwitchToFiber` (8C3862B4) y saute aussi.
- 8C3864CA est l'intérieur de `syFbrDelayedSwitchToFiber2` (8C3864C0, 132 octets), où
  `syFbrDelayedSwitchToFiber` (8C3864B4) saute.
- Dans la copie, les deux sauts sont des `COMPUTED_JUMP` d'origine `ANALYSIS`, pas des appels :
  sans la fausse vtable, l'analyse ne crée pas de fonction à ces adresses.

**Correction (`tools/find_vtables.py`).** Une vtable n'est jamais écrite : son adresse est rangée
*dans* un objet (`mov.l rN,@(24,rM)`), jamais utilisée comme base d'une écriture. Règle : un
candidat dont une instruction de chargement est suivie, dans les 5 instructions et avant toute
redéfinition du registre, d'une écriture `mov.x rM,@rN`, `mov.l rM,@(d,rN)` ou
`mov.x r0,@(d,rN)` n'est pas une vtable. Effet : 1 150 → 1 147 vtables, trois orphelines
retirées, aucune autre ligne changée.

| Candidat retiré | Écriture | Nature |
|---|---|---|
| 8C386530 | 8C3864E8 `mov.l r2,@r3` | SSR sauvé (`sg_syf2_.obj`) |
| 8C40BFA4 | 8C35F876 `mov.l r5,@r1` | objet du rappel d'erreur de `gdCi` (`gdCiEntryErrFunc`), juste avant la table d'interface 8C40BFAC |
| 8C40CCB0 | 8C38C680 `mov.l r4,@r3` | variable de `njloadtextureln_` (lue en 8C38D1CA) |

Les fonctions des deux autres faux slots (`gdCiExecServer`…, `njLoadFileTexture`…) restent
créées par `ApplySdkMatches.java`. `vtables.csv` est régénéré ; `class-hierarchy.csv` aussi
(trois lignes `orphan` en moins). Au prochain passage complet, `vt8C386530_v01` et `_v02`
disparaissent (deux noms structurels de moins). La copie garde les deux fonctions, créées par
un passage précédent : seule une reconstruction les supprime.

## 2. Slot 28 `use` de `TItem`

**Constat ([71]).** Le slot 28 est défini par `TItem` (vtable 8C26E500, parent `TObjColli` à 15
slots). Deux lignes intermédiaires le nomment déjà : `TItemWeapon` 28 `attack`, `TItemProShield`
28 `start_guard_effect`. Une ligne `TItem` 28 `use` passait avant elles dans `slot_names()`
(`tools/pso_gc_match.py`) : elle aurait renommé `TItemWeapon_attack` et
`TItemProShield_start_guard_effect`. (Le slot 28 de `TObjAction` est `try_hit`, nommé : la
mention de `TObjAction` dans la spec ne visait que ce conflit.)

**Changement de `slot_names()`.** Pour chaque fonction, on cherche d'abord, depuis chaque vtable
qui la porte, la ligne intermédiaire la plus proche (elle-même ou un ancêtre). Si toutes les
vtables qui la portent en ont une, et du même nom, cette ligne gagne. Si aucune n'en a, la ligne
de la classe qui définit le slot s'applique. Si certaines en ont et d'autres non, c'est un
conflit : pas de nom. Avant, la ligne de la classe définissante passait toujours en premier.

**Vérification.** Le changement seul ne modifie pas `method-names.csv` (`diff` vide). Avec la
ligne `8C26E500,28,use` : une seule méthode change, 8C022C9C `TItem_v28` → `TItem_use`.
`TItemWeapon_attack` (8C076598, 114 vtables) et `TItemProShield_start_guard_effect` (8C0E87F4)
restent ; `TItemObj_use` (8C0E7650, nom `USER_DEFINED`) aussi.

**Indices de `use`.** `sub6x27_handler` (paquet `G_UseItem_6x27` de newserv) appelle le slot 28
(`vtable[0x1e]`) sur l'objet trouvé par `item_id`, le joueur en r5 ; `TItemObject` et ses 12
filles y mettent `TItemObj_use` ; la base est un `rts` vide (mag, armure, unité, argent).

`tools/pso_gc_match.py` n'était pas dans la liste des fichiers du chantier, mais le changement
demandé est dans sa fonction `slot_names()` : il est signalé à l'agent principal.

## 3. `TWindowDD` +0x8C : règle NaN / dénormale (`tools/class_layouts.py`)

`type_field()` typait `f32` tout champ de 4 octets qu'un `fmov.s` touche. Règle nouvelle : un
champ n'est pas `f32` s'il porte une extension ou une comparaison entière, s'il reçoit un
`new`/`create`, ou s'il reçoit une constante non nulle qui n'est pas un flottant plausible
(exposant 0 : petit entier ou dénormal ; exposant 0xFF avec mantisse : NaN) **et** que les
`fmov.s` font au plus la moitié de ses accès. La garde sur la proportion vient de la
contre-épreuve : `TItemMagSub` +0x80 reçoit `-1` entier dans le constructeur (8C1F2236), mais
4 accès sur 5 sont des `fmov.s`, dont `fldi1 ; fadd` (8C1F2686) : c'est un `float` à valeur
sentinelle, il reste `f32`.

| Champ | Avant | Après | Constantes | `fmov.s` / accès |
|---|---|---|---|---:|
| `TWindowDD` +0x68 | `f32` | `u32` | 0, 1 | 1 / 15 |
| `TWindowDD` +0x6C | `f32` | `u32` | 0, 2 | 2 / 19 |
| `TWindowDD` +0x70 `preview_window` | `f32` | `void *` | 0, 2 | 1 / 26 |
| `TWindowDD` +0x8C | `f32` | `u32` | 0xFFFFFFC4, 0xFFFFFFCE, 0xFFFFFFFF | 2 / 53 |
| `TWindowDD` +0x90 | `f32` | `u32` | 0xFFFFFFFF | 3 / 11 |

Ce sont exactement les champs signalés en [69] §1.3, plus `preview_window` (pointeur créé par le
constructeur). Aucun autre champ des 7 024 ne change. La note du champ dit pourquoi
(`fmov.s ecarte (constante non flottante 0x…, n fmov.s sur m acces)`). `field_names.py` n'a pas
eu besoin de changer.

## 4. Globales `npc_b00_*` et leurs 13 sœurs (`symbols/globals.csv`)

`npc_b00_rel` / `npc_b00_texlist` (8C4ED1C0/C4) portaient le nom du fichier
(`npc_b00_data.rel`, `n_b00_body.pvm`), alors que la classe est `TObjNpcNHW00` (chaîne
8C32956C, juste avant les deux noms de fichier). Les globales de ressources suivent ailleurs la
convention `<Classe>_<ressource>` (`TObjNpcMaleTall_model`…), que la règle A de
`proof_signatures.py --name-fixes` lit ([69] §1.1). Elles deviennent `TObjNpcNHW00_rel` et
`TObjNpcNHW00_texlist`.

Le même motif existe pour 13 autres classes de PNJ, dont les globales n'avaient pas de nom.
Chaque chargeur (32 octets) appelle `load_rel_file(<chaîne>+13)` puis
`LoadPvmFileTls(<chaîne>+30)`, la chaîne étant le nom de la classe, et range les deux résultats ;
la fonction suivante les libère (`njReleaseTexture` 8C38A474, `rel_file_release` 8C1056E8) ; la
suivante (`_create`) les lit. Les 28 globales ont été vérifiées par script (chargeur, libération
et création citent la même adresse ; genre `rel`/`pvm` selon l'appel) et ont une valeur de tas
non nulle dans 3 dumps.

| Classe | `_rel` | `_texlist` | Fichiers | Chargeur |
|---|---|---|---|---|
| `TObjNpcNHW00` | 8C4ED1C0 | 8C4ED1C4 | `npc_b00_data.rel`, `n_b00_body.pvm` | 8C1A43B0 |
| `TObjNpcARW00` | 8C4ED1E0 | 8C4ED1E4 | `npc_f00_data.rel`, `n_f00_w_body.pvm` | 8C1A4570 |
| `TObjNpcHFW00` | 8C4ED220 | 8C4ED224 | `npc_g00_data.rel`, `n_g00_body.pvm` | 8C1A483C |
| `TObjNpcHHM00` | 8C4ED240 | 8C4ED244 | `npc_a00_data.rel`, `n_a00_w_body.pvm` | 8C1A49FC |
| `TObjNpcHRM00` | 8C4ED260 | 8C4ED264 | `npc_d00_data.rel`, `n_d00_w_body.pvm` | 8C1A4BBC |
| `TObjNpcNFM00` | 8C4ED280 | 8C4ED284 | `npc_h00_data.rel`, `n_h00_body.pvm` | 8C1A4D7C |
| `TObjNpcNFW00` | 8C4ED2A0 | 8C4ED2A4 | `npc_i00_data.rel`, `n_i00_body.pvm` | 8C1A4F3C |
| `TObjNpcARM00` | 8C4ED2C0 | 8C4ED2C4 | `npc_e00_data.rel`, `n_e00_w_body.pvm` | 8C1A50FC |
| `TObjNpcNHW01` | 8C4F3820 | 8C4F3824 | `npc_b01_data.rel`, `n_b01_e_body.pvm` | 8C1C4BB4 |
| `TObjNpcHRM01` | 8C4F3840 | 8C4F3844 | `npc_d01_data.rel`, `n_d01_e_body.pvm` | 8C1C4D74 |
| `TObjNpcNFW01` | 8C4F3860 | 8C4F3864 | `npc_i01_data.rel`, `n_i01_e_body.pvm` | 8C1C4F34 |
| `TObjNpcNFM01` | 8C4F3880 | 8C4F3884 | `npc_h01_data.rel`, `n_h01_e_body.pvm` | 8C1C50F4 |
| `TObjNpcAHM01` | 8C4F38A0 | 8C4F38A4 | `npc_c01_data.rel`, `n_c01_e_body.pvm` | 8C1C52B4 |
| `TObjNpcHFW01` | 8C4F38C0 | 8C4F38C4 | `npc_g01_data.rel`, `n_g01_e_body.pvm` | 8C1C5488 |

L'ancienne note citait 8C1A43A0 comme chargeur : c'est 8C1A43B0 (corrigé). Les 13 chargeurs et
13 libérations sont encore `FUN_` : une fois les globales nommées, la règle A de
`proof_signatures.py --name-fixes` doit proposer `<Classe>_load_assets` /
`<Classe>_release_assets` pour ceux qui sont définis par une preuve, et renommer `npc_b00_*`
(voir les points pour l'agent principal). `check_globals.py` : OK (0 erreur). Dans la copie,
`ApplyGlobals` garde `npc_b00_*` (étiquettes `IMPORTED` d'un passage précédent) ; une
reconstruction pose les nouveaux noms.

## 5. `(this, ...)` : `switch` suivis et règle des slots (`tools/ghidra/this_only.py`)

Départ : 545 méthodes `(this, ...)` dans la copie. Classement par le flot (`flow.pkl` de la
passe 3) : 277 slots de vtable dont un registre intact atteint un appel indirect, 211 marquées
`jmp-indirect`, 49 relais hors slot, 5 `sp-unknown`, 3 piles non contiguës.

**`jmp-indirect` (211).** Ce drapeau mêle deux choses : le saut d'une table de `switch` (P7.1,
475 sites dans 630 fonctions du flot) et l'appel terminal indirect `jmp @rN` par une vtable ou un
pointeur (177 sites, P2.7). `this_only.py` reconnaît maintenant la forme `mova T,r0 ;
mov.l @(r0,rN),r0 ; jmp @r0`, lit la table et refait le flot de la fonction avec les cas comme
successeurs (`SwitchAnalyzer`, sous-classe de `flow.Analyzer`, sans modifier `flow.py`), puis
celui de ses appelants dont les paramètres peuvent changer, jusqu'au point fixe : 526 fonctions
réanalysées, 22 prototypes changés. Un `jmp-indirect` restant est un appel terminal indirect,
déjà noté comme appel sans paramètres connus : la règle des relais s'y applique et le drapeau
n'exclut plus la fonction. Effet de bord voulu : deux lignes de `this-only.csv` disparaissent
(8C03EED4, 8C144B10), car des sites d'appel nouveaux (dans les cas de `switch`) posent les
registres qu'on croyait jamais posés.

**Règle des slots (277).** Une méthode qui redéfinit un slot a les paramètres du slot. Pour une
fonction de slot bloquée par un registre relayé intact à un appel indirect, on regarde les autres
implémentations du même slot (même vtable définissante, comme en [42]) dont le flot est complet
(les « témoins ») : un registre relayé est déclaré s'il est lu par au moins 1 % des témoins (au
moins un), ignoré sinon. La règle ne s'applique que si les témoins montrent que le slot prend des
paramètres (un registre au-delà de r4). Deux essais écartés :

- sans seuil, un seul témoin sur 626 lisant r5 (`TObjBoss2CeilJunk_run_task` 8C16556C, artefact
  du flot) donnait r5 à tous les `run_task` relais ;
- avec des témoins qui ne lisent que r4, la règle déclarait `(this)` des relais réels :
  `TObjEnemy_restore_state` (slot 86) passe son entrée au slot 87 `apply_saved_state`, qui la lit,
  alors que les 3 autres implémentations du slot 86 l'ignorent. Ces fonctions restent
  `(this, ...)`.

**Résultat.** `this-only.csv` : 18 610 → 19 238 lignes (11 865 r4 seul + 7 373 complètes). Les
545 → 286 d'après le flot (270 relais de slot sans témoin probant, 8 relais hors slot, 5
`sp-unknown`, 3 piles non contiguës) ; **271** dans la copie (`ApplyTypes` : « 270 déclarées
`(this, ...)` »). Artefacts `in_` des 545 fonctions (copie, avant/après, premier essai) : 305 → 126 ;
deux fonctions en gagnent (8C02C368 et 8C113DEC) : leur appelée déclare désormais le registre
qu'elles relaient, ce qui montre une signature d'appelant incomplète, pas une erreur de l'appelée.

## 6. Doubles branches FPSCR (`tools/ghidra/ApplyIndirectFpscr.java`)

Les 20 fonctions de la fin de phase 15 se classent en quatre causes.

| Cause | Fonctions | Correction |
|---|---|---|
| Appel terminal `mov.l lit(f),r0 ; jmp @r0` resté `COMPUTED_JUMP` : le décompilateur affiche le corps de `f` dans le talon ; les `CALLIND` de `f` y sont hors du corps et sans surcharge (la surcharge appartient à `f`, une seconde à la même adresse la remplace) | 8C1885FC, 8C19D594, 8C1A1D3C (`render_shadows`) | le saut passe en `CALL_RETURN` (une seule cible de flot, entrée d'une autre fonction, chargée du pool dans les 4 instructions précédentes) : 61 sauts dans l'image |
| Sites d'appel du SDK exclus à dessein ([62] §2) | 13 fonctions Ninja (`njCnkEasyPlist`, `njCnkSimpleMultiPlist`, `njDrawLine3D`, `njDrawSprite2D`, `njMotionIntScale`…, 8C3CB67C/73E/7F6) | les sites de la bibliothèque Ninja (8C387000..8C3D1400, `ninja.elf.lib` de `sdk-matches.csv`) ne sont plus exclus : le seul pointeur vers le serveur de fibres VMU 8C37F598 est chargé par `_buInit` (8C37F494) |
| `CALLIND` d'un `jmp @rN` du corps (appel virtuel terminal), qui n'est pas un `jsr` | (8C06CAC8 dans 8C06C5D8, et d'autres) | surcharge posée aussi sur ces `CALLIND` (80 sites) |
| Non résolu | 8C048F80 (1 test : code de `_tail` 8C04A718 affiché en ligne), 8C06C5D8 (cas de `switch` dans une zone sans fonction, 8C06CF8A), 8C06E1EC (toutes les surcharges posées, cause non trouvée), 8C35D804 (CRI ADX, SDK exclu) | — |

Autre correction : les anciennes surcharges sont retirées dans une passe préalable (avant,
retirées fonction par fonction, une surcharge posée pour un talon pouvait être effacée).

Mesure sur l'export complet : 20 → **4** fonctions doublées, 303 → 98 tests, **0** nouvelle.
Sites surchargés : 3 239 → 3 524 dans 1 857 fonctions ; 560 sites du SDK restent exclus. Effet des
61 `CALL_RETURN` : 50 fonctions changent, 2 006 → 892 lignes, artefacts `in_`/`extraout_`/`unaff_`
70 → 20.

## 7. Noms structurels remplacés

34 noms structurels remplacés au prochain passage complet (32 dans la copie) :

- 2 disparaissent avec la fausse vtable (`vt8C386530_v01`, `_v02`, §1) ;
- 1 par le slot 28 (`TItem_v28` → `TItem_use`, §2) ;
- 31 par cinq classes nommées dans `symbols/analysis-classes.csv` (nom de rôle, inventé ; notes
  complètes dans le fichier).

| vtable | Classe | Fonctions renommées | Indices |
|---|---|---:|---|
| 8C274524 | `TMaterialFadeColorAlpha` | 9 | fille de `TMaterialFade` ; `begin_material` 8C0FC55C : `njSetCnkBlendMode(0x1D00)` = `NJD_FBS_IOC\|NJD_FBD_ISA` (`ninjacnk.h` R10.1) ; rampe 0..2 en deux temps : couleur (rgb = rampe − 1) puis alpha (`material_fade_compute_color` 8C0FC48C) ; membre de DarkGunner, Saver, Dimedian, BalClaw, Berura… |
| 8C27531C | `TMaterialFadeAdditive` | 9 | `begin_material` 8C114CEC : 0x2100 = `NJD_FBS_SA\|NJD_FBD_ONE` (additif) sous 1.0, 0xC00 = `NJD_FBS_ONE\|NJD_FBD_SA` au-delà ; rampe 0..2 (`set_fade_frames` 2.0 / n) ; membre des ennemis qui apparaissent en lueur (Shinowa, Canadin, Dubchik, Shark, Grass…) |
| 8C27C1E4 | `TMaterialFadeAlpha` | 3 | ne redéfinit que `begin_material` 8C178460 : 0x2500 = `NJD_FBS_SA\|NJD_FBD_ISA`, mélange alpha ordinaire ; membre de 20 objets |
| 8C2834DC | `TMaterialFadeAlphaSaved` | 4 | même mélange 0x2500, mais `begin_material` sauve `_nj_control_3d_flag_`, les attributs constants et `_nj_constant_material_`, que `end_material` restaure ; membre de `TObjContainerBase` et `TLazerFenceSw` |
| 8C26F888 | `TObjViewCulled` | 6 | base de `TObjContainerIdo` et `TObjBattery` ; ctor : +0xE4 = 400.0, +0xE8 = 10.0 ; `render` : slot 11 `is_in_view(+0xE4, +0xE8)` puis slot 16 `draw` ; `run_task` : appel terminal du slot 15 `update` |

`class_hierarchy.py --validate` régénère `class-hierarchy.csv` (5 classes nommées, 3 orphelines
retirées) ; `pso_gc_match.py` régénère `method-names.csv` (24 lignes changent ; les ctor/dtor sont
nommés par `ApplyHierarchy`). Les 4 filles de `TMaterialFade` étaient une impasse de [71] (« rôle
de jeu non séparé ») : elles sont nommées ici par leur seule différence observable, le mode de
mélange, pas par un rôle de jeu. Les sources de preuve gardent l'ancien nom
(`units/vt8C27C1E4.cpp`, `units/TObjBattery_8C0806BC.cpp`), comme en phase 15.

Impasses (inchangées) : écrans frontaux 6, 8, 0x15, 0x16 ; journal de débogage vt8C26C9FC ; De
Rol Le (vt8C27BE04, BDE8, BDCC, BDB0) ; objets du « beat » Internet (vt8C2845C4, 8C284570,
8C28458C) ; `TObjHotEyeLine` (vt8C288168, 8C288184) ; corps vides ou triviaux ; orphelines du SDK
8C2EC9B8, 8C4033F4, 8C4037CC, 8C58DB20.

## Auto-contrôle (graine 2026)

`random.Random(2026)`, deux tirages de 20.

**A. Noms, globales, champs, vtables** (70 éléments : 31 méthodes renommées + 9 ctor/dtor +
2 fausses fonctions, 28 globales, 5 champs, 3 vtables).

| Élément | Valeur | Relecture | Verdict |
|---|---|---|---|
| 8C114C14 | `TMaterialFadeAdditive_hide` | rampe +0x18 = 0, alpha = −1.0, rgb = 0 | ✔ |
| 8C4ED240 | `TObjNpcHHM00_rel` | 8C1A49FC : `load_rel_file("npc_a00_data.rel")` (chaîne `TObjNpcHHM00` + 13) rangé en 8C4ED240 | ✔ |
| `TWindowDD` +0x70 | `void *` | `preview_window`, créé par le ctor (`TWindowDD_WS_String`) | ✔ |
| `TWindowDD` +0x8C | `u32` | constantes 0xFFFFFFC4, 0xFFFFFFCE, 0xFFFFFFFF ; lu par `mov.l @(r0,r3)` en 8C211152 | ✔ |
| 8C114BDC | `TMaterialFadeAdditive_set_fade_frames` | +0x10 = 2.0 / n (`float fpul ; fdiv`) | ✔ |
| 8C178424 | `TMaterialFadeAlpha_dtor` | vptr 8C27C1E4 en +0x14, dtor de base 8C114D64 | ✔ |
| 8C4F3844 | `TObjNpcHRM01_texlist` | 8C1C4D74 : `LoadPvmFileTls("n_d01_e_body.pvm")` rangé en 8C4F3844 | ✔ |
| 8C4F3820 | `TObjNpcNHW01_rel` | chargeur 8C1C4BB4, libération 8C1C4BE8, création 8C1C4C28 citent l'adresse | ✔ |
| 8C4ED1E0 | `TObjNpcARW00_rel` | idem (8C1A4570 / 8C1A45A4 / 8C1A45E4), `npc_f00_data.rel` | ✔ |
| 8C4ED1C4 | `TObjNpcNHW00_texlist` | 8C1A43C6 : résultat de `LoadPvmFileTls` (`n_b00_body.pvm`) | ✔ |
| `TWindowDD` +0x6C | `u32` | reçoit 0 et 2 ; 2 `fmov.s` sur 19 accès | ✔ |
| 8C4ED2A0 | `TObjNpcNFW00_rel` | chargeur 8C1A4F3C, `npc_i00_data.rel` | ✔ |
| 8C4ED2C4 | `TObjNpcARM00_texlist` | chargeur 8C1A50FC, `n_e00_w_body.pvm` | ✔ |
| 8C4F3884 | `TObjNpcNFM01_texlist` | chargeur 8C1C50F4, `n_h01_e_body.pvm` | ✔ |
| 8C0806BC | `TObjViewCulled_ctor` | `TObjColli_ctor`, vptr, +0xE4 = 400.0, +0xE8 = 10.0 | ✔ |
| 8C4ED2C0 | `TObjNpcARM00_rel` | chargeur 8C1A50FC, `npc_e00_data.rel` | ✔ |
| 8C4F3880 | `TObjNpcNFM01_rel` | chargeur 8C1C50F4, `npc_h01_data.rel` | ✔ |
| 8C4ED1E4 | `TObjNpcARW00_texlist` | chargeur 8C1A4570, `n_f00_w_body.pvm` | ✔ |
| 8C386530 | vtable retirée | 8C3864E8 `mov.l r2,@r3` : SSR sauvé ; pool de `sg_syf2_.obj` | ✔ |
| 8C40CCB0 | vtable retirée | 8C38C680 écrit, 8C38D1CA lit et teste : variable | ✔ |

Résultat : **20 / 20**. Biais : 12 globales sur 20 (famille homogène, vérifiée aussi par script).

**B. Prototypes déclarés** (259 des 545 `(this, ...)` couvertes par le `this-only.csv` final).
Relecture dans l'export complet de la copie : prototype, usage des paramètres déclarés,
artefacts `in_r4..7` / `in_frN` / `in_stack`.

| Fonction | Déclaré | Relecture | Verdict |
|---|---|---|---|
| 8C079B88 `TObjEneDarkGunner_state_move` | r4 | aucun `in_r` ; `in_fr5` vient du prototype de l'appelée `get_local_player_in_range_xz` (déjà avant) | ✔ |
| 8C1466C4 `TBoss2DeRolLe_state_swim_lanes` | r4..r7 | `switch(param_2)` ; `f_0674 = param_3`, `f_0678 = param_4` dans un cas | ✔ |
| 8C265610 `TObjCityMainWarpChallenge_update_menu` | r4 | idem `in_fr5` de l'appelée | ✔ |
| 8C06F3C8 `TBoss1Dragon_state_pilot_stand` | r4, r5 | aucun artefact | ✔ |
| 8C0D2C58 `TObjEneRe7Berura_state_approach` | r4, r5 | aucun artefact | ✔ |
| 8C1D4E34 `TWindowSubEquip_run_task` | r4 | aucun artefact | ✔ |
| 8C246D50 `TItemWpnDevilCane_on_draw_node` | r4 | aucun artefact | ✔ |
| 8C1E4BB4 `TOContainerAncientItemRare_set_state` | r4..r6 (slots) | aucun `in_r` | ✔ |
| 8C0D8D74 `TObjEneMe3ShinowaMirage_clear_mirage_flag` | r4 | aucun artefact | ✔ |
| 8C01116C `TUdpSocket_dtor` | r4, r5 (slots : 1 086 dtor lisent r5) | `(this, flags)` | ✔ |
| 8C06886C `TBoss1Dragon_state_init` | r4, r5 | `switch(param_2)` | ✔ |
| 8C07142C `TBoss1Dragon_state_pilot_underground` | r4, r5 | aucun artefact | ✔ |
| 8C1286AC `TObjEneBalClawClaw_state_attack` | r4 | aucun artefact | ✔ |
| 8C06E1EC `TBoss1Dragon_state_emerge` | r4, r5 | `switch(param_2)` ; `in_fr3`/`in_fr5` : arguments d'`atan2f`, pas des paramètres | ✔ |
| 8C1E7DF8 `TObjWarpBoss_ctor` | r4..r6 | `(this, parent, rec)` | ✔ |
| 8C01C5F0 `TObjMotion_advance_motion` | r4 | aucun artefact | ✔ |
| 8C1428C4 `TBoss2Tentacle_run_task` | r4 | aucun artefact | ✔ |
| 8C0CE6AC `TObjEneDubchik_dispatch_phase` | r4 | aucun artefact | ✔ |
| 8C1A8D94 `TWindowSubTechnique_run_task` | r4 | aucun artefact | ✔ |
| 8C0F70F4 `TObjEneDf2Bringer_state_dying` | r4, r5 | `if (param_2 == 0)`… | ✔ |

Résultat : **20 / 20** (aucun registre entier manquant ; les 3 `in_fr` viennent des appelées).

## Patterns versés dans docs/45

| Pattern | Apport | Preuve |
|---|---|---|
| P1.14 (nouveau) | variables de l'assembleur du SDK dans le texte, prises pour des vtables ; critère « une vtable n'est jamais écrite » ; ligne de l'index rapide | observé (8C3864E6, 8C35F874, 8C38C67A) |
| P2.7 | lecture Ghidra : le talon `mov.l lit,r0 ; jmp @r0` affiche le corps de la cible, dont les appels indirects sont hors du corps du talon ; appel virtuel terminal `jmp @rN` ; ligne de l'index rapide | observé |
| P6.6 | constante non flottante (NaN, dénormal) dans un champ copié par `fmov.s` ; contre-exemple du `float` sentinelle | observé (mesure de `class_layouts.py`) |
| P7.1 | piège d'outil levé : `this_only.py` suit les tables de `switch` | observé |
| P6.1 | doubles branches restantes après la phase 16 | observé |

## Points pour l'agent principal

- **Fichier hors liste** : `tools/pso_gc_match.py` (`slot_names()`, §2). Le changement demandé
  y est ; il est neutre sans la ligne nouvelle (diff de `method-names.csv` vide).
- **Fichiers dérivés régénérés ici** : `symbols/vtables.csv`, `symbols/class-hierarchy.csv`,
  `symbols/method-names.csv`, `symbols/class-fields.csv`, `symbols/types/classes.h`. À
  régénérer de toute façon après l'intégration (US1 change `analysis-names`/signatures).
- **Reconstruction nécessaire** pour : la disparition des fonctions 8C38631C / 8C3864CA
  (`ApplyVtables` ne les crée plus ; la copie les garde) ; les noms `TObjNpc*_rel/_texlist`
  (étiquettes `IMPORTED` d'un passage précédent gardées par `ApplyGlobals` dans une copie) ;
  `this-only.csv` (régénéré par `this_only.py` à chaque passage, environ 3 s de plus) ; les
  61 `CALL_RETURN` et les surcharges nouvelles d'`ApplyIndirectFpscr.java` ; les types de
  `TWindowDD`.
- **`proof_signatures.py --name-fixes`** : une fois `globals.csv` intégré, la règle A devrait
  proposer `TObjNpc<X>_load_assets` / `_release_assets` pour les 13 chargeurs et 13 libérations
  encore `FUN_` qui sont définis par une preuve, et `TObjNpcNHW00_*` à la place des deux lignes
  `npc_b00_load_assets` / `npc_b00_release_assets` d'`analysis-names.csv` (un nom déjà pris
  n'est jamais proposé : retirer ces deux lignes d'abord). L'US3 peut viser les mêmes `FUN_`.
- **Point fixe** : `this_only.py` dépend de `flow.pkl` (comme avant) ; la règle des slots lit
  aussi `class-hierarchy.csv` et `vtables.csv` du passage.
- `ApplyIndirectFpscr.java` fait aussi une petite correction de flot (61 `CALL_RETURN`). Si
  l'on préfère, cette passe peut aller dans `ApplyBounds.java` (hors liste de ce chantier).
- À vérifier après un passage complet : les 4 fonctions encore doublées ; 8C06E1EC reste sans
  explication.
- Aucun commit, pas de `git stash`, aucun téléchargement.

## Fichiers

- `tools/find_vtables.py` : règle « une vtable n'est jamais écrite » (§1).
- `tools/pso_gc_match.py` : `slot_names()`, ligne intermédiaire prioritaire (§2).
- `tools/class_layouts.py` : `type_field()`, règle NaN / dénormale (§3).
- `tools/ghidra/this_only.py` : `switch` suivis, appels terminaux indirects, règle des slots (§5).
- `tools/ghidra/ApplyIndirectFpscr.java` : `CALL_RETURN` des appels terminaux, `CALLIND` des
  `jmp`, sites Ninja, retrait préalable des surcharges (§6).
- `symbols/slot-names.csv` (+1), `symbols/analysis-classes.csv` (+5), `symbols/globals.csv`
  (2 renommées, 26 ajoutées).
- Régénérés : `symbols/vtables.csv`, `symbols/class-hierarchy.csv`, `symbols/method-names.csv`,
  `symbols/class-fields.csv`, `symbols/types/classes.h`.
- `docs/45-codegen-patterns.md` : P1.14 (nouveau), P2.7, P6.1, P6.6, P7.1, deux lignes de l'index.
- `docs/75-open-points.md` : ce document.
