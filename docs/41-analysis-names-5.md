# 41 — Noms par lecture du code, lecteurs G et H (phase 10)

_2026-10-17. Suite de [25](25-analysis-names.md), [29](29-analysis-names-2.md),
[32](32-analysis-names-3.md) et [37](37-analysis-names-4.md)._

## Résultat

| Lecteur | Plage | Noms | `probable` | `speculative` |
|---|---|---|---|---|
| G | < 8C150000 | 506 | 491 | 15 |
| H | ≥ 8C150000 (hors SDK) | 504 | 378 | 126 |
| **Total** | | **1 010** | 869 | 141 |

`symbols/analysis-names.csv` passe de 3 352 à 4 362 lignes. Aucun nom `pso-gc` ou `certain`
n'est touché, aucune adresse déjà nommée par analyse n'est reprise, et aucun nom structurel
`Classe_vNN` n'est pris : ceux-là relèvent des slots virtuels ([42](42-slot-names.md)).

Nouvelles clés de lecture :
- **G** : états `v93(this, état, étape)` des ennemis (étape 4 entrée, 0 mise à jour, 3 fin de
  motion, 5 sortie) ; phases +0x30A des `TObjEnemyCustom` (1 poursuite, 2 attaque, 3 attente,
  4 recul, 5 mort, 7 apparition, 8 retour) ;
- **H** : les tables de messages des comptoirs sont chargées dans le dump RAM (`*8C4EC720`
  ShopMes, `*8C4EC724` judgemes, `*8C4EC728` guilde), ce qui rend lisibles leurs états.

## Corrections faites à la fusion (agent principal)

- Contrôle de collision G ∪ H ∪ existant ∪ `function-names.csv` : 0 conflit d'adresse ou de nom.
- Notes de `TBoss1Dragon_on_6x10`, `_on_6x11`, `_on_6x12` (8C0675B0, 8C067610, 8C067680,
  phase 9) : elles disaient « +0x2BC = mot +6 ». Le SH-4 écrit en +0x698 (`mov.l lit(0x698)`
  en 8C0675C4), le champ `battle_stage` ; +0x2BC est l'attribut (signalé par G). Corrigé.
- Propositions laissées ouvertes (noms existants) : `shop_message_set_text` (8C22113C) lit la
  table judgemes de l'expert (H propose `judgment_message_set_text`) ; le ctor de
  `TObjDFEndMove` (8C2620D8) pose le nom de classe « TObjHexLine ».

## Relecture indépendante (agent principal)

Graine 11, 20 noms par lecteur, relus sur les notes puis, par sondage, sur l'export et le SH-4
(`sg_dpldr.bin` en 8C23FDCC, `TWindowMessage_create` en 8C1916A4, `TDeadSpot` en 8C24FB54) :
**G 20/20, H 20/20**.

## Notes des lecteurs

### Lecteur G (< 8C150000)

### Phase 10, US2 — lecteur G (< 8C150000)

#### Résultat

- **506 noms** dans `build/p10-us2/names.csv` (objectif : 500). Format de
  `symbols/analysis-names.csv` : provenance `analysis` ; **491 `probable`** et
  **15 `speculative`**.
- Les noms remplacent : 366 `FUN_`, 44 `propagation:ctor-init`, 39 `propagation:update-state`,
  32 `propagation:sdk-draw`, 17 `callgraph` (`*_wrap`), 3 `sdk-sound`, 2 `ctor-caller`,
  2 `release`, 1 `debug-print`.
- Aucun nom ne touche une ligne de `symbols/analysis-names.csv` ni de
  `symbols/sdk-analysis-names.csv`, ni un nom `pso-gc` ou `certain`. Aucune collision de nom avec
  `symbols/function-names.csv`, `functions.csv`, `method-names.csv`. Aucune collision (nom ou
  adresse) avec `build/p10-us3/names.csv` (lecteur H) au moment de la remise.
