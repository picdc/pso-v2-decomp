# 85 — Audit des faits tirés des dumps (phase 19, US1)

_2026-10-19. Suite de [84](84-newserv-patched-dumps.md) : 22 dumps sur 23 ont été pris en ligne,
sur un serveur newserv, avec des patchs client actifs. Seul `pso-ram.bin` a un code vierge._

## 1. Méthode

### 1.1 Dumps vierges et dumps patchés, calculés

`tools/check_globals.py` ne code plus en dur la liste des dumps patchés. Il la calcule :

1. Il lit les fonctions client de newserv qui ont une version `2OEF`
   (`../pso-solo-enhancement/newserv/system/client-functions/**/*.s`, 17 fichiers).
2. Il en extrait les blocs de `WriteCodeBlocks` : adresse, taille, et contenu quand le bloc ne
   contient que des `.data` / `.binary`. Les tailles `fin - début` sont calculées par les
   étiquettes.
3. Un dump est **patché** si un de ces sites diffère de la baserom. La baserom est le code de
   `pso-ram.bin`, identique à l'image disque ([01], [15]).
4. Il compare aussi le texte du jeu de chaque dump avec la baserom. Une différence hors des sites
   connus signale une version ancienne d'un patch. Ce second critère suffit seul quand les sources
   des patchs sont absentes.

Résultat (`[0]` de `check_globals.py`) :

| Dumps | Sites modifiés | Détail |
|---|---:|---|
| `pso-ram.bin` | 0 | **vierge** (et hors ligne : `root_protocol` nul) |
| `pso-ram-death-no-bp`, `pso-ram-human-plus-npc`, `pso-ram-npc-tag` | 12 + 3 lignes | `ItemLossPrevention` (11), `NoWeaponDrop` (1) ; ancienne `ExpShare` sur `add_exp` 8C02B250–8C02B27F, absente des sources actuelles |
| 17 autres dumps (`pso-ram-*`, `inv-T0..2`) | 33 | `DisableIdleDisconnect` 1, `ExpShare` 2, `FastTekker` 2, `ItemLossPrevention` 11, `NoWeaponDrop` 1, `RareDropNotificationsDC` 5, `RaresInQuests` 2, `UltimateMapFix` 9 |
| `pso-ram-nol-dead-6x4E` | 34 | les 33, plus `NpcRevive` 8C03B94E |
| `pso-ram-nol-dead-plain-patched-no-anim` | 35 | les 33, plus `NpcRevive` 8C03B94E et 8C0D9EE8 |

`NpcInfiniteItems` et `InvisibleMag` ne sont appliqués dans **aucun** dump. `NpcRevive` n'y figure
que dans une version ancienne : blocs 1 et 2 seulement, sans les trampolines.

`class_layouts.Dumps` reçoit le même partage (`virgin`, `patched_only()`), utilisé par
`class_layouts.py` et `field_names.py`.

### 1.2 Trois classes

| Classe | Sens | Règle outillée |
|---|---|---|
| **indépendant** | le fait tient par le code seul (ou par une source externe : newserv, pso-gc, SDK) ; les dumps ne font que le vérifier | la note cite une adresse du texte du jeu ou du SDK, ou une fonction nommée de `functions.csv` ; ou la provenance est externe |
| **vierge** | le fait vient des valeurs des dumps, et il tient avec `pso-ram.bin` seul | valeur non nulle dans `pso-ram.bin` et vérifications vertes dans ce dump |
| **patché** | le fait ne tient que par des dumps patchés | la note porte la marque `dumps-patched` |

Pour les globales, `check_globals.py` applique la règle (section `[7]`). Une globale dont le fait
ne tient que par des dumps patchés, sans la marque, est une **erreur**. Les globales dont le nom
ou le type vient des relations entre valeurs sont listées dans `DUMP_BASED` (`entity_*`,
`num_*`, `item_table*`).

