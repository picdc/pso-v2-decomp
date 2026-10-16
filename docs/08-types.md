# 08 — Types et signatures (chantier 4)

_Mis à jour le 2026-10-16. Tâches T020 à T023 de `specs/001-naming-typing-coverage/tasks.md`._

Ce chantier remplace dans le C produit les décalages bruts (`*(int *)(param_1 + 4)`) par des
champs nommés (`cmd->item_id`). Il livre :

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/types/base.h` | `u8`…`f64` | à la main |
| `symbols/types/objects.h` | `TObject`, `TObjPlayer` (partiel), `TPlyItem`, `TItemList`, `TItem`, `TItemObj`, `TLockOnCursor`, `TProtocol` | à la main |
| `symbols/types/commands.h` | formats DC v2 des commandes et des sous-commandes 6x | **généré** |
| `symbols/signatures.csv` | 592 prototypes | **généré** |
| `tools/newserv_structs.py` | analyseur minimal des structures C++ de newserv | |
| `tools/gen_types.py` | génère `commands.h` et `signatures.csv` | |
| `tools/check_types.py` | vérifie tailles, offsets, nombre de paramètres et accès | |
| `tools/ghidra/ApplyTypes.java` | applique le tout dans Ghidra (post-script) | |

Tous les chiffres de ce document viennent des sorties de `gen_types.py`, `check_types.py` et
`ApplyTypes.java`, reproduites plus bas.

## Reproduire

```bash
python3 tools/gen_types.py          # régénère commands.h et signatures.csv (déterministe)
python3 tools/gen_types.py --check  # 0 si les fichiers versionnés sont à jour
python3 tools/check_types.py        # 0 si tout est conforme (-v : détail des avertissements)
# Application dans un projet Ghidra ouvert en écriture (PAS -readOnly) :
/opt/ghidra/support/analyzeHeadless build/ghidra psov2 -process baserom.bin -noanalysis \
  -scriptPath tools/ghidra \
  -postScript ApplyTypes.java "$PWD/symbols/types" "$PWD/symbols/signatures.csv"
