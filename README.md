# pso-v2-decomp

Tentative de décompilation de **Phantasy Star Online Ver.2** pour Dreamcast
(version USA, code newserv `2OEF`).

Objectif actuel : une décompilation **documentée et non-matching**. Chaque
fonction est identifiée, nommée et typée autant que possible, et le C produit
par Ghidra est lisible. Le compilateur d'origine (`mwshc` 2.4) est identifié et
sert à **vérifier** des hypothèses par recompilation ([docs/11](docs/11-mwshc-verification.md)).
La décompilation *matching* complète n'est pas l'objectif premier (un projet PAL s'y consacre,
[docs/10](docs/10-pal-project.md)), mais elle progresse fonction par fonction depuis la phase 6
([docs/24](docs/24-matching.md)) : chaque fonction recompilée à l'octet prouve ses noms et types.

Ce dépôt s'appuie sur le travail de `../pso-solo-enhancement` (dumps RAM,
sessions de reverse engineering, notes newserv).

## Avancement

<!-- progress:begin -->
_Mesure `rebuild` du 2026-12-11 (`tools/progress.py`, d'après `symbols/coverage-history.csv`)._

| | Fonctions | % | Octets de code | % |
|---|---:|---:|---:|---:|
| Fonctions détectées (jeu + SDK) | 20 087 | 100 % | 2 604 358 | 100 % |
| … nommées | 20 062 | 99,9 % | 2 600 750 | 99,9 % |
| … dont nom sémantique (rôle connu) | 20 023 | 99,7 % |  |  |
| … avec signature (prototype) | 19 498 | 97,1 % |  |  |
| Fonctions du jeu (hors SDK et runtime) | 13 928 | 100 % | 1 815 634 | 100 % |
| … recompilées à l'octet avec `mwshc` | 13 886 | 99,7 % | 1 794 488 | 98,8 % |
| Unités de traduction complètes | 1 174 |  |  |  |

« Nommées » compte tout nom autre que `FUN_` (structurel compris). Les octets recompilés sont rapportés aux octets des fonctions du jeu, le SDK Katana étant une bibliothèque compilée à part (Hitachi SHC).
<!-- progress:end -->

## État (fin de la phase 66, 2026-10-30)

| | |
|---|---|
| Image de référence | dump RAM `pso-ram.bin` (`8C000000–8C5DDC20`). Le code est identique à l'image décodée depuis le disque ([15](docs/15-disc-image.md)) ; les 22 autres dumps portent des patchs client newserv, leur état d'exécution n'est pas une référence ([84](docs/84-newserv-patched-dumps.md), [85](docs/85-dumps-audit.md)) |
| Compilateur | **Metrowerks CodeWarrior for Dreamcast `mwshc` 2.4** (`certain`) ; niveau d'optimisation selon l'unité : `-O2` (handlers 6x) à `-O3`/`-O4` (`TObject`) |
| Fonctions | 20 009 détectées, 19 975 nommées (**99,8 %**, 99,8 % des octets), dont 19 936 avec un nom sémantique ; 30 `FUN_` restants, en impasse ([133](docs/133-residue-3.md)) ; îlots tiers nommés par appariement instruction par instruction ([63](docs/63-islands-integration.md)) puis par lecture, avec la documentation du SDK ([67](docs/67-islands-reading.md)) ; tables de chargement et de libération lues ([74](docs/74-game-residue.md)) ; états d'IA des ennemis et des boss ([79](docs/79-enemy-states.md), [94](docs/94-states-roles.md)) ; zone SDK appariée aussi aux bibliothèques R11b et 2.00J, puis instruction par instruction et par lecture ([81](docs/81-sdk-residue-2.md)) ; chargeur MAINANA traité en données ([88](docs/88-residue-2.md)) |
| Classes C++ | 1 147 vtables (1 138 nommées, dont 244 par analyse [46](docs/46-class-names.md), [55](docs/55-classes-slots.md), [65](docs/65-classes-slots-2.md), [71](docs/71-classes-slots-3.md), [75](docs/75-open-points.md), [82](docs/82-classes-slots-4.md), [95](docs/95-classes-slots-5.md)), 1 110 layouts de classes (`TObject` = 0x20) et 28 classes hors `TObject` ([86](docs/86-non-tobject-classes.md)), 6 679 champs nommés ([92](docs/92-field-roles-9.md), [96](docs/96-field-roles-10.md), [100](docs/100-field-roles-11.md), [104](docs/104-field-roles-12.md), [108](docs/108-field-roles-13.md), [115](docs/115-field-roles-14.md), [121](docs/121-field-roles-15.md)) ([76](docs/76-field-roles-7.md), [83](docs/83-field-roles-8.md)) |
| Types et données | 224 structures réseau, 19 354 signatures (96,7 %, [72](docs/72-signatures-3.md), types précisés [77](docs/77-type-precision.md), [90](docs/90-signatures-4.md), [99](docs/99-signatures-5.md), [103](docs/103-signatures-6.md), [107](docs/107-signatures-7.md), [119](docs/119-signatures-8.md), [125](docs/125-signatures-9.md), [129](docs/129-signatures-10.md), [137](docs/137-signatures-11.md), [141](docs/141-signatures-12.md), [143](docs/143-signatures-13.md)) (dont 14 variadiques déclarées [60](docs/60-varargs.md)) ; convention d'appel qui conserve FPSCR posée sur 19 676 fonctions et 3 524 appels indirects ([62](docs/62-fpscr-render.md), [69](docs/69-proof-feedback-3.md)) (tirées des preuves à l'octet [43](docs/43-proof-feedback.md), des en-têtes du Katana SDK [48](docs/48-typed-pointers-2.md) ou de l'analyse de flux SH-4 [30](docs/30-signatures.md)), 5 693 paramètres pointeurs typés, 50 structures du SDK, 5 899 globales (dont 1 214 du SDK tirées des relocations, [111](docs/111-globals-3.md) ; jeu et statiques du SDK, [113](docs/113-globals-4.md), [117](docs/117-globals-5.md), [123](docs/123-globals-6.md), [127](docs/127-globals-7.md), [131](docs/131-globals-8.md), [135](docs/135-globals-9.md), [139](docs/139-globals-10.md), [145](docs/145-globals-11.md), [146](docs/146-globals-12.md), [148](docs/148-globals-rename.md), [150](docs/150-globals-13.md), [152](docs/152-globals-14.md), [154](docs/154-globals-15.md), [156](docs/156-globals-16.md) ; 98,3 % des accès `DAT_` couverts ; fichiers de paramètres, modèles 3D par classe, partie en cours, lobby, règles de combat), 77 tables de données typées |
| Recompilation à l'identique | **13 886 fonctions**, **1 174 unités de traduction complètes**, 98,84 % des octets du jeu ; îlots SHC tiers comptés à part : 1 157 fonctions sur 1 188 (92,50 % de leurs octets ; 53 prouvées par des bibliothèques Hitachi, Katana SDK et NETSDK104, [233](docs/233-near-10.md), dont 31 prouvées par les bibliothèques du Katana SDK, [226](docs/226-near-3.md)) ; `sdk_text` : 4 756 fonctions sur 4 924 identiques à l'octet aux bibliothèques du kit, R10.1, R11b et NETSDK104 (96,76 % des octets ; ancrage des fonctions courtes, code statique de tête, ordre du lien, [227](docs/227-near-4.md), [228](docs/228-near-5.md), [230](docs/230-near-7.md), [231](docs/231-near-8.md), [232](docs/232-near-9.md), [233](docs/233-near-10.md), [234](docs/234-near-11.md)) ; indicateur séparé `sdk_equiv` : 12 autres fonctions de `sdk_text` identiques à leur membre à appels et littéraux vérifiés par nom ou par base de section près (0,24 % des octets, jamais ajoutées à `sdk_matched`, [236 lot 3](docs/236-near-13-lot3.md), [237 lot 3](docs/237-near-14-lot3.md), [238 lot 4](docs/238-artifices-1-lot4.md)) ; indicateur séparé `sdk_src` : 137 fonctions de `sdk_text` prouvées par une source C compilée par SHC (1,67 % des octets, [239](docs/239-sdksrc-1.md), [240](docs/240-sdksrc-2.md), [241](docs/241-sdksrc-3.md)), 14 contre-épreuves ; trois compilateurs Metrowerks et Hitachi SHC choisis par fichier ([50](docs/50-toolchain-search.md), [64](docs/64-units-7.md), [70](docs/70-units-8.md), [73](docs/73-units-9.md), [78](docs/78-units-10.md), [80](docs/80-units-11.md), [87](docs/87-units-12.md), [91](docs/91-units-13.md), [93](docs/93-units-14.md), [97](docs/97-units-15a.md), [98](docs/98-units-15b.md), [101](docs/101-units-16a.md), [102](docs/102-units-16b.md), [105](docs/105-units-17a.md), [106](docs/106-units-17b.md), [109](docs/109-units-18.md), [112](docs/112-units-19.md), [114](docs/114-units-20.md), [116](docs/116-units-21.md), [118](docs/118-units-22.md), [120](docs/120-units-23.md), [122](docs/122-units-24.md), [124](docs/124-units-25.md), [126](docs/126-units-26.md), [128](docs/128-units-27.md), [130](docs/130-units-28.md), [132](docs/132-units-29.md), [134](docs/134-units-30.md), [136](docs/136-units-31.md), [138](docs/138-units-32.md), [140](docs/140-units-33.md), [142](docs/142-units-34.md), [144](docs/144-units-35.md), [147](docs/147-units-37.md), [149](docs/149-units-39.md), [151](docs/151-units-41.md), [153](docs/153-units-43.md), [155](docs/155-units-45.md), [157](docs/157-units-47.md), [158](docs/158-units-49.md), [159](docs/159-units-51.md), [160](docs/160-units-53.md), [161](docs/161-units-55.md), [162](docs/162-units-56.md), [163](docs/163-units-57.md), [164](docs/164-units-58.md), [165](docs/165-units-59.md), [166](docs/166-units-60.md), [167](docs/167-units-61.md), [168](docs/168-units-62.md), [169](docs/169-units-63.md), [170](docs/170-units-64.md), [171](docs/171-units-65.md), [172](docs/172-units-66.md), [173](docs/173-units-67.md), [174](docs/174-units-68.md), [175](docs/175-units-69.md), [176](docs/176-units-70.md), [177](docs/177-units-71.md), [178](docs/178-units-72.md), [179](docs/179-units-73.md), [180](docs/180-units-74.md), [181](docs/181-units-75.md), [182](docs/182-units-76.md), [183](docs/183-units-77.md), [184](docs/184-units-78.md), [185](docs/185-units-79.md), [186](docs/186-units-80.md), [187](docs/187-units-81.md), [188](docs/188-units-82.md), [189](docs/189-units-83.md), [190](docs/190-units-84.md), [191](docs/191-units-85.md), [192](docs/192-units-86.md), [193](docs/193-units-87.md), [194](docs/194-units-88.md), [195](docs/195-units-89.md), [196](docs/196-units-90.md), [197](docs/197-units-91.md), [198](docs/198-units-92.md), [199](docs/199-units-93.md), [200](docs/200-units-94.md), [201](docs/201-units-95.md), [202](docs/202-units-96.md), [203](docs/203-units-97.md), [204](docs/204-units-98.md), [205](docs/205-veille-decomp-dreamcast.md), [206](docs/206-units-99.md), [207](docs/207-units-100.md)) ; contrôle preuves ↔ symboles à chaque reconstruction, 0 contradiction ([89](docs/89-proof-consistency.md)) ; patterns du compilateur : [45](docs/45-codegen-patterns.md) (≈ 120 patterns) |
| Sources | `build/src/` : 934 unités de traduction reconstituées ; 95,4 % des fonctions classées (classe, thème, unité, SDK) |
| Historique de couverture | `symbols/coverage-history.csv` |

La spécification et le plan de chaque phase sont dans `specs/` (speckit). Les principes du
projet sont dans `.specify/memory/constitution.md`.

## Démarrage rapide

```bash
tools/rebuild.sh               # reconstruit baserom, symboles, projet Ghidra et export C
less build/src/INDEX.md        # arborescence de sources navigable (classes, modules, SDK)
```

Prérequis : Ghidra ≥ 12 dans `/opt/ghidra`, Java 21, Python 3 + numpy, binutils SH
(`sh-elf-*`), les dumps dans `dumps/` (versionnés), dc-re-ghidra dans
`tools/external/dc-re-ghidra`, et `gcc -m32` pour `check_types.py`. En option, pour vérifier par
recompilation : `mwshc` et wibo dans `tools/external/` (ignoré par git ; provenance dans `docs/journal.md` au 2026-11-27 et dans [11](docs/11-mwshc-verification.md)).

## Documentation

**Bilan du projet** : [docs/243-bilan-projet.md](docs/243-bilan-projet.md). **Pour patcher le binaire en SH-4** : commencer par [docs/arch/](docs/arch/README.md) (architecture du moteur, du réseau et du jeu, index « modifier X → regarder Y », guide de patch SH-4 ; phase 138).

Ordre de lecture :

1. [00-tools](docs/00-tools.md) — outils présents, manquants, et ce qu'ils débloquent
2. [01-source-image](docs/01-source-image.md) — d'où vient le binaire, et pourquoi ce dump
3. [02-memory-map](docs/02-memory-map.md) — carte mémoire de l'image
4. [03-classes-rtti](docs/03-classes-rtti.md) — classes C++, vtables, nommage des méthodes
5. [04-pipeline](docs/04-pipeline.md) — pipeline reproductible et formats de fichiers
6. [05-class-hierarchy](docs/05-class-hierarchy.md) — origine des noms de classe, arbre d'héritage
7. [06-semantic-names](docs/06-semantic-names.md) — noms de méthodes tirés de pso-gc
8. [07-compiler](docs/07-compiler.md) — identification du compilateur
9. [08-types](docs/08-types.md) — structures et signatures
10. [09-codewarrior-search](docs/09-codewarrior-search.md) — où trouver CodeWarrior for Dreamcast
11. [10-pal-project](docs/10-pal-project.md) — le projet de décompilation PAL existant
12. [11-mwshc-verification](docs/11-mwshc-verification.md) — vérification du compilateur par recompilation
13. [12-function-names](docs/12-function-names.md) — noms des fonctions non virtuelles (tables de création…)
14. [13-globals](docs/13-globals.md) — variables globales typées
15. [14-proofs](docs/14-proofs.md) — suite de preuves par recompilation
16. [15-disc-image](docs/15-disc-image.md) — décodage de l'exécutable depuis le disque
17. [16-sdk-libraries](docs/16-sdk-libraries.md) — nommage exact du SDK Katana
18. [17-class-layouts](docs/17-class-layouts.md) — layouts des classes, en-tête TObject
19. [18-source-tree](docs/18-source-tree.md) — arborescence de sources navigable
20. [19-open-points](docs/19-open-points.md) — points ouverts soldés, bornes de fonctions
21. [20-field-names](docs/20-field-names.md) — noms des champs de classes
22. [21-data-tables](docs/21-data-tables.md) — tables de données typées
23. [22-translation-units](docs/22-translation-units.md) — unités de traduction reconstituées
24. [23-name-propagation](docs/23-name-propagation.md) — propagation contrôlée des noms
25. [24-matching](docs/24-matching.md) — recompilation à l'identique à grande échelle
26. [25-analysis-names](docs/25-analysis-names.md) — fonctions nommées par lecture du code
27. [26-field-roles](docs/26-field-roles.md) — rôles des champs
28. [27-globals](docs/27-globals.md) — globales du jeu et fichiers de paramètres
29. [28-units](docs/28-units.md) — unités de traduction recompilées en entier
30. [29-analysis-names-2](docs/29-analysis-names-2.md) — noms par lecture, deux lecteurs
31. [30-signatures](docs/30-signatures.md) — prototypes inférés par analyse de flux
32. [31-units-2](docs/31-units-2.md) — unités recompilées (suite), blocage de l'ordre de `this`
33. [32-analysis-names-3](docs/32-analysis-names-3.md) — noms par lecture, lecteurs C et D
34. [33-field-roles-2](docs/33-field-roles-2.md) — rôles des champs (suite)
35. [34-typed-pointers](docs/34-typed-pointers.md) — pointeurs typés dans les prototypes
36. [35-globals-2](docs/35-globals-2.md) — globales (suite)
37. [36-units-3](docs/36-units-3.md) — unités recompilées (troisième lot)
38. [37-analysis-names-4](docs/37-analysis-names-4.md) — noms par lecture, lecteurs E et F
39. [38-field-roles-3](docs/38-field-roles-3.md) — rôles des champs (troisième lot)
40. [39-sdk-residue](docs/39-sdk-residue.md) — résidu du SDK nommé par analyse
41. [40-units-4](docs/40-units-4.md) — unités recompilées (quatrième lot)
42. [41-analysis-names-5](docs/41-analysis-names-5.md) — noms par lecture, lecteurs G et H
43. [42-slot-names](docs/42-slot-names.md) — rôles des slots virtuels
44. [43-proof-feedback](docs/43-proof-feedback.md) — retour des preuves dans les symboles
45. [44-field-roles-4](docs/44-field-roles-4.md) — rôles des champs (quatrième lot)
46. [46-class-names](docs/46-class-names.md) — classes anonymes nommées
47. [47-analysis-names-6](docs/47-analysis-names-6.md) — noms par lecture, lecteurs I et J
48. [48-typed-pointers-2](docs/48-typed-pointers-2.md) — pointeurs typés, structures et prototypes du SDK
49. [49-slots-units](docs/49-slots-units.md) — slots restants et unités (phase 11)
50. [50-toolchain-search](docs/50-toolchain-search.md) — recherche des compilateurs et du SDK
51. [52-units-5](docs/52-units-5.md) — unités par compilateur (phase 12)
52. [53-analysis-names-7](docs/53-analysis-names-7.md) — noms par lecture, lecteurs K et L
53. [54-field-roles-5](docs/54-field-roles-5.md) — rôles des champs (cinquième lot)
54. [55-classes-slots](docs/55-classes-slots.md) — classes et slots restants
55. [56-proof-feedback-2](docs/56-proof-feedback-2.md) — retour des preuves, SDK récent
56. [57-units-6](docs/57-units-6.md) — unités (phase 13)
57. [58-analysis-names-8](docs/58-analysis-names-8.md) — noms par lecture, lecteurs M et N (réservoir épuisé)
58. [59-bounds-units-names](docs/59-bounds-units-names.md) — débuts par pointeurs de données, unités prouvées, trous nommés
59. [60-varargs](docs/60-varargs.md) — fonctions variadiques dans Ghidra
60. [61-kochise-docs](docs/61-kochise-docs.md) — documentation du SDK (dépôt Kochise), îlots tiers
61. [62-fpscr-render](docs/62-fpscr-render.md) — convention d'appel FPSCR, rendu Ghidra
62. [63-islands-integration](docs/63-islands-integration.md) — îlots tiers et zone SDK intégrés
63. [64-units-7](docs/64-units-7.md) — unités (phase 14)
64. [65-classes-slots-2](docs/65-classes-slots-2.md) — slots et classes (phase 14)
65. [66-flycast-setup](docs/66-flycast-setup.md) — installer Flycast avec GDB, transférer la configuration, VMU Pro, personnage de test
66. [67-islands-reading](docs/67-islands-reading.md) — îlots tiers nommés par lecture (PPP/TCP, Dricas/SSL, kana-kanji)
67. [68-field-roles-6](docs/68-field-roles-6.md) — rôles des champs (sixième lot)
68. [69-proof-feedback-3](docs/69-proof-feedback-3.md) — retour des preuves, FPSCR des appels indirects, `(this, ...)`
69. [70-units-8](docs/70-units-8.md) — unités (phase 15)
70. [71-classes-slots-3](docs/71-classes-slots-3.md) — derniers slots et classes (phase 15)
71. [72-signatures-3](docs/72-signatures-3.md) — signatures (troisième lot), règles calibrées sur les preuves
72. [73-units-9](docs/73-units-9.md) — unités (phase 16)
73. [74-game-residue](docs/74-game-residue.md) — reliquat des fonctions du jeu, lecture approfondie
74. [75-open-points](docs/75-open-points.md) — points ouverts de la phase 15, `(this, ...)`, FPSCR, classes de rôle
75. [76-field-roles-7](docs/76-field-roles-7.md) — rôles des champs (septième lot)
76. [77-type-precision](docs/77-type-precision.md) — précision des types des signatures
77. [78-units-10](docs/78-units-10.md) — unités (phase 17)
78. [79-enemy-states](docs/79-enemy-states.md) — états d'IA des ennemis et des boss, noms promus
79. [80-units-11](docs/80-units-11.md) — unités (phase 18), éditeurs de débogage
80. [81-sdk-residue-2](docs/81-sdk-residue-2.md) — reliquat de la zone SDK, appariement et lecture
81. [82-classes-slots-4](docs/82-classes-slots-4.md) — classes de rôle, `this` des classes hors `TObject`
82. [83-field-roles-8](docs/83-field-roles-8.md) — rôles des champs (huitième lot)
83. [84-newserv-patched-dumps](docs/84-newserv-patched-dumps.md) — dumps pris sous newserv avec des patchs : portée et limites
84. [85-dumps-audit](docs/85-dumps-audit.md) — audit des faits tirés des dumps (vierge, patché, indépendant)
85. [86-non-tobject-classes](docs/86-non-tobject-classes.md) — classes hors `TObject` : dispositions et `this` typé
86. [87-units-12](docs/87-units-12.md) — unités (phase 19), éditeurs et `__sinit`
87. [88-residue-2](docs/88-residue-2.md) — reliquats : chargeur MAINANA, runtime, `__sinit`
88. [89-proof-consistency](docs/89-proof-consistency.md) — cohérence preuves ↔ symboles (contrôle outillé)
89. [90-signatures-4](docs/90-signatures-4.md) — signatures (quatrième lot), familles de slots
90. [91-units-13](docs/91-units-13.md) — unités (phase 20)
91. [92-field-roles-9](docs/92-field-roles-9.md) — rôles des champs (neuvième lot), classes de jeu
92. [93-units-14](docs/93-units-14.md) — unités (phase 21), `TAdVmuSaveCheck`, héritage multiple
93. [94-states-roles](docs/94-states-roles.md) — états d'ennemis, rôles restants, modem
94. [95-classes-slots-5](docs/95-classes-slots-5.md) — vtables de rôle (phase 21)
95. [96-field-roles-10](docs/96-field-roles-10.md) — rôles des champs (dixième lot)
96. [97-units-15a](docs/97-units-15a.md) — unités (phase 22), première moitié du jeu
97. [98-units-15b](docs/98-units-15b.md) — unités (phase 22), seconde moitié du jeu
98. [99-signatures-5](docs/99-signatures-5.md) — signatures (cinquième lot)
99. [100-field-roles-11](docs/100-field-roles-11.md) — champs, graine `handler-flow`, méthodes d'aide
100. [101-units-16a](docs/101-units-16a.md) — unités (phase 23), première moitié du jeu
101. [102-units-16b](docs/102-units-16b.md) — unités (phase 23), seconde moitié du jeu
102. [103-signatures-6](docs/103-signatures-6.md) — signatures (sixième lot), tables de `switch`
103. [104-field-roles-12](docs/104-field-roles-12.md) — rôles des champs (douzième lot)
104. [105-units-17a](docs/105-units-17a.md) — unités (phase 24), première moitié du jeu
105. [106-units-17b](docs/106-units-17b.md) — unités (phase 24), seconde moitié du jeu
106. [107-signatures-7](docs/107-signatures-7.md) — signatures (septième lot), appels virtuels
107. [108-field-roles-13](docs/108-field-roles-13.md) — rôles des champs (treizième lot), champs partagés entre états
108. [109-units-18](docs/109-units-18.md) — unités (phase 25), travail interrompu finalisé par l'agent principal
109. [111-globals-3](docs/111-globals-3.md) — globales (troisième lot), relocations du SDK, écrivains et lecteurs
110. [112-units-19](docs/112-units-19.md) — unités (phase 26)
111. [113-globals-4](docs/113-globals-4.md) — globales du jeu (quatrième lot), 55 % des accès couverts
112. [114-units-20](docs/114-units-20.md) — unités (phase 27), noms locaux des globales alignés
113. [115-field-roles-14](docs/115-field-roles-14.md) — rôles des champs (quatorzième lot)
114. [116-units-21](docs/116-units-21.md) — unités (phase 28)
115. [117-globals-5](docs/117-globals-5.md) — globales (cinquième lot), statiques du SDK, en-têtes de preuve alignés
116. [118-units-22](docs/118-units-22.md) — unités (phase 29)
117. [119-signatures-8](docs/119-signatures-8.md) — signatures (huitième lot), noms décorés, souches, retours
118. [120-units-23](docs/120-units-23.md) — unités (phase 30), tentative bornée sur l'impasse des registres de constructeur
119. [121-field-roles-15](docs/121-field-roles-15.md) — rôles des champs (quinzième lot), quads de menus, réservoir épuisé
120. [122-units-24](docs/122-units-24.md) — unités (phase 31), unités jamais tentées
121. [123-globals-6](docs/123-globals-6.md) — globales (sixième lot), tables de pointeurs de méthodes, Kamui, modem
122. [124-units-25](docs/124-units-25.md) — unités (phase 32), techniques
123. [125-signatures-9](docs/125-signatures-9.md) — signatures (neuvième lot), fraîcheur de fr0
124. [126-units-26](docs/126-units-26.md) — unités (phase 33), `TTecLuker`, `TTecCtrl`
125. [127-globals-7](docs/127-globals-7.md) — globales (septième lot), statiques des bibliothèques, noms des preuves
126. [128-units-27](docs/128-units-27.md) — unités (phase 34)
127. [129-signatures-10](docs/129-signatures-10.md) — signatures (dixième lot), arguments non lus
128. [130-units-28](docs/130-units-28.md) — unités (phase 35), LZSS, diagnostic des constructeurs `TOMineIcon`
129. [131-globals-8](docs/131-globals-8.md) — globales (huitième lot), tables de données exclues
130. [132-units-29](docs/132-units-29.md) — unités (phase 36)
131. [133-residue-3](docs/133-residue-3.md) — résidu de nommage (troisième lot), 91 des 121 `FUN_`
132. [134-units-30](docs/134-units-30.md) — unités (phase 37), base des armes `TItemWpnOn*`
133. [135-globals-9](docs/135-globals-9.md) — globales (neuvième lot), littéraux de chaîne, 90 % des accès
134. [136-units-31](docs/136-units-31.md) — unités (phase 38)
135. [137-signatures-11](docs/137-signatures-11.md) — signatures (onzième lot), grands cadres et `braf`
136. [138-units-32](docs/138-units-32.md) — unités (phase 39)
137. [139-globals-10](docs/139-globals-10.md) — globales (dixième lot), 92,7 % des accès
138. [140-units-33](docs/140-units-33.md) — unités (phase 40), fin de `TQuestListOnline`
139. [141-signatures-12](docs/141-signatures-12.md) — signatures (douzième lot), structures par valeur
140. [142-units-34](docs/142-units-34.md) — unités (phase 41), `TGStream`, démonstrations du titre
141. [143-signatures-13](docs/143-signatures-13.md) — signatures (treizième lot), structures de 8 octets par valeur
142. [144-units-35](docs/144-units-35.md) — unités (phase 42), menus du frontal, boucle principale
143. [145-globals-11](docs/145-globals-11.md) — globales (onzième lot), 94 % des accès
144. [146-globals-12](docs/146-globals-12.md) — globales (douzième lot), 96,5 % des accès, 280 noms de position à renommer
145. [147-units-37](docs/147-units-37.md) — unités (phase 44, essai de Sonnet)
146. [148-globals-rename](docs/148-globals-rename.md) — renommage par rôle de 152 globales de position
147. [149-units-39](docs/149-units-39.md) — unités (phase 46), partielles et trous
148. [150-globals-13](docs/150-globals-13.md) — globales (treizième lot), flottants retypés, 97 % des accès
149. [151-units-41](docs/151-units-41.md) — unités (phase 48), collisions, manettes
150. [152-globals-14](docs/152-globals-14.md) — globales (quatorzième lot), 97,5 % des accès
151. [153-units-43](docs/153-units-43.md) — unités (phase 50), fenêtres de saisie et de boutique, constructeurs compris
152. [154-globals-15](docs/154-globals-15.md) — globales (quinzième lot), noms des sources prouvées, 98 % des accès
153. [155-units-45](docs/155-units-45.md) — unités (phase 52), menu de démarrage, lecteur VM, écran de test
154. [156-globals-16](docs/156-globals-16.md) — globales (seizième lot), 98,3 % des accès
155. [157-units-47](docs/157-units-47.md) — unités (phase 54), plus aucune unité jamais tentée
156. [158-units-49](docs/158-units-49.md) — unités partielles (phase 55), fenêtres d'équipement et de techniques
157. [159-units-51](docs/159-units-51.md) — unités partielles (phase 56), générique de fin, recensement des fonctions jamais tentées
158. [160-units-53](docs/160-units-53.md) — unités partielles (phase 57), chat à symboles
159. [161-units-55](docs/161-units-55.md) — unités partielles (phase 58), courrier court, mag, Slicer
160. [162-units-56](docs/162-units-56.md) — unités partielles (phase 59), mag, plafond de la grotte, mine du boss 2
161. [163-units-57](docs/163-units-57.md) — unités partielles (phase 60), chat à symboles, Bm3Fly, Volopt
162. [164-units-58](docs/164-units-58.md) — unités partielles (phase 61), Volopt, techniques, écrans d'accueil
163. [165-units-59](docs/165-units-59.md) — unités partielles (phase 62), empreintes, palette d'actions, caméra de démo, papillon
164. [166-units-60](docs/166-units-60.md) — unités partielles (phase 63), effets de techniques, conteneur, caméra
165. [167-units-61](docs/167-units-61.md) — unités partielles (phase 64), tableau des quêtes, DarkGun, oiseau du boss 4
166. [168-units-62](docs/168-units-62.md) — unités partielles (phase 65), corde, magasins, recensement de 127 partielles
167. [169-units-63](docs/169-units-63.md) — unités partielles (phase 66), pièges, murs VS2, ennemis, accesseurs du modèle
168. [170-units-64](docs/170-units-64.md) — unités partielles (phase 67), quatre sous-agents en parallèle, plug-in R3 sur d'anciennes impasses ([lot 1](docs/170-units-64-lot1.md), [lot 2](docs/170-units-64-lot2.md), [lot 3](docs/170-units-64-lot3.md), [lot 4](docs/170-units-64-lot4.md))
169. [171-units-65](docs/171-units-65.md) — unités sans fichier d'unité (phase 68), six sous-agents en parallèle, 498 fonctions, usage mesuré ([lot 1](docs/171-units-65-lot1.md), [lot 2](docs/171-units-65-lot2.md), [lot 3](docs/171-units-65-lot3.md), [lot 4](docs/171-units-65-lot4.md), [lot 5](docs/171-units-65-lot5.md), [lot 6](docs/171-units-65-lot6.md))
170. [172-units-66](docs/172-units-66.md) — unités sans fichier d'unité (phase 69), 711 fonctions, `tools/permute.py` dans les lots ([lot 1](docs/172-units-66-lot1.md), [lot 2](docs/172-units-66-lot2.md), [lot 3](docs/172-units-66-lot3.md), [lot 4](docs/172-units-66-lot4.md), [lot 5](docs/172-units-66-lot5.md), [lot 6](docs/172-units-66-lot6.md))
171. [173-units-67](docs/173-units-67.md) — unités sans fichier d'unité (phase 70), 464 fonctions, unités plus grosses, reprise après limite d'usage ([lot 1](docs/173-units-67-lot1.md), [lot 2](docs/173-units-67-lot2.md), [lot 3](docs/173-units-67-lot3.md), [lot 4](docs/173-units-67-lot4.md), [lot 5](docs/173-units-67-lot5.md), [lot 6](docs/173-units-67-lot6.md))
172. [174-units-68](docs/174-units-68.md) — lots mixtes (phase 71) : reprises de la phase 70 et unités neuves, 215 fonctions, 4 unités ([lot 1](docs/174-units-68-lot1.md), [lot 2](docs/174-units-68-lot2.md), [lot 3](docs/174-units-68-lot3.md), [lot 4](docs/174-units-68-lot4.md), [lot 5](docs/174-units-68-lot5.md), [lot 6](docs/174-units-68-lot6.md))
173. [175-units-69](docs/175-units-69.md) — trois lots au lieu de six (phase 72) : six unités neuves, 233 fonctions, usage deux fois moindre ([lot 1](docs/175-units-69-lot1.md), [lot 2](docs/175-units-69-lot2.md), [lot 3](docs/175-units-69-lot3.md))
174. [176-units-70](docs/176-units-70.md) — quatre lots (phase 73) : 171 fonctions, `TRaderMapCore` et `TParticleAttract` complètes ([lot 1](docs/176-units-70-lot1.md), [lot 2](docs/176-units-70-lot2.md), [lot 3](docs/176-units-70-lot3.md), [lot 4](docs/176-units-70-lot4.md))
175. [177-units-71](docs/177-units-71.md) — quatre lots (phase 74) : huit unités neuves, 215 fonctions, 7,5 k jetons par fonction ([lot 1](docs/177-units-71-lot1.md), [lot 2](docs/177-units-71-lot2.md), [lot 3](docs/177-units-71-lot3.md), [lot 4](docs/177-units-71-lot4.md))
176. [178-units-72](docs/178-units-72.md) — finir les unités de la phase 74 (phase 75) : 138 fonctions, quatre unités à une ou deux fonctions de la fin ([lot 1](docs/178-units-72-lot1.md), [lot 2](docs/178-units-72-lot2.md), [lot 3](docs/178-units-72-lot3.md), [lot 4](docs/178-units-72-lot4.md))
177. [179-units-73](docs/179-units-73.md) — deux unités neuves par lot (phase 76) : 335 fonctions, 68,48 % des octets ([lot 1](docs/179-units-73-lot1.md), [lot 2](docs/179-units-73-lot2.md), [lot 3](docs/179-units-73-lot3.md), [lot 4](docs/179-units-73-lot4.md))
178. [180-units-74](docs/180-units-74.md) — grosses unités sans fichier propre (phase 77) : 384 fonctions, 71,41 % des octets ([lot 1](docs/180-units-74-lot1.md), [lot 2](docs/180-units-74-lot2.md), [lot 3](docs/180-units-74-lot3.md), [lot 4](docs/180-units-74-lot4.md))
179. [181-units-75](docs/181-units-75.md) — grosses unités, petites fonctions d'abord (phase 78) : 548 fonctions, 73,91 % des octets ([lot 1](docs/181-units-75-lot1.md), [lot 2](docs/181-units-75-lot2.md), [lot 3](docs/181-units-75-lot3.md), [lot 4](docs/181-units-75-lot4.md))
180. [182-units-76](docs/182-units-76.md) — cinq lots (phase 79) : 239 fonctions, 76,13 % des octets ([lot 1](docs/182-units-76-lot1.md), [lot 2](docs/182-units-76-lot2.md), [lot 3](docs/182-units-76-lot3.md), [lot 4](docs/182-units-76-lot4.md), [lot 5](docs/182-units-76-lot5.md))
181. [183-units-77](docs/183-units-77.md) — petites fonctions des unités ouvertes (phase 80) : 239 fonctions, trois unités complètes, 78,21 % des octets ([lot 1](docs/183-units-77-lot1.md), [lot 2](docs/183-units-77-lot2.md), [lot 3](docs/183-units-77-lot3.md), [lot 4](docs/183-units-77-lot4.md), [lot 5](docs/183-units-77-lot5.md))
182. [184-units-78](docs/184-units-78.md) — finir des unités ouvertes (phase 81) : 108 fonctions, quatre unités complètes, 79,72 % des octets ([lot 1](docs/184-units-78-lot1.md), [lot 2](docs/184-units-78-lot2.md), [lot 3](docs/184-units-78-lot3.md), [lot 4](docs/184-units-78-lot4.md), [lot 5](docs/184-units-78-lot5.md))
183. [185-units-79](docs/185-units-79.md) — Hitachi SHC et grosses fonctions mwshc (phase 82) : 76 fonctions dont 32 SHC, 81,20 % des octets ([lot 1](docs/185-units-79-lot1.md), [lot 2](docs/185-units-79-lot2.md), [lot 3](docs/185-units-79-lot3.md), [lot 4](docs/185-units-79-lot4.md), [lot 5](docs/185-units-79-lot5.md))
184. [186-units-80](docs/186-units-80.md) — îlots SHC (phase 83) : 238 fonctions SHC, 10,7 % des octets des îlots ([lot 1](docs/186-units-80-lot1.md), [lot 2](docs/186-units-80-lot2.md), [lot 3](docs/186-units-80-lot3.md), [lot 4](docs/186-units-80-lot4.md))
185. [187-units-81](docs/187-units-81.md) — deux lots SHC, deux lots mwshc (phase 84) : 75 fonctions, 81,81 % du jeu, 14,80 % des îlots SHC ([lot 1](docs/187-units-81-lot1.md), [lot 2](docs/187-units-81-lot2.md), [lot 3](docs/187-units-81-lot3.md), [lot 4](docs/187-units-81-lot4.md))
186. [188-units-82](docs/188-units-82.md) — deux lots SHC, deux lots mwshc (phase 85) : 109 fonctions, 83,07 % du jeu, 19,50 % des îlots SHC ([lot 1](docs/188-units-82-lot1.md), [lot 2](docs/188-units-82-lot2.md), [lot 3](docs/188-units-82-lot3.md), [lot 4](docs/188-units-82-lot4.md))
187. [189-units-83](docs/189-units-83.md) — deux lots SHC, deux lots mwshc (phase 86) : 64 fonctions, 83,78 % du jeu, 22,73 % des îlots SHC ([lot 1](docs/189-units-83-lot1.md), [lot 2](docs/189-units-83-lot2.md), [lot 3](docs/189-units-83-lot3.md), [lot 4](docs/189-units-83-lot4.md))
188. [190-units-84](docs/190-units-84.md) — deux lots SHC, deux lots mwshc (phase 87) : 59 fonctions, 84,73 % du jeu, 24,36 % des îlots SHC ([lot 1](docs/190-units-84-lot1.md), [lot 2](docs/190-units-84-lot2.md), [lot 3](docs/190-units-84-lot3.md), [lot 4](docs/190-units-84-lot4.md))
189. [191-units-85](docs/191-units-85.md) — deux lots SHC, deux lots mwshc (phase 88) : 66 fonctions, 85,33 % du jeu, 26,65 % des îlots SHC ([lot 1](docs/191-units-85-lot1.md), [lot 2](docs/191-units-85-lot2.md), [lot 3](docs/191-units-85-lot3.md), [lot 4](docs/191-units-85-lot4.md))
190. [192-units-86](docs/192-units-86.md) — deux lots SHC, deux lots mwshc (phase 89) : 42 fonctions, 86,07 % du jeu, 28,00 % des îlots SHC ([lot 1](docs/192-units-86-lot1.md), [lot 2](docs/192-units-86-lot2.md), [lot 3](docs/192-units-86-lot3.md), [lot 4](docs/192-units-86-lot4.md))
191. [193-units-87](docs/193-units-87.md) — deux lots SHC, deux lots mwshc (phase 90) : 34 fonctions, 86,33 % du jeu, 29,67 % des îlots SHC ([lot 1](docs/193-units-87-lot1.md), [lot 2](docs/193-units-87-lot2.md), [lot 3](docs/193-units-87-lot3.md), [lot 4](docs/193-units-87-lot4.md))
192. [194-units-88](docs/194-units-88.md) — cibles jamais tentées (phase 91) : 32 fonctions, 86,92 % du jeu, 30,52 % des îlots SHC ([lot 1](docs/194-units-88-lot1.md), [lot 2](docs/194-units-88-lot2.md), [lot 3](docs/194-units-88-lot3.md), [lot 4](docs/194-units-88-lot4.md))
193. [195-units-89](docs/195-units-89.md) — cibles jamais tentées, recensement strict (phase 92) : 46 fonctions, 87,19 % du jeu, 31,93 % des îlots SHC ([lot 1](docs/195-units-89-lot1.md), [lot 2](docs/195-units-89-lot2.md), [lot 3](docs/195-units-89-lot3.md), [lot 4](docs/195-units-89-lot4.md))
194. [196-units-90](docs/196-units-90.md) — cibles jamais tentées, suite (phase 93) : 32 fonctions dont `TWindowSubComCard::run_task` (4,4 Ko), 87,41 % du jeu, 33,70 % des îlots SHC ([lot 1](docs/196-units-90-lot1.md), [lot 2](docs/196-units-90-lot2.md), [lot 3](docs/196-units-90-lot3.md), [lot 4](docs/196-units-90-lot4.md))
195. [197-units-91](docs/197-units-91.md) — reprise des near proches (phase 94) : 30 fonctions (13 `near` du jeu levées sur 54), 87,62 % du jeu, 34,78 % des îlots SHC ([lot 1](docs/197-units-91-lot1.md), [lot 2](docs/197-units-91-lot2.md), [lot 3](docs/197-units-91-lot3.md), [lot 4](docs/197-units-91-lot4.md))
196. [198-units-92](docs/198-units-92.md) — déblocages ciblés (phase 95) : 25 fonctions, objet X.509 sous `-size`, 87,80 % du jeu, 36,73 % des îlots SHC ([lot 1](docs/198-units-92-lot1.md), [lot 2](docs/198-units-92-lot2.md), [lot 3](docs/198-units-92-lot3.md))
197. [199-units-93](docs/199-units-93.md) — déblocages ciblés, suite (phase 96) : 17 fonctions, `TObjEnePanarms` complète, balayage des options SHC, 87,86 % du jeu, 38,08 % des îlots SHC ([lot 1](docs/199-units-93-lot1.md), [lot 2](docs/199-units-93-lot2.md), [lot 3](docs/199-units-93-lot3.md))
198. [200-units-94](docs/200-units-94.md) — îlots SHC seulement (phase 97) : 43 fonctions SHC (X.509 entier, aiguillage ASK, DHCP), jeu inchangé à 87,86 %, 42,42 % des îlots SHC ([lot 1](docs/200-units-94-lot1.md), [lot 2](docs/200-units-94-lot2.md), [lot 3](docs/200-units-94-lot3.md))
199. [201-units-95](docs/201-units-95.md) — îlots SHC seulement, suite (phase 98) : 32 fonctions SHC (dictionnaire ASK, `near` modem et PPP, SSL 3), jeu inchangé à 87,86 %, 46,75 % des îlots SHC ([lot 1](docs/201-units-95-lot1.md), [lot 2](docs/201-units-95-lot2.md), [lot 3](docs/201-units-95-lot3.md))
200. [202-units-96](docs/202-units-96.md) — îlots SHC, reprise des `near` proches (phase 99) : 39 fonctions SHC (CHAP entier, `ask_dicfile.c`, MD2), jeu inchangé à 87,86 %, 49,47 % des îlots SHC ([lot 1](docs/202-units-96-lot1.md), [lot 2](docs/202-units-96-lot2.md), [lot 3](docs/202-units-96-lot3.md))
201. [203-units-97](docs/203-units-97.md) — îlots SHC, `near` proches (phase 100) : 21 fonctions SHC (`ask_display.c`, `ask_dicfile.c` entiers), jeu inchangé à 87,86 %, 51,03 % des îlots SHC ; rendement en chute (~310 k jetons par fonction) ([lot 1](docs/203-units-97-lot1.md), [lot 2](docs/203-units-97-lot2.md), [lot 3](docs/203-units-97-lot3.md))
202. [204-units-98](docs/204-units-98.md) — ASK seul, un lot (phase 101) : 8 fonctions SHC, jeu inchangé à 87,86 %, 51,31 % des îlots SHC ([lot 1](docs/204-units-98-lot1.md))
203. [205-veille-decomp-dreamcast](docs/205-veille-decomp-dreamcast.md) — veille sur les autres décompilations Dreamcast et l'autre décompilation de PSO Ver.2 (PAL) : options SHC cachées, recettes CodeWarrior
204. [206-units-99](docs/206-units-99.md) — jeu, recettes CodeWarrior (phase 102) : 35 fonctions du jeu (31 `near` levées ; De Morgan, CW18, `(void)v;`), **88,11 %** du jeu ([lot 1](docs/206-units-99-lot1.md), [lot 2](docs/206-units-99-lot2.md), [lot 3](docs/206-units-99-lot3.md))
205. [207-units-100](docs/207-units-100.md) — jeu, formes de la phase 102 (phase 103) : 19 fonctions du jeu, impasse fneg/float de `TObjAction` levée, **88,33 %** du jeu ([lot 1](docs/207-units-100-lot1.md), [lot 2](docs/207-units-100-lot2.md), [lot 3](docs/207-units-100-lot3.md))
206. [208-units-101](docs/208-units-101.md) — jeu, `near` restantes (phase 104) : 56 fonctions du jeu, structure relue sur l'image, **90,26 %** du jeu ([lot 1](docs/208-units-101-lot1.md), [lot 2](docs/208-units-101-lot2.md), [lot 3](docs/208-units-101-lot3.md))
207. [209-units-102](docs/209-units-102.md) — jeu, anciennes impasses (phase 105) : 237 fonctions du jeu, **95,96 %** du jeu ([lot 1](docs/209-units-102-lot1.md), [lot 2](docs/209-units-102-lot2.md), [lot 3](docs/209-units-102-lot3.md))
208. [210-units-103](docs/210-units-103.md) — jeu, dernières fonctions (phase 106) : 70 fonctions du jeu, **97,17 %** du jeu ([lot 1](docs/210-units-103-lot1.md), [lot 2](docs/210-units-103-lot2.md), [lot 3](docs/210-units-103-lot3.md))
209. [211-units-104](docs/211-units-104.md) — jeu, registres permutés (phase 107) : 24 fonctions du jeu, **97,69 %** du jeu ([lot 1](docs/211-units-104-lot1.md), [lot 2](docs/211-units-104-lot2.md))
210. [212-units-105](docs/212-units-105.md) — îlots SHC, lot d'essai à neuf (phase 108) : 72 fonctions, **62,50 %** des îlots ([lot 1](docs/212-units-105-lot1.md))
211. [213-units-106](docs/213-units-106.md) — îlots SHC, `near` restantes (phase 109) : 87 fonctions, **72,48 %** des îlots ([lot 1](docs/213-units-106-lot1.md), [lot 2](docs/213-units-106-lot2.md), [lot 3](docs/213-units-106-lot3.md))
212. [214-units-107](docs/214-units-107.md) — îlots SHC, petits écarts (phase 110) : 15 fonctions, **74,54 %** des îlots ([lot 1](docs/214-units-107-lot1.md), [lot 2](docs/214-units-107-lot2.md))
213. [215-units-108](docs/215-units-108.md) — jeu, dernières `near` (phase 111) : 15 fonctions, **98,27 %** du jeu ([lot 1](docs/215-units-108-lot1.md), [lot 2](docs/215-units-108-lot2.md), [lot 3](docs/215-units-108-lot3.md), [lot 4](docs/215-units-108-lot4.md))
214. [216-bounds-1](docs/216-bounds-1.md) — débuts de fonction manquants (phase 112) : 22 fonctions SHC ajoutées à la base, 15 prouvées ; 572 corps tronqués par les tables de saut ([lot 1](docs/216-bounds-1-lot1.md), [lot 2](docs/216-bounds-1-lot2.md))
215. [217-jumptables-1](docs/217-jumptables-1.md) — tables de saut (phase 113) : 499 tables lues dans l'image et appliquées à Ghidra ; corps tronqués 62 → 3 ([lot 1](docs/217-jumptables-1-lot1.md))
216. [218-jumptables-2](docs/218-jumptables-2.md) — tables de saut, suite (phase 114) : faux début supprimé, 25 tables SDK, contrôle des corps `check_bodies.py` ([lot 1](docs/218-jumptables-2-lot1.md))
217. [219-mutability-1](docs/219-mutability-1.md) — mutabilité (phase 115) : variables de RAM marquées constantes rendues au décompilateur, 49 fonctions mieux lues ([lot 1](docs/219-mutability-1-lot1.md))
218. [220-decomp-warnings-1](docs/220-decomp-warnings-1.md) — avertissements du décompilateur (phase 116) : bruit FPSCR retiré (97 093 lignes), sauts de queue lus comme tels, 102 fonctions mieux lues ([lot 1](docs/220-decomp-warnings-1-lot1.md))
219. [221-decomp-warnings-2](docs/221-decomp-warnings-2.md) — avertissements, suite (phase 117) : attentes actives en `volatile`, bruit `shld`/`shad`/`div1` retiré, délai de code mort `ram` à 3, 63 fonctions changées ([lot 1](docs/221-decomp-warnings-2-lot1.md))
220. [222-decomp-warnings-3](docs/222-decomp-warnings-3.md) — avertissements, fin (phase 118) : délai de pile par fonction (37), `atcom_cmd_answer`, Heritage 32 → 2, Exceeded 22 → 3 ([lot 1](docs/222-decomp-warnings-3-lot1.md))
221. [223-shc-8](docs/223-shc-8.md) — îlots SHC (phase 119) : `permute.py` pour SHC, +26 fonctions (1 067/1 175, 78,1 %), objet miniwave réuni ([outils](docs/223-shc-8-tools.md), [lot 1](docs/223-shc-8-lot1.md), [lot 2](docs/223-shc-8-lot2.md), [lot 3](docs/223-shc-8-lot3.md), [lot 4](docs/223-shc-8-lot4.md))
222. [224-shc-9](docs/224-shc-9.md) — îlots SHC, second passage (phase 120) : +13 fonctions (1 080/1 175, 80,0 %), 73 `near` SHC restantes ([lot 1](docs/224-shc-9-lot1.md), [lot 2](docs/224-shc-9-lot2.md), [lot 3](docs/224-shc-9-lot3.md), [lot 4](docs/224-shc-9-lot4.md))
223. [225-cw-8](docs/225-cw-8.md) — jeu, second passage sur les `near` (phase 121) : +7 fonctions (13 871, 98,52 %), 4 unités complètes, 49 `near` restantes ([lot 1](docs/225-cw-8-lot1.md), [lot 2](docs/225-cw-8-lot2.md), [lot 3](docs/225-cw-8-lot3.md), [lot 4](docs/225-cw-8-lot4.md))
224. [226-near-3](docs/226-near-3.md) — `near` depuis la forme saine et preuves par la bibliothèque (phase 122) : jeu +3 (13 874, 98,60 %), SHC 1 115/1 176 (84,53 %), `@library katana:` ([lot 1](docs/226-near-3-lot1.md), [lot 2](docs/226-near-3-lot2.md), [lot 3](docs/226-near-3-lot3.md), [lot 4](docs/226-near-3-lot4.md), [lot 5](docs/226-near-3-lot5.md), [lot 6](docs/226-near-3-lot6.md), [lot 7](docs/226-near-3-lot7.md))
225. [227-near-4](docs/227-near-4.md) — `near`, troisième passage, et `sdk_text` par la bibliothèque (phase 123) : jeu +5 (13 879, 98,68 %, 1 168 unités), SHC 1 115/1 174 (84,85 %), `sdk_matched` 3 380/4 894, locales de bloc remontées (P8.2580) ([lot 1](docs/227-near-4-lot1.md), [lot 2](docs/227-near-4-lot2.md), [lot 3](docs/227-near-4-lot3.md), [lot 4](docs/227-near-4-lot4.md), [lot 5](docs/227-near-4-lot5.md), [lot 6](docs/227-near-4-lot6.md), [lot 7](docs/227-near-4-lot7.md))
226. [228-near-5](docs/228-near-5.md) — portée des locales dans `permute.py`, `near` (quatrième passage), `sdk_text` par tranches (phase 124) : SHC +3 (1 118/1 174, 85,59 %), `sdk_matched` 3 799/4 894 (88,18 %), jeu inchangé ([lot 1](docs/228-near-5-lot1.md), [lot 2](docs/228-near-5-lot2.md), [lot 3](docs/228-near-5-lot3.md), [lot 4](docs/228-near-5-lot4.md), [lot 5](docs/228-near-5-lot5.md), [lot 6](docs/228-near-5-lot6.md))
227. [229-near-6](docs/229-near-6.md) — `near` à petit écart en profondeur, garde-fous de `permute.py`, mesure unique (phase 125) : jeu +1 (13 880, 98,73 %, 1 169 unités), SHC +1 (`mdmOpen`, 1 119/1 174, 85,79 %) ([lot 1](docs/229-near-6-lot1.md), [lot 2](docs/229-near-6-lot2.md), [lot 3](docs/229-near-6-lot3.md), [lot 4](docs/229-near-6-lot4.md))
228. [230-near-7](docs/230-near-7.md) — `near` à écart moyen, `sdk_text` par le Katana SDK R11b, garde-fous de dépendance dans `permute.py` (phase 126) : jeu +2 (13 882, 98,77 %, 1 171 unités), SHC +3 (1 122/1 174, 86,19 %), `sdk_matched` 4 141/4 894 (93,46 %) ([lot 1](docs/230-near-7-lot1.md), [lot 2](docs/230-near-7-lot2.md), [lot 3](docs/230-near-7-lot3.md), [lot 4](docs/230-near-7-lot4.md), [lot 5](docs/230-near-7-lot5.md), [lot 6](docs/230-near-7-lot6.md))
229. [231-near-8](docs/231-near-8.md) — preuves sans pragma, `near` par les types, renommages R11b, seuil de 8 octets, `permute.py --types` (phase 127) : jeu et SHC inchangés (13 882, 98,77 % ; 1 122/1 174, 86,19 %), `sdk_matched` 4 608/4 894 (93,87 %) ([lot 1](docs/231-near-8-lot1.md), [lot 2](docs/231-near-8-lot2.md), [lot 3](docs/231-near-8-lot3.md), [lot 4](docs/231-near-8-lot4.md), [lot 5](docs/231-near-8-lot5.md), [lot 6](docs/231-near-8-lot6.md))
230. [232-near-9](docs/232-near-9.md) — `near` à grand écart, builds de mwshc, `sdk_text` restant, hygiène des pragmas (phase 128) : jeu inchangé (13 882, 98,77 %), SHC +2 (1 124/1 174, 86,48 %), `sdk_matched` 4 712/4 894 (96,41 %) ([lot 1](docs/232-near-9-lot1.md), [lot 2](docs/232-near-9-lot2.md), [lot 3](docs/232-near-9-lot3.md), [lot 4](docs/232-near-9-lot4.md), [lot 5](docs/232-near-9-lot5.md), [lot 6](docs/232-near-9-lot6.md))
231. [233-near-10](docs/233-near-10.md) — NETSDK104 (lecteur SYSROF), bornes de `sdk_text`, `near` par d'autres formes (phase 129) : jeu inchangé (13 882, 98,77 %), SHC +24 (1 148/1 177, 92,66 %), `sdk_matched` 4 752/4 912 (96,77 %) ([lot 1](docs/233-near-10-lot1.md), [lot 2](docs/233-near-10-lot2.md), [lot 3](docs/233-near-10-lot3.md), [lot 4](docs/233-near-10-lot4.md), [lot 5](docs/233-near-10-lot5.md), [lot 6](docs/233-near-10-lot6.md))
232. [234-near-11](docs/234-near-11.md) — noms de NETSDK104 (242 fonctions SHC, 86 globales), artifices des preuves, `near` restantes (phase 130) : jeu, SHC et `sdk_text` inchangés (13 882, 98,77 % ; 1 148/1 177, 92,66 % ; 4 752/4 912, 96,77 %) ; 26 artifices retirés ([lot 1](docs/234-near-11-lot1.md), [lot 2](docs/234-near-11-lot2.md), [lot 3](docs/234-near-11-lot3.md), [lot 4](docs/234-near-11-lot4.md), [lot 5](docs/234-near-11-lot5.md))
233. [235-near-12](docs/235-near-12.md) — `near` du jeu, lectures `(void)` des constructeurs, SHC, données de NETSDK104 (phase 131) : jeu +1 (13 883, 98,78 %, 1 172 unités), SHC et `sdk_text` inchangés (1 148/1 177 ; 4 752/4 912) ; 64 globales ; un pragma agit sur la fonction précédente ([lot 1](docs/235-near-12-lot1.md), [lot 2](docs/235-near-12-lot2.md), [lot 3](docs/235-near-12-lot3.md), [lot 4](docs/235-near-12-lot4.md), [lot 5](docs/235-near-12-lot5.md))
234. [236-near-13](docs/236-near-13.md) — P8.2960 borné, constructeurs sans artifice, indicateur `sdk_equiv`, `AskDicHeader` (phase 132) : jeu +1 (13 884, 98,81 %, 1 173 unités), SHC et `sdk_matched` inchangés (1 148/1 177 ; 4 752/4 912), `sdk_equiv` 66/4 912 ([lot 1](docs/236-near-13-lot1.md), [lot 2](docs/236-near-13-lot2.md), [lot 3](docs/236-near-13-lot3.md), [lot 4](docs/236-near-13-lot4.md))
235. [237-near-14](docs/237-near-14.md) — lectures mortes des constructeurs (aide qui relit le champ, P8.3080), `sdk_equiv` par base de section, `PdDisp` (phase 133) : jeu, SHC et `sdk_matched` inchangés (13 884, 98,81 % ; 1 148/1 177 ; 4 752/4 912), lectures mortes 48 → 13, `sdk_equiv` 75/4 912 ([lot 1](docs/237-near-14-lot1.md), [lot 2](docs/237-near-14-lot2.md), [lot 3](docs/237-near-14-lot3.md), [lot 4](docs/237-near-14-lot4.md))
236. [238-artifices-1](docs/238-artifices-1.md) — artifices restants, `near` avec les formes nouvelles, SHC, pool de fin de membre (phase 134) : jeu +1 (13 885, 98,82 %, 1 174 unités), SHC et `sdk_matched` inchangés (1 148/1 177 ; 4 752/4 912), artifices du lot 1 22 → 13, `sdk_equiv` 79/4 912 ([lot 1](docs/238-artifices-1-lot1.md), [lot 2](docs/238-artifices-1-lot2.md), [lot 3](docs/238-artifices-1-lot3.md), [lot 4](docs/238-artifices-1-lot4.md))
237. [239-sdksrc-1](docs/239-sdksrc-1.md) — sources C des restes de `sdk_text` (indicateur `sdk_src`), bornes (`trim`), `_START_SYS` (phase 135) : jeu +1 (13 886, 98,84 %), SHC 1 157/1 188, `sdk_matched` 4 756/4 917, `sdk_src` 72, `sdk_equiv` 51 ([lot 1](docs/239-sdksrc-1-lot1.md), [lot 2](docs/239-sdksrc-1-lot2.md), [lot 3](docs/239-sdksrc-1-lot3.md), [lot 4](docs/239-sdksrc-1-lot4.md))
238. [240-sdksrc-2](docs/240-sdksrc-2.md) — sources C de `sdk_text`, second passage (phase 136) : objet `mwsfd` entier (68 identiques), gdfs, TCP ; `sdk_src` 72 → 125, `sdk_equiv` 51 → 16 ; sept débuts, +29 globales ([lot 1](docs/240-sdksrc-2-lot1.md), [lot 2](docs/240-sdksrc-2-lot2.md), [lot 3](docs/240-sdksrc-2-lot3.md), [lot 4](docs/240-sdksrc-2-lot4.md))
239. [241-sdksrc-3](docs/241-sdksrc-3.md) — derniers `near` de `sdk_text` en source C ; symboles (phase 137) : 12 sur 43 passent, `sdk_src` 125 → 137, `sdk_equiv` 16 → 12 ; `mwl_chk_dfno_state` tranchée en trois mots, `syExtChkConnect`, signatures à retour `f32` ([lot 1](docs/241-sdksrc-3-lot1.md), [lot 2](docs/241-sdksrc-3-lot2.md), [lot 3](docs/241-sdksrc-3-lot3.md), [lot 4](docs/241-sdksrc-3-lot4.md))
240. [arch/](docs/arch/README.md) — architecture pour les patchs SH-4 (phase 138) : moteur (10 à 13), réseau (20 à 23), jeu (30 à 37), guide de patch (40, 41), index « modifier X → regarder Y » (00) ; 5 755 adresses citées, contrôlées par `tools/arch_check.py` (0 erreur)
241. [242-cloture](docs/242-cloture.md) — clôture (phase 139) : corrections de symboles relevées par docs/arch (10 vtables, `proofs.csv`, tables nommées), relecture contradictoire de docs/arch (60 tirages, 1 faux, corrigé), reconstruction identique depuis un clone neuf ([lot 1](docs/242-cloture-lot1.md), [lot 2](docs/242-cloture-lot2.md), [lot 3](docs/242-cloture-lot3.md))
242. [243-bilan-projet](docs/243-bilan-projet.md) — **bilan du projet** (phases 1 à 139) : état final, méthode, ce qui reste, comment reprendre
243. [244-image-1](docs/244-image-1.md) — image jouable (phase 140) : `tools/cdi_patch.py` réécrit l'exécutable dans le CDI de l'Enhancement Pack (EDC/ECC recalculés, aller-retour identique), `tools/make_patch.py` lie une fonction recompilée depuis sa preuve ; essai : expérience ×10
244. [245-etude-gc-ep12](docs/245-etude-gc-ep12.md) — étude : importer zones, objets ou interface de PSO Ep1&2 GC ; contraintes DC, trois chantiers, ordre recommandé (chargeur de code d'abord)
245. [246-relink-1](docs/246-relink-1.md) — relink A complet (phase 141) : `tools/relink.sh` lie les objets de toutes les preuves (mwshc, SHC, `sdk_src`, Katana, NETSDK104, MSL) avec `sh-elf-ld` et des blobs de `dp_address.dec` ; sha1 identique, 77,17 % du fichier venant d'objets ; conflits de noms et addends `R_SH_DIR32` réglés dans l'outil
246. [247-extension-1](docs/247-extension-1.md) — chargeur, disque et extension de code (phase 142) : le chargeur de l'EP lit `DP_ADDRESS.JPN` entier en 8C800000 et décode 0x0010241C mots (`IWASHI.SEA`, sans somme) ; marge de 167 secteurs dans la piste ; `tools/cdi_iso.py` allonge un fichier du CDI ; `tools/extension.py` lie une extension en 8CF80000 (réserve prise au tas par `system_init` recompilée, talon en zone libre, branchements posés au démarrage) ; démonstration : texte au titre et expérience ×10
247. [248-interface-gc-1](docs/248-interface-gc-1.md) — interface GC portée par l'extension (phase 143) : `TWindowPartyStatus` = fenêtre de coéquipier du DC relayoutée (114 × 46, pas de 55, nom caché pendant le chargement), portée ; `TWindowMessageScroll`, `TWindowMessageYesNo`, `TWindowCost` sans usage DC (opcode de quête GC, défi et échange GC, écran partagé), portées et montrées au titre et en boutique d'outils ; `ext/ui143/` (manifestes séparables), `tools/extension.py` avec `include`
248. [249-zones-vr-1](docs/249-zones-vr-1.md) — Temple et Vaisseau en aventure (phase 144, Z1) : hors défi, zone = étage ; les étages 0x10/0x11 savent déjà créer six ennemis de l'épisode I (Hildebear, Grass Assassin, Evil Shark, Sinow Beat, Delsaber, Chaos Bringer) ; quête hors ligne générée à la construction par `tools/zone144.py` (placements sur le sol des cartes VS, entrée morte `quest15` du menu reprise, musique « duel » par deux mots de données) ; `tools/cdi_iso.py --add` ajoute un fichier au CDI
249. [250-ennemi-ep2-1](docs/250-ennemi-ep2-1.md) — premier ennemi de l'épisode II sur le DC (phase 145, Z3) : Dolmolm et Dolmdarl (type 0xDD, 8 408 octets de code GC, parent `TObjEnePackBase` prouvé) réécrits en C++ mwshc (`ext/enemy145/`, 7 808 octets) avec recul et danse qui retient le joueur ; créés par la table de la zone 16 (Vaisseau) ; `tools/enemy145.py` convertit le modèle GC et les données de mouvement à la construction, essaie la classe sous `qemu-sh4` (29 cas) et produit la quête `zone145`
250. [251-arme-gc-1](docs/251-arme-gc-1.md) — première arme GC dans le jeu DC (phase 146, O1) : DARK BRIDGE (seule arme absente du DC parmi les 7 modèles `.nj` de la GC) en variante 7 du groupe 0x0B (Rod), id 0x254 ; ItemPMT, modèle, texture et textes (5 langues) générés à la construction par `tools/weapon146.py` depuis les deux disques ; modèle par variante, borne des étoiles, nombres de fichiers AFS et place de modèle par l'extension `ext/weapon146/` ; en vente à la boutique d'armes
251. [252-pointeurs-1](docs/252-pointeurs-1.md) — table des pointeurs (phase 147, L4) et place sur le CD-R : `tools/pointers.py` classe les 136 185 mots de valeur 8C000000..8D000000 (135 236 pointeurs, 949 non-pointeurs, 0 non classé ; 2 625 à la main par familles et blobs), table `symbols/pointers.csv`, contre-épreuve sur `pso-ram.bin` sans désaccord, `refs ADDR-END` (3 références pour `area_table`) ; `tools/cdi_iso.py --free-dummy --sfd-keep N` libère 56 289 secteurs dans la piste 1 (bourrage `DUMMY.TXT`, film d'ouverture réduit en flux Sofdec valide)
252. [253-zones-19-1](docs/253-zones-19-1.md) — zones au-delà de 18 (Z2) et déplacement ciblé (L5, phase 148) : inventaire `symbols/zone-floor-index.csv` (17 tables de zone, 11 tableaux d'étage, 131 sites de zone, 87 d'étage) ; `tools/relocate.py` copie une table dans l'extension avec plus d'entrées et fait réécrire toutes ses références (39/39 relues) et les bornes (5) ; zone 0x12 = copie du Temple, atteinte par l'étage 0x11 d'une quête hors ligne (F80D recompilé), essai `qemu-sh4` (zones 0..0x11 inchangées) ; CDI `pso/scratch/p148/PSOV2_EP_zones148.cdi`
253. [254-gdi-1](docs/254-gdi-1.md) — image GDI (GD-ROM) comme sortie de référence (phase 149) : piste 3 en LBA 45000, 504 000 secteurs utilisables (mesuré sur 8 GD-ROM, dont le PSO Ver.2 PAL) ; `1ST_READ.BIN` du CDI en clair, IP.BIN qui le rebrouille sur CD-R et `gdg_fs_pvd` du CD-R dans six programmes, remis aux valeurs GD-ROM ; `tools/gdi_build.py` (ISO reconstruite, relue secteur et fichier) et `--gdi DIR` des outils 142–148 ; 156 727 secteurs libres (321 Mo) sans rien retirer ; GDI `pso/scratch/p149/base/` et `demo/`
172. [45-codegen-patterns](docs/45-codegen-patterns.md) — patterns de code de `mwshc` (guide de référence, désassemblage ↔ source)
173. [51-flycast-scenarios](docs/51-flycast-scenarios.md) — analyse dynamique sous Flycast : outils et scénarios de séance
174. [journal](docs/journal.md) — chronologie complète, impasses comprises

## Arborescence

```
tools/            scripts Python (analyse directe) et tools/ghidra/ (scripts Java headless)
tests/mwshc/      fonctions recompilées avec mwshc et comparées à l'octet (tools/mw_compare.py)
specs/            spécifications speckit par phase
symbols/          base de symboles versionnée (labels, classes, vtables, fonctions)
docs/             documentation
build/            (gitignored) baserom, projet Ghidra, export C, logs
```
