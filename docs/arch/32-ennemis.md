# 32 — Ennemis : classes, création, IA, dégâts reçus, mort

_Phase 138, lot 3 (US3). Sous-document de [30-jeu.md](30-jeu.md). Rédigé le 2026-12-11._

## Rôle

Ce document décrit les ennemis de PSO Ver.2 DC (y compris les boss et, en marge, les PNJ qui
partagent leur base). Il dit :

- quelles classes existent et comment elles héritent les unes des autres ;
- comment un ennemi naît : fichier de placement `*e.dat`, table de création par zone, fabrique,
  constructeur ;
- comment il pense : deux machines d'états (famille « contrôleur » et famille « DD ») ;
- comment il reçoit un coup, meurt, donne l'expérience et demande un objet ;
- où un patch peut s'insérer.

Hors champ : la formule de dégâts et de précision ([34-combat.md](34-combat.md)), la table de
butin et la création de l'objet tombé ([33-objets.md](33-objets.md)), le transport des
sous-commandes ([20-reseau.md](20-reseau.md)), les objets de carte et les PNJ de la ville
([35-cartes.md](35-cartes.md)).

Conventions :

- Le pointeur de vtable est en `+0x18` de l'objet (en-tête `TObject` de 0x20 octets,
  `docs/17-class-layouts.md`). Une vtable commence par deux mots nuls. Le slot *k* est au
  déplacement **8 + 4·k** de la vtable. Dans le pseudo-C Ghidra, `vtable[i]` désigne le slot
  *i − 2* : `vtable[0x5f]` est le slot 93.
- « Prouvé » veut dire : code recompilé à l'octet (`symbols/proofs.csv`). Le **nom** et le **rôle**
  restent au niveau de `symbols/` (souvent `probable`).
- Rien ici ne vient des dumps RAM patchés (`docs/84-newserv-patched-dumps.md`). Les valeurs de
  table citées sont lues dans `build/baserom.bin` (chargé en 8C000000).

## Schéma d'appel

### Naissance (chargement d'une partie, puis d'un étage)

```
map_sets_load_all_areas 8C1864D0               (tous les étages en ligne)
 └ map_load_all_enemy_set_files 8C1866A4
    ├ load_enemy_set_file 8C1868E8             (fichier "...e.dat" / "e_d.dat" / "e_c1.dat")
    └ map_enemy_sets_assign_ids 8C186B5C       (entity_id = 0x1000 + n ; index ; enfants)
area_load_enemy_assets 8C03C730                (table 8C2FA8F4[zone] : paires charger/libérer)
 └ TObjEneXxx_load_assets ...                  (modèles BML + pointeurs BattleParam)
map_d_dat_sets_create 8C09DB14 / floor_restart_sets 8C09F0E0
 └ floor_create_enemy_sets 8C09E20C            (étage courant, vague 0)
    └ enemy_set_entry_find_and_create 8C09E324
       ├ enemy_create_table_find 8C09E350      (enemy_create_tables[zone], type = base_type)
       └ CreationEntry.create(&entry.index)    (fabrique TObjEneXxx_create)
          ├ [famille contrôleur] TObjControl_ctor 8C0130AC dans tl_04, puis ctor de l'ennemi
          └ ctor : parent ctor, vtable, TObjEnemy_call_init_from_enemy_entry, modèle,
                   TObjEnemy_init_battle_params, TObjEnemy_set_drop_rt_index, phase 0 (évt 4)
    └ slot 86 restore_state(map_enemy_states + index)
vagues suivantes : map_enemy_sets_spawn_wave 8C09E638 (événements de set)
                   floor_enemy_sets_unhide 8C09E76C (quête : qop_8B_unhide_ene)
```

### Vie (chaque image)

```
Famille « contrôleur » (TObjEnemy direct, TObjEnePackBase, TObjEnemyCustom à TObjControl, TBoss4)
TObjControl_run_task 8C01312C   (tâche parente, 0x24 octets)
 ├ slot 42 is_dead ? → slot 71 on_death
 ├ slots 50, 51, 52, 47, 45, 49, 48 (statuts) ; immobilisé → cible offerte, radar, slot 37
 ├ slot 41 was_hit ? → slot 70 on_hit
 ├ slot 40 was_missed ? → slot 69 on_miss
 └ IA : slot 37 search_target, 38 has_no_target, 43 is_fleeing, 39 in_range
        → slot 66 ai_idle / 67 ai_move / 68 ai_attack
TObjXxx_run_task (slot 1 de l'ennemi, tâche fille) : switch sur la phase (+0x30A)

Famille « DD » (TObjEneDD, TObjEneDD_ST : loups, Dragon, De Rol Le, Canadine, Sinow…)
TObjXxx_run_task (slot 1)
 ├ slot 89 update (TObjEneDD_update / TObjEneDD_ST_update)
 │   ├ is_dead → on_death (rend 1) ; immobilisé (slot 90) → rend 4 ; was_hit → on_hit (rend 2)
 ├ slot 91 update_phase → slot 93 run_phase(phase, 3 puis 0)
 └ TObjEnemy_set_phase : run_phase(ancienne, 5) puis run_phase(nouvelle, 4)
```

### Coup reçu, mort, butin

```
attaquant : TObjPlayer_process_attack_hits 8C1EB5B0 (slot 78) ou attaque d'ennemi
 └ cible : slot 22 find_hit_sphere → 28 try_hit → 29 roll_hit
           slot 26 receive_player_attack / 25 receive_attack → 24 take_physical_damage
              (formule : 34-combat) → PV −, bits 0x200 (touché) / 0x800 (mort)
           slot 81 send_state_update → map_enemy_states[index] + 6x0A
image suivante : on_hit / on_death (voir plus haut)
mort : enemy_on_defeated 8C05A4F0 (famille DD) ou on_death direct (famille contrôleur)
 ├ enemy_award_experience 8C012884 → slot 15 add_exp du joueur
 ├ enemy_request_item_drop 8C1633A0 → 6x60 au chef de salle (33-objets)
 └ entity_send_set_entry_cleared 8C09EA34 → 6x76, drapeau 8 de l'entrée de set
fin : état « despawn » → TObject.flags |= 1 (destruction) → dtor → entity_list_remove
```

## 1. Hiérarchie des classes

### 1.1 Chaîne commune

Source : `symbols/class-hierarchy.csv` (règle ctor-chain, `docs/05-class-hierarchy.md`).

| vtable | Classe | Parent | ctor | dtor | Slots | Niveau |
|---|---|---|---|---|---:|---|
| 8C26CAA4 | TObject | — | 0330E4 | 03311C | 5 | probable (pso-gc) |
| 8C26C7FC | TObjBase | TObject | 01D1EC | 01D2B0 | 14 | probable |
| 8C26D6EC | TObjColli | TObjBase | 052214 | 052284 | 15 | probable |
| 8C26C7B8 | TObjMotion | TObjColli | 01C488 | 01C500 | 15 | probable |
| 8C26D23C | TObjAction | TObjMotion | 043774 | 043A3C | 86 | probable |
| 8C26C4FC | TObjEnemy | TObjAction | 012008 | 0120F4 | 89 | probable |

(Adresses de ctor et dtor abrégées : préfixe 8C.) Constructeurs complets :
8C0330E4 `TObject_ctor`, 8C01D1EC `TObjBase_ctor`, 8C052214 `TObjColli_ctor`,
8C01C488 `TObjMotion_ctor`, 8C043774 `TObjAction_ctor`, 8C012008 `TObjEnemy_ctor`.
`TObjAction` est aussi la base de `TObjPlayer` ([31-joueurs.md](31-joueurs.md)) : les slots 0 à 85
sont communs aux joueurs et aux ennemis.

8C012008 `TObjEnemy_ctor` (prouvé, `tests/mwshc/units/TObjAction_8C012008.cpp`) : appelle
`TObjAction_ctor`, installe la vtable 8C26C4FC, pose `size = 0x390`, `target_id = 0xFFFF`, remet
à zéro les champs propres, `prev_hp = amount`, puis `entity_flags |= 0x20000000` et
`motion_ctrl_flags |= 1`.

### 1.2 Familles sous `TObjEnemy`

