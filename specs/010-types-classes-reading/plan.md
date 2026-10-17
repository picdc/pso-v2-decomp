# Implementation Plan: Phase 11 — pointeurs typés, classes anonymes, slots restants, lecture

**Branch**: `010-types-classes-reading` | **Date**: 2026-10-17 | **Spec**: [spec.md](spec.md)

## Summary

Six sous-agents : classes anonymes (US1), lecteurs I et J (US2), pointeurs typés (US3), slots
et recompilation ciblée (US4), compilateur et SDK (US5, téléchargements autorisés, hors dépôt). Décisions : [research.md](research.md) ; fichiers :
[contracts/files.md](contracts/files.md).

## Technical Context

Python 3.14, Java 21 / Ghidra 12.1.2, `mwshc` 2.4 hors dépôt ; copies `build/ghidra-p11-1..5`.

## Constitution Check

| Principe | Application | Statut |
|---|---|---|
| I. Reproductibilité | Fichiers d'entrée lus par les générateurs ; point fixe | ✅ |
| II. Traçabilité | Provenances `analysis`, `slot-analysis`, `proof` ; notes d'indices | ✅ |
| III. Vérification empirique | Dumps pour les classes ; preuves pour les types ; échantillons | ✅ |
| IV. Noms établis | pso-gc et `certain` jamais écrasés | ✅ |
| V. Documentation | docs 46 à 50 ; guide 45 enrichi | ✅ |
| VI. Commits | Un par chantier intégré, push | ✅ |

## Orchestration

Phase 10 close → six sous-agents → intégration (classes → slots → types → champs → noms →
unités) → relectures → point fixe → bilan → phase 12.

## Complexity Tracking

Aucune violation.
