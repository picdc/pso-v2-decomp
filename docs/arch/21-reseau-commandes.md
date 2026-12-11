# 21 — Réseau : commandes du serveur (TProtocol)

Sous-document de [20-reseau.md](20-reseau.md). Il couvre la classe `TProtocol` : réception et
découpage des paquets, table des commandes, rappels installés par `TLobby`, fonctions d'envoi, et
chiffrement.

Niveaux : **prouvé** = code identique à l'octet ; **analyse certaine** = lu dans le code ou dans
l'image ; **probable**, **hypothèse**. Source principale : `tests/mwshc/units/TProtocol.cpp` (90
fonctions `@addr`, unité 8C02CC88..8C030560, compilateur `r3ide`, `-O4`). Seule 8C02DF90
`cmd_0E_handler` reste `near` (6 octets d'écart, voir l'en-tête de sa définition dans ce fichier).

## 1. Rôle

- `TProtocol` (vtable 8C26C9A0 `TProtocol`, 0xB1D8 octets) est le client TCP du serveur de lobby et
  de jeu. Hiérarchie : `TProtocol` → `TTcpSocket` (8C26C464) → `TSocket` (8C26C494) → `TObject`.
  Source : `symbols/class-hierarchy.csv`.
- Une seule instance : 8C429500 `root_protocol`, créée par 8C015244 `TLobby_ctor` avec la
  sous-version 0x26. Nulle hors ligne. Source : `tests/mwshc/units/TLobby.cpp`, `symbols/globals.csv`.
- Elle décode les paquets, appelle un traitant `cmd_XX_handler` par numéro, et chaque traitant
  appelle un rappel (pointeur de fonction en +0xB120..+0xB1D4) que `TLobby` remplit.

## 2. Schéma d'appel par image

```
tâche TObject (arbre des tâches, voir 10-moteur.md)
  8C02D158 TProtocol_run_task                       (vtable 8C26C9A0 +0x0C)
    contrôle de 8C004000 low_ram_guard (boucle infinie si un mot est non nul)
    si abort_flag (+0x2A) : close (vtable +0x20), chiffrement coupé, connected = 0
    sinon si buffer_cleared (+0x2B) == 0 :            (des octets sont arrivés)
      8C43B980 = adresse du paquet en cours (+0x3120)
      8C02D238 TProtocol_parse_packet
        tant que le tampon de 0x800 (+0x74) n'est pas vide :
          lit la taille de l'en-tête (u16 en +2) ; > 0x8000 → abort_flag = 1
          recopie octet par octet (8C010778 TSocket_next) dans +0x3120
          paquet complet : 8C02D368 TProtocol_handle_command
                           (si +0xA88 « pings seuls » : seule la commande 1D est traitée,
                            les autres vont à 8C09CEE8 demo_record_packet)
      8C010E54 TTcpSocket_recv : réarme la réception (AT_apiCall 0x4119)

rappel asynchrone de la pile TCP (voir 23-reseau-pile-basse.md)
  8C010DE0 TTcpSocket_notify(taille, socket)
    socket = 8C2EDB48 tcp_socket_table[socket]
    déchiffre le tampon (+0x974 recv_crypt) ; buffer_cleared = 0 ; rappel +0xA60 s'il existe
```

Niveau : **prouvé** (`tests/mwshc/units/TProtocol.cpp`, `tests/mwshc/units/TTcpSocket.cpp`).

Conséquences :
- Au plus une réception de 0x800 octets est traitée par image.
- Un paquet peut s'étendre sur plusieurs réceptions : la position (+0x3118) et la taille (+0x311C)
  survivent d'une image à l'autre.
- Plusieurs paquets dans un même tampon sont traités dans la même image.

## 3. En-tête d'un paquet

| Octet | Champ | Niveau |
|---|---|---|
| +0 | numéro de commande (u8) | prouvé |
| +1 | drapeau (u8) : nombre d'entrées, code de retour, client visé (62, 6D) | prouvé |
| +2 | taille totale en octets, en-tête compris (u16, petit-boutiste) | prouvé |

