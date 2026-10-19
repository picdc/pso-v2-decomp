# Feature Specification: Phase 21 — unités, états et rôles restants, vtables, champs

**Feature Branch**: `020-units-states-vtables-fields`

**Created**: 2026-10-19

**Status**: Ready (phase 20 close)

**Input**: enchaînement des phases demandé par l'utilisateur.

## Contexte (fin de phase 20)

- 20 010 fonctions, 98,5 % nommées (97,6 % des octets) ; reliquat classé en [88] : 35 états
  d'ennemis au sens inconnu, 113 rôles partiels (spéculatifs), modem DSP (≈ 90), Kamui (22) ;
- 72 noms structurels, 20 vtables anonymes ([82] §2) ;
- 15 428 signatures (77 %) ; 4 326 champs nommés sur 7 159 accédés ;
- 5 114 fonctions recompilées, 17,47 % des octets du jeu, 637 unités ; blocages en [87], [91]
  (TAdVmuSaveCheck `run_task`, TQuestListOnline à héritage multiple, `mp_add`) ;
- contrôle preuves ↔ symboles dans `rebuild.sh` : 0 contradiction ([89]).

## User Stories

1. **US1 — Unités (P1)** : +30 unités, ≥ 18,5 %.
2. **US2 — États et rôles restants (P2)** : états d'ennemis, rôles partiels, modem, Kamui ;
   deux indices concordants ; `named_pct` ≥ 98,8 %.
3. **US3 — Vtables et noms structurels (P3)** : vtables anonymes restantes, slots `_vNN` ;
   structurels < 50.
4. **US4 — Champs (P4)** : +400 champs, dont `TItemReverseTech*` ([92] §4) et les classes de
   jeu encore pauvres.
5. **US5 — Flycast (conditionnelle)** : dumps hors ligne ([84], [85]).

## Success Criteria

- **SC-001** : ≥ 30 unités ; ≥ 18,5 % des octets recompilés ; `check_proofs_symbols` vert.
- **SC-002** : ≥ 100 noms ; `named_pct` ≥ 98,8 % ; échantillon ≥ 18/20.
- **SC-003** : ≥ 8 vtables nommées ; structurels < 50.
- **SC-004** : ≥ 400 champs ; échantillon ≥ 18/20.
- **SC-005** : point fixe en au plus 3 passes.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] sur les dumps ; contrôle [89] vert.
