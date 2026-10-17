# 56 — Retour des preuves (2) et SDK récent (phase 12, US5)

_2026-10-18. Chantier US5 de `specs/011-units-fields-feedback/` (SC-005, research R5)._

Ce document fait suite à [43](43-proof-feedback.md). Il inventorie les contradictions nouvelles
entre les preuves et les symboles, relevées dans [48](48-typed-pointers-2.md),
[49](49-slots-units.md) et [50](50-toolchain-search.md). [47](47-analysis-names-6.md) n'en cite
aucune. Règle (FR-003) : une preuve à l'octet prime sur toute autre source. Aucune sortie n'est
éditée à la main : chaque correction passe par un générateur ou par un fichier d'entrée versionné.
La seconde partie affine `sdk.h` et `sdk-prototypes.csv` d'après des en-têtes plus récents.

## Résultat

| Mesure | Valeur |
|---|---:|
| Contradictions inventoriées (docs 48, 49, 50, plus 3 signalements du lecteur L) | 26 |
| … corrigées en phase 12 dans un générateur (C) | 14 |
| … déjà corrigées par un générateur, vérifiées ce jour (D) | 6 |
| … proposées (noms, `build/p12-us5/analysis-name-fixes.csv` ; borne d'îlot) (P) | 3 |
| … transmises à un autre chantier (T) | 1 |
| … écartées avec raison (E) | 2 |
| Part corrigée dans un générateur, sur les 24 contradictions de symboles | **20 / 24 = 83 %** ; **23 / 24 = 96 %** une fois les propositions appliquées |
| Contradictions de même nature trouvées en plus (corrigées par les mêmes règles) | 22 (8 débuts, 12 `this`, 2 signes) |
| Débuts de fonctions ajoutés à `function-bounds.csv` | 123 (15 prouvés, 90 pointeurs de membres, 18 table de séquences) |
| Signatures sans `this` non lu | 11 |
| Signatures `u16` rétablies (déclaration d'une preuve contre l'appelé) | 3 |
| Prototypes du SDK (`sdk-prototypes.csv`) | 576 → **584** (R11b 546, SEGA Library 2.20 38) |
| Structures de `sdk.h` corrigées d'après R11b | 2 (`AdxfObj` = `ADX_FS`, `AdxTalk` = `ADX_TALK`) |
| Patterns versés dans [45](45-codegen-patterns.md) | P2.9 (`this` non lu, essai), P2.4 (signe d'une déclaration) |

Les 24 « contradictions de symboles » excluent les deux lignes écartées (49-6 et 48-3), qui ne
contredisent aucun symbole.

## 1. Débuts de fonctions prouvés (`tools/function_bounds.py`)

**Cause.** La règle `proof` existe depuis la phase 10 ([43] §4). Mais `tools/rebuild.sh` ne lance
que `function_bounds.py --check`, qui vérifie les lignes existantes sans en ajouter. Les preuves de
la phase 11 n'ont donc jamais été reportées.

**Correction.**

- `python3 tools/function_bounds.py` a été relancé : 15 lignes `proof` nouvelles. Ce sont les 7
  de [49] (8C04C600, 8C081AD8, 8C1A47A4, 8C1A47B8, 8C1E6748, 8C1E6784, et 8C2572E8 en `split`
  de 8C2572D0), plus 8 autres que [49] n'avait pas vues (8C18702C de
  `str_TSetEvtScriptCore.cpp`, et 8C187CAC, 8C187CC0, 8C187DC4, 8C187DC8, 8C187DD4, 8C187DE0,
  8C187DEC de `TSetEvtDestroy.cpp`).
- `--check` vérifie maintenant aussi la **complétude** : chaque `// @addr` d'une preuve doit être
  soit une fonction de `functions.csv`, soit une ligne du CSV. Sinon, c'est une erreur, et le
  message dit de lancer `tools/function_bounds.py`. Sur l'ancien CSV, le contrôle signale les
  15 manques ; sur le nouveau, 0.

**À faire par l'agent principal.** Relancer `python3 tools/function_bounds.py` après l'intégration
des preuves de l'US1. Sinon, `rebuild.sh` s'arrêtera sur `--check`, et c'est voulu.

## 1 bis. Signalements du lecteur L (`build/p12-us3/notes.md`)

**L-1. Table d'états de `TObjEnePanBARA` (8C3226A0).** Ses 14 entrées `LAB_` (8C15F1A4, 8C15F3D0,
8C15FB4C, 8C15FB74, 8C15FE60, 8C15FE94, 8C160290, 8C1604B0, 8C1604D4, 8C1604D8, 8C160D04,
8C161200, 8C161544, 8C161694) ne sont pas des fonctions. La table est une suite de pointeurs de
membres `{0, -1, fonction}` ([45] P4.15, P4.23), lus par `__ptmf_scall`. Nouvelle règle `ptmf` de
`function_bounds.py` : toute cible dans `game_text` d'un triplet `{0, 0xFFFFFFFF, f}` rangé après
`game_text`, alignée sur 4 et placée juste après une fin de fonction, est un début (`create`,
`certain`). Le balayage trouve 748 triplets et 416 cibles, dont **90** n'étaient pas des débuts :
les 14 de PanBARA, et aussi 8C082D28…, 8C0F9308…, 8C11BF68…, 8C1B2408… (tables d'états de
Dark Falz, etc.). Aucune ne tombe dans le corps d'une fonction. `--check` vérifie que la cible
est toujours celle d'un triplet et qu'elle suit une fin de fonction.

