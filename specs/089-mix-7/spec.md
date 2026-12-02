# Feature Specification: Phase 90 — deux lots SHC, deux lots mwshc

**Feature Branch**: `089-mix-7`

**Created**: 2026-12-02

**Status**: Ready (phase 89 close)

**Input**: enchaînement des phases ; partage choisi par l'utilisateur en phase 84.

## Contexte (fin de phase 89)

- recompilation : 13 329 fonctions du jeu, 86,07 %, 1 011 unités ([192]).
- Îlots SHC : 561/1 153 fonctions, 28,00 % des octets.

## User Stories

1. **US1 — ASK (P1, lot 1)** : scores, candidats (objet de 29 fonctions), lecture, romaji,
   `caseD_*`, dictionnaire système ; `comkan_henkan`.
2. **US2 — dricas et libc (P1, lot 2)** : `near` du magasin racine, `mp_add` / `ssl_bn_divmod`,
   ASN.1/X.509 ; `strtol`, `_in_*` de la libc.
3. **US3 — mwshc (P1, lots 3 et 4)** : `TTecCtrl`, Re2Flower, `TLockOnCursor`, DarkGunner,
   Bm5Wolf, Dubchik ; `TWindowSubComCard`, Canadin, DeRolLe, `TWindowKeyBoardSoft`,
   `TObjWarpBoss`, PanBARA.

## Success Criteria

- **SC-001** : ≥ 86,6 % des octets du jeu ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 30 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : usage par sous-agent relevé dans [193].
