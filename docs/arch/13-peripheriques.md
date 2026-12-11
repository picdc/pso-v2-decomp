# 13 — Périphériques : manettes, clavier, son, VMU

_Phase 138, lot 1. Suite de [10-moteur](10-moteur.md). Rédigé le 2026-12-11._

## 1. Rôle et schéma d'appel

Trois services tournent à chaque trame, appelés par toutes les fonctions de trame (voir
[10-moteur](10-moteur.md) §3.3) :

```text
fonction de trame
├─ 8C01DAF0 pad_update_states        manettes A..D → pad_system (copie, zone morte, stick → bits)
│    └─ 8C01E1AC soft_reset_check    A+B+X+Y+Start sur la manette 0 → soft_reset_flag
├─ 8C01DEA8 keyboard_update_state    clavier → manette virtuelle pad_system.kbd
├─ … TMainTask_run_task / render (les tâches lisent pad_system) …
├─ 8C05FD40 snd_update_frame         position d'écoute, durée des effets, fondu de musique
├─ 8C17E6FC vmu_file_task_update     machine à états des sauvegardes VMU
└─ 8C184B7C vmu_lcd_update           animation de l'écran des VMU
Interruption VSync : 8C01C268 vsync_callback → sdSysServer (pilote son) + bascule de musique
```

Initialisation dans 8C01BC98 `game_system_init` : 8C01D988 `pad_init`, 8C377890 `pdKbdInit`,
8C010080 `vmu_system_init`, 8C05F9CC `snd_system_init` (**prouvé**,
`tests/mwshc/units/str_Date_01_08_28_10_56_Revi.cpp`).

## 2. Manettes et clavier

**Prouvé** : `tests/mwshc/units/unit_8C01D8D4.cpp` (unité 8C01D8D4..8C01E1DE).

### 2.1 Structures

`pad_system` (8C42D6A0, `symbols/globals.csv`) :

| Offset | Champ |
|---|---|
| +0x00 | 4 pointeurs de périphérique (`pdGetPeripheral` des ports 0, 6, 12, 18) |
| +0x10 | 4 drapeaux « connecté » (8C42D6B0..) |
| +0x20 | 4 états de manette de 0x3C octets (8C42D6C0, 8C42D6FC, 8C42D738, 8C42D774) |
| +0x110 | état du clavier sous forme de manette virtuelle (8C42D7B0) |

État de manette (`PadState`, 0x3C) :

| Offset | Champ |
|---|---|
| +0x00 | `on` : boutons tenus |
| +0x04 | `off` |
| +0x08 | `press` : boutons enfoncés à cette trame |
| +0x0C | `release` |
| +0x10 / +0x12 | gâchettes `r`, `l` |
| +0x14 / +0x16 | stick `x`, `y` (zone morte ±12) |
| +0x18 | angle du stick (65536 = tour) **plus l'angle de la caméra** (`camera_ctrl` +0xAC) |
| +0x1C | amplitude (0..1) |
| +0x20 | 10 compteurs de maintien (u16) : croix, stick, 0x20000, 0x10000 |
| +0x34 | `on2` : `on` sans les bits 0xF00000, plus les directions du stick (0x100000 haut, 0x200000 bas, 0x400000 gauche, 0x800000 droite, seuil 48) |
| +0x38 | `press2` : idem pour les appuis |

Bits de boutons : valeurs du kit Katana (`PDD_DGT_*`, **probable**) ; 0x04 = A et 0x02 = B sont
confirmés par 8C106B28 `pad_pressed_ok` et 8C106B60 `pad_pressed_cancel`.

### 2.2 Fonctions

| Adresse et nom | Rôle |
|---|---|
| 8C01D988 `pad_init` | 4 périphériques, `pdKbdInit`, clavier et reset à 0 |
| 8C01D9DC `pad_states_clear` | remet les 4 états à zéro (appelé par les init de modes) |
| 8C01DA7C `pad_assign_connected_peripherals` | range d'abord les ports connectés : **la manette 0 est la première branchée**, pas forcément le port A |
| 8C01DAF0 `pad_update_states` | copie, zone morte, amplitude, bits du stick, angle, compteurs ; puis `soft_reset_check` |
| 8C01DEA8 `keyboard_update_state` | premier clavier trouvé ; 6 touches tenues ; nouvelles touches ; 8C01D8D4 `keyboard_keys_to_buttons` remplit la manette virtuelle |
| 8C01E1AC `soft_reset_check` | `soft_reset_flag` (8C42D805) = 1 si `on` & 0x606 == 0x606 et `press` & 8 sur la manette 0, hors création de personnage et téléchargement de quête |
| 8C01E180 `soft_reset_requested` | rend le drapeau (0 en création de personnage ou téléchargement) |
| 8C01D7BC `pad_check_repeat` | appui ou répétition après délai (menus) — probable |
| 8C01D8A8 `pad_pressed_dir` | `press2` & masque étendu au stick — probable |
| 8C20AC38 `input_pressed` | OU clavier et manette 0 — probable |

## 3. Son

