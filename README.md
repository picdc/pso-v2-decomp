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

## État (fin de la phase 7, 2026-10-16)

| | |
|---|---|
| Image de référence | dump RAM `pso-ram.bin` (`8C000000–8C5DDC20`). Le code est identique à l'image décodée depuis le disque ([15](docs/15-disc-image.md)) |
| Compilateur | **Metrowerks CodeWarrior for Dreamcast `mwshc` 2.4** (`certain`) ; niveau d'optimisation selon l'unité : `-O2` (handlers 6x) à `-O3`/`-O4` (`TObject`) |
| Fonctions | 19 334 détectées, 12 809 nommées (**66,3 %**, 63,6 % des octets), dont 10 379 avec un nom sémantique (1 296 par lecture du code) ; zone SDK nommée à 83,5 % |
| Classes C++ | 1 150 vtables (873 nommées), 1 110 layouts de classes (`TObject` = 0x20), 559 champs nommés |
| Types et données | 224 structures réseau, 5 091 signatures (dont 4 500 inférées par analyse de flux SH-4, [30](docs/30-signatures.md)), 186 globales (dont les fichiers de paramètres ItemPMT et BattleParam chargés en mémoire), 77 tables de données typées |
| Recompilation à l'identique | **1 223 fonctions du jeu** (489 écrites à la main), **76 unités de traduction complètes** (armes, objets), 3,17 % des octets du jeu, 44 fonctions de runtime, 14 contre-épreuves ([24](docs/24-matching.md), [28](docs/28-units.md)) |
| Sources | `build/src/` : 945 unités de traduction reconstituées ; 94,8 % des fonctions classées (classe, thème, unité, SDK) |
| Historique de couverture | `symbols/coverage-history.csv` |

La spécification et le plan de chaque phase sont dans `specs/` (speckit). Les principes du
projet sont dans `.specify/memory/constitution.md`.

## Démarrage rapide

```bash
tools/rebuild.sh               # reconstruit baserom, symboles, projet Ghidra et export C
less build/src/INDEX.md        # arborescence de sources navigable (classes, modules, SDK)
```

Prérequis : Ghidra ≥ 12 dans `/opt/ghidra`, Java 21, Python 3 + numpy, binutils SH
(`sh-elf-*`), les dumps dans `../pso-solo-enhancement/dumps`, dc-re-ghidra dans
`../misc/dc-re-ghidra`, et `gcc -m32` pour `check_types.py`. En option, pour vérifier par
recompilation : `mwshc` et wibo dans `../misc/` (voir [11](docs/11-mwshc-verification.md)).

## Documentation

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
32. [journal](docs/journal.md) — chronologie complète, impasses comprises

## Arborescence

```
tools/            scripts Python (analyse directe) et tools/ghidra/ (scripts Java headless)
tests/mwshc/      fonctions recompilées avec mwshc et comparées à l'octet (tools/mw_compare.py)
specs/            spécifications speckit par phase
symbols/          base de symboles versionnée (labels, classes, vtables, fonctions)
docs/             documentation
build/            (gitignored) baserom, projet Ghidra, export C, logs
```
