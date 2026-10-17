# 48 — Pointeurs typés, suite : structures du SDK (phase 11, US3)

_Rédigé le 2026-10-17. Tâche T005 de `specs/010-types-classes-reading/tasks.md`, objectif SC-003._

La phase 8 ([34](34-typed-pointers.md)) avait laissé 2 427 paramètres pointeurs `void *` dans
`symbols/signatures.csv`. Deux freins principaux :

- 524 de ces paramètres sont dans le SDK, faute de structures ;
- dans le jeu, le type d'origine manquait (objets locaux, champs non scalaires, rappels).

Ce chantier reconstruit les structures du SDK, ajoute de nouvelles origines de types, et complète
les prototypes des preuves.

| Paramètres pointeurs de `signatures.csv` | void * avant | typés avant | void * après | typés après |
|---|---:|---:|---:|---:|
| jeu (hors `8C34D000–8C420000`) | 1 903 | 5 127 | 1 806 | 5 210 (+83) |
| SDK | 524 | 35 | 407 | 483 (+448) |
| **total** | 2 427 | 5 162 | 2 213 | **5 693 (+531)** |

« Avant » désigne HEAD c2cb086. « Après » désigne le dépôt principal, régénéré avec les autres
chantiers non intégrés. Le nombre de signatures passe de 7 397 à 7 757 (+360 fonctions du SDK
signées d'après les en-têtes). L'objectif SC-003 (≥ 400) est atteint. L'échantillon donne 19/20
(§6).

Sur la mesure du jeu :

- elle est **sous-estimée**. US1 a renommé 97 vtables de `classes.h` (commit c9e942d).
  `classes.h` n'est pas encore régénéré : ces classes ne sont pas utilisables pendant ce passage
  (docs/34 §2.4). Une vingtaine de paramètres `vt…` reviennent donc à `void *` jusqu'au passage
  suivant ;
- dans une copie propre de HEAD 9d6bd1d, où cet effet n'existait pas, le gain mesuré était de +566.

## 1. Fichiers

| Fichier | Rôle |
|---|---|
| `symbols/types/sdk.h` | **nouveau** : 50 structures du SDK, champ par champ, chaque champ avec sa source et sa confiance |
| `symbols/sdk-prototypes.csv` | **nouveau, versionné** : 576 prototypes de fonctions du SDK d'après les en-têtes Katana R10.1 (faits d'API seulement : nom, types ramenés au vocabulaire de `symbols/types`, en-tête d'origine) |
| `tools/signatures/katana_headers.py` | **nouveau** : `--refresh` lit les en-têtes (`KATANA_INCLUDE`, ou `../misc/katana-sdk-r10.1-include/Include` par défaut) et réécrit le CSV ; sans `--refresh`, le pipeline lit **uniquement** le CSV |
| `tools/signatures/sdk_api.py` | **nouveau** : table de l'API (Ninja, familles de poignées CRI / Middleware / pilote son / TCP), démangleur cfront |
| `tools/signatures/synth.py` | `header_prototypes()` : prototype de l'en-tête pour une fonction du SDK sans prototype, si l'arité concorde avec le flot |
| `tools/signatures/pointers.py` | graines (API, noms décorés, en-têtes), `proof_rows()`, `rb` monotone, règle du `this` virtuel |
| `tools/signatures/emit.py` | pas de note « concordent » sur une ligne recopiée d'une preuve |
| `tools/check_types.py`, `tools/ghidra/ApplyTypes.java` | changement minimal : `sdk.h` est ajouté aux en-têtes, après `globals.h` |
| `symbols/analysis-signatures.csv`, `symbols/signatures.csv` | régénérés |

La reconstruction ne dépend plus de `../misc`. `KATANA_INCLUDE=/inexistant python3
tools/infer_signatures.py --check` donne « identique ».

## 2. Sources des types

### 2.1 Structures du SDK (`sdk.h`)

Les en-têtes du Katana SDK R10.1 ont été trouvés par US5 ([50](50-toolchain-search.md) §4), hors
dépôt. Ils servent de **référence** : aucun fichier n'est copié. Chaque structure est réécrite
champ par champ, puis vérifiée contre l'usage dans l'image :

- **API Katana R10.1, vérifiée par l'usage** :
  - Ninja : `NjsMatrix`, `NjsPoint3`, `NjsPoint2`, `NjsSphere`, `NjsBox`, `NjsCamera` (0x40),
    `NjsMotion`, `NjsCnkModel`, `NjsCnkObject` (0x34), `NjsCAction`, `NjsTexAnim`, `NjsSprite`,
    `NjsQuadTexture`, `NjsQuadTextureEx`, `NjsTextureVtx`, `NjsPoint2Col`, `NjsPoint3Col`,
    `NjsTexPalette`, `NjsDirectHead` ;
  - Shinobi : `GdfsHandle` (0x54), `SysRtcDate`, `BusBackupFileHeader` (0x60), `SysFbrInfo` ;
  - pilote son et CRI : `SdsMemblk`, `SjChunk`, `LscObj`, `AdxTalk`.

  Exemple de vérification : pour `GDFS_HANDLE`, l'image lit `fad` +8, `fsize` +0xC, `fsctsize`
  +0x10 et `used` +0x4C (`mov.w`), comme dans `sg_gd.h`.
- **Usage seul** (poignées absentes des en-têtes, ou déclarées `void *`) : `AdxbObj`,
  `AdxsjdObj`, `AdxstmObj`, `AdxfObj`, `AdxpdObj`, `SjrbfObj`, `SjmemObj`, `MwRnaObj`,
  `MwRnv2Obj`, `MwSbObj`, `MwSndBufObj`, `MwSfdObj`, `SfmpvfObj`, `SfhdsObj`, `SdShotObj`,
  `SdPstmObj`, `SdMidiObj`, `TcpTcb`. Le nom est forgé d'après le préfixe des fonctions, et le
  commentaire le dit. Les champs `f_XXXX` sont les mots lus ou écrits par la famille. Leur taille
  n'est pas établie (`open-ended`).
- **Noms décorés** de `modem.lib` : `SCC_PC`, `CommonMemoryInformation`, `Mcr`, `SCC_Status`,
  `PacingOutQ` (noms de la source).

Désaccords entre R10.1 et l'image : l'usage l'emporte, et le commentaire de la structure le dit.

- `ADX_FS` : R10.1 place `fad` en +0xC et `fnsct` en +0x10. Or `ADXF_GetFsizeSct` lit +0xC et
  `ADXF_GetFsizeByte` lit +0x10. Les noms ne sont donc pas repris (`AdxfObj`).
- `ADX_TALK` : la disposition concorde jusqu'à `rsv2` (+0x9A) : `outvol` +0x40, `ercode` +0x60,
  `autorcvr` +0x6D, `lsc` +0x94. Mais `ADXT_GetTime` lit et écrit deux mots de plus, en +0x9C et
  +0xA0 : la bibliothèque liée est plus récente.
- `SDSHOT`, `SDPSTM`, `SDMIDI` : R10.1 les déclare comme façades opaques (`SDHANDLE *`, avec
  `SDS_PORT_REF = {Void *m_Ref}`). Le code lit pourtant un octet en +0. La structure interne est
  reconstruite d'après l'usage.

### 2.2 Graines : types déclarés d'un paramètre

`pointers.py` prend comme type entrant d'un paramètre (comme le `this` d'une méthode) :

