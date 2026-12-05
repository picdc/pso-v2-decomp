# Feature Specification: Phase 115 — données de RAM marquées constantes

**Feature Branch**: `114-mutability-1`

**Created**: 2026-12-05

**Status**: Ready (phase 114 close)

**Input**: docs/218 : `DreamcastRE.java` (dc-re-ghidra, `markReadOnlyAsConstant`) marque `CONSTANT`
des données écrites seulement par base + décalage. Le décompilateur lit alors leur valeur de vidage
RAM et simplifie le code (`TLobbyBall_render` 8C24154C perd son `switch`). 52 données dans
`data_bss`, 5 dans `sdk_text_var`, 48 dans `system` (47 fonctions lectrices), 801 dans `game_data`.

## User Stories

1. **US1 (P1)** : post-script versionné de `tools/ghidra/` (après `DreamcastRE.java`, sans toucher à
   `tools/external`) qui remet en mutabilité normale les données `CONSTANT` des blocs de RAM
   inscriptibles (`data_bss`, `sdk_text_var*`, `system`), avec un compte dans le journal.
2. **US2 (P1)** : trier les 801 de `game_data` : vraies constantes (jamais écrites : tables, chaînes,
   vtables) contre variables initialisées. Règle tirée de l'image et des références (écriture directe
   ou par base + décalage, preuves), consignée dans un CSV de `symbols/` si elle n'est pas calculable
   à la volée.
3. **US3 (P2)** : mesurer l'effet sur le C (fonctions dont le C change, `switch` retrouvés,
   `TLobbyBall_render`, overrides de table encore nécessaires) et relire un échantillon.

## Success Criteria

- **SC-001** : `TLobbyBall_render` a son `switch` à 7 entrées sans override mortel.
- **SC-002** : aucune valeur de vidage d'une variable écrite n'est propagée comme constante dans le C
  (échantillon relu).
- **SC-003** : 0 décompilation en échec, preuves, `check_types`, `check_proofs_symbols`,
  `check_bodies` verts ; point fixe en au plus 3 passes.
- **SC-004** : bilan dans [219].
