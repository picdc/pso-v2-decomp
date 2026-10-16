# 29 — Fonctions nommées par lecture du code, suite (phase 7, chantier US2)

_2026-10-16. Tâches T005, T006 et T012 de `specs/006-units-signatures-debt/tasks.md` (SC-002)._

La méthode est celle de la phase 6 ([25](25-analysis-names.md)) : lecture du C exporté et du SH-4,
des appelants, chaînes, appels SDK, champs et globales nommés, sans aucun nom d'origine. La
nouveauté est l'organisation : **deux lecteurs indépendants**, chacun sur une moitié de l'espace
du jeu (A : adresses < 8C150000 ; B : ≥ 8C150000), écrivant dans `build/` ; l'agent principal
relit un échantillon de chaque lot, puis fusionne dans `symbols/analysis-names.csv`, que
`tools/name_functions.py` lit comme en phase 6.

## Résultat

| | Lecteur A | Lecteur B | Total |
|---|---:|---:|---:|
| Noms `analysis` / `probable` | 416 | 431 | **847** |
| dont remplacements de `X_update_<ADDR>` | 2 | 0 | 2 |
| Fonctions lues et écartées (listées avec leur raison) | 343 | — | — |

`symbols/analysis-names.csv` passe de 449 à **1 296** lignes. Aucune collision de nom ni
d'adresse entre les deux lots, ni avec `symbols/functions.csv` (contrôlé à la fusion).
`name_functions.py` reste déterministe (deux exécutions, même md5).

Pivots de la phase 6 résolus : 8C1AD128 (158 appels) = `action_palette_ctor` (palette d'actions,
où la mag écrit les photon blasts) ; 8C04A798 = `entity_apply_gravity_and_land` ; 8C0420DC =
`vec3_normalize_xz` ; 8C0A75E0/8C0A79A0 (`TParticleCtrl_*`) ; 8C075BF0 =
`weapon_get_node_world_point` ; fonctions communes de zone 8C033EF4… ; accesseurs des règles de
combat 8C42D95C = structure `BattleRules` de newserv décalée d'un octet (46 `battle_rules_*`).
Impasse : 8C05A254 (setter d'un champ +0x394 lu seulement ailleurs).

## Relecture indépendante (agent principal)

Graine 11 (différente de celle des auteurs, 2026), 20 noms par lot, notes confrontées au code de
l'export pour 4 noms par lot (`is_room_cleared`, `local_player_can_warp`, `cnk_next_chunk`,
`TParticleCtrl_suppress_emission` ; `text_contains_banned_word`, `tech_levels_cap`,
`TWindowMainMenuCommand_move_to_row`, `battle_rules_get_sonar_count`) : **20/20** pour A,
**20/20** pour B. Les auto-contrôles des lecteurs (graine 2026) surreprésentaient une famille
(chargeurs d'actifs pour A, `battle_rules_*` pour B) : ils ne remplacent pas cette relecture.

## Notes des lecteurs

Les notes de travail sont reproduites ci-dessous (familles, pivots, impasses, fonctions SDK
repérées, hypothèses fragiles). Les outils de travail (`idx.py`, `add.py`, `loaders.py`…) sont
restés dans `build/p7-us2/` et `build/p7-us3/` (non versionnés).

### Lecteur A (< 8C150000)


_Plage : fonctions anonymes d'adresse < 8C150000. Le lecteur B traite ≥ 8C150000._

#### Résultat

- `build/p7-us2/names.csv` : **416 noms**, tous `analysis` / `probable`, format de
  `symbols/analysis-names.csv`, trié par adresse, notes sans virgule (`;` à la place).
- Aucun nom `certain` : aucune chaîne de debug ne nomme la fonction elle-même (les chaînes
  rencontrées nomment la classe, le fichier ou le message, cf. § 3.9 de docs/25).
- 414 fonctions `FUN_` nommées ; 2 noms génériques `X_update_<ADDR>` remplacés
  (`TTecSlicer_update_8C138020` → `TTecSlicer_destroy_on_wall_hit`,
  `TObjEnemyCustom_update_8C0C2928` → `TObjEnemyCustom_idle_fall`).
- Contrôles (script de validation, voir fin) : identificateurs C valides ; aucun doublon interne ;
  aucun conflit avec `symbols/functions.csv` (autres adresses), `symbols/analysis-names.csv` ni
  `build/p7-us3/names.csv` (431 lignes au moment du contrôle) ; aucune adresse ≥ 8C150000 ;
  aucune adresse déjà nommée en phase 6.
- 343 fonctions lues et écartées, consignées une par une avec la raison dans
  `build/p7-us2/skip.txt`.

#### Méthode

Celle de docs/25 § 1 :
- index de l'export C (`build/p7-us2/idx.py`, copie de `build/p6-us2/idx.py`, plage limitée à
  `8C010000–8C150000` hors libc `8C12B388–8C130810`, cache `idx.pkl`) ; lecture par fan-in
  décroissant (`idx.py rank`), avec une vue compacte (`idx.py v ADDR…`) qui affiche le corps et les
  appelants ;
