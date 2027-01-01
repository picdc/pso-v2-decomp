# Architecture de PSO Ver.2 DC, pour patcher le binaire en SH-4

English version: [README.en.md](README.en.md).

_Phase 138 (`specs/137-arch-1/`). Documentation de lecture : rien ici ne change `symbols/`, `tests/` ni
`build/`. Public visé : un agent qui doit proposer un patch SH-4 de 1ST_READ (chargé en 8C010000) sans
relire 20 000 fonctions._

## Par où commencer

1. [00-index-modifier.md](00-index-modifier.md) : « je veux modifier X → je regarde Y ».
2. [40-patch-sh4.md](40-patch-sh4.md) : mémoire, ABI mwshc et SHC, FPSCR, formes du code, méthodes de patch,
   pièges. Puis [41-patch-recette.md](41-patch-recette.md) : patch pas à pas depuis une preuve recompilable.
3. Le document du sous-système visé.

## Documents

| Doc | Sujet |
|---|---|
| [10-moteur.md](10-moteur.md) | démarrage, modes de jeu, fonctions de trame, tâches `TObject`, couches, tas |
| [11-fichiers.md](11-fichiers.md) | gdFs, ADXF, archives GSL, lecteur asynchrone, PRS, REL, AFS |
| [12-rendu.md](12-rendu.md) | Ninja, caméra, scène, lumières, textures, FPSCR |
| [13-peripheriques.md](13-peripheriques.md) | manettes, clavier, son, VMU |
| [20-reseau.md](20-reseau.md) | couches réseau, sockets, UDP entre pairs, lobby, identifiants |
| [21-reseau-commandes.md](21-reseau-commandes.md) | `TProtocol`, 61 commandes du serveur, envoi, connexion, chiffrement |
| [22-reseau-sous-commandes.md](22-reseau-sous-commandes.md) | sous-commandes 6x : 146 traitants, filtres, envoi local, synchro |
| [23-reseau-pile-basse.md](23-reseau-pile-basse.md) | `AT_apiCall`, TCP/IP, PPP, modem, pilote LAN `dl_*`, Dricas |
| [30-jeu.md](30-jeu.md) | vue d'ensemble du jeu : modes 15 et 16, entités, `TObjAction`, globales de partie |
| [31-joueurs.md](31-joueurs.md) | `TObjPlayer`, phases, stats, niveau, joueurs distants |
| [32-ennemis.md](32-ennemis.md) | hiérarchie, tables de création, BattleParam, machines d'états, butin, boss |
| [33-objets.md](33-objets.md) | ItemData, inventaire, banque, ItemPMT, largage, boutiques, tekker |
| [34-combat.md](34-combat.md) | dégâts, précision, critiques, statuts, techniques, Photon Blast |
| [35-cartes.md](35-cartes.md) | zones, étages, placements, portes, téléporteurs, collisions |
| [36-quetes.md](36-quetes.md) | machine virtuelle de quête : table des opcodes, registres, fils, chargement |
| [37-menus.md](37-menus.md) | fenêtres, menus, texte, HUD, chat, écrans `TAd*` |
| [38-pnj-equipiers.md](38-pnj-equipiers.md) | PNJ équipiers : IA `TNpcPlayer`, suivi, combat, soins, répliques, réglages |
| [40-patch-sh4.md](40-patch-sh4.md) | guide de patch SH-4 |
| [41-patch-recette.md](41-patch-recette.md) | recette et exemple complet (8C03B6B8 `sub6x87_handler`) |

## Niveaux de certitude

- **prouvé** : la fonction a une preuve identique à l'octet (`symbols/proofs.csv`, `tests/mwshc/`).
- **analyse certaine** : lu dans le code ou dans une table de l'image, sans doute.
- **probable**, **hypothèse** : à vérifier avant un patch.

## Contrôle

`python3 tools/arch_check.py` vérifie chaque adresse citée (connue de `symbols/` ou interne à une
fonction), le nom écrit juste après une adresse, et les chemins cités. `--where ADDR…` donne la zone, la
fonction englobante, les noms, la preuve et les mots de `build/baserom.bin` qui pointent sur l'adresse.
Fin de phase 138 : 0 erreur sur tous les documents.

## Ce que ces documents ne disent pas

- Les dumps patchés (docs/84) n'ont servi à aucun nom ni comportement ; newserv et l'autre décompilation
  de PSO : faits seulement.
- Chaque document finit par ses zones inconnues. Les plus utiles pour un patch : cadence réelle (30 ou 60
  images/s), contexte des rappels VSync, valeur de FPSCR dans le programme principal, atomicité d'un détour
  face aux interruptions, lecteurs des rappels +0xB120 et +0xB18C de `TProtocol`.
- Corrections de `symbols/` relevées en phase 138, faites en phase 139 (`docs/242-cloture-lot1.md`) :
  vtables 8C26D6EC (`TObjColli`), 8C26D23C (`TObjAction`), 8C26C4FC (`TObjEnemy`) et sept autres
  (`symbols/vtable-class-fixes.csv`) ; colonne `item` de `symbols/proofs.csv` alignée sur les noms
  courants ; champs de `TQuestThread` ; tables nommées (8C31BC48 `online_game_init_table`,
  8C313BE8 `offline_game_init_table`, 8C31BD50 `online_floor_change_init_table`, 8C3235C8
  `quest_opcode_table`, 8C325BC0 `main_menu_root_page`, 8C2FA8F4 `area_enemy_asset_lists`,
  8C322D40 `item_class_create_funcs`) ; 8C290020 `text_escape_value_table` déplacée.
- Relecture contradictoire en phase 139 (`docs/242-cloture-lot2.md`) : 60 affirmations tirées, 53 justes,
  6 imprécises, 1 fausse ; toutes corrigées.
