# pso-v2-decomp

Tentative de décompilation de **Phantasy Star Online Ver.2** pour Dreamcast
(version USA, code newserv `2OEF`).

Objectif actuel : une décompilation **documentée et non-matching**. Chaque
fonction est identifiée, nommée et typée autant que possible, et le C produit
par Ghidra est lisible. Le compilateur d'origine (`mwshc` 2.4) est identifié et
sert à **vérifier** des hypothèses par recompilation ([docs/11](docs/11-mwshc-verification.md)).
La décompilation *matching* complète n'est pas l'objectif : un projet PAL s'en charge déjà
([docs/10](docs/10-pal-project.md)).

Ce dépôt s'appuie sur le travail de `../pso-solo-enhancement` (dumps RAM,
sessions de reverse engineering, notes newserv).

## État (fin de la phase 2, 2026-10-16)

| | |
|---|---|
| Image de référence | dump RAM `pso-ram.bin`, zone `8C000000–8C5DDC20`, sans patch |
| Compilateur | **Metrowerks CodeWarrior for Dreamcast `mwshc` 2.4** (`certain` : fonctions recompilées à l'identique, [11](docs/11-mwshc-verification.md)) |
| Fonctions détectées | 16 407 |
| Fonctions nommées | 6 987 (42,6 %, 37,2 % des octets), dont 4 496 avec un nom sémantique |
| Classes C++ | 1 150 vtables, dont 858 nommées ; hiérarchie complète (1 134 parents, 0 cycle) |
| Types | 224 structures (formats réseau vérifiés contre newserv), 592 signatures |
| Historique de couverture | `symbols/coverage-history.csv` |

La spécification et le plan de chaque phase sont dans `specs/` (speckit). Les principes du
projet sont dans `.specify/memory/constitution.md`.

## Démarrage rapide

```bash
tools/rebuild.sh               # reconstruit baserom, symboles, projet Ghidra et export C
less build/decomp/8C02xxxx.c   # C décompilé par bloc de 64 Kio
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
13. [journal](docs/journal.md) — chronologie complète, impasses comprises

## Arborescence

```
tools/            scripts Python (analyse directe) et tools/ghidra/ (scripts Java headless)
tests/mwshc/      fonctions recompilées avec mwshc et comparées à l'octet (tools/mw_compare.py)
specs/            spécifications speckit par phase
symbols/          base de symboles versionnée (labels, classes, vtables, fonctions)
docs/             documentation
build/            (gitignored) baserom, projet Ghidra, export C, logs
```