- SH-4 par `dis.sh` quand Ghidra perdait les flottants (8C04A798, 8C0420DC, 8C044438, 8C042340,
  8C03F41C, 8C073550) ; constantes lues dans `baserom.bin` (gravité −0.10889, 90000.0 = 300²,
  65536/2π…) ;
- tables de pointeurs lues dans l'image : `game_mode_table` (8C2EECB0), tables d'actifs par zone
  8C2F8CA8 (objets) et 8C2FA8F4 (ennemis), tables partagées 8C31D7B0 / 8C31D810, table des
  gestionnaires de `root_protocol` installée par `TLobby_ctor` ;
- `build/p7-us2/loaders.py` (repris de `build/p6-us2/loaders.py`) : classe d'un chargeur d'actifs =
  classe des méthodes qui lisent les globales qu'il écrit ;
- newserv `CommandFormats.hh` / `ReceiveSubcommands.cc` pour les commandes 6x (formats seulement,
  aucun code recopié) ;
- `build/p7-us2/add.py` (copie adaptée de `build/p6-us2/add.py`) : écrit `names.csv`, refuse les
  identificateurs invalides, les doublons, les adresses ≥ 8C150000 ou déjà nommées en phase 6, les
  noms déjà pris par `analysis-names.csv` ou `build/p7-us3/names.csv`. Lots dans `b1.txt`…`b25.txt`
  (format `ADDR|nom|note`), rejoués intégralement pour reconstruire le CSV.

**Incident corrigé.** La première version de `add.py` découpait la ligne sur tous les `|` : les
notes contenant `|=` (12 lignes) étaient tronquées et le reste passait dans la colonne
`confidence`. Correction : découpage sur les deux premiers `|` seulement, confiance fixée à
`probable`, CSV reconstruit depuis les lots ; contrôle : 416 `probable`.

#### Familles nommées

