# 47 — Noms par lecture du code, lecteurs I et J (phase 11)

_2026-10-17. Suite de [41](41-analysis-names-5.md)._

## Résultat

| Lecteur | Plage | Noms | `probable` | `speculative` |
|---|---|---|---|---|
| I | < 8C150000 | 506 | 452 | 54 |
| J | ≥ 8C150000 (hors SDK) | 513 | 454 | 59 |
| **Total** | | **1 019** | 906 | 113 |

`symbols/analysis-names.csv` passe de 4 371 à 5 390 lignes. Aucun nom `pso-gc` ou `certain`
touché, aucune adresse déjà nommée par analyse reprise, aucun `Classe_vNN` ni préfixe `vt8C…`
(chantiers des slots et des classes).

Nouvelles clés de lecture :
- **J** : les tables d'états de Dark Falz (8C332B50, entrées de 52 octets) et de ses formes 1 à 3
  (8C332314, 8C331D20, 8C333180, 44 octets) commencent chacune par un **nom de debug**
  (`APPEAR`, `WAITNEXT`, `BEAM_L`, `DIE TYPE2`…), suivi des pointeurs de membres d'entrée, de
  décision du meneur et de mise à jour ([45] P4.23). Textes des écrans frontaux lus au SH-4.
- **I** : tables d'états par pointeurs de membres de Panarms (8C31C4A0) et de SlimeOne
  (triplets `{fonction, 0, -1}`, deux par état) ; navigation des ennemis à partir de
  `entity_try_set_destination` (8C044534).

## Corrections faites à la fusion (agent principal)

