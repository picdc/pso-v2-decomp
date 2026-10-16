# 32 — Fonctions nommées par lecture du code, lecteurs C et D (phase 8, chantier US2)

_2026-10-16. Tâches T004, T005 et T009 de `specs/007-reading-at-scale/tasks.md` (SC-002)._

Méthode et organisation de la phase 7 ([29](29-analysis-names-2.md)) : deux lecteurs
indépendants, C (< 8C150000) et D (≥ 8C150000), écrivant dans `build/`. L'agent principal relit un
échantillon de chaque lot, puis fusionne dans `symbols/analysis-names.csv`, lu par
`tools/name_functions.py`. Nouveauté : l'export lu portait déjà les prototypes inférés
([30](30-signatures.md)) et les 1 296 noms des phases 6 et 7.

## Résultat

| | Lecteur C | Lecteur D | Total |
|---|---:|---:|---:|
| Noms `analysis` / `probable` | 505 | 527 | **1 032** |
| dont remplacements de `X_update_<ADDR>` | 2 | 5 | 7 |

`symbols/analysis-names.csv` passe de 1 296 à **2 328** lignes. Aucune collision d'adresse ni de
nom entre les lots ni avec `symbols/functions.csv` ; `name_functions.py` retient les 2 328 noms
et reste déterministe.

Impasses des phases précédentes levées :
- 8C05A254 (86 appels) = `enemy_set_ai_state` ;
- le groupe `TWindowDD` (8C2107xx–8C2160xx) est la fenêtre de *word select* ;
- l'encodage v2/v1 des objets (8C1C9900, 8C1CA46C), comme `encode/decode_for_version` de newserv ;
- les en-têtes de sauvegarde 8C181ED0/8C181F10 ;
- les bornes de temps du mode challenge 8C2443A0… (60 à 35 999).

## Relecture indépendante (agent principal)

Graine 11, 20 noms par lot. Confrontés au code de l'export : C — `filename_change_ext`,
`rtc_read_date`, `trap_counts_are_full` ; D — `bank_compact`, `set_evt_script_read_byte`,
`cmode_set_difficulty`, `TWindowDD_WS_Word_activate`. Les autres notes ont été lues pour leur
cohérence. Résultat : **20/20** (C) et **20/20** (D).

## Points à reprendre

- **Fonctions SDK repérées mais non nommées** :
  - 8C37A30A (probablement `syRtcGetDate`) ;
  - 8C35D3DC et 8C35D092 (probablement `ADXT_Stop` et `ADXT_Destroy`) ;
  - la famille `njCnkSetSimpleMultiLight*` (8C3A67AA…).
- **Étiquettes SDK peut-être fausses** : 8C3D0EFC/0F1E/0FB4 seraient plutôt
  `njCnkSetEasyMultiLight*`.
- **Globales et champs candidats** : ils sont relevés dans les notes ci-dessous.

## Notes des lecteurs

### Lecteur C (< 8C150000)


_Plage : fonctions anonymes d'adresse < 8C150000. Le lecteur D traite ≥ 8C150000._

#### Résultat

- `build/p8-us2/names.csv` : **505 noms**, tous `analysis` / `probable`, triés par adresse,
  format de `symbols/analysis-names.csv`. Les notes sont sans virgule et sans `|` (`;` comme
  séparateur ; les `|=` du C sont écrits `OU=`).
- Aucun nom `certain` : aucune chaîne de debug ne nomme la fonction elle-même.
- 503 fonctions `FUN_` nommées et 2 noms génériques remplacés :
  - `TObjPlayer_update_8C03C024` devient `player_update_battle_bgm` ;
  - `TTecSlicer_update_8C137FB0` devient `TTecSlicer_advance_position`.
- Contrôles finaux, par un script sur le CSV :
  - identificateurs C valides ; noms uniques dans le fichier ;
  - aucune adresse ≥ 8C150000 ; toutes les adresses sont `FUN_` ou `X_update_<ADDR>` dans
    `symbols/functions.csv` ;
  - aucun conflit avec `symbols/functions.csv`, `symbols/analysis-names.csv`,
    `symbols/function-names.csv` ni `build/p8-us3/names.csv` (525 lignes du lecteur D au moment
    du contrôle) ;
  - deux collisions évitées pendant le travail :
    - `vmu_any_drive_ready` existait déjà en 8C1C39D8 : la copie de 8C0E9458 prend le suffixe
      `_8C0E9458` ;
    - `item_system_init` et `item_system_release` appartiennent au lecteur D (8C1630BC et
      8C163158). Mes enveloppes de niveau scène s'appellent `item_scene_init` et
      `item_scene_release`.

#### Méthode et outils

La méthode est celle de docs/25 et docs/29. Les outils sont dans ce répertoire et ne sont pas
versionnés :

- `idx.py` (copie de p7-us2) : index de l'export et des appelants, cache `idx.pkl`.
  `idx.py rank` classe les fonctions anonymes de 8C010000 à 8C150000, libc exclue.
  Il y avait **2 545 candidates** au départ : 258 sans appel, 1 362 à un appel, 404 à deux
  appels, 521 à trois appels ou plus.
- `dump2.py LO HI [lignes] [taille]` : vue compacte des anonymes d'une plage, avec les
  appelants. Je l'ai filtrée sur les fonctions appelées au moins une fois : les machines à
  états sans appel direct étaient peu productives.
- `peek.py`, `dis.sh` : corps compact et désassemblage SH-4.
- `add.py` (copie adaptée) : ajout validé par lots. Les lots sont dans `b1.txt`…`b50.txt`
  (`ADDR|nom|note`) et `skip.txt` liste les fonctions écartées.

Ordre de lecture :