| vtable | Classe intermédiaire | Parent | ctor | Moteur d'état | Niveau |
|---|---|---|---|---|---|
| 8C26DCDC | TObjEneDD | TObjEnemy | 8C059F1C `TObjEneDD_ctor` | slot 93 `run_phase` (virtuel pur dans DD) | probable |
| 8C26DB1C | TObjEneDD_ST | TObjEneDD | 8C05C01C `TObjEneDD_ST_ctor` | idem + cible (slots 109) | probable |
| 8C271B2C | TObjEnemyCustom | TObjEnemy | 8C0C26B8 `TObjEnemyCustom_ctor` | 8C0C285C `TObjEnemyCustom_dispatch_phase` | probable |
| 8C272D20 | TObjEnePackBase | TObjEnemy | 8C0E3A94 `TObjEnePackBase_ctor` | switch dans 8C0E3BBC `TObjEnePackBase_run_task` | probable |
| 8C26C4FC | TObjEnemy (direct) | TObjAction | — | switch dans le `run_task` de la fille | probable |

Le nom « DD » vient du nom de classe écrit par le ctor (`TObjEneDD`, chaîne 8C2FF020) ; il n'a
pas de sens connu.

### 1.3 Classes concrètes créées par les tables de zone

Liste complète lue dans `build/baserom.bin` (table 8C2FA308 `enemy_create_tables`, 18 zones ;
script et sortie : `../scratch/p138/lot3/ennemis/`). Colonne
« Enf. » : champ `flags` de la `CreationEntry`, qui est le nombre d'enfants par défaut (voir §2.4).

| Type | Zones | Fabrique | vtable | Famille | Enf. |
|---|---|---|---|---|---:|
| 0040 | 2, 16, 17 | 8C038A7C `TObjEneMoja_create` | 8C26CC8C | TObjEnemy (contrôleur) | 0 |
| 0041 | 1, 2 | 8C05041C `TObjEneLappy_create` | 8C26D564 | TObjEnemy (contrôleur) | 0 |
| 0042 | 1, 2 | 8C057F5C `TObjEneBm3FlyNest_create` | 8C26D93C | TObjEneDD | 30 |
| 0043 | 1, 2 | 8C060C88 `TObjEneBm5Wolf_create` | 8C26E120 | TObjEneDD_ST | 0 |
| 0044 | 1, 2 | 8C0E5BD0 `TObjEneBeast_create` | 8C272EB4 | TObjEnePackBase | 0 |
| 0060 | 3, 4, 16, 17 | 8C04D054 `TObjGrass_create` | 8C26D3F8 | TObjEnemy (contrôleur) | 0 |
| 0061 | 3, 4, 5 | 8C05CCD0 `TObjEneRe2Flower_create` | 8C26DE98 | TObjEneDD_ST | 0 |
| 0062 | 3, 4, 5 | 8C0C0068 `TObjEneNanoDrago_create` | 8C2719C0 | TObjEnemyCustom | 0 |
| 0063 | 3, 4, 5, 16, 17 | 8C03794C `TObjEneShark_create` | 8C26CAF8 | TObjEnePackBase | 0 |
| 0064 | 4, 5 | 8C0F7F3C `TObjEneSlime_create` | 8C2743B8 | TObjEnemy | 4 |
| 0065 | 3, 5 | 8C11ADA0 `TObjEnePanarms_create` | 8C275594 | TObjEnemy (contrôleur) | 2 |
| 0080 | 6, 7 | 8C0CE4C4 `TObjEneDubchik_create` | 8C27227C | TObjEnemyCustom | 0 |
| 0081 | 6, 7 | 8C108FD4 `TObjEneGyaranzo_create` | 8C274E0C | TObjEnemyCustom | 0 |
| 0082 | 6, 7, 16, 17 | 8C0D4B24 `TObjEneMe3ShinowaReal_create` | 8C272808 | TObjEneDD_ST | 4 |
| 0083 | 6, 7 | 8C0907D8 `TObjEneMe1Canadin_create` | 8C270A44 | TObjEneDD_ST | 0 |
| 0084 | 6, 7 | 8C0954C0 `TObjEneMe1CanadinLeader_create` | 8C270850 | TObjEneDD_ST | 8 |
| 0085 | 6, 7 | 8C1A0E64 `TOCtrlDubchik_create` | 8C27E23C | TObjEnemy | 0 |
| 00A0 | 8, 9, 16, 17 | 8C0BCFC0 `TObjEneSaver_create` | 8C271854 | TObjEnemy (contrôleur) | 0 |
| 00A1 | 8, 10 | 8C0C8EE4 `TObjEneRe4Sorcerer_create` | 8C271FB8 | TObjEneDD_ST | 2 |
| 00A2 | 9, 10 | 8C0795CC `TObjEneDarkGunner_create` | 8C26F35C | TObjEnemyCustom | 0 |
| 00A3 | 9, 10 | 8C07B950 `TObjEneDarkGunCenter_create` | 8C26F4E4 | TObjEnemy (contrôleur) | 0 |
| 00A4 | 9, 10, 16, 17 | 8C0F4BE8 `TObjEneDf2Bringer_create` | 8C273D94 | TObjEneDD_ST | 0 |
| 00A5 | 8, 10 | 8C0D1940 `TObjEneRe7Berura_create` | 8C272448 | TObjEneDD_ST | 0 |
| 00A6 | 8, 9, 10 | 8C0E68F4 `TObjEneDimedian_create` | 8C273048 | TObjEnePackBase | 0 |
| 00A7 | 8, 9, 10 | 8C125234 `TObjEneBalClawBody_create` | 8C277528 | TObjEnemyCustom | 4 |
| 00A8 | 8, 9, 10 | 8C127D2C `TObjEneBalClawClaw_create` | 8C277694 | TObjEnemyCustom (contrôleur) | 0 |
| 00C0 | 11 | 8C065EB8 `TBoss1Dragon_create` | 8C26E2E8 | TObjEneDD_ST | 0 |
| 00C1 | 12 | 8C143870 `TBoss2DeRolLe_create` | 8C279480 | TObjEneDD_ST | 19 |
| 00C2 | 13 | 8C138714 `TBoss3Volopt_create` | 8C278604 | TObjEnemyCustom | 35 |
| 00C3 | 13 | 8C13C67C `TBoss3VoloptP01_create` | 8C2788DC | TObjEnemyCustom | 0 |
| 00C4 | 13 | 8C13ACB0 `TBoss3VoloptCore_create` | 8C278770 | TObjEnemyCustom | 0 |
| 00C5 | 13 | 8C152298 `TBoss3VoloptP02_create` | 8C279E84 | TObjEnemyCustom | 0 |
| 00C6 | 13 | 8C15162C `TBoss3VoloptMonitor_create` | 8C279D18 | TObjEnemyCustom | 0 |
| 00C7 | 13 | 8C1509E0 `TBoss3VoloptHiraisin_create` | 8C279BAC | TObjEnemyCustom | 0 |
| 00C8 | 14 | 8C1AD7FC `TBoss4DarkFalz_create` | 8C27FE18 | TObjEnemy (contrôleur) | 512 |

Niveau : **analyse certaine** pour le contenu des tables (lu dans l'image ; 122/122 entrées
conformes à newserv selon `symbols/data-tables.csv`). La famille vient de
`symbols/class-hierarchy.csv` (probable). « contrôleur » : la fabrique crée d'abord un
`TObjControl` (lu dans `build/src/game/units/*.c`, §3.1). Zone 0 (ville) et zone 15 (lobby) :
PNJ (`TObjNpc*`), qui héritent aussi de `TObjEnemy` (voir [35-cartes.md](35-cartes.md)).
Zones 16 et 17 : cartes de combat (versus).

Classes créées par les ennemis eux-mêmes (pas de type dans les tables) : `TObjEneBm3Fly`
(vtable 8C26D774, mouches du nid), `TObjEneSlimeOne` (vtable 8C27424C, ctor 8C0F86B8
`TObjEneSlimeOne_ctor`), `TObjEneMe3ShinowaMirage` (8C272610), `TObjEneRe4Bit` (8C271DF0),
`TObjEnePanBARA` (8C27A9E4), `TBoss2Mine*`, `TBoss2Joint` (8C27B800), les pièces de Vol Opt,
`TBoss4Type1/2/3`, `TBoss4Uro`, `TBoss4Zako`, `TBoss4Bishi`. Effets et projectiles
(`TObjEne*_Eff*`, `TBoss1DragonEff*`) dérivent de `TObject` ou `TObjColli`, pas de `TObjEnemy`.

## 2. Construction

### 2.1 Fichiers de placement et tableau des sets

