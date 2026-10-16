# 27 — Globales du jeu, deuxième passe (phase 6, chantier 4)

_Rédigé le 2026-10-16. Tâches T012 à T014 de `specs/005-matching-analysis/tasks.md` (US4, FR-006,
SC-004). Suite de [13-globals](13-globals.md), dont la méthode, les formats et les contrôles restent
valables._

Objectif SC-004 : au moins 150 globales nommées et typées (46 au départ), dont les pointeurs `.bss`
vers les fichiers de paramètres chargés dans le tas, avec un contrôle des 23 dumps sans erreur.

| | Avant (fin de phase 5) | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 46 (29 `certain`, 17 `probable`) | **186** (52 `certain`, 134 `probable`) |
| structures de `symbols/types/globals.h` | 5 et 1 typedef de fonction | 24 et 2 typedefs de fonction |
| vérifications de relations (`check_globals.py [3b]`) | 230 | 1 679 |
| valeurs citées dans les notes et relues dans les dumps | 50 | 243 |
| accès vérifiés en largeur (`[6]`) | 1 176 accès, 12 globales scalaires | 2 230 accès, 42 globales scalaires |

Les 140 nouvelles globales se répartissent en 23 `certain` et 117 `probable`. Leur provenance est
`analysis` pour 115 d'entre elles (lecture du code ; nouvelle provenance du contrat de la phase 6),
`vtable` pour 21 (singletons de classes), et `sdk-signature` pour 4 (variables Ninja écrites par des
fonctions reconnues par signature). Aucune n'est `speculative`.

Tous les chiffres viennent des sorties de `tools/check_globals.py`, de `ApplyGlobals.java` et des
scripts de travail cités (`build/p6-us4/`, non versionnés).

## Reproduire

```bash
python3 -I tools/data_tables.py --heap   # extrait les fichiers de parametres du disque dans build/data-tables/
python3 tools/check_globals.py           # 0 si tout est coherent (-v : detail par globale)
python3 tools/check_globals.py --csv AUTRE.csv   # contre-epreuves (§4)
# Application (projet ouvert en ecriture, apres ApplyTypes.java), comme en phase 3 :
/opt/ghidra/support/analyzeHeadless build/ghidra psov2 -process baserom.bin -noanalysis \
  -scriptPath tools/ghidra \
  -postScript ApplyGlobals.java "$PWD/symbols/globals.csv" "$PWD/symbols/types"
```

`check_globals.py` lit maintenant aussi `build/data-tables/*.{bin,DAT}`, que produit
`data_tables.py --heap`. S'ils manquent, il le signale et saute les comparaisons de contenu ; le reste
des contrôles s'exécute.

## 1. Méthode

### 1.1 Classement

