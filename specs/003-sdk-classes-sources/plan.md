# Implementation Plan: Phase 4 — SDK nommé, layouts de classes, arborescence de sources, points ouverts

**Branch**: `003-sdk-classes-sources` | **Date**: 2026-10-16 | **Spec**: [spec.md](spec.md)

## Summary

Quatre chantiers parallèles :
1. nommer avec certitude les fonctions du SDK par comparaison exacte aux bibliothèques
   Katana R10.1 (variantes CodeWarrior et GNU), récupérées hors du dépôt ;
2. reconstruire le layout des classes principales et trancher la question de l'en-tête
   `TObject` ;
3. générer une arborescence de sources navigable avec un index ;
4. solder les points ouverts, dont les bornes de fonctions.

Décisions : [research.md](research.md). Formats : [contracts/files.md](contracts/files.md).

## Technical Context

**Language/Version**: Python 3.14 ; Java 21 (Ghidra 12.1.2 headless) ; `mwshc` 2.4 + wibo pour
les preuves

**Primary Dependencies**: sh-elf-binutils ; bibliothèques Katana SDK R10.1 (hors dépôt, nouvel
emplacement `../misc/katana-sdk-r10.1/`) ; outils des phases 2 et 3 (`mw_compare.py` et son
lecteur ar/ELF, `class_hierarchy.py`, `name_functions.py`, `ApplyTypes.java`)

**Storage**: `symbols/` (versionné), `build/` (dérivé)

**Testing**: correspondances exactes, `--check` des générateurs, contrôles de taille, double
reconstruction

**Target Platform**: Linux

**Project Type**: pipeline d'analyse (CLI)

**Performance Goals**: pipeline ≤ 50 min ; générateur de sources ≤ 2 min

**Constraints**: un écrivain par projet Ghidra ; aucun binaire propriétaire versionné ;
documentation en français

**Scale/Scope**: 3 501 fonctions SDK (dont 2 229 anonymes) ; 1 150 vtables ; 16 956 fonctions

## Constitution Check

| Principe | Application | Statut |
|---|---|---|
| I. Reproductibilité | Bibliothèques hors dépôt avec sha256 documentés ; générateurs avec `--check` ; arborescence dans `build/` | ✅ |
| II. Traçabilité | `sdk-exact`, `class-layout`, `bounds-fix` ; `note` obligatoire | ✅ |
| III. Vérification empirique | Correspondance octet à octet ; tailles contre allocations ; dumps | ✅ |
| IV. Noms établis | Règles 1 à 4 ; les SDK `certain` peuvent remplacer des noms CRC `USER_DEFINED` uniquement en cas de contradiction documentée, à décider par l'agent principal | ✅ |
| V. Documentation | `docs/16-sdk-libraries.md`, `17-class-layouts.md`, `18-source-tree.md`, `19-open-points.md` | ✅ |
| VI. Commits | Un commit par chantier intégré, chemins explicites, push | ✅ |

## Project Structure

```text
tools/match_sdk_libs.py            # chantier 1 → symbols/sdk-matches.csv
tools/ghidra/ApplySdkMatches.java  # ou réutilisation d'ApplyFunctionNames (doc)
tools/class_layouts.py             # chantier 2 → symbols/class-fields.csv, symbols/types/classes.h
tools/gen_sources.py               # chantier 3 → build/src/, symbols/source-layout.csv
tools/ghidra/ApplyBounds.java      # chantier 4 (pré-script) ← symbols/function-bounds.csv
docs/16 à 19
```

## Orchestration

1. Fin de la phase 3 (double reconstruction, T020) par l'agent principal.
2. Copies `build/ghidra-p4-{1..4}` depuis `build/ghidra` à jour.
3. Quatre sous-agents en parallèle, sans commit.
4. Intégration : bornes → SDK → layouts → arborescence ; reconstruction, mesure, commit et
   push par chantier ; double reconstruction finale.

## Complexity Tracking

Aucune violation.