Pour les champs, les deux générateurs ajoutent la marque quand aucun objet de `pso-ram.bin` ne
soutient le fait :

- `class_layouts.py` (passe `dump_pass`) : `(dumps-patched)` après la confirmation ;
- `field_names.py` : passes `newserv-struct`, `pointee-type` et chaînes de `TProtocol`.

Les notes déjà vertes avec `pso-ram.bin` ne changent pas, pour limiter le bruit.

## 2. Classement (SC-001)

| Faits | Total | Indépendant | Vierge | Patché |
|---|---:|---:|---:|---:|
| `globals.csv` (toutes les notes citent un dump) | 449 | 443 | 6 | 0 |
| `field-names.csv`, notes citant les dumps (HEAD de la phase 18) | 134 | 72 | 45 | 17 |
| `analysis-fields.csv`, notes citant les dumps | 18 | 18 | 0 | 0 |
| `class-hierarchy.csv`, notes citant les dumps | 150 | 150 | (79 confirmés dans `pso-ram.bin`) | (67 confirmés dans les seuls dumps patchés) |
| `class-fields.csv`, passe des objets vivants | 560 | 465 | 21 | 74 |
| `analysis-names.csv`, notes citant les dumps | 13 | 13 | 0 | 0 |
| `data-tables.csv` (déjà protégé, [84]) | 77 | 77 (fichiers du disque) | – | – |

Détails :

- **Globales vierges** : `entity_list`, `entity_count`, `num_players`, `num_enemies`,
  `item_table`, `item_table_count`. Leurs relations tiennent dans `pso-ram.bin` : 1 joueur,
  0x1D entités, 0x14 « ennemis » (PNJ de la ville), 7 objets. Le code les borne aussi
  (boucles sur `num_players + num_enemies` en 8C0C2320 et 8C0C35A0 ; 0x400 entrées de
  `item_table` remises à zéro).
- **Champs de `field-names.csv`** :
  - les 14 champs scalaires de `TProtocol` (`pso-gc-layout`) et les 40 champs `char_*` de
    `TProtocol` (`newserv-struct`) passent en indépendant. Le code copie le bloc :
    `TProtocol_send_chara_data_v2` 8C02EDF8 copie 0x41C octets du fichier de personnage en
    `this + 0xAF4` (0x83 × 8 + 4), puis envoie la commande 61. Les égalités des dumps ne viennent
    que des 22 dumps patchés : la note le dit ;
  - les 32 champs `newserv-struct` de `TObjPlayer` sont vierges. L'égalité avec
    `char_file_part1` tient dans `pso-ram.bin` ;
  - 17 faits patchés :
    - 5 chaînes de `TProtocol` (`serial_number`, `password`, `player_name`, `serial_number2`,
      `access_key2`) ;
    - 12 types `pointee-type` d'objets absents de `pso-ram.bin` (ennemis, `TParticleCtrl`,
      `TTecGiFoieEff`…).
    
    Ce sont des propriétés de structure : pointeur vers un objet de telle classe, chaîne ASCII
    terminée. Aucun patch n'écrit dans ces objets. Ils gardent leur confiance (`probable`).
- **`class-fields.csv`** :
  - 381 champs flottants et 72 pointeurs sont confirmés par les objets vivants (passage à
    `certain`). Le champ et sa largeur viennent du code : ils sont indépendants ;
  - la confirmation ne vient que des dumps patchés pour 237 flottants et 39 pointeurs (marqués) ;
  - 95 champs pointeurs n'existent que par les dumps (`prov = dump`) : 21 vierges, 74 patchés
    (marqués) ;
  - 12 pointeurs non confirmés (valeurs hors RAM) restent sans promotion (comptés indépendants :
    le champ vient du code).
  
  Chiffres de l'arbre de travail, avec les familles hors `TObject` de l'US2 ([86]).
