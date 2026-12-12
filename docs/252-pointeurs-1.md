# 252 — Table des pointeurs (L4) et place sur le CD-R (phase 147)

_2026-12-12. Spec : `specs/146-pointeurs-1/`. Plan : `../pso-v2-ep2/docs/00-plan.md` (L4, risque « Place sur le
CD-R »). Étude : `../pso-v2-ep2/docs/04-edition-des-liens.md` §2. Brouillon : `pso/scratch/p147/`._

## En bref

- **L4 (mesuré).** `tools/pointers.py` classe les **136 185** mots alignés de l'image dont la valeur tombe dans
  8C000000..8D000000 : **135 236 pointeurs, 949 non-pointeurs, 0 non classé**. Table : `symbols/pointers.csv`.
- **Sources.** 89 474 relocations des objets du relink A, 31 405 entrées de vtable, 8 739 par la cible, 2 884 par
  le type, 847 pools de fonctions restées en blob, 30 tables de saut, 177 autres règles automatiques.
  **2 625 mots à la main** : 7 familles relues par échantillons (1 684 P) et 8 blobs binaires relus (941 N).
- **Contre-épreuve (mesuré, `pso-ram.bin`).** 13 198 mots des zones modifiables : 12 249 P identiques,
  946 N identiques, 3 P changés, tous encore des pointeurs (2 vecteurs d'interruption, 1 alias P2). **0 désaccord.**
- **`refs`.** `area_table` : 3 références (3 mots de pool relogés). `enemy_create_tables` : 6. `quest_floor_maps` : 8.
- **CD-R (mesuré).** Le film d'ouverture (36 811 secteurs) et un fichier de bourrage `DUMMY.TXT` (19 585 secteurs)
  sont dans la **piste 1**, nommés par l'ISO de la session 2. `tools/cdi_iso.py --free-dummy --sfd-keep 256`
  libère **56 289 secteurs** (115 Mo) dans la piste 1. Fichiers placés là par `--low` / `--move`.
- **CDI de démonstration** : `pso/scratch/p147/PSOV2_EP_space147.cdi`, sha1
  `8e46096ce32591c76f8c70ed75609770dbaf6f5d` (refait deux fois : même sha1). Essai Flycast : l'utilisateur.
- Sans les options, `cdi_iso.py` rend les mêmes sorties : demo142 `9737a99b…`, zone144 `61f58180…`,
  enemy145 `4eb2cd8f…`, weapon146 `5c62518f…` ; relink A `cf11fa9e…` (refaits dans `pso/scratch/p147/compat/`).

## 1. La table des pointeurs (T001)

### 1.1 Commandes

```
tools/relink.sh                                   # build/relink/ (sha1 cf11fa9e…), 9 s
python3 tools/pointers.py build                   # classe, écrit symbols/pointers.csv, chiffres
python3 tools/pointers.py check                   # recalcule et compare à la table versionnée
python3 tools/pointers.py explain 8C31B750        # classe et source d'un mot
python3 tools/pointers.py refs 8C313A80-8C313B58 [--dump dumps/pso-ram.bin]
python3 tools/pointers.py dump [VIDAGE]           # contre-épreuve
```

- Entrées : `build/disc/dp_address.dec`, `build/relink/` (pièces et `.reloc` des `s/*.s`), `symbols/` (lecture seule).
- Classe **P** : le mot est une adresse. **N** : ce n'en est pas une (octets, constante, texte).
  Une adresse fixe (zone système, chargeur MAINANA) est P : elle ne bouge jamais, mais c'est une adresse.

### 1.2 Sources, dans l'ordre (mesuré)

| Source | Règle | P | N |
|---|---|---:|---:|
| `reloc` | `R_SH_DIR32` d'un objet de preuve placé par le relink A | 89 474 | |
| `objet` | mot dans un objet placé, sans relocation : constante du compilateur | 77 (adresses fixes) | 1 |
| `saut` | entrée d'une table de saut en mots (`jump-tables.csv`) | 30 | |
| `vtable` | entrée de méthode (`vtables.csv`, à +8) | 31 405 | |
| `pool` | littéral `mov.l @(disp,PC)` d'une fonction restée en blob (near, asm), ou mot de son étendue qui vise une fonction, une globale, une chaîne | 847 | |
| `charge` | `payload_mainana` : chargeur SHC lié en 8CE08300 et exécuté là ; ne suit jamais le jeu | 99 | |
| `main` (blobs) | octets d'un fichier binaire inclus (§1.4) | | 941 |
| `type` | globale ou table typée (`globals.csv`, `data-tables.csv`, `types/*.h`) | 2 881 | 3 |
| `texte` | mot au milieu d'une chaîne ASCII / Shift-JIS | | 4 |
| `cible` | début de fonction (3 772), de chaîne (4 806), de globale (160), de vtable (1) | 8 739 | |
| `main` (familles) | règles relues, §1.4 | 1 684 | |

Points de méthode :

- **Un mot d'objet sans relocation est une constante.** C'est la preuve la plus forte d'un non-pointeur. 78 mots
  seulement ont une valeur 8C… : 77 adresses fixes (8C004000 `low_ram_guard`, vecteurs 8C0000xx, 8CE08300) et
  1 constante d'une section Katana (8C888480).
- **Le type `u32` ne dit rien.** Les globales « bloc » sont `u32[n]` par défaut : `quest_opcode_table` (738 mots),
  `_njCnkFunctionS` (512), tables de modes, etc., sont des tables de fonctions. Seuls les types flottants, 8 et
  16 bits et les pointeurs servent. Un type scalaire ne contredit pas une cible forte (début de fonction, de
  chaîne, de globale, adresse alignée de données) : 18 mots mal typés (tailles de tableau trop longues) cèdent.
- **Texte.** Un mot n'est du texte que s'il est au milieu d'une chaîne qui se décode, sans katakana demi-chasse,
  et si ses voisins ne finissent pas par 0x8C. Sans ces garde-fous, 159 tables de pointeurs passaient pour du
  texte (octets A1..DF des adresses lus comme katakana). Restent 4 mots, tous dans du japonais (8C31B67C..).

### 1.3 Chiffres (mesuré)

- 136 185 mots : 655 vers 8C000000..8C010000, 135 080 vers 8C010000..8C5DDC20 (comme l'étude, docs 04 §2.3),
  450 au-delà de 8C5DDC20.
- Par zone : `game_text` 74 848 P ; `game_vtables` 31 497 P et 2 N ; `game_data` 12 240 P et 946 N ;
  `sdk_text` 16 125 P et 1 N ; `sinit_text` 415 P ; `payload_mainana` 99 P ; variables du kit 12 P.
- L'étude laissait 13 834 mots inexpliqués, dont ~2 400 ambigus. Ici : 0 non classé ; 2 625 décidés à la main
  (par familles ou par blobs), le reste par une source mécanique.

### 1.4 Relecture à la main (mesuré sur échantillons, graine 11)

**Blobs binaires (N, 941 mots)** : un fichier inclus, désigné seulement par son début.

| Plage | Contenu | Mots |
|---|---|---:|
| 8C296274..8C2EC278 | `ask_rom_data` : dictionnaire ROM de l'IME (« ASK Copyright (C) ACCESS CO.,LTD. ») ; 587 pointeurs du tas vers lui dans `pso-ram.bin` | 899 |
| 8C338010..8C33EFBC | `DspImage` : micrologiciel du DSP du modem | 31 |
| 8C2959F8..8C2960E8 | `ask_affix_class_table` (octets ; le type `u8[1]` est trop court) | 5 |
| 8C26C15C..8C26C240 | tables d'exceptions mwcc (octets), visées par l'index en 8C26C288 | 2 |
| 8C345380..8C345700 | certificat X.509 de la bibliothèque SSL (DER) | 2 |
| 8C291570..8C291700 | `pow5_table`, `_power_mant`, `_power_exp` (MSL) | 1 |
| 8C309138..8C309148 | `weapon_kind_texture_table` (octets 0x89..0x97) | 1 |
| 8C33EFBC..8C33F0D0 | `CountryImage` (paramètres du modem par pays) | 0 |

**Familles (P, 1 684 mots)** : ce qui reste après les sources automatiques.

| Famille | Mots | Lecture des échantillons |
|---|---:|---|
| données sans nom, cible alignée | 1 519 | définitions de fenêtres, tables de sprites, tables de chaînes (`npc_texts`), sous-tables : toutes des pointeurs |
| `.bss`, cible alignée | 135 | `window_parts` vers un tampon commun (8C480900), tables TCP vers des variables |
| données, cible non alignée | 29 | `ask_romaji_table` → `rmtype`, index d'exceptions → octets d'exception, libellés de fenêtres |
| zone système | 1 | `_NJ_GO_TO_LOOP` = 8C000000 |

- **Supposé** : chaque famille est homogène. Les échantillons lus (25 par famille au plus) le sont tous ; la
  contre-épreuve ne contredit aucun mot. Une erreur reste possible dans un blob non repéré (bitmap, son) dont un
  mot tomberait sur une cible alignée.

### 1.5 Format de la table

- `symbols/pointers.csv` : `address,words,class,source,value,target`. Une ligne par suite de mots consécutifs de
  même classe et source pour `reloc`, `vtable`, `objet`, `charge` ; une ligne par mot ailleurs (avec la valeur et
  la cible ou la règle). 49 117 lignes, **1,6 Mo**. Une ligne par mot ferait 6,8 Mo, dont deux tiers de
  relocations que `build/relink/` redonne de toute façon. `check` refait la table à l'identique.

### 1.6 Limites (faux négatifs)

- Adresses hors de 8C000000..8D000000 : aucun mot relogé n'en a. Les alias P2 (AC…) et P3 (CC…) se calculent
  à l'exécution (`| 0xA0000000`) : 428 et 430 mots de l'image ont une telle valeur, surtout du code et des
  octets. Non classés ici (**supposé** : aucun n'est une adresse statique d'objet du jeu).
- Adresses calculées (base + grand décalage), moitiés de 16 bits, mots non alignés : invisibles statiquement.
  `refs` signale les mots qui visent juste avant ou juste après une plage (base décalée, borne).

## 2. Contre-épreuve et références (T002)

### 2.1 Vidage vierge (mesuré)

`python3 tools/pointers.py dump` compare les mots des zones modifiables (`game_data`, `data_bss`, variables du kit)
à `dumps/pso-ram.bin` (le seul vidage au code vierge ; les autres viennent d'un serveur avec patchs).

| Résultat | Mots |
|---|---:|
| P identique | 12 249 |
| P changé, encore un pointeur de fonction (8C3797E0, 8C37983C : ISR installées par `syInt…`) | 2 |
| P changé en alias P2 de la même adresse (8C37EA64 → AC37EA68, `_mp_SemaphoreAddress`) | 1 |
| N identique | 946 |
| **Désaccord** (P devenu non-pointeur) | **0** |

- Le code est identique entre le disque et le vidage (docs/15) : la contre-épreuve n'y apprend rien.
- 420 mots de `game_data` valent une adresse dans le vidage mais pas dans l'image : tables remplies à
  l'exécution. Ils ne demandent rien à une édition statique.

### 2.2 `refs ADDR[-END]`

Liste : mots P dont la valeur tombe dans la plage (avec les `mov.l` qui les lisent), mots N de même valeur,
`mova` vers la plage, `bsr`/`bra` d'autres fonctions, tables de saut relatives, mots qui visent la fin ou juste
avant (bornes, bases décalées) ; avec `--dump`, les pointeurs du vidage (bss, tas).

`area_table` 8C313A80..8C313B58 (18 × `AreaEntry`, mesuré) :

```
8C0E7980  mot  8C313A80+0  reloc  lu par mov.l dans area_dispatch_release
8C0E79E0  mot  8C313A80+0  reloc  lu par mov.l dans area_dispatch_init
8C0E7A34  mot  8C313A80+0  reloc  lu par mov.l dans area_release_current
8C313A30  avant 8C313A70   type   TItemObject_name (voisin, pas une référence)
```

Pointeurs contenus dans la table : 54 (noms, `init`, `release`) ; ils bougent avec elle sans changer de valeur.
Aucun pointeur du vidage vers la table. Déplacer `area_table` = copier 0xD8 octets et réécrire 3 mots de pool.

`enemy_create_tables` 8C2FA308..8C2FA350 (18 pointeurs, mesuré) : 6 mots de pool relogés, lus par
`enemy_create_by_type`, `TGroupEnemySetEditor_create_enemy`, `…_count_enemy_types`, `…_select_enemy_type`,
`enemy_create_table_find`, `create_table_get_flags`. 18 pointeurs contenus (les tables par zone).

`quest_floor_maps` 8C4F2450..8C4F2528 (`.bss`) : 8 mots de pool relogés (`scene_load_area_files`,
`scene_reload_area_files`, `get_current_map_area`, `is_boss_area`, `quest_map_designate_ex`,
`map_variations_reset`, `quest_floor_maps_reset`, `floor_get_map_assignment`).

## 3. Place sur le CD-R (T003)

### 3.1 Ce qu'il y a sur le disque (mesuré)

- L'ISO de la session 2 nomme 126 fichiers dont l'étendue est dans la **piste 1** (LBA 0..93 599) : polices et
  textures de Dream Passport, musiques ADX, le film. Le jeu les lit déjà là (musiques, film).
- La piste 1 porte aussi sa propre ISO (« Win32 », secteurs 16..34), pour un PC. Le DC lit celle de la session 2.
- **`/DPMODEL/DUMMY.TXT`** : LBA 35, 40 110 080 octets (19 585 secteurs). Un secteur de texte (« Do NOT remove
  this directory. ») puis des zéros. Aucun programme ne l'ouvre : ni `dpmodel` ni `dummy.txt` dans
  `dp_address.dec`, `2_DP.BIN`, `1ST_READ.BIN`, `DP2.INI` (recherche des chaînes, mesuré). C'est un bourrage.
- **Film** : `PSO_OP3600{,E,F,G,S}.SFD`, une étendue LBA 56 637, 75 388 928 octets (36 811 secteurs). MPEG-1 système,
  un paquet de 2 048 octets par secteur, vidéo 320×336 et ADX stéréo, 2 min 27 s (`ffprobe`). Dernier secteur :
  code de fin 000001B9.
- Après le film, 150 secteurs déjà libres (93 448..93 597), puis 2 secteurs de fin de piste.

### 3.2 Comment le jeu lit le film (mesuré, preuves)

- 8C0E9B18 `TAdOpeningMovie` crée un `TMovie` sur `pso_op3600*.sfd` selon la langue.
- `TMovie::run_task` (8C08B378) : état 3 (fin de lecture) ou 4 (erreur) du lecteur → l'objet se termine, le
  rappel met `opening_movie_finished` à 1 et le mode rend la main. Une touche l'arrête aussi.
- Au démarrage, `check_opening_movie_files` (8C0E9E28) compare la taille des cinq fichiers à la table 8C290E68
  (75 388 928 chacun). Une taille différente met seulement le bit 0x40 de l'octet 7 de la fiche du personnage
  (`char_file_part1_fill_from_local_player` 8C027D68) : une marque pour le serveur. Rien d'autre ne la lit.
- **Supposé** : un fichier absent donnerait l'état 4 et le jeu passerait. Non retenu : un film court valide est sûr.

### 3.3 L'outil (`tools/cdi_iso.py`, ajout compatible)

| Option | Effet |
|---|---|
| `--free-dummy` | `DUMMY.TXT` garde son premier secteur ; 19 584 secteurs libérés |
| `--sfd-keep N` | le film devient un flux Sofdec de N secteurs (`sfd_mini`) ; les cinq noms suivent ; les cinq tailles de la table 8C290E68 sont réécrites dans `DP_ADDRESS.JPN` (le bit 0x40 reste à 0) |
| `--low` | les fichiers `--add` vont dans la place libre de la piste 1 (premier trou assez long) |
| `--move NOM` | un fichier (ou son contenu `--replace`) part dans la place libre de la piste 1 ; son ancienne étendue en piste 1 est remise à zéro |

- `sfd_mini` (sans encodeur) : les N−2 premiers paquets, un paquet audio avec la marque de fin ADX (0x8001),
  le dernier secteur d'origine (000001B9). Le nombre d'échantillons de l'en-tête ADX est réécrit. Coupure sur une
  frontière de paquet : le flux reste valide. `ffmpeg` le lit sans erreur (1,06 s, 31 images) ; sans la marque
  ADX, il signalait une trame audio tronquée.
- Les tailles du film dans `DP_ADDRESS.JPN` : le fichier est un XOR mot à mot d'une seule clé (docs/15). La clé
  se lit sur le mot de nom voisin (valeur connue). Pas de décodage.
- Les secteurs libérés sont réécrits à zéro (forme 1, EDC/ECC) : un nouveau passage les retrouve (`--low --list`).
- `offset()` accepte les LBA de la piste 1. Rien d'autre ne change sans option : mêmes sha1 (en bref).
- API pour les outils de construction : `cdi_iso.write(iso, out, replace, add, space=dict(dummy=True,
  sfd_keep=256, low=True, move=[…]))`. Ou bien, à la suite : `cdi_iso.py --cdi SORTIE_DE_L_OUTIL --free-dummy
  --sfd-keep 256 --out …` (essayé sur le CDI weapon146 : `DP_ADDRESS.JPN` avec extension relu identique,
  table du film réécrite).
- Limite : si un outil réécrit `DP_ADDRESS.JPN` **après** `--sfd-keep`, la table des tailles revient à 75 388 928 :
  le bit 0x40 reviendra (marque serveur seulement). Passer `space` dans le même `write`, ou réduire en dernier.

### 3.4 Démonstration (mesuré)

```
python3 -I tools/cdi_iso.py --cdi ~/disques/IVES_PSOV2_US_R2_EP/IVES_PSOV2_US_R2_EP.cdi \
    --free-dummy --sfd-keep 256 --out ../scratch/p147/PSOV2_EP_space147.cdi
```

- `DUMMY.TXT` 40 110 080 → 2 048 octets ; film 75 388 928 → 524 288 octets (256 secteurs, ~1 s) ; 5 mots de
  `DP_ADDRESS.JPN` (relus : 0x80000 dans le fichier décodé) ; 58 466 secteurs écrits, EDC/ECC justes.
- **Place libre : 56 289 secteurs dans la piste 1** (36..19 619 et 56 893..93 597), soit 115 Mo ; plus la marge de
  la piste 2 (65 secteurs après la phase 145, 167 sur le disque d'origine).
- Essai de `--low --add` (100 000 octets) et `--move /PSO/OPENING.ADX` sur ce CDI : relus identiques ; place
  restante 52 684 secteurs. CDI d'essai effacé.

### 3.5 Procédure d'essai (utilisateur, T005)

1. Flycast, `PSOV2_EP_space147.cdi`. Le jeu démarre comme d'habitude (logos, écran titre).
2. Attendre à l'écran titre : la démo d'ouverture se lance ; le film dure ~1 s puis le jeu revient au titre.
   Une touche pendant le film le coupe aussi.
3. Créer ou charger un personnage, entrer en ville, écouter une musique de zone (fichiers de la piste 1 intacts).
4. Si le film fige l'écran : refaire avec `--sfd-keep 1024` (4 s) ; si le problème reste, garder seulement
   `--free-dummy` (19 584 secteurs).

## 4. Suite

- **L5** : déplacer `area_table` ou `quest_floor_maps` avec `refs` (3 et 8 mots à réécrire), par l'extension
  (paquet) ou par le relink (`--keep-differ`). Contrôler par `refs --dump` après un vidage de la version déplacée.
- **Z2** : les données nouvelles (modèles, textures, quêtes) vont dans la piste 1 par `--low`.
- Les familles « données alignées » se réduiront quand `data-tables.csv` typera les tables de fenêtres et de sprites.

## Fichiers

- `tools/pointers.py` (nouveau), `symbols/pointers.csv` (nouveau), `tools/cdi_iso.py` (options de la piste 1).
- Brouillon : `pso/scratch/p147/` (`ptr/ana.py` : analyses du résidu ; `sfd/mini.py` : premier essai du film ;
  `compat/` : journaux des quatre constructions de contrôle ; `relink.log`).