```

Entrées de `gen_types.py` : les sources de newserv (`../pso-solo-enhancement/newserv`, commit
`ed65da2e`, option `--newserv`), `symbols/newserv-labels.txt` et `build/baserom.bin` (table
des opcodes de quête). `check_types.py` utilise `gcc -m32`, `sh-elf-objdump`,
`symbols/functions.csv` et, pour sa troisième partie, `build/decomp/*.c`.

**Intégration (agent principal).** `ApplyTypes.java` doit passer après `ApplyVtables.java` et
après les chantiers qui nomment les méthodes, car le typage de `this` se fonde sur les noms
`<Classe>_vNN`. Il doit passer avant `ExportDecomp.java`. Il est idempotent : un second passage
remplace les types en place, sans créer de doublon `*.conflict`.

## 1. Les structures

### 1.1 `commands.h` : générées depuis newserv, jamais recopiées à la main

**Premier choix, abandonné : recopier les structures à la main.** Il y a environ 200 handlers,
et `CommandFormats.hh` compte 7 146 lignes de C++ : templates (`<bool BE>`, encodages de texte),
héritage, unions anonymes, structures imbriquées, `parray<T, N>` et `pstring<Enc, N>`. Une copie
manuelle serait infalsifiable. Or newserv affirme la taille de chaque structure
(`__packed_ws__(Nom, 0xNN)`, `check_struct_size(Nom, 0xNN)`), et ce sont des `static_assert`
compilés : une source de vérité vérifiable.

**Méthode retenue.** `tools/newserv_structs.py` analyse le sous-ensemble de C++ utilisé par les
en-têtes de protocole de newserv. Il instancie les templates à travers leurs alias `using`,
calcule la taille compactée de chaque structure et la compare à la taille affirmée. Une
structure n'est émise **que si les deux tailles sont égales**. Les membres, constructeurs,
opérateurs et `static` sont ignorés. Les types inconnus (`std::`, `Episode3::`…) rendent la
structure inutilisable, et la raison est consignée.

Mises au point successives de l'analyseur, chacune après un échec mesuré :

| Symptôme | Cause | Correction |
|---|---|---|
| `FlagsArray` de taille 0, `QuestFlags` faux (4 tailles divergentes) | `parray<u8, (N >> 3)>` : le `>>` entre parenthèses était pris pour la fin du template, et la déclaration pour une fonction (`(` présent) | les parenthèses sont opaques dans `<…>` ; une déclaration n'est une fonction que si `(` est hors des arguments de template |
| `ItemData` rejeté (`be_uint16_t`) | vues big-endian alternatives dans une union | dans une union, les vues `be_*` sont ignorées ; hors union, un `be_*` garde sa taille et est annoté `// big-endian` (adresses IPv4 de `S_ReconnectT` et `PlayerLobbyDataDCGC`) |
| `Language`, `Difficulty` inconnus | `enum class X : uint8_t` | les énumérations à type sous-jacent sont reconnues |
| `S_JoinLobby…` rejeté (`LobbyDataT` inconnu) | `struct Entry` imbriquée dans un template utilise les paramètres du parent | une structure imbriquée hérite de l'environnement de l'instance englobante |

Résultat, sur les structures non templates de `CommandFormats.hh` qui portent une taille
(statistique imprimée par `gen_types.py`) : **476 conformes, 1 divergente, 42 non résolues**.
Les non résolues sont surtout Episode 3 (`Episode3::…`) ou dépendent de types `std::`. La
divergente est `C_UpdateChatShortcuts_BB_03ED` (BB seulement : son entrée
`SaveFileChatShortcutEntryT<…, UTF16, 0x50>` est mal dimensionnée par l'analyseur). Elle n'est
jamais émise, puisque seule une structure conforme peut l'être. Pour le DC v2,
`gen_types.py` émet **193 structures newserv vérifiées** (dépendances comprises : `ItemData`,
`VectorXYZF`, `GuildCardDC`, `PlayerInventory`…) et **21 paquets `Pkt_*`**, soit 214 types dans
`commands.h`. Aucune structure demandée n'a été rejetée.

### 1.2 Choix de la variante DC v2

Le nom des structures newserv porte leurs versions (`G_SendGuildCard_DC_6x06`,
`G_DropItem_PC_V3_BB_6x5F`). Règle de `gen_types.py` : une structure s'applique au DC v2 si
son nom n'a aucune étiquette de version, ou une étiquette parmi `DC`, `DCv2`, `V2`. Les
étiquettes `DCNTE`, `DC112000`, `DCv1`, `DCProtos`, `PC`, `GC`, `XB`, `BB`, `V3`, `Ep3`… excluent
la structure. Parmi les candidates, on préfère une étiquette DC explicite. Les variantes
big-endian (`…BE…`, `<true>`) sont refusées par l'analyseur.

Différences DC v2 / autres versions retenues (10 sous-commandes ont une variante DC explicite) :
`6x06` (GuildCardDC, 0x84 octets contre 0x94 sur GC), `6x0A`, `6x12`, `6x2B` (pas de
`equip_item` : 0x18 contre 0x1C), `6x5D`, `6x5F`, `6x6F` (`QuestFlags` V2_V3, 0x204), `6x70`
(`G_SyncPlayerDispAndInventory_DC_PC_6x70`), `6x75`, `6x7C`. Les 120 autres sous-commandes typées
utilisent le format commun à toutes les versions.

Deux choix ont été **corrigés d'après le code DC**, la règle de nommage donnant un mauvais
résultat :

- **6x60** (demande de drop) : newserv réserve le format 0x18 (`effective_area` en +0x14) à
  PC/V3/BB. La vérification des accès (§3.3) a montré que `sub6x60_handler` (8C19547C) lit
  +0x14. Le code teste `header.size == 5` (format 0x14) et, sinon, lit `effective_area`. Le DC v2
  accepte donc les deux formats, et le type retenu est `G_StandardDropItemRequest_PC_V3_BB_6x60`.
- **6x6B à 6x6E** : le handler reçoit l'en-tête `G_SyncGameStateHeader_6x6B_6x6C_6x6D_6x6E`
  suivi de données compressées BC0, pas la structure `*_Decompressed` que la règle choisissait.

11 sous-commandes n'ont aucun format DC v2 dans newserv (`6x34`, `6x62`, `6x64`, `6x65`, `6x7E`,
`6x8B`, `6x8C`, `6x8E`, `6x96`, `6x98`, `6x99`). Elles reçoivent l'en-tête commun de 4 octets
(`G_ParameterHeader`), sans rien inventer au-delà.

### 1.3 Commandes serveur : `cmd_XX_handler(TProtocol *this, Pkt *pkt)`

Le second paramètre pointe sur l'**en-tête DC de 4 octets** (`PSOCommandHeaderDCV3`), pas sur le
corps. Preuves : `cmd_64_handler` copie 0x80 octets de `Variations` depuis `pkt+4`, et
`cmd_01_handler` passe `pkt+0xC` (le texte après `SC_TextHeader`, 8 octets) à son callback.
D'où les types `Pkt_<Nom> = { PSOCommandHeaderDCV3 header; <Nom> body; }`. Pour les listes
(`07`, `08`, `1F`, `83`, `88`, `A2`, `A4`, `C0`, `C4`, `C5`), on a
`{ header; <Entrée> entries[1]; }`, et le nombre réel d'entrées est `header.flag`.

Le choix de la structure de chaque commande est une table commentée (`CMD_MAP` dans
`gen_types.py`), fondée sur les commentaires de newserv. 34 handlers ont un `Pkt_*` ; 21 gardent
l'en-tête seul (commandes « en-tête seul » comme `05` ou `1D`, texte libre comme `1A` ou `A3`,
`60`/`6C` qui portent des sous-commandes, `0E` sans variante DC dans newserv).

### 1.4 `objects.h` : classes du jeu, champ par champ

Chaque champ porte son décalage et sa source (`// source: …`) et une confiance. Les octets
inconnus sont des `_pad_XXXX` explicites. Une `// size` n'est écrite que si la taille totale est
établie.

| Structure | Taille | Champs nommés (source) |
|---|---|---|
| `TObject` | 0x1C | `name`, `flags`, `id`, `prev`, `next`, `up`, `down` (pso-gc), `vtable` +0x18 (doc 03) |
| `TObjPlayer` | **0xC7C** | `client_id` +0x20, `entity_flags` +0x34, `flags_e8`, `player_type` +0x308, `state_30a`, `flags_310`, `flags_350`, `lock_on` +0x3B8, `ply_item` +0xBC8 |
| `TPlyItem` | ouverte | `item_list` +0x1AC |
| `TItemList` | ouverte | `item` +0x20 |
| `TItem` | ouverte | `item_id` +0xE8 |
| `TItemObj` | ouverte | `item_id` +0xE8, `owner` +0x13C, `count_xor` +0x144 |
| `TLockOnCursor` / `TLockOnEntry` | 0x470 / 0xFC | 4 entrées en +0x40 : type, sous-type, masques, `target_id` +0xA4 |
| `TProtocol` / `TProtocolRecvHandlers` | ouverte / 0xB8 | table des 46 callbacks de réception en +0xB120 |

Deux résultats nouveaux, établis sur le code :

- **Taille de `TObjPlayer` = 0xC7C.** `8C01E790` et le spawner de NPC allouent 0xC7C octets
  (`FUN_8c122ac8(heap, 0xC7C)`) juste avant d'appeler `TObjPlayer_ctor`.
- **Callbacks de `TProtocol`.** Le constructeur pso-gc liste les callbacks de réception
  (`RECV_PACKET_HANDLERS`). Les 39 `cmd_XX_handler` du DC appellent chacun `*(this + off)` ; on
  extrait ces décalages du C exporté. Ils tombent tous sur l'ordre pso-gc à partir de la base
  0xB120, **à une exception près** : le slot GC `handle_D8_infoboard_packet` n'existe pas sur
  DC v2 (`C4` en +0xB19C, puis directement `A2` en +0xB1A0). Les 39 slots observés sont marqués
  `[certain]`. Les autres (`unused*`, `send_96_unused`, `handle_unused_login`) sont déduits de
  l'ordre, donc `[speculative]`.

Un choix de représentation : la taille de `TItem` est inconnue (« 0x140 octets » dans les notes,
mais `TItemObjMoonAtomizer` en fait 0x148). `TItemObj` ne contient donc pas un `TItem` : il est
décrit à plat, avec les mêmes décalages. `owner` (+0x13C) n'est attesté que pour
`TItemObjMoonAtomizer` ; il reste `[speculative]` pour les autres.

## 2. Les signatures (`symbols/signatures.csv`)

Sortie de `gen_types.py` :

```
signatures cmd     probable    55
signatures method  certain     3
signatures method  probable    12
signatures method  speculative 7
signatures qop     certain     361
signatures qop     probable    8
signatures sub6x   probable    146
signatures total: 592
```

### 2.1 Opcodes de quête : prototypes lus dans la table de dispatch

La table des opcodes est en **8C3235C8** : 0x200 paires `{décodeur, handler}`. Les entrées
0x000 à 0x0FF sont les opcodes d'un octet, 0x100 à 0x1FF les opcodes `F8xx`, et il n'y a pas de
`F9xx` sur DC v2. L'interpréteur (8C16C694) appelle le décodeur et ignore `r0` au retour : les
handlers sont donc `void`. Chaque décodeur (`qop_getargs_*`) lit ses arguments dans le flux du
script puis saute au handler. Son code, décompilé, donne le prototype :

| Décodeur | Arguments passés au handler |
|---|---|
| `unnamed` | aucun |
| `B`, `BB`, `L`, `LL`, `W`, `LB`, `BL`, `BW`, `BBW`, `BLW`, `WB_1` | `u8` par B (registre ou I8), `u32` par L, `u16` par W, dans l'ordre |
| `S`, `LS`, `BS`, `LLS` | idem, et `char *` vers une copie de la chaîne sur la pile |
| `WB` | `u16`, puis `u8 *` (liste de registres de longueur variable) |
| `BW_1` | `u8`, `u8` nombre, `u16 *` (liste d'étiquettes) |
| `W_1` | `u16` |

Les 369 handlers de la table sont signés. **Confrontation à newserv** (`QuestScript.cc`, variantes
DC v2) : les arguments concordent pour 361 handlers (`certain`) et diffèrent pour 8 (`probable`,
le code DC fait foi et la note cite l'attente de newserv) :
`0x0A leta` (décodeur BW, newserv BB), `0x66 npc_crp`, `0x69 p_hpstat`, `0x6A p_dead`,
`0x6D p_move` (LL contre BL), `0xDE`, `0xF801 set_chat_callback` (BS contre LS),
`0xF85C` (aucun argument contre L).

Cas particulier, **0xDE** (`qop_DE_item_detect_bank`). Son décodeur est `B`, qui laisse dans r5
la position de lecture du script. Le handler lit pourtant r5 (`8C16FF28 mov r5,r14`) et utilise
son octet bas comme numéro de registre résultat. newserv attend `{regs[6], W_REG}`. Le prototype
retenu est `(u8 a1, u32 script_pos)` : il décrit ce que fait le code, sans l'interpréter.

### 2.2 Méthodes

22 prototypes écrits à la main (`MANUAL_SIGNATURES`), avec source et confiance : méthodes de
`TPlyItem`, `TItemList`, `TItemObj`, `TObjPlayer`, `TLockOnCursor`, fonctions de résurrection.
La vérification des registres (§3.2) a corrigé 4 premiers jets :

- `TObjPlayer_ctor` prend **5 paramètres**, et non 4 comme le croyait Ghidra : l'appelant
  `8C01E790` remplit r4..r7 et empile un 5e mot (`mov.l r14,@-r15` … `add #4,r15`) ;
- `TObjPlayer_equip_item` et `TLockOnCursor_dtor` lisent r5 ; `TLockOnCursor_ctor` lit r5 et r6.

Les paramètres sans rôle établi sont nommés `argN` et restent `speculative`.

### 2.3 `this` des méthodes des classes typées

En plus du CSV, `ApplyTypes.java` type le premier paramètre des fonctions que
`ApplyVtables.java` a nommées `<Classe>_vNN`, `_dtor`, `_run_task`, `_render` ou
`_render_shadows`, quand la classe a une structure. Une classe d'items est rattachée à `TItem`
(ou à `TItemObj` pour `TItemObj*`) si sa vtable a au moins 42 slots et partage le slot 37 avec
`TItemWpnSaber`. C'est le cas de `TItemWpn*`, `TItemPro*`, `TItemMoney` et `TItemObj*`.
`TItemMag` partage 25 de ses slots. En revanche, `TItemLoad`, `TItemMagSub`, `TItemDrop` et
`TItemDisconnectCtrl` (vtables de 5 slots) ne sont pas des items et sont exclus.

**Impasse évitée.** Dans le projet, ces fonctions n'ont aucun paramètre enregistré : les
prototypes de l'analyse ne sont pas sauvegardés. Leur imposer `(T *this)` seul verrouillerait le
prototype et **masquerait** les vrais paramètres r5..r7. Le script déclare donc
`(T *this, ...)` (varargs) et laisse le type de retour indéfini : les autres registres restent
visibles (`in_r5`…).

## 3. Vérifications (`tools/check_types.py`)

Sortie actuelle :

```
[1] en-tetes: 224 structures/unions (commands.h 214, objects.h 10), 229 tailles et 842 offsets verifies, 0 erreurs, 0 avertissements gcc
    structures ouvertes (taille reelle inconnue, sans annotation): TPlyItem TItemList TItem TItemObj TProtocol
[2] signatures: 592 lignes, 0 erreurs
    cmd       55 signatures:   47 avec nb de parametres = registres lus,   8 avec plus de parametres que de registres lus
    method    22 signatures:   19 avec nb de parametres = registres lus,   3 avec plus de parametres que de registres lus
    qop      369 signatures:  315 avec nb de parametres = registres lus,  54 avec plus de parametres que de registres lus
    sub6x    146 signatures:  128 avec nb de parametres = registres lus,  18 avec plus de parametres que de registres lus
[3] acces cmd  : 25 handlers lisent des champs du pointeur de commande; 25 entierement dans la structure, 0 avec des lectures au-dela
[3] acces sub6x: 122 handlers lisent des champs du pointeur de commande; 122 entierement dans la structure, 0 avec des lectures au-dela
check_types: OK (0 erreurs)
```

1. **Tailles et offsets.** Le script compile les trois en-têtes avec `gcc -m32` (pointeurs de 4
   octets, comme sur SH-4) et compare chaque `// size 0xNN` et chaque `/* 0xNNNN */` à
   `sizeof`/`offsetof`. `commands.h` est en `#pragma pack(push, 1)`, comme newserv
   (`__attribute__((packed))`).