Structure `PktHeader` de `tests/mwshc/units/TProtocol.cpp`.

## 4. Table des commandes

### 4.1 Forme

- 8C02D368 `TProtocol_handle_command` (prouvé) contient une table statique locale de 62 entrées de
  16 octets : `{u32 commande ; pointeur de méthode de 12 octets}`, terminée par une commande 0.
- La table vit en 8C2F3358 `protocol_command_handlers`. Les numéros y sont déjà dans l'image. Les
  pointeurs de méthode sont **recopiés au premier appel** depuis 8C2F307C
  `protocol_command_ptmf_init` (61 × 12 octets `{0, -1, fonction}`), sous la garde 8C43BA70
  `protocol_command_handlers_ready`. Source : `build/src/game/units/TProtocol.c`,
  `symbols/globals.csv`. Niveau : analyse certaine.
- Recherche linéaire ; la première entrée qui porte le numéro gagne. Numéro inconnu : trace
  `lobby_server_copyright + 0x85` puis `abort_flag` = 1 (connexion coupée). Prouvé.
- Le mot « fonction » de l'entrée k est en `8C2F307C + 12*k + 8` (colonne « mot » ci-dessous).

### 4.2 Les 61 commandes

Colonne « rappel » : champ de `TProtocol` appelé par le traitant (offsets de
`tests/mwshc/units/TProtocol.cpp`). Colonne « installé » : fonction posée par 8C015244
`TLobby_ctor` (`tests/mwshc/units/TLobby.cpp`). Les noms `cmd_XX_handler` sont `certain` ou
`probable` dans `build/src/index.csv`.

