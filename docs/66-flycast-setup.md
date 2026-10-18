# 66 — Préparer une autre machine Linux pour les séances Flycast

_2026-10-18. Guide pratique pour les séances de [51](51-flycast-scenarios.md) sur une seconde
machine Linux, pas encore préparée. Outils : `tools/dyn/export_flycast_setup.sh`,
`tools/dyn/import_flycast_setup.sh`, `tools/dyn/vmu_convert.py`, `tools/dyn/make_test_character.py`,
`tools/dyn/flycast-local.patch`._

## 0. Résumé

| Étape | Commande clé | Durée |
|---|---|---|
| 1. Paquets | `sudo pacman -S --needed …` (§1) | 5 min |
| 2. Flycast avec serveur GDB | `cmake -DENABLE_GDB_SERVER=ON` sur le commit `392a429e` (tag `v2.6`) + correctif clavier | 15–25 min |
| 3. Configuration et sauvegardes | `export_flycast_setup.sh` ici, `import_flycast_setup.sh` là-bas | 5 min |
| 4. Sauvegarde d'un VMU Pro (facultatif) | copier le `.vmu` (même format que Flycast), `vmu_convert.py --check` | 5 min |
| 5. Personnage de test (bloc B) | `make_test_character.py --flash dc_nvmem.bin --profile ruins …` | 2 min |
| 6. Vérification | liste du §6 | 10 min |

**Règles.**
- Rien de propriétaire ou de personnel dans le dépôt : BIOS, images de disque, fichiers VMU,
  `dc_nvmem.bin`, archives d'export, déchiffrements de personnage.
- Ces fichiers ne circulent qu'entre ses propres machines.
- Les scripts refusent d'écrire leur archive dans un dépôt git.
- `make_test_character.py` n'écrit jamais sur l'image d'entrée.

## 1. Préparer la machine

```bash
sudo pacman -Syu
sudo pacman -S --needed base-devel git cmake ninja pkgconf python gdb \
    libx11 libxrandr libxext libxkbcommon wayland libdecor mesa libglvnd vulkan-icd-loader \
    alsa-lib libpulse libao libzip lua curl miniupnpc zlib systemd-libs
```

**Pourquoi ces paquets.** La liste vient de ce que le `cmake` de la machine actuelle a trouvé
(`../misc/flycast-build.log`) :
- SDL est compilé depuis les sources de Flycast (`USE_HOST_SDL=OFF`). Il lui faut les en-têtes
  X11, Wayland et xkbcommon.
- `USE_HOST_LIBZIP=ON` demande `libzip` ; `USE_LUA=ON` demande `lua`.
- `USE_LIBAO=ON` demande `libao` ; PulseAudio et ALSA servent au son.
- `miniupnpc` sert à `EnableUPnP` ; `systemd-libs` fournit libudev (DreamPicoPort).
- Pipewire et JACK ont été trouvés mais sont facultatifs.

**GDB.** Le `gdb` des dépôts Arch connaît le SH-4 : il est compilé avec toutes les
cibles. Vérification :

```bash
gdb -q -batch -ex 'set architecture sh4'      # attendu : The target architecture is set to "sh4".
gdb -q -batch -ex 'python print(1)'           # Python intégré, nécessaire à tools/dyn/pso_gdb.py
```

**Le dépôt.** Cloner `pso-v2-decomp` comme d'habitude. `tools/dyn/targets.py` et `pso_gdb.py`
lisent `symbols/`, qui est versionné. `build/baserom.bin` est facultatif : il ne sert qu'à
`make_test_character.py`, qui se rabat sinon sur la table de niveaux JSON de newserv.

## 2. Compiler Flycast avec le serveur GDB

### 2.1 Ce qu'utilise la machine actuelle