| Famille | Effectif | Exemples / indices |
|---|---|---|
| Chargeurs et libérateurs d'actifs par classe | 50 | `X_load_assets` sans appel direct, trouvés dans les tables de zone {chargement; libération}; classe par lecteurs des globales (`TObjEneMoja`, `TObjEneSaver`, `TObjNpcMale*`/`Female*`, `TOSignCave0x`…) ; libérateurs `TOFenceAncient01..03_release_assets`, `TOKeyAncient01_release_assets` (seconde entrée de la paire) |
| Tables de zone | 8 | `area_load/release_object_assets` (8C033F14/8C033F5C) et `_enemy_assets` (8C03C730/8C03C758), enveloppes `current_area_*` : **pivots de phase 6 résolus** (8C033EF4, 8C033F3C, 8C03C6F0, 8C03C710) |
| Cible des ennemis (`TObjEneDD_ST`) | 13 | champs +0x3A8 (id), +0x3AC (pointeur), +0x3B0 (point), +0x3BC (direction), +0x3C8 (distance), compteurs +0x3CC/+0x3D0 et +0x3D4/+0x3D8 ; `find_nearest_visible_player/enemy` ; `TObjEneDD_ST_update_target_direction` (pivot 8C05C130) |
| Entités, mouvement, sol | ~30 | `entity_apply_gravity_and_land` (**pivot 8C04A798**), `vec3_normalize_xz` (**pivot 8C0420DC**), `entity_turn_toward_direction` (pivot 8C044310), `entity_is_view_blocked`, `entity_find_nearest_player_in_view`, `entity_add/subtract_hp/tp`, `entity_set_hp_clamped`, ombres au sol |
| Ensembles de carte (set files) | ~26 | `map_object_sets`/`map_enemy_sets` : drapeau 8 = vaincu/détruit (newserv 6x76, `qop_88_if_zone_clear`, `qop_89_chk_ene_num`), `send_set_entity_set_flags`, `is_room_cleared`, `build/apply_set_flags_snapshot` (6x6E), conversion en coordonnées monde par bloc (`find_map_block_by_id`, « NOT FOUND BLOCKINFO ») |
| Commandes 6x émises | 14 | 6x0B, 6x12, 6x1B, 6x21, 6x22/6x23, 6x24, 6x25, 6x26, 6x29, 6x2B, 6x2C, 6x2F, 6x31, 6x61, 6x76, 6x9A — formats newserv cités dans les notes |
| Joueur local et drapeaux | ~20 | `local_player_disable/enable_actions` (`qop_70/71`), `_disable/enable_warp`/`can_warp` (`qop_6B/6C`), `TObjPlayer_hide/show/is_hidden` (bit 0x2000000, sub6x22_handler), `local_player_*_window_lock` |
| Modes de jeu et boucle | ~25 | entrées 15 (hors ligne) et 16 (en ligne) de `game_mode_table` ; requêtes `request/clear_*/…_requested` (8C42D640 étage, 8C42D644 lobby, 8C42D648 quête) ; `set_return_sequence`/`goto_return_sequence` ; `lobby_reload_map`, `lobby_enter_from_game` |
| Gestionnaires réseau `TLobby_on_*` | 23 | nommés d'après les champs `root_protocol->handle_XX_…` qui les reçoivent dans `TLobby_ctor` + traces (« Registed. », « Game start %d »…) |
| Particules | 6 | `TParticleCtrl_suppress_emission` (**pivot 8C0A75E0**), `_or_flags` (**pivot 8C0A79A0**), `_resume_emission`, `_set_entry(_index)` |
| Armes et objets | ~12 | `weapon_get_node_world_point` (**pivot 8C075BF0** : la méthode +0x138 du porteur est `TObjPlayer_v76`), `weapon_draw_at_owner_node`, `item_draw_save/restore_nj_state`, `TTecSlicer_create`, `TTecReverser/Grants/Zonde_create` |
| Son | 9 | `snd_system_init` (manatee.drv, sdDrvInit…), `snd_adxt_init`, `snd_update_frame`, `snd_init_sound_mode`, volumes BGM |
| Caméra | 10 | `camera_set_target_player`, `camera_quake` (`qop_80_cam_quake`), `camera_system_init/release`, `camera_screen_save_disable_clip`/`restore` |
| Éditeurs de debug | 18 | `TGroupSetEditor_draw_*` / `TGroupEnemySetEditor_draw_*` d'après les étiquettes affichées (« POS X », « ANG X », « WORK 1 »…) |
| Texte et police | ~8 | `sjis_to_glyph_index`, `font_char_width`, `glyph_quad_set_size`, `small_font_*`, `text_parse_escape_codes` (« \tC », « \tE », « \tJ ») |
| Divers utilitaires | ~25 | `int_list_*` (liste {tableau; vide; nombre; capacité}), `clamp_int`, `vec3_*`, `PSOV2Encryption_decrypt_subtract`/`build_shuffle_table`, `system_shutdown`, `screenshot_save_to_vmu` |

#### Pivots de la phase 6 (docs/25 § 7)

