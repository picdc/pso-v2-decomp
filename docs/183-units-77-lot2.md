# Phase 80, lot 2 : TObjEnePanBARA et TItemMag (reprises)

Spec : `specs/079-units-98/`. Consigne : `docs/agents/common.txt`. Plage de patterns : P8.1260 à
P8.1279 (utilisés : P8.1260 à P8.1268).

## 1. Bilan par unité

| Unité | Avant | Après | Gain | Fichier |
|---|---|---|---|---|
| `TObjEnePanBARA` (8C15E0C0-8C161936) | 17/56 | **39/56** | 22 | `tests/mwshc/units/TObjEnePanBARA.cpp` (`@unit-partial`) |
| `TItemMag` (8C07D37C-8C080074) | 34/55 | **51/55** | 17 | `tests/mwshc/units/TItemMag.cpp` (`@unit-partial`) |

Total : 39 fonctions nouvelles, toutes MATCH (`tools/mw_compare.py`). Aucune unité complète.

### TObjEnePanBARA

- Prouvées (22) : `create` 8C15E0C0, destructeur 8C15E5B4, `render` 8C15E91C, `draw_shadow`
  8C15EA6C, `on_death` 8C15EB48 (slot 71), `get_side_position` 8C15ED98, `store_side_position`
  8C15EE50, `move_and_collide` 8C15EF18, `attack_target` 8C15F088, entrées d'états `enter_split`
  8C15F224, `enter_wait` 8C15F34C, `enter_merge` 8C160070, `enter_flinch` 8C1601BC, `enter_dying`
  8C160290, `enter_back_off` 8C1609D4, `enter_melee_attack` 8C160D04, `enter_heal_wait` 8C160F10,
  `enter_rush` 8C161200, `enter_rush_recover` 8C161544, `enter_cast_resta` 8C161694,
  `enter_turn_away` 8C1617E0, et `update_flinch` 8C160214 (déplie `change_state(prev_state)`).
- Disposition corrigée : le côté est +0x39C (`side`) ; +0x3BC est l'autre moitié
  (`TObjEnePanBARA *`, `link_parent(parent, other)`), et non le côté comme le disait la phase 75.
  Ajouts : `prev_pos` +0x48, `spawn_pos` +0x54, `side_pos` +0x3A8, `dock_angle` +0x3B4, ombre +0x3C0,
  `split_hp` +0x3D8, `heal_used` +0x3DC, `turned_away` +0x3E0, `turn_heading` +0x3F0, point du
  corps +0x3FC, fondu `TMaterialFadeAlpha` +0x408 (méthodes +0x20/+0x24), chances Jellen/Zalure
  +0x430/+0x434, dégâts +0x42C.
- Restent (17) : `change_state` 8C15ED10 (quasi, §2) ; 13 mises à jour qui le déplient avec une
  constante (`update_split` 8C15F2BC marqué `near`, plus `update_wait`, `rejoin`, `dock`, `merge`,
  `dying`, `chase`, `back_off`, `melee_attack`, `heal_wait`, `rush`, `rush_recover`, `cast_resta`,
  `turn_to_heading` 8C161898) ; constructeur 8C15E12C (880) et `run_task` 8C15E630 (592), non
  tentés (usage).

### TItemMag

- Prouvées (17) : constructeur 8C07D3C8, `on_equip` 8C07D5A4, `on_unequip` 8C07D680,
  `get_item_data` 8C07D754, `draw_equipped` 8C07D83C, `update_equipped` 8C07D9C4,
  `mag_apply_feed_stats` 8C07E004, `feed_item_data` 8C07E250, `mag_check_evolution` 8C07EAF8,
  `mag_apply_evolution` 8C07EBC4, `mag_evolve_level35_by_stats` 8C07ECF4,
  `mag_get_dominant_stats_mask` 8C07F2A8, `mag_sub_objects_apply_state` 8C07F934,
  `mag_evolve_by_section_id` 8C07F9F0 (déplie `mag_apply_evolution`),
  `mag_roll_activation_chance` 8C07FB6C, `mag_meets_item_requirement` 8C07FE4C, `on_reequip`
  8C07FFF8 (slot 40).
- Formes notables : `MagOwner` devient une classe dérivée de `TObject` (slot 17 `get_area_id`) ;
  le constructeur appelle `mag_stats_init_default` en première instruction du corps (même code
  qu'un membre construit) ; `ShrinkState` (+0x510) et `PbState` avec aides inline (P8.825,
  P8.1264) ; les fonctions appelées par `jsr` sont définies après leurs appelants (P8.420).
- Restent (4) : `mag_cast_support_technique` 8C07E128 (quasi connue, non reprise),
  `mag_check_activation_triggers` 8C07E398 (1 474), `mag_evolve_level50_by_stats` 8C07EDF0 (968),
  `mag_load_model_data` 8C07F400 (1 084), non tentées (usage).
