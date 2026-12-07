# 231 — Phase 127, lot 1 : preuves sans pragma, recensement des pragmas et des `volatile`

_Chantier de `specs/126-near-8/` (US1, lot 1). Trois preuves passaient sous `#pragma opt_common_subs off`
(P8.326 l'interdit). Méthode : retirer le pragma, lire l'écart (`mw_compare.py --diff`), nommer la passe
coupée, l'écrire dans la source. Puis recenser les `#pragma` et les `volatile` des preuves, et essayer au
brouillon de retirer chaque cas « à vérifier ». 2026-12-07._

## Bilan

- **Trois preuves sans pragma.** Aucune rétrogradation. Plus aucun `#pragma opt_*`, `scheduling`,
  `peephole` ni `optimization_level` dans `tests/mwshc` (hors commentaires).
  - 8C1A9044 `show_technique_info` et 8C1A92FC `TWindowSubTechnique_add_tech_item` : trois appelés
    déclarés avec un paramètre `int` (P8.2760). `TWindowSubTechnique.cpp` : 13/13, `@unit` gardée.
  - 8C12073C `TObjNpcBase::run_task` : `0 < register_index` au second test (P8.2761).
    `TObjNpcBase.cpp` : 17/17 (unité toujours partielle, constructeur 8C120550 en `near`).
- **Recensement** : 403 lignes `#pragma` dans les preuves, aucune interdite. 79 zones `auto_inline off`
  / `dont_inline on` essayées sans le pragma : 62 nécessaires, 17 inutiles. 55 lignes `volatile` : 46
  admises (registres matériels, `errno`, variables d'interruption ou de rappel), 8 à vérifier, une mixte
  (`ppp_dhc.c`:107) ; les six `volatile` de locale ou de paramètre sont remplaçables par `&x;` (P9.460,
  P8.2762).
- **Contrôles** : `tools/run_proofs.sh` sur les deux fichiers : 2/2, 30 fonctions. 
  `check_proofs_symbols.py --check` : 0 contradiction.
- **Patterns** : P8.2760, P8.2761, P8.2762 (nouveaux, avec index) ; une ligne « Phase 127 » sous P8.326
  et sous P8.119.

## Par fonction

Écart en octets mesuré par `mw_compare.py` sur le fichier entier, autres `@addr` gardées.

| Adresse | Nom | Sans pragma | Variantes | `permute.py` | Forme gagnante |
|---|---|---:|---:|---|---|
| 8C1A9044 | `show_technique_info` | 53 | 5 | 0 min | appelés en `int` |
| 8C1A92FC | `TWindowSubTechnique_add_tech_item` | 128 | (communes) | 0 min | appelés en `int` |
| 8C12073C | `TObjNpcBase::run_task` | 10 | 8 | 0 min | `0 < register_index` |

### 8C1A9044 et 8C1A92FC (`TWindowSubTechnique.cpp`)

- **Écart lu** : le paramètre `short tech` est étendu une seule fois (`exts.w r11,r13` en tête pour
  `add_tech_item`, `exts.w r12,r14` pour `show_technique_info`), puis gardé dans une préservée. L'image refait
  `exts.w` à chaque usage : pour l'indice de `language_text[k][tech]` (`exts.w ; shll2`) et dans le délai de
  chaque `jsr` qui prend `tech` en `long`. `add_tech_item` gagne une préservée (r11) et 8 octets de taille.
- **Hypothèse** : la mise en commun regroupe deux conversions identiques. Si l'indice et l'argument sont
  convertis vers deux types différents, elle ne les regroupe plus. L'indice d'un tableau est converti en
  `long` ; il faut donc des appelés en `int`.
- **Essais** (copies au brouillon) :
  - prototypes `TWindowMenu_add_item(…, long a, int b)`, `TWindowMenu_add_item_color(…, long a, int b,
    unsigned long c)`, `tech_get_level_params(int tech, long level)` : **MATCH** pour les deux, 13/13 ;
  - seulement `add_item_color` et `tech_get_level_params` : `add_tech_item` à 130 ;
  - seulement les deux `add_item` : `show_technique_info` à 53 ;
  - prototypes en `long` et `language_text[k][(int)tech]` : MATCH (écartée : cast ajouté) ;
  - prototypes en `long` et `(unsigned long)tech` en indice : MATCH (écartée).
- **Forme retenue** : les trois prototypes en `int`. Même sens (`int` et `long` font 32 bits). C'est le type
  des définitions prouvées : `symbols/signatures.csv` donne `int a | int b` pour 8C157114 et 8C15712C
  (`TWindowMenu.cpp`) et `s32 tech | s32 level` pour 8C0ADF80 (`TTecCtrl.cpp`, définie avec `long` : le
  type C exact de l'original reste inconnu, seul compte ici qu'il diffère du type de l'indice).
- Les prototypes sont locaux au fichier ; les appels des autres fonctions du fichier ne changent pas.
  L'en-tête du fichier décrit la nouvelle recette.

### 8C12073C (`TObjNpcBase.cpp`)

- **Écart lu** : `if (register_index <= 0 && hide_register_index <= 0) {…} else { q = …; if
  (register_index > 0) …`. mwshc lit `register_index` dans r1 au premier test et le garde à travers le choix
  de `q` (deux chemins, aucun appel) ; l'image le relit (`mov.l lit(0x3BC),r0 ; mov.l @(r0,r14),r5 ; cmp/pl
  r5`). 10 octets.
- **Hypothèse** : la lecture est reprise parce que les deux comparaisons sont la même expression pour la mise
  en commun (`x <= 0` est la négation de `x > 0`). Une écriture différente du second test doit la casser.
- **Essais** : `!(register_index > 0 || hide_register_index > 0)` : 10 ; `register_index < 1 && …` : 10 ;
  champ déclaré `int` : 10 (taille 428) ; `register_index >= 1` au second test : écart, taille 436 ;
  `0 >= register_index && 0 >= hide_register_index` au premier test : 10 ; **`if (0 < register_index)`** au
  second test : **MATCH**, 17/17 ; `0 < hide_register_index` seul : 10 ; les deux en `0 <` : MATCH.
- **Forme retenue** : `if (0 < register_index)` seul. Même sens. Commentaire au-dessus de l'`@addr`.

### `permute.py`

Non lancé : les trois formes viennent de l'hypothèse lue dans l'écart, en 13 variantes écrites. Pas de
recherche à pragma (`--opt-pragmas`) non plus.

## Recensement des pragmas

Champ : `tests/mwshc/units`, `tests/mwshc/shc`, `tests/mwshc/*.cpp`, `tests/mwshc/*.c`, lignes `#pragma`
hors commentaire. `tests/mwshc/sdk` (généré) n'en a aucun. Base : worktree après les corrections ci-dessus.

### Par classe

| Classe | Pragma | Lignes | Fichiers | Verdict |
|---|---|---:|---:|---|
| interdit | `opt_*`, `scheduling`, `peephole`, `optimization_level` | 0 | 0 | — (les six lignes `opt_common_subs` sont retirées) |
| admis | `inline_depth(N)` | 124 | 86 | profondeur d'inlining ; ne coupe aucune optimisation |
| admis | `push` / `pop` | 23 / 23 | 16 | encadrent un `inline_depth` |
| admis | `section NOM` (SHC) | 81 | 14 | nom de section, admis en SHC (common.txt) |
| admis | `inline(f…)` (SHC) | 11 | 7 | demande d'inlining SHC |
| à vérifier | `auto_inline off` / `on` / `reset` | 76 / 6 / 54 | 50 | voir le tableau des zones |
| à vérifier | `dont_inline on` / `reset` | 4 / 1 | 2 | voir le tableau des zones |

### Zones `auto_inline` et `dont_inline`

Chaque zone : la ligne d'ouverture et sa fermeture (`reset`, ou `on` après `off`) retirées ensemble dans une
copie au brouillon, fichier entier recompilé. « fin » : pas de fermeture, la zone court jusqu'à la fin du
fichier. Les fonctions citées sont celles qui tombent.

| Fichier | Lignes | Pragma | @addr de la zone | Essai sans le pragma (octets d'écart) |
|---|---|---|---|---|
| units/TAdStartMenu.cpp | 462-479 | `auto_inline off` | 8C1CAD50 | nécessaire : 8C1CBA78 (384) |
| units/TAdStartMenu.cpp | 538-551 | `auto_inline off` | 8C1CB0A0 | nécessaire : 8C1CB38C (402) |
| units/TAdTitleMenu.cpp | 462-470 | `auto_inline off` | 8C03FB9C | nécessaire : 8C040264 (206) |
| units/TAdTitleMenu.cpp | 472-486 | `auto_inline off` | 8C03FBC4 | nécessaire : 8C040264 (414) |
| units/TAdTitleMenu.cpp | 585-608 | `auto_inline off` | 8C03FA90 | inutile (fichier inchangé) |
| units/TAdVmuSaveCheck.cpp | 25-fin | `auto_inline off` | 8C17C53C, 8C17E66C, 8C17E670, 8C17E6FC +55 | nécessaire : 8C181050 (479), 8C181248 (258), 8C1813EC (626), 8C181F50 (152), 8C182088 (829), 8C1838D8 (1422) |
| units/TBoss2DeRolLe.cpp | 2127-2314 | `dont_inline on` | 8C1466C4 | nécessaire : 8C1466C4 (2599), 8C146FD8 (2668) |
| units/TBoss2DeRolLe.cpp | 2530-fin | `dont_inline on` | 8C147A70, 8C14820C, 8C148AFC, 8C148EB0 +29 | nécessaire : 8C147A70 (1911) |
| units/TBoss2Mine.cpp | 36-fin | `auto_inline off` | 8C165AA0, 8C165CF4, 8C165E1C, 8C165E50 +17 | inutile (fichier inchangé) |
| units/TBoss3VoloptCore.cpp | 65-fin | `auto_inline off` | 8C1383A0, 8C1384B4, 8C138560, 8C1386BC +57 | nécessaire : 8C13A9A0 (205), 8C13AA00 (211), 8C13AC58 (62), 8C13AD84 (37), 8C13B414 (217), 8C13B698 (486), 8C13BA30 (763) |
| units/TBoss3VoloptP01.cpp | 39-fin | `auto_inline off` | 8C13C754, 8C13C9E8, 8C13D768, 8C13D798 +18 | nécessaire : 8C13C498 (260), 8C13C840 (535), 8C13CC00 (485), 8C13D000 (559), 8C13D214 (1806) |
| units/TBoss3VoloptP02.cpp | 58-fin | `auto_inline off` | 8C152674, 8C1528EC, 8C1529D0, 8C152ADC +37 | inutile (fichier inchangé) |
| units/TBoss4Type1.cpp | 60-fin | `auto_inline off` | 8C1B3BAC, 8C1B3F80, 8C1B408C, 8C1B40B0 +36 | nécessaire : 8C1B5864 (202), 8C1B6170 (205), 8C1B6368 (375), 8C1B6730 (208) |
| units/TBoss4Type3.cpp | 104-fin | `auto_inline off` | 8C1B6B94, 8C1B6BBC, 8C1B6C54, 8C1B6CA0 +84 | nécessaire : 8C1B8AEC (376), 8C1B9390 (327), 8C1B944C (222), 8C1B9628 (220), 8C1B98A0 (559), 8C1B9C84 (283), 8C1B9DF0 (565), 8C1B9FA0 (276), 8C1BA5C4 (297), 8C1BA834 (316), 8C1BAA50 (518), 8C1BB174 (304), 8C1BB2B4 (605), 8C1BB418 (586), 8C1BA168 (940), 8C1B7F50 (1543), 8C1BABD0 (1087) |
| units/TCameraModePlayer.cpp | 686-705 | `auto_inline off` | 8C0A6F98 | nécessaire : 8C0A7034 (180) |
| units/TCharaMaking.cpp | 631-645 | `auto_inline off` | 8C034C7C | nécessaire : 8C035028 (315), 8C0354CC (344) |
| units/TEndingScene.cpp | 161-231 | `auto_inline off` | 8C221E0C, 8C221F00 | inutile (fichier inchangé) |
| units/TItemDrop.cpp | 426-444 | `auto_inline off` | 8C219680 | nécessaire : 8C21979C (677) |
| units/TItemDrop.cpp | 446-459 | `auto_inline off` | 8C2191AC | nécessaire : 8C21979C (363) |
| units/TItemMagEditor.cpp | 155-172 | `auto_inline off` | 8C19ECB0 | nécessaire : 8C19F3E4 (169), 8C19F454 (438) |
| units/TLoadCtrl.cpp | 199-277 | `auto_inline off` | 8C18A208, 8C18A2C8, 8C18A35C | inutile (fichier inchangé) |
| units/TLobby.cpp | 1080-1096 | `auto_inline off` | 8C016EA4 | nécessaire : 8C0156D0 (3433) |
| units/TLobby.cpp | 1758-1778 | `auto_inline off` | 8C01AADC | nécessaire : 8C019F50 (474) |
| units/TLobby.cpp | 1780-1800 | `auto_inline off` | 8C01AB88 | nécessaire : 8C019F50 (468) |
| units/TLobby.cpp | 1879-1896 | `auto_inline off` | 8C01B1AC | inutile (fichier inchangé) |
| units/TLobby.cpp | 1898-1909 | `auto_inline off` | 8C01B568 | nécessaire : 8C0156D0 (979) |
| units/TLobby.cpp | 1971-1998 | `auto_inline off` | 8C01AC30 | inutile (fichier inchangé) |
| units/TLobby.cpp | 2000-2037 | `auto_inline off` | 8C01ACFC | inutile (fichier inchangé) |
| units/TLobby.cpp | 2270-2287 | `auto_inline off` | 8C01B484 | nécessaire : 8C019F50 (1339) |
| units/TLobby.cpp | 2559-2566 | `auto_inline off` | 8C017D68 | nécessaire : 8C018974 (1340), 8C017DCC (1780) |
| units/TLobby.cpp | 2592-2601 | `auto_inline off` | 8C01B2F4 | nécessaire : 8C019F50 (376) |
| units/TLobby.cpp | 2609-2615 | `auto_inline off` | 8C01B988 | nécessaire : 8C015244 (901) |
| units/TLobby.cpp | 2617-2623 | `auto_inline off` | 8C01B9C0 | nécessaire : 8C015244 (874) |
| units/TLobby.cpp | 2644-2657 | `auto_inline off` | 8C01BA48 | nécessaire : 8C017DCC (2148) |
| units/TLobby.cpp | 2661-2670 | `auto_inline off` | 8C01AE00 | nécessaire : 8C019F50 (1290) |
| units/TNpcPlayer.cpp | 72-2103 | `auto_inline off` | 8C110728, 8C110760, 8C1107C4, 8C110834 +51 | nécessaire : 8C10C858 (182), 8C10CECC (278), 8C10EA2C (183), 8C10DEF4 (397), 8C10DD1C (355), 8C10D090 (529), 8C10DFCC (847), 8C10D7F4 (1266), 8C10CA18 (1066), 8C10D384 (845), 8C10FCD4 (759) |
| units/TNpcPlayer.cpp | 2115-fin | `auto_inline off` | 8C10C220, 8C10C53C, 8C110290, 8C10CA18 +2 | inutile (fichier inchangé) |
| units/TOExplosiveMachine.cpp | 123-136 | `auto_inline off` | 8C1C0988 | nécessaire : 8C1C0D68 (328), 8C1C0EDC (344), 8C1C1058 (360) |
| units/TOHangceilingCave01Base.cpp | 36-fin | `auto_inline off` | 8C129E74, 8C129F30, 8C129FA0, 8C12A04C +17 | nécessaire : 8C12A6E4 (851), 8C12A830 (282), 8C12AAC4 (921), 8C12AC34 (278), 8C12AF04 (1142), 8C12B11C (270) |
| units/TOSensor.cpp | 203-210 | `auto_inline off` | 8C15CBB0 | nécessaire : 8C15CF5C (400) |
| units/TObjBgmCol.cpp | 127-138 | `auto_inline off` | 8C1AA1EC | nécessaire : 8C1AA55C (276) |
| units/TObjBoss1MokoHill_SoloM.cpp | 35-fin | `auto_inline off` | 8C0CC220, 8C0CC2AC, 8C0CC3C8, 8C0CC454 +17 | nécessaire : 8C0CC2AC (367), 8C0CC604 (1297) |
| units/TObjEneBm3Fly.cpp | 47-fin | `auto_inline off` | 8C054BD0, 8C054C64, 8C054CEC, 8C054DB4 +22 | inutile (fichier inchangé) |
| units/TObjEneMe1Canadin.cpp | 787-806 | `auto_inline off` | 8C0910EC | nécessaire : 8C0917E8 (413), 8C091964 (490), 8C091B34 (284), 8C091F84 (403), 8C092138 (234), 8C0927F4 (420), 8C0931C0 (2139), 8C093D80 (307), 8C094224 (282), 8C094A88 (511) |
| units/TObjEneMe1Canadin.cpp | 828-848 | `auto_inline off` | - | inutile (fichier inchangé) |
| units/TObjEneRe2Flower.cpp | 1480-1540 | `dont_inline on` | 8C05ED1C | nécessaire : 8C05ED1C (247) |
| units/TObjEneRe7Berura.cpp | 862-889 | `auto_inline off` | 8C0D22E4 | inutile (fichier inchangé) |
| units/TObjEneSaver.cpp | 749-758 | `auto_inline off` | 8C0BD488 | nécessaire : 8C0BDF28 (568) |
| units/TObjPlayerEnding.cpp | 385-405 | `auto_inline off` | 8C21F4F8 | nécessaire : 8C21F604 (238) |
| units/TObjPlayer_8C01E5C0.cpp | 341-7835 | `auto_inline off` | 8C01E5CC, 8C01E5E8, 8C01E648, 8C01E734 +307 | nécessaire : 8C02300C (158), 8C0230E4 (560), 8C023A44 (210), 8C023A9C (180), 8C023B3C (164), 8C023F3C (577), 8C024260 (161), 8C025E70 (370), 8C02606C (94), 8C02617C (93), 8C0261F8 (115), 8C0262A0 (79), 8C02631C (84), 8C028860 (683), 8C028B3C (306), 8C028CCC (382), 8C028FE8 (356), 8C029104 (368), 8C02AD64 (335), 8C021164 (1980) |
| units/TObjTombstone.cpp | 916-925 | `auto_inline off` | 8C252C0C | nécessaire : 8C252DE4 (245) |
| units/TPlayerBattleCtrl.cpp | 2005-2021 | `auto_inline off` | 8C24FB54 | nécessaire : 8C24FB54 (142) |
| units/TPlyItem.cpp | 1463-1492 | `auto_inline off` | 8C16B774, 8C16B85C | nécessaire : 8C16BD4C (452), 8C16C114 (290) |
| units/TPlyItem.cpp | 1640-1660 | `auto_inline off` | 8C16BD4C | nécessaire : 8C16C190 (474), 8C16C24C (452) |
| units/TQuestThread.cpp | 354-372 | `auto_inline off` | 8C173050 | inutile (fichier inchangé) |
| units/TQuestVmDownLoadServer.cpp | 178-205 | `auto_inline off` | 8C22C4F0, 8C22C500 | nécessaire : 8C22D02C (90), 8C22D1DC (179) |
| units/TTecPlayerInfluence.cpp | 325-346 | `auto_inline off` | 8C0B60A0, 8C0B60C0, 8C0B60E0, 8C0B6100 | nécessaire : 8C0B70E0 (114) |
| units/TTecPlayerInfluence.cpp | 501-509 | `auto_inline off` | 8C0B65F0 | nécessaire : 8C0B70E0 (141) |
| units/TWindowDD.cpp | 848-857 | `auto_inline off` | 8C20B4D4 | nécessaire : 8C20BFE0 (2404), 8C20C89C (4094), 8C20E8B4 (4863), 8C20FAD8 (4499), 8C20D7D0 (4493) |
| units/TWindowDD.cpp | 1100-1111 | `auto_inline off` | 8C20B898 | nécessaire : 8C20BFE0 (2180), 8C20C89C (3811), 8C20E8B4 (4521), 8C20FAD8 (4219), 8C20D7D0 (4196) |
| units/TWindowDD.cpp | 1113-1124 | `auto_inline off` | 8C20B8EC | nécessaire : 8C20BEBC (196), 8C20BA4C (827), 8C20BFE0 (1574), 8C20C89C (2578), 8C20E8B4 (4140), 8C20FAD8 (4073), 8C20D7D0 (4053) |
| units/TWindowHelpItem.cpp | 51-fin | `auto_inline off` | 8C1D60A4, 8C1D61B8, 8C1D6254, 8C1D62BC +33 | nécessaire : 8C1D637C (86), 8C1D63AC (281), 8C1D6438 (290), 8C1D6794 (511), 8C1D6934 (418) |
| units/TWindowMenuInfomation.cpp | 171-184 | `auto_inline off` | 8C1DC074 | nécessaire : 8C1DCA38 (148) |
| units/TWindowMessageInfomation.cpp | 395-423 | `auto_inline off` | - | nécessaire : 8C226164 (248) |
| units/TWindowSubEquip.cpp | 515-534 | `auto_inline off` | 8C1D56A0 | nécessaire : 8C1D5AB0 (177) |
| units/TWindowSubItem.cpp | 157-163 | `auto_inline off` | 8C1A2DA0 | nécessaire : 8C1A331C (163) |
| units/TWindowSubItem.cpp | 351-387 | `auto_inline off` | 8C1A3200, 8C1A3248, 8C1A32A8 | nécessaire : 8C1A343C (2328) |
| units/TWindowSubItem.cpp | 394-399 | `auto_inline off` | 8C1A3308 | nécessaire : 8C1A4268 (63) |
| units/TWindowSubItem.cpp | 567-794 | `auto_inline off` | 8C1A343C | inutile (fichier inchangé) |
| units/TWindowSubShortCutList.cpp | 94-99 | `auto_inline off` | 8C21CD3C | nécessaire : 8C21CF5C (161) |
| units/TWindowSubSymbolChat.cpp | 39-fin | `auto_inline off` | 8C1D0948, 8C1D09B4, 8C1D0B44, 8C1D1C20 +21 | inutile (fichier inchangé) |
| units/gap_8C206CE0.cpp | 10-fin | `auto_inline off` | 8C206CE0, 8C206F9C, 8C206FF4 | inutile (fichier inchangé) |
| units/str_0.cpp | 485-510 | `auto_inline off` | 8C0357EC | nécessaire : 8C036264 (283) |
| units/str_SET.cpp | 154-fin | `auto_inline off` | 8C14FCE8, 8C14FE44, 8C14FFA0, 8C150004 +8 | nécessaire : 8C1500E8 (271) |
| units/str_can_t_create_ADXT_BGM_d.cpp | 255-260 | `auto_inline off` | 8C100894 | inutile (fichier inchangé) |
| units/str_prime_prs.cpp | 209-223 | `auto_inline off` | 8C23D98C | nécessaire : 8C23D9E4 (234), 8C23DA74 (234) |
| units/unit_8C0C3A68.cpp | 47-fin | `auto_inline off` | 8C0C3C88, 8C0C3C98, 8C0C3CA8, 8C0C3CB8 +32 | nécessaire : sans lui, une aide en ligne est aussi émise hors ligne (symbole en double pour l étiquette 8C0C3DBC) |
| units/unit_8C20A8FC.cpp | 21-fin | `auto_inline off` | 8C20A914, 8C20A960, 8C20A9E0, 8C20AA50 +4 | nécessaire : 8C20AB64 (272) |
| units/unit_8C228248.cpp | 39-47 | `auto_inline off` | 8C228248 | nécessaire : 8C2282A4 (891) |

Zones : 62 nécessaires, 17 inutiles.


- **Ce que change le pragma** : `auto_inline off` empêche mwshc d'insérer en ligne une fonction du même
  fichier qui n'est pas déclarée `inline` ; `dont_inline on` l'empêche même pour une `inline`. Sans lui,
  l'appelante absorbe l'appelée (écarts de 37 à 4 863 octets). Le pragma tient lieu de « appelée définie
  dans une autre unité » : il ne coupe aucune passe d'optimisation dans la fonction prouvée. Classe proposée :
  **admis** (règle « pragmas d'inlining admis » de common.txt), comme `inline_depth`.
- **17 zones inutiles** (le fichier compile à l'identique sans elles) : correctif proposé, les retirer. Liste :
  `TAdTitleMenu.cpp` 585-608, `TBoss2Mine.cpp` 36, `TBoss3VoloptP02.cpp` 58, `TEndingScene.cpp` 161-231,
  `TLoadCtrl.cpp` 199-277, `TLobby.cpp` 1879-1896, 1971-1998, 2000-2037, `TNpcPlayer.cpp` 2115,
  `TObjEneBm3Fly.cpp` 47, `TObjEneMe1Canadin.cpp` 828-848, `TObjEneRe7Berura.cpp` 862-889,
  `TQuestThread.cpp` 354-372, `TWindowSubItem.cpp` 567-794, `TWindowSubSymbolChat.cpp` 39, `gap_8C206CE0.cpp`
  10, `str_can_t_create_ADXT_BGM_d.cpp` 255-260. À refaire par fichier entier après retrait (deux zones d'un
  même fichier peuvent dépendre l'une de l'autre).
- `unit_8C0C3A68.cpp` 47 : sans le pragma, `motion_key_bsearch_inline` est aussi émise hors ligne et
  l'étiquette 8C0C3DBC devient ambiguë (`mw_compare.py` refuse le fichier). Nécessaire.

## Recensement des `volatile`

Champ identique, lignes hors commentaire (55). Aucun `volatile` dans `tests/mwshc/include`. « Sans » : écart
(octets) des fonctions qui tombent quand on retire ce seul `volatile` (copie au brouillon) ; les écarts de 1 à
5 octets des fonctions voisines viennent du décalage du pool.

### Admis

| Fichier | Lignes | Objet | Classe |
|---|---|---|---|
| `units/gap_8C0422CC.cpp` | 399 | registre 0xA05F8050 | matériel |
| `shc/sg_dpldr.c` | 54 | registre 0xA05F811C | matériel |
| `shc/sh4scif.c` | 62-74 (13) | registres SCIF, ICR, IPRC | matériel |
| `shc/mdm_scif_isr.c` | 28-34 (7) | registres SCIF | matériel |
| `shc/mdm_scif_hw.c` | 41-45 (5) | registres SCIF, ICR, IPRC | matériel |
| `shc/mdm_scif_api.c` | 47-52 (6) | registres SCIF | matériel |
| `shc/hitachi_libc.c` 28, `hitachi_libc_2.c` 52, `hitachi_libc_fmtin.c` 27, `hitachi_libc_fmtout.c` 42, `hitachi_libc_log10.c` 20, `hitachi_libc_xcvt3.c` 42, `hitachi_libc_strtol.c` 16 | 7 | `errno` / `_errno` | `errno` (celui de `strtol` est inutile : 1/1 sans lui) |
| `shc/mdm_scif_isr.c` 39, `shc/mdm_scif_api.c` 77, 78 | 3 | `mdm_scif_rx_error`, `mdm_scif_tx_error` (écrits par les gestionnaires d'interruption de `mdm_scif_isr.c`) | interruption ; nécessaires (jusqu'à 163 octets) |
| `shc/mdm_scif_isr.c` 40, `shc/mdm_scif_hw.c` 49 | 2 | `scif_brr_shadow` (« écrit sous interruption », en-tête de `mdm_scif_isr.c`) | interruption ; nécessaires (jusqu'à 163) |
| `shc/ppp_dhc.c` 93 | 1 | `dhc_state` (lu par le rappel UDP 8C1FA75C) | rappel réseau ; nécessaire (24 fonctions, jusqu'à 394) |
| `shc/ppp_dhc.c` 107 (`dhc_reply_pending`) | 1 | écrit par le rappel UDP 8C1FA75C | rappel réseau ; nécessaire |

### À vérifier

| Fichier:ligne | Fonctions | Objet | Sans | Lecture | Correctif proposé |
|---|---|---|---|---|---|
| `units/TTcpSocket.cpp`:257 | 8C010934 `TTcpSocket::close` | `socket_call_busy` (8C472CA8) | 96 | drapeau posé à 1, 1, puis 0 autour de `AT_apiCall` ; lu par `main_loop_run_frame_with_disc_check` (autre contexte d'exécution) ; sans `volatile`, la seconde écriture de 1 disparaît | garder (drapeau partagé, proche d'une variable d'interruption) ; à trancher |
| `shc/ppp_dhc.c`:107 (`dhc_retry_state`) | `dhc_init`, `dhc_start`, `dhc_poll` | état de reprise | jusqu'à 302 | ordre des écritures gardé ; aucun écrivain sous rappel trouvé dans les preuves | à trancher (comme P9.445) |
| `shc/mdm_scif_api.c`:79 | 11 fonctions dont 8C205418, 8C20551E | `mdm_scif_last_status` (copie d'un registre SCIF) | jusqu'à 138 | chaque écriture gardée ; écrit hors interruption | à trancher |
| `shc/ask_sysdic.c`:438 | 8C1F7FE4 `ask_dic_lookup_exact` | locale `char * volatile k` (copie de `key`) | 167 | `key` rangé en pile à l'entrée, relu avant `strncpy` | `char *k;` puis `&k;` avant ou après `k = key;` : MATCH, 28/28 (P9.460) |
| `shc/dricas_fstream.c`:116 | 8C239D96 `fstream_write` | paramètre `volatile int fd` | 28 | `fd` rangé en pile, relu après le `jsr` (relecture morte) | `int fd` et `&fd;` avant ou après l'appel : MATCH, 6/6 (P9.84 « à vérifier ») |
| `shc/mdm_scif_api.c`:510 | 8C20594C `mdm_scif_hangup` | locale `volatile char dummy` (puits de `dummy = SCFTDR2`) | 490 | chaque écriture du puits gardée | `char dummy;` et `&dummy;` en tête du corps : MATCH, 19/19 |
| `shc/sh4scif.c`:115 | 8C23C114 `scif_open` | compteur d'attente `volatile Sint32 i` | 66 | boucles de 0x80000 tours gardées | `Sint32 i;` et `&i;` : MATCH, 11/11 |
| `shc/mdm_scif_isr.c`:47 | 8C2063AC `scif_set_baud_rate` | compteur d'attente `volatile int i` | 34 | idem | `&i;` : MATCH, 5/5 |
| `shc/mdm_scif_hw.c`:58 | 8C206228 `mdm_scif_hw_init` | compteur d'attente `volatile int i` | 215 | idem | `&i;` : MATCH, 2/2 |

Les six corrections de locale ou de paramètre sont des écritures au brouillon : je n'ai pas modifié ces
fichiers (hors chantier). Chacune demande le commentaire d'une lecture morte (`&x;`, P9.460) sur sa ligne.

## Points à trancher

1. **`auto_inline off` et `dont_inline on`** : classer « admis » (pragmas d'inlining, aucune passe coupée) ?
   Retirer les 17 zones inutiles ?
2. **Compteurs d'attente** (`volatile int i` dans trois boucles de 0x80000 tours) : idiome d'origine
   plausible pour une attente matérielle, mais pas un registre. `&i;` donne les mêmes octets. Garder
   `volatile` (admis comme attente matérielle) ou passer à `&i;` ?
3. **`ask_dic_lookup_exact`, `fstream_write`, `mdm_scif_hangup`** : `volatile` artificiel dans une `@addr`
   (CLAUDE.md le refuse). Correctifs `&x;` prêts (P8.2762) ; à verser par l'agent principal.
4. **Globales sans écrivain sous interruption connu** : `dhc_retry_state`, `mdm_scif_last_status`,
   `socket_call_busy`. Nécessaires ; admises seulement si l'on accepte « état partagé avec un rappel ».
5. **Notes de `symbols/proofs.csv`** (je n'y touche pas) : les lignes 8C1A9044, 8C1A92FC et 8C12073C citent
   encore `opt_common_subs off`. Remplacer par `appeles en int P8.2760` (8C1A9044, 8C1A92FC) et
   `0 < register_index P8.2761` (8C12073C). Aucune ligne à retirer.

## Écarts aux consignes

- Aucun. Pas de `permute.py` (inutile). Aucun pragma, `volatile`, `@flags`, structure locale ni écriture morte
  ajoutés dans mes deux fichiers. Trois prototypes d'appelés changés (`long` → `int`), locaux au fichier.
- La spec (docs/230) parlait de « quatre fichiers du jeu » avec un `#pragma opt_*` : il n'y en avait que deux
  (`TWindowSubTechnique.cpp`, `TObjNpcBase.cpp`), six lignes.

## Auto-contrôle

20 éléments tirés au hasard (graine 2026) parmi les lignes des tableaux de recensement, relus contre le
fichier (ligne, pragma ou `volatile`, verdict refait par la copie au brouillon) : voir ci-dessous.

- Tirage : 14 zones de pragma et 6 `volatile` (`random.Random(2026).sample`, 20 parmi 101 essais).
- Ligne relue dans le fichier : **20/20** portent bien le pragma ou le `volatile` annoncé.
- Verdict refait (copie au brouillon recompilée une seconde fois) : **20/20** identiques au premier passage
  (même compte de fonctions, mêmes fonctions qui tombent, mêmes écarts).
- Les trois preuves : `tools/run_proofs.sh` sur les deux fichiers, 0 échec ; `grep` de `opt_` dans
  `tests/mwshc` hors commentaires : aucun pragma.