- Aucun nom structurel `Classe_vNN` (chantier US3).
- Pattern versé dans `docs/45-codegen-patterns.md` : **P7.8** (plus une ligne d'index).

#### Méthode

- Méthode des docs 25 / 29 / 32 / 37 (successeur du lecteur E). Lecture de l'export
  `build/decomp/*.c` et, au moindre doute, du SH-4 (`sh-elf-objdump`).
- Outils non versionnés dans le répertoire de travail de la session (`scratchpad/g/`) :
  `idx.py` (index des fonctions, appelants, candidats), `dump.py` / `view.py` (corps compactés et
  lignes d'appel), `st.py` / `st2.py` (empreinte des états `v93` : motions, SE, appels clés),
  `fp.py` (même empreinte pour les répartiteurs de phase), `add.py` (fusion de `b/*.txt` vers
  `names.csv` avec tous les contrôles : candidat, doublons, collisions, virgules).
- Candidats : fonctions de 8C010000 à 8C150000, hors libc (8C12B388..8C130810), hors SDK reconnu,
  hors méthodes nommées, dont le nom est `FUN_` ou une propagation faible.
- Sortie fusionnée par adresse : aucune dépendance aux noms visibles de l'export.
- Clés de lecture retenues :
  - Les états d'ennemis `v93(this, état, étape)` suivent un protocole fixe : étape 4 = entrée,
    0 = mise à jour, 3 = fin de motion, 5 = sortie (cohérent avec `TObjEnemy_set_phase`, qui
    appelle le slot 95 avec (ancienne; 5) puis (nouvelle; 4)).
  - Les `TObjEnemyCustom` (Gyaranzo, Dubchik, BalClaw, NanoDrago) partagent une numérotation de
    phases (+0x30A) : 1 poursuite, 2 attaque, 3 attente, 4 recul, 5 mort, 7 apparition,
    8 retour au point d'apparition. Sous-état +0x398 : -1 sortie, 0 entrée, 1.. suite.
  - Les états « recul » (flinch) effacent `game_flags` 0x200 ou appellent
    `TObjEnemy_clear_damage_state` en sortie : c'est le critère de nommage.

#### Familles

| Famille | Effectif | Contenu |
|---|---|---|
| Joueur (`player_*`, `TObjPlayer_*`) | ~62 | init du joueur, montée de niveau, stats dérivées, palette, apparence, bataille, sauvegarde d'état |
| États d'ennemis (`*_state_*`, `*_enter_*`) | ~75 | mort, recul, disparition, poursuite, attaque, retour, apparition, attaques propres (charge de Bringer, drain de TP, toile de Grass, techniques de Moja et du Sorcerer, missiles de Gyaranzo) |
| Autres ennemis et bosses | ~45 | Dragon (pilote, paramètres, pièces), Volopt (phases 1 et 2, pièces), Slime, Berura, Lappy, NanoDrago |
| Éditeurs de debug | ~30 | `TGroupSetEditor_*`, `TGroupEnemySetEditor_*`, `TFogEditor_*`, `TParticleEditor_*`, `TCameraEditor_*` |
| Scène, sets, étages | ~25 | `scene_*`, `floor_*`, `map_sets_*`, `map_states_*`, quête `.dat` |
| Rendu et Ninja | ~35 | `draw_*`, `motion_*`, `blend_mode_*`, `material_*`, quaternions, ombres |
| Techniques (`TTec*`) | ~19 | `TTec*_init_params` (14), RaFoie, Barta, Luker |
| Boutiques (`TShop*`) | 12 | automates des fenêtres d'achat, de vente et menus acheter / vendre |
| Fenêtres et HUD | ~10 | `TWindowCtrl_*`, `TWindowAddition_animate_rect`, `TWindowMessage_*` |
| Système, réseau, son, chargement | ~45 | boucle principale, PPP / LAN, `host_file_*`, `snd_*`, `TObjCMLoad*`, VMU |
| Petits utilitaires | ~25 | `int_*`, `vec*`, `angle_*`, `u32_test_mask` |

#### Impasses levées

- **États d'ennemis `v93` (impasse des phases 8 et 9)** : levée en partie. Le protocole d'étapes
  0/3/4/5 est établi. Sont nommés : 16 états de mort, 17 états de recul (dont 7 de
  `TObjEnemyCustom` et apparentés), 3 de disparition, 1 de retrait du nid, et les attaques reconnaissables (voir Familles).
- **Phase 7 des ennemis (8C0C2DC8)** : la phase 7 des `TObjEnemyCustom` est une apparition
  (particules, fondu 8C114B94 ou 8C0FC3A8, drapeau 0x4000000, sortie quand le fondu finit).
  Les quatre états sont nommés `*_state_appear`, en `speculative`. 8C0C2DC8 elle-même reste
  sans nom.
- **TNpcPlayer** : `TNpcPlayer_snap_to_leader` et `TNpcPlayer_check_leader_distance` sont nommés
  en `speculative` ; ils dépendent du nom de champ `leader_ctrl` (+0x78) de l'export, que je n'ai
  pas établi moi-même.
- **Boutiques** : les automates `TShopEquipmentListWindow` (7 états), `TShopEquipmentSellWindow`
  (2) et les menus acheter / vendre des trois séquences sont nommés à partir des contrôles
  (meseta, place, exigences). Les rappels +0x3A4 / +0x3A8 restent une impasse (ci-dessous).
- **Boucle principale alternative** : 8C115CB4 = `main_loop_run_frame_with_disc_check`.

#### Impasses

- **8C108AC4, 8C075040 / 8C075070** : paire Ninja 8C39EBD4 / 8C39EC04, toujours non identifiée.
- **8C0DB880** (contour de fenêtre) : champ +0x64 de `TWindowBase` non établi.
- **8C0261F8 / 8C0262A0** (palette) : lus et retirés. 8C0261F8 rend « désactivé » pour
  l'emplacement 1 mais le bit d'utilisabilité pour les autres. Le sens se contredit (déjà noté
  par E).
- **8C01372C, 8C027784, 8C04ACCC** : sens toujours non établi.
- **Mode 14 (8C0EADD0 / 8C0EAE4C / 8C0EAF0C)** et **rappels de vente** (8C1068E0, 8C1068FC,
  8C112CEC, 8C112D08, 8C1131EC, 8C113208) : sans changement.
- **8C0B5BAC / 8C0B5E58** : non lus.
- **Commande 3 de la boîte aux lettres hôte** (8C10585C ; Save des éditeurs et
  `fog_entries_load`) : sens ambigu.
- **Variantes `TParticleCtrl_create_*`** : le drapeau du ctor reste inconnu.
- **États d'ennemis non nommés** : Wolf (attaques 1, 5..0xE), Bm3Fly (0..5), Shinowa (1..10),
  Re4Bit (1..3, 6), Sorcerer (2, 3, 6), Berura (1..9 sauf 5 et 10), DeRolLe (toute la table),
  Dragon (sauf mort, roar non retenu). Les SE et motions sont lisibles, pas le rôle précis.
- **Slime** (table 8C315E94) : seuls 3 pointeurs de membres sont nommés ; l'appariement
  état ↔ entrées de la table n'est pas sûr (entrées `LAB_` sans fonction).
- **TLightEditor** (8C133D88..8C1346E0) : édition de vecteurs, champs non identifiés.
- **8C09AE74 .. 8C09B130** (code de série / contrôle du personnage) : non nommés.
- **Modes de mélange (5, 7) / (5, 6)** (8C0C56AC, 8C0C56C8) : constantes Ninja non vérifiées.
- **8C01C2C8 / 8C01C380** : bascule de mode vidéo (0x2007A / 0x38) ; le sens de 8C42D638
  (1 avec 0x2007A) n'est pas établi (VGA ? PAL ?).
- **Glissements avec sonde d'obstacle** (8C05AF34, 8C05AFCC, 8C05B1C0, 8C05AE2C, 8C05B0F4) :
  cinq variantes proches, non distinguées.

#### Corrections proposées hors de ton fichier

- **TBoss1Dragon_on_6x10 / _on_6x11 / _on_6x12** (8C0675B0, 8C067610, 8C067680,
  `symbols/analysis-names.csv`) : les notes disent « +0x2BC = mot +6 ». Le SH-4 écrit en +0x698
  (étape `battle_stage`). +0x2BC est le champ d'attribut (1 Native, 2 A.Beast, 4 Machine,
  8 Dark), lu par le calcul de dégâts.
- **TObjEneDf2Bringer_v70** : l'appel 8C0F5710 (`TObjEneDf2Bringer_target_attacker`) montre que
  le slot 70 est la réaction aux dégâts (vise le dernier agresseur).
- **Champ +0x388 du joueur** : posé par `TObjPlayer_init_8C021638` (type < 4 → +0x308 = 1).
  C'est un type de joueur, distinct de +0x380 (`player_get_body_kind`).

#### Hypothèses fragiles

- Constantes Ninja de mélange (mémoire, non vérifiées) : 8 SRCALPHA, 6 INVSRCALPHA, 10 ONE ; les
  noms `blend_mode_set_alpha` / `blend_mode_set_additive` en dépendent.
- `TObjPlayer_init_body_kind` / `player_get_body_kind` (+0x380 : 0 homme, 1 femme, 2 FOmarl) :
  le rôle exact (jeu de motions ?) n'est pas prouvé.
- `player_is_slowed` / `player_is_confused` : bits 8 / 0x10 de `game_flags`.
- Noms d'attaques d'ennemis : `TObjEneMe1Canadin_state_ram_attack` (PV mis à 0 en fin),
  `TObjEneRe2Flower_state_shoot_bomb`, `TObjEneRe2Flower_state_cast_curse`,
  `TObjEneDf2Bringer_state_rush`, `TObjEneDf2Bringer_state_tp_drain`.
- `TObjEneBm3FlyNest_state_release_carry_flies` (speculative).
- `TOKurage_*`, `host_file_*`, `TBoss1DragonEffTail_enable_sweep / _disable_sweep`
  (speculative).
- `*_state_appear` (quatre, speculative) : le « fondu » de 8C114B94 est déduit des valeurs
  (-1, 0) et de la fin pilotée par la méthode +0x1C.
- `frontend_route_by_vmu_state`, `create_table_child_count_any_area`,
  `TObjCMLoadAfsTextureReq_find_afs_index`, `nj_object_tree_is_relocated` (speculative).

#### Globales et champs candidats

| Adresse / champ | Rôle proposé | Indice |
|---|---|---|
| 8C473540 | table des drapeaux de set (6 × 0x6E) | set flags |
| 8C317028 | boîte aux lettres d'E/S hôte (1 charger, 2 sauver, 4 taille, 3 ?) | `host_file_*` |
| 8C4E5D58 / 8C4E5D5C | variante de BGM | `snd_bgm_*` |
| 8C45C90C | sections de scène = pièces (pas 0x3C) | `scene_*` |
| 8C47FF40 | lecteur de motion | `motion_*` |
| 8C4E65D0 | racine des porteurs de REL | `rel_holders_delete_all` |
| 8C42D638 | indicateur de mode vidéo (1 avec 0x2007A) | 8C01C2C8 / 8C01C380 |
| 8C47BB6C | cache de personnages | `chara_cache_*` |
| 8C4EA958 | nombre de chargements de modèles en cours (au plus 2) | `TObjLoadGmPlNjReq_*` |
| 8C31B52C | décalage X du point d'ancrage du PNJ | `TNpcPlayer_snap_to_leader` |
| entité +0x2BC | attribut (1 / 2 / 4 / 8) | `entity_set_attribute_*` |
| entité +0x394 / +0x390 / +0x39C | état d'IA ; phase demandée ; phase précédente | `enemy_set_ai_state`, phases `TObjEnemyCustom` |
| entité +0x398 | sous-état de phase des `TObjEnemyCustom` (-1 / 0 / 1..) | états `*_state_*` |
| joueur +0x374 / +0x378 / +0x380 / +0x388 | classe ; race ; type de corps ; type de joueur | init du joueur |
| joueur +0x5B8 | contrôle d'apparition | `player_appear_ctrl_*` |
| joueur +0x750 | compteur borné 0..99 (fenêtres d'objets) | `int_*_0_99` |
| `TShopEquipmentListWindow` +0x24 / +0x30 / +0x34 / +0x4C | état ; menu ; liste ; article équipable | automate de boutique |

#### Auto-contrôle graine 2026

`random.seed(2026)` puis `random.sample(lignes, 20)` sur le fichier final (506 lignes). Chaque
ligne est relue contre l'export et, pour les cas douteux, contre le SH-4.

- Échantillon : 8C027064, 8C057184, 8C08FFD8, 8C13A808, 8C0927F4, 8C0C3CC8, 8C10F0E8, 8C02656C,
  8C1184AC, 8C03B5F4, 8C11ACE8, 8C0B99C0, 8C0C29C8, 8C0A2898, 8C076238, 8C0FA480, 8C0AF604,
  8C09ECF8, 8C109B68, 8C0DB3A0.
- **20 / 20 noms confirmés.** Deux notes contenaient un détail inexact, corrigé avant la remise :
  8C11ACE8 (quatre `njDrawSprite3D`, pas deux) et 8C03B5F4 (+0x388 est un type de joueur, pas un
  type de corps).
- Un premier tirage (sur 508 lignes, avant retrait de 8C0261F8 / 8C0262A0) avait donné 20 / 20 ;
  la note de 8C09E20C y a été précisée (création par `enemy_set_entry_find_and_create`).

### Lecteur H (≥ 8C150000)

### Lecteur H (phase 10, US2) — fonctions ≥ 8C150000 nommées par lecture du code

_2026-10-17. Plage : fonctions du jeu d'adresse ≥ 8C150000 (`game_text` jusqu'à 8C26C140 et
`sinit_text`), hors SDK (`sdk-matches.csv`, zone `sdk_text`), hors îlots `range:` de
`source-layout.csv`, hors `method-names.csv`, hors noms `certain` ou `pso-gc`, hors lignes de
`analysis-names.csv` et `sdk-analysis-names.csv`. Le lecteur G traite < 8C150000._

#### Résultat

- `build/p10-us3/names.csv` : **504 noms**, tous `analysis`. **378 `probable`** et
  **126 `speculative`**. Le fichier est trié par adresse, au format de
  `symbols/analysis-names.csv`. Les notes n'ont ni virgule ni `|` (`;` sert de séparateur,
  `OU=` remplace `|=`).
