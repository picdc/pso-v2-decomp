# 21 — Tables de données typées (phase 5, chantier 2)

_Rédigé le 2026-10-16. Tâches T005 à T007 de `specs/004-fields-data-units/tasks.md` (US2, FR-005,
SC-002)._

Ce chantier nomme et type les tables de données statiques du jeu : stats des classes et courbe
d'expérience, tables de zones, de création d'objets et d'ennemis, de fabriques d'objets, noms de
fichiers de cartes et de sons, noms des ennemis, des classes, des section IDs, des techniques…
Chaque table a une taille et un nombre d'entrées recalculés depuis l'image, et au moins une valeur
confrontée à une source indépendante quand il en existe une.

| Fichier | Rôle |
|---|---|
| `tools/data_tables.py` | liste des tables, vérifications, écriture du CSV et de `data.h` ; `--check`, `--export`, `--heap` |
| `symbols/data-tables.csv` | `address,name,entry_type,count,provenance,confidence,note` (77 lignes) |
| `symbols/types/data.h` | 14 structures et 1 typedef de pointeur de code, générés par le script |
| `tools/ghidra/ApplyDataTables.java` | post-script Ghidra : types `/data.h`, tableau typé, label, commentaire |

Tous les chiffres de ce document viennent des sorties de `data_tables.py` (modes normal, `--check`,
`--export`, `--heap`) et d'`ApplyDataTables.java`.

## Reproduire

```bash
python3 -I tools/data_tables.py            # écrit symbols/data-tables.csv et symbols/types/data.h
python3 -I tools/data_tables.py --check    # recalcule tout, compare aux fichiers, gcc -m32 ; code 0 si OK
python3 -I tools/data_tables.py --export build/decomp   # références aux tables dans le C exporté
python3 -I tools/data_tables.py --heap     # fichiers de paramètres du disque retrouvés dans le tas
# Application dans un projet Ghidra ouvert en écriture (PAS -readOnly), APRÈS ApplyTypes.java :
/opt/ghidra/support/analyzeHeadless build/ghidra psov2 -process baserom.bin -noanalysis \
  -scriptPath tools/ghidra \
  -postScript ApplyDataTables.java "$PWD/symbols/data-tables.csv" "$PWD/symbols/types"
```

Le script lit `build/disc/disc-image.bin` (valeurs initiales du disque, voir
[15](15-disc-image.md)) ou, à défaut, `build/baserom.bin`. Il lit aussi les 23 dumps
(`../pso-solo-enhancement/dumps/*.bin`), `build/disc/iso-listing.txt`, `symbols/functions.csv` et
les sources de newserv. Sa sortie est déterministe.

Sortie actuelle :

```
data_tables: 77 tables (certain 59, probable 18), image disc-image.bin, 23 dumps
data_tables: dont 35 tables de creation par zone (certain 34, probable 1), 42 autres (certain 25, probable 17)
data_tables: source independante concordante: 62; atteintes par le code: 74; identiques dans tous les dumps: 77
data_tables: gcc -m32 OK (239 assertions de taille/offset, en-tetes base.h objects.h classes.h commands.h globals.h data.h)
data_tables --check: OK
```

L'objectif SC-002 (au moins 30 tables nommées, typées et vérifiées) est atteint même sans compter les
35 tables de création par zone : il reste 42 tables, dont 25 `certain`.

## Méthode

### Recherche

1. **Par valeurs connues.** On a cherché dans l'image les octets attendus d'après
   `newserv/system/tables/level-table-v1-v2.json` : les 200 incréments de niveau de chaque classe,
   puis les stats de base. Les deltas de HUmar apparaissent en `8C32A148`, les stats de base en
   `8C293650`. À partir de là, on a retrouvé les tables de pointeurs qui les visent (`8C32F5A8`,
   `8C32F5CC`) et le reste du fichier `PlayerTable` (§ Formats).
2. **Par tableaux de pointeurs.** Le script d'exploration a listé les suites d'au moins quatre
   pointeurs dans `.data` (`8C28FB30–8C34D000`), classées en pointeurs de code, de chaînes ou de
   données. Une suite de chaînes dont la plupart sont des noms de fichiers du disque donne une table
   de noms de fichiers.
3. **Par les tables déjà connues** ([12](12-function-names.md)) : zones `8C313A80`, tables de création
   `8C2F7920`/`8C2FA308`, fabriques d'armes et d'objets consommables.
