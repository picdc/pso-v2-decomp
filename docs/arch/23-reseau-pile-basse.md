# 23 — Réseau : pile basse (modem, PPP, LAN, TCP/IP, Dricas)

Sous-document de [20-reseau.md](20-reseau.md). Il couvre tout ce qui est sous les sockets du jeu :
l'entrée unique `AT_apiCall`, la pile TCP/IP du kit, le PPP et le modem (îlot SHC d'ACCESS), le pilote
LAN `dl_*`, la mise en route par le jeu, la pompe par vsync et l'îlot Dricas.

Niveaux : **prouvé** = adresse dans `symbols/proofs.csv` (fichier cité) ; **analyse** = nom et niveau
de `build/src/index.csv` ou `symbols/globals.csv`. Le code du kit (Katana, NETSDK) n'est cité que par
nom et adresse.

## 1. Rôle

- Le jeu parle à la pile par une seule fonction : 8C3D7474 `AT_apiCall(code, entrée, sortie)`.
  Appelants dans le jeu : `TTcpSocket`, `TUdpSocket` (`tests/mwshc/units/TTcpSocket.cpp`) et
  8C03601C `lan_network_configure`.
- La pile tourne **hors des tâches du jeu** : un gestionnaire d'interruption vsync bascule vers deux
  coroutines (PPP et TCP/IP). Aucune `TObject` ne la pompe.
- Deux liaisons : modem + PPP (`AT_CardType` = 1) ou adaptateur LAN (`AT_CardType` = 2).

## 2. Schéma d'appel

```
Démarrage du mode en ligne
  8C114FA4 game_mode_online_init                       (tests/mwshc/units/game_mode_online.cpp)
    TAdDialing (écran de numérotation, mode modem)
    8C036264 online_network_start                       (tests/mwshc/units/str_0.cpp)
      8C23C86C vsInitVSyncProc(8C115DAC online_frame_callback)
      AvepppInitialize (modem seulement) ; 8C3D7696 AT_init
      modem : 8C0357EC ppp_dial_phone_numbers -> AvepppOpen, attente d'AvepppGetStatus == 4
      LAN   : 8C03601C lan_network_configure -> IP fixe ou DHCP, AT_apiCall 0x4105 puis 0x4130
    TLobby_ctor, TGameProtocol_ctor, 8C0156D0 online_begin_registration (voir 21)

Chaque vsync (interruption, chaîne syChainAddHandler 0x900)
  8C23C7E0 vs_vsync_handler
    modem : ModemMainCall avant et après
    bascule vers les coroutines :
      8C23C7A0 vs_ppp_daemon_task   -> 8C2046D0 PP_TimerTask
      8C23C7C4 vs_tcpip_daemon_task -> 8C3D7504 TcpIntervalTimerTaskFunc
                                         (file vers DL_Recv ; IP_Timer, TCP_Timer, ARP)
    rappels de réception -> 8C010DE0 TTcpSocket_notify / 8C010F34 TUdpSocket_on_recv (jeu)

Appel du jeu
  8C3D7474 AT_apiCall(code, in, out)
    OS_CriticalLock ; (code & 0xFF00) == 0x4100 sinon -1
    8C40567C tcp_disp_api_table[code & 0xFF] -> DSP_Call*  -> API_* -> TCP_/UDP_/IP_/ARP_
    paquet sortant -> pilote : dl_* (LAN) ou DPD_* (PPP) choisi par 8C3D5930 pd_ftp_init

Fin
  8C115588 game_mode_online_release -> 8C0362D0 online_network_stop
```

Niveau : prouvé pour chaque fonction nommée avec fichier ; enchaînement : analyse certaine (lecture
de `build/src/game/units/str_0.c` et `build/src/third_party/shc_misc_8C23C698.c`).

## 3. `AT_apiCall` et la pile TCP/IP

