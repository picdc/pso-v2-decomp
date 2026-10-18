# 58 — Noms par lecture du code, lecteurs M et N (phase 13)

_2026-10-18. Suite de [53](53-analysis-names-7.md)._

## Résultat : le réservoir est épuisé

| Lecteur | Plage | Noms | `probable` | `speculative` | Candidats au départ |
|---|---|---|---|---|---|
| M | < 8C150000 | 461 | 329 | 132 | 461 (il en reste 0) |
| N | ≥ 8C150000 (hors SDK, hors îlots) | 254 | 197 | 57 | 297 (il en reste 57, presque tous des noms propagés déjà justes) |
| **Total** | | **715** | 526 | 189 | |

L'objectif de 500 noms par lecteur est **manqué faute de candidats**. Avec les règles de la
lecture (pas de nom `pso-gc` ou `certain`, pas de `Classe_vNN`, hors îlots tiers), il ne reste
presque plus de fonction du jeu à nommer. Ce qui reste :

- environ 820 `FUN_` dans les îlots compilés par SHC (PPP/TCP d'ACCESS, Dricas, `shc_misc`) ;
- les noms structurels `Classe_vNN` (≈ 300), qui relèvent des slots ([42], [55]) ;
- les noms `speculative`, appliqués seulement en commentaire.

`symbols/analysis-names.csv` passe de 6 414 à 7 129 lignes.

## Corrections faites à la fusion (agent principal)

- Collisions M ∪ N ∪ existant ∪ `functions.csv` : 0.
- 8C1E20E4..8C1E2334 `ime_history_*` → `ime_segment_fits`, `_store`, `_insert`, `_remove` (lecteurs
  L et N : segments de conversion kana-kanji, pas un historique).
- Îlot `shc_misc` découpé dans `symbols/source-layout.csv` : 8C23CA08..8C23E32F est du code mwshc
  du jeu (mémoire flash, N).
- Correction de la phase 12 infirmée par M : `TItemWpnUnknownClaw_draw_parts` dessine bien l'arme
  au nœud 49 (`weapon_draw_at_owner_node(…, 49)`), ce n'est pas un son ; le nom est juste.

## Relecture indépendante (agent principal)

Graine 11, 8 noms par lecteur relus sur les notes : **M 8/8, N 8/8**.

## Notes des lecteurs

### Lecteur M (< 8C150000)

##### Phase 13, US2 : lecteur M (fonctions du jeu sous 8C150000)

_2026-10-18. Suite du lecteur K ([53](../../docs/53-analysis-names-7.md)). Le lecteur N couvre
≥ 8C150000._

###### Résultat

- **461 noms de rôle nouveaux** dans `build/p13-us2/names.csv`, au format de
  `symbols/analysis-names.csv` (provenance `analysis`), triés par adresse.
- Confiance : **329 `probable`**, **132 `speculative`**.
- **Objectif de 500 non atteint : le réservoir est épuisé.** Les candidats de la plage
  (8C010000..8C14FFFF, hors `sdk-matches.csv`, hors îlot `range:` 8C12B388-8C1307FE, hors
  `analysis-names.csv`, `sdk-analysis-names.csv` et `method-names.csv`, sans nom `pso-gc` ni
  `certain`, nom faible : `FUN_`, `thunk_FUN_`, propagé, `_wrap` non certain, suffixe `_8Cxxxxxx`)
  étaient **457** au départ, plus 4 `thunk_FUN_`. Il en reste **0**. Les 128 noms `Classe_vNN` de
  la plage ne sont pas des candidats : `tools/name_functions.py` les protège (`STRUCTURAL`), un nom
  d'analyse y serait ignoré.
- Ce qu'ils remplacent : 371 `FUN_` ; 31 `ctor-caller` à suffixe d'adresse
  (`TParticleCtrl_create_8C…`, `TTec*_create_8C…`, `TDeadSpot_create_8C…`…) ; 26
  `propagation:sdk-draw` ; 19 `propagation:update-state` ; 4 `thunk_FUN_` ; 3
  `propagation:spawn` ; 2 `propagation:send` ; 2 `callgraph` (`_wrap`) ; 2
  `propagation:ctor-init` ; 1 `data-ref`.
- Aucun nom `Classe_vNN` ni préfixe `vt8C…` produit. Les fonctions de la classe anonyme
  vt8C272D20 portent le préfixe de rôle `pack_enemy_` (voir Corrections).
- Contrôles (outil `add.py`, scratchpad) : identificateurs valides ; 0 doublon ; 0 collision de
  nom avec `function-names.csv`, `functions.csv`, `analysis-names.csv`, `sdk-analysis-names.csv`,
  `method-names.csv` et `build/p13-us3/names.csv` (lecteur N, état de 08:09) ; 0 adresse commune
  avec le lecteur N ; 0 adresse verrouillée ; 0 virgule, `|` ou guillemet dans les notes.
- Règle des classes : pour chaque nom `Classe_méthode`, les déplacements lus ou écrits ont été
  comparés à la taille de la classe dans `symbols/types/classes.h` (TBoss3VoloptCore 0x3F0 :
  +0x3E0 / +0x3E4 ; TObjEneSlimeTailAttack 0x3E8 : +0x3B8..+0x3E4 ; TObjEnemyCustom 0x3A8 :
  phase 5 jusqu'à +0x398 ; TObjEneRe4Bit 0x42C : +0x420 ; TWindowLockOn 0x7C : +0x78…). Aucun
  champ hors de la classe nommée.

###### Méthode

- Outils du lecteur L repris et réindexés (scratchpad `m/`, non versionné) : `idx.py`, `rank.py`
  (plage 8C010000..8C150000 et îlot de la libc), `dump.py`, `v.py`, `xr.py`, `add.py`. Nouveaux :
  `cl.py` (constantes du literal pool et appelées de la fonction, lues au désassemblage), `tr.py`
  (arguments immédiats r5..r7 au `jsr` : phases demandées à `TObjEnemy_set_phase`, `ai_state`,
  identifiants de SE et de particules), `slot.py` (fonction d'un déplacement de vtable), `sm.py`
  (résumé d'un gestionnaire d'état).
- Tables lues dans `baserom.bin` et dans le dump RAM `../pso-solo-enhancement/dumps/pso-ram.bin`
  (tables remplies par les `__sinit`) : états de TObjEneSlimeOne (8C315E94) et de TObjEnePanarms
  (8C31C4A0), scripts d'actions du Dragon (8C308790 / 8C3087D0 / 8C308820 / 8C308858), comptoirs
  (8C3176C0), évaluateurs de pistes de motion (8C3119F0), tables d'états de TObjDoor, de
  TObjCMMainMenu, de TObjAfsLoad et de TObjCMLoadAfsTextureReq.
- Noms de preuve repris de `tests/mwshc` quand ils étaient sémantiques (`text_system_init_no_font`,
  `TKomorebi_release_assets`, `screen_fade_get_state`).
- Trois essais `tools/mwshc.sh` (scratchpad `m/essai/`) : P6.10 et P7.15 (voir Patterns).
- Aucun script Ghidra n'a tourné (copie `build/ghidra-p13-2` inutilisée).

###### Familles

| Famille | Noms | Indices principaux |
|---|---:|---|
| Boss : Dragon, De Rol Le, tunnel, tentacules, Vol Opt (cœur et piliers P01) | ~110 | scripts d'actions (codes = phases), paliers de PV, pilote à la manette, couloirs du tunnel, mot de contrôle 8C4EB100, anneau hexagonal du cœur |
| Ennemis : loup, Canadine, Sinow, Berura, Bringer, NanoDrago, BalClaw, Dubchik, SlimeOne, Panarms, Sorcerer / Bit, Lily, Monest, Gunner, base des meutes | ~130 | `tr.py` (phases demandées), motions, SE, tables d'états du dump |
| Déplacement des ennemis (sondes de mur, glissement, sol) | 21 | `enemy_compute_step_*`, `enemy_move_*`, `enemy_turn_and_move_*`, compteurs +0x39C / +0x3A0 |
| Particules (`TParticleCtrl_spawn_*`), points morts (`TDeadSpot_create_*`), techniques (`TTec*_create_cast`) | ~36 | arguments des ctors relus au désassemblage (mode +0x34, délai, compte, rotation, drapeaux, rayon) |
| Caméra (joueur, manette, éditeur, contrôleur) | ~27 | champs de TCameraCtrl / TCameraModePlayer / TCameraEditor |
| Fenêtres, HUD, verrouillage, curseur | ~25 | rappels `TWindowLockOn` +0x78, bulles `TWindowFukidasi`, palette |
| Création de personnage, chargements | ~16 | tables d'états, jetons de lecture AFS |
| Joueur, PNJ, réseau, son, comptoirs, objets, divers | ~95 | `player_set_phase` (+0x310 = 1 << phase), 6x22, sous-commandes 6x43..6x45, voie de SE 0x800 |

###### Impasses levées

- **8C0262A0 / 8C028C8C** (K) : l'octet +1 de la page de palette dit si l'emplacement 0 agit sur
  la cible verrouillée (`player_handle_palette_buttons`) ; 8C0262A0 =
  `player_lock_target_uses_slot0` (lock_on +0x3B8), 8C028C8C =
  `action_palette_page_slot0_uses_target`.
- **8C02A930** (K) : `player_flags` 0x400000 est posé par `sub6x22_handler` (cacher le joueur) et
  `sub6x21_handler`, effacé par `sub6x23_handler` : `player_is_hidden_by_6x22`.
- **Cœur de Vol Opt** (K) : la phase 10 est le **trajet sur l'anneau hexagonal**
  (`TBoss3VoloptCore_state_travel_ring` ; rayon 128 / 134 sur njCos de l'écart au secteur
  0x2AAA) après un délai +0x3E0 ; 8C13C244 = `volopt_core_request_travel(délai)`, 8C13BF30 =
  `volopt_core_damage_on_monitor_loss` (slot +0x68 du cœur). Phases 7 et 9 nommées (entrée sur
  l'anneau, face au centre) ; la phase 5 reste spéculative.
- **8C0D24AC / 8C0D24EC** (K) : bascule des paramètres de combat de Berura autour du coup de
  poing (`TObjEneRe7BeruraPunch_hit_check`) : 2e entrées des tables (poing) puis 1res (corps).
- **Évaluateurs de pistes 8C3119F0** (K) : vec3 (entrée 0), vec2 avec Z = 0 (2), trois angles
  (3..5), un angle (6..8), interpolation par le plus court chemin sur 16 bits.
- **Mot 8C4EB100 de De Rol Le** (K) : c'est le mot de contrôle du **tunnel** lu par
  `TObjBoss2Tunnel_run_task` : 0x1000 / 0x2000 rotation (-1 / +1), 0x200 arrêt du défilement,
  0x400 séquence d'éclairs, 0x800 séquence sombre, 1 / 2 / 4 états des lumières.
- **Phases** (K) : Dragon (toutes nommées : marche, décollage, vol, atterrissage, recul, passages
  sous terre avec la bosse, pilote à la manette 0x17..0x1C, intro 0x1D) ; De Rol Le (couloirs
  3..0xE, mines, débris du plafond, coups de tentacules, rotation du tunnel) ; loup 2, 4..10,
  0xC..0xE (dont 0xE = effet du hurlement du chef sur sa meute) ; Sinow 3..9, 0xB ; Berura 3, 4,
  6, 8 ; Canadine 3..5, 7, 8, 0xD..0xE, 0x11 ; NanoDrago 9, 0xB, 0xC ; BalClaw corps 9, 0xB, 0xC
  et pince 9, 0xB, 0xC ; Lily 5, 7 ; Dubchik 9 ; Bringer 2, 4 ; piliers P01 2, 4, 9.
- **Collisions 8C052EB8 / 8C052F94 / 8C053E34 / 8C053E74 / 8C05A8E0..8C05B33C** (K) : bibliothèque
  de déplacement des ennemis (pas avec arrêt / glissement / avance jusqu'au mur ; sol par le slot
  19 ou le slot 107) et formes Ninja (sphère, boîte) de `collision_sphere_list_test`.
- **TRaderMapCore_update / 8C102F24** (K) : nommées (spéculatives) ; 8C0D9608 et 8C10F8C4 ont un
  début correct dans l'export et sont nommées.
- **Colonnes des tables** citées par K : SlimeOne (8C0F9308, 8C0F9550, 8C0F9894, 8C0FA5E0,
  8C0FAC78, 8C0FAD60), Panarms (8C11BF68, 8C11C1A8, 8C11C3D4, 8C11C978, 8C11CC2C, 8C11CE98,
  8C11D8B8), comptoirs (8C106410, 8C10B3E0.., 8C11282C, 8C112838).

###### Impasses

- Sens des états 1 et 5 des tentacules de De Rol Le (`TBoss2Tentacle_request_state1/5`) et de
  l'état 4 testé avant un coup.
- Phases sans indice décisif, nommées en `speculative` : cœur de Vol Opt 5 (`_state_motion4`),
  De Rol Le 0, 2, 0x1A, 0x1C..0x1E, 0x20, Dragon 1, 5, 6, 8, 0xE, 0xF, 0x16, Sinow 3, 5..9, 0xB,
  base des meutes (vt8C272D20) 0..2, 5, 7, 8.
- `cm_part_index_check_stub` (8C13F838) : vérification vide (P7.15), le sens de la borne 4 / 12
  reste à établir.
- `shop_free_wrap` (8C10573C) : enveloppe de 6 octets sans appelant, place seule connue.
- Bits de +0x1B8 autres que 1 et 2, bit 0x100 de `TObjEneRe4Bit` +0x3E8.

###### Corrections proposées hors de mon fichier

- **US1 phase 12, `TItemWpnUnknownClaw_draw_parts` (8C25F564)** : la correction « son 49 » est
  **fausse**. L'appel terminal `jmp` vise 8C075A8C = `weapon_draw_at_owner_node` (r4 = l'arme, r5 =
  porteur +0x13C, r6 = 49) : la fonction dessine l'arme au **nœud 49** du porteur. Le nom actuel
  est juste ; seule la ligne de [52](../../docs/52-units-5.md) §7 est à corriger.
- **US1, `qop_A3_clr_qt_failure` (8C16F3B0)** : confirmé, `mov #-1,r0 ; mov.l r0,@r1` sur
  8C4EB5E0 ; -1 est la valeur « pas d'échec » (lue par 8C159840). Le nom reste juste ; la note de
  `globals.csv` le dit déjà.
- **US1, 8C0C5064** : confirmé et nommé `screen_fade_get_state` (nom de la preuve).
- **Classe anonyme vt8C272D20** : base commune de `TObjEneShark`, `TObjEneBeast` et
  `TObjEneDimedian` (leurs ctors appellent `vt8C272D20_ctor`), avec l'arbre de meute
  (`enemy_pack_tree_*`) ; nom de classe à donner par l'US4 (proposition : `TObjEnePackBase`).
  Mes noms `pack_enemy_*` suivront le renommage.
- **vt8C273A2C** : objets déclencheurs de quête (`TOMonumentAncient01`, `TOCapsuleAncient01`,
  `TOComputerMachine01`) ; +0x10C (choix de script 100..999) et +0x110 (étiquette de
  `TQuestThread`).
- **8C04A718** (`TObjAction_receive_player_attack_tail`) : bloc sans prologue atteint par `jmp`
  depuis `TObjAction_receive_player_attack` (début ajouté par `bounds-fix`) ; à rattacher à la
  fonction parente (US3) plutôt qu'à garder comme fonction.
- **Notes existantes** qui citent les anciens noms `TParticleCtrl_create_8C0A7B4C`,
  `TParticleCtrl_create_8C0A7AE0`, `TParticleCtrl_create_8C0A8024`… : l'adresse entre
  parenthèses reste valable ; les nouveaux noms sont `TParticleCtrl_spawn_once_flags`,
  `_spawn_once`, `_spawn_counted`…
- `vt8C271578` / `vt8C27156C` (sous-objet à vptr en +0x24 de `TPlyItem` et `TTecLuker`) ne sont pas
  dans `vtables.csv` ; leurs destructeurs (8C0B43A0, 8C0B4458) sont nommés `inventory_base_dtor`
  / `inventory_items_dtor` (spéculatifs, cohérents avec `ply_item_inventory_dtor` du lecteur N).

###### Hypothèses fragiles

- Les 132 lignes `speculative`, en particulier les phases de boss et d'ennemis nommées sur la
  seule forme (motions, SE, transitions).
- `TObjEneBm5Wolf_state_receive_howl_buff` : le loup appelle son propre slot 25
  (`receive_attack`) avec pour attaquant le chef (+0x3FC) et les types 0xC / 0xB ; l'effet de
  soutien est déduit de la structure de meute.
- `TObjEneRe2Flower_is_nar_lily` et `TObjEneDarkGunCenter_rotate_death_gunner` s'appuient sur les
  indices de drop (0xD / 0xE ; 0x22 / 0x23) lus comme Poison / Nar Lily et Dark / Death Gunner.
- `TDeadSpot_create_type1/2_*` : « type » et « rayon » décrivent les arguments, pas l'effet.
- `TBoss1Dragon_state_take_off` / `_fly` / `_land` : ordre des scripts et motions 0xF / 0x10 /
  0x11 ; aucune chaîne ne le confirme.

###### Globales et champs candidats

- 8C4EB100 : mot de contrôle du tunnel de De Rol Le (voir Impasses levées).
- 8C4E8684 : état de rendu des ennemis (1 par défaut ; 0 pendant la scène d'un photon blast).
- 8C4E8640 / 8C4E8780 / 8C4E8CC0 / 8C4E8CE0 / 8C4EBC28 / 8C4EC740 : comptoir actif (armes,
  centre médical, protections, objets, consigne, jugement).
- 8C4792FC : demande de panoramique écran pour le prochain SE (bit 0x800 de la voie).
- 8C480E64 : fermeture de la fenêtre de numérotation (`TAdDialing`).
- 8C31EB28 : id de Vol Opt phase 2 ; 8C31EB38 : id du cœur ; 8C4EB1EC : moniteurs détruits.
- 8C4EA95C : lectures AFS de textures en cours (3 au plus).
- 8C47A888 : nombre d'entrées du descripteur d'éclairs (0 à la libération).
- `TObjAction` +0x1B8 : bit 1 coup direct (`roll_hit`), bit 2 coup à distance
  (`roll_hit_from_point`).
- `TObjPlayer` +0x310 : 1 << phase (`player_set_phase`) ; `player_flags` 0x400000 : caché par
  6x22.
- Ennemis : +0x398 rayon de sonde ; +0x39C compteur de murs ; +0x3A0 compteur d'échecs de sol ;
  +0x3A4 sonde active ; +0x170 normale du sol ; `game_flags` 0x100000 cible proche (meutes).
- `TObjEneBm5Wolf` +0x3FC : id du chef ; +0x424 bit 1 : hurlement reçu.
- `TObjEneRe4Bit` +0x420 : état de mort (3) ; +0x3E8 bit 2 fin d'incantation, 0x2000 image sautée.
- `TBoss1Dragon` +0x404 : en vol ; +0x69C / +0x69E : paliers de PV (10 % / moitié).
- `TBoss2Tentacle` +0x20 état courant ; +0x24 état demandé.
- `TObjBoss1MokoHill_SoloM` +0x20 bosse active ; +0x40 traînée courte.
- `TObjCMMainMenu` +0x30 état ; +0x38 délai.

###### Patterns versés dans docs/45

- **P6.10 (nouveau)** : bits d'un `float` relus comme entier et l'inverse, par une `union`
  locale (passage par la pile ; la conversion par pointeur diffère pour float → entier). **Essai**
  à l'octet (8C0C56E4 / 8C0C56F0). Ligne d'index ajoutée.
- **P7.15 (nouveau)** : garde finale sans effet (`if (i < 0 || i >= lim) return;` en dernière
  instruction) : mwshc garde les comparaisons, aucune écriture de r0. **Essai** à l'octet
  (8C13F838) ; trois variantes compilées. Ligne d'index ajoutée.
- Le bilan chiffré du guide n'est pas recompté (d'autres agents l'éditent).

###### Auto-contrôle graine 2026

`random.seed(2026)` puis `random.sample(lignes, 20)` sur les lignes de données de `names.csv`,
relues contre l'export, le désassemblage et les constantes.

| # | Adresse | Nom | Verdict |
|---|---|---|---|
| 1 | 8C0641F0 | TObjEneBm5Wolf_state_zigzag | conforme (spéculatif) |
| 2 | 8C0A7274 | camera_manual_button_held | conforme |
| 3 | 8C0D690C | TObjEneMe3Shinowa_state_choose_action | conforme (spéculatif) |
| 4 | 8C0D8D74 | TObjEneMe3ShinowaMirage_clear_mirage_flag | conforme |
| 5 | 8C1084D4 | TDeadSpot_create_type2_small | conforme (type 2 ; 2.5) |
| 6 | 8C14820C | TBoss2DeRolLe_state_ram_tunnel | conforme (spéculatif) |
| 7 | 8C061F18 | TObjEneBm5Wolf_state_wait | conforme |
| 8 | 8C14BBD8 | boss2_tunnel_request_flash_sequence | conforme (spéculatif) |
| 9 | 8C082DA0 | TObjDoor_animate_opening | conforme |
| 10 | 8C14BC58 | boss2_tunnel_request_stop_scroll | conforme (spéculatif) |
| 11 | 8C0FA5E0 | TObjEneSlimeOne_enter_tail_attack | conforme |
| 12 | 8C0FDC68 | TOMine_spawn_burst_particles | conforme (slots +0x190 / +0x178) |
| 13 | 8C0E4B30 | pack_enemy_state_flee | conforme |
| 14 | 8C0C5064 | screen_fade_get_state | conforme |
| 15 | 8C13BF94 | TBoss3VoloptCore_state_travel_ring | conforme |
| 16 | 8C0E90FC | TObjDubParts_is_state3 | conforme (spéculatif) |
| 17 | 8C0E381C | TWindowSimpleStatus_draw_frame | conforme (spéculatif) |
| 18 | 8C144DF0 | TBoss2DeRolLe_swim_turn_step → **`TBoss2DeRolLe_swim_sink_step`** | **nom et note corrigés** : les constantes du pool sont 0.1, -4.0 et 30.0 (vitesse +0x6B4 qui descend jusqu'à -4.0), pas « 512 » ; le voisin 8C144D1C est renommé `_swim_slow_down_step` |
| 19 | 8C11C978 | TObjEnePanarms_enter_dying | conforme |
| 20 | 8C13B8C8 | volopt_core_sector_slot | conforme (spéculatif) |

Résultat : **19 / 20 conformes**, 1 nom et sa note corrigés avant la remise (et le nom du voisin
qu'il citait). Ce contrôle ne remplace pas une relecture indépendante.

### Lecteur N (≥ 8C150000)

##### Lecteur N (phase 13, US2) — fonctions ≥ 8C150000 nommées par lecture du code

_2026-10-18. Plage : fonctions du jeu d'adresse ≥ 8C150000 (`game_text` jusqu'à 8C26C140 et
`sinit_text` 8C28D390–8C28FB30), hors SDK (`sdk-matches.csv`), hors îlots `range:` de
`source-layout.csv` (sauf la partie mwshc de l'îlot `shc_misc`, voir Impasses levées), hors noms
`certain` ou `pso-gc`, hors lignes de `analysis-names.csv` et `sdk-analysis-names.csv`. Le lecteur M
couvre < 8C150000. Suite du lecteur L ([53](../../docs/53-analysis-names-7.md))._

###### Résultat

- `build/p13-us3/names.csv` : **254 noms**, tous `analysis`. **197 `probable`**, **57
  `speculative`**. Trié par adresse, au format de `symbols/analysis-names.csv`. Notes sans virgule,
  sans `|` ni guillemet (`;` sépare).
- **Objectif de 500 non atteint, et inatteignable dans cette plage** : au départ il n'y avait que
  **297 candidats faibles** hors îlots (FUN_, `thunk_FUN_`, `caseD_`, propagés faibles, `_wrap`
  non certains). Le reste des FUN_ ≥ 8C150000 (819) est dans les îlots SHC tiers
  (PPP/TCP d'ACCESS 431, Dricas 282, `shc_misc` 104, runtime 3) ; les `Classe_vNN` (173) et les
  `vt8C…_ctor/_dtor` sont protégés (méthodes, `class-hierarchy.csv`) et ne passent pas par
  `analysis-names.csv`. Il reste **57 candidats** non renommés, presque tous des noms propagés
  déjà justes (`*_draw_texture`, `*_update`, `*_init`).
- Noms remplacés : **214 `FUN_`** ; 16 `propagation:sdk-draw` ; 8 `propagation:update-state` ;
  8 `propagation:spawn` ; 3 `thunk_FUN_` ; 2 `caseD_` ; 2 `callgraph` (`*_wrap`) ;
  1 `propagation:release`.
- Aucun nom `Classe_vNN` ni préfixe `vt8C…` produit ; aucun nom `pso-gc` ou `certain` touché.
- Contrôles finaux (script `add.py` du scratchpad, puis vérification séparée) : identificateurs C
  valides ; 0 doublon ; 0 collision de nom avec `function-names.csv`, `functions.csv`,
  `analysis-names.csv`, `sdk-analysis-names.csv`, `method-names.csv` ; 0 adresse déjà dans
  `analysis-names.csv` ; 0 adresse < 8C150000 ; **0 nom et 0 adresse communs avec
  `build/p13-us2/names.csv`** (lecteur M, 208 lignes à 08:xx).

###### Méthode

Méthode des docs 25 à 53. Outils du lecteur L repris dans le scratchpad (`n/`, non versionnés)
et réindexés sur l'export courant : `idx.py`, `rank.py` (candidats faibles, étendu à
`thunk_FUN_` et `caseD_`), `dump.py`, `v.py`, `xr.py` (mots de l'image égaux à l'adresse),
`words.py` (tables de l'image ou du dump RAM avec noms), `ntab.py` (tables d'états nommées
P4.23), `isl.py` (indices SHC / mwshc par fonction : alignement, `bsr`, `mov.w @(disp,pc)`,
`tst #imm`), `add.py` (validation et fusion des lots `b/NN.txt`).

- Tables lues dans `baserom.bin` et le dump RAM : états de `TObjEnePanBARA` (8C3226A0) ; états
  nommés de `TBoss4Type1/2/3` (8C332314, 8C331D20, 8C333180) et `TBoss4DarkFalz` (8C332B50) ;
  sbires Zako (8C333778) et Bishi (8C33386C) ; comptoirs (8C3176C0) ; interprète de scripts
  d'événement (8C3255A0) ; touches du clavier (8C336CF8) ; écran de démarrage (8C3349F0) ;
  `__sinit_table` (8C28FB30) ; création d'objets (8C322D30/8C322D40) ; aide des objets (8C335C00).
- Sources prouvées relues pour les noms : `TSetEvtDestroy.cpp`, `TItemEffLandHit.cpp`,
  `vt8C27EFD0.cpp`, `unit_8C26BB00.cpp`, `TWindowDuelResult.cpp`.
- Un essai `tools/mw_compare.py` : `MATCH` 3/3 sur les accesseurs de l'enregistrement de la
  mémoire flash (8C23D5E0, 8C23D600, 8C23D640), versé en P8.16.
- **Aucun script Ghidra n'a tourné** (copie `build/ghidra-p13-3` inutilisée).

###### Familles

| Famille | Noms | Indices principaux |
|---|---:|---|
| Dark Falz (`TBoss4Type1/2/3_*`, `TBoss4DarkFalz_*`, `TBoss4Zako/Bishi_state_rise`) | 46 | colonnes entrée / décision du meneur / mise à jour des tables nommées (P4.23) ; crochets vides de décision ; thunks d'entrée vers `TBoss4DarkFalz_restore_hud` |
| Divers (inventaire, PNJ, caméra, fin du jeu, grille hexagonale, horloge de zone…) | 45 | voir les notes ligne à ligne |
| Fenêtres (`TWindow*`, `window_*`, `word_select_*`, clavier) | 30 | choix de menus (`*_apply_*_choice`), touches Origine / Fin, segments de conversion, curseur commun |
| Écrans d'accueil (`start_menu_*`, `password_entry_*`, `hw_register_screen_*`, `server_notice_screen_*`, `TAdIspSelect_*`, `serial_*`) | 24 | table d'états 8C3349F0 ; textes `language_text[0x1A/0x1B/0x22]` |
| Armes (`TItemWpn*`, `spread_gun_b_*`, `TItemAttacker_*`, `TItemEffLandHit_*`) | 23 | pointeurs `create_shot` / `create_hit_effect` / `create_effect` (+0x22C/+0x228/+0x230) ; rappels de `TItemTimer` qui réaffichent la pièce |
| Mémoire flash (`flash_reg_*`) | 20 | enregistrement de 0x20 octets en 8C345F78 à étiquettes `MT`/`S1`/`S2`/`N1`/`N2` ; partition 7 (`fmMngRead/Write`) |
| Challenge et bataille (`cmode_*`, `battle_*`, `TChallenge_*`, `TObjHotEyeLine_*`, `TDuelEffect*`) | 18 | sous-commande 0x7D ; drapeaux 8C346C0C/8C346C14/8C346C18 |
| Pan Arms (`TObjEnePanBARA_*`) | 15 | toutes les entrées `LAB_` de 8C3226A0 laissées par L |
| Comptoirs et quêtes | 10 | colonnes chargement / libération de 8C3176C0 ; `TQuestListOnline` 8C516460 |
| Scripts d'événement (`set_evt_*`, `evt_send_*`) | 8 | table {décodeur ; gestionnaire} 8C3255A0 |
| Création de personnage (`cm_*`, `TObjCMSprCharSelBG_*`) | 6 | afficheurs binaires animés, décors |
| Initialiseurs statiques (`sinit_*`) | 5 | entrées de `__sinit_table` |
| De Rol Le (`boss2_*`) | 4 | init / libération de zone (8C14223C, 8C14228C, 8C1438B4 : débuts absents) |

###### Impasses levées

| Impasse (doc 53) | Résolution |
|---|---|
| Tables des sbires Uro et Bishi 8C3337E8 / 8C333870 | **Levée.** La table de Bishi commence en **8C33386C** (triplet {0; -1; 8C1BD280}) ; Zako 8C333778 a 4 états, Uro 8C3337E8 3 états (follow / sink / drop, déjà nommés), Bishi 3 états. Les états 0 de Zako (8C1BBEE8) et Bishi (8C1BD280) sont la montée hors du sol (`+0x40` monte jusqu'à 6.0 puis état suivant) : `TBoss4Zako_state_rise`, `TBoss4Bishi_state_rise` |
| Entrées `LAB_` de PanBARA 8C3226A0 | **Levée** (14 noms) : entrées des états 0, 3, 4, 7, 8, 9, 11, 13, 14, 15 et mises à jour 2, 3, 4, 8. États 3 et 4 : rejoindre le porteur (`update_rejoin` puis `update_dock`, interpolation vers le point de côté +0x3A8 et l'angle +0x3B4) ; état 8 : mort inerte |
| Deux aiguillages cachés 8C25B960..8C25BA34 | **Levée** : ce sont les colonnes chargement / libération de l'entrée HUNTER GUILD de la table des comptoirs (`hunter_guild_entry_load` 8C25B9A8, `_release` 8C25B9F0) |
| 8C1C16F8 / 8C1C1704 (`TObjCityAirCar_Car`) | Nommés en spéculatif (`get_path_pos`, `get_speed`) |
| 8C22B2EC, 8C269A84, 8C21E0BC, 8C21E130 | `sin_board_texture_missing`, `guild_card_file_is_valid` (8C4EC620 = CRC du fichier de carte de guilde vérifié), `quest_info_online_get_number`, `quest_list_online_get_status` |
| 8C1E921C / 8C265F98 (même corps) | 8C42C810 = drapeau de liaison perdue ou d'erreur réseau (1 après `lobby_on_connection_lost` / `lobby_on_network_error` / `lobby_show_message_window`, 0 dans `TLobby_ctor/dtor`) : `TObjWarpBoss_online_link_error`, `TObjCityMainWarpChallenge_online_link_error` |
| Rappels de tirs (8C244E20, 8C245778, 8C2473F0, 8C248180, 8C24AF0C, 8C25CF6C) | Le drapeau +0x234/+0x240/+0x280 est mis à 0 au tir et commande l'affichage d'une pièce de l'arme (`equip_model` en mode 4 ou 1, bit 0x10 d'un nœud) : les rappels de `TItemTimer` le remettent à 1 (`*_reload_timer_callback`). RocketPunch efface un bit 2 : sens moins sûr (spéculatif) |
| `TItemWpnRocketPunch_spawn_particles*` et `TItemWeapon_spawn_particles*` | Ce sont les pointeurs `create_hit_effect` / `create_effect` posés par les constructeurs (RocketPunch, OnRocketPunch, SpreadGunB) |
| Îlot `shc_misc_8C23C698` | **Sa partie 8C23CA08..8C23E32F est du code mwshc du jeu** (aucun `bsr`, `mov.w @(disp,pc)`, `tst #imm` ni début ≡ 2 mod 4 ; essai `MATCH` P8.16) : 31 fonctions nommées (`TAdIspSelect_*`, écrans d'enregistrement, `flash_reg_*`, `lobby_player_tag_text`, `serial_*`) |

###### Impasses (non nommées, à reprendre)

- **Îlots SHC** (≈ 820 FUN_) : non traités, faute de temps et parce qu'ils sont du code tiers.
  Points d'entrée appelés par le jeu, utiles pour un prochain lecteur : API du dictionnaire de
  conversion kana-kanji 8C1F5820..8C1F5A96 (une commande par fonction : codes 0xF..0x28 vers le
  répartiteur 8C1F5C28 et ses `caseD_*` ; 0x13 = début de conversion (`ime_start_conversion`),
  0x15 = candidat suivant, 0x21/0x22 = longueur du segment, 0x23/0x24 = segment
  précédent/suivant, 0x25/0x26 = hiragana/katakana (F6/F7)) ; PPP (8C1FA4CC..8C1FAD4C appelés par
  `lan_network_configure`) ; ISP (8C23E580..8C23F3E4 appelés par `isp_config_load*`) ; Dricas
  (8C238552..8C2387B0 appelés par `dricas_ua_query`) ; dmcast (8C23C7A0..8C23C9EE).
- 8C1F30F8, 8C1F3168, 8C1F31C8 : code SHC (`bsr`) avant le début annoncé de l'îlot PPP ;
  treillis du dictionnaire (L). Non nommés.
- 8C1A42B8 (condition d'usage d'un objet dans `purpose_menu_add_item_actions` : armure, mag
  équipé, slot 31) ; 8C24286C (classe anonyme 8C284570 qui crée 8C28458C) ; 8C28DACC
  (`sinit` qui copie -50 de 8C3168A0 dans 8C4E5CD0, jamais lu) ; 8C23A114 (thunk SHC vers
  8C23C9EE) : rôle non établi.
- Noms propagés gardés (justes mais peu précis) : `TObjDFDemo1/4/5_draw*`,
  `TObjCMSprCharSelBG_draw_polygon*`, `TWindowKeyBoardSoft_draw_*`, `TWindowDD_WS_*_draw_texture`,
  `TWindowBase_draw_texture` (8C193188), `TLoadingCur_update`, `TObjMapCsn_init`,
  `TWindowShortCut_init`, `TODragonflyMachine01_update`, `TObjHexLine_update`, enveloppes `*_wrap`
  (`text_label_*_wrap`, `local_player_get_tp_and_max_wrap`, `is_offline_game_wrap`,
  `enemy_tint_proxy_init_wrap`, `set_events_free_all_wrap`).
- `TWindowDD_handle_list_N` (L) : le contenu des listes reste à lire dans les descripteurs
  8C341860 ; seul `word_select_list0_next_list` (8C211640) donne les listes suivantes de la liste 0.
- `lobby_ball_*` (L) : non revus.

###### Corrections proposées hors de mon fichier

- **`ime_history_*` (8C1E20E4..8C1E2334, `analysis-names.csv`)** : la proposition de L est
  **confirmée**. `ime_history_fits` mesure la place entre +0xA4 et +0xA8 ; `ime_history_store`
  écrit en +0xA8 deux enregistrements du même format que `ime_append_segment`
  ({longueur précédente ; longueur ; candidat ; texte}) puis recalcule +0xB8 = 0x50 − taille.
  Noms proposés : `ime_segment_fits`, `ime_segment_store`, `ime_segment_insert`,
  `ime_segment_remove`.
- **8C1C2C30 `TObjCityDoor_Lobby_editor_apply_params`** (`method-names.csv`, slot 9) : le corps
  appelle `TObjCityDoor_Lobby_draw_door` en ligne et `TObjCityDoor_Lobby_build_geometry` hors
  ligne (`is_offline_game`). C'est bien l'entrée +0x2C de la vtable 8C280E5C ; le rôle « éditeur »
  vient de la famille (TGroupSetEditor_draw). Pas de renommage proposé ; une note « rafraîchit la
  porte (dessin ou géométrie) » suffirait.
- **`source-layout.csv`** : couper l'îlot `shc_misc_8C23C698` en deux (`8C23C698-8C23CA08` et
  `8C23E330-8C23FC86`, ou 8C23E356 si 8C23E330 est jugé SHC) ; avancer le début de l'îlot PPP à
  8C1F30F8 (SHC, `bsr`).
- **Débuts de fonction absents** (< 8C150000, domaine de M) : 8C14223C (init de zone de De Rol
  Le : `boss2_common_load_models`, 8C14BB48, `boss2_dust_init_offsets`), 8C14228C (libération :
  `boss2_dust_release_stub`, 8C14BBD4, `boss2_common_assets_release`), 8C1438B4 (libération :
  8C1768B0, 8C176424, `boss2_model_slots_release_stub`, `enemy_tint_proxy_release_stub`,
  8C14240C) ; 8C173798 (colonne voisine de `quest_data_create_for_area` dans 8C2F7F78).
- 8C1CB0A0 et 8C23D1E0 utilisent `flash_reg_get_n1` / `guild_card_file_is_valid` : les notes
  existantes qui citent `FUN_8c23d640` / `FUN_8c269a84` seront plus lisibles après fusion.

###### Hypothèses fragiles

1. Les 57 `speculative`, en particulier `TBoss4Type1_push_players_from_points` et
   `_adjust_camera_near_points`, `TBoss4Type3_turn_and_place_hands`, `boss2_debris_step_fall`,
   `darkfalz_push_objects_from_warp_point`, `camera_mode_volopt_core_*`, `ending_scene_*`,
   `message_log_draw_quad_a/b`, `TObjTombstone_*`, `battle_*`.
2. `flash_reg_get_*` : les étiquettes sont lues ; le sens des valeurs (`S1` = numéro de série
   en hexadécimal, `N1` = valeur lue en 8C4F3C20, `S2`/`N2` posés par la réponse
   d'enregistrement du serveur) vient des appelants, pas d'un texte.
3. `player_class_category` : bits 0x20/0x40 de `class_flags` lus comme chasseur / ranger
   (convention newserv), 2 sinon.
4. `TWindowKeyBoardBase_key_home` / `_key_end` : rôle déduit de la position dans la table (après
   F12) et de l'effet sur le curseur (+0x70)->+4 ; l'entrée 14 est vide.
5. `*_reload_timer_callback` de RocketPunch / OnRocketPunch : bit 2 de +0x234, sens moins direct
   que pour les autres armes.
6. `TBoss4Zako_state_rise` : la table 8C333778 est rattachée à Zako par les noms de L, pas par
   un appel.

###### Globales et champs candidats

- 8C345F78 (0x20 octets) : enregistrement de la mémoire flash (partition 7) : u16 étiquettes
  `MT` +0, `S1` +2, `S2` +4, `N1` +0x14, `N2` +0x16 ; valeurs +8, +0xC, +0x10, +0x18, +0x1C.
- 8C42C810 : liaison perdue / erreur réseau affichée (lobby).
- 8C4EC620 : fichier de carte de guilde valide (CRC32 vérifié).
- 8C4ECE44 : préfixe d'identifiants d'objets 0x0602 au lieu de 0x0601.
- 8C527F40 : mode challenge ; 8C346C0C / 8C346C14 / 8C346C18 : fenêtre de reprise fermée,
  fenêtre solo fermée, reprise possible.
- 8C4F36A8..8C4F36B4 : bornes de l'écran × 32 pour les bulles.
- 8C4F2EA0 (6 × 12) : décalages des poussières de De Rol Le.
- 8C4ECEE0[3] / 8C4ECEF4[7] : valeurs affichées des afficheurs binaires de la création de
  personnage (compteurs 8C4ECED8 / 8C4ECEEC).
- 8C527CA0 : table de fonctions de vérification des codes de série (+4 enregistrement, +8 saisie).
- 8C516DA0 : image PVR de la VMU du panneau `TObjSinBoard`.
- `TObjEnePanBARA` +0x3A8 / +0x3B4 : point et angle de côté du porteur (cible des états 3 et 4).
- `TBoss4Type2` +0x3E8 : nombre de déplacements ; +0x41C / +0x420 : durées.
- `TBoss4Type3` +0x528 : drapeau des états HORMING / LMAGIC (1) et BURA (0) ; +0x3B8 : alpha.
- Armes : `TItemWpnBerlaCanon` +0x234, `TItemWpnDorillArm` +0x234, `TItemWpnWindCane` +0x240,
  `TItemWpnFast` +0x280 : pièce visible (0 après le tir, 1 au rappel du minuteur).
- `TAdIspSelect` +0x28 / +0x2C : menu des ISP et menu de confirmation.

###### Patterns versés dans docs/45

- **P8.16 (nouveau)** « Globale initialisée de `.data` lue comme une constante par Ghidra » :
  8C23D640 (`return 0xXXXXXXXX;`) teste en réalité l'étiquette `N1` de 8C345F78 ; variante à
  déplacement nul (constante dans r0, `mov.w @r3,r1`). **Essai** `MATCH` 3/3 (8C23D5E0, 8C23D600,
  8C23D640). Ligne ajoutée dans l'index rapide. Le bilan chiffré du guide n'est pas recompté.

###### Auto-contrôle graine 2026

`random.seed(2026)` puis `random.sample(lignes, 20)` sur `names.csv` (254 lignes), relues
contre l'export et le désassemblage.

| Adresse | Nom | Verdict |
|---|---|---|
| 8C187DC4 | `set_evt_script_op_nop` | ✔ (source prouvée) |
| 8C1B49D8 | `TBoss4Type1_update_part_colliders` | ✔ (pas 0x2C = `puVar6 + 0xB`) |
| 8C1D5504 | `player_class_category` | ✔ (r5 + 0x7E4 + 0x34 = `class_flags`) |
| 8C26A67C | `guild_card_remember_vmu_drive` | ✔ (spéculatif) |
| 8C1E1938 | `TWindowKeyBoardBase_draw_conversion_segments` | ✔ ; **note corrigée** (en-tête de 3 octets puis texte, pas des enregistrements de 3 octets) |
| 8C23CFC0 | `hw_register_screen_create_message` | ✔ |
| 8C251DC4 | `TObjTombstone_check_players_near` | ✔ (spéculatif) |
| 8C184F7C | `photon_state_u32_ctor_zero` | ✔ |
| 8C256708 | `TObjDoaEx01_draw_node_tree` | ✔ (fils +0x2C, frère +0x30) |
| 8C1A47A4 | `npc_shared_model_load` | ✔ (source prouvée) |
| 8C25A09C | `TDuelEffectNumber_draw_pop_in` | ✔ (spéculatif) |
| 8C222214 | `ending_scene_draw_layers` | ✔ (spéculatif) |
| 8C22690C | `message_log_draw_quad_a` | ✔ (spéculatif) |
| 8C20B6C0 | `word_select_layout_func_quads` | ✔ (spéculatif) |
| 8C1BAFF8 | `TBoss4Type3_enter_bura` | ✔ (table 8C333180, état 15) |
| 8C2444A4 | `cmode_retry_menu_enabled` | ✔ |
| 8C21E0BC | `quest_info_online_get_number` | ✔ (désassemblage : `mov.b @(1,r0)` ; -1 sinon) |
| 8C1EFB2C | `npc_motion_reset_callback` | ✔ ; **note corrigée** (déplacement du champ de rappel retiré) |
| 8C24EEB0 | `battle_player_backup_ctor` | ✔ (spéculatif ; décalages relus) |
| 8C23D9E4 | `serial_register_check_code` | ✔ |

**20/20** noms conformes ; **2 notes corrigées** avant la remise ; 0 nom faux dans l'échantillon.
Ce contrôle ne remplace pas une relecture indépendante.
