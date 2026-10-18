# Feature Specification: Phase 14 — rendu FPSCR, îlots tiers, unités, slots et classes restants

**Feature Branch**: `013-fpscr-islands-units`

**Created**: 2026-10-18

**Status**: Ready (phase 13 close, point fixe confirmé)

## Contexte (fin de phase 13, à confirmer au bilan)

- 19 970 fonctions, ~89 % nommées (~88 % des octets) ; **réservoir de lecture du jeu épuisé**
  ([58]) : ce qui reste est dans les îlots SHC (PPP/TCP, Dricas, kana-kanji) ou structurel ;
- 10,07 % des octets du jeu recompilés ; 354 unités complètes ;
- propositions non intégrées de [61] : 91 noms d'îlots, 24 variables, 27 noms et 10
  contradictions dans la zone SDK, 7 débuts de fonction, début de l'îlot `shc_misc` (8C23C08C) ;
- **rendu Ghidra** : ~3 100 fonctions montrent des doubles branches `cVar = '\0'` parce que
  Ghidra ne sait pas que les bits `FPSCR.SZ/PR/FR` sont conservés par un appel ([45] P6.1, [60]
  §5 et §8 : recette `SpecExtension` + convention d'appel) ; 3 091 fonctions affichées
  `(this,...)` par l'étape 3 d'ApplyTypes ([60]).
- ~300 `Classe_vNN`, 106 vtables anonymes ; Flycast prêt ([51]).

## User Stories

1. **US1 — Rendu FPSCR et `(this,...)` (P1)** : convention d'appel qui conserve `FPSCR.SZ/PR/FR`,
   après vérification que chaque fonction contenant `fschg` le restaure ; mesure avant/après
   (doubles branches, appels `njPrint` lisibles) ; corriger l'affichage `(this,...)`.
2. **US2 — Îlots et zone SDK (P2)** : intégrer les propositions de [61] dans les générateurs
   (sdk-analysis-names, globals, bornes, source-layout) ; trancher les 10 contradictions.
3. **US3 — Unités (P3)** : techniques à projectile, armes incomplètes, famille `TDeadSpot_create`
   (flottant chargé par `mova`), conteneurs, claviers, menus de confirmation.
4. **US4 — Slots et classes restants (P4)** : ~300 `_vNN`, 106 vtables.
5. **US5 — Flycast (P5, conditionnelle)** : séance avec l'utilisateur ([51]).

## Success Criteria

- **SC-001** : doubles branches FPSCR divisées par au moins 5 dans l'export ; aucune régression
  de `check_types` ; `(this,...)` expliqué ou corrigé.
- **SC-002** : propositions de [61] intégrées ou écartées avec raison ; ≥ 80 noms d'îlots appliqués.
- **SC-003** : ≥ 30 nouvelles unités ; octets recompilés ≥ 11 %.
- **SC-004** : ≥ 80 `_vNN` remplacés, ≥ 40 vtables nommées.
- **SC-005** : point fixe en au plus 3 passages.

## Requirements

FR-001 à FR-007 des phases précédentes ; FR-008 : une convention d'appel ajoutée à Ghidra est
générée par un script versionné, jamais posée à la main.