1. la **table de l'API** (`sdk_api.py`) : prototypes Ninja et familles de poignées. Le paramètre
   est r4, sauf mention : `SJRBF_PutChunk` r6 `SjChunk`, `ADXT_GetTime` r5/r6 `s32` ;
2. les **noms décorés**, partout dans l'image (`sdk_api.mangled_seeds`, docs/45 P4.20) ;
3. les **prototypes des en-têtes** (`sdk-prototypes.csv`), pour les fonctions du SDK.

Chaque graine reste soumise à la règle (c) de [34](34-typed-pointers.md) : chaque accès doit
tomber sur un champ de même largeur et de même genre. Elle se propage ensuite par (a) aux appelés
et par (b) aux appelants. Exemples : `draw_object_easy_in_lobby` reçoit `NjsCnkObject *` parce
qu'il passe r4 à `njCnkEasyDrawObject` ; les fonctions de quads de fenêtre reçoivent
`NjsQuadTexture *` (§4).

### 2.3 Nouvelles signatures du SDK

Une fonction du SDK sans prototype, dont le nom (lu dans `sdk-matches.csv`) a un prototype dans
les en-têtes, reçoit ce prototype à une condition : l'appelé ne lit pas plus de registres entiers,
de registres flottants ni de mots de pile qu'il n'en déclare. C'est la même garde que pour les
déclarations des preuves ([43](43-proof-feedback.md)). Les pointeurs vers une structure de
`sdk.h` sont d'abord écrits `void *`, puis typés par la graine si (c) passe. 374 prototypes sont
lus ; 360 restent après fusion avec les autres sources.

