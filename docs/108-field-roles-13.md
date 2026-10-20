# 108 — Rôles des champs, suite (phase 24, US4)

_2026-10-20. Chantier US4 de `specs/023-units-x2-signatures-fields-3/` (SC-003). Copie Ghidra
réservée : `build/ghidra-p24-4` (non utilisée : tout le travail se fait sur l'export versionné,
l'image et le désassemblage)._

Suite de [104](104-field-roles-12.md). Même méthode qu'en [96] § 1 : lecture du code, fusion comme
source `analysis` par (classe, décalage), confiance `probable`, note citant fonctions et adresses.
Outils non versionnés repris de `build/p23-us4/` dans `build/p24-us4/` (`rank.py`, `clsx.py`,
`show.py`, `body.sh`, `add.py`, `chk.py`, `mk.py`, `regen.sh`, `rename_export.py`, `amp.py`,
`srcidx.py`) et trois nouveaux : `fn.py` (champ anonyme → fonctions qui l'accèdent),
`fu.py` (lignes d'un champ et de ses alias `puVarN = &this->f_X` dans chaque fonction ; sert à
vérifier un champ partagé état par état), `cf.py` (vue compacte par classe).
`clsx.py` / `fn.py` / `stc.py` ignorent désormais les champs déjà nommés `pointee-type` : les
renommer ne fait pas monter le compte.

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | 5 180 → **5 593** lignes (+413) | `build/p24-us4/mk.py` depuis `lot01.txt` |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |
| `tools/field_names.py`, `tools/class_layouts.py` | **inchangés** | — |
| `docs/45-codegen-patterns.md` | inchangé (aucun pattern de code nouveau) | — |

## Résultat

| Mesure | Avant (HEAD 9976a22) | Après |
|---|---|---|
| champs nommés (`field-names.csv`) | 5 622 | **6 035** (+413) |
| `class-fields.csv` | 7 246 champs ; 5 643 nommés | 7 246 champs ; **6 056** nommés |
| noms perdus / changés ; types changés | — | **0 / 0 ; 0** |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (77 928 assertions ; redéfinitions 0) |
| `check_types.py` / `check_globals.py` | OK / OK | **OK / OK** |
| `check_proofs_symbols.py` | 0 | **0 contradiction** |
| point fixe `field_names.py` + `class_layouts.py` | — | **1er tour** (md5 identiques au 2e tour) |
| indépendance de l'export | — | **identique à l'octet** (§ 4 ; 2 144 accès réécrits dans 651 fonctions) |

SC-003 : **+413 champs (objectif ≥ 400)**, 146 classes ; auto-contrôle **20/20** (§ 5).
Aucune ligne ne repose sur les dumps RAM ; aucun nom `pointee-type` remplacé ; aucun quad de menu.

## 1. Champs partagés entre états (impasse de [104] § 6)

Règle appliquée : un nom de rôle générique seulement s'il est vrai dans **tous** les états qui
écrivent le champ, vérifié état par état avec `fu.py`. Les fonctions d'état reçoivent
`arg2` = sous-appel (0 image, 3 fin de motion, 4 entrée, 5 sortie) et prennent l'adresse du champ
(`puVarN = &this->f_X`), d'où l'absence de nom jusqu'ici.

| Classe | Champs nommés | Rôle commun vérifié |
|---|---|---|
| `TBoss1Dragon` | `state_counter` +0x82C (25 états), `state_counter_b` +0x830 (16), `state_angle` +0x83C, `state_angle_b` +0x840 | entier remis à 0 et avancé par l'état (images ou sous-phase) ; angle BAMS (cap visé ou vitesse angulaire) |
| `TBoss2DeRolLe` | `state_counter` +0x700, `_b` +0x704, `_c` +0x708, `state_angle` +0x714, `body_offset_y` +0x6C4 | idem ; +0x6C4 est le décalage vertical passé à `njTranslate` par `render` et écrit par tous les états |
| `TObjEneBm5Wolf` | `state_counter` +0x438, `_b` +0x43C, `state_angle` +0x44C | idem |
| `TObjEneRe7Berura` | `state_angle` +0x490, `state_flags` +0x3DC, `spin_half_turns` +0x3F0 | bits lus par `render` / `on_hit` |
| `TObjEneDf2Bringer` | `state_counter` +0x474, `_b` +0x478, `state_flags` +0x3DC | bit 4 = pas de recul (`on_hit`) |
| `TObjEneMe3Shinowa` | `state_counter` +0x420, `state_angle` +0x428, `state_speed` +0x42C | +0x42C : vitesse horizontale ou verticale selon l'état |
| `TObjEneRe4Sorcerer` | `state_counter` +0x4AC, `_b` +0x4B0 | |
| `TBoss4Type1` (Dark Falz) | `stand_slot` / `prev_stand_slot` / `stand_facing` / `prev_stand_facing` / `move_blend` | stations de déplacement (`update_move_stand_pos`) |
| `TObjEneMe1Canadin` | tampon de capture `node_positions` (+0x430) : 5 points et 2 vecteurs entrelacés | `node_capture_callback` 8C094F18 |

Laissés anonymes parce que le rôle diffère selon l'état : Dragon +0x848 / +0x84C / +0x600 (hauteur,
vitesse, distance), loup +0x448 / +0x450..+0x474 (angle dans cinq états mais signe ±1 dans
`stalk`), Berura +0x48C (masque de bits dans `awaken`), De Rol Le +0x70C / +0x72C / +0x730,
Bm3Fly +0x3FC / +0x400.

Autres familles des boss : points de nœud capturés (Dragon `node_point_NN_*` 0x450 + 12k ; De Rol Le
`node_pointN_*` 0x418 + 12k et `segment_point0/1_*` ; Dark Falz Type2 `node_points` via
`node_effect_list_create`), profil de virage du Dragon (`turn_rate`, `turn_accel_1/2`,
`turn_frame`), rôle réseau (`net_role` 0 maître / 1 suiveur / 2), cordes de `TBoss2Fin` (ancres et
sphères d'obstacle de `ez_rope_solve_lengths`), ronde du noyau de Vol Opt (`orbit_angle`,
`orbit_radius`, `sector_travel`, `monitor_sector`…).

## 2. Classes traitées (146)

| Famille | Lignes | Exemples |
|---|---:|---|
| boss | ~130 | ci-dessus ; `TBoss3VoloptCore`, `TBoss3VoloptMonitor` (`screen_frame`), `TBoss2Tentacle` (`strike_blend`, `strike_step`), `TObjBoss2Tunnel` (éclairs `flash_*`), `TBoss4Zako` |
| ennemis | ~80 | `TObjEnePackBase` (`move_step*`, `provoked_frames`, `appear_pending`), `TObjEneDarkGunner`, Moja, Lappy, Slime, PanBARA (`half_active`, `collision_enabled`), Re2Flower, Bm3FlyNest |
| joueur, armes, techniques, photons | ~45 | `TObjPlayer` (`struggle_step`, bloc de chute `death_drop_*`, `anim_state_param`), `TObjAction` (`last_phase`, `phase_mask`), `TItemWeapon` (`photon_node_index*`), chaîne de photon blast (`chain_first` / `chain_has_next`, 6 classes), `TTecSlicer`, `TItemMag.feeds_in_window` |
| décors, objets de set | ~60 | paramètres de set +0x88..+0x90 (`TOSwitchAttack`, `TOBoss4Bird`, `TOChatSensor`, `TEffStarLight2D_Base`), portes (`switches_all_on`, `is_open`), `TButterfly` / `TOKurage` (même vol), `TOMonumentAncient02`, `TObjNpcBase` (registres de quête) |
| réseau, quêtes, caméra | ~25 | `TSocket` (`encryption_enabled`, `send_pending`, `abort_flag`), `TQuestData`, `TQuestThread`, `TCameraModeBase` (`eye_follow_rate`, `look_follow_rate`, `occlusion_point_*`) |
| fenêtres et outils de debug (hors quads) | ~70 | `TWindowDD` (listes de mots), `TFogEditor` (vptr des champs `TDebugEdit*` incorporés + valeurs liées, libellés `SPD:` / `BASE:` / `AMP:` / `FREQ:` / `WIDTH:`), `TQuestScriptChecker`, `TParticleEditor`, éditeurs de groupe, `TObjCMSprCharSelBG`, `TObjCMMainMenu` |

`TCameraModeBase` : `TCameraCtrl_apply_behavior_goal` 8C0A0ED0 est appelé avec le mode actif
`(&DAT_8c30ed28)[DAT_8c47fac8]` (`TCameraCtrl_update_behaviour`), pas avec `camera_ctrl` ; ses lectures +0x40..+0x60
appartiennent donc à `TCameraModeBase` (déjà `eye_x`..`look_z`, `fov`) : +0x5C / +0x60 sont nommés
sur `TCameraModeBase`, rien sur `TCameraCtrl` (cohérent avec [96] § 5).

## 3. Noms `pointee-type`, renommages

Aucun nom `pointee-type` remplacé. Renommés pendant le chantier parce que `chk.py` les trouvait
pris : `TObjEneRe4Sorcerer.cast_count` → `total_cast_count` (+0x404 existe),
`TObjEneMe1Canadin.attack_count` → `strike_count` (+0x488), `TObjAction.prev_phase` →
`last_phase` (pris par `TObjEnemyCustom` +0x39C), `TObjContainerIdo.spawn_pos_*` →
`initial_pos_*` (`TObjBase`), `TSocket.recv_callback` → `data_received_callback` (+0x880).
Retiré : `TBoss2Joint` +0x3C0 (aucune lecture visible).

## 4. Vérifications

```text
sh build/p24-us4/regen.sh                 # rows 413 bad 0
python3 build/p24-us4/mk.py               # 5593 lignes, 413 ajoutées
python3 tools/field_names.py && python3 tools/class_layouts.py   # x2 : md5 identiques
python3 tools/class_layouts.py --check    # 77 928 assertions, 0 erreur ; redéfinitions 0
python3 tools/check_types.py              # OK
python3 tools/check_globals.py            # OK
python3 tools/check_proofs_symbols.py     # 0 contradiction
python3 build/p24-us4/rename_export.py    # copie de l'export : 2 144 accès réécrits dans 651 fonctions
python3 tools/field_names.py --decomp build/p24-us4/decomp-named --out build/p24-us4/fn-indep.csv
cmp build/p24-us4/fn-indep.csv symbols/field-names.csv   # identique
```

## 5. Auto-contrôle

`random.seed(2026); random.sample(dec1, 20)` sur les 413 lignes, relues contre l'export et le
désassemblage : **20/20 conformes**, 2 notes précisées.

| Champ | Verdict |
|---|---|
| `TBoss2DeRolLe` +0x574 `segment_point1_z` | ✔ 8C14B374 : z du milieu (point 9 + point +0x49C) / 2 |
| `TBoss4Type2` +0x458 `node_point0_z` | ✔ 8C1B2FE4 `local_1c = f_0458` |
| `TBoss3VoloptP01` +0x3C0 `saved_ai_state` | ✔ 8C13D214 sauvegarde ; 8C13CC00 restitue |
| `TObjEneRe7Berura` +0x4A8 `move_dir_z` | ✔ 8C0D2C58 `= njCos(angle_y)` |
| `TBoss2DeRolLeBreakParts` +0x20 `frame_count` | ✔ 8C176AAC |
| `TBoss2DeRolLe` +0x528 `node_point22_z` | ✔ 0x418 + 22 × 12 + 8 ; 8C144AA8 |
| `TODragonflyMachine01` +0x13A `swing_count` | ✔ 8C1C4570 |
| `TWarpActivator` +0xE4 `activated` | ✎ 8C0B508C = 1 ; 8C0B4490 : retient le joueur (`player_impose_hold_here`) — note précisée |
| `TSetEvtDestroy` +0x28 `event_param` | ✔ 8C1879D4 |
| `TObjEneDarkGunCenter` +0x39C `leader_index` | ✔ 8C07BDE4 |
| `TFootprint` +0x34 `draw_scale_z` | ✎ arguments de `njScaleEx` perdus ; désassemblage 8C25F1A8 `r4 = r14 + 44` confirme `&f_002C` — note précisée |
| `TAdSerialRegister` +0x28 `text_length` | ✔ 8C266B64 |
| `TQuestScriptChecker` +0x88 `register_row_page` | ✔ 8C1A7F40 |
| `TSocket` +0x30 `send_pending` | ✔ 8C010BCC boucle `while (f_0030 != 0)` |
| `TFogEditor` +0x584 `density_edit` | ✔ 8C115FBC / 8C117590 |
| `TObjEneLappy` +0x3A8 `wander_distance_left` | ✔ 8C0509C4 |
| `TObjEneMoja` +0x390 `dormant` | ✔ 8C03B2F0 / 8C039158 / 8C038E78 |
| `TOChatSensor` +0x88 `set_keyword_param` | ✔ 8C26905C |
| `TFogEditor` +0x76C `scroll2_width` | ✔ 8C115FBC / 8C117328 / 8C1180A8 |
| `TObjNpcBase` +0x3C0 `hide_register_index` | ✔ 8C1212D0 / 8C12073C |

**Noms fragiles** : `TObjEneMe3Shinowa.orbit_start_*` (écrits seulement),
`TBoss1Dragon.state_counter_b` / `state_angle_b` et les `_b` / `_c` de De Rol Le (rôle générique
par construction), `TBoss4Zako.fly_straight_frames` (utilisé par la seule fille `TBoss4Bishi`),
`TObjEneRe7Berura.state_flags` / `TObjEneDf2Bringer.state_flags` (bits 1 et 2 sans lecteur
commun), `TFootprint.draw_scale_*`, `TObjPlayer.anim_state_param` (`unknown_a2` de 6x52 chez
newserv), `TItemMag.feeds_in_window`.

## 6. Impasses

- **Champs à rôle variable selon l'état** : voir § 1 (Dragon, loup, Berura, De Rol Le, Bm3Fly).
- **`TCameraCtrl` +0x24..+0x64** : la copie de requête de `camera_behaviour_submit_request`
  (+0x24 priorité) suit un enregistrement dont l'agencement ne colle pas à `apply_behavior_goal` ;
  laissé anonyme.
- **`TObjAction`, `TObjPlayer`** : restants remis à zéro seulement (`reset`, ctors).
- **`TParticleOrbit` +0xB0, `TObjDubParts` +0xF8, `TOKeyGenericSw` +0x120..+0x12C,
  `TObjEneSaver` +0x390, `TObjEneRe4Sorcerer` +0x3E4** : écrits sans lecteur visible ou à bits non
  établis.
- **Quads de menus** (`TDisplayTest`, `TAdTitle`, `TAdVMPlayer`, `TAdVMSelect`, `TAdVmuSpace`,
  `TAdIspNotFound`) : écartés.

(`build/p24-us4/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