1. les pivots par fan-in (8C05A254, 8C080074, 8C103098, 8C02C350, 8C0E284C…) ;
2. un balayage de 8C010000 à 8C150000 par voisinage ;
3. un passage sur les 292 petites fonctions (≤ 64 octets) appelées au moins deux fois ;
4. les fonctions qui citent des fichiers (`.adx`, `.bml`, `PSO_DEMO_00x.BIN`) ;
5. la table `game_mode_table` (8C2EECB0), lue dans `baserom.bin` pour nommer les entrées
   `{init; boucle; libération}`.

Sources de confirmation :

- newserv `CommandFormats.hh`, pour les formats seulement : 6x05, 6x0A, 6x0C/0D, 6x10..12,
  6x17, 6x1B/1C, 6x1F, 6x26, 6x28, 6x29, 6x30, 6x32, 6x40/42, 6x52, 6x59, 6x5D, 6x5E,
  6x68, 6x69, 6x6B..71, 6x7A/7B, 6x80..83, 6x87/88, 6x9B, 6x9C, ainsi que 89/8A/A2 ;
- l'enum `ClassFlag` et `ChoiceSearch` de newserv ;
- `TProtocol::TProtocol` de pso-gc, pour l'ordre serial_number / access_key.

Aucun code n'a été recopié.

#### Familles (effectifs approximatifs)

| Famille | Noms | Indices |
|---|---:|---|
| Joueur (`player_*`, `TObjPlayer_*`, `local_player_*`) | ~110 | voir ci-dessous |
| Lumières (`light_*`, `multi_light_*`, `easy_multi_light_*`) | ~33 | voir ci-dessous |
| Modes de jeu (`game_mode_*`, `demo_*`) | ~35 | voir ci-dessous |
| Commandes 6x émises | ~40 | formats newserv cités dans chaque note |
| Mag (`mag_*`) | 13 | voir ci-dessous |
| Objets (`item_*`, `weapon_*`, `player_*item*`) | ~25 | voir ci-dessous |
| Caméra et écran (`camera_*`) | ~20 | voir ci-dessous |
| Radar (`radar_add_marker*`) | 3 | voir ci-dessous |
| Réseau, FAI, protocole | ~20 | voir ci-dessous |
| Lobby (`lobby_*`, `get_*_string`) | ~12 | voir ci-dessous |
| Opcodes de quête (`quest_*`, `npc_*`, `all_players_*`) | ~25 | voir ci-dessous |
| Fichiers, REL, chiffrement | ~12 | voir ci-dessous |
| Son (`snd_*`, `battle_bgm_*`) | ~15 | voir ci-dessous |
| Texte et langue | ~15 | voir ci-dessous |
| Éditeurs de debug | ~10 | `TGroupSetEditor_*`, `TGroupEnemySetEditor_*`, `TLightEditor_save_light_entries`, `TFogEditor_mark_dirty` |
| Divers | reste | `crc32_compute`, `bytes_permute_blocks_256`, `str_trim_blanks`, `int_list_*`, `soft_reset_*`, `gd_drive_poll_status_flag`… |

**Joueur** :

- phase demandée (+0x576, game_flags 0x10000) : `player_request_phase`,
  `player_request_interaction_phase`, `player_check_interrupt_phases` ;
- statistiques (`player_add_stat_*`, `*_materials`) ;
- pièges (+0x74C) ;
- furtivité (+0x350 0x8000000) ;
- PK (+0x7B0) ;
- palette d'actions (+0x4C0/+0x4E4) ;
- inventaire, achat et vente.

**Lumières** : globales 8C428D80..DC0 (direction, intensité, couleur, ambiante) ; liste de
lumières 8C428DFC (0x20 × 0x2C) ; lumières multiples 8C428DF0. Ce sont les rappels des six
tâches créées par `lights_setup_from_params`.

**Modes de jeu** :

- les entrées de `game_mode_table` : 3 = film, 9 = création de personnage, 17 = fin,
  18 et 20..25 = cycle de démonstration ;
- les démonstrations rejouent des paquets enregistrés (`demo_record_*`, `demo_replay_packets`,
  `demo_load_packet_file`).

**Mag** : choix d'évolution aux niveaux 10, 35 et 50+ ; protection des octets de code par
xor avec l'adresse (`item_set_code_byte1`/`2`, avec détection de triche) ; techniques de
soutien ; photon blasts.

**Objets** : `item_table_*` (table triée par item_id), `item_register_floor_entity`,
`send_buy_item_6x5E`, `send_drop_item_6x5D`, `floor_item_handle_pickup`, `weapon_add_grind`,
`weapon_trigger_random_effect`.

**Caméra et écran** : bits de 8C47FAD0 ; modes de remplacement des éditeurs ;
`camera_screen_push`/`pop_viewport` ; `camera_view_calc_point` ; zoom et réglage commandés
par les quêtes.

**Radar** : table 8C4E5F48 (entrées de 0x14 : x, z, échelle, angle, forme, couleur ARGB ;
maximum 0x40 ; rayon 300). Elle est dessinée par `TRaderMapCore_draw_8C102468`. **Pivot de
58 appels.**

**Réseau, FAI, protocole** :

- `isp_config_*`, `online_network_start`/`stop`, `ppp_*` ;
- `TPacket_*` (file de sous-commandes +0xA80) ;
- `TProtocol_send_*` (89, 8A, A2) ;
- `get_serial_number_string` / `get_access_key_string` (pso-gc).

**Lobby** : `lobby_destroy_windows`, `lobby_hide_hud`/`show_hud`, `lobby_send_room_change`,
gestionnaires de `TLobby_on_recv_burst_game` (6x6B..71).

**Opcodes de quête** : opcodes PNJ 6x69 ; `qop_6x`/`7x` (immobilisation, PK) ; textes de
PNJ ; difficulté forcée.

**Fichiers, REL, chiffrement** : `rel_file_release`, `rel_apply_relocations`,
`psov2_decrypt_prs_decompress`, `psov2_decrypt_load_rel_code`, `adxf_get_file_size`,
`async_file_reader_init`/`shutdown`, `TmpBuf_*`.

