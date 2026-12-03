# Feature Specification: Phase 92 — cibles jamais tentées (recensement strict)

**Feature Branch**: `091-target-2`

**Created**: 2026-12-03

**Status**: Ready (phase 91 close)

**Input**: choix de l'utilisateur après la phase 90 : « continuer, ciblé ». Seulement des
fonctions jamais tentées, sans reprise d'impasses.

## Contexte (fin de phase 91)

- Recompilation : 13 358 fonctions du jeu, 86,92 %, 1 013 unités ([194]).
- Îlots SHC : 598/1 153 fonctions, 30,52 % des octets.
- **Recensement strict** : une fonction est « tentée » si son adresse figure dans un fichier de
  `tests/mwshc/` (preuve ou `near`).
  - Jeu : 571 fonctions non prouvées (235 Ko), dont **534 déjà tentées** et **37 jamais tentées**
    (19,5 Ko).
  - Îlots SHC : `dricas_auth` 129 jamais tentées (21,7 Ko) ; `access_ppp_tcp` 96 (14,8 Ko,
    surtout ASK) ; `hitachi_libc` 15 (2,7 Ko).

## User Stories

1. **US1 — `dricas_auth` (P1, lot 1)** : les 129 fonctions jamais tentées (bignum SSL, ASN.1,
   X.509, SSL).
2. **US2 — `access_ppp_tcp` et libc (P1, lot 2)** : les 96 fonctions jamais tentées (scores et
   candidats ASK, PPP) et les 15 de la libc.
3. **US3 — mwshc (P1, lots 3 et 4)** : les 37 fonctions du jeu jamais tentées, en deux listes
   équilibrées par octets (fenêtres, quêtes, `cmode`, objets ; objets et rendu).

## Success Criteria

- **SC-001** : ≥ 87,2 % des octets du jeu ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 31,5 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [195] (fonctions et jetons par lot).