| Élément | Valeur |
|---|---|
| Sources | `../misc/flycast`, `origin` = `https://github.com/flyinghead/flycast.git` |
| Commit | `392a429e8b040b3e5bf6696cb4f984274fc44123` = tag **`v2.6`** (2026-01-07), HEAD détachée |
| Modification locale | `core/sdl/sdl.cpp` : variable `FLYCAST_KEYBOARD_LAYOUT` (+13 lignes), fournie en `tools/dyn/flycast-local.patch` |
| Répertoire de compilation | `build-new/` (Ninja, GCC 16.2.1) |
| Options CMake non par défaut | `CMAKE_BUILD_TYPE=Release`, **`ENABLE_GDB_SERVER=ON`** (désactivée par défaut, `CMakeLists.txt` l. 92) |
| Autres options (défaut) | `USE_VULKAN`, `USE_OPENGL`, `USE_LUA`, `USE_HOST_LIBZIP`, `USE_LIBAO`, `USE_PULSEAUDIO`, `USE_ALSA`, `USE_OPENMP`, `USE_BREAKPAD` = ON ; `USE_HOST_SDL`, `USE_LIBCDIO`, `LIBRETRO` = OFF |

**Effet de `ENABLE_GDB_SERVER`.** L'option compile `core/debug/gdb_server.cpp` et définit
`GDB_SERVER`. Cette définition fait apparaître dans **Settings > Advanced** :
- une section « Virtual memory addresses » ;
- une section **« Debugging »** : *Enable GDB*, *Wait for connection* et *GDB port*.

Le port par défaut est **3263** (`debugger::DEFAULT_PORT`, `core/debug/gdb_server.h`). Les clés
correspondantes dans `emu.cfg` sont `Debug.GDBEnabled`, `Debug.GDBPort` et
`Debug.GDBWaitForConnection`.

### 2.2 Récupérer et compiler

```bash
mkdir -p ~/src && cd ~/src
git clone https://github.com/flyinghead/flycast.git
cd flycast
git checkout 392a429e8b040b3e5bf6696cb4f984274fc44123      # = v2.6, le même commit qu'ici
git submodule update --init --recursive
git apply --check ~/chemin/vers/pso-v2-decomp/tools/dyn/flycast-local.patch \
  && git apply ~/chemin/vers/pso-v2-decomp/tools/dyn/flycast-local.patch
cmake -S . -B build-new -G Ninja -DCMAKE_BUILD_TYPE=Release -DENABLE_GDB_SERVER=ON
cmake --build build-new                     # environ 900 cibles
grep -E '^(ENABLE_GDB_SERVER|CMAKE_BUILD_TYPE):' build-new/CMakeCache.txt
```

Les sous-modules sont épinglés par le commit `v2.6`. La machine actuelle a SDL `00d4f1c`,
glslang `fc9889c`, xbyak `0d67fd1`, etc. (`git submodule status`).

**Nouvelle version de Flycast.** Il suffit d'ajouter `-DENABLE_GDB_SERVER=ON`, mais le correctif
clavier peut ne plus s'appliquer : `git apply --check` le dira.

**Pourquoi le correctif clavier.** Il ne sert qu'à la saisie au clavier émulé : nom de personnage
au scénario 1 de [51], chat. Sous Wayland, la détection automatique de la disposition
(`detectKeyboardLayout`) a lieu avant que la fenêtre ait le focus, et elle échoue. Le correctif
force la disposition déclarée :

```bash
FLYCAST_KEYBOARD_LAYOUT=fr ~/src/flycast/build-new/flycast      # jp us uk ge fr it sp sw ch nl pt
```

Vérifié en jeu le 2026-09-26 (doc `flycast-local-newserv.md` du projet voisin). Le correctif fait
partie du code de Flycast (GPL-2.0) ; il est versionné tel quel.

### 2.3 Activer le serveur et tester

1. Lancer `~/src/flycast/build-new/flycast`, puis aller dans **Settings > Advanced > Debugging**.
2. Cocher **Enable GDB**, laisser le port à 3263 et ne pas cocher *Wait for connection*.
3. **Quitter puis relancer Flycast.** Le serveur démarre à l'initialisation, et seulement si
   `Debug.GDBEnabled` vaut `yes` (`core/nullDC.cpp`) : cocher la case en cours de route ne suffit
   pas. L'import du §3 met déjà `Debug.GDBEnabled = yes`.
4. Démarrer le jeu, puis lancer depuis le dépôt :

