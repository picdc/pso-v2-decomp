# 220 : avertissements du décompilateur, lot 1 (phase 116)

_Sous-agent outilleur de `specs/115-decomp-warnings-1/` (US1 à US4). Worktree `phase116-1`. 2026-12-05._

## Bilan

- **US4** : `tools/ghidra/ExportDecomp.java` retire de `build/decomp` l'avertissement « Removing
  unreachable block (ram,X) » quand le bloc n'est que l'autre mode FPSCR (SZ ou PR) d'une
  instruction flottante vivante, vérifié instruction par instruction (§5). 97 093 retirés,
  1 692 gardés (536 fonctions), triés par cause dans le journal. Aucune ligne de C ne change.
- **US2** : trois corrections dans le pipeline, toutes mesurées (§3, §4) :
  - C1, `ApplyIndirectFpscr.java` : 81 sauts `mov.l lit(f),rN ; jmp @rN` sans référence (surtout
    SDK) deviennent `CALL_RETURN` ; le décompilateur ne recopie plus le corps de `f` hors du corps
    de l'appelant (`njSetNextMotionNode` 8C396134 : 156 avertissements et le corps de
    `njMultiMatrix` en moins) ;
  - C2, même script : 8 sauts dont toutes les références vont à des entrées d'autres fonctions
    (table de pointeurs, littéral lointain) deviennent `CALL_RETURN` (`ask_dispatch` 8C1F5C28 :
    499 lignes → 13) ;
  - C3, `data_writes.py` + `ApplyMutability.java writable` : 102 données de `sdk_text` (bloc en
    lecture seule) écrites par du code reçoivent la mutabilité `WRITABLE` ; le décompilateur ne
    replie plus leur valeur de vidage (`njCnkDirectTextureD8` 8C3CFEF8 retrouve ~360 octets de code).