### 2.4 Prototypes des preuves complétés

`gen_types.py` donne la priorité aux preuves (FR-003). Il garde le type pointeur de la signature
existante, mais écrit `void *` quand le type de la preuve est inconnu de `symbols/types`
(`void *`, `Vec3f *`…). 958 de ces `void *` n'avaient aucun prototype inféré, en général parce que
le paramètre était seulement passé plus loin (« opaque »).

`proof_rows()` reprend ces fonctions. Leurs paramètres sont déjà des nœuds internes du graphe :
quand l'un d'eux est résolu, une ligne `analysis` est ajoutée, avec l'arité et les types scalaires
de la preuve et les pointeurs typés. `gen_types` garde ensuite ces pointeurs sous la preuve. Cela
donne 95 prototypes et 117 pointeurs (`TTecBarta_ctor2(…, TObjPlayer *)`, `TObjDFDemo1_create
(TBoss4DarkFalz *)`, `TWindowQuantity_set_from_item(…, TItem *)`…).

Seules les lignes `def` non triviales sont reprises, ainsi que les `decl` que `gen_types`
accepterait seules (hors du SDK, arité vérifiée).

### 2.5 Répartition des 571 positions nouvellement typées

| Source | jeu | SDK |
|---|---:|---:|
| nouvelles signatures d'après les en-têtes | | 205 |
| familles de poignées | | 122 |
| table de l'API (Ninja…) | | 71 |
| noms décorés | | 35 |
| graines des en-têtes sur des signatures existantes | | 4 |
| prototypes de preuves complétés | 103 | |
| propagation (a)/(b) | 20 | 11 |

Les types les plus fréquents :

| Type | Positions |
|---|---:|
| `AdxTalk *` | 44 |
| `TObjPlayer *` | 43 |
| `NjsCnkObject *` | 36 |
| `NjsMotion *` | 31 |
| `s32 *` | 24 |
| `NjsMatrix *` | 20 |
| `f32 *` | 19 |
| `u32 *` | 19 |
| `SdPstmObj *` | 18 |

Le total brut (571) dépasse le gain net (+531). L'écart vient des pertes décrites au §3.

## 3. Changements de comportement de `pointers.py`

- **`rb` monotone.** Une fois les allocateurs du SDK signés, la boucle (a)/(b) ne convergeait plus
  (40 rondes) et oscillait avec une période de 2 sur les retours de `malloc9`,
  `THeap_operator_new` et `gstream_load_file_alloc_named`. Un nœud entré dans `rb` n'en sort plus.
  La boucle converge maintenant en 3 rondes, et `--check` donne une sortie identique.
- **Pas d'extension aux objets locaux construits par un constructeur sans prototype.** Elle a été
  essayée puis retirée : elle n'apportait aucun paramètre et entretenait l'oscillation.
- **`this` d'une méthode virtuelle.** r4 d'une fonction rangée dans une vtable ne reçoit plus un
  type qui n'est pas une classe. Cas trouvé à l'échantillon : `vt8C275348::v06` (8C114E1C) passe
  `this` tel quel à `njSetConstantMaterial`, ce qui typait `NjsArgb *` le `this` de quatre
  méthodes. L'objet commence sans doute par une couleur ARGB, mais c'est un `this`.
