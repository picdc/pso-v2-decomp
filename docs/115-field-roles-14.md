# 115 — Rôles des champs, suite (phase 27, US2)

_2026-10-21. Chantier US2 de `specs/026-units-fields-15/` (SC-002). Aucune copie Ghidra :
export versionné `build/decomp`, image et désassemblage seulement._

Suite de [108](108-field-roles-13.md). Même méthode : lecture du code, fusion comme source
`analysis` par (classe, décalage), confiance `probable`, note citant fonctions et adresses.
Outils non versionnés repris de `build/p25-us4/` dans `build/p27-us2/` (chemins réécrits) ;
nouveaux : `vrf.py` (chaque ligne cite-t-elle une fonction qui accède au champ ?), `g.sh`
(lignes d'une fonction qui touchent un décalage).

## Origine des lignes

Le chantier des champs de la phase 25 avait été arrêté par la limite d'usage sans intégration
(journal, phase 25). Son lot (`build/p25-us4/lot01.txt`, 406 lignes) a été **revalidé contre
l'état courant** au lieu d'être refait :

- `chk.py` sur la base actuelle (après les globales de la phase 26) : 0 doublon, 0 champ déjà
  nommé, 0 nom pris dans la chaîne d'héritage, 0 largeur incohérente ;
- `vrf.py` : 378 lignes citent une fonction où l'index d'accès voit le champ ; les 28 autres
  passent par des fonctions non typées (`param_1 + 0x..`), des unions de fait ou des accès que
  l'index ne voit pas ; contrôlées à la main par échantillon (`TItemMag` +0x20A..+0x20C,
  `TItemTimer*` +0x30, `TObjTombstone` +0xFD, `TNpcPlayer` +0x48 / +0x4C, `TObjBase` +0x20) ;
- une note corrigée (`TItemTimerFreezeBeam.chance` : étages 0 **et** 0xF exclus) ;
- une ligne retirée : `TDisplayTest` +0x261 `shown_cursor` (écrit seulement ; aucun lecteur,
  la note annonçait un dessin qui ne le relit pas).

Deux lignes nouvelles : `TOHangceilingCave01Base` +0x36C `drop_interval` et +0x370
`drop_countdown` (8C12A120 / 8C12A6E4 / 8C12A830 ; écrit par tous les états avec le même sens).

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | 5 593 → **6 000** lignes (+407) | `build/p27-us2/mk.py` depuis `lot01.txt` + `lot02.txt` |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |
| `tools/field_names.py`, `tools/class_layouts.py` | **inchangés** | — |
| `docs/45-codegen-patterns.md` | inchangé (aucun pattern de code nouveau) | — |

## Résultat

| Mesure | Avant (HEAD ba932b9) | Après |
|---|---|---|
| champs nommés (`field-names.csv`) | 6 034 | **6 440** (+406) |
| `class-fields.csv` | 7 246 champs ; 6 055 nommés | 7 246 champs ; **6 461** nommés |
| noms perdus / changés ; types changés | — | **0 / 0 ; 0** |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (77 928 assertions ; redéfinitions 0) |
| `check_types.py` / `check_globals.py` | OK / OK | **OK / OK** |
| `check_proofs_symbols.py` | — | **0 contradiction liée aux champs** (voir § 4) |
| point fixe `field_names.py` + `class_layouts.py` | — | **1er tour** (md5 identiques au 2e tour) |
| indépendance de l'export | — | **identique à l'octet** (1 761 accès réécrits dans 694 fonctions) |

