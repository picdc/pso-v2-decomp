# Feature Specification: Phase 44 — unités (Sonnet, budget)

**Feature Branch**: `043-units-36`

**Created**: 2026-10-23

**Status**: Ready (phase 43 close)

**Input**: enchaînement des phases ; consigne d'économie (un sous-agent, Sonnet, 80 appels).

## Contexte (fin de phase 43)

- recompilation : 7 752 fonctions, 35,68 %, 906 unités ([144]) ; partielles et trous de [144]
  (`subcommand_handlers_8C1951DC` 14/16, 8C0C526C 17/23, 8C0422CC 11/17) ;
- premier essai de Sonnet sur les unités : rendement à comparer à Opus (≈ +60 à +86 fonctions
  par phase pour 430 à 590 k jetons).

## User Stories

1. **US1 — Unités (P1)** : classes jamais tentées, les plus petites d'abord ; 10 essais au plus
   par fonction.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 35,9 % des octets recompilés ; ≥ 3 unités complètes nouvelles ;
  `check_proofs_symbols` vert ; `run_proofs.sh` complet vert ; budget tenu.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; contrôle [89] vert ; aucun fichier de `symbols/`
régénéré ni restauré hors de son chantier.