- **Pertes voulues.** Huit `THeapNode *` reviennent à `void *` (`load_prs_file`,
  `text_label_init`, `node_point_table_fill_rec`…). Leur type venait du retour de `malloc9`, un
  allocateur générique. Ce retour est maintenant en conflit avec les types exigés par l'API, et le
  typage de la phase 8 était donc douteux.

## 4. Effet sur le C exporté (`build/ghidra-p11-4`)

Application faite sur la copie de travail : `ApplyTypes.java` puis `ApplyGlobals.java`. Résultats :
« 1414 structures, 3 unions », « tailles annotées conformes 1262, divergentes 0 », « signatures :
7757 appliquées, 0 illisibles, 0 échecs ». Les fonctions ont été relues par `DecompileAt` avant
et après.

**mwRnv2SetWndPos** (8C363150, famille `MwRnv2Obj`) :

```c
/* avant */
void mwRnv2SetWndPos(void *arg1,f32 arg2,f32 arg3) {
  *(f32 *)((int)arg1 + 0x44) = arg2;
  *(f32 *)((int)arg1 + 0x48) = arg3;
  r11_libsg_mwa64_a__mwRnv2WndToSrf(arg1);
  r11_libsg_mwa64_a__mwRnv2SrfToVtexAll(*(undefined4 *)((int)arg1 + 0x98),*(undefined4 *)((int)arg1 + 0x94),
             *(undefined4 *)((int)arg1 + 0xa0),*(undefined4 *)((int)arg1 + 0x9c));
/* apres */
void mwRnv2SetWndPos(MwRnv2Obj *arg1,f32 arg2,f32 arg3) {
  arg1->f_0044 = arg2;
  arg1->f_0048 = arg3;
  r11_libsg_mwa64_a__mwRnv2WndToSrf(arg1);
  r11_libsg_mwa64_a__mwRnv2SrfToVtexAll(arg1->f_0098,arg1->f_0094,arg1->f_00A0,arg1->f_009C);
```

**TWindowBase_draw_texture_8C0DBB64** (jeu, typé par (a) et (b) jusqu'à `njDrawQuadTexture`) :

```c
/* avant */
  pfVar3 = (float *)((int)arg2 + 8);
  *(f32 *)arg2 = this->rect_x;
  *pfVar3 = this->rect_x + 32.0;
  *(undefined4 *)((int)arg2 + 0x10) = 0;
  *(undefined4 *)((int)arg2 + 0x18) = 0x3e000000;
/* apres */
  pfVar3 = &arg2->x2;
  arg2->x1 = this->rect_x;
  *pfVar3 = this->rect_x + 32.0;
  arg2->u1 = 0.0;
  arg2->u2 = 0.125;
```

La constante `0x3e000000` redevient `0.125`, parce que le champ est désormais un `f32`.

**draw_object_easy_in_lobby** (8C02A998, règle (b)) : `void draw_object_easy_in_lobby(void
*arg1)` devient `void draw_object_easy_in_lobby(NjsCnkObject *arg1)`. Ses appelants voient le
type de l'objet Ninja qu'ils passent.

Note : sur une copie déjà appliquée, la note de plaque s'ajoute sous l'ancienne (même remarque
que dans [34] §4). Une reconstruction complète n'en écrit qu'une.

## 5. Impasses

- **Variadiques** : hors périmètre (docs/45 P2.2). Deux prototypes d'en-tête sont écartés.
- **Accès hors de la taille de la structure** : `njUserClipping` lit deux `NJS_POINT2` (16 octets)
  et `njDrawPolygon` lit plusieurs `NJS_POLYGON_VTX`. Ce sont des tableaux, que la règle (c)
  refuse pour un pointeur sur un seul élément : ils restent `void *`.
- **Façades opaques** des poignées (`SYG2DMA`, `SDSHOT`…) : on ne reprend que la position de la
  poignée. Le contenu vient de l'usage et ses champs restent `f_XXXX`.
- **`ADX_FS` décalé, `ADX_TALK` allongé** : les en-têtes datent de mai 2000, les bibliothèques
  liées sont plus récentes (docs/50). Toute structure tirée de R10.1 doit être revérifiée
  contre l'usage.
- **Retours** : les retours des prototypes d'en-tête sont typés directement, sans règle (c).
  Exemples : `gdFsOpen` rend un `GdfsHandle *`, `pdGetPeripheral` un `PdsPeripheral *`.
- **Classes renommées par US1** : 97 vtables sont inutilisables pendant ce passage (docs/34 §2.4).
  Le passage suivant, avec un `classes.h` régénéré, les retypera.
- **Signatures complètes d'après les noms décorés** : 119 fonctions sans signature ont des
  pointeurs dans leur nom décoré, dont le runtime d'exceptions de Metrowerks (`ThrowContext`,
  `ExceptionInfo`, non reconstruits). Ce n'est pas fait : le retour n'est pas codé dans le nom.