- 8C3D7474 `AT_apiCall` : `build/src/sdk/tcp.c`, prouvé par la source C
  `tests/mwshc/sdksrc/tcp_disp.c` (SHC 5.1r13, `-fpu=single`, docs/240). Le même fichier prouve
  8C3D74CC `INI_AllocateBuffer`, 8C3D7504 `TcpIntervalTimerTaskFunc`, 8C3D7696 `AT_init` et
  8C3D76F2 `AT_disp`.
- Table 8C40567C `tcp_disp_api_table` : 56 traitants ; les cases libres pointent 8C3D6F1C
  `DSP_API_ErrorProcess`. Niveau : certain (`symbols/globals.csv`).
- Reste de la pile : bibliothèque Katana R10.1 `tcp.lib` (noms `r10.libtcp.a._*`), prouvée par
  `tests/mwshc/sdk/katana_libtcp.c` ; 9 fonctions `OS_*`/`TIMER_*` par
  `tests/mwshc/netsdk/netsdk104_tcp.c`.
- Non prouvées : 8C3D6320 `TCP_Rawsend` (appelle le modem si `AT_CardType` = 1) et 8C3D6E28
  `TCP_Drop`.

### 3.1 Codes utilisés par le jeu

| Code | Traitant | Appelant du jeu | Bloc d'entrée |
|---|---|---|---|
| 0x4110 | 8C3D6FF2 `DSP_CallTCP_Open` | 8C0107C0 `TTcpSocket_open` | 0x18 octets : adresse, port, port source, TTL 120 |
| 0x4113 | `DSP_CallTCP_Close` (8C3D70C0) | 8C010934 `TTcpSocket_close`, 8C01103C `TUdpSocket_close` | numéro de socket (+0x874) |
| 0x4114 | `DSP_CallTCP_Shutdown` (8C3D70E6) | 8C010934 `TTcpSocket_close` | idem |
| 0x4117 | 8C3D7168 `DSP_CallTCP_Stat` | 8C0109C8 `TTcpSocket_stat` | sortie : état (+0x884), place libre d'envoi (+0x888) |
| 0x4118 | `DSP_CallTCP_Send` (8C3D71C0) | 8C010BCC `TTcpSocket_send` | 0x14 octets : socket, rappel de fin, nombre, taille, données |
| 0x4119 | `DSP_CallTCP_Receive` (8C3D71E6) | 8C010E54 `TTcpSocket_recv` | +0x878 : socket, taille 0x800, tampon +0x74, rappel 8C010DE0 |
| 0x4120 | `DSP_CallUDP_Open` (8C3D7286) | 8C010FAC `TUdpSocket_open` | 0x1C octets, rappel 8C010F34 |
| 0x4121 | `DSP_CallUDP_Send` (8C3D72AC) | 8C0110FC `TUdpSocket_send` | 0x14 octets |
| 0x4105 / 0x4130 / 0x4106 | ifconfig up / route add / ifconfig down | 8C03601C `lan_network_configure`, 8C0362D0 `online_network_stop` | |

Les traitants à nom de bibliothèque portent le préfixe `r10.libtcp.a._` dans `build/src/index.csv`
(ici entre parenthèses, sans le nom exact).

## 4. PPP et modem (îlot SHC `access_ppp_tcp`)

- Îlot `build/src/third_party/access_ppp_tcp.c` (8C1F30F8..8C206350) : 657 fonctions, 650 prouvées :
  629 par `tests/mwshc/shc/` (SHC 5.1r13), 21 par la bibliothèque NETSDK104 (`tests/mwshc/netsdk/`). Code d'ACCESS (docs/67).

