# Feature Specification: Phase 112 — débuts de fonction manquants

**Feature Branch**: `111-bounds-1`

**Created**: 2026-12-05

**Status**: Ready (phase 111 close)

**Input**: les réserves de `near` du jeu (60) et de SHC (107) ne rendent presque plus rien. Restent
des fonctions que la base de symboles ne connaît pas.

## Contexte (fin de phase 111)

- **7 preuves SHC sans ligne** (8C1FAD14, 8C23984C, 8C239F2A, 8C23C16E, 8C23C226, 8C23C292,
  8C23C2FA) : `proof_starts()` de `tools/function_bounds.py` ne lisait que les `.cpp`.
- **16 trous de code** de 32 octets ou plus entre deux fonctions connues de `game_text`, avec au moins
  une entrée de prologue (`sts.l pr` ou `mov.l r8..r14,@-r15`) : ~9 Ko. Le plus gros : 8C20E92A à
  8C20FAD8 (4,5 Ko) ; miniwave 8C238FDE à 8C239576 (1,4 Ko).

## User Stories

1. **US1 (agent principal)** : `proof_starts()` lit `tests/mwshc/shc/*.c` ; `function-bounds.csv`
   régénéré ; passes.
2. **US2 et US3 (deux lots)** : pour chaque trou, établir code ou données, les débuts de fonction
   (appels `bsr`/`jsr`, pointeurs, prologues), puis écrire et prouver les fonctions.

## Success Criteria

- **SC-001** : les 7 preuves SHC comptent ; preuves et `check_proofs_symbols` verts.
- **SC-002** : chaque trou classé (code, données, rembourrage) avec ses preuves.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [216].
