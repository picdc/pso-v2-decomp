# 22 — Réseau : sous-commandes 6x (60, 62, 6C, 6D)

Sous-document de [20-reseau.md](20-reseau.md). Il couvre les sous-commandes de jeu : leur format, la
table des traitants, les trois répartiteurs, les fonctions d'envoi, le filtre par zone et la
synchronisation d'un joueur qui rejoint une partie.

Niveaux : **prouvé** = code identique à l'octet (fichier de `tests/mwshc/` cité) ; **analyse certaine**
= lu dans le code ou dans l'image ; **probable** et **hypothèse** comme dans les règles communes. Un nom
de fonction garde son propre niveau (colonne `confidence` de `build/src/index.csv`) : un code prouvé
peut porter un nom `speculative`.

## 1. Rôle

- Une sous-commande est un bloc de mots de 4 octets, transporté par les commandes 60, 62, 6C et 6D
  du serveur (TCP) ou par les sockets UDP entre pairs (`TPacket`).
- Le jeu envoie la même sous-commande au réseau **et** la traite localement (sauf exceptions). Le
  traitant local fait l'effet ; l'expéditeur ne fait souvent que remplir la structure.
- Hors ligne, `root_protocol` est nul : les envois ne partent pas, mais le traitement local a lieu.
  Les traitants tournent donc aussi en solo. Source : `tests/mwshc/units/gap_8C036B84.cpp`.

## 2. Schéma d'appel

```
Réception TCP (une fois par image, voir [20-reseau.md](20-reseau.md) §2)
  8C02D158 TProtocol_run_task
    8C02D238 TProtocol_parse_packet
      8C02D368 TProtocol_handle_command          (table 8C2F3358)
        commandes 60 et 62 -> 8C02E3FC cmd_60_handler
        commandes 6C et 6D -> 8C02E414 cmd_6C_handler   (trace en plus)
          8C036F7C dispatch_received_subcommands(pkt + 4, taille - 4)
            boucle sur les blocs ; pour chacun : recherche dans 8C2F8E2C
            si (drapeaux & 8C2F8E18[zone]) : appel du traitant sub6xNN_handler

Réception UDP (pairs, mode UDP actif)
  8C036E0C TGameProtocol_run_task
    pour chaque TPacket fils de game_protocol_aux (8C4732C0) :
      si tampon plein : 8C036E90 dispatch_queued_subcommands(p), puis recv (vtable +0x24)
      si p->id == phase : 8C09CE10 TPacket_flush_queue puis 8C09CDB4 TPacket_reset_queue
    phase = (phase + 1) & 3

Envoi
  code de jeu (player_send_*_6xNN, send_*_6xNN ...)
    8C036BEC send_subcommand                 -> commande 60 (TCP) + traitement local
    8C036B84 send_or_dispatch_subcommand     -> UDP : file de chaque TPacket ; TCP si disable_udp == 1
    8C036C30 send_subcommand_immediate       -> commande 60, sans traitement local
    8C036C58 send_pso_data_to_client_short   -> commande 62 vers un client (local : traitement direct)
    8C036CA8 send_to_leader_or_dispatch_offline -> commande 62 vers le chef ; séquence 15 : local
    8C036D04 send_pso_data_to_client         -> commande 6D (forme longue) vers un client
  traitement local : 8C037048 dispatch_subcommand, encadré par dispatching_local_subcommand = 1
```

Sources : `tests/mwshc/units/TProtocol.cpp`, `tests/mwshc/units/TGameProtocol.cpp`,
`tests/mwshc/units/gap_8C036B84.cpp`, `tests/mwshc/units/TPacket.cpp`. Niveau : **prouvé** pour le
code de chaque fonction citée.

## 3. Format d'une sous-commande

| Octet | Contenu | Niveau |
|---|---|---|
| +0 | numéro de sous-commande (u8) | prouvé (`tests/mwshc/units/TGameProtocol.cpp`) |
| +1 | taille en mots de 4 octets (u8) ; 0 = forme longue | prouvé (même fichier) |
| +2 | u16 : identifiant de client, d'entité ou paramètre selon la sous-commande | analyse certaine (`tests/mwshc/units/subcommand_handlers_8C0370F8.cpp`) |
| +4 | forme longue seulement : longueur totale en octets (u32) | prouvé (`tests/mwshc/units/TGameProtocol.cpp`) |

- Les répartiteurs avancent de `taille * 4`, ou de la longueur u32 en +4 si la taille vaut 0.
- La forme longue sert aux états compressés (6x6B à 6x6E) et à 6x70. Elle part par la commande 6D
  (8C02F1B0 `TProtocol_send_pso_data_long2`), découpée en segments de 0x5B4 octets. Source :
  `tests/mwshc/units/TProtocol.cpp`, `tests/mwshc/units/TLobby.cpp`.
- L'ordre des octets est petit-boutiste (SH-4 en mode petit-boutiste). Aucune conversion n'a lieu
  dans les répartiteurs. Niveau : analyse certaine.

## 4. Table des traitants

### 4.1 Forme de la table

- 8C2F8E2C `subcommand_handlers` : 146 entrées de 8 octets, puis une entrée nulle (8C2F92BC).
  Source : `symbols/globals.csv`, lecture de `build/baserom.bin`. Niveau : analyse certaine.
- Entrée : `{u16 sous-commande ; u16 drapeaux ; u32 adresse du traitant}`. Prouvé par
  `tests/mwshc/units/TGameProtocol.cpp` (structure `SubcommandHandler`).
- Le pointeur de traitant d'une entrée d'indice i est en `8C2F8E2C + 8*i + 4`.
- La table est en `.data`, constante : elle n'est pas recopiée au démarrage. Un patch du fichier
  suffit. Niveau : analyse certaine (aucun écrivain dans `symbols/globals.csv`).
- La recherche est linéaire, du début à la première entrée de numéro 0. La **première** entrée qui
  porte le numéro gagne dans 8C036F7C et 8C036E90 (même si sa zone est refusée) ; 8C037048
  `dispatch_subcommand` prend la première dont le numéro **et** la zone conviennent. La table n'a
  aucun doublon aujourd'hui ; un patch qui en ajoute un doit en tenir compte. Prouvé
  (`tests/mwshc/units/TGameProtocol.cpp`).

### 4.2 Filtre par zone

- 8C2F8E18 `subcommand_class_flags` : u8[20], un octet par zone, indexé par 8C032B10
  `get_current_map_area`. Valeurs lues dans l'image : `02 04 04 … 04 01 04 04 00 00`.