2. **Nombre de paramètres.** Pour chaque prototype, `sh-elf-objdump` balaie le code
   linéairement depuis l'entrée jusqu'au premier appel ou retour (slot de délai compris), et
   relève les registres r4..r7 lus avant d'être écrits. Déclarer moins de paramètres entiers que
   de registres lus est une **erreur**. Déclarer davantage est seulement compté : paramètre
   inutilisé, ou lu après un branchement que le balayage linéaire ne suit pas. C'est un minorant,
   pas une preuve. Le contrôle a révélé, entre autres, que Ghidra donnait 1 paramètre à
   `cmd_60_handler` alors que le code lit r5 (`mov r5,r4`).
3. **Accès aux champs** (informatif). Dans le C exporté avant typage (`build/decomp`), les
   lectures `*(T *)(param + 0xNN)` faites par chaque handler sur son pointeur de commande sont
   comparées à la taille de la structure choisie. C'est ce contrôle qui a trouvé l'erreur de
   format de 6x60 (§1.2). Exemple vérifié : `sub6x27_handler` lit +2 (`client_id`) et +4
   (`item_id`) de `G_UseItem_6x27` (8 octets).

`ApplyTypes.java` refait le contrôle des tailles dans Ghidra. Il compare chaque `// size` à la
longueur du type analysé, ce qui vérifie au passage que le parseur de Ghidra respecte
`#pragma pack` : **219 tailles conformes, 0 divergente**.

