# 53 — Noms par lecture du code, lecteurs K et L (phase 12)

_2026-10-18. Suite de [47](47-analysis-names-6.md)._

## Résultat

| Lecteur | Plage | Noms | `probable` | `speculative` |
|---|---|---|---|---|
| K | < 8C150000 | 504 | 469 | 35 |
| L | ≥ 8C150000 (hors SDK) | 517 | 455 | 62 |
| **Total** | | **1 021** | 924 | 97 |

`symbols/analysis-names.csv` passe de 5 390 à 6 414 lignes (1 021 noms et 3 corrections sur
de nouvelles adresses).

Impasses levées :
- **K** : celles du lecteur I (sauvegarde du slot 17 du meneur, `TObjAction_add_kills`,
  photon blast, verrou de téléportation, états de `TObjDoor`) ; la phase 0x13 du joueur est une
  immobilisation.
- **L** : celles du lecteur J (Vol Opt P02 phases 11 et 12, sélection de mots `TWindowDD`,
  conversion kana-kanji, objets en stock unique des boutiques).

## Corrections faites à la fusion (agent principal)

- Collisions K ∪ L ∪ existant ∪ `functions.csv` : 0.
- Propositions de l'US5 ([56](56-proof-feedback-2.md)), prouvées à l'octet :
  - 8C2572D0 → `TObjNewFloorWin_show_current_area` ;
  - 8C2572E8 → `TObjNewFloorWin_set_area_text` (début ajouté par les bornes `proof`) ;
  - 8C2217FC / 8C22181C → `TItemDownLoad_alloc_buffer` / `_free_buffer`.

  8C0E75E0 (`TItemObj_vfunc84`) est une étiquette manuelle (`USER_DEFINED`) : elle n'est pas
  écrasée (constitution, principe IV) ; le rôle prouvé (`store_item_data`) est consigné dans
  [56].
- 8C12257C `fog_entries_load` → `fog_entries_save` : commande 3 (écriture) de la boîte aux
  lettres d'E/S hôte (K).
- 8C103430 → `rader_map_point_near_local_marker`, qui suit le champ renommé
  `local_marker_index` ([54](54-field-roles-5.md)).

## Relecture indépendante (agent principal)

Graine 11, 12 noms par lecteur relus sur les notes : **K 12/12, L 12/12**.

## Notes des lecteurs

### Lecteur K (< 8C150000)

### Phase 12, US2 : lecteur K (fonctions du jeu sous 8C150000)

_2026-10-18. Suite du lecteur I ([47](../../docs/47-analysis-names-6.md)). Le lecteur L couvre
≥ 8C150000._

#### Résultat

- **504 noms de rôle nouveaux** dans `build/p12-us2/names.csv`, au format de
  `symbols/analysis-names.csv` (provenance `analysis`), triés par adresse.
- Confiance : **469 `probable`**, **35 `speculative`**.
- Ce qu'ils remplacent : 381 `FUN_` ; 41 enveloppes `_wrap` du graphe d'appels (`callgraph`,
  non certaines) ; 31 `propagation:sdk-draw` ; 15 `propagation:spawn` ; 13
  `propagation:update-state` ; 11 `propagation:ctor-init` ; 7 `propagation:sdk-sound` ; 3
  `propagation:send` ; 2 `propagation:release`.
- Candidats de départ : 885 fonctions (adresse 8C010000..8C14FFFF ; hors `sdk-matches.csv` et
  îlots `range:` de `source-layout.csv` ; hors `analysis-names.csv` et
  `sdk-analysis-names.csv` ; sans `Classe_vNN` ni préfixe `vt8C…`). Il en reste 381.
- Aucun nom `pso-gc` ou `certain` touché. Aucun nom produit en `Classe_vNN` ou `vt8C…`.
- Contrôles (outil de travail `add.py`, scratchpad) : 0 doublon interne ; 0 collision de nom
  avec `symbols/function-names.csv`, `symbols/functions.csv`, `analysis-names.csv`,
  `sdk-analysis-names.csv`, `method-names.csv`, ni avec les noms de l'export ; 0 adresse ni nom
  commun avec `build/p12-us3/names.csv` (lecteur L, état de 01:29) ; 0 virgule, `|` ou
  guillemet dans les notes.

#### Méthode

- Index des candidats et du graphe d'appels sur l'export de référence (`build/decomp/*.c`,
  en-têtes `// ADDR size N name-source X`) ; fiche par fonction : voisins, appelants, mots de
  données qui pointent sur elle, corps compacté, contexte d'appel.
- Désassemblage (`sh-elf-objdump`) dès que Ghidra masque le flot : arguments relayés (P2.12),
  `CONCAT44`/`cVarN` (P6.1), tables de pointeurs de membres (P4.15..P4.17), appels virtuels
  (P4.13 ; décalage de slot = déplacement / 4 - 2).