| Pivot | Statut |
|---|---|
| 8C04A798 | **nommé** `entity_apply_gravity_and_land` (velocity_y +0x31C, bit 0x800000 « au sol ») |
| 8C075BF0 | **nommé** `weapon_get_node_world_point` (classe porteuse toujours anonyme, nom en snake_case) |
| 8C05A254 | **impasse** : simple setter de +0x394 (valeurs 0..16) ; le champ n'est lu qu'au-delà de 8C150000 (8C15xxxx/8C16xxxx, plage du lecteur B) — à reprendre par celui qui nommera ces lecteurs |
| 8C0A75E0, 8C0A79A0 | **nommés** (bit 1 de `TParticleCtrl+0x30` = « sauter l'émission de cette période », effacé par `run_task`) |
| 8C0420DC | **nommé** `vec3_normalize_xz` |
| 8C05C130, 8C05C4E0 | **nommés** (`TObjEneDD_ST_*`) |
| 8C044310 | **nommé** ; 8C04467C reste en **impasse** (vitesse vers un point, flottants mal décompilés) |
| 8C033EF4 et voisines | **nommées** (tables d'actifs par zone) |
| accesseurs des règles 8C42D95C (8C244718…) | **hors plage** (≥ 8C150000) : relève du lecteur B |
| 8C1AD128 | hors plage |

#### Impasses principales (détail dans skip.txt)

- Machines à états et calculs flottants longs : déplacements d'ennemis (8C044534, 8C044854,
  8C044A54, 8C05A9F8, 8C05AFCC…), techniques (8C0ADF80 2722 octets, 8C0B5BAC), collisions de
  sphères (8C052790, 8C052AAC).
- Setters de champs au sens inconnu : +0x394, +0x38C résolu (voir plus bas), +0x3A4, +0x390/+0x39C
  (état d'ennemi), `game_flags & 0x20`, 8C42D608 résolu, 8C01C1xx résolus.
- Famille 8C116xxx/8C1181xx (tables par joueur 8C42D6C0, `TFogEditor`) : rôle non établi.
- Requêtes synchrones à 8C317028 (8C1057E8, 8C105820, 8C105898 : commandes 1/2/4 attendues par
  `njWaitVSync`) : serveur non identifié (fibre de fichiers ?).
- Fonctions vides `rts; nop` (8C011E8C, 8C011E94, 8C051DEC, 8C051DF0, 8C05A478, 8C087478, 8C087AD8,
  8C0C57E8, 8C0C57EC) et `return 1` (8C035388) : laissées anonymes (stubs indiscernables).

#### Fonctions de bibliothèque repérées (non nommées)

| Adresse | Hypothèse | Indice |
|---|---|---|
| 8C35D73E | `ADXT_SetOutVol` probable | appelée par `snd_adxt_set_bgm_volume` sur les poignées ADXT de musique |
| 8C35CEC0 | `ADXT_Create` probable | `snd_adxt_init` : (canaux; tampon; taille 0x2D0C4 / 0xA884) puis `ADXT_SetAutoRcvr` ; message « can't create ADXT BGM %d » |
| 8C3592E4 | rappel d'erreur ADX (`ADXT_EntryErrFunc` ?) | appelée par `snd_adxt_init` avec une fonction et 0 |
| 8C359986 | chargement AFS (ADXF ?) | `load_platex_afs_tables` : (nombre; "PLATEX.AFS"; tampon; taille) |
| 8C39EBD4 / 8C39EC04 | paire Ninja d'activation/désactivation (non identifiée) | 8C108AC4 et 8C075040/8C075070 les appellent selon un drapeau |
| 8C38BA4C | `njSin` | appelée avec `njCos` sur le même angle dans `rotate_point_2d` |
| 8C238552 / 8C23859C | requête UA de la bibliothèque Dricas | `dricas_ua_query` (« UA_Query() ReturnCode %d ») ; dans l'îlot Dricas de source-layout |

Aucun nom de bibliothèque n'a été attribué (aucune n'est dans ma plage).

#### Hypothèses fragiles (noms dont je doute le plus)

1. `TObjEnemy_set_drop_rt_index` (8C05BC88) : +0x38C est l'octet `rt_index` de la demande 6x60
   (8C1633A0) et sert aussi à `remap_enemy_se_id` → l'interprétation « type d'ennemi » est
   cohérente mais le nom de champ vient de newserv.
2. `local_player_set/clear/has_window_lock` : le bit 0x200 de `player_flags` est posé par les
   fenêtres de menu/chat ; l'effet exact (blocage des entrées ?) n'est pas vérifié.
3. `TParticleCtrl_suppress_emission` / `_resume_emission` : effet d'une seule période.
4. `area_load_demo_camera_models` / `demo_camera_get_params` : rôle « démo » déduit des appelants
   (`TBoss1DragonDemo_run_task`, `TObjDFDemo*_ctor`).
5. `shop_counters_init` / `_release` : table de 7 entrées à pas de 5 mots commençant par
   « WEAPON STORE » ; le contenu des entrées n'a pas été lu.
6. `player_send_enable_pk_mode` (6x1B) : nom newserv ; en v2 les appelants (`sub6x69_handler`,
   PNJ 8C110760) suggèrent un usage différent.
7. `vec3_to_angles_bams` : l'ordre des axes du premier atan2 n'est pas certain.
8. `entity_draw_ground_shadow` / `draw_ground_shadow_at` : le sprite dessiné (8C11ACE8) est supposé
   être l'ombre (`ha_u032_kage.pvm` chargé par `load_shadow_texture`).
9. `request_quest_start` (8C42D648) : déduit du traitement (8C11585C charge la quête) et de
   l'appelant 8C208490 (fin de téléchargement).
10. `TLobby_on_regist_check` (8C017D80) : installé dans un champ non nommé `f_B120`.

#### Pour l'agent principal

- `symbols/globals.csv` pourrait gagner : 8C428D58 = identifiant du chef de partie (lu par
  `send_to_leader_or_dispatch_offline`, `local_player_is_floor_leader`) ; 8C42D640/644/648 (requêtes
  de changement d'étage, de rechargement du lobby, de démarrage de quête) ; 8C42D608 (séquence de
  retour) ; 8C477BE0 (liste des requêtes de lecture asynchrone).
- Champs : `TObjPlayer`/entités `game_flags` bit 0x2000000 = caché (6x22) ; bit 0x800000 = au sol ;
  `TParticleCtrl+0x30` bits ; `TObjEneDD_ST` +0x3A8..+0x3D8.
- 54 fonctions de libération des tables de zone ne sont pas des fonctions dans `functions.csv`
  (dette n° 6) : les nommer exigera d'abord de créer les fonctions.

#### Auto-contrôle (graine 2026, 20 noms tirés dans names.csv)

| Adresse | Nom | Verdict |
|---|---|---|
| 8C026450 | `local_player_set_window_lock` | ✔ bit 0x200 + masque 0x406 ; posé par les ctors de fenêtres (sens exact : voir doutes) |
| 8C05A260 | `load_bml_model` | ✔ malloc9(0x440) + `TBinModel_load_bml(m; 1; entrée)` |
| 8C09EA74 | `object_set_entry_or_flags` | ✔ `set_flags |= r5` si +0x84 |
| 8C09EBB4 | `object_sets_update_group_flags` | ✔ (room; group) → `(flags & and) | or` |
| 8C0F2BCC | `TOFenceAncient01_release_assets` | ✔ seconde entrée de la paire de 8C0F2B2C |
| 8C01D5FC | `entity_reserve_object_ids` | ✔ 8C42D684 = compteur de base 0x4000 (objets) |
| 8C03C710 | `current_area_release_enemy_assets` | ✔ |
| 8C0C5648 | `angle_diff_s16` | ✔ |
| 8C0E7C70 | `game_mode_offline_run` | ✔ entrée {boucle} du mode 15 |
| 8C0A52B0 | `area_release_demo_camera_models` | ✔ (rôle « démo » probable) |
| 8C07FDA8 | `TItemMag_load_pmt_params` | ✔ `item_pmt_get_mag` → champs du mag |
| 8C12947C | `TContainerAncient01_load_assets` | ✔ fe_obj_h_s_konte.bml, lu par la classe |
| 8C0B34DC | `TTecGrants_create` | ✔ alloc 0x168 + vtable/nom TTecGrants |
| 8C0A3094 | `camera_screen_save_disable_clip` | ✔ (nom corrigé pendant le contrôle : « clip_2d » était trompeur) |
| 8C11AA98 | `TObjHashiVersus2_load_assets` | ✔ |
| 8C1249EC | `TObjNpcFemaleMacho_load_assets` | ✔ |
| 8C12431C | `TObjNpcFemaleBase_load_assets` | ✔ |
| 8C09E1A8 | `object_create_table_find` | ✔ |
| 8C120078 | `TObjNpcMaleFat_load_assets` | ✔ |
| 8C124684 | `TObjNpcFemaleDwarf_load_assets` | ✔ |

20/20 (auto-contrôle, pas la relecture indépendante). L'échantillon est riche en chargeurs
d'actifs (12 % du fichier) ; les noms les plus fragiles sont listés ci-dessus.

Pendant le contrôle, six notes de chargeurs écrites sans lire le corps (« charge le modèle ») ont
été complétées par le nom de fichier réellement chargé (8C12947C, 8C124BA0, 8C124D54, 8C12B218,
8C141914, 8C14D180).

### Lecteur B (≥ 8C150000)


#### Résultat

- `build/p7-us3/names.csv` : **431 noms**, tous `analysis` / `probable`, triés par adresse.
  Aucun `certain` : aucune fonction lue ne porte une chaîne de debug qui la nomme elle-même.
- Toutes les adresses sont ≥ 8C150000, sont des `FUN_…` de `symbols/functions.csv` (aucun
  `X_update_<ADDR>` remplacé), hors `sdk-matches.csv`, hors îlots `range:` de
  `source-layout.csv` (MSL, PPP/TCP, Dricas, SHC divers).
- Contrôles automatiques (`add.py` à chaque ajout, puis contrôle global) : identificateurs C
  valides ; noms uniques dans le fichier et absents de `functions.csv`,
  `symbols/analysis-names.csv` et `build/p7-us2/names.csv` (297 noms du lecteur A au moment du
  contrôle final) ; aucune adresse commune avec le lecteur A.

#### Méthode

Méthode de la phase 6 ([docs/25](../../docs/25-analysis-names.md)). Outils (non versionnés,
dans ce répertoire) :

- `idx.py` : copie de `build/p6-us2/idx.py` (index de `build/decomp`, appelants) ; cache
  `idx.pkl` ;
- `rank.py` : anonymes de 8C150000–8C26C140 et 8C28D390–8C28FB30 par appels décroissants,
  îlots et SDK exclus, déjà nommés retirés ;
- `dump.py LO HI` : anonymes d'une plage avec corps compact et appelants (lecture par
  voisinage, la plus productive) ; `peek.py ADDR…` : corps compact et trois lignes d'appel ;