| Module | Plage | Entrées clés | Preuve |
|---|---|---|---|
| ASK (kana-kanji, pas réseau) | 8C1F30F8..8C1FA4CC | 8C1FA414 `FAskRom_Close` | `tests/mwshc/shc/ask_api.c` et voisins |
| DHCP | 8C1FA4CC..8C1FBB38 | 8C1FA4CC `dhc_init`, 8C1FA698 `dhc_acquire`, 8C1FA700 `dhc_release`, 8C1FABFE `dhc_poll` | `tests/mwshc/shc/ppp_dhc.c` |
| DNS | 8C1FBB38..8C1FC1D8 | 8C1FBEEC `ADNS_Initialize`, 8C1FBF54 `ADNS_GetTicket`, 8C1FBFCA `ADNS_LookUp`, 8C1FBFBC `ADNS_ReleaseTicket` | `tests/mwshc/shc/dns.c` |
| interface TCP du PPP | 8C1FC1D8..8C1FC2A0 | 8C1FC1EE `PP_ifconfig`, 8C1FC256 `PP_addroute` | `tests/mwshc/shc/ppp_tcp_call.c` |
| pilote de paquets PPP | 8C1FD78C..8C1FE194 | 8C1FDA54 `Pd_driver_info`, 8C1FDBEC `DPD_send_pkt`, 8C1FDFAE `PP_GetPPPStatus` | `tests/mwshc/shc/ppp_pk_drv.c` |
| port série | 8C1FE194..8C1FE510 | 8C1FE1FA `PP_ComOpen`, 8C1FE34E `PP_ComWrite` | `tests/mwshc/shc/ppp_ppcomdev.c` |
| cœur PPP | 8C1FE510..8C1FF208 | 8C1FEA7C `ppp_recv` | `tests/mwshc/shc/katana_libppp.c` |
| API PPP | 8C1FF208..8C1FFA98 | 8C1FF290 `ppp_call_open`, 8C1FF9DC `AvepppSetDns` | `tests/mwshc/shc/ppp_pppapi.c` |
| script de numérotation | 8C1FFA98..8C200F58 | 8C20032C `PP_GoScript`, 8C200CDC `WaitStringConnect` | `tests/mwshc/shc/ppp_pppcon.c` |
| automates LCP, IPCP, PAP | 8C200F58..8C203724 | 8C203174 `PP_dopap_user` | `tests/mwshc/shc/ppp_pppfsm.c` |
| API Aveppp / Avetcp | 8C204304..8C2045D8 | 8C2043CE `AvepppInitialize`, 8C2043EE `AvepppOpen`, 8C2044A4 `AvepppGetStatus`, 8C204418 `pppcall_wrap` | `tests/mwshc/shc/ppp_tcppapi.c` |
| minuteur | 8C2045D8..8C2047AC | 8C2046D0 `PP_TimerTask` | `tests/mwshc/shc/ppp_timer.c` |
| modem | 8C2047AC..8C206654 | 8C20486C `mdmInit`, 8C2048D4 `mdmOpen`, 8C205FD6 `mdmWrite` | `tests/mwshc/shc/mdm_api.c`, `tests/mwshc/shc/mdm_switch.c` |

