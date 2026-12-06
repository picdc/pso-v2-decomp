# 222 : avertissements du décompilateur, fin, lot 1 (phase 118)

_Sous-agent outilleur de `specs/117-decomp-warnings-3/` (US1 à US3). Worktree `phase118-1`, base
`153772d7`. 2026-12-06._

## Bilan

- **US1, délai de pile par fonction** : les 37 fonctions dont le C change avec `stack 3` sont relues
  contre le code machine (§2). 11 sont plus justes, 26 neutres (structure, renommage, temporaires de
  pile en plus) ou douteuses ; aucune n'est retenue si elle n'est pas plus juste. S'y ajoutent les
  fonctions au C **identique** dont un avertissement d'héritage disparaît, avec le plus petit délai qui
  le lève (3 à 6). Liste : `symbols/deadcode-delays.csv`, **37 lignes** (12 `plus-juste`,
  25 `avertissement`), contrôlée par `tools/deadcode_delays.py --check` (dans `rebuild.sh`).
  `tools/ghidra/DeadcodeDelays.java` ouvre un décompilateur de plus par réglage ; `ExportDecomp`,
  `ApplyIndirectFpscr`, `ApplyJumpTables` et `DecompileAt` s'en servent, aux étapes 3 et 4 où `ram 3` est
  déjà appliqué (`SetDeadcodeDelay.java ram 3 functions symbols/deadcode-delays.csv`).
- **Effet US1** : « Heritage » pile 32 → 2, « Exceeded maximum restarts » 22 → 3, « Restarted … stack »
  91 → 59. Seules les 37 fonctions de la liste changent (essai sur copie, puis passe).
- **US2, 8C3DE7A6** : début de fonction confirmé : `atcom_cmd_answer`, cas `'A'` (ATA) de
  `atcom_basic_command` (bra terminal) et réponse différée de `FUN_8c3e1462` (jmp terminal). Ligne
  MANUAL de `function_bounds.py` (aucune règle générale sûre, §3), nom dans
  `sdk-analysis-names.csv` (`island-analysis`, comme `atcom_cmd_dial`). `check_bodies --check` vert.
