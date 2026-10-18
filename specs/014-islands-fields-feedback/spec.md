# Feature Specification: Phase 15 — îlots par lecture, champs, retour des preuves, rendu, unités, derniers slots

**Feature Branch**: `014-islands-fields-feedback`

**Created**: 2026-10-18

**Status**: Ready (à confirmer au bilan de la phase 14)

**Input**: « Une fois les passes terminées tu peux passer à la phase 15 ».

## Contexte (fin de phase 14)

- 20 010 fonctions, 89,4 % nommées (88,2 % des octets) ; 260 noms structurels ; 1 087/1 150
  vtables ; 9 102 signatures ; 4 358 fonctions recompilées (11,31 %), 411 unités ;
- le réservoir de lecture du **jeu** est épuisé ([58]) ; ce qui reste sans nom est surtout dans
  les **îlots SHC** (pile PPP/TCP d'ACCESS, Dricas/SSL, kana-kanji ntAsk/ntDic) dont aucune
  bibliothèque de référence n'existe ([61], [63]) — seule la lecture, aidée de la documentation
  `AccessStack.pdf` et des exemples `Sample/Net` (hors dépôt, `../misc/kochise-dreamcast-docs/`),
  peut les nommer ;
- champs : pas de lot depuis la phase 12 (2 331) ;
- rendu : 608 fonctions gardent des doubles branches FPSCR à cause des **appels indirects**
  ([62] : forcer le modèle appelé décale les flottants en fr5) ; 1 234 méthodes restent `(this, ...)` ;
- 11 contradictions preuve ↔ symboles nouvelles ([64] §6) ;
- 68 `_vNN`, 63 vtables anonymes ; unités bloquées (`TORockCave*_create`, [64] §5).

## User Stories

1. **US1 — Îlots par lecture (P1)** : nommer les fonctions des îlots PPP/TCP, Dricas et
   kana-kanji d'après le code, la documentation et les exemples du SDK (faits courts, pas de copie).
2. **US2 — Champs (P2)** : +400 champs, priorité aux classes nommées en phases 11 à 14.
3. **US3 — Retour des preuves et rendu (P3)** : les 11 contradictions de [64] ; appels indirects
   FPSCR ; `(this, ...)` restants.
4. **US4 — Unités (P4)** : `TOKey*`, `TOMineIcon*`, portes `TODoor*`, techniques à projectile,
   `TBoss4Type3` ; nouvelles familles.
5. **US5 — Derniers slots et classes (P5)**.
6. **US6 — Flycast (conditionnelle)** : guide [66] prêt ; séance quand l'utilisateur est disponible.

## Success Criteria

- **SC-001** : ≥ 300 fonctions d'îlots nommées (probable) ; `named_pct` > 90 %.
- **SC-002** : ≥ 400 nouveaux champs ; échantillon ≥ 18/20.
- **SC-003** : 11/11 contradictions avec statut, ≥ 80 % corrigées ; fonctions à doubles branches
  FPSCR < 300 ; `(this, ...)` < 600.
- **SC-004** : ≥ 30 unités ; ≥ 12 % des octets recompilés.
- **SC-005** : ≥ 40 `_vNN` remplacés et ≥ 25 vtables nommées.
- **SC-006** : point fixe en au plus 3 passes.

## Requirements

FR-001 à FR-008 des phases précédentes (provenance, point fixe indépendant de l'export et de
`../misc`, preuve prioritaire, échantillons, documentation française, docs/45, export recommité,
convention Ghidra par script versionné).