- `loaders.py` : copie de `build/p6-us2/loaders.py` (chargeurs `X_load_assets` sans appel
  direct, classe par les lecteurs des globales écrites). **Correction** : l'expression
  `\bs_…` de la phase 6 ratait les chaînes référencées par `PTR_s_…` (pas de frontière de mot
  après `PTR_`) ; ici `s_…` sans `\b`.
- `add.py` : ajout validé (voir ci-dessus) ; `rd.py` lit mots et chaînes de `baserom.bin` ;
  `dis.sh` désassemble.

Ordre suivi : pivots par appels décroissants (dont 8C1AD128), puis leur voisinage, puis les
petites fonctions appelées au moins deux fois, puis les émetteurs de sous-commandes 6x
(identifiés par newserv `CommandFormats.hh`), puis les chargeurs de ressources.

#### Familles (effectifs)

| Famille | Noms | Indices principaux |
|---|---|---|
| `battle_rules_*` | 46 | 8C42D95C = BattleRules de newserv décalée d'un octet (l'octet 0 est le drapeau lu par `is_battle_mode`). Correspondance établie par 8C24E8E0, qui recopie la structure de quête (`DAT_8c528028`, remplie par `qop_F812…`) champ par champ, et par les bornes de chaque accesseur, identiques aux énumérations de newserv (tech 0..2, armes 0..3, mag 0..1, outils 0..2, pièges 0..1, respawn 0..2, meseta 0..2, pièges ≤ 20, temps ≤ 162000). Getters, setters, `battle_rules_reset`, `battle_rules_apply_quest_rules` |
| `TWindowMenuIconLine_*`, `icon_line_item_*`, `TWindowCheckBox_*` | 42 | ajout de lignes (objet, ItemData, case à cocher, « No Item/Trap/Mail »), curseur, défilement, validation/annulation (sons 0x50001/0x50006/0x50016 comme `TWindowMenu_confirm/_cancel`), cases 0x14/0x15. `TWindowCheckBox` = vt8C2822F4 (`class-hierarchy.csv`) |
| `frontend_screen_goto_*` (+ `frontend_screen_create_requested`, `frontend_camera_set_default`) | 25 | 23 fonctions de 14 octets : indice d'écran dans 8C334B78 et demande 8C4F3940 ; 8C1CC4D4 construit l'écran par un switch. Noms suffixés par la vtable de l'écran (classes anonymes) |
| Joueur : `player_send_*`, `player_phase_*_handler`, `player_attack_*`, `tech_*`, `player_get_*` | ~60 | phases de `player_phase_dispatch` reconnues par la sous-commande qu'elles émettent (6x3E…6x58 de newserv) ; structure d'attaque +0x754 (type 0..2, étape de combo 0..2) ; structure de technique +0x3BC (technique choisie, cibles, niveaux ; 6x8D/6x47) |
| `TWindowMenu_*` | 13 | taille, défilement, repli/dépli sur l'élément du curseur, éléments désactivés |
| `TPlyItem_*`, `item_*`, `mag_*` | ~35 | parcours de l'inventaire (+0x1AC), entrées de 0x1C octets (PlayerInventoryItem de newserv), ItemData (empilable, quantité, bonus DFP/EVP d'armure, modificateur d'unité, rang S, rareté) |
| Quêtes : `quest_flag_*`, `quest_context_*`, `TQuestThread_*`, `quest_*register*` | ~20 | 1024 drapeaux par difficulté (pendant de `quest_flag_get`), 6x75, VM de quête (contexte, registres, fils, gestionnaires d'étage) |
| VMU : `vmu_lcd_*`, `vmu_file_task_update`, … | ~14 | écrans LCD des VMU (`pdVmsLcdWrite1`, bitmaps 48×32), machine à états de sauvegarde |
| Challenge / bataille : `send_challenge_*`, `cmode_*` | ~10 | 6x7C/8A/95/97/9D de newserv ; valeurs codées (bits comptés, xor) |
| Fenêtres diverses (`TWindowMainMenu*`, `TWindowHelpItem_*`, `TWindowOptionCtrl_*`, `stat_line_part_*`) | ~25 | |
| Boss / objets / effets (`TBoss4Type2/3_set_action`, `TBoss4DarkFalz_change_state`, `TItemEff*_create`, `camera_fade_*`) | ~20 | |
| Chargeurs `*_load_assets` | 34 | 28 par classe unique, 6 à préfixe partagé (nom tiré du fichier) |
| Divers (`action_palette_*`, `vibration_*`, `word_filter_apply`, `seconds_to_hms`…) | reste | |

#### Pivot 8C1AD128 (impasse de la phase 6)

`action_palette_ctor` : mot 0 = page active, deux pages de 4 entrées (type u8, id u8, drapeaux
u16). Lu par `TWindowActionPalette_run_task` (8C1AD28C) ; 8C1ACC6C traite le type
(1 attaque, 3 technique, 4 objet, 6 photon blast) ; la mag écrit des entrées de type 6
(8C1AD360). Huit fonctions de la famille nommées.

#### Hypothèses fragiles (à relire en priorité)

- `camera_fade_*` : le sens de la comparaison de profondeur (≥ 28) n'est pas vérifié ; le rôle
  « fondu près de la caméra » repose sur l'alpha qui descend vers −0,7.
- `player_attack_get_type` / `_get_next_type` / `_get_combo_step` : +0 type d'attaque (le
  ×1,25 et l'effet spécial pour 2), +0x10 étape de combo (incrémentée, plafonnée) ; l'inverse
  n'est pas exclu.
- `mag_stats_init_default` : seul `[2] = 500` (DEF 5,00) est interprété.
- `chat_shortcut_get_entry/_is_set` (entrées de 0x40 octets en +0xC8C du fichier personnage) et
  `symbol_chat_*` : rôle tiré des fenêtres appelantes.
- `TWindowMainMenu_restore_after_submenu`, `hud_hide_for_event`/`hud_show_after_event` : noms
  de rôle d'après les champs touchés.
- `player_send_switch_interaction_6x50` envoie le mot +0x64 comme 6x51 ; le nom suit newserv.
- `frontend_screen_goto_vtXXXX` : nom exact du rôle, mais suffixe structurel (vtable anonyme).
- `TWindowCheckBox_add_item_centered` : le bit 0x400 décale le libellé d'une demi-largeur au
  rendu.
- `item_drop_rand_float`, `rand_pick_weighted_index` : tirage par `PSOV2Encryption_next` ; le
  rôle « tirage d'objets » vient de l'appelant `item_drop`.

#### Impasses (non nommées)

- **TWindowDD** (8C2107xx–8C2160xx : 8C212A90, 8C213130, 8C2138CC, 8C21172C, 8C216230, 8C20B3C8…) :
  machines à états du navigateur/éditeur « DD », structures non comprises.
- Parcours récursifs de `TItemList` (8C169A04…8C16A734) : seuls les points d'entrée sont nommés.
- 8C1E2284 / 8C1E2334 / 8C1E2138 : enregistrements à longueur préfixée du clavier (historique ?).
- 8C1C9900 / 8C1CA46C : octet 5 (arme), 3 (armure/outil) ou 2−200 (mag) de l'ItemData, remis à 0
  par les gestionnaires 6x2B/5D/5F : sens inconnu (emballage cadeau ?).
- 8C209C58 / 8C209CF0 : bits 8–9 et 13–15 du mot d'options (vitesse des fenêtres ?).
- 8C181ED0 / 8C181F10 : deux comparaisons identiques des sauvegardes (codes 2/4/5/6).
- 8C2443A0, 8C2443B8, 8C244410 : bornes de temps du mode challenge.
- 8C252D3C, 8C252D68, 8C1EB188, 8C1D7E7C, 8C219CC8, 8C1858E0, 8C18589C : rôle exact non établi.
- Destructeurs génériques sans classe (8C19A0A8, 8C19A108, 8C19A458, 8C193090) et
  fonctions vides (8C19A12C, 8C189EF8, 8C1AE70C) : pas de nom utile.

#### Fonctions de bibliothèque

Aucune fonction SDK ou libc non reconnue dans la plage lue. 8C18EF84 (boucle infinie après
`exit`/`abort`) appartient déjà à l'îlot MSL (`range:8C18D360-8C18EF84`, rattachée au membre
startup) et n'a pas été nommée.