SC-002 : **+406 champs (objectif ≥ 400)**, 240 classes ; auto-contrôle **20/20** (§ 5).
(407 lignes ajoutées : un nom posé au niveau d'une classe se retrouve fusionné avec un autre
niveau, d'où +406 dans `field-names.csv`.) Aucune ligne ne repose sur les dumps RAM ; aucun nom
`pointee-type` remplacé.

## 1. Familles

| Famille | Lignes | Exemples |
|---|---:|---|
| frontal, fenêtres, outils de debug | 141 | `TAdStartMenu` (`wait_frames`, `desc_frames`, messages et oui / non), `TWindowDD` (`selection_made`, `number_input_pending`), chat symbole (`color_index_ptr`, `face_part_slot`, `face_shown_ptr`, `mirror_mode_ptr`), `TDisplayTest` (`cursor`, `test_running`, `test_frames`), `TRaderMapCore` (`screen_w/h/cx/cy` du `NJS_SCREEN` +0x13C), `TWindowMainMenu` (`clip_*`), `TSeqVarsEdit`, éditeurs de groupe |
| objets, armes, techniques, joueur | 65 | cannes (`swing_dir`, `part_state`, `effect_floor`), `TItemPro*` (bornes `*_bonus_max` lues par `validate`), minuteries (`chance`, `period`), `TTecRaFoie` (`tech_target_count`, `explode_at_point`), `TPlyItem` (sous-objet file de lâchers +0x24), `TObjPlayer.pb_chain_timer` |
| décors, objets de set | 65 | portes (`unlock_cutscene*`), clés (`blink_rising`), `TOSwitchItem` (`item_filter`, `required_count`), barrières laser (`beam_model_1..3`), plafonds de la grotte (`drop_*`, `plate_count`) |
| autres (réseau, quêtes, caméra, particules) | 56 | `TSocket.dst_addr`, `TQuestThread*.pc`, `TCameraBehaiv` (`behaiv_type`, `func_level`, `ang_mode`), `TParticleCtrl` (`emit_mode`, `emit_limit`), `TObjBase` (`entity_id` +0x20, `map_state_index` +0x30) |
| ennemis | 53 | Moja `jump_speed`, PanBARA / Panarms (`heal_used`, `has_split`, `combined_visible`), Bringer `arm_slash_count`, Dubchik `dub_part_1/2`, Grass `roam_mode` |
| boss | 27 | `TBoss4Type3` (`half_hp`, `special_camera`, `update_frames`), `TBoss2LaserLight` (`light_r/g/b`), Vol Opt |

Unions de fait nommées (9) : `TObjBase` +0x20 / +0x30, `TSocket` +0x20, couleurs ARGB lues en
mot et écrites par octet (`TScreenFade`, `TScreenFadeCtrl`, `TCineCtrl`, `TWindowEff`,
`TAdDrawLineTask`), `TOChatSensor.action_param`. Précédent : `TObjBase.room_id` (+0x2C).

Écrans de menu `TDisplayTest`, `TAdTitle`, `TAdVMPlayer`, `TAdVmuSpace`, `TAdIspNotFound` :
seuls des champs d'état ou de texte sont nommés ; les tableaux de quads restent écartés ([108] § 6).

## 2. Noms génériques d'état

Règle de [108] § 1 tenue : `step`, `sub_state`, `phase`, `end_state`, `buy_step` sont posés sur
des automates `switch` d'une seule fonction `run_task` (ou de ses sous-fonctions d'état) ;
`drop_countdown` est un décompte dans tous les états qui l'écrivent (les variantes `Key` le
mettent à 0, ce qui reste un décompte échu).

## 3. Impasses

- **`TObjEneMoja` +0x3A4** : drapeau 1 / 0 qui choisit la motion (1 ou 2) et un son ; rôle exact
  non établi.
- **`TObjEneBm5Wolf` +0x468 / +0x474** et **`TBoss1Dragon` +0x848 / +0x84C** : rôle variable selon
  l'état (déjà en impasse dans [108]).
- **`TObjBase` +0x24** : 1 dans le ctor, 0 au reset, 2 pour `TOKey` ; lu en indice par
  `TPhotonLine` (sous-classe sans rapport) : laissé anonyme.
- `TDisplayTest` +0x261 retiré (écrit seulement).

## 4. Vérifications

```text
sh build/p27-us2/regen.sh                 # rows 407 bad 0
python3 build/p27-us2/mk.py               # 6000 lignes, 407 ajoutées
python3 tools/field_names.py && python3 tools/class_layouts.py   # x2 : md5 identiques
python3 tools/class_layouts.py --check    # 77 928 assertions, 0 erreur ; redéfinitions 0
python3 tools/check_types.py              # OK
python3 tools/check_globals.py            # OK
python3 tools/check_proofs_symbols.py     # aucune contradiction sur les champs
python3 build/p27-us2/rename_export.py    # copie : 1 761 accès réécrits dans 694 fonctions
python3 tools/field_names.py --decomp build/p27-us2/decomp-named --out build/p27-us2/fn-indep.csv
cmp build/p27-us2/fn-indep.csv symbols/field-names.csv   # identique
```