- Aucun nom `certain` : aucune chaîne de debug ne nomme la fonction elle-même.
- **460 fonctions `FUN_`** nommées et **44 noms faibles remplacés**. Ce sont des noms propagés à
  suffixe d'adresse (`X_update_<ADDR>`, `X_set_state_<ADDR>`, `draw_sprite_<ADDR>`,
  `draw_polygon_<ADDR>`). Exemples :

  | Adresse | Ancien nom | Nouveau nom |
  |---|---|---|
  | 8C18C3A0 | TWindowMainMenu_update_8C18C3A0 | TWindowMainMenu_handle_confirm |
  | 8C18C890 | TWindowMainMenu_update_8C18C890 | TWindowMainMenu_handle_back |
  | 8C1DD9D4 | TWindowChat_update_8C1DD9D4 | TWindowChat_poll_keyboard |
  | 8C1A40E0 | TWindowSubItem_update_8C1A40E0 | TWindowSubItem_apply_action |
  | 8C1A5EDC | draw_sprite_8C1A5EDC | display_test_draw |
  | 8C1C3D90 | draw_polygon_8C1C3D90 | char_info_panel_draw_box |
  | 8C1E86E4 | TObjWarpBoss_update_8C1E86E4 | TObjWarpBoss_update_warp_permission |
  | 8C22DFC0 | TQuestVmDownLoadServer_update_8C22DFC0 | TQuestVmDownLoadServer_open_drive_select |
  | 8C26AD3C | TAdHunLicence_update_8C26AD3C | TAdHunLicence_leave_after_choice |

  La liste complète des 44 remplacements se retrouve en comparant le fichier avec
  `symbols/function-names.csv`.
