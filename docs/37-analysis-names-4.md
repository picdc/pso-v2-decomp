# 37 — Fonctions nommées par lecture du code, lecteurs E et F (phase 9, chantier US2)

_2026-10-17. Tâches T003, T004 et T007 de `specs/008-sdk-residue-reading/tasks.md` (SC-002)._

Méthode et organisation des phases 7 et 8 ([29](29-analysis-names-2.md),
[32](32-analysis-names-3.md)) : deux lecteurs indépendants, E (< 8C150000) et F (≥ 8C150000, hors
SDK). Ils écrivent dans `build/` ; l'agent principal relit un échantillon, puis fusionne dans
`symbols/analysis-names.csv`.

## Résultat

| | Lecteur E | Lecteur F | Total |
|---|---:|---:|---:|
| Noms `analysis` / `probable` | 510 | 513 | **1 023** |
| dont remplacements de `X_update_<ADDR>` | 14 | 11 | 25 |

`symbols/analysis-names.csv` passe de 2 328 à **3 352** lignes (avec la correction ci-dessous).
Aucune collision d'adresse ni de nom entre les deux lots, ni avec les autres sources.
Préexistant : le thunk 8C1E9B8C porte le même nom Ghidra que 8C0220DC (`DEFAULT`), sans effet sur
les fichiers de symboles.

Apports marquants :
- **Lecteur F** : les menus construits depuis `language_text` sont nommés d'après leurs libellés.
  Ces libellés sont lus dans le dump complet, ce qui lève une impasse des phases 7 et 8.
- **Lecteur F** : les événements 0 à 8 des phases du joueur sont lus dans
  `TObjPlayer_update_8C0221AC`.
- **Lecteur F** : les tables d'états des bosses sont situées et nommées
  `sinit_<Classe>_state_handlers`.
- **Lecteur E** : tous les états du lobby.
- **Lecteur E** : les impasses 8C04467C (`entity_set_xz_velocity_toward`) et 8C077324
  (`weapon_update_swing_trail`).

## Corrections faites à la fusion (agent principal)

- **8C04B5AC** était nommé `draw_texture_8C04B5AC` par la règle de propagation `sdk-draw`. Il
  devient **`draw_text`** (`analysis`). Le lecteur E a établi qu'il rend une chaîne (chaîne,
  couleur ARGB, drapeaux, x, y, profondeur), derrière les enveloppes `draw_text_at*`.
- **Paire de chaînes du mode challenge.** La fonction 8C243A24, nommée
  `cmode_obfuscate_string` en phase 8, sert à décoder le titre sauvegardé (constat du
  lecteur F). Elle est renommée **`cmode_decode_string`**, et son inverse exact 8C2439D4 est
  nommé **`cmode_encode_string`**. Les notes qui citaient l'ancien nom sont mises à jour.

## Relecture indépendante (agent principal)

Graine 11, 20 noms par lot, notes lues pour leur cohérence. Confrontés au code de l'export :
`random_index_bag_shuffle` et la paire `cmode_*` (F). Les profils de vitesse
`accel_profile_*` (E) sont cohérents avec leurs descripteurs. Résultat : **20/20** (E) et
**20/20** (F).

Noms les plus faibles signalés par les lecteurs eux-mêmes :
- `attack_probe_strike*` : ils ne disent que l'emplacement de méthode appelé ;
- `map_d_dat_sets_*` : nom littéral ;
- `player_phase_*_local_update` : le sens de l'événement 3 varie selon la phase.

## Notes des lecteurs

### Lecteur E (< 8C150000)


_2026-10-17. Plage : fonctions anonymes d'adresse < 8C150000 (texte du jeu à partir de 8C010000,
libc 8C12B388–8C130810 exclue). Le lecteur F traite ≥ 8C150000._

#### Résultat

- `build/p9-us2/names.csv` : **510 noms**, tous `analysis` / `probable`, triés par adresse, au
  format de `symbols/analysis-names.csv`. Les notes n'ont ni virgule ni `|` (`;` sert de
  séparateur, `OU=` remplace `|=`).
- Aucun nom `certain` : aucune chaîne de debug ne nomme directement les fonctions lues.
- 496 fonctions `FUN_` nommées et **14 noms générés remplacés** (`X_update_<ADDR>`) :

  | Adresse | Ancien nom | Nouveau nom |
  |---|---|---|
  | 8C024840 | TObjPlayer_update_8C024840 | player_record_position_history |
  | 8C02718C | TObjPlayer_update_8C02718C | player_update_local_hold |
  | 8C0A1D54 | TCameraCtrl_update_8C0A1D54 | TCameraCtrl_update_quake |
  | 8C0A274C | TCameraCtrl_update_8C0A274C | TCameraCtrl_smooth_follow |
  | 8C0A27DC | TCameraCtrl_update_8C0A27DC | TCameraCtrl_snap_to_target |
  | 8C0DD274 | TWindowCtrl_update_8C0DD274 | TWindowCtrl_update_hud_windows |
  | 8C0DD524 | TWindowCtrl_update_8C0DD524 | TWindowCtrl_update_lock_on_window |
  | 8C0DD7F4 | TWindowCtrl_update_8C0DD7F4 | TWindowCtrl_prune_speech_bubbles |
  | 8C0DD868 | TWindowCtrl_update_8C0DD868 | TWindowCtrl_handle_main_menu_button |
  | 8C0DDC18 | TWindowCtrl_update_8C0DDC18 | TWindowCtrl_tick_item_use_delay |
  | 8C110680 | TNpcPlayer_update_8C110680 | TNpcPlayer_say_ai_line |
  | 8C111260 | TNpcPlayer_update_8C111260 | TNpcPlayer_try_heal |
  | 8C119E64 | TWindowMessage_update_8C119E64 | TWindowMessage_tick_line_delays |
  | 8C119F38 | TWindowMessage_update_8C119F38 | TWindowMessage_advance_finished_lines |