**L-2. Deux aiguillages cachés dans les pools 8C25B960..8C25BA34.** Ce sont deux fonctions,
8C25B9A8 et 8C25B9F0. Chacune lit la séquence (8C01C25C), puis appelle la variante hors ligne
(8C1595E8 / 8C1595F4) ou serveur et client (8C207FFC, 8C2089D4, 8C2092AC / 8C2092B8, 8C2089E0,
8C208084). Aucun code ne les appelle. Leur seule référence est la table des séquences de
comptoir 8C3176C0 : 7 fiches de 0x14 octets `{nom, f1..f4}` (« WEAPON STORE », « MEDICAL
CENTER », « GEAR STORE », « ITEM STORE », « HUNTER GUILD », « CHECK ROOM », « JUDGMENT »). Les
deux aiguillages sont les `f1`/`f2` de « HUNTER GUILD ». Nouvelle règle (`SEQ_TABLES`, le nom doit
être une chaîne ASCII) : **18** débuts. Les 16 autres sont des `f1`/`f2`/`f4` des autres
comptoirs (8C106410, 8C10B3E0…), eux aussi absents.

**L-3. Îlot `access_ppp_tcp` (8C1F3262–8C206350).**

- **Début.** 8C1F30F8, 8C1F3168 et 8C1F31C8 sont du code SHC ([45] P1.1). On y trouve des `bsr`
  (8C1F31DA → 8C1F330C). 8C1F30F8 et 8C1F3262 indexent la même table 8C500AA0 avec un pas de 28
  octets. Elles sont référencées côte à côte (8C1F9920, 8C1F992C). L'îlot commence donc à
  **8C1F30F8**. `translation-units.csv` en fait aujourd'hui `gap_8C1F30F8` et `unit_8C1F3168`.
- **Contenu.** L'îlot contient aussi les entrées du dictionnaire de conversion kana-kanji. Elles
  vont de 8C1F5820 à 8C1F5AF6 : de petites fonctions SHC à pointeur de cadre (`mov r15,r14`), qui
  passent un code (15…) et deux arguments à 8C1F5C28. Elles sont appelées par les `ime_*`
  (8C1E1CF8, 8C1E25C8, 8C1E38AC, 8C1E3DEC). Hypothèse : bibliothèque `ntDic` (« ntDic Ver 1.05
  Build:Jun 27 2001 », chaîne 8C337E61), sans preuve de lien.
- **Statut : P.** La borne et le libellé viennent de `symbols/source-layout.csv`, hors de ce
  chantier. Proposition à appliquer par l'agent principal : `range:8C1F30F8-8C206350`, libellé
  « îlot SHC : pile PPP/TCP d'ACCESS et dictionnaire de conversion kana-kanji (8C1F5820..,
  appelé par ime_*), y compris ses fonctions signées SDK ».

**Piste (non appliquée).** Un balayage plus large prend tous les mots de données qui pointent dans
`game_text`. Il trouve **424** autres cibles qui ne sont pas des débuts. 410 suivent une fin de
fonction ; ce sont des rappels rangés dans des tables (8C2F7FE4…, 8C2FA4A0…, 8C313C28…). La
liste est dans `build/p12-us5/data-pointer-starts.csv`. Cette règle n'est pas activée : elle
toucherait les bornes de nombreuses unités, et le point fixe de la phase (SC-006) passe avant.
C'est à décider par l'agent principal.

## 2. `this` non lu (`tools/proof_signatures.py`, `tools/gen_types.py`)

