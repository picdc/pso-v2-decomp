# 38 — Rôles des champs, suite (phase 9, chantier US3)

_2026-10-17. Tâche T005 de `specs/008-sdk-residue-reading/tasks.md` (US3, R3, SC-003)._

Suite de [26](26-field-roles.md) et [33](33-field-roles-2.md) : même méthode (lecture des accès
dans l'export Ghidra, fusion comme source `analysis`). Cette fois, la priorité va aux champs **lus
et testés** par le code (compteurs, curseurs, indices, identifiants, drapeaux de validation,
paramètres de commandes) plutôt qu'aux arguments des fonctions Ninja. La famille « arguments du
SDK » des phases 6 et 8 est épuisée (§ 4).

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | 594 → **1 021** lignes, provenance `analysis` | à la main (lecture du code), assemblé par `build/p9-us4/mk.py` |
| `tools/field_names.py` | quand le nom retenu d'un champ est écarté parce qu'il est déjà pris dans la chaîne de classes, le nom candidat suivant est essayé (§ 5) | modifié (fonction `_build_choice` extraite de `resolve`) |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |

`tools/class_layouts.py` n'a pas été modifié.

## Résultat

| Mesure | Avant (HEAD 2063f66) | Après |
|---|---|---|
| champs nommés (`field-names.csv`) | 1 003 | **1 429** (+426) |
| dont provenance `analysis` | 594 | **1 021** (+427 lignes ; une remplace un nom `pointee-type`) |
| classes touchées | — | 127 |
| noms d'autres sources perdus ou changés | — | **0** (un seul nom gagné en plus par la correction d'outil : `TObjDoor.door_plate_num`) |
| `class_layouts.py` : noms refusés | 0 | **0** |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (75 913 assertions gcc ; redéfinitions 0 erreur) |
| `check_types.py`, `data_tables.py --check`, `check_globals.py` | OK | **OK** |
| accès de l'export réécrits par les nouveaux noms (`rename_export.py`, méthodes à `this` typé) | — | **3 714** accès dans 911 fonctions |

SC-003 : **+426 champs (objectif +400), 1 429 au total (objectif 1 403)**.

## 1. Méthode

Outils (non versionnés) dans `build/p9-us4/`, repris de `build/p8-us4/` (`rank.py`, `pat.py`,
`show.py`, `fn.sh`, `body.sh`, `dv.py`, `mk.py`, `rename_export.py`, `gen.py`) et complétés :

- `notescan.py` : pour chaque champ anonyme, cherche son décalage (`+0xNNN`) dans la note
  `analysis-names.csv` d'une fonction qui y accède. Les lecteurs C et D de la phase 8 avaient
  décrit beaucoup de champs dans leurs notes sans les nommer ; 263 champs ressortent, dont la
  plupart ont été relus puis nommés. Même passe (`notescan2.txt`) sur les notes des lecteurs E et F
  de cette phase (`build/p9-us2`, `build/p9-us3`, lus seulement) : 77 champs, caméra et
  fenêtres surtout ;
- `accessor.py` : petites fonctions nommées qui n'accèdent qu'à un champ anonyme (accesseurs,
  `*_confirm`, `*_cancel`, `*_set_*`) ;
- `argscan.py` : champs passés directement à une fonction dont le rôle du paramètre est connu
  (`get_entity_by_id`, `switch_flag_is_set_current_floor`, `quest_flag_get`, `snd_play_se`,
  `TParticleCtrl_create*`, `player_add_stat_*`, `TWindowBase_close_and_destroy`) ;
- recherche des `njPrint` / `sprintf` / `debug_printf` qui affichent un champ anonyme (étiquettes
  de débogage que la source `debug-label` ne reconnaît pas : formats sans `"%s : "`, arguments
  passés par la pile, tables de textes) ; les textes de `language_text` et les chaînes sont lus
  dans `pso-ram.bin` (`txt.py`) ;
- structures de newserv pour les copies de commandes et les tables de paramètres :
  `G_WalkToPosition_6x40`, `G_IntraMapWarp_6x55`, `G_NPCControl_6x69`,
  `G_DragonBossActionsT_6x12`, `EnemySetEntry` / `ObjectSetEntry`, `ItemPMT` (`Weapon`, `Mag`),
  `AttackData` / `ResistData` (`BattleParamsIndex.hh`) ;
- `chk.py` : contrôle de chaque lot avant l'assemblage (champ existant et anonyme, largeur, nom
  unique le long des ancêtres et descendants, doublons) ; `families.py` : comptes du § 2.