- Aucun nom structurel `vt8C…_vNN` n'a été remplacé. La plage en compte 262 qui ne sont pas dans
  `method-names.csv`, presque tous dans la classe de base anonyme vt8C26D23C (86 à 89 emplacements
  partagés par tous les objets de jeu). Les nommer engagerait le rôle de l'emplacement dans toutes les
  sous-classes ; c'est un chantier à part.
- Contrôles finaux par script sur le CSV :
  - identificateurs C valides ; aucun doublon interne ;
  - aucune adresse ≥ 8C150000 ; toutes les adresses sont `FUN_` ou `X_update_<ADDR>` dans
    `symbols/functions.csv` ; aucune n'est dans `symbols/method-names.csv` ;
  - aucun conflit de nom ni d'adresse avec `symbols/functions.csv`, `symbols/analysis-names.csv` ni
    `build/p9-us3/names.csv` (513 lignes du lecteur F au moment du contrôle).
- Collisions évitées pendant le travail :
  - `TObjEneBalClawClaw_create` existe déjà en 8C127D2C (fabrique de table). La création par le
    corps en 8C127DCC devient `TObjEneBalClawClaw_spawn_for_body`.
  - `TBoss3VoloptCore_create` existe déjà en 8C13ACB0. 8C13C2A8 devient `TBoss3VoloptCore_spawn`.
- Retiré après relecture : 8C0E1458 (`TWindowFukidasi_begin_fade`). L'état 7 qu'il pose n'est pas
  établi.

#### Méthode et outils (non versionnés, dans ce répertoire)

La méthode est celle de docs/25, 29 et 32. Les outils sont copiés du lecteur C (`build/p8-us2/`) et
adaptés :

- `idx.py` : index de l'export `build/decomp` et des appelants, cache `idx.pkl` reconstruit sur
  l'export de fin de phase 8. Au départ, la plage comptait **2 035 candidates**.