- **US3** : les 5 « Read-only address is written » ont deux causes (§4).
  - 8C3797D8 et 8C379834 (×2) : mots de pool écrits par leur propre code (`mova` puis `mov.l r1,@r0`,
    stubs d'interruption de Shinobi). `data_writes.py` garde maintenant ces deux lignes `store` ; 3
    avertissements levés, C juste (`DAT_8c3797d8 = in_r0;`).
  - 8C410FD0 et 8C40EF48 : artefact. Une lecture `fmov` 64 bits de l'autre mode SZ touche le mot qui
    suit un îlot inscriptible ; aucune instruction n'y écrit. Laissés (§4).
  - « Heritage » pile : 2 restes (8C3B1068 et 8C3CC2B4 : `fschg` au milieu de la fonction, aucun délai
    jusqu'à 8 ne le lève sans changer le C). « Exceeded » : 3 restes sans redémarrage de pile (§5).
- **Types de retour** : 0 changé, 0 recul (`rettypes.py` contre HEAD).
- **Effet total** (passe 3 contre HEAD) : 45 fonctions changent, 20 dans leur texte hors
  avertissements : les 12 `plus-juste`, les 3 stubs de §4, 8C3DE534, 8C3DE7A6 (nouvelle), 8C3E1462,
  8C3DE7AE (commentaire « 1 site d'appel » au lieu de 2) et 8C06B42C (oscillation connue
  `&DAT_8c29018c`, CLAUDE.md). 25 changent dans leurs avertissements seulement. 16 fichiers de
  `build/decomp`, 17 de `build/src` ; 20 031 fonctions.
- **Passes** : voir §6.

## 1. Recensement de départ

`build/decomp` de HEAD (`153772d7`), script de brouillon `census.py` (occurrences / fonctions) :

| Avertissement | Avant | Après |
|---|---:|---:|
| Restarted … stack | 91 / 91 | 59 / 59 |
| Heritage AFTER dead removal (pile) | 32 / 32 | 2 / 2 |
| Exceeded maximum restarts with more pending | 22 / 22 | 3 / 3 |
| Read-only address is written | 5 / 5 | 2 / 2 |
| Globals starting with '_' overlap | 87 | 84 (les trois stubs de §4) |
| Heritage `ram` | 2 / 2 | 2 / 2 (C juste, docs/221 §5) |
| Autres (unreachable 562, partial resolution 280, Do nothing 149…) | inchangés | inchangés |

## 2. US1 : délai de code mort de pile par fonction

### Mesures (copie du projet, script `DiffDelay.java`)

Chaque fonction est décompilée deux fois dans le même processus Ghidra : réglage du pipeline (`ram 3`)
et réglage d'essai (`ram 3` + `stack N`). Le second décompilateur est ouvert après avoir changé la liste
`deadCodeDelay` de la spécification du compilateur, puis la liste est rendue.

| Délai de pile | Fonctions changées | dont C (hors avertissements) |
|---:|---:|---:|
| 3 | 120 | 37 |
| 4 | 2 555 | non relu |
| 6 | 7 587 | non relu |

Un délai global est exclu : à 4 et au-delà, des milliers de C changent. Pour les fonctions de la liste
et les restes, un second script (`DelayScan.java`) donne le C pour les délais 3 à 8 (§2, tableau des
délais).

### Les 37 fonctions dont le C change à `stack 3`, relues

Relues contre le désassemblage (`sh-elf-objdump`) quand le sens change.

| Fonction | Verdict | Lecture |
|---|---|---|
| 8C0324B0 `scene_section_set_visible` | **plus juste** | vecteur local de 12 octets passé à `scene_point_near_camera` ; avant : `local_20` 64 bits mêlé de `in_PR` (le mot de PR est empilé à part, `sts.l pr,@-r15`) |
| 8C05A2F0 `enemy_reset_map_state_entry` | **plus juste** | copie des 4 octets de `field_0x4` puis moitié haute mise à zéro (`mov.w r0,@(6,r15)`) ; avant : copie tronquée à 2 octets |
| 8C06DC74 `TBoss1Dragon_state_burrow_travel_ultimate` | **plus juste** | paquet de sous-commande : `fStack_24 = action_z` ; avant : `CONCAT44(in_PR, action_z)` |
| 8C06EB3C `TBoss1Dragon_state_dying` | **plus juste** | `local_64[2]` (f32) au lieu de `(int)stack0xffffffa4` |
| 8C0E8A24 `TWindowBase_draw_outline_segments` | **plus juste** | `CONCAT44(fVar7,fVar8)` : la paire du point suivant entière ; Heritage levé |
| 8C21EE34 `TWindowSubQuestBoardSelect_draw_line` | mêlé à 3, **plus juste à 4** | trois mots de couleur pour `njDrawLine2D` (`mov.l r3,@r0`, `@(4,r4)`, `@(8,r11)`). Avant : tableau dont seul `[0]` est écrit ; délai 3 : une copie sur deux ; délai 4 : les trois |
| 8C3911AC `njGenerateFogDensity` | **plus juste** | exposant de `frexpf` lu comme `int` |
| 8C3B041C `njCnkSimpleTextureBump` | **plus juste** | `NStack_80.m[0..2]` calculés avant d'être relus (avant : lus avant le calcul de `local_40`) ; Heritage levé |
| 8C3B07E4, 8C3B3F90, 8C3B42A4 | **plus juste** | même lecture (`*TextureBump*`) ; Heritage levé |
| 8C3C9B80 `kmSetSystemConfiguration` | **plus juste** | `kmiChkActiveListType` reçoit les cinq bits (`& 1`, `2`, `4`, `8`, `0x10`) ; avant : trois locales jamais écrites ; Heritage levé |
| 8C01379C, 8C0137D8, 8C0C526C | neutre | `&&` éclaté en `if` imbriqués |
| 8C06C5D8 | neutre | même affectation de `uStack_4c` sous les deux modes FPSCR, ordre inversé |
| 8C0AA3C8, 8C0AB1D0, 8C0ABEA8, 8C251500 | neutre (moins lisible) | couleur assemblée dans un mot de pile en plus (`uStack_20 = CONCAT31(…); this->color = uStack_20;`) |
| 8C145AF8 | moins juste | `TStack_44._8_5_ = CONCAT14(1, …)` au lieu de deux champs |
| 8C161EE0, 8C163278, 8C35DBC8, 8C37618A, 8C3766E6, 8C37732E, 8C239C92 | neutre | structure (`if` imbriqués, `return` anticipés) |
| 8C23E404, 8C247790, 8C3D9A70 | neutre | renommage, `& 0xffffffff`, boucle réécrite au même sens |
| 8C3CF718, 8C3CFD04, 8C3CFEF8, 8C3D04F8 | neutre | moitiés d'UV écrites dans des temporaires de pile (`uStack_22`), même valeur |
| 8C39FBFC | neutre | la correction non signée → flottant reste sur un autre canal ; le code la fait sur les huit |
| 8C367338 `mpsdec_DecPketHd` | non vérifiable | 1 128 lignes de différence, surtout des registres renommés ; exclu |

Bilan : 11 plus justes à 3 (12 avec 8C21EE34 à 4), 25 neutres ou moins justes, 1 non vérifiable.

### Fonctions au C identique : avertissement levé

`stack 3` change aussi 83 fonctions dans leurs seuls avertissements. 24 d'entre elles perdent un
« Heritage AFTER dead removal » ou un « Exceeded maximum restarts » (les 59 autres seulement la note
« Restarted … stack », non retenues). Le C sans avertissements est identique (comparé ligne à ligne) :
le délai confirme ce C.

Délai par fonction (`DelayScan.java`, délais 3 à 8 ; `=` : C identique à celui du pipeline ; H :
Heritage ; X : Exceeded) :

| Fonctions | 0 | 3 | 4 | 5 | 6 | 7 | 8 | Retenu |
|---|---|---|---|---|---|---|---|---|
| 8C08BF48 8C08C854 8C08CB14 8C08E520 8C08EE40 8C08F104 8C0A4148 8C0A5680 8C0A8D08 (éditeurs de débogage) | =HX | = | = | = | = | ≠ ou = | ≠ | 3 |
| 8C38ACFC 8C38B008 8C38BBE0 8C397654 8C39B294 (Ninja) | =H | = | = | = | = | = | = | 3 |
| 8C3A0C38 8C3A2B9C 8C3A8564 8C3AFD34 | =HX | =H | = | = | = | = | = | 4 |
| 8C3A8D14 | =HX | =H | =H | = | = | = | = | 5 |
| 8C3A1C18 8C3AC364 8C3AEDE0 | =HX | =H | =H | =H | = | = | = | 6 |
| 8C1DEA9C | =H | =H | =H | =H | = | = | = | 6 |
| 8C3B1068 `njCnkSimpleTextureClip` | =HX | =H | =H | =H | =H | =H | =H | 3 (X levé) |
| 8C3CC2B4 `njCheckOverlappedRect` | =HX | =H | ≠ | ≠ | ≠ | ≠ | ≠ | 3 (X levé ; à 4 et plus le C change sans gain : `_fStack_4c = CONCAT44(…)`) |

8C1DEA9C ne changeait pas à 3 ; il entre dans la liste à 6.

### Outillage

- `symbols/deadcode-delays.csv` : `address,space,delay,motif,provenance,confidence,note`. Écrit à la main
  (une décision par ligne), trié. `motif` : `plus-juste` ou `avertissement`.
- `tools/deadcode_delays.py --check` : en-tête, adresse (8 chiffres, dans l'image, paire), début de
  fonction de `symbols/functions.csv`, tri, espace connu, délai 1 à 8, motif, provenance, confiance,
  note sans virgule. Sans option : comptes par motif et délai.
- `tools/ghidra/DeadcodeDelays.java` (classe d'aide, pas un script) : `Router` ouvre le décompilateur
  habituel, puis un par jeu de délais distinct (ici `stack` 3, 4, 5, 6), chacun avec la liste
  `deadCodeDelay` changée le temps de `openProgram` puis rendue. `get(f)` donne celui de `f`.
- `SetDeadcodeDelay.java ram 3 functions <csv>` : la paire `functions` range le chemin du CSV dans la
  propriété système `pso.deadcode.functions` du processus. Sans elle, rien ne change.
- Journal de `ExportDecomp` : `per-function delays: 27 {stack=3}, 5 {stack=4}, 1 {stack=5}, 4 {stack=6}`.
- Étape 3 : `ApplyIndirectFpscr` et `ApplyJumpTables verif` décompilent aussi ; ils passent par le même
  `Router` pour que leurs décisions voient le même C que l'export.
- Contrôle sur copie (projet de HEAD, export avec la liste) : 37 fonctions changent, exactement celles
  du CSV ; 12 dans leur C ; 0 type de retour changé.

## 3. US2 : 8C3DE7A6 `atcom_cmd_answer`

```text
8c3de7a2: rts ; mov.l @r15+,r14              ! fin d'atcom_basic_command (épilogue partagé)
8c3de7a6: mov.l lit(8C5D5741),r3 ; mov #0,r2 ! Sregisters[1]
8c3de7aa: bra 8C3DE7AE ; mov.b r2,@r3        ! appel terminal de _answer_modem_on_pstn__Fv
8c3de5d0: add #4,r15 ; lds.l @r15+,pr ; … ; bra 8C3DE7A6 ; mov.l @r15+,r14   ! cas 'A' de l'aiguillage
8c3de5ec: … ; bra 8C3DE85A ; mov.l @r15+,r14                                 ! cas 'D' : atcom_cmd_dial
8c3e15ae: mov.l lit(8C3DE7A6),r2 ; … (6 dépilements) ; jmp @r2               ! FUN_8c3e1462
```

- Vérifié : après un `rts`, cible de deux appels terminaux depuis deux fonctions (même forme que le cas
  `'D'` vers `atcom_cmd_dial` 8C3DE85A, fonction déjà connue). Le corps est `Sregisters[1] = 0` (S1,
  compteur de sonneries incrémenté par `_ring_monitor__Fv` 8C3ECCA6) puis `bra` vers
  `_answer_modem_on_pstn__Fv` 8C3DE7AE. Nom `atcom_cmd_answer` (ATA), sur le modèle d'`atcom_cmd_dial` ;
  `island-analysis`, `probable`.
- Règle générale : non sûre. Les règles existantes ne la voient pas : pas de prologue (`prologue`), pool
  hors de `game_text` et `jmp` à 7 instructions du chargement (`pool`). Deux essais de brouillon :
  - « littéral de `sdk_text` chargé pour `jsr`/`jmp`, cible dans `sdk_text` après une fin » : 25
    candidats, surtout des labels internes et des queues partagées ;
  - « cible d'un `bra` terminal (après `lds.l @r15+,pr`) qui suit un `rts` » : 11 candidats, dont des
    labels internes (8C3DE60A, 8C3DE784).
  D'où une ligne MANUAL (`function-bounds.csv`, `create`, `certain`).
- Effet : `atcom_basic_command` passe de 550 à 542 octets, son cas `'A'` devient `atcom_cmd_answer();
  return;` ; `FUN_8c3e1462` appelle `atcom_cmd_answer()` au lieu de `(*(code *)0x8c3de7a6)()`. 20 031
  fonctions. `check_bodies --check`, `function_bounds --check`, 0 contradiction.
- Reste : dans `atcom_cmd_answer`, le `bra` vers l'entrée de `_answer_modem_on_pstn__Fv` est suivi comme
  un saut : le C recopie le corps de l'appelée (juste, mais long). Les règles `CALL_RETURN` de la phase
  116 ne visent que `jmp` (point à voir).

## 4. US3 : « Read-only address is written »

### 8C3797D8, 8C379834 : mots de pool écrits par leur code

```text
8c3797b6: mov.l r1,@-r15 ; mov r0,r1
8c3797ba: mova lit(8C3797D8),r0 ; mov.l r1,@r0       ! r0 sauvé dans le pool
8c3797be: … EXPEVT -> syint_event_code
8c3797cc: mov.l lit(8C3799D8),r1 ; mov.l lit(8C3797D8),r0 ; jmp @r1   ! r0 rechargé
```

- `syIntExpISRTop` 8C3797AC, `syIntExpISRBottom` 8C3797E4 et `FUN_8c37980a` (même corps, 8C379834).
  `data_writes.py` voyait ces écritures mais jetait toute écriture dans un littéral de pool
  (règle de la phase 116). Recensement : 8 écritures de ce genre dans des blocs en lecture seule ;
  2 par `mova` (celles-ci), 6 dans les fibres (3 mots, 8C38652C, 8C386530, 8C386534 : base chargée par un
  autre littéral, aucun avertissement ; laissées).
- Correction : `mova_self_store` garde la ligne quand l'écriture est `mov.{b,w,l} Rm,@r0` et qu'un
  `mova` de ce mot la précède d'au plus 4 instructions. +2 lignes `store` ; `ApplyMutability writable`
  rend les deux mots `WRITABLE`. Le C : `DAT_8c3797d8 = in_r0;` sans avertissement.
- Essai écarté : découper ces mots dans `memory-map.csv` (troisième garde-fou de `memory_map.py`). Juste
  aussi, mais renumérote tous les îlots `sdk_text_varN` qui suivent, et le mot voisin 8C379838 (cible d'appel constante)
  ne doit pas suivre. La ligne `store` est le mécanisme de la phase 116 pour ces variables.

### 8C410FD0, 8C40EF48 : lecture 64 bits de l'autre mode SZ

- Avertissement au `return` de `njCnkEasyPlist` 8C3B5ACE et `njCnkSimplePlist` 8C3B6C4A. Script de
  brouillon `FindRO.java` (p-code de la fonction haute et p-code brut des instructions) : aucune
  instruction n'écrit ces mots ; seuls des `INDIRECT` d'appel (effet supposé des appels) et la `COPY`
  de retour les touchent.
- Pourquoi le mot est suivi : `mov #12,r0 ; fmov @(r0,r10),fr3` (r10 = 8C410FC0) et `fmov @r2,fr3`
  (r2 = 8C40EF44). Avec SZ = 1, `fmov` vers un registre impair lit 8 octets (XD) : 8C410FCC–8C410FD3 et
  8C40EF44–8C40EF4B. Le mot suivant l'îlot inscriptible (`sdk_text_var47` 8C410FC0–8C410FD0, `var34`
  8C40EF18–8C40EF48) est en lecture seule ; le décompilateur le croit écrit par les appels.
- Pas de correction : rendre ces mots inscriptibles serait faux ; filtrer l'avertissement demanderait de
  prouver qu'aucune écriture par pointeur ne l'atteint. Le C est juste.

## 5. Restes de « Heritage » pile et « Exceeded »

- 8C3B1068 `njCnkSimpleTextureClip` : « Heritage » pile (s0xffffffcc en 8C3B10B2) à tous les délais
  jusqu'à 8. La fonction change de mode (`fschg` en 8C3B10A8) puis lit la pile ; « Exceeded » levé à 3.
- 8C3CC2B4 `njCheckOverlappedRect` : « Heritage » pile à 3 ; levé à 4 mais le C change
  (`_fStack_4c = CONCAT44(…)` au lieu de `local_48 = …`, même valeur) : gardé à 3 (« Exceeded » levé).
- « Exceeded » restant : 8C06C5D8 et 8C06E1EC (`TBoss1Dragon`), 8C24154C `TLobbyBall_render`. Aucune
  note « Restarted … stack » : les redémarrages viennent d'ailleurs (tables de saut, docs/218 §3 pour
  8C24154C) ; aucun délai de pile jusqu'à 8 ne les lève.

## 6. Passes

`tools/phase_passes.sh` (Ghidra 12.1.2, sans `PSO_LOCAL_INPUTS`), trois passes, toutes `rc=0` :

| Passe | md5 de `symbols/` (hors coverage-history) | Contradictions | Export |
|---|---|---:|---|
| 1 | `154d8e299da4940850f1ea44686ed0d6` | 0 | 20 031 décompilées, 0 échec |
| 2 | `78e7586a9cec38aaf3c6321e80c0b209` | 0 | 20 031, 0 échec |
| 3 | `78e7586a9cec38aaf3c6321e80c0b209` | 0 | 20 031, 0 échec |

- Point fixe aux passes 2 et 3. La passe 1 diffère par `signatures.csv` et
  `analysis-signatures.csv` (ligne d'`atcom_cmd_answer`, sites d'appel de 8C3DE7AE), écrits un tour
  après la nouvelle fonction.
- Contrôles verts à chaque passe : `function_bounds`, `jump_tables`, `data_writes`, `volatile_vars`,
  `deadcode_delays` (37 lignes), `gen_types`, `check_types`, `gen_sources`, `check_bodies`.
- Preuves : 1 380 fichiers, 0 échec, 0 erreur.
- Journal d'export : `per-function delays: 27 {stack=3}, 5 {stack=4}, 1 {stack=5}, 4 {stack=6}`.
- Transitoires de la passe 1, disparus ensuite : 8C3511D4 `sdPstmSetFxCh` (`uVar6 = 0x7f` lu
  `0xffffff81` ; r6 jamais écrit, troisième argument de `sdSysErrTrap`) et 8C06B42C. 8C06B42C revient
  à la passe 3 : c'est l'oscillation TBoss1Dragon connue.
- `symbols/coverage-history.csv` rendu par `phase_passes.sh` (inchangé).

## 7. Points à vérifier

- **Seuil des motifs** : `avertissement` garde des fonctions au C identique, pour lever « Exceeded »
  (19 sur 22) et « Heritage » (23 sur 32). À retirer du CSV si l'on ne veut que des C changés.
- **Délais 4 à 6** : 10 lignes. Le C est identique ou plus juste (8C21EE34) ; le choix est le plus petit
  délai qui lève l'avertissement.
- **`atcom_cmd_answer`** : le `bra` vers la fonction suivante est lu comme un saut (§3).
- **8C3511D4 `sdPstmSetFxCh`** : `uVar6` (r6 jamais écrit) a oscillé à la passe 1 (§6), hors de mes
  changements. À surveiller.
- **8C06B42C** : l'oscillation connue est dans l'état « `(undefined4 *)` » à la passe 3.
- **Renommage `sdk_text_varN`** : non fait (essai écarté, §4).

## 8. Auto-contrôle

- Types de retour : `rettypes.py` HEAD contre passe 3 : 20 030 → 20 031 fonctions, 0 changé, 0 recul.
- Tirage de 20 fonctions parmi les 45 changées (`random.seed(2026)`), relues contre HEAD :
  8C0324B0, 8C06B42C, 8C06DC74, 8C08C854, 8C08CB14, 8C08EE40, 8C0E8A24, 8C1DEA9C, 8C3797E4,
  8C37980A, 8C39B294, 8C3A1C18, 8C3A8D14, 8C3AC364, 8C3AEDE0, 8C3B041C, 8C3B07E4, 8C3B1068,
  8C3B3F90, 8C3DE534.
  - 11 au C identique (seuls des avertissements partent) : conforme au motif `avertissement`.
  - 6 plus justes, déjà relues en §2 (8C0324B0, 8C06DC74, 8C0E8A24, 8C3B041C, 8C3B07E4, 8C3B3F90).
  - 8C3797E4, 8C37980A : `DAT_8c379834 = in_r0;` sans « Read-only » ni « overlap » (§4).
  - 8C3DE534 : cas `'A'` réduit à `atcom_cmd_answer(); return;` (§3).
  - 8C06B42C : oscillation connue, pas un recul.
  - Aucun recul.

## 9. Écarts aux consignes

- Aucun écart sur les interdits. Essais sur une copie du projet Ghidra du dépôt principal, dans le
  brouillon ; rien écrit dans `tools/external` ; rien téléchargé.
- `build/disc/disc-image.bin` a été produit dans le worktree par `tools/decode_disc_image.py` (fichier
  ignoré par git) pour un essai de `memory_map.py`.
- `README.md`, `build/decomp` et `build/src` sont régénérés par les passes (à intégrer ou non par
  l'agent principal).
