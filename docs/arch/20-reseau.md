# 20 — Architecture réseau de PSO Ver.2 DC

Document principal du lot 2 (phase 138). Il dit où est le code réseau, comment il est appelé, ce
qu'il lit et écrit, et quelle preuve le soutient. Sous-documents :

- [21-reseau-commandes.md](21-reseau-commandes.md) : `TProtocol`, commandes du serveur, chiffrement.
- [22-reseau-sous-commandes.md](22-reseau-sous-commandes.md) : sous-commandes 6x, table des 146
  traitants, envoi, synchronisation.
- [23-reseau-pile-basse.md](23-reseau-pile-basse.md) : `AT_apiCall`, TCP/IP, PPP, modem, LAN, Dricas.

Niveaux : **prouvé** = code identique à l'octet (fichier de `tests/mwshc/` cité, ou adresse dans
`symbols/proofs.csv`) ; **analyse certaine** = lu dans le code ou dans l'image ; **probable** ;
**hypothèse**. Le nom d'une fonction a son propre niveau (`build/src/index.csv`, colonne
`confidence`) : un code prouvé peut porter un nom `speculative`.

## 1. Rôle et couches

| Couche | Code | Compilateur | Doc |
|---|---|---|---|
| Lobby, salles, joueurs | `TLobby` (8C26C79C `TLobby`), unité 8C015244..8C01BB74 | mwshc | §5 |
| Protocole serveur (TCP) | `TProtocol` (8C26C9A0 `TProtocol`), unité 8C02CC88..8C030560 | mwshc | 21 |
| Protocole entre pairs (UDP) | `TGameProtocol` (8C26CADC `TGameProtocol`), `TPacket` (vtable 8C270DF8) | mwshc | §4, 22 |
| Sous-commandes de jeu | table 8C2F8E2C `subcommand_handlers`, 146 traitants | mwshc | 22 |
| Sockets | `TSocket` (vtable 8C26C494), `TTcpSocket` (vtable 8C26C464), `TUdpSocket` (vtable 8C26C434) | mwshc | §3 |
| Pile TCP/IP | 8C3D7474 `AT_apiCall`, bibliothèque `tcp.lib` | SHC / kit | 23 |
| PPP, modem, DNS, DHCP | îlot `access_ppp_tcp` (8C1F30F8..8C206350) | SHC | 23 |
| LAN | `dl_*` (8C3DBA34..8C3DD5D4) | SHC | 23 |
| Authentification FAI | îlot `dricas_auth` (8C22F498..8C23A096) | SHC | 23 |

Sources des vtables et de la hiérarchie : `symbols/vtables.csv`, `symbols/class-hierarchy.csv`.

## 2. Schéma d'ensemble par image

```
interruption vsync
  8C23C7E0 vs_vsync_handler -> coroutines PPP (8C2046D0 PP_TimerTask) et TCP/IP (8C3D7504 TcpIntervalTimerTaskFunc)
    données reçues -> 8C010DE0 TTcpSocket_notify (déchiffre, buffer_cleared = 0)
                   -> 8C010F34 TUdpSocket_on_recv (pairs)

boucle principale, arbre des tâches (voir 10-moteur.md)
  TLobby (8C015AC0 TLobby_run_task)            automate lobby_state, menus, liaison
    TProtocol (8C02D158 TProtocol_run_task)    enfant de TLobby
      8C02D238 TProtocol_parse_packet -> 8C02D368 TProtocol_handle_command -> cmd_XX_handler
        -> rappel +0xB1xx -> TLobby_on_recv_* | 8C036F7C dispatch_received_subcommands -> sub6xNN_handler
      8C010E54 TTcpSocket_recv (réarme)
  TGameProtocol (8C036E0C TGameProtocol_run_task)
    pour chaque TPacket (un par autre joueur) : 8C036E90 dispatch_queued_subcommands ; envoi de la file

code de jeu (joueur, ennemis, objets)
  player_send_*_6xNN -> 8C036BEC send_subcommand | 8C036B84 send_or_dispatch_subcommand
    -> TCP 60 (8C02F0C4 TProtocol_send_pso_data) ou file UDP (8C09CDC0 TPacket_queue_subcommand)
    -> traitement local immédiat (8C037048 dispatch_subcommand)
```