## 4. Application dans Ghidra (`ApplyTypes.java`)

Testé sur la copie privée `build/ghidra-us4`. Second passage (sortie identique au premier, sauf
le nettoyage) :

```
ApplyTypes: en-tetes analyses: 221 structures, 3 unions, 10 typedefs (gestionnaire du programme: 482 -> 482 types)
ApplyTypes: tailles annotees conformes dans Ghidra: 219, divergentes: 0
ApplyTypes: nom conserve npc_spawn_all (USER_DEFINED), csv: qop_7D_npc_crptalk
ApplyTypes: signatures: 592 appliquees, 0 noms renommes, 1 noms conserves (...), 0 sans fonction, 0 illisibles, 0 echecs
ApplyTypes: this type sur 97 methodes ({TItem=50, TItemList=1, TItemObj=9, TObjPlayer=31, TPlyItem=1, TProtocol=5}), ...
ApplyTypes: 689 appliques, 0 ignores (0 sans fonction, 0 illisibles, 0 echecs)
```

Au premier passage, les 97 méthodes n'avaient aucun prototype et ont été déclarées
`(T *this, ...)`. Le seul nom conservé est un conflit de sources sans contradiction :
`8C16DF98` s'appelle `npc_spawn_all` (session RE, `USER_DEFINED`) et c'est aussi le handler
de l'opcode `0x7D` (`npc_crptalk`, newserv). Le nom est gardé, la signature est appliquée.