4. **Par newserv** : constantes de `TekkerAdjustmentSet.cc` (table des deltas), adresse 2OEF de
   `UltimateMapFix.s`.

### Vérification (dans `data_tables.py`, refaite par `--check`)

- **Taille et nombre d'entrées.** Terminateur (`{0xFFFF, NULL}` des tables de création), fin de la
  suite de pointeurs, contiguïté avec la table suivante, ou pas des pointeurs qui visent la table
  (`player_level_deltas_ptrs[c] = player_level_deltas + 0x960·c`). Le script refuse les tables qui se
  chevauchent, celles qui recouvrent une globale de `globals.csv` et les noms en double. `gcc -m32`
  compile `data.h` avec les cinq autres en-têtes, sans redéfinition. Il vérifie chaque taille
  annotée, chaque offset de champ et `sizeof(entry_type) × count` pour chacune des 77 tables, soit
  239 assertions.
- **Source indépendante**, au moins une valeur par table :
  - newserv : `level-table-v1-v2.json`, `EnemyType.cc`, `StaticGameData.cc`,
    `TekkerAdjustmentSet.cc`, `notes/dat-constructor-tables.txt` (colonne 2OEF et masque de zones),
    `UltimateMapFix.s` ;
  - le disque : présence des fichiers nommés dans `iso-listing.txt` ;
  - les noms de fonctions déjà établis (`TItemWpn*_create`, `area_*_init`), quand la table est une
    table de code.
- **Code.** Il faut un mot du literal pool égal à l'adresse de la table, ou une table parente qui la
  vise et qui est elle-même référencée. 74 tables sur 77 sont atteintes.
- **Dumps.** Les octets de la table doivent être identiques dans les 23 dumps. Seule exception
  admise : les mots qu'écrit un patch client connu, avec exactement ses valeurs (voir
  `map_variations_ultimate`).

**Confiance.** Une table est `certain` si la source indépendante concorde, si le code l'atteint et
si elle est identique dans tous les dumps (constitution III). Sinon elle est `probable`. Sur les 18
tables `probable`, 13 n'ont que leur **structure** venue de newserv (le fichier PC `PlayerTable.prs`),
sans valeur de référence. S'y ajoutent trois tables sans référence de code
(`enemy_names_by_rt_index`, `jingle_file_names`, `enemy_create_table_unreferenced`) et deux tables
dont les valeurs n'ont pas de source concordante (`jukebox_titles` et `player_max_stats`, voir les
impasses).

## Formats DC v2 établis

### Le fichier `PlayerTable` est lié dans l'exécutable

Sur PC v2, newserv lit `PlayerTable.prs` (`LevelTableV2`, `src/LevelTable.cc`), qui contient une
racine de 16 pointeurs. Sur GC et Xbox, c'est `PlyLevelTbl.cpt`, et sur BB `PlyLevelTbl.prs`. Le
disque DC v2 ne contient aucun de ces fichiers, qui sont absents d'`iso-listing.txt`. Les mêmes
données sont **compilées dans l'exécutable**, en petit-boutiste, en deux blocs :

| Adresse | Nom | Contenu (champ de la racine PC) |
|---|---|---|
| `8C2933B0` | `player_hp_tp_factors` | `HPTPFactors[3]` : (2.0, 1.0), (1.85, 1.0), (1.45, 1.5) |
| `8C2933C8` | `player_max_stats` | `PlayerStats[9]` (`max_stats`) |
| `8C29350C` | `player_level100_stats` | `PlayerStats[9]` (`level_100_stats`) |
| `8C293650` | `player_base_stats` | `CharacterStats[9]` |
| `8C2936D0` | `player_resist_data` | `ResistData[9]`, entièrement nulle |
| `8C2937F0` | `player_attack_data` | `AttackData[9]` |
| `8C2939A0`…`8C293AA8` | `player_table_a4`…`a7` | `float[15][3]`, `float[3][3]`, `float[4][3]`, `u8[15][3]` |
| `8C293AD6` | `area_footstep_sounds` | `AreaSoundConfig[18]` |
| `8C293B68`, `8C293DA8`, `8C293E38` | `player_table_a10`, `player_weapon_refs`, `player_table_a12` | `[3][12]`, `[3][12]`, `[3][15]` |
| `8C32A148` | `player_level_deltas` | `LevelStatsDelta[9][200]` (0x5460 octets) |
| `8C32F5A8`, `8C32F5CC` | `player_base_stats_ptrs`, `player_level_deltas_ptrs` | `[9]` pointeurs par classe |
| `8C32F5F0` | `player_table_a9` | `UnknownA9[3][15]` |
| `8C32F80C` | `player_table_class_type_ptrs` | les 12 pointeurs `a9/a10/a11/a12 [3]` de la racine PC (0x30…0x3C) |