**Son** : volumes (`snd_set_bgm_balance`, `snd_set_se_balance`), poignées ADXT, musique de
combat.

**Texte et langue** : `language_*`, `get_enemy_name_text`, `get_area_name_text`,
`get_job_name_text`, `text_input_*`, `text_label_reveal_all`.

#### Pivots résolus (impasses des lecteurs précédents)

| Pivot | Appels | Nom | Indice décisif |
|---|---:|---|---|
| 8C05A254 | 86 | `enemy_set_ai_state` | +0x394 est lu par des répartiteurs d'état (8C15xxxx/8C16xxxx) : ils mémorisent l'état précédent dans +0x390 et appellent le pointeur de membre de l'état (`__ptmf_scall`) quand l'indice est < 0x11 |
| 8C080074 | 59 | `mag_evolve_to` | change le type de mag (+0x136) si le stade d'évolution de `item_mag_edit->root+0x14` est < 4. Les appelants sont les choix d'évolution des niveaux 10, 35 et 50 (`mag_check_evolution`) |
| 8C103098 | 58 | `radar_add_marker` | table relue par le dessin du radar |
| 8C02C350 | 55 | `player_get_weapon_motion_type` | +0x384 = méthode 0x2B de l'arme équipée (8C020F28) ; indice des tables de motions |
| 8C0E284C | 35 | `text_label_reveal_all` | +0x1C = 65535.0 dans `TWindowMessage_skip_animation` |
| 8C01E180 | 18 | `soft_reset_requested` | A+B+X+Y (0x606) tenus + Start (8) : combinaison de réinitialisation de la Dreamcast (8C01E1AC) |
| 8C105170 | 18 | `gd_drive_poll_status_flag` | `gdFsGetDrvStat` / `gdFsReqDrvStat` (6 = couvercle ouvert) |
| 8C0B0150 | 17 | `technique_add_mode_modifier` | tables par technique 8C47FD04 / 8C47FD50 selon le mode bataille ou en ligne |
| 8C145170 | 16 | `TBoss2DeRolLe_advance_action_script` | tables 8C320720 / 8C3207D0 (Ultimate) |
| 8C0246D0 | 26 | `player_force_interaction_phase` | phase 0x10, dont l'entrée envoie 6x52 (Set animation state) |
| 8C02C820 / 8C02C8A0 | — | `player_refill_traps` / `player_get_trap_refill_state` | le drapeau de classe 0x10 désigne l'androïde, codage décalé d'un bit (voir ci-dessous) |
| 8C077580 | 27 | `weapon_trigger_random_effect` | cannes : délai +0x214/+0x210, effet tiré dans [0 ; +0x218) |

#### Impasses (lues, non nommées)

- **8C108AC4** (52 appels), **8C075040/8C075070** (17 appels) : alternent entre deux fonctions
  Ninja non identifiées, 8C39EBD4 et 8C39EC04. Chacune écrit 0x100 puis un mode 2 ou 0 dans
  la structure `*8C58CFDC` (+0x3C), puis appelle 8C3C80A0 et 8C3C8860. Les drapeaux sont
  8C4E8684 et 8C4794F4 bit 2. Le nom SDK est inconnu, donc pas de nom.
- **8C04B58C / 8C04B5A0 / 8C04B578** (43, 26 et 3 appels) : enveloppes de `draw_texture_8C04B5AC`
  (profondeur 0.5 ou fournie). Le rôle des arguments reste flou (impasse de p7 reconduite).
- **8C0DB880** (31 appels) : dessine le cadre de fenêtre (8C0DB8A8) tant que +0x64 < 7,5.
  Le sens de +0x64 n'est pas établi.
- **8C077324** (31 appels) : traînée d'arme entre deux nœuds (`weapon_get_node_world_point`
  ×2, puis 8C077880). L'effet exact (traînée ou éclair) n'est pas établi.
- **8C110640** a été nommé `TNpcPlayer_set_state`, mais les cas spéciaux 4 et 0x11 ne sont
  pas lus.
- **Boîte aux lettres 8C317028** (8C1057E8 commande 1, 8C105820 commande 2, 8C10585C
  commande 3, 8C105898 commande 4) : requêtes synchrones à un service de fichiers (hôte de
  debug ?). Les usages se contredisent : la commande 3 sert à la fois à `fog_entries_load` et à
  la sauvegarde `setentry.dat` des éditeurs. Pas de nom.
- **Mode vidéo** (8C01C2C8, 8C01C380, 8C01C434, 8C01C17C, 8C03FA40) :
  - `njChangeSystem(0x2007A)` avec un aspect de 0.9061, ou `njChangeSystem(0x38)` avec un
    aspect de 0.85 ;
  - le drapeau 8C42D638 choisit les noms d'hôte et une valeur de 20 ou 30 ;
  - la constante Ninja n'est pas identifiée, d'où l'absence de nom.
- **États du lobby** (8C015D78…8C0177F8) : gestionnaires de `lobby_state` liés à des fenêtres
  globales (8C42D104..8C42D130). Les menus sont construits avec des entrées de texte
  `unitxt +0x90` non lues. Seuls les gestionnaires génériques sont nommés.
- **Machines à états d'ennemis** (états 0/3/4/5 des v93) et **écrans de création de personnage**
  sans appel direct : non lus.
- **TFogEditor** (8C116xxx/8C118xxx) : seul `TFogEditor_mark_dirty` est nommé.
- 8C01372C (méthode 0x13 = niveau, octet +0x814), 8C026554 / 8C02656C (+0x380 à 0..2 selon les
  drapeaux de classe 2/0x84), 8C026058 / 8C027070 (tableau par client en +0x460, dont le bit 0
  choisit la palette +0x4E4) : sens non établi.