- Tables lues dans `baserom.bin` et, pour les tables remplies au premier passage, dans le dump
  RAM `../pso-solo-enhancement/dumps/pso-ram.bin` : table des modes de jeu (8C2EECE0),
  chargement / libération des scènes (8C31D7C0), comptoirs (8C3176C0), états de SlimeOne
  (8C315E94) et de Panarms (8C31C4A0), menus de création (8C30C840..), portes (8C30AC1C /
  8C30ACAC).
- Chaînes de débogage (`TYPE_IN_FIGHTER` / `TYPE_OUT_FIGHTER`, `Reject cause %d`,
  `Illegal user %d`), noms de vtables de slots (`slot-names.csv`), champs nommés
  (`class-fields.csv` : `num_kills`, `language32`, `player_flags`).
- Unités prouvées : `tests/mwshc/units/heap.cpp` (8C011EB4), `TWindowSubStatus.cpp`
  (panneaux de l'horloge et du lobby).
- Aucun script Ghidra n'a tourné (copie `build/ghidra-p12-2` inutilisée).

#### Familles

| Famille | Noms | Indices principaux |
|---|---:|---|
| Ennemis (Bm3Fly, Lappy, Grass, Shark, Saver, Wolf, Canadin, Re2Flower, Re4Bit / Sorcerer, Re7Berura, Shinowa, NanoDrago, BalClaw, Df2Bringer, Gyaranzo, DarkGunner) | ~95 | phases de `run_phase`, rappels de nœuds (compteur global + nœuds cibles), stubs d'init après `init_from_enemy_entry` (slot 88), TMaterialFade des Bit |
| Boss (Dragon, De Rol Le, Vol Opt, tentacules) | ~45 | frappes d'attaque (`attack_probe_*`), collisionneur +0x73C, carapace, moniteurs P01, cœur |
| Joueur et palette | ~30 | drapeaux d'état (`game_flags` 0x20 = gel ; `player_flags` 0x8000 = téléportation interdite ; 0x400 = pose de chaîne de photon blast), `num_kills`, palette d'actions |
| Création de personnage (`cm_*`, `TObjCM*`, `TCMCharacter`, `chara_proportion_*`, code de couleur) | ~45 | tables de menus, grille de proportions, listes d'évaluation, code de contrôle de la couleur |
| Fenêtres et HUD (titre, bulles, statut, horloge, clavier, palette) | ~45 | états de l'écran titre (8C4778E4), placement des bulles, `TWindowSubStatus.cpp` |
| Éditeurs (particules, lumière, caméra, ensembles, valeurs hexadécimales) | ~30 | lignes du menu de particules, groupes de `TLightEditor`, boîte aux lettres d'E/S hôte (commande 3) |
| Objets (portes, interrupteurs, conteneurs, mines, débris) | ~25 | tables d'états de `TObjDoor` (mise à jour et dessin) |
| Son, système, réseau, modes de jeu | ~35 | ports `sdShot*`, table des modes, entrée du programme, DRICAS |
| Divers (caméra, techniques, photon, vecteurs, constructeurs d'éléments) | ~150 | |

#### Impasses levées

- **8C01372C** (lecteur I) : `capture_leader_stats_and_section_id`. L'appel virtuel +0x4C est
  le slot 17 (`TObjAction_v17`, stats+0x18) ; le second mot rangé en 8C428D60 est `section_id`
  (octet +0x814).
- **8C04ACCC** (I) : `TObjAction_add_kills` (`num_kills` +0x1A0, plafond 999).
- **8C0261F8** (I) : `player_palette_slot_is_disabled`. 8C0262A0 reste ouvert.
- **8C02738C, 8C027614, 8C0276C0** (I) : photon blast. La phase 0x13 du joueur est une
  immobilisation : elle suit le gel (`player_is_frozen`, `game_flags` & 0x20) et la pose de
  chaîne de photon blast (8C027614 pose aussi `player_flags` & 0x400).
- **8C02C1D4** (I) : `local_player_refresh_warp_lock` (bit 0x8000 lu par
  `local_player_can_warp`).
- **Portes `TObjDoor`** (I) : six états (verrouillée, déverrouillage avec scène de caméra,
  fermée, fermeture, ouverture, ouverte) ; tables de mise à jour (8C30AC64) et de dessin
  (8C30ACF4) nommées.
- **Lignes de l'éditeur de particules** (I) : `TParticleEditor_draw_rows` et
  `TParticleEditor_print_row0..8` / `_row10`.
- **8C0EA3B4** (I) : `ending_on_fade_done` (rappel de fondu de la fin du jeu). Le rôle de la
  séquence 0x1B reste à établir.

#### Impasses

- 8C0262A0 (octet +1 de la page de palette), 8C02A930 (`player_flags` & 0x400000),
  8C028C8C : sens des bits non établi.
- 8C13C244 et 8C13BF30 (I) : demande de la phase 10 du cœur de Vol Opt avec un délai
  (0 / 0xF / 300) ; sens de la phase 10 toujours inconnu.
- 8C0D24AC / 8C0D24EC (I) : paramètres de combat d'un poing de Berura.
- `TRaderMapCore_update` (8C102AAC) et 8C102F24 : trop longs pour le temps imparti.
- Phases des ennemis et des boss sans indice décisif (SE sans table de noms) : Wolf 2, 4..10,
  0xC..0xE ; Shinowa 3..9, 0xB ; Berura 3, 4, 6, 8 ; Canadin 5, 7, 8, 0xE, 0x11 ; Dragon 0..2,
  5, 6, 8..0x12, 0x16..0x1D, 0x23..0x25 ; De Rol Le 0..0x20 (sauf 0x10, 0x11, 0x1B) ; NanoDrago
  9, 0xB, 0xC ; BalClaw 9, 0xB, 0xC ; Re2Flower 5, 7 ; Dubchik 9 ; Df2Bringer 2, 4 ; cœur de
  Vol Opt 5, 7, 9, 10 ; P01 2, 4, 9.
- Évaluateurs de pistes de motion 8C0C40B8 / 8C0C4134 / 8C0C419C / 8C0C41F0 (table
  8C3119F0, 9 entrées) : type de piste non établi.
- Drapeaux globaux de De Rol Le 8C4EB100 (8C14BBD8..8C14BC58) et états des tentacules
  (8C14267C / 8C14268C) : sens des bits inconnu.
- Fonctions de collision 8C052EB8, 8C052F94, 8C053E34, 8C053E74, 8C05A8E0..8C05B33C :
  sondes et poussées de collision, rôle exact non tranché (deux noms spéculatifs seulement).
- 8C0D9608 (nom d'export `?`), 8C11BBB8 (`UN_`), 8C10F8C4 : débuts de fonction mal lus.

#### Corrections proposées hors de mon fichier

- **`fog_entries_load` (8C12257C, `analysis-names.csv`)** : c'est une écriture vers l'hôte
  (commande 3 de la boîte aux lettres 8C317028, voir `host_file_save_cmd3`), appelée par
  `TFogEditor_handle_apply`. Nom proposé : `fog_entries_save`.
- `player_phase_19_*` (lecteur J) : la phase 0x13 est l'immobilisation (gel ; pose de chaîne
  de photon blast). `player_phase_immobilized_*` serait plus sûr.
- `TObjEneSlimeOne_set_state` (8C0F8E48) et `TObjEnePanarms_set_state` (8C11B7A4) : passés en
  `analysis` sous les noms `TObjEneSlimeOne_enter_state` / `TObjEnePanarms_enter_state`.
- Débuts de fonction manquants dans l'export, atteints seulement par des tables (déjà dans
  `function-bounds.csv` ou dans `build/p12-us5/data-pointer-starts.csv`) : colonnes « mise à
  jour » de SlimeOne (8C0F9308, 8C0F9550, 8C0F9894, 8C0FA5E0, 8C0FAC78, 8C0FAD60) ; entrées
  de Panarms (8C11BF68, 8C11C1A8, 8C11C3D4, 8C11C978, 8C11CC2C) ; colonnes de la table des
  comptoirs (8C106410, 8C10B3E0, 8C10B3EC, 8C10B3F8, 8C10B54C…) ; chargement / libération des
  scènes (8C10145C, 8C09D8B0, 8C0C6828, 8C0C684C, 8C1219E4, 8C121A84, 8C10BE6C, 8C10C214,
  8C0ADE70, 8C0ADEE8). Elles pourront être nommées au prochain passage avec les tables citées.

#### Hypothèses fragiles

- Les 35 lignes `speculative`, en particulier : phases de `TObjEneBm3Fly` (wander / chase /
  approach), `TObjCMCamera_state_ease` / `_fit_height`, `TObjEneSlimeOne_enter_idle`,
  `_face_target`, `_reform`, `chara_making_pay_rename_fee`, `scene_patch_online_mine_map_header`,
  `keyboard_scene_load_stub` / `_release_stub` (place dans l'unité seulement),
  `medical_center_globals_init` / `_release`, `TBoss3VoloptCore_state_orbit_monitors` /
  `_state_stagger`, `collision_resolve_*`, placement des bulles (`TWindowFukidasi_try_place_*`).
- Stubs de débogage de `csn` (8C011E7C, 8C011E80, 8C011E98) : rôle déduit de la position.
- `mag_effect_kind2/3/5_update` : le numéro d'effet est gardé faute de connaître l'effet.
- `TLightEditor_edit_group0..3` et `TParticleEditor_print_rowN` : l'indice est le rôle ; les
  libellés (identifiants de texte des descripteurs) ne sont pas relus.
- `local_player_can_interact` (8C0272D8) : les bits 0x1E de +0x310 sont lus comme « états
  qui permettent l'action », sans preuve directe.

#### Globales et champs candidats

- 8C428D5C : valeur du slot 17 du meneur sauvée avant changement d'étage (avec `section_id`
  8C428D60).
- 8C472CB8 : cause de refus DRICAS ; 8C472CCC : code « illegal user ».
- 8C4778E4 : état de l'écran titre (1 START, 2 menu, 3 sortie, 4 fin de fondu) ; 8C4778F4 :
  compteur d'inactivité ; 8C4778C2 : choix du menu.
- 8C317028 : boîte aux lettres d'E/S hôte (commandes 1 lecture, 2 et 3 écriture, 4 taille).
- 8C47A714 : compteur d'identifiants de `TObjDoorKey` ; 8C4ECFC0 : compteur de `TObjQuestCol`.
- 8C4E8684 : brouillard spécial actif (choix de l'état de rendu des ennemis).
- 8C4794F4 : bits d'état du dessin des armes (1 matériau constant, 2 état de rendu).
- 8C47A840 : animation de l'horloge du statut ; 8C4EC4E8 : horloge du lobby active.
- `TObjColli` +0xD6 : 1 pour un `TObjAction` (posé par `TObjAction_ctor`).
- `TObjPlayer` `game_flags` 0x20 : gel ; `player_flags` 0x400 : pose de chaîne de photon
  blast ; 0x8000 : téléportation interdite ; 0x20000 : téléportation 6x24 en cours.
- `TObjEneRe4Bit` +0x40C : `TMaterialFade` ; +0x3E8 bits 4 / 8 / 0x10 / 0x200 : apparition,
  disparition, visibilité demandée, fondu en cours.
- `TObjEneMe1Canadin` +0x3E4 : 0x100 IN FIGHTER, 0x200 OUT FIGHTER.
- `TBoss2DeRolLe` +0x6D0 : résistance de la carapace ; +0x3DC & 8 : carapace brisée.
- Configuration visuelle : +0x18 couleur ARGB, +0x2C code de contrôle de la couleur, +0x33
  version (2).

#### Patterns versés dans docs/45

- **P4.16 (complément)** : variante à un triplet par état, deux tables parallèles (mise à jour
  et dessin) de `TObjDoor` ; débuts de fonction absents chez Ghidra pour les entrées de table.
  Observé.
- **P7.10 (complément)** : deux `return 0` non fusionnés en fin de `switch` (8C026372..84) ;
  essai partiel (`-O4`) : la séquence de queue sort à l'identique. Ligne d'index ajoutée.
- **P8.14 (nouveau)** : `add #0,r0` après un appel, premier élément pris par un accesseur
  inline ; essai (`-O4`) qui le reproduit. Ligne d'index ajoutée.
- Le bilan chiffré du guide n'est pas recompté (d'autres agents l'éditent).

#### Auto-contrôle graine 2026

`random.seed(2026)` puis `random.sample(lignes, 20)` sur les lignes de données de
`names.csv`, relues contre l'export et le désassemblage.

| # | Adresse | Nom | Verdict |
|---|---|---|---|
| 1 | 8C034D28 | chara_model_resolve_part_files | conforme |
| 2 | 8C075070 | weapon_draw_pop_render_state | conforme |
| 3 | 8C09AF10 | visual_config_encode_color_code | conforme (formule relue) |
| 4 | 8C142614 | TBoss2Tentacle_request_strike | conforme |
| 5 | 8C09B58C | cm_character_bind_part_models | conforme |
| 6 | 8C0C7A8C | enemy_tint_model_proxy | conforme |
| 7 | 8C1120E4 | TObjGyaranzoMine_explode | conforme |
| 8 | 8C02D108 | protocol_entry0C_ctor | conforme |
| 9 | 8C12252C | fog_select_entry | conforme |
| 10 | 8C055DC0 | TObjEneBm3Fly_state_chase | conforme (spéculatif) |
| 11 | 8C128F78 | TObjEneBalClawClaw_release_from_body | conforme |
| 12 | 8C0BA490 | tech_projectile_check_hits | conforme |
| 13 | 8C0C2320 | TObjEneNanoDrago_collect_laser_targets | conforme |
| 14 | 8C0A5138 | camera_dir_to_angles | conforme |
| 15 | 8C088D54 | map_warp_check_player_interaction | nom gardé, **note corrigée** (ordre des slots +0x4C / +0x48 / +0x44 / +0x50) |
| 16 | 8C0FA8CC | TObjEneSlimeOne_update_wait_then_submerge | conforme |
| 17 | 8C0A9374 | TParticleEditor_print_row6 | conforme |
| 18 | 8C0A46F0 | TCameraEditor_find_nearest_camera_set | conforme |
| 19 | 8C10B258 | medical_center_globals_init | conforme (spéculatif) |
| 20 | 8C0E9A48 | vmu_space_screen_return | conforme |

Résultat : **20 / 20 noms conformes**, 1 note imprécise corrigée, 0 nom faux. Ce contrôle ne
remplace pas une relecture indépendante.

### Lecteur L (≥ 8C150000)

### Lecteur L (phase 12, US2) — fonctions ≥ 8C150000 nommées par lecture du code

_2026-10-18. Plage : fonctions du jeu d'adresse ≥ 8C150000 (`game_text` jusqu'à 8C26C140 et
`sinit_text` 8C28D390–8C28FB30), hors SDK (`sdk-matches.csv`), hors îlots `range:` de
`source-layout.csv`, hors noms `certain` ou `pso-gc`, hors lignes de `analysis-names.csv` et
`sdk-analysis-names.csv`. Le lecteur K traite < 8C150000. Suite du lecteur J
([47](../../docs/47-analysis-names-6.md))._

#### Résultat

- `build/p12-us3/names.csv` : **517 noms**, tous `analysis`. **455 `probable`**, **62
  `speculative`**. Fichier trié par adresse, au format de `symbols/analysis-names.csv`. Les
  notes n'ont ni virgule ni `|` (`;` sépare ; `OU=` remplace `|=`).
- Noms remplacés : **393 `FUN_`** ; 43 `propagation:update-state` ; 28 `propagation:spawn` ;
  17 `propagation:ctor-init` ; 15 `propagation:sdk-draw` ; 15 `callgraph` (`*_wrap`) ;
  3 `propagation:release` ; 2 `propagation:debug-print` ; 1 `ctor-caller`.
- Aucun nom `Classe_vNN` pris ou produit, aucun préfixe `vt8C…` produit. Contrôle : aucune des
  517 adresses n'apparaît dans une vtable de `symbols/vtables.csv` (balayage de l'image).