- **US1** : causes écrites, pas de correction (§2). « Exceeded maximum restarts » : 22 des 23
  fonctions empilent des flottants (`fmov frN,@-r15`) ; le C ne perd rien. La mort du décompilateur
  sur override (TBoss1Dragon 8C06C5D8, 8C06E1EC et 4 autres) est expliquée : défaut de Ghidra 12.1.2
  (une table override dont la première récupération échoue reste vide, `JumpTable::switchOver`
  lit `back()` d'un vecteur vide). Sans lien avec les redémarrages.
- **US3** : causes écrites (§4). Le faux `switch` de 8C187CAC et la propagation de types de
  `ask_dispatch` disparaissent avec C2. Les deux autres « normalized switch » sont des `switch`
  complets (cosmétique).
- 80 fonctions changent au-delà des avertissements, exactement les 80 prévues par les essais
  (5 + 30 + 45). Échantillon de 20 (graine 2026) : 19 lectures plus justes, 1 neutre (§7).
- **Correction après relecture** (§3, « Retour des appelants ») : C1 et C2 faisaient reculer le type de
  retour de 10 fonctions (vers `void`, ou `u32` → `undefined4`). Le prototype d'avant est maintenant
  fixé quand le retour reculerait. Sur tout `build/decomp` comparé à HEAD : 0 recul ; 6 types de
  retour changent, tous de `undefined4` à `int` (type de l'appelé). Les gains des 80 fonctions restent ;
  22 appelants d'`ask_dispatch` changent en plus (locale `u32` au lieu de `int`, tampon `int` au lieu
  de `undefined4` ; type de retour inchangé).
- Passes : 0 échec de décompilation, contrôles verts, point fixe dès la passe 1 (md5 égal en passe 2, §6).

## 1. Recensement de départ

`build/decomp` de la base `ec5bd9e4` (script de brouillon `census.py`, une ligne par avertissement) :

| Avertissement | Occurrences | Fonctions | Après |
|---|---:|---:|---:|
| Removing unreachable block | 99 615 | 4 832 | 1 692 / 536 |
| Ignoring partial resolution of indirect | 286 | 87 | 280 / 84 |
| Do nothing block with infinite loop | 150 | 127 | 150 / 127 |
| Could not recover jumptable … / Treating indirect jump as call | 145 | 144 | 140 / 139 |
| Restarted … stack / register / ram | 91 / 90 / 17 | | 91 / 87 / 17 |
| Globals starting with '_' overlap | 87 | 87 | 87 |
| Read-only address is written | 65 | 32 | 24 / 14 |
| Heritage AFTER dead removal | 42 | 41 | 42 / 41 |
| Exceeded maximum restarts with more pending | 23 | 23 | 23 |
| Type propagation algorithm not settling | 14 | 14 | 13 |
| Switch is manually overridden | 4 | 4 | 4 |
| Sanity check requires truncation of jumptable | 4 | 4 | 3 |
| Could not find normalized switch variable | 3 | 3 | 2 |
| Unimplemented instruction (2 formes) | 2 + 2 | 2 | inchangé |

## 2. US1 : redémarrages et héritage

Mécanique (sources de Ghidra 12.1.2, `coreaction.cc`, `heritage.cc`) : le groupe d'actions
« universal » accepte 1 redémarrage (`ActionRestartGroup`, maxrestarts = 1). Un redémarrage est
demandé quand l'héritage trouve un accès à un espace (pile, registre, RAM) après l'élimination du code
mort (`bumpDeadcodeDelay`), quand un appel indirect est résolu (`FuncCallSpecs::deindirect`) ou par la
récupération en plusieurs étapes d'une table. Au deuxième besoin : « Exceeded maximum restarts with more
pending ». Le C sorti est celui du dernier tour (les avertissements des tours précédents sont effacés).

### « Exceeded maximum restarts » (23)

- 22 des 23 fonctions empilent des flottants (`fmov frN,@-r15`, souvent pour un `printf` de flottants
  ou un appel à beaucoup d'arguments). Le premier redémarrage vient de la pile, le second d'un registre.
- Essai (copie du projet, réflexion sur `BasicCompilerSpec.deadCodeDelay` avant `openProgram`) :
  délai de code mort de la pile à 2. « Exceeded » 23 → 4, redémarrages « stack » 91 → 0, héritage
  41 → 32. Le C des 19 fonctions qui perdent « Exceeded » ne change pas (seuls les avertissements) :
  l'avertissement ne signalait pas de perte. 21 autres fonctions changent, sans gain net (8C06DC74
  mieux, d'autres neutres ou moins lisibles). Délai 3 ou 6 : même effet. RAM à 2 : aucun effet.
  Registre à 1 : 2 842 fonctions changent. **Non retenu** : gain cosmétique, effet ailleurs.
- La perte des arguments flottants des `printf` est l'impasse connue de [60](60-decomp-quality.md) ; les
  redémarrages n'y sont pour rien.
- Restent 4 « Exceeded » avec le délai à 2 : TBoss1Dragon 8C06C5D8 et 8C06E1EC, `_quick_mvn`
  8C12C250 (§3), `TLobbyBall_render` 8C24154C. Le `switch` de ces fonctions sort quand même.

### Mort du décompilateur sur override (6 fonctions)

docs/217 §6 et docs/219 la laissaient inexpliquée. Reproduite hors de Ghidra : `decomp_dbg` compilé
dans le brouillon depuis les sources C++ livrées avec Ghidra 12.1.2 (`make decomp_dbg`), XML de
débogage de `DecompInterface.enableDebug` (il faut ajouter le type `undefined` aux `coretypes` pour
que `restore` le lise). Instrumentation de `flow.cc` et `funcdata_block.cc` (brouillon seulement).

- 8C06C5D8 : l'override de la table 8C06C63E seule passe ; celui de 8C06CAC8 (5 cas) tue.
- Séquence, identique dans les 6 fonctions (8C06C5D8, 8C06E1EC, 8C16556C, 8C169704, 8C1DE7FC,
  8C24154C) :
  1. la récupération de la table construit une fonction partielle et la simplifie ;
     `ConditionalExecution::resolveIblockRead` (`condexe.cc`) y lève « Conditional execution: Illegal
     op in iblock » ; `stageJumpTable` rend `fail_normal` ;
  2. sans override : le saut est traité comme un appel pour ce tour, le redémarrage refait le flot et la
     table est retrouvée (5 cas) ; le C est juste ;
  3. avec override : l'objet `JumpTable` de l'override reste dans `jumpvec` avec une table d'adresses
     vide ; `Funcdata::switchOverJumpTables` appelle `JumpTable::switchOver`, qui lit
     `block2addr.back()` d'un vecteur vide (`jumptable.cc:2562`). Assertion en version de débogage,
     plantage du processus en version livrée : « Decompiler process died ».
- La garde des sauts : `cmp/gt` contre la borne puis `cmp/pz` (bornes signées, `bf`/`bra` vers le
  défaut) ; l'opération lue dans le bloc conditionnel n'est ni copie, ni `MULTIEQUAL`, ni
  `SUBPIECE`/`INT_ADD`/`PTRSUB`.
- Lien avec les redémarrages : aucun. Le délai de pile à 2 ne change rien (les 6 meurent encore).
  C'est le redémarrage qui sauve la version sans override.
- Conséquence pour le pipeline : rien à changer. `ApplyJumpTables(verif)` ne pose pas d'override quand
  le décompilateur retrouve la table seul (docs/217 §2). Défaut de Ghidra, à signaler en amont.

### « Heritage AFTER dead removal » (41 fonctions)

Même mécanique que les redémarrages : un accès de pile ou de registre découvert après l'élimination
du code mort (souvent un appel indirect résolu tard, ou des flottants empilés). 9 disparaissent avec le
délai de pile à 2 (non retenu, ci-dessus). Les 32 autres (10 sur l'espace registre, famille Ninja de
découpage) ne sont pas étudiées une à une : non corrigé, à reprendre si une perte de C y est vue.

## 3. US2 : boucles infinies et sauts indirects

### « Do nothing block with infinite loop » (150 dans 127 fonctions)

- 123 fonctions : vraies boucles d'arrêt `bra .` (`check_low_memory_clear` ×18, TObjPlayer ×16,
  `quest_script_create` 5 avertissements pour 4 boucles, `start`, `debug_halt_forever` par `jmp` vers sa
  propre entrée, `kmiInitializeDevice`, `mwPlyResetSfdFx` qui saute par `bra` dans `mwPlyInitSfdFx`).
  Justes.
- 1 fausse : `kmiWaitVlank` 8C3C359C lit deux fois `kmi_vblank_count` 8C5B90DC (compteur écrit par
  l'interruption) et attend qu'il change. Le décompilateur fusionne les deux lectures (variable non
  volatile) : `do {} while (true)` et le `rts` disparaît. Correction possible : mutabilité `VOLATILE`
  pour ce compteur. **Non faite** : il faudrait une liste des variables écrites par interruption (choix de
  l'agent principal).

### « Treating indirect jump as call » (145)

- La plupart sont de vrais sauts de queue par pointeur : méthodes virtuelles, champs de fonction,
  vecteurs système, tables `qop_getargs_*`.
- Faux : `_quick_evn_mvn` 8C12C1AC, `_quick_odd_mvn` 8C12C1B8, `_quick_mvn` 8C12C250 (copie de
  structure du runtime Metrowerks) : table de 17 entrées chargée par littéral (8C12C20C, 8C12C2AC),
  indice en octets dans r0 ; le code déroulé reste orphelin. `tools/jump_tables.py` ne lit que les
  tables `mova`. **Non corrigé** (runtime, faible enjeu ; extension possible de `jump_tables.py`).

### Recensement des `jmp` (script `Jumps.java`, brouillon)

1 285 `CALL_RETURN`, 852 `COMPUTED_JUMP` : 524 dans `symbols/jump-tables.csv`, 208 sans référence,
110 vers du code interne, 9 dont toutes les références vont à des entrées de fonctions, 1 mixte
(8C391DF0).

### C2 : sauts vers des entrées de fonctions → `CALL_RETURN`

Règle (`ApplyIndirectFpscr.java`, boucle de la phase 16 élargie) : un `jmp` `COMPUTED_JUMP` sans
override, dont au moins une référence de flot existe et dont toutes vont à l'entrée d'une autre
fonction (pas la sienne : boucle d'arrêt). Une table de `jump-tables.csv` ne vise jamais une entrée
(docs/217 §2). 8 sauts : 8C187CB8, 8C1F5C46, 8C35B47C, 8C35FEAA, 8C367DF0, 8C379DD8, 8C379DE2,
8C379F88. Effet (5 fonctions) :

- `set_evt_script_call_op_0` 8C187CAC : `(*table[op*2])()` au lieu d'un faux `switch` à 2 cas (le
  « normalized switch » disparaît) ;
- `ask_dispatch` 8C1F5C28 : `return (*table[code-1])(param_1+1);` (13 lignes) au lieu des 16
  gestionnaires recopiés (499 lignes, propagation de types instable) ;
- SDK 8C35B3DC, 8C35FE0C, 8C367DA4 : appel de queue explicite (`ADXB_GetPcmBuf`, `mwRnaFinishCs`,
  `MPSGET_Finish`).

### C1 : sauts sans référence vers un littéral entrée de fonction → `CALL_RETURN`

Règle (même script, `poolTail`) : `jmp @rN` `COMPUTED_JUMP` sans référence de flot ; en remontant au
plus 8 instructions en ligne droite (pas de branchement, pas d'appel, pas de flot entrant, dans le
corps), la dernière écriture de rN est un `mov.l @(disp,PC),rN` ; le littéral est l'entrée d'une autre
fonction. Recensement : 82 sauts de cette forme, 81 vers une entrée (le 82e, 8C3862F4 → 8C38631C,
n'est pas une entrée : laissé). 45 fonctions changent :

- le décompilateur résolvait la constante et suivait le saut : le corps de l'appelé était recopié dans
  l'appelant, hors de son corps (`njSetNextMotionNode` 8C396134, 8C395A2A, 8C395B4E →
  `njMultiMatrix`, 156 avertissements chacune ; 8C3B9102 ; `ADXT_*` 8C35DAAA… → `mwRna*`) ;
- après : l'appel de queue avec ses arguments (`pdSetOptimize` 8C377FF6 :
  `kdSetDriverMode(0,count)` comme le code, au lieu d'un `mpdrv_optimize(count)` tiré du corps
  recopié).

### Retour des appelants de C1 et C2 (correction après relecture)

Régression relevée par l'agent principal sur la première version : 10 fonctions perdaient leur type de
retour par rapport à HEAD (`ec5bd9e4`). 7 passaient de `undefined4` à `void` (8C35ACB2, 8C35B3DC,
8C35B81A, 8C37F508, 8C3E9CA8, 8C3E9CB6, 8C3E9D14), 2 de `int` à `void` (8C35B7EA, 8C35B802), et
`ask_dispatch` 8C1F5C28 de `u32` à `undefined4`.

Cause : l'override `CALL_RETURN` donne au décompilateur un `CALL` suivi d'un `RETURN` sans valeur.
Pour un appelant au prototype non verrouillé (source `DEFAULT`), la recherche du retour ne voit donc
plus r0, même si l'appelé a un retour verrouillé (`ADXB_GetBlkLen` : `s8`, `vmsfs_exit` : `int`). Les
anciens types venaient du corps de l'appelé recopié. Le `u32` d'`ask_dispatch` ne venait pas d'une
signature (prototype `DEFAULT`, absent de `signatures.csv`) mais d'un gestionnaire recopié.

Règle (`ApplyIndirectFpscr.java`), pour chaque fonction appelante de C1 ou C2 :

1. la décompiler avant de poser ses overrides, puis après ;
2. si le type de retour recule (vers `void`, ou vers `undefinedN` depuis un type nommé) et que le
   prototype est `DEFAULT`, fixer le prototype de la décompilation d'avant (paramètres et retour,
   `HighFunctionDBUtil.commitParamsToDatabase`, source `ANALYSIS`) ;
3. si ce retour d'avant est `undefinedN` et que l'appelé est unique, avec une signature dont le
   retour n'est ni `void` ni `undefined`, prendre le type de l'appelé ;
4. décompiler encore ; si le retour recule toujours, retirer les overrides de cette fonction.

Journal : `phase 116, 86 fonctions appelantes ; 86 gardees, dont 10 dont le prototype d'avant est
fixe (...; 6 avec le type de retour de l'appele) ; 0 remises sans CALL_RETURN`. Résultat : 7 fonctions
passent à `int` (le type de l'appelé : 8C35ACB2, 8C35B81A, 8C37F508, 8C3E9CA8, 8C3E9CB6, 8C3E9D14 ;
8C35B7EA et 8C35B802 gardent leur `int` d'avant), 8C35B3DC garde `undefined4` (appelé
`ADXB_GetPcmBuf` sans signature), `ask_dispatch` garde `u32`.

### C3 : variables du SDK dans `sdk_text` repliées

Constat : `memory_map.py` ne découpe en îlots inscriptibles (`sdk_text_varN`) que les mots qui
diffèrent entre les vidages. Une variable du SDK de même valeur dans tous les vidages reste dans le bloc
`r-x` : le décompilateur lit la valeur de l'image. Exemple : `_nj_direct_culling_mode_` 8C410D10
(écrite par `njCnkDirectCullingMode` 8C3CD6F4, 0x08000000 dans les vidages) ; `njCnkDirectTextureD8`
8C3CFEF8 perd la région 8C3CFF6A–8C3D00D2 derrière `!= 0x8000000`. C'est aussi la source des
« Read-only address is written » de ces adresses.

Correction :

- `tools/data_writes.py` écrit aussi les lignes `store` dont l'adresse est dans `sdk_text`
  (`RO_BLOCKS`), sauf un littéral de pool : +132 lignes dans `symbols/data-writes.csv` ;
- `ApplyMutability.java <csv> writable`, nouvel appel dans `rebuild.sh` juste après
  `ApplyDataTables` (qui recrée les données nommées et efface leurs réglages) : `WRITABLE` pour la
  donnée qui contient l'adresse, si elle n'est pas dans une instruction et si une des écritures notées
  est une instruction dans une fonction (`data_writes.py` décode les blocs à la suite : une « écriture »
  décodée dans des données n'est pas une preuve). Journal : `132 store rows in read-only blocks;
  WRITABLE 102 (data created 1, already 15); skipped: inside an instruction 1, no store in a function 14`
  (« already » : même donnée qu'une ligne précédente, un tableau).
- `WRITABLE` plutôt qu'un découpage de `memory_map.py` : la carte mémoire ne change pas (les îlots
  restent ceux des vidages), et le décompilateur lit la mutabilité de la donnée avant les droits du
  bloc (`MappedDataEntry.getMutability`, `Data.isWritable`). Essais préalables : 8C410D10 seul
  (C de 8C3CFEF8 retrouvé) ; les seules adresses où Ghidra pose une référence d'écriture (119) ne
  changeaient qu'une fonction : la plupart des écritures passent par un registre chargé d'un littéral,
  sans référence (8C410D10 en est). D'où la liste de `data_writes.py`.

Effet : 49 fonctions changent, 30 au-delà des avertissements : les `njCnkDirect*` retrouvent le
code derrière le mode de face cachée, `adxstmf_rtim_num` au lieu de 8, rappels d'erreur
(`cvfs_err_func`, `_vmsfs_dbg_out`, `_nj_eor_function2_`), `adxt_time_mode`, `dte_callback_active`
(+2 « indirect jump » : vrais appels de queue par pointeur).

## 4. US3 : propagation de types et `switch` normalisé

- « Could not find normalized switch variable » : `TWindowSub*_run_task` 8C1D0B44 et 8C1D2C04 ont
  leurs 43 et 54 cas ; la garde `extu.b` puis `cmp/hi` et `cmp/pz` (double contrôle) gêne la
  normalisation. Cosmétique, non corrigé. Le troisième (8C187CAC) était un faux `switch` : corrigé par
  C2.
- « Type propagation algorithm not settling » (14 → 13) : la limite de `ActionInferTypes` (7 tours)
  est atteinte, surtout sur des tableaux de pile indexés. `ask_dispatch` : corrigé par C2.
  `_Check_char__6SCC_PCFc` 8C3E20A2 (`int (SCC_PC*, s8)`) : le C tombe à presque rien avec les deux
  paramètres typés ; l'un des deux en `undefined4` rend 55 lignes (avertissement encore là). Cause :
  conflit entre le type `s8` du paramètre et ses usages 32 bits. Documenté, non corrigé (prototype
  prouvé, docs/119).

## 5. US4 : bruit FPSCR retiré de l'export

Pourquoi ce bruit : dans `SuperH4.sinc`, `fmov` choisit 32 ou 64 bits selon FPSCR.SZ, l'arithmétique
et les conversions simple ou double selon FPSCR.PR, par un `CBRANCH` interne à l'instruction. Avec le
mode connu (phase 14), la branche de l'autre mode est un bloc mort à l'adresse de l'instruction. Le
p-code d'un branchement contient celui de son créneau de retard : un `jsr`, `bra`, `rts`, `bt.s` dont
le créneau est un `fmov` porte le même bruit.

Règle (`ExportDecomp.java`, `filterFpscrBlocks`), pour chaque ligne
`/* WARNING: Removing unreachable block (ram,X) */` :

1. X est une instruction dont le p-code a un `CBRANCH` vers une cible constante (interne) et lit
   `FPSCR_SZ` ou `FPSCR_PR` ;
2. X est dans le corps de la fonction ;
3. le bloc machine de X (`SimpleBlockModel`) survit : il recoupe un bloc de base ou l'adresse d'une
   opération de la fonction haute ; ou X n'est pas le début de son bloc et ce début n'a pas
   d'avertissement (un bloc de copies seules, fondu dans ses successeurs, ne laisse aucune opération à
   son adresse).

Sinon la ligne reste. Journal : `ExportDecomp: 20030 decompiled, 0 failed, 54 files;
unreachable-block warnings: 97093 removed (other FPSCR mode of one instruction), 1692 kept (float in a
dead region 213, float outside the body 187, no instruction 3, other instruction 1289)`. La ligne garde
le début lu par `rebuild.sh` (`ExportDecomp: N decompiled, M failed`).

Vérification sur toute la sortie (avant = base, après = passe 1) : 97 924 avertissements en moins,
1 nouveau (8C3950F4, fonction changée par C1). Des 97 924 : 95 088 sur une instruction flottante ou un
branchement dans une fonction dont le C ne change pas ; 2 612 dans les 80 fonctions changées ; 224 sur
une autre instruction (`mov.l`, `mov`, `add`…), toutes dans les 80 fonctions changées (le corps
recopié a disparu, pas un retrait du filtre). Branchements retirés dans une fonction inchangée : tous
ont un créneau flottant. Hors des 80 fonctions, le C sans les avertissements est identique octet pour
octet.

Restes (1 692 dans 536 fonctions), par instruction :

| Instruction | Lignes | Cause |
|---|---:|---|
| `shld` / `shad` | 491 / 321 | décalage dynamique : `CBRANCH` interne sur le signe du compte, pas FPSCR |
| `div1` | 160 | `CBRANCH` interne sur Q/M |
| `fmov` et autres flottants | 337 + ~40 | flottant hors du corps (187) ou dans une région vraiment morte (213) |
| `mov.l`, `mov`, `bra`, `cmp/eq`, `mova`… | ~300 | vrais blocs morts (code atteint par un saut hors corps, garde repliée) |

Les plus touchées : 8C3862CC (65) et 8C38628C (64), dont le `jmp` vise 8C38631C, qui n'est pas une
entrée de fonction (le décompilateur suit le saut hors du corps) ; 8C399134 (59). `shld`/`shad`/`div1`
sont du même genre de bruit que FPSCR mais hors du périmètre de US4 : extension possible, à décider.

## 6. Passes

Ghidra 12.1.2, `tools/phase_passes.sh` du worktree sous `systemd-inhibit`, depuis un projet vide.

| Passe | Résultat | md5 de `symbols/` (hors `coverage-history.csv`) |
|---|---|---|
| 1 | EXIT 0 ; 20 030 décompilées, 0 échec ; `data_writes --check` OK ; `check_types` OK ; `gen_sources --check` OK ; 0 contradiction ; preuves 1 380 fichiers, 0 échec ; `check_bodies --check` OK | `1871a9e6452da8ba096f1336565b1c54` |
| 2 | mêmes critères, EXIT 0 ; `build/decomp` identique à la passe 1 | `1871a9e6452da8ba096f1336565b1c54` (point fixe) |
| 1' (après correction) | mêmes critères, EXIT 0 ; 86 appelants, 10 prototypes fixés, 0 remis ; 0 recul de type de retour | `1871a9e6452da8ba096f1336565b1c54` |
| 2' (après correction) | mêmes critères, EXIT 0 ; une seule ligne de `build/decomp` diffère de 1' : TBoss1Dragon, `(undefined4 *)&DAT_8c29018c` contre `&DAT_8c29018c` (oscillation connue, CLAUDE.md) | `1871a9e6452da8ba096f1336565b1c54` (point fixe) |

md5 calculé comme `tools/phase_passes.sh` (`find symbols -type f ! -name coverage-history.csv | sort |
xargs cat | md5sum`). `phase_passes.sh` s'arrête dès deux md5 égaux de suite : 2 passes. Journaux :
`ApplyMutability(writable)`, `ApplyIndirectFpscr` (59 + 8 + 81 sauts `CALL_RETURN` ; 86 appelants,
10 prototypes fixés, 0 remis),
`ApplyJumpTables(verif)` (4 overrides posés, 520 tables retrouvées seules) identiques aux deux passes.

Chiffres (avant = base `ec5bd9e4`, fin de phase 115) :

| Mesure | Avant | Après |
|---|---:|---:|
| Fonctions | 20 030 | 20 030 |
| Octets de code | 2 602 632 | 2 602 632 |
| `matched` / `matched_bytes_pct` | 13 864 / 98,30 | 13 864 / 98,30 |
| `shc_matched` / `shc_matched_bytes_pct` | 1 041/1 174 / 73,91 | 1 041/1 174 / 73,91 |
| Fichiers de `build/decomp` changés | — | 52 sur 54 |
| Fichiers de `build/src` changés | — | 733 (le C de `build/decomp` y est recopié) |
| Fonctions changées au-delà des avertissements | — | 102 (80 + 22 appelants d'`ask_dispatch`) |
| Types de retour reculés vers `void`/`undefined` (script `rettypes.py`) | — | 0 (6 `undefined4` → `int`) |

`symbols/` : seul `data-writes.csv` change (+132 lignes `store` dans `sdk_text`).

## 7. Restes et points à vérifier

- **Échantillon** de 20 fonctions parmi les 80 (graine 2026) : 8C187CAC, 8C35D4A0, 8C35DAAA,
  8C35DAB4, 8C35DAC0, 8C35DACA, 8C363420, 8C364934, 8C377FF6, 8C37F526, 8C3B041C, 8C3B07E4,
  8C3B9102, 8C3CE1A2, 8C3CF1B8, 8C3CF718, 8C3CFEF8, 8C3DFBE6, 8C3E1900, 8C3E7CCE. 19 plus justes
  (corps recopié remplacé par l'appel de queue, code retrouvé derrière une variable du SDK, rappel
  d'erreur retrouvé), 1 neutre (8C3B041C : types des variables locales seulement).
- **Prototypes fixés** : 10 fonctions reçoivent un prototype de source `ANALYSIS` dans Ghidra (projet
  seulement, rien dans `symbols/`). `ADXSJD_GetBlkLen` 8C35B7EA et `ADXSJD_GetCof` 8C35B802 rendent
  `int` d'un appelé `s8`/`s16` : `CONCAT31(extraout_var,sVar1)` dans le C. À revoir si ces signatures
  entrent dans `signatures.csv`.
- **`kmiWaitVlank`** 8C3C359C : boucle fausse, correction par `VOLATILE` proposée (§3).
- **`_quick_*mvn`** : tables chargées par littéral non lues (§3).
- **8C3862CC, 8C38628C** : `jmp` vers 8C38631C (pas une entrée) ; 129 avertissements « unreachable ».
- **`shld`/`shad`/`div1`** : 972 avertissements de bruit hors périmètre (§5).
- **Mort sur override** : défaut de Ghidra (§2) ; le pipeline l'évite déjà.
- **14 lignes `store` de `sdk_text` sans écriture dans une fonction** : non appliquées (code décodé
  dans des données ou hors fonction).

## 8. Écarts aux consignes

- Aucun écart sur les interdits. `decomp_dbg` a été compilé dans le brouillon à partir des sources C++
  de Ghidra présentes dans `tools/external` (lecture seule, rien n'y est écrit ; rien de téléchargé).
- `symbols/coverage-history.csv` restauré après chaque passe (par `phase_passes.sh`).

## 9. Auto-contrôle

Tirages avec `random.seed(2026)` (Python), relus à la main.

**A. 20 fonctions parmi les 80 changées** (diff avant/après, désassemblage au besoin) :

| # | Fonction | Correction | Verdict |
|---:|---|---|---|
| 1 | 8C187CAC `set_evt_script_call_op_0` | C2 | plus juste : appel par table au lieu d'un faux `switch` |
| 2 | 8C35D4A0 | C3 | plus juste : branche `adxt_time_mode != 0` retrouvée |
| 3 | 8C35DAAA `ADXT_SetDrctLvl` | C1 | plus juste : `mwRnaSetDrctLvl(adxt->rna,drctlvl)` au lieu du corps recopié |
| 4 | 8C35DAB4 | C1 | plus juste : `return mwRnaGetDrctLvl(adxt->rna)` |
| 5 | 8C35DAC0 | C1 | plus juste : idem, appel de queue |
| 6 | 8C35DACA | C1 | plus juste : idem |
| 7 | 8C363420 | C1 | plus juste : corps de 8C364824 plus recopié |
| 8 | 8C364934 | C3 | plus juste : rappel `cvfs_err_func(cvfs_err_obj)` retrouvé |
| 9 | 8C377FF6 `pdSetOptimize` | C1 | plus juste : `kdSetDriverMode(0,count)` comme le code (r4 = 0, r5 = count) |
| 10 | 8C37F526 `buExit` | C1 | plus juste : `bra` dans `buExitForce`, dont le `jmp` vise `vmsfs_exit` : appel au lieu du corps de `vmsfs_exit` recopié |
| 11 | 8C3B041C | C3 | neutre : types des locales seulement |
| 12 | 8C3B07E4 | C3 | plus juste : `_nj_cnk_simple_bump_lt_color_` au lieu de `0xff000000` |
| 13 | 8C3B9102 | C1 | plus juste : corps de 8C3BB478 plus recopié |
| 14 | 8C3CE1A2 | C3 | plus juste : test de `_nj_direct_culling_mode_` retrouvé |
| 15 | 8C3CF1B8 | C3 | plus juste : idem, code derrière le test |
| 16 | 8C3CF718 | C3 | plus juste : idem |
| 17 | 8C3CFEF8 `njCnkDirectTextureD8` | C3 | plus juste : région 8C3CFF6A–8C3D00D2 retrouvée |
| 18 | 8C3DFBE6 | C1 | plus juste : `_vxd_dte_set_dsr__Fc('\x01')` appel au lieu d'un `goto` dans l'appelé |
| 19 | 8C3E1900 | C1 | plus juste : corps de 8C3DD796 plus recopié |
| 20 | 8C3E7CCE | C3 | plus juste : rappel `pCallbackRx` retrouvé (+2 avertissements de vrai saut indirect) |

**B. 20 avertissements retirés par US4** (instruction à l'adresse, désassemblage) : 8C01293E `float`,
8C089DA6 `fmov`, 8C098420 `fcmp/gt`, 8C0E2CAA `fmov`, 8C0F46E0 `jsr` (créneau `fmov fr0,@r2`),
8C1477A8, 8C1D01EC, 8C20B1C4, 8C267752, 8C3863AA `fmov`, 8C38BF16 `fmul`, 8C397B3C, 8C39A1DE `fmov`,
8C39ED2A `fadd`, 8C3A105E, 8C3A36BE, 8C3A6DB4, 8C3A7F86, 8C3AC142 `fmov`, 8C3CED98 `fmul`. 20 sur 20 :
instruction flottante ou créneau flottant, fonction au C inchangé hors avertissements.

**C. Contrôles globaux** : ensemble des 80 fonctions changées = union exacte des trois essais (5 + 30 +
45, `comm` vide) ; aucun retrait du filtre sur une instruction non flottante (§5).