- Fonctions vides et `return paramètre` (8C011E78…, 8C0C56E4, 8C0875A0…) : laissées anonymes.

#### Fonctions SDK ou libc repérées (non nommées, hors de ma plage)

| Adresse | Hypothèse | Indice |
|---|---|---|
| 8C3A67AA / 8C3A67B8 / 8C3A6804 / 8C3A683A | `njCnkSetSimpleMultiLight*` (ambiante, couleur, vecteur, portée) | situées entre `njCnkSetSimpleMultiLight(Switch)` et `njCnkSimpleMultiPolygon` ; arguments de `multi_light_*` |
| 8C3D0F56 / 8C3D0F64 / 8C3D0FB0 | équivalents « easy multi » | situés juste avant `njCnkEasyMultiPolygon` |
| 8C3D0EFC, 8C3D0F1E, 8C3D0FB4 | — | **probablement mal étiquetés** `njCnkSetSimpleMultiLight*` : c'est la seconde copie de la famille, sans doute `njCnkSetEasyMultiLight*` (à vérifier par signature) |
| 8C39EBD4 / 8C39EC04 | paire Ninja (mode 2 ou 0 à +0x3C de `*8C58CFDC`) | voir les impasses |
| 8C35D3DC | `ADXT_Stop` probable | arrêt de la poignée de musique et d'effets |
| 8C35D092 | `ADXT_Destroy` probable | appelée avant `ADXT_Finish` |
| 8C35CEC0 | `ADXT_Create` | déjà proposée par p7 |
| 8C35D73E | `ADXT_SetOutVol` | déjà proposée par p7 |
| 8C37A30A | `syRtcGetDate` probable | suivie de `syRtcDateToCount` ; date des sauvegardes |
| 8C3870E4 | inconnue | argument 1 ou 4 ; le résultat 0 fait passer le réseau en mode LAN (8C472700 = 1) |

#### Hypothèses fragiles (noms dont je doute le plus)

1. `player_request_interaction_phase`, `player_force_interaction_phase`,
   `player_end_interaction_phase` et les variantes `local_` / `all_players_` : la phase 0x10
   comme « interaction » se déduit de l'émission de 6x52 à l'entrée et des appelants
   (comptoirs, PNJ, menus du lobby).
2. `player_is_android` / `player_is_ranger` et les drapeaux de classe : la configuration
   visuelle code apparemment les drapeaux décalés d'un bit par rapport à l'enum `ClassFlag` de
   newserv (0x20 hunter, 0x40 ranger, 0x80 force selon `ChoiceSearch`). La cohérence est
   vérifiée sur Foie (0x80) et sur les pièges (0x10).
3. `enemy_probe_obstacle_ahead` / `enemy_enable_obstacle_probe` : seul le calcul du point
   devant l'ennemi est lu ; le test de collision qui suit ne l'est pas.
4. `TBoss1Dragon_on_6x10/11/12` : ces noms suivent les sous-commandes. Le sens des champs
   (+0x2BC, +0x2D8) n'est pas établi.
5. `lobby_hide_hud` / `lobby_show_hud` : déduits des champs touchés (`window_ctrl+0x20` bit 1,
   radar caché).
6. `gd_drive_poll_status_flag` : le drapeau 8C4E8620 n'est posé nulle part dans ma plage.
7. `item_set_code_byte1` / `_byte2` : les offsets +0x134 / +0x136 / +0x138 correspondent aux
   octets 0..2 de l'ItemData par lecture de l'encodage, sans preuve par dump.
8. `soft_reset_check` : correspondance des bits A=4, B=2, X=0x400, Y=0x200, Start=8 avec le pad
   PSO (cohérent avec `pad_pressed_ok` et `_cancel`).
9. `TLightEditor_save_light_entries` : « sauvegarde » déduit de la recopie préalable de la
   lumière courante. Le service 8C317028 n'est pas identifié.
10. `demo_scene_area_init` et sa libération : nom générique « scène » pour l'initialisation
    commune des démonstrations 1 à 4.

#### Globales et champs candidats repérés

**Globales** :

- lumière : 8C428D80..DC0 (direction 8C428D8C, intensité 8C428D98, couleur 8C428DA8,
  ambiante 8C428DB8) ; liste 8C428DFC (0x20 × 0x2C ; nombre 8C4294DC) ; multiples 8C428DF0 ;
- radar : 8C4E5F48 (entrées de 0x14), 8C4E6448 (nombre), 8C4E6458 (centre) ;
- démonstrations : 8C47F720 (tampon de 0x20000 octets), 8C47F724 (position),
  8C47F72C (mode : 1 = enregistrement, 2 = lecture) ;
- caméra : 8C47FAD0 (drapeaux), 8C47FAC8 / 8C47FAC9 (mode courant / précédent) ;
- 8C4809C0 : structure `area_dispatch` (étage +0xC, zone +0x18) ;
- 8C42D83C : points d'apparition par client (0x14 octets) ;
- 8C42D805 : réinitialisation logicielle demandée ;
- 8C428164 : table VMU (8 lecteurs × 0x4C) ;
- 8C42950C : 12 entrées de joueurs du lobby (0x43C octets) ;
- 8C473300 : table de permutation des sauvegardes ;
- 8C4E87E0 : bit 2 = PNJ muets ;
- 8C4794B8 / 8C4794BC : contrôle du dragon ;
- 8C480040 : objet de fondu ;
- 8C4EA660 : modèle de Vol Opt ;
- 8C4E5D5C : demande de musique de combat ;
- 8C477C88 : langue.

**Champs du `TObjPlayer`** :

- +0x576 / +0x578 / +0x57C : phase, angle et motion demandés ;
- game_flags 0x10000 = phase demandée ;
- +0x384 : type de motion de l'arme ;
- +0x19C / +0x19E : PV et PT des matériaux ;
- +0x74C : pièges ;
- +0x5C0 : état de la musique de combat ;
- +0x6D8 : emplacements de palette bloqués ;
- +0x350 : 0x8000000 furtivité, 0x10000000 pas de perte d'arme, 2 retenue ;
- +0x7B0 : mode PK ;
- +0x618 : masque de collision ;
- +0x37C : étage ;
- +0x354 : retour à la guilde.