Un script de travail (`build/p6-us4/scan.py`) balaie les `mov.l @(disp,PC),Rn` du code du jeu
(8C010000–8C26C140) et compte, pour chaque littéral qui pointe dans `.data`/`.bss` (8C28E000–8C34D000,
8C41F000–8C5DDC20), le nombre de fonctions qui le chargent. Il note aussi la largeur du premier accès
(`mov.b/w/l @Rn`) et résume les valeurs des 23 dumps (pointeur vers un objet et sa classe, vers le
tas ou l'image, nombre de valeurs distinctes). On obtient 6 057 adresses hors `globals.csv`, dont 756
dans le `.bss` avec au moins 4 fonctions. `build/p6-us4/batch.py` affiche ensuite, par lots, les
lignes du C exporté (`build/decomp`) qui citent chaque adresse, avec le nom de la fonction.

Les globales ne sont pas prises dans l'ordre strict du classement. On a privilégié les familles où le
code donne un rôle sans ambiguïté et où les dumps permettent un contrôle :

1. **fichiers de paramètres** : chargeur, taille d'entrée, contenu comparé au fichier du disque ;
2. **variables écrites par une fonction nommée** : un constructeur qui fait `g = this`, un `qop_*` du
   script de quête (noms newserv) qui écrit la variable, une fonction SDK reconnue par signature ;
3. **familles répétitives** : un même accesseur appelé avec des constantes (cache des paramètres de
   combat par ennemi, §2.2), dont le résultat se vérifie par une relation.

Les adresses très référencées mais sans rôle établi sont listées au §5.

### 1.2 Recherche systématique des singletons

`build/p6-us4/singletons.py` cherche dans le C exporté, à l'intérieur des fonctions `*_ctor`, les
lignes `DAT_8c4…/8c5… = this;` ou `= param_1;`. On trouve 29 adresses ; 21 portent une classe nommée
qui a un layout dans `classes.h`. Les 8 autres ont une classe anonyme (`vt8C26C710`…) et ne sont pas
retenues : le type serait un nom structurel.

### 1.3 Types nouveaux (`symbols/types/globals.h`)

| Type | Taille | Source |
|---|---|---|
| `NjsArgb`, `NjsScreen` | 0x10, 0x14 | Ninja `NJS_ARGB`, `NJS_SCREEN` ; `njSetConstantMaterial` 8C399030 copie 4 flottants |
| `PdsPeripheral` | 0x34 | Shinobi `PDS_PERIPHERAL` ; dumps : `id = support = 0x000F06FE`, `name` et `info` dans le `.bss` du SDK |
| `RelFile` | 0x8 | chargeur REL 8C193BC0 : `{u8 *data; void *root}` |
| `ItemPMTRoot` | 0x44 | newserv `ItemParameterTable.cc` `RootV2`, offsets de la colonne DC v2 |
| `ItemMagMotionEntry`, `ItemShieldEntry`, `FogEntry`, `ParticleEntry`, `LightEntry` | 0x64, 0x2C, 0x40, 0x98, 0x44 | taille du fichier / pas d'indexation du code (corps opaque) |
| `BattleParamStats`, `BattleParamAttack`, `BattleParamResist`, `BattleParamMovement` | 0x24, 0x30, 0x20, 0x30 | newserv `BattleParamsIndex.hh` (`PlayerStats`, `AttackData`, `ResistData`, `MovementData`) |
| `BattleParamTable` | 0x3D80 | 8C179728 : les 4 sous-tables de 0x60 entrées d'une difficulté |
| `MapObjectSetEntry`, `MapEnemySetEntry` | 0x44, 0x48 | newserv `Map.hh` `ObjectSetEntry`, `EnemySetEntry` (champs de tête seulement) |
| `MapEnemyState` | 0xC | `sub6x6B_handler` 8C01AE48 (taille / 0xC) ; corps opaque |
| `GameModeFn`, `GameModeEntry` | 4, 0xC | boucle principale 8C01BBEC : `{init; run; release}` |

Les noms des types de combat sont distincts de ceux de `data.h` (`PlayerStats`, `PlayerAttackData`…),
parce que `data_tables.py` compile les deux en-têtes ensemble (`data_tables --check` : OK).

## 2. Les globales, par famille

Le CSV donne pour chacune la note complète (fonctions, constantes, valeurs `dump.bin=0x…` relues par
`check_globals.py`). Nombres de nouvelles globales : `certain` / `probable`.

### 2.1 Fichiers de paramètres chargés dans le tas (12 / 3)

C'était la piste laissée par [21](21-data-tables.md). Elle se résout entièrement :

| Adresse | Nom | Type | Conf. | Preuve |
|---|---|---|---|---|
| 8C4EB5A0 | `item_pmt` | `RelFile *` | certain | 8C1583D4 : `malloc9(8)` puis 8C193BC0(`"ItemPMT.prs"`, 0x6800) ; `data` = ITEMPMT décompressé (≥ 95 % des mots, le reste est relogé) |
| 8C4EB5A4 | `item_pmt_root` | `ItemPMTRoot *` | certain | `= item_pmt->root = data + 0x5F6C` (pied REL), `entry_count = 0x13`, et les 16 pointeurs valent `data +` les offsets `RootV2` DC v2 de newserv, dans les 23 dumps |
| 8C47A660 | `item_mag_edit` | `RelFile *` | certain | 8C07D290 : 8C193BC0(`"ItemMagEdit.prs"`, 0x1000) |
| 8C47A664 | `item_mag_edit_table` | `u32 *` | probable | `= *item_mag_edit->root` (8C07D290), indexé par 8C07F400 |
| 8C47A668 | `item_mag_motion` | `ItemMagMotionEntry *` | certain | `"itemmagmotion.dat"` (8C07D290) ; contenu identique au fichier |
| 8C480E00 | `item_shield_entries` | `ItemShieldEntry *` | certain | `TItemProShield_ctor` : `+ index * 0x2C` ; contenu identique |
| 8C4E9128 | `fog_entries` | `FogEntry *` | certain | 8C1216FC : `new[0x1000]` + `"fogentry.dat"` ; contenu identique |
| 8C47FC00 | `particle_entries` | `ParticleEntry *` | certain | 8C0A98AC : `new[0x13000]` + `"particleentry.dat"` ; contenu identique |
| 8C4294E4 | `light_entries` | `LightEntry *` | probable | 0x36 entrées de 0x44 (`"lightentry.bin"`, 8C014028), indexées par la carte (+0x12 en Ultimate) ; fichier absent du disque extrait, pas de comparaison |
| 8C4EC440 | `battle_params` | `BattleParamTable *` | certain | voir ci-dessous |
| 8C4EC444…50 | `battle_param_stats`, `_attacks`, `_resists`, `_movements` | pointeurs d'entrées | certain | `battle_params + 0, 0xD80, 0x1F80, 0x2B80` (8C179728) ; accesseurs 8C179860/74/88/9C |
| 8C4EC454 | `battle_param_difficulty` | `u32` | probable | indice de la tranche copiée (8C179A10, écrit par 8C179830) ; 0 dans les 23 dumps |

**BattleParamEntry.** Aucun mot ne pointe vers le début du fichier, et c'est normal : 8C179A10 charge
`BattleParamEntry.dat` (ou `BattleParamEntry_on.dat` si 8C05BE44 dit « en ligne ») dans un tampon
temporaire de 0xF600 octets, copie la tranche d'**une** difficulté (stats `+ d·0xD80`, attaques
`0x3600 + d·0x1200`, résistances `0x7E00 + d·0xC00`, mouvements `0xAE00 + d·0x1200`) dans un tampon
permanent de 0x3D80 octets, puis libère le tampon temporaire. Dans les 23 dumps, ce tampon est
identique octet pour octet à la tranche 0 de `BATTLEPARAMENTRY_ON.DAT` (22 dumps en ligne) ou de
`BATTLEPARAMENTRY.DAT` (`pso-ram.bin`, hors ligne).

