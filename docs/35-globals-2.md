# 35 — Globales du jeu, troisième passe (phase 8, chantier 5)

_Rédigé le 2026-10-16. Tâche T008 de `specs/007-reading-at-scale/tasks.md` (US5, SC-005). Suite de
[13-globals](13-globals.md) et [27-globals](27-globals.md), dont la méthode, les formats et les contrôles
restent valables._

Objectif SC-005 : au moins 120 nouvelles globales nommées et typées (186 → ≥ 306), `check_globals.py` à 0
sur les 23 dumps, échantillon ≥ 18/20 à la relecture indépendante.

| | Avant (fin de phase 7) | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 186 (52 `certain`, 134 `probable`) | **399** (52 `certain`, 347 `probable`) |
| structures de `symbols/types/globals.h` | 24 et 2 typedefs de fonction | 32 et 2 typedefs de fonction |
| vérifications de relations (`check_globals.py [3b]`) | 1 679 | 2 459 |
| valeurs citées dans les notes et relues dans les dumps | 243 | 548 |
| accès vérifiés en largeur (`[6]`) | 2 230 accès, 42 globales scalaires | 2 418 accès, 63 globales scalaires |

Les 213 nouvelles globales sont toutes `probable` et de provenance `analysis`. Aucune n'est `certain` :
la plupart ont été établies par le code, avec un contrôle de structure dans les dumps, mais sans second
indice indépendant du type de celui qu'exige la constitution (valeur observée ET code). Aucune n'est
`speculative`. Aucune globale existante n'a été renommée ni retypée.

Tous les chiffres viennent des sorties de `tools/check_globals.py`, de `ApplyGlobals.java` et des scripts
de travail de `build/p8-us6/` (non versionnés), cités à chaque étape.

## Reproduire

```bash
python3 tools/check_globals.py                       # 0 si tout est coherent (-v : detail par globale)
python3 tools/check_globals.py --csv AUTRE.csv       # contre-epreuves (§4)
# Application (projet ouvert en ecriture, apres ApplyTypes.java), comme en phase 3 :
/opt/ghidra/support/analyzeHeadless build/ghidra psov2 -process baserom.bin -noanalysis \
  -scriptPath tools/ghidra \
  -postScript ApplyGlobals.java "$PWD/symbols/globals.csv" "$PWD/symbols/types"
```

Aucun changement de `ApplyGlobals.java` ni de `tools/rebuild.sh` n'est nécessaire.

## 1. Méthode

### 1.1 Classement, puis familles

Comme en phase 6 ([27](27-globals.md) §1.1), `build/p8-us6/scan.py` classe les adresses `.data`/`.bss`
par nombre de fonctions qui les chargent depuis un pool littéral (5 922 adresses hors `globals.csv`, dont
689 dans le `.bss` avec au moins 4 fonctions). Deux outils de lecture s'appuient sur l'export de fin de
phase 7, qui porte maintenant 1 296 noms de fonctions par lecture et des prototypes typés :

- `u.py ADDR [FIN]` : lignes de `build/decomp/*.c` qui citent une adresse ou une plage, avec le nom de la
  fonction (index `idx.pkl`) ; `-f` imprime les corps entiers ;
- `b.py` : vue par lots des candidates du classement, en sautant celles déjà traitées.

Le classement seul mène surtout à des adresses très référencées mais au rôle diffus (§5). Le gain est
venu de deux autres entrées :

1. **les candidates relevées par les lecteurs** ([29](29-analysis-names-2.md)) : chef de partie, requêtes
   de la boucle principale, séquence de retour, règles de combat, fenêtres du lobby, bloc de textes ;
