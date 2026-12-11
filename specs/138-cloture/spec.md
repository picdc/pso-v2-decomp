# Feature Specification: Phase 139 — clôture

**Feature Branch**: `138-cloture`

**Created**: 2026-12-11

**Status**: Lancée (phase 138 close, commit 7aac4ddd)

**Input**: stratégie acceptée par l'utilisateur : phase 137 (`sdk_text`), phase 138 (architecture), puis une
phase de clôture, puis fin de l'enchaînement.

## User Stories

1. **US1 (P1)** : corrections de `symbols/` relevées par la phase 138 (fin de `docs/arch/README.md`) :
   vtables mal nommées ou sans classe, anciens noms dans `proofs.csv`, champs de `TQuestThread`, tables sans
   nom. Chaque correction prouvée par le code ; passes jusqu'au point fixe à l'intégration.
2. **US2 (P1)** : relecture contradictoire de `docs/arch/` : tirage de 60 affirmations marquées prouvé ou
   analyse certaine, vérifiées contre le code (`build/baserom.bin`, preuves) ; corrections dans `docs/arch/`.
3. **US3 (P1)** : reproductibilité : clone neuf du dépôt, outils externes par liens, `make_baserom.py`,
   `run_proofs.sh`, `rebuild.sh` ; `symbols/`, `build/decomp`, `build/src` identiques au commit.
4. **US4 (P1)** : bilan du projet (`docs/243-bilan-projet.md`) : état chiffré, méthode, ce qui reste (et
   pourquoi), comment reprendre ; point de reprise de CLAUDE.md condensé.

## Success Criteria

- **SC-001** : 0 contradiction, 0 échec, point fixe ; `arch_check` 0 erreur après les renommages.
- **SC-002** : taux d'erreur de `docs/arch/` mesuré et chaque erreur trouvée corrigée.
- **SC-003** : reconstruction depuis un clone neuf identique (md5 de `symbols/` et des exports).
- **SC-004** : `docs/243-bilan-projet.md` et CLAUDE.md permettent à un agent neuf de reprendre.