Création (lue dans `build/src/game/units/str_map_visuallobby.c`, code prouvé) : 8C114FA4
`game_mode_online_init` démarre la liaison (8C036264 `online_network_start`), crée `TLobby` (0x20
octets) et `TGameProtocol` (0x24 octets) sous `tl_su`, appelle 8C017B94
`root_protocol_set_pings_only`, charge la zone 15 (VISUAL LOBBY), puis 8C0156D0
`online_begin_registration`.

## 3. Sockets du jeu

Unité `TTcpSocket` (8C010514..8C011204), prouvée par `tests/mwshc/units/TTcpSocket.cpp` (24
`@addr`) ; destructeurs et souches dans `tests/mwshc/dtors.cpp` et `tests/mwshc/families_p9.cpp`.

### 3.1 Fonctions

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C010514 | `TSocket_ctor` | adresse et ports à 0, socket -1, `buffer_cleared` = 1 | prouvé |
| 8C0105B4 | `TSocket_resolve_domain` | nom → IPv4 par `ADNS_*` (attente qui dessine), ou adresse pointée | prouvé |
| 8C0106F8 | `TSocket_set_ip_address` | | prouvé |
| 8C010728 | `TSocket_set_port` | port en ordre réseau | prouvé |
| 8C010768 | `TSocket_get_read_ptr` | `+0x74 + position` | prouvé |
| 8C010778 | `TSocket_next` | lit un octet ; tampon vide quand position ≥ taille | prouvé |
| 8C0107B4 | `TSocket_is_empty` | taille == 0 | prouvé |
| 8C0107C0 | `TTcpSocket_open` | `AT_apiCall` 0x4110 puis attente de l'état ≥ 4 (dessine à chaque image) | prouvé |
| 8C010934 | `TTcpSocket_close` | 0x4114 puis 0x4113 | prouvé |
| 8C0109C8 | `TTcpSocket_stat` | 0x4117 | prouvé |
| 8C010A1C | `TProtocol_wait_send_drain` | attend ≥ 0x1000 octets libres, 1 800 images au plus | prouvé |
| 8C010BCC | `TTcpSocket_send` | chiffre en place, attend l'envoi précédent, 0x4118 | prouvé |
| 8C010DAC | `TTcpSocket_on_send_complete` | rappel de fin d'envoi | prouvé |
| 8C010DE0 | `TTcpSocket_notify` | rappel de réception : déchiffre, `buffer_cleared` = 0 | prouvé |
| 8C010E54 | `TTcpSocket_recv` | efface 0x800, 0x4119 | prouvé |
| 8C010F34 | `TUdpSocket_on_recv` | rappel UDP | prouvé |
| 8C010FAC | `TUdpSocket_open` | 0x4120 | prouvé |
| 8C0110FC | `TUdpSocket_send` | 0x4121, sans chiffrement | prouvé |

### 3.2 Vtables (lues dans l'image)

Les deux premiers mots sont nuls ; le destructeur est en +0x08. Pointeur de vtable en +0x18 de
l'objet.

| Offset | `TTcpSocket` (8C26C464) | `TProtocol` (8C26C9A0) | `TUdpSocket` (8C26C434) | `TPacket` (8C270DF8) |
|---|---|---|---|---|
| +0x08 | `TTcpSocket_dtor` | `TProtocol_dtor` | `TUdpSocket_dtor` | `TPacket_dtor` |
| +0x0C | `TObject_run_task` | `TProtocol_run_task` | `TObject_run_task` | `TObject_run_task` |
| +0x18 | `TObject_log` | `TProtocol_log` | `TObject_log` | `TObject_log` |
| +0x1C | `TTcpSocket_open` | `TTcpSocket_open` | `TUdpSocket_open` | `TUdpSocket_open` |
| +0x20 | `TTcpSocket_close` | `TTcpSocket_close` | `TUdpSocket_close` | `TUdpSocket_close` |
| +0x24 | `TTcpSocket_recv` | `TTcpSocket_recv` | `TUdpSocket_recv` | `TUdpSocket_recv` |
| +0x28 | `TTcpSocket_send_cstr` | `TTcpSocket_send_cstr` | `TUdpSocket_send_cstr` | `TUdpSocket_send_cstr` |
| +0x2C | `TTcpSocket_send` | `TProtocol_send` | `TUdpSocket_send` | `TUdpSocket_send` |