- Contrôles finaux (script, fin de session) : identificateurs C valides ; aucun doublon ;
  aucune collision de nom avec `function-names.csv`, `functions.csv`, `analysis-names.csv`,
  `sdk-analysis-names.csv`, `method-names.csv`, `slot-names.csv` ; aucune adresse verrouillée.
  `build/p12-us2/` (lecteur K) était vide à la fin : **collision K ∪ L à refaire à la fusion**.
- Candidats faibles restants dans la plage : 721 au départ, **204 non nommés** (voir Impasses).

#### Méthode

Méthode des docs 25, 29, 32, 37, 41 et 47. Outils du lecteur J repris dans le scratchpad
(`l/`, non versionnés) et réindexés sur l'export courant : `idx.py`, `rank.py` (avec les noms
de `analysis-names.csv` en priorité : `function-names.csv` n'a pas encore les noms de la phase
11, voir Corrections), `dump.py`, `v.py` (corps compacté et **toutes** les lignes qui citent la
fonction, pas seulement les appels), `xr.py` (mots de l'image égaux à l'adresse : pool d'une
fonction, table de données, vtable), `ptmf.py` (tables de pointeurs de membres), `stubs.py`
(fonctions vides et leur contexte d'appel), `add.py` (validation et fusion des lots `b/NN.txt`).

- Lecture du C exporté ; désassemblage (`dis.sh`) pour les fonctions de 4 octets
  (`rts ; mov #0,r0`, `rts ; mov r4,r0`, `rts ; mov.l r5,@(32,r4)`) et pour 8C21A4C0.
- Tables lues dans `baserom.bin` : états des Zako de Dark Falz (8C333778, 8C3337E8, 8C333870),
  touches du clavier (8C336CF8), tables de modules {init; libération} (8C313CC8, 8C31BD18),
  pools des aiguillages par séquence du comptoir (8C25B9E0, 8C25BA28).
- Un essai `tools/mw_compare.py` (8C21A4C0, résultat `DIFF`, versé en P1.9).
- **Aucun script Ghidra n'a tourné** (ni `build/ghidra` ni `build/ghidra-p12-3`).

#### Familles

| Famille | Noms | Indices principaux |
|---|---:|---|
| Word select (`TWindowDD_*`, `word_select_*`) | 45 | `TWindowDD_dispatch_state` (switch sur `current_list_id`) : un gestionnaire par liste (0..0x15) ; sélecteur à trois positions +0x68..+0x70 ; mise en page des cadres en trois tranches ; 6x74 |
| Clavier et conversion kana-kanji (`ime_*`, `TWindowKeyBoard*`) | 25 | Table des touches 8C336CF8 (Entrée, Échap, F1..F12, conversion, kana, flèches, espace) ; segments +0xA4/+0xA8, candidats +0xB0/+0xB4, capacité +0xB8 ; dictionnaire 8C1F58xx |
| Dark Falz (`TBoss4Type1/2/3_*`, `TBoss4Zako/Uro/Bishi_*`, `darkfalz_*`) | 34 | Tables d'états des sbires (pointeurs de membres) ; TENCHU (64 points 8C4F3340) ; capture (Type3) ; modèles d'effet compilés |
| Volopt (`TBoss3Volopt*`) | 7 | Phases 11 (régénération) et 12 (spirale de piliers) de P02 ; moniteurs |
| Pan Arms (`TObjEnePanBARA_*`) | 3 | États 13 (ruée) et 14 (fin de ruée) de la table 8C3226A0 |
| Joueur (`player_*`) | 18 | Tables de classe a9..a12 ; attaque (type de motion 8, mouvement, minuteurs) ; vitesse de marche/course |
| Challenge, bataille (`cmode_*`, `battle_*`, `TObjChallengeRetry_*`, `TObjDeadListWin_*`, `TObjSoloPlayWin_*`, `TChallenge_*`) | 33 | États de TObjChallengeRetry ; records obfusqués de `char_file_part2 + 0x11C4..` ; classements 8C52803C |
| Comptoir des quêtes (`THunterGuildSeq*`, `TQuestList*`, `TMemberCheck_*`, `quest_counter_*`) | 20 | Indicateurs de session 8C4EB5F0 / 8C5154FC / 8C515504 ; rappels des listes ; distance au meneur (50) |
| Fenêtres diverses (`TWindow*`) | ~60 | Cadres `draw_texture_8C19A624` ; chat ; carte de zone ; aide des objets (rappels `refresh_callback`) ; symboles de chat |
| Objets de carte (`TO*`, `TObj*`) | ~45 | Lecture des paramètres de pose (`*_init_from_set_params`) ; tombe ; caméra ; sonar ; ballon du lobby |
| Divers | ~200 | Fin du jeu (`end_player_*`, `ending_*`), fondus (`TEffFreeze_*`), mag (`TItemMagSub_*`), création de personnage (`chara_making_*`), débogage série, initialiseurs `sinit_*`, crochets vides `*_stub` |

#### Impasses levées

| Impasse (doc 47) | Résolution |
|---|---|
| Volopt P02 phases 11 et 12 | **Levée.** 11 (8C153EEC) : régénération (soin de `volopt_phase2_bp_movement->iparam[3] / 5` sur les PV et les 4 parties +0x4C8, nombre flottant, particules 0x1A1/0x1A2) → `TBoss3VoloptP02_state_regenerate`. 12 (8C155308) : quatre points en spirale autour du corps puis 4 `TObjVoloptPillar`, trois cycles → `TBoss3VoloptP02_state_pillar_spiral` |
| Pan Arms états 3/4/8/13/14 | **En partie.** 13 et 14 n'avaient de non nommé que leur mise à jour (8C161264 ruée liée à l'état 12 de l'autre moitié ; 8C1615A4 fin de ruée). Les entrées `LAB_` des états 3, 4, 8 (et entrées de 0, 7, 9, 11, 13..15, mise à jour de 2) **ne sont pas des fonctions** de `functions.csv` : à découper d'abord (voir Corrections) |
| Word select 8C2140F8..8C21536C | **Levée** par l'indice : `TWindowDD_dispatch_state` aiguille sur `current_list_id`. Chaque état est nommé `TWindowDD_handle_list_N` (+ `prepare_list_8/13`). Le sens des listes (catégories de mots) reste à lire dans les descripteurs 8C341860 |
| Conversion kana-kanji 8C1E1B68..8C1E261C | **Levée** : romaji → kana (8C1E1B68), début de conversion (8C1E1D04), segments (redimension, suivant, ajout), candidats (itérateur, recherche), validation (8C1E2A2C), touches de conversion et de kana dans la table 8C336CF8 |
| 8C1CD0E4 (`TShopItemListWindow`, 9 appelants) | **Levée** : après un achat, les 9 appelants appellent `shop_*_mark_sold` si la fonction rend 1 → `shop_item_is_single_stock` (unités 1/3, outils 3/2 et 3/9..0xB, armes précises) |
| Crochets vides de `TLoadCtrl_create_for_mode` / `_finish_for_mode` et de `TWindowSubStatusDisp_refresh_page` | Nommés comme crochets vides (`*_hook_stub`, `*_hook2/3_stub`, `refresh_page3/4/5_stub`) : leur rôle est d'être vides à un point précis |

#### Impasses (non nommées, à reprendre)

- **Entrées `LAB_` de la table de PanBARA 8C3226A0** : 8C15F1A4, 8C15F3D0, 8C15FB4C,
  8C15FB74, 8C15FE60, 8C15FE94, 8C160290, 8C1604B0, 8C1604D4, 8C1604D8, 8C160D04, 8C161200,
  8C161544, 8C161694 — pas de fonction dans `functions.csv`.
- **Deux aiguillages cachés** dans les pools 8C25B960..8C25BA34 (entre
  `cmode_build_stage_text_lettered` et 8C25BA38) : selon la séquence, ils appellent les
  variantes hors ligne / serveur / client (8C1595E8, 8C2089D4, 8C2092AC…). Non découpés.
- Rappels de tirs sans appelant (8C244E20, 8C245778, 8C2473F0, 8C248180, 8C24AF0C, 8C25CF6C,
  `TItemWpnRocketPunch_spawn_particles*`, `TItemWeapon_spawn_particles*`) : ils posent ou
  effacent un drapeau de l'arme (+0x234/+0x240/+0x280) ; le sens du drapeau manque.
- Dessins à nom propagé de l'écran de création de personnage (`TObjCMSprCharSelBG_*`,
  8C1960AC, 8C1961EC, 8C19688C, 8C19692C, 8C196B8C) et des démos de Dark Falz (`TObjDFDemo1/4/5_draw*`) :
  noms actuels justes mais peu précis ; pas de meilleur nom sûr.