- Collision I ∪ J ∪ existant ∪ `functions.csv` : 0.
- 8C07C4E8 / 8C07C504 (`TBoss1DragonEffTail_disable_sweep` / `_enable_sweep`, lecteur G) :
  `speculative` → `probable` (appelés par l'état de balayage de queue du Dragon, confirmé par I).
- 8C1B72DC : `TBoss4DarkFalz_next_state_by_difficulty` (spéculatif, lecteur H) →
  `TBoss4DarkFalz_update_die_type2` (`probable`) : c'est l'état 9 `DIE TYPE2` de la table
  8C332B50 (J).

## Relecture indépendante (agent principal)

Graine 11, 20 noms par lecteur, relus sur les notes ; la table 8C332314 est vérifiée dans
l'image (`APPEAR`, `WAITNEXT`, `MOVESTNDPOS` puis pointeurs de membres) : **I 20/20, J 20/20**.

## Notes des lecteurs

### Lecteur I (< 8C150000)

### Phase 11, US2 : lecteur I (fonctions du jeu sous 8C150000)

#### Résultat

- 506 noms de rôle nouveaux dans `build/p11-us2/names.csv` (format de `symbols/analysis-names.csv`,
  provenance `analysis`).
- Confiance : 452 `probable`, 54 `speculative`.
- Ce qu'ils remplacent : 355 `FUN_`, 84 noms propagés `update-state`, 30 `ctor-init`,
  23 `sdk-draw`, 11 `spawn`, 3 `debug-print`.
- Aucun nom pso-gc ni `certain` renommé. Aucune ligne de `analysis-names.csv` ni de
  `sdk-analysis-names.csv` reprise. Pas de `Classe_vNN` ni de préfixe `vt8C…`.
- Contrôles d'unicité (outil de travail `add.py`) : 0 doublon interne, 0 collision avec
  `symbols/function-names.csv`, `symbols/functions.csv` et `build/p11-us3/names.csv` (lecteur J),
  0 virgule dans les notes.

#### Méthode

- Index des candidats sur l'export de référence : adresse < 8C150000, hors zone SDK, nom `FUN_`
  ou nom faible (propagation, enveloppe `_wrap` du graphe d'appels). Les adresses déjà dans
  `analysis-names.csv` (même spéculatives) sont exclues.
- Lecture du C exporté, puis du désassemblage (`sh-elf-objdump` sur `build/baserom.bin`) dès
  qu'un `CONCAT44`, un `cVarN` ou un appel indirect masque le flot (P6.1, P4.13, P4.16).
- Indices utilisés : appelants et appelés nommés, tables d'états par pointeurs de membres,
  constantes de phase (+0x30A, +0x390, +0x394, +0x39C), numéros de motion et de SE, textes
  `language_text` relus dans le dump RAM `../pso-solo-enhancement/dumps/pso-ram.bin`
  (base `*8C477C80`), textes de boutique `ShopMes` (`*8C4EC720`), chaînes de débogage.
- Les notes donnent les adresses, les appels et les constantes qui fondent chaque nom.
  Elles ne dépendent pas des noms visibles de l'export : la fusion se fait par adresse.

#### Familles

- Joueur (`TObjPlayer`, `player_*`) : stubs de libération des composants, initialisations
  (8C01FF58..8C0210FC), aperçu des statistiques, drapeaux tassés dans les octets libres de
  l'inventaire, score de combat.
- Navigation des ennemis : `entity_try_set_destination` (8C044534), `entity_chase_point`,
  `entity_wander_around_home`, `entity_flee_from_point`, `entity_steer_toward_point`,
  `entity_follow_point`.
- Ennemis à phases (protocole `run_phase(this, phase, step)` : 0 mise à jour, 3 fin, 4 entrée,
  5 sortie) : Moja (Hildebear), Saver (Delsaber), Lappy, Grass, DarkGunner et GunCenter,
  Re2Flower, Re4Bit, Re4Sorcerer, Re7Berura, Df2Bringer, Bm3Fly et son nid, Bm5Wolf, Dubchik,
  NanoDrago, Gyaranzo, BalClaw.
- Tables d'états par pointeurs de membres (P4.16) : Panarms (8C31C4A0, 20 noms), SlimeOne
  (8C315E94, 10 noms). Chaque entrée est un triplet `{fonction, 0, -1}` ; deux triplets par état
  (entrée, mise à jour).
- Boss : Dragon (émergence, rugissement, souffle, balayage de queue, boules de feu), De Rol Le
  (débris, lueur), Vol Opt (répartiteur, états, cœur).
- Fenêtres : cadres `TWindowBase_draw_frame…`, `window_rect_info_*`, bulles `TWindowFukidasi_*`,
  fenêtres HUD de `TWindowCtrl` (zone +0x50, minuteur +0x4C), radar `rader_map_*` (carte de coin
  et plein écran, marqueurs).
- Écrans : choix réseau (`net_mode_select_*`), choix de difficulté (`difficulty_select_*`),
  mode 14, numérotation en ligne et erreurs, boutiques (séquences et rappels), centre médical.
- Objets et effets : `item_object_*`, mag (invincibilité, effets, déclencheurs), fondus
  `enemy_fade_*`, effets d'apparition, effets de mort (`enemy_death_effect_*`), reculs
  `entity_knock_back_target_kind15..18` (slot 27).
- Divers : PNJ (`TNpcPlayer`, `npc_*`), cache des modèles de personnage
  (`chara_model_cache_*`, `chara_model_file_index_*`), éditeur de brouillard (`TFogEditor_*` :
  lignes 5 DENSITY et 6 LINKSPD, tables NORMAL / SCROLL / SCROLL2), stubs du mode édition,
  stubs de modules, stubs de dessin de débogage.

#### Impasses levées

- Impasses du lecteur G sur Panarms et SlimeOne : la table de pointeurs de membres se lit
  par triplets `{fonction, 0, -1}` de 12 octets, deux par état. Les états se nomment alors
  par leur rang (`set_state(n)`) et le corps.
- Navigation des ennemis : la famille 8C044534.. se lit comme un tout (destination, poursuite,
  errance, fuite, pilotage) une fois `entity_try_set_destination` établi.
- Textes d'écran : les indices de `language_text` relus dans le dump RAM nomment les écrans de
  numérotation, de difficulté et de boutique.

#### Impasses

- 8C01372C : rôle non établi (pas d'appelant direct lisible).
- 8C04ACCC : rôle non établi.
- 8C0261F8 et 8C0262A0 : manipulations du joueur sans indice décisif.
- Tables de portes `TObjDoor` (8C30AC24 mise à jour, 8C30ACB4 dessin par état) : états non
  reliés à un comportement observable ; non nommés.
- Lignes de l'éditeur de particules et écrans anonymes de création de personnage : laissés à
  US1 / US4.
- 8C13C244 et 8C13BF30 : agissent sur le cœur de Vol Opt (id 8C31EB38 = id de Vol Opt + 0x22,
  posé par 8C139EBC). Le sens de la phase 10 forcée et du bit 0x8000000 reste inconnu.
- 8C0EA3B4 : `set_return_sequence(2)` puis `change_sequence(0x1B)` et arrêt du son ; pointeur
  lu dans le pool de 8C0EA028 (`vt8C27349C_run_task`, fin du jeu). Le rôle de la séquence 0x1B
  n'est pas établi.
- 8C0D24AC et 8C0D24EC : rechargement des paramètres de combat d'un poing de Berura (indices
  0 ou tables 8C290D3C..). Variante non établie.
- 8C02738C, 8C027614, 8C0276C0, 8C02C1D4 : gestion des drapeaux de prise et de la phase 0x13
  du joueur ; le sens de la phase 0x13 manque.
- `TRaderMapCore_update` (8C102AAC) et les dessins de `TWindowStatus` : trop longs pour un nom
  sûr dans le temps imparti.

#### Corrections proposées hors de ton fichier

- 8C07C4E8 et 8C07C504 (spéculatifs du lecteur G, balayage de queue du Dragon) : confirmés,
  appelés par l'état de balayage de queue. Ils peuvent passer `probable`.
- Lecteur G, table de SlimeOne : l'appariement des états se lit désormais (triplets
  `{fonction, 0, -1}`) ; ses notes « appariement incertain » peuvent être levées.
- `TObjEneSlimeOne_set_state` (8C0F8E48) et `TObjEnePanarms_set_state` (8C11B7A4) : noms
  propagés justes ; à confirmer en `analysis` par l'agent principal.

#### Hypothèses fragiles

- Les 54 lignes `speculative`, en particulier : `npc_return_to_anchor` (8C10CECC),
  `npc_check_leader_distance` (8C10CF80), `chara_model_cache_prefetch_next_part` (8C09C93C),
  `TObjEneSaver_state_attack_combo` (8C0BEA08), les stubs du mode édition.
- `rader_map_draw_corner_map` / `rader_map_draw_full_map` : coin ou plein écran déduit des
  dimensions d'écran et des constantes du cadre, pas d'un test en jeu.
- `entity_knock_back_target_kind15..18` : le sens des genres 15 à 18 (structure `{genre, 1.0}`)
  n'est pas établi ; seul le rôle (recul via slot 27) l'est.
- `enemy_death_effect_e4_on_floor`, `_e5_on_floor`, `_e8_ec` : le nom garde l'identifiant de
  particule faute de connaître l'effet visuel.

#### Globales et champs candidats

- 8C4E6454 : mode du radar (0 coin, 1 plein écran).
- 8C4E5F48 (pas 0x10) et 8C4E6448 : marqueurs du radar et leur nombre (`radar_add_marker`).
- `TWindowCtrl` +0x4C : fenêtre minuteur (`TWindowTimer`) ; +0x50 : fenêtre de zone
  (`TWindowArea`).
- 8C31EB38 : id du cœur de Vol Opt (id de Vol Opt + 0x22).
- 8C47F62C : entrée de cache de modèle affichée ; 8C47F714 : état du cache (0, 1, 2).
- 8C320138 / 8C320170 : pas par variante et base des indices de fichiers de modèle par partie.
- 8C2FF028..8C2FF044 : quatre structures `{genre, 1.0f}` passées à `apply_knockback`.
- `TFogEditor` : +0x90 nombre et +0xB4 liste des points de contrôle de la table ; 0x85 = aucun.

#### Patterns versés

- P2.13 (nouveau) : petite structure passée par valeur, copiée dans la zone d'arguments
  `@r15`, `@(4,r15)`, r6 reste libre (8C05B910..8C05B994). Observé, non prouvé. Ligne ajoutée
  dans l'index rapide.

#### Auto-contrôle graine 2026

`random.seed(2026); random.sample(lignes, 20)` sur `names.csv` (lignes de données), relues
contre l'export et le désassemblage.

| # | Adresse | Nom | Verdict |
|---|---------|-----|---------|
| 1 | 8C039620 | TObjEneMoja_state_turn_and_jump | conforme |
| 2 | 8C07DC5C | mag_effect_invincibility | conforme |
| 3 | 8C0CE94C | TObjEneDubchik_select_phase | conforme |
| 4 | 8C13A39C | volopt_core_set_active | conforme |
| 5 | 8C0D02E8 | TObjEneDubchik_capture_part_positions | conforme |
| 6 | 8C0ED340 | difficulty_select_draw_frame | nom gardé, note corrigée (groupes de trois quads, pas un cadre 3x3) |
| 7 | 8C11D06C | TObjEnePanarms_update_arm_attack2 | conforme |
| 8 | 8C032648 | scene_point_near_camera | conforme |
| 9 | 8C11E518 | TObjEneBalClaw_abort_appear_on_status | conforme |
| 10 | 8C058CBC | TObjEneBm3FlyNest_state_release_flies | conforme |
| 11 | 8C127A1C | TObjEneBalClawBody_apply_edit_params_stub | conforme (spéculatif) |
| 12 | 8C0E01B0 | TWindowFukidasi_owner_on_screen | conforme |
| 13 | 8C0EAF64 | online_dial_draw_status | conforme |
| 14 | 8C0D9238 | lock_on_cursor_release_assets_stub | conforme |
| 15 | 8C0BEA08 | TObjEneSaver_state_attack_combo | conforme (spéculatif) |
| 16 | 8C10CF80 | npc_check_leader_distance | conforme (spéculatif) |
| 17 | 8C0DC508 | window_draw_cursor_quads | conforme |
| 18 | 8C0D8268 | TObjEneMe3ShinowaReal_fill_mirage_slots | conforme |
| 19 | 8C11BFF4 | TObjEnePanarms_enter_wait | conforme |
| 20 | 8C102810 | rader_map_draw_full_frame | conforme |

Résultat : 19 / 20 conformes, 1 note imprécise corrigée (nom inchangé), 0 nom faux.

### Lecteur J (≥ 8C150000)

### Lecteur J (phase 11, US2) — fonctions ≥ 8C150000 nommées par lecture du code

_2026-10-17. Plage : fonctions du jeu d'adresse ≥ 8C150000 (`game_text` jusqu'à 8C26C140 et
`sinit_text`), hors SDK (`sdk-matches.csv`), hors îlots `range:` de `source-layout.csv`, hors
`method-names.csv`, hors noms `certain` ou `pso-gc`, hors lignes de `analysis-names.csv` et
`sdk-analysis-names.csv`. Le lecteur I traite < 8C150000._

