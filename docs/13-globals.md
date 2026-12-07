# 13 — Variables globales typées (phase 3, chantier 2)

_Mis à jour le 2026-10-16. Tâches T006 à T008 de `specs/002-functions-globals-proof/tasks.md`
(US2, FR-006, SC-004)._

Ce chantier remplace dans le C produit les accès bruts aux globales
(`(&player_array)[uVar4]` de type `int`, puis `*(TPlyItem **)(iVar5 + 0xbc8)`) par des accès typés
(`player_array[uVar4]`, puis `pTVar5->ply_item`). Il livre :

| Fichier | Rôle |
|---|---|
| `symbols/globals.csv` | 46 globales : adresse, nom, type, provenance, confiance, note (valeur observée) |
| `symbols/types/globals.h` | 12 structures et 1 typedef nouveaux, utilisés par ces globales |
| `tools/check_globals.py` | vérifie les en-têtes, le CSV et la compatibilité valeur/type dans les 23 dumps |
| `tools/ghidra/ApplyGlobals.java` | applique types, labels et commentaires dans Ghidra (post-script) |

Tous les chiffres de ce document viennent des sorties de `check_globals.py`, de
`ApplyGlobals.java` et du script de comptage cité en §5.

## Reproduire

```bash
python3 tools/check_globals.py          # 0 si tout est cohérent (-v : détail par globale)
python3 tools/check_globals.py --csv AUTRE.csv   # contre-épreuves (§4.3)
# Application dans un projet Ghidra ouvert en écriture (PAS -readOnly), APRÈS ApplyTypes.java :
/opt/ghidra/support/analyzeHeadless build/ghidra psov2 -process baserom.bin -noanalysis \
  -scriptPath tools/ghidra \
  -postScript ApplyGlobals.java "$PWD/symbols/globals.csv" "$PWD/symbols/types"
# Vérifier une fonction :
GHIDRA_PROJ=build/ghidra tools/ghidra/decomp.sh 8C0241D0 8C037048 8C379C6A
```

**Intégration (agent principal).** Dans `tools/rebuild.sh`, `ApplyGlobals.java` doit passer
juste après `ApplyTypes.java` (il a besoin de `/base.h` et `/objects.h` dans le gestionnaire de
types, et il refuse de tourner sinon) et avant `ExportFunctions.java` et `ExportDecomp.java`. Le
script est idempotent : un second passage affiche `types: 0 crees, 46 deja en place; labels: 0
crees, 46 deja en place`.

Entrées de `check_globals.py` : `symbols/globals.csv`, `symbols/types/{base,objects,globals}.h`,
`symbols/class-hierarchy.csv` (filiation des vtables), `symbols/functions.csv` (débuts de
fonctions), `build/baserom.bin` et les dumps `../pso-solo-enhancement/dumps/*.bin`. Il réutilise
la vérification de disposition de `tools/check_types.py` (`gcc -m32`).

## 1. Méthode

### 1.1 Les globales connues

Les sessions précédentes et les notes newserv citent une vingtaine d'adresses :
`../pso-solo-enhancement/docs/pso-v2-memory-layout.md` (`local_slot`, `player_array`,
`difficulty`, `8C4732C8`, globales de `malloc9`, table des paramètres PNJ),
`pso-decompilation-research.md` (`sub6x27_handler`, `char_file_part1`), les fichiers `.s` de
newserv pour `2OEF` (`GetExtendedPlayerInfoDC.s` : `root_protocol`, `char_file_part1/2` ;
`ExitAnywhere.s` : `8C4ED300`, `8C4ED344`, `8C4E8D88` ; `System/VersionDetect.s` : `8C2F3738`),
`newserv/notes/handler-tables.txt` (table des sous-commandes), et nos propres documents
`docs/06-semantic-names.md` (`obj_heap`, `alt_heap`, les dix `TL_xx` créés par `TMainTask`) et
`docs/07-compiler.md` (`__global_destructor_chain`, `__sinit_table`).

Chaque adresse a été relue dans le code (C exporté, `decomp.sh`) et dans les dumps avant d'être
retenue. Trois corrections en sont sorties :