**Prouvé** : `tests/mwshc/units/unit_8C05F9CC.cpp` (effets, MIDI, volumes) et
`tests/mwshc/units/str_can_t_create_ADXT_BGM_d.cpp` (musique ADX).

### 3.1 Effets sonores (pilote `sdShot` du kit)

- 54 voies (`sdSysSetSlotMax(1, 54, 8)`), objets 8C478578, état de 0x20 octets par voie dans
  8C478C38 `snd_se_slots`.
- Identifiant d'effet : `(banque << 16) | numéro` → `sdShotPlay(obj, id >> 16, id & 0xFFFF, 0)`.
  0xF0000 = aucun son.
- Atténuation et panoramique selon la distance à la position d'écoute (joueur local, sinon caméra).

Voie (`SeSlot`, 0x20) : `flags` +0 (1 port ouvert, 0x200 en cours, 0x400 joue, 0x1000 suit la
position, 0x2000 option), `id` +4, `pos` +8 (pointeur de position suivie), `timer` +0xC (0x96 au
départ, décompté par trame), `owner` +0x10, +0x14, `vol` +0x18, `pan` +0x1C.

| Adresse et nom | Rôle | Appelants |
|---|---|---:|
| 8C05F9CC `snd_system_init` | lit `manatee.drv` (gdFs) dans `nj_texture_buffer`, `sdLibInit`, `sdDrvInit`, 54 ports, MIDI, `snd_adxt_init` ; 8C4792F8 `sound_ports_open` = 1 | 1 |
| 8C05FD40 `snd_update_frame` | position d'écoute, état des voies, fin des effets, puis 8C100698 `snd_update_bgm_fade` | 21 |
| 8C05FF54 `snd_play_se_at_pos` | effet à une position ; refuse un même id déjà joué depuis moins de 2 trames ; rend la voie ou -1 | 562 |
| 8C0600D8 `snd_play_se_for_owner` | effet lié à un objet (réutilise la voie du même propriétaire) | 94 |
| 8C060620 `snd_stop_se_slot`, 8C060504 `snd_stop_all_se_slots` | arrêt | — |
| 8C05FBD8 `snd_load_se_bank_file`, 8C06060C `snd_load_area_se_bank` | banques d'effets par zone | — |
| 8C06084C `snd_set_bgm_balance`, 8C060894 `snd_set_se_balance` | volumes (lus dans le fichier de cartes au démarrage) | — |

### 3.2 Musique (flux ADX, `ADXT`)

| Adresse et nom | Rôle |
|---|---|
| 8C10052C `snd_adxt_init` | 3 poignées 8C4E5CD4 `bgm_adxt_handles` : deux musiques (fondu croisé), un effet |
| 8C100798 `snd_play_bgm` | `ADXT_StartFname(poignée, nom)` ; si une musique joue : fondu croisé vers l'autre poignée |
| 8C100894 `snd_stop_bgm` | arrêt (58 appelants) |
| 8C100698 `snd_update_bgm_fade` | fondu par trame |
| 8C1009F8 `snd_bgm_update_variant_switch` | musique à variantes (combat) ; appelé dans l'interruption VSync |
| 8C1009C8 `snd_request_battle_bgm` | demande de variante de combat |
| 8C100DAC `snd_play_jingle` | jingle dans le tampon de la première musique |

## 4. VMU et sauvegarde

Le contenu des fichiers (personnage, cartes de guilde) relève du lot 3. Ici, le mécanisme.

### 4.1 Pilote (`bu*` de Shinobi)

**Prouvé** : `tests/mwshc/units/unit_8C010080.cpp`.

| Adresse et nom | Rôle |
|---|---|
| 8C010080 `vmu_system_init` | `syMalloc(0x260)` = 8 lecteurs × 0x4C (pointeur 8C428164 `vmu_work`) ; `buInit(15, 0xFF, 8C419060, vmu_install_callbacks)` |
| 8C0100CC `vmu_install_callbacks` | `buSetCompleteCallback`, `buSetProgressCallback` |
| 8C0100F4 `vmu_complete_callback` | op 1 montage (`buGetDiskInfo`), op 2 retrait (tout à 0), sinon statut |
| 8C010170 `vmu_progress_callback` | compteurs de progression |
| 8C010298 `vmu_save_file` | date RTC puis `buSaveFile(lecteur, nom, tampon, blocs, date, 0x800000FF)` — probable |
| 8C01018C `vmu_find_drive_with_file`, 8C0101DC `vmu_find_drive_with_space` | recherche sur les lecteurs de 8C2EDB10 `vmu_drives` — probable |

Lecteur VMU (0x4C) : `mounted` +0, `ready` +2, `status` +4, `count` +8, `max` +0xC, `op` +0x10
(0 = libre), `BUS_DISKINFO` +0x14.

Zone de travail de `buInit` : 8C419060 `vmu_bu_work_area`, juste après la fin des données
initialisées (`docs/02-memory-map.md`).

### 4.2 Fichiers et tâche de sauvegarde