#### Résultat

- `build/p11-us3/names.csv` : **513 noms**, tous `analysis`. **454 `probable`** et
  **59 `speculative`**. Fichier trié par adresse, au format de `symbols/analysis-names.csv`.
  Les notes n'ont ni virgule ni `|` (`;` sépare ; `OU=` remplace `|=`).
- Noms remplacés : **405 `FUN_`** ; 67 `propagation:update-state` (`X_update`,
  `X_update_<ADDR>`) ; 23 `callgraph` (`*_wrap` non certains) ; 12 `propagation:ctor-init`
  (`X_init`) ; 4 `propagation:sdk-draw` ; 2 `propagation:spawn`.
- Aucun nom `Classe_vNN` pris ou produit, aucun préfixe `vt8C…` produit (les fonctions des
  classes anonymes reçoivent un nom de rôle d'écran ou de module, p. ex. `online_fee_notice_*`
  pour vt8C2833E4).
- Contrôles finaux (script, fin de session) : identificateurs C valides ; aucun doublon ;
  aucune collision de nom avec `function-names.csv`, `functions.csv`, `analysis-names.csv`,
  `sdk-analysis-names.csv`, `method-names.csv`, `slot-names.csv` ni `build/p11-us2/names.csv`
  (lecteur I, état de 19:48) ; aucune adresse commune avec le lecteur I ; aucune adresse
  verrouillée. **À refaire à la fusion** : le lecteur I travaillait encore.