- `player_array` a **12** entrées, pas 4 comme le disait `pso-v2-memory-layout.md` :
  `get_player_by_id` (8C021EF8) renvoie `player_array[id]` pour `id <= 0xB`.
- `8C4732C8` (« network state / in-game flag ») est en fait mis à 1 autour de l'appel à
  `8C037048`, qui exécute localement une sous-commande que le jeu vient d'émettre, puis remis à 0.
  Les handlers 6x ignorent leur propre `client_id` quand il vaut 0 : la commande a déjà été
  appliquée. D'où le nom `dispatching_local_subcommand`.
- `8C578230` et `8C578238` ne sont pas « curseur » et « base » : la fonction d'initialisation de
  `malloc9` (8C379B88) écrit la même valeur dans les deux. Le vrai curseur de la liste libre est
  `8C57822C` (lu par `malloc9` et `free9`), et la sentinelle de la liste est l'en-tête `8C57820C`.

### 1.2 Les nouvelles globales

Recherche systématique (scripts de travail, résultats reproduits par `check_globals.py` §5) :

1. **Références.** Balayage des `mov.l @(disp,PC),Rn` du code du jeu (8C010000–8C26C140). Chaque
   littéral qui pointe dans `.data`/`.bss` (8C28E000–8C34D000 et 8C41F000–8C5DDC20) est compté par
   fonction. On classe les adresses par nombre de fonctions référençantes.
2. **Objets.** Pour chaque adresse alignée référencée au moins 5 fois, on lit sa valeur dans les
   23 dumps. Si c'est un pointeur vers un objet (nom ASCII en +0, vtable en +0x18 dans la zone des
   vtables), on note la classe. On ne garde que les globales dont **tous** les pointeurs non nuls
   désignent la même classe.
3. **Taille de la classe.** Un type pointeur vers une structure trop courte donne un C pire que
   l'original (`param_1[4].obj.name` pour un accès à +0x70). Pour chaque classe retenue, la taille
   vient de l'appel `THeap_heap_alloc(obj_heap, taille)` qui précède le constructeur. Deux
   contrôles indépendants la confirment. Le constructeur écrit la même taille en +0x1E (0xB8 pour
   `TWindowCtrl`, 0xC7C pour `TObjPlayer`), et le bloc de tas qui précède l'objet dans les dumps
   mesure `align16(taille + 8)`.
4. **Écrivain.** On cherche dans le C exporté l'écriture de la globale. Pour les singletons, c'est
   souvent le constructeur qui fait `globale = this` (`TWindowCtrl_ctor`, `TCameraCtrl_ctor`,
   constructeur de `TRaderMapCore` 8C1014F4) ou la fonction qui l'alloue (8C1A1E20 pour
   `map_csn_ctrl`).
5. **Tableaux et compteurs.** Une globale indexée dans le C (`(&DAT_8c477d40)[i]`) est un tableau.
   On cherche sa longueur dans le code (boucle de remise à zéro de 0x400 entrées pour
   `item_table`) ou dans la disposition mémoire (le compteur `entity_count` suit immédiatement
   `entity_list`). On recoupe ensuite avec les dumps : nombre d'entrées non nulles = compteur.

### 1.3 Types

Un type est soit un type de base (`u32`, `char[57]`, `u8[64][40]`, `void *`), soit un type
des en-têtes. Les types nouveaux sont dans `symbols/types/globals.h`, qui ne modifie aucun en-tête
existant :

| Type | Taille | Source |
|---|---|---|
| `StaticInitFn` | 4 | pointeur de fonction de `__sinit_table` |
| `GlobalDestructorChain` | 0xC | `__register_global_object` 8C18E880 (`next`, `destructor`, `object`) |
| `THeapNode`, `THeap` | 0x8, 0x14 | pso-gc `THeap.h` ; `align` = 0x10 dans les dumps |
| `Malloc9Header` | 0x20 | `malloc9` 8C379C6A : unités de 32 octets, en-tête d'une unité |
| `SubcommandHandlerEntry` | 0x8 | `8C037048` : `{u16 subcommand; u16 flags; void *handler}` |
| `TMainTask` | 0x20 | objet statique `main_task` (voir §3) |
| `TWindowCtrl`, `TWindowMainMenu`, `TCameraCtrl`, `TRaderMapCore`, `TMapCsnCtrl`, `TItemDrop` | 0xB8, 0x9C, 0xF8, 0x1C4, 0x820, 0x28 | `TObject obj` + octets inconnus, taille d'allocation |

