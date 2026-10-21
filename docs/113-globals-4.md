# 113 — Globales, cinquième passe : globales du jeu par leurs écrivains et lecteurs (phase 26, US2)

_2026-10-21. Tâche T003 de `specs/025-units-game-globals/tasks.md` (SC-002). Suite de
[111](111-globals-3.md) : formats, provenance `analysis`, contrôles et règle des dumps patchés
([84](84-newserv-patched-dumps.md), [85](85-dumps-audit.md)) inchangés._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 1 706 | **2 122** (+416) |
| — dont `analysis` (jeu) | 397 | 813 (+416) |
| confiance des nouvelles | — | 416 `probable`, 0 `speculative` |
| jetons `DAT_8c…` de l'export (hors commentaires) | 27 459 | **20 267 (7 319 adresses)** |
| accès `DAT_` couverts (base : fin de phase 24, 45 109 jetons) | 39,1 % | **55,1 % (24 842 jetons)** |
| `check_globals.py` | OK | **OK** (0 erreur) |
| `ApplyGlobals.java` | — | 2 122 appliquées, 0 ignorée |
| `ExportDecomp` (copie `build/ghidra-p26-2`) | 0 échec | **0 échec (20 009 fonctions)** |
| échantillon (graine 2026) | — | **18/20** (2 noms trop précis corrigés) |
| `check_proofs_symbols.py` | — | aucune contradiction sur les globales |

SC-002 (≥ 400 globales du jeu nouvelles, ≥ 50 % des accès, contrôle vert, échantillon ≥ 18/20) :
**atteint**.

