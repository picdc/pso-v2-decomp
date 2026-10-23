# Feature Specification: Phase 45 — renommage des globales de position

**Feature Branch**: `044-globals-rename`

**Created**: 2026-10-23

**Status**: Ready (phase 44 close)

**Input**: décision de l'agent principal (« fais ce qui te semble le plus juste ») : renommer par
rôle les 280 noms de position de [146] avant d'ajouter de nouvelles adresses ; consigne
d'économie (un sous-agent, Sonnet, 80 appels).

## Contexte

- 5 257 globales, 96,45 % des accès `DAT_` ; 280 lignes `<premier lecteur>_data_<adresse>` de
  [146] : rôle non établi, taille en borne basse, échantillon 17/20.

## User Stories

1. **US1 — Renommage (P1)** : pour chaque ligne, lire l'usage dans `build/decomp` (lecteurs,
   champs, constantes) ; nom de rôle quand l'usage le montre ; type et borne corrigés si le code
   le contredit ; ligne laissée telle quelle sinon (note inchangée).
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 150 des 280 lignes renommées par rôle ; échantillon de 20 renommées ≥ 18/20 ;
  `check_globals`, `data_tables --check`, `check_proofs_symbols` verts ; couverture ≥ 96,4 % ;
  budget tenu.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