## 2. La liste

Nombre de fonctions référençantes : sortie §5 de `check_globals.py` (fonctions du jeu et du SDK
dont le literal pool contient une adresse de la globale). « Connue » : l'adresse figurait dans une
source antérieure ; « nouvelle » : trouvée par ce chantier.

| Adresse | Nom | Type | Conf. | Origine | Réf. |
|---|---|---|---|---|---|
| 8C28FB30 | `__sinit_table` | `StaticInitFn[42]` | certain | connue (doc07) | 1 |
| 8C2F3738 | `lobby_server_copyright` | `char[57]` | certain | connue (newserv) | 84 |
| 8C2F8E2C | `subcommand_handlers` | `SubcommandHandlerEntry[147]` | certain | nouvelle (adresse de la table) | 3 |
| 8C31789A | `npc_ai_params_table` | `u8[64][40]` | probable | connue | 5 |
| 8C428D48 | `local_slot` | `u32` | certain | connue | 485 |
| 8C429500 | `root_protocol` | `TProtocol *` | certain | connue | 50 |
| 8C42D92C | `player_array` | `TObjPlayer *[12]` | certain | connue | 71 |
| 8C45C904 | `current_area` | `u32` | probable | nouvelle | 136 |
| 8C45C980…9A4 | `tl_su`, `tl_00`…`tl_07`, `tl_particle` | `TObject *` | certain | connues (doc06) | 9 à 249 |
| 8C45C9C8 | `main_task` | `TMainTask` | certain | nouvelle | 45 |
| 8C4732C8 | `dispatching_local_subcommand` | `u32` | probable | connue, renommée | 48 |
| 8C477D40 | `entity_list` | `TObject *[396]` | probable | nouvelle | 105 |
| 8C478370 | `entity_count` | `u32` | probable | nouvelle | 27 |
| 8C478374 | `num_players` | `u32` | probable | nouvelle | 109 |
| 8C478378 | `num_enemies` | `u32` | probable | nouvelle | 40 |
| 8C4794EC | `item_table_count` | `u32` | probable | nouvelle | 6 |
| 8C4794F8 | `item_table` | `TItem *[1024]` | probable | nouvelle | 6 |
| 8C47F980 | `camera_ctrl` | `TCameraCtrl *` | certain | nouvelle | 87 |
| 8C480920 | `window_ctrl` | `TWindowCtrl *` | certain | nouvelle | 121 |
| 8C480EC0 | `difficulty` | `u32` | probable | connue | 84 |
| 8C4E64D8 | `rader_map_core` | `TRaderMapCore *` | certain | nouvelle | 44 |
| 8C4E8D88 | `should_leave_game` | `u32` | probable | connue (newserv) | 13 |
| 8C4EA2E0 | `obj_heap` | `THeap *` | certain | connue (doc06) | 1 926 |
| 8C4EA2E4 | `alt_heap` | `THeap *` | certain | connue (doc06) | 12 |
| 8C4EB5A8 | `item_drop` | `TItemDrop *` | probable | nouvelle | 8 |
| 8C4EC4E0 | `char_file_part1` | `void *` | probable | connue (newserv) | 46 |
| 8C4EC4E4 | `char_file_part2` | `void *` | probable | connue (newserv) | 92 |
| 8C4EC8E0 | `window_main_menu` | `TWindowMainMenu *` | certain | nouvelle | 33 |
| 8C4EC920 | `__global_destructor_chain` | `GlobalDestructorChain *` | certain | connue (doc07) | 2 |
| 8C4ED0E0 | `map_csn_ctrl` | `TMapCsnCtrl *` | certain | nouvelle | 12 |
| 8C4ED300 | `is_in_quest` | `u32` | probable | connue (newserv) | 44 |
| 8C4ED344 | `dat_source_type` | `u32` | probable | connue (newserv) | 8 |
| 8C57820C | `sygMallocBase` | `Malloc9Header` | certain | nouvelle (kit R11b, phase 128) | 2 |
| 8C57822C | `sygMallocFreep` | `Malloc9Header *` | certain | nouvelle (kit R11b, phase 128) | 4 |
| 8C578230 | `malloc9_heap_start` | `Malloc9Header *` | certain | connue | 1 |
| 8C578234 | `malloc9_heap_size` | `u32` | certain | connue | 2 |
| 8C578238 | `malloc9_heap_start_copy` | `Malloc9Header *` | probable | connue | 2 |

