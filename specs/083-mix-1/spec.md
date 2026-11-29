# Feature Specification: Phase 84 — deux lots SHC, deux lots mwshc

**Feature Branch**: `083-mix-1`

**Created**: 2026-11-29

**Status**: Ready (phase 83 close)

**Input**: choix de l'utilisateur après la phase 83 : « mélange 2 SHC + 2 mwshc » ; mesure SHC
séparée dans `tools/coverage.py`.

## Contexte (fin de phase 83)

- recompilation : 13 208 fonctions du jeu, 81,20 %, 1 010 unités ([186]).
- Îlots SHC, mesurés à part (`shc_matched`, `shc_matched_bytes_pct`) : 267/1 153 fonctions,
  10,89 % des octets.

## User Stories

1. **US1 — Mesure SHC (P1)** : colonnes `shc_matched` et `shc_matched_bytes_pct` de
   `tools/coverage.py` (fait au lancement).
2. **US2 — Pile PPP/TCP (P1, lot 1)** : objets restants de la seconde moitié d'`access_ppp_tcp`
   (`pk_drv`, `ppp`, `pppapi`, `pppchap`, `pppcon`, `pppfsm`, `pppipcp`, `ppplcp`, `ppppap`, `slhc`,
   `tcphdr`, `mdmAPI_`, `mdm_scif_*`).
3. **US3 — dricas_auth (P1, lot 2)** : objets restants (MD5, SHA-1, DES, RC4, RSA, grands entiers,
   ASN.1/X.509, SSL).
4. **US4 — Grosses fonctions mwshc (P1, lots 3 et 4)** : `TBoss1Dragon`, `TBoss2DeRolLe` ;
   `TObjPlayer`, `TLobby`, `TObjAction`.

## Success Criteria

- **SC-001** : ≥ 82,0 % des octets du jeu ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 20 % des octets des îlots SHC (`shc_matched_bytes_pct`).
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : usage par sous-agent relevé dans [187].