Différences avec les autres versions :
- **9 classes** (comme PC v2), contre 12 sur GC, Xbox et BB. `char_class_names` (`8C30CA98`) en donne
  9, puis `"???"`.
- **Pas de racine** : il n'existe pas de structure de 16 pointeurs. Les tables `max_stats`,
  `attack_data`, etc. sont référencées directement par le code, avec un literal pool par table
  (`8C1A76B0` pour `max_stats`, `8C1A7760` pour `attack_data`…). Seules les tables « par classe » et
  « par type de classe » passent par des tableaux de pointeurs.
- **Ordre en mémoire différent du fichier PC** : les deltas de niveau et `a9` sont dans un second
  bloc (`8C32A148`…), loin du premier (`8C2933B0`…`8C2941BC`).
- **Alignement** : `area_footstep_sounds` commence en `8C293AD6`, une adresse alignée sur 2
  seulement, juste après les 45 octets de `a7`. Le code `8C1A79EC` lit
  `area_footstep_sounds[zone].step_sound` (lecture `short`) pour la zone courante.
- **Valeurs** : les 200 × 9 incréments de niveau et les stats de base sont identiques au JSON v1/v2
  de newserv. Les stats maximales ne le sont qu'en partie (§ Impasses).

### Tables de création, de zones et de fabriques

Les formats sont ceux de [12](12-function-names.md) : `AreaEntry {char *name; init; release}`,
`CreationEntry {u32 type; create; f32 distance; u32 flags}` terminée par `{0xFFFF, NULL}`. Les deux
tableaux par zone ont 18 entrées chacun, mais seulement 17 tables distinctes : les objets de BOSS01
et BOSS02 partagent une table, comme les ennemis de MACHINE1 et MACHINE2. Le script nomme chaque
table d'après sa première zone (`object_create_table_boss1`, `enemy_create_table_machine1`) et
indique le partage dans la note. On obtient 34 tables référencées. La 35ᵉ table, comptée par
[12](12-function-names.md), est `enemy_create_table_unreferenced` (`8C2FA188`, 9 entrées), placée
entre celle du lobby et celle de VERSUS1. Aucun tableau et aucun literal pool ne la visent. Ses 9
fabriques sont celles de newserv, mais elle reste `probable`. Contrôle newserv :
toutes les entrées ont la même fabrique que dans la colonne 2OEF et ont le bit de leur zone dans le
masque. Le script compte 829 entrées d'objets et 122 entrées d'ennemis sur les 18 zones (une table
partagée est comptée une fois par zone). Un type peut avoir plusieurs lignes chez newserv : `0160`
est `TObjFogCollisionPoison` dans les ruines et `TObjWarpBoss03` dans la zone 13. Le script les
accepte toutes.

`weapon_create_funcs` commence en `8C322AD0`, et non en `8C322AD4` comme l'écrivait
[12](12-function-names.md). L'entrée 0 est nulle, et `8C322AD0` est l'adresse que charge le code
(`8C163570`). La table compte 152 entrées.

### Cartes

`map_file_names_normal` (`8C32FA78`, 72 paires `{base, variante}`) et `map_variations_normal`
(`8C32FCB8`, 18 × `{MapFileNamePair *, nombre}`) existent aussi en version Ultimate :
`map_file_names_ultimate` (`8C32FD48`, 45 paires) et `map_variations_ultimate` (`8C32FEB8`). Le patch
newserv `UltimateMapFix.s` écrit, pour 2OEF, en `8C32FED0`, `8C32FEE0`, `8C32FEE8` et `8C32FEF0`. Ce
sont les entrées 3, 5, 6 et 7 de `map_variations_ultimate` (Cave 1, Cave 3, Mine 1, Mine 2), ce qui
confirme l'adresse et le format. 19 des 23 dumps ont été pris après l'envoi de ce patch par le
serveur : leurs différences avec le disque sont exactement les quatre pointeurs `8C008100`,
`8C008130`, `8C008160` et `8C008190` que le patch écrit. Dans l'image de l'EP, une entrée
(`8C32FF08`) pointe déjà vers `8C008150`, en zone système : c'est un correctif propre à l'Enhancement
Pack.