Bilan (sortie `[2]` de `check_globals.py`) : **46 globales**, 29 `certain` et 17 `probable`,
aucune `speculative`. Par origine : 29 connues (dont les 10 `TL_xx`) et 17 nouvelles.

Les noms des versions GC/XB/BB de `ExitAnywhere.s` (`is_in_quest`, `dat_source_type`,
`should_leave_game`) sont repris pour les adresses DC du même fichier, dans le même ordre : d'où
la confiance `probable`. Les noms `tl_*` et `main_task` viennent de pso-gc (`macros.h`,
`TMainTask.h`), et la valeur lue dans chaque dump confirme l'objet (son nom `"TL_05"`…). Les
noms des singletons (`window_ctrl`…) sont la classe en minuscules : la classe est certaine, le nom
est descriptif.

## 3. Vérifications

`check_globals.py` contrôle, dans cet ordre :

1. **Les en-têtes.** `base.h + objects.h + globals.h` compilés par `gcc -m32` : chaque taille
   (`// size`) et chaque offset annoté. Résultat : `0 erreurs de taille/offset; globals.h:
   12 structures, 1 typedef de pointeur de fonction`. `ApplyGlobals.java` refait le contrôle des
   tailles dans Ghidra : `tailles annotees conformes: 12, divergentes: 0`.
2. **Le CSV.** Format du contrat, adresses triées et uniques, noms C valides, provenance et
   confiance connues, type résolu, note qui cite au moins une valeur, pas de chevauchement.