```bash
cd ~/chemin/vers/pso-v2-decomp
gdb -q -x tools/dyn/flycast.gdb      # set arch sh4, target remote localhost:3263, charge pso_gdb.py
(gdb) info registers pc
(gdb) pso-objects                    # arbre des objets vivants : le jeu doit tourner (pas l'écran BIOS)
(gdb) continue                       # Ctrl-C pour reprendre la main
```

Test minimal sans les scripts :
`gdb -q -batch -ex 'set arch sh4' -ex 'target remote localhost:3263' -ex 'x/4i $pc'`.

**À savoir (lu dans `core/debug/gdb_server.cpp`, Flycast v2.6).**
- *Enable GDB* **désactive le dynarec**. Le jeu tourne à l'interpréteur, plus lent ; il ralentit
  encore quand un débogueur est attaché.
- Le serveur écoute sur **toutes les interfaces IPv4** (`tcp::v4()`). Sur un réseau partagé, ne
  pas ouvrir le port 3263 dans le pare-feu.
- **Points d'arrêt logiciels** (`Z0`, longueur 2) : pris en charge.
- **Points d'arrêt matériels et points d'observation** (`Z1` à `Z4`) : **non pris en charge**
  (réponse vide). GDB retombe alors sur un point d'observation logiciel en pas-à-pas, inutilisable
  à l'échelle d'un jeu. `pso-watch` ([51]) ne marchera donc pas tel quel. On cherche plutôt les
  écrivains par points d'arrêt sur des fonctions candidates, ou par des dumps successifs.
- L'interruption (Ctrl-C, ou le `SIGINT` de `pso-trace`) passe par `agentInterrupt` ; elle reste
  à confirmer au scénario 0.

## 3. Transférer la configuration de cette machine

### 3.1 Ce qui est transféré

| Source (machine actuelle) | Contenu | Remarque |
|---|---|---|
| `~/.config/flycast/emu.cfg` (+ `emu.cfg.bak-*`) | réglages, dont `Debug.GDB*`, `Dreamcast.ContentPath`, `[network]` | Flycast réécrit ce fichier en quittant |
| `~/.config/flycast/mappings/` | manettes (`SDL_<manette>.cfg`) | |
| `~/.local/share/flycast/vmu_save_A1.bin`, `vmu_save_A2.bin` | VMU (A1 : `PSO______SYS` = personnage, `PSO______2GC` = cartes de guilde) | **personnel** |
| `~/.local/share/flycast/dc_nvmem.bin` | mémoire flash de la Dreamcast émulée, avec **l'enregistrement PSO** (§4.3) | indispensable pour relire le personnage |
| `~/.local/share/flycast/data/` | BIOS `dc_boot.bin` / `dc_flash.bin` | **absent ici** (BIOS HLE de Flycast) ; propriétaire s'il existe |
| savestates (`*.state*`) | | aucun ici |
| `boxart/` | cache de jaquettes | non transféré (retéléchargé) |
| Images de disque | `IVES_PSOV2_US_R2_EP.cdi` (`Dreamcast.ContentPath`) ; `../pso-solo-enhancement/cdi-work/pso-v2-solo-custom.{cdi,gdi}` (patchée) | **propriétaires** ; listées avec sha1, copiées seulement avec `--with-images` |

Le mode d'essai (« à blanc ») du 2026-10-18 donne :
- 7 fichiers de configuration et de sauvegarde ;
- image `IVES_PSOV2_US_R2_EP.cdi` : sha1 `a1169516…cf45b` (812 769 881 octets) ;
- image `pso-v2-solo-custom.cdi` : sha1 `2da43339…5ee6`.

**L'image d'origine.** [51] demande l'image d'origine `2OEF`. Sa sha1 sert à vérifier qu'on a la
même image sur la nouvelle machine. Le nom `…_R2_EP` laisse penser que l'image du `ContentPath`
n'est pas l'image d'origine : à vérifier avant d'exclure ou non des fonctions des traces.

### 3.2 Export (sur cette machine)

