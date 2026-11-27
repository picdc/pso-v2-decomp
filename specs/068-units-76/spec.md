# Feature Specification: Phase 69 — unités sans fichier d'unité (suite), recherche locale des quasi-correspondances

**Feature Branch**: `068-units-76`

**Created**: 2026-11-27

**Status**: Ready (phase 68 close)

**Input**: enchaînement des phases sans attendre l'utilisateur ; unités en priorité.

## Contexte (fin de phase 68)

- recompilation : 9 163 fonctions, 48,89 %, 982 unités ([171]).
- 101 partielles sans fichier d'unité, 835 Ko de manques (hors `TOMineIcon01..04` et `scif`).
- `tools/permute.py` : 3 MATCH sur 22 quasi-correspondances à l'essai ; décisions de l'utilisateur :
  intégrer 8C140128 (fait au lancement, P8.325), consigner les deux correspondances à pragma en
  « observé, non prouvé » (P8.326).

## User Stories

1. **US1 — Unités sans fichier (P1)** : les 36 partielles suivantes du recensement (~133 Ko, 936
   fonctions manquantes), six lots disjoints, un sous-agent et un worktree par lot, `r3ide` par
   défaut. Chaque sous-agent peut lancer `tools/permute.py` (2 processus) sur ses quasi-correspondances.
2. **US2 — Quasi-correspondances (P2)** : `tools/permute.py` sur les impasses de moins de ~30 octets
   des documents de lot de [171], par l'agent principal, après les lots.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 51,0 % des octets recompilés ; ≥ 8 unités complétées ; preuves et
  `check_proofs_symbols` verts.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : usage par sous-agent et rendement de `permute.py` relevés dans [172].
