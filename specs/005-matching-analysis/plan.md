# Implementation Plan: Phase 6 — recompilation à l'identique, nommage par analyse, rôles des champs, globales

**Branch**: `005-matching-analysis` | **Date**: 2026-10-16 | **Spec**: [spec.md](spec.md)

## Summary

Quatre chantiers parallèles :
1. étendre la suite de preuves à au moins 100 fonctions recompilées à l'identique, par classe ;
2. nommer par lecture du code au moins 400 fonctions anonymes, les plus appelées d'abord ;
3. nommer par lecture le rôle des champs les plus accédés (≥ 500 champs au total) ;
4. nommer et typer au moins 150 globales, contrôlées sur les dumps.

Décisions : [research.md](research.md). Formats : [contracts/files.md](contracts/files.md).

## Technical Context

**Language/Version**: Python 3.14 ; Java 21 (Ghidra 12.1.2) ; C/C++ compilé par `mwshc` 2.4
(via `wibo`, hors dépôt)

**Primary Dependencies**: outils des phases 1 à 5 (`mw_compare.py`, `run_proofs.sh`,
`name_functions.py`, `field_names.py`, `class_layouts.py`, `check_globals.py`, `sh4feat.py`) ;
export `build/decomp` ; 23 dumps ; newserv local

**Storage**: `symbols/` et `tests/` versionnés ; `build/` dérivé

**Testing**: suite de preuves ; échantillons relus par l'agent principal ; `check_globals`,
`class_layouts --check`, `check_types` ; point fixe

**Target Platform**: Linux

**Project Type**: pipeline d'analyse (CLI)

**Performance Goals**: pipeline ≤ 35 min par passage ; suite de preuves ≤ 1 min

**Constraints**: un écrivain par projet Ghidra ; aucun binaire propriétaire versionné ;
documentation en français ; une seule source de vérité par sortie générée

**Scale/Scope**: 7 692 fonctions anonymes (1 464 appelées ≥ 5 fois) ; 6 090 champs ; 46
globales

## Constitution Check

| Principe | Application | Statut |
|---|---|---|
| I. Reproductibilité | Nouveaux fichiers lus par les générateurs existants ; point fixe vérifié | ✅ |
| II. Traçabilité | Provenance `analysis`, note d'indices obligatoire ; preuves avec hypothèses | ✅ |
| III. Vérification empirique | Recompilation à l'octet ; dumps pour les globales ; échantillons relus par un autre agent | ✅ |
| IV. Noms établis | Pas d'écrasement d'un nom de confiance supérieure ; preuve prioritaire | ✅ |
| V. Documentation | `docs/24-matching.md`, `25-analysis-names.md`, `26-field-roles.md`, `27-globals.md` | ✅ |
| VI. Commits | Un par chantier intégré, chemins explicites, push | ✅ |

## Project Structure

```text
tests/mwshc/<classe>.cpp, tests/mwshc/include/   (chantier 1) ; tools/match_candidates.py ; tools/coverage.py
symbols/analysis-names.csv  + tools/name_functions.py   (chantier 2)
symbols/analysis-fields.csv + tools/field_names.py      (chantier 3)
symbols/globals.csv, symbols/types/globals.h, tools/check_globals.py (chantier 4)
docs/24 à 27
```

Chaque fichier modifié appartient à un seul sous-agent pendant la phase. Aucun chantier
n'écrit dans un projet Ghidra partagé ; les tests Ghidra se font sur `build/ghidra-p6-N`.

## Orchestration

1. Clôture de la phase 5 (faite) ; copies `build/ghidra-p6-{2,4}` pour les chantiers qui
   appliquent des noms (2) et des globales (4).
2. Quatre sous-agents en parallèle.
3. Intégration : globales → champs → noms → preuves ; échantillons relus par l'agent
   principal ; passages jusqu'au point fixe ; bilan.

## Complexity Tracking

Aucune violation.