```bash
cd ~/pso-v2-decomp
tools/dyn/export_flycast_setup.sh --dry-run          # liste seulement : rien n'est écrit
# Flycast fermé :
tools/dyn/export_flycast_setup.sh ~/transfert/flycast-setup.tar.gz
# avec les images (propriétaires ; inclure aussi l'image patchée) :
FLYCAST_IMAGE_DIRS=~/pso-solo-enhancement/cdi-work \
  tools/dyn/export_flycast_setup.sh --with-images ~/transfert/flycast-setup-images.tar.gz
```

**Contenu de l'archive.**
- `config/` et `share/` : les fichiers du §3.1.
- `images/` : seulement avec `--with-images`.
- `BUILD-INFO.txt` : commit, `git status`, options CMake, compilateur.
- `flycast-local.patch`, `IMAGES.txt` (chemin, taille, sha1) et `MANIFEST.sha1`.

L'archive est créée en mode 600. Le script refuse un chemin de sortie situé dans un dépôt git.

### 3.3 Transfert et import (sur la nouvelle machine)

```bash
scp ancienne:transfert/flycast-setup.tar.gz ~/transfert/
cd ~/chemin/vers/pso-v2-decomp
tools/dyn/import_flycast_setup.sh --dry-run ~/transfert/flycast-setup.tar.gz     # vérifie les sha1, montre tout
tools/dyn/import_flycast_setup.sh --content-path ~/jeux/pso --images-to ~/jeux/pso --offline \
    ~/transfert/flycast-setup.tar.gz
```

L'import :
- refuse de tourner si Flycast est lancé ;
- sauvegarde `~/.config/flycast` et `~/.local/share/flycast` en `*.bak-AAAAmmjj-HHMMSS` ;
- copie les fichiers ;
- force `Debug.GDBEnabled = yes` et `Debug.GDBPort = 3263` ;
- avec `--content-path DIR` : réécrit `Dreamcast.ContentPath` ;
- avec `--offline` : met `Enable = no` dans `[network]`.

### 3.4 Réseau (DNS, newserv) : inutile pour les dumps

La configuration actuelle vise un newserv local :
- `[network] Enable = yes`, `DNS = 192.0.2.54` (l'adresse IP de la machine actuelle sur le
  réseau local), `EmulateBBA = no` (modem) ;
- voir `../pso-solo-enhancement/docs/flycast-local-newserv.md`.

Les scénarios de [51] se jouent **hors ligne**, donc `--offline` suffit. Le réseau ne redevient
utile que dans deux cas :
- pour **enregistrer un numéro de série** dans la flash émulée (§4.3) ;
- pour les scénarios en ligne, qui ne sont pas prévus.

Il faut alors :
- mettre `DNS` sur l'adresse IP de la nouvelle machine sur le réseau local (pas `127.x` : la pile
  picoTCP de Flycast la prend pour sa propre boucle locale) ;