#### Méthode

Méthode des docs 25, 29, 32, 37 et 41. Outils repris du lecteur H et adaptés dans le
scratchpad (`j/`, non versionnés) : `idx.py` (index de l'export et des appelants), `rank.py`
(candidats faibles : `FUN_`, suffixe d'adresse, `_wrap` et propagations faibles), `pk.py`
(corps compacté, `language_text` résolus dans le dump RAM, lignes d'appel), `calls.py`,
`add.py` (validation et fusion des lots `b/NN.txt`), `phases.py` (étapes des phases du
joueur), et deux nouveaux :

- **`ptmf.py` / `ptmf2.py`** : lisent dans le dump RAM `pso-ram.bin` les tables d'états
  remplies par les `__sinit_*` (pointeurs de membres) **et la chaîne de débogage en tête de
  chaque entrée**. C'est la clé de la passe Dark Falz (voir Impasses levées).
- Lecture des tables de pointeurs de membres des touches du clavier (8C336A40, 8C336CC0,
  8C336DE0) dans `baserom.bin`.

Ordre : Volopt (Hiraisin, Monitor, P02, Cage, Shutter) ; PanBARA ; Dark Falz par ses tables ;
phases du joueur par leurs répartiteurs ; balayage par voisinage (fenêtres, clavier, mag,
comptoirs, challenge, bataille, téléporteurs, écrans frontaux) ; fonctions à fort fan-in.
L'export, le SH-4 (`sh-elf-objdump`), `baserom.bin`, le dump RAM et deux essais
`tools/mw_compare.py` ont suffi. Aucun script Ghidra n'a tourné (ni `build/ghidra` ni
`build/ghidra-p11-3`).

#### Familles

| Famille | Noms | Indices principaux |
|---|---:|---|
| Dark Falz (`TBoss4DarkFalz_*`, `TBoss4Type1/2/3_*`, `darkfalz_*`) | 83 | Tables d'états à noms de débogage (8C332B50 ; 8C332314 ; 8C331D20 ; 8C333180) : `enter` / `host` (décision du meneur) / `update` de chaque état ; choix d'attaque pondérés ; réception 6x19 ; Zako |
| Phases du joueur (`player_phase_*`) | 71 | Étapes 0..8 des répartiteurs `player_phase_X_handler` (0 entrée, 1 mise à jour, 2 saisie, 3 locale, 5 envoi, 6 sortie, 7 interruptions, 8 distante) ; phases 3 (vide) et 0x13 (immobilisation, sortie par secousses du stick) |
| Fenêtres (`TWindow*`, `font_*`, `text_*`, `page_selector_*`) | 59 | Saisie à la croix, animation de défilement, chaînes de police (`font_draw_string_clipped`), sélecteur de page, comptoir de l'option son |
| Clavier (`TWindowKeyBoard*`) | 38 | Touches par tables de pointeurs de membres (Entrée, Échap, flèches, F1..F12 = raccourcis de chat 8..19), dispositions par langue, touches mortes |
| Volopt (`TBoss3Volopt*`, `TObjVolopt*`) | 36 | Répartiteurs de phase (`switch` sur +0x30A), recul, apparition, requêtes réseau 6x15 vers les phases 2/9/10/11/12, attaques à piliers / cage / arrière |
| Challenge et bataille (`challenge_*`, `cmode_*`, `TPlayerBattleCtrl_*`, `player_battle_status_*`) | 30 | États de TPlayerBattleCtrl, structure +0x6DC du joueur (scores), records 8C346E54, TObjChallengeRetry |
| Pan Arms (`TObjEnePanBARA_*`, `TObjEnePanarmsAtkColli_*`) | 28 | Table 8C3226A0 (entrée / mise à jour par état) : fusion, séparation, attente, recul, charge, demi-tour |
| Photon blast (`photon_*`, `TPhoton*`) | 17 | Puissance par mag (`photon_blast_compute_power`, table 8C169750), jauge, chaînage |
| Autres | ~151 | Mag (`TItemMagSub_*`), téléporteurs, ville (saisons), écrans frontaux, quêtes VMU, débogage série (SCIF), initialiseurs, comptoirs (rappels) |

#### Impasses levées

| Impasse (doc 41) | Résolution |
|---|---|
| Écrans vt8C2833E4 / vt8C283508 / vt8C28C938 (texte en r5) | Textes lus : vt8C2833E4 = avertissement des frais de connexion (`language_text[0x14][4/5]`) ; vt8C283508 = écrasement de la sauvegarde au NEW GAME (`[0x13][0]`) ; vt8C28C938 = règles des serveurs (`[0x1D][0]`). Aussi vt8C283858 = mot de passe ISAO (`[0x17][0]`). Les fonctions sont nommées `online_fee_notice_*`, `overwrite_save_notice_*`, `server_rules_notice_*`, `isao_password_notice_create_message` |
| Actions tirées au sort de Dark Falz | **Levée** : chaque entrée de table porte son nom (`APPEAR`, `WAITNEXT`, `MOVE`, `JISIN`, `BEAM_L/R`, `TENCHU`, `MD_STOP1..4`, `MD_RECOVER`, `HAKILOOP`, `PAKULOOP`, `CUT..CUT5`, `GOUP`, `GODOWN`, `HORMING`, `LMAGIC`, `DMAGIC`, `CAPTURE`, `BURA`, `LIBERA` ; états de Dark Falz `EDITOR` … `OL ENDING`). 69 notes de names.csv citent ces tables |
| Volopt P02 (8C152DB4, 8C15345C, 8C153BAC…) | En partie : répartiteur et phases 0, 1, 2 (piliers), 4 (recul), 7 (apparition), 9 (cage), 10 (dos) ; phases 11 (8C153EEC) et 12 (8C155308) restent ouvertes |
| PanBARA (états) | Table 8C3226A0 décodée (24 octets = entrée + mise à jour par état) : 16 fonctions d'état nommées |
| Photon blast +0x98 (8C185260) | Nommée `photon_blast_clear_target_list` (spéculatif) ; 8C169704 = `photon_blast_compute_power` |
| 8C16AA60 / 8C169D24 | Revalidation : appel de `player_on_item_unequipped` pour chaque objet équipé (sauf unités) avant le recalcul des stats (`TPlyItem_call_unequip_hooks`) |
| Balayage de 0x1000 mots depuis 8C004000 | Le motif est une **boucle sans fin** (`bra` vers lui-même, P7.12) au premier mot non nul ; même corps dans 8C2214C4, 8C223924, 8C223A8C. La table 8C004000 est vidée par `item_system_init` et utilisée par `TObjPlayer_create`. Rôle exact (assertion ou anti-fraude) toujours non établi ; seules les fonctions hôtes sont nommées |
| `TItemMagSub` | 8 fonctions (suivi du propriétaire, transformation, mouvement) |

#### Impasses (non nommées, à reprendre)

- Volopt P02 phases 11 (8C153EEC : `TFontSmallTask_ctor3` créés en cercle) et 12 (8C155308 :
  piliers et objets annexes, +0x524 reçu en 6x15).
- Pan Arms : états 3, 4, 8, 13, 14 (entrées `LAB_` de la table 8C3226A0) ; 8C16051C nommée
  `update_chase` reste spéculative.
- Word select (`TWindowDD`) : états de 8C2140F8 à 8C21536C (`TWindowDD_dispatch_state`),
  accesseurs +0x80 ; sens des listes non établi.
- Moteur de conversion kana-kanji (8C1E1B68 … 8C1E261C, 8C1E2A2C) : non nommé.
- `TShopItemListWindow` : 8C1CD0E4 (9 appelants) reconnaît des codes d'objet précis (armes
  0/x/y, unités, outils 3/2, 3/9..11) : rôle non établi.
- Classes anonymes vt8C27C304, vt8C27A324, vt8C2845A8, vt8C28D0E8, vt8C283DDC : laissées à l'US1.
- Petits crochets vides de `TLoadCtrl_create_for_mode` / `_finish_for_mode` (8C189EFC, 8C189F00,
  8C1C7770, 8C1C7774, 8C207CE0, 8C207CE4) et de `TWindowSubStatusDisp_refresh_page` : sans rôle
  lisible.

#### Corrections proposées hors de mon fichier

- `TBoss4DarkFalz_next_state_by_difficulty` (8C1B72DC, `analysis-names.csv`, spéculatif) :
  c'est la mise à jour de l'état 9 `DIE TYPE2` de la table 8C332B50 ; nom proposé
  `TBoss4DarkFalz_update_die_type2` (passe en `probable`).
- Noms de H en `analysis-names.csv` à aligner sur les chaînes de la table : `TBoss4DarkFalz_enter_uso_tower`
  (8C1B6D28) est l'entrée de `DEMO_WARP1` ; `TBoss4DarkFalz_enter_demo0..5` sont les entrées de
  `APP TYPE1` (5), `APP TYPE2` (7), `DIE TYPE2` (9), `GET RING` (10), `DEMO_WARP2` (11),
  `DIE TYPE3` (14) — les objets créés justifient les noms actuels, mais une note citant l'état
  serait plus sûre.
- `TBoss4DarkFalz_set_state` (8C1AE54C, propagation) : renommé ici
  `TBoss4DarkFalz_update_leader_flag` (+0x394 = non meneur).
- docs/45 P4.16 : « Volopt phase 2 » n'a pas de table de pointeurs de membres (correction
  versée dans le guide).