2. **une famille entière trouvée par motif** : les fonctions `X_load_assets` nommées par les lecteurs
   rangent chacune un modèle `.bml` (et parfois une liste de textures `.pvm`) dans une globale. Le script
   `models.py` suit, dans chaque fonction de l'export, la dernière affectation de chaque variable locale :
   une globale qui reçoit le résultat de `malloc9(0x440)` + `TBinModel_load_bml`, de `load_bml_model`,
   de `load_bml_single` ou de `LoadPvmFileTls` est candidate. `gen_models.py` produit le nom (préfixe de la
   fonction de chargement, ou nom tiré du fichier `.bml` pour les fonctions encore anonymes) et la note
   (fichiers chargés, nombre de fonctions qui citent l'adresse, premiers lecteurs).

Un premier passage de `gen_models.py` ne gardait que la première globale de chaque fonction (découpage
de ligne erroné) : 142 globales au lieu de 158. La contre-épreuve du §4 l'a révélé (un nom altéré
n'était pas dans le CSV) ; corrigé avant intégration.

### 1.2 Types nouveaux (`symbols/types/globals.h`)

| Type | Taille | Source |
|---|---|---|
| `LobbyPlayerData` | 0x20 | newserv `PlayerLobbyDataDCGC` ; dumps : `player_tag = 0x00010000` |
| `BattleRules` | 0x24 | accesseurs `battle_rules_get_*`/`set_*` 8C2444F8…8C24490C (décalage, largeur et bornes de chaque champ) |
| `QuestBattleRules` | 0x2C | newserv `BattleRules` (mêmes décalages jusqu'à 0x2C) ; `qop_F811` remet 0x2C octets à zéro |
| `NjsTexName`, `NjsTexList` | 0xC, 0x8 | Ninja `NJS_TEXNAME`/`NJS_TEXLIST` ; `LoadPvmFileTls` 8C1188F0 alloue `n * 0x2C + 8` et fait `textures = liste + 8` |
| `TBinModelEntry`, `TBinMotionEntry`, `TBinModel` | 0x10, 0x8, 0x440 | `TBinModel_load_bml` 8C03D954, `TBinModel_load_file_list` 8C03D6A4, `load_bml_model` 8C05A260 |

`TBinModel` n'est pas un `TObject` (pas de vtable) : c'est le conteneur que les chaînes du jeu appellent
« TBinModel » (`"TBinModel: %s not found"`). Les lecteurs prennent `models[i].object` (+8) et
`models[i].texlist` (+0xC) : `*(void **)(*(int *)(g + 0x42c) + 0x28)` devient `g->models[2].object`.
Le tableau `requests[256]` est typé `u32` : ce sont des poignées de lecture asynchrone, et les dumps y
laissent des valeurs quelconques (un premier typage en `void *` faisait échouer 36 globales au contrôle
des pointeurs).

## 2. Les globales, par famille

Le CSV donne pour chacune la note complète (fonctions, fichiers, valeurs `dump.bin=0x…` relues par
`check_globals.py`).

### 2.1 Modèles et textures chargés par classe (158)

142 `TBinModel *` et 16 `NjsTexList *`, nommés `<Classe>_model` / `<Classe>_texlist` d'après la fonction
de chargement (`TObjDoor_model`, `TOFenceAncient02_model`, `TObjNpcNurseBase_model`, `enemy_common_model`,
`boss1_common_texlist`…). Quand une fonction range deux modèles, le suffixe vient du fichier
(`TOWreckAncient_model` / `TOWreckAncient_fragments_model` pour `bm_fe_obj_o_hahen.bml`,
`TOKeyGenericSw_body_model` / `_light_model`). Les fonctions encore anonymes reçoivent un nom tiré du
fichier : `boss3_volopt_model` (8C138560, `bm_boss3_volopt.bml`), `boss2_common_model` (8C143274),
`freeze_effect_model`/`_texlist` (8C178868, `bm_eff_freeze.bml`), `item_model` (8C193468, `item.bml`),
`ad_moyou_ring_model` (8C198618), `rock_cave_model` (8C1CE370, les trois `bm_o_rock_cave0N.bml`),
`city_season_board_model` (8C1DA024, panneaux Noël / 2001 / normal), `TODoorCave03_model` (8C1AF04C, lu
par `TODoorCave03_ctor`), `charamaking_motion_model` (8C034618, lu par `TCMCharacter_ctor`).

Contrôle dans les dumps : 40 modèles et 12 listes sont non nuls dans au moins un dump. Pour chacun, la
relation `[3b]` exige un `TBinModel` plausible (drapeaux avec le bit 0x100 posé par `TBinModel_load_bml`,
inférieurs à 0x10000 ; moins de 256 modèles et mouvements ; tableau `models` en RAM) ou une liste de
`LoadPvmFileTls` (`textures == liste + 8`, 1 à 4 096 textures). Les dumps donnent les drapeaux 0x501,
0x505, 0xD01 et 0xD05 et des nombres de modèles de 1 à 22. 80 modèles et 4 listes sont nuls dans les
23 dumps (zones non capturées : Mines, Ruines, boss, Pioneer 2 en partie) : seul le code les établit.

**Pointeurs pendants (22).** Les modèles des PNJ (`TObjNpcMale*`, `TObjNpcFemale*`, `TObjNpcSoldier*`,
`TObjNpcGovernorBase`, `TObjNpcCloakroomBase`, `TObjNpcExpertBase`, `TObjNpcNurseBase`,
`TObjNpcSecretaryBase`, `TObjNpcConnoisseur`) sont non nuls dans les 23 dumps, mais ne pointent pas vers un
`TBinModel` (drapeaux et compteurs quelconques). La fonction de libération de la paire {chargement;
libération} ne les remet pas à zéro : à 8C11F8DC (code non découpé en fonction, juste après
`TObjNpcMaleTall_load_assets`) on lit `if (g) TBinModel_release(g, 1); rts`, sans écriture de `g`. Le bloc
libéré a été réutilisé. `check_globals.py` les liste dans `STALE_POINTERS` et ne contrôle que « nul ou
dans la RAM » ; la note de chacune le dit.

### 2.2 Partie en cours : commande 64 (9)

`TLobby_on_recv_start_game` 8C019888 (`handle_64_recv_start_game3`) recopie les champs de la commande 64
dans des globales. Les décalages correspondent exactement à `S_JoinGameT_DC_PC` de newserv
(`CommandFormats.hh`) : `lobby_data` +0x84 → `game_lobby_players` (`LobbyPlayerData[4]`, 0x80 octets),
`client_id` +0x104 → `local_slot` (déjà connu), `leader_id` +0x105 → **`leader_slot`** (8C428D58, la
candidate des lecteurs), `disable_udp` +0x106 → `disable_udp`, `difficulty` +0x107 → `difficulty` (déjà
connu), `battle_mode` +0x108 → `battle_mode`, `event` +0x109 → `game_event`, `section_id` +0x10A →
`section_id`, `challenge_mode` +0x10B → `challenge_mode`, `random_seed` +0x10C → `game_random_seed` et
`game_random_seed_copy`. Que `local_slot` et `difficulty`, établis en phase 3, tombent aux mêmes décalages
valide l'ensemble.

Contrôles : plages (`leader_slot` 0–3, `section_id` 0–9, `game_event` 0–14, drapeaux 0–1) ;
`game_random_seed == game_random_seed_copy` (23 dumps) ; `player_array[leader_slot]` non nul quand le
joueur local existe. `section_id` vaut 9 dans les 23 dumps.

### 2.3 Lobby (14)

Fenêtres de `TLobby` 8C42D104…8C42D130 (l'impasse de la phase 6) : maintenant que `TWindowBase`,
`TWindowMessage`, `TWindowMenu`, `TWindowMenuIconLine`, `TKeyBoardControl`, `TWindowMakeTeam` et
`TWindowRoom` ont des layouts, le type de chacune vient de la fonction qui la crée et le rôle des textes
qu'elle affiche, lus dans le fichier de textes (`language_text`, collection 0x90/4) d'un dump :

| Adresse | Nom | Créée par | Indice |
|---|---|---|---|
| 8C42D104 | `lobby_quest_info_window` | `TLobby_create_TWindowMessage` (A5) | description de quête |
| 8C42D108 | `lobby_server_message_window` | `TLobby_on_recv_error`, `TLobby_on_recv_message` (01, 11) | message du serveur |
| 8C42D10C | `lobby_list_menu` | `TWindowMenuIconLine_create_list_64` (listes du serveur) | curseur lu par `TLobby_*_list_handle_input` |
| 8C42D110 | `lobby_room_window` | `TLobby_create_lobby_players` | `TWindowRoom` |
| 8C42D114 | `lobby_prompt_window` | menus du comptoir | invite |
| 8C42D118 | `lobby_message_window` | `lobby_show_message_window`, connexion | état de connexion |
| 8C42D11C | `lobby_counter_menu` | 8C016B64 | « Organize TEAM / Transport / Information / Change marker » |
| 8C42D120 | `lobby_counter_submenu` | 8C016F3C, 8C017260, 8C0176E4 | équipes, vaisseau/bloc, couleurs du marqueur |
| 8C42D124 | `lobby_version_menu` | 8C0170C8 | « PSO / PSO Ver.2 » |
| 8C42D128 | `lobby_make_team_window` | `TWindowMakeTeam_create` | |
| 8C42D12C, 8C42D130 | `lobby_password_menu`, `lobby_password_keyboard` | 8C017540 | « Please input the password. » + `TKeyBoardControl` |

S'y ajoutent `lobby_block_number` et `lobby_number` (commande 67 ; affichés par
`TLobby_create_lobby_players` en `%s %02d-%02d`, le second + 1). Ces fenêtres sont nulles dans les 23
dumps : le contrôle se limite à la vtable et à la taille du bloc quand elles existent.

### 2.4 Règles de combat (6)

- `battle_rules` (8C42D95C, `BattleRules`) : la structure active, « BattleRules de newserv décalée d'un
  octet » ([29](29-analysis-names-2.md)). Le type est construit champ par champ à partir des 46
  accesseurs ; contrôle : chaque octet sous la borne de son accesseur (nul dans les 23 dumps) ;
- `quest_battle_rules` (8C4EBF94, `QuestBattleRules`, 0x2C) : écrite champ par champ par les `qop_F81x`
  (noms newserv) ; ses décalages sont exactement ceux de `BattleRules` de newserv, sans `box_drop_area`
  (absent du DC v2) ;
- `quest_battle_rules_ptr` (8C528028), `player_battle_ctrl` (8C528020, `TPlayerBattleCtrl *`,
  singleton créé par 8C24EF48 et remis à zéro par son destructeur), `battle_team_numbers` (8C5280A0,
  `s32[4]`, équipes 1/2 ou −1 si `is_teams` et 4 joueurs).

### 2.5 Boucle principale et moteur (9)

`return_sequence`, `next_sequence` (écrits par `set_return_sequence`/`set_next_sequence`),
`floor_change_request`, `lobby_reload_request`, `quest_start_request` (les candidates 8C42D640/644/648 :
`request_*`, `clear_*`, `*_requested` de [29](29-analysis-names-2.md)), `nj_matrix_stack`
(`njInitMatrix(p, 0x80, 0)` sur `malloc9(0x2000)`), `nj_shape_buffer` (`njInitShape`),
`next_enemy_entity_id` et `next_object_entity_id` (`s16`, compteurs de `entity_assign_id` ; dumps :
0x181A…0x189B et 0x47B2…0x47EF, d'où les plages 0x1000–0x3FFF et 0x4000–0x7FFF).

### 2.6 Textes, son, fichiers, objets racines (17)

- `language_text` (8C477C80, `char ***`, 236 fonctions : le bloc « unitxt » de la phase 6), `language`
  (0 japonais … 4 espagnol, switch de `load_language_text`), `language_keyboard_text` (collection +0x30) ;
- `bgm_adxt_handles` (`void *[2]`), `se_adxt_handle`, `bgm_adxt_work` (`u8[2][0x2D0C4]`) et
  `se_adxt_work` (`u8[0xA884]`) passés par `snd_adxt_init` ; la première zone finit exactement à
  8C4DB408, la seconde à 8C4E5C8C (variable suivante) ; `bgm_playing`, `bgm_active_adxt` (0/1 : fondu
  entre les deux flux) ;
- `bml_tmp_buffer` (`malloc9(0x40000)`, prêté par `TmpBufUseReq`), `async_file_reader_request`,
  `async_file_reader_heap` (`THeap *`, `THeap_ctor(0x4000, 0x20)`), `current_load_file_name` ;
- `window_root` et `hud_window_root` (deux `TObject` créés par `TWindowCtrlMainKiller_ctor`, parents de
  toutes les fenêtres et des fenêtres du HUD), `quest_col_root` (parent des `TObjQuestCol`) ;
- `collision_hit_list` (`void *[16]`), `warps_reversed` (`qop_F853`/`qop_F854`).

## 3. Vérifications

`check_globals.py` garde les contrôles des phases 3 et 6 et ajoute (docstring et commentaires du script) :

- les **plages** des nouveaux entiers (§2.2, §2.5, `language` 0–4, `lobby_number` 0–14…) ;
- **`STALE_POINTERS`** : les 22 modèles pendants (§2.1), contrôlés comme simples adresses de RAM et
  listés en information ;
- les **relations** : `TBinModel *` et `NjsTexList *` par type (toute nouvelle globale de ces types est
  contrôlée sans modifier le script), graine et copie, chef de partie, bornes de `battle_rules`.

Résultat :

```
[1] en-tetes base.h + objects.h + globals.h compiles par gcc -m32: 0 erreurs de taille/offset; globals.h: 32 structures, 2 typedef de pointeur de fonction
[2] globals.csv: 399 globales (certain 52, probable 347, speculative 0), 0 erreurs de format
[3] valeurs dans 23 dumps (../pso-solo-enhancement/dumps)
    0 globales incoherentes
[3b] relations entre globales: 2459 verifications, 0 erreurs
    information: 22 pointeurs pendants (STALE_POINTERS) controles comme simples adresses de RAM
[4] valeurs citees dans les notes: 548, 0 fausses
[6] largeur des acces aux 63 globales scalaires (mov @Rn apres chargement de l'adresse): 2418 acces, 0 globales en desaccord
check_globals: OK (0 erreurs)
```

Aucune nouvelle globale ne recouvre une table de `data-tables.csv`, un label des fichiers
`symbols/*labels*.txt` ni une fonction (contrôlé par script) ; le contrôle de recouvrement de
`check_globals.py` passe.

## 4. Contre-épreuve

`build/p8-us6/counter-test.csv` porte 8 altérations : `TObjDoor_model` typé `NjsTexList *`,
`TObjDoor_texlist` typé `TBinModel *`, `game_random_seed_copy` déplacée sur 8C5281F4, `language` en `u8`,
`bgm_active_adxt` en `u16`, une valeur fausse dans la note de `section_id`, `TRaderMapCore_model`
renommée et typée `NjsTexList *`, `lobby_list_menu` typée `TWindowMessage *`. Sortie :
`check_globals: ECHEC (77 erreurs)` (`counter-test.log`) :

- 2 globales incohérentes (`textures` d'un modèle hors de la RAM) ;
- 71 relations fausses : `TObjDoor_model` et `TObjDoor_texlist` (13 dumps chacune), le modèle du radar
  typé liste (23), la graine et sa copie (22) ;
- 2 notes fausses et 2 erreurs de largeur (`language` : accès `{4: 55}`, `bgm_active_adxt` : `{4: 14}`).

Une seule altération passe : `lobby_list_menu` typée `TWindowMessage *`. La fenêtre est nulle dans les
23 dumps ; le type ne repose que sur la fonction qui la crée. Le premier essai de contre-épreuve a aussi
montré que l'échange modèle ↔ liste de textures pouvait passer quand le bloc qui suit une liste ressemble
par hasard à un `TBinModel` : la relation exige depuis des drapeaux inférieurs à 0x10000.

## 5. Application dans Ghidra

Test sur la copie `build/ghidra-p8-6`, journaux `build/p8-us6/apply-globals-{1,2}.log` :

```
ApplyGlobals: 20 champs _pad_ de globals.h rendus indefinis
ApplyGlobals: globals.h: 45 types copies dans /globals.h; tailles annotees conformes: 32, divergentes: 0
ApplyGlobals: types: 213 crees, 186 deja en place; labels: 213 crees, 186 deja en place, 0 conserves (USER_DEFINED/IMPORTED d'un autre nom)
ApplyGlobals: 399 appliques {certain=52, probable=347}, 0 ignores {}
```

Le second passage donne `types: 0 crees, 399 deja en place; labels: 0 crees, 399 deja en place` : le
script reste idempotent. Les notes ne contiennent ni virgule ni guillemet.

### 5.1 Mesure sur l'export complet

Avant : `build/decomp`, l'export de fin de phase 7. Après : export complet de `build/ghidra-p8-6` après
`ApplyGlobals.java`, dans `build/p8-us6/decomp` (`ExportDecomp: 19334 decompiled, 0 failed, 54 files`).
Comptage par `build/p8-us6/count.py` (identifiants hors commentaires ; jetons `DAT_`/`PTR_` qui finissent
par l'adresse d'une nouvelle globale) :

| | Avant | Après |
|---|---|---|
| occurrences des 213 nouveaux noms | 9 (homonymes : `section_id`, `language`…) | 2 742 |
| jetons bruts aux 213 adresses | 2 573 | 23 |

Les plus fréquents : `language_text` (464), `battle_rules` (112), `lobby_message_window` (92),
`lobby_list_menu` (84), `lobby_prompt_window` (83). Exemples (après) :

```c
// TPhotonGolla_ctor (avant : *(void **)(*(int *)(DAT_8c4ebe80 + 0x42c) + 0x48))
  this->model = pm_mdl_model->models[4].object;
  this->texlist = pm_mdl_model->models[4].texlist;

// battle_rules_apply_quest_rules (avant : battle_rules_set_lives(&DAT_8c42d95c,*(int *)(DAT_8c528028 + 0x18)))
    battle_rules_set_lives(&battle_rules,quest_battle_rules_ptr->lives);

// TLobby_ctor (avant : DAT_8c428d58 = 0;)
  leader_slot = 0;
```

## 6. Impasses et points ouverts

- **Adresses très référencées sans rôle établi**, laissées en `DAT_` : 8C527F40 (77 fonctions ; nulle
  dans les 23 dumps, testée avec la garde 8C2EE530 et `is_in_quest` : drapeau de mode, sens non établi),
  8C428D80 (52 ; vecteur écrit par les fonctions de lumière de zone 8C0142D8/8C014498 et passé à
  `njCalcVector` par les classes anonymes vt8C26C6A0…vt8C26C72C : structure à établir),
  8C4EC940 (52 ; tampon de texte de 0x200 octets partagé par `TFontSmallTask` et `window_ctrl_set_message_text`),
  8C4794F0 (46 ; mode de dessin des armes, 0…4, lu par les `TItemWpn*_v57`), 8C4EC4E8/8C4EC4EC (pointeurs
  vers les fichiers de sauvegarde VMU, champs +0x3204… non établis), 8C4EC020 (TObject parent des fils de
  quête et des PNJ, nul dans les dumps : rôle exact non établi), 8C47FAC8/8C47F984 (mode et structure
  `NJS_CAMERA` de la caméra : layout à établir), 8C4809C0 (structure passée à 8C0E7A84 avec la variante
  de carte).
- **Modèles laissés de côté** : les 9 listes de textures de 8C346568…8C346588 (dans le `.data`, écrites
  par la fonction anonyme 8C2421E8 avec `biri_ball.bml` : mini-jeu non identifié) et 8C527EC8 (même
  fonction) ; 8C4F37E4 (second chargement de `charamakingmot.bml` par 8C1C2FD8, lecteur 8C1C400C
  anonyme) : pas de nom non vague.
- **Sous-objets des modèles** : beaucoup de fonctions `X_load_assets` rangent aussi
  `models[i].object` ou un nœud (`object_tree_get_node`) dans des globales voisines (8C47A704…8C47A73C pour
  `TObjDoor`, 8C477D24 pour `TObjEneLappy`…). Elles sont nommables par la même méthode, avec le rôle du
  sous-objet lu chez leurs lecteurs : prochaine étape naturelle.
- **Caches de paramètres de combat par variante** : les fonctions de chargement des ennemis à variantes
  allouent des tableaux de 3 pointeurs (`new[0xC]`, 8C4732E0…EC pour `TObjEneShark`, 8C480960…6C pour
  `TObjEneBeast`, 8C480980… pour `TObjEneDimedian`), comme `grass_assassin_bp_attacks` en phase 6. Non
  traités : il faut lire l'indice BP de chaque variante.
- **Fenêtres du lobby** : nulles dans les 23 dumps ; seul le code les établit (et la contre-épreuve montre
  que le type exact n'est pas contrôlé).
- **Pointeurs pendants** : les 22 modèles des PNJ ne sont contrôlés que comme adresses (§2.1).
- **`8C42D664`/`8C42D668`** (réserve de matrices de 0x1900 octets et son curseur) : le curseur pointe
  dans le `.bss` (8C42EA80…) et non dans la réserve ; rôle exact non établi.
