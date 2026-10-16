# 26 — Rôles des champs par lecture du code (phase 6, chantier 3)

_2026-10-16. Tâches T009 à T011 de `specs/005-matching-analysis/tasks.md` (US3, R3, SC-003)._

Les sources automatiques de la phase 5 ([20](20-field-names.md)) s'arrêtaient à 362 noms, dont
176 noms de type (`pointee-type` : `particle_ctrl_2`, `player`, `window_menu`…). Ce chantier
nomme les champs les plus accédés **en lisant leurs accès** dans l'export Ghidra, puis fusionne
ces noms comme une neuvième source.

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | `class,offset,name,type,provenance,confidence,note` — 186 lignes, provenance `analysis` | à la main (lecture du code) |
| `tools/field_names.py` | source `analysis` : prioritaire sur `pointee-type` et les noms numérotés, jamais sur un nom `certain` d'une autre source ni sur un nom `legacy` | modifié |
| `tools/class_layouts.py` | type `f32` → pointeur accepté pour un nom `analysis` ; types prouvés par recompilation (US1) | modifié |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés | **générés** |

## Résultat

| Mesure | Avant (HEAD) | Après |
|---|---|---|
| champs nommés (`field-names.csv`) | 362 | **540** (entre 526 et 544 selon l'état de `function-names.csv`, voir § 5) |
| dont provenance `analysis` | 0 | **186** (162 champs nouvellement nommés, 24 noms de type remplacés) |
| noms `pointee-type` | 176 | 166 |
| confiance des 186 noms `analysis` | — | certain 1, probable 185 |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (74 888 assertions gcc) |
| `check_types.py`, `data_tables.py --check` | OK | OK |
| accès `->f_XXXX` de l'export devenant `->nom` (estimation) | — | **7 873** (dont 542 sur les noms de type remplacés) |

SC-003 : **500 champs atteints** (540). **Noms de type remplacés : 24, pas 60** — objectif non
atteint, voir § 4.

L'export `build/decomp` n'a pas été régénéré (il appartient au pipeline de l'agent principal) :
l'effet dans le C est estimé en comptant, dans l'export canonisé, les accès aux 186 champs
désormais nommés (script `build/p6-us3/rank.py`, même résolution que `field_names.py`).

## 1. Méthode

1. **Classement.** `rank.py` réutilise le parseur de `field_names.py` (export canonisé en
   `f_XXXX`, classe de `this` et de `param_1`) et compte, pour chaque champ, les accès
   `var->f_XXXX`, `((T *)v)->f_XXXX` et `*(T *)(param_1 + 0xNN)`. 6 226 champs sans nom ou nommés
   par type sont classés ; les 400 premiers ont été parcourus par motifs d'accès (`pat.py`).
2. **Indices recherchés**, par ordre de force :
   - copie directe d'un membre de commande typé (`commands.h`) → `certain` (un seul cas :
     `vt8C26D23C`+0x318 `velocity_x` = `G_HitByEnemy_6x4B_6x4C.velocity.x`, que `handler-flow`
     ratait parce que la copie passe par un pointeur local) ;
   - argument d'une fonction Ninja/Katana dont le rôle du paramètre est fixé par le SDK :
     `njSetTexture` (texlist), `njCnkSimpleDrawObject` (modèle), `njCnk*DrawMotion(frame, obj,
     motion)`, `njTranslateEx` (position), `njRotateX/Y/Z`, `njRotateZXY(m, x, y, z)` (angles BAMS),
     `njScaleEx` (échelle), `njSetConstantMaterial` (NJS_ARGB), `njSetQuadTexture` (alpha),
     `njMultiMatrix`, `njProjectScreen`, `snd_play_se(id, &pos)` ;
   - structures newserv : `EnemySetEntry` / `ObjectSetEntry` (`Map.hh`) recopiées par
     `TObjEnemy_v88` 8C012AA8 et `TObjCollision_ctor` 8C0102E4 (décalage −4 cohérent sur
     index, entity_id, room, pos, param1..7) ; `CharacterStats`/`PlayerStats` lus par 8C044000 ;
   - formules et constantes : `max_hp = stats.hp + level + bonus_hp`, test de touche
     `ATA − EVP×0,2` (8C04649C), FOV 0x3555 écrit dans `NJS_CAMERA.ang` (+0x1C) ;
   - valeurs des 23 dumps (`dv.py`) : centre = position + 12,5 en y, emplacements d'équipement ;
   - textes d'interface lus dans `pso-ram.bin` (table `*(*(8C477C80)+0x2C)`) pour les fenêtres ;
   - identifiants passés à `get_player_by_id` (u16) → `player_id`.
3. **Règles** : pas de nom vague (`value`, `state`, `flags2`, `timer`…) — mieux vaut ne pas
   nommer ; nom unique le long de chaque chaîne de classes (vérifié par les deux outils) ; largeur
   compatible ; `probable` par défaut ; la note cite fonctions et adresses.

## 2. Fusion (T010)

`field_names.py` :

- `src_analysis()` lit `analysis-fields.csv` ; `PROV_RANK` devient `handler-flow` 10 > … >
  `debug-label` 4 > **`analysis` 3** > `pointee-type` 2. À confiance égale, `analysis` ne bat
  donc que `pointee-type` (et les noms numérotés qui en dérivent) ;
- une ligne `analysis` est écartée (journalisée) si une autre source donne un nom `certain` ou
  `legacy` au même champ ;
- quand `analysis` remplace un nom de type, le **type** prouvé par `pointee-type` (flot de valeur,
  dumps) est conservé (`TObjPlayer *` pour les `owner`) ;
- **point fixe** : l'export peut encore afficher l'ancien nom (`this->player`). Chaque note
  `ancien nom <source> <nom>` de `analysis-fields.csv` ajoute cet ancien nom comme alias du
  champ avant la réécriture canonique ; sans cela la preuve de type disparaissait et le
  `classes.h` perdait `TObjPlayer *`.

`class_layouts.py` :

- un type pointeur proposé par `analysis` remplace `f32` (copies 4 octets par `fmov.s`) ;
- `PROOF_TYPES` + `apply_proof_types()` : types établis par recompilation à l'identique (chantier
  US1, `tests/mwshc/`), appliqués après les noms, ancien type gardé dans la note
  (`{preuve mwshc: type A -> B; ...}`) :
  `vt8C26C7FC.game_flags` f32 → **u32** (`entities.cpp`, `enemies.cpp`) ;
  `vt8C26D23C.player_type` u16 → **s16** (`player_o2.cpp`) ;
  `TItemEquipBase`+0x140, `TItemWpnCSorcer`+0x238, `TItemWpnPsychowand`+0x234 → **s16**
  (`items.cpp`, contre-épreuve `xfail_u16_minus1.cpp`) ;
  `TObjEneMe1CanadinLeader`+0x4EC → **s32** (`enemies.cpp`). 6 types appliqués.