- Le modem interne lui-même est piloté par `build/src/sdk/modem.c` (bibliothèque `libmodem`,
  8C3DD5D4..8C3FFE74, entièrement prouvée par `tests/mwshc/sdk/katana_libmodem.c` et
  `tests/mwshc/sdk/katana_r11b_libmodem.c`). Entrée : 8C3E7D60 `ModemMainCall` (préfixe de
  bibliothèque dans l'index).
- Réglages réseau en flash : `ntInf` dans `build/src/third_party/shc_misc_8C23E330.c`
  (8C23EAAA `ntInfInit`, 8C23EC18 `ntInfGetNetworkAccessInfo`, 8C23F3E4 `ntInfGetTCPIPInfo`), prouvés
  par `tests/mwshc/shc/ntinf_inf.c` et `tests/mwshc/shc/ntinf_us.c`.

## 5. Pilote LAN `dl_*`

| Fichier de preuve | Plage | Fonctions |
|---|---|---|
| `tests/mwshc/sdksrc/dl_main.c` | 8C3DBA34..8C3DC488 | 8C3DBA74 `dl_init`, 8C3DBB12 `dl_terminate`, 8C3DBC2C `dl_send_pkt`, 8C3DBF70 `dl_receive_frames` ; non prouvées : 8C3DBE58 `dl_interrupt_handler`, 8C3DC03E `dl_receive_frame`, 8C3DC330 `dl_g2_dma_copy` |
| `tests/mwshc/sdksrc/dl_diag.c` (near) | 8C3DC488..8C3DCB40 | 8C3DC488 `dl_self_test` (non prouvée) |
| `tests/mwshc/sdksrc/dl_eeprom.c` | 8C3DCB88..8C3DCEFC | 8C3DCB88 `dl_eeprom_read` |
| `tests/mwshc/sdksrc/dl_ethaddr.c` (near) | 8C3DCEFC..8C3DD064 | 8C3DCFC0 `dl_eeprom_read_ethaddr` (non prouvée) |
| `tests/mwshc/sdksrc/dl_card.c` | 8C3DD064..8C3DD5D4 | 8C3DD16C `ETD_DriverInit`, 8C3DD292 `ETD_CardInit`, 8C3DD43A `ETD_IsCardEnable`, 8C3DD4A0 `dl_reset_card` |

- Choix du pilote : 8C3D5930 `pd_ftp_init` (prouvé, `tests/mwshc/sdksrc/pd_ftp.c`) branche les
  `dl_*` si `AT_CardType` = 2, les `DPD_*` du PPP si 1.

## 6. Fonctions du jeu autour de la pile

Toutes dans `build/src/game/units/str_0.c`, code prouvé par `tests/mwshc/units/str_0.cpp` (noms
`speculative`).

| Adresse | Nom | Rôle |
|---|---|---|
| 8C03570C | `network_config_init` | au démarrage du jeu : si l'adaptateur LAN répond, 8C472700 `network_config_ready` = 1 et 8C345EC8 `AT_CardType` = 2 ; lit les réglages FAI |
| 8C035C44 | `isp_config_load` | `ntInf*` |
| 8C036264 | `online_network_start` | §2 |
| 8C0357EC | `ppp_dial_phone_numbers` | numérotation, codes d'erreur 1..7 et 0xC |
| 8C035B58 | `ppp_apply_dns_servers` | `AvepppGetDns` puis `ADNS_Initialize` |
| 8C03601C | `lan_network_configure` | IP fixe ou DHCP |
| 8C0362D0 | `online_network_stop` | §2 |
| 8C036410 | `network_link_is_up` | modem : état 5 ou 8 = liaison tombée ; LAN : `ETD_IsCardEnable` |
| 8C036500 | `online_network_poll_link_state` | `dhc_poll` si le DHCP a démarré |
| 8C036524 | `dricas_ua_query` | §8 |

- 8C036410 `network_link_is_up` est appelée par les boucles d'attente des sockets
  (`tests/mwshc/units/TTcpSocket.cpp`) et par 8C015AC0 `TLobby_run_task`.

## 7. Globales clés

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C345EC8 | `AT_CardType` | 1 modem, 2 LAN ; écrit par 8C03570C `network_config_init` | probable |
| 8C472700 | `network_config_ready` | 1 = adaptateur LAN présent (le nom trompe) | probable |
| 8C40567C | `tcp_disp_api_table` | table d'`AT_apiCall` | certain |
| 8C337F48 | `PPP_ConnectionStatus` | état PPP interne ; le jeu passe par `AvepppGetStatus` | probable |
| 8C337F20 | `PP_ComOpen_Flag` | port série ouvert | probable |
| 8C337EA8 | `PP_TaskCount` | tâche PPP | probable |
| 8C472CA8 | `socket_call_busy` | 1 pendant chaque appel `AT_apiCall` du jeu | probable |
| 8C2EDB48 | `tcp_socket_table` | `TTcpSocket` par numéro de socket (rappels) | probable |
| 8C2EDB88 | `TUdpSocket_on_recv_data_8C2EDB88` | `TUdpSocket` par numéro - 0x80 | probable |

Source : `symbols/globals.csv`. La valeur d'`AT_CardType` sur le disque n'est pas établie :
`build/baserom.bin` vient d'un vidage pris avec un adaptateur LAN (valeur 2).

## 8. Dricas (îlot SHC `dricas_auth`)

- `build/src/third_party/dricas_auth.c` (8C22F498..8C23A096) : 316 fonctions, 292 prouvées par
  `tests/mwshc/shc/dricas_*.c`. Contenu : grands entiers, X.509, DES/MD5/RC4/RSA/SHA-1, SSLv2/v3,
  `ntUA` (authentification auprès du FAI Dricas de Sega), waveMail.
- Seul chemin du jeu : 8C0156D0 `online_begin_registration` → 8C036524 `dricas_ua_query` (alloue,
  8C238552 `ua_init`, boucle sur 8C23859C `UA_Query` tant qu'il rend 1, `ua_close`).
- 8C23859C `UA_Query` est un talon `rts ; mov #0,r0` dans l'image (lu par `sh-elf-objdump`).
  L'automate complet qui suit (8C2385A0) n'a pas d'appelant. Origine du talon (jeu d'origine ou
  modification de l'Enhancement Pack, `symbols/image-sources.md`) : **inconnue**. Voir docs/67.
- Le résultat de `dricas_ua_query` choisit le message d'erreur ou le nom d'hôte du serveur
  d'inscription (21 §6.1). Accesseurs : 8C0366A0 `dricas_get_illegal_user_code`, 8C0366AC
  `dricas_get_reject_cause`.

## 9. Points d'accroche

| But | Où | Remarque |
|---|---|---|
| Observer ou filtrer tout appel de pile du jeu | 8C3D7474 `AT_apiCall` | entrée unique ; code SHC ; r4 = code (u16), r5, r6 |
| Remplacer un service de la pile | mot de 8C40567C `tcp_disp_api_table` d'indice `code & 0xFF` | |
| Changer le serveur d'inscription | pointeurs 8C2EE97C, 8C2EE98C, 8C2EE99C et port 0x23F0 dans 8C0156D0 `online_begin_registration` | voir 21 §6.1 |
| Forcer le mode LAN ou modem | 8C345EC8 `AT_CardType` après 8C03570C `network_config_init` | les deux pilotes doivent être prêts |
| Travail périodique hors des tâches | 8C23C7E0 `vs_vsync_handler` | s'exécute sous interruption |

## 10. Pièges

- **Deux compilateurs.** La pile est en SHC (îlots, `sdksrc`, bibliothèques du kit), le jeu en mwshc.
  L'ABI de base est commune (r4..r7, retour r0 ; r8..r14 conservés), mais : le code SHC ne sauve pas
  MACL (`-macsave=0`, docs/45 P9.40), et il change puis rend FPSCR (P6.11, P9.280).
- **Interruption.** Les rappels de réception (8C010DE0 `TTcpSocket_notify`, 8C010F34
  `TUdpSocket_on_recv`) peuvent tourner dans les coroutines de la pile, sur leur propre pile
  (0x4000), pas dans une tâche du jeu. Ne pas y allouer dans les tas du jeu ni y dessiner. Niveau :
  probable (le chemin exact rappel → coroutine n'a pas été relu).
- **`vsWaitVSync`.** 8C23C8CE `vsWaitVSync` appelle la boucle d'image du jeu (8C115DAC
  `online_frame_callback`) : une attente de la pile fait tourner le jeu, donc réentre dans les
  tâches.
- **Section critique.** `AT_apiCall` prend `OS_CriticalLock` ; un appel imbriqué depuis un rappel
  est à éviter (hypothèse : non vérifié).
- **Pools SHC.** Dans un objet SHC, les appels internes sont des `bsr` et les pools sont en fin
  d'objet : agrandir une fonction décale les suivantes.
- **Image modifiée.** L'image vient de l'Enhancement Pack (`symbols/image-sources.md`) : les noms
  d'hôte et certains talons peuvent différer du disque d'origine.