**Cas de [49] n° 5.** `local_player_get_meseta` (8C1BD5A4) est une fonction libre dans
`functions.csv`. La preuve `TWindowMeseta.cpp` l'écrit comme une méthode dont le `this` n'est pas
lu. `proof_signatures.py` comptait ce `this` comme lu (« `this` est lu sauf si le corps est vide »).
`signatures.csv` affirmait donc `u32 local_player_get_meseta(TWindowMeseta * this)` avec la
confiance `certain`.

**Essai** (nouveau dans [45] P2.9). La même source, écrite `extern "C" unsigned long
local_player_get_meseta(void)`, donne aussi MATCH (mars, `-O4`). Le code de l'appelant ne
départage pas non plus : `mov r4,r14` à 8C1BD508 laisse `this` dans r4 avant l'appel.

**Règles.**

- `proof_signatures.py` : `this` est lu si le corps nomme `this` ou un membre de la classe ou de
  ses bases. Les membres sont les déclarateurs du corps de la classe, corps inline exclus. Un nom
  placé après `->` ou `.` appartient à un autre objet. Si le corps d'une classe est introuvable,
  `this` est compté comme lu (prudence). La note reçoit `this-non-lu` si trois conditions sont
  réunies : la méthode n'est pas virtuelle, elle n'est pas l'implémentation d'un slot de
  `vtables.csv`, et son corps n'est pas trivial.
- `gen_types.py` : pour une ligne `def` marquée `this-non-lu` dont `this` est le seul paramètre,
  `this` est retiré si aucune signature newserv ou manuelle n'existe. La signature devient
  `(void)`, avec la note « methode dont this n est pas lu: forme libre (docs/45 P2.9) ».
- Un `this` non lu suivi d'autres paramètres reste en place, car il fixe les registres
  (`TObject_log`, `f32_clamp_inplace`, `TObjCMCheck_records_equal`, `fukidasi_get_default_size`).

Fonctions concernées (11) : 8C0C7AA0, 8C0C7AC4 (`TObjEneDD_ST_draw*`, voir [49] n° 6), 8C1BD5A4,
8C2217FC, 8C22181C, 8C269A08, 8C26A890, 8C26AC1C, 8C26AC78, 8C26BFA8, 8C26BFD4. Pour chacune, le
désassemblage montre que r4 est écrit avant toute lecture.

## 3. Signe d'un paramètre déclaré par une preuve (`tools/gen_types.py`)

**Cas.** Le §9 cas 6 de [45] est levé par le plug-in de juin dans `TTecJelin.cpp`, qui déclare
`get_entity_by_id(unsigned short id)` ([50] §6.5). `signatures.csv` donnait pourtant
`get_entity_by_id(s16 id)`. La raison : la ligne `decl` vient de `TItemEffFlame.cpp`, où l'on lit
`short id`, et elle remplaçait le `u16` de l'analyse. Or l'appelé fait `extu.w r12,r4` à
8C0540EC : le paramètre est `u16`.

**Règle.** Une déclaration ne prouve que les arguments posés par l'appelant. Le signe d'un
argument étroit ne se voit qu'à une extension chez l'appelant, qui n'a lieu que pour élargir
([45] P2.4). Pour une ligne `decl`, le type étroit lu par l'analyse dans l'appelé l'emporte donc
sur le type étroit déclaré.

Trois signatures sont rétablies : `get_entity_by_id` et `get_hittable_entity_by_id` (8C054510,
qui relaie r4 sans extension) passent de `s16` à `u16`, de même que `player_send_teleport`
(8C02A438). `TParticleCtrl_set_owner_id` était déjà en `u16`.

## 4. En-têtes récents du SDK

### 4.1 Versions des bibliothèques

Les chaînes de version de l'image ont été comparées à celles des bibliothèques de chaque SDK
(`strings` sur les `.lib` ; les fichiers restent hors dépôt) :

| Bibliothèque du jeu | R10.1 (mai 2000) | R11b (fév. 2001) | SEGA Library 2.20 |
|---|---|---|---|
| Ninja 01100114, 3 juil. 2000 | 01100111 | **01100114, même build** | Ninja 2, autre API (`NjCamera.h`…) |
| ADXT 5.88 (23 juin 2000), ADXF 5.77 (20 juin) | 5.78 / 5.55 | **5.88 / 5.77, mêmes builds** | 5.93 / 5.77 |
| sd for DC 2.02.08 (5 juil. 2000) | 2.02.02 | **2.02.08** | — |
| mwPly 2.05 (30 mai 2000) | 2.05 (7 mars) | **2.05 (30 mai)** | 2.53 |
| gdFs 1.12 (6 sept. 2000) | 1.09 | 1.11 (reconstruit en fév. 2001) | **gdFs 2.03, 6 sept. 2000** |
| syMalloc 2.01 (9 août 2000) | 27 avril 2000 | fév. 2001 | **9 août 2000** |
| bu 1.51 (24 août 2000) | 1.47 | 1.51 (reconstruit en fév. 2001) | bu 2.11, 24 août 2000 |

