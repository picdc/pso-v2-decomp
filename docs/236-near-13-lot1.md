# 236 — Lot 1 (phase 132) : P8.2960 sur les `near` du jeu

_Chantier de `specs/131-near-13/`, US1. Sous-agent du lot 1, worktree `phase132-1`. 32 fichiers, 40 `near`
(tous les fichiers à `// near` de `tests/mwshc/units/`, sauf `TObjEneBalClawClaw.cpp` et `TObjEneNanoDrago.cpp`).
2026-12-09._

## Bilan

- **Aucune fonction gagnée.** Les 40 `near` gardent leur écart. Aucun pragma posé sur la fonction suivante ne
  fait baisser un écart ; aucun n'est donc à traduire en source ordinaire.
- **P8.2960 ne vaut que pour quelques fonctions (P8.3020).** Sur 40 `near`, 36 sont optimisées avec l'état des
  pragmas de **leur propre** définition ; la zone sur la suivante ne change rien. 4 seulement sont « différées »
  (code produit à la lecture de la définition suivante, comme 8C120550) : 8C043774 (constructeur de `TObjAction`),
  8C01E920 (premier constructeur de `TObjPlayerBase`), 8C21F124 (constructeur de `TObjPlayerEnding`), 8C1ED4DC
  (`sub6x33_handler`). Sur ~810 fonctions `@addr` balayées dans 30 fichiers, 3 seulement sont différées (8C120550, 8C1EC764, 8C1ED718).