- Aucun nom ni type tiré des dumps.

## 2. Impasses et formes essayées

- **8C15ED10** `TObjEnePanBARA::change_state` (93 octets). L'image lit `prev_state` (+0x390) avant
  `ai_state` (+0x394) et garde 0x390 en r4 ; mwshc lit toujours +0x394 d'abord. Essais de cette
  phase : `ai_state != prev_state` (garde, il donne la forme dépliée d'`update_flinch`), locale `c`,
  locale `p`, les deux locales, `(c = ai_state) != p`, `prev - cur`, `!(==)`, `prev_state` en `int`
  ou `unsigned long`, `long &p = prev_state` (13 octets, adresse gardée au lieu du décalage),
  pointeur sur `ai_state`, `old` lu avant `ai_state = s`, `this->`, compilateurs `r3` et `mars`.
  permute.py : 3 001 essais, 64 octets au mieux par une variante fausse (sémantique cassée).
  Pattern P8.1268 (observé, non prouvé). Cette impasse bloque 13 mises à jour.
- **8C15F2BC** `update_split` : même cause (104 octets). `get_side_position` est définie en fin de
  fichier, sinon mwshc la déplie dans `update_split`.

## 3. Patterns versés dans docs/45

P8.1260 à P8.1268, avec lignes d'index :

- P8.1260 sous-tableau d'une table globale : symbole propre à son adresse (8C322860, 8C322868,
  8C322870).
- P8.1261 `b < a` contre `a > b` entre deux locales.
- P8.1262 `MAX(MAX(a, b), c)` en macro, résultat dans une locale `long`.
- P8.1263 élément relu après une écriture : locale gardée à travers `new`.
- P8.1264 aide inline de sous-structure à paramètre `signed char` : constante -1 partagée.
- P8.1265 `switch ((long)f & 0xF)` avec `case 0:` vide : table depuis 0.
- P8.1266 prédicat `!(x & k)` : `tst #k,r0 ; movt`.
- P8.1267 paramètre `short` / `signed char` : pas d'extension chez l'appelant.
- P8.1268 mémorisation de l'état précédent (observé, non prouvé).

Confirmés sans nouvel identifiant : P8.420 (ordre des fonctions), P8.824 (prédicat inline,
`subc`/`movt`), P8.825, P8.843 (bloc mort après `return` d'un `switch`), P8.1228 (retour 0 en
dernier : `mag_meets_item_requirement` imbrique ses tests), P8.30 (premier local à l'adresse la plus
haute), P2.13 (structure par valeur).

## 4. permute.py

| Fonction | Essais | Résultat |
|---|---|---|
| 8C15ED10 | 3 001 (162 s) | 93 → 64 octets, variante fausse, sans correspondance |

## 5. Points à vérifier par l'agent principal

- `symbols/proofs.csv` : non mis à jour (39 fonctions, deux fichiers existants).
- `symbols/globals.csv` : `TObjEnePanBARA_enemy_params` (8C322838, u32[15]) recouvre trois objets
  des preuves : `panbara_merged_angles` s32[2] (8C322860), `panbara_hit_melee` et
  `panbara_hit_plain` (8C322868 et 8C322870, `{long kind; float damage;}` passés par valeur). Le
  second dépasse la fin de la table (8C322874). Noms locaux de preuve.
- Globales sans nom dans globals.csv, nommées localement : 8C290480 `mag_evolution_levels`
  (seuils 10/35/50), 8C30A598 `TItemMag_name`.
- Champ `TObjEnePanBARA` +0x3BC : class-fields.csv dit déjà `other_half` ; l'ancienne preuve
  l'appelait `side`. Corrigé dans la preuve.
- Noms de slots posés dans les preuves : joueur slot 25 `take_hit(src, a, PanHit)` (comme
  `TObjEnemy` slot 25 de la phase 75) ; `MagOwner` slot 17 `get_area_id` ; `TItem` slots 17
  `update_equipped`, 18 `v18(long)`, 26 `draw_equipped`, 40 `on_reequip`, 42 `on_equip`, 43
  `on_unequip`.
- `MagOwner` : `player_type` +0x308, `shrink` +0x510, `section_id` +0x814, inventaire +0xBCC ;
  `PbState` jauge +0x40 : noms de preuve.

## 6. Usage

- Environ 150 appels d'outils.

## 7. Auto-contrôle (graine 2026)

- 20 fonctions tirées parmi les 39 `@addr` nouvelles (`random.seed(2026)`, `random.sample`) : **20/20
  MATCH**, symbole cohérent avec `functions.csv` (par exemple 8C15EF18
  `TObjEnePanBARA_move_and_collide`, 8C07F2A8 `mag_get_dominant_stats_mask`, 8C07D3C8
  `TItemMag_ctor` → `__ct__8TItemMagFP7TObjectPv`).