- Classes anonymes (vt8C282280, vt8C2822B4, vt8C288B6C, unité 8C26BB00) : fonctions de création
  et rappels laissés à US4.
- Bataille : 8C24D254, 8C24D2AC, 8C24D7A8, 8C24FC54, 8C25009C ; Dark Falz forme 1 : 8C1B46CC,
  8C1B49D8, 8C1B4E78, 8C1B53A8, 8C1AE8DC ; Type3 8C1B8C44 : corps longs, rôle exact non établi.
- 8C1F30F8, 8C1F3168, 8C1F31C8 : treillis de scores du dictionnaire de conversion juste avant
  l'îlot 8C1F3262 (SHC) ; laissés à l'US5 (voir Corrections).
- Petits accesseurs sans sens établi : 8C1C16F8/8C1C1704 (+0x94/+0x98 de `TObjCityAirCar_Car`),
  8C1EE3C4, 8C22B2EC, 8C2444A4, 8C269A84, 8C189AC8, 8C18D344, 8C21E0BC, 8C21E130.

#### Corrections proposées hors de mon fichier

- **`symbols/function-names.csv` n'a pas les noms de la phase 11** (ex. 8C160364
  `TObjEnePanBARA_state_dying` est dans `analysis-names.csv` mais `FUN_8c160364` dans
  `function-names.csv` et l'export). À régénérer à la fusion ; mes notes citent parfois les
  anciens noms de l'export.
