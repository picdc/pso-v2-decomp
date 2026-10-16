# Implementation Plan: Phase 5 — champs nommés, données typées, unités de traduction, propagation

**Branch**: `004-fields-data-units` | **Date**: 2026-10-16 | **Spec**: [spec.md](spec.md)

## Summary

Quatre chantiers parallèles :
1. nommer les champs de classes (flot handler → objet, structures newserv confrontées aux
   dumps, accesseurs) ;
2. typer les tables de données du jeu à partir des formats newserv ;
3. reconstituer les unités de traduction pour l'arborescence de sources ;
4. propager des noms sémantiques aux fonctions auxiliaires, sous contrôle d'échantillon.

Décisions : [research.md](research.md). Formats : [contracts/files.md](contracts/files.md).

## Technical Context

**Language/Version**: Python 3.14 ; Java 21 (Ghidra 12.1.2) ; `mwshc` en option pour les preuves

**Primary Dependencies**: outils des phases 1 à 4 (`class_layouts.py`, `name_functions.py`,
`gen_sources.py`, `sh4feat.py`, `ApplyTypes.java`, `ApplyGlobals.java`) ; newserv local
(`src/`, `system/`) ; 23 dumps

**Storage**: `symbols/` versionné ; `build/` dérivé

**Testing**: échantillons relus, vérification des tables par valeurs indépendantes,
`gen_sources --check`, point fixe du pipeline

**Target Platform**: Linux

**Project Type**: pipeline d'analyse (CLI)

**Performance Goals**: pipeline par passage ≤ 35 min ; point fixe en ≤ 3 passages

**Constraints**: un écrivain par projet Ghidra ; pas de binaire propriétaire versionné ;
documentation en français ; `classes.h` reste généré par une seule source

**Scale/Scope**: 6 090 champs, 19 280 fonctions (8 597 anonymes), environ 12 400 fonctions du
jeu

## Constitution Check

| Principe | Application | Statut |
|---|---|---|
| I. Reproductibilité | Chaque chantier a un générateur branché ; le point fixe est vérifié | ✅ |
| II. Traçabilité | Nouvelles provenances, `note` obligatoire | ✅ |
| III. Vérification empirique | Échantillons de 20 ; valeurs de tables vérifiées ; dumps | ✅ |
| IV. Noms établis | Règles d'application inchangées ; `classes.h` alimenté uniquement par `class_layouts.py` | ✅ |
| V. Documentation | `docs/20-field-names.md`, `21-data-tables.md`, `22-translation-units.md`, `23-name-propagation.md` | ✅ |
| VI. Commits | Un par chantier intégré, chemins explicites, push | ✅ |

## Project Structure

```text
tools/field_names.py         → symbols/field-names.csv (fusionné par class_layouts.py)
tools/data_tables.py         → symbols/data-tables.csv, symbols/types/data.h ; tools/ghidra/ApplyDataTables.java
tools/translation_units.py   → symbols/translation-units.csv (lu par gen_sources.py)
tools/name_functions.py      + règles de propagation (chantier 4, même fichier → un seul agent)
docs/20 à 23
```

Les chantiers 1 et 4 touchent des générateurs existants (`class_layouts.py`,
`name_functions.py`). Chacun est la propriété exclusive d'un seul sous-agent pendant la phase.

## Orchestration

1. Fin de la phase 4 : point fixe, bilan, push.
2. Copies `build/ghidra-p5-{1..4}`.
3. Quatre sous-agents en parallèle.
4. Intégration : tables → champs → propagation → unités ; passages jusqu'au point fixe ; bilan.

## Complexity Tracking

Aucune violation.