- **`class-hierarchy.csv`** : chaque nom vient du constructeur (`nom ADDR>chaîne`). Les dumps ne
  font que confirmer `m_name`. Quatre notes écartent un nom résiduel lu à l'exécution. Aucun patch
  ne touche les noms de classes.

### 2.1 Conclusions « nul / constant » des globales

La règle de [84] comptait 41 conclusions. Sa regex n'est pas versionnée. `check_globals.py` en
applique une plus large (`UNIFORM_RE`) : **264 notes** affirment une valeur uniforme dans les
dumps.

Toutes ont été relues. Le nom et le type de chacune viennent du code. La valeur uniforme est un
non-résultat (modèle non chargé, instance absente, registre de quête à -1). Seules 12 notes en
tiraient une interprétation, corrigée en section 3.

## 3. Corrections

`symbols/globals.csv` (17 lignes) :

| Globale | Avant | Après |
|---|---|---|
| `npc_ai_params_table` | 8C31789A, « donnée constante dans les 23 dumps » | **8C317898**. 8C31789A est le champ +2 (niveau u16) de l'entrée 0. `npc_player_char_release_and_load_inventory` 8C10BEB8 fait `mov.l lit(8C317898),r4 ; add #2,r4 ; mov.w @(r0,r4)` (pas 0x28). `npc_param_set` 8C111B90 écrit la table (variable initialisée). Les 0x19 textes de PNJ suivent en base + 0xA00 (P8.23). |
| `root_protocol` | type tiré de « objet TProtocol dans 22 dumps » | écrivain `TLobby_ctor` 8C015244 (`TProtocol_ctor` sur un bloc de 0xB1D8) |
| `item_drop` | « écrivain non retrouvé dans le C exporté » | `item_drop_system_init` 8C15838C : `item_drop = TItemDrop_create(NULL)` ; `item_drop_system_release` 8C15841C |
| `current_floor` | « comparé à ce champ … dans le code » sans adresse | `TBoss1Dragon_init_pilot` 8C068160, `local_player_is_floor_leader` 8C0C3800 (`floor == current_floor`) ; `TGroupSetEditor_Command_Save` 8C08D260 (`< 0x12`) |
| 9 variables réseau du SDK (`PP_TaskTerminateReq`, `PPP_OpenRequest`, `PPP_CloseRequest`, `dbDebug`, `store_login_script3`, `PP_MdmExt*` × 4) | « nul dans les 23 dumps (réseau inactif) » | « non-résultat du contexte des dumps ». 22 dumps sont en ligne : l'interprétation était fausse. 7 d'entre eux ont la pile modem active. |
| `is_in_quest` | « 0 dans les 23 dumps : aucune quête » | « non-résultat ». `pso-ram.bin` exécute un script de quête : `quest_bytecode` et `quest_pc` non nuls. |
| `char_file_part1`, `char_file_part2` | – | le tampon pointé contient le personnage injecté par le serveur (`SetExtendedPlayerInfoDC.s`) dans les dumps en ligne |
| `rader_map_core` | « nul hors donjon » | « nul dans les 5 autres dont `pso-ram.bin` » |

Autres fichiers :

- **`symbols/analysis-fields.csv`** : 5 notes marquent `dumps-patched` sur leur clause « dumps » :
  - `TObjEnemy.variant`, `TObjPlayer.equipped_shield` ;
  - `spawn_pos_x`, `center_x`, `center_y`.
  
  Ces objets (ennemis, bouclier) sont absents de `pso-ram.bin`. Le code reste la preuve.
- **`field-names.csv`** (régénéré) : 64 notes changent.
  - Les 14 notes `pso-gc-layout` de `TProtocol` remplacent « (+0xAF4, dumps) » par l'ancre de
    code 8C02EDF8.
  - Les autres reçoivent la marque.
- **`class-fields.csv`** (régénéré) : 350 notes marquées.

Aucune confiance n'est baissée. Aucun fait n'est retiré. Chaque fait patché a une preuve de code
indépendante pour l'existence et la largeur du champ. Les dumps n'y ajoutent qu'une propriété de
structure, insensible aux patchs (section 4).

