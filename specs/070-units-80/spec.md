# Feature Specification: Phase 71 — finir les partielles de la phase 70, puis unités neuves

**Feature Branch**: `070-units-80`

**Created**: 2026-11-28

**Status**: Ready (phase 70 close)

**Input**: enchaînement des phases sans attendre l'utilisateur ; leçon de la phase 70.

## Contexte (fin de phase 70)

- recompilation : 10 339 fonctions, 56,32 %, 997 unités ([173]).
- 18 partielles ouvertes par la phase 70 (~57 Ko, 162 fonctions manquantes), dont plusieurs à deux
  ou trois fonctions près ; 47 partielles sans fichier d'unité restent candidates.
- La phase 70 n'a complété que 2 unités : des unités trop grosses pour une séance.

## User Stories

1. **US1 — Finir les partielles de la phase 70 (P1)** : trois par lot, en reprenant leur fichier et
   le document de lot de la phase 70 (impasses déjà essayées). Cible commune : la clé de P8.425
   (`TChallenge`, lot 4).
2. **US2 — Une unité neuve par lot (P2)** : les six plus petites sans fichier (~5,7 à 7,2 Ko).
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 59,0 % des octets recompilés ; ≥ 6 unités complétées ; preuves et
  `check_proofs_symbols` verts.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : usage par sous-agent relevé dans [174].