Ce résultat corrige [21](21-data-tables.md) : la copie « BattleParamEntry en 8CD21DA0 » de
`pso-ram.bin` n'est pas une table utilisée. C'est le tampon temporaire libéré, dont le bloc a été
réutilisé ensuite : `FOGENTRY.DAT` (8CD303A0 = début + 0xE600) et la table des lumières (8CD2F520 =
début + 0xD780) sont dedans, d'où les 1 192 mots différents. La table vivante est en 8CD313C0
(`battle_params`), juste après.

### 2.2 Paramètres de combat mis en cache par ennemi (0 / 51)

Chaque classe d'ennemi appelle, dans sa fonction d'initialisation de ressources, les accesseurs de
`battle_params` avec des constantes et garde le résultat dans des globales :
`8C4783E0 = 8C179860(0); 8C4783E4 = 8C179874(0); …` (TObjEneBm3Fly). L'indice de la constante est
l'indice « BP » de newserv (`EnemyType.cc`, colonnes BP-STATS, BP-ATTACK, BP-RESIST, BP-MOVEMENT) :
0x00 Mothmant, 0x0A Chaos Sorcerer, 0x0D Chaos Bringer, 0x1A Nano Dragon, 0x1D Garanz, 0x1E Dark
Gunner, 0x21…0x26 Vol Opt, 0x4D/0x4E Grass Assassin, 0x51/0x52 Delsaber. La classe qui écrit la
globale concorde chaque fois avec l'ennemi de newserv (TObjEneBm3Fly = Mothmant, TObjEneGyaranzo =
Garanz, TBoss3VoloptMonitor = VOL_OPT_MONITOR, TBoss3VoloptHiraisin = VOL_OPT_AMP…). On obtient 49
pointeurs `<ennemi>_bp_<stats|attack|resist|movement>` et 2 tableaux de trois pointeurs d'attaque
(`grass_assassin_bp_attacks`, `delsaber_bp_attacks`, `new[0xC]` indexés par un champ de l'objet).

Contrôle : dans chaque dump, une telle globale est nulle ou vaut exactement
`battle_param_<kind> + indice × taille`, l'indice étant lu dans la note. 12 d'entre elles sont non
nulles dans 5 à 13 dumps (Mothmant, Nano Dragon, Grass Assassin : Forêt et Caverne) ; les autres sont
nulles dans les 23 dumps (pas de capture dans les Mines, les Ruines ou chez Vol Opt). Elles restent
`probable`.

Trois globales de la même famille ne sont pas nommées : 8C4EA68C, 8C4EA690 et 8C4EA694 (mouvements
0x27, 0x28, 0x29 pris par 8C138560, dans `TBoss3Volopt`), et 8C4EB380 (mouvement 0x2A). newserv
n'associe aucun ennemi à 0x27, et un nom numéroté (`volopt_bp_movement_27`) n'apporterait rien.

### 2.3 Variables du SDK et leurs copies (4 / 6)

`njControl3D` (8C399020), `njSetConstantAttr` (8C399026) et `njSetConstantMaterial` (8C399030),
reconnues par signature, écrivent en 8C58C910, 8C58C944/948 et 8C58C94C. Ce sont les variables
Ninja `_nj_control_3d_flag_`, `_nj_constant_attr_and_`, `_nj_constant_attr_or_` et
`_nj_constant_material_` (`NjsArgb`). Elles sont `certain` : le désassemblage des trois fonctions
SDK ne laisse aucun doute sur la variable écrite. Le jeu les sauve et les restaure autour de ses
rendus (`draw_8C030E2C`, `vt8C26CEBC_render`) dans 8C480060…78 : `saved_nj_control_3d_flag`,
`saved_nj_constant_material`, `saved_nj_constant_attr_and`, `saved_nj_constant_attr_or`. Le drapeau
sauvé est chargé par 111 fonctions, et le drapeau Ninja par 151.

S'y ajoutent `camera_screen` (8C47FAD4, `NjsScreen` passé à `njSetScreen` ; dumps : 0 ; 640 ; 480 ;
320 ; 240) et `pad_peripherals` (8C42D6A0, `PdsPeripheral *[4]`). 8C01D988 la remplit avec
`pdGetPeripheral(0/6/0xC/0x12)` pour les ports A à D, et 205 fonctions la lisent. C'était la 2ᵉ adresse
la plus référencée du classement.