- `item_download_buffer_clear` et les `TItemLockCountCtrl_destroy_*` partagent le balayage
  8C004000 avec `item_name_buffers_alloc/_free` et `TItemLockCountCtrl_create_*` : une même
  note de rôle serait utile quand il sera établi.

#### Hypothèses fragiles

1. `TBoss3VoloptP02_state_cage_attack`, `_state_rear_attack`, `volopt_p02_blast_detonate`,
   `TObjVoloptCage_capture_player` : déduits des objets créés et des angles (dos = +0x8000).
2. `TBoss3VoloptHiraisin_state_retract` ; `TBoss3VoloptMonitor_state_idle/_active`.
3. Pan Arms `update_chase`, `enter_walk`, `update_melee_attack`, `enter_charge` : sens de jeu
   déduits des transitions et des SE.
4. `player_phase_19_*` : phase 0x13 d'immobilisation ; le nom garde le numéro (gel ou
   paralysie non tranché).
5. `photon_blast_*` (jauge, chaînage) : structure +0x3D0+0x48 du joueur lue par ses champs.
6. `db_serial_isr_receive/_transmit` : rôle par registres SCIF ; ces fonctions sont proches du
   SDK (`dbInit`/`dbPrint`) et pourraient recevoir un nom de bibliothèque à l'US5.