Niveau : analyse certaine (lecture de `build/baserom.bin`, noms de `build/src/index.csv`). Les
envois de `TProtocol` passent par la vtable +0x2C (vu dans 8C02E910 `TProtocol_send_logout`).

### 3.3 Structure `TSocket` (0xA64 octets)

| Offset | Champ | Offset | Champ |
|---|---|---|---|
| +0x20 | IPv4 (4 octets) | +0x30 | envoi en cours |
| +0x24 | port destination (ordre réseau) | +0x74 | tampon (0x800) |
| +0x26 | port source | +0x874 | bloc d'appel (numéro de socket) |
| +0x28 | numéro de socket (-1) | +0x878 | bloc de réception (socket, taille, tampon, rappel) |
| +0x2A | `abort_flag` | +0x884 / +0x888 | état / place libre d'envoi (sortie de 0x4117) |
| +0x2B | `buffer_cleared` | +0x88C / +0x974 | chiffrement envoi / réception |
| +0x2C / +0x2E | taille / position du tampon | +0xA5C / +0xA60 | chiffrement actif / rappel |

Source : `tests/mwshc/units/TTcpSocket.cpp`. Niveau : prouvé (accès du code prouvé).

## 4. Protocole entre pairs (UDP)

Unités `TGameProtocol` (`tests/mwshc/units/TGameProtocol.cpp`) et `TPacket`
(`tests/mwshc/units/TPacket.cpp`), toutes deux prouvées.

- 8C036D50 `TGameProtocol_ctor` : publie 8C4732C4 `game_protocol`, phase (+0x20) = 0, crée un
  `TObject` racine 8C4732C0 `game_protocol_aux` sous lequel vivent les `TPacket`.
- 8C01B484 `TPacket_open_for_client` (code prouvé, `tests/mwshc/units/TLobby.cpp`) : un `TPacket`
  (0x1034 octets) par autre joueur ; identifiant (+0x06 de `TObject`) = client ; IP de 8C42D240
  `game_lobby_players` ; port destination 4000 + `local_slot`, port source 4000 + client. Appelé par
  8C01B230 `sub6x70_handler` et par 8C019F50 `TLobby_on_recv_burst_game`.
- `TPacket` : file d'envoi +0xA80 (0x5B4 octets au plus), taille +0xA7C.
- 8C036E0C `TGameProtocol_run_task` : pour chaque `TPacket`, traite le tampon reçu puis réarme ;
  si identifiant == phase, envoie la file (8C09CE10 `TPacket_flush_queue`, arrondie à 4) puis la
  vide. Phase = (phase + 1) & 3 : chaque pair est vidé une image sur quatre (client 0 à 3).
- UDP actif seulement si 8C42C7E8 `disable_udp` ≠ 1. Valeur posée à 1 par 8C015244 `TLobby_ctor`
  et 8C0156D0 `online_begin_registration`, puis recopiée de la commande 64 ou 65. Sinon tout passe
  par TCP (commande 60).
- Les paquets UDP ne sont pas chiffrés (8C0110FC `TUdpSocket_send`). Prouvé.

## 5. Lobby, salles, joueurs, identifiants

### 5.1 `TLobby`

Unité 8C015244..8C01BB74, prouvée par `tests/mwshc/units/TLobby.cpp`. Une instance : 8C42D2C0
`lobby`. Automate : 8C42C7E4 `lobby_state` (switch de 8C015AC0 `TLobby_run_task`). Valeurs 0xE et
0xF = en partie, chargé (tests des traitants 6x6B..6x71). Les autres valeurs sont des menus (voir
`symbols/globals.csv`).