- **Typage par la seule forme** : toujours exclu ([34] §6). Un paramètre de sortie
  « `Get…` écrit un mot » n'est typé que si l'en-tête ou la table le déclare.

## 6. Auto-contrôle

On tire 20 positions nouvellement typées (graine 2026) parmi les 575 du tirage, puis on relit
chaque note, le prototype de l'en-tête et le désassemblage. **19/20 sont justes.** L'erreur était
`vt8C2834DC_v06(NjsArgb * this)`, un `this` typé par un sous-objet. Elle est corrigée par la règle
du §3 : il n'y a plus aucun `NjsArgb * this`.

Les 19 positions justes :

| Fonction | Position | Type | Source |
|---|---|---|---|
| `TObjDFEnding_create` | 1 | `TBoss4DarkFalz *` | (a) |
| `SFHDS_GetColType` | 1 | `SfhdsObj *` | famille, +0x4C..+0xC0 |
| `njCameraMotionOld` | 2 | `NjsMotion *` | en-tête, +0..+0xA |
| `njCnkDirectTexture` | 1 | `s16 *` | `ninjadir.h` |
| `TObjDFDemo1_create` | 1 | `TBoss4DarkFalz *` | |
| `ADXT_GetFmtBps` | 1 | `AdxTalk *` | +1, +4 |
| `_dp_get_modulation_type__FPUlPUcT2` | 2 | `u8 *` | lecture d'un octet |
| `njCnkEasyDrawModel` | 1 | `NjsCnkModel *` | |
| `_LeToBeCopyUINT32__FPUcT1` | 2 | `u8 *` | |
| `njCnkSimpleDrawShapeMotionOld` | 3 | `NjsMotion *` | |
| `njCnkMotionTranslate` | 2 | `NjsCnkObject *` | |
| `ADXT_SetFx` | 1 | `AdxTalk *` | `rna` +0xC |
| `player_add_stat_dfp` | 1 | `TObjPlayer *` | (b) vers `get_player_max_stats` |
| `psoLoadTexture` | 1 | `NjsTexList *` | |
| `TObjDFDemo4_create` | 2 | `f32 *` | position passée par adresse |
| `mwSbClosePort` | 1 | `MwSbObj *` | |
| `njGetCnkMotionTranslate` | 1 | `f32 *` | `Float *pos` |
| `load_texture_prs_pvm_large` | 2 | `NjsTexList *` | |
| `SJ_SplitChunk` | 1 | `SjChunk *` | |

## 7. Régénérer

```bash
python3 tools/signatures/katana_headers.py --refresh   # seulement si les en-tetes changent (hors depot)
python3 tools/infer_signatures.py                      # ~135 s ; lit symbols/sdk-prototypes.csv
python3 tools/infer_signatures.py --check              # identique, avec ou sans ../misc
python3 tools/gen_types.py && python3 tools/gen_types.py --check && python3 tools/check_types.py
```

`proof_signatures --check` : identique dans la copie propre de HEAD. Dans le dépôt principal, il
diffère à cause des sources `tests/mwshc` modifiées par d'autres chantiers, pas par celui-ci.