- **Critère partiel** : un premier constructeur de classe peut être différé ; un autre constructeur de la même classe
  défini avant lui lève le report (prouvé par essai sur `TObjPlayerEnding`, `TObjAction`, `TObjNpcBase`, et par
  l'ordre des trois constructeurs de `TObjPlayerBase`). Les fonctions ordinaires différées construisent toutes un
  objet local dont le type a un constructeur (`TechTargets`, `G_CastTechnique_6x47`, `G_PhotonBlastStart_6x49`).
  Six premiers constructeurs ne sont pas différés : critère complet non trouvé.
- **Retraits de pragmas** (tâche 1) : la phase 127 a retiré trois zones `opt_common_subs` ; une seule précédait une
  `near` (8C120550, gagnée en phase 131). Aucune zone `opt_*` retirée depuis. Les zones `auto_inline` retirées en
  phase 128 ne touchent aucune `near` (8C206E48 remesurée avec la sienne : 114, inchangé).
- **P8.326 relu** (tâche 2) : les deux correspondances (8C17BAE0, 8C095BD4) viennent bien du pragma posé sur la
  fonction elle-même (P8.3021). Sur la suivante : rien.
- **Contre-essai d'ordre** (tâche 4) : une fonction vide insérée après la `near` ne change rien (40/40). La `near`
  déplacée en fin de fichier change dans 8 cas, par l'inlining automatique des fonctions définies après elle
  (P8.1001), pas par P8.2960 (P8.3023).
- **Piste nouvelle** : 8C129310 (constructeur de `TContainerAncient01`, 41) passe à 25 sous `#pragma
  opt_dead_assignments off` posé sur lui-même ; la copie de `pos` prend alors l'ordre de l'image (P8.3022). Pas de
  forme ordinaire trouvée (6 essais).
- **Fichiers** : une ligne « Phase 132 » sous chaque `near` (40) ; en-tête de 8C0258B0 complété par sa mesure
  (32 octets). `docs/45-codegen-patterns.md` : P8.3020 à P8.3023, lignes « Phase 132 » à P8.326, P8.2680 et
  P8.2960, quatre lignes d'index.

## Méthode

- Scripts dans `../scratch/p132/lot1/` :
  - `nr.py` : mesure toutes les `near` d'un fichier d'un coup (`@addr` inséré devant chacune ; les `near` empilées
    de `TObjPlayer_8C01E5C0.cpp` visent les définitions successives) ; mesure de `tools/mw_compare.py`.
  - `zone.py FICHIER ADDR next|self [--inl]` : diagnostic. Chaque pragma, entre `#pragma push` et `#pragma pop`,
    posé soit sur la définition suivante (`next`), soit sur la `near` seule (`self`). 15 pragmas d'optimisation
    (`opt_common_subs`, `opt_propagation`, `opt_dead_code`, `opt_lifetimes`, `opt_loop_invariants`,
    `opt_strength_reduction`, `opt_dead_assignments`, `peephole`, `scheduling`, `opt_unroll_loops` off,
    `global_optimizer off`, `optimize_for_size on`, `optimization_level 1/2/3`) ; avec `--inl`, 7 d'inlining
    (`auto_inline off/on`, `dont_inline on`, `inline_depth(1/2/4/8)`).
  - `order.py FICHIER ADDR` : fonction vide `extern "C"` insérée après la `near` ; la même entourée de
    `global_optimizer off` ; `global_optimizer off` sur la `near` avec la fonction vide après ; `near` déplacée en fin
    de fichier.
  - `scan.py FICHIER` : pour chaque `@addr`, `global_optimizer off` sur la suivante puis sur elle-même ; classe D
    (différée), I (immédiate), ? (insensible).
  - `run_all.sh`, `run_order.sh`, `run_scan.sh` (boucles), `table.csv` (résultats par `near`), `addline.py`
    (lignes « Phase 132 »), `autocontrole.py`, `tryv.py`.
- Journaux : `zone_next.log`, `zone_self.log`, `zone_next_inl.log`, `order.log`, `scan1.log`, `scan2.log`.

## Tâche 1 : zones de pragma retirées et fonction placée avant

Relevé par `git log -p -G'#pragma'` sur `tests/` (toutes phases), détaillé à partir de la phase 127.

| Phase (commit) | Fichier | Zone retirée | Fonction juste avant la zone | Statut au retrait | Remesure |
|---|---|---|---|---|---|
| 127 (`51edf8e4`) | `TObjNpcBase.cpp` | `opt_common_subs off` autour de `run_task` 8C12073C | constructeur 8C120550 | `near` (10) | MATCH en phase 131 (P8.2960) ; différé (P8.3020) |
| 127 | `TWindowSubTechnique.cpp` | `opt_common_subs off` autour de `show_technique_info` 8C1A9044 | `run_task` 8C1A8D94 | `@addr` | rien à remesurer |
| 127 | `TWindowSubTechnique.cpp` | `opt_common_subs off` autour de `add_tech_item` 8C1A92FC | `fill_list` 8C1A928C | `@addr` | rien à remesurer |
| 128 (`6428e8ee`) | `gap_8C206CE0.cpp` | `auto_inline off` en tête de fichier | (tout le fichier, dont 8C206E48) | `near` (114) | remise en brouillon : 114, inchangé |
| 128 | `TNpcPlayer.cpp` | `auto_inline off` + `inline_depth(4)` après `npc_target_list_quicksort` | `npc_target_list_quicksort` | `@addr` | les deux `near` du fichier sont avant : hors zone |
| 128 | `TObjEneRe7Berura.cpp` | `auto_inline off` autour de 8C0D22E4 | `berura_punch_node_matrices_build` 8C0D228C | `@addr` | 8C0D1594 hors zone |
| 128 | 9 autres fichiers | zones `auto_inline` / `inline_depth` | — | aucun `near` voisin | — |
| 129 à 131 | — | aucune zone `opt_*` retirée | — | — | — |

Avant la phase 121 : `TWindowShortListCtrl.cpp` (phase 106, `e496d356`), zone `opt_common_subs` autour de
`run_task` 8C2403FC, alors `near`, prouvée dans le même commit.

Seule 8C120550 était une `near` placée avant une zone `opt_*` retirée. Ses formes écartées des phases 121 à 127
ont été reprises en phase 131 (gain). Aucune autre `near` n'est concernée.

## Tâche 2 : correspondances de P8.326 relues

Les deux fonctions sont prouvées depuis la phase 105. Leurs anciennes formes ont été remises en `near` en
brouillon (`scratch-1/puA`, `puB`, `clA`, `clB`).

| Adresse | Forme | Base | Pragma sur elle-même | Pragma sur la suivante |
|---|---|---:|---|---|
| 8C17BAE0 `TItemProUnit::update_equipped` | d'avant la phase 105 (`OwnerSpeed *s = &owner->speed;`) | 5 | `opt_common_subs off` MATCH ; `global_optimizer off` MATCH ; `optimization_level 2` MATCH | 5 pour les 15 pragmas (`on_unequip`) |
| 8C17BAE0 | `s` déclaré puis affecté | 5 | mêmes MATCH | 5 |
| 8C095BD4 `TObjEneMe1CanadinLeader::can_attack_target` | d'avant la phase 105 (`n = member_count`) | 24 | `opt_propagation off` 17 ; `opt_loop_invariants off` 22 | 24 pour les 15 |
| 8C095BD4 | borne `member_count` dans le `for` | 24 | `opt_propagation off` **MATCH** | 24 pour les 15 |

Lecture : ces deux fonctions ne sont pas différées. Le diagnostic de P8.326 visait la bonne fonction ; il reste un
indice de passe, pas une forme. 8C17BAE0 est prouvée avec une lecture morte `(void)f` (P8.2240) ; la piste
`opt_common_subs` pourrait la remplacer par une forme ordinaire (hors de mon lot : fichier sans `near`).

## Tâche 3 : pragmas sur la fonction suivante, par `near`

« Différée » : la zone sur la suivante change le code de la `near`. Colonnes « meilleur » : écart le plus bas obtenu
parmi les pragmas qui changent quelque chose (— : aucun ne change rien). « Fin » : `near` déplacée en fin de fichier.

| Adresse | Fonction | Écart | Différée | Meilleur sur la suivante (22 pragmas) | Meilleur sur elle-même (15) | Vide après | Fin |
|---|---|---:|---|---|---|---:|---:|
| 8C206E48 | `word_filter_apply` | 114 | non | — | `opt_lifetimes` 233 | 114 | 114 |
| 8C1001B8 | `slime_anim_set` | 35 | non | — | `opt_common_subs` 78 | 35 | 35 |
| 8C19547C | `sub6x60_handler` | 3 | non | — | `global_optimizer` 141 | 3 | 3 |
| 8C1B4E78 | `TBoss4Type1::add_radar_markers` | 46 | non | — | `opt_propagation` 139 | 46 | 46 |
| 8C09C04C | `chara_proportion_blend_vertices` | 35 | non | — | `opt_loop_invariants` 557 | 35 | erreur |
| 8C129310 | ctor `TContainerAncient01` | 41 | non | — | **`opt_dead_assignments` 25** | 41 | 512 |
| 8C121E6C | `fog_entry_animate` | 58 | non | — | `opt_propagation` 271 | 58 | 58 |
| 8C10ECC4 | `npc_ctrl_update_low_hp_flags` | 6 | non | — | `optimization_level 1` 261 | 6 | 6 |
| 8C10DB58 | `TNpcPlayer_choose_attack` | 6 | non | — | `opt_common_subs` 372 | 6 | erreur |
| 8C043774 | ctor `TObjAction` | 14 | **oui** | `optimization_level 3` 39 | `optimization_level 1` 379 | 14 | 14 |
| 8C0475C4 | `TObjAction::reset_all_status` | 4 | non | — | `optimization_level 3` 17 | 4 | 4 |
| 8C140734 | `TObjCMLoadPlDataReq::state_request_textures` | 5 | non | — | `global_optimizer` 356 | 5 | 431 |
| 8C196CA4 | `TObjCMSprCharSelBG_draw_polygon` | 505 | non | — | `opt_lifetimes` 510 | 505 | 505 |
| 8C21BE48 | ctor `TObjDFHorming` | 51 | non | — | `opt_common_subs` 432 | 51 | 51 |
| 8C0CE0CC | `TObjEneDubchik_load_assets` | 5 | non | — | `opt_lifetimes` 12 | 5 | 5 |
| 8C0D46F4 | `TObjEneMe3Shinowa_load_assets` | 6 | non | — | `opt_lifetimes` 69 | 6 | 671 |
| 8C05F2A0 | `TObjEneRe2Flower_EffSmoke::run_task` | 64 | non | — | `opt_common_subs` 355 | 64 | 64 |
| 8C0D1594 | `TObjEneRe7Berura_load_assets` | 740 | non | — | `opt_propagation` 376 (rejeté : décalage, cf. docs/235) | 740 | 813 |
| 8C01E920 | ctor 1 `TObjPlayerBase` | 28 | **oui** | `opt_loop_invariants` 38 | `optimization_level 1` 1 266 | 28 | 28 |
| 8C01EF50 | ctor 2 `TObjPlayerBase` | 28 | non | — | `global_optimizer` 942 | 28 | 28 |
| 8C01F4F0 | ctor 3 `TObjPlayerBase` | 28 | non | — | `global_optimizer` 843 | 28 | 28 |
| 8C0258B0 | `player_motion_root_step_velocity` | 32 | non | — | `opt_lifetimes` 72 | 32 | 32 |
| 8C026984 | `player_data_6x70_init` | 198 | non | — | `opt_propagation` 238 | 198 | 198 |
| 8C21F124 | ctor `TObjPlayerEnding` | 6 | **oui** | `opt_dead_assignments` 15 | `optimization_level 1` 299 | 6 | 199 |
| 8C1C47C4 | `TObjRaderCol::run_task` | 18 | non | — | `optimization_level 1` 165 | 18 | 18 |
| 8C1ED4DC | `sub6x33_handler` | 19 | **oui** | `global_optimizer` 20 | `optimization_level 1` 170 | 19 | 19 |
| 8C162400 | `TODoorMachine01::render` | 52 | non | — | `opt_common_subs` 257 | 52 | 52 |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 | non | — | `global_optimizer` 690 | 5 | 5 |
| 8C168D64 | `TPhotonLine_apply_blast_to_targets` | 44 | non | — | `opt_loop_invariants` 1 104 | 44 | 96 |
| 8C02DF90 | `TProtocol::cmd_0E_handler` | 6 | non | — | `opt_common_subs` 147 | 6 | 6 |
| 8C173400 | `quest_script_create` | 15 | non | — | `opt_propagation` 101 | 15 | 15 |
| 8C105264 | `load_rel_file` | 19 | non | — | `global_optimizer` 132 | 19 | 19 |
| 8C0AF604 | `player_collect_technique_targets` | 39 | non | — | `opt_lifetimes` 45 | 39 | 39 |
| 8C215664 | `TWindowDD_WS_Func::render` | 4 | non | — | `opt_common_subs` 356 | 4 | 1 027 |
| 8C0DF510 | `TWindowFukidasi::draw_tail` | 19 | non | — | `opt_common_subs` 50 | 19 | 19 |
| 8C0E0E2C | `TWindowFukidasi::try_place_opposite_side` | 35 | non | — | `opt_propagation` 41 | 35 | 35 |
| 8C226054 | `TWindowMessageLog::scroll_to_current` | 43 | non | — | `opt_propagation` 50 | 43 | 180 |
| 8C19804C | `TWindowSubCustomEquip::place_part_triplet` | 8 | non | — | `opt_common_subs` 166 | 8 | 8 |
| 8C087E68 | `get_internet_time_beats` | 8 | non | — | `optimization_level 1` 102 | 8 | 8 |
| 8C1D5E64 | `vt8C2823C4::draw` | 4 | non | — | `opt_lifetimes` 30 | 4 | 4 |

Le détail (chaque pragma, chaque valeur) est dans `table.csv` et les journaux du brouillon.

### Fonctions différées : effets sur la suivante

- **8C043774** (14) : `opt_common_subs` 182, `opt_propagation` 311, `opt_loop_invariants` 270, `global_optimizer`
  501, `optimization_level` 1/2/3 501/501/39 ; `dont_inline on` 499. Sur elle-même : seul `optimization_level 1`
  (379).
- **8C01E920** (28) : `opt_common_subs` 1 153, `opt_propagation` 1 062, `opt_loop_invariants` 38,
  `global_optimizer` 968, `optimization_level` 968/968/1 079 ; `dont_inline on` 710, `inline_depth(1)` 1 184.
- **8C21F124** (6) : `opt_propagation` 308, `opt_dead_assignments` 15, `global_optimizer` 281,
  `optimization_level 1/2` 281. Inlining : rien.
- **8C1ED4DC** (19) : `opt_propagation` 72, `opt_dead_assignments` 32, `global_optimizer` 20,
  `optimization_level 1/2` 20 ; `dont_inline on` 115. Sur elle-même, `global_optimizer off` : 19 (insensible).
- Lecture : pour ces quatre, les diagnostics « autour de la fonction » des phases passées (docs/229 à 232) ne
  touchaient que la phase d'analyse (`optimization_level 1`). Refaits sur la bonne zone : rien de mieux que
  l'écart actuel. Les choix d'inlining (`dont_inline`, `inline_depth`) se font aussi au moment différé.

### 8C129310 : `opt_dead_assignments off` sur elle-même (41 → 25)

- Diff : le bloc `effect_pos = pos;` + `r / 2` devient celui de l'image (`mov.l @r15,r4 ; mov r4,r3 ; add #60,r4 ;
  … ; add #120,r3`, copie, puis `mova` du 2.0 et adresse des sphères après la copie) ; seuls fr0/fr1/fr2 du `fdiv`
  diffèrent. Le bloc modèle/textures se dégrade (registres r7/r14).
- Formes essayées (`scratch-1/ca_v.py`) : référence `Vec3f &e = effect_pos` 60 ; référence `const Vec3f &p = pos`
  41 ; `y` lu avant 41 ; `r` déclaré puis affecté 41 ; `r = 0.0f` d'abord 41 ; `this` copié 43.
- Lecture : la passe des affectations mortes change l'ordre de la copie (P8.3022). L'image ne remonte pas les
  littéraux dans la copie (P8.2981) : même symptôme, cause dans l'optimiseur global.

## Tâche 4 : ordre des définitions

- **Fonction vide après la `near`** : 40/40 inchangées (contre-essai de P8.2960 tenu).
- **Fonction vide entourée de `global_optimizer off`** : seules les 4 différées changent (8C043774 501, 8C01E920
  968, 8C21F124 281 ; 8C1ED4DC 19, insensible à cet optimiseur). La fonction vide prend le rôle de la suivante.
- **`global_optimizer off` sur la `near`, fonction vide après** : les 36 non différées changent (sauf 8C10ECC4,
  8C1C47C4, 8C087E68, insensibles) ; les 4 différées ne changent pas.
- **`near` déplacée en fin de fichier** : 30 inchangées ; 8 changent ; 2 ne compilent plus (8C09C04C, 8C10DB58).
  Causes vérifiées : 8C129310 appelle `init_box`, défini après lui ; 8C168D64 appelle `photon_blast_clear_slots`,
  défini après lui ; en fin de fichier l'inlining automatique les déplie (P8.1001). 8C140734 et 8C215664 sortent de
  leur zone de pragma d'inlining. 8C0D46F4, 8C0D1594, 8C21F124, 8C226054 : cause non relue. Exception à noter, mais
  ce n'est pas P8.2960 (P8.3023).

### Critère du report (P8.3020)

| Essai (diagnostic, `global_optimizer off` sauf mention) | Résultat |
|---|---|
| 8C21F124 : fonction vide `extern "C"` insérée avant | toujours différé (281 sur la suivante) |
| 8C21F124 : membre de `TObjPlayerEnding` défini avant (vide, puis non vide) | toujours différé |
| 8C21F124 : autre constructeur de `TObjPlayerEnding` défini avant | **immédiat** (281 sur elle-même, 6 sur la suivante) |
| 8C21F124 : autre constructeur défini après | différé (281 sur la suivante = l'autre constructeur) |
| 8C043774 : autre constructeur de `TObjAction` défini avant | **immédiat** (501 sur elle-même) |
| 8C120550 : autre constructeur de `TObjNpcBase` défini avant | **immédiat** (328 sur elle-même) |
| `TObjPlayerBase`, ordre 1 2 3 puis 2 1 3 | le premier placé est différé, quel qu'il soit |
| 8C21BE48, 8C129310 : `#pragma push`/`pop` ou `inline_depth(4)` devant | toujours immédiats |
| 8C1ED4DC : fonction construisant un `TechTargets` insérée avant (`dont_inline on`) | toujours différé (115) |
| Balayage `scan.py` : 774 `@addr` distinctes de 27 fichiers (`TObjAction_8C043774`, `TObjPlayerEnding`, `TObjWarpBoss_8C1E7C88`, `TObjPlayer_8C01E5C0` et un tirage de 25), plus `TObjNpcBase`, `TObjDFHorming`, `TContainerAncient01` | 251 immédiates, 521 insensibles à `global_optimizer`, 2 différées ; + 8C120550 |

Balayage : différées 8C120550 (`TObjNpcBase`), 8C1EC764 (`player_cast_technique_and_send_6x47`) et 8C1ED718
(`player_phase_photon_blast_start_and_send`) de `TObjWarpBoss_8C1E7C88.cpp`. Les deux dernières déclarent un objet
local dont le type a un constructeur (`G_CastTechnique_6x47` à tableau d'`IdEntryB`, `G_PhotonBlastStart_6x49` à
constructeur en ligne), comme `sub6x33_handler` (`TechTargets`, tableau de `TargetSlot`). Premiers constructeurs
non différés : `TObjDFJisin` 8C21BB2C, `TObjDFHorming` 8C21BE48, `TObjNpcMale` 8C11FA20, `TContainerAncient01`
8C129310, `TObjWarpBoss` 8C1E7DF8, `TAdSerialEntry` 8C1E6C64. Critère complet : non trouvé.

## Impasses

- Aucune `near` ne passe ; aucun pragma sur la suivante n'approche de l'image.
- 8C129310 : la piste `opt_dead_assignments` n'a pas de forme ordinaire (6 essais).
- Critère du report : partiel (constructeurs et objets locaux à constructeur ; exceptions).

## Points à trancher

- **8C17BAE0** (prouvée avec `(void)f`, P8.2240) : `opt_common_subs off` sur elle-même la fait passer sans la lecture
  morte. Une forme ordinaire à chercher pourrait retirer l'artifice (fichier `TItemProUnit.cpp`, hors de mon lot).
- **Zones d'inlining existantes** : pour une fonction différée, une zone `inline_depth` / `dont_inline` agit sur la
  fonction **précédente** (P8.3020). Les zones placées juste après un premier constructeur ou une fonction à objet
  local construit méritent une relecture (règle de la phase 128 : retirer seulement si l'objet reste identique).
- **Rédaction de P8.2960** : le corps du pattern reste vrai pour 8C120550 ; la ligne « Phase 132 » le restreint.
  À fondre si l'agent principal le souhaite.

## Plafonds

- Variantes écrites : 8C129310 6 ; autres 0. Aucun `permute.py`.
- Balayages de script (compilations par fonction) : 15 + 15 + 7 pragmas, 4 essais d'ordre ; au plus ~45 par `near`,
  sous 300. Balayage `scan.py` : 2 compilations par fonction balayée (diagnostic hors `near`, ~1 650 en tout).

## Contrôles

- `tools/run_proofs.sh` sur les 32 fichiers modifiés : 32 attendus, 0 échec, 0 erreur ; 1 359 fonctions identiques.
- `tools/check_proofs_symbols.py` : 0 contradiction.
- Aucune `@addr` ajoutée ni retirée ; aucun début de fonction nouveau ; `symbols/` non touché ; aucun pragma ajouté.
- Fichiers modifiés : 32 fichiers de `tests/mwshc/units/` (une ligne de commentaire par `near`, et l'en-tête de
  8C0258B0), `docs/45-codegen-patterns.md`, ce document.
- **Auto-contrôle** (graine 2026, 20 éléments tirés parmi les 160 mesures de `table.csv` — base, vide, vide sous
  `global_optimizer off`, `near` sous `global_optimizer off` — remesurés à la fin par `autocontrole.py`) :
  **20/20 conformes** (8C10ECC4 vide+go 6, 8C01F4F0 vide 28, 8C0AF604 base 39, 8C0AF604 self 811, 8C121E6C vide+go
  58, 8C0CE0CC vide 5, 8C087E68 vide 8, 8C1D5E64 self 480, 8C0E0E2C vide+go 35, 8C162400 self 449, 8C226054 vide+go
  43, 8C0E0E2C base 35, 8C105264 vide 19, 8C19804C vide+go 8, 8C168D64 base 44, 8C0D46F4 vide 6, 8C206E48 base 114,
  8C1D5E64 vide 4, 8C129310 base 41, 8C10ECC4 base 6).
