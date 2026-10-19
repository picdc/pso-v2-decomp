# 94 — États d'ennemis, rôles partiels et modem (phase 21, US2)

_2026-10-19. Sous-agent US2 de la phase 21. Suite de [79](79-enemy-states.md), [81](81-sdk-residue-2.md)
et [88](88-residue-2.md). Copie Ghidra : `build/ghidra-p21-2` (non utilisée : tout vient de l'export
`build/decomp`, du désassemblage et des tables lues dans l'image). Rien n'a été écrit dans `symbols/` :
la sortie est `build/p21-us2/names.csv` (jeu) et `build/p21-us2/sdk-names.csv` (zone SDK), à
fusionner **par adresse** par l'agent principal._

## Résultat

| Mesure | Valeur |
|---|---|
| Lignes `build/p21-us2/names.csv` (jeu, provenance `analysis`) | **92**, toutes `probable` |
| — états d'ennemis et de boss (`*_state_*`) | 32 |
| — aides d'états et rôles partiels | 60 |
| — dont nom spéculatif promu tel quel (relu) | 52 |
| — dont nom spéculatif remplacé (sens corrigé) | 39 |
| — dont correction d'un nom `probable` (pas une `FUN_`) | 1 (8C056EA0) |
| Lignes `build/p21-us2/sdk-names.csv` (zone SDK, provenance `island-analysis`) | **80**, toutes `probable` |
| — modem : `v25ter` 23 ; `line_est` 10 ; `line_mon` 8 ; `atcom` 8 ; `roc_k56` 16 ; `bl` 5 ; `roc_cc` 3 ; `roc_wa` 3 ; autres 4 | 80 |
| `FUN_` nommées | **171** (91 du jeu, 80 du SDK) |
| `named_pct` mesuré par simulation (`name_functions.py --stats` sur une copie de `symbols/`) | 98,5 % → **99,4 %** (176 `FUN_` renommées, dont 5 en attente avant ce chantier) |
| Contradictions preuves ↔ symboles avec ces noms (`check_proofs_symbols.py --names`) | **0** (la seule ouverte, 8C251688 `unite-absente`, est antérieure et hors de ce chantier) |
| Autocontrôle (20 tirages, graine 2026) | **19/20** noms justes ; 1 nom et 3 notes corrigés |

Objectif SC-002 (≥ 100 noms ; `named_pct` ≥ 98,8 % ; échantillon ≥ 18/20) : **atteint**, sous
réserve de la fusion. Aucun fait de ce document ne vient des dumps ([84](84-newserv-patched-dumps.md)).
Aucun téléchargement.

## 1. Règle

Celle de [79] : `probable` seulement avec deux indices concordants parmi : place dans le
répartiteur, transitions écrites (entrée et sortie), motion comparée à un état nommé, SE, objets
créés, déplacement lu, drapeaux connus, appelants, tables. Un nom de classe n'est posé que si
`this` est bien de la classe (P4.29) : les aides appelées sur un autre objet prennent un nom sans
classe (`boss1_dragon_point_occludes_player`) ou la classe de l'objet reçu
(`TTecLukerPosSearch_setup_ring`, `TObjVoloptCage_hit_player_and_break`).

Deux lectures nouvelles, versées dans [45](45-codegen-patterns.md) :

- **P4.30** : dans un gestionnaire `FUN_`, Ghidra type `this` par la base (`TObjEneDD_ST`) et
  écrit `param_1[1].champ` ; le vrai déplacement est `sizeof(base) + champ` (0x3DC + 0x84 = 0x460
  `circle_height` de TObjEneBm3Fly). Tous les champs cités ci-dessous ont été relus aux littéraux
  du désassemblage.
- **P4.31** : les slots de `TMaterialFade` (vptr en +0x14 du membre ; +0x10 `show`, +0x14 `hide`,
  +0x18 `fade_out`, +0x1C `fade_in`) appelés à chaque image signent une apparition (`hide` puis
  `fade_in`) ou une disparition (`show` puis `fade_out`). C'est ce qui lève le doute de [79] sur
  Sorcerer 2 / 3 : les noms de phase étaient justes.

## 2. États d'ennemis et de boss (32 lignes)

| Classe | Phase | Nom | Indices principaux |
|---|---|---|---|
| TObjEneBm3Fly | 0 | `state_leave_nest` | vitesse initiale donnée par le nid (ctor arg7 → +0x428) amortie ×0,9 pendant 40 images ; puis point à 30 du nid ; seule sortie : 1 |
| | 1 | `state_orbit_nest` | tourne autour de `nest_pos` ; SE 0x30023 ; cible à 200 → 2 |
| | 4 | `state_orbit_target` | point à 70 autour de la cible ; demi-tour → `pick_target_with_room` (→ 3) ; entrée après 4 attaques |
| | 5 | `state_return_to_nest` (corrige `state_circle_target`) | point d'arrivée = nid + 30 ; arrivé → 1 ; cible → 2 |
| TObjEneBm3FlyNest | 4 / 5 | `state_enter_second_form` / `state_idle_second_form` | entrée par `state_flinch` à mi-PV ; motions 3..6 contre 0..2 ; décalage −5 → 0 ; lots de 2 / 120 images contre 1 / 150 ; drapeau +0x3C4 |
| TObjEneBm5Wolf | 10 | `state_stalk` | tourne autour de la cible tête tournée ; bond (0xB) si proche ou cible de dos |
| | 12 | `state_arc_run` | arc de rayon 90 à vitesse 1,6 ; → 10 à portée ; aucune entrée écrite en clair |
| | 14 | `state_leader_death_debuff` | minuteur +0x430 posé sur chaque loup par `state_dying` du **chef** ; slot 25 avec les types 0xC (Zalure) et 0xB (Jellen) ; motion du hurlement |
| TObjEneMe1Canadin | 8 | `state_strafe` (promu) | esquives de 8 images autour de la cible ; 4 esquives → décision |
| TObjEneMe3Shinowa | 7 | `state_back_hop` | recul à 7,11 entre les images 15 et 24 si l'arrière est libre ; SE de saut |
| | 8 | `state_orbit_target` | orbite à 80 avec traînées 0x115 / 0x116 ; nouvelle cible → 4 |
| | 9 | `state_fade_out_to_spawn` | `show` + `fade_out` (P4.31) puis phase 0 (retour à `spawn_pos`) |
| TObjEneRe4Sorcerer | 2 / 3 | `state_teleport_in` / `state_teleport_out` (promus) | `hide` + `fade_in` / `show` + `fade_out` ; Bit intangibles ; même SE 0x30006 |
| TObjEneRe7Berura | 3 | `state_awaken` | seule sortie de `state_appear` ; rampes de couleur et d'alpha ; → approche / rotation |
| TObjEneDf2Bringer | 2 / 3 / 7 | `state_appear` / `state_lost_target_fade_out` / `state_post_rush_pause` | fondus P4.31 ; 7 = seule suite de `state_rush` quand `damage_count` < 5 |
| TObjEneGyaranzo | 1 (et 9) | `state_charge` | course vers la cible relue à chaque image ; mines en phase 9 |
| TObjEneBalClawBody | 9 | `state_rush_attack` | approche puis frappe par les slots 22 / 24 / 27 de la cible |
| TBoss2DeRolLe | 0 / 0xD / 0x16 / 0x1C | `state_start` / `state_leap_lane3_to_lane1` / `state_dive_away_resurface` / `state_laser_end` | voie 3 → 1 (entrée et sortie écrites) ; plongée et remontée au point de voie ; fin des quatre lasers (motion 0xE entre 0xD et 0xF) |
| TBoss3VoloptCore | 5 | `state_dying` | `on_death` hérité (8C0C2D90) demande la phase 5 |
| TBoss3VoloptP02 | 1 / 9 | `state_return_to_idle` / `state_cage_attack` (promu) | slot 66 = `ai_idle` ; rayon, lasers de cage, `TObjVoloptCage_hit_player_and_break` |
| TBoss4Zako / Bishi | 1 | `state_return_to_spawn` / `state_fly_straight` | vol vers `spawn_pos` puis recherche (150) ; vol droit jusqu'au minuteur ou au rayon 260 |

Aides d'états : `TBoss2DeRolLe_swim_slow_down_step` / `_swim_sink_step`,
`TObjEneRe7Berura_clear_punch_flag2`, `TObjDubParts_request_return` (l'état 2 ramène la pièce,
`request_break` était faux), `TObjVoloptCage_hit_player_and_break` (frappe puis `on_death` : le
doute de [79] sur « capture » est levé), `TBoss3VoloptP02_net_request_phase_2` (action 4 de
`sub6x15_handler`, comme ses voisines), `volopt_core_sector_slot`, `TBoss4Type1_pick_next_slot_and_kind`,
`boss1_dragon_point_occludes_player` (cône oeil → joueur : transparence du dragon),
`TObjEneDarkGunner_on_status_update_stub`.

## 3. Rôles partiels (lectures et corrections)

| Adresse | Ancien nom spéculatif | Nom | Fait relu |
|---|---|---|---|
| 8C1B0898 | `guide_button_set_mode` | `guide_button_set_depth` | argument flottant (preuve `gap_8C1B0898.cpp`) ; profondeur de `njDrawQuadTexture` / `draw_text_at_depth` |
| 8C1B088C | `guide_button_enable` | `guide_button_enable_top_quads` | seul effet : les 4 `top_quad*` de `TAdGuideButton_render` |
| 8C21A2C0 | `item_drop_quest_drops_enabled` | `item_drop_not_in_challenge` | 8C527F40 = objet `TChallenge` (`TChallenge_create`) |
| 8C250048 | `battle_rankings_has_flagged_entry` | `battle_scores_none_flagged` | rend 1 quand **aucun** joueur n'a le drapeau (sens inverse) |
| 8C101208 | `rader_map_set_draw_scale` | `rader_map_set_min_depth` | plancher de profondeur ([88] impasse levée) |
| 8C15CB04 | `check_room_on_done_ask_other_help` | `check_room_on_withdraw_cancelled` | rappel +0x60 de `TShopGetItemWindow`, état 7 = annulation |
| 8C159D8C | `hunter_guild_vm_quest_list_on_close` | `hunter_guild_offline_vm_list_to_recommendations` | état 9 = `show_recommendations` |
| 8C1CAD38 / 44 | `start_menu_*_mode_flag` | `title_choice_flag_set` / `_get` | seul écrivain `title_menu_execute_choice` (choix 0 / 1) |
| 8C16B85C | `tec_luker_effect_setup_ring` | `TTecLukerPosSearch_setup_ring` | objet reçu = `TTecLukerPosSearch` (vtable 8C27B690) |
| 8C1D02CC | `camera_mode_volopt_core_track` | `TCameraModeVoloptCore_frame_core` | `this` typé, seul appelant son `run_task` |

Les 52 autres lignes promeuvent un nom spéculatif relu tel quel (fenêtres, mode défi, mag,
IME, lobby, sauvegarde de quête VM, combats, objets de décor) ; chaque note donne le corps et les
appelants.

## 4. Modem (80 lignes, zone SDK)

Toutes les fonctions sont des statiques SHC d'une section placée à l'octet ([81] §1, P1.15) ; le
préfixe est le membre. Les rôles viennent du code et des normes publiques (commandes AT Hayes,
V.250 / V.25ter, tonalité d'appel V.25 à 1 300 Hz), pas d'un document hors dépôt.

- **`v25ter` (23)** : l'analyseur des commandes étendues `+M` est complet : `+MS` et `+MA`
  (`=?`, `=`, `?`), listes de modulations (`V21`, `V22`, `V22B`, `V23C`, `V32`, `V32B`, `V34`,
  `K56`… chaînes de l'image), conversions débit ↔ code, sortie (`v25ter_output_string`,
  `_crlf`, `_flush_output`). `+FCLASS` n'a qu'un corps vide (`v25ter_cmd_fclass_stub`).
- **`atcom` (8)** : `ATD` (`atcom_cmd_dial`), `ATH0` (`atcom_go_on_hook`, pendant de
  `atcom_go_off_hook`), `AT&F` (`atcom_load_factory_profile` : trois profils de 0x50 octets),
  `AT&Q`, `AT%HL` (octets du bloc de paramètres en hexadécimal), `AT%L` (diagnostics, lecture de la
  RAM du DSP), contrôle du courant de ligne avant numérotation.
- **`bl` (5)** : liste noire de numérotation (entrées de 0x3C octets, états `*` / `B` / `D`) :
  règle de liste noire, règle de délai, expiration des tentatives.
- **`line_est` (10)** et **`line_mon` (8)** : configuration de la pompe de données, calcul et
  bornage des modulations / débits, tonalité d'appel (1 300 Hz, cadence 60 / 175), surveillance :
  repli et montée de débit, renégociation, réapprentissage V.90.
- **`roc_k56` (16)**, **`roc_cc` (3)**, **`roc_wa` (3)** : écritures en RAM du DSP nommées
  littéralement (`roc_k56_set_dp_ram_702_bit0`), coefficients de biquad et de détecteur, filtres
  du détecteur V.21 de fax, tables plancher / plafond, conversions de débit par état du DSP,
  cadence de tonalité. Le sens des registres du DSP reste non documenté : les noms disent ce qui
  est écrit, pas pourquoi.
- **autres (4)** : `util_mod_hang_up_on_dtr_drop`, `dce_mark_rx_buffer_open`,
  `ee_drver_load_country_and_profile`, `ramdownl_download_post_v8_modules`.

## 5. Reliquat reclassé (130 `FUN_` après fusion)

| Raison | Nombre | Détail |
|---|---:|---|
| talons vides (débogage, édition, scènes) | 12 | `csn_debug_*` 4, `debug_draw_*` 3, `*_apply_edit_params_stub` 2, `keyboard_scene_*_stub` 2, 8C011EEC |
| système | 1 | 8C008300 (tampon de `maigo.bin`, [88]) |
| statiques libc | 3 | 8C12E376, 8C12F09A, 8C12F218 ([88]) |
| états au sens inconnu | 2 | Canadin 5 (8C092138 : attente d'un ordre, bit 4 de `type_in_fighter` jamais posé en clair) ; Canadin 0x11 (8C094E30 : dérive droite à 0,2, aucune entrée) |
| rôle partiel, nom spéculatif gardé | 54 | NPC (3), photon blast (5), caméra (2), IME (4), menu de départ (4), sélection de mots (5), bataille (3), divers |
| zone SDK : modem | 10 | `roc_k56` 4 (8C3EFDFA, 8C3F0DC4, 8C3F0FDC, 8C3F1016), `atcom` 8C3E1462, `dte_vxd`, `dteapi`, `ee_drver` 8C3E98DA, `messages`, `roc_wa` 8C3F48F0 |
| zone SDK : Kamui récent, `kmtex`, `fballoc` / `texsubs`, `njsprite`, `bgplane`, `interupt`, `kmsurfac` | 31 | inchangé depuis [81] |
| zone SDK : conflits, fragments, Sofdec, Shinobi, TCP | 17 | `sdSndMemWrite*` 2, `njFade*` / `njFog*` 2, `mps_lib` 3, `mpvasec`, `kdapi`, `pdmain`, `syintisr`, `njcreatelight` 2, `njltsrcs3`, `dl` 8C3D2BDC (renvoie 0), 8C3D5BB4 (rappel de `AT_disp`), 8C3FFF84 |

## Impasses

- **Canadin 5 et 0x11** : voir le tableau. Le reste des états de Canadin (3 / 4 = slots 0x75 /
  0x76 des filles) n'est pas un `FUN_`.
- **Wolf 12** : aucune entrée écrite (pas de `mov #12,r5` hors de l'état lui-même) ; nom
  `probable` sur le déplacement et les sorties seulement. À surveiller si une transition par
  donnée apparaît.
- **NPC** (8C10CF80, 8C10DB58, 8C10E98C) : le rôle « meneur » de +0x78 vient du nom de champ ;
  pas de second indice.
- **Photon blast** (8C168D64, 8C169254, 8C185598, 8C1EE0A0, 8C21E7BC) : le sens de « chaîne »
  n'est toujours pas prouvé ([79]) ; 8C21E7BC sert aussi aux glyphes de verrouillage.
- **`trigger_object_set_script_id`** (8C0F18A8) : la valeur 100..999 choisit le fil de quête
  8C4EC020 au lieu de 8C4EC024 ; « script » n'est pas établi.
- **`rel_holders_init`** (8C105238) : 8C4E65C0 n'est relu par aucun littéral ([88]).
- **Modem** : 8C3EFDFA (1 110 octets, tables plancher / plafond) et les registres +0x48 / 0x2E4 /
  0x302 du DSP : pas de documentation publique de ce DSP.
- **Kamui récent et `njsprite`** : non repris ; rien de neuf depuis [81].

## Points pour l'agent principal

1. **Fusion** : `build/p21-us2/names.csv` → `symbols/analysis-names.csv` (92 lignes ; 91 remplacent
   une ligne `speculative` de même adresse (52 au même nom, 39 renommées), 1 remplace la ligne `probable` 8C056EA0
   `TObjEneBm3Fly_state_circle_target` → `TObjEneBm3Fly_state_return_to_nest`) ;
   `build/p21-us2/sdk-names.csv` → `symbols/sdk-analysis-names.csv` (80 lignes nouvelles).
   0 collision de nom, 0 adresse dans `method-names.csv`, notes sans virgule.
2. **Effet attendu** (simulation sur une copie de `symbols/` dans `build/p21-us2/sim`, non
   versionnée) : 176 `FUN_` renommées, `named_pct` 98,5 → 99,4 %. Aucune fonction à créer.
3. **`check_proofs_symbols.py --names`** sur les deux fichiers : 0 contradiction de nom, de
   `this` ou de prototype ; la contradiction ouverte 8C251688 (`unite-absente`,
   `TEffStarLight2D_PadTest`) existait avant ce chantier.
4. [79] cite `TObjEneBm3Fly_state_circle_target` pour 8C056EA0 (phase 5) : c'est le retour au
   nid ; l'orbite autour de la cible est la phase 4 (8C0568F8).
5. Le nom de champ `leader_id` (+0x3FC) de TObjEneBm5Wolf est juste ; +0x434 (`f_0434`) reçoit
   l'id du **tueur** du chef (`state_dying` du chef) : candidat pour US4.
6. Ne pas lancer `tools/coverage.py` sans `--no-append` (non lancé ici).

## Autocontrôle

`random.Random(2026).sample(lignes de names.csv + sdk-names.csv triées par adresse, 20)`, relues
contre le corps, les appelants et le désassemblage :

| Adresse | Nom | Verdict |
|---|---|---|
| 8C13B8C8 | `volopt_core_sector_slot` | conforme ; **note corrigée** (au-dessus de Y = 25 rend l'emplacement 0 ; indice + 4 × secteur ; −1 si l'entité manque) |
| 8C2437B4 | `cmode_mark_solo_window_closed` | conforme |
| 8C3EFD2A | `roc_k56_lookup_u16_step_table_desc` | **renommé** `roc_k56_lookup_u16_ceil_table` : la recherche rend la clé égale ou **suivante**, pas la précédente ; les deux voisines deviennent `_floor_table` |
| 8C3F2C8C | `roc_k56_write_biquad_coefs` | conforme (5 mots consécutifs ; appelants `_init_biquad_*`) |
| 8C3FAE8E | `v25ter_set_output_mode` | conforme |
| 8C101208 | `rader_map_set_min_depth` | conforme (lecture unique : plancher) |
| 8C1CAD38 | `title_choice_flag_set` | conforme |
| 8C3FA1C8 | `v25ter_report_ma` | conforme (`+MA: ` puis la liste) |
| 8C3FA584 | `v25ter_print_modulation_name` | conforme (bit le plus fort d'abord) |
| 8C3F4678 | `roc_wa_load_v34_table_from_2e3` | conforme |
| 8C3EAA10 | `line_est_clamp_rates_to_modulation` | conforme (relu en entier) |
| 8C3FA01A | `v25ter_is_extended_family_letter` | conforme |
| 8C3F4408 | `roc_k56_rx_rate_code_state_c0` | conforme (état 0xC0 et cas restant) |
| 8C3EEB40 | `roc_cc_get_tone_detector_table` | conforme (pas de 0x3C entre les tables) |
| 8C3FA126 | `v25ter_cmd_fclass_stub` | conforme |
| 8C3EB386 | `line_est_cadence_calling_tone` | conforme (1 300 Hz ; 60 / 175) |
| 8C1E261C | `ime_reading_has_voicing_marks` | conforme ; **note corrigée** (rend aussi 1 sur un code 0xE0..0xFF) |
| 8C055618 | `TObjEneBm3Fly_state_leave_nest` | conforme (littéraux 0x428..0x464 relus) |
| 8C3FA440 | `v25ter_report_ms_modulations` | conforme |
| 8C0D9498 | `LockOn_handle_candidate` | conforme |

Résultat : **19/20** noms justes ; un nom remplacé (8C3EFD2A) et trois notes corrigées
(8C13B8C8, 8C1E261C, 8C3EFD2A) dans les fichiers de sortie.

Patterns versés dans [45](45-codegen-patterns.md) : **P4.30** (champ d'une fille lu par
`param_1[1]` sur la base) et **P4.31** (fondu `TMaterialFade` appelé à chaque image) ; deux lignes
d'index.