**Autres champs** :

- ennemis : +0x394 état d'IA, +0x3A4 sonde d'obstacle ;
- objets : +0x130 code protégé, +0x13C propriétaire, +0xE6 id du propriétaire, +0xEC bit 0x40
  caché ;
- armes : +0x1E4 / +0x1E5 meulage et maximum ;
- `TPacket` : +0xA7C taille de file ;
- `window_ctrl` : +0x26 délai d'utilisation d'objet.

#### Auto-contrôle (graine 2026, 20 noms tirés dans le CSV)

| Adresse | Nom | Verdict |
|---|---|---|
| 8C0178C0 | `lobby_show_hud` | ✔ 8C024720 + `window_ctrl` bit 1 retiré + radar visible ; appelé par `lobby_close_windows` |
| 8C01B2F4 | `send_unblock_join_6x71` | ✔ 0x71 taille 1 vers r4 |
| 8C025660 | `player_add_stat_hp` | ✔ stats +6 (ordre newserv ATP MST EVP HP DFP ATA LCK) |
| 8C02AD64 | `player_use_scape_doll` | ✔ ItemData 03 09, réanimation, 6x29 |
| 8C0362D0 | `online_network_stop` | ✔ libération du mode en ligne (`AvepppGetStatus`, `ADNS_Finalize`) |
| 8C04BBE4 | `is_ascii_letter` | ✔ |
| 8C04C1DC | `text_input_make_room` | ✔ décalage à droite de r6 caractères u16 |
| 8C05B2A4 | `enemy_enable_obstacle_probe` | ✔ +0x3A4 = 1 (rôle de la sonde : hypothèse 3) |
| 8C05B688 | `player_is_android` | ✔ sous l'hypothèse 2 |
| 8C06568C | `boss1_dragon_get` | ✔ |
| 8C0746B8 | `item_table_clear` | ✔ (note corrigée : appelant `item_scene_init`) |
| 8C075310 | `item_set_code_byte2` | ✔ |
| 8C07ECF4 | `mag_evolve_level35_by_stats` | ✔ (note corrigée : switch sur les trois formes du niveau 10 puis masque de statistique) |
| 8C0A2C5C | `camera_screen_push_viewport` | ✔ |
| 8C0C4AF4 | `object_motion_draw_tree` | ✔ bit 8 = `NJD_EVAL_HIDE` |
| 8C0DE670 | `str_after_tab` | ✔ |
| 8C0EA2CC | `game_mode_ending_run` | ✔ entrée {boucle} du mode 17 (« ending.adx » à l'init) |
| 8C0FD128 | `TWindowMeseta_counter_init` | ✔ |
| 8C1011DC | `camera_is_near_object` | ✔ |
| 8C111A6C | `npc_texts_clear` | ✔ |

**20/20** pour cet auto-contrôle, qui ne remplace pas une relecture indépendante. Deux notes
ont été précisées pendant le contrôle.

Corrections faites en cours de route :

- note de `char_name_is_valid` : double filtrage des mots interdits ;
- note de 8C044198 : « vivant » retiré, car le bit 0x800 n'est pas prouvé ;
- noms de scène des démonstrations : `demo_scene_forest_*` devient `demo_scene_area_*`, parce
  que les chaînes de son sont dans `game_mode_demo1_init` et non dans la scène ;
- notes contenant `|` (9 lignes) : les `|=` sont devenus `OU=`.

### Lecteur D (≥ 8C150000)


_Plage : fonctions anonymes d'adresse ≥ 8C150000 (texte du jeu jusqu'à 8C26C140 et `sinit_text`),
hors SDK (`sdk-matches.csv`, zone `sdk_text`), hors îlots `range:` de `source-layout.csv` (MSL,
PPP/TCP, Dricas, SHC divers). Le lecteur C traite < 8C150000._

#### Résultat

- `build/p8-us3/names.csv` : **527 noms**, tous `analysis` / `probable`, triés par adresse, notes
  sans virgule (`;` à la place). Aucun `certain` : aucune fonction lue ne porte une chaîne de debug
  qui la nomme elle-même.
- 522 fonctions `FUN_` nommées ; **5 noms générés remplacés** (`X_update_<ADDR>`) quand la lecture
  établit le rôle : `TWindowMenu_update_8C1577D8` → `TWindowMenu_cursor_prev`,
  `TWindowMenu_update_8C157844` → `TWindowMenu_cursor_next`, `TWindowInputNumber_update_8C1BE00C`
  → `TWindowInputNumber_select_lower_digit`, `…_8C1BE064` → `TWindowInputNumber_increment_digit`,
  `…_8C1BE18C` → `TWindowInputNumber_decrement_digit`.
- Contrôle final (script, fin de session) : identificateurs C valides ; aucun doublon interne ; aucun
  conflit avec `symbols/functions.csv` (autres adresses), `symbols/analysis-names.csv` ni
  `build/p8-us2/names.csv` (505 lignes du lecteur C au moment du contrôle, aucune adresse commune) ;
  aucune adresse < 8C150000, en zone SDK ou dans un îlot `range:`.

#### Méthode et outils (non versionnés, dans ce répertoire)

Méthode de [docs/25](../../docs/25-analysis-names.md) et [29](../../docs/29-analysis-names-2.md).
Outils repris du lecteur B de la phase 7 (`build/p7-us3/`), chemins adaptés :

- `idx.py` (index de l'export `build/decomp`, appelants ; cache `idx.pkl` reconstruit sur l'export
  actuel avec prototypes typés) ; `rank.py` (anonymes par appels décroissants) ;