`check_proofs_symbols.py` signale pendant le chantier une contradiction ouverte étrangère aux
champs : `8C10BE6C` unité `npc_area_flags` (`tests/mwshc/units/npc_area_state.cpp`) sans ligne
dans `translation-units.csv` — travail en cours du chantier des unités (US1).

## 5. Auto-contrôle

`random.seed(2026); random.sample(dec1, 20)` sur les 407 lignes finales, relues contre l'export
(`g.sh`) : **20/20 conformes**.

| Champ | Verdict |
|---|---|
| `TItemWpnDevilCane` +0x240 `effect_floor` | ✔ 8C246DD8 : recopie `current_floor` puis crée l'effet hors étages 0 et 0xF |
| `TObjCity_Season_Board` +0x94 `uv_scroll` | ✔ 8C1D9904 += 2 modulo 0x100 ; 8C1D9924 `strip_uv_scroll_from_base` |
| `TPhotonLineBlast` +0x44 `owner_pb_gauge` | ✔ 8C1685C4 `= (int)*(float *)(_pad_0456 + 2)` ou 0 |
| `TTecRaFoie` +0x164 `explode_at_point` | ✔ 8C0B7BC4 = 0 ; 8C0B7DCC = 1 ; 8C0B822C `== 1` |
| `TObjDFYutai` +0x20 `fade_kind` | ✔ 8C21C638 : trois couples blend / pas |
| `TWindowSubSymbolChatHelp` +0x6C `color_index_ptr` | ✔ 8C21FD10 ; 8C2201B4 `*(char *)f_006C * 12` |
| `TItemWpnThunderCane` +0x240 `tech_target_count` | ✔ 8C24BE90 ; `&f_0240` passé à `TTecGiZonde_create` |
| `TNpcPlayer` +0x4C `enemy_engage_range` | ✔ 8C10CF80 et 8C10D384 : `< f_004C * f_004C` |
| `TBoss4Type3` +0x3C8 `update_frames` | ✔ 8C1B8EC4 += 1 ; masques 4 et 1 |
| `THunterGuildSeqOnline_Server` +0x34 `exit_action` | ✔ 8C208F00 lit ; 8C208D08 = 1 |
| `TDisplayTest` +0x278 `confirm_pending` | ✔ 8C1A63D4 = 1 ; 8C1A5C40 teste et remet à 0 |
| `TPlyItem` +0x48 `drop_queue_vptr` | ✔ 8C16A440 : 8C271578 / 8C27156C / 8C27B6E4 |
| `TWindowSubSymbolChatPartsSet` +0x80 `face_part_slot` | ✔ 8C224AA8 ; 8C22475C `< 0xc` |
| `TGroupEnemySetEditor` +0x10C `preview_type_index` | ✔ 8C09014C ; 8C08ECA8 compare |
| `TWindowSubSymbolChatPartsSet` +0x8C `face_shown_ptr` | ✔ 8C224700 ; 8C22475C `*(int *)f_008C == 0` |
| `TAdRicoRing` +0x44 `aux_fade_step_y` | ✔ 8C22CD70 |
| `TAdRicoRing` +0x24 `aux_fade_x` | ✔ 8C22C970 ; 8C22CD70 `(fade_target - f_0024) / t` |
| `TSeqVarsEdit` +0x4C `last_page_count` | ✔ 8C17762C = 0x31 ; 8C1776E8 |
| `TAdDrawLineTask` +0xA8 `current_color` | ✔ 8C227D38 : octets +0xA8..+0xAB puis mot vers `v2_color` / `v3_color` |
| `TAdRicoRing` +0x2C `aux_fade_z` | ✔ 8C22C970 `f_002C = *pfVar1` |

Un premier tirage (sur 408 lignes, avant le retrait de +0x261) donnait aussi 20/20.

**Noms fragiles** : `TObjBase.map_state_index` (le s16 haut +0x32 sert de salle aux joueurs),
`TAdRicoRing.aux_fade_*` (rôle visuel exact non établi), `TBoss4Type3.update_frames` (compteur
servant d'alternance).

(`build/p27-us2/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