### 2.4 Machine virtuelle des scripts de quête (0 / 18)

Les fonctions `qop_*` portent les noms des opcodes de newserv. Le contexte de la machine virtuelle
est un bloc de globales que 8C16C4B4 sauve et que 8C16C3AC restaure (0x84 octets) :
`quest_bytecode` (lu par `qop_getargs_*`), `quest_label_offsets` (`qop_28_jmp`), `quest_registers`
(`qop_08_let`…, 193 fonctions), `quest_pc`, `quest_call_depth` et `quest_call_stack[16]`
(`qop_29_call`/`qop_01_ret`), `quest_thread_state` (0 en exécution, 1 `sync`, 2 `ret`, 3 `exit`,
4 `message`, 7 `list`, 8 `fadein`), `quest_message_window`, `quest_list_window`,
`quest_list_result_register`, `quest_message_speaker`.

Hors du contexte : les quatre registres de fin de quête `quest_failure/success/cancel/exit_register`
(`qop_A1`…`qop_A6`, `qop_BA`/`qop_BB` ; -1 = aucun, valeur des 23 dumps), `quest_flags` (`u8[512]`,
copié depuis `cmd->quest_flags` par `sub6x6F_handler`), `use_ultimate_maps` (`qop_F855_set_ult_map`)
et `quest_col_count` (compteur d'objets `TObjQuestCol`).

### 2.5 Entités de la carte et étages (3 / 9)

| Adresse | Nom | Contrôle dans les dumps |
|---|---|---|
| 8C47F750 / 754 | `map_object_sets`, `map_enemy_sets` | `entity_id = 0x4000 + index` (objets, `index = i`) et `0x1000 + index` (ennemis : `index` croissant, il compte aussi les enfants), pour toutes les entrées |
| 8C47F758 / 7A0 | `map_object_set_counts`, `map_enemy_set_counts` (`u32[18]`) | comptes par étage, contigus |
| 8C47F80C / 810 | `map_object_states`, `map_enemy_states` | tampons des synchronisations 6x6C et 6x6B |
| 8C47F814 / 818 | `map_object_state_count`, `map_enemy_state_count` | `map_object_state_count` = somme des 18 comptes d'objets, dans les 23 dumps (`certain`) |
| 8C4F23C0 | `map_variations` (`u32[18][2]`) | variante par étage, écrite à l'arrivée en partie (8C019B14) |
| 8C4F2450, 8C527F44 | `quest_floor_maps` (`u32[18][3]`), `quest_floor_maps_active` | 8C032B10 renvoie `quest_floor_maps[current_area][0]` si actif, sinon `current_area` |
| 8C45C908 | `current_map_variation` | variante chargée (8C03096C) |

Ce dernier point précise le nom `current_area` de la phase 3 : c'est l'**étage** courant. La carte
(zone) est `current_area`, sauf quand une quête redéfinit les étages (`quest_floor_maps_active`). Le
nom `current_area` est conservé : il n'appartient pas à ce chantier, et le renommer demanderait une
décision.

### 2.6 Singletons de classes (4 / 17)

21 globales `<classe> *` écrites par le constructeur (`g = this`) : `lobby` (TLobby), `game_protocol`,
`cine_ctrl`, `quest_bgm_ctrl`, `boss1_dragon`, `boss2_de_rol_le`, `boss4_dark_falz`, `cm_character`,
`shop_equipment_sequence`, `shop_equipment_gear_sequence`, `shop_item_tec_sequence`,
`hunter_guild_seq_offline`, `check_room_sequence`, `quest_thread_board`, `judgment_sequence`,
`quest_list_vm`, `quest_vm_download_server`, `item_menu_ctrl`, `item_drop_sub`, `chat_sensor_folder`,
`dl_graph`. `check_globals.py` vérifie la vtable (descendance) et la taille du bloc de tas quand
l'objet existe. Quatre sont observées et `certain` : `lobby` et `game_protocol` (22 dumps),
`cine_ctrl` (23), `quest_bgm_ctrl` (5). Les 17 autres sont nulles dans les 23 dumps (boss, boutiques,
création de personnage) : seul le code les établit, d'où `probable`.

### 2.7 Divers (0 / 13)

`game_mode_table` (8C2EECB0, `GameModeEntry[29]`), `game_mode`, `next_game_mode`,
`game_mode_exit_request` et `frame_counter` décrivent la boucle principale 8C01BBEC : pour le mode
courant, elle appelle `init`, puis `run` tant qu'aucune sortie n'est demandée (`frame_counter` est
incrémenté à chaque tour), puis `release`, et passe à `next_game_mode`. S'y ajoutent `lobby_state`
(switch de `TLobby_run_task`), `item_object_parent` (= `tl_06`, parent des objets d'items),
`errno` (libc Hitachi : `strtol` y écrit 0x4B0), `sound_ports_open`, `cm_character_active`,
`nj_texture_buffer` (`njInitTextureBuffer`, 0x40000 octets), `player_motion_data`
(`"PlyMotionData"`) et `language_texlist` (`TextureEnglish.pvm`…).

**Fonctions manquantes.** Les 29 entrées de `game_mode_table` pointent vers 54 adresses de code qui
ne sont **pas** des débuts de fonction dans `symbols/functions.csv` : Ghidra ne les atteint que par
cette table, et la table est dans une zone de données. `check_globals.py` les accepte pour cette
seule table (`FN_TABLES_UNSPLIT`, cible dans le code du jeu, alignée sur 2) et les liste. Point à
transmettre au chantier des bornes de fonctions : ces 54 adresses peuvent être créées comme
fonctions (`function-bounds.csv`).

## 3. Vérifications

`check_globals.py` garde les contrôles de la phase 3 ([13](13-globals.md) §3) et ajoute :

- **les plages** (`RANGES`) des nouveaux entiers : `battle_param_difficulty` 0–3, `game_mode` 0–28,
  `quest_call_depth` 0–16, registres de fin de quête −1–255 (comparés comme valeurs signées : nouveau
  traitement des types `s8/s16/s32`), drapeaux 0–1, `map_object_state_count` ≤ 0xBA0 ;
- **la constance** des tableaux de scalaires n'est plus exigée qu'en dessous de `DATA_INIT_END`
  (8C419060, fin des données initialisées de l'exécutable, [02](02-memory-map.md)). Dans le `.bss`,
  `quest_flags` ou `map_object_set_counts` sont des variables ;
- **les relations** de §2 : contenus de fichiers (identiques pour les quatre fichiers plats, ≥ 95 % des
  mots pour les deux REL, dont le chargeur reloge les pointeurs), racine de ItemPMT, tranche de
  BattleParamEntry, sous-tables de `battle_params`, cache par ennemi, entités de la carte,
  `item_object_parent = tl_06`.

Résultat :

```
[1] en-tetes base.h + objects.h + globals.h compiles par gcc -m32: 0 erreurs de taille/offset; globals.h: 24 structures, 2 typedef de pointeur de fonction
[2] globals.csv: 186 globales (certain 52, probable 134, speculative 0), 0 erreurs de format
[3] valeurs dans 23 dumps (../pso-solo-enhancement/dumps)
    0 globales incoherentes
    information: 54 cibles de game_mode_table ne sont pas des debuts de fonction de functions.csv: 8C013688 ...
[3b] relations entre globales: 1679 verifications, 0 erreurs
[4] valeurs citees dans les notes: 243, 0 fausses
[6] largeur des acces aux 42 globales scalaires (mov @Rn apres chargement de l'adresse): 2230 acces, 0 globales en desaccord
check_globals: OK (0 erreurs)
```

`data_tables.py --check` (qui compile `globals.h` avec `data.h`) et `check_types.py` restent à 0.

## 4. Contre-épreuve

Un CSV altéré (`build/p6-us4/counter-test.csv`) comporte huit modifications : `lobby` typé
`TGameProtocol *`, `pad_peripherals` typé `TObject *[4]`, `quest_failure_register` en `u16`, les noms
de `fog_entries` et `particle_entries` permutés, l'indice 0x00 de `mothmant_bp_stats` remplacé par
0x01 dans la note, `map_object_state_count` déplacé sur 8C47F818, `item_mag_edit_table` déplacé sur
8C47A668, et `battle_param_attacks` typé `BattleParamResist *`. Sortie :
`check_globals: ECHEC (114 erreurs)` :

- 3 globales incohérentes : vtable `TLobby` qui ne descend pas de `TGameProtocol`, vtable nulle
  pour les périphériques, `quest_failure_register = 65535` hors de [−1, 255] ;
- 105 relations fausses : contenus de `fog_entries` (265/1 024 mots) et de `particle_entries`
  (2 248/19 456), `mothmant_bp_stats != battle_param_stats + 0x01 * 0x24` (13 dumps),
  `map_object_state_count` ≠ somme des comptes (23), `item_mag_edit_table` ≠ `*root` (23) ;
- 5 notes fausses, et l'erreur de largeur `quest_failure_register (2 octets): acces {4: 5}`.

Une seule altération passe : `battle_param_attacks` typé `BattleParamResist *`. Les dumps ne
contrôlent que l'adresse, pas le type des entrées (pas de vtable). Le type repose sur le pas
d'indexation du code (0x30 dans 8C179874) et sur newserv.

## 5. Application dans Ghidra

Test sur la copie `build/ghidra-p6-4` (fin de phase 5, `ApplyTypes`, `ApplyGlobals` et
`ApplyDataTables` déjà passés), journaux `build/p6-us4/apply-globals-{1,2,3}.log` :

```
ApplyGlobals: 11 champs _pad_ de globals.h rendus indefinis
ApplyGlobals: globals.h: 33 types copies dans /globals.h; tailles annotees conformes: 24, divergentes: 0
ApplyGlobals: types: 140 crees, 46 deja en place; labels: 140 crees, 46 deja en place, 0 conserves (USER_DEFINED/IMPORTED d'un autre nom)
ApplyGlobals: 186 appliques {certain=52, probable=134}, 0 ignores {}
```

Les deux passages suivants (le troisième après le retrait des virgules des notes)
donnent `types: 0 crees, 186 deja en place; labels: 0 crees, 186 deja en place` : le script est
idempotent. Les notes nouvelles ne contiennent ni virgule ni guillemet : `ApplyGlobals.java` découpe
la ligne sur les cinq premières virgules et recopierait les guillemets CSV dans le commentaire. Les 46
lignes de la phase 3 sont gardées telles quelles. Aucun changement de `ApplyGlobals.java` n'a été nécessaire. Aucune
nouvelle globale ne recouvre une table de `data-tables.csv` ni un label SDK.

### 5.1 Mesure sur l'export complet

Avant : `build/decomp`, l'export de fin de phase 5. Après : export complet de `build/ghidra-p6-4`
après `ApplyGlobals.java`, dans `build/p6-us4/decomp` (`ExportDecomp: 19276 decompiled, 0 failed, 54
files`). Le comptage se fait par un script de travail : occurrences des 140 nouveaux noms comme
identifiants, et jetons bruts `DAT_`/`PTR_` qui se terminent par l'adresse d'une nouvelle globale.

| | Avant | Après |
|---|---|---|
| occurrences des 140 nouveaux noms | 2 (`lobby`, `quest_flags` : homonymes) | 3 995 |
| jetons bruts aux 140 adresses | 3 483 | 0 |

Les plus fréquents : `quest_registers` (671), `_nj_control_3d_flag_` (632),
`_nj_constant_material_` (270), `saved_nj_constant_material` (228), `saved_nj_control_3d_flag` (223),
`quest_pc` (128).

Exemples (après) :

```c
// FUN_8c179a10 (avant : DAT_8c4ec454, DAT_8c4ec440, iVar1 + 0xd80, iVar1 + 0x1f80, iVar1 + 0x2b80)
    uVar2 = battle_param_difficulty;
    pBVar1 = battle_params;
    njMemCopy(battle_params,battle_param_difficulty * 0xd80 + iVar3);
    njMemCopy(pBVar1->attack,iVar3 + 0x3600 + iVar5);
    njMemCopy(pBVar1->resist,uVar2 * 0xc00 + iVar3 + 0x7e00);
    njMemCopy(pBVar1->movement,iVar3 + 0xae00 + iVar5,0x1200);

// qop_28_jmp (avant : DAT_8c4ebf20 = *(undefined4 *)((uint)a1 * 4 + DAT_8c4ebf04);)
  quest_pc = quest_label_offsets[a1];

// FUN_8c032b10 (avant : (&DAT_8c4f2450)[current_area * 3], DAT_8c527f44)
  if (quest_floor_maps_active != 0) {
    return quest_floor_maps[current_area][0];
  }

// FUN_8c015cc0 (avant : *(uint *)(PTR_DAT_8c42d6a0 + 0x10) & 0x400)
      if ((pad_peripherals[0]->press & 0x400) != 0) {
```

## 6. Impasses et points ouverts

- **Adresses très référencées sans rôle établi**, laissées en `DAT_` : 8C477C80 (235 fonctions ;
  pointeur vers un bloc de textes dont le champ +0x90 est un tableau de chaînes, sans doute un
  `unitxt` ; format non établi), 8C2EE530 et 8C527F40 (gardes déjà signalées en phase 3), 8C346BE0
  (−1 constant, `TChallenge`), 8C4EC940 (tampon de texte de 0x200 octets), 8C477C88 (1 ou 3 : langue
  ou mode de connexion ?), 8C4EC4E8/8C4EC4EC (pointeurs vers le fichier de sauvegarde, à côté de
  `char_file_part1/2`, champs +0x3204… non établis), 8C4EBF94 (règles de bataille, 0x2C octets remis
  à zéro par `qop_F811_set_ba_rules` : à typer champ par champ avec les `qop_F812`…`F81B`).
- **Fenêtres du lobby** 8C42D104 à 8C42D120 : sept pointeurs mis à zéro par `TLobby_ctor`, nuls dans
  les 23 dumps ; la classe créée par 8C119A54 n'a pas été établie.
- **Singletons de classes anonymes** (8C428DC8…8C428DD8, 8C480040, 8C4EC020/024) : la classe n'a pas
  de nom ; un type `vt8C26C6F4 *` serait un nom structurel.
- **Gardes de quête et d'étage** : `quest_floor_maps` et `map_variations` ne sont écrites que par
  pointeur (8C019B14 pour la seconde), et nulles dans les 23 dumps. Leur forme (`[18][3]`,
  `[18][2]`) vient de la contiguïté et du pas d'indexation.
- **Toujours nulles dans les dumps** : 72 des 140 nouvelles globales (boss, Mines et Ruines,
  boutiques, création de personnage, quêtes). Elles passent le contrôle (un pointeur nul est
  valide), mais seul le code les établit.
- **`current_area` est l'étage**, pas la zone (§2.5). Nom de la phase 3 conservé.
- **`BattleParamEntry` dans [21](21-data-tables.md)** : l'adresse 8CD21DA0 citée là-bas est un
  tampon libéré (§2.1). À corriger dans ce document par son propriétaire.
- **Fonctions des modes de jeu** : 54 adresses à créer comme fonctions (§2.7).
