# 42 — Rôles des slots virtuels (phase 10, US3)

_2026-10-17. Chantier US3 de `specs/009-slots-proof-feedback/` (SC-003, research R3).
Copie Ghidra de mesure : `build/ghidra-p10-4`._

Fin de phase 9, 1 669 fonctions portaient un nom structurel `<Classe>_vNN` : la méthode est
placée dans sa vtable, son rôle est inconnu. Un slot se nomme une fois, dans la classe qui le
**définit**. Toutes ses redéfinitions prennent alors le nom.

## Résultat

| Mesure | Avant | Après |
|---|---:|---:|
| Slots nommés (`symbols/slot-names.csv`) | 0 | **140** (objectif ≥ 120) |
| Fonctions renommées (`method-names.csv`, provenance `slot-analysis`) | 0 | **1 199** |
| Noms `_vNN` dans l'export (`functions.csv`) | 1 669 | **470** (−1 199 ; objectif ≥ 800) |
| `coverage.py` : `structural` / `semantic` | 2 454 / 12 774 | 1 419 / **13 809** |

Mesure faite sur `build/ghidra-p10-4` : `ApplyMethodNames.java` puis `ExportFunctions.java`
(1 199 appliqués, aucune création). 164 des 1 199 noms gardent le préfixe d'une classe
anonyme (`vt8C26E5CC_on_attack`) : `coverage.py` les compte encore comme structurels (règle
`^vt[0-9A-F]{8}_`), mais ce ne sont plus des `_vNN`.

- **Cohérence** : pour les 1 199 fonctions, la classe et le slot du nouveau nom sont ceux du
  nom structurel d'avant (`<Classe>_vNN` → `<Classe>_<rôle>`), sans exception.
- **Conflits** : aucun. Aucune fonction nommée n'est aussi tenue par un autre slot.
- **Ignorées** : 5 fonctions à nom `USER_DEFINED` (`manual-labels.txt`), toutes de même rôle :
  `TItemObj_check_count_overflow` (slot 15 `validate`), `TItemObj_vfunc84` (slot 31,
  +0x84), `TItemObj_remove_count` (35), `TItemObj_add_count` (36),
  `TItemObjMoonAtomizer_effect` (42 `use`). Elles confirment ces cinq noms.
- **Déterminisme** : deux exécutions de `pso_gc_match.py` donnent le même fichier.
  `name_functions.py` produit un `function-names.csv` identique à celui d'avant.

## Méthode

### Fichier d'entrée

`symbols/slot-names.csv` : `vtable,slot,name,provenance,confidence,note`.

- `vtable` : la vtable qui **définit** le slot, c'est-à-dire la plus haute de sa chaîne
  (`class-hierarchy.csv`) qui a ce slot. Une vtable coupée par un slot NULL (virtuelle pure)
  compte ses slots au-delà du NULL (couche 5 de `pso_gc_match.py`).
- `slot` : l'**index**, comme le `NN` des noms structurels. Déplacement dans la vtable =
  8 + 4 × slot ; dans Ghidra, `vtable[slot + 2]` ([45](45-codegen-patterns.md) P4.12, P4.13).
- `name` : verbe de rôle sans préfixe de classe. `provenance` : `slot-analysis`.
  `confidence` : `probable` partout.
- `note` : indices vérifiables (adresses, appelants, constantes, chaînes).

### Générateur

`tools/pso_gc_match.py`, couche 4b (`slot_names()`), entre la propagation pso-gc (couche 4)
et les slots après un NULL (couche 5) :

1. pour chaque ligne, contrôle que la vtable définit bien le slot (sinon la ligne est ignorée) ;
2. relève toutes les fonctions tenues à ce slot par la vtable et ses descendantes ;
3. nom = `<Propriétaire>_<rôle>`. Le propriétaire est la plus haute vtable qui tient **cette
   fonction** à ce slot, avec l'identifiant de `ApplyHierarchy.java` (classe de
   `class-hierarchy.csv`, suffixée de la vtable si le nom est partagé, sinon `vt<ADDR>`) ;
4. priorités, de la plus forte à la plus faible : couches précédentes de `method-names.csv`
   (règles et journaux pso-gc, propagation TObject/TSocket), `analysis-names.csv`,
   `sdk-analysis-names.csv`, nom Ghidra `USER_DEFINED`/`IMPORTED`, puis ce nom ;
5. une fonction tenue aussi par un slot non nommé, ou nommé autrement, n'est pas nommée ; le
   journal l'écrit (« conflit slot-names »).

Le nom remplace aussi les noms structurels de la couche 5 (`TObjEneDD_v94`… : 11 lignes
`vtable` de `method-names.csv` deviennent des lignes `slot-analysis`).