Rappels installés dans `root_protocol` par 8C015244 `TLobby_ctor` (liste complète : 21 §4.2) :

| Commande | Fonction | Rôle |
|---|---|---|
| 04 | 8C018974 `TLobby_on_recv_login` | connexion acceptée ; envoie une fois 96 (8C42C80C `lobby_save_count_check_pending`) |
| 07, A0, A1 | 8C01947C `TLobby_on_recv_dir_list` | menus, navires, blocs |
| 08 | 8C01976C `TLobby_on_recv_game_list` | liste des parties |
| 67 | 8C019B14 `TLobby_on_recv_start_lobby` | entrée dans un lobby : numéro (8C42C800 `lobby_number`), bloc (8C42C7FC `lobby_block_number`), identifiant local |
| 64 | 8C019888 `TLobby_on_recv_start_game` | entrée dans une partie : `disable_udp`, `section_id`, `game_event`, 8C42D240 `game_lobby_players` |
| 65 / 66 | 8C019F50 `TLobby_on_recv_burst_game` / 8C01A510 `TLobby_on_recv_exit_game` | arrivée / départ d'un joueur dans la partie |
| 68 / 69 | 8C01A644 `TLobby_on_recv_burst_lobby` / 8C01A8A0 `TLobby_on_recv_exit_lobby` | idem dans le lobby |

### 5.2 Identifiants de client et joueurs

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C428D48 | `local_slot` | identifiant du joueur local (0..11) | certain |
| 8C428D58 | `leader_slot` | chef de partie (commandes 64, 65, 67, 68) | probable |
| 8C42D92C | `player_array` | `TObjPlayer *[12]` indexé par identifiant | certain |
| 8C021EF8 | `get_player_by_id` | nul si identifiant ≥ 12 ou 0xFFFF | code prouvé (`tests/mwshc/player_handlers.cpp`) |
| 8C42D240 | `game_lobby_players` | 4 entrées de 0x20 : étiquette, numéro de carte, IP, identifiant, nom | probable |
| 8C42950C | `lobby_players_data` | 12 fiches de joueur de 0x43C | probable |
| 8C42D167 | `lobby_player_names` | 12 noms de 0x10 | probable |
| 8C428D60 | `section_id` | de la commande 64 | probable |
| 8C42C7E8 | `disable_udp` | de la commande 64 ; 1 = tout par TCP | probable |