- **Découpage** (`function-bounds.csv`) : créer des fonctions aux entrées `LAB_` de la table
  8C3226A0 (liste ci-dessus) et aux deux aiguillages de 8C25B960..8C25BA34.
- **Îlot `access_ppp_tcp` (8C1F3262–8C206350)** : il contient aussi le dictionnaire de conversion
  kana-kanji (8C1F5820..8C1F5A5A, appelés par `ime_*`) ; 8C1F30F8..8C1F31C8, juste avant le
  début annoncé, semblent en faire partie. Borne et libellé à revoir (US5).
- `TObjCityDoor_Lobby_editor_apply_params` (8C1C2C30) appelle le dessin de la porte
  (`TObjCityDoor_Lobby_draw_door`) : le nom de 8C1C2C30 (slot de rendu ?) est à vérifier.
- `ime_history_*` (8C1E20E4..8C1E2334, `analysis-names.csv`, spéculatifs) : ils gèrent la liste
  des segments de conversion (+0xA4/+0xA8), pas un historique ; un renommage `ime_segment_*`
  serait plus juste.
- 8C1E921C et 8C265F98 ont le même corps (rendent DAT_8C42C810 en séquence 0x10) : une note de
  rôle commune serait utile quand DAT_8C42C810 sera établi.

#### Hypothèses fragiles