- Je n'ai remplacé aucun nom structurel `Classe_vNN`, aucun nom `create` de `ctor-caller` ni
  aucune enveloppe `_wrap` triviale.
- Contrôles finaux (script, fin de session) :
  - identificateurs C valides ; aucun doublon interne ;
  - aucune collision de nom avec `function-names.csv`, `functions.csv`, `analysis-names.csv`,
    `sdk-analysis-names.csv`, `method-names.csv` ni `build/p10-us2/names.csv` (lecteur G au
    moment du contrôle) ;
  - aucune adresse déjà présente dans ces fichiers ni dans `sdk-matches.csv`.

  **À refaire à la fusion** : le lecteur G et l'US3 (`symbols/slot-names.csv`) travaillaient
  encore.

#### Méthode

Méthode des docs 25, 29, 32 et 37. Les outils sont repris du lecteur F et réécrits dans le
scratchpad (non versionnés) :

- `idx.py` : index de l'export `build/decomp` et des appelants ;
- `rank.py` : candidats « faibles » : `FUN_`, suffixe `_8Cxxxxxx`, `_wrap` hors verrous ;
- `dump.py` / `peek.py` : lecture par voisinage, avec les `language_text` résolus dans le dump
  RAM ;
- `calls.py` : résumé appels / chaînes / textes / appelants ;
- `add.py` : validation des lots `b/bNN.txt`.