Source : `symbols/globals.csv`. En partie : 4 joueurs au plus (identifiants 0..3, voir la phase de
`TGameProtocol`) ; lobby : 12. Niveau : probable (bornes lues dans le code ; nombre de places du
lobby d'après les tableaux de 12).

### 5.3 Arrivée dans une partie

1. 64 → 8C019888 `TLobby_on_recv_start_game` (données des joueurs, chef).
2. Chaque client envoie 6x70 (8C01B1AC `send_player_data_6x70`) ; les autres créent le joueur
   (8C01B230 `sub6x70_handler`) et ouvrent un `TPacket`.
3. 65 chez les présents → 8C019F50 `TLobby_on_recv_burst_game` ; le chef envoie 6x6D, 6x6B, 6x6C,
   6x6E, 6x6F puis 6x71 (22 §9), puis 6F (8C02FA10 `TProtocol_send_burst_end`).
4. Le nouveau client se signale chargé par 6x72.

Niveau : analyse certaine pour l'ordre des appels (lecture de `build/src/game/units/TLobby.c`).

## 6. Fonctions clés (résumé)

| Adresse | Nom | Rôle | Preuve |
|---|---|---|---|
| 8C02CC88 | `TProtocol_ctor` | lit l'identifiant matériel, met les rappels à 0 | `tests/mwshc/units/TProtocol.cpp` |
| 8C02D158 | `TProtocol_run_task` | réception par image | idem |
| 8C02D238 | `TProtocol_parse_packet` | découpage, borne 0x8000 | idem |
| 8C02D368 | `TProtocol_handle_command` | table de 61 commandes | idem |
| 8C02E3FC | `cmd_60_handler` | 60, 62 → sous-commandes | idem |
| 8C02FCF4 | `cmd_B2_handler` | exécute du code reçu | idem |
| 8C0380D0 | `PSOV2Encryption_init` | clé | `tests/mwshc/units/PSOV2Encryption.cpp` |
| 8C0381FC | `PSOV2Encryption_encrypt` | XOR par mots | idem |
| 8C036F7C | `dispatch_received_subcommands` | répartiteur TCP | `tests/mwshc/units/TGameProtocol.cpp` |
| 8C037048 | `dispatch_subcommand` | répartiteur local | idem |
| 8C036BEC | `send_subcommand` | envoi 60 + local | `tests/mwshc/units/gap_8C036B84.cpp` |
| 8C036B84 | `send_or_dispatch_subcommand` | UDP ou TCP + local | idem |
| 8C015244 | `TLobby_ctor` | crée `root_protocol`, installe les rappels | `tests/mwshc/units/TLobby.cpp` |
| 8C0156D0 | `online_begin_registration` | Dricas puis connexion au serveur d'inscription | idem |
| 8C3D7474 | `AT_apiCall` | entrée de la pile | `tests/mwshc/sdksrc/tcp_disp.c` |

## 7. Globales clés

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C429500 | `root_protocol` | `TProtocol *` ; nul hors ligne | certain |
| 8C4732C4 | `game_protocol` | `TGameProtocol *` | certain |
| 8C4732C0 | `game_protocol_aux` | parent des `TPacket` | probable |
| 8C4732C8 | `dispatching_local_subcommand` | 1 pendant un traitement local | probable |
| 8C2F8E2C | `subcommand_handlers` | 146 traitants | certain |
| 8C2F8E18 | `subcommand_class_flags` | filtre par zone | probable |
| 8C2F3358 | `protocol_command_handlers` | table des commandes (remplie au 1er appel) | probable |
| 8C2F307C | `protocol_command_ptmf_init` | source de la copie | probable |
| 8C43B984 | `server_redirect_address` | redirection (19) | probable |
| 8C43B988 | `server_redirect_port` | | probable |
| 8C43B9F0 | `floor_change_packet` | copie des 0x80 octets de la commande 64 | probable |
| 8C2F3738 | `lobby_server_copyright` | base des textes de trace de `TProtocol` (`+ k`) | certain |
| 8C2EE530 | `ver2_features_enabled` | 1 ; garde des fonctions propres à la version 2 | probable |
| 8C42C7E4 | `lobby_state` | automate du lobby | probable |
| 8C345EC8 | `AT_CardType` | 1 modem, 2 LAN | probable |
| 8C472CA8 | `socket_call_busy` | appel de pile en cours | probable |

Source : `symbols/globals.csv`.

## 8. Points d'accroche

| But | Où | Détail |
|---|---|---|
| Nouveau comportement d'une sous-commande | `8C2F8E2C + 8*i + 4` | 22 §10 |
| Nouveau traitant de commande serveur | `8C2F307C + 12*k + 8` | 21 §8 (pas 8C2F3358 seul) |
| Réagir à un événement du serveur | rappels +0xB120..+0xB1D4 de 8C429500 `root_protocol` | après 8C015244 `TLobby_ctor` |
| Intercepter les envois TCP | vtable 8C26C9A0 `TProtocol` + 0x2C | r4 = this, r5 = données, r6 = taille ; avant chiffrement |
| Intercepter les envois UDP | vtable de `TPacket` (8C270DF8) + 0x2C | file déjà construite |
| Intercepter les réceptions TCP | 8C02D368 `TProtocol_handle_command` | paquet clair, complet |
| Intercepter toute la pile | 8C3D7474 `AT_apiCall` | 23 §9 |
| Envoyer une sous-commande | appeler 8C036BEC `send_subcommand(r4 = bloc)` | traitement local inclus |
| Envoyer à un seul client | 8C036C58 `send_pso_data_to_client_short(bloc, client)` | commande 62 |

## 9. Pièges

- **Code partagé.** `PSOV2Encryption` sert aussi de générateur aléatoire (objets, quêtes, VMU) :
  ne pas le modifier pour le réseau seul (21 §6.2).
- **Chiffrement en place.** 8C010BCC `TTcpSocket_send` chiffre le tampon de l'appelant.
- **Traitement local.** Une sous-commande envoyée est aussi traitée localement, même hors ligne.
- **Tables recopiées.** La table des commandes est remplie au premier appel ; celle des
  sous-commandes ne l'est pas.
- **Attentes qui dessinent.** `open`, `send`, `resolve_domain` et `wait_send_drain` bouclent en
  appelant le rendu (8C0337CC `TMainTask_render`) et `njWaitVSync` : le jeu ne progresse pas, mais
  le rendu tourne. Un patch dans un rendu peut donc s'exécuter au milieu d'un envoi.
- **Interruptions.** Les rappels de la pile (8C010DE0 `TTcpSocket_notify`) ne s'exécutent pas dans
  la tâche `TProtocol` (23 §10). `socket_call_busy` encadre chaque appel du jeu.
- **Garde mémoire basse.** `TProtocol` vérifie 8C004000 `low_ram_guard` (0x4000 octets) et boucle
  sans fin si un mot est non nul : ne rien y écrire.
- **Ordre des octets.** Tout est petit-boutiste, sauf ports et adresses IP (ordre réseau, convertis
  par 8C010728 `TSocket_set_port`).
- **Deux compilateurs.** Le jeu est en mwshc, la pile en SHC (23 §10). Les tables et rappels du jeu
  appellent du mwshc.
- **Image modifiée.** `build/baserom.bin` est un vidage de l'Enhancement Pack
  (`symbols/image-sources.md`) ; les noms d'hôte et quelques talons peuvent venir de l'EP. Rien ici
  n'est tiré des vidages patchés (docs/84).

## 10. Modifier X → regarder Y

| Modifier | Regarder |
|---|---|
| l'effet d'une action réseau (6xNN) | le traitant dans 8C2F8E2C `subcommand_handlers` (22 §4.3), pas l'expéditeur |
| où une sous-commande est acceptée (lobby, cité, terrain) | drapeaux de l'entrée et 8C2F8E18 `subcommand_class_flags` (22 §4.2) |
| la réaction à une commande du serveur | 8C2F307C `protocol_command_ptmf_init` et le rappel +0xB1xx (21 §4, §8) |
| le serveur ou le port de connexion | 8C0156D0 `online_begin_registration`, 8C02FE0C `TProtocol_send_regist_check_v2` (21 §6.1) |
| la synchronisation d'un joueur qui rejoint | 8C019F50 `TLobby_on_recv_burst_game`, 6x6B..6x71 (22 §9) |
| le chiffrement | 8C010BCC `TTcpSocket_send`, 8C010DE0 `TTcpSocket_notify` (pas `PSOV2Encryption`, partagé) |
| le choix TCP / UDP pour les pairs | 8C42C7E8 `disable_udp`, 8C036B84 `send_or_dispatch_subcommand` |
| la liaison (modem, LAN, DNS) | 8C036264 `online_network_start`, 8C3D7474 `AT_apiCall` (23) |
| les joueurs d'une partie ou du lobby | 8C428D48 `local_slot`, 8C42D92C `player_array`, 8C42D240 `game_lobby_players` (§5.2) |

## 11. Zones inconnues

- Lecteurs des rappels +0xB120 et +0xB18C de `TProtocol` (21 §4.3).
- Pools littéraux exacts des répartiteurs de sous-commandes (pour déplacer la table).
- Rôle détaillé de chaque sous-commande : seuls les types de paramètres sont connus pour la plupart
  (22 §4.3) ; 8C19547C `sub6x60_handler` et 8C1ED4DC `sub6x33_handler` ne sont pas prouvés.
- 8C02DF90 `cmd_0E_handler` reste `near`.
- Valeur d'`AT_CardType` sur le disque ; origine du talon 8C23859C `UA_Query`.
- Fil exact entre le rappel de réception et la coroutine de la pile (interruption ou coroutine).