## 4. Domaines des patchs : relecture

| Domaine | Patch | Nos faits | Verdict |
|---|---|---|---|
| Objets et leur nombre | `NpcInfiniteItems` (jamais appliqué), `RestockNpcsDC` (écrit `item + 0x144 = 10 ^ adresse` pour les PNJ), `ItemLossPrevention` | compteur `count_xor` (+0x144) prouvé par le code ([45] P8.5) ; `TPlyItem.item_list` (+0x1AC) et `TObjPlayer.ply_item` (+0xBC8) vierges | gardés |
| Expérience | `ExpShare` (trampoline 8C296BA0 ; v1 sur `add_exp`) | `TObjPlayer.exp` (+0xC1C) : égal à `char_file_part1 + 0x368` dans `pso-ram.bin` | gardé (vierge) |
| PNJ | `$npc` de newserv, `NpcRevive`, `ReviveNpcsDC`, `RestockNpcsDC` | `player_type` (+0x308) : nom par le code (8C03B94E `cmp/eq #3` ; `npc_spawn_all` écrit 6). Les étiquettes « 3 = $npc » viennent du contexte newserv. `npc_ai_params_table` corrigée | nom gardé |
| Mort / réanimation | `NpcRevive` (masque 8C0D9EE8, test 8C03B94E), `ReviveNpcsDC` (appelle 8C027910), `NoWeaponDrop` (8C02BBA0) | `entity_flags` (+0x34, bits 0xE00) : 8C027910 les efface (code) | gardé |
| Quêtes | `ExitAnywhere`, `RaresInQuests` | `is_in_quest`, `dat_source_type`, `should_leave_game` : noms de newserv, code ; `quest_*` : `qop_*` | note corrigée (`is_in_quest`) |
| Fichier de personnage | `Set/GetExtendedPlayerInfoDC` | `char_file_part*` ; `TObjPlayer` vierge ; `TProtocol.char_*` par 8C02EDF8 | notes complétées |
| Drop | `NoWeaponDrop`, `RareDropNotificationsDC` | `item_drop` : écrivain trouvé | note corrigée |
| Carte Ultimate | `UltimateMapFix` | `map_variations_ultimate` (`data-tables.csv`, déjà protégé) ; `map_variations` et `use_ultimate_maps` par le code | gardés |

## 5. Inventaire des écritures des patchs 2OEF hors du code

`check_globals.py` les liste (section `[7]`). Il exige que la note d'une globale touchée cite le
patch. Aucune globale n'est touchée par un bloc de `WriteCodeBlocks`.

**Blocs de `WriteCodeBlocks` hors du texte du jeu** (12) :

| Adresses | Patch | Contenu | Dumps | Effet sur nos symboles |
|---|---|---|---:|---|
| 8C296BA0–8C296BCB | `ExpShare` | trampoline (44 octets) | 19 | bourrage entre deux tables Shift-JIS (zéros dans `pso-ram.bin`) ; aucun symbole |
| 8C296C00–8C296C3F | `NpcInfiniteItems` | trampoline | 0 | aucun |
| 8C296C80–8C296CAF | `NpcRevive` | trampoline | 0 | aucun |
| 8C32FED0, 8C32FEE0, 8C32FEE8, 8C32FEF0 (6 octets chacun) | `UltimateMapFix` | `{pointeur 8C0081x0 ; 6}` | 19 | `map_variations_ultimate` (`data-tables.csv`, comparaison qui accepte ces mots) |
| 8C008100–8C0081BF | `UltimateMapFix` | 4 tables de 12 pointeurs de noms de cartes | 19 | zone système ; aucun symbole |
| 8C008200–8C008241 | `UltimateMapFix` | `map_acave01_05`, `map_acave03_05`, `map_amachine01_05`, `map_amachine02_05` | 19 | idem ; [84] arrêtait la zone à 8C0081BF |