- `dump2.py LO HI [lignes] [taille]` : lecture par voisinage, en sautant les fonctions déjà traitées.
- `view.py` / `peek.py` : corps compact et appelants.
- `grepf.py REGEX` : anonymes de la plage qui citent une chaîne, une commande ou une API donnée.
- `xref.py` : recherche des pointeurs 32 bits vers une adresse dans `baserom.bin`. Elle sert à
  rattacher les fonctions sans appel direct à une table (game_mode_table, créateurs de caméra,
  tables d'états).
- `dis.sh` : SH-4 (sh-elf-objdump). Il a levé l'impasse 8C04467C.
- `add.py` : ajout validé par lots `b01.txt`…`b74.txt` (`ADDR|nom|note`). `drop.txt` liste les
  retraits.

Ordre de lecture :

1. les fonctions les plus appelées ;
2. des balayages par voisinage (8C015000–8C02C000, 8C03C000–8C060000, 8C09C000–8C0AE000,
   8C0D8000–8C0F0000, 8C100000–8C124000, 8C130810–8C150000) ;
3. des passes ciblées : sous-commandes (`send_subcommand`), chaînes, tables
   (`game_mode_table` 8C2EECB0, créateurs de caméra 8C30ED54, table de modèles d'objets 8C322D30),
   puis les `X_update_<ADDR>` de la plage.

Sources externes : newserv `CommandFormats.hh`, consulté pour les formats seulement (6x04, 6x0B,
6x12, 6x13/6x14, 6x15, 6x21, 6x24, 6x25/6x26, 6x27, 6x29, 6x2A, 6x2D, 6x36, 6x3E, 6x3F, 6x47,
6x49). Aucun code n'a été recopié. Ghidra n'a pas été utilisé : l'export, le SH-4 et `baserom.bin`
ont suffi.

#### Familles (effectifs approximatifs)

| Famille | Noms | Indices principaux |
|---|---:|---|
| Lobby (`TLobby_*_handle_input`, `lobby_*`) | ~28 | Les états 3..0x19 de `TLobby_run_task` sont désormais lisibles grâce aux globales nommées en phase 8 (`lobby_counter_menu`, `lobby_list_menu`, `lobby_version_menu`…). Le comptoir propose les parties, le déplacement (vaisseau ou bloc), les infos et les flèches (0x89). On trouve aussi la saisie du mot de passe, la liste des quêtes, la perte de connexion (0xE11 images avant déconnexion) et `lobby_close_all_windows_await_join`. **Impasse de la phase 8 « états du lobby » levée.** |
| Joueur (`player_*`, `TObjPlayer_*`, `local_player_*`) | ~45 | Sous-initialisations du ctor (motion, inventaire, manette, techniques, palette, statut). Sous-commandes émises : 6x21, 6x24, 6x27, 6x29, 6x2A, 6x2D, 6x36, 6x3F. Utilisation d'outils (`player_can_use_tool`, `player_use_item_by_code2/3`), équipement (6x25/6x26), historique de positions, pas, palette d'actions, statistiques affichées et écarts de niveau. |
| Bulles de dialogue (`speech_bubble_*`, `TWindowFukidasi_*`, `window_ctrl_*`) | ~25 | `TWindowFukidasi` = bulle (*fukidashi*). Elle est attachée à une entité (+0x86), avec 4 bulles dans window_ctrl (+0x5C) et 3 positions d'écran (bits 0x400<<i). Mode texte ou symbol chat (+0x82). L'orateur des messages de quête est en +0x2C. |
| HUD et fenêtres (`TWindowCtrl_*`, `TWindowLockOn_*`, `TWindowMessage_*`, `window_text_measure*`, `draw_text_at*`) | ~30 | Les mises à jour de `TWindowCtrl` sont nommées une à une. La fenêtre de verrouillage a trois gabarits (joueur, objet, ennemi). `window_text_measure` (21 appels) mesure le texte avec retour à la ligne. **`draw_text_at`, `draw_text_at_depth` et `draw_text_at_white` (43, 26 et 3 appels) lèvent l'impasse 8C04B58C/8C04B5A0/8C04B578** : la fonction appelée est un rendu de texte (voir les corrections). |
| Brouillard (`fog_*`, `TFogEditor_*`, `fog_collision_*`) | ~21 | Empilement et dépilement d'entrées de brouillard (`fog_push_entry` / `fog_pop_entry`, appelés en paire par les collisions de brouillard et vt8C27B620 ctor/dtor), table de densité (`fog_build_density_table`), états de l'éditeur. **Impasse « TFogEditor » de la phase 8 en partie levée.** |
| Caméra (`camera_*`, `TCameraCtrl_*`, `vt8C27…_create`, `demo_camera_*`) | ~20 | Table des créateurs de comportements de caméra 8C30ED54 (modes 0..8), secousse, suivi lissé, paramètres de caméra de démo, décalages de la caméra joueur. |
| Modes de jeu (`game_mode_*`, `title_*`, `opening_movie_*`, `demo_sync_*`) | ~25 | Modes 5 (titre), 6 (film d'ouverture), 16 (boucle en ligne) et 26 (synchronisation RTC des bornes de démonstration : multiples de 440 s, démos décalées de 170 s et 356 s). Menu titre et vérification de place sur VMU. |
| Attaques d'ennemis (`attack_probe_*`, `entity_*`) | ~18 | Sonde d'attaque partagée 8C478480 (vt8C273CF4) : on la place, on règle le rayon, puis elle frappe joueurs et/ou ennemis par les emplacements 18 ou 19. Orientation et vitesse vers un point (**impasse 8C04467C de la phase 7 levée** par le SH-4). |
| Boss et ennemis | ~45 | Dragon (script d'actions, profil d'accélération, cratères, pilote), De Rol Le (6x13/6x14, cible aléatoire, résistance +0x6CC), Vol Opt (6x15, moniteurs mélangés, joueurs de l'étage), Bul Claw (pinces), slimes (emplacements d'enfants, animateur), Gyaranzo. |
| Techniques (`tech_*`, `TTec*`) | ~12 | Collecte des cibles dans un rayon (joueurs, ennemis, mode PK), application des techniques de zone, impact contre un mur. |
| Radar et carte (`rader_map_*`, `area_map_*`) | ~11 | Parties de carte révélées par TObjRaderCol, états sauvegardés par étage, défilement et zoom de la carte de zone. |
| Son (`snd_*`) | ~5 | Fondu de musique, jingle, atténuation des effets selon la distance à la caméra. |
| Texte et saisie (`text_input_*`, `font_cache_*`, `keyboard_*`) | ~14 | Cache de glyphes, dakuten et handakuten, insertion de chaîne, état du clavier USB (codes HID ; disposition japonaise). |
| Divers | reste | Collision `csn_*` (seconds temps de csnVector / csnLookAt / csnVecterUnder), tables de points de nœuds (`node_point_table_*`, `motion_point_table_*`), heure en beats Swatch (`get_internet_time_beats`, décalage par défaut de 5 h), création de personnage, NPC joueurs, boutiques et centre médical. |

#### Impasses levées (des phases précédentes)

| Impasse | Résolution |
|---|---|
| 8C04B58C / 8C04B5A0 / 8C04B578 (43, 26 et 3 appels) | `draw_text_at*` : la cible `draw_texture_8C04B5AC` rend une chaîne. Ses arguments sont : chaîne, couleur ARGB, drapeaux, x, y, profondeur. |
| 8C04467C (22 appels, vitesse vers un point) | `entity_set_xz_velocity_toward` (SH-4 : njSubVector, atan2, njRotateY du vecteur (0; 0; v)). |
| 8C077324 (31 appels, traînée ou éclair) | `weapon_update_swing_trail` : historique de paires de points (base et pointe), interpolé (`swing_trail_add_segment`) et décalé (`swing_trail_push_points`). C'est donc une traînée. |
| États du lobby 8C015D78…8C0177F8 | Tous nommés d'après les globales de fenêtres. |
| TFogEditor | États 0/1/3/7 et lecture du pad nommés. |

#### Impasses (non nommées, à reprendre)

- **8C108AC4 (52 appels), 8C075040/8C075070 (17 appels)** : paire Ninja 8C39EBD4/8C39EC04 non
  identifiée. Rien de nouveau. Les drapeaux 8C4E8684 et 8C4794F4 bit 2 sont posés par
  vt8C2790A8_v15/v16 (8C108AAC/8C108AB8), le même objet qui empile le brouillard 0x3F
  (`fog_push_entry_3f`).
- **8C0DB880 (31 appels)** : contour de fenêtre dessiné tant que +0x64 < 7,5. L'animation
  d'ouverture est probable, mais le champ +0x64 de TWindowBase n'est pas établi.
- **Base vt8C26D23C (262 emplacements anonymes)** : voir plus haut.
- **Mode 14 de game_mode_table** (8C0EADD0/8C0EAE4C/8C0EAF0C) : il passe directement en ligne si une
  configuration FAI est active (`isp_config_any_enabled`) ; sinon il reste dans un écran non
  identifié. Pas de nom.
- **Rappels de la fenêtre de vente** (+0x3A4 / +0x3A8 : 8C1068E0, 8C1068FC, 8C112CEC, 8C112D08,
  8C1131EC, 8C113208) : on ne sait pas lequel correspond à la fin normale et lequel à l'annulation,
  faute des textes unitxt. Pas de nom.
- **Machines à états d'ennemis (v93, états 0/3/4/5)** et états de Panarms et Dark Gunner : non lus,
  comme en phase 8.
- **8C0261F8** (palette : renvoie vrai si l'emplacement est utilisable ou désactivé ?) : le sens
  du booléen se contredit entre l'emplacement 1 et les autres. Pas de nom.
- **8C01372C, 8C026554/8C02656C, 8C027784, 8C04ACCC** (+0x1A0 du joueur borné à 999, ajouté par
  `enemy_award_experience` : compteur de victoires ?) : sens non établi.
- **8C0C2DC8** (phase 7 demandée et verrouillée par les ctors d'ennemis) : le rôle de la phase 7
  n'est pas établi.
- **TNpcPlayer** (8C10CECC, 8C10D234, 8C10E904, 8C10EA2C, 8C10E98C) : les rôles de +0x78 / +0x7C
  (joueur PNJ ou meneur ?) ne sont pas fixés. Seuls les comportements sans ambiguïté sont nommés.
- **8C0B5BAC / 8C0B5E58** (recherche de cible des techniques projectiles) : non lus (impasse de la
  phase 7 maintenue).

#### Fonctions SDK ou de bibliothèque repérées (non nommées, hors de ma plage)

| Adresse | Hypothèse | Indice |
|---|---|---|
| 8C35D3DC | `ADXT_Stop` (déjà signalée) | `snd_stop_se_streams` ; `snd_bgm_begin_fade` sur les deux poignées de musique |
| 8C35D092 | `ADXT_Destroy` ou équivalent (déjà signalée) | `snd_play_jingle` avant `ADXT_StartMemIdx` sur l'autre poignée |
| 8C35D73E | `ADXT_SetOutVol` (déjà signalée) | volume du jingle |
| 8C37A30A | `syRtcGetDate` (déjà signalée) | suivie de `syRtcDateToCount` (`demo_sync_*`, `get_internet_time_*`) ; les octets heure / minute / seconde du tampon de date sont lus par get_internet_time_frames |
| 8C3DD43A | fonction réseau du mode LAN (état de liaison) | `network_link_is_up` : 0 = liaison tombée |
| 8C3870E4 | inconnue (déjà signalée) | 8C03645C(4) et 8C036474(1) testent son retour nul ; probablement la détection d'adaptateur |
| 8C38BA4C | `njSin` (déjà signalée) | appariée à `njCos` (`entity_set_xz_velocity_toward`, `vec3_to_angles`) |
| 8C38B6AC | réglage de l'angle de vue de la caméra Ninja (`njSetPerspective` ?) | `camera_reset_default_view` (0x2E38) |
| 8C39EBD4 / 8C39EC04 | paire Ninja (impasse) | voir plus haut |

#### Corrections proposées hors de mon fichier

- `draw_texture_8C04B5AC` (nom propagé `propagation:sdk-draw`) est un **rendu de texte** : chaîne
  avec séquences d'échappement, couleur, drapeaux, x, y, profondeur. `draw_text` serait plus juste ;
  à corriger dans le générateur de propagation.
- 8C0C5E9C : `game_mode_demo_sync_release` est la libération du mode 26 ; le pointeur se trouve en
  8C2EEDF0 de game_mode_table.

#### Hypothèses fragiles (noms dont je doute le plus)

1. `attack_probe_hit_targets` / `attack_probe_hit_targets2` et les six `attack_probe_strike*` : la
   différence de rôle entre les emplacements 18 et 19 de la sonde n'est pas établie. Les noms ne
   disent que l'emplacement appelé.
2. `stick_reversal_tracker_*` (8C01E5CC / 8C01E5E8) : l'interprétation « demi-tour du stick » repose
   sur l'écart 0x5000..0xB000 de l'angle +0x18 de l'état de manette en moins de 8 images. Le champ
   +0x18 (angle du stick) n'est pas vérifié.
3. `player_drop_inventory_item` / `player_drop_meseta` : « largage » est déduit de la file
   8C16C24C, qui crée vt8C27B674 dont la tâche émet 6x2A (Drop item), et de l'appelant
   TWindowSubItem.
4. `TLobby_version_menu_handle_input` / `lobby_open_version_menu` : « version » vient du nom de
   globale `lobby_version_menu` (phase 8). Le menu choisit le mode passé à `TWindowMakeTeam_create`
   (0 ou 1).
5. `camera_set_view_offsets` / `player_scaled_camera_update` : je ne sais pas avec certitude quel
   décalage est l'œil et lequel est la cible. Les notes le disent.
6. `TNpcPlayer_try_heal` / `TNpcPlayer_check_heal_option` / `TNpcPlayer_evaluate_hp` : les besoins
   0..3 et les seuils (30 %, 20 %, 1 %) sont lus, mais leur enchaînement exact ne l'est pas.
7. `map_d_dat_sets_*` : fichiers de sets `…d.dat` / `…ad.dat` (entrées de 0x44 octets, format des
   sets d'objets). Le sens de « d » n'est pas établi ; le nom reste littéral.
8. `area_transition_get_kind` : les valeurs 0..4 servent à TLoadCtrl_create_for_mode, mais leur
   effet visuel n'est pas lu.
9. `rader_map_reveal_part` : bit 1 = partie masquée (brouillard de carte), d'après
   l'initialisation (toutes masquées) et le déclencheur TObjRaderCol.
10. `TObjLazerFence*_sync_with_switch` : la collision est coupée quand l'interrupteur n'est **pas**
    posé, ce qui est contre-intuitif. Le sens du drapeau reste à confirmer.
11. `get_internet_time_beats` : le calcul (images / 2592 modulo 1000, décalage de 5 h) correspond
    aux beats Swatch. Le nom de la fonction d'origine est inconnu.

#### Globales et champs candidats repérés

**Globales** :

- Lobby : 8C42D22C (entrée choisie dans la liste des parties), 8C42C804 (compteur d'attente avant
  déconnexion), 8C42C7F4 (curseur de la liste des quêtes), 8C42C7E0 (type de connexion
  au lobby), 8C42D228.
- Clavier : 8C42D7EC (modificateurs), 8C42D7ED (nouveaux modificateurs), 8C42D7EE[6] (touches
  enfoncées), 8C42D7F4[6] (touches nouvellement enfoncées), 8C42D800 (périphérique clavier).
- Manettes : 8C42D6B0[4] (port actif), 8C42D6C0 (états de 0x3C octets).
- Lecteur asynchrone : 8C477BE4 (queue), 8C477BE8 (nombre), 8C477BF8 (numéro de requête).
- Police : 8C477C20 (glyphes), 8C477C30 (cache de glyphes), 8C477C34 (génération d'image).
- Caméra : 8C30ED54 (créateurs des comportements 0..8), 8CFA7480..8CFA74B4 (bloc de caméra de démo).
- Brouillard : 8C4E912C (cible), 8C4E90E4 (état de transition), 8C4E928C[] (emplacements),
  8C4E929C (emplacement courant), 8C4E92AC/B0/B4 (pile), 8C4EA2D0 (blocage),
  8C4EA640..8C4EA64C (demandes des collisions).
- Radar : 8C4E5EA0 (parties de carte, entrées de 0x28), 8C4E64E8[0x12] (états par étage),
  8C4E6530 (tas) ; carte de zone 8C4E6454 / 8C4E6498 / 8C4E649C / 8C4E64A0.
- Son : 8C4E5D80[2] (volumes de fondu), 8C4E5D88 (pas), 8C4E5D8C (durée), 8C4E5DD4 (jingle en
  cours).
- Modes : 8C480E40 (fin du film d'ouverture), 8C480E41 (mode suivant), 8C480E44 / 8C480E48 (fichiers
  du film et des musiques présents), 8C4801C4 / 8C4801C8 (synchronisation RTC des démos),
  8C4778C2 (entrée du menu titre), 8C4778F4 (inactivité du titre).
- Sonde d'attaque : 8C478480. Crateres du dragon : 8C47A5E0 / 8C47A5E4[0x14]. Pilote du dragon :
  8C4794B4 (manette), 8C4794B8 / 8C4794BC.
- Création de personnage : 8C47A940 (classe choisie), 8C471400 (personnage édité).
- Divers : 8C4EA924 (tampon des modèles de joueurs ; 0x4A800 octets) et 8C4EA928[4]
  (pointeurs par joueur) ; 8C4EA964 (chargements en cours) ; 8C4EA96C (verrou de lecture AFS) ;
  8C4E8620 (erreur GD) ; 8C47FDC0 / 8C47FE00 / 8C47FE40 (cibles de technique).

**Champs** :

- `TObjPlayer` : +0x62C/+0x630 (historique de 16 positions), +0x6B8..+0x6C0 (rayon et centre
  d'immobilisation), +0x3BC (plafond des techniques), +0x404[0x13] (niveaux de technique),
  +0x338 (état de manette), +0x36C (port), +0x510 (bloc de caméra réduite).
- `TWindowCtrl` : +0x24 (délai de chat ?), +0x26 (délai d'utilisation d'objet), +0x2C (orateur),
  +0x5C[4] (bulles), +0x20 bits 0x400<<i (positions de bulles).
- `TWindowFukidasi` : +0x80 (état), +0x81 (drapeaux), +0x82 (0 texte, 1 symbol chat), +0x83
  (position d'écran), +0x86 (entité auteur), +0x8C (hauteur).
- `TLockOnCursor` : +0x40 + i×0xFC (4 entrées de cible), +0x440 (cible), +0x464 (distance).
- `TBoss2DeRolLe` : +0x6CC (résistance du corps).
- `TObjEneSlime` : +0x3D0 (nombre d'emplacements), +0x3D4/+0x3D8 (état et pointeur des enfants),
  +0x390 (entrée de set).
- Voies d'effets sonores 8C478C38 : +8 (source).

#### Auto-contrôle (graine 2026, 20 noms tirés dans names.csv)

| Adresse | Nom | Verdict |
|---|---|---|
| 8C0240F0 | `player_send_use_item_6x27` | ✔ `player_can_use_tool` puis 0x27 (taille 2 ; item_id) |
| 8C028738 | `player_play_footstep_se` | ✔ images de motion ; sons d'eau, d'herbe et de sol |
| 8C052040 | `TKeyBoardControl_reset_input` | ✔ `TWindowKeyBoardBase_reset_input(+0x24)` |
| 8C07DBC4 | `mag_effect_reverser` | ✔ technique 0x11 au compteur 90 |
| 8C0A5764 | `demo_camera_set_params` | ✔ bloc 8CFA74AC lu par `demo_camera_get_params` |
| 8C0C5E9C | `game_mode_demo_sync_release` | ✔ entrée {libération} du mode 26 (8C2EEDF0) |
| 8C0C72F0 | `node_point_table_init` | ✔ allocation et parcours de l'arbre ; vtable 8C271DE4 |
| 8C0DB228 | `TMainCursor_target_is_unpickable_item` | ✔ bit 0x80000000 et `player_can_receive_item_obj == 0` |
| 8C0DD274 | `TWindowCtrl_update_hud_windows` | ✔ enchaîne les mises à jour du HUD |
| 8C0DDD50 | `simple_status_get_player_name` | ✔ |
| 8C0DE584 | `bubble_owner_dist_sq_to_player` | ✔ 1000000.0 par défaut |
| 8C0E22A4 | `window_text_measure_number` | ✔ largeur des chiffres ; hauteur 18 ou 15 |
| 8C0E9C80 | `opening_movie_set_finished` | ✔ 8C480E40 = 1, lu par `game_mode_opening_movie_run` |
| 8C103510 | `rader_map_or_all_part_flags` | ✔ |
| 8C10DD1C | `TNpcPlayer_cast_technique` | ✔ construit 6x47 après `player_can_cast_technique` |
| 8C1167B8 | `TFogEditor_select_entry` | ✔ indices 0..0x3F ; `fog_entry_get` / `fog_entry_set` |
| 8C119410 | `motion_point_table_fill_nodes` | ✔ |
| 8C122690 | `fog_push_entry` | ✔ appelé en paire avec `fog_pop_entry` (ctor/dtor de vt8C27B620) |
| 8C1274E8 | `TObjEneBalClawBody_collect_claws` | ✔ type 0x26 ; 4 au plus ; même salle |
| 8C13C754 | `volopt_pillar_load_assets` | ✔ paramètres de combat 0x22 ; modèle 0x11 |

**20/20** en auto-contrôle. Ce contrôle ne remplace pas la relecture indépendante ; les noms les plus
fragiles sont listés plus haut.

Note corrigée pendant le contrôle : pour `camera_set_view_offsets` et
`player_scaled_camera_update`, l'attribution œil/cible était inversée. Les notes ne parlent plus que
de décalages.

### Lecteur F (≥ 8C150000)


_Plage : fonctions anonymes d'adresse ≥ 8C150000 (texte du jeu jusqu'à 8C26C140 et `sinit_text`),
hors SDK (`sdk-matches.csv`, zone `sdk_text`), hors méthodes de `method-names.csv` et hors îlots
`range:` de `source-layout.csv`. Le lecteur E traite < 8C150000._

#### Résultat

- `build/p9-us3/names.csv` : **513 noms**, tous `analysis` / `probable`, triés par adresse, notes
  sans virgule ni `|` (`;` à la place). Aucun `certain` (aucune chaîne de debug ne nomme la
  fonction elle-même).
- 502 fonctions `FUN_` nommées ; **11 noms générés remplacés** (`X_update_<ADDR>`, absents de
  `method-names.csv`) : `TWindowMenuInfomation_update_8C1DC838/8C1DC8A4/8C1DC910/8C1DC974`
  → `TWindowMenuInfomation_cursor_prev/_cursor_next/_confirm/_cancel` ;
  `TQuestVmDownLoadServer_update_8C22E45C/8C22E6A0/8C22E8A8` → `_choose_file_names`,
  `_save_first_file`, `_save_second_file` ; `TWindowSubSymbolChatParts_update_8C225630/8C2256BC`
  → `_update_scroll`, `_confirm` ; `TWindowChat_update_8C1DD6A8` → `TWindowChat_close_input_windows` ;
  `TWindowSubShortMail_update_8C217B6C` → `TWindowSubShortMail_show_selected_mail`.
- Contrôle final (script, fin de session) : identificateurs C valides ; aucun doublon interne ;
  aucun conflit de nom avec `symbols/functions.csv` (autres adresses) ni `symbols/analysis-names.csv` ;
  aucune adresse déjà dans `analysis-names.csv` ; aucune adresse < 8C150000, en zone SDK, dans
  `sdk-matches.csv`, dans `method-names.csv` ou dans un îlot `range:` ; toutes en `game_text` ou
  `sinit_text`. Aucun conflit avec `build/p9-us2/names.csv` (356 lignes du lecteur E au moment du
  contrôle) — à refaire à la fusion, le lecteur E travaillait encore.

#### Méthode et outils (non versionnés, dans ce répertoire)

Méthode de docs/25, 29 et 32. Outils repris du lecteur D (`build/p8-us3/`), chemins adaptés :
`idx.py` (index de l'export actuel `build/decomp`, cache `idx.pkl` reconstruit), `rank.py` (exclut
désormais aussi `method-names.csv`), `dump.py` (lecture par voisinage), `peek.py`, `rd.py`,
`gread.sh`, `unit.py`, `add.py` (lots `b/bNN.txt`, `ADDR|nom|note`, découpage sur les deux premiers
`|`, confiance forcée à `probable`). Nouveaux :

- **`lt.py` et annotation automatique de `language_text`** : le dump RAM complet
  `../pso-solo-enhancement/dumps/pso-ram.bin` (16 Mo) contient les collections de textes chargées
  (`language_text` = 8CD49E60, hors de l'image de 8C5DDC20 octets). `dump.py`/`peek.py` remplacent
  chaque `language_text[c][i]` par la chaîne anglaise (`"Face Parts"`, `"Choice Search"`…).
  **Cela lève l'impasse « menus construits à partir de `unitxt` » des phases 7 et 8** : une
  trentaine de constructeurs de menus (symbol chat, carte de guilde, courrier, raccourcis,
  numéro de série) sont nommés d'après leurs libellés réels.
- `phases.py` : extrait le `switch` de chaque `player_phase_*_handler` (événement → fonction) ; les
  noms des sous-fonctions sont générés à partir de la sémantique des événements établie par lecture
  de `TObjPlayer_update_8C0221AC`, de `player_set_phase` et des gestionnaires déjà nommés.
- `score.py` : classement des candidats par nombre d'appels nommés et de chaînes (pour viser les
  fonctions « lisibles » quand le nombre d'appels est faible).

Sources externes (rôles seulement, aucun code recopié) : newserv `CommandFormats.hh` (6x06, 6x07,
6x15/6x16, 6x36/6x37, 6x51…6x57, 41 `S_GuildCardSearchResult`, C0/C4), `ItemData.hh`
(`ItemMagStats` : iq +0; synchro +2; def +4; pow +6; dex +8; mind +0xA; flags +0xC; photon_blasts
+0xD), `PlayerSubordinates.hh` (`SymbolChat`, `SymbolChatFacePart`), `ItemCreator.cc` (générateur
d'objets), `Map.hh` (sections 3/4/5 du .dat : EVENTS, RANDOM_ENEMY_LOCATIONS/DEFINITIONS).
Confirmation interne : les noms de membres `root_protocol->handle_*` (export, 8C01xxxx.c:14977…)
désignent 8C2183A4 (41), 8C25E9B0/8C25E9D8 (C0/C4), 8C20813C/8C208178 (A2/A3), 8C20826C/8C208490
(44/13), 8C22D3E4/8C22D620 (A6/A7), 8C26B4AC (8A) : les rôles lus avant de voir ces noms concordent.
Ghidra non utilisé (l'export et le dump ont suffi).

#### Familles (effectifs par préfixe)

| Famille | Noms | Indices principaux |
|---|---:|---|
| Phases du joueur (`player_phase_<phase>_<événement>`) | 85 | sémantique des événements : 0 entrée (`player_phase_dispatch(ancienne;6)` puis `player_set_phase`) ; 1 mise à jour par image (`TObjPlayer_update`) ; 2 commandes du joueur local ; 3 suite locale (joueur local et PNJ) ; 5 démarrage local + envoi réseau ; 6 sortie ; 7 bascules prioritaires ; 8 joueur distant (`player_type` 2) — tous lus dans `TObjPlayer_update_8C0221AC`. 4 gestionnaires nouveaux : `player_phase_set_angle_handler` (0xB, 6x51), `_animation_state_handler` (0x10, 6x52), `_set_position_handler` (0x15, 6x56), `_out_of_area_handler` (0x16) ; `player_phase_attack_update` commun aux 3 attaques. Les fonctions vides (`rts`) ne sont pas nommées |
| Fenêtres `TWindowSub*` (symbol chat, carte de guilde, courrier, équipement, raccourcis) | ~68 | libellés `language_text` résolus ; valeurs de menu ; états |
| Mode challenge (`cmode_*`) | 27 | implémentations des `qop_F8xx` (un seul appelant chacune) ; valeurs obfusquées |
| `TWindowHelpItem` (fenêtre d'aide d'objet) | 22 | table de pages par type d'objet construite dans `TWindowHelpItem_refresh` (pointeurs de membres) : stats ATP/DFP/MST…, attributs Native/A.Beast/Machine…, résistances EFR…ELT, « Slot », pages de mag |
| Symbol chat (`symbol_chat_*`) | 20 | structure `SymbolChat` de newserv dans les emplacements de 0x58 octets (`char_file_part2 + 0x86C`) : en-tête +0, nom +4, spec +0x1C, coins +0x20, parties +0x28 |
| Quêtes en ligne / VM (`quest_*`, `vm_quest_*`, `TQuestListOnline_*`, `TQuestListVM_*`, `TQuestVmDownLoadServer_*`) | ~50 | gestionnaires 44/13/A6/A7/A2/A3 ; tampon temporaire « quest_online » / « quest_vm_load » ; chiffrement des quêtes VM (PSOV2Encryption + CRC-32 + permutation) ; fichiers « PSO______0%02d », « PSO______098/099 » |
| Générateur d'objets (`item_drop_*`) | 19 | correspondance terme à terme avec `ItemCreator` de newserv (variances communes, grind, bonus, spécial, non-identifié v2, emplacements d'armure, rares par spécification, caisses/ennemis, rares autorisés) |
| Ennemis aléatoires de quête (`quest_random_*`, `random_index_bag_*`, `quest_dat_find_*`) | 18 | sections 3/4/5 du .dat de newserv ; sac d'indices mélangé par PSOV2Encryption |
| Cartes de guilde, recherche, choix (`guild_card_*`, `user_search_*`, `choice_*`) | 35 | format GuildCard DC (100 × 0x80) ; commandes 40/41 ; C0/C4 ; 6x06 |
| Sauvegardes VMU (`char_file_*`, `vmu_*`, `guild_card_*buffer`) | ~16 | clés 8C23D660/640/620/600 essayées dans l'ordre ; CRC-32 ; format 0x1550 converti ; mode 27 de `game_mode_table` (`game_mode_vmu_save_check_*`) |
| Journal de messages, chat, raccourcis | ~20 | tas de 0x2000 octets, 30 lignes ; raccourcis de 0x40 octets (`char_file_part2 + 0xC8C`) de type texte / word select / symbol chat |
| Divers | ~60 | mag (`mag_stats_add_*`), LZSS des instantanés 6x6B–6x6E, SCIF, options et fichier système, numéro de série, initialiseurs statiques `sinit_*` (tables de pointeurs de membres des états de PanArms, PanBARA, SlimeOne, Dark Falz) |

#### Impasses (lues, non nommées)

- **Machines à états des bosses par pointeurs de membres** (Volopt P02 8C152xxx–8C155xxx, Dark Falz
  8C1B2xxx–8C1BBxxx, PanBARA) : toujours non nommées état par état. En revanche les **tables** sont
  désormais localisées : elles sont remplies par les initialiseurs statiques nommés
  `sinit_<Classe>_state_handlers` (8C28DEAC, 8C28E3E4, 8C28E86C, 8C28F268…), ce qui donne l'ordre
  des états pour un lecteur futur. Les réceptions 6x15 (8C152ADC…8C152C00) ne posent que des numéros
  d'état (9, 10, 0xB) : nom impossible sans le rôle de l'état.
- **Enregistrements du clavier** (8C1E1B68…8C1E25D8) : confirmés comme le moteur de conversion
  kana-kanji (appels 8C1F59C4/8C1F59E2/8C1F5A1E situés dans l'îlot ACCESS supposé 8C1F3262–8C206350,
  qui contient donc aussi une bibliothèque d'IME) ; branche japonaise seulement ; non nommés.
- États de `TWindowDD` (8C213BF0…8C21536C) : un état par emplacement de grammaire du word select ;
  rôle de chaque emplacement non établi.
- 8C185888/8C18589C/8C1858C8/8C1858E0 (bornes de champs de la structure de photon blast) : rôle
  exact toujours inconnu.
- Bits 13..15 des options (8C209CF0) : valeur 0..4 cyclée par un bouton (8C0DD9D4), lue par
  `vt8C2844BC` (étiquette au-dessus des joueurs) ; sens non établi.
- `TItemLockCountCtrl` : les deux compteurs (rappels 8C22396C/8C223998 sur `player_flags` 0x100000,
  8C223AD4/8C223AF4 sur `game_flags` 0x40) sont nommés comme mécanisme générique
  (`item_lock_count_increment/decrement`) ; le sens des drapeaux n'est pas établi.
- `TQuestListOnline` : rappels de fin 8C21DEAC/8C21DEF0/8C21DF0C/8C21DF2C (+0x3C/+0x34/+0x40/+0x38)
  non distingués ; `THunterGuildSeqOnline_*` : états d'attente génériques non nommés.
- Destructeurs génériques (`free9` si r5 > 0), fonctions vides et accesseurs de bornes : non nommés.

#### Fonctions SDK ou bibliothèques repérées (non nommées ou à signaler)

| Adresse | Remarque |
|---|---|
| 8C23C08C, 8C23C114, 8C23C208, 8C23C334…8C23C620 | pilote série de debug appelé par `dbInit`/`dbPrint` (SCIF : SCFCR2, SCBRR2, SCFTDR2) : résidu du SDK (bibliothèque de debug), laissé au chantier US4 |
| 8C2063AC, 8C2063E0, 8C2064CC, 8C20656C, 8C206654 (nommés `scif_*`) | pilote SCIF juste après la borne approximative de l'îlot ACCESS PPP/TCP (8C206350) ; probablement le pilote série d'ACCESS : la borne de l'îlot pourrait être repoussée |
| 8C23A00E, 8C23A0D4 | conversion et formatage de date (`"%s %s %d %02d:%02d:%02d %d"`, `syRtcDateToCount`) juste après l'îlot Dricas (8C23A096) : ctime de la bibliothèque, non nommés |
| 8C1F585C…8C1F5A3C | conversion kana-kanji appelée par le clavier, dans l'îlot ACCESS (bornes à revoir) |
| 8C23D600/8C23D620/8C23D640/8C23D660 | clés de chiffrement des sauvegardes (numéros de série selon la marque 0x5331 « S1 », 0x5332 « S2 », constante 0xXXXXXXXX, 8C345F94) ; dans l'îlot `shc_misc` donc non nommées ici, mais nommables (`save_key_*`) si l'îlot est réduit |

#### Hypothèses fragiles

- `char_options_get_inactivity_timeout` / `_index` : durées {0; 900; 1800; 2700; 3600} comparées à
  un écart RTC en secondes depuis la dernière action du pad ; « inactivité » est une lecture du
  code de `vt8C26C780`, pas un libellé.
- `char_options_get_short_list_mode` : bits 16..17, rôle exact de la valeur dans
  `TWindowShortListCtrl` non vérifié.
- `player_phase_out_of_area_*` : nommé d'après l'appel de `TObjPlayer_update_8C0221AC`
  (joueur distant hors zone) ; la sous-commande 0x57 est « Unknown » dans newserv.
- `player_phase_*_local_update` (événement 3) : la sémantique « suite locale » est générale ; pour
  certaines phases l'événement 3 envoie un état (6x37 dans la phase photon blast).
- `system_file_set_sound_balance` (+0x3204/+0x3206 du fichier système) : déduit des valeurs par
  défaut et de l'option « SOUND BALANCE » ; `system_file_set_bgm_unlock` : déduit du 33e morceau du
  BGM TEST, appelant 8C1B718C non lu.
- `cmode_obfuscate_string_inverse` : le nom existant `cmode_obfuscate_string` (phase 8) sert en fait
  au **décodage** (`text_tag_challenge_title` l'applique au titre sauvegardé) ; 8C2439D4 est son
  inverse exact et sert à coder. Le nom de la phase 8 mériterait d'être revu (`cmode_decode_string`).
- `TQuestVmDownLoadServer_save_first_file` / `_second_file` : l'ordre .bin/.dat n'est pas établi.
- `battle_get_player_6x78_timer` : minuteur de 300 images armé par 6x78 (« Unknown » dans newserv).

#### Globales et champs candidats

- 8C4EC610 tampon VMU du fichier `PSO______SYS` (taille 8C4EC608 blocs) ; 8C4EC614 image VMU du
  fichier de cartes (8C4EC60C blocs) ; 8C4EC4E8 fichier de cartes/système (0x3314 octets : 100 cartes
  de 0x80 à +4 ; +0x3204/+0x3206 balance sonore ; +0x3207 langue ; +0x3214 quartets BGM/UDP).
- 8C4ECF88 / 8C51D8C8 lecteur VMU choisi ; 8C4ECF84 / 8C51D8C4 navigation bloquée.
- 8C515460 liste de quêtes en ligne (30 × 0x98) ; 8C515464 informations de quête (0x124) ;
  8C5154A0/8C5154DC tampons .bin/.dat téléchargés ; 8C516468/8C51646C script et données décompressés
  (tailles 8C516470/8C516474) ; 8C516460 instance `TQuestListOnline`.
- 8C516BC0 tas du journal de messages ; 8C516BC4 dernier message propre ; 8C516BC8 30 lignes.
- 8C515D44 nombre de résultats de recherche de carte ; 8C515E04 résultats (8 × 0xBC) ; 8C515D48
  résultat courant ; 8C528500 drapeaux de recherche par choix (bit 1 options 8C528504, bit 2
  résultats 8C528C08).
- 8C5164A0 emplacement de symbol chat édité ; 8C4F3AA0 carte de guilde du joueur
  (`char_file_part2 + 0x7EC`) ; 8C4F3C20/8C4F3C28 numéro de série / clé d'accès (déjà notés).
- 8C51640C ItemPT courante ; 8C516410 table des rares ; 8C527F40 partie du mode challenge.
- Champs : `TWindowHelpItem` +0x70 objet affiché, +0x74 objet équipé, +0x78 objet comparé, +0xA4/+0xA8
  identifiants, +0xAC pointeur de membre de page ; `TQuestListVM` +0x22AC nombre, +0x22DC numéro de
  fichier, +0x22E0 lecteur, +0x22E4 masque des lecteurs prêts ; structure SymbolChat ci-dessus ;
  phase du joueur +0x30A, ancienne phase +0x30E, sous-état +0x30C.

#### Auto-contrôle

Relecture de 20 noms tirés au hasard dans les lots (contre le C et, pour 4 d'entre eux, les appelants) :
`lzss_decode`, `mag_stats_add_dex`, `guild_card_list_add`, `item_drop_set_unidentified_flag`,
`player_phase_walk_leave`, `TWindowSubComCard_create_list_menu`, `symbol_chat_set_capture`,
`quest_file_chunk_received`, `choice_values_to_packet`, `TWindowOptionCtrl_create_main_menu`,
`vm_quest_file_check_crc`, `message_log_reserve_slot`, `random_index_bag_next`,
`cmode_bosswarp_option_disabled`, `TWindowHelpItem_show_resist_lines`, `char_file_check_integrity`,
`sinit_main_task`, `chat_shortcut_send`, `TQuestListVM_find_next_file`, `particle_children_detach` :
20/20 cohérents. Les noms les plus fragiles sont listés ci-dessus.