Mesure : jetons `\bDAT_8c[0-9a-f]{6}` hors commentaires (`build/p26-us2/scan.py`). La base est
l'export de fin de phase 24 (`git archive 992c15f build/decomp`) : 45 109 jetons avec ce
comptage (docs/111 en comptait 45 248, commentaires compris pour une part ; l'écart est de 0,3 %).
Couverture = 1 − restant / 45 109. Restant mesuré sur l'export complet de la copie après
`ApplyGlobals.java` (`build/p26-us2/decomp-final`).

## 1. Méthode

Scripts recréés sous `build/p26-us2/` (non versionnés) :

1. `scan.py` : pour chaque adresse `DAT_8c…` de l'export, nombre de jetons, fonctions qui la
   citent, affectations (`DAT_x = …`, `|=`, `+=`…). Les commentaires `/* … */` sont exclus (des
   notes de fonctions citent des `DAT_`).
2. `profile.py` : dans la baserom, chaque chargement `mov.l @(disp,pc),Rn` d'une adresse de
   données ; le registre est suivi sur dix instructions (`add #imm,Rn` compris) et chaque accès
   (`mov.b/w/l`, `@(disp,Rn)`, `fmov.s`, indexé `@(r0,Rn)`) est rangé à l'adresse visée. Donne la
   largeur et le type flottant.
3. `dossier.py`, `show.py`, `near.py` : fiche par adresse (écrivains, lecteurs, contexte), lignes
   d'une adresse, adresses voisines référencées (bornes des tableaux).
4. Saisie à la main dans `game.txt` (`adresse|nom|type|rôle`), triée par nombre d'accès, zone
   `.bss` du jeu d'abord (13 262 jetons restants), puis quelques variables de `.data`.
5. `gen.py` : ligne CSV `analysis`/`probable`. La note porte la valeur de `pso-ram.bin` (dump
   vierge), le rôle lu dans le code, les écrivains (nom et adresse), des lecteurs, le nombre
   d'accès et les largeurs. Contrôles : nom libre (ni globale ni fonction), alignement,
   chevauchements. `[?]` borne un tableau par la prochaine adresse référencée.
6. `apply.sh` : copie vierge de `build/ghidra-p26-2` restaurée, `ApplyGlobals.java`, puis
   `ExportDecomp.java` vers `build/p26-us2/decomp-<essai>`.

Règles de nommage :
- un nom vient du code : écrivain (`= load_rel_file("ShopMes_….rel")`, `= __nwa__FUl(0x48)`,
  `= this` dans un ctor), appel de bibliothèque qui fixe le rôle (`njCnkSetSimpleLightColor`,
  `njCnkSetAmbient`, `ADNS_ReleaseTicket`, `PSOV2Encryption_init`), bornes de boucle, chaînes ;
- convention `<Classe>_texlists` / `_model` / `_bp_*` pour les ressources chargées par
  `<Classe>_load_assets`, comme les globales de modèle existantes ;
- aucun nom ne repose sur une valeur de dump : `[7]` classe les 416 « indépendantes ».

Types :
- largeur du profil : `u8`, `u16`, `u32`/`s32` (`s32` si comparaisons signées ou -1), `f32` si
  `fmov` ;
- pointeur `void *` quand la valeur est déréférencée ; `THeap *`, `TBinModel *`,
  `NjsTexList *`, `u32 *`, `char *` quand le code le montre ;
- blocs de statiques en tableau, ce qui couvre aussi les champs : `tech_level_params`
  (`u32[16]`, rendu par `tech_get_level_params`), `snd_se_slots` (`u32[54][8]`, boucle 0x36 de
  `snd_system_init`), `area_dispatch` (`s32[7]`, structure `AreaDispatch` de l'unité prouvée
  `areas_8C0E792C`), `bank_items` (`u32[60][6]`, boucle 0x3C de `bank_clear`), `light_list_entries`
  (`u32[32][11]`) suivi de `entity_light_entries` (`u32[8][11]`), `chara_model_cache`
  (`u32[16][235]`, boucle de `TCMCharacter_ctor` jusqu'à 8C47F62C), `dhc_packet` (`u8[1500]`),
  `ua_http_response` (`u8[4096]`, octet 8C51D7FF référencé), `simple_mails` (`u8[8][180]`),
  `lobby_player_names` (`char[12][16]`, `memset 0xC0` puis `strncpy` par slot) ;
- `.data` : scalaires seulement (le contrôle de constance interdit un tableau modifié).

Les dumps ont corrigé deux essais : `set_evt_script_pc` (valeurs 6 ou 0xC : un décalage, devenu
`set_evt_script_pos` `u32`) ; `mdm_scif_comm_state_flag` (largeurs 1 et 4 mêlées, retirée).

## 2. Familles (416)

| Famille | Exemples |
|---|---|
| ressources d'objets (`_texlists`, `_model`, `_material`, `_bp_*`, `_move_params`) | 45 : `TODoorAncient01..09`, `TOFenceAncient01..04`, `TOKey*`, `TObjEneBeast_move_params`, `TBoss1Dragon_bp_stats` |
| IME japonais (`ask_*`, `comkan_*`) | `ask_cur_segment`, `ask_segments` (`u32[79][7]`), `ask_candidate_page_*`, `ask_dic_file` |
| réseau (DHCP, PPP, SCIF, UA, SSL, SHA-1) | `dhc_udp_socket`, `dhc_packet`, `pp_com_port`, `mdm_scif_*`, `ua_tcp_socket`, `sha1_a..e` |
| lumières, brouillard, scène | `light_dir_*`, `light_color_*`, `light_ambient_*`, `fog_ctrl_*`, `scene_*_rel_buffer` |
| boutiques, banque, objets | `shop_player_level`, `shop_section_id`, `shop_tool_items`, `bank_items`, `bank_meseta`, `item_drop_pt_data` |
| quêtes, téléchargement, VM | `quest_dat_buffer`, `quest_list_online`, `vm_quest_cipher` (`u32[58]`), `quest_floor_designation` |
| interface, frontend, titre | `window_screen_limit_*`, `window_depth`, `frontend_next_screen`, `title_menu_state` |
| son | `snd_se_slots`, `snd_bgm_volume*`, `snd_bgm_fade_*`, `snd_bgm_archive` |
| mode challenge, lobby | `cmode_*`, `challenge_mode_ctrl`, `lobby_ball_score0/1`, `lobby_error_shown` |
| compteurs de nœud des rappels de dessin | `berura_fist_node_index`, `canadin_node_index`, `grass_node_index`… |

Par type : 170 pointeurs, 84 `u32`, 77 `s32`, 46 tableaux, 20 `f32`, 11 `u8`, 8 `u16`. Par zone :
399 dans le `.bss` du jeu, 17 dans `.data`.

## 3. Contrôles

`tools/check_globals.py` (inchangé) :

```
[2] globals.csv: 2122 globales (certain 52, probable 2070, speculative 0), 0 erreurs de format
[3b] relations entre globales: 2505 verifications, 0 erreurs
[4] valeurs citees dans les notes: 2480 (2120 d'un dump vierge), 0 fausses
[7] 2122 globales: independant 2116, vierge 6, patche 0
[6] largeur des acces aux 1263 globales scalaires: 8629 acces, 0 globales en desaccord
check_globals: OK (0 erreurs)
```

Pipeline (`build/p26-us2/apply.sh final`) : `ApplyGlobals: types: 416 crees, 1706 deja en place;
2122 appliques, 0 ignores` ; `ExportDecomp: 20009 decompiled, 0 failed, 54 files`. Un premier essai à 257 globales donnait déjà
21 937 jetons restants (51,4 %) et 0 échec.

`check_proofs_symbols.py` : aucune contradiction ne touche les globales. Deux contradictions
ouvertes concernent des fonctions (8C0F416C, 8C161CEC : nom générique appliqué, preuve d'unité
récente) ; elles relèvent du chantier des unités.

Noms locaux des sources d'unités : 137 adresses nommées ici portent un `// @sym` local dans
`tests/mwshc/units/` (souvent `g_8C…`, parfois un rôle : `demo_mode`, `set_data_table`,
`shop_difficulty`… identiques). Ces noms ne sont pas contrôlés ; l'agent principal peut les
aligner.

## 4. Auto-contrôle : 20 globales tirées au hasard (graine 2026)

`random.Random(2026).sample` des 416 nouvelles lignes triées par adresse
(`build/p26-us2/verify.py`). Pour chacune : les fonctions dont le littéral charge l'adresse
(profil), les largeurs, puis la relecture du rôle dans l'export.

| Globale | Relecture | OK |
|---|---|---|
| 8C477864 `load_bml_part_index` `s32` | `LoadBmlExec` seul : 0 puis +1, indice des entrées de 0x10 de `+0x42C` | oui |
| 8C4E87C4 `TOBarrierEnergy01_texlists` | `__nwa__FUl(0xC)` dans `load_assets` ; mot 0 lu par le ctor | oui |
| 8C4ECDE4 `item_models_afs` | créé par `item_models_load`, vtable +0x18 méthode +8 à la libération | oui |
| 8C4ECE1C `item_texture_afs_reader1` | créé par `item_texture_afs_create`, libéré pareil | oui |
| 8C513F64 `pp_lcp_option_type` `u8` | `PP_pullup(…, &x, 1)` puis `mov.b` dans `pp_lcp_option`/`check` | oui |
| 8C472CD4 `ssl_heap_buffer` | `malloc9(0x40000)` dans `dricas_ua_query`, `free9`, mot 0 mis à 0 par `ssl_heap_init` | oui |
| 8C47F724 `demo_record_size` | 0 à l'init, borne 0x20000 du tampon de 0x20000 | oui |
| 8C5009EC `ask_dic_word_count` | mot 16 bits de l'en-tête ; « nombre de mots » non établi | **non** → `ask_dic_header_word` |
| 8C503000 `dhc_use_request` | `= param_2` de `dhc_start`, testé par `dhc_build_discover` ; rôle non établi | **non** → `dhc_start_param` |
| 8C4F36A8 `window_screen_limit_x` `f32` | `fmov` ; `= 8C47FAE8 × 32.0` ; bornes des bulles | oui |
| 8C4EBEA0 `item_list_walk_player` | `= arg2` puis passé comme `TObjPlayer` à `player_on_item_unequipped` | oui |
| 8C527EC8 `lobby_toys_model` | `= m` dans `lobby_toys_load_assets` ; dessiné par `TLobbyBall_render` | oui |
| 8C4F3A80 `quest_bgm_override` | écrit par `TQuestBgmCtrl_ctor/dtor/run_task`, testé ailleurs | oui (renommé `quest_bgm_active`, plus neutre) |
| 8C4F2D8C `dark_falz_type3` | `= TBoss4DarkFalz_create_type3`, passé à `TBoss4Type3_recv_actions_6x19` | oui |
| 8C516BC0 `message_log_heap` `THeap *` | passé à `THeap_heap_free` | oui |
| 8C51D808 `ua_dns_ticket` | -1 à l'init, `ADNS_ReleaseTicket` | oui |
| 8C5179AC `sha1_d` | `= c` dans `sha1_round_f1` ; rotation des variables | oui |
| 8C4ECD94 `tool_random_rel` | `load_rel_file("ToolRandom.rel")` | oui |
| 8C516F00 `vm_quest_data_buffer` | `syFree_wrap` puis 0 ; lu par `save_data_file` | oui |
| 8C51C800 `ua_http_response` `u8[4096]` | `ua_build_post_request`, `ua_get_header_value("Reject cause")` | oui |

**18/20.** Deux noms affirmaient plus que le code ; ils sont remplacés par des noms neutres.

## 5. Impasses

- **8C2EE530** (75 accès, `.data`) et **8C527F40** : 8C527F40 est nommée
  `challenge_mode_ctrl` (`= TChallenge_create()`), mais 8C2EE530 (garde testée avec elle) reste
  sans sens établi.
- **Caméra du jeu 8C47F984** (et 8C47F990, 8C47F998, 8C47F9AC, 8C47F9B4 : ~110 accès) : mélange
  `Angle`/flottants d'un `NJS_CAMERA` suivi d'autres champs ; type exact hors de portée tant que
  `sdk.h` n'est pas lu par `ApplyGlobals` (docs/111 §7).
- **Tableaux de `.data` modifiés** (`TBoss3Volopt` 8C31EB2C, `TCameraCtrl *` 8C30ED28) : le contrôle
  de constance interdit le tableau ; seuls des scalaires voisins sont nommés.
- **8C52A7A0/8C52A7A8/8C4F3C20/8C4F3C28** (numéro de série, clé d'accès) : rôles croisés entre
  `get_serial_number_buffer` et `online_begin_registration` non séparés.
- **Bornes de tableaux** : sans boucle, la borne vient de la prochaine adresse référencée, ce qui
  échoue si un élément est cité seul. Ces cas sont réduits à un scalaire (`ask_word_refs`,
  `csn_hit_info`, `city_season_models`, `ppp_link_state`).
- Vecteurs de travail des requêtes de collision (`csn_work_vec0..3`) : utilisés aussi par des
  ennemis (`TODragonfly`, `TOBoss4Bird`) ; nom de rôle du module de collision.

## Fichiers

- `symbols/globals.csv` : +416 lignes (`analysis`, `probable`, note `docs/113`).
- `docs/113-globals-4.md` : ce document.
- `docs/45-codegen-patterns.md` : inchangé (aucun idiome SH-4 nouveau).
- Travail non versionné : `build/p26-us2/` (`scan.py`, `profile.py`, `dossier.py`, `show.py`,
  `near.py`, `game.txt`, `gen.py`, `est.py`, `verify.py`, `apply.sh`, exports `decomp-*`,
  `ghidra-pristine`).
