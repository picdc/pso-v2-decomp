# 104 — Rôles des champs, suite (phase 23, US4)

_2026-10-20. Chantier US4 de `specs/022-units-x2-signatures-fields-2/` (SC-003). Copie Ghidra
réservée : `build/ghidra-p23-4` (non utilisée : tout le travail se fait sur l'export versionné)._

Suite de [100](100-field-roles-11.md). Même méthode qu'en [96] § 1 : lecture du code, fusion
comme source `analysis` par (classe, décalage), confiance `probable`, note citant fonctions et
adresses. Outils non versionnés repris de `build/p22-us4/` dans `build/p23-us4/` (`rank.py`,
`clsx.py`, `show.py`, `body.sh`, `add.py`, `chk.py`, `mk.py`, `regen.sh`, `rename_export.py`) et
deux nouveaux : `amp.py` (arguments `&this->f_X` d'appels, triplets x/y/z incomplets) et
`srcidx.py` (index nom de fonction → corps, pour repérer les machines d'état de `run_task`).

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | 4 754 → **5 180** lignes (+426) | assemblé par `build/p23-us4/mk.py` depuis `lot01..05.txt` |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |
| `tools/field_names.py`, `tools/class_layouts.py` | **inchangés** | — |
| `docs/45-codegen-patterns.md` | inchangé (aucun pattern de code nouveau) | — |

## Résultat

| Mesure | Avant (HEAD 91f81a0) | Après |
|---|---|---|
| champs nommés (`field-names.csv`) | 5 186 | **5 612** (+426) |
| `class-fields.csv` | 7 246 champs ; 5 207 nommés | 7 246 champs ; **5 633** nommés |
| noms perdus / changés ; types changés | — | **0 / 0 ; 0** |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (77 928 assertions ; redéfinitions 0) |
| `check_types.py` / `check_globals.py` | OK / OK | **OK / OK** |
| `check_proofs_symbols.py` | — | **0 contradiction** |
| point fixe `field_names.py` + `class_layouts.py` | — | **1er tour** (md5 identiques au 2e tour) |
| indépendance de l'export | — | **identique à l'octet** (§ 4) |

SC-003 : **+426 champs (objectif ≥ 400)**, 156 classes ; auto-contrôle **20/20** (§ 5).
Aucune ligne ne repose sur les dumps RAM ; aucun nom `pointee-type` remplacé ; aucun quad de menu.

## 1. Jauge `TWindowPartGauge` +0x34..+0x5C

Champs entrés dans la disposition en [100] § 2 (fonction d'aide `color_fade_step_rgb` 8C0F7CF0).
Écrits par `color_fade_set_target` 8C0F7BF8 (appelé par `TWindowSimpleStatus_update`) :

| +0x34 / +0x38 / +0x3C | +0x44 / +0x48 / +0x4C | +0x54 / +0x58 / +0x5C |
|---|---|---|
| `fade_target_r/g/b` = octets de l'ARGB cible | `fade_r/g/b` = octets +0x1A/+0x19/+0x18 de `bar_color` | `fade_step_r/g/b` = (cible − courant) / durée |

`color_fade_step_rgb` rapproche chaque composante de sa cible, rend `0xFFRRGGBB`, puis efface le
bit 0x80 de `part_flags` et rend `base_color` à la fin. Le type reste `f32` (inchangé).

## 2. Classes traitées (156)

| Famille | Lignes | Contenu |
|---|---:|---|
| joueur et bases | 31 | `TObjPlayer` (entrée de sphère +0x600 : décalage, rayon, position monde ; `pos_history_index` ; `fade_alpha` ; objets de cheveux / tête +0x834..+0x83C ; `pending_part_loads` +0xBC4 ; `tech_state` ; `sent_entity_flags` ; `battle_meseta_pickup`) ; `TObjAction.action_frames` ; `TObjEnemy.idle_wait_frames` ; `TObjColli.interact_kind` ; `TEffect` (`scale_x/y/z`, `elapsed_frames`) |
| ennemis et boss | 52 | Bm3Fly (orbite, poursuite), Panarms (`stance`, `spawn_hp`), Moja, Re4Bit, Dubchik, Saver, SlimeTailAttack, Bm5Wolf (`pack_center_y`), Boss4Zako (cycle, vitesses), Boss4Uro, Boss2Joint (articulation de De Rol Le), Dragon (queue : poussée), Volopt P01 |
| techniques, photons, objets | 47 | sphères de collision incorporées des techniques (`hit_sphere_flags`, `influence_sphere_*`, `target_hit_sphere`), `lifetime`, Slicer, Foie, GiFoie, photons (Golla, Rainbow, `effect_scale`), `TItemMag` (invincibilité, déclencheurs), `TItemEquipBase.second_model/object`, armes à pièce mobile (`slide_step`, `punch_flags`, CSorcer) |
| décors, pièges, carte | 54 | entrées de collision de carte (`TObjMapCsn`, `TObjCityDoor_Lobby` : forme, origine, rayon², drapeaux), tombe du mode défi, tourelle `TOTrapAncient02R`, `TOTrap.hold_radius`, ascenseur, son d'ambiance, capteur, rochers cassables, `TObjQuestColBase`, `TObjLight`, cheveux secondaires (`TObjEZBoneRot*`, `TObjHMS_EZRope_Player`) |
| PNJ et caméra | 29 | `TNpcPlayer` (bloc `npc_ai_params_table` : portées, niveaux de technique, cadence), éditeur de caméra (œil / visée libres), éditeur de lumière |
| frontal et fenêtres (hors quads) | 213 | états de `run_task` (`step` +0x20 de 25 classes ; `step_frames` +0x24 de 10 ; `sub_state` des sous-fenêtres), rappels des boutiques et listes de quêtes (`on_back`, `on_cancelled`…), couleurs de l'écran titre, anneau 3D, fond animé (`strip0..3_u/v`), carte mémoire, création de personnage (tirage, proportions, chargement des parties), positions de textes centrés, glyphes du générique, textes flottants, raccourcis, choix de mots, mode bataille |

Familles structurelles :

- **entrée de sphère de collision incorporée** (0x2C octets : décalage +0..+8, rayon +0xC,
  drapeaux +0x18, position monde +0x1C..+0x24 ; [96]) : `TObjPlayer` +0x600, techniques ;
- **entrée de collision de carte** (`TObjMapCsn_add_entry`) : forme → (genre 8 ; données),
  origine x y z, rayon², drapeaux ;
- **composantes manquantes** d'un vecteur dont la tête est nommée (`*_x` → `*_y` / `*_z`,
  `amp.py`) : 13 lignes, chacune relue (5 candidats écartés : sens douteux) ;
- **machine d'état de `run_task`** en +0x20 (`switch(this->f_0020)` ou cascade de `if`), relevée
  par `srcidx.py` puis relue ; 25 lignes `step` ;
- **rappels** posés par une séquence puis appelés par `update_state` (boutique, quêtes).

## 3. Noms `pointee-type`, renommages

Aucun nom `pointee-type` remplacé. Quatre noms changés pendant le chantier parce que `chk.py` les
trouvait déjà pris dans la chaîne : `TObjAction.action_timer` → `action_frames`,
`TObjEneSaver.effect_pos_y/z` → `effect_point_y/z` (pris par `TObjBase`), `TOSwitchItem.switch_on`
→ `item_state_on` (pris par `TOKey`), `TObjEnemy.wait_frames` → `idle_wait_frames`.

## 4. Vérifications

```text
sh build/p23-us4/regen.sh                 # rows 426 bad 0
python3 build/p23-us4/mk.py               # 5180 lignes, 426 ajoutées
python3 tools/field_names.py && python3 tools/class_layouts.py   # x2 : md5 identiques
python3 tools/class_layouts.py --check    # 77 928 assertions, 0 erreur ; redéfinitions 0
python3 tools/check_types.py              # OK
python3 tools/check_globals.py            # OK
python3 tools/check_proofs_symbols.py     # 0 contradiction
python3 build/p23-us4/rename_export.py    # copie de l'export : 2 228 accès réécrits dans 573 fonctions
python3 tools/field_names.py --decomp build/p23-us4/decomp-named --out build/p23-us4/fn-indep.csv
cmp build/p23-us4/fn-indep.csv symbols/field-names.csv   # identique
```

**Convergence** : aucun nouveau nom ne porte sur un champ typé par un pointeur propagé ; aucun
type ne change dans `class-fields.csv` (0 différence de type avant / après) ; point fixe dès le
premier tour.

## 5. Auto-contrôle

`random.seed(2026); random.sample(dec1, 20)` sur les 426 lignes, relues contre l'export :
**20/20 conformes**, 1 note précisée.

| Champ | Verdict |
|---|---|
| `TTecSlicer` +0xA8 `start_pos_z` | ✎ nom juste (copie de `pos_z` au ctor 8C137844) ; champ écrit seulement (0 lecture visible) : nom fragile |
| `TAdNetModeSelect` +0x144 `desc_line1_y` | ✔ 8C0EC3E8 = 375 ; 8C0EC5E8 y du premier `draw_text_at_depth` |
| `TObjCMLoadPlDataReq` +0x4C `part_objects_ref` | ✔ 8C1402B8 `&arg->f_0834` ; 8C1403D0 masques 0x10 / 8 / 0x20 |
| `TObjCMLoadPlDataReq` +0x68 `load_timeout` | ✔ 8C1403D0 = 0x1518 ; 8C1406A0 décrémente |
| `TObjColli` +0xD8 `interact_kind` | ✔ constantes des ctors ; 8C025E70 genre 4 => objet ramassable |
| `TTecPlayerInfluence` +0xD0 `influence_sphere_y` | ✔ ctor 8C0B6DD8 ; entrée `&f_00CC` |
| `TBoss4Uro` +0x3E8 `target_point_z` | ✔ 8C1BC9D4 |
| `TEffStarLight2D_PadTest` +0x2C `center_z` | ✔ 8C2516D4 |
| `TAdTitleMenu` +0x54 `entry_color_b` | ✔ 8C040264 ; NjsArgb +0x48 (8C03FEBC `njSetConstantMaterial`) |
| `TAdBack` +0x3C `strip2_v` | ✔ 8C1989C0 3e argument avec `DAT_8c4ecf38` |
| `TWindowPartShortcut` +0x2C `icon_2_color` | ✔ 8C19E858 |
| `TAdOverwriteNotice` +0x20 `step` | ✔ 8C1F1B94 cascade sur f_0020 |
| `TWindowSubAreaMapDisp` +0x7C `title_text` | ✔ 8C1D7EC0 `__nwa` + `strncpy` + `text_label_init` |
| `TAdBack` +0x32 `strip2_u` | ✔ 8C198908 −2 ; 8C1989C0 |
| `TDebugSelectWindow` +0x10AC `cursor_index` | ✔ 8C032E7C / 8C032F1C / 8C032F50 |
| `TAdIspSelect` +0x20 `step` | ✔ 8C23DE20 |
| `TAdGuildCardSave` +0x20 `step` | ✔ 8C23B3CC |
| `TShopGetItemWindow` +0x64 `on_closed` | ✔ 8C1A6F80 état 6 ; 8C15CA50 |
| `TItemWpnOnRocketPunch` +0x234 `punch_flags` | ✔ 8C25CD84 / 8C25CE68 / 8C25CF6C |
| `TAdHunLicence` +0x20 `step` | ✔ 8C26AB20 |

Corrigés pendant le chantier (relecture) : `TObjBoss1Crater.crater_list` → `hit_list` (liste
d'`attack_probe_hit_targets`), `TORockCaveBrakable.broken` → `break_pending`, note de
`TBoss2Joint.second_material_ref` (spéculation retirée), notes de `TBoss3VoloptP01.pulse_phase`,
`TObjEneDubchik.search_range`, `TItemWpnRocketPunch.punch_flags`.

**Noms fragiles** : `TTecSlicer.start_pos_*`, `TAdTitleMenu.start_color_*` / `entry_color_*`
(rôle de couleur déduit de `njSetConstantMaterial`), `TNpcPlayer.action_rate` / `follow_distance`,
`TObjEnvSound.se_volume_*` (sens du 4e argument de `snd_play_se_for_owner` non établi),
`TAdNetModeSelect` / `TAdGuildCardLoad.saved_*_balance` (appuyés sur
`system_file_set_sound_balance` 8C22797C ; la fonction 8C26A5F4 s'appelle
`TAdGuildCardLoad_save_list_cursor`, nom à revoir), `TBoss4Zako.zako_speed` / `bishi_speed`.

## 6. Impasses

- **Champs partagés entre états** (Wolf, Canadin, Berura, Bringer, Shinowa, Sorcerer, De Rol Le,
  Dragon, Dark Falz Type1/3) : toujours non nommés ([100] § 6).
- **`TObjEneMe1Canadin` +0x430..+0x480** : tampon de points capturés par
  `TObjEneMe1Canadin_node_capture_callback` (points et vecteurs entrelacés) ; `node_positions`
  nommé comme tableau ; éléments non nommés.
- **`TObjAction` +0x1C0..+0x1C8** : cinq `u16` mis à 0 avec les résistances ; probablement des
  résistances de base, mais aucune écriture non nulle visible.
- **`TObjPlayer` +0x370 / +0x38C / +0x394 / +0x584 / +0x588 / +0x5BA..+0x5C4 / +0x6C4 / +0x760** :
  remis à zéro seulement, ou lus hors des méthodes visibles.
- **`TShopJudgmentItemWindow` +0x168 / +0x170** : deux rappels identiques (`window_state = 4`),
  appelés depuis les états 8 et 0xB ; rôle distinctif non établi.
- **`TDisplayTest`, `TAdTitle`, `TAdVMSelect`, `TAdVMPlayer`** : quads de menus, écartés.

(`build/p23-us4/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