7. `TWindowKeyBoardBase_key_f1..f12` : la correspondance touche ↔ raccourci 8+n vient de l'ordre
   de la table et des arguments de `chat_shortcut_is_set`.
8. Paires `_a/_b` à corps identique (`city_season_events_clear_a/_b`,
   `judgment_on_window_closed_a/_b`) : distinction arbitraire (P1.4).

#### Globales et champs candidats

- Tables d'états (pointeurs de membres + nom de débogage) : 8C332B50 (Dark Falz, 16 × 52) ;
  8C332314 / 8C331D20 / 8C333180 (formes 1 / 2 / 3, 44 octets) ; noms en 8C332EA8.
- 8C4F2D84 / 8C4F2D88 / 8C4F2D8C : formes 1 / 2 / 3 de Dark Falz actives.
- 8C4EB1EC[] : moniteurs de Volopt détruits ; 8C4EB520 / 8C4EB528 : modèles dont l'alpha suit
  l'apparition de P02.
- 8C336A40 / 8C336CC0 / 8C336DE0 : tables des touches du clavier.
- 8C516B80 / 8C516BA0 : contrôleurs de verrou (déjà notés par H).
- 8C51D900..8C51D948 : pilote série de débogage (compteurs, tampons, débit).
- 8C4F39C0 / 8C4F39DC / 8C4F39F4 : saisons de la ville.
- 8C2ED088 / 8C2ED0DC : drapeaux de déblocage des quêtes hors ligne.
- Joueur +0x6DC : statut de bataille (compteur +0, effet +4, scores +8..) ; +0x754 : attaque
  (délai +0x1C) ; +0x3D0+0x48 : photon blast.