### 4.2 `katana_headers.py --refresh` multi-sources

`tools/signatures/katana_headers.py` lit désormais trois sources. Chacune peut être remplacée par
une variable d'environnement, et une source absente est ignorée :

| Source | Variable | Répertoire par défaut |
|---|---|---|
| `R11b` | `KATANA_INCLUDE_R11B` | `../misc/katana-sdk-r11b/x/Include` |
| `SL2.20` | `KATANA_INCLUDE_SL220` | `../misc/katana-sdk-2.00j/is3/429c5d0/Group2` |
| `R10.1` | `KATANA_INCLUDE` | `../misc/katana-sdk-r10.1-include/Include` |

L'ordre de priorité dépend de l'en-tête (`order_of()`), d'après le tableau du §4.1 :

- Ninja et Kamui (`ninja*`, `nj*`, `km*`, `kamui*`, `nindows`) : R11b, puis R10.1. SEGA Library
  2.20 est exclue, car sa Ninja est une autre API.
- `sg_gd.h`, `sg_maloc.h` : SEGA Library 2.20, puis R11b, puis R10.1.
- autres en-têtes : R11b, puis SEGA Library 2.20, puis R10.1.

`symbols/sdk-prototypes.csv` reçoit une colonne `source`. Sa note dit si les autres sources
concordent (même forme : types et pointés, noms de paramètres exceptés) ou diffèrent, avec la
forme concurrente. `prototypes()` rend l'en-tête sous la forme `R11b cri_adxt.h`. Les notes de
`synth.py` et de `pointers.py` disent « en-tete Katana SDK R11b cri_adxt.h » au lieu de « R10.1 ».
Une ligne de la phase 11 sans colonne `source` est lue comme `R10.1`.

Le lecteur retire maintenant la branche morte de `#if 0 … [#else …] #endif`. R11b y range le
champ `fad` de `ADX_FS`, et R10.1 de vieilles macros de `ninjaapi.h`. Une première version
retirait aussi la branche `#else`. Elle perdait alors `njSin`, `njCos`, `njTan`, `njSqrt`,
`njInvertSqrt`, `njRoundOff` et `njRoundUp`. Le décompte des prototypes l'a révélé, et le défaut
est corrigé.

**Résultat** : 584 prototypes, dont 546 retenus de R11b et 38 de SEGA Library 2.20. Aucune des 576
lignes existantes ne change de forme. Il y a 8 prototypes nouveaux :

- `ADXF_LoadPartitionEx`, `ADXF_GetPtStat`, `ADXT_SetTimeMode` (R11b, absents de R10.1) ;
- `syExtIntAddHandler`, `syExtIntFinish` (R11b `sg_ExInt.h`) ;
- `mwPlyInitSystem`, `mwPlyExitSystem`, `syCacheGetForm_P2_` (SEGA Library 2.20).

Ils passent encore par la garde du flot de `synth.py` (l'appelé ne lit pas plus de registres
qu'il n'en déclare). Trois prototypes diffèrent entre les sources : `mwPlyExecTexSvr` et
`mwPlyExecDrawSvr` (`s32` dans 2.20, `void` dans R11b) et `syHwInit` (`void *` dans 2.20). Dans
les trois cas, l'usage donne raison à R11b : l'appelé ne lit aucun registre et l'analyse ne voit
aucun retour.

### 4.3 `sdk.h` : `ADX_FS` et `ADX_TALK`

Les structures publiques de `sdk.h` ont été comparées dans les trois sources : corps des
`typedef struct`, commentaires et `#if 0` retirés. Le script de comparaison est hors dépôt.

- **Identiques à R10.1 dans R11b** : toutes, sauf `ADX_TALK` et `ADX_FS`. Les `NJS_*` de SEGA
  Library 2.20 diffèrent (`NJS_CAMERA`, `NJS_CNK_OBJECT`, `NJS_SCREEN`), mais c'est Ninja 2 :
  l'écart est ignoré.
