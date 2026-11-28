# Feature Specification: Phase 70 — unités sans fichier d'unité (suite)

**Feature Branch**: `069-units-78`

**Created**: 2026-11-28

**Status**: Ready (phase 69 close)

**Input**: enchaînement des phases sans attendre l'utilisateur ; unités en priorité.

## Contexte (fin de phase 69)

- recompilation : 9 875 fonctions, 53,48 %, 995 unités ([172]).
- 72 partielles sans fichier d'unité (712 Ko de manques), 67 candidates hors `TOMineIcon01..04`,
  `scif` et unités déjà dotées d'un fichier. Les plus petites font 3 à 9 Ko : plus grosses qu'en
  phase 69.

## User Stories

1. **US1 — Unités sans fichier (P1)** : 22 unités (~120 Ko, 672 fonctions manquantes), six lots
   de trois ou quatre unités (~17 à 23 Ko), un sous-agent et un worktree par lot, `r3ide` par
   défaut, `tools/permute.py` dans les lots. Comprend `TItemLoad` et `TOAttackableCol`, non
   commencées en phase 69.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 57,0 % des octets recompilés ; ≥ 6 unités complétées ; preuves et
  `check_proofs_symbols` verts.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : usage par sous-agent relevé dans [173].