#### Auto-contrôle (graine 2026, 20 noms tirés dans le CSV)

| Adresse | Nom | Verdict |
|---|---|---|
| 8C1742D4 | `TQuestThreadBoard_create` | ✔ alloue 0xA8 et appelle `TQuestThreadBoard_ctor` si une quête est chargée |
| 8C177DDC | `quest_flag_get_for_difficulty` | ✔ même calcul que `quest_flag_get`, difficulté en r4 |
| 8C19FF00 | `icon_line_item_uncheck` | ✔ 0x14 → 0x15 |
| 8C1B871C | `TBoss4Type3_set_action` | ✔ action +0x390, motion de la table 8C333184 |
| 8C1CCB08 | `frontend_screen_goto_vt8C2844D8` | ✔ indice 0xB → `vt8C2844D8_ctor` dans 8C1CC4D4 |
| 8C1CE1B0 | `TWindowMenuIconLine_update_scroll_range` | ✔ même code que `TWindowMenu_update_scroll_range` |
| 8C1D0860 | `TWindowCheckBox_add_item_centered` | ✔ bit 0x400 → demi-largeur au rendu |
| 8C1D1D60 | `TWindowChatSymbol_create` | ✔ allocation 0x70 + `TWindowChatSymbol_ctor` |
| 8C1E903C | `send_boss_warp_flags_6x6A` | ✔ 0x6A taille 2, id d'entité (newserv) |
| 8C1E96D4 | `player_send_set_position_6x3F` | ✔ 0x3F taille 6, position et salle |
| 8C1EBE8C | `player_send_second_attack_6x44` | ✔ 0x44 |
| 8C1EEBB8 | `player_phase_major_hit_handler` | ✔ phase 0xE, appelle l'émetteur 6x4C |
| 8C1F15A8 | `player_phase_lobby_animation_handler` | ✔ phase 0x17, émetteur 6x58 |
| 8C219D7C | `item_drop_rand_float` | ✔ (valeur >> 16) / 65536 ; appelant `item_drop` |
| 8C24472C | `battle_rules_get_tech_disk_mode` | ✔ +1, 0..2, recopié de l'octet 0 des règles de quête (F812) |
| 8C2447CC | `battle_rules_get_meseta_mode` | ✔ +0xC, 0..2, source [0xB] (F81E) |
| 8C24487C | `battle_rules_get_max_tech_level` | ✔ +0x11, −1..0x1D, source +0x1C (F870) |
| 8C2448A4 | `battle_rules_get_lives` | ✔ +0x10, 0..99, source +0x18 (F86F) |
| 8C2448D0 | `battle_rules_get_trap_count` | ✔ +0x20+i, 0..20, source [0xD..0x10] (F851) |
| 8C24EBDC | `send_battle_mode_data_6x7D` | ✔ 0x7D taille 6 (G_SetBattleModeData_6x7D) |

**20/20** (auto-contrôle ; l'échantillon surreprésente `battle_rules_*`, 46 noms sur 431).
Corrections faites en relisant : 4 notes coupées par un `|` (séparateur de `add.py`) recollées,
et « bits 4 ou 8 » corrigé en « bits 4 et 8 » (équipé = les deux bits).