`tools/name_functions.py` n'a pas changé : il lit `method-names.csv` sans regarder la
provenance. Toute ligne de ce fichier est « établie » (nom réservé, adresse protégée, jamais
renommée par l'analyse), et seul le motif du nom décide « structurel » ou « sémantique ».

### Indices

1. **Appelants** : appels virtuels `(*(this->obj).vtable[slot+2])(…)` sur un receveur typé de
   la famille, ou `(**(code **)(*(int *)(p + 0x18) + off))(…)`. Le `run_task` de la base dit
   souvent l'état où le slot sert (porte : états 0..3 de `f_00E4` → slots 17..20 ; ennemi :
   `is_dead` → `on_death`, `was_hit` → `on_hit`, `was_missed` → `on_miss`).
2. **Corps des redéfinitions** : même opération sur plusieurs classes (`TFontSmallTask` +
   chaîne `MISS`/`HP`/`TP`/`MESETA`/`EXP` ; `snd_play_se` d'ouverture de porte ;
   `entity_find_nearest_player_in_view` pour `search_target`).
3. **Constantes et sources externes** : les bits de `game_flags` et les codes de statut de
   newserv (`src/CommandFormats.hh`, 6x0A et 6x0C) : `0x100` raté, `0x200` touché, `0x800`
   mort, `0x4000000` invincible, `0x40000` non ciblable ; statuts `0F` poison, `10` paralysie,
   `11` lenteur, `12` confusion, `02` gel, `03` choc, `09/0B` Shifta/Jellen, `0A/0C`
   Deband/Zalure.
4. **Noms déjà établis** : les étiquettes manuelles `TItemObj_*` concordent (voir plus haut).

## Slots nommés

| vtable (classe) — fonctions | slots (fonctions renommées) |
|---|---|
| `8C26D23C` (base des joueurs, ennemis et objets attaquables) — 313 | 22 `find_hit_sphere` (12), 25 `receive_attack` (13), 26 `receive_player_attack` (11), 27 `apply_knockback` (10), 28 `try_hit` (9), 29 `roll_hit` (9), 30 `show_miss_at_sphere` (1), 31 `show_miss_text` (1), 32 `show_damage_number` (1), 33 `show_hp_text` (1), 34 `show_tp_text` (1), 35 `show_meseta_text` (1), 36 `show_exp_text` (1), 37 `search_target` (24), 39 `is_target_in_attack_range` (9), 40 `was_missed` (4), 41 `was_hit` (1), 42 `is_dead` (1), 44 `update_poison` (2), 45 `update_paralysis` (10), 46 `update_slow` (2), 47 `update_confusion` (2), 48 `update_freeze` (11), 49 `update_shock` (4), 50 `update_attack_status` (2), 51 `update_defense_status` (2), 53 `inflict_poison` (9), 54 `inflict_paralysis` (9), 55 `inflict_slow` (9), 56 `inflict_confusion` (9), 57 `inflict_freeze` (9), 58 `inflict_shock` (9), 59 `clear_status_effects` (9), 60 `apply_attack_status` (3), 61 `apply_defense_status` (3), 69 `on_miss` (28), 70 `on_hit` (34), 71 `on_death` (37) |
| `8C26E5CC` (base des armes) — 257 | 49 `on_attack` (69), 50 `update_attacking` (23), 51 `update_idle` (23), 52 `draw_parts` (37), 53 `update_extra` (32), 54 `start_equip_effect` (22), 55 `stop_equip_effect` (7), 57 `on_draw_node` (44) |
| `8C26C7FC` (base des entités) — 107 | 5 `set_state` (22), 6 `init_from_set_entry` (1), 7 `reset` (5), 9 `editor_apply_params` (61), 10 `get_effect_pos` (7), 11 `is_in_view` (4), 12 `is_in_view_range` (1), 13 `get_name` (6) |
| `8C26E500` (TItem) — 65 | 15 `validate` (6), 16 `update_in_inventory` (2), 17 `update_equipped` (9), 18 `set_equip_slot` (2), 19 `equip` (2), 20 `unequip` (2), 21 `apply_bonuses` (2), 22 `remove_bonuses` (2), 23 `refresh_bonuses` (2), 25 `subtract_bonuses` (2), 26 `draw_equipped` (5), 27 `discard` (2), 29 `get_attack_flags` (2), 30 `get_equip_slot` (2), 31 `get_item_data` (7), 32 `refresh_special` (2), 33 `is_identified` (2), 35 `remove_count` (1), 36 `add_count` (1), 37 `feed` (2), 38 `feed_item_data` (2), 39 `trigger_effect` (6) |
| `8C2735E8` (base des portes) — 53 | 16 `update_lock_state` (5), 17 `update_closed` (17), 18 `update_opening` (5), 19 `update_open` (17), 20 `update_closing` (5), 21 `init_lock_params` (4) |
| `8C27516C` (TOKey) — 51 | 16 `check_trigger` (6), 17 `update_on` (13), 18 `update_off` (13), 19 `on_switch_on` (7), 20 `on_switch_off` (7), 22 `send_switch_state` (2), 23 `update_switch` (3) |
| `8C26DCDC` (TObjEneDD) — 50 | 89 `update` (2), 91 `update_phase` (1), 92 `is_phase_change_pending` (1), 93 `run_phase` (14), 94 `update_collision_spheres` (16), 95 `update_collisions` (4), 97 `set_invincible` (1), 98 `clear_invincible` (1), 99 `enable_hit_spheres` (3), 100 `disable_hit_spheres` (1), 101 `make_untargetable` (1), 102 `make_targetable` (1), 106 `add_radar_marker` (1), 107 `update_floor` (3) |
| `8C2735A0` (base des objets de décor animés) — 46 | 15 `update_edit_mode` (46) |
| `8C26D07C` (TEditor) — 39 | 5 `enter` (14), 6 `update_editor` (11), 7 `leave` (14) |
| `8C283678` (TItemEquipBase) — 27 | 42 `on_equip` (8), 43 `on_unequip` (5), 44 `activate` (5), 45 `deactivate` (3), 46 `apply_extra_bonuses` (3), 47 `remove_extra_bonuses` (3) |
| `8C272C8C` (racine à vptr +4) — 25 | 1 `update` (13), 2 `draw` (12) |
| `8C270240` (TObjContainerBase) — 24 | 86 `open` (8), 87 `update_lock_on` (8), 88 `draw` (8) |
| `8C272D20` (base Shark/Beast/Dimedian) — 22 | 89 `update_appear` (4), 90 `update_vanish` (2), 94 `play_attack_se` (4), 95 `play_hit_se` (4), 96 `play_death_se` (4), 98 `update_edit_mode` (4) |
| `8C274D0C` (TShopWindowBase) — 19 | 5 `update_state` (19) |
| `8C27E130` (TObjQuestColBase) — 14 | 15 `check_trigger` (7), 16 `on_trigger` (7) |
| `8C274CE4` (TShopSequence) — 13 | 6 `begin` (7), 7 `finish` (6) |
| `8C27FDF8` (TItemShoot) — 13 | 5 `update_flight` (13) |
| `8C2732A4` (TItemObject) — 12 | 42 `use` (12) |
| `8C283FCC` (TItemTimerEvent) — 12 | 5 `on_tick` (9), 6 `advance_timer` (3) |
| `8C271314` (techniques) — 10 | 5 `on_hit_target` (10) |
| `8C26D6EC` — 8 | 14 `on_player_action` (8) |
| `8C271724` (techniques) — 7 | 7 `on_hit_target` (7) |
| `8C26C4FC` (TObjEnemy) — 6 | 86 `restore_state` (4), 87 `apply_saved_state` (1), 88 `init_from_enemy_entry` (1) |
| `8C276698` (TObjNpcBase) — 6 | 96 `play_talk_se` (6) |