**Mots de données dans le texte (literal pools)** :

| Adresse | Patch | Nouvelle valeur |
|---|---|---|
| 8C012988 | `ExpShare` | 8C296BA0 |
| 8C0E76DC | `NpcInfiniteItems` | 8C296C00 (jamais appliqué) |
| 8C0D9EE8 | `NpcRevive` | 0x00070000 |
| 8C1EF654, 8C1EF5C4 | `NpcRevive` | 8C296C80 (jamais appliqués) |
| 8C195478, 8C0739B0 | `RareDropNotificationsDC` | 8C02DB60, 8C02DFD8 |

Les gestionnaires `cmd_03` … `cmd_0E` (8C02DB60–8C02E030) sont recouverts par le code de
`RareDropNotificationsDC` dans 19 dumps. L'analyse statique lit la baserom : elle n'est pas
touchée.

**Fonctions exécutées à la demande** (envoyées par le serveur, pas de site fixe) :

| Fonction | Lit | Écrit |
|---|---|---|
| `ExitAnywhere` | – | `is_in_quest` = 0 (8C4ED300), `dat_source_type` = 0 (8C4ED344), `should_leave_game` = 1 en 16 bits (8C4E8D88) |
| `SetExtendedPlayerInfoDC` | `char_file_part1/2` | les tampons pointés (0x41C et 0x12D8 octets) ; il garde la date de création, la signature, les identifiants v1/v2 et le compte PPP |
| `GetExtendedPlayerInfoDC` | `char_file_part1/2`, `root_protocol`, `malloc9`/`free9`, 8C010A1C | un tampon de `malloc9` (commande 30) |
| `RestockNpcsDC` | `player_array`, `local_slot`, vtable `TObjPlayer`, +0xBC8, +0x1AC, nœuds +0x14/+0x0C/+0x20, vtable +0x90 = 8C0E7640 | `item + 0x144` des piles des PNJ |
| `ReviveNpcsDC` | `player_array`, `local_slot`, +0x308 (type 3), +0x34 & 0xE00 | appelle 8C027910 : vtable +0x108, efface 0xE00 en +0x34 et le bit 1 en +0x350 |

Les globales écrites par ces fonctions (`is_in_quest`, `dat_source_type`, `should_leave_game`,
tampons de `char_file_part*`) et `root_protocol` nomment le patch dans leur note. `player_array` et
`local_slot` ne sont que lus par `RestockNpcsDC` et `ReviveNpcsDC` : leurs notes ne les citent pas,
sans effet sur le fait (`check_globals.py -v` les liste).

## 6. Outils

| Outil | Changement |
|---|---|
| `tools/check_globals.py` | `load_patches`, `parse_patch_file`, `patch_status`, `split_dumps` ; `[0]` dumps vierges et patchés ; `[3b]` et `[4]` comptés à part pour `pso-ram.bin` (85 relations, 447 valeurs citées) ; `[7]` classement, marque `dumps-patched` exigée, écritures des patchs |
| `tools/class_layouts.py` | `Dumps.virgin`, `Dumps.patched_only()` ; `dump_pass` marque les confirmations et les champs des seuls dumps patchés |
| `tools/field_names.py` | marque dans `newserv-struct`, `pointee-type` et les chaînes de `TProtocol` ; ancre 8C02EDF8 pour `m_character_data` |

`check_globals.py` est vert : 0 erreur, 449 globales, 2 459 relations, 611 valeurs citées.
`class_layouts.py --check` est vert.

## 7. Impasses

- La règle « indépendant » des globales est textuelle : une adresse de code ou une fonction
  nommée dans la note. Elle ne prouve pas que la fonction citée écrit la globale. L'échantillon
  ci-dessous le vérifie sur 20 cas.
- Les dumps patchés restent les seuls témoins des objets du donjon : ennemis, `TProtocol`,
  armes. Des dumps hors ligne, sans serveur (US5, Flycast), donneraient des témoins vierges.