Règles du contrat respectées : aucun nom `USER_DEFINED`/`IMPORTED` n'est changé ; un commentaire
de plateau `[provenance/confidence] note` est ajouté une seule fois ; la convention d'appel est
celle du compilateur par défaut. Sans elle, Ghidra affichait « Unknown calling convention — yet
parameter storage is locked ».

### Avant / après : `sub6x27_handler` (8C0241D0)

Avant (export `build/decomp/8C02xxxx.c`, sans types) :

```c
void sub6x27_handler(int param_1)
{
  ...
  uVar3 = (uint)*(ushort *)(param_1 + 2);
  ...
  if ((DAT_8c4732c8 == 0) && (*(ushort *)(param_1 + 2) == local_slot)) {
    bVar1 = true;
  }
  if ((((!bVar1) && (iVar4 != 0)) &&
      (iVar2 = TPlyItem_find_item_by_id(*(undefined4 *)(iVar4 + 0xbc8),*(undefined4 *)(param_1 + 4))
      , iVar2 != 0)) && (iVar2 = TItemList_get_item(iVar2), iVar2 != 0)) {
    (**(code **)(*(int *)(iVar2 + 0x18) + 0x78))(iVar4);
  }
  return;
}
```

Après `ApplyTypes` (copie `build/ghidra-us4`, mêmes options de décompilation que `ExportDecomp`) :