1. Les 62 `speculative`, en particulier `TBoss4Zako_state_approach`, `TBoss4Uro_state_drop`,
   `TBoss4Bishi_state_fly` (ordre des tables 8C3337E8 et 8C333870 lu par entrées, pas par appel),
   `TObjDFHorming_state_home`, `TObjDFHorming_check_relock_hard`, `lobby_ball_*`.
2. `TObjEnePanBARA_update_rush_recover` : sens de jeu déduit de la transition vers 10.
3. `TWindowDD_handle_list_N` : le nom garde l'identifiant de liste faute d'en connaître le
   contenu.
4. `ime_resize_segment_left/right` : lequel allonge et lequel raccourcit n'est pas tranché.
5. `TBoss4Type1_pick_next_slot_and_kind`, `TBoss4Type1_send_action_choice` : codes d'action
   et seuils lus, sens de jeu non établi.
6. `char_options_get_bits_13_15`, `char_file_flag2_set`, `char_file_get_challenge_value_11dc` :
   le nom décrit l'accès, pas la donnée.
7. `system_restore_bios_vectors_disabled` (8C21A4C0) : rôle lu dans l'assembleur ; jamais exécuté.

#### Globales et champs candidats

- 8C4EB5F0 / 8C5154FC / 8C515504 : session de comptoir active (hors ligne / meneur / client).
- 8C4ECE60 (9 × 12 octets) : aides de boutons de la création de personnage {masquée; alpha; …}.
- 8C528500 : drapeaux du module `TObjCHTimeWin` (bits 1 et 2).
- 8C52A6C0 : instance de `TPlayerSonar`.
- 8C4F3340 (64 × 12) : points du TENCHU de Dark Falz.
- 8C4F25E0[4] / 8C4F25F0 / 8C4F25F4 / 8C4F25F8 / 8C4F2D78 / 8C4F2D7C : copies compilées du modèle
  d'effet de Dark Falz, texlist, modèle, instances (5 flottants), nombre, copie courante.