| Adresse et nom | Rôle | Niveau |
|---|---|---|
| 8C17E6FC `vmu_file_task_update` | état 8C4EC5EC `vmu_file_task_state` : 2..6 sauvegarde de `PSO______SYS`, 7..9 chargement, 0xC..0xE fichier de cartes ; appelé à chaque trame | **prouvé** (`tests/mwshc/units/TAdVmuSaveCheck.cpp`) |
| 8C181E28 `vmu_save_system_file` | `vmu_save_file(lecteur, "PSO______SYS", 8C4EC610 char_file_vmu_buffer, blocs)` | probable |
| 8C1815DC `vmu_load_system_file` | `buLoadFile` de `PSO______SYS` | probable |
| 8C1812BC `vmu_begin_load_guild_card_file` | `PSO______2GC` sinon `PSO______GCD` | probable |
| 8C18055C `char_file_save_to_vmu` | sauvegarde complète (relit, déchiffre, rechiffre) avec trames d'attente | probable |
| 8C0427E4 `screenshot_save_to_vmu` | combinaison de boutons sur le périphérique du port 0x12 : image `PSO______IMG` | probable |
| 8C19B5BC `get_current_vmu_drive` / 8C19B810 `set_current_vmu_drive` | lecteur courant | probable |
| 8C184B7C `vmu_lcd_update` | une trame sur deux : bitmap 48×32 sur l'écran VMU (8C184C3C `vmu_lcd_write_bitmap`) | **prouvé** (`tests/mwshc/units/unit_8C184B4C.cpp`) |
| 8C191A6C `vibration_play_pattern` | Puru Puru : 0 arrêt, 1..6 motifs | probable |

En ligne, 8C11523C `game_mode_online_frame` déconnecte le joueur si `buIsReady` du lecteur courant
échoue plus de 90 trames (**prouvé**, `tests/mwshc/units/game_mode_online.cpp`).

## 5. Points d'accroche

1. **Lire une entrée** : `pad_system` +0x20 (manette 0) après `pad_update_states` ; `press` +0x08
   pour un appui unique. Une tâche lit l'état de la trame courante.
2. **Injecter une entrée** : écrire dans l'état de manette entre `pad_update_states` et
   `TMainTask_run_task` (crochet sur le littéral d'appel de `keyboard_update_state`, appelé juste
   après, dans chaque fonction de trame).
3. **Nouvelle combinaison** : 8C01E1AC `soft_reset_check` a un seul appelant
   (`pad_update_states`) et tourne à chaque trame de jeu.
4. **Jouer un son** : 8C05FF54 `snd_play_se_at_pos(id, pos, a, b)` ; `pos` peut être 0
   (position d'écoute).
5. **Musique** : 8C100798 `snd_play_bgm(nom)` (fichier `.adx` du répertoire `PSO`).

## 6. Pièges

1. **Manette 0 ≠ port A** : `pad_assign_connected_peripherals` compacte les ports connectés.
2. **Angle du stick relatif à la caméra** (+0x18) : un patch qui veut l'angle brut recalcule depuis
   +0x14 / +0x16.
3. **Bits 0xF00000 de `on` / `press` effacés** chaque trame : ils sont réservés aux directions du
   stick dans `on2` / `press2`.
4. **Reset logiciel** : bloqué pendant la création de personnage (8C42D63C) et le téléchargement
   de quête (8C516FF8) ; ailleurs, il change la séquence à la fin de la trame.
5. **Son coupé** si `sound_ports_open` vaut 0 : toutes les fonctions rendent -1 sans rien faire.
6. **Effet répété** : un même id relancé moins de 2 trames après (`timer` ≥ 0x94) est refusé.
7. **VMU en interruption** : les rappels `bu*` et la fibre du serveur VMU (8C37F0C4
   `buFbrExecFiberServer`) ne rendent pas FPSCR (voir [12-rendu](12-rendu.md) §7).
8. **Sauvegardes bloquantes** : `char_file_save_to_vmu` et ses variantes font leurs propres
   trames (`TObject_render_nodes`, `njWaitVSync`) ; une tâche peut être rendue sans `run_task`.

## 7. Modifier X → regarder Y

- Changer la lecture des manettes → 8C01DAF0 `pad_update_states` et `pad_system` (8C42D6A0).
- Ajouter une touche clavier → 8C01D8D4 `keyboard_keys_to_buttons` (tables 8C2EEF08, 8C2EEF20).
- Changer un son → 8C05FF54 `snd_play_se_at_pos` (id) ; musique → 8C100798 `snd_play_bgm`.
- Changer la sauvegarde → 8C17E6FC `vmu_file_task_update` puis le lot 3 (contenu).

## 8. Zones inconnues

- Bits de boutons exacts au-delà de A, B, Start : valeurs du kit supposées (probable).
- Format des banques d'effets (`BPMS`, `BSMS`) et table des identifiants par zone (8C3081D8) :
  non décodés.
- Rôle des arguments `a` et `b` de `snd_play_se_at_pos` (`b` & 1 → drapeau 0x2000) : partiel.