- Zone 0 (CITY) → bit 0x02 ; zones 1 à 14 (champs et boss) → bit 0x04 ; zone 15 (VISUAL LOBBY) → bit
  0x01 ; zones 16 et 17 (VERSUS1, VERSUS2) → bit 0x04. Noms des zones : 8C313A80 `area_table`.
  Niveau : analyse certaine (lecture de l'image ; `symbols/data-tables.csv`).
- Un traitant ne tourne que si `drapeaux & 8C2F8E18[zone]` est non nul. Sinon la sous-commande est
  ignorée. 8C036F7C et 8C036E90 appellent la trace avant le test de zone, 8C037048 après ; la trace
  8C011EFC `debug_print_stub` est vide (`rts ; nop`). Prouvé (`tests/mwshc/units/TGameProtocol.cpp`).
- Dans le tableau ci-dessous : L = lobby (0x01), C = cité (0x02), T = terrain (0x04).
- Répartition : 74 entrées 0x0007 (partout), 58 entrées 0x0006 (hors lobby), 13 entrées 0x0004
  (terrain), 1 entrée 0x0002 (6x8A, cité).

### 4.3 Les 146 entrées

Ordre de la table (pas l'ordre des numéros). Colonne « type » : type du paramètre dans
`symbols/signatures.csv` et `symbols/types/commands.h` (noms déjà versionnés, provenance indiquée
dans ces fichiers). Colonne « preuve » : fichier qui prouve le code du traitant. Les noms
`sub6xNN_handler` sont `probable` (`build/src/index.csv`).

| i | Entrée | Sous-cmd | Drapeaux | Traitant | Type du paramètre | Preuve |
|---:|---|---|---|---|---|---|
| 0 | 8C2F8E2C | 6x3E | 0007 (L C T) | 8C1E978C `sub6x3E_handler` | `G_StopAtPosition_6x3E` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 1 | 8C2F8E34 | 6x40 | 0007 (L C T) | 8C1E9E1C `sub6x40_handler` | `G_WalkToPosition_6x40` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 2 | 8C2F8E3C | 6x42 | 0007 (L C T) | 8C1EA67C `sub6x42_handler` | `G_MoveToPosition_6x41_6x42` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 3 | 8C2F8E44 | 6x43 | 0004 (T) | 8C1EACA0 `sub6x43_handler` | `G_Attack_6x43_6x44_6x45` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 4 | 8C2F8E4C | 6x44 | 0004 (T) | 8C1EBF68 `sub6x44_handler` | `G_Attack_6x43_6x44_6x45` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 5 | 8C2F8E54 | 6x45 | 0004 (T) | 8C1EC3F4 `sub6x45_handler` | `G_Attack_6x43_6x44_6x45` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 6 | 8C2F8E5C | 6x46 | 0004 (T) | 8C1EB4B8 `sub6x46_handler` | `G_AttackFinished_Header_6x46` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 7 | 8C2F8E64 | 6x47 | 0006 (C T) | 8C1EC938 `sub6x47_handler` | `G_CastTechnique_Header_6x47` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 8 | 8C2F8E6C | 6x8D | 0006 (C T) | 8C1EC8FC `sub6x8D_handler` | `G_SetTechniqueLevelOverride_6x8D` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 9 | 8C2F8E74 | 6x48 | 0006 (C T) | 8C1ED190 `sub6x48_handler` | `G_CastTechniqueComplete_6x48` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 10 | 8C2F8E7C | 6x4A | 0006 (C T) | 8C1EE26C `sub6x4A_handler` | `G_ShieldAttack_6x4A` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 11 | 8C2F8E84 | 6x4B | 0006 (C T) | 8C1EE970 `sub6x4B_handler` | `G_HitByEnemy_6x4B_6x4C` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 12 | 8C2F8E8C | 6x4C | 0006 (C T) | 8C1EEE2C `sub6x4C_handler` | `G_HitByEnemy_6x4B_6x4C` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 13 | 8C2F8E94 | 6x4D | 0006 (C T) | 8C1EF454 `sub6x4D_handler` | `G_PlayerDied_6x4D` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 14 | 8C2F8E9C | 6x89 | 0006 (C T) | 8C1EFC20 `sub6x89_handler` | `G_SetKillerEntityID_6x89` | `tests/mwshc/player_handlers.cpp` |
| 15 | 8C2F8EA4 | 6x04 | 0007 (L C T) | 8C0371D0 `sub6x04_handler` | `G_LegacyActivateSwitchByToken_6x04` | `tests/mwshc/units/subcommand_handlers_8C0370F8.cpp` |
| 16 | 8C2F8EAC | 6x05 | 0007 (L C T) | 8C1139F0 `sub6x05_handler` | `G_WriteSwitchFlag_6x05` | `tests/mwshc/units/TOKey.cpp` |
| 17 | 8C2F8EB4 | 6x07 | 0007 (L C T) | 8C21FB94 `sub6x07_handler` | `G_SymbolChat_6x07` | `tests/mwshc/units/subcommand_handlers_8C21FB94.cpp` |
| 18 | 8C2F8EBC | 6x09 | 0007 (L C T) | 8C0C6894 `sub6x09_handler` | `G_LegacyKillEnemy_6x09` | `tests/mwshc/units/TEnemyKiller.cpp` |
| 19 | 8C2F8EC4 | 6x0A | 0006 (C T) | 8C012EFC `sub6x0A_handler` | `G_UpdateEnemyState_DC_PC_XB_BB_6x0A` | `tests/mwshc/units/TObjAction_8C012008.cpp` |
| 20 | 8C2F8ECC | 6x0B | 0007 (L C T) | 8C054448 `sub6x0B_handler` | `G_UpdateObjectState_6x0B` | `tests/mwshc/units/subcommand_handlers_8C054448.cpp` |
| 21 | 8C2F8ED4 | 6x76 | 0007 (L C T) | 8C09EEB4 `sub6x76_handler` | `G_SetEntitySetFlags_6x76` | `tests/mwshc/units/subcommand_handlers_8C09EEB4.cpp` |
| 22 | 8C2F8EDC | 6x49 | 0006 (C T) | 8C1ED880 `sub6x49_handler` | `G_ExecutePhotonBlast_Header_6x49` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 23 | 8C2F8EE4 | 6x4F | 0006 (C T) | 8C1EFF6C `sub6x4F_handler` | `G_PlayerRevived_6x4F` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 24 | 8C2F8EEC | 6x50 | 0006 (C T) | 8C1EE52C `sub6x50_handler` | `G_SwitchInteraction_6x50` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 25 | 8C2F8EF4 | 6x52 | 0007 (L C T) | 8C1F02CC `sub6x52_handler` | `G_SetAnimationState_6x52` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 26 | 8C2F8EFC | 6x53 | 0006 (C T) | 8C1F06F4 `sub6x53_handler` | `G_Unknown_6x53` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 27 | 8C2F8F04 | 6x54 | 0007 (L C T) | 8C25016C `sub6x54_handler` | `G_Unknown_6x54` | `tests/mwshc/families_p9.cpp` |
| 28 | 8C2F8F0C | 6x55 | 0006 (C T) | 8C1F0A68 `sub6x55_handler` | `G_IntraMapWarp_6x55` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 29 | 8C2F8F14 | 6x56 | 0006 (C T) | 8C1F0FC8 `sub6x56_handler` | `G_SetPlayerPositionAndAngle_6x56` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 30 | 8C2F8F1C | 6x57 | 0007 (L C T) | 8C1F14A0 `sub6x57_handler` | `G_Unknown_6x57` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 31 | 8C2F8F24 | 6x58 | 0007 (L C T) | 8C1F16EC `sub6x58_handler` | `G_LobbyAnimation_6x58` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 32 | 8C2F8F2C | 6x4E | 0006 (C T) | 8C1EF8B4 `sub6x4E_handler` | `G_PlayerRevivable_6x4E` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 33 | 8C2F8F34 | 6x3F | 0007 (L C T) | 8C1E98E4 `sub6x3F_handler` | `G_SetPosition_6x3F` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 34 | 8C2F8F3C | 6x59 | 0006 (C T) | 8C073CFC `sub6x59_handler` | `G_PickUpItem_6x59` | `tests/mwshc/units/TItem.cpp` |
| 35 | 8C2F8F44 | 6x5A | 0006 (C T) | 8C195824 `sub6x5A_handler` | `G_PickUpItemRequest_6x5A` | `tests/mwshc/units/subcommand_handlers_8C1951DC.cpp` |
| 36 | 8C2F8F4C | 6x5C | 0006 (C T) | 8C195878 `sub6x5C_handler` | `G_DestroyFloorItem_6x5C_6x63` | `tests/mwshc/units/subcommand_handlers_8C1951DC.cpp` |
| 37 | 8C2F8F54 | 6x5D | 0006 (C T) | 8C073F88 `sub6x5D_handler` | `G_DropStackedItem_DC_6x5D` | `tests/mwshc/units/TItem.cpp` |
| 38 | 8C2F8F5C | 6x5E | 0006 (C T) | 8C0740BC `sub6x5E_handler` | `G_BuyShopItem_6x5E` | `tests/mwshc/units/TItem.cpp` |
| 39 | 8C2F8F64 | 6x5F | 0006 (C T) | 8C1953B0 `sub6x5F_handler` | `G_DropItem_DC_6x5F` | `tests/mwshc/units/subcommand_handlers_8C1951DC.cpp` |
| 40 | 8C2F8F6C | 6x60 | 0006 (C T) | 8C19547C `sub6x60_handler` | `G_StandardDropItemRequest_PC_V3_BB_6x60` | non prouvé |
| 41 | 8C2F8F74 | 6x61 | 0006 (C T) | 8C074D88 `sub6x61_handler` | `G_ActivateMagEffect_6x61` | `tests/mwshc/units/TItem.cpp` |
| 42 | 8C2F8F7C | 6x62 | 0006 (C T) | 8C195314 `sub6x62_handler` | `G_ParameterHeader` | `tests/mwshc/families_p9.cpp` |
| 43 | 8C2F8F84 | 6x63 | 0006 (C T) | 8C192FDC `sub6x63_handler` | `G_DestroyFloorItem_6x5C_6x63` | `tests/mwshc/units/subcommand_handlers_8C192FDC.cpp` |
| 44 | 8C2F8F8C | 6x66 | 0006 (C T) | 8C0E7760 `sub6x66_handler` | `G_UseStarAtomizer_6x66` | `tests/mwshc/units/TItemObject.cpp` |
| 45 | 8C2F8F94 | 6x98 | 0007 (L C T) | 8C02456C `sub6x98_handler` | `G_ParameterHeader` | `tests/mwshc/families_p9.cpp` |
| 46 | 8C2F8F9C | 6x99 | 0007 (L C T) | 8C0245A0 `sub6x99_handler` | `G_ParameterHeader` | `tests/mwshc/families_p9.cpp` |
| 47 | 8C2F8FA4 | 6x1B | 0007 (L C T) | 8C02ABB4 `sub6x1B_handler` | `G_EnablePKModeForPlayer_6x1B` | `tests/mwshc/player_o2.cpp` |
| 48 | 8C2F8FAC | 6x1C | 0007 (L C T) | 8C02AC94 `sub6x1C_handler` | `G_DisablePKModeForPlayer_6x1C` | `tests/mwshc/player_o2.cpp` |
| 49 | 8C2F8FB4 | 6x8E | 0007 (L C T) | 8C02BF50 `sub6x8E_handler` | `G_ParameterHeader` | `tests/mwshc/families_p9.cpp` |
| 50 | 8C2F8FBC | 6x8F | 0007 (L C T) | 8C02BFD8 `sub6x8F_handler` | `G_AddBattleDamageScores_6x8F` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 51 | 8C2F8FC4 | 6x90 | 0007 (L C T) | 8C02BBBC `sub6x90_handler` | `G_SetPlayerBattleTeam_6x90` | `tests/mwshc/player_o2.cpp` |
| 52 | 8C2F8FCC | 6x1F | 0007 (L C T) | 8C021DCC `sub6x1F_handler` | `G_SetPlayerFloor_6x1F` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 53 | 8C2F8FD4 | 6x20 | 0007 (L C T) | 8C021E84 `sub6x20_handler` | `G_SetPosition_6x20` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 54 | 8C2F8FDC | 6x21 | 0007 (L C T) | 8C021D08 `sub6x21_handler` | `G_InterLevelWarp_6x21` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 55 | 8C2F8FE4 | 6x24 | 0007 (L C T) | 8C02A4C8 `sub6x24_handler` | `G_TeleportPlayer_6x24` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 56 | 8C2F8FEC | 6x22 | 0007 (L C T) | 8C02A80C `sub6x22_handler` | `G_SetPlayerVisibility_6x22_6x23` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 57 | 8C2F8FF4 | 6x23 | 0007 (L C T) | 8C02A8F0 `sub6x23_handler` | `G_SetPlayerVisibility_6x22_6x23` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 58 | 8C2F8FFC | 6x25 | 0006 (C T) | 8C022388 `sub6x25_handler` | `G_EquipItem_6x25` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 59 | 8C2F9004 | 6x26 | 0006 (C T) | 8C022594 `sub6x26_handler` | `G_UnequipItem_6x26` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 60 | 8C2F900C | 6x27 | 0006 (C T) | 8C0241D0 `sub6x27_handler` | `G_UseItem_6x27` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 61 | 8C2F9014 | 6x28 | 0006 (C T) | 8C02432C `sub6x28_handler` | `G_FeedMag_6x28` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 62 | 8C2F901C | 6x29 | 0006 (C T) | 8C0233E8 `sub6x29_handler` | `G_DeleteInventoryItem_6x29` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 63 | 8C2F9024 | 6x2A | 0006 (C T) | 8C023884 `sub6x2A_handler` | `G_DropItem_6x2A` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 64 | 8C2F902C | 6x2B | 0007 (L C T) | 8C023C74 `sub6x2B_handler` | `G_CreateInventoryItem_DC_6x2B` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 65 | 8C2F9034 | 6x2C | 0007 (L C T) | 8C02679C `sub6x2C_handler` | `G_ImposeHold_6x2C` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 66 | 8C2F903C | 6x2D | 0007 (L C T) | 8C0268D0 `sub6x2D_handler` | `G_ReleaseHold_6x2D` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 67 | 8C2F9044 | 6x2E | 0007 (L C T) | 8C025788 `sub6x2E_handler` | `G_SetOrClearPlayerFlags_6x2E` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 68 | 8C2F904C | 6x2F | 0007 (L C T) | 8C02A624 `sub6x2F_handler` | `G_ChangePlayerHP_6x2F` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 69 | 8C2F9054 | 6x30 | 0006 (C T) | 8C024E5C `sub6x30_handler` | `G_ChangePlayerLevel_6x30` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 70 | 8C2F905C | 6x31 | 0007 (L C T) | 8C0278D4 `sub6x31_handler` | `G_UseMedicalCenter_6x31` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 71 | 8C2F9064 | 6x32 | 0007 (L C T) | 8C027998 `sub6x32_handler` | `G_MedicalCenterReviveAllPlayers_6x32` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 72 | 8C2F906C | 6x33 | 0007 (L C T) | 8C1ED4DC `sub6x33_handler` | `G_RevivePlayer_6x33` | non prouvé |
| 73 | 8C2F9074 | 6x34 | 0006 (C T) | 8C0298AC `sub6x34_handler` | `G_ParameterHeader` | `tests/mwshc/families_p9.cpp` |
| 74 | 8C2F907C | 6x36 | 0006 (C T) | 8C0275B8 `sub6x36_handler` | `G_Unknown_6x36` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 75 | 8C2F9084 | 6x37 | 0006 (C T) | 8C1EDFC8 `sub6x37_handler` | `G_PhotonBlast_6x37` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 76 | 8C2F908C | 6x38 | 0006 (C T) | 8C1853C4 `sub6x38_handler` | `G_DonateToPhotonBlast_6x38` | `tests/mwshc/units/subcommand_handlers_8C1853C4.cpp` |
| 77 | 8C2F9094 | 6x39 | 0006 (C T) | 8C185628 `sub6x39_handler` | `G_SetPhotonBlastReadyFlag_6x39` | `tests/mwshc/units/subcommand_handlers_8C1853C4.cpp` |
| 78 | 8C2F909C | 6x3A | 0006 (C T) | 8C1856F8 `sub6x3A_handler` | `G_ClearPhotonBlastReadyFlag_6x3A` | `tests/mwshc/units/subcommand_handlers_8C1853C4.cpp` |
| 79 | 8C2F90A4 | 6x3B | 0007 (L C T) | 8C185814 `sub6x3B_handler` | `G_ClearTemporaryPhotonBlastStateFlags_6x3B` | `tests/mwshc/units/subcommand_handlers_8C1853C4.cpp` |
| 80 | 8C2F90AC | 6x0C | 0006 (C T) | 8C029C14 `sub6x0C_handler` | `G_AddOrRemoveStatusEffect_6x0C_6x0D` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 81 | 8C2F90B4 | 6x0D | 0007 (L C T) | 8C029CA4 `sub6x0D_handler` | `G_AddOrRemoveStatusEffect_6x0C_6x0D` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 82 | 8C2F90BC | 6x0E | 0006 (C T) | 8C029C60 `sub6x0E_handler` | `G_ClearNegativeStatusEffects_6x0E` | `tests/mwshc/player_handlers.cpp` |
| 83 | 8C2F90C4 | 6x7A | 0006 (C T) | 8C02B064 `sub6x7A_handler` | `G_EnableStealthSuitEffect_6x7A` | `tests/mwshc/player_o2.cpp` |
| 84 | 8C2F90CC | 6x7B | 0007 (L C T) | 8C02B13C `sub6x7B_handler` | `G_DisableStealthSuitEffect_6x7B` | `tests/mwshc/player_o2.cpp` |
| 85 | 8C2F90D4 | 6x81 | 0007 (L C T) | 8C02BA5C `sub6x81_handler` | `G_DisableDropWeaponOnDeath_6x81` | `tests/mwshc/player_o2.cpp` |
| 86 | 8C2F90DC | 6x82 | 0007 (L C T) | 8C02BB28 `sub6x82_handler` | `G_EnableDropWeaponOnDeath_6x82` | `tests/mwshc/player_o2.cpp` |
| 87 | 8C2F90E4 | 6x83 | 0006 (C T) | 8C0236B0 `sub6x83_handler` | `G_PlaceTrap_6x83` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 88 | 8C2F90EC | 6x87 | 0007 (L C T) | 8C03B6B8 `sub6x87_handler` | `G_ShrinkPlayer_6x87` | `tests/mwshc/player_handlers.cpp` |
| 89 | 8C2F90F4 | 6x88 | 0007 (L C T) | 8C03B750 `sub6x88_handler` | `G_RestoreShrunkenPlayer_6x88` | `tests/mwshc/player_handlers.cpp` |
| 90 | 8C2F90FC | 6x9B | 0006 (C T) | 8C02CB40 `sub6x9B_handler` | `G_LevelUpAllTechniques_6x9B` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 91 | 8C2F9104 | 6x10 | 0004 (T) | 8C067588 `sub6x10_handler` | `G_DragonBossActions_6x10_6x11` | `tests/mwshc/families_p13_reps.cpp` |
| 92 | 8C2F910C | 6x11 | 0004 (T) | 8C0675E8 `sub6x11_handler` | `G_DragonBossActions_6x10_6x11` | `tests/mwshc/families_p13.cpp` |
| 93 | 8C2F9114 | 6x12 | 0004 (T) | 8C067658 `sub6x12_handler` | `G_DragonBossActions_DC_PC_XB_BB_6x12` | `tests/mwshc/families_p13.cpp` |
| 94 | 8C2F911C | 6x13 | 0004 (T) | 8C1450B8 `sub6x13_handler` | `G_DeRolLeBossActions_6x13` | `tests/mwshc/families_p13.cpp` |
| 95 | 8C2F9124 | 6x14 | 0004 (T) | 8C1450E0 `sub6x14_handler` | `G_DeRolLeBossActionsWithTarget_6x14` | `tests/mwshc/families_p13.cpp` |
| 96 | 8C2F912C | 6x15 | 0007 (L C T) | 8C13A520 `sub6x15_handler` | `G_VolOptBossActions_6x15` | `tests/mwshc/units/TBoss3VoloptCore.cpp` |
| 97 | 8C2F9134 | 6x16 | 0007 (L C T) | 8C13A6A0 `sub6x16_handler` | `G_VolOptBossActions_6x16` | `tests/mwshc/units/TBoss3VoloptCore.cpp` |
| 98 | 8C2F913C | 6x17 | 0007 (L C T) | 8C13A764 `sub6x17_handler` | `G_SetEntityPositionAndAngle_6x17` | `tests/mwshc/units/TBoss3VoloptCore.cpp` |
| 99 | 8C2F9144 | 6x18 | 0007 (L C T) | 8C154AB8 `sub6x18_handler` | `G_VolOpt2BossActions_6x18` | `tests/mwshc/units/TBoss3VoloptP02.cpp` |
| 100 | 8C2F914C | 6x84 | 0007 (L C T) | 8C13A854 `sub6x84_handler` | `G_VolOptBossActions_6x84` | `tests/mwshc/units/TBoss3VoloptCore.cpp` |
| 101 | 8C2F9154 | 6x85 | 0007 (L C T) | 8C13A8E0 `sub6x85_handler` | `G_VolOptPhase2BossActions_6x85` | `tests/mwshc/units/TBoss3VoloptCore.cpp` |
| 102 | 8C2F915C | 6x19 | 0004 (T) | 8C1AD904 `sub6x19_handler` | `G_DarkFalzActions_6x19` | `tests/mwshc/units/TBoss4DarkFalz.cpp` |
| 103 | 8C2F9164 | 6x67 | 0007 (L C T) | 8C1887C8 `sub6x67_handler` | `G_TriggerSetEvent_6x67` | `tests/mwshc/units/subcommand_handlers_8C1887C8.cpp` |
| 104 | 8C2F916C | 6x68 | 0006 (C T) | 8C0B4B3C `sub6x68_handler` | `G_SetTelepipeState_6x68` | `tests/mwshc/units/TTecLuker.cpp` |
| 105 | 8C2F9174 | 6x69 | 0007 (L C T) | 8C110984 `sub6x69_handler` | `G_NPCControl_6x69` | `tests/mwshc/units/TNpcPlayer.cpp` |
| 106 | 8C2F917C | 6x6A | 0007 (L C T) | 8C1E9064 `sub6x6A_handler` | `G_SetBossWarpFlags_6x6A` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` |
| 107 | 8C2F9184 | 6x6B | 0007 (L C T) | 8C01AE48 `sub6x6B_handler` | `G_SyncGameStateHeader_6x6B_6x6C_6x6D_6x6E` | `tests/mwshc/units/TLobby.cpp` |
| 108 | 8C2F918C | 6x6C | 0007 (L C T) | 8C01AEFC `sub6x6C_handler` | `G_SyncGameStateHeader_6x6B_6x6C_6x6D_6x6E` | `tests/mwshc/units/TLobby.cpp` |
| 109 | 8C2F9194 | 6x6D | 0007 (L C T) | 8C01AFA8 `sub6x6D_handler` | `G_SyncGameStateHeader_6x6B_6x6C_6x6D_6x6E` | `tests/mwshc/units/TLobby.cpp` |
| 110 | 8C2F919C | 6x6E | 0007 (L C T) | 8C01B070 `sub6x6E_handler` | `G_SyncGameStateHeader_6x6B_6x6C_6x6D_6x6E` | `tests/mwshc/units/TLobby.cpp` |
| 111 | 8C2F91A4 | 6x6F | 0007 (L C T) | 8C01B16C `sub6x6F_handler` | `G_SetQuestFlags_V2_V3_6x6F` | `tests/mwshc/units/TLobby.cpp` |
| 112 | 8C2F91AC | 6x70 | 0007 (L C T) | 8C01B230 `sub6x70_handler` | `G_SyncPlayerDispAndInventory_DC_PC_6x70` | `tests/mwshc/units/TLobby.cpp` |
| 113 | 8C2F91B4 | 6x71 | 0007 (L C T) | 8C01B318 `sub6x71_handler` | `G_UnblockGameJoin_6x71` | `tests/mwshc/units/TLobby.cpp` |
| 114 | 8C2F91BC | 6x72 | 0007 (L C T) | 8C01A4DC `sub6x72_handler` | `G_DoneLoadingIntoGame_6x72` | `tests/mwshc/units/TLobby.cpp` |
| 115 | 8C2F91C4 | 6x06 | 0007 (L C T) | 8C1DCF64 `sub6x06_handler` | `G_SendGuildCard_DC_6x06` | `tests/mwshc/units/subcommand_handlers_8C1DCF64.cpp` |
| 116 | 8C2F91CC | 6x74 | 0007 (L C T) | 8C20B388 `sub6x74_handler` | `G_WordSelect_6x74` | `tests/mwshc/units/TWindowDD.cpp` |
| 117 | 8C2F91D4 | 6x41 | 0007 (L C T) | 8C1EA368 `sub6x41_handler` | `G_MoveToPosition_6x41_6x42` | `tests/mwshc/families_p9.cpp` |
| 118 | 8C2F91DC | 6x02 | 0007 (L C T) | 8C0370F8 `sub6x02_handler` | `G_Unknown_6x02_6x03` | `tests/mwshc/units/subcommand_handlers_8C0370F8.cpp` |
| 119 | 8C2F91E4 | 6x03 | 0007 (L C T) | 8C037164 `sub6x03_handler` | `G_Unknown_6x02_6x03` | `tests/mwshc/units/subcommand_handlers_8C0370F8.cpp` |
| 120 | 8C2F91EC | 6x75 | 0007 (L C T) | 8C1A75E4 `sub6x75_handler` | `G_UpdateQuestFlag_DC_PC_6x75` | `tests/mwshc/units/subcommand_handlers_8C1A75E4.cpp` |
| 121 | 8C2F91F4 | 6x73 | 0007 (L C T) | 8C2087E0 `sub6x73_handler` | `G_ExitQuest_6x73` | `tests/mwshc/units/subcommand_handlers_8C2087E0.cpp` |
| 122 | 8C2F91FC | 6x77 | 0007 (L C T) | 8C17389C `sub6x77_handler` | `G_SyncQuestRegister_6x77` | `tests/mwshc/units/TQuestThread.cpp` |
| 123 | 8C2F9204 | 6x78 | 0007 (L C T) | 8C24D734 `sub6x78_handler` | `G_Unknown_6x78` | `tests/mwshc/units/TPlayerBattleCtrl.cpp` |
| 124 | 8C2F920C | 6x79 | 0007 (L C T) | 8C241F5C `sub6x79_handler` | `G_GogoBall_6x79` | `tests/mwshc/units/TLobbyGoal.cpp` |
| 125 | 8C2F9214 | 6x7C | 0007 (L C T) | 8C253C5C `sub6x7C_handler` | `G_SetChallengeRecords_DC_6x7C` | `tests/mwshc/units/TObjTombstone.cpp` |
| 126 | 8C2F921C | 6x7D | 0007 (L C T) | 8C24F0C0 `sub6x7D_handler` | `G_SetBattleModeData_6x7D` | `tests/mwshc/units/TPlayerBattleCtrl.cpp` |
| 127 | 8C2F9224 | 6x7E | 0007 (L C T) | 8C24F1CC `sub6x7E_handler` | `G_ParameterHeader` | `tests/mwshc/families_p9.cpp` |
| 128 | 8C2F922C | 6x7F | 0007 (L C T) | 8C24F1D0 `sub6x7F_handler` | `G_BattleScores_6x7F` | `tests/mwshc/units/TPlayerBattleCtrl.cpp` |
| 129 | 8C2F9234 | 6x80 | 0004 (T) | 8C0FEF14 `sub6x80_handler` | `G_TriggerTrap_6x80` | `tests/mwshc/units/TOMine.cpp` |
| 130 | 8C2F923C | 6x86 | 0006 (C T) | 8C25809C `sub6x86_handler` | `G_HitDestructibleObject_6x86` | `tests/mwshc/units/TOVS2Wall01.cpp` |
| 131 | 8C2F9244 | 6x8A | 0002 (C) | 8C253D98 `sub6x8A_handler` | `G_ShowChallengeTimeRecordsWindow_6x8A` | `tests/mwshc/units/TObjTombstone.cpp` |
| 132 | 8C2F924C | 6x91 | 0006 (C T) | 8C2630E4 `sub6x91_handler` | `G_UpdateAttackableColState_6x91` | `tests/mwshc/units/TOAttackableCol.cpp` |
| 133 | 8C2F9254 | 6x92 | 0004 (T) | 8C2625A4 `sub6x92_handler` | `G_Unknown_6x92` | `tests/mwshc/units/TOAttackableCol.cpp` |
| 134 | 8C2F925C | 6x93 | 0006 (C T) | 8C266890 `sub6x93_handler` | `G_SetSwitchFlagFromTimer_6x93` | `tests/mwshc/units/subcommand_handlers_8C266890.cpp` |
| 135 | 8C2F9264 | 6x64 | 0006 (C T) | 8C25015C `sub6x64_handler` | `G_ParameterHeader` | `tests/mwshc/families_p9.cpp` |
| 136 | 8C2F926C | 6x8B | 0006 (C T) | 8C250160 `sub6x8B_handler` | `G_ParameterHeader` | `tests/mwshc/families_p9.cpp` |
| 137 | 8C2F9274 | 6x65 | 0006 (C T) | 8C250164 `sub6x65_handler` | `G_ParameterHeader` | `tests/mwshc/families_p9.cpp` |
| 138 | 8C2F927C | 6x8C | 0006 (C T) | 8C250168 `sub6x8C_handler` | `G_ParameterHeader` | `tests/mwshc/families_p9.cpp` |
| 139 | 8C2F9284 | 6x94 | 0007 (L C T) | 8C08960C `sub6x94_handler` | `G_InterLevelWarp_6x94` | `tests/mwshc/units/TObjAreaWarpEnding.cpp` |
| 140 | 8C2F928C | 6x95 | 0006 (C T) | 8C253E04 `sub6x95_handler` | `G_SetChallengeTime_6x95` | `tests/mwshc/units/TObjTombstone.cpp` |
| 141 | 8C2F9294 | 6x96 | 0004 (T) | 8C2529F8 `sub6x96_handler` | `G_ParameterHeader` | `tests/mwshc/families_p9.cpp` |
| 142 | 8C2F929C | 6x97 | 0006 (C T) | 8C253E78 `sub6x97_handler` | `G_SelectChallengeModeFailureOption_6x97` | `tests/mwshc/units/TObjTombstone.cpp` |
| 143 | 8C2F92A4 | 6x9A | 0006 (C T) | 8C04AFBC `sub6x9A_handler` | `G_UpdateEntityStat_6x9A` | `tests/mwshc/units/subcommand_handlers_8C04AFBC.cpp` |
| 144 | 8C2F92AC | 6x9C | 0006 (C T) | 8C012FCC `sub6x9C_handler` | `G_SetEnemyLowGameFlagsUltimate_6x9C` | `tests/mwshc/units/TObjAction_8C012008.cpp` |
| 145 | 8C2F92B4 | 6x9D | 0006 (C T) | 8C253F28 `sub6x9D_handler` | `G_SetChallengeDeadFlag_6x9D` | `tests/mwshc/units/TObjTombstone.cpp` |

Deux traitants ne sont pas prouvés : 8C19547C `sub6x60_handler` et 8C1ED4DC `sub6x33_handler`
(lire `build/src/game/units/subcommand_handlers.c` et `build/src/game/units/TObjWarpBoss_8C1E7C88.c`).

Numéros sans traitant : voir §4.4.

### 4.4 Numéros sans traitant

Calcul sur la table lue dans l'image : de 0x00 à 0x9D, les numéros sans entrée sont
00, 01, 08, 0F, 1A, 1D, 1E, 35, 3C, 3D, 51, 5B. Tout numéro ≥ 0x9E est sans entrée. Niveau : analyse
certaine (lecture de `build/baserom.bin`).
- 6x51 est **envoyé** (8C1EE6E4 `player_send_angle_6x51`) mais n'a pas de traitant : les autres
  clients DC l'ignorent. Niveau : analyse certaine.

## 5. Répartiteurs

| Adresse | Nom | Rôle | Trace | Niveau |
|---|---|---|---|---|
| 8C036F7C | `dispatch_received_subcommands` | blocs reçus par TCP (60, 62, 6C, 6D) | "RcvPsoDataBuf %d %d" | prouvé (`tests/mwshc/units/TGameProtocol.cpp`) |
| 8C036E90 | `dispatch_queued_subcommands` | blocs reçus par UDP dans le tampon d'un `TPacket` (+0x74, taille +0x2C, position +0x2E) | "RcvPsoData %d %d" | prouvé (même fichier) |
| 8C037048 | `dispatch_subcommand` | une seule sous-commande, envoi local | "RcvPsoData2 %d %d" | prouvé (même fichier) |

- Les trois appellent 8C032B10 `get_current_map_area` à chaque sous-commande et lisent la table de
  zones. Les traces passent par 8C011EFC `debug_print_stub` (vide : `rts ; nop`, lu dans l'image ;
  analyse certaine).
- 8C036F7C `dispatch_received_subcommands` avance **avant** l'appel du traitant ; 8C036E90
  `dispatch_queued_subcommands` avance **après**. Prouvé.

## 6. Garde « envoi local »

- 8C4732C8 `dispatching_local_subcommand` vaut 1 pendant un traitement local (8C037048
  `dispatch_subcommand` appelé par les fonctions d'envoi). Source : `tests/mwshc/units/gap_8C036B84.cpp`.
- 42 traitants testent ce drapeau. Forme lue dans `build/src/` : si le drapeau vaut 0 et que
  l'identifiant de l'en-tête est 8C428D48 `local_slot`, le traitant ne fait rien. Une copie reçue du
  réseau qui concerne le joueur local est donc ignorée ; l'effet local vient de l'envoi.
  Exemple prouvé : 8C0241D0 `sub6x27_handler` (`tests/mwshc/units/TObjPlayer_8C01E5C0.cpp`).
- Liste des 42 (relevé par recherche de texte dans `build/src/`, niveau analyse certaine) : 6x3E,
  40, 42, 43, 44, 45, 46, 47, 48, 4B, 4C, 4D, 49, 52, 53, 55, 56, 58, 4E, 3F, 5E, 1B, 1C, 25 à 30, 37,
  7A, 7B, 81, 82, 83, 9B.

## 7. Validation

Ce qui est vérifié, par qui. Niveau : analyse certaine (lecture de `build/src/` ; relevé par
recherche de texte, à relire au cas par cas avant un patch).

| Contrôle | Où | Remarque |
|---|---|---|
| taille du paquet TCP ≤ 0x8000 | 8C02D238 `TProtocol_parse_packet` | au-delà : `abort_flag` = 1 (prouvé) |
| numéro connu | répartiteurs | inconnu : ignoré, avance quand même |
| zone autorisée | répartiteurs | sinon ignoré (trace vide) |
| identifiant de joueur < 12 | 8C021EF8 `get_player_by_id` | 80 traitants passent par lui ou par 8C42D92C `player_array` |
| taille de la sous-commande | 11 traitants seulement (6x47, 49, 5D, 5F, 60, 2B, 87, 6B, 6C, 6D, 6E) | les autres lisent leurs champs sans contrôle |
| état du lobby | 6x6B à 6x71 | 6x6B à 6x70 : `lobby_state` (8C42C7E4) dans 0xE..0xF, et 8C4E8D88 `should_leave_game` nul ; 6x71 : `should_leave_game` nul seulement |

- 8C0370F8 `sub6x02_handler` et 8C037164 `sub6x03_handler` (même corps) indexent 8C428180
  `player_sub6x02_state` par l'identifiant reçu **sans borne**. Prouvé (`tests/mwshc/units/subcommand_handlers_8C0370F8.cpp`).
- 8C012EFC `sub6x0A_handler` lit `map_enemy_states[index]` avant de tester `index < 0xB50`. Le test
  d'écriture est **signé** : 0xFFFF passe et écrit juste avant la table (mesuré, doc 272 de pso-v2-ep2). Source : `build/src/game/units/TObjAction_8C012008.c`.
- Aucun répartiteur ne compare la taille déclarée à la place restante dans le paquet.

## 8. Fonctions d'envoi

### 8.1 Primitives

| Adresse | Nom | Transport | Traitement local | Niveau |
|---|---|---|---|---|
| 8C036BEC | `send_subcommand` | 60 par 8C02F0C4 `TProtocol_send_pso_data`, taille = octet +1 × 4 | oui | prouvé (`tests/mwshc/units/gap_8C036B84.cpp`) |
| 8C036B84 | `send_or_dispatch_subcommand` | si 8C42C7E8 `disable_udp` = 1 : comme ci-dessus ; sinon 8C09CDC0 `TPacket_queue_subcommand` pour chaque pair | oui | prouvé |
| 8C036C30 | `send_subcommand_immediate` | 60 | non | prouvé |
| 8C036C58 | `send_pso_data_to_client_short` | 62 vers un client par 8C02F138 `TProtocol_send_pso_data2` | seulement si le client est local | prouvé |
| 8C036CA8 | `send_to_leader_or_dispatch_offline` | 62 vers 8C428D58 `leader_slot` | seulement en séquence 15 (8C01C25C `get_current_sequence`) | prouvé |
| 8C036D04 | `send_pso_data_to_client` | 6D par 8C02F1B0 `TProtocol_send_pso_data_long2`, longueur u32 en +4 | seulement si le client est local | prouvé |

- Nombre d'appels relevés dans `build/src/game/` : 229 vers `send_subcommand`, 45 vers
  `send_or_dispatch_subcommand`, 3 vers `send_subcommand_immediate`, 4 vers chacune des deux formes 62.
- 8C02F0C4 `TProtocol_send_pso_data` copie la sous-commande dans un paquet local de 0x404 octets
  (données 0x400) **sans borne**, et n'envoie rien si `connected` (+0xA7C) est nul. Prouvé
  (`tests/mwshc/units/TProtocol.cpp`).
- 8C09CDC0 `TPacket_queue_subcommand` n'ajoute que si la file reste sous 0x5B5 octets ; sinon la
  sous-commande est perdue en silence. File : +0xA80, taille +0xA7C. Source :
  `build/src/game/units/TPacket.c` (code prouvé par `tests/mwshc/units/TPacket.cpp`).

### 8.2 Expéditeurs par famille (extraits)

Noms de `build/src/index.csv` (niveau `speculative` ou `probable`, code prouvé sauf mention).

| Famille | Exemples |
|---|---|
| déplacement | 8C1E9614 `player_send_stop_moving_6x3E`, 8C1E96D4 `player_send_set_position_6x3F`, 8C1E9D40 `player_send_walk_6x40`, 8C1EA59C `player_send_run_6x42`, 8C1F0F4C `player_send_position_angle_6x56` |
| attaques et techniques | 8C1EABB4 `player_send_first_attack_6x43`, 8C1EBE8C `player_send_second_attack_6x44`, 8C1EC318 `player_send_third_attack_6x45`, 8C1EB3A8 `player_send_attack_hits_6x46`, 8C1EC764 `player_cast_technique_and_send_6x47`, 8C1ED0A8 `player_cast_technique_send_6x48` |
| dégâts, mort | 8C1EE8DC `player_send_minor_hit_6x4B`, 8C1EED48 `player_send_major_hit_6x4C`, 8C1EF2F0 `player_die_and_send_6x89_6x4D`, 8C1EF868 `send_6x4E_player_revivable`, 8C1EFEE4 `player_revive_and_send_6x4F`, 8C1ED474 `send_6x33_revive_player` |
| objets | 8C023738 `player_send_drop_item_6x2A`, 8C023B3C `player_send_delete_item_6x29`, 8C0240F0 `player_send_use_item_6x27`, 8C073EB8 `send_drop_item_6x5D`, 8C074074 `send_buy_item_6x5E`, 8C19550C `drop_enemy_item_6x5F`, 8C192F3C `floor_item_send_destroy_oldest_6x63` |
| ennemis | 8C012E2C `enemy_send_state_6x0A`, 8C012F9C `enemy_send_status_flags_6x9C` |
| objets de carte | 8C113A78 `TOKey_on_switch_flag_6x05`, 8C131C08 `TODoorAncient08_send_state_6x0B`, 8C258000 `map_object_record_hit_and_send_6x86`, 8C263000 `map_object_record_hit_and_send_6x91`, 8C2667E0 `TOSwitchTimer_send_switch_flags_6x93` |
| boss | 8C13A728 `send_set_entity_position_6x17`, 8C1551EC `volopt_phase2_send_actions_6x85`, 8C1AE614 `send_dark_falz_state_6x19` |
| communication | 8C21FB38 `send_symbol_chat_6x07`, 8C20B348 `send_word_select_6x74`, 8C1DCF24 `send_guild_card_6x06` |
| quêtes, PNJ | 8C1A7614 `send_quest_flag_6x75`, 8C110728 `quest_npc_create_6x69`, 8C187E98 `send_trigger_set_event_6x67` |
| défi, bataille | 8C253B38 `send_challenge_records_6x7C`, 8C253DCC `send_challenge_time_6x95`, 8C24D780 `battle_send_6x78`, 8C24EBDC `send_battle_mode_data_6x7D` |
| version 2 | 8C02B014 `player_send_enable_stealth_6x7A`, 8C02B0EC `player_send_disable_stealth_6x7B`, 8C02BA08 `player_send_disable_weapon_drop_6x81`, 8C02BAD4 `player_send_enable_weapon_drop_6x82` (gardées par 8C2EE530 `ver2_features_enabled`) |

La liste complète des 131 fonctions dont le nom contient `6xNN` s'obtient par
`grep -E ',[^,]*6x[0-9A-F]{2}' build/src/index.csv`.

### 8.3 Forme type d'un expéditeur

Lue dans 8C1E9D40 `player_send_walk_6x40` (`build/src/game/units/TObjWarpBoss_8C1E7C88.c`) :
structure locale sur la pile ; octet 0 = 0x40 ; octet 1 = 4 (mots) ; u16 = identifiant du joueur
(+0x20 de l'objet) ; puis x, z, drapeaux ; appel de 8C036B84 `send_or_dispatch_subcommand`. Aucun
expéditeur relu n'écrit de numéro de séquence : l'ordre est celui des appels.

## 9. Synchronisation d'un joueur qui rejoint

Quand un client entre dans une partie (commande 65, 8C02F43C `cmd_65_handler` → 8C019F50
`TLobby_on_recv_burst_game`), le chef de partie (`local_slot == leader_slot`) envoie au nouveau
client, dans cet ordre (lu dans `build/src/game/units/TLobby.c`, code prouvé par
`tests/mwshc/units/TLobby.cpp`) :

| Ordre | Fonction | Sous-cmd | Contenu |
|---:|---|---|---|
| 1 | 8C01AC30 `send_item_states_6x6D` | 6x6D | objets au sol (compressé) |
| 2 | 8C01AADC `send_enemy_states_6x6B` | 6x6B | 8C47F810 `map_enemy_states`, 0xC octets par ennemi, compressé par 8C20694C `lzss_encode` |
| 3 | 8C01AB88 `send_object_states_6x6C` | 6x6C | 8C47F80C `map_object_states`, 4 octets par objet |
| 4 | 8C01ACFC `send_set_flags_6x6E` | 6x6E | drapeaux d'ensembles |
| 5 | 8C01AE00 `send_quest_flags_6x6F` | 6x6F | drapeaux de quête |
| 6 | 8C01B2F4 `send_unblock_join_6x71` | 6x71 | fin de la séquence (forme courte, 62) |

- Chaque joueur s'annonce par 8C01B1AC `send_player_data_6x70` ; le récepteur 8C01B230
  `sub6x70_handler` crée le joueur (8C01E814 `TObjPlayer_create_from_6x70`) puis ouvre un socket UDP
  vers lui (8C01B484 `TPacket_open_for_client`).
- Les récepteurs 6x6B à 6x6E allouent 0x7230 octets et décompressent par 8C206CE0 `lzss_decode`
  avec la taille de l'en-tête moins 8. Ils ne tournent que si `lobby_state` vaut 0xE ou 0xF.
- Le client se signale chargé par 6x72 (8C01A4DC `sub6x72_handler`).
- Les états des ennemis sont aussi tenus à jour en continu par 6x0A (8C012EFC `sub6x0A_handler`,
  écrit dans `map_enemy_states` puis appelle la méthode +0x164 de l'ennemi).

## 10. Points d'accroche

| But | Où | Comment |
|---|---|---|
| Remplacer le traitant d'une sous-commande | mot `8C2F8E2C + 8*i + 4` | écrire l'adresse de la nouvelle fonction ; signature `void f(void *cmd)` (r4 = bloc) |
| Ajouter une sous-commande | entrée nulle 8C2F92BC | **pas de place** après : la table est suivie de données (chaîne de nom de `TGameProtocol` en 8C2F92C4, `tests/mwshc/units/TGameProtocol.cpp`). Remplacer une entrée existante inutile, ou déplacer la table et corriger les trois pointeurs littéraux des répartiteurs |
| Autoriser une sous-commande dans le lobby | demi-mot drapeaux `8C2F8E2C + 8*i + 2` | ajouter le bit 0x01 |
| Changer l'effet local d'une action | le traitant, pas l'expéditeur | l'effet local passe par 8C037048 `dispatch_subcommand` |
| Observer toutes les sous-commandes reçues par TCP | 8C036F7C `dispatch_received_subcommands` | appel unique depuis 8C02E3FC `cmd_60_handler` et 8C02E414 `cmd_6C_handler` |
| Observer tous les envois TCP 60 | 8C02F0C4 `TProtocol_send_pso_data` | appelé par les primitives du §8.1 |

- Pointeurs littéraux de la table : chaque répartiteur charge 8C2F8E2C et 8C2F8E18 depuis son pool.
  Adresses exactes des pools : à relire par `sh-elf-objdump` sur 8C036E90..8C0370F8 (non relevées ici).

## 11. Pièges

- **Taille en mots.** L'octet +1 compte des mots de 4 octets. Une taille fausse décale toutes les
  sous-commandes suivantes du même paquet.
- **Boucle infinie.** Si l'octet +1 vaut 0 et que le u32 en +4 vaut 0, aucun répartiteur n'avance :
  la boucle ne finit pas. Prouvé (code des répartiteurs, `tests/mwshc/units/TGameProtocol.cpp`).
- **Traitement local.** Une sous-commande envoyée par `send_subcommand` est aussi traitée chez
  l'expéditeur. Un traitant patché agit donc en solo, en ligne et chez l'émetteur.
- **Copie reçue de soi.** Les 42 traitants gardés ignorent les copies qui concernent le joueur local
  ; un patch qui retire la garde applique l'effet deux fois.
- **Zone.** Un traitant ajouté avec les drapeaux 0x0006 ne tourne pas dans le lobby.
- **Pile.** Les répartiteurs réservent 128 octets de pile pour `sprintf`. Un traitant profond ajoute
  sa pile à celle de 8C02D158 `TProtocol_run_task`.
- **File UDP.** Au-delà de 0x5B4 octets par image et par pair, les sous-commandes sont perdues sans
  trace (8C09CDC0 `TPacket_queue_subcommand`).
- **Ordre des octets.** Petit-boutiste. Les champs u16 en +2 ne sont pas alignés sur 4.
- **Version 2.** Certains expéditeurs (6x7A, 6x7B, 6x81, 6x82) ne partent que si 8C2EE530
  `ver2_features_enabled` est non nul.
- **Code SHC.** Aucun traitant de sous-commande n'est dans un îlot SHC : tous sont compilés par mwshc
  (`tests/mwshc/units/`). Les conventions d'appel du guide 40 (mwshc) s'appliquent.
