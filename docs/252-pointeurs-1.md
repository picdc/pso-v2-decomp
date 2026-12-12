# 252 — Table des pointeurs (L4) (phase 147)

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
- **CD-R** : partie déplacée dans `pso-v2-ep2` (`docs/dc/252-place-cdr.md`).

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

## 3. Place sur le CD-R (T003) — déplacée

Cette partie (outil disque, film, `DUMMY.TXT`, CDI de démonstration) est dans le dépôt voisin `pso-v2-ep2`,
`docs/dc/252-place-cdr.md`, avec `tools/dc/cdi_iso.py` (déplacement du 2026-12-12 : ce dépôt ne garde que la décompilation).

## 4. Suite

- **L5** : déplacer `area_table` ou `quest_floor_maps` avec `refs` (3 et 8 mots à réécrire), par l'extension
  (paquet) ou par le relink (`--keep-differ`). Contrôler par `refs --dump` après un vidage de la version déplacée.
- Les familles « données alignées » se réduiront quand `data-tables.csv` typera les tables de fenêtres et de sprites.

## Fichiers

- `tools/pointers.py` (nouveau), `symbols/pointers.csv` (nouveau). `cdi_iso.py` : dans `pso-v2-ep2/tools/dc/`.
- Brouillon : `pso/scratch/p147/` (`ptr/ana.py` : analyses du résidu ; `sfd/mini.py` : premier essai du film ;
  `compat/` : journaux des quatre constructions de contrôle ; `relink.log`).