Règles inchangées : pas de nom vague (`state`, `flags`, `value`, `data`…), nom unique dans la
chaîne de classes, largeur compatible, `probable` par défaut, note citant fonctions et adresses,
clé de classe = nom actuel ou `vt8CXXXXXX`. Quelques noms de rôle d'automate (`ai_state`,
`prev_ai_state`) ne sont donnés que lorsqu'une fonction `*_change_state` / `*_set_state` lue
dans le code écrit l'indice et appelle le gestionnaire d'entrée de l'état.

## 2. Familles et part mécanique

Comptes de `build/p9-us4/families.py` sur les 427 lignes ajoutées :

| Famille | Champs | Exemples |
|---|---|---|
| fenêtres et séquences d'interface | 111 | `TWindowMenu` (`menu_flags`, `item_count`, `item_capacity`, `cursor`, `item_entries`, `scroll_range`, `title_label`), `TWindowMenuIconLine`, `TWindowMessage` (`first_line`, `current_line`, `scroll_target_y`), `TWindowAddition` (`half_width/height`, `scroll_x/y`), `TWindowInputNumber` (`digit_count`, `current_digit`, `min/max_value`, `input_value`), sélection de mots `TWindowDD` (`list_depth`, `list_windows`, `current_list_id`, `message_word_count`), `input_flags` (bit 1 validé, 2/4 annulé) de neuf sous-fenêtres, boutiques et banque (`deposit_quantity`, `confirm_menu`, `shop_player`) |
| outils de débogage (éditeurs) | 67 | `TGroupSetEditor` / `TGroupEnemySetEditor` (`pos_x..`, `ang_y/z`, `scl_x..`, `work_2..5`), `TLightEditor` (direction, intensités, couleur, ambiante), `TCameraEditor` (`cam_pos`, `cam_target`, `col_pos`), `TFogEditor`, `TParticleEditor`, `TSeqVarsEdit`, traces mémoire `vt8C26C4C4` |
| ennemis et boss | 59 | Dark Falz (`anim_index/frame/speed/cycle_done/loop_mode`, cases `cell_x/z`, `action_id`), dragon (`battle_stage`, `action_x/z` de 6x12), De Rol Le (`action_script_index`), `TObjEneDD_ST` (cible, direction, distance, test de visibilité), entités parentes (`parent_entity_id`) |
| joueur, PNJ et base des entités | 57 | `TObjPlayer` (palettes d'action, `pk_mode`, `return_to_hunter_guild`, `shrink_*` des opcodes de quête, `attack_type`), `vt8C26D23C` (`floor_normal_*`, `num_kills`, `weapon_special_*`, `pad_state`), `vt8C26C7FC` (`room_id`, `wave_number`, `set_entry`), `TNpcPlayer` (`ai_state`, `ai_mode`, `leader_ctrl`, `self_ctrl`, `anchor_pos_*`), `TObjMotion` (`NJS_MOTION_LINK` du fondu, `motion_loop_mode`) |
| objets de carte et divers | 52 | interrupteurs (`switch_id`, `switch_on`), étiquettes `v09` (`key_id`, `door_id`, `event_no`, `label_id`), tombe du mode challenge (`fail_count`, `death_time`, lignes de texte), montée de niveau (`level_up_atp..tp`), portes de la ville (`open_amount`, `open_limit`) |
| objets, armes et équipement | 36 | bonus d'équipement `TItemEquipBase` (`bonus_stat_*`, `bonus_min_atp`, `bonus_resist_*`, matériaux), armes (`grind`, `max_grind`, `special`, `photon_color`, effets aléatoires des cannes), `TItem.inventory_flags`, `TItemMag.pmt_*` |
| techniques et photon blasts | 28 | `TEffect.speed`, `vt8C271724` (`travel_range`, `travel_distance`, `prev_pos_*`, `tech_level`, `effect_level`, `effect_tier`), photon blasts (`caster_entity_id`, `caster`), `vt8C2790A8.particle_*` |
| caméra | 17 | `TCameraCtrl` (`eye_*`, `look_*`, `goal_eye_*`, `goal_look_*`, facteurs de lissage, secousse `quake_*`) |

| Nature de l'indice | Champs |
|---|---|
| lu et testé dans le code (comparaisons, compteurs, indices, copies de commandes et de tables) | **324** (76 %) |
| valeur affichée par le jeu (`njPrint`, `sprintf`, textes) | 79 (19 %) |
| argument d'une fonction de rôle connu, sans autre lecture (`switch_flag_is_set`, `TParticleCtrl_create`, `snd_play_se`, `quest_flag_get`, `photon_create_particles`) — part mécanique | **24** (6 %) |

La part mécanique est très inférieure à la moitié des ajouts (règle de la tâche). Aucune ligne
ne vient des arguments couleur/position des fonctions Ninja (§ 4).

## 3. Exemples de lecture

- **`TObjMotion` +0x11C..+0x128** : `TObjMotion_change_motion` (8C01C9E8) range le mouvement et la
  trame courants puis le nouveau mouvement et 0.0 ; `draw_model_8C01CD20` passe `&f_011C` à
  `draw_object_tree_with_wrap` quand le bit 4 de +0xE8 est posé. C'est un `NJS_MOTION_LINK`
  (`motion[2]`, `frame[2]`) : `link_motion_from/to`, `link_frame_from/to`.
- **`TItemEquipBase` +0x144..+0x1BA** : `TItemEquipBase_v21` (8C20A0DC) ajoute +0x144..+0x150 au
  joueur par `player_add_stat_atp/mst/evp/hp/dfp/ata/lck`, +0x168..+0x16C à `bp_attack[0..2]`
  et +0x198..+0x1A2, +0x1B4 à `bp_resist` (ordre `AttackData` / `ResistData` de newserv).
- **Armes `vt8C26E5CC` +0x1E4..+0x20C** : le constructeur lit `data1[3]` (meulage), `data1[4]`
  (spécial, bit 0x80) et les octets +0x10/+0x11/+0x12 de l'entrée ItemPMT (`max_grind`,
  `photon`, `special` de newserv, décalages DC v2 avec un identifiant de 4 octets).