## 3. Champs nommés, par famille

**Base des entités `vt8C26C7FC`** (571 classes dérivées) : `texlist` +0x28, `model` +0x38,
`prev_pos_x/y/z` +0x48 (position de l'image précédente, `TObjEnemy_update`),
`spawn_pos_x/y/z` +0x54 (`EnemySetEntry.pos`), `scale_x/y/z` +0x6C (1.0 au ctor,
`ObjectSetEntry.param1..3`, `njScaleEx`).

**`TObjMotion`** : `motion_index` +0xF0, `motion_frame` +0xF8, `motion_frame_count` +0xFC,
`motion_speed` +0x100, `motion_table` +0x110, `motion_list` +0x114, `node_matrices` +0x118,
`motion` +0x130 (NJS_MOTION), `motion_flags` +0xEC — lus dans `set_motion` 8C01C838/8C01D17C.

**Base joueurs/ennemis `vt8C26D23C`** : `max_hp` +0x198, `max_tp` +0x19A, `current_tp` +0x332,
`base_atp/evp/dfp` +0x1A2/+0x1A6/+0x1A8, `cur_atp/evp/dfp` +0x1AA/+0x1AE/+0x1B0, `cur_ata` +0x1B2,
`cur_lck` +0x1B4 (préfixe `cur_` : `atp`… existent déjà dans `TObjPlayer`+0xC00), `velocity_x/y`
+0x318/+0x31C, `center_x/y/z` +0x324, `target` +0x334 (ex-`player`, typé `vt8C26D23C *` : la
cible peut être un ennemi), `move_origin_x/y/z` +0x158, `dest_x/y/z` +0x164, `phase_step` +0x30C.

**`TObjEnemy`** : `variant` +0x350, `target_id` +0x354, `prev_hp` +0x35A, `entry_param1..7`
+0x370..+0x388. **`TObjPlayer`** : `equipped_mag/armor/shield` +0xBD0/D4/D8 (ex-noms de type),
`equipped_weapon` +0xBE4 — tableau d'équipement +0xBCC (8C03B8A0, 13 emplacements, dumps).

**Effets** : `TEffect` `owner` +0x20, `pos_x/y/z` +0x24, `color_a/r/g/b` +0x30, `angle_x/y/z`
+0x58 ; `vt8C271314` (techniques) `target_pos_x/y/z` +0x84, `tech_level` +0x7E, `owner_id` +0xD0 ;
`TItemShoot` (projectiles) `pos`, `angle`, `velocity` ; armes `vt8C26E5CC` `shot_speed` +0x220,
`create_shot` +0x22C, `create_hit_effect` +0x228.

**Caméra `vt8C270F84`** : `target_player`/`target_player_id`, `angle_x/y`, `eye_x/y/z` +0x40,
`look_x/y/z` +0x4C, `fov` +0x58.

**Divers** : 26 `player_id` (u16/u32 passés à `get_player_by_id`), `TOMineTrap.owner_id`,
`owner`/`owner_id` des objets d'effet (`TItemTimerEvent`, `TItemEffShield`, `TItemMagSub`,
`vt8C27161C`, `vt8C27B620`, `TTecSlicer`), étiquettes de débogage oubliées par `debug-label`
(`TObjAreaWarp.area_num` "< AREA NUM : %d", `TObjQuestColBase.event_no` "< EVENT NO : %d"),
fenêtres nommées par leur texte (`warp_prompt`, `return_question`, `quit_warning`,
`inventory_full_notice`, `too_many_items_warning`, `reward_type_menu`, `reward_confirm_menu`,
`reward_name_keyboard`, `area_menu`, `password_keyboard` ×2), positions/angles/modèles de petites
classes (`TObjChip`, `TAdBack`, `TEffStarLight2D`, `TObjDFRecBall`, `TObjEnvSound.se_id/radius`…).

