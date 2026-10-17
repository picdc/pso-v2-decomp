# Implementation Plan: Phase 9 — résidu du SDK, lecture et recompilation, suite

**Branch**: `008-sdk-residue-reading` | **Date**: 2026-10-17 | **Spec**: [spec.md](spec.md)

## Summary

Cinq sous-agents : unités (US1), lecteurs E et F (US2), champs (US3), résidu du SDK (US4).
Décisions : [research.md](research.md) ; fichiers : [contracts/files.md](contracts/files.md).

## Technical Context

Python 3.14, Java 21 / Ghidra 12.1.2, `mwshc` 2.4 hors dépôt ; outils des phases 1 à 8 ; copies
`build/ghidra-p9-1..5`.

## Constitution Check

| Principe | Application | Statut |
|---|---|---|
| I. Reproductibilité | Fichiers lus par les générateurs ; point fixe | ✅ |
| II. Traçabilité | Provenances `analysis`/`sdk-analysis`, notes d'indices | ✅ |
| III. Vérification empirique | Recompilation ; prototypes ; échantillons relus | ✅ |
| IV. Noms établis | `sdk-exact` jamais écrasé | ✅ |
| V. Documentation | docs 36 à 39 | ✅ |
| VI. Commits | Un par chantier intégré, push ; pas de binaire propriétaire | ✅ |

## Orchestration

Phase 8 close → cinq sous-agents → intégration (SDK → champs → noms → unités) → relectures →
point fixe → bilan.

## Complexity Tracking

Aucune violation.