Deux outils sont nouveaux :

- **`shopmes.py` / `msgs.py` (nouvelle source d'indices).** Les tables de messages des
  comptoirs sont chargées dans le dump RAM `pso-ram.bin`. Ce sont `ShopMes_<langue>.rel`
  (`*8C4EC720`), `judgemes` de l'expert (`*8C4EC724`) et les textes de la guilde des chasseurs
  (`*8C4EC728`). `msgs.py` remplace chaque `shop_message_show(n)`, `shop_message_show_guild(n)`
  et `shop_message_set_text(n)` par le texte anglais. Les menus `*DAT_8c4ec720 + k` sont résolus
  aussi. Les états des comptoirs (banque, guilde, expert, boutiques) deviennent lisibles.
- **`cand_score.txt`** : les candidats sont classés par nombre d'appels nommés et de chaînes.
  J'ai lu d'abord les fonctions « riches », puis les voisinages 8C150000–8C26C140 et
  `sinit_text`.

Ordre de lecture :

1. balayage par voisinage avec un corps court ;
2. candidats à score élevé (VMU, Dark Falz, frontaux) ;
3. noms propagés à suffixe ;
4. passe ciblée sur les messages des comptoirs ;
5. `sinit_text`.

L'export, le SH-4 (`sh-elf-objdump`), `baserom.bin` et le dump RAM ont suffi. Je n'ai pas
utilisé Ghidra : aucun script headless n'a tourné, ni sur `build/ghidra` ni sur la copie
`build/ghidra-p10-3`.

Pour docs/45, un essai `tools/mw_compare.py` a été fait dans le scratchpad (source non
versionnée).

#### Familles (effectifs approximatifs)

| Famille | Noms | Indices principaux |
|---|---:|---|
| Objets (`item_*`, `shop_*`, `bank_*`) | ~70 | Générateur (`item_drop_*_in_area` après `item_drop_resolve_area`), prix (`item_compute_price`), étoiles (`item_get_star_count`), noms (`item_get_name` / `_special_name`), facteurs d'ensemble (`*_get_set_bonus_factor`), drapeaux d'usage (`item_test_usage_flags` : 8 équipable, 2 utilisable, 4 nourriture de mag, 1 bloqué). Boutiques : tirage du spécial et des attributs par tranches de niveau (`shop_weapon_roll_*`, `shop_*_level_bracket`), file de largage (`item_drop_queue_add*`) |
| Comptoirs (guilde, banque, expert, boutiques) | ~45 | Textes résolus dans le dump : `THunterGuildSeqOffline/Online_*`, `hunter_guild_*_on_*` (rappels), `TCheckRoomSequence_*_menu`, `TShopJudgmentItemWindow_handle_*`, `TShop*ListWindow_*`, `TShopKeep/GetItemWindow_*`, `TQuestListOnline/VM_*` |
| Dark Falz (`TBoss4DarkFalz_*`, `TBoss4Type1/2/3_*`) | ~34 | États d'entrée et de mise à jour reconnus aux objets créés : `TObjDFDemo0..5`, `TObjDFEnding`, `TObjDFUsoTower`, `TBoss4Uro`, `TBoss4Bishi`, `TObjDFJisin`, `TObjDFRecover`, `TObjDFTenchuFuru`, `TObjDFHorming`, `TTecGrants`, `TTecMegid`, `TTecRaBarta`/`RaFoie`, `TObjDFYutai`. Aussi la récompense (`TBoss4DarkFalz_award_defeat`), le drain de PV (`darkfalz_drain_player_hp`) et la table `sinit_TBoss4DarkFalz_state_handlers` |
| Sauvegardes VMU (`char_file_*`, `guild_card_*`, `system/sysfile`) | ~12 | Variantes de sauvegarde de PSOV2_MAIN_DATA / PSO______SYS (`char_file_save_to_vmu`, `_after_item_drop`, `_battle_mode`, `_with_system_file`, `_on_checksum_reply`), `char_files_init` au démarrage, conversion du fichier de cartes 0x1550 |
| Écrans frontaux (`start_menu_*`, `serial_*_screen_*`, `TAd*`, `game_mode_NN_init`) | ~35 | Entrées de `game_mode_table` (modes 2, 8, 10..13, 28, 32). Mode 10 = menu de démarrage (NEW GAME / DRESSING ROOM). Écrans d'enregistrement du numéro de série. Conversion PSO v1 (`TAdPSOPlay`, `TAdHunLicence`) |
| Test d'affichage (`display_test_*`) | 9 | Mode 19 de `game_mode_table` (et au démarrage si 8C42D638 == 1) : textures `f128_adpic*` / `f256_paltest*`, question « Was the image displayed correctly? » |
| Programme externe (`dp_program_*`, `boot_*`) | 7 | `*_dp.BIN` dans NarowBand, `maigo.bin`, `sg_dpldr.bin` ; `system_shutdown` puis chargement (8C008300) |
| Fenêtres de jeu (`TWindowSub*`, `TWindowMainMenu_*`, `TWindowChat_*`, `TWindowHelpItem_*`, `TWindowComCard_*`) | ~60 | `language_text` résolus (« Purpose », « Sort », « Options », « Type », « Techniques », « Registered Symbols », « Total EXP »…). Pages de l'état (`TWindowSubStatusDisp_build_*_page`). Menu principal (confirmer, retour, animation) |
| Mode challenge / bataille (`cmode_*`, `battle_*`, `TPlayerBattleCtrl_*`) | ~25 | Tombes, fenêtres d'étage, résultats (`TObjResultWin`), records (6x8A). Début de manche (`battle_start_round`), score, états de résultat et de remise à zéro |
| Saisie et clavier (`TWindowKeyBoard*`, `ime_history_*`, `keyboard_*`) | ~16 | Export du texte saisi (préfixe `\tJ` / `\tE`), touches HID, répétition. Historique de conversion kana-kanji (spéculatif) |
| Initialiseurs statiques (`sinit_*`) | 11 | Table d'états de Dark Falz, gabarits du word select, constantes de boss, modèles de l'expert, `area_dispatch` |
| Divers | reste | Téléporteurs (`TObjWarpBoss_*`, `TObjCityMainWarpChallenge_*`). Table d'init/libération mélangée (`shuffled_init_table_*`). Verrous d'objets (`item_lock_*`). Textures d'objets (`item_texture_*`, lecteur AFS). Jouets du lobby. Saisons de la ville. Photon blast (`TPhotonLine_*`) |

#### Impasses levées

| Impasse (doc 37 ou phases antérieures) | Résolution |
|---|---|
| Machines à états des bosses par pointeurs de membres (Dark Falz 8C1B2xxx–8C1BBxxx) | **En partie** : 12 états de `TBoss4DarkFalz` (démos 0..5, fin, tour, intro) ; 4 attaques de `TBoss4Type3`, 3 de `TBoss4Type2` et 3 de `TBoss4Type1`, nommées d'après les objets créés. La table `sinit_TBoss4DarkFalz_state_handlers` (8C28EBF0) est nommée |
| Volopt P02 | État de mort `TBoss3VoloptP02_state_death` (`TBreakUpMdl`, `enemy_award_exp_and_request_drop`) |
| PanBARA (états) | Résurrection (`TTecResta`), agonie (`TDeadSpot`), attaque (Zarua/Jellen) : spéculatif |
| `TItemLockCountCtrl` (sens des drapeaux) | Les rappels sont nommés : `player_flags` 0x100000 et `game_flags` 0x40, posés tant qu'un objet équipé (TItemEquipBase_v19/v20) ou un TItemObjectTV tient le verrou. Le sens du jeu reste ouvert |
| Enregistrements du clavier 8C1E1B68…8C1E25D8 | **En partie** : `ime_history_store/_fits/_insert/_remove` (spéculatif) ; export du texte et tailles nommés |
| États des comptoirs (guilde, banque, expert) | Textes lus dans le dump RAM (méthode nouvelle) |

#### Impasses (non nommées, à reprendre)

- **Écrans frontaux vt8C2833E4, vt8C283508 (mode 28) et vt8C28C938.** Le texte passé à
  `TWindowMessage_set_text` est en r5 et n'apparaît pas dans l'export. Il faut lire le SH-4 de
  8C1E600C, 8C1F1D14 et 8C26112C pour retrouver l'indice `language_text`.
- **`TQuestListOnline`** : les rappels de fin 8C21DEAC / 8C21DEF0 / 8C21DF0C / 8C21DF2C
  (+0x3C / +0x34 / +0x40 / +0x38) restent indistincts. Pour la guilde hors ligne, en revanche, les
  rappels 8C159C78 … 8C159D9C sont nommés d'après leurs textes.
- Les autres états des bosses ne sont pas nommés. Ce sont les actions tirées au sort de Dark
  Falz (8C1B2018, 8C1B21FC, 8C1B9390…), Volopt P02 (8C152DB4, 8C15345C, 8C153BAC, 8C153EEC,
  8C155308) et la plupart de PanBARA.
- **Mag** : 8C169704 (table de photon blast), 8C1F2xxx (`TItemMagSub`), 8C2076FC.
- 8C185260 : seconde liste {id; valeur} en +0x98 de la structure de photon blast. Elle est
  distincte de `photon_chain_*` en +0x78 ; je ne connais pas son rôle.
- 8C16AA60 / 8C169D24 : parcours des objets équipés de l'inventaire avec
  `player_on_item_unequipped`. Je ne sais pas si c'est une revalidation ou un déséquipement
  général.
- `TWindowDD` (word select) : états de grammaire et accesseurs de mise en page, comme en phase 9.
- **Pilote série de debug** 8C23C08C…8C23C620 (SCIF ; `dbInit` / `dbPrint`) : résidu du SDK,
  laissé à l'US4 comme en phase 9.
- **Balayage anti-fraude probable.** 8C2238B8, 8C223A20, 8C263470 et 8C2634E0 parcourent 0x1000
  mots depuis 8C004000 et s'arrêtent au premier mot non nul avant d'agir. Je n'ai pas établi le
  rôle de ce balayage.

#### Corrections proposées hors de mon fichier

- `shop_message_set_text` (8C22113C, `analysis`) : sa note parle des « comptoirs ». La fonction
  lit en fait la table **8C4EC724 = judgemes** (textes de l'expert : « Tekker »; « It'll cost
  you 100 Meseta »…). `judgment_message_set_text` serait plus juste.
- `TObjDFEndMove` (vtable) : son ctor (8C2620D8) pose le nom de classe « TObjHexLine ». Deux noms
  de classe peuvent donc coexister ; c'est à vérifier dans `classes.csv`.
- **Lecteur G (< 8C150000)** :
  - 8C01C054 est l'arrêt du jeu : `dp_program_launch`, sinon `system_shutdown` et
    `FUN_8c3861c0` ;
  - 8C01C434 renvoie 8C42D638, le drapeau du test d'affichage (mode 19) ;
  - 8C074CA0 = `item_test_usage_flags` appliqué à un objet (vtable +0x84 puis 8C1C93B8).
- Le générateur de propagation qui produit `X_update_<ADDR>` (règle `update-state`) donne des noms
  sans rôle. 44 d'entre eux sont remplacés ici : priorité à l'analyse à la fusion.

#### Hypothèses fragiles (noms dont je doute le plus)

1. `display_test_*` : l'écran est déduit de la question « Was the image displayed correctly? »
   et des textures `adpic` / `paltest`. Le déclencheur 8C42D638 n'est pas lu.
2. `dp_program_*`, `boot_sg_dpldr` : « dp » est littéral (fichiers `*_dp.BIN`). Je n'ai pas lu
   les fonctions 8C3FFxxx appelées.
3. `ime_history_*` : structure d'enregistrements {longueur; mode; texte} déduite des copies.
   Il peut aussi s'agir d'une pile d'annulation.
4. `story_get_cleared_boss_count` : les drapeaux 0x17 / 0x20 / 0x2A / 0x33 sont associés aux 4
   boss d'après l'ordre et la cohérence avec `city_apply_story_reset_once`. Ce n'est pas vérifié
   dans les scripts de quête.
5. `TBoss4DarkFalz_next_state_by_difficulty` : je suppose que Normal n'a pas de forme
   supplémentaire.
6. `item_name_buffers_*` / `item_name_buffer_get` : deux tampons de 0x200 octets ; « nom » vient
   de l'appelant `item_get_name`.
7. `char_file_save_with_system_file`, `_battle_mode`, `_on_checksum_reply` : les variantes ne se
   distinguent que par leurs gardes et leurs appelants.
8. Les paires `_a` / `_b` (`*_say_goodbye_a/b/c`, `*_resume_buy_list_a/b`,
   `TQuestListVM_release_tmp_buffer_2`) ont des corps identiques. mwshc ne fusionne pas les
   fonctions identiques (P1.4 et §9 du guide). La distinction entre elles reste arbitraire.
9. `lobby_keyboard_get_gesture` : les codes renvoyés (0xB, 0xD…) ne sont pas reliés aux gestes.
10. `proximity_fade_*` : le sens de la valeur (0 visible, -1 caché) est déduit de
    `proximity_fade_is_active` (< 0).

#### Globales et champs candidats

**Globales** :

- Messages : 8C4EC720 ShopMes ; 8C4EC724 judgemes ; 8C4EC728 guilde (`_HG/_BG/_CG`).
- Test d'affichage : 8C42D638 (activé) ; 8C4EC4C0 (fin) ; 8C329824 (liste de textures).
- Programme externe : 8C4EC4A0 (mode) ; 8C4EC4A4 (trouvé = 0) ; 8C4EC4A8 / 8C4EC4AC (FAD et
  taille).
- Sauvegarde : 8C4EC630 / 8C4EC634 (fenêtres « Save. / Exit without Saving. ») ; 8C4EC61C
  (sauvegarde activée).
- Objets :
  - 8C4ECDE4 / 8C4ECDE8 (listes de textures d'objets) ; 8C4ECDEC (12 emplacements) ;
    8C4ECDF4 / 8C4ECDF8 (tampon AFS et verrou) ;
  - 8C52A720..8C52A72C (tampons de noms) ;
  - 8C516B80 / 8C516BA0 (contrôleurs de verrou) ;
  - 8C4EBD4C (table mélangée du système d'objets).
- Mode challenge et bataille : 8C346E54 (+i×0xA4, records par joueur) ; 8C528068[4] (prêts) ;
  8C52803C (scores, 4 × 8 octets) ; 8C52805C.
- Ville : 8C4F39C0[6] (événements saisonniers) ; 8C4F39D8 (événement actif) ;
  8C4F39DC / 8C4F39F4 (modèles).
- Divers : 8C4809C0 (area_dispatch) ; 8C4ED0A4 (niveau pour les boutiques) ; 8C4ECD94 (table
  des outils) ; 8C4ECC20 / 8C4ECD88 (disques déjà proposés) ; 8C4F37E0 (entrée du menu de
  démarrage) ; 8C4F3920 (page du menu de démarrage).

**Champs** :

- `char_file_part2` :
  - +0x0C : temps de jeu en secondes ;
  - +0x14 : compteur incrémenté à la réponse de somme de contrôle ;
  - +0x11AC..+0x11B4 : 5 compteurs de bataille (+0x11B4 : manches) ;
  - +0x11C4 : records de challenge ;
  - +0x1264 : ordre de la liste rapide (u16) ;
  - +0x1260 : temps de challenge codé.
- `char_file_part1` +0x34C : niveau (panneau de personnage).
- `TObjPlayer` +0x508 : tâche de mort locale ; +0x754 : attaque.
- `TWindowSubCustomEquip` +0x69 / +0x6A : colonne / ligne du curseur.
- `TCheckRoomSequence` +0x38 : menu ; +0x24 : état.
- `TQuestVmDownLoadServer` +0x90 : sélecteur de lecteur ; +0x94 : état.
- `TObjWarpBoss` +0x110 : état ; +0x1A4 : minuteur d'immobilisation.
- `TWindowKeyBoardBase` +0x68 : drapeaux (1 validé ; 0x40 annulé ; 0x80 raccourci) ; +0x74 :
  texte ; +0xBC : mode de saisie ; +0xA4..+0xB8 : historique de conversion.

#### Patterns versés dans docs/45

- **P6.9 (nouveau)** « Conversion `unsigned long` → `float` » : `float` puis test `0.0 > x` et
  ajout de 2^32 (0x4F800000). Ligne ajoutée à l'index rapide.
  - Source : `if (4.5f < (float)s->counter++) s->state = 7;`.
  - Essai : `MATCH` sur 8C1E77C0 (48 octets) à `-O2` et `-O4`.
  - Contre-épreuve d'essai : avec `long counter`, `DIFF` (32 octets).

#### Auto-contrôle (graine 2026, 20 noms tirés dans names.csv)

| Adresse | Nom | Verdict |
|---|---|---|
| 8C17BCC8 | `dp_program_launch` | ✔ maigo.bin lu vers 8C008300 ; system_shutdown ; 8C3FFEC8(répertoire) / 8C3FFF4E(FAD; taille) |
| 8C17EC58 | `char_file_save_on_checksum_reply` | ✔ compteur +0x14 si 8C42C810 == 1 ; sinon relecture et réécriture de PSO______SYS |
| 8C1947B8 | `TWindowSubStatusDisp_refresh_page` | ✔ switch sur la page (*+0x6C) |
| 8C1A40E0 | `TWindowSubItem_apply_action` | ✔ 0 utiliser (6x27) ; 1 équiper ; 2 déséquiper |
| 8C1B6E78 | `TBoss4DarkFalz_update_demo0` | ✔ TObjDFDemo0 à 0x2D ; dark1.adx à 0xB9 |
| 8C1CB38C | `start_menu_handle_selection` | ✔ entrée 9 : menu {…; DRESSING ROOM; CANCEL} |
| 8C1CC088 | `game_mode_02_init` | ✔ entrée init du mode 2 (8C2EECC8) |
| 8C1D59FC | `icon_line_add_mag_feed_items` | ✔ drapeau d'usage 4 ; appelé pour TWindowSubMag |
| 8C1D6CFC | `TWindowHelpItem_fill_armor_stats` | ✔ appelé par TWindowHelpItem_update_armor_stats |
| 8C1DBF5C | `info_text_line_set_text` | ✔ copie de chaîne et largeur |
| 8C1E2138 | `ime_history_store` | ✔ (spéculatif) deux chaînes ≤ 0x45 octets en +0xA8 |
| 8C1E8328 | `TObjWarpBoss_open_menu` | ✔ textes 0xA0 / 0xA1 du téléporteur |
| 8C1F1A1C | `proximity_fade_step` | ✔ ±0.04 entre 0 et -1 |
| 8C222F4C | `TQuestListVM_check_loaded_file` | ✔ analyse ; déchiffrement ; CRC ; PRS |
| 8C22DFC0 | `TQuestVmDownLoadServer_open_drive_select` | ✔ vt8C284424 + TAdTitle + TAdBack |
| 8C24DFE0 | `TPlayerBattleCtrl_state_result` | ✔ TDuelEffectCtrl ; TWindowDuelResult ; actions désactivées |
| 8C24FDB0 | `battle_show_score_and_start` | ✔ état 2 : « SCORE » ; scores ; start.adx |
| 8C261DBC | `TOKeyCol_send_switch_6x05` | ✔ sous-commande 5 taille 3 |
| 8C263544 | `item_buff_request` | ✔ nom ; **note corrigée** : new[] si TmpBuf est pris ou si la taille dépasse 0x3FFFF, sinon TmpBufUseReq |
| 8C26AC1C | `TAdHunLicence_create_message_window` | ✔ |

**20/20** noms cohérents ; une note a été corrigée pendant le contrôle (8C263544). Ce contrôle ne
remplace pas une relecture indépendante. Les noms les plus fragiles sont listés plus haut.