## 4. Impasses

- **Noms de type remplacés : 24/60.** Les 166 noms `pointee-type` restants désignent surtout un
  enfant unique dont le type *est* le rôle : 65 `particle_ctrl*` (un effet créé dans le ctor avec
  un numéro d'effet, sans autre différence que ce numéro — `TNowLoading` crée 0x13, 0x15, 0x17,
  0x1D au même point), des sous-fenêtres (`window_help_item`, `window_sub_mag_photon`…), des
  tableaux déroulés en champs numérotés (`window_simple_status[3]` de `TWindowCtrl`, boucle
  `for i < 3` en 8C0DCD10 ; `rader_player_1..4` ; `city_air_car_car_1..5`). Les renommer aurait
  donné des synonymes (`help_window`) ou des noms inventés : refusé (règle « pas de nom vague »).
  Les tableaux demanderaient un type tableau qui recouvre plusieurs champs du layout, ce que la
  fusion ne sait pas faire.
- Champs lus mais non nommés faute de rôle sûr : `TObjEnemy`+0x356/+0x358 (compte à rebours et
  sa valeur de recharge), +0x38C (indice de banque de sons ?), `vt8C2735A0`+0xE4 (état d'ouverture),
  `vt8C26D23C`+0x2C0..+0x2D4 (deux emplacements d'effet de statut type/facteur/durée),
  `vt8C26C7FC`+0x78..+0x80 (copie de `center` chez les ennemis, de `pos` chez les portes),
  géométrie des fenêtres `vt8C272C30`+0x38..+0x54 (cible/courant d'une interpolation),
  `TNpcPlayer`, `TShopWindowBase`+0x24.
- `TEffect`+0x4C : vecteur normalisé par `vt8C271724` mais mis à 1.0 par `TEffClitical` ; laissé.
- `TObjDFDemo*`, `TPhotonLaser`, `TOHealGeneral` : positions/angles propres en double de
  `pos_x`/`angle_y` hérités ; un nom distinct aurait été artificiel.

## 5. Vérifications et auto-contrôle

```text
python3 tools/field_names.py && python3 tools/class_layouts.py   # x3, entrees figees
inputs fad60788… 32dbd257… -> field-names 5daaa443… classes.h 354ee82a… (540 noms) x3
python3 tools/class_layouts.py --check   -> 74 888 assertions, 0 erreur ; redefinitions 0 erreur
python3 tools/check_types.py             -> OK (0 erreurs)
python3 -I tools/data_tables.py --check  -> OK
```

**Dépendance aux autres chantiers.** `class_layouts.py` lit `function-names.csv` et
`functions.csv` (chantier US2, modifiés pendant ce travail). Quand ils changent entre la
génération et `--check`, celui-ci signale « pas à jour » et des membres absents (10 erreurs
vues une fois : `TWindowMenu.f_008C`…) ; c'est aussi l'origine probable de l'erreur sur
`vt8C26C7FC.spawn_pos_y` remontée par US4 (un `classes.h` régénéré entre-temps). Il suffit de
relancer `class_layouts.py`. Le nombre de noms varie de 526 à 544 selon ces entrées (plus de
méthodes typées → plus de preuves pour les sources automatiques) ; les 186 noms `analysis`
sont toujours tous appliqués. Le `HEAD` lui-même n'était plus un point fixe pour l'export courant
(364 noms au lieu de 362 : `TObjPlayer`+0x578 `angle` et +0x5E0 `intra_map_warp_pos_x`).

**Auto-contrôle** (relecture de 20 noms tirés au hasard avant la relecture indépendante) :
les familles SDK (`texlist`, `model`, `motion*`, positions/angles) et les copies de structures
(`entry_param*`, stats) sont fondées sur un appel ou une formule visible ; les plus fragiles sont
`center_*` (nom choisi d'après les dumps : position + hauteur), `phase_step`, `variant`,
`create_hit_effect` et les noms de fenêtres déduits du texte affiché.

## Commandes

```bash
python3 build/p6-us3/rank.py          # classement des champs (build/p6-us3/rank.txt, access.pkl)
python3 build/p6-us3/pat.py "Classe+0xOFF;..." 10   # motifs d'accès
python3 build/p6-us3/dv.py NIVEAU "324:f,328:f" 30   # valeurs dans les 23 dumps
python3 build/p6-us3/mk.py            # build/p6-us3/dec*.csv -> symbols/analysis-fields.csv
python3 tools/field_names.py --stats && python3 tools/class_layouts.py && python3 tools/class_layouts.py --check
```

(`build/p6-us3/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