- `dump.py LO HI` (lecture par voisinage, la plus productive) et `peek.py ADDR…`, complétés par
  l'unité de traduction de chaque fonction (`unit.py` lit `symbols/translation-units.csv`) ;
- `gread.sh GLOBALE…` (nouveau) : fonctions qui lisent ou écrivent une globale `DAT_…` (sert à
  rattacher un chargeur sans appel direct à sa classe) ; `rd.py` (mots et chaînes de
  `baserom.bin`) ; `dis.sh` (SH-4, chemin absolu) ;
- `add.py` : ajout validé par lots `bNN.txt` (`ADDR|nom|note`).

**Incident corrigé** (le même que le lecteur A de la phase 7) : `add.py` découpait sur tous les `|` ;
4 notes contenant un `|` littéral (8C195A7C, 8C1AC5D4, 8C2533C8, 8C2534CC) avaient leur fin passée
dans la colonne `confidence`. Correction : découpage sur les deux premiers `|`, confiance fixée à
`probable`, CSV reconstruit depuis les lots `b01…b61` ; contrôle : 527 `probable`.

Sources externes : newserv (`CommandFormats.hh` pour 6x05, 6x48, 6x5F/6x60, 6x63, 6x74, 6x78 ;
`ItemData.cc` pour l'encodage v2/v1 des objets ; `PlayerSubordinates.hh` pour `SymbolChat`) ;
aucun code recopié. Ghidra non utilisé (l'export et le SH-4 ont suffi).

Ordre : voisinage croissant à partir de 8C150000 jusqu'à 8C1A7000, puis les plus appelées restantes
(`rank.py`), puis le groupe de la sélection de mots (`TWindowDD`), puis des passes ciblées
(8C1C7000–8C1D2000, 8C1E4000–8C1EE000, 8C24D000–8C25C000).

#### Familles (effectifs approximatifs, par préfixe)

| Famille | Noms | Indices principaux |
|---|---:|---|
| Sélection de mots (`word_select_*`, `TWindowDD_*`, `TWindowDD_WS_*`) | ~45 | **impasse de la phase 7 levée** : `TWindowDD` est la fenêtre de *word select* (classes `TWindowDD_WS_Word/String/ScrollBar`, gestionnaire `sub6x74_handler`). Données `ws_data_jp/us/de/fr…bin` par langue (8C477C88 : 0 J, 1 E, 2 D, 3 F, 4 S) ; constructeurs de texte par langue ; résolution de la liste suivante par langue ; envoi 6x74 (`WordSelectMessage` de newserv) ; listes dynamiques (noms des joueurs = mots 0x457 + id) ; pile de listes (+0x20/+0x24) ; méthodes de la liste de mots |
| Objets : `item_*`, ItemDLL, encodage v2 | ~33 | `item_encode_v2_data` / `item_decode_v2_data` = `ItemData::encode/decode_for_version` de newserv (limites d'armure {0; 0x29; 0x27; 0x44} identiques) ; `item_get/set_encoded_v2_type` ; `item_convert_to_v1_compatible` (**impasse 8C1C9900/8C1CA46C levée**) ; parcours récursifs `item_list_*_recursive` des `TItemList` (**impasse levée**, nommés d'après l'action de chaque parcours) ; comparateurs de l'ItemDLL |
| Boutiques (`shop_*`, `TShop*Window_*`, expertise `tekker_*`) | ~45 | génération des listes par niveau 8C4ED0A4, section ID 8C4ED0A0, difficulté 8C4ED0A8 ; tranches et nombres par niveau ; doublons ; ventes (prix −1) ; expertise : `tekker_delta_values` (globale déjà nommée), spécial (pas à pas par `weapon_special_step_up/down`), broyage borné par l'ItemPMT, pourcentages ≤ 60 |
| Banque (`bank_*`, `TCheckRoomSequence_*`, `TShopKeepItemWindow_*`, `TShopGetItemWindow_*`) | ~26 | 60 entrées de 0x18 octets en 8C4EB680, nombre 8C4EBC20, mesetas 8C4EBC24, sauvegarde `char_file_part2` +0x244/+0x248/+0x24C (PlayerBank de newserv) ; `bank_take_item_by_code` = `qop_DE_item_detect_bank` |
| Quêtes (`quest_*`, `set_event*`, `set_evt_*`, `quest_text_*`) | ~40 | chargement du .dat par type de source (blocs 1 objets/2 ennemis/3 événements), désignation de cartes (qop_C4/F80D), fichiers `.evt` par zone, déclenchement et instantané des événements (6x67/6x6E), interpréteur `TSetEvtDestroy`, balises de texte de quête |
| Placement de carte (`map_*`, `set_file_buffer_*`) | ~14 | fichiers `o.dat`/`e.dat`, identifiants 0x4000+/0x1000+, lobby (`map_visuallobby`) |
| Objets au sol, identifiants, largage (`floor_item_*`, `drop_*`, `item_id_counters_*`) | ~20 | listes par étage (0x24 octets), instantané 6x6D, 6x5F/6x60/6x63 de newserv, bases d'identifiants par joueur |
| Sauvegardes (`char_file_*`, `guild_card_file_*`, `char_inventory_*`) | ~14 | CRC-32 (0xEDB88320) ; chiffrement PSOV2Encryption + permutation par blocs ; signature 0xA205B064 ; `char_file_compare_header(_1550)` (**impasse 8C181ED0/8C181F10 levée** : codes 2 compteur de sauvegardes plus petit, 4 horodatage différent, 6 valide, 5 sinon) |
| Mode challenge et bataille (`cmode_*`, `battle_*`, `TPlayerBattleCtrl_*`) | ~25 | **impasse 8C2443A0/8C2443B8/8C244410 levée** (bornes de temps 60..35999 ; minimum décodé du paramètre de quête obfusqué) ; temps et titres sauvegardés ; probabilités des tombes (qop_F88F) |
| Photon blasts et mag (`photon_*`, `mag_*`, `TPhoton*_load_assets`) | ~18 | jauge 0..100..400 (6x39/6x3A), chaîne 4 membres, `mag_get_photon_blast` (emplacements 0..2) |
| Chat et symbol chat (`symbol_chat_*`, `TWindowChat_*`, `simple_mail_*`) | ~25 | structure `SymbolChat` de newserv (spec; 4 coins; 12 parties) ; courrier simple (8 entrées de 0xB4 octets) |
| Fenêtres diverses (`TWindowMenu*`, `icon_line_item_*`, `TWindowInputNumber_*`, `TWindowMakeTeam_*`, `TQuest*`, `THunterGuild*`) | ~50 | |
| Bosses : Volopt, De Rol Le, Dark Falz (`TBoss3Volopt*`, `TBoss4*`, `darkfalz_*`, `TObjVolopt*`) | ~30 | chargeurs/libérateurs d'actifs par le chargeur 8C138560, réception 6x19 (décodage du mot d'actions), créateurs `X_create` (TObjControl + objet) |
| Modes de jeu et divers | ~25 | entrées de `game_mode_table` n° 1 (logo SEGA) et des modes de menu (2; 8; 10..13) ; numéro de série / clé d'accès ; vitesse des fenêtres (bits 8..9 des options : **impasse 8C209C58 en partie levée**) |

#### Impasses (non nommées, à reprendre)

- **Enregistrements du clavier** (8C1E2138, 8C1E2284, 8C1E2334, 8C1E23AC, 8C1E25D8, 8C1E1D04) :
  enregistrements à longueur préfixée (lecture ; résultat) dans le tampon +0xA8 de
  `TWindowKeyBoardBase`, avec traitement SJIS et appels 8C1F585C/8C1F589A/8C1F5A3C. Hypothèse :
  historique ou dictionnaire de conversion kana-kanji (IME japonais) ; non vérifiée — impasse
  maintenue.
- Machines à états des bosses par pointeurs de membres (`__ptmf_scall`) : `TObjEnePanBARA`
  (8C15F2BC…8C1617E0), Dark Falz (8C1B2308…8C1B6C54, 8C1BA0CC…), Volopt phase 2
  (8C152DB4…8C1543E0) : rôle de chaque état non établi.
- Menus construits à partir de `unitxt` (8C1D1DC0…8C1D4148, 8C1A3C08, 8C1A9150…) : libellés hors
  image, rôle trop vague.
- 8C209CF0 (bits 13..15 des options) : lu par `vt8C2844BC_run_task`, 8C0DD9D4, 8C23CB64 ; sens non
  établi (vitesse des messages ?).
- 8C17BCC8/8C17BD80 (« maigo.bin », « NarowBand », « 2_dp.BIN ») : lancement d'un programme
  externe ? non établi.
- 8C1CD0E4 (9 appels) : renvoie 1 pour certains couples type/sous-type (armes x/6..7, outils
  2/9/10/11) ; usage dans les boutiques non compris.
- 8C185888/8C18589C/8C1858C8/8C1858E0 (impasse de la phase 7) : bornes de champs des structures de
  chaîne de photon blast ; leur rôle exact reste inconnu, pas de nom.
- Destructeurs génériques et fonctions vides : non nommés (comme en phase 7).

#### Fonctions SDK repérées (non nommées, hors plage)

| Adresse | Hypothèse | Indice |
|---|---|---|
| 8C37A30A | `syRtcGetDate` (Shinobi) probable | 30 appels ; remplit une date puis calcule le jour de la semaine (8C37A7B6) ; toujours suivie de `syRtcDateToCount` |
| 8C3958C4 | copie de mots 32 bits de Ninja (memcpy4) | appelée par `njSetCamera`, `njSetPaletteData`, `async_file_reader_update` ; (dst; src; nombre de mots) |
| 8C38BA4C | `njSin` (déjà signalé par le lecteur A) | appariée à `njCos` |
| 8C108AC4 / 8C39EC04 | paire d'activation/désactivation Ninja (déjà signalée) | encadre les rendus des boss de Dark Falz |
| 8C23D640 / 8C23D660 | **numéro de série** (constante 0xXXXXXXXX dans ce dump) et variante | dans l'îlot SHC divers ; appelée par `qop_F87E_get_serial_number`, `qop_F8A3_load_serial_number_to_flag_buf`, `serial_number_init_default` et comme clé des sauvegardes |

#### Hypothèses fragiles (noms dont je doute le plus)

1. `shop_generate_armor_frames/_shields/_units` (8C18F490/8C18F654/8C18F814) : l'attribution des
   tables [0]/[+8]/[+0x10] aux armures/boucliers/unités suit l'ordre de l'ItemPMT et l'absence
   d'unités jusqu'au niveau 10 ; non vérifié sur les données.
2. `item_convert_to_v1_compatible` (8C1CA46C) : encodage v2 puis effacement du type stocké pour les
   objets reçus (6x2B/5D/5F) ; le sens du paramètre r5 (0 = conversion) n'est pas expliqué.
3. `photon_blast_get_params` (8C1683B8) : table de 0x40 octets dont seul le champ +0x38 (durée
   d'immobilisation) est interprété.
4. `TBoss3VoloptP02_count_parts_at_zero`, `_create/_destroy_target_effects` : le rôle des objets
   vt8C27BE3C (« effets de cible ») est déduit de leur création par cible.
5. `darkfalz_effect_queue_add/_clear` : file de {position; deux paramètres} remplie par les sbires ;
   « effet » non vérifié.
6. `TWindowDD_preview_cursor_word` et `TWindowDD_return_to_parent_list` : rôles déduits des champs
   (+0xC4 message en cours ; +0x20 profondeur) et de l'enchaînement des états.
7. `word_select_build_text_es` : langue 4 = espagnol supposée (ordre J/E/D/F/S de PSO) ; le fichier
   chargé pour la langue 4 n'a pas été lu.
8. `cmode_get_minimum_time` : le rôle « minimum » vient de son usage comme borne basse dans
   `cmode_time_is_invalid` ; la valeur hors défi (300) n'est pas expliquée.
9. `char_options_get_window_speed(_value)` : table 34/51/68 utilisée par `TWindowBase_open` ;
   « vitesse » est une interprétation.
10. `TAdTitle_begin_transition` (8C19A07C) : passage au mode 1 de l'animation ; « transition » reste
    vague sur l'effet visuel.
11. `battle_send_6x78` : nom tiré de la commande (inconnue dans newserv).
12. `player_get_move_motion` : marche ou course selon le bit 8 de +0x570, non vérifié.

#### Globales et champs candidats repérés (pour US3/US5)

- Banque : 8C4EB680 (60 × 0x18), 8C4EBC20 (nombre), 8C4EBC24 (mesetas).
- Boutiques : 8C4ED0A4 niveau, 8C4ED0A0 section ID, 8C4ED0A8 difficulté, 8C4ED0AC/8C4EC8CC/8C4ECC0C/
  8C4ECD90 drapeaux « liste générée », listes 8C4EC784/8C4ECA68/8C4ECC20.
- Sélection de mots : 8C515CE0 langue, 8C515D00..0C tables, 8C515D10 nombre de mots, 8C515CF0/F4
  listes dynamiques, 8C515CE8 tampon de texte reçu.
- Événements de carte : 8C4EC6A0[18] tampons `.evt`, 8C4EC6EC tas, 8C4EC700/704/708/70C état de
  l'interpréteur.
- Objets au sol : 8C4ECDC4/8C4ECDC8 listes et nombres par étage, 8C4ECDD4 séquences ; identifiants
  8C4ECE48/8C4ECE4C.
- Courrier simple : 8C515528 (8 × 0xB4), 8C515524 nombre, 8C515520 numéro d'ordre.
- Numéro de série 8C4F3C20, clé d'accès 8C4F3C28 ; masque du téléporteur principal 8C4F3660 ;
  résultats de bataille 8C527F80/8C527FE0 ; probabilités de tombes 8C347E60, positions 8C528228.
- `char_file_part2` : +0x10 options (bits 8..9 vitesse des fenêtres ; 13..15 ?), +0x14 compteur de
  sauvegardes, +4 horodatage de création, +8 signature, +0x11C6 couleur de titre, +0x11C8 titre,
  +0x123C temps du mode challenge, +0x12B8 numéro de série, +0x12C8 clé d'accès.
- Champs : `TObjPlayer` membre photon (+0x40 jauge, +0x48 emplacements, +0x78 chaîne) ;
  `TWindowInputNumber` (+0x6A chiffres actifs, +0x6B chiffre courant, +0x6C min, +0x70 max, +0x74
  valeur) ; `TWindowDD_WS_Word` (+0x70 curseur, +0x74 défilement, +0x78 liste, +0x7C nombre, +0x88
  mots).

#### Auto-contrôle (graine 2026, 20 noms tirés dans names.csv)

| Adresse | Nom | Verdict |
|---|---|---|
| 8C1501D4 | `quest_dat_load_floor_sets` | ✔ blocs de type 1/2/3 par étage ; fichiers de placement si l'étage est désigné |
| 8C1514AC | `TBoss3VoloptMonitor_init` | ✔ appelée par le ctor et `_create` ; paramètres de combat, centre |
| 8C163158 | `item_system_release` | ✔ pendant exact de `item_system_init` (ItemDLL ; 8C218C40) |
| 8C16435C | `TPhotonFarlla_load_assets` | ✔ globale 8C4EBD60 lue seulement par `TPhotonFarlla_render` |
| 8C1683B8 | `photon_blast_get_params` | ✔ (rôle de table plausible ; voir hypothèses fragiles) |
| 8C169FA0 | `item_list_collect_equipped_recursive` | ✔ bits 4 et 8 de +0xEC ; appelée par `TPlyItem_collect_equipped_weapons` |
| 8C172D80 | `quest_text_expand_tag` | ✔ `<rNN>`, `color %d`, 12 balises nommées |
| 8C18F654 | `shop_generate_armor_shields` | ✔ (attribution de table fragile) |
| 8C1905B8 | `shop_tool_list_lacks_item` | ✔ octets 0; 1; 2; 4 |
| 8C193468 | `item_models_load` | ✔ "item.bml" et racines |
| 8C19FA6C | `icon_line_item_set_item_icon` | ✔ icône secondaire +0x1D selon la catégorie |
| 8C1A7530 | `quest_set_file_names` | ✔ suffixes de langue `_j.bin`/`_e.bin`… et `_j.dat` |
| 8C1A7854 | `clamp_level_index` | ✔ bornage 0..199 |
| 8C1CE370 | `TORockCave_load_assets` | ✔ globale 8C4F3960 lue par tous les `TORockCave*_create` |
| 8C1ECF7C | `player_can_cast_technique` | ✔ contrôles d'état, Ryuker, défi, TP |
| 8C20BA4C | `word_select_append_word` | ✔ paramètre numérique et catégorie du mot |
| 8C21156C | `TWindowDD_close_all_windows` | ✔ |
| 8C24D780 | `battle_send_6x78` | ✔ (nom de commande ; rôle inconnu aussi dans newserv) |
| 8C253094 | `cmode_get_record_time` | ✔ `char_file_part2` +0x123C, étapes 0..9 |
| 8C259E80 | `TDuelEffectString_create` | ✔ alloue 0x34 et `TDuelEffectString_ctor` |

20/20 en auto-contrôle (ce n'est pas la relecture indépendante). L'échantillon couvre 17 familles ;
les noms les plus fragiles sont listés plus haut.