## Les 42 tables hors tables de création

| Adresse | Nom | Type × nombre | Confiance | Vérification (extrait de la note) |
|---|---|---|---|---|
| `8C292F10` | `tekker_delta_values` | `s8` × 11 | certain | = `delta_table` de newserv `TekkerAdjustmentSet.cc` (-10…10) |
| `8C2933B0` | `player_hp_tp_factors` | `PlayerHpTpFactors` × 3 | probable | structure newserv |
| `8C2933C8` | `player_max_stats` | `PlayerStats` × 9 | probable | JSON newserv : HP et LCK identiques pour les 9 classes, ATP 2/9, ATA 1/9 |
| `8C29350C` | `player_level100_stats` | `PlayerStats` × 9 | probable | structure newserv ; level = 99, exp 99999, meseta 999999 |
| `8C293650` | `player_base_stats` | `CharacterStats` × 9 | certain | JSON newserv : 9/9 classes identiques |
| `8C2936D0` | `player_resist_data` | `PlayerResistData` × 9 | probable | structure newserv ; entièrement nulle |
| `8C2937F0` | `player_attack_data` | `PlayerAttackData` × 9 | probable | structure newserv ; 9/9 entrées cohérentes |
| `8C2939A0` | `player_table_a4` | `f32[3]` × 15 | probable | structure newserv |
| `8C293A54` | `player_table_a5` | `f32[3]` × 3 | probable | structure newserv |
| `8C293A78` | `player_table_a6` | `f32[3]` × 4 | probable | structure newserv |
| `8C293AA8` | `player_table_a7` | `u8[3]` × 15 | probable | structure newserv |
| `8C293AD6` | `area_footstep_sounds` | `AreaSoundConfig` × 18 | probable | structure newserv ; valeur identique pour les zones d'un même décor |
| `8C293B68` | `player_table_a10` | `PlayerTableA10Entry[12]` × 3 | probable | structure newserv |
| `8C293DA8` | `player_weapon_refs` | `WeaponReference[12]` × 3 | probable | structure newserv |
| `8C293E38` | `player_table_a12` | `PlayerTableA12Entry[15]` × 3 | probable | structure newserv |
| `8C2EE5A0` | `enemy_names_by_rt_index` | `char *` × 52 | probable | `EnemyType.cc` : 41/46 noms égaux pour le même `rt_index` ; aucune référence de code |
| `8C2F7920` | `object_create_tables` | `CreationEntry *` × 18 | certain | 829/829 entrées conformes à newserv |
| `8C2FA308` | `enemy_create_tables` | `CreationEntry *` × 18 | certain | 122/122 entrées conformes à newserv |
| `8C2FE4D0` | `section_id_names` | `char *` × 11 | certain | `StaticGameData.cc` : 10 section IDs dans l'ordre, puis `"???????"` |
| `8C301164` | `player_smp_rel_names` | `char *` × 14 | certain | disque : 14/14 |
| `8C3081D8` | `area_se_bank_names` | `char *` × 16 | certain | disque : 16/16 |
| `8C30CA98` | `char_class_names` | `char *` × 10 | certain | `StaticGameData.cc` : classes 0 à 8 identiques |
| `8C3107F0` | `technique_names` | `char *` × 19 | certain | même ensemble que `tech_id_to_name`, orthographe DC (SIFTA, JELLN, ZARUA, LUKER) |
| `8C313A34` | `item_object_create_funcs` | `DataTableFn` × 15 | certain | 15/15 fabriques `TItemObj*_create` |
| `8C313A80` | `area_table` | `AreaEntry` × 18 | certain | `zone < 0x12`, `area_*_init` ; 13/18 `gsl_<zone>.gsl` sur le disque |
| `8C3168AC` | `jingle_file_names` | `char *` × 15 | probable | disque : 14/15 (`j_clear.adx` absent) ; aucune référence de code |
| `8C322AD0` | `weapon_create_funcs` | `DataTableFn` × 152 | certain | entrée 0 nulle ; 146/151 `TItemWpn*_create` |
| `8C328E98` | `select_bgm_archives` | `char *` × 5 | certain | disque : 5/5 |
| `8C32A148` | `player_level_deltas` | `LevelStatsDelta[200]` × 9 | certain | JSON newserv : 9/9 classes × 200 niveaux identiques |
| `8C32F5A8` | `player_base_stats_ptrs` | `CharacterStats *` × 9 | certain | visent `player_base_stats + 0xE·c` |
| `8C32F5CC` | `player_level_deltas_ptrs` | `LevelStatsDelta *` × 9 | certain | visent `player_level_deltas + 0x960·c` |
| `8C32F5F0` | `player_table_a9` | `PlayerTableA9Entry[15]` × 3 | probable | structure newserv |
| `8C32F80C` | `player_table_class_type_ptrs` | `PlayerTableClassTypePtrs` × 1 | certain | 12 pointeurs aux pas newserv |
| `8C32F8B4` | `area_gsl_file_names` | `char *` × 18 | certain | disque : 13/13 (vide pour les boss et le lobby) |
| `8C32FA78` | `map_file_names_normal` | `MapFileNamePair` × 72 | certain | disque : 72/72 variantes |
| `8C32FCB8` | `map_variations_normal` | `MapVariationList` × 18 | certain | somme des nombres = 72 paires |
| `8C32FD48` | `map_file_names_ultimate` | `MapFileNamePair` × 45 | certain | disque : 45/45 variantes |
| `8C32FEB8` | `map_variations_ultimate` | `MapVariationList` × 18 | certain | adresse 2OEF d'`UltimateMapFix.s` |
| `8C330790` | `city_bgm_file_names` | `char *` × 5 | certain | disque : 5/5 |
| `8C336848` | `quest_bgm_file_names` | `char *` × 12 | certain | disque : 12/12 |
| `8C343144` | `jukebox_titles` | `char *` × 33 | probable | aucune source des titres ; même nombre que la table suivante |
| `8C3431C8` | `jukebox_file_names` | `char *` × 33 | certain | disque : 33/33 |

