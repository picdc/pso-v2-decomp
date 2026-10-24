# Feature Specification: Phase 53 — globales (seizième lot)

**Feature Branch**: `052-globals-16`

**Created**: 2026-10-24

**Status**: Ready (phase 52 close)

**Input**: enchaînement des phases ; alternance ; un sous-agent Sonnet.

## Contexte (fin de phase 52)

- 5 801 globales, 98,0 % des accès `DAT_` (903 jetons, 661 adresses) ; 81 noms de position ;
  ~190 tableaux sans taille non reportés des `@sym` ([154]) ; nouvelles déclarations `@sym` des
  unités de [155].

## User Stories

1. **US1 — Reports (P1)** : `@sym` de données des sources prouvées encore absents (dont [155]) ;
   pour les tableaux sans taille, borne tirée du code (boucle, pas, voisine nommée), sinon pas
   d'ajout.
2. **US2 — Nouvelles globales (P2)** : `DAT_` restants, noms de rôle seulement.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ +60 globales ; ≥ 98,3 % des accès `DAT_` ; contrôles verts ; 0 échec ;
  échantillon ≥ 18/20.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
