# Index « modifier X → regarder Y »

_Phase 138. Fusion des tables des quatre lots. Chaque ligne renvoie au document qui détaille. Les
adresses sont contrôlées par `tools/arch_check.py`. Avant tout patch, lire [40-patch-sh4.md](40-patch-sh4.md)._

## Moteur

| Modifier | Regarder | Doc |
|---|---|---|
| la boucle d'un mode de jeu | 8C2EECB0 `game_mode_table` (entrées `{init, run, release}` de 12 octets) et la fonction `run` du mode | [10-moteur.md](10-moteur.md) §3.2 |
| ajouter un traitement par trame | une tâche `TObject` sous une couche (`tl_07`, `tl_00`), slot 1 ; sinon les ~20 fonctions de trame recopiées | [10-moteur.md](10-moteur.md) §3.3, §7 |
| geler ou masquer une couche de tâches | 8C45CA48 `tl_flags`, 8C45CA50 `tl_render_flags` (bit i = enfant i de `main_task`) | [10-moteur.md](10-moteur.md) |
| détruire un objet sans risque | bit 0x01 de `flags` (+0x04), lu par 8C0331E4 `TObject_run_tasks` | [10-moteur.md](10-moteur.md) |
| la mémoire des objets | 8C033498 `TMainTask_ctor` (`obj_heap` de 0x60000), 8C122AC8 `THeap_heap_alloc` | [10-moteur.md](10-moteur.md) |
| remplacer un fichier du disque | 8C1A837C `TGStream_open` (index GSL d'abord, puis le fichier seul) | [11-fichiers.md](11-fichiers.md) |
| charger un fichier sans bloquer | 8C0418DC `async_file_reader_queue_file_callback` | [11-fichiers.md](11-fichiers.md) |
| la caméra | 8C0A19F8 `TCameraCtrl_run_task`, 8C0A1084 `TCameraModeBase_apply_view` | [12-rendu.md](12-rendu.md) |
| lire ou injecter une entrée manette | 8C01DAF0 `pad_update_states`, 8C42D6A0 `pad_system` (+0x20 : manette 0) | [13-peripheriques.md](13-peripheriques.md) |
| jouer un son ou une musique | 8C05FF54 `snd_play_se_at_pos`, 8C100798 `snd_play_bgm` | [13-peripheriques.md](13-peripheriques.md) |

## Réseau

| Modifier | Regarder | Doc |
|---|---|---|
| l'effet d'une action réseau (6xNN) | le traitant dans 8C2F8E2C `subcommand_handlers` (entrées de 8 octets, traitant en +4), pas l'expéditeur | [22-reseau-sous-commandes.md](22-reseau-sous-commandes.md) §4.3 |
| où une sous-commande est acceptée | drapeaux de l'entrée et 8C2F8E18 `subcommand_class_flags` (lobby 0x01, cité 0x02, terrain 0x04) | [22-reseau-sous-commandes.md](22-reseau-sous-commandes.md) §4.2 |
| la réaction à une commande du serveur | 8C2F307C `protocol_command_ptmf_init` (traitant au mot `+12*k+8`) et le rappel +0xB1xx de `root_protocol` | [21-reseau-commandes.md](21-reseau-commandes.md) §4, §8 |
| le serveur ou le port | 8C0156D0 `online_begin_registration`, 8C02FE0C `TProtocol_send_regist_check_v2` | [21-reseau-commandes.md](21-reseau-commandes.md) §6.1 |
| la synchro d'un joueur qui rejoint | 8C019F50 `TLobby_on_recv_burst_game`, 6x6B..6x71 | [22-reseau-sous-commandes.md](22-reseau-sous-commandes.md) §9 |
| le chiffrement | 8C010BCC `TTcpSocket_send`, 8C010DE0 `TTcpSocket_notify` (pas le générateur, partagé avec le hasard) | [21-reseau-commandes.md](21-reseau-commandes.md) |
| TCP ou UDP entre pairs | 8C42C7E8 `disable_udp`, 8C036B84 `send_or_dispatch_subcommand` | [20-reseau.md](20-reseau.md) |
| la liaison (modem, LAN, DNS) | 8C036264 `online_network_start`, 8C3D7474 `AT_apiCall` | [23-reseau-pile-basse.md](23-reseau-pile-basse.md) |
| les joueurs d'une partie ou du lobby | 8C428D48 `local_slot`, 8C42D92C `player_array`, 8C42D240 `game_lobby_players` | [20-reseau.md](20-reseau.md) §5.2 |
| un patch chargé à l'exécution | 8C02FCF4 `cmd_B2_handler` (relogement, `syCacheOCBP`, appel ; pas d'invalidation du cache d'instructions) | [40-patch-sh4.md](40-patch-sh4.md) |

## Jeu

| Modifier | Regarder | Doc |
|---|---|---|
| un comportement commun aux joueurs et ennemis | vtable 8C26D23C (`TObjAction`), 86 slots, slot n à vtable + 8 + 4n | [30-jeu.md](30-jeu.md) §7 |
| une entité par son id | 8C0540E0 `get_entity_by_id` (joueurs < 12, ennemis 0x1000–0x3FFF, objets ≥ 0x4000) | [30-jeu.md](30-jeu.md) |
| un système initialisé à chaque partie | tables `{init ; fin}` 8C31BC48 `online_game_init_table` et 8C313BE8 `offline_game_init_table`, appelées par 8C013620 `call_init_table` | [30-jeu.md](30-jeu.md) |
| l'expérience ou les stats par niveau | 8C32A148 `player_level_deltas`, 8C293650 `player_base_stats`, 8C2933C8 `player_max_stats` | [31-joueurs.md](31-joueurs.md) |
| un PNJ équipier (agressivité, soins, répliques) | 8C317898 `npc_ai_params_table`, 8C10D384 `TNpcPlayer_decide_combat_state` | [38-pnj-equipiers.md](38-pnj-equipiers.md) |
| les stats d'un ennemi, un ennemi dans une zone | 8C179A10 `battle_param_load` ; 8C2FA308 `enemy_create_tables` | [32-ennemis.md](32-ennemis.md) |
| les dégâts ou la précision | 8C0477B8 `TObjAction_take_physical_damage` (slot 24), 8C04649C `TObjAction_roll_hit` (slot 29), 8C2F2E0C `attack_power_table` | [34-combat.md](34-combat.md) |
| la puissance ou le coût d'une technique | table 8C310248, lue par 8C0ADF80 `tech_get_level_params` | [34-combat.md](34-combat.md) |
| stats, prix, largage d'un objet | ItemPMT.prs, ItemPT/ItemRT.afs ; 8C1583D4 `item_pmt_load`, 8C219B04 `item_drop_generate_enemy_item` (test de rareté recopié dans 8C21A2E8 : patcher les deux) | [33-objets.md](33-objets.md) |
| ajouter un opcode de quête | entrée vide F8BC–F8FF de 8C3235C8 `quest_opcode_table` (mot 0 décodeur `qop_getargs_*`, mot 4 gestionnaire) ; boucle 8C16C658 `quest_thread_execute` | [36-quetes.md](36-quetes.md) |
| une porte, un interrupteur, un téléporteur | 8C03D2A8 `switch_flag_set`, 8C0827CC `TObjDoor_update_door_state`, 8C0895A4 `TObjAreaWarp_do_warp` | [35-cartes.md](35-cartes.md) |
| le HUD ou le menu Start | 8C0DD274 `TWindowCtrl_update_hud_windows`, 8C18C3A0 `TWindowMainMenu_handle_confirm`, pages 8C325BC0 `main_menu_root_page` | [37-menus.md](37-menus.md) |

## Patch SH-4 (transverse)

| Modifier | Regarder | Doc |
|---|---|---|
| une méthode d'une seule classe | `symbols/vtables.csv`, mot vtable + 8 + 4 × slot ; compter les références avec `tools/arch_check.py --where` | [40-patch-sh4.md](40-patch-sh4.md) |
| une fonction appelée de partout | copies dépliées chez les appelants, détour d'entrée de 12 octets, invalidation du cache d'instructions | [40-patch-sh4.md](40-patch-sh4.md) §5.4, §6.1 |
| un calcul flottant | PR = SZ = 0, pas de `double`, `symbols/fpscr-safety.csv` | [40-patch-sh4.md](40-patch-sh4.md) §4.2 |
| une constante | le littéral du pool (un mot pour toute la fonction) ou l'immédiat 8 bits, et les copies dépliées | [40-patch-sh4.md](40-patch-sh4.md) §5.3 |
| du code dans une grosse fonction | `symbols/jump-tables.csv`, épilogue partagé, délais de branchement | [40-patch-sh4.md](40-patch-sh4.md) |
| du code SDK ou d'un îlot SHC | patcher l'appel côté jeu (bsr relatifs, pools partagés) | [40-patch-sh4.md](40-patch-sh4.md) |
| où mettre du code neuf | 8C296D00..8C299674 (zéros, aucune référence ; 8C296BA0..8C296CAF pris par les trampolines connus de newserv) | [40-patch-sh4.md](40-patch-sh4.md) |
| ce qu'il ne faut jamais écrire | 8C004000 `low_ram_guard` (zone à zéro contrôlée par le jeu et par `qop_F8B6_check_for_hacking`) | [40-patch-sh4.md](40-patch-sh4.md) |
| une fonction prouvée | sa preuve (`symbols/proofs.csv`), `@flags`, `@compiler`, puis `tools/mw_compare.py --diff` | [41-patch-recette.md](41-patch-recette.md) §1-2 |