Les 34 tables `object_create_table_<zone>` et `enemy_create_table_<zone>` (`8C2F4530…8C2F7630` et
`8C2F9A18…8C2FA298`) sont toutes `certain` : chacune a 100 % de ses entrées conformes à newserv. La
35ᵉ, `enemy_create_table_unreferenced`, est `probable`. Le CSV en donne le détail.

## Effet dans Ghidra

Test sur la copie `build/ghidra-p5-2`, ouverte en écriture, après les scripts habituels :

```
ApplyDataTables: data.h: 24 types copies dans /data.h; tailles annotees conformes: 14, divergentes: 0
ApplyDataTables: types: 76 crees, 0 deja en place; labels: 76 crees (dont 0 remplacant un label ANALYSIS/DEFAULT), 0 deja en place, 0 conserves (USER_DEFINED/IMPORTED d'un autre nom)
ApplyDataTables: 76 appliques {certain=59, probable=17}, 0 ignores {}
```

Ce premier passage portait sur 76 tables. Le second a donné `0 crees, 76 deja en place` : le script
est idempotent. Un troisième passage, fait après l'ajout de `enemy_create_table_unreferenced`, donne
`1 crees, 76 deja en place` et `77 appliques {certain=59, probable=18}` (journaux
`build/logs/p5-us2-apply-data-tables-{1,2,3}.log`). Aucun label existant n'était un label nommé :
avant ce chantier, ces adresses ne portaient que des `DAT_`/`PTR_` dynamiques. Le commentaire de
tête n'est ajouté qu'une fois : si la note du CSV change, l'ancien commentaire reste en place.

Avant et après, sur des fonctions qui lisent une table (`tools/ghidra/decomp.sh`) :

```c
// FUN_8c1a7764 : avant
undefined * FUN_8c1a7764(int param_1)
  return (&PTR_DAT_8c32f5cc)[cVar1] + param_1 * 0xc;
// après
LevelStatsDelta * FUN_8c1a7764(int param_1)
  return player_level_deltas_ptrs[cVar1] + param_1;

// FUN_8c1a79ec : avant
      return (int)*(short *)(&DAT_8c293ad6 + iVar2 * 8);
// après
      return (int)(short)area_footstep_sounds[iVar2].step_sound;

// FUN_8c1a9f28 : avant
    return (&PTR_PTR_8c32fcb8)[param_1 * 2];
  return (&PTR_PTR_8c32feb8)[param_1 * 2];
// après (type de retour MapFileNamePair *)
    return map_variations_normal[param_1].pairs;
  return map_variations_ultimate[param_1].pairs;

// FUN_8c19d050 (tekker) : avant / après
    cVar3 = (&DAT_8c292f10)[uVar5];
    cVar3 = tekker_delta_values[uVar5];
```