- **`ADX_FS` → `AdxfObj`, taille 0x60** :
  - **Cause du décalage** : R11b, dont l'en-tête annonce `ADXF_VER "5.77"` (la version du jeu),
    met `fad` sous `#if 0`. `fnsct` passe en +0xC et `fsize` en +0x10, ce que lit l'image.
  - **Champs ajoutés par R11b** : `rqrdsct` +0x2C, `ofst` +0x30, `fname[40]` +0x34, `dir` +0x5C.
  - **Accesseurs** : `ADXF_GetStat` lit `stat` +1, `ADXF_GetFsizeSct` +0xC, `ADXF_GetFsizeByte`
    +0x10, `ADXF_Tell` +0x14. `ADXF_GetNumReqSct` lit +0x18 et +0x1C, `ADXF_GetNumReadSct` +0x20.
  - **Création** : `adxf_CreateAdxFs` écrit +1, +2, +4, +8, +0x18, +0x1C, +0x20 et +0x2C.
    `adxf_SetFileInfo` et `adxf_SetFileInfoEx` copient le nom en +0x34 et écrivent `dir` en +0x5C
    (8C35A284, 8C35A346).
  - **Taille** : la table de 0x600 octets avance de `add #96` (`adxf_AllocAdxFs` 8C35A0DE), soit
    16 poignées de 0x60. `used` (+0) est l'octet testé par cette recherche.
- **`ADX_TALK` → `AdxTalk`, taille 0xA4** : R11b (`ADXT_VER "5.88"`) ajoute `tvofst` +0x9C et
  `svcnt` +0xA0, en `unsigned long`. Ce sont les deux mots lus et écrits par `ADXT_GetTime`
  8C35D4A0 (mode de temps par vsync, avec `ADXT_SetTimeMode`). Les noms `f_009C` et `f_00A0`
  sont remplacés. La taille est établie.
- **Façades du pilote son** (`SDSHOT`, `SDMIDI`) : R11b garde `SDHANDLE *`. SEGA Library 2.20
  passe à `SDHANDLE` (« 2.50.03 modified »). Aucune des deux n'explique l'octet lu en +0 : la
  structure d'usage est gardée (impasse de [48] inchangée).

Faits versionnés seulement : noms, décalages et tailles réécrits champ par champ. Aucun texte
d'en-tête n'est copié.

### 4.4 Indépendance vis-à-vis de `../misc`

Le pipeline (`synth.py`, `pointers.py`) ne lit que `sdk-prototypes.csv`. Le contrôle a été fait
dans une copie de travail isolée (`git worktree` de `HEAD` plus les seuls fichiers de ce chantier),
pour ne pas dépendre des modifications en cours des autres chantiers :
`KATANA_INCLUDE=/inexistant KATANA_INCLUDE_R11B=/inexistant KATANA_INCLUDE_SL220=/inexistant
python3 tools/infer_signatures.py --check` → **identique** (voir §7).
Dans cette copie, l'effet propre du chantier sur `signatures.csv` est le suivant : 14 signatures
changent (§2, §3) et 7 prototypes du SDK sont nouveaux (sur 8 ; le 8e est refusé par la garde du
flot). Les autres lignes modifiées ne changent que la note (« R11b » au lieu de « R10.1 »).

## 5. Inventaire

Statuts :

- **C** : corrigée en phase 12 ;
- **D** : déjà corrigée par un générateur (vérifiée ce jour) ;
- **P** : proposée (`build/p12-us5/analysis-name-fixes.csv`) ;
- **T** : transmise à un autre chantier ;
- **E** : écartée.