- **`TWindowSetLevelUp`** : les étiquettes `language_text[0xB][0xE8..0xEC]` lues dans le dump
  sont « ATP », « DFP », « MST », « ATA », « EVP » ; l'ordre des champs suit l'affichage.
- **Photon blasts** : les sept `TPhoton*_ctor` lisent l'identifiant du lanceur en +0xC de leur
  description, appellent `photon_create_particles(n, id)` et `get_entity_by_id(id)` puis
  recopient son angle.

## 4. Impasses

- **Famille SDK épuisée** : `gen.py` ne trouve plus que 97 candidats, dont 95 portent un nom
  déjà pris dans la chaîne (`pos_x`, `model`, `texlist`… des ancêtres) ; les deux restants
  (`TObjGoalWarpAncient` +0x114/+0x118, mouvements supplémentaires) auraient demandé `motion2`.
- **Automates sans rôle sûr** : `TShopWindowBase`+0x24 (231 accès, étape de séquence de
  boutique), `TObjEnemy`+0x356/+0x358 (compte à rebours générique et sa recharge), `TObjMotion`
  +0xE8 (drapeaux de lecture), `TWindowChat`+0x22, `TCineCtrl`+0x30 : laissés, comme aux phases 6
  et 8.
- **`TObjLight` +0xE8..+0x100** : recopiés dans la liste des lumières par
  `light_list_add_from_object`, mais calculés depuis les paramètres d'objet (newserv : « Light
  collision », paramètres TODO) ; position/couleur non prouvées.
- **`TObjPlayer`** : +0x39C (la seule écriture de `sub6x40_handler` est dans une branche morte qui
  y met `pos.z`), +0x580..+0x588 (remis à 0 par `sub6x4E_handler`), +0x3B0 (bit 8 posé quand
  `player_clamp_stats_to_class_max` corrige une valeur ; mot entier non compris), +0x6B2 / +0x574
  (`unknown_a2` des commandes 6x2C / 6x52 chez newserv).