`FUN_8c1a7764` renvoie donc l'entrée de niveau de la classe du joueur, et `FUN_8c1a76fc` ses stats de
base. On peut les nommer, mais ce nommage relève du chantier de propagation (US4).

**Sur l'export.** Avant application, `--export build/decomp` donne :

```
data_tables: export build/decomp: 87 occurrences de 40 symboles anonymes (DAT_/PTR_/s_) dans 31 tables; 0 occurrences de noms de tables; 57 fonctions concernees
```

Après application, export complet de la copie (`ExportDecomp.java`, 19 276 fonctions, 0 échec) dans
un dossier temporaire, puis `--export` sur ce dossier :

```
data_tables: export <dossier temporaire>: 0 occurrences de 0 symboles anonymes (DAT_/PTR_/s_) dans 0 tables; 84 occurrences de noms de tables; 57 fonctions concernees
```

Les 57 fonctions qui lisaient une table la désignent maintenant par son nom, et il ne reste aucun
symbole anonyme à l'intérieur d'une table. `diff -r build/decomp <dossier>` compte 256 lignes
remplacées. Toutes concernent ces accès : noms de tables, types de retour (`LevelStatsDelta *`,
`MapFileNamePair *`…) et boucles sur `CreationEntry` (`pCVar4->type`, `(*pCVar4->create)(…)`).

Le pipeline (`tools/rebuild.sh`) n'appelle pas encore `ApplyDataTables.java`. C'est à l'agent
principal de l'y insérer après `ApplyGlobals.java`, avec les arguments ci-dessus.

## Fichiers de paramètres du disque : dans le tas, pas dans l'image

Les grandes tables de paramètres ne sont **pas** liées dans l'exécutable : ce sont des fichiers du
disque, chargés dans le tas (`--heap`) :

```
ITEMPMT.PRS               24928 octets (PRS decompresse); image: absent; pso-ram.bin: 8CB07420 (6050/6232 mots identiques); pointeurs statiques: -
ITEMMAGEDIT.PRS            2080 octets (PRS decompresse); image: absent; pso-ram.bin: 8CB0DC80 (512/520 mots identiques); pointeurs statiques: -
BATTLEPARAMENTRY.DAT      62976 octets; image: absent; pso-ram.bin: 8CD21DA0 (14552/15744 mots identiques); pointeurs statiques: -
BATTLEPARAMENTRY_ON.DAT   62976 octets; image: absent; pso-ram.bin: absent; pointeurs statiques: -
ITEMSHIELDENTRY.DAT        2200 octets; image: absent; pso-ram.bin: 8CB01FE0 (550/550 mots identiques); pointeurs statiques: 8C480E00
ITEMMAGMOTION.DAT          9000 octets; image: absent; pso-ram.bin: 8CB0ECE0 (2250/2250 mots identiques); pointeurs statiques: 8C47A668
FOGENTRY.DAT               4096 octets; image: absent; pso-ram.bin: 8CD303A0 (1024/1024 mots identiques); pointeurs statiques: 8C4E9128
PARTICLEENTRY.DAT         77824 octets; image: absent; pso-ram.bin: 8CD52340 (19456/19456 mots identiques); pointeurs statiques: 8C47FC00
```

- `ItemPMT` (paramètres des armes, armures, unités, outils, techniques) et `ItemMagEdit` sont des
  fichiers REL. Le chargeur convertit leurs offsets en pointeurs absolus, d'où quelques mots
  différents : 182 pour `ItemPMT`, 8 pour `ItemMagEdit`. `BattleParamEntry.dat` (stats des ennemis,
  `BattleParamsIndex::Table`, 0xF600 octets = 62 976) est en tas avec 1 192 mots différents, dont
  l'origine n'a pas été étudiée. `BattleParamEntry_on.dat` (le mode en ligne) n'est pas chargé dans
  `pso-ram.bin`.
