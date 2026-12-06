# Feature Specification: Phase 125 — `near` à petit écart en profondeur, hygiène des outils

**Feature Branch**: `124-near-6`

**Created**: 2026-12-06

**Status**: Ready (phase 124 close)

**Input**: docs/228. La portée des locales est épuisée (P9.1280 en SHC ; balayage sans gain en mwshc).
Restent 16 `near` du jeu à 10 octets ou moins et environ 16 SHC. Restes d'outils : mesure de
8C226054 (39 ou 43), noms ELF des `// near` que `mw_compare.py` ne retrouve pas, garde-fous de
`permute.py`, nom de 8C12BA18 (`log10`).

## User Stories

1. **US1 (P1)** : `near` à petit écart, en profondeur : lecture instruction par instruction de l'écart
   restant, hypothèse nommée (registre, délai, ordre, pool), essai ciblé ; `permute.py` jusqu'à 30
   minutes par fonction et plusieurs graines. Trois lots : jeu (deux), SHC (un).
2. **US2 (P2)** : outils : garde-fous de sens dans `permute.py` (temporaire sous un `if` sans accolades,
   incrément d'une temporaire, copie lue avant écriture) ; une seule mesure d'écart ; noms ELF dans les
   `// near` ; 8C12BA18.

## Success Criteria

- **SC-001** : fonctions prouvées en hausse ; 0 échec, 0 contradiction ; point fixe.
- **SC-002** : bilan dans [229].