| # | Source | Contradiction | St. | Générateur / fichier | Vérification |
|---|---|---|---|---|---|
| 49-1a | [49] 1 | unité `heap` classée lacune `gap_8C011E9C` | D | `match_units.py` (unité gap acceptée, phase 11) ; annotation `@unit gap_8C011E9C` | `match_units.py` : « declared gap_8C011E9C heap.cpp complete » |
| 49-1b | [49] 1 | `TObjEneGyaranzo_8C178520` → `gap_8C178484` | D | idem (`@unit-partial gap_8C178484`) | `translation-units.csv` l. 554 |
| 49-1c | [49] 1 | `TObjEnemy_8C0F7EA4` → `gap_8C0F7BF8` | D | idem (`@unit-partial gap_8C0F7BF8`) | `translation-units.csv` l. 355 |
| 49-2a | [49] 2 | 8C04C600 absente de `functions.csv` | C | `function_bounds.py` (règle `proof`, contrôle de complétude) | ligne `create,proof` ; MATCH `str_TextJapanese.cpp` |
| 49-2b | [49] 2 | 8C081AD8 absente | C | idem | `TKomorebi.cpp` |
| 49-2c | [49] 2 | 8C1A47A4 absente | C | idem | `vt8C27EFD0.cpp` |
| 49-2d | [49] 2 | 8C1A47B8 absente | C | idem | `vt8C27EFD0.cpp` |
| 49-2e | [49] 2 | 8C1E6748 absente | C | idem | `TAdSoniclogo.cpp` |
| 49-2f | [49] 2 | 8C1E6784 absente | C | idem | `TAdSoniclogo.cpp` |
| 49-2g | [49] 2 | 8C2572E8 fondue dans 8C2572D0 (110 octets) | C | idem (`split`) | MATCH 8C2572D0 (24 o.) et 8C2572E8 (136 o.) |
| 49-2h | [49] 2 | le nom `TObjNewFloorWin_set_area_text` décrit 8C2572E8, pas l'enveloppe 8C2572D0 | P | `analysis-name-fixes.csv` | `show_current_area` / `set_area_text` |
| 49-3a | [49] 3 | `TItemObj_vfunc84` : `int (void *, void *)` contre `long store_item_data(ItemData *)` | D | `proof_signatures.py` + `gen_types.py` (phase 11) | `int TItemObj_vfunc84(TItemObject * this \| ItemData * d)`, `proof certain` |
| 49-3b | [49] 3 | nom `USER_DEFINED` sans sens (décalage 0x84, slot 31) | P | `analysis-name-fixes.csv` | `TItemObject_store_item_data` ; slot 31 de 8C2732A4 et de 12 vtables d'objets |
| 49-4a | [49] 4 | taille de `TAdHunLicence` (`m_size = 0x234`) non reportée | D | `class_layouts.py` (champ `size` +0x1E, P4.3, depuis la phase 4) | `classes.h` : `struct TAdHunLicence { // size 0x234 [+0x1E]` |
| 49-4b | (nouveau) | `TAdHunLicence` +0x28 et +0x2C typés `TAdHunLicence *` ; la preuve dit `TWindowMessage *` et `TWindowMenu *` | T | US3 : `class_layouts.py` `factory_class()` prend `<Classe>_create*` pour une fabrique de la classe, même pour `create_message_window` et `create_menu` (12 champs « auto-typés ») | `class-fields.csv` l. 184-185 ; voir §6 |
| 49-5 | [49] 5 | `local_player_get_meseta` : fonction libre contre méthode à `this` non lu | C | `proof_signatures.py` (`this-non-lu`) + `gen_types.py` | `u32 local_player_get_meseta(void)` ; essai P2.9 |
| 49-6 | [49] 6 | `TObjEneDD_ST_draw_8C0C7AC4` déclarée sans paramètre | E | — | pas une contradiction ([49]) ; la signature devient `(void)` par la règle de 49-5 |
| 48-1 | [48] §2.1, §5 | `ADX_FS` : R10.1 décalé de 4 octets | C | `sdk.h` (`AdxfObj` d'après R11b, taille 0x60) | §4.3 ; `check_types` 0 |
| 48-2 | [48] §2.1, §5 | `ADX_TALK` : deux mots de plus que R10.1 | C | `sdk.h` (`AdxTalk` d'après R11b, taille 0xA4) | `tvofst`, `svcnt` ; usage 8C35D4A0 |
| 48-3 | [48] §2.1 | `SDSHOT`/`SDPSTM`/`SDMIDI` façades opaques | E | — | R11b identique à R10.1 ; 2.20 différent mais sans contenu ; l'usage reste |
| 50-1a | [50] §6.5 | cas 6 : `get_entity_by_id(unsigned short)` ; `signatures.csv` disait `s16` | C | `gen_types.py` (signe d'une `decl`) | `void * get_entity_by_id(u16 id)` ; `extu.w` 8C0540EC |
| 50-1b | [50] §6.5 | cas 6 : `TParticleCtrl_set_owner_id(…, unsigned short)` | D | `proof_signatures.py` (phase 11) | `u16 id` déjà présent |
| 50-2 | [50] §4, [48] §5 | prototypes et structures tirés d'en-têtes plus anciens que les bibliothèques liées | C | `katana_headers.py --refresh` multi-sources | §4.2 : 584 prototypes, source notée par ligne |
| L-1 | lecteur L | entrées `LAB_` de la table d'états PanBARA 8C3226A0 | C | `function_bounds.py` règle `ptmf` (90 débuts) | 14 lignes `pointeur de membre … en 8C3226A8…` ; `--check` 0 |
| L-2 | lecteur L | deux aiguillages cachés 8C25B9A8, 8C25B9F0 | C | `function_bounds.py` `SEQ_TABLES` (18 débuts) | `cible de table de sequences 8C3176C0[4].f1/f2 (HUNTER GUILD)` |
| L-3 | lecteur L | îlot `access_ppp_tcp` : début 8C1F30F8, dictionnaire kana-kanji | P | `symbols/source-layout.csv` (hors chantier) | §1 bis ; `bsr`, table 8C500AA0 commune |

**Trouvées en plus, corrigées par les mêmes règles** (non comptées dans le pourcentage) :

| Nature | Nombre | Détail |
|---|---:|---|
| débuts prouvés absents | 8 | 8C18702C, 8C187CAC, 8C187CC0, 8C187DC4, 8C187DC8, 8C187DD4, 8C187DE0, 8C187DEC |
| `this` seul non lu | 10 | §2 (hors 8C1BD5A4) |
| signe d'une `decl` | 2 | `get_hittable_entity_by_id`, `player_send_teleport` |
| noms trompeurs | 2 (P) | 8C2217FC, 8C22181C : `memset_wrap_*` rendent ou effacent le tampon global `download_buffer` (`TItemDownLoad::alloc_buffer` / `free_buffer`) |

## 6. Impasses et transmissions

- **Champs « auto-typés »** (49-4b, transmis à l'US3) : `class_layouts.factory_class()` accepte
  tout nom `<Classe>_create*`. `TAdHunLicence_create_message_window` (rend un `TWindowMessage *`)
  est ainsi lu comme une fabrique de `TAdHunLicence`. Douze champs ont pour type un pointeur vers
  leur propre classe : `TAdHunLicence` +0x28/+0x2C, `TAdPSOConv` +0x28, `TAdPSOPlay` +0x28/+0x2C,
  `TWindowCtrl` +0x70, `TWindowMakeTeam` +0x30, `TWindowOptionCtrl` +0x28, `TWindowSubEquip` +0x30,
  `TWindowSubItem` +0x24, `TWindowSubMag` +0x30, `TWindowSubTechnique` +0x24. Correction
  suggérée : prendre le type de retour de `signatures.csv` quand il nomme une autre classe, sinon
  n'accepter que `<Classe>_create` exact. Le fichier `class_layouts.py` appartient à l'US3 ; il
  n'est pas modifié ici.
- **Unités gap** (49-1) : le nom par adresse vient de `translation_units.py`, faute de chaîne de
  classe. Donner à l'unité le nom du fichier de preuve (`heap`) serait plus lisible. Ce n'est pas
  une contradiction de symbole, et le fichier n'est pas dans ce chantier.
- **Nom d'une étiquette `solo-enhancement`** (49-3b) : `TItemObj_vfunc84` vient de
  `solo-enhancement-labels.txt` (`USER_DEFINED`). Il faut vérifier qu'une ligne
  d'`analysis-names.csv` passe devant cette étiquette. Sinon, une ligne de `slot-names.csv`
  (8C2732A4, slot 31) est l'autre voie.
- **`#if 0` imbriqués** : un `#if 0` ouvert dans une branche déjà morte est sauté en entier.
  `#elif 0` n'est pas traité (aucun cas dans les trois sources).
- **Mesure de l'accord des preuves** : la mesure de [43] §2 n'a pas été refaite. Les règles de ce
  chantier ne touchent que 14 signatures (§2 et §3).

## 7. Contrôles

Dans la copie isolée (`HEAD` plus les fichiers de ce chantier) :

| Contrôle | Résultat |
|---|---|
| `python3 tools/gen_types.py --check` | identique |
| `python3 tools/check_types.py` | OK (0 erreur) |
| `python3 tools/check_globals.py` | OK (0 erreur) |
| `python3 tools/function_bounds.py --check` | OK (0 erreur) |
| `python3 tools/proof_signatures.py --check` | identique |
| `python3 -I tools/data_tables.py --check` | OK (dans le dépôt de travail : la copie isolée n'a pas `build/disc/`) |
| `KATANA_INCLUDE*=/inexistant python3 tools/infer_signatures.py --check` | identique |

Dans le dépôt de travail, les mêmes contrôles passent, sauf deux. `proof_signatures --check`
change à chaque modification des preuves par l'US1 : il faut régénérer à l'intégration. Le
`--check` d'`infer_signatures` est faussé par `classes.h`, que l'US3 modifie pendant le calcul.

## 8. Fichiers

| Fichier | Changement |
|---|---|
| `tools/function_bounds.py` | contrôle de complétude des débuts prouvés ; règles `ptmf` et `SEQ_TABLES` |
| `symbols/function-bounds.csv` | 15 lignes `proof`, 90 `pointeur de membre`, 18 `table de sequences` |
| `build/p12-us5/data-pointer-starts.csv` | piste : 424 cibles de pointeurs de données |
| `tools/proof_signatures.py` | `this` lu ou non (membres de la classe et des bases), drapeau `this-non-lu` |
| `tools/gen_types.py` | `this` seul non lu retiré ; signe d'une `decl` étroite |
| `tools/signatures/katana_headers.py` | trois sources, priorité par famille, colonne `source`, `#if 0` |
| `tools/signatures/synth.py`, `tools/signatures/pointers.py` | notes : source de l'en-tête |
| `symbols/sdk-prototypes.csv` | 584 lignes, colonne `source` |
| `symbols/types/sdk.h` | `AdxfObj` (0x60), `AdxTalk` (0xA4), en-tête du fichier |
| `symbols/proof-signatures.csv`, `symbols/signatures.csv`, `symbols/analysis-signatures.csv` | régénérés |
| `build/p12-us5/analysis-name-fixes.csv` | 5 propositions |
| `docs/45-codegen-patterns.md` | P2.9 et P2.4 (ajouts) |

`symbols/globals.csv`, `symbols/types/globals.h` et `tools/check_globals.py` sont inchangés :
aucune contradiction de globale n'est relevée dans les docs 48 à 50.

## Auto-contrôle (20 tirages, graine 2026)

Tirage : `random.Random(2026).sample` de 20 éléments parmi 57. Le lot comprend les 15 débuts, les
8 prototypes nouveaux, 14 signatures changées par les règles des §2–3 et 20 champs de `sdk.h`.
Chaque élément est relu contre le désassemblage ou contre la preuve recompilée.

| # | Élément | Contrôle | Résultat |
|---|---|---|---|
| 1 | début 8C187DD4 | `mw_compare TSetEvtDestroy.cpp` : `set_evt_script_op_8C187DD4` | MATCH |
| 2 | proto 8C3781D8 `syCacheGetForm_P2_` (2.20) | `mov.l lit(FF00001C) ; rts ; mov.l @r2,r0` : sans paramètre, rend le CCR | OK |
| 3 | sig 8C26BFA8 `(void)` | r4 écrit (`mov.l @r0,r4`) avant toute lecture | OK |
| 4 | `AdxfObj.dir` +0x5C | `mov #92,r0 ; mov.l r2,@(r0,r13)` à 8C35A284 | OK |
| 5 | `AdxfObj.stm` +4 | `mov.l r5,@(4,r4)` dans `adxf_CreateAdxFs` | OK |
| 6 | début 8C187DC8 | MATCH `set_evt_script_op_end` | OK |
| 7 | début 8C2572E8 (`split`) | `mw_compare TWindowArea.cpp` : 8C2572E8 136 octets | MATCH |
| 8 | `AdxfObj.stat` +1 | `ADXF_GetStat` : `mov.b @(1,r4),r0` | OK |
| 9 | `AdxfObj.sjflag` +2 | `mov.b r0,@(2,r4)` dans `adxf_CreateAdxFs` | OK |
| 10 | sig 8C0540E0 `u16` | `extu.w r12,r4` à 8C0540EC | OK |
| 11 | sig 8C2217FC `(void)` | `mov.l lit(8C516740),r4` avant toute lecture de r4 | OK |
| 12 | sig 8C054510 `u16` | r4 relayé sans extension à `get_entity_by_id` (u16) | OK |
| 13 | `AdxfObj.rqsct` +0x1C | `ADXF_GetNumReqSct` : `mov.l @(28,r4),r0` | OK |
| 14 | sig 8C26AC78 `(void)` | `mov r15,r4` avant toute lecture | OK |
| 15 | `AdxfObj.used` +0 | `adxf_AllocAdxFs` : `mov.b @r4,r3 ; tst`, pas de 0x60 | OK |
| 16 | sig 8C269A08 `(void)` | `mov r15,r4` avant toute lecture | OK |
| 17 | proto 8C359B20 `ADXF_LoadPartitionEx` (R11b) | prototype R11b `long (long, char *, void *, void *)` → `int(int \| char * \| void * \| void *)` | OK |
| 18 | début 8C04C600 | `mw_compare str_TextJapanese.cpp` : `text_system_init_no_font` | MATCH |
| 19 | début 8C187DC4 | MATCH `set_evt_script_op_nop` (4 octets) | OK |
| 20 | `AdxTalk.svcnt` +0xA0 | `ADXT_GetTime` : `mov.w lit(A0),r0 ; mov.l @(r0,r14),r3` | OK |

**20/20 conformes.** Le contrôle n° 7 a révélé une note fausse dans `analysis-name-fixes.csv` :
l'enveloppe 8C2572D0 fait 24 octets, et non 6. La note est corrigée.
