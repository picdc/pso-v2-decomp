# 221 : avertissements du décompilateur, suite, lot 1 (phase 117)

_Sous-agent outilleur de `specs/116-decomp-warnings-2/` (US1 à US4). Worktree `phase117-1`, base
`f0ada996`. 2026-12-05._

## Bilan

- **US1, boucles infinies** : 160 boucles sans sortie dans le C des 20 030 fonctions (150 avec
  l'avertissement « Do nothing block », 10 sans). Comparées au graphe machine (§2) : 156 vraies, 4
  fausses. Deux causes, une règle chacune, dans `ApplyMutability.java` (appel `volatile`) :
  - variable de RAM relue par une attente active : `kmi_vblank_count` 8C5B90DC (compteur de
    l'interruption vblank), lu par `kmiWaitVlank` 8C3C359C, `kmChangeDisplayFilterMode` 8C3C3940 et
    `_kmStopDisplayFrameBuffer` 8C3C3B20. Liste calculée par `tools/volatile_vars.py` →
    `symbols/volatile.csv` (`--check` dans `rebuild.sh`) ;
  - registre MMIO marqué `CONSTANT` par `DreamcastRE.java` : `TCR1` dans `syTmrInt1SetEx` 8C37B698.
    Les 266 registres `CONSTANT` des blocs MMIO passent en `VOLATILE`.
- **US2, branchements internes** : `ExportDecomp.java` retire aussi les blocs « unreachable » de
  `shld`/`shad`/`div1` vivants, vérifiés par instruction comme en phase 116 : 995 lignes (div1 160,
  shad 336, shld 499). Aucune ligne de C ne change.
- **US3, sauts** :
  - `_quick_mvn` 8C12C250 : table chargée par littéral, indice en octets, lue par `jump_tables.py`
    (forme nouvelle, gardée) ; `ApplyJumpTables.java` pose l'override quand la table retrouvée par le
    décompilateur est incomplète. Le C est la copie déroulée à 17 cas ; « Exceeded » disparaît ;
  - `_quick_evn_mvn` / `_quick_odd_mvn` : table partagée, sans borne, cas avant les sauts : laissés
    (vrais appels de queue indirects, §4) ;
  - 8C3862CC, 8C38628C : le `jmp` vers 8C38631C (intérieur de `syFbrSwitchToFiber_ISR_START`) devient
    `CALL_RETURN` (`ApplyIndirectFpscr.java`, `poolInterior`) ; deux autres sauts de même forme
    (8C3864B4, 8C3E15BC). 129 blocs « unreachable » en moins.
- **US4, héritage et redémarrages** :
  - famille `ram` (10) : vraie perte de C (lecture imprimée avant l'écriture : `njSetCamera`
    8C38B400, `mpdrv_init` 8C37CE14 ; écriture intermédiaire perdue : 8C3C8F20). Corrigée par un délai
    de code mort de `ram` à 3 (`tools/ghidra/SetDeadcodeDelay.java`, en mémoire, appelé avant toute
    décompilation du pipeline) : « Heritage » `ram` 10 → 2, redémarrages `ram` 17 → 0, 21 fonctions
    changent, toutes relues (§5) ;
  - famille pile (32) et « Exceeded » (22 après `_quick_mvn`) : cause écrite ; un délai de pile à 3
    corrige des lectures avant écriture (8C3B041C et trois sœurs) mais change 37 fonctions avec un
    effet mêlé : **non retenu**, mesuré pour l'agent principal (§5) ;
  - `CONCAT31(extraout_var…)` de 8C35B7EA et 8C35B802 : l'appelant d'un appel de queue prend le type
    de retour de l'appelé (`s8`, `s16`) ; le C devient `return sVar1;` (§5).
- **Types de retour** : 2 changent (`int` → `s8`, `int` → `s16`), 0 recul (`rettypes.py` contre HEAD).
- **Effet** : 63 fonctions changent hors avertissements (35 `volatile`, 21 délai `ram`, 4 sauts vers
  l'intérieur, `_quick_mvn`, 2 types de l'appelé ; chacune expliquée par une de ces règles),
  36 fichiers de `build/decomp`, 48 de `build/src`. Échantillon de 20 (graine 2026) : 7 plus justes,
  13 neutres, 0 moins juste (§8).
- **Mesure** : 20 030 fonctions ; jeu 13 864, 98,30 % ; SHC 1 041/1 174, **73,87 %** (73,91 avant) :
  `_quick_mvn` est dans l'îlot `hitachi_libc` (span de `translation-units.csv`), non prouvée, et son
  corps passe de 52 à 116 octets avec ses 17 cas (octets de code 2 602 632 → 2 602 696). Effet de
  mesure, pas de perte.
- Passes : 0 décompilation en échec, contrôles verts, 0 contradiction, preuves sans échec (§6).

## 1. Recensement de départ

`build/decomp` de HEAD (`f0ada996`), script de brouillon `census.py` (occurrences, fonctions) :

| Avertissement | Avant | Après (passe finale) |
|---|---:|---:|
| Removing unreachable block | 1 692 / 536 | 562 / 181 |
| Ignoring partial resolution of indirect | 280 / 84 | 280 / 84 |
| Do nothing block with infinite loop | 150 / 127 | 149 / 126 |
| Could not recover jumptable / Treating indirect jump as call | 140 / 139 | 140 / 139 |
| Restarted … stack / register / ram | 91 / 87 / 17 | 91 / 87 / 0 |
| Globals starting with '_' overlap | 87 | 87 |
| Heritage AFTER dead removal (pile / ram) | 32 / 10 | 32 / 2 |
| Read-only address is written | 24 / 14 | 5 / 5 |
| Exceeded maximum restarts with more pending | 23 | 22 |
| Type propagation algorithm not settling | 13 | 13 |
| Switch is manually overridden | 4 | 5 (`_quick_mvn`) |
| Sanity check requires truncation of jumptable | 3 | 2 |

## 2. US1 : boucles infinies

### Recensement contre le code machine

Script de brouillon `InfLoops.java` sur une copie du projet : pour chaque fonction, composantes
fortement connexes sans sortie (cycle, aucune arête ni retour vers l'extérieur) dans le graphe
machine (`BasicBlockModel`, appels ignorés, saut calculé ou cible hors du corps = sortie) et dans le
graphe du décompilateur (blocs de base de la fonction haute ; `RETURN` ou `BRANCHIND` = sortie).
Une boucle du C sans boucle machine correspondante est fausse.

- 20 030 fonctions : 160 boucles sans sortie dans le C (les 150 avertissements en sont ; 10 n'ont pas
  l'avertissement, la structuration ne l'imprime pas toujours).
- 153 ont une boucle machine sans sortie au même endroit (`bra .` d'arrêt : `check_low_memory_clear`
  ×18, TObjPlayer ×16, `quest_script_create`, erreurs `SJ*_Error`, `cmd_*_handler`…).
- 3 sont vraies hors du corps : `debug_halt_forever` 8C03B410 (`jmp` vers sa propre entrée),
  `start` 8C18EF54 (vers `runtime_halt_forever` 8C18EF84, `bra .`), `mwPlyResetSfdFx` 8C34FE64 (`bra`
  dans la boucle d'arrêt de `mwPlyInitSfdFx`, 8C34FDBA). Désassemblage relu.
- 4 fausses, toutes des attentes actives :

| Fonction | Boucle | Lit | Cause |
|---|---|---|---|
| `kmiWaitVlank` 8C3C359C | 8C3C35A0–A6 | `kmi_vblank_count` 8C5B90DC | RAM ordinaire : deux lectures fusionnées, `x == x` |
| `kmChangeDisplayFilterMode` 8C3C3940 | 8C3C3A46–4C | idem | idem, ~30 lignes de C perdues après |
| `_kmStopDisplayFrameBuffer` 8C3C3B20 | 8C3C3B66–6C | idem | idem |
| `syTmrInt1SetEx` 8C37B698 | 8C37B6FC–700 | `TCR1` 0xFFD8001C | registre MMIO marqué `CONSTANT` |

### Règle 1 : variable de RAM relue par une attente active

- Règle du projet sur `volatile` (registres matériels, variables partagées avec une interruption,
  `errno`), prouvée par le code : `kmi_vblank_count` est incrémenté par
  `interupt_vblank_in_handler` 8C3C2540, qui acquitte le bit vblank-in de `SB_ISTNRM` (`SB_ISTNRM = 8`) ;
  ce gestionnaire est appelé par `kmiInterruptHandlerSH` 8C3C2B90, enregistré par
  `kmiRegisterPhIntHandler(kmiInterruptHandlerSH)` (littéral en 8C3C1FC0). Le code attend qu'il change
  sans rien écrire : il est partagé avec l'interruption.
- `tools/volatile_vars.py` (image seule, déterministe) : une boucle courte (branchement conditionnel en
  arrière d'au plus 32 octets) sans écriture, sans appel ni autre saut, dont le dernier `cmp`/`tst` lit
  la valeur chargée d'une adresse constante (base tenue par un littéral à chaque tour), dans un bloc
  de RAM inscriptible (`data_bss`, `game_data`, `sdk_text_var*`). Une boucle qui avance un pointeur
  n'en est pas une (recherches dans un tableau). Résultat : une seule adresse, 4 boucles (8C3C35A6,
  8C3C3A4C, 8C3C3AB8, 8C3C3B6C). Recensement plus large (brouillon `polls.py`) : les autres boucles qui
  relisent une adresse de RAM sont des parcours de tableau ou des attentes bornées sur MMIO.
- `ApplyMutability.java <volatile.csv> volatile` : `VOLATILE` sur la donnée, si une des boucles est une
  instruction d'une fonction.
- Effet : `uVar1 = kmi_vblank_count; do { uVar2 = kmi_vblank_count; } while (uVar1 == uVar2); return;`.
  `kmChangeDisplayFilterMode` retrouve `kmiFBControl`, les écritures de registres, la remise à zéro
  et sa deuxième attente ; `_kmStopDisplayFrameBuffer` sa fin (`kmi_driver_initialized = 1; return 0;`).
  Les autres lecteurs et écrivains de la variable impriment chaque accès à part
  (`uVar2 = kmi_vblank_count; kmi_vblank_count = uVar2 + 1;` dans le gestionnaire) : c'est la lecture
  de `volatile`.

### Règle 2 : registres MMIO marqués `CONSTANT`

- `DreamcastRE.java` crée les registres matériels dans des blocs non initialisés et volatils, puis
  marque `CONSTANT` toute donnée dont les références sont des lectures. `TCR1` est écrit par un registre
  de base (`mov.w r2,@r14`), sans référence d'écriture. La mutabilité de la donnée l'emporte sur le
  bloc : le décompilateur prend `TCR1` pour de la mémoire en lecture seule. L'attente du bit UNF
  (`mov.w @r14,r3 ; tst r4,r3 ; bt`) devient infinie, les écritures de `TCOR1`/`TCNT1` sont imprimées
  après la boucle, et chaque écriture porte « Read-only address (ram,0xffd8001c) is written ».
- `ApplyMutability.java … volatile` met en `VOLATILE` toute donnée `CONSTANT` d'un bloc non initialisé
  volatil : 266 registres (HW MMIO 161, SH4 MMIO 105). Sans liste : un registre matériel est volatil
  par définition.
- Effet : « Read-only address is written » 24 → 5 (les 5 restes sont dans `sdk_text`, §7) ; les
  lectures de registres sont imprimées à part, dans l'ordre du code (ex. 8C378D46 lit le registre
  d'état avant le masque, comme le code).

### Mesure (copie du projet, US1 seule)

35 fonctions changent hors avertissements (registres lus à part, compteur, les 4 boucles), 0 type de
retour changé, « Do nothing block » 150 → 149. Relues : les 4 boucles et 6 autres (8C20594C,
8C23C208, 8C378D46, 8C38C6E8, 8C3C2540, 8C3C1602) : plus justes ou neutres (lecture explicite).

## 3. US2 : blocs « unreachable » des branchements internes

- `SuperH4.sinc` : `shld`/`shad` font un `CBRANCH` interne sur le signe du compte (décalage à gauche
  ou à droite), `div1` sur Q et M (quatre sections). Quand le décompilateur connaît le signe (compte
  constant, `neg` d'une valeur positive) ou Q/M (`div0u` avant une chaîne de `div1`), l'autre chemin
  est un bloc mort à l'adresse de l'instruction vivante.
- `ExportDecomp.java` : même règle que la phase 116 pour FPSCR. La ligne est retirée si l'instruction
  (ou celle du créneau d'un branchement) est `shld`, `shad` ou `div1`, que son p-code a un `CBRANCH`
  vers une cible constante, qu'elle est dans le corps et que son bloc machine survit. Sinon la ligne
  reste, avec sa cause (`shad outside the body` : 2).
- Journal : `995 removed (other path of an internal branch: div1 160, shad 336, shld 499)`.
- Contrôle : passe de base (US2 et le type de l'appelé seulement) contre HEAD : 995 lignes retirées,
  toutes sur une de ces instructions ; 2 fonctions changent hors avertissements (8C35B7EA, 8C35B802,
  §5), aucune à cause du filtre. Échantillon de 20 (graine 2026, §8).

## 4. US3 : sauts

### `_quick_mvn` 8C12C250 (runtime Metrowerks)

```text
8c12c252: mov #64,r3 ; cmp/hs r0,r3 ; bf 8c12c2f0     ! r0 = nombre d'octets
8c12c258: mov.l lit(8C12C2AC),r3 ; mov.l @(r0,r3),r3 ; jmp @r3 ; nop
8c12c266: mov.l @(60,r2),r0 ; mov.l r0,@(60,r1) ; … ; rts   ! copie déroulée
```

- `tools/jump_tables.py` : forme « table par littéral » (`mov.l @(disp,PC),rT ; mov.l @(r0,rT),rJ ;
  jmp @rJ`, r0 = indice × 4). Écrite seulement avec une borne lue dans le code et si toutes les cibles
  sont entre le saut et la table (une table de pointeurs de fonctions ne l'est jamais). Recensement de
  l'image : 3 sauts de cette forme ; 1 ligne écrite (8C12C25C, 17 cas, `certain`), 2 rejetées sans borne.
- `ApplyJumpTables.java` (`verif`) : une table compte comme retrouvée seulement si ses cas contiennent
  toutes les cibles de la ligne. Le décompilateur lisait la table à l'échelle 1, la tronquait
  (« Sanity check ») et gardait 1 cas : l'override est posé. Les 520 autres tables restent retrouvées
  seules (journal `tables retrouvees incompletes 1`).
- C : `if (in_r0 < 0x41) { switch(in_r0) { case 0: return; case 0x40: in_r1[0xf] = in_r2[0xf]; case
  0x3c: … case 4: *in_r1 = *in_r2; return; } }` puis la boucle des grandes tailles. « Exceeded maximum
  restarts » et « Sanity check » disparaissent pour cette fonction.

### `_quick_evn_mvn` 8C12C1AC, `_quick_odd_mvn` 8C12C1B8

Même table (8C12C20C) pour les deux, sans borne dans le code (l'appelant la garantit), cas
(8C12C1CA–8C12C208) avant les sauts et partagés par les deux fonctions : un corps ne peut pas les
contenir deux fois. Laissés en appels de queue indirects (`(**(code **)((int)&PTR_LAB_8c12c20c +
in_r0))();`), lecture juste. Rejet noté par `jump_tables.py` (« table par literal sans borne »).

### Sauts vers l'intérieur d'une autre fonction

- 8C38628C `syFbrSwitchToFiber` et 8C3862CC `syFbrSwitchToFiber2` : `mov.l lit(8C38631C),r0 ; jmp @r0`.
  8C38631C est la sauvegarde de contexte de `syFbrSwitchToFiber_ISR_START` 8C38630C (son propre `jmp`
  y saute aussi). Le décompilateur suivait la constante et recopiait cette queue (64 et 65 blocs
  « unreachable », 34 variables de pile).
- Règle (`ApplyIndirectFpscr.java`, `poolInterior`) : `jmp @rN` `COMPUTED_JUMP` dont le registre vient
  d'un littéral du pool dans la même ligne droite (même recherche que la phase 116) et dont la cible est
  une instruction dans le corps d'une **autre** fonction, pas son entrée ; avec au plus une référence de
  flot, vers cette cible. → `CALL_RETURN`, avec la garde du type de retour de la phase 116.
- 4 sauts : 8C3862B4, 8C3862F4, 8C3864B4 (`syFbrDelayedSwitchToFiber` → 8C3864CA dans
  `syFbrDelayedSwitchToFiber2`), 8C3E15BC (`FUN_8c3e1462` → 8C3DE7A6). C : `(*(code *)0x8c38631c)();`.
- 8C3DE7A6 (`mov.l lit,r3 ; mov #0,r2 ; bra 8C3DE7AE ; mov.b r2,@r3`) suit un `rts` : c'est sans doute
  l'entrée d'une petite fonction absente des bornes (point à vérifier, §7).

## 5. US4 : héritage, redémarrages, `CONCAT31`

### Mécanique (sources de Ghidra 12.1.2, `heritage.cc`, `action.cc`)

Le décompilateur héritage chaque espace (pile, registres, RAM) après un délai, et retire le code mort
après un autre (`deadcodedelay`, par défaut égal au délai de l'espace). Un accès trouvé après le retrait
(« Heritage AFTER dead removal ») relève le délai de l'espace de 1 et demande un redémarrage
(`bumpDeadcodeDelay`) ; un seul est permis (`ActionRestartGroup`, maxrestarts 1). Si le besoin revient
au dernier tour, l'avertissement reste ; s'il en faut un deuxième, « Exceeded maximum restarts ». Le C
sorti est celui du dernier tour, avec une donnée héritée trop tard : une écriture retirée comme morte ou
une lecture qui ne voit pas l'écriture d'avant.

### Famille `ram` (10 fonctions) : corrigée

- Cause : une adresse de RAM constante seulement après propagation. `njSetCamera` 8C38B400 écrit
  `_nj_camera_matrix_` par `fmov frN,@(r0,r4)` (r4 littéral 8C5DDB80, r0 constant) ; les
  `njCnk*VN*DepthQueue` (6) lisent `_nj_depth_near_/_far_` par `fmov @r9+` ; `mpdrv_init` 8C37CE14 et
  `mpdrv_init_ex` 8C37CF30 écrivent `_mp_Context[0x3f1]` ; `njsprite_put_3d_scaled` 8C38BBE0.
- Perte constatée : `njSetCamera` imprimait `_nj_camera_matrix_[0xe] = … - c->px *
  _nj_camera_matrix_[2] …` **avant** `_nj_camera_matrix_[2] = -(fVar6 * fVar5);` ; `mpdrv_init` testait
  `_mp_Context[0x3f1]` avant de l'écrire.
- Essais (copie du projet, script `DelayTest.java` : C par défaut contre C avec un délai changé) :
  délai `ram` 2 : aucun effet (c'est la valeur que donne déjà le redémarrage) ; 3 : `njSetCamera` et
  `mpdrv_init` justes, « Heritage » disparaît pour 8 des 10 (restent les deux `mpdrv_init`, au C
  juste) ; 6 : comme 3.
- Correction : `tools/ghidra/SetDeadcodeDelay.java ram 3`, premier script du processus Ghidra de l'étape 4
  et juste avant `ExportDecomp` (le réglage vit dans l'objet de spécification du compilateur du
  programme ouvert, envoyé au décompilateur à chaque `openProgram` ; rien n'est écrit dans le projet).
- Mesure sur toutes les fonctions (copie, export avec et sans) : 21 fonctions changent hors
  avertissements, 0 type de retour changé ; « Heritage » `ram` 10 → 2, « Restarted … ram » 17 → 0.
  Les 21 relues :

| Fonction | Effet |
|---|---|
| 8C38B400 `njSetCamera` | plus juste : écriture de `[2]` remise avant sa lecture |
| 8C37CE14, 8C37CF30 `mpdrv_init(_ex)` | plus juste : `_mp_Context[0x3f1] = arg1` avant le test |
| 8C3C8F20 | plus juste : écriture intermédiaire de `kmi_vertex_tsp_param` gardée (`mov.l r5,@(4,r14)` puis relecture) |
| 8C0C66F0 `pad_update_last_connected_index` | plus juste : `demo_player_id` écrit seulement si trouvé (le code fait `bra` vers la sortie sans écrire) |
| 8C087234 | plus juste : `CONCAT44(lookat_height,…)` au lieu d'une moitié périmée |
| 8C1FE980, 8C1FF410, 8C34EF86, 8C3DF7DA, 8C3E11B6, 8C3F5CD6, 8C3F7586, 8C3F8048 | neutre : structure (`return` anticipés au lieu de `goto`/`else`) |
| 8C395A2A, 8C395B4E, 8C396134, 8C3B8948, 8C3B8A6C, 8C3B8BBC, 8C3B92D4 | neutre : `if (x != 0) appel;` au lieu de `if (x == 0) return; appel;` (même sens, vérifié sur 8C395B26) |

### Famille pile (32) et « Exceeded » (22) : cause écrite, non corrigée

- Cause (déjà vue en phase 116, [220](220-decomp-warnings-1-lot1.md) §2) : flottants empilés ou rangés
  par paires (`fmov` 64 bits, SZ = 1), tampons de pile indexés ; surtout Ninja (`njCnkSimple*Clip`,
  `*TextureBump*`) et éditeurs de débogage (`printf` de flottants).
- Essai : délai de pile à 3 avec `ram` à 3 : 37 fonctions changent, « Exceeded » 22 → 3, « Heritage »
  pile 32 → 12, « Restarted … stack » 91 → 0. Gains réels : 8C3B041C, 8C3B07E4, 8C3B3F90, 8C3B42A4
  (`NStack_80.m[0] = local_40` lu avant le calcul de `local_40`), 8C06EB3C (`stack0xffffffa4` →
  `local_64[2]`), 8C0E8A24 (`CONCAT44(fVar7,fVar8)` au lieu d'une moitié perdue), `in_PR` parasites
  retirés (8C0324B0, 8C06DC74). Reculs : 8C145AF8 (`TStack_44._8_5_ = CONCAT14(…)`), temporaires de
  pile en plus (8C0AA3C8, 8C0AB1D0, 8C0ABEA8) ; 8C367338 (`mpsdec_DecPketHd`, 929 lignes de
  différence, renommage de variables) non vérifiable à la main.
- **Non retenu** dans ce lot : effet mêlé sur 37 fonctions, comme le délai 2 de la phase 116. À décider
  par l'agent principal (une ligne : `SetDeadcodeDelay.java ram 3 stack 3`).

### `CONCAT31(extraout_var…)` de 8C35B7EA et 8C35B802

- `ADXSJD_GetBlkLen` 8C35B7EA finit par un saut de queue vers `ADXB_GetBlkLen` (`s8`, `mov.b` étendu),
  `ADXSJD_GetCof` 8C35B802 vers `ADXB_GetCof` (`s16`). La phase 116 gardait le type `int` d'avant :
  `return CONCAT31(extraout_var,sVar1);`.
- Règle (`ApplyIndirectFpscr.java`) : quand le retour reculerait, l'appelant prend le type de retour
  de l'appelé unique typé, même si le type d'avant était nommé (phase 116 : seulement s'il était
  `undefinedN`). Après un appel de queue, r0 est celui de l'appelé : son type est exact. Journal :
  `10 dont le prototype d'avant est fixe (... ; 8 avec le type de retour de l'appele)`.
- C : `s8 ADXSJD_GetBlkLen(int param_1) { s8 sVar1; sVar1 = ADXB_GetBlkLen(...); return sVar1; }`.

## 6. Passes

`tools/phase_passes.sh` (deux passes, Ghidra 12.1.2, sous `systemd-inhibit`) :

| Passe | rc | md5 de `symbols/` (hors `coverage-history.csv`) | Contradictions |
|---|---:|---|---:|
| 1 | 0 | `315fc4504b0fe2d41ff115d4544cbf68` | 0 |
| 2 | 0 | `315fc4504b0fe2d41ff115d4544cbf68` | 0 |

- Point fixe à la passe 2 ; `build/decomp` identique entre les deux passes.
- `ExportDecomp` : 20 030 décompilées, 0 en échec.
- `jump_tables --check`, `data_writes --check`, `volatile_vars --check`, `check_types` (0 erreur),
  `gen_sources --check`, `check_bodies --check` : OK.
- Preuves : 1 380 fichiers, 0 échec ; 14 972 fonctions identiques à l'octet.
- Journaux : `SetDeadcodeDelay: ram 3` ; `ApplyMutability(volatile)` 266 registres, 1 variable ;
  `ApplyIndirectFpscr` 4 sauts vers l'intérieur ; `ApplyJumpTables(verif)` 5 overrides, 1 table
  incomplète.
- `symbols/` : `functions.csv` (taille de `_quick_mvn` 52 → 116), `jump-tables.csv` (+1 ligne),
  `volatile.csv` (nouveau). `coverage-history.csv` restauré.

## 7. Restes et points à vérifier

- **Délai de pile** (§5) : option mesurée, à trancher.
- **8C3DE7A6** : début probable d'une petite fonction absente (après un `rts`, saut de queue de
  `FUN_8c3e1462`) ; à voir dans `function-bounds.csv`. Le C appelle `(*(code *)0x8c3de7a6)()`.
- **« Read-only address is written »** : 5 restes dans `sdk_text` (8C3797D8, 8C379834 ×2, 8C40EF48,
  8C410FD0), adresses sans ligne `store` de `data-writes.csv` dans une fonction (phase 116 §7).
- **`kmi_vblank_count` en `VOLATILE`** : chaque lecture est imprimée à part, aussi dans le gestionnaire
  qui l'incrémente ; c'est la sémantique de `volatile`.
- **« Heritage » `ram`** : 2 restes, `mpdrv_init` 8C37CE14 et `mpdrv_init_ex` 8C37CF30 ; leur C est
  pourtant juste (écriture avant le test, §5).
- **Boucles** : les 156 restantes sont vraies (§2).
- **Évolution** : une nouvelle attente active sur une variable de RAM sera prise par `volatile_vars.py`
  sans liste à tenir.

## 8. Auto-contrôle

Tirages `random.seed(2026)` (Python), relus contre le C d'avant (HEAD) et le désassemblage au besoin.

**A. 20 fonctions parmi les 63 changées** :

| # | Fonction | Règle | Verdict |
|---:|---|---|---|
| 1 | 8C2064CC | volatile | neutre : lecture de `SCFDR2` à part |
| 2 | 8C37B698 `syTmrInt1SetEx` | volatile | plus juste : attente du bit UNF de `TCR1`, `TCOR1`/`TCNT1` à leur place |
| 3 | 8C38B400 `njSetCamera` | ram 3 | plus juste : `_nj_camera_matrix_[2]` écrit avant d'être lu |
| 4 | 8C3F5CD6 | ram 3 | neutre : `return` anticipés |
| 5 | 8C3B8BBC | ram 3 | neutre : `if (x != 0) njMultiMatrix(...)` |
| 6 | 8C3C9AA0 | volatile | neutre : lecture du compteur à part dans l'attente bornée |
| 7 | 8C2063E0 | volatile | neutre : lecture de `SCFDR2` à part |
| 8 | 8C35B7EA `ADXSJD_GetBlkLen` | type | plus juste : `s8`, sans `CONCAT31` |
| 9 | 8C396134 `njSetNextMotionNode` | ram 3 | neutre : comme 5 |
| 10 | 8C3B8948 | ram 3 | neutre : comme 5 |
| 11 | 8C38C84A | volatile | neutre : lecture de `SB_SBREV` à part |
| 12 | 8C37CF30 `mpdrv_init_ex` | ram 3 | plus juste : écriture avant le test |
| 13 | 8C3C5280 `kmFlipFrameBuffer` | volatile | neutre : lectures du compteur à part |
| 14 | 8C395A2A | ram 3 | neutre : comme 5 (sens vérifié : `tst r5,r5 ; bt` vers `rts`, sinon `jmp` vers `njMultiMatrix`) |
| 15 | 8C3C5DE0 | volatile | neutre : lectures du compteur à part |
| 16 | 8C3C359C `kmiWaitVlank` | volatile | plus juste : attente avec sortie et `return` |
| 17 | 8C3864A8 `syFbrDelayedSwitchToFiber` | intérieur | plus juste : appel de 8C3864CA au lieu du corps recopié |
| 18 | 8C395B4E | ram 3 | neutre : comme 5 |
| 19 | 8C37ED8A | volatile | neutre : lecture de `PDTRA` à part |
| 20 | 8C35B802 `ADXSJD_GetCof` | type | plus juste : `s16`, sans `CONCAT22` |

Bilan : 7 plus justes, 13 neutres, 0 moins juste. Les 63 fonctions changées sont toutes dans un des
ensembles prévus par les essais sur copie (35 + 21 + 4 + 1 + 2, aucune inattendue).

**B. 20 avertissements retirés par US2** (instruction à l'adresse) : 8C18ED92 `div1`, 8C1FCF94 `shld`,
8C35E13C `shad`, 8C416D38 `shld`, 8C3670BA `shld`, 8C38B9A0 `shld`, 8C3CA100 `jsr` (créneau `shld
r3,r4`), 8C416D84 `shld`, 8C1770B6 `shld` (compte `mov #7`), 8C3D11F0 `shld`, 8C1B9C1A `shld`, 8C3DF57C
`shad`, 8C373D10 `div1`, 8C378EE8 `shad`, 8C36AAF8 `shld`, 8C25222E `shad`, 8C3B1320 `shld`, 8C36C022
`shad`, 8C36A728 `shld`, 8C3C874C `shld`. 20 sur 20 : instruction visée, fonction au C inchangé par
le filtre (8C18ED92 : `div0u` avant la chaîne).

## 9. Écarts aux consignes

- Aucun écart sur les interdits. Les essais de délai et de mutabilité ont tourné sur des copies du
  projet Ghidra dans le brouillon (supprimées à la fin). Rien de téléchargé ; rien écrit dans
  `tools/external`.
- La passe de base a tourné pendant que j'éditais `ExportDecomp.java`, `ApplyJumpTables.java` et
  `ApplyIndirectFpscr.java` : elle a pris le filtre US2 et le type de l'appelé (mesure « US2 seule »
  du §3) ; les mesures suivantes partent de copies de son projet.
- `symbols/coverage-history.csv` restauré après chaque passe (par `phase_passes.sh`).