| Adresse | Nom | Rôle | Niveau | Fichier |
|---|---|---|---|---|
| 8C1864D0 | `map_sets_load_all_areas` | charge objets et ennemis de toutes les zones (partie en ligne) | prouvé ; rôle probable | `tests/mwshc/units/str_SET_8C1864D0.cpp` |
| 8C1866A4 | `map_load_all_enemy_set_files` | zones 0..15 : fichier ennemis puis ids ; avance 8C42D682 `next_enemy_entity_id` | prouvé ; probable | idem |
| 8C1868E8 | `load_enemy_set_file` | nom de carte + suffixe `e.dat` / `e_d.dat` / `e_c1.dat` ; message `NOT FOUND SET` | prouvé ; probable | idem |
| 8C186B5C | `map_enemy_sets_assign_ids` | `entity_id = 0x1000 + compteur` ; `index` ; `num_children` depuis la table si nul | prouvé ; probable | idem |
| 8C186C38 | `map_sets_load_single_area` | une seule zone (lobby, hors ligne) | prouvé ; probable | idem |
| 8C186EBC | `map_enemy_sets_load_e_dat` | copie du fichier ennemis d'une zone | prouvé ; probable | idem |

Globales (`symbols/globals.csv`) :

| Adresse | Nom | Type | Rôle | Niveau |
|---|---|---|---|---|
| 8C47F754 | `map_enemy_sets` | `MapEnemySetEntry *` | entrées de set de tous les étages, à la suite | certain |
| 8C47F7A0 | `map_enemy_set_counts` | `u32[18]` | nombre d'entrées par étage | probable |
| 8C47F810 | `map_enemy_states` | `MapEnemyState *` | état synchronisé de chaque ennemi (0xC octets) | probable |
| 8C47F818 | `map_enemy_state_count` | `u32` | nombre d'états (borne 0xB50 dans le code) | probable |
| 8C42D682 | `next_enemy_entity_id` | `s16` | prochain id libre (≥ 0x1000) | probable |
| 8C4EC698 | `set_file_buffer` | `void *` | tampon de lecture des fichiers de set | probable |

Structure `MapEnemySetEntry` (0x48 octets, `build/src/include/types.h`, d'après newserv
`EnemySetEntry` et le code) :

| Off. | Champ | Rôle | Lu par |
|---|---|---|---|
| +0x00 | `base_type` u16 | type de la table de création (0x40..0xC8) | `enemy_create_table_find` |
| +0x02 | `set_flags` u16 | bit 1 : à créer hors vague 0 ; bit 2 : créé ; bit 8 : vaincu | `floor_create_enemy_sets` |
| +0x04 | `index` u16 | indice dans `map_enemy_states` | `TObjEnemy_init_from_enemy_entry` |
| +0x06 | `num_children` u16 | nombre d'enfants (sous-ennemis) | `map_enemy_sets_assign_ids` |
| +0x08 | `floor` u16 | étage | — |
| +0x0A | `entity_id` u16 | id d'entité (0x1000 + n) | idem |
| +0x0C | `room` u16 | salle | idem |
| +0x0E | `wave_number` u16 | vague | idem, `map_enemy_sets_spawn_wave` |
| +0x14..+0x1C | position f32 ×3 | point d'apparition | `TObjEnemy_init_from_enemy_entry` |
| +0x20..+0x28 | angles u32 ×3 | orientation | idem |
| +0x2C..+0x3C | `param1..5` f32 | paramètres propres à la classe | idem → `entry_param1..5` |
| +0x40 / +0x42 | `param6` / `param7` s16 | idem | idem → `entry_param6/7` |
| +0x44 | pointeur | objet créé (0 sinon) | `floor_create_enemy_sets` |

Niveau : probable (offsets +0x10..+0x44 relus dans le code de 8C012AA8 et 8C09E20C ; les
noms viennent de newserv).

### 2.2 Table de création par zone

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C2FA308 | `enemy_create_tables` | `CreationEntry *[18]`, une table par zone | certain |
| 8C2F9A18 | `enemy_create_table_city` | zone 0 (PNJ) | certain |
| 8C2F9C68 | `enemy_create_table_forest1` | zone 1 | certain |
| 8C2FA098 | `enemy_create_table_boss1` | zone 11 | certain |
| 8C2FA188 | `enemy_create_table_unreferenced` | table que personne ne lit | probable |