- 8C515CE0 : langue du word select ; 8C515CFC : mot de contexte reçu en 6x74 (0x57..0xB7).
- 8C516440 / 8C516444 / 8C516450 : compteur de nœuds et points des mains capturés.
- 8C52A7A0 / 8C52A7A8 : numéro de série et clé d'accès (8 caractères).
- 8C51D908..8C51D91C / 8C51D940 : compteurs d'erreurs et code d'erreur du pilote série de debug.
- 8C4F2580 : emplacements de modèles de De Rol Le (2 × 0x18).
- `TBoss3VoloptP02` +0x4C8/+0x4D0 : PV et PV max des 4 parties ; +0x4DC/+0x4E0 : angle et rayon
  de la spirale ; +0x3B6 : cycles de la phase 12.
- `TObjEnePanBARA` +0x3E4 : vecteur de ruée ; +0x3CC : vitesse ; +0x3F4 : distance restante.
- `TWindowKeyBoardBase` +0x68 bit 4 : conversion en cours ; +0xA4/+0xA8/+0xAC : segments ;
  +0xB0/+0xB4 : candidat courant et nombre ; +0xB8 : capacité restante.
- `TWindowDD` +0x68/+0x6C/+0x70 : sélecteur (verrou, minimum, valeur 0..2).