| k | Mot | Cmd | Traitant | Rappel | Rôle | Installé | Code |
|---:|---|---|---|---|---|---|---|
| 0 | 8C2F3084 | 01 | 8C02DAC4 `cmd_01_handler` | +0xB138 | erreur du serveur (texte en +0xC) | 8C017918 `TLobby_on_recv_error` | prouvé |
| 1 | 8C2F3090 | 03 | 8C02DB60 `cmd_03_handler` | +0xB124 | réponse à l'inscription (03) | 8C0186B4 `TLobby_on_recv_regist` | prouvé |
| 2 | 8C2F309C | 04 | 8C02DBCC `cmd_04_handler` | +0xB128 | réponse de connexion : drapeau 0 = admis, copie l'étiquette, `connected` = 1 | 8C018974 `TLobby_on_recv_login` | prouvé |
| 3 | 8C2F30A8 | 05 | 8C02DD30 `cmd_05_handler` | +0xB12C | déconnexion : ferme le socket, coupe le chiffrement | 8C019154 `TLobby_on_recv_logout` | prouvé |
| 4 | 8C2F30B4 | 06 | 8C02DD8C `cmd_06_handler` | +0xB13C | discussion | nul (non installé) | prouvé |
| 5 | 8C2F30C0 | 07 | 8C02DDC8 `cmd_07_handler` | +0xB130 | liste de menus (07, A0 navires, A1 blocs) ; copie `flag` entrées de 0x1C en +0xF14 | 8C01947C `TLobby_on_recv_dir_list` | prouvé |
| 6 | 8C2F30CC | 08 | 8C02DE60 `cmd_08_handler` | +0xB134 | liste des parties | 8C01976C `TLobby_on_recv_game_list` | prouvé |
| 7 | 8C2F30D8 | 0E | 8C02DF90 `cmd_0E_handler` | +0xB148 | début de partie (ancien) ; boucle infinie si l'étiquette locale manque | nul (non installé) | **near** (non prouvé) |
| 8 | 8C2F30E4 | 64 | 8C02E098 `cmd_64_handler` | +0xB150 | entrée dans une partie ; recopie 0x80 octets en 8C43B9F0 | 8C019888 `TLobby_on_recv_start_game` | prouvé |
| 9 | 8C2F30F0 | 12 | 8C02E154 `cmd_12_handler` | - | trace seule |  | prouvé |
| 10 | 8C2F30FC | 16 | 8C02E168 `cmd_16_handler` | - | trace seule |  | prouvé |
| 11 | 8C2F3108 | 44 | 8C02E17C `cmd_44_handler` | +0xB1A8 | en-tête de fichier de quête | 8C20826C `quest_file_open_received` | prouvé |
| 12 | 8C2F3114 | 13 | 8C02E224 `cmd_13_handler` | +0xB1AC | bloc de fichier de quête | 8C208490 `quest_file_chunk_received` | prouvé |
| 13 | 8C2F3120 | 14 | 8C02E25C `cmd_14_handler` | - | trace seule |  | prouvé |
| 14 | 8C2F312C | 11 | 8C02E270 `cmd_11_handler` | +0xB140 | message du serveur (texte en +0xC) | 8C0193B0 `TLobby_on_recv_message` | prouvé |
| 15 | 8C2F3138 | 18 | 8C02F63C `cmd_18_handler` | +0xB174 | résultat d'inscription (18, 90) ; `regist_state` = drapeau | 8C017DCC `TLobby_on_recv_pso_regist_check` | prouvé |
| 16 | 8C2F3144 | 17 | 8C02FF24 `cmd_17_handler` | - | clés (17, 9B) : initialise les deux PSOV2Encryption, répond 9A |  | prouvé |
| 17 | 8C2F3150 | 19 | 8C02E2A8 `cmd_19_handler` | - | redirection : adresse et port dans 8C43B984 et 8C43B988, rouvre le socket |  | prouvé |
| 18 | 8C2F315C | 1A | 8C02DB28 `cmd_1A_handler` | +0xB144 | texte | 8C01940C `TLobby_on_recv_text` | prouvé |
| 19 | 8C2F3168 | 1B | 8C02E3D4 `cmd_1B_handler` | - | trace seule |  | prouvé |
| 20 | 8C2F3174 | 1C | 8C02E3E8 `cmd_1C_handler` | - | trace seule |  | prouvé |
| 21 | 8C2F3180 | 60 | 8C02E3FC `cmd_60_handler` | - | sous-commandes (60, 62) → 8C036F7C |  | prouvé |
| 22 | 8C2F318C | 62 | 8C02E3FC `cmd_60_handler` | - | sous-commandes (60, 62) → 8C036F7C |  | prouvé |
| 23 | 8C2F3198 | 6C | 8C02E414 `cmd_6C_handler` | - | sous-commandes (6C, 6D) → 8C036F7C, avec trace |  | prouvé |
| 24 | 8C2F31A4 | 6D | 8C02E414 `cmd_6C_handler` | - | sous-commandes (6C, 6D) → 8C036F7C, avec trace |  | prouvé |
| 25 | 8C2F31B0 | 81 | 8C02E5B8 `cmd_81_handler` | +0xB184 | courrier simple | 8C20AB64 `simple_mail_store_received` | prouvé |
| 26 | 8C2F31BC | 41 | 8C02E540 `cmd_41_handler` | +0xB188 | réponse de recherche de joueur | 8C2183A4 `user_search_result_add` | prouvé |
| 27 | 8C2F31C8 | 88 | 8C02FD80 `cmd_88_handler` | +0xB1CC | couleurs des flèches du lobby | 8C01BA80 `TLobby_on_player_arrow_color_list` | prouvé |
| 28 | 8C2F31D4 | 8A | 8C02FDC4 `cmd_8A_handler` | +0xB1D0 | nom du lobby | non installé par 8C015244 `TLobby_ctor` | prouvé |
| 29 | 8C2F31E0 | 80 | 8C02E44C `cmd_80_handler` | +0xB15C | identifiant généré (paquet de 16 octets par valeur) | 8C01A91C `TLobby_on_recv_generate_id` | prouvé |
| 30 | 8C2F31EC | 67 | 8C02E0F0 `cmd_67_handler` | +0xB158 | entrée dans un lobby | 8C019B14 `TLobby_on_recv_start_lobby` | prouvé |
| 31 | 8C2F31F8 | 83 | 8C02E494 `cmd_83_handler` | - | liste des lobbies en +0x1D14 (0x10 × 0xC) |  | prouvé |
| 32 | 8C2F3204 | 1D | 8C02E578 `cmd_1D_handler` | - | ping : répond 1D |  | prouvé |
| 33 | 8C2F3210 | 65 | 8C02F43C `cmd_65_handler` | +0xB164 | arrivée d'un joueur dans la partie | 8C019F50 `TLobby_on_recv_burst_game` | prouvé |
| 34 | 8C2F321C | 66 | 8C02F47C `cmd_66_handler` | +0xB168 | départ d'un joueur de la partie | 8C01A510 `TLobby_on_recv_exit_game` | prouvé |
| 35 | 8C2F3228 | 68 | 8C02F4BC `cmd_68_handler` | +0xB16C | arrivée d'un joueur dans le lobby | 8C01A644 `TLobby_on_recv_burst_lobby` | prouvé |
| 36 | 8C2F3234 | 69 | 8C02F4F8 `cmd_69_handler` | +0xB170 | départ d'un joueur du lobby | 8C01A8A0 `TLobby_on_recv_exit_lobby` | prouvé |
| 37 | 8C2F3240 | 90 | 8C02F63C `cmd_18_handler` | +0xB174 | résultat d'inscription (18, 90) ; `regist_state` = drapeau | 8C017DCC `TLobby_on_recv_pso_regist_check` | prouvé |
| 38 | 8C2F324C | 91 | 8C02F534 `cmd_91_handler` | - | clés (serveur d'inscription) : initialise le chiffrement, répond 90 |  | prouvé |
| 39 | 8C2F3258 | 92 | 8C02F74C `cmd_92_handler` | +0xB178 | réponse d'enregistrement | 8C0187C8 `TLobby_on_register_response` | prouvé |
| 40 | 8C2F3264 | 95 | 8C02F794 `cmd_95_handler` | +0xB180 | demande des données du personnage | 8C018FF4 `TLobby_handle_request_chara_data` | prouvé |
| 41 | 8C2F3270 | A0 | 8C02DDC8 `cmd_07_handler` | +0xB130 | liste de menus (07, A0 navires, A1 blocs) ; copie `flag` entrées de 0x1C en +0xF14 | 8C01947C `TLobby_on_recv_dir_list` | prouvé |
| 42 | 8C2F327C | A1 | 8C02DDC8 `cmd_07_handler` | +0xB130 | liste de menus (07, A0 navires, A1 blocs) ; copie `flag` entrées de 0x1C en +0xF14 | 8C01947C `TLobby_on_recv_dir_list` | prouvé |
| 43 | 8C2F3288 | A2 | 8C02E5F0 `cmd_A2_handler` | +0xB1A0 | liste des menus de quêtes | 8C20813C `quest_list_received` | prouvé |
| 44 | 8C2F3294 | A3 | 8C02E608 `cmd_A3_handler` | +0xB1A4 | information de quête | 8C208178 `quest_info_received` | prouvé |
| 45 | 8C2F32A0 | A4 | 8C02E620 `cmd_A4_handler` | +0xB1B0 | liste des quêtes | 8C01A940 `TLobby_on_recv_quest_list` | prouvé |
| 46 | 8C2F32AC | A5 | 8C02E6B0 `cmd_A5_handler` | +0xB1B4 | information de quête | 8C01AA50 `TLobby_on_recv_quest_info` | prouvé |
| 47 | 8C2F32B8 | A6 | 8C02E1B4 `cmd_A6_handler` | +0xB1B8 | en-tête de quête VMU | 8C22D3E4 `vm_quest_file_open_received` | prouvé |
| 48 | 8C2F32C4 | A7 | 8C02E1EC `cmd_A7_handler` | +0xB1BC | bloc de quête VMU | 8C22D620 `vm_quest_file_chunk_received` | prouvé |
| 49 | 8C2F32D0 | 97 | 8C02F984 `cmd_97_handler` | +0xB190 | réponse de somme de contrôle | 8C019198 `TLobby_on_checksum_reply` | prouvé |
| 50 | 8C2F32DC | B0 | 8C02E6C8 `cmd_B0_handler` | +0xB1C8 | appel d'urgence | 8C019470 `TLobby_on_recv_emergency_call` | prouvé |
| 51 | 8C2F32E8 | 1F | 8C02DEF8 `cmd_1F_handler` | +0xB1C4 | liste de textes | 8C019674 `TLobby_on_recv_text_list` | prouvé |
| 52 | 8C2F32F4 | B1 | 8C02FAFC `cmd_B1_handler` | +0xB194 | heure du serveur | 8C01B94C `TLobby_on_recv_current_time` | prouvé |
| 53 | 8C2F3300 | C0 | 8C02FB94 `cmd_C0_handler` | +0xB198 | options de recherche | 8C01B970 `TLobby_on_recv_choice_search_options` | prouvé |
| 54 | 8C2F330C | C4 | 8C02FCBC `cmd_C4_handler` | +0xB19C | résultat de recherche | 8C01B97C `TLobby_on_recv_choice_search_reply` | prouvé |
| 55 | 8C2F3318 | B2 | 8C02FCF4 `cmd_B2_handler` | - | code exécutable reçu : reloge, vide le cache, appelle, répond B3 (résultat, CRC32) |  | prouvé |
| 56 | 8C2F3324 | 02 | 8C030110 `cmd_02_handler` | - | clés (serveur de jeu) : initialise le chiffrement, répond 9D |  | prouvé |
| 57 | 8C2F3330 | 9A | 8C0300C8 `cmd_9A_handler` | +0xB174 | résultat d'inscription v2 | 8C017DCC `TLobby_on_recv_pso_regist_check` | prouvé |
| 58 | 8C2F333C | 9B | 8C02FF24 `cmd_17_handler` | - | clés (17, 9B) : initialise les deux PSOV2Encryption, répond 9A |  | prouvé |
| 59 | 8C2F3348 | 9C | 8C030358 `cmd_9C_handler` | +0xB178 | réponse d'enregistrement v2 | 8C0187C8 `TLobby_on_register_response` | prouvé |
| 60 | 8C2F3354 | C5 | 8C030530 `cmd_C5_handler` | +0xB1D4 | données du mode défi | 8C01BAE8 `TLobby_on_player_challenge_data` | prouvé |
| 61 | 8C2F3728 | 00 | — | — | fin de table | | |

Les commandes absentes (par exemple 09, 10, 40, 61, 84, 98, C1) sont des envois du client : le
serveur ne les renvoie pas. Si le serveur les envoie, la connexion est coupée (§4.1).

### 4.3 Rappels sans traitant connu

- +0xB120 reçoit 8C017D80 `TLobby_on_regist_check` et +0xB18C reçoit 8C019164
  `lobby_reply_save_count_check`. Aucun traitant de `tests/mwshc/units/TProtocol.cpp` ne les lit.
  Lecteur : **inconnu** (chercher `0xb120` et `0xb18c` dans `build/src/game/`).

## 5. Fonctions d'envoi (client → serveur)

Toutes appellent `send` par la vtable (+0x2C, 8C02D224 `TProtocol_send` → 8C010BCC
`TTcpSocket_send`). Prouvées par `tests/mwshc/units/TProtocol.cpp`.

| Adresse | Nom | Cmd | Remarque |
|---|---|---|---|
| 8C02E700 | `TProtocol_send_regist` | 03 | identifiant matériel, sous-version, langue, série, clé |
| 8C02E7A8 | `TProtocol_send_login2` | 04 | drapeau = UDP coupé |
| 8C02E868 | `TProtocol_send_login3` | — | ouvre le socket vers 8C43B984 `server_redirect_address` |
| 8C02E910 | `TProtocol_send_logout` | 05 | `connected` = 0 |
| 8C02E95C | `TProtocol_send_chat` | 06 | taille = (longueur + 1 + 0xF) & ~3 |
| 8C02EA04 | `TProtocol_send_action` | 10 | choix dans un menu |
| 8C02EB7C | `TProtocol_send_action_flags` | 10 | idem avec drapeaux |
| 8C02ED00 | `TProtocol_send_info` | 09 | |
| 8C02ED60 | `TProtocol_send_game_list` | 08 | |
| 8C02EDAC | `TProtocol_send_text_list` | 1F | |
| 8C02EDF8 | `TProtocol_send_chara_data_v2` | 61 | personnage (0x4F4 octets) |
| 8C02EF5C | `TProtocol_send_update_chara_data_v2` | 98 | |
| 8C02F0C4 | `TProtocol_send_pso_data` | 60 | sous-commandes, copie dans 0x404 octets |
| 8C02F138 | `TProtocol_send_pso_data2` | 62 | drapeau = client visé |
| 8C02F1B0 | `TProtocol_send_pso_data_long2` | 6D | tampon de 0x8004 ; segments de 0x5B4 ; attente 8C010A1C `TProtocol_wait_send_drain` |
| 8C02F290 | `TProtocol_send_room_change` | 84 | |
| 8C02F304 | `TProtocol_send_find_user` | 40 | |
| 8C02F374 | `TProtocol_send_create_game` | C1 | nom, mot de passe, difficulté, bataille, défi, épisode |
| 8C02F684 | `TProtocol_send_pso_regist` | 9C | |
| 8C02F7C4 | `TProtocol_send_chat_message` | 81 | |
| 8C02F818 | `TProtocol_send_ship_list` | A0 | |
| 8C02F888 | `TProtocol_send_block_list` | A1 | |
| 8C02F8F8 | `TProtocol_send_request_quest_menu` | A2 | |
| 8C02F930 | `TProtocol_send_save_count_check` | 96 | |
| 8C02F9C0 | `TProtocol_send_quest_end` | A9 | |
| 8C02FA10 | `TProtocol_send_burst_end` | 6F | fin d'arrivée dans une partie |
| 8C02FA5C | `TProtocol_send_pso_dir_list` | 99 | |
| 8C02FAAC | `TProtocol_get_server_time` | B1 | |
| 8C02FB34 | `TProtocol_get_choice_list` | C0 | |
| 8C02FBCC | `TProtocol_put_choice_list` | C2 | |
| 8C02FC44 | `TProtocol_send_choice_seq` | C3 | |
| 8C02FD98 | `TProtocol_send_lobby_arrow` | 89 | |
| 8C02FDE0 | `TProtocol_send_request_lobby_name` | 8A | |
| 8C02FE0C | `TProtocol_send_regist_check_v2` | — | résout le nom d'hôte, ouvre le socket, arme la réception |
| 8C0303A0 | `TProtocol_send_pso_login_v2` | 9D | |

Réponses envoyées par des traitants : 1D (8C02E578 `cmd_1D_handler`), 90 (8C02F534
`cmd_91_handler`), 9A (8C02FF24 `cmd_17_handler`), 9D (8C030110 `cmd_02_handler`), B3 (8C02FCF4
`cmd_B2_handler`).

## 6. Connexion et chiffrement

### 6.1 Séquence

Lue dans `tests/mwshc/units/TProtocol.cpp` et `build/src/game/units/TLobby.c` (niveau analyse
certaine pour l'enchaînement, prouvé pour chaque fonction).

1. 8C0156D0 `online_begin_registration` appelle 8C036524 `dricas_ua_query`, puis 8C02FE0C
   `TProtocol_send_regist_check_v2` avec un nom d'hôte et le port 0x23F0. Les noms d'hôte sont des
   pointeurs de chaînes en `.data` (8C2EE97C, 8C2EE98C, 8C2EE99C ; choix par le résultat de Dricas et
   par un test d'affichage). Source : `build/src/game/units/TLobby.c`.
2. Le serveur envoie 17 (ou 91 pour l'ancien serveur, 9B). Le traitant compare la chaîne de copyright
   reçue à une chaîne attendue, initialise `recv_crypt` (+0x974) par la clé serveur et `send_crypt`
   (+0x88C) par la clé client, met `encryption_enabled` (+0xA5C) à 1, et répond 9A (ou 90).
3. Le serveur répond 9A/18/90 (résultat d'inscription), puis peut rediriger par 19 : 8C02E2A8
   `cmd_19_handler` ferme le socket et rouvre vers la nouvelle adresse (8C02E868
   `TProtocol_send_login3`).
4. Le serveur de jeu envoie 02 : 8C030110 `cmd_02_handler` compare la chaîne à 8C2F3070 (texte
   attendu), réinitialise les clés et répond 9D (0xCC octets, ou 0x130 avec l'extension
   « rencontre » si +0xA84).
5. Le serveur répond 04 : drapeau 0 → étiquette de carte copiée en +0xA6C, `connected` (+0xA7C) = 1.
6. Puis 07/A0/A1 (menus), 83 (lobbies), 67 (entrée dans un lobby), 64 (entrée dans une partie).

Si la chaîne de copyright ne correspond pas, le traitant ferme le socket sans répondre.

### 6.2 Chiffrement PSO V2

- Unité `PSOV2Encryption` (à partir de 8C0380A0 `PSOV2Encryption_ctor`), prouvée par `tests/mwshc/units/PSOV2Encryption.cpp`.
- Générateur soustractif de 56 mots (position +0, flux +4). 8C0380D0 `PSOV2Encryption_init`
  (graine), 8C038194 `PSOV2Encryption_next`, 8C0381FC `PSOV2Encryption_encrypt` (XOR mot à mot).
- Taille arrondie au multiple de 4 supérieur : `(taille + 3) / 4` mots. Prouvé.
- Envoi : 8C010BCC `TTcpSocket_send` chiffre **en place** le tampon de l'appelant si
  `encryption_enabled`. Réception : 8C010DE0 `TTcpSocket_notify` déchiffre le tampon de 0x800 en place.
- Le même code sert de générateur aléatoire ailleurs : objets lâchés, sauvegarde VMU, quêtes
  téléchargées, code reçu (8C1058FC `psov2_decrypt_load_rel_code`). Relevé : appelants de
  `PSOV2Encryption_init` dans 11 fichiers de `build/src/game/`. Niveau : analyse certaine.

## 7. Structure `TProtocol` (offsets clés)

Source : `tests/mwshc/units/TProtocol.cpp` (prouvé par l'usage dans le code prouvé) et
`tests/mwshc/units/TTcpSocket.cpp` pour la partie `TSocket`.

| Offset | Champ | Rôle |
|---|---|---|
| +0x18 | vtable | `TObject` |
| +0x20 | adresse IPv4 (4 octets, ordre réseau) | `TSocket` |
| +0x24 / +0x26 | port destination / source (ordre réseau) | |
| +0x28 | numéro de socket (-1 = fermé) | |
| +0x2A | `abort_flag` | 1 → fermeture à la prochaine image |
| +0x2B | `buffer_cleared` | 0 = octets reçus à traiter |
| +0x2C / +0x2E | taille / position de lecture du tampon | |
| +0x30 | envoi en cours | remis à 0 par 8C010DAC `TTcpSocket_on_send_complete` |
| +0x74 | tampon de réception (0x800) | |
| +0x88C / +0x974 | `send_crypt` / `recv_crypt` (0xE8 chacun) | |
| +0xA5C | `encryption_enabled` | |
| +0xA60 | rappel de réception | |
| +0xA64 | identifiant matériel (8 octets, de syCfgGetIndividualID) | |
| +0xA6C | étiquette de carte (8 octets) | copiée par 04 |
| +0xA74 | sous-version (u16, 0x26) | |
| +0xA78 | `regist_state` | |
| +0xA7C | `connected` | les envois 60/62/6D/84/40/C1 ne partent que s'il vaut 1 |
| +0xA80 | en partie | |
| +0xA84 | extension « rencontre » à joindre au 9D | |
| +0xA88 | pings seuls | posé par 8C017B94 `root_protocol_set_pings_only` |
| +0xA8C | nombre d'entrées de menu | |
| +0xA94 | nombre de lobbies | |
| +0xA9C | UDP coupé | |
| +0xAA0 | langue | |
| +0xAF4 | données du personnage (0x41C) | |
| +0xF14 | entrées de menu (0x40 × 0x1C) | |
| +0x1614 | deuxième jeu d'entrées (0x40 × 0x1C) | |
| +0x1D14 | lobbies (0x10 × 0xC) | |
| +0x1DD4 | quêtes (0x1E × 0x98) | |
| +0x3024..+0x3118 | identifiants : série, clés, mot de passe, nom | |
| +0x3118 / +0x311C | position / taille du paquet en cours | |
| +0x3120 | paquet en cours (0x8000) | aussi pointé par 8C43B980 |
| +0xB120..+0xB1D4 | rappels (§4.2) | |

## 8. Points d'accroche

| But | Où | Comment | Niveau |
|---|---|---|---|
| Remplacer le traitant d'une commande | mot `8C2F307C + 12*k + 8` | nouvelle adresse ; signature `void f(TProtocol *this, void *pkt)` (r4, r5). Le patch doit être en place avant le premier paquet | analyse certaine |
| Changer le numéro d'une commande | mot `8C2F3358 + 16*k` | | analyse certaine |
| Ajouter une commande | — | aucune place libre : 61 entrées pleines et terminateur. Remplacer une entrée « trace seule » (12, 14, 16, 1B, 1C) | analyse certaine |
| Réagir à un événement sans toucher au protocole | rappel +0xB120..+0xB1D4 de `root_protocol` | écrire le pointeur après 8C015244 `TLobby_ctor` | prouvé |
| Intercepter tous les envois TCP | vtable 8C26C9A0 `TProtocol` + 0x2C | pointe 8C02D224 `TProtocol_send` ; r4 = this, r5 = données, r6 = taille | analyse certaine |
| Intercepter tous les paquets reçus | 8C02D368 `TProtocol_handle_command` | un seul appelant : 8C02D238 `TProtocol_parse_packet` (deux sites d'appel) | prouvé |
| Exécuter du code fourni par le serveur | commande B2 | 8C02FCF4 `cmd_B2_handler` : 8C1058CC `rel_relocate_received_code`, 8C3784A6 `syCacheOCBP`, appel, CRC 8C01C440 `crc32_compute` | prouvé |

## 9. Pièges

- **Chiffrement en place.** Un tampon passé à `send` est chiffré. Ne pas le relire ni le renvoyer.
  8C02F0C4 `TProtocol_send_pso_data` copie d'abord dans un tampon local ; un appel direct à `send`
  ne copie pas.
- **Tailles non multiples de 4.** Le chiffrement traite des mots entiers. Une taille impaire XOR des
  octets au-delà et décale le flux de clés côté serveur.
- **Bornes.** 8C02DDC8 `cmd_07_handler` copie `drapeau` entrées dans un tableau de 0x40 sans borne ;
  8C02E494 `cmd_83_handler` copie `drapeau` lobbies dans 0x10 places quand 8C2EE530
  `ver2_features_enabled` est non nul. 8C02F0C4 `TProtocol_send_pso_data` copie sans borne dans 0x400.
- **Table recopiée.** Patcher 8C2F3358 seul ne change pas les fonctions : la copie depuis 8C2F307C
  écrase les pointeurs au premier appel.
- **Boucle infinie volontaire.** 8C02DF90 `cmd_0E_handler` boucle sans fin si l'étiquette locale
  manque dans le paquet ; le contrôle 8C004000 `low_ram_guard` aussi (dans `run_task`, `parse_packet`,
  le constructeur et plusieurs traitants).
- **Attentes bloquantes.** 8C010BCC `TTcpSocket_send` attend la fin de l'envoi précédent (1 200
  images au plus) en appelant `njWaitVSync` ; 8C010A1C `TProtocol_wait_send_drain` attend jusqu'à
  1 800 images. Le jeu ne progresse pas pendant ce temps (seul l'indicateur réseau est dessiné).
- **Pile.** `TProtocol_send_*` mettent leurs paquets sur la pile (jusqu'à 0x4F4 octets pour 61,
  0x404 pour 60). Un traitant appelé dans `handle_command` s'ajoute à cette profondeur.
- **Compilateur.** Tout `TProtocol` est compilé par mwshc (`r3ide`). La pile TCP qu'il appelle est
  en SHC (voir 23-reseau-pile-basse.md).