- recompiler et configurer newserv (`DNSServerPort` sur l'interface réseau locale) ;
- lancer `setcap cap_net_bind_service` pour le port 53.

## 4. Utiliser une sauvegarde d'un VMU Pro

### 4.1 Formats

| Format | Contenu | Où on le trouve |
|---|---|---|
| **Image VMU brute** | 131 072 octets = 256 blocs de 512 octets ; bloc 255 = racine (16 × `0x55`), bloc 254 = FAT, blocs 253 à 241 = répertoire, blocs 0 à 199 = données | Flycast : `~/.local/share/flycast/vmu_save_A1.bin`. **VMU Pro : `Dreamcast/<NOM>/<NOM>-<canal>.vmu`** sur la microSD |
| `.vms` + `.vmi` | un fichier : `.vms` = contenu (en-tête VMS 0x80, icônes, données) ; `.vmi` = 108 octets (nom VMU, date, mode, taille) | sites de sauvegardes, EVMU |
| `.dci` | un fichier : entrée de répertoire de 32 octets, puis les blocs, chaque mot de 32 bits inversé | Nexus / DC-X, anciens outils |

**Ce que dit la documentation 8BitMods** ([Importing Saves](https://www.8bitmods.wiki/importing-saves),
[VMU Browser](https://www.8bitmods.wiki/vmu-browser)) :
- le VMU Pro range une carte virtuelle par dossier, en un fichier `.vmu` de **128 Ko exactement**,
  avec 200 blocs et jusqu'à 99 canaux ;
- exemple de chemin : `Dreamcast/MySaves/MySaves-1.vmu` ;
- le nom du dossier et celui du fichier doivent concorder, et le numéro de canal est obligatoire ;
- pour le chargement automatique par jeu, le dossier porte l'identifiant du jeu sans tirets ni
  espaces ;
- les sauvegardes `.vmi` / `.vms` se convertissent en `.vmu` avec l'émulateur EVMU de l'appareil.

**Conséquence.** Le `.vmu` du VMU Pro et le `vmu_save_A1.bin` de Flycast sont **le même format**
(image brute) : pas de conversion, une copie renommée suffit. Le rangement de la microSD (dossier
de PSO, numéro de canal) se lit sur l'appareil : le guide ne suppose aucun identifiant de jeu.

L'outil `vmu-save-splitter` cité par 8BitMods lit lui aussi ces fichiers comme des images brutes.
Seule exception rencontrée : certains vidages de VMU réel sont inversés par mots de 32 bits ;
`vmu_convert.py` le détecte.

### 4.2 Recettes

```bash
D=tools/dyn/vmu_convert.py
python3 $D --list  /media/sd/Dreamcast/PSO/PSO-1.vmu          # fichiers, en-têtes VMS, CRC
python3 $D --check /media/sd/Dreamcast/PSO/PSO-1.vmu          # racine, FAT, chaînes, CRC VMS
# VMU Pro -> Flycast (Flycast fermé ; garder l'ancien VMU) :
cp ~/.local/share/flycast/vmu_save_A1.bin ~/.local/share/flycast/vmu_save_A1.bin.avant-vmupro
cp /media/sd/Dreamcast/PSO/PSO-1.vmu ~/.local/share/flycast/vmu_save_A1.bin
# un seul fichier d'une carte vers une autre (sortie = NOUVELLE image) :
python3 $D --copy /media/sd/Dreamcast/PSO/PSO-1.vmu PSO______SYS \
    ~/.local/share/flycast/vmu_save_A2.bin /tmp/vmu_A2_avec_perso.bin
# Flycast -> VMU Pro : même image, renommée selon la règle dossier/canal
cp ~/.local/share/flycast/vmu_save_A1.bin /media/sd/Dreamcast/PSOTEST/PSOTEST-1.vmu
# .vms+.vmi ou .dci -> image ; image -> .dci / .vms+.vmi
python3 $D --insert ~/.local/share/flycast/vmu_save_A2.bin save.vms /tmp/vmu_new.bin
python3 $D --extract vmu_save_A1.bin PSO______SYS /tmp/pso_sys.dci
python3 $D --format /tmp/vierge.bin                           # image formatée vide
python3 $D --unswap vidage_inverse.bin /tmp/vidage.bin       # image inversée par mots de 32 bits
```

Les fichiers PSO sur le VMU :
- `PSO______SYS` : VMS `PSOV2/MAIN_DATA`, 0x16FC octets chiffrés = le personnage (15 blocs) ;
- `PSO______2GC` : `PSOV2/GUILD_CARD`, 0x3314 octets (30 blocs).

Il faut 45 blocs libres pour les deux.

**Autre voie, non essayée.** Flycast v2.6 peut lire un VMU physique branché dans une vraie manette
via DreamPicoPort ou DreamConn (option *Use Physical VMU Memory*, `UsePhysicalVmuMemory = yes`
ici). Rien n'indique que le VMU Pro y réponde comme un VMU d'origine.

### 4.3 Le personnage est lié à l'enregistrement de la console

Lu dans la décompilation :
- `char_file_encrypt` en 8C17F58C et `char_file_decrypt` en 8C17F778 ;
- le chargement, plus haut dans `8C17xxxx.c` ;
- `flash_reg_load` en 8C23D7C4.

Le fichier personnage est chiffré avec la valeur **N2** (numéro de série Ver.2) de
l'enregistrement que le jeu garde dans la **mémoire flash de la console** :
- partition utilisateur 2, bloc logique 7 ;
- étiquettes `MT S1 S2 N1 N2` (copie en RAM en 8C345F78) ;
- avec **N1** à la place quand N2 est vide, et **0** quand la console n'a jamais été enregistrée.

Au chargement, le jeu essaie N2, puis N1 ; pour les fichiers Ver.1 de 0x1550 octets, il essaie
S2, puis S1.

Sous Flycast, cette flash est `~/.local/share/flycast/dc_nvmem.bin` :
- c'est pourquoi l'export transfère `dc_nvmem.bin` avec les VMU ;
- avec le seul VMU, le personnage n'est plus lisible.

Un personnage venu d'une **vraie Dreamcast** (VMU Pro) est chiffré avec le numéro de série de
cette console. Pour qu'il se charge sous Flycast, deux solutions :

1. enregistrer **le même numéro de série** dans Flycast. C'est l'écran d'enregistrement du jeu,
   avec newserv en local, comme le 2026-09-25 dans le projet voisin ;
2. **rechiffrer** le personnage pour la flash de Flycast, sans toucher au reste :

```bash
python3 tools/dyn/make_test_character.py --serial <SERIE_DE_LA_DREAMCAST> \
    --rekey-flash ~/.local/share/flycast/dc_nvmem.bin  PSO-1.vmu -o /tmp/vmu_rekey_A1.bin
```

La solution 2 n'est pas vérifiée en jeu. Le fichier garde aussi les chaînes `v2_serial_number` et
`v2_access_key`, que le jeu compare peut-être à la flash.

## 5. Personnage de test « surpuissant » (bloc B)

### 5.1 Principe

`tools/dyn/make_test_character.py` procède en sept étapes :
1. il lit une image VMU, qui reste intacte ;
2. il déchiffre `PSO______SYS`, structure `PSODCV2CharacterFile` de
   `newserv/src/SaveFileFormats.hh` ;
3. il applique un profil ;
4. il recalcule le CRC32 ;
5. il rechiffre en deux tours, comme `char_file_encrypt` et newserv ;
6. il recalcule le CRC-16 de l'en-tête VMS ;
7. il écrit une **nouvelle** image, après un `--check` interne.

| Profil | Effet |
|---|---|
| `keep` (défaut) | rien, sauf les options explicites (`--level`, `--meseta`, `--add-item`…) |
| `ruins` | niveau 200 et EXP de la table. Stats « naturelles » du niveau 200 : base + incréments de la table du jeu (`player_level_deltas` 8C32A148), plus le bonus de matériaux déjà présent, plafonnées à `player_max_stats` (8C2933C8). Toutes les techniques au maximum de la classe (30 pour les forces, 15 sinon ; Ryuker et Reverser 1 ; aucune pour les androïdes ; `MaxTechLevels` de `item-parameter-table-dc-v2.json`). Meseta 999 999. 10 Trimate, Trifluid, Sol, Moon et Star Atomizer, Telepipe. Drapeaux d'histoire jusqu'aux Ruines en Normal. |
| `falz` | `ruins`, plus Dark Falz rencontré et vaincu (drapeaux 0x32 à 0x37) : Hard débloqué |

**Les drapeaux de quête** (`newserv/notes/quest-flags.txt`) :
- Forêt : 014 à 018 ;
- Caves : 01E à 021 ;
- Mines : 028 à 02B ;
- monuments : 02C à 02F (nécessaires à la porte des Ruines) ;
- Ruines : 030.

**Les options.**
- `--stats max` : stats au maximum de la classe.
- `--all-difficulties` : les drapeaux dans les quatre difficultés.
- `--flag 00xx` : un drapeau de plus.
- `--add-item HEX` : un objet. `data1` fait 12 octets (plus 4 octets de `data2`) ; les codes sont
  dans `newserv/system/tables/names-v2.json`. Exemple d'arme : `000801060000011400000000`.
- `--level-table` : `build/baserom.bin` par défaut, sinon
  `../pso-solo-enhancement/newserv/system/tables/level-table-v1-v2.json`.

**Ce que le script ne touche pas** : les objets équipés, la banque, le mag, l'apparence, les octets
`extension_data1/2` de l'inventaire. Ces octets portent les niveaux de technique au-delà de 15 et
des drapeaux de sauvegarde ; le script les écrit volontairement, sans jamais les effacer.

### 5.2 Commandes

La clé se donne de trois façons :
- `--flash dc_nvmem.bin` : N2, puis N1, sont lus dans la flash ;
- `--serial HEX` : tel que saisi à l'enregistrement ;
- `--account-json` : fichier de licence newserv.

Sans option, seule la clé 0 (console jamais enregistrée) est essayée. La valeur de la clé n'est
jamais affichée.

```bash
F=~/.local/share/flycast
M=tools/dyn/make_test_character.py
cp $F/vmu_save_A1.bin /tmp/vmu_A1_orig.bin              # copie de travail
python3 $M --flash $F/dc_nvmem.bin --roundtrip /tmp/vmu_A1_orig.bin   # attendu : "identical"
python3 $M --flash $F/dc_nvmem.bin --show      /tmp/vmu_A1_orig.bin   # le personnage actuel
python3 $M --flash $F/dc_nvmem.bin --profile ruins /tmp/vmu_A1_orig.bin -o /tmp/vmu_A1_ruins.bin
python3 tools/dyn/vmu_convert.py --check /tmp/vmu_A1_ruins.bin
python3 $M --flash $F/dc_nvmem.bin --show /tmp/vmu_A1_ruins.bin
# installer, Flycast fermé : le débutant en A2 pour le bloc A, le test en A1
cp $F/vmu_save_A1.bin $F/vmu_save_A1.bin.avant-test
cp /tmp/vmu_A1_ruins.bin $F/vmu_save_A1.bin
```

Le personnage débutant du bloc A et le personnage de test ne tiennent pas ensemble : un VMU ne
contient qu'un `PSO______SYS`. On met donc le débutant sur l'autre VMU (A2), ou bien on alterne
les fichiers entre les séances.

### 5.3 Ce qui a été vérifié, ce qui ne l'est pas

**Vérifié (2026-10-18) :**
- **Chiffrement Python ↔ newserv**, sur un personnage synthétique et une clé d'essai :
  - le `decrypt-vms-save` du binaire newserv local accepte les fichiers chiffrés en Python, CRC
    compris, et rend le texte clair d'origine ;
  - Python déchiffre le `encrypt-vms-save` de newserv ;
  - avec la même graine de second tour, le rechiffrement Python donne les mêmes octets que
    newserv.
- **Aller-retour** déchiffrement → chiffrement sans modification : octets identiques.
  `--profile keep` sans option donne une image identique à l'entrée.
- **CRC VMS** recalculé : juste sur les deux fichiers PSO du vrai `vmu_save_A1.bin` (copie).
- **Système de fichiers VMU**, sur des copies des VMU actuelles :
  - `--copy` et `--insert` (`.dci` et `.vms`) reconstruisent `vmu_save_A1.bin` octet pour octet à
    partir de `vmu_save_A2.bin` (vide) ;
  - `--format` donne la même FAT et le même répertoire qu'une carte vierge de Flycast ;
  - `--unswap` est vérifié.
- **Lecture de la flash** (`--flash`) : vérifiée sur une flash synthétique au format de
  `core/hw/flashrom/flashrom.h` (blocs de 64 octets, CRC, bitmap, dernière copie valide).

**Non vérifié :**
- **Le déchiffrement du vrai personnage.** Il demande la clé de la flash de l'utilisateur, qui n'a
  pas été lue pendant la préparation. La clé 0 échoue, comme prévu pour une console enregistrée.
  Première commande à lancer : `--roundtrip` ci-dessus.
- **Sans lancer le jeu** :
  - que le jeu accepte des stats, une EXP ou un niveau modifiés. La fonction `char_file_clamp_stats`
    (8C028494) suggère qu'il plafonne au moins les stats ; un contrôle anti-triche, s'il existe,
    pourrait effacer l'inventaire ;
  - que les drapeaux suffisent à ouvrir le téléporteur des Ruines hors ligne (le dialogue de Tyrell
    ou la capsule peuvent manquer) ;
  - que les techniques au niveau 30 et les objets ajoutés (identifiants 0x0001xxxx) passent le
    chargement ;
  - que `--rekey-*` suffit à déplacer un personnage d'une console à l'autre.

En cas de refus, revenir au profil `keep` avec `--level 100 --stats natural`, ou monter le niveau
en jeu.

## 6. Vérification avant la séance

1. `gdb -q -batch -ex 'set arch sh4'` répond `sh4` ; `python print(1)` marche dans gdb.
2. `grep ENABLE_GDB_SERVER ~/src/flycast/build-new/CMakeCache.txt` donne `ON`.
3. `emu.cfg`, Flycast fermé : `Debug.GDBEnabled = yes`, `Debug.GDBPort = 3263`,
   `Dreamcast.ContentPath` correct, `Enable = no` pour le hors-ligne.
4. `sha1sum` de l'image = celle d'`IMAGES.txt`. Noter laquelle est utilisée : celle d'origine, ou
   la patchée (exclusions, [51]).
5. `python3 tools/dyn/vmu_convert.py --check ~/.local/share/flycast/vmu_save_A*.bin` donne OK.
6. `make_test_character.py --flash … --roundtrip` donne `identical` ; `--show` montre le bon
   personnage.
7. Flycast lancé, jeu démarré, `gdb -q -x tools/dyn/flycast.gdb` : `pso-objects` affiche un arbre.
   Puis `pso-snapshot essai`, et `ls build/dyn/`.
8. Pour la saisie du nom : `FLYCAST_KEYBOARD_LAYOUT=fr`.
9. En jeu : le personnage de test se charge, au niveau 200 avec les objets ; le téléporteur de
   Pioneer 2 propose les Ruines. Sinon, voir le §5.3.

## 7. Dépannage

| Symptôme | Cause probable | Remède |
|---|---|---|
| Pas de section « Debugging » dans Settings > Advanced | compilé sans `-DENABLE_GDB_SERVER=ON` | reconfigurer, recompiler |
| `Connection refused` sur 3263 | serveur non démarré : case cochée sans relancer, ou `emu.cfg` réécrit par une instance ouverte | Flycast fermé, `Debug.GDBEnabled = yes`, relancer |
| `Remote 'g' packet reply is too long` / mauvais registres | gdb sans `set architecture sh4` | `tools/dyn/flycast.gdb` le fait ; sinon `-ex 'set arch sh4'` avant `target remote` |
| `pso-watch` gèle le jeu | pas de `Z2` dans le serveur Flycast : point d'observation logiciel en pas-à-pas | Ctrl-C, `delete` ; points d'arrêt sur des écrivains candidats |
| Jeu très lent | GDB coupe le dynarec ; trop de points d'arrêt | lots de 200 au plus, `MAXHITS` faible ([51]) ; désactiver GDB hors séance |
| Réglages perdus | `emu.cfg` modifié Flycast ouvert | modifier Flycast fermé ; sauvegardes `*.bak-*` de l'import |
| Clavier en QWERTY | détection Wayland | `FLYCAST_KEYBOARD_LAYOUT=fr` (correctif appliqué ?) |
| Le jeu ne voit pas le personnage, ou redemande l'enregistrement | `dc_nvmem.bin` absent ou différent (clé N2/N1), ou VMU d'une autre console | transférer `dc_nvmem.bin` ; §4.3 |
| `none of the keys decrypts the file` | mauvaise clé | `--flash` de la bonne machine ; `--serial` de la console d'origine |
| `--check` : `byte-swapped` | vidage inversé par mots | `vmu_convert.py --unswap` |
| `--check` : `VMS header CRC mismatch` | fichier modifié à la main | `make_test_character.py` recalcule ; sinon `vmu_convert.py --extract` puis `--insert` |
| `git apply` du correctif échoue | autre version de Flycast | appliquer à la main les 13 lignes de `tools/dyn/flycast-local.patch` dans `input_sdl_init` |
| `libcdio.so.19` introuvable (ancien `build/` du projet voisin) | binaire lié à une bibliothèque disparue | recompiler (`USE_LIBCDIO=OFF` par défaut) |