#### Patterns versés dans docs/45

- **P1.9 (nouveau)** « Assembleur à la main dans le cœur : `ocbp`, `clrt ; bf` » : 8C21A4C0,
  comparaison remplacée par `clrt`, boucle `dt`, purge `ocbp`. **Observé** ; **essai** `DIFF`
  (la source C équivalente donne `cmp/eq`, `extu.b` et aucune `ocbp`). Ligne ajoutée dans
  l'index rapide. Le bilan chiffré du guide n'est pas recompté.

#### Auto-contrôle graine 2026

`random.seed(2026)` puis `random.sample(lignes, 20)` sur `names.csv` (517 lignes), relues contre
l'export et l'image.

| Adresse | Nom | Verdict |
|---|---|---|
| 8C1B8884 | `TBoss4Type3_update_particle_positions` | ✔ |
| 8C220D38 | `TAdEndPlayer_setup_camera` | ✔ |
| 8C28D5C4 | `sinit_chara_making_menu_handlers` | ✔ (8C098750 → TObjCMAssignMenu_create…) |
| 8C1B0030 | `TCineCtrl_update_open` | ✔ (spéculatif) |
| 8C1F2B7C | `TItemMagSub_draw_current_pass` | ✔ |
| 8C256F80 | `TODoorVS2Door01_should_draw` | ✔ |
| 8C26B268 | `hack_check_memory_signatures` → **`hack_check_vmu_cheat_files`** | **nom corrigé** : la fonction décode 4 noms de fichiers et les cherche sur les VMU (`vmu_find_drive_with_file`) ; passe `probable` |
| 8C25FA90 | `TItemWpnUnknownRod_set_class_info` | ✔ |
| 8C210C28 | `word_select_is_number_range_a` | ✔ |
| 8C151AB8 | `TBoss3VoloptMonitor_edit_mode_stub` | ✔ |
| 8C1A6D6C | `symbol_chat_parts_set_get_part_c` | ✔ |
| 8C1B3A04 | `darkfalz_tenchu_strike` | ✔ ; **note corrigée** (frappe à moins de 25 d'un des 64 points) |
| 8C21B064 | `TObjDFEnding_draw_player` | ✔ |
| 8C1AD5BC | `darkfalz_draw_effect_instances` | ✔ |
| 8C262D70 | `TOAttackableCol_update_targetable` | ✔ (spéculatif) |
| 8C159A50 | `THunterGuildSeqOffline_open_quest_list` | ✔ |
| 8C21F5C8 | `end_player_equip_if_flagged` | ✔ |
| 8C1E925C | `TObjWarpBoss_get_local_player_in_range` | ✔ |
| 8C2508BC | `quest_random_enemy_apply_definition` | ✔ |
| 8C214204 | `TWindowDD_handle_list_3` | ✔ ; **note corrigée** (suite choisie selon la langue DAT_8C515CE0, pas selon le mot) |

**17/20** conformes sans retouche, **1 nom corrigé**, **2 notes corrigées** avant la remise ;
0 nom faux restant dans l'échantillon. Ce contrôle ne remplace pas une relecture indépendante.