```c
/* [newserv/probable] newserv G_UseItem_6x27 (format commun) */
void sub6x27_handler(G_UseItem_6x27 *cmd)
{
  ...
  uVar1 = (cmd->header).client_id;
  ...
  if ((DAT_8c4732c8 == 0) && (uVar1 == local_slot)) {
    bVar2 = true;
  }
  if ((((!bVar2) && (iVar5 != 0)) &&
      (this = TPlyItem_find_item_by_id(*(TPlyItem **)(iVar5 + 0xbc8),cmd->item_id),
      this != (TItemList *)0x0)) && (pTVar3 = TItemList_get_item(this), pTVar3 != (TItem *)0x0)) {
    (*(pTVar3->obj).vtable[0x1e])(iVar5);
  }
  return;
}
```

Autres exemples obtenus : `cmd_1A_handler(TProtocol *this, PSOCommandHeaderDCV3 *pkt)` appelle
désormais `(this->recv).handle_1A_D5_recv_text`, et `cmd_64_handler` copie `&pkt->body`.

Le joueur (`iVar5`) reste un `int`, parce que la variable globale `player_array` (8C42D92C,
12 entrées) n'est pas typée. Le contrat de la phase 2 ne prévoit aucun fichier pour typer des
variables globales. C'est la prochaine étape la plus rentable : `player_array` en
`TObjPlayer *[12]` donnerait directement `p->ply_item`.

## 5. Limites et impasses

- **`tools/ghidra/DecompileAt.java` (donc `decomp.sh`) ne passe pas de `DecompileOptions`**, à
  la différence d'`ExportDecomp.java`. Les constantes des pools littéraux en lecture seule n'y
  sont pas repliées (`PTR_FUN_…`, `DAT_8c024244` au lieu de `0xffff`), et ses sorties paraissent
  plus mauvaises que l'export. Le « après » ci-dessus a été produit avec une copie de ce script
  qui passe les options par défaut. La correction (une ligne) est laissée à l'agent principal :
  le fichier n'appartient pas à ce chantier.
- **Catégories Ghidra.** Les déclarations anticipées (`typedef struct TObject TObject;`) créent
  la structure dans la catégorie du fichier où elles apparaissent. Placées au départ dans
  `base.h`, elles rangeaient les classes dans `/base.h`. Elles sont maintenant en tête
  d'`objects.h`, et le script supprime l'ancienne copie d'un type déplacé.
- **Les tailles des structures « ouvertes »** (`TPlyItem`, `TItemList`, `TItem`, `TItemObj`,
  `TProtocol`) sont inconnues. Ghidra les arrête au dernier champ connu, et un accès au-delà
  reste un décalage brut.
- **Les paquets en liste** utilisent `entries[1]` : un indice supérieur à 0 est hors bornes pour
  Ghidra, mais il s'affiche correctement.
- **Seule la taille des types est vérifiée** : le sens de chaque champ vient de newserv ou des
  notes. Les champs `[speculative]` d'`objects.h` (`flags_e8`, `state_30a`, `flags_310`,
  `owner`) restent à confirmer sur un dump.
- **Le contrôle des registres est un minorant** (balayage linéaire, sans suivre les
  branchements). Il ne voit ni les paramètres flottants (fr4…) ni les paramètres passés sur la
  pile au-delà de r7.
- **`player_array`, `local_slot`** et les autres globales ne sont pas typés (voir ci-dessus).