`CreationEntry` (0x10 octets, `build/src/include/types.h`) : `+0 type` (u32, fin = 0xFFFF en
16 bits bas), `+4 create` (fabrique), `+8 distance` (f32, 250000 partout), `+0xC flags`
(nombre d'enfants par défaut). Le rôle de `distance` n'est pas relu (hypothèse : carré d'une
distance d'activation, 500²).

Fonctions de lecture (toutes prouvées, `tests/mwshc/units/TSetManager.cpp` et
`tests/mwshc/units/gap_8C09EA18.cpp`) :

| Adresse | Nom | Rôle |
|---|---|---|
| 8C09E350 | `enemy_create_table_find` | cherche `*(s16*)entrée` dans `enemy_create_tables[zone courante]` ; recopie l'entrée ; rend l'indice ou −1 |
| 8C09E324 | `enemy_set_entry_find_and_create` | appelle la fabrique avec `entrée + 4` ; rend l'objet ou 0 |
| 8C09EC84 | `create_table_get_flags` | rend `CreationEntry.flags` (objets si r6 = 0, ennemis si r6 = 1) |
| 8C0900BC | `enemy_create_by_type` | même recherche pour l'éditeur de groupes (mode debug) |

### 2.3 Création sur l'étage

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C09DB14 | `map_d_dat_sets_create` | création des sets de l'étage courant | prouvé ; probable |
| 8C09F0E0 | `floor_restart_sets` | recrée les sets (redémarrage d'étage) | probable |
| 8C09E20C | `floor_create_enemy_sets` | entrées sans bit 8 ni 2, `base_type ≠ 0xFFFF`, vague 0 ou bit 1 : crée, pose bit 2, recopie salle, vague, index, entrée (+0x84), puis slot 86 | prouvé ; probable |
| 8C09E638 | `map_enemy_sets_spawn_wave` | crée la vague (salle r4, vague r5) ; appelé par 8C187EEC `set_evt_op_stop` | prouvé ; probable |
| 8C09E76C | `floor_enemy_sets_unhide` | crée les ennemis cachés d'une salle et d'une vague ; appelé par 8C16EA28 `qop_8B_unhide_ene` | prouvé ; probable |
| 8C054290 | `entity_register` | id puis `entity_list_insert` ; 145 mots de l'image le citent (93 ctor, le reste des `*_create` ou `*_init`) | prouvé ; probable |
| 8C054178 | `entity_list_insert` | insertion triée par id ; incrémente `num_players` (< 0x1000), `num_enemies` (< 0x4000) ou le compte des objets | prouvé ; probable |
| 8C012A14 | `get_enemy_by_id` | recherche dichotomique dans la tranche ennemis de `entity_list` | prouvé ; probable |

Globales : 8C477D40 `entity_list` (`TObject *[396]`, trié par id), 8C478374 `num_players`,
8C478378 `num_enemies`. Plages d'id : joueurs < 0x1000, ennemis 0x1000..0x3FFF, objets ≥ 0x4000
(`get_enemy_by_id`, `TObjEnemy_send_state_update`).

### 2.4 Enfants et identifiants

`map_enemy_sets_assign_ids` réserve `1 + num_children` ids et indices d'état par entrée. Si
`num_children` vaut 0 dans le fichier, il prend `CreationEntry.flags` (30 mouches pour un nid,
4 clones de Slime, 8 Canadines pour un chef, 19 pièces pour De Rol Le, 35 pour Vol Opt, 512 pour
Dark Falz). Les enfants prennent les ids qui suivent celui du parent (8C05A410
`TObjEnemy_init_as_child`, probable). Niveau : analyse certaine pour le calcul ; le sens de
chaque nombre d'enfants est probable.

### 2.5 Fabrique et constructeur : l'exemple du loup

8C060C88 `TObjEneBm5Wolf_create` (prouvé, `tests/mwshc/object_creates.cpp`) :
`THeap_heap_alloc(obj_heap, 0x488)` puis `TObjEneBm5Wolf_ctor(this, tl_04, entrée)`.

8C060CF0 `TObjEneBm5Wolf_ctor` (prouvé, `tests/mwshc/units/TObjEneBm5Wolf.cpp`), dans l'ordre :

1. 8C05C01C `TObjEneDD_ST_ctor` ; vtable 8C26E120 ; nom et `size`.
2. 8C05A388 `TObjEnemy_call_init_from_enemy_entry` → slot 88
   8C012AA8 `TObjEnemy_init_from_enemy_entry` : id, position et `spawn_pos`, angles,
   `entry_param1..7`, salle, vague, index ; `PSOV2Encryption_init(id + game_random_seed)` sur le
   générateur propre de l'ennemi (+0x1D4). Le hasard d'un ennemi dépend donc de son id et de
   8C428B00 `game_random_seed`.
3. 8C0613A0 `TObjEneBm5Wolf_init` : `pack_group = floor(param1)` ; `param2 ≥ 1` → chef
   (`is_pack_leader`, second modèle).
4. 8C059FD0 `TObjEnemy_init_position`, 8C05B2BC `TObjEnemy_setup_collision_spheres`, motion 0.
5. 8C05BCAC `TObjEnemy_init_battle_params(this, stats[chef], attaque[chef], résist[chef])`.
6. 8C05B9C0 `entity_set_attribute_native` (attribut Native ; voir aussi `_abeast`, `_machine`,
   `_dark` juste après).
7. 8C05BC88 `TObjEnemy_set_drop_rt_index(this, 7)` (8 pour le chef).
8. Listes chaînées des loups, sphère d'attaque (`TObjColli` de 0xE4 octets), slot 104, slot 94.
9. `phase = 0` puis slot 93 `run_phase(0, 4)` (événement d'entrée).

Les autres ctor suivent le même gabarit (`docs/86-non-tobject-classes.md` pour les cas à part).

### 2.6 Paramètres de bataille (`BattleParamEntry*.dat`)

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C179728 | `battle_param_init` | alloue 0x3D80 octets ; quatre tables de 0x60 entrées ; difficulté ; chargement | prouvé ; probable |
| 8C179A10 | `battle_param_load` | `BattleParamEntry.dat` (hors ligne) ou `BattleParamEntry_on.dat` (en ligne) ; copie la tranche de la difficulté | prouvé ; probable |
| 8C179860 | `battle_param_get_stats` | `battle_param_stats + i` (entrées 0x24) | prouvé ; probable |
| 8C179874 | `battle_param_get_attack_data` | entrées 0x30 | prouvé ; probable |
| 8C179888 | `battle_param_get_resist_data` | entrées 0x20 | prouvé ; probable |
| 8C17989C | `battle_param_get_movement_data` | entrées 0x30 | prouvé ; probable |
| 8C1798BC | `battle_param_override_stats` | remplace une entrée (quête : 8C171EDC `qop_F892_get_physical_data`) | prouvé ; probable |
| 8C0121A0 | `TObjEnemy_set_battle_params` | recopie stats, attaque et résistances dans l'objet (voir §5.1) | prouvé ; probable |
| 8C05BCAC | `TObjEnemy_init_battle_params` | `set_battle_params` puis `prev_hp = PV` | prouvé ; probable |
| 8C05BCD8 | `TObjEnemy_reload_battle_params_keep_hp` | recharge en gardant PV et PT | prouvé ; probable |

Globales : 8C4EC440 `battle_params`, 8C4EC444 `battle_param_stats`, 8C4EC448
`battle_param_attacks`, 8C4EC44C `battle_param_resists`, 8C4EC450 `battle_param_movements`,
8C4EC454 `battle_param_difficulty`, 8C4EC458 `battle_param_override_index` (tous
`symbols/globals.csv`, certains ou probables).

Chaque classe a ses indices. Exemple du loup : 8C290158 `TObjEneBm5Wolf_bp_stats_ids` (u32[2] =
{2, 3} dans l'image : loup normal puis chef), 8C290160 `TObjEneBm5Wolf_bp_attack_ids`,
8C290168 `TObjEneBm5Wolf_bp_resist_ids`, 8C290170 `TObjEneBm5Wolf_bp_movement_ids`.
8C060B80 `TObjEneBm5Wolf_load_assets` les convertit en pointeurs (8C479380
`TObjEneBm5Wolf_bp_stats` etc.). Pour le Dragon : 8C30888C `TBoss1Dragon_bp_stats_ids`.

Structures (`build/src/include/types.h`, noms newserv, offsets certains) : `BattleParamStats`
(0x24 : atp, mst, evp, hp, dfp, ata, lck, esp, ranges, `level` +0x18, `exp` +0x1C, `meseta`
+0x20), `BattleParamAttack` (0x30), `BattleParamResist` (0x20 : `evp_bonus`, efr, eic, eth, elt,
edk, `dfp_bonus` +0x1C), `BattleParamMovement` (0x30).

### 2.7 Ressources par zone

8C03C730 `area_load_enemy_assets` parcourt la table de paires `{charger, libérer}` 8C2FA8F4
indexée par zone ; 8C03C758 `area_release_enemy_assets` appelle les libérations à rebours.
Exemple, zone 1 (Forêt 1) : 8C1083A0 `enemy_common_load_assets`, 8C059EB8 `attack_probe_create`,
`TObjEneLappy_load_assets`, `TObjEneBm3FlyNest_load_assets`, 8C060B80
`TObjEneBm5Wolf_load_assets`, `TObjEneBeast_load_assets`, 8C0871E0 `enemy_lookat_camera_init`.
Les tables de toutes les zones sont dans le brouillon (`create_tables.txt`). Niveau : analyse
certaine (table lue dans l'image) ; noms probables.

## 3. IA et machines d'états

### 3.1 Famille « contrôleur » : `TObjControl`

La fabrique crée un `TObjControl` (0x24 octets, vtable 8C26C4E0, `tl_04` pour parent), puis
l'ennemi comme **fils** de ce contrôleur (8C0E5BD0 `TObjEneBeast_create`, 8C0C0068
`TObjEneNanoDrago_create`, lus dans `build/src/game/units/`). Le contrôleur décide ; l'ennemi
exécute.

8C01312C `TObjControl_run_task` (prouvé, `tests/mwshc/units/TObjAction_8C012008.cpp`) sur son
fils `down` :

| Ordre | Test (slot) | Action (slot) |
|---|---|---|
| 1 | pas de fils | `flags |= 1` (se détruit) |
| 2 | mode édition (8C03D67C `is_edit_mode`) | rien |
| 3 | 42 `is_dead` | 71 `on_death`, fin |
| 4 | 50, 51 (statuts d'attaque et défense), 52 `check_status_immunity` | si immunité : rien |
| 5 | 47, puis 45 / 49 / 48 (paralysie, choc, gel) | immobilisé : cible offerte (`LockOn_offer_object_as_target`), radar, slot 37, `flags |= 8`, fin |
| 6 | 41 `was_hit` | 70 `on_hit` |
| 7 | 40 `was_missed` | 69 `on_miss` |
| 8 | bits 0x600000 de `entity_flags` | pas d'IA |
| 9 | manette (`pad_state` +0x338) présente | stick ≤ 0,1 → 66 ; stick > 0,1 → 67 ; bouton 4 → 68 |
| 10 | sinon (autonome) | 37 `search_target` ; 38 vrai → 66 `ai_idle` ; 43 `is_fleeing` → 67 ; 39 vrai → 68 `ai_attack` ; sinon 67 `ai_move` |

Les slots 66..68 posent en général la phase demandée ; le `run_task` de l'ennemi (slot 1) fait
un `switch` sur `phase` (+0x30A). Exemples prouvés : 8C0E3BBC `TObjEnePackBase_run_task`
(phases 0..9), 8C0C2770 `TObjEnemyCustom_run_task` (phase demandée +0x390, état d'IA +0x398,
puis 8C0C285C `TObjEnemyCustom_dispatch_phase`).

Numérotation de `TObjEnemyCustom` (`docs/79-enemy-states.md`) : 0 repos, 1 poursuite, 2 attaque,
3 attente, 4 recul, **5 mort**, 7 apparition (invincible), 8 retour au point d'apparition.
8C0C28F4 `TObjEnemyCustom_ai_idle` pose `requested_phase = 0` ; 8C0C2D90
`TObjEnemyCustom_on_death` pose 5 et le bit 1 de `custom_flags` (fige l'IA).

### 3.2 Famille « DD » : `run_phase`

Pas de contrôleur. Le `run_task` (slot 1) de la classe appelle les slots 89 et 91.

| Adresse | Nom | Slot | Rôle | Niveau |
|---|---|---|---|---|
| 8C05A088 | `TObjEneDD_update` | 89 | is_dead → on_death (1) ; statuts 50/51/47 ; slot 90 immobilisé (4) ; was_hit → on_hit (2) ; sinon 0 | prouvé ; probable |
| 8C05CB60 | `TObjEneDD_ST_update` | 89 | idem, oublie d'abord une cible joueur disparue | prouvé ; probable |
| 8C05A13C | `TObjEneDD_update_immobilizing_status` | 90 | slot 45 ∣ 49 ∣ 48 | prouvé ; probable |
| 8C05A188 | `TObjEneDD_update_phase` | 91 | si pas de changement (slot 92) : `run_phase(phase, 3)` ; puis `run_phase(phase, 0)` ; mémorise la phase | prouvé ; probable |
| 8C05A1E4 | `TObjEneDD_is_phase_change_pending` | 92 | `requested_phase (+0x390) ≠ phase` | prouvé ; probable |
| — | slot 93 `run_phase(phase, évt)` | 93 | 0 dans la vtable de `TObjEneDD` ; chaque classe le définit | analyse certaine |
| 8C05A200 | `TObjEnemy_set_phase` | — | `run_phase(ancienne, 5)`, `run_phase(nouvelle, 4)`, `phase = nouvelle` ; 157 appelants | prouvé ; probable |
| 8C05A240 | `TObjEnemy_save_prev_phase` | — | `+0x390 = phase` | prouvé ; probable |

Événements de `run_phase` : **4** entrée, **0** chaque image, **3** image où la phase n'a pas
changé (souvent : test de fin d'état), **5** sortie. Lu dans 8C064930
`TObjEneBm5Wolf_state_dying` (cas 0, 3, 4, 5).

Exemple : 8C0611A8 `TObjEneBm5Wolf_run_task` (prouvé) appelle le slot 89 ; s'il rend 4
(immobilisé) il ne fait avancer que certaines phases ; sinon il gère le minuteur de mort du chef
puis appelle le slot 91. 8C061868 `TObjEneBm5Wolf_run_phase` est un `switch` de 18 cas (table de
saut 8C061888, `symbols/jump-tables.csv`) : 0 `state_start` … 0xF `state_flinch`, 0x10
`state_dying`, 0x11 `state_despawn`. 8C0612F4 `TObjEneBm5Wolf_on_hit` demande la phase 0xF ;
8C0612D0 `TObjEneBm5Wolf_on_death` demande 0x10.

Les noms des états de chaque classe sont dans `symbols/analysis-names.csv` (préfixe
`Classe_state_`) ; règles de nommage et impasses dans `docs/79-enemy-states.md` et
`docs/94-states-roles.md`.

### 3.3 Recherche de cible (DD_ST)

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C05C2D4 | `TObjEneDD_ST_find_target` | slot 109 (défaut) | prouvé ; probable |
| 8C05C3D8 | `TObjEneDD_ST_find_nearest_player_target` | joueur visible le plus proche | prouvé ; probable |
| 8C05C334 | `TObjEneDD_ST_find_nearest_target` | joueur ou ennemi (confusion : slot 105) | prouvé ; probable |
| 8C05C438 | `TObjEneDD_ST_check_target_or_retarget` | recherche toutes les `retarget_interval` images | prouvé ; probable |
| 8C05C54C | `TObjEneDD_ST_check_target_visible` | ligne de vue périodique | prouvé ; probable |

Champs : `attack_target_id` +0x3A8, `target_entity` +0x3AC, `target_point` +0x3B0, `target_dir`
+0x3BC, `target_distance` +0x3C8, compteurs +0x3CC..+0x3D8 (`symbols/class-fields.csv`).

## 4. Table des slots de la vtable ennemie

Vtable 8C26C4FC (TObjEnemy, 89 slots, lue dans l'image). Colonne « Impl. de base » : fonction
installée dans cette vtable. Les noms de slot viennent de `symbols/slot-names.csv` (probable).
Déplacement = 8 + 4·slot.

| Slot | Dépl. | Nom du slot | Impl. de base |
|---:|---|---|---|
| 0 | 0x008 | dtor | 8C0120F4 `TObjEnemy_dtor` |
| 1 | 0x00C | run_task | 8C0111C4 `TObject_run_task` (vide) |
| 2 | 0x010 | render | 8C0111C8 `TObject_render` |
| 3 | 0x014 | render_shadows | 8C0111CC `TObject_render_shadows` |
| 5 | 0x01C | set_state | 8C0104FC `TObjBase_set_state` |
| 6 | 0x020 | init_from_set_entry | 8C01D694 `TObjBase_init_from_set_entry` |
| 7 | 0x024 | reset | 8C043A80 `TObjAction_reset` |
| 13 | 0x03C | get_name | 8C013448 `TObjEnemy_get_name` (nom par `drop_rt_index`) |
| 15 | 0x044 | add_exp | 8C04AC84 `TObjAction_add_exp` |
| 17 | 0x04C | get_level | 8C013468 `TObjAction_get_level` |
| 18 | 0x050 | snap_to_floor | 8C043BDC `TObjAction_snap_to_floor` |
| 20 | 0x058 | is_my_update_frame | 8C04A850 `TObjAction_is_my_update_frame` |
| 22 | 0x060 | find_hit_sphere | 8C046260 `TObjAction_find_hit_sphere` |
| 23 | 0x064 | roll_hit_from_point | 8C04686C `TObjAction_roll_hit_from_point` |
| 24 | 0x068 | take_physical_damage | 8C0477B8 `TObjAction_take_physical_damage` |
| 25 | 0x06C | receive_attack | 8C047E80 `TObjAction_receive_attack` |
| 26 | 0x070 | receive_player_attack | 8C048F80 `TObjAction_receive_player_attack` |
| 27 | 0x074 | apply_knockback | 8C047DAC `TObjAction_apply_knockback` |
| 28 | 0x078 | try_hit | 8C046460 `TObjAction_try_hit` |
| 29 | 0x07C | roll_hit | 8C04649C `TObjAction_roll_hit` |
| 31 | 0x084 | show_miss_text | 8C046578 `TObjAction_show_miss_text` |
| 32 | 0x088 | show_damage_number | 8C0465FC `TObjAction_show_damage_number` |
| 37 | 0x09C | search_target | 8C013434 `TObjAction_search_target` (vide) |
| 38 | 0x0A0 | has_no_target | 8C0133F8 `TObjAction_has_no_target` |
| 39 | 0x0A4 | is_target_in_attack_range | 8C04555C `TObjAction_is_target_in_attack_range` |
| 40 | 0x0A8 | was_missed | 8C013418 `TObjAction_was_missed` (bit 0x100) |
| 41 | 0x0AC | was_hit | 8C013428 `TObjAction_was_hit` (bit 0x200) |
| 42 | 0x0B0 | is_dead | 8C01343C `TObjAction_is_dead` (bit 0x800) |
| 43 | 0x0B4 | is_fleeing | 8C0133EC `TObjAction_is_fleeing` (bit 0x1000) |
| 44..49 | 0x0B8..0x0CC | update_poison … update_shock | 8C045908 `TObjAction_update_poison` … 8C045DE8 `TObjAction_update_shock` |
| 50 / 51 | 0x0D0 / 0x0D4 | update_attack_status / update_defense_status | 8C045EE8 `TObjAction_update_attack_status`, 8C0460C8 `TObjAction_update_defense_status` |
| 52 | 0x0D8 | check_status_immunity | 8C0457E0 `TObjAction_check_status_immunity` |
| 53..58 | 0x0DC..0x0F0 | inflict_poison … inflict_shock | 8C046A14 `TObjAction_inflict_poison` … 8C046F74 `TObjAction_inflict_shock` |
| 59 | 0x0F4 | clear_status_effects | 8C0470C8 `TObjAction_clear_status_effects` |
| 60 / 61 | 0x0F8 / 0x0FC | apply_attack_status / apply_defense_status | 8C047288 `TObjAction_apply_attack_status`, 8C0473EC `TObjAction_apply_defense_status` |
| 65 | 0x10C | inflict_stun | 8C047794 `TObjAction_inflict_stun` |
| 66 | 0x110 | ai_idle | 8C013408 `TObjAction_ai_idle` (vide) |
| 67 | 0x114 | ai_move | 8C01340C `TObjAction_ai_move` (vide) |
| 68 | 0x118 | ai_attack | 8C013410 `TObjAction_ai_attack` (vide) |
| 69 | 0x11C | on_miss | 8C013414 `TObjAction_on_miss` (vide) |
| 70 | 0x120 | on_hit | 8C013424 `TObjAction_on_hit` (vide) |
| 71 | 0x124 | on_death | 8C013438 `TObjAction_on_death` (vide) |
| 72 | 0x128 | revive | 8C013478 `TObjAction_revive` |
| 76 | 0x138 | get_node_point | 8C0134B8 `TObjAction_get_node_point` |
| 81 | 0x14C | send_state_update | 8C012CFC `TObjEnemy_send_state_update` |
| 86 | 0x160 | restore_state | 8C012B88 `TObjEnemy_restore_state` |
| 87 | 0x164 | apply_saved_state | 8C012B98 `TObjEnemy_apply_saved_state` |
| 88 | 0x168 | init_from_enemy_entry | 8C012AA8 `TObjEnemy_init_from_enemy_entry` |

Slots propres à `TObjEneDD` (vtable 8C26DCDC) : 89 `update`, 90, 91 `update_phase`, 92, 93
`run_phase`, 94 `update_collision_spheres`, 95 `update_collisions` (8C05B4C8
`TObjEneDD_update_collisions`), 97 `set_invincible` (8C05BA10 `TObjEneDD_set_invincible`), 98
`clear_invincible`, 99 / 100 sphères actives ou non, 101 `make_untargetable` (8C05BB18
`TObjEneDD_make_untargetable`), 102 `make_targetable` (8C05BB54 `TObjEneDD_make_targetable`),
103 / 104 sphères en l'air ou au sol, 105 `is_confused`, 106 `add_radar_marker` (8C05BE18
`TObjEneDD_add_radar_marker`), 107 `update_floor`, 108 `land_on_floor`. `TObjEneDD_ST`
(8C26DB1C) ajoute 109 `find_target`. Les classes concrètes de la famille DD ont 111 à 124 slots
(110 et 111 : mode édition chez le loup).

Slots propres à `TObjEnePackBase` (8C272D20, 99 slots) : 89 `update_appear`, 90
`update_vanish`, 91 `update_attack_trace`, 92 `spawn_death_effect`, 93..97 sons (déplacement,
attaque, coup reçu, mort, fuite), 98 `update_edit_mode`. Ils sont tenus par les fonctions
8C0E3D40 `TObjEnePackBase_update_appear` à 8C0E3D4C `TObjEnePackBase_update_edit_mode`.

### 4.1 Remplacer une méthode d'un ennemi précis

1. Trouver la vtable de la classe (§1.3 ou `symbols/vtables.csv`). Chaque classe a **sa
   propre copie complète** de la vtable : changer une entrée ne touche que cette classe (et
   aucune fille, car les filles ont leur copie).
2. Calculer l'adresse de l'entrée : `vtable + 8 + 4·slot`. Exemple : `on_hit` (slot 70) du loup =
   8C26E120 + 0x120 = 8C26E240 ; il contient 8C0612F4 `TObjEneBm5Wolf_on_hit`.
3. Écrire l'adresse de la nouvelle fonction. Convention mwshc : `this` en r4, arguments en r5..r7
   (flottants en fr4..), retour en r0 ou fr0 (voir 40-patch-sh4).
4. Pour tous les ennemis d'une même base, patcher le **corps** de l'implémentation de base
   (ex. 8C012AA8 `TObjEnemy_init_from_enemy_entry` est partagée par plus de 100 vtables), ou
   chaque vtable qui la cite (liste « Virtual method of » en tête de la fonction dans
   `build/src/game/units/TObjAction_8C012008.c`).

Vérification : relire la vtable avec `struct.unpack` sur `build/baserom.bin` (décalage =
adresse − 8C000000) avant et après.

## 5. Combat côté ennemi : statistiques, dégâts reçus, statuts

### 5.1 Champs de bataille (dans `TObjAction`)

Source : `symbols/class-fields.csv`. Les noms sont probables ; les offsets sont lus dans le code
de 8C0121A0 `TObjEnemy_set_battle_params`.

| Off. | Champ | Rempli par `set_battle_params` |
|---|---|---|
| +0x034 | `entity_flags` (game_flags) | — (bits plus bas) |
| +0x184 | `stats` | pointeur `BattleParamStats` |
| +0x198 | `max_hp` | `stats.hp + stats.level` (tronqué à 16 bits) |
| +0x19A | `max_tp` | `stats.mst + stats.level`, ou 0 si attribut machine (bit 4 de +0x2BC) |
| +0x1A2 / +0x1AA | `base_atp` / `cur_atp` | `stats.atp + attaque.min_atp` (+ multiplicateur d'attaque) |
| +0x1A4 / +0x1AC | `base_atp_range` / `cur_atp_range` | `attaque.max_atp − attaque.min_atp` |
| +0x1A6 / +0x1AE | `base_evp` / `cur_evp` | `résist.evp_bonus + stats.evp` |
| +0x1A8 / +0x1B0 | `base_dfp` / `cur_dfp` | `stats.dfp + résist.dfp_bonus` (+ multiplicateur de défense) |
| +0x1B2 | `cur_ata` | `stats.ata + attaque.min_ata` |
| +0x1B4 | `cur_lck` | `stats.lck` |
| +0x1CA..+0x1D2 | `efr`, `eth`, `eic`, `edk`, `elt` | résistances |
| +0x1B6 | `killer_entity_id` | — (dernier coup) |
| +0x2BC | `attribute_flags` | 1 Native, 2 A.Beast, 4 Machine, 8 Dark (`entity_set_attribute_*`) |
| +0x306 | `local_attacker_id` | — (joueur local qui a frappé) |
| +0x30A | `phase` | — |
| +0x330 | `amount` (PV courants) | `max_hp` |
| +0x334 | `target` | — |
| +0x33C / +0x340 | `bp_attack` / `bp_resist` | pointeurs |

Champs propres à `TObjEnemy` (+0x350..+0x38C) : `variant`, `target_id`, `idle_wait_frames`,
`phase_timer`, `prev_hp` (+0x35A), liens de groupe +0x35C..+0x368, `variant_params`,
`entry_param1..7` (+0x370..+0x388), `drop_rt_index` (+0x38C). `TObjEneDD` : `requested_phase`
+0x390, `after_flinch_phase` +0x394, sondes de mur +0x398..+0x3A4. `TObjEnemyCustom` :
`requested_phase` +0x390, `target_phase` +0x394, `ai_state` +0x398, `prev_phase` +0x39C,
`state_timer` +0x3A0, `custom_flags` +0x3A4.

### 5.2 Bits de `entity_flags` (+0x34) vus côté ennemi

| Bit | Sens | Preuve (lecture du code ; noms newserv 6x0A) |
|---|---|---|
| 0x1 / 0x2 / 0x4 / 0x8 / 0x10 / 0x20 | poison, paralysie, choc, lenteur, confusion, gel | slots 44..49, 53..58 |
| 0x40 | immunité aux statuts | slot 52 |
| 0x100 | attaque ratée | slot 29, 40 |
| 0x200 | touché | slot 24, 41 ; effacé par 8C05A480 `TObjEnemy_clear_damage_state` |
| 0x800 | mort | slot 42 ; posé aussi par 8C0C6894 `sub6x09_handler` |
| 0x1000 | fuite | slot 43 |
| 0x4000 | étourdi | slot 65 |
| 0x8000 | immunité au gel | slot 57 |
| 0x40000 | non ciblable | slot 101 |
| 0x4000000 | invincible (sauf si 0x2000000) | slot 24, 97 |
| 0x20000000 | posé par `TObjEnemy_ctor` | sens inconnu (hypothèse : « est un ennemi ») |

Niveau : probable (slot-names + newserv concordants).

### 5.3 Ordre des appels sur un coup

Cible = l'ennemi (`this`). Attaquant en r5.

1. 22 `find_hit_sphere` : portée et angle de l'arme contre les sphères (0x2C octets, `+0xDC`
   tableau, `+0xE0` nombre ; bit 1 actif ; bit 0x8000000 « touchée »).
2. 28 `try_hit` → 29 `roll_hit` : précision de l'attaquant (+0x1B2) − 0,2 × `cur_evp` ; raté →
   bit 0x100 et texte « MISS » (slot 31).
3. 26 `receive_player_attack` (joueur) ou 25 `receive_attack` (autre) : effets spéciaux d'arme
   puis 24 `take_physical_damage`. Formule, critique (×1,5), attributs : voir
   [34-combat.md](34-combat.md).
4. Les PV baissent (`entity_subtract_hp` 8C04AACC) ; bits 0x200 ou 0x800 ; 81
   `send_state_update` (8C012CFC `TObjEnemy_send_state_update`) écrit `map_enemy_states[index]`
   et envoie 6x0A.
5. À l'image suivante, `TObjControl_run_task` ou le slot 89 voit `was_hit` / `is_dead` et appelle
   `on_hit` / `on_death`.

Toutes ces fonctions sont prouvées (`tests/mwshc/units/TObjAction_8C043774.cpp` et
`tests/mwshc/units/TObjAction_8C012008.cpp`).

## 6. Mort, expérience, butin

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C05A4F0 | `enemy_on_defeated` | `enemy_award_exp_and_request_drop` puis `entity_send_set_entry_cleared` ; appelé à l'entrée des états de mort (famille DD) | probable (forme prouvée par famille) |
| 8C0129F4 | `enemy_award_exp_and_request_drop` | expérience puis demande de butin ; 15 slots 71 | prouvé ; probable |
| 8C012884 | `enemy_award_experience` | joueur 8C021EF8 `get_player_by_id(local_attacker_id)` vivant et sur l'étage : `exp = stats.exp` (+0x1C), ×0,8 si ce joueur n'a pas donné le dernier coup ; ×`cmode_exp_multiplier` en mode défi ; slot 15 `add_exp` du joueur ; texte « EXP » | prouvé ; probable |
| 8C0129E8 | `enemy_request_item_drop_on_death` | enveloppe (Lappy) | prouvé ; probable |
| 8C1633A0 | `enemy_request_item_drop` | sous-commande 6x60 : étage, `drop_rt_index`, index, position, salle, zone ; envoyée au chef (`send_to_leader_or_dispatch_offline`) | prouvé ; probable |
| 8C05BC88 | `TObjEnemy_set_drop_rt_index` | `+0x38C = r5` (posé en dur dans chaque ctor) | prouvé ; probable |
| 8C04C98C | `get_enemy_name_text` | nom affiché par `rt_index` (texte normal ou Ultimate) | prouvé ; probable |
| 8C09EA34 | `entity_send_set_entry_cleared` | 6x76 avec le drapeau 8 (vaincu) sur l'entrée de set | prouvé ; probable |
| 8C09EB7C | `count_defeated_enemies` | compte les entrées à drapeau 8 (quête : 8C16E9D8 `qop_89_chk_ene_num`) | probable |
| 8C09EB18 | `is_room_cleared` | 1 si toutes les entrées de la salle ont le drapeau 8 (quête : 8C16E98C `qop_88_if_zone_clear`) | prouvé ; probable |

Remarques :

- L'expérience n'est donnée **que par le client du joueur local** qui a frappé
  (`local_attacker_id`). Le domaine expérience est patché dans les dumps : tout ici vient du code.
- `drop_rt_index` sert à la fois au nom (`get_enemy_name_text`) et à la table de butin rare
  (8C2EE5A0 `enemy_names_by_rt_index`, `symbols/data-tables.csv`).
- Famille contrôleur : le `on_death` appelle directement ces fonctions (8C0E51D0
  `TObjEnePackBase_on_death` : phase 8, détache le groupe, efface les collisions, expérience,
  butin, drapeau 8).
- Fin de vie : un état final pose `TObject.flags |= 1` (8C064D50 `TObjEneBm5Wolf_state_despawn`).
  Le dtor 8C0120F4 `TObjEnemy_dtor` retire l'objet de `entity_list` (8C0542B0
  `entity_list_remove`) et efface le bit 2 de l'entrée de set (8C09EA90
  `enemy_set_entry_and_flags`, masque 0xFFFD).

## 7. Synchronisation (renvoi au lot réseau)

Détails du transport dans [20-reseau.md](20-reseau.md). Côté ennemi :

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C012E2C | `enemy_send_state_6x0A` | 6x0A taille 3 : id, index, dégâts totaux, game_flags ; en Ultimate les 6 bits bas passent par 6x9C | prouvé ; probable |
| 8C012EFC | `sub6x0A_handler` | réception : met à jour `map_enemy_states` puis slot 87 de l'ennemi | prouvé ; probable |
| 8C012F9C | `enemy_send_status_flags_6x9C` | 6x9C (Ultimate) | prouvé ; probable |
| 8C012FCC | `sub6x9C_handler` | applique un statut (slots 54, 58, 56, 57) | prouvé ; probable |
| 8C012B98 | `TObjEnemy_apply_saved_state` | slot 87 : PV = max − dégâts ; statuts ; Shifta/Jellen, Deband/Zalure | prouvé ; probable |
| 8C01AADC | `send_enemy_states_6x6B` | envoi de tout `map_enemy_states` (entrée en salle) | probable |
| 8C01AE48 | `sub6x6B_handler` | réception du tableau complet | prouvé ; probable |
| 8C0C6894 | `sub6x09_handler` | « ennemi tué » : drapeau 8C480240 `enemy_kill_sent_flags` puis bit 0x800 | prouvé ; probable |
| 8C0C68D0 | `TEnemyKiller_run_task` | envoie 6x09 une fois par ennemi tué | prouvé ; probable |

`MapEnemyState` (0xC octets ; lu dans 8C012CFC et 8C012EFC) : +0 game_flags (u32) ; +4 s16 (−1
= pas de butin à demander, lu par `enemy_request_item_drop`) ; +6 dégâts totaux (u16) ; +8 type
de statut d'attaque, +9 niveau ; +0xA type de statut de défense, +0xB niveau. Niveau : probable.

Boss : sous-commandes propres, toutes prouvées (`build/src/game/units/subcommand_handlers*.c`
pour la liste) : 8C067588 `sub6x10_handler`, 8C0675E8 `sub6x11_handler`, 8C067658
`sub6x12_handler` (Dragon) ; 8C1450B8 `sub6x13_handler`, 8C1450E0 `sub6x14_handler` (De Rol Le) ;
8C13A520 `sub6x15_handler`, 8C13A6A0 `sub6x16_handler`, 8C13A764 `sub6x17_handler`, 8C154AB8
`sub6x18_handler` (Vol Opt) ; 8C1AD904 `sub6x19_handler` (Dark Falz).

## 8. Boss

| Classe | Famille | Fonctions clés | Faits |
|---|---|---|---|
| TBoss1Dragon | DD_ST | 8C066910 `TBoss1Dragon_run_task`, 8C0685F8 `TBoss1Dragon_run_phase`, 8C06EB3C `TBoss1Dragon_state_dying` | appelle lui-même slot 93 ; script d'actions 8C308790 `TBoss1Dragon_action_script_table` ; état de mort pose un drapeau d'histoire (`docs/79-enemy-states.md`) |
| TBoss2DeRolLe | DD_ST | 8C144680 `TBoss2DeRolLe_run_task`, 8C14581C `TBoss2DeRolLe_run_phase`, 8C14AAE0 `TBoss2DeRolLe_state_dying` | 19 enfants (`TBoss2Joint`, mines) ; `on_hit` reporte `max_hp − PV` sur la jauge |
| TBoss3Volopt* | EnemyCustom | 8C138750 `TBoss3Volopt_run_task`, 8C138808 `TBoss3Volopt_dispatch_phase`, 8C13AD84 `TBoss3VoloptCore_run_task`, 8C1528EC `TBoss3VoloptP02_dispatch_phase` | 35 enfants ; phase 4 = recul partout ; phase demandée par le réseau (6x15..6x18) |
| TBoss4DarkFalz | TObjEnemy (contrôleur) | 8C1ADDD8 `TBoss4DarkFalz_run_task`, 8C1ADDD4 `TBoss4DarkFalz_on_death` | 512 enfants ; `TBoss4Type1/2/3`, `Uro` créés avec leur `TObjControl` |

Niveau : prouvé pour le code (`tests/mwshc/units/TBoss2DeRolLe.cpp`,
`tests/mwshc/units/TBoss4DarkFalz.cpp` et voisins) ; rôles probables.

## 9. Aides partagées utiles

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C05A410 | `TObjEnemy_init_as_child` | init d'un enfant depuis son parent | probable |
| 8C0123D8 | `enemy_pack_tree_attach` | rattache un ennemi à son groupe (même salle, même groupe) | prouvé ; probable |
| 8C0C3220 | `enemy_steer_toward_point_avoiding_walls` | pilotage avec évitement des murs | probable |
| 8C05AFCC | `enemy_move_probe_to_wall_snap_floor` | pas avec sonde de mur, collé au sol | probable |
| 8C05BC1C | `entity_rand_symmetric` | hasard de l'ennemi (générateur +0x1D4) | probable |
| 8C0FC3A8 | `enemy_fade_start_in` | fondu d'apparition | probable |
| 8C108AC4 | `enemy_draw_select_render_state` | état de rendu (photon blast) | probable |
| 8C259B68 | `remap_enemy_se_id` | remplace un id de son d'ennemi par paire (table 8C34C420 `remap_enemy_se_id_table`) | probable |
| 8C250784 | `quest_random_enemy_choose` | tirage dans 8C2ED8B8 `quest_random_enemy_table` | probable |

## Points d'accroche

| But | Où | Comment | Niveau |
|---|---|---|---|
| Changer PV, ATP, DFP, EXP d'un ennemi | tampon `battle_params` après `battle_param_load` | patch de 8C179A10 `battle_param_load` (fin, avant `__dla__FPv`) ou appel d'un `battle_param_override_*` ; le fichier `BattleParamEntry*.dat` est sur le disque | analyse certaine |
| Changer l'entrée BattleParam d'une classe | tableaux `Classe_bp_*_ids` (ex. 8C290158 `TObjEneBm5Wolf_bp_stats_ids`) | écrire un autre indice (0..0x5F) dans l'image | probable |
| Remplacer un comportement d'un ennemi | entrée de vtable (§4.1) : `on_hit` (70), `on_death` (71), `ai_*` (66..68), `run_phase` (93) | écrire l'adresse du nouveau code | analyse certaine (format des vtables) |
| Remplacer un état précis d'un ennemi DD | mot de pool du cas dans `run_phase` (ex. 8C061988 → 8C0619D0 `TObjEneBm5Wolf_state_start`) | changer le mot du pool littéral, pas la table de saut | analyse certaine |
| Remplacer la classe créée pour un type | `CreationEntry.create` dans la table de la zone (ex. 8C2F9C68 + 0x10·i + 4) | pointer vers une autre fabrique (même signature `TObject *f(void *entrée)`) | analyse certaine |
| Ajouter un type d'ennemi à une zone | table de zone : réutiliser `enemy_create_table_unreferenced` 8C2FA188 ou une table en mémoire libre ; mettre à jour 8C2FA308 `enemy_create_tables[zone]` | penser aux ressources : table 8C2FA8F4 de la zone | probable |
| Changer le nombre d'enfants par défaut | `CreationEntry.flags` | entier lu par `create_table_get_flags` | analyse certaine |
| Changer le butin / nom | immédiat passé à 8C05BC88 `TObjEnemy_set_drop_rt_index` dans le ctor | patch de `mov #imm,r5` | analyse certaine |
| Modifier le gain d'expérience | 8C012884 `enemy_award_experience` (×0,8, multiplicateur de défi) | patch du corps ; un seul point pour tous les ennemis (sauf ceux qui n'appellent pas `enemy_award_exp_and_request_drop`) | probable |
| Observer chaque coup reçu | slot 81 `send_state_update` | un seul corps 8C012CFC pour toutes les vtables ennemies | probable |
| Faire apparaître une vague | 8C09E638 `map_enemy_sets_spawn_wave` (r4 salle, r5 vague) | appel direct depuis un patch | probable |

## Pièges

- **Index du slot dans le pseudo-C** : `vtable[i]` de Ghidra = slot *i − 2*. Certains
  commentaires de `build/src/` se trompent d'un cran (ex. « slot 88 (+0x160) » dans
  `map_enemy_sets_spawn_wave` : +0x160 est le slot 86 `restore_state`). Toujours recalculer
  `(déplacement − 8) / 4`.
- **Copie de vtable par classe** : patcher la vtable de base 8C26C4FC ne change pas les filles.
- **Deux machines d'états** : la famille contrôleur décide dans `TObjControl_run_task`, la
  famille DD dans son `run_task`. Un patch de `on_hit` n'a pas le même moment d'appel (image
  suivante dans les deux cas, mais avant ou après les statuts selon la famille).
- **Événements de `run_phase`** : un même gestionnaire est appelé avec 4, 0, 3 et 5. Un patch qui
  ignore `r5` s'exécute quatre fois par transition.
- **Tables de saut** : les `switch` (`run_phase`, `dispatch_phase`, `run_task` des packs) passent
  par `mova` + `mov.l` + `jmp` (`symbols/jump-tables.csv`). Agrandir un `switch` demande de réécrire
  la borne et la table ; préférer le mot de pool de l'appel.
- **Saut de queue** : 8C012B88 `TObjEnemy_restore_state` saute (`jmp`) au slot 87 sans revenir.
  Un patch posé « après l'appel » n'est jamais atteint.
- **Constructeur et vtable** : le ctor appelle des slots (93, 94, 104) après avoir posé sa vtable ;
  une vtable patchée est donc déjà active dans le ctor.
- **Générateur aléatoire par ennemi** : il est initialisé par l'id et `game_random_seed`. Un appel
  de hasard en plus dans un patch décale tous les tirages de cet ennemi ; en ligne, les autres
  clients ne font pas ce tirage (désynchronisation).
- **Bornes** : `map_enemy_states` est borné à 0xB50 entrées dans le code (8C012CFC). Ajouter des
  enfants sans agrandir le tableau dépasse la borne et coupe la synchronisation.
- **Butin et expérience côté client** : la demande 6x60 part vers le chef de salle ; changer
  `drop_rt_index` change le tirage chez le chef, pas chez soi.
- **`sub6x09_handler`** : l'indice dans 8C480240 `enemy_kill_sent_flags` est l'id brut ×4 (table de
  128 mots). Avec des ids ≥ 0x1000, l'accès sort de la table. Hypothèse : l'id reçu est en fait
  petit, ou ce chemin n'est jamais emprunté ; à vérifier avant d'y toucher.
- **Statuts en Ultimate** : `apply_saved_state` et `sub6x0A_handler` masquent les 6 bits bas en
  difficulté 3 (synchronisés à part par 6x9C).
- **Dumps** : ne pas déduire de valeur d'ennemi (PV, EXP, butin) des dumps patchés.

## Modifier X → regarder Y

- Modifier les stats d'un ennemi → `battle_param_load` 8C179A10, indices `Classe_bp_*_ids`, §2.6.
- Modifier le comportement d'un ennemi → sa vtable (§1.3) ; slots 66..71, 93 (§4).
- Ajouter ou remplacer un ennemi dans une zone → `enemy_create_tables` 8C2FA308 + table
  `{charger, libérer}` 8C2FA8F4 (§2.2, §2.7).
- Modifier l'expérience gagnée → `enemy_award_experience` 8C012884 (§6).
- Modifier le butin d'un ennemi → `TObjEnemy_set_drop_rt_index` dans son ctor ;
  `enemy_request_item_drop` 8C1633A0 ; puis [33-objets.md](33-objets.md).

## Zones inconnues

- Rôle exact du champ `CreationEntry.distance` (250000) : non relu.
- Bit 0x20000000 de `entity_flags` posé par `TObjEnemy_ctor` ; bits 0x200000 / 0x400000 testés par
  `TObjControl_run_task`.
- Champ `variant` (+0x350) : écrivains non relus ici.
- Sens de l'événement 3 de `run_phase` : décrit par le code (« phase inchangée »), sans nom sûr.
- `sub6x09_handler` et la taille de `enemy_kill_sent_flags` (voir Pièges).
- Phases encore spéculatives listées dans `docs/94-states-roles.md` (Impasses).
- Liste exhaustive des classes à `TObjControl` : relevée par recherche de `TObjControl_ctor` dans
  `build/src/game/units/` (52 unités : ennemis, boss, PNJ, deux objets), pas par une lecture de chaque fabrique.

## Auto-contrôle

Graine 2026, 20 couples (adresse, nom) tirés parmi ceux du document, relus contre
`build/src/`, l'image (vtables, tables) et `symbols/` : 8C01D1EC, 8C060B80, 8C138750, 8C13A6A0,
8C34C420, 8C013468, 8C0473EC, 8C1AD904, 8C290170, 8C1509E0, 8C0C285C, 8C16E98C, 8C14581C,
8C125234, 8C187EEC, 8C0D1940, 8C047E80, 8C0104FC, 8C290160, 8C013424.
Résultat : **19/20** justes du premier coup. Une erreur corrigée : 8C16E98C
`qop_88_if_zone_clear` appelle `is_room_cleared`, pas `count_defeated_enemies` (lu par
`qop_89_chk_ene_num`). Contrôle complémentaire : toutes les lignes de tableau « adresse | nom »
relues contre `symbols/*.csv` (0 écart) ; entrée de vtable 8C26E240 = 8C0612F4 et mot de pool
8C061988 = 8C0619D0 relus dans l'image.
