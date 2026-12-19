# 34 — Combat : dégâts, précision, états, techniques, Photon Blast

_Phase 138, lot 3 (US3). Rédigé le 2026-12-11. Sous-document de [30-jeu.md](30-jeu.md)._

## 0. Rôle et lecture

Ce document décrit comment un coup devient des dégâts dans PSO Ver.2 DC : qui touche qui, avec quelle
précision, quelle formule, quels effets secondaires (états altérés, jauge de Photon Blast, texte
flottant, envoi réseau). Il couvre aussi les techniques et les Photon Blasts.

Frontières :

- classes d'ennemis, IA et machines d'états : [32-ennemis.md](32-ennemis.md) ;
- classe du joueur, phases, déplacement : [31-joueurs.md](31-joueurs.md) ;
- tables d'objets (armes, PMT, spéciaux) : [33-objets.md](33-objets.md) ;
- transport des sous-commandes 6x (envoi, rejeu local, chiffrement) : lot 2,
  [20-reseau.md](20-reseau.md). Ici, on ne dit que quelle sous-commande part et d'où.

Niveaux employés : **prouvé** (preuve identique à l'octet dans `tests/mwshc/`), **analyse certaine**
(lu dans le code ou une table de l'image, sans doute), **probable**, **hypothèse**. Le noyau du combat
est prouvé : presque toutes les fonctions de la section 3.1 sont dans
`tests/mwshc/units/TObjAction_8C043774.cpp`. Les noms viennent de `symbols/` (souvent `probable`, voire
`speculative` pour les fonctions libres) : un nom faible sur un corps prouvé reste un nom faible.

Domaines patchés des dumps (docs/84) : la mort, la réanimation et l'expérience en font partie. Rien
ici n'est tiré des dumps ; tout vient du code ou des tables de `build/baserom.bin`.

## 1. Vocabulaire et conventions

### 1.1 Identifiants d'entité

Les plages sont lues dans le code (analysis certaine) : `entity_id < 0x1000` pour les joueurs,
`0x1000..0x3FFF` pour les ennemis, `>= 0x4000` pour les objets de carte. Exemples : 8C0477B8
`TObjAction_take_physical_damage` multiplie le critique par 500 au lieu de 200 quand
`src->entity_id < 0x1000` ; 8C02CC5C `TObjAction_send_state_update` n'envoie l'état d'ennemi que pour
`0x1000..0x3FFF` (`symbols/slot-names.csv`, slot 81).

### 1.2 Type de joueur (`player_type`, +0x308)

`symbols/field-names.csv` (TObjAction +0x308) : 1 joueur local, 2 humain distant, 3 PNJ `$npc`,
6 PNJ de quête. **Attention** : la preuve `tests/mwshc/units/TObjAction_8C043774.cpp` nomme ses
aides `is_player()` (type 1), `is_npc()` (type 2) et `is_type3()` (type 3). Son `is_npc()` désigne donc
**l'humain distant**, pas un PNJ. Ce document parle de « local » (1) et « distant » (2).

### 1.3 Méthodes virtuelles

Les entités combattantes héritent de `TObjAction` (vtable 8C26D23C, classe `TObjAction` (nom d'analyse, `symbols/class-hierarchy.csv`), 86 slots ; parent
`TObjMotion`). Offset d'un slot dans la vtable : `8 + 4 × slot` (slot 22 en +0x60, slot 82 en +0x150).
Ghidra affiche souvent `vtable[0x54]` en indice de mots : indice 0x54 = 84 mots = +0x150 = slot 82.
Hiérarchie et liste des 15 classes qui dérivent directement de la vtable 8C26D23C :
`symbols/class-hierarchy.csv` (TObjPlayer, TObjEnemy, conteneurs, pièges, TPhotonLaser, TPhotonLine,
TEffFreeze…).

## 2. Schémas d'appel

### 2.1 Coup de mêlée d'un joueur (normal, fort, spécial)

```
[joueur local, phase d'attaque]
player_attack_update_weapon_type8 8C1EAF44      (image clé de la motion)
  └─ player_send_attack_hits_6x46 8C1EB3A8      liste des cibles = verrouillage (TLockOnCursor)
       ├─ player_attack_set_target 8C1AADA8     copie jusqu'à 10 paires {id, sphère}
       └─ send_subcommand 8C036BEC              envoie 6x46 ET la rejoue en local (lot 2)
[chaque client, y compris l'émetteur par le rejeu local]
sub6x46_handler 8C1EB4B8
  ├─ copie la liste dans TObjPlayer+0x784
  ├─ arme équipée (emplacement 6) ? → slot 28 de l'arme = TItemWeapon_attack 8C076598
  │     └─ trigger_owner_attack / fire_shot / on_attack de la sous-classe
  │           └─ TItemWeapon_apply_hit 8C07669C (par cible)
  └─ sinon → slot 78 du joueur = TObjPlayer_process_attack_hits 8C1EB5B0
        pour chaque cible (get_hittable_entity_by_id 8C054510) :
          cible.roll_hit (slot 29)              précision
          type 0 : cible.take_physical_damage (slot 24, k = attack_power_table[type])
          type 1 : idem + cible.apply_knockback (slot 27)
          type 2 : cible.receive_player_attack (slot 26)   spécial d'arme
          joueur.charge_photon_blast (slot 82)  jauge PB
          battle_score_add_damage_taken 8C02BF54
```

Niveau : **prouvé** pour 8C1EB4B8 `sub6x46_handler`, 8C1EB5B0 `TObjPlayer_process_attack_hits`,
8C1EB3A8 `player_send_attack_hits_6x46` (`tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp`), 8C07669C
`TItemWeapon_apply_hit` et 8C076598 `TItemWeapon_attack` (`tests/mwshc/units/TItemWeapon.cpp`). Le
rejeu local de 8C036BEC `send_subcommand` est **probable** (`symbols/function-names.csv`, global
8C4732C8 `dispatching_local_subcommand`).

### 2.2 Tir et projectile d'arme

```
TItemWeapon_attack 8C076598
  └─ get_attack_flags (slot 29) & 2 → TItemWeapon_fire_shot 8C076A54
        ├─ csnVector (collision avec le décor)
        └─ cible valide → TItemAttacker_create 8C1C6D94 (délai = distance / vitesse du tir)
              └─ TItemAttacker_run_task 8C1C7020 → TItemAttacker_resolve_hit 8C1C6ED0
                    ├─ cible trop loin du point visé : texte « MISS »
                    └─ sinon slot 58 de l'arme (+0xF0) = apply_hit(puissance, joueur, cible, type)
```

**Prouvé** (`tests/mwshc/units/TItemWeapon.cpp`, `tests/mwshc/units/TItemAttacker.cpp`). La
puissance passée est `attack_power_table[type]` (8C2F2E0C `attack_power_table`).

### 2.3 Attaque d'ennemi sur un joueur (ou un autre acteur)

```
état d'attaque de l'ennemi (ex. TObjEneLappy_state_attack_peck 8C05122C, image 14)
  cible = this->target (+0x334)
  ├─ cible.find_hit_sphere(this, k)   slot 22 → try_hit (28) → roll_hit (29)
  ├─ cible.take_physical_damage(this, k)  slot 24
  └─ cible.apply_knockback(this)      slot 27
```

**Prouvé** pour la base (8C046260 `TObjAction_find_hit_sphere`, 8C0477B8
`TObjAction_take_physical_damage`, 8C047DAC `TObjAction_apply_knockback`). Le joueur redéfinit le
slot 24 : 8C02C368 `TObjPlayer_take_physical_damage` rend 0 pour un joueur distant (type 2), sinon
appelle la base (**prouvé**, `tests/mwshc/player_o2.cpp`). Chaque client n'applique donc les coups
d'ennemis qu'à son propre joueur ; il transmet ensuite ses PV (lot 2). Les attaques à zone passent
par une « sonde » partagée : 8C059EB8 `attack_probe_create`, 8C0F38DC `attack_probe_hit_targets`,
8C05B704 `attack_probe_strike_at_point` (**probable**, `symbols/function-names.csv`).

### 2.4 Technique

```
[joueur local]
player_can_cast_technique 8C1ECF7C        TP >= coût (tech_get_level_params +0x10)
player_phase_technique_handler 8C1EC634   phase 8 du joueur
  ├─ player_cast_technique_and_send_6x47 8C1EC764   cibles (player_collect_technique_targets 8C0AF604)
  ├─ player_phase_technique_update 8C1ECC64
  │     ├─ technique_spawn_cast_effects 8C0AF9C4      lumière d'incantation
  │     └─ player_cast_technique_send_6x48 8C1ED0A8   TP -= coût ; envoi 6x48
[chaque client]
sub6x48_handler 8C1ED190
  └─ technique_create_effect 8C0AECD4 (switch sur 19 techniques)
        └─ TTecFoie / TTecBarta / … (objets de technique)
              └─ init_params : tech_get_level_params 8C0ADF80, technique_add_mode_modifier 8C0B0150
              └─ à l'impact : cible.receive_attack(lanceur, sphère, Attack{type, puissance})  slot 25
```

**Prouvé** : 8C0ADF80 `tech_get_level_params`, 8C0AECD4 `technique_create_effect`, 8C0B0150
`technique_add_mode_modifier` (`tests/mwshc/units/TTecCtrl.cpp`) ; 8C0B13B0 `TTecFoie_on_hit_target`
(`tests/mwshc/units/TTecFoie.cpp`) ; 8C1ECF7C, 8C1ED0A8, 8C1ED190
(`tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp`). La chaîne 6x47 → 6x48 est **probable** (ordre lu
dans les gestionnaires de phase).

### 2.5 Photon Blast

```
coup reçu ou donné par le joueur local
  └─ TObjPlayer_charge_photon_blast 8C0277BC (slot 82)
        └─ photon_gauge_add 8C184FA0   jauge += ratio ; à 100 : 6x39 (prêt)
player_can_use_photon_blast 8C1EDEB4
player_phase_photon_blast_handler 8C1ED594  phase 9 du joueur
  ├─ player_phase_photon_blast_enter 8C1EDAD8 → photon_blast_start 8C1683C8
  ├─ player_phase_photon_blast_start_and_send 8C1ED718  (6x49 : cibles)
  └─ player_phase_photon_blast_update 8C1EDC54
TPhotonLine_spawn_photon_blast 8C168A54   crée TPhotonFarlla / Estlla / Golla / Pilla / Leilla / Mylla
TPhotonLine_apply_blast_to_targets 8C168D64
  └─ photon_blast_compute_power 8C169704 (stats du joueur × synchro et QI du mag)
  └─ cible.receive_attack(…, type 4 / 6 / 7 / 8 / 9 / 10, puissance)
```

**Prouvé** : 8C0277BC `TObjPlayer_charge_photon_blast` (`tests/mwshc/units/TObjPlayer_8C01E5C0.cpp`),
8C169704 `photon_blast_compute_power` (`tests/mwshc/units/gap_8C1696A4.cpp`). 8C168D64
`TPhotonLine_apply_blast_to_targets` n'est **pas** prouvée : lecture de
`build/src/game/units/TPhotonLine.c` (analyse certaine sur les types d'attaque, probable sur le
reste).

### 2.6 Boucle par image des états

Les `run_task` des acteurs appellent les slots 44 à 51 (poison, paralysie, lenteur, confusion, gel,
choc, bonus d'attaque, bonus de défense), puis testent `was_missed` (40), `was_hit` (41), `is_dead`
(42) et appellent `on_miss` (69), `on_hit` (70), `on_death` (71). Source :
`symbols/slot-names.csv` (slots 40 à 51, 69 à 71), corps de base prouvés dans
`tests/mwshc/units/TObjAction_8C043774.cpp`.

## 3. Fonctions clés

### 3.1 Noyau `TObjAction` (vtable 8C26D23C)

Toutes **prouvées** (`tests/mwshc/units/TObjAction_8C043774.cpp`) sauf mention. Noms `probable`.

| Adresse | Nom | Slot (+off) | Rôle |
|---|---|---|---|
| 8C046260 | `TObjAction_find_hit_sphere` | 22 (+0x60) | portée et angle de l'arme de l'attaquant (`atk_params` +0x33C : `range` +8, `angle` +0xC) contre chaque sphère ; puis `try_hit` |
| 8C04686C | `TObjAction_roll_hit_from_point` | 23 (+0x64) | précision moins distance × 0,002 ; pose le bit 0x8000000 de la sphère ; « MISS » sinon |
| 8C0477B8 | `TObjAction_take_physical_damage` | 24 (+0x68) | dégâts physiques (formule §4.1) ; rend les dégâts (fr0) |
| 8C047E80 | `TObjAction_receive_attack` | 25 (+0x6C) | attaque typée (techniques, PB, objets) : switch sur `Attack.type` (§4.4) |
| 8C048F80 | `TObjAction_receive_player_attack` | 26 (+0x70) | spécial d'arme du joueur (`weapon_special_type` +0x302) (§4.5) |
| 8C047DAC | `TObjAction_apply_knockback` | 27 (+0x74) | recul : vitesse = −(20 − stats+0x14) × direction, sauf distant ou invincible |
| 8C046460 | `TObjAction_try_hit` | 28 (+0x78) | `roll_hit` ; « MISS » à la sphère si raté |
| 8C04649C | `TObjAction_roll_hit` | 29 (+0x7C) | tirage de précision (§4.2) |
| 8C046554 | `TObjAction_show_miss_at_sphere` | 30 | « MISS » à la sphère |
| 8C046578 | `TObjAction_show_miss_text` | 31 | `TFontSmallTask` rouge « MISS » |
| 8C0465FC | `TObjAction_show_damage_number` | 32 | nombre blanc |
| 8C046680 | `TObjAction_show_hp_text` | 33 | « HP » vert |
| 8C0466F8 | `TObjAction_show_tp_text` | 34 | « TP » |
| 8C046770 | `TObjAction_show_meseta_text` | 35 | « MESETA » |
| 8C0467F4 | `TObjAction_show_exp_text` | 36 | « EXP » |
| 8C013418 | `TObjAction_was_missed` | 40 | `entity_flags & 0x100` (`tests/mwshc/units/TObjAction_8C012008.cpp`) |
| 8C013428 | `TObjAction_was_hit` | 41 | `entity_flags & 0x200` |
| 8C01343C | `TObjAction_is_dead` | 42 | `entity_flags & 0x800` |
| 8C045908 | `TObjAction_update_poison` | 44 | compteur, particule 0x25 toutes les 45 images |
| 8C045A00 | `TObjAction_update_paralysis` | 45 | décompte étourdissement (0x4000) puis paralysie |
| 8C045BA0 | `TObjAction_update_slow` | 46 | décompte du statut temporaire |
| 8C045C6C | `TObjAction_update_confusion` | 47 | idem |
| 8C045D34 | `TObjAction_update_freeze` | 48 | idem |
| 8C045DE8 | `TObjAction_update_shock` | 49 | idem |
| 8C045EE8 | `TObjAction_update_attack_status` | 50 | fin de Shifta/Jellen : rend l'ATP |
| 8C0460C8 | `TObjAction_update_defense_status` | 51 | fin de Deband/Zalure : rend le DFP |
| 8C0457E0 | `TObjAction_check_status_immunity` | 52 | bit 0x40 : efface tout |
| 8C046A14 | `TObjAction_inflict_poison` | 53 | statut permanent 0x0F, joueurs seulement, pas les machines |
| 8C046AD8 | `TObjAction_inflict_paralysis` | 54 | 0x10 ; ennemi : EVP −15 %, 210 images |
| 8C046BE8 | `TObjAction_inflict_slow` | 55 | 0x11, 210 images |
| 8C046CE0 | `TObjAction_inflict_confusion` | 56 | 0x12, 300 images |
| 8C046DC8 | `TObjAction_inflict_freeze` | 57 | 2 ; EVP −30 %, 150 images, `TEffFreeze` |
| 8C046F74 | `TObjAction_inflict_shock` | 58 | 3 ; machines seulement ; 210 images |
| 8C0470C8 | `TObjAction_clear_status_effects` | 59 | efface poison…gel (Anti) |
| 8C047288 | `TObjAction_apply_attack_status` | 60 | Shifta (9) / Jellen (11) |
| 8C0473EC | `TObjAction_apply_defense_status` | 61 | Deband (10) / Zalure (12) |
| 8C047510 | `TObjAction_cure_poison` | 62 | antidote |
| 8C047558 | `TObjAction_cure_paralysis` | 63 | antiparalysie |
| 8C0475C4 | `TObjAction_reset_all_status` | 64 | tout effacer (réanimation, poupée) |
| 8C047794 | `TObjAction_inflict_stun` | 65 | étourdissement : bit 0x4000, durée en images |
| 8C013414 | `TObjAction_on_miss` | 69 | vide (base) |
| 8C013424 | `TObjAction_on_hit` | 70 | vide (base) ; ennemis : recul |
| 8C013438 | `TObjAction_on_death` | 71 | vide (base) |
| 8C02CC5C | `TObjAction_send_state_update` | 81 (+0x14C) | rend 0 (base) ; ennemi : 6x0A |
| 8C0134E0 | `TObjAction_charge_photon_blast` | 82 (+0x150) | vide (base) |

### 3.2 Aides libres du noyau

| Adresse | Nom | Niveau | Rôle |
|---|---|---|---|
| 8C04ADF8 | `entity_rand_float` | prouvé | tirage [0,1) : flux `PSOV2Encryption` de l'entité (+0x1D4), ou `rand()` dans la séquence 15 |
| 8C04AACC | `entity_subtract_hp` | prouvé | PV −= n, plancher 0 |
| 8C04AAFC | `entity_add_hp` | prouvé | PV += n, plafond `max_hp` |
| 8C04AB34 | `entity_set_hp_clamped` | prouvé | PV = n borné |
| 8C04ABE4 | `entity_subtract_tp` | prouvé | TP −= n |
| 8C04AE60 | `entity_set_last_attacker_from` | prouvé | `killer_entity_id` (+0x1B6) = id de l'attaquant |
| 8C04AE78 | `entity_set_last_attacker` | prouvé | idem ; +0x306 si c'est le joueur local |
| 8C04AEAC | `battle_record_attack_damage` | prouvé | score de bataille (règles actives, joueur local) |
| 8C04AF10 | `battle_record_death_if_dead` | prouvé | mort en bataille |
| 8C027784 | `damage_to_level_ratio` | prouvé | `dmg / ((niveau + 1) × 15)`, niveau borné 0..199 (gain de jauge PB) |
| 8C043D18 | `entity_compute_derived_stats` | prouvé | PV/TP max depuis `stats` et deux facteurs flottants |
| 8C044000 | `npc_compute_derived_stats` | prouvé | ATP/EVP/DFP/LCK de base ; `cur_ata = stats.ata × 0,1` |
| 8C0121A0 | `TObjEnemy_set_battle_params` | prouvé | ennemi : ATP = stats + `AttackData.min_atp`, écart, EVP, DFP, résistances (`tests/mwshc/units/TObjAction_8C012008.cpp`) |
| 8C054510 | `get_hittable_entity_by_id` | prouvé | entité touchable (pas en destruction, sans 0x4040800, sphère active) |
| 8C0545A4 | `entity_test_collision_flags` | prouvé | mot +0x18 d'une sphère & masque |
| 8C04AF78 | `send_update_entity_stat` | prouvé | sous-commande de stat (vol de PV/TP en bataille) |
| 8C02A5A8 | `player_send_change_hp` | prouvé | envoi des PV du joueur |

### 3.3 Mêlée du joueur

| Adresse | Nom | Niveau | Rôle |
|---|---|---|---|
| 8C1AAD64 | `player_attack_init` | prouvé | remet la structure d'attaque (+0x754) |
| 8C1AADA8 | `player_attack_set_target` | prouvé | copie la liste de cibles du verrouillage |
| 8C1AAEB0 | `player_attack_start` | prouvé | étape du combo ; durée × 1,25 si type ≠ 0 |
| 8C1AB024 | `player_attack_get_type` | prouvé | type 0..2 (normal, fort, spécial), 0 hors bornes |
| 8C1AB064 | `player_attack_get_combo_step` | prouvé | étape 0..2 |
| 8C1EAF44 | `player_attack_update_weapon_type8` | prouvé | image clé → 6x46 |
| 8C1EB3A8 | `player_send_attack_hits_6x46` | prouvé | envoie la liste de cibles (≤ 10) |
| 8C1EB4B8 | `sub6x46_handler` | prouvé | applique les coups d'un joueur |
| 8C1EB5B0 | `TObjPlayer_process_attack_hits` | prouvé | slot 78 : coups à mains nues (ou arme sans `attack`) |
| 8C158A30 | `player_play_weapon_hit_se` | prouvé | son d'impact |
| 8C0D9708 | `LockOn_select_targets_from_candidates` | prouvé | choix des cibles (verrouillage, `tests/mwshc/units/TLockOnCursor.cpp`) |

Preuve des cinq premières : `tests/mwshc/units/player_attack.cpp`.

### 3.4 Armes

| Adresse | Nom | Niveau | Rôle |
|---|---|---|---|
| 8C076598 | `TItemWeapon_attack` | prouvé | slot 28 de l'arme : son, `on_attack`, coup ou tir |
| 8C07669C | `TItemWeapon_apply_hit` | prouvé | précision `attack_hit_factors[type] × facteur de combo` (× 0,1 si spécial non identifié) puis dégâts |
| 8C0768DC | `TItemWeapon_trigger_owner_attack` | prouvé | spécial impossible (`weapon_flags & 0x20`) → coup fort |
| 8C076948 | `TItemWeapon_apply_special_to_targets_in_range` | prouvé | `apply_hit` sur les cibles proches |
| 8C076A54 | `TItemWeapon_fire_shot` | prouvé | tir : collision décor, `TItemAttacker` |
| 8C076E50 | `TItemWeapon_spawn_attacker_at_target` | prouvé | variante sur la dernière cible |
| 8C077478 | `weapon_set_owner_special` | prouvé | écrit `weapon_special_type/amount` (+0x302/+0x304) du porteur depuis 8C158954 `item_pmt_get_special` |
| 8C1C6D94 | `TItemAttacker_create` | prouvé | coup différé d'un tir |
| 8C1C6ED0 | `TItemAttacker_resolve_hit` | prouvé | applique le coup différé |

Preuves : `tests/mwshc/units/TItemWeapon.cpp`, `tests/mwshc/units/TItemAttacker.cpp`. Les
151 sous-classes `TItemWpn*` redéfinissent `on_attack` et les effets (fabriques : 8C322AD0
`weapon_create_funcs`) : voir [33-objets.md](33-objets.md).

### 3.5 Techniques

| Adresse | Nom | Niveau | Rôle |
|---|---|---|---|
| 8C0ADE70 | `technique_assets_load` | prouvé | `TECHNIC.REL`, textures, bonus de mode à zéro |
| 8C0ADF80 | `tech_get_level_params` | prouvé | copie la ligne de la technique et l'ajuste au niveau (§4.6) |
| 8C0AECD4 | `technique_create_effect` | prouvé | crée l'objet de technique (switch 0..18) |
| 8C0AF9C4 | `technique_spawn_cast_effects` | prouvé | lumière et effet d'incantation |
| 8C0B0150 | `technique_add_mode_modifier` | prouvé | + bonus par technique en bataille (8C47FD04) ou défi (8C47FD50) |
| 8C0AF604 | `player_collect_technique_targets` | non prouvé (`@unit-partial`) | liste de cibles depuis le verrouillage |
| 8C1ECF7C | `player_can_cast_technique` | prouvé | état libre, technique apprise, TP ≥ coût ; Ryuker (14) si téléport permis ; Reverser (17) refusé en défi |
| 8C1ED0A8 | `player_cast_technique_send_6x48` | prouvé | TP −= coût, envoi 6x48 |
| 8C1ED190 | `sub6x48_handler` | prouvé | crée l'effet chez chaque client |
| 8C1EC938 | `sub6x47_handler` | prouvé | réception des cibles |
| 8C0BA490 | `tech_projectile_check_hits` | prouvé | projectile : cibles touchées |
| 8C0BA564 | `tech_projectile_check_hits_ex` | prouvé | variante à une cible (`tests/mwshc/units/tech_projectile_check_hits_ex.cpp`) |
| 8C0B5BAC | `tech_collect_entity_hits` | prouvé | cibles (mode PK : joueurs compris) |
| 8C0B5E58 | `tech_collect_enemy_hits` | prouvé | cibles ennemies seulement |
| 8C0B13B0 | `TTecFoie_on_hit_target` | prouvé | `receive_attack(type 1, puissance)` |
| 8C0B1448 | `TTecFoie_init_params` | prouvé | puissance selon le niveau (§4.6) |
| 8C0B9A44 | `tech_resta_heal_amount` | prouvé | soin de Resta = +0x00 + 5 × niveau (× échelle en bataille) |
| 8C07E128 | `mag_cast_support_technique` | prouvé | le mag lance Shifta/Deband/… sur son porteur |
| 8C07DB3C | `mag_effect_shifta_deband` | prouvé | déclencheur du mag (Shifta puis Deband) |

Les classes de technique sont dans `build/src/game/units/TTec*.c`, preuves dans
`tests/mwshc/units/TTec*.cpp` (une par classe, dont 8C0B9A94 `TTecProjectileBase_ctor` dans
`tests/mwshc/units/TTecBarta_8C0B9A94.cpp`).

### 3.6 Photon Blast et chaîne

| Adresse | Nom | Niveau | Rôle |
|---|---|---|---|
| 8C0277BC | `TObjPlayer_charge_photon_blast` | prouvé | joueur local vivant, mag équipé, palette PB non vide, terrain → `photon_gauge_add` |
| 8C02CC30 | `TObjPlayer_drain_photon_blast` | prouvé | slot 83 : `photon_gauge_subtract` |
| 8C02CC44 | `TObjPlayer_add_photon_chain` | prouvé | slot 84 : `photon_gauge_add_chain` |
| 8C184FA0 | `photon_gauge_add` | prouvé (`tests/mwshc/units/photon.cpp`) | jauge < 100 ; à 100 envoie 6x39 |
| 8C184FF0 | `photon_gauge_add_chain` | prouvé | jusqu'à 400 (chaîne) |
| 8C185080 | `photon_gauge_subtract` | prouvé | sous 100 : 6x3A |
| 8C185294 | `photon_blast_drain_gauge` | prouvé | −10 par participant à la chaîne |
| 8C1855CC | `send_photon_blast_ready_6x39` | prouvé | « PB prêt » |
| 8C18569C | `send_clear_photon_blast_ready_6x3A` | prouvé | « PB plus prêt » |
| 8C185740 | `photon_blast_clear_temp_state` | prouvé | remise à zéro, 6x3B |
| 8C1EDEB4 | `player_can_use_photon_blast` | prouvé | état libre et bit « prêt » |
| 8C1683C8 | `photon_blast_start` | prouvé | immobilise le lanceur, crée le carré magique et l'objet du PB |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | probable | fabrique par type (0 Farlla … 5 Mylla) |
| 8C168D64 | `TPhotonLine_apply_blast_to_targets` | probable | applique la puissance aux cibles (§4.7) |
| 8C169704 | `photon_blast_compute_power` | prouvé | puissance selon le type, les stats et le mag |
| 8C169254 | `photon_chain_register_blast` | prouvé | enregistre la chaîne |
| 8C20780C | `mag_get_photon_blast` | prouvé | PB des 3 emplacements du mag |
| 8C07FD0C | `mag_assign_photon_blasts` | prouvé | met les PB du mag dans la palette (+0x4C0) |
| 8C21E754 | `photon_chain_icon_set_slot` | prouvé | icône de chaîne (HUD) |

### 3.7 Effets visuels de combat

| Adresse | Nom | Niveau | Rôle |
|---|---|---|---|
| 8C0A0980 | `TEffHit_create` | prouvé (`tests/mwshc/units/TEffHit.cpp`) | étincelle d'impact |
| 8C0A00B0 | `TEffClitical_create` | prouvé (`tests/mwshc/units/TEffClitical.cpp`) | effet de critique (orthographe du binaire) |
| 8C0A084C | `TEffGuard_create` | prouvé (`tests/mwshc/units/TEffGuard.cpp`) | effet de garde (`player_spawn_guard_effect` 8C022C44) |
| 8C178634 | `TEffFreeze_ctor` | prouvé (`tests/mwshc/units/TEffFreeze.cpp`) | bloc de glace ; dérive de `TObjAction` |
| 8C118EDC | `TAttackTrace_Polygon_set_params` | prouvé (`tests/mwshc/units/TAttackTrace_Polygon.cpp`) | traînée d'arme (rendu seul) |
| 8C0B66F8 | `TLightFlash_ctor` | prouvé | éclair lumineux (Shifta/Deband, tirs) |
| 8C0EE398 | `TFontSmallTask_ctor` | prouvé | texte flottant (MISS, nombres) |

## 4. Formules

Toutes les formules ci-dessous sont lues dans les preuves. Les flottants sont en simple précision.
`rnd()` = 8C04ADF8 `entity_rand_float` de la **cible** (`this`).

### 4.1 Dégâts physiques — 8C0477B8 `TObjAction_take_physical_damage`

Entrées : `this` = cible (r4), `src` = attaquant (r5), `k` = facteur (fr4). **Prouvé.**

1. Sortie à 0 si `src` nul, `src->entity_id == 0xFFFF`, ou cible morte (`entity_flags & 0x800`).
2. Cible invincible (`0x4000000`) et non cachée (`0x2000000`) : « MISS », 0.
3. `entity_set_last_attacker_from`.
4. Immunité (calcul, pas d'application de PV) : cible distante (type 2) ; ou attaquant distant
   hors mode PK (règle Ver.2 si 8C2EE530 `ver2_features_enabled`).
5. Base : `atk = (cur_atp_range × rnd() + cur_atp) × 0,2` de l'attaquant (+0x1AC, +0x1AA).
6. Bonus de type d'ennemi : pour i = 0..2, si `attribute_flags` de la cible (+0x2BC : 1 natif,
   2 bête, 4 machine, 8 sombre) correspond au genre `src->b_2FC[i].kind` (1..4), `atk ×= 1 + pct/100`.
7. Éléments de l'attaquant : `atk += src->s_1C0 × (100 − efr)/100 + s_1C2 × (100 − eth)/100 +
   s_1C4 × (100 − eic)/100 + s_1C6 × (100 − edk)/100 + s_1C8 × (100 − elt)/100` (résistances de la
   cible +0x1CA..+0x1D2).
8. Pour chaque sphère marquée `0x8000000` (par la précision) : marque effacée ;
   `d = atk − cur_dfp × 0,2 − sphère.f_28` ; si `d < 0` → 0 affiché ; sinon `d ×= k`, puis
   critique si `rnd() × 200 ≤ min(cur_lck de l'attaquant, 100)` (× 500 en Ultimate, difficulté 3,
   pour un attaquant joueur) → `d × 1,5`, `TEffClitical_create`, son 0x1001F ; sinon `TEffHit_create`.
   Particule d'attribut de la cible ; nombre affiché ; `total += d`.
9. `total ≤ 0` → bit 0x100 (raté), 0.
10. `total > max_hp/4` → bits 0x600, sinon 0x200. Si non immunisé : `entity_subtract_hp`,
    mort (0x800) si PV ≤ 0, puis slot 81 (`send_state_update`).
11. Cible joueur local : slot 82 `charge_photon_blast(damage_to_level_ratio(this, total × 20))`.
12. Scores de bataille. Rend `total`.

Facteur `k` aux appels : 1,0 pour les ennemis ; `attack_power_table[type]` pour les coups de joueur
(§5.1) ; 0,6 ou 3,0 dans les spéciaux d'arme (§4.5).

### 4.2 Précision — 8C04649C `TObjAction_roll_hit`

`p = (k × attaquant.cur_ata − cible.cur_evp × 0,2) × 0,01` ; touche si `p > 0` et `rnd() ≤ p`.
Touche : bit 0x8000000 de la sphère, `hit_flags |= 1`. Raté : `entity_flags |= 0x100`. Cible morte ou
invincible (`0x4000800`) : 0 sans tirage. **Prouvé.**

Variante à distance 8C04686C `TObjAction_roll_hit_from_point` : `p −= distance_xz × 0,002` (depuis
`from` ou la position de l'attaquant) ; `hit_flags |= 2`. **Prouvé.**

Facteur `k` du joueur (8C1EB5B0 `TObjPlayer_process_attack_hits`, 8C07669C `TItemWeapon_apply_hit`) :
`attack_hit_factors[type] × facteur_de_combo[étape]` (§5.1). Pour un spécial avec une arme **non identifiée**
(slot 33 `is_identified` faux), `k = 0,1` (0 si l'ATA est négative). Un spécial raté (types d'effet 4, 5, 6, 9, 10, 13
exclus) refait un tirage avec le facteur du coup spécial (indice 2) et inflige alors des dégâts
normaux. **Prouvé.**

`cur_ata` vaut `stats.ata × 0,1` (8C044000 `npc_compute_derived_stats`, prouvé) : l'ATA est stockée
× 10 dans les stats.

### 4.3 Portée et angle — 8C046260 `TObjAction_find_hit_sphere`

Pour chaque sphère non intangible (`0x4000000` absent) : position mise dans le repère de la cible,
`distance_xz² < (atk_params.range + sphère.f_0c)²` et `|angle_y − atan2| < atk_params.angle`
(unités 0x10000 = 360°). Première sphère qui passe → `try_hit`. Cible sans sphères : test sur
`pos`. **Prouvé.**

### 4.4 Attaques typées — 8C047E80 `TObjAction_receive_attack`

`Attack` = `{ long type; float power; }` passée **par valeur sur la pile** (§8). `power < 0` → 0.
`mst` = MST de l'attaquant si `killer_entity_id < 0x4000`, sinon 0. `dmg = power + mst × 0,5`.
Les types 6..10 et 20 passent l'invincibilité. **Prouvé.**

| Type | Effet | Formule ou règle |
|---|---|---|
| 0 | dégât brut | `dmg × 0,2` |
| 1 | feu (Foie…) | `dmg × (100 − efr) × 0,002` |
| 2 | glace (Barta…) | `× (100 − eic) × 0,002` ; gel si `rnd() < min(((power − 250)⁺ × 0,025 + 5) × 0,025, 0,4)` (0,2 en Ultimate) |
| 3 | foudre (Zonde…) | `× (100 − eth) × 0,002` ; choc 1/15 (0,025 en Ultimate) |
| 4 | lumière (Grants, PB offensifs) | `× (100 − elt) × 0,002` |
| 5 | mort instantanée (Megid) | `rnd() < (power − edk) × 0,01` → PV 0 ; refusé en zone de boss (sauf Ultimate contre joueur) |
| 6 | soin (Resta, Leilla) | PV += `power + mst` ; texte « HP » |
| 7 | Anti | `clear_status_effects` |
| 8 | Reverser | slot 74 (réanimation côté joueur) ; PV 1 en Ultimate hors quête |
| 9 / 11 | Shifta / Jellen | `apply_attack_status` |
| 10 / 12 | Deband / Zalure | `apply_defense_status` |
| 15..18 | poison, paralysie, lenteur, confusion | `inflict_*` (pas de dégâts) |
| 19 | glace sans gel | `× (100 − eic) × 0,002` |
| 20 | étourdissement | `inflict_stun(power)` (images) |

Après le switch : slot 81 si non immunisé, slot 82 pour le joueur local, scores. Les dégâts
ne s'appliquent pas si la cible porte 0x10000000 et est distante (type 2) : sens du bit inconnu.

### 4.5 Spéciaux d'arme — 8C048F80 `TObjAction_receive_player_attack`

`type = attaquant.weapon_special_type` (+0x302), `amount = weapon_special_amount` (+0x304). En
Ultimate, pour un **attaquant** androïde (`attribute_flags & 4` de l'attaquant), `amount += 30` sauf types 9, 10, 11.
Multiplicateur selon le genre de l'arme (octet +0x136 de l'objet équipé, emplacement 6) : 2, 3, 4 →
0,5 ; 5, 8, 9 → 0,33 ; sinon 1. **Prouvé** ; le sens des genres d'arme est une **hypothèse**.

| Type | Effet (code) | Noms d'usage (faits newserv, hypothèse) |
|---|---|---|
| 1 | vol de PV : `PV_cible × amount %`, plafond `(diff + 1) × 30`, puis coup ×0,6 | Draw, Drain, Fill, Gush |
| 2 | vol de TP : `max_tp` de l'attaquant `× amount %`, plafond `(diff + 1) × 25` ; attaquants androïdes exclus | Heart, Mind, Soul, Geist |
| 3 | vol d'EXP : `exp × amount %`, plafond `(diff + 1) × 20` ; ni boss (zones 11..14) ni joueurs | Master's, Lord's, King's |
| 4 | coûte 200 mesetas, coup ×3,0 | Charge |
| 5 | coûte 20 % des TP (≥ 10), coup ×3,0 | Spirit |
| 6 | coûte 25 % des PV (> 1), coup ×3,0 | Berserk |
| 7 | gel : chance `(amount − stats+0x0E)/100 × mult`, plafond 0,4 (0,2 Ultimate) | Ice, Frost, Freeze, Blizzard |
| 8 | paralysie (ennemis seulement) | Bind, Hold, Seize, Arrest |
| 9 | feu : `Attack{1, (niveau/(5 − amount) + (amount + 1) × 20) × 5}` | Heat, Fire, Flame, Burning |
| 10 | foudre : idem type 3, choc possible | Shock, Thunder, Storm, Tempest |
| 11 | mort : `(amount − edk) × 0,01 × mult` (−0,5 contre un joueur), pas en zone de boss | Dim, Shadow, Dark, Hell |
| 12 | confusion → `receive_attack(type 18)`, coup ×0,6 | Panic, Riot, Havoc, Chaos |
| 13 | coupe les PV : 1 chance sur 2, `PV × (1 − amount %)` ; ni boss ni joueurs | Devil's, Demon's |

En mode bataille (8C42D820 `battle_mode`), les vols entre joueurs passent par
8C04AF78 `send_update_entity_stat`.

### 4.6 Techniques — 8C0ADF80 `tech_get_level_params`

Ligne de 0x40 octets copiée depuis la table 8C310248 (19 lignes, nom local de la preuve
`tech_param_table`, absent de `symbols/`) vers 8C47FCC4 `tech_level_params` (tampon unique). Niveau
borné 0..29 ; palier `l15 = min(niveau, 15)`. **Prouvé.**

Identifiant de technique = indice de ligne. Le nom ASCII en +0x28 de chaque ligne donne l'ordre
(analyse certaine, lu dans `build/baserom.bin`) : 0 FOIE, 1 GIFOIE, 2 RAFOIE, 3 BARTA, 4 GIBARTA,
5 RABARTA, 6 ZONDE, 7 GIZONDE, 8 RAZONDE, 9 GRANTS, 10 DEBAND, 11 JELLN, 12 ZARUA, 13 SIFTA,
14 LUCKER (Ryuker), 15 RESTA, 16 ANTI, 17 REVERSER, 18 MEGID. La table de noms 8C3107F0
`technique_names` suit un **autre** ordre (`symbols/data-tables.csv`) : ne pas l'utiliser comme index.

| Off | Champ (nom local de la preuve) | Sens établi |
|---|---|---|
| +0x00 | `f_00` (flottant) | puissance de base (Foie 110, Resta 50 ; lu par `TTecFoie_init_params`, `tech_resta_heal_amount`) |
| +0x04 | `f_04` (flottant) | inconnu |
| +0x08 | `range` | portée ; + selon le niveau |
| +0x10 | `speed` | **coût en TP** : `player_can_cast_technique` et `player_cast_technique_send_6x48` le lisent ; `+= niveau/2` ; × `tech_battle_scales[t].b` en bataille. Le nom local est trompeur. |
| +0x14 | `cost` | `−= max(niveau − 4, 0)` ; entre dans la durée d'incantation (`technique_spawn_cast_effects`) : hypothèse « délai » |
| +0x18 | `f_18` | `+= niveau × 20..30` : inconnu |
| +0x1C | — | **type d'`Attack`** (§4.4) : Foie 1, Barta 2, Zonde 3, Grants 4, Megid 5, Resta 6, Anti 7, Reverser 8, Shifta 9, Deband 10, Jellen 11, Zalure 12, Ryuker 14 |
| +0x20 | `angle` | cône (unités 0x10000) |
| +0x38 | `duration` | au moins 10 |

Ces sens des champs +0x00 et +0x1C sont **analyse certaine** (valeurs de la table et lecteurs) ;
+0x14 et +0x18 restent hypothèses.

Puissance de Foie (8C0B1448 `TTecFoie_init_params`, prouvé) : niveau ≥ 15 hors bataille →
`pas × niveau + base` depuis 8C310708 `tech_level_forms` (paire {base, pas} par technique) ;
sinon `+0x00 + 25 × niveau`, × échelle de bataille ; puis `technique_add_mode_modifier`. Les autres
`init_params` suivent le même schéma (noms dans `symbols/function-names.csv`, motif `TTec*_init_params`).

### 4.7 Photon Blast — 8C169704 `photon_blast_compute_power`

0 sans propriétaire ou sans mag (emplacement 1). Sinon, avec `S` = synchro du mag, `Q` = QI du mag
et `base` (fr4) : **prouvé**.

| Type | Puissance |
|---|---|
| 0 (Farlla) | `ATP × S × 0,025 + Q × 2,5 + base` |
| 1 (Estlla) | `EVP × S × 0,15 + Q × 15 + base` |
| 2 (Golla) | `ATP × S × 0,075 + Q × 7,5 + base` |
| 3 (Pilla) | `ATA × S × 0,075 + Q × 7,5 + base` |
| 4 (Leilla) | `base + Q × 0,5` |
| 5 (Mylla & Youlla) | `min(Q × 0,1, 20)` |

Correspondance type ↔ classe : ordre des `case` de 8C168A54 `TPhotonLine_spawn_photon_blast`
(analyse certaine). 8C168D64 `TPhotonLine_apply_blast_to_targets` multiplie par un pourcentage de
chaîne puis appelle `receive_attack` : types 0..3 → `Attack` type 4 (lumière) ; type 4 → type 6
(soin) aux 4 joueurs ; type 5 → type 7 (Anti) ou 8 (Reverser si mort), puis 10 (Deband) et 9
(Shifta). **Probable** (corps non prouvé).

### 4.8 États

| État | Champ type | Valeur | Bit `entity_flags` | Durée (images) | Effet |
|---|---|---|---|---|---|
| poison | +0x2C0 | 0x0F | 0x1 | 45 (compteur) | joueurs seulement, pas les machines |
| paralysie | +0x2C0 | 0x10 | 0x2 | 210 (ennemi) | EVP −15 % pour un ennemi |
| gel | +0x2CC | 2 | 0x20 | 150 | EVP −30 % ; refusé si 0x8000 |
| choc | +0x2CC | 3 | 0x4 | 210 | machines seulement |
| lenteur | +0x2CC | 0x11 | 0x8 | 210 | joueurs seulement |
| confusion | +0x2CC | 0x12 | 0x10 | 300 | — |
| Shifta / Jellen | +0x2D8 | 9 / 0xB | — | `(niveau × 10 + 40) × 30` | ATP ± `(1,3 × niveau + 10) %` (Jellen : `−(niveau + 10) %`) |
| Deband / Zalure | +0x2E4 | 0xA / 0xC | — | idem | DFP, même calcul |
| étourdissement | +0x2F0 | 0x14 | 0x4000 | `power` | immobile |

Source : corps prouvés 8C046A14 à 8C047794 (`tests/mwshc/units/TObjAction_8C043774.cpp`). Les
valeurs de type suivent l'énumération 6x0C de newserv (fait cité dans `symbols/field-names.csv`).

## 5. Données et globales

### 5.1 Tables de facteurs du joueur (`build/baserom.bin`, analyse certaine)

| Adresse | Nom | Valeurs | Usage |
|---|---|---|---|
| 8C2F2E0C | `attack_power_table` | 0,9 ; 1,7 ; 0,5 | `k` des dégâts : normal, fort, spécial |
| 8C2F2E18 | `attack_hit_factors` | 1,0 ; 0,7 ; 0,5 \| 1,0 ; 1,3 ; 1,69 | trois facteurs de précision par type, puis (en +0xC) trois facteurs par étape de combo |

`symbols/globals.csv` déclare 8C2F2E18 `attack_hit_factors` en `f32[6]` : les trois derniers mots
sont la table de combo que la preuve nomme localement `attack_combo_factors` (8C2F2E24). Précision
d'un coup fort au 3e coup du combo : `0,7 × 1,69`.

### 5.2 Globales de combat

| Adresse | Nom | Rôle |
|---|---|---|
| 8C480EC0 | `difficulty` | 0..3 ; 3 = Ultimate (plafonds, critique × 500, Megid) |
| 8C2EE530 | `ver2_features_enabled` | 1 constant ; règles Ver.2 (immunités PK, bonus Ultimate) |
| 8C42D820 | `battle_mode` | mode bataille (vols entre joueurs) |
| 8C42D95C | `battle_rules` | règles de bataille ; bonus de technique |
| 8C527F40 | `challenge_mode_ctrl` | non nul en défi (Reverser interdit, bonus défi) |
| 8C428D48 | `local_slot` | joueur local |
| 8C4ED300 | `is_in_quest` | Reverser en Ultimate |
| 8C428B00 | `game_random_seed` | graine commune ; les ennemis l'ajoutent à leur id pour semer +0x1D4 |
| 8C47FCC4 | `tech_level_params` | tampon unique de `tech_get_level_params` |
| 8C47FCC0 | `technique_rel` | `TECHNIC.REL` chargé |
| 8C47FD04 | `tech_bonus_battle` | bonus de puissance par technique (bataille) |
| 8C47FD50 | `tech_bonus_challenge` | idem (défi) |
| 8C47FD9C | `tech_bonus_mode` | 1 bataille, 2 défi |
| 8C310708 | `tech_level_forms` | {base, pas} par technique au-delà du niveau 15 |
| 8C310754 | `tech_battle_scales` | {échelle de puissance, multiplicateur de coût} en bataille |
| 8C47FE00 | `tech_hit_targets` | cibles collectées par une technique (16) |
| 8C47FDC0 | `tech_hit_values` | données associées (sphère) |
| 8C4EC440 | `battle_params` | `BattleParamEntry*.dat` de la difficulté (stats, attaques, résistances, mouvements des ennemis) |
| 8C4EC444 | `battle_param_stats` | sous-table stats (pas 0x24) |
| 8C4EC448 | `battle_param_attacks` | sous-table attaques (pas 0x30) |
| 8C4EC44C | `battle_param_resists` | sous-table résistances (pas 0x20) |

Sources : `symbols/globals.csv` ; usages lus dans les preuves citées. Le semis
`PSOV2Encryption_init(+0x1D4, id + game_random_seed)` est lu dans 8C012AA8
`TObjEnemy_init_from_enemy_entry` (`build/src/game/units/TObjAction_8C012008.c`, probable) ; le
constructeur de `TObjAction` sème avec l'id seul (`build/src/game/units/TObjAction.c`).

## 6. Structures et offsets

### 6.1 `TObjAction` (champs de combat)

Source : `tests/mwshc/units/TObjAction_8C043774.cpp` (prouvé pour les offsets), noms de
`symbols/field-names.csv`.

| Off | Nom | Type | Rôle |
|---|---|---|---|
| +0x20 | `entity_id` | u16 | id (§1.1) |
| +0x34 | `entity_flags` (game_flags) | u32 | bits §6.3 |
| +0x3C | `pos` | Vec3f | position |
| +0x64 | `angle_y` | s32 | orientation (0x10000 = tour) |
| +0xDC | `spheres` | HitSphere * | sphères de collision (pas 0x2C) |
| +0xE0 | `sphere_count` | s32 | |
| +0x184 | `stats` | ActStats * | stats de base |
| +0x198 / +0x19A | `max_hp` / `max_tp` | s16 | |
| +0x1A2..+0x1A8 | `base_atp`, `base_atp_range`, `base_evp`, `base_dfp` | s16 | valeurs sans états |
| +0x1AA..+0x1B4 | `cur_atp`, `cur_atp_range`, `cur_evp`, `cur_dfp`, `cur_ata`, `cur_lck` | s16 | valeurs de combat |
| +0x1B6 | `killer_entity_id` | u16 | dernier attaquant (6x89) |
| +0x1B8 | `hit_flags` | u32 | 1 direct, 2 à distance, 4 coup typé |
| +0x1C0..+0x1C8 | (sans nom) | s16 ×5 | dégâts élémentaires ajoutés par l'attaquant (feu, foudre, glace, ténèbres, lumière) |
| +0x1CA..+0x1D2 | `efr`, `eth`, `eic`, `edk`, `elt` | s16 | résistances (%) |
| +0x1D4 | `crypt` | PSOV2Encryption (0xE8) | générateur de `entity_rand_float` |
| +0x2BC | `attribute_flags` | u32 | 1 natif, 2 bête, 4 machine, 8 sombre |
| +0x2C0 | `status[5]` | StatusSlot ×5 (0xC : type, mult, frames) | permanent, temporaire, attaque, défense, étourdissement |
| +0x2FC | `b_2FC[3]` | {u8 genre, s8 %} | bonus contre un genre d'ennemi (arme) |
| +0x302 / +0x304 | `weapon_special_type` / `weapon_special_amount` | s16 | spécial de l'arme |
| +0x306 | `local_attacker_id` | u16 | dernier coup du joueur local |
| +0x308 | `player_type` | s16 | §1.2 |
| +0x318 | `velocity` | Vec3f | recul |
| +0x324 | `center` | Vec3f | point des effets |
| +0x330 / +0x332 | PV / TP courants | s16 | |
| +0x334 | `target` | TObjAction * | cible de l'IA |
| +0x33C | `bp_attack` (`atk_params`) | * | `range` +0x08 (f32), `angle` +0x0C |
| +0x340 | `bp_resist` | * | résistances de l'ennemi |
| +0x34C | `sent_status_bits` | u32 | états déjà envoyés |

`ActStats` (+0x184) : `atp` +0, `mst` +2, `evp` +4, `hp` +6, `dfp` +8, `ata` +0xA (× 10), `lck` +0xC,
+0x0E (résistance aux états des spéciaux 7, 8, 12 : sens probable), `height` +0x10, recul +0x14,
`level` +0x18, `exp` +0x1C, `meseta` +0x20.

### 6.2 `HitSphere` (pas 0x2C)

| Off | Rôle |
|---|---|
| +0x00 | position locale (Vec3f) |
| +0x0C | rayon (ajouté à la portée) |
| +0x18 | drapeaux : 0x8000000 « touchée ce coup », 0x4000000 intangible, 0x100 sans dégâts (avec 0x4000000 dans `receive_attack`), bits 1..2 camp (un coup entre sphères de même camp est ignoré dans 8C1EB5B0), 0x4000 testé en PK |
| +0x1C | position monde (Vec3f) |
| +0x28 | défense propre à la sphère (soustraite aux dégâts) |

### 6.3 Bits de `entity_flags` (+0x34) utiles au combat

| Bit | Sens | Niveau |
|---|---|---|
| 0x1..0x20 | poison, paralysie, choc, lenteur, confusion, gel | prouvé (écritures) ; noms newserv 6x0A |
| 0x40 | immunité d'états (objets `TItemLockCountCtrl`) | probable |
| 0x100 | raté | prouvé |
| 0x200 | touché | prouvé |
| 0x400 | gros coup (> 25 % des PV max) | prouvé (écriture) ; effet en aval : hypothèse « renversement » |
| 0x800 | mort | prouvé |
| 0x1000 | fuite (IA) | probable |
| 0x4000 | étourdi | prouvé |
| 0x8000 | immunité au gel | prouvé (test) |
| 0x1000000 | immunité paralysie et choc | prouvé (test) ; sens probable |
| 0x2000000 | caché (pas d'effets visuels ; posé par `TObjPlayer_hide` sur 6x22) | probable |
| 0x4000000 | invincible | prouvé (test) |
| 0x10000000 | coupe les dégâts typés pour une cible distante | inconnu |

### 6.4 Structure d'attaque du joueur (`TObjPlayer` +0x754)

Source : `tests/mwshc/units/player_attack.cpp` (prouvé).

| Off | Champ | Rôle |
|---|---|---|
| +0x00 | `type` | 0 normal, 1 fort, 2 spécial |
| +0x02 | `next_type` | |
| +0x04 / +0x08 | `time` / `base_time` | durée (× 1,25 si type ≠ 0) |
| +0x0C | `flags` | 1 fini, 2 armé, 4 enchaînement, 8 minuterie |
| +0x10 | `step` | étape du combo 0..2 |
| +0x1C | `counter` | minuterie |
| +0x20 | `pos` | point visé |
| +0x30 | `targets` | {count, 10 × {u16 id, s16 sphère}} — c'est `attack_hit_targets` (+0x784) |

Autres champs du joueur : `lock_on` +0x3B8 (`TLockOnCursor`), `tech_state` +0x3BC, `tech_lock_flags`
+0x3CC (bit 2 posé par la quête), palette d'actions +0x4C0, structure de PB +0x418 (jauge +0x458),
`pk_mode` +0x7B0, inventaire +0xBCC (emplacement 1 = mag, 6 = arme). `symbols/field-names.csv`.

### 6.5 `Attack` (argument par valeur)

`{ long type; float power; }`, 8 octets. Voir §4.4 et §8.

## 7. Points d'accroche

| But | Où | Comment | Risque |
|---|---|---|---|
| Changer la formule de dégâts physiques pour tous | 8C0477B8 `TObjAction_take_physical_damage` | patch du corps, ou redirection des entrées slot 24 des vtables qui ne la redéfinissent pas | 18 redéfinitions (conteneurs, pièges, joueur) : le joueur appelle la base, d'autres non |
| Changer les dégâts reçus par le joueur seulement | 8C02C368 `TObjPlayer_take_physical_damage` (32 octets) | remplacer l'entrée slot 24 de 8C26C83C `TObjPlayer` (+0x68) | aussi vt8C283BE0 (même méthode, `symbols/vtables.csv`) |
| Coups normal / fort / spécial | 8C2F2E0C `attack_power_table`, 8C2F2E18 `attack_hit_factors` | changer les flottants dans `.data` | lus aussi par les tirs (`TItemWeapon_fire_shot`) |
| Critique | constantes 200,0 / 500,0 / 1,5 et seuil `min(lck, 100)` dans 8C0477B8 | littéraux flottants du pool de la fonction | pools partagés possibles : vérifier les autres lecteurs |
| Précision | 8C04649C `TObjAction_roll_hit` (slot 29) | patch ou redirection du slot | 11 redéfinitions de slot 23 (à distance) ; 29 a peu d'impl. |
| Spéciaux d'arme | 8C048F80 `TObjAction_receive_player_attack` (slot 26) ; valeurs via 8C077478 `weapon_set_owner_special` | switch sur +0x302 | gros corps (table de sauts possible : `symbols/jump-tables.csv`) |
| Techniques : coût, portée | table 8C310248 (19 × 0x40) ou 8C0ADF80 `tech_get_level_params` | données | le coût est en +0x10, pas +0x14 |
| Techniques : puissance | `TTec*_init_params`, 8C310708 `tech_level_forms`, 8C0B0150 `technique_add_mode_modifier` | données ou corps | une technique peut lire `tech_battle_scales` |
| Ajouter un effet à l'impact d'une technique | slot `on_hit_target` de la classe (ex. 8C0B13B0 `TTecFoie_on_hit_target`) | entrée de vtable de la classe de technique | chaque client l'exécute (6x48) : rester déterministe |
| Nouveau type d'`Attack` | 8C047E80 `TObjAction_receive_attack` | étendre le `default` (types 13, 14, ≥ 21 rendent 0) | redéfinitions du slot 25 (pièges, conteneurs, TEffFreeze) |
| Statistiques d'ennemi | 8C4EC440 `battle_params` après 8C179A10 `battle_param_load` | données du fichier | voir [32-ennemis.md](32-ennemis.md) |
| Jauge de PB | 8C027784 `damage_to_level_ratio` ; 8C184FA0 `photon_gauge_add` | corps courts | 6x39 envoyé à 100 |
| Puissance des PB | 8C169704 `photon_blast_compute_power` | table de sauts 8C169750 sur le type | |
| Afficher / masquer les nombres | slots 31..36 (8C046578 … 8C0467F4) | entrées de vtable | un seul corps chacun |

## 8. Pièges

- **Arguments flottants invisibles dans Ghidra.** `k` (fr4) de `take_physical_damage`, `roll_hit`,
  `try_hit`, `find_hit_sphere` et `roll_hit_from_point` n'apparaît pas dans les appels indirects de
  `build/src/` (`in_fr4`, ou rien). Il faut lire le désassemblage ou la preuve. docs/62 explique
  pourquoi (appels indirects sans modèle d'appelée).
- **`Attack` par valeur.** `receive_attack(this r4, attaquant r5, sphère r6, Attack)` : la structure
  de 8 octets est copiée dans la zone d'arguments sur la pile (`@r15` = type, `@(4,r15)` = puissance),
  pas en registres. Ghidra la montre comme deux scalaires et oublie r4 (docs/45, autour de
  « argument par valeur » ; preuve `tests/mwshc/units/TItemEffHeaven.cpp`).
- **Rendu flottant.** Les fonctions de dégâts rendent un `float` en fr0. Un patch qui rend un entier
  en r0 casse les appelants (`process_attack_hits` convertit fr0 en entier pour la jauge et les
  scores).
- **Aucune écriture de FPSCR** dans ces fonctions (`symbols/fpscr-safety.csv` ne les liste pas).
  Un patch qui passe en double précision (`PR = 1`) doit rétablir FPSCR avant tout `fmul` suivant :
  tout le combat est en simple précision.
- **Déterminisme.** Chaque client rejoue les coups (6x46, 6x48) et tire ses nombres au flux
  `PSOV2Encryption` de la **cible**. Un patch qui consomme un tirage de plus, ou qui n'est appliqué
  que par un client, désynchronise les PV des ennemis (corrigés ensuite par 6x0A). Préférer des
  patchs appliqués sur tous les clients, ou des changements sans tirage. Exceptions mesurées : gel, choc et Megid ne
  sont tirés que chez l'attaquant (gel et choc aussi chez le joueur touché) ; voir doc 270 de pso-v2-ep2.
- **Noms trompeurs des preuves.** `is_npc()` = humain distant (type 2) ; le champ `speed` de
  `TechParams` est le coût en TP ; `cost` ne l'est pas.
- **Tampon unique.** 8C0ADF80 `tech_get_level_params` rend toujours 8C47FCC4 `tech_level_params` : un
  second appel écrase le premier. Copier avant de rappeler (comme les `init_params`).
- **Ordre des noms de technique.** 8C3107F0 `technique_names` ne suit pas l'ordre des ids.
- **Redéfinitions multiples.** Changer le corps de base 8C0477B8 n'atteint pas les classes qui
  redéfinissent le slot 24 sans appeler la base (pièges, conteneurs, `TOVS2Wall01`, `TEffFreeze`) ;
  `symbols/method-names.csv` (slot 24, 18 impl.).
- **Code partagé des vtables.** vt8C283BE0 réutilise les méthodes de `TObjPlayer` (87 slots) :
  rediriger une entrée de 8C26C83C `TObjPlayer` sans l'autre donne deux comportements.
- **Sauts de queue.** `show_miss_at_sphere` finit par un appel terminal au slot 31 ; un détournement
  du slot 31 couvre aussi le slot 30.
- **Plafonds par difficulté.** Plusieurs plafonds dépendent de `difficulty` (×30, ×25, ×20) : un
  patch de difficulté change aussi les vols d'arme.

## 9. Modifier X → regarder Y

- modifier les dégâts physiques (joueur ou ennemi) → 8C0477B8 `TObjAction_take_physical_damage`
  (slot 24) et ses 18 redéfinitions ; facteurs 8C2F2E0C `attack_power_table`.
- modifier la précision ou le taux de critique → 8C04649C `TObjAction_roll_hit`, 8C2F2E18
  `attack_hit_factors` (types et combo), critique dans 8C0477B8.
- modifier les dégâts d'une technique ou leur coût en TP → table 8C310248 (+0x00 puissance, +0x10
  coût) via 8C0ADF80 `tech_get_level_params`, puis `TTec*_init_params`.
- modifier un spécial d'arme (Draw, Charge, Dim…) → 8C048F80 `TObjAction_receive_player_attack`
  (switch sur +0x302).
- modifier un état altéré (durée, chance) → slots 53..61 (8C046A14 … 8C0473EC), chances de gel et de
  choc dans 8C047E80 `TObjAction_receive_attack`.
- modifier la jauge ou la puissance des Photon Blasts → 8C027784 `damage_to_level_ratio`, 8C184FA0
  `photon_gauge_add`, 8C169704 `photon_blast_compute_power`.

## 10. Zones inconnues

- Sens de +0x04 et +0x18 de la table de techniques, et de +0x14 (hypothèse : délai).
- Sens exact des bits 0x400, 0x1000000 et 0x10000000 de `entity_flags`.
- Sens du champ `ActStats` +0x0E (lu comme seuil de résistance par les spéciaux 7, 8, 12).
- Genres d'arme de l'octet +0x136 (multiplicateurs 0,5 et 0,33) : correspondance aux familles
  d'armes non vérifiée.
- 8C168D64 `TPhotonLine_apply_blast_to_targets` et 8C0AF604 `player_collect_technique_targets` ne
  sont pas prouvées ; la règle de pourcentage de chaîne (`pos_z × field_2c × 0,01`) reste à nommer.
- Le chemin exact d'un coup d'arme distante rejoué (`TItemWeapon_attack` → `start_attack` → slot
  d'apply) n'a pas été suivi jusqu'au bout pour chaque famille d'arme.
- Garde (`player_spawn_guard_effect`, phase « shield hit ») : condition de garde non lue.
- Méthode de mort côté joueur (mort, 6x89 / 6x4D, réanimation) : domaine patché des dumps, à lire
  dans le code seul ([31-joueurs.md](31-joueurs.md)).

## 11. Auto-contrôle

20 lignes tirées au hasard (graine 2026, `random.sample` sur les 264 lignes du document qui citent une
adresse), relues contre les preuves, `build/src/` et `symbols/`.

- **19 / 20 justes** : lignes des fonctions 8C04686C, 8C0277BC, 8C0ADF80, 8C169704, 8C168A54, 8C043D18,
  8C428B00, 8C26C83C (méthodes partagées avec vt8C283BE0), 8C4EC440, 8C1AADA8, plages d'identifiants,
  preuves de 8C0AECD4 / 8C0B0150, 8C0AF604 (`@unit-partial`), 8C1ED718 (6x49), semis de 8C012AA8,
  8C07DB3C, 8C04AB34, corps 8C046A14 à 8C047794.
- **1 erreur corrigée** : « 18 classes » dérivées de 8C26D23C ; `symbols/class-hierarchy.csv` en compte 15
  (le 18 était le nombre d'implémentations du slot 24).
- Contrôle complémentaire : chaque nom de tableau (`| adresse | nom |`) comparé à `symbols/` par script :
  0 écart. Niveau « prouvé » comparé à `symbols/proofs.csv` : 18 lignes notées « probable » étaient
  prouvées, relevées en « prouvé ».