- Ces tables sont hors de l'image `8C000000–8C5DDC20` que charge Ghidra. On ne peut donc ni les
  étiqueter ni les typer dans le projet, et elles ne sont **pas** dans `data-tables.csv`. Les formats
  newserv (`ItemParameterTable`, `BattleParamsIndex`) s'y appliquent : `item-parameter-table-dc-v2.json`
  est chez newserv un lien vers la table PC v2.
- Pistes pour un chantier futur : quatre mots statiques du `.bss` pointent vers ces fichiers
  (`8C480E00` → ItemShieldEntry, `8C47A668` → ItemMagMotion, `8C4E9128` → FogEntry, `8C47FC00` →
  ParticleEntry). Ce sont des globales à ajouter à `globals.csv`. Pour `ItemPMT` et
  `BattleParamEntry`, aucun mot ne pointe vers le début du fichier. Le pointeur vise sans doute la
  racine REL (fin de fichier) ou un objet gestionnaire.

## Impasses et limites

- **`player_max_stats` diffère du JSON newserv.** HP et LCK sont identiques pour les 9 classes, mais
  ATP, ATA et DFP diffèrent pour la plupart des classes (HUmar ATP 1344 ici, 1394 chez newserv). Le
  JSON `level-table-v1-v2` de newserv ne vient donc pas de cet exécutable pour cette sous-table. On
  garde `probable` : l'identité de la table est sûre (code `8C1A76B0`, place dans le bloc), mais les
  valeurs n'ont pas de référence indépendante.
- **`player_level100_stats`** : valeurs rondes (700/590/450…), level = 99, exp = 99 999,
  meseta = 999 999 pour toutes les classes. Ce ne sont pas les stats de base plus la somme des 99
  premiers deltas : la note du CSV donne 0/9 classes égales (HUmar ATP 700 contre 546 calculé). Le
  nom vient de newserv (`level_100_stats`), mais le rôle n'est pas confirmé.
- **Pas de racine `PlayerTable` à 16 pointeurs sur DC.** On ne peut donc pas vérifier
  `hp_tp_factors`, `resist_data`, `a4`…`a7` par un pointeur de racine. Leur taille vient de newserv
  et de la contiguïté, et chacune a son literal pool dans le code (`8C1A7658`, `8C1A773C`,
  `8C1A78F4`…).
- **Sans référence de code** : `enemy_names_by_rt_index` (`8C2EE5A0`), `jingle_file_names`
  (`8C3168AC`) et `enemy_create_table_unreferenced` (`8C2FA188`). Aucun mot de l'image ne vaut leur
  adresse. Le mot `8C3168A8`, juste avant, est un
  flottant (200.0) lu par `8C100860`, pas une base de table. Les deux restent `probable`.
- **`technique_names`** : l'ordre DC (`FOIE`…`RAZONDE`, `GRANTS`, `MEGID`, `RESTA`, `ANTI`,
  `REVERSER`, `SIFTA`, `DEBAND`, `JELLN`, `ZARUA`, `LUKER`) n'est pas celui des identifiants de
  technique de newserv. La table est indexée autrement, peut-être par classe d'effet. La
  correspondance d'ensemble suffit à la vérifier, mais on ne l'utilise pas comme table
  `tech_id → nom`.
- **Tekker** : seule la table des valeurs de delta (`-10…+10`) a été trouvée. Les tables de
  probabilités par section ID de `JudgeItem.rel` (V3/BB) n'ont pas été cherchées sur DC v2.
- **Tables repérées mais non retenues**, faute de source indépendante ou de rôle établi :
  `8C2FF360` (1 519 noms de textures `pxt…`), `8C319CF8` (64 pointeurs) et `8C31B218` (194
  pointeurs), qui ressemblent à des scripts de PNJ et qui forment, avec `8C31789A`, la table PNJ
  déjà dans `globals.csv`. Aussi : `8C324710` (fichiers de minicarte `map_*_<langue>.bin`, 10 sur
  65 trouvés sur le disque, les autres sont sans doute dans des AFS), `8C30CDA0`… (listes de
  modèles par classe `pl<X>bdy00.nj`, présentes sur le disque ; on pourra les ajouter) et les noms
  de mois du SDK (`8C345700`).
- **Valeurs initiales** : le script lit `disc-image.bin`. Les 77 tables y sont identiques aux 23 dumps,
  aux mots du patch `UltimateMapFix` près.