- `TBoss4DarkFalz` +0x394 : non meneur ; +0x398 : état ; +0x3A0 : compteur d'identifiants des
  sbires. `TBoss4Type*` +0x390 : action.

#### Patterns versés dans docs/45

- **P4.23 (nouveau)** « Table d'états à noms de débogage » : `mov #52`/`#44 ; mul.l ; add #k`
  puis `__ptmf_test`/`__ptmf_scall`. **Essai** `MATCH` sur 8C1AE66C et 8C1AE6BC (`-O4`, 3
  relocations vérifiées). Ligne d'index ajoutée.
- **P7.12 (nouveau)** « Boucle sans fin : `bra` vers lui-même » : `for (;;) {}`. **Essai**
  `MATCH` sur 8C2214C4 (`-O4`), contre-épreuve d'essai `DIFF` (`unsigned short` et borne
  littérale). Ligne d'index ajoutée.
- **P4.16 (correction)** : Volopt phase 2 n'utilise pas de table de pointeurs de membres ;
  Dark Falz relève de P4.23.
- Le bilan chiffré du guide n'est pas recompté (d'autres agents ajoutent des patterns).

#### Auto-contrôle graine 2026

`random.seed(2026)` puis `random.sample(lignes, 20)` sur le fichier final (513 lignes), relues
contre l'export, le SH-4 (tables et `run_task`) ou les tables du dump.