Le détail des indices est dans la colonne `note` de `symbols/slot-names.csv`, recopiée dans le
commentaire de plateau de chaque fonction.

## Impasses

Slots laissés anonymes (les plus gros d'abord ; 470 noms `_vNN` restent sur 225 slots) :

- **`vt8C26D23C` 66, 67, 68** (15, 14, 10 fonctions) : changements de phase d'IA (retour au
  repos, poursuite, réaction à une commande réseau qui pose la cible +0x354). Les phases
  diffèrent d'un ennemi à l'autre ; aucun appelant commun ne fixe le rôle.
- **`vt8C26D23C` 24** (18) : la base calcule des dégâts physiques (bonus d'attribut selon
  `f_02BC`) et rend un `double`, mais les conteneurs et pièges le redéfinissent en « se
  briser » (`TContainerAncient01_v25` l'appelle avec 1.0). Rôles divergents.
- **`vt8C26D23C` 23** (11) : test de touche depuis un point (r7) ; trop proche de 29, sans
  appelant typé.
- **`vt8C26D23C` 43** (bit `0x1000`, inconnu aussi de newserv), **52** (remise en ordre des
  statuts), **76**, **20**.
- **`vt8C26E5CC` 48, 56, 58** : 48 tire un projectile au point donné (appelé par 28 et 49),
  mais n'a que 2 implémentations et un corps de 840 octets non relu ; 58 est appelé par
  `sub6x9C_handler` (statuts en Ultimate) sans rôle clair.
- **`TItem` 24, 28, 40, 41** : 28 joue un effet de bouclier ou une attaque d'arme selon la
  classe (rôles divergents) ; 40 et 41 n'ont qu'une redéfinition peu lisible.
- **`vt8C272D20` 91, 92, 93, 97** : sons et points de mouvement de phases dont le sens
  (2, 3, 5) n'est pas établi.
- **`TObjNpcBase` 94** : choix d'animation, sens incertain.
- **Slots propres à un ennemi** (`TObjEneMe1Canadin` 110–122, `TObjEneMe3Shinowa` 110–121,
  `TBoss2Mine` 110–111, `TOMine` 86–99, `TOTrap` 86–93) : deux à cinq fonctions chacun,
  machines d'état internes ; non relus.
- **`vt8C275348`** (vptr +0x14, 9 slots à 3–5 fonctions), **`vt8C270F84`**,
  **`vt8C273B64`**, **`TFogCtrl`**, **`TObjWarpBase`** : non relus faute de temps.

## Auto-contrôle (20 slots, graine 2026)

Tirage : `random.Random(2026).sample` sur les 140 lignes de `slot-names.csv`. Chaque slot est
relu sur toutes ses implémentations (7 au plus), dans `build/decomp` et le désassemblage.

| Slot | Nom | Impl. relues | Verdict |
|---|---|---:|---|
| `8C26C4FC`/86 | `restore_state` | 4 | conforme : TObjEnemy → slot 87 ; TObjEneDD/TObjEnemyCustom gardent la phase ; Volopt vide |
| `8C26C4FC`/88 | `init_from_enemy_entry` | 1 | conforme : entrée d'ennemi (id, positions, angles, paramètres 1..7, vague) |
| `8C26D23C`/30 | `show_miss_at_sphere` | 1 | conforme : appel terminal du slot 31 avec la sphère r5 |
| `8C26D23C`/35 | `show_meseta_text` | 1 | conforme : chaîne `MESETA` (8C2FD632) |
| `8C26D23C`/36 | `show_exp_text` | 1 | conforme : chaîne `EXP` (8C2FD639) |
| `8C26D23C`/41 | `was_hit` | 1 | conforme : `game_flags & 0x200` (newserv : touché) |
| `8C26D23C`/44 | `update_poison` | 2 | conforme : bit 1, particule 0x25 ; TObjPlayer filtre hors terrain |
| `8C26DCDC`/92 | `is_phase_change_pending` | 1 | conforme : `f_0390 != phase` |
| `8C26DCDC`/97 | `set_invincible` | 1 | conforme : bit `0x4000000` sur l'entité et ses sphères |
| `8C26DCDC`/101 | `make_untargetable` | 1 | conforme : slots 97 + 100 et bit `0x40000` |
| `8C26E500`/23 | `refresh_bonuses` | 2 | conforme : slots 22 puis 21, PV/PT restaurés |
| `8C26E500`/32 | `refresh_special` | 2 | conforme : bit 0x80 de `special` selon le slot 33, `weapon_set_owner_special` |
| `8C26E500`/33 | `is_identified` | 2 | conforme : `item_is_identified` sur l'ItemData du slot 31 |
| `8C272C8C`/2 | `draw` | 7 sur 12 | conforme : projections, `draw_8C04B714`, textes ; 2 vides |
| `8C272D20`/98 | `update_edit_mode` | 4 | conforme par l'appelant (`run_task` en mode édition) ; 4 corps vides |
| `8C2735E8`/18 | `update_opening` | 5 | conforme : avance jusqu'à la fin puis état 2 |
| `8C2735E8`/21 | `init_lock_params` | 4 | conforme : `f_0100 = event_id`, mode 1/2/3 |
| `8C27516C`/23 | `update_switch` | 3 | conforme : `TOKey_update_switch_state` puis slot 17 ou 18 |
| `8C27E130`/16 | `on_trigger` | 7 | conforme : `TQuestThread_create_stage(event_no)` (6 impl.), base vide |
| `8C283678`/43 | `on_unequip` | 5 | conforme : arme (`weapon_motion_type`), mag (efface les photon blasts) ; réserve : `TItemProUnit_v43` ne fait que rappeler le slot 18 |

**Résultat : 20/20 conformes**, une réserve de précision. Biais : 9 des 20 slots n'ont qu'une
implémentation ; leur nom repose sur un seul corps et ses appelants.

## Points à vérifier

- Après régénération complète, `ApplyMethodNames` doit annoncer environ 1 199 noms de plus et
  `coverage.py` environ 1 035 noms sémantiques de plus.
- `infer_signatures.py`, `signatures/synth.py`, `gen_sources.py`, `match_candidates.py` lisent
  la colonne `class` de `method-names.csv` : 1 199 lignes de plus, dont la classe est celle du
  nom structurel d'avant.
- Les noms génériques (`update`, `draw`, `open`) restent uniques par classe ; aucun suffixe
  d'adresse n'a été nécessaire.