- Le compte de 41 de [84] n'est pas reproductible (regex non versionnée). Le compte outillé est
  264.

## 8. Auto-contrôle (graine 2026)

20 faits tirés au hasard parmi les 449 globales et les 120 notes de champs citant les dumps
(`random.seed(2026)`). Chacun est relu contre le code, ou contre `pso-ram.bin` pour les faits
vierges.

| # | Fait | Classe | Vérification | Résultat |
|---:|---|---|---|---|
| 1 | `TObjComputer_model` 8C47A7A0 | indépendant | littéral dans `TObjComputer_load_assets` 8C086184 | ✅ |
| 2 | `char_file_part2` 8C4EC4E4 | indépendant | 202 littéraux dans le code (`TLobby_on_recv_login`, `bank_load_from_char_file`…) | ✅ |
| 3 | `TProtocol.char_mst` +0xE42 | indépendant | 0xAF4 + 0x34E ; boucle `dt` de 0x83 en 8C02EE32 | ✅ |
| 4 | `TProtocol.char_exp` +0xE5C | indépendant | 0xAF4 + 0x368, même copie | ✅ |
| 5 | `boss1_common_texlist` 8C47A564 | indépendant | littéral dans 8C078C48 | ✅ |
| 6 | `TObjNpcMaleBase_model` 8C4E9020 | indépendant | littéral dans 8C11FB5C | ✅ |
| 7 | `TObjCamera_model` 8C528280 | indépendant | littéral dans 8C255570 | ✅ |
| 8 | `TWindowBase.target_width` +0x40 | indépendant | `add #64` dans `TWindowBase_animate_rect` 8C0DB794 | ✅ |
| 9 | `TObjPlayer.attack_range` +0xC10 | vierge | `pso-ram.bin` : joueur 8CFA2AE0 +0xC10 = `part1` + 0x35C = 0x41A00000 | ✅ |
| 10 | `TItemMag.item_mag_sub` +0x1F8 | vierge | `pso-ram.bin` : 8CFA4340 → 8CFB02C0 (`TItemMagSub`) | ✅ |
| 11 | `TContainerAncient01_model` 8C4EA460 | indépendant | littéral dans 8C12947C | ✅ |
| 12 | `game_mode_table` 8C2EECB0 | indépendant | littéral dans 8C01BBEC | ✅ |
| 13 | `grass_assassin_bp_movement` 8C477CAC | indépendant | littéral et appel 8C17989C dans 8C04CE34 | ✅ |
| 14 | `TObjDoorKey_model` 8C47A700 | indépendant | littéral dans 8C081CFC | ✅ |
| 15 | `volopt_cage_bp_stats` 8C4EB600 | indépendant | littéral et 8C179860 dans 8C15A244 | ✅ |
| 16 | `item_object_parent` 8C4794E0 | indépendant | littéral dans 8C073A6C | ✅ |
| 17 | `TObjCityAirCar_Ctrl.city_air_car_car_2` +0x44 | vierge | `pso-ram.bin` : 8CFA7120 → 8CFA3830 (`TObjCityAirCar_Car`) | ✅ |
| 18 | `dbDebug` 8C345EC0 | indépendant | littéral dans `DumpPacket` 8C1FE510 | ✅ |
| 19 | `battle_param_stats` 8C4EC444 | indépendant | littéraux dans 8C179728 et 8C179860 | ✅ |
| 20 | `TObjHashi_model` 8C4E8E20 | indépendant | littéral dans 8C11A66C | ✅ |

**20/20 conformes.** Aucun fait de l'échantillon ne tombe dans la classe « patché » : ils sont
17 sur 583 faits de globales et de champs.

[01]: 01-source-image.md
[15]: 15-disc-image.md
[45]: 45-codegen-patterns.md
[84]: 84-newserv-patched-dumps.md
[86]: 86-non-tobject-classes.md