- **`TCameraCtrl` +0x68 / +0x70** : mis à 0 par la secousse, seul +0x6C est nommé
  (`quake_offset_y`) ; +0xEC..+0xF4 (copie de l'œil) sans rôle établi.
- **`TParticleCtrl` +0x20..+0x28** (« accumulateur » remis à 0/0/1.0 par `TParticleCtrl_set_entry`),
  `TBoss2DeRolLe` (96 flottants, peu de fonctions nommées), `TNpcPlayer` +0x60 (remis à 0 à chaque
  changement d'état, compteur probable non prouvé) : laissés.
- **Nom pris par une autre source** : `TObjDoor`+0x108 recevait `plate_num` (étiquette de
  débogage, rang supérieur) déjà utilisé par `vt8C26D6EC`+0x90 ; `field_names.py` écartait le
  champ sans essayer le nom `analysis` (`door_plate_num`). Corrigé (§ 5).

## 5. Correction d'outil (`tools/field_names.py`)

Dans `resolve`, le calcul d'une ligne à partir d'un nom candidat est extrait dans
`_build_choice(by_field, k, best, others, conflicts)` et les autres noms candidats de chaque champ
sont gardés (`alts`). Quand la boucle d'unicité écarte un champ (cas « ecarte » : ni préfixe de
contexte ni numérotation possibles), le nom candidat suivant est essayé au lieu de supprimer le
champ ; la note dit `nom suivant`. Sur les entrées actuelles, la sortie est identique à l'octet à
celle de l'ancienne version sauf une ligne ajoutée (`TObjDoor.door_plate_num`), vérifié en
exécutant l'ancienne copie (`build/p9-us4/orig/field_names.py`) sur les mêmes entrées.

## 6. Vérifications et auto-contrôle

```text
python3 build/p9-us4/mk.py                                   # 1021 lignes
python3 tools/field_names.py && python3 tools/class_layouts.py   # x3
  field-names d30d189a..  classes.h 02ed5faa..  class-fields 9073479a..   (identiques aux 3 tours)
python3 tools/class_layouts.py --check   -> 75 913 assertions, 0 erreur ; redefinitions 0 erreur
python3 tools/check_types.py             -> OK (0 erreurs)
python3 -I tools/data_tables.py --check  -> OK ; python3 tools/check_globals.py -> OK
```

**Indépendance vis-à-vis de l'export** : `build/p9-us4/rename_export.py` copie `build/decomp` et y
remplace, dans chaque méthode dont `this` est typé, `this->f_XXXX` par le nouveau nom (426 noms,
3 714 accès dans 911 fonctions) ; `field_names.py --decomp build/p9-us4/decomp-named --out
build/p9-us4/fn-named.csv` donne un fichier **identique à l'octet** à `symbols/field-names.csv`
(md5 d30d189a…).

**Auto-contrôle** (20 nouveaux noms tirés au hasard, graine 9) : 20/20 fondés sur une lecture
visible (`particle_count`, `caster`, `effect_level` ×2, `cursor_column`, `switch_on`,
`palette_action_type`, `scl_z`, `scroll_y`, `bonus_min_atp`, `level_up_ata`, `caster_entity_id`,
`hidden_x`, `bonus_stat_ata`, `player_set_id`, `parent_entity_id`, `entry_id`, `first_line`,
`fog_entry_no`, `shrink_scale_y`).

**Noms fragiles**, à relire en priorité :

- `action_palette` / `alt_action_palette` (`TObjPlayer` +0x4C0/+0x4E4) : la seconde palette est
  choisie par le bit 0 d'un état par joueur ; son usage en jeu (palette secondaire tenue par une
  gâchette ?) n'est pas établi ;
- `pending_effect_number` / `effect_number` / `effect_number_range` (`vt8C26E5CC` +0x210..+0x218) :
  rôle déduit des cannes (`TTecFoie_create(…, effect_number)`) et de l'envoi 6x61 ;
- `first_line` / `current_line` (`TWindowMessage`) : tampon circulaire de lignes, sens
  « première ligne visible » déduit de `TWindowMessage_update` ;
- `wave_number` (`vt8C26C7FC` +0x2E) : écrit depuis `EnemySetEntry` seulement ; pour les objets la
  valeur n'est pas lue ;
- `battle_stage` (`TBoss1Dragon` +0x698), `center_height` (`TObjEneMe1Canadin` +0x414),
  `char_slot_data` (`vt8C26D23C` +0x348, bloc 8C439A80 non identifié) ;
- `leader_ctrl` / `self_ctrl` / `anchor_pos_*` (`TNpcPlayer`) : sens déduit des arguments de
  `sub6x69_handler` (newserv : *player to follow*, *npc_entity_id*) ;
- `ai_state` / `prev_ai_state` : rôle d'indice d'automate, nom générique assumé ;
- `anim_cycle_done` (Dark Falz) et `quake_offset_y` (caméra) ;
- `door_params` (portes de la ville) et `part_models` / `part_texlists` (`TOExplosiveMachine`) ;
- `photon_color` (`vt8C26E5CC` +0x20C) : nom de newserv (`photon`), sans lecture de son usage.

## Commandes

```bash
python3 build/p9-us4/rank.py                       # classement (rank.txt, access.pkl)
python3 build/p9-us4/notescan.py > build/p9-us4/notescan.txt   # champs decrits dans les notes
python3 build/p9-us4/pat.py "Classe+0xOFF;..." 10  # motifs d'acces
python3 build/p9-us4/chk.py                        # controle des lots dec1..dec8
python3 build/p9-us4/mk.py                         # dec*.csv -> symbols/analysis-fields.csv
python3 build/p9-us4/families.py                   # comptes du § 2
python3 tools/field_names.py && python3 tools/class_layouts.py && python3 tools/class_layouts.py --check
python3 build/p9-us4/rename_export.py && python3 tools/field_names.py --decomp build/p9-us4/decomp-named --out build/p9-us4/fn-named.csv
```

(`build/p9-us4/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