| Adresse | Nom | Verdict |
|---|---|---|
| 8C19962C | `TWindowSubCustomSelect_draw_palette_icons` | ✔ ; **note corrigée** (« +0x? » remplacé par la liste de u16 terminée par 8) |
| 8C1ED650 | `player_phase_photon_blast_handle_input` | ✔ étape 2 de 8C1ED594 ; corps vide |
| 8C18A898 | `TLoadingCur_compute_camera_anchor` | ✔ position caméra + 100 × direction ; Y + 25.43 |
| 8C1BAA50 | `TBoss4Type3_host_capture` | ✔ colonne +0x14 de 8C333180 (`add #20` en 8C1B7FB8), appelée seulement si meneur |
| 8C23A0D4 | `tm_format_asctime` | ✔ format `%s %s %d %02d:%02d:%02d %d` ; année + 0x76C |
| 8C26A068 | `challenge_retry_hold_local_player` | ✔ |
| 8C244A10 | `player_battle_status_reset` | ✔ ; **note corrigée** (paires de scores +8/+0xC … +0x48/+0x4C) |
| 8C1DA3B0 | `city_season_events_clear_b` | ✔ (corps identique à 8C1DA390) |
| 8C150F58 | `TBoss3VoloptHiraisin_state_retract` | ✔ (spéculatif) phase 5 ; vitesse -2.27 ; SE 0x30008 |
| 8C1757E4 | `TBoss2Joint_apply_material_color` | ✔ |
| 8C195EC0 | `chara_making_release_sprites` | ✔ |
| 8C1E8F64 | `TObjWarpBoss_state_wait_switch` | ✔ |
| 8C186164 | `TBoss2LaserLight_is_active` | ✔ |
| 8C24E760 | `TPlayerBattleCtrl_state_leave` | ✔ état 4 ; `request_quest_start` ; `should_leave_game` |
| 8C1528EC | `TBoss3VoloptP02_dispatch_phase` | ✔ `switch` complet relu (cas 0..12) |
| 8C1EC314 | `player_phase_attack3_remote_update` | ✔ étape 8 de 8C1EC1A8 |
| 8C1B96D8 | `TBoss4Type3_enter_cut` | ✔ colonne +8 des entrées 4..8 (`CUT`..`CUT5`) |
| 8C2254C8 | `TWindowSubSymbolChatParts_handle_input` | ✔ |
| 8C1E0580 | `TWindowKeyBoardHard_init_layout` | ✔ |
| 8C1F05F8 | `player_phase_19_remote_update` | ✔ étape 8 de 8C1F0460 |

**20/20** noms confirmés ; deux notes corrigées avant la remise. Ce contrôle ne remplace pas
une relecture indépendante ; les noms les plus fragiles sont listés plus haut.