3. **Les valeurs, dans les 23 dumps, en suivant le type :**
   - pointeur : nul, ou dans la RAM DC (8C000000–8D000000) ;
   - pointeur de fonction : début de fonction de `functions.csv` (ou zone des initialiseurs
     statiques 8C28D390–8C28FB30, que Ghidra n'a pas découpée en fonctions) ;
   - pointeur vers une classe de jeu (structure dont le premier champ est `TObject obj`) :
     la vtable de l'objet (+0x18) doit **descendre** de la classe d'après
     `class-hierarchy.csv`, et le bloc de tas en objet-4 doit mesurer `align16(taille + 8)`
     quand la classe est exactement celle de la structure ;
   - pointeur vers une autre structure (`THeap`, `Malloc9Header`, `GlobalDestructorChain`) : la
     structure pointée est vérifiée récursivement, sur deux niveaux ;
   - structure par valeur : chaque champ annoté est vérifié selon son type ;
   - `char[N]` : chaîne imprimable de N-1 caractères terminée par un nul ; données constantes
     (`u8[64][40]`, `char[57]`) identiques à la baserom ;
   - tables terminées par zéro (`__sinit_table`, `subcommand_handlers`) : seul le dernier élément
     est nul ;
   - entiers : plage plausible (`RANGES` du script : `local_slot` 0–3, `current_area` < 0x12 comme
     le teste le code, `difficulty` 0–3, compteurs bornés par la longueur de leur tableau,
     booléens 0–1).
4. **Les relations entre globales**, dans chaque dump : `player_array[local_slot]` non nul ;
   `num_players` = entrées non nulles de `player_array` ; `current_area` = champ +0x37C du joueur
   local ; `entity_list` a exactement `entity_count` entrées non nulles, dont les `num_players`
   premières sont des `TObjPlayer` ; `num_players + num_enemies <= entity_count` ; pas d'entrée
   nulle dans `item_table` avant `item_table_count` ; `malloc9_heap_start + malloc9_heap_size =
   0x8D000000` ; `main_task` figure dans `__global_destructor_chain` ; `main_task.down = tl_su`.
5. **Les notes** : chaque `dump.bin=0xVALEUR` citée est relue dans le dump.
6. **La largeur des accès** aux globales scalaires, dans le code : après chaque chargement de
   l'adresse depuis un literal pool, le premier `mov.b/w/l` à travers ce registre doit avoir la
   taille du type.

Résultat :

```
[1] en-tetes base.h + objects.h + globals.h compiles par gcc -m32: 0 erreurs de taille/offset; globals.h: 12 structures, 1 typedef de pointeur de fonction
[2] globals.csv: 46 globales (certain 29, probable 17, speculative 0), 0 erreurs de format
[3] valeurs dans 23 dumps (../pso-solo-enhancement/dumps)
    0 globales incoherentes
[3b] relations entre globales: 230 verifications, 0 erreurs
[4] valeurs citees dans les notes: 50, 0 fausses
...
[6] largeur des acces aux 12 globales scalaires (mov @Rn apres chargement de l'adresse): 1176 acces, 0 globales en desaccord
check_globals: OK (0 erreurs)
```

### 3.1 Contre-épreuve

Un CSV altéré (`--csv`) doit échouer. Huit altérations ont été testées :
`window_ctrl` typé `TCameraCtrl *`, `window_main_menu` typé `TWindowCtrl *`, `obj_heap` typé
`TObject *`, `item_table` typé `TObjPlayer *[1024]`, `local_slot` déplacé en 8C428D44, une note
`malloc9_heap_size` fausse (`0x00A223E1`), et deux changements de largeur (`current_area` et
`num_players` en `u16`). Sortie : 5 globales incohérentes (vtable `TWindowCtrl` qui ne descend pas
de `TCameraCtrl`, vtable hors zone pour le `THeap`, `TItemProArmor` qui ne descend pas de
`TObjPlayer`, `local_slot = 595` hors de [0, 3]…), 23 relations fausses, 3 notes fausses,
`check_globals: ECHEC (31 erreurs)`.

Les deux changements de largeur ne sont pas vus par les dumps (les valeurs tiennent sur 16 bits).
D'où l'étape 6, ajoutée ensuite : sur le même CSV altéré, elle signale `ERREUR largeur
current_area (2 octets): acces {4: 155}` et `num_players` (`{4: 118}`), ainsi que `should_leave_game` (le CSV altéré avait été copié avant
la correction ci-dessous), et le total passe à `ECHEC (34 erreurs)`.

**Cas réel trouvé par cette mesure : `should_leave_game`.** La première version du CSV le typait
`u16`, parce que `ExitAnywhere.s` y écrit avec `mov.w`. L'export C a alors affiché
`_should_leave_game` (le préfixe `_` de Ghidra signale un accès plus large que le type), et
l'étape 6 compte 13 accès, tous en `mov.l`. Le jeu le traite en 32 bits ; l'écriture 16 bits de
newserv ne touche que la moitié basse (little-endian). Type corrigé en `u32`.

### 3.2 Valeurs observées (extrait de `-v` et des notes)

- Les 10 `TL_xx` sont des `TObject` de 0x1C octets alloués à la suite (pas de 0x30 = bloc de tas
  de `align16(0x1C + 8)`) : 8CF9FFD0, 8CFA0000, …, 8CFA0180, identiques dans les 23 dumps.
- `obj_heap` = 8CFFFFE0 et `alt_heap` = 8CF9FF80 dans les 23 dumps : les deux `THeap` sont en haut
  de la RAM, `align` = 0x10.
- `entity_list` : 29 entrées dans `pso-ram.bin` (Pioneer 2 : 1 joueur, 20 `TObjNpc*`, des portes
  de la ville), 93 dans `pso-ram-nol-5mates.bin` (2 joueurs, 2 ennemis, puis des objets).
- `root_protocol` est nul dans `pso-ram.bin` (partie hors ligne) et pointe vers le `TProtocol`
  8CFA2B40 dans les 22 autres dumps.
- `rader_map_core` est nul dans les 5 dumps de Pioneer 2 (pas de radar en ville).

## 4. Application dans Ghidra

`ApplyGlobals.java` :

1. analyse `base.h`, `objects.h`, `globals.h` dans un gestionnaire temporaire et copie les types de
   `/globals.h` dans le programme (remplacement en place). Les dépendances (`TObject`, `u32`…) se
   résolvent vers les types que `ApplyTypes.java` a déjà mis dans `/objects.h` et `/base.h` ;
2. rend **indéfinis** les champs `_pad_XXXX` des structures de `globals.h`. Sans cela, le
   décompilateur découpait les écritures dans le tableau d'octets
   (`param_1->_pad_001C[2] = 0xb8; param_1->_pad_001C[3] = '\0'; …`). Avec, il écrit
   `*(undefined2 *)&param_1->field_0x1e = 0xb8;`. Il faut d'abord désactiver le « packing » de la
   structure, sinon Ghidra supprime les composants indéfinis et la structure retombe à 0x1C
   octets (premier essai : 7 tailles divergentes) ;
3. pour chaque ligne du CSV : crée la donnée typée (en effaçant les données en conflit, jamais
   d'instructions), pose le label et le commentaire de plateau `[provenance/confiance] nom : type ;
   note`.

Règles de nommage (contrat, règles 1 à 4) : un label du même nom est rendu primaire ; un label
`USER_DEFINED` ou `IMPORTED` d'un autre nom est **conservé** (les fichiers de labels et les notes
newserv sont au moins aussi fiables), et le nom du CSV va dans le commentaire ; sinon le nom du CSV
devient le label primaire, source `IMPORTED`. Les lignes `speculative` seraient ignorées (il n'y
en a pas).

Sorties sur `build/ghidra-p3-2`, où `ApplyTypes.java` avait déjà été appliqué (log :
`build/logs/p3-2-apply-globals.log`). Premier passage (version sans l'étape 2) :

```
ApplyGlobals: globals.h: 16 types copies dans /globals.h; tailles annotees conformes: 12, divergentes: 0
ApplyGlobals: types: 46 crees, 0 deja en place; labels: 38 crees, 8 deja en place, 0 conserves (USER_DEFINED/IMPORTED d'un autre nom)
ApplyGlobals: 46 appliques {certain=29, probable=17}, 0 ignores {}
```

Passages suivants (version finale, qui montrent aussi l'idempotence) :

```
ApplyGlobals: 7 champs _pad_ de globals.h rendus indefinis
ApplyGlobals: globals.h: 16 types copies dans /globals.h; tailles annotees conformes: 12, divergentes: 0
ApplyGlobals: types: 0 crees, 46 deja en place; labels: 0 crees, 46 deja en place, 0 conserves (USER_DEFINED/IMPORTED d'un autre nom)
ApplyGlobals: 46 appliques {certain=29, probable=17}, 0 ignores {}
```

Les 8 labels déjà en place sont ceux des fichiers de labels (`player_array`, `local_slot`,
`root_protocol`, `char_file_part1`, `char_file_part2`, `npc_ai_params_table`,
`__global_destructor_chain`, `__sinit_table`) : mêmes noms, aucun conflit.

### 4.1 Avant / après

`sub6x27_handler` (8C0241D0), avant :

```c
  int iVar5;
  ...
  else if (uVar4 < 0xc) {
    iVar5 = (&player_array)[uVar4];
  }
  ...
  if ((DAT_8c4732c8 == 0) && (uVar1 == local_slot)) {
    bVar2 = true;
  }
  if ((((!bVar2) && (iVar5 != 0)) &&
      (this = TPlyItem_find_item_by_id(*(TPlyItem **)(iVar5 + 0xbc8),cmd->item_id),
      this != (TItemList *)0x0)) && (pTVar3 = TItemList_get_item(this), pTVar3 != (TItem *)0x0)) {
    (*(pTVar3->obj).vtable[0x1e])(iVar5);
  }
```

après :

```c
  TObjPlayer *pTVar5;
  ...
  else if (uVar4 < 0xc) {
    pTVar5 = player_array[uVar4];
  }
  ...
  if ((dispatching_local_subcommand == 0) && (uVar1 == local_slot)) {
    bVar2 = true;
  }
  if ((((!bVar2) && (pTVar5 != (TObjPlayer *)0x0)) &&
      (this = TPlyItem_find_item_by_id(pTVar5->ply_item,cmd->item_id), this != (TItemList *)0x0)) &&
     (pTVar3 = TItemList_get_item(this), pTVar3 != (TItem *)0x0)) {
    (*(pTVar3->obj).vtable[0x1e])(pTVar5);
  }
```

`FUN_8c037048` (exécution locale d'une sous-commande), avant :

```c
    if ((&DAT_8c2f8e2c)[iVar3 * 4] == 0) {
      return;
    }
    if (((ushort)bVar1 == (&DAT_8c2f8e2c)[iVar3 * 4]) &&
       (iVar2 = FUN_8c032b10(),
       ((&DAT_8c2f8e2e)[iVar3 * 4] & (ushort)(byte)(&DAT_8c2f8e18)[iVar2]) != 0)) break;
  ...
  (*(code *)(&PTR_sub6x3E_handler_8c2f8e30)[iVar3 * 2])(param_1);
```

après :

```c
    if (subcommand_handlers[iVar3].subcommand == 0) {
      return;
    }
    if (((ushort)bVar1 == subcommand_handlers[iVar3].subcommand) &&
       (iVar2 = FUN_8c032b10(),
       (subcommand_handlers[iVar3].flags & (ushort)(byte)(&DAT_8c2f8e18)[iVar2]) != 0)) break;
  ...
  (*subcommand_handlers[iVar3].handler)(param_1);
```

`malloc9` (8C379C6A), après (avant : `puVar1 = (undefined4 *)*DAT_8c57822c;`, `puVar3[1]`,
`puVar3 + iVar2 * 8`, `return puVar3 + 8;`) :

```c
  uVar4 = (param_1 + 0x1fU >> 5) + 1;
  pMVar1 = malloc9_freep->next;
  pMVar5 = malloc9_freep;
  while( true ) {
    pMVar3 = pMVar1;
    if (uVar4 <= pMVar3->units) {
      if (pMVar3->units == uVar4) {
        pMVar5->next = pMVar3->next;
      }
      else {
        uVar2 = pMVar3->units - uVar4;
        pMVar3->units = uVar2;
        pMVar3 = pMVar3 + uVar2;
        pMVar3->units = uVar4;
      }
      malloc9_freep = pMVar5;
      return pMVar3 + 1;
    }
```

`TWindowCtrl_ctor` (8C0DCD10), après : `window_ctrl = param_1;`,
`pTVar1 = (TWindowMainMenu *)THeap_heap_alloc(obj_heap,0x9c);`,
`TWindowMainMenu_ctor(pTVar1,tl_07);`, `window_main_menu = pTVar1;` (avant : `DAT_8c480920`,
`DAT_8c4ea2e0`, `DAT_8c45c9a0`, `DAT_8c4ec8e0`).

## 5. Mesure sur l'export complet

Avant : `build/decomp` (export du pipeline au début de la phase 3). Après : export complet de
`build/ghidra-p3-2` après `ApplyGlobals.java` (`ExportDecomp: 16407 decompiled, 0 failed, 54
files`, comme avant). Comptage par un script de travail (non versionné) : occurrences de chaque nom
du CSV comme identifiant, et jetons bruts `DAT_`/`PTR_` qui se terminent par l'adresse exacte
d'une globale.

| | Avant | Après |
|---|---|---|
| occurrences des 46 noms | 1 340 | 6 134 |
| jetons bruts `DAT_8c…`/`PTR_…_8c…` aux 46 adresses | 4 787 | 0 |

Les 1 340 occurrences « avant » sont surtout les 8 labels déjà importés (`local_slot` 676,
`char_file_part2` 328, `root_protocol` 125, `char_file_part1` 121, `player_array` 76…), mais sans
type : `(&player_array)[uVar4]` donnait un `int`. Plus grosses conversions : `obj_heap` (2 058
jetons `DAT_8c4ea2e0`), `window_ctrl` (559), `camera_ctrl` (407), `current_area` (208),
`rader_map_core` (165). Cet export a été fait avec `should_leave_game` encore en `u16` : ses 11
accès y apparaissent comme `_should_leave_game` (voir §3.1). `lobby_server_copyright` n'apparaît
ni avant ni après sous ce nom : le code la lit via un pointeur en 8C2F3070, désormais affiché
`PTR_lobby_server_copyright_8c2f3070`.

## 6. Impasses et points ouverts

- **Globales non typées faute de type unique.** 7 adresses très référencées pointent, selon le
  dump, vers des objets de classes différentes ou vers des blocs sans en-tête d'objet :
  `8C30ED28` (23 fonctions ; `TObjBgmCol`, `TObjCityAirCar_Car` et 20 dumps sans
  objet valide), `8C4ECFD4`, `8C4F36A4` (`TWindowStatus` dans 2 dumps seulement), `8C478380`,
  `8C478480` (`TFogCtrl` dans 4 dumps sur 18), `8C428DC8` (`TWindowBreakIn` ou `TObjControl`),
  `8C480040`. Ce sont probablement des « objet courant » ou des pointeurs non remis à zéro. Règle
  de la spec : un usage incompatible, pas de type.
- **Pointeurs vers des données non objets.** `8C477C80` (226 fonctions), `8C42D6A0` (203),
  `8C4EBF08` (193) pointent vers des blocs sans nom ni vtable. Leur structure n'est pas connue.
  Les typer `void *` n'apporterait rien au C.
- **Entiers sans sémantique.** `8C58C910` et `8C480060` (drapeaux sauvegardés et restaurés en
  paire, 148 et 109 fonctions), `8C2EE530` et `8C527F40` (garde du distributeur d'EXP, valeurs
  constantes 1 et 0 dans les 23 dumps), `8C428D44` (compteur qui change à chaque dump). On ne sait
  pas les nommer : ils restent `DAT_*`.
- **`8C477920`**, tableau d'au moins 110 sprites (`TQuadSpriteSclCol` et `TQuadSpriteSclColRot`)
  indexé par `objet+0x20` : longueur non établie, et `TQuadSpriteSclCol` sans taille connue dans
  les en-têtes. Non retenu.
- **`TMainTask` : pso-gc contredit par les dumps.** pso-gc déclare 3 membres après `TObject`
  (0x28 octets). Sur DC, le nœud de `__global_destructor_chain` de l'objet statique suivant
  commence en `main_task + 0x20` (dumps : nœud 8C45C9E8 → objet 8C45C9F4). Le `TMainTask` DC fait
  donc au plus 0x20 octets ; le nom `task_flags` de son seul membre reste `speculative`.
- **`main_task` + 0x2C et + 0x58** : deux objets statiques `TObject` (8C45C9F4, 8C45CA20, dtor
  `~TObject`) sont dans la chaîne des destructeurs. pso-gc a `global_obj1` et `global_obj2`, mais
  rien ne dit lequel est lequel : non nommés.
- **`TObject` + 0x1E** (observation pour le propriétaire de `objects.h`) : chaque constructeur
  examiné écrit en +0x1E un `u16` égal à la taille d'allocation (0xB8, 0xF8, 0x9C, 0x820, 0x28,
  0x30, et 0xC7C dans les `TObjPlayer` des dumps). `TObject` fait 0x1C octets dans `objects.h` :
  soit l'en-tête DC fait 0x20 octets avec un champ « taille », soit chaque classe dérivée le
  stocke au même endroit. Non tranché ici, `objects.h` n'a pas été modifié.
- **Initialiseurs statiques sans fonction.** Les 41 entrées de `__sinit_table` pointent dans
  8C28D390–8C28FAE4, où Ghidra n'a pas créé de fonctions. `check_globals.py` n'y vérifie que la
  zone et l'alignement. Le découpage en fonctions reste à faire (docs/07-compiler.md).
- **Largeur des entiers** : vérifiée par le code (étape 6), pas par les dumps (§3.1). L'étape 6
  ne voit que les accès qui suivent de près le chargement de l'adresse.
- **`difficulty`** vaut 0 dans les 23 dumps (toutes les captures sont en Normal) : la plage 0–3
  n'est testée que sur la valeur 0. La confiance reste `probable`.
- **`is_in_quest`, `dat_source_type`, `should_leave_game`** valent 0 dans les 23 dumps (aucune
  quête capturée) : le nom repose sur l'ordre des adresses dans `ExitAnywhere.s`.
