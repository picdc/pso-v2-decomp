# pso-v2-decomp

Tentative de décompilation de **Phantasy Star Online Ver.2** pour Dreamcast
(version USA, code newserv `2OEF`).

Objectif actuel : une décompilation **documentée et non-matching**. Chaque
fonction est identifiée, nommée et typée autant que possible, et le C produit
par Ghidra est lisible. Une décompilation *matching* (qui recompile à
l'octet près) demanderait le compilateur d'origine : voir
[docs/00-tools](docs/00-tools.md).

Ce dépôt s'appuie sur le travail de `../pso-solo-enhancement` (dumps RAM,
sessions de reverse engineering, notes newserv).

## État

| | |
|---|---|
| Image de référence | dump RAM `pso-ram.bin`, zone `8C000000–8C5DDC20`, sans patch |
| Fonctions détectées | 16 298 (12 823 dans le code du jeu, 3 469 dans le SDK) |
| Fonctions nommées | 6 002 (36,8 %) : newserv, RE manuel, signatures SDK, méthodes virtuelles |
| Classes C++ | 1 150 vtables, dont 149 nommées ; 185 noms de classe appariés |

## Démarrage rapide

```bash
tools/rebuild.sh               # reconstruit baserom, symboles, projet Ghidra et export C
less build/decomp/8C02xxxx.c   # C décompilé par bloc de 64 Kio
```

Prérequis : Ghidra ≥ 12 dans `/opt/ghidra`, Java 21, Python 3 + numpy, les
dumps dans `../pso-solo-enhancement/dumps` et dc-re-ghidra dans
`../misc/dc-re-ghidra`.

## Documentation

Ordre de lecture :

1. [00-tools](docs/00-tools.md) — outils présents, manquants, et ce qu'ils débloquent
2. [01-source-image](docs/01-source-image.md) — d'où vient le binaire, et pourquoi ce dump
3. [02-memory-map](docs/02-memory-map.md) — carte mémoire de l'image
4. [03-classes-rtti](docs/03-classes-rtti.md) — classes C++, vtables, nommage des méthodes
5. [04-pipeline](docs/04-pipeline.md) — pipeline reproductible et formats de fichiers
6. [journal](docs/journal.md) — chronologie complète, impasses comprises

## Arborescence

```
tools/            scripts Python (analyse directe) et tools/ghidra/ (scripts Java headless)
symbols/          base de symboles versionnée (labels, classes, vtables, fonctions)
docs/             documentation
build/            (gitignored) baserom, projet Ghidra, export C, logs
```
