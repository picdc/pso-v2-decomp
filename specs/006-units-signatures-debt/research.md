# Research — Phase 7

## R1. Unités complètes (chantier 1)

**Decision** : choisir des unités de `symbols/translation-units.csv` petites et homogènes (classes
déjà en partie recompilées, peu de flottants), écrire **un fichier source par unité**
(`tests/mwshc/units/<unité>.cpp`) avec toutes ses fonctions dans l'ordre de l'image, et ajouter
un contrôle (`tools/match_units.py`, ou une option de `mw_compare.py`) qui déclare une unité
complète quand chaque fonction de sa plage est `@addr` d'une preuve qui passe. Les fonctions
déjà prouvées ailleurs peuvent être déplacées dans le fichier d'unité. Mesure ajoutée à
`coverage.py` : `units_complete`.

**Alternatives** : édition de liens d'un objet complet avec `mwldshx` et comparaison de plage —
reportée : les données de l'unité (`.rodata`, pools de chaînes) exigent de reconstruire aussi
les données ; consigné comme piste.

## R2. Noms par analyse, deux lecteurs (chantiers 2 et 3)

**Decision** : méthode de la phase 6 ([docs/25](../../docs/25-analysis-names.md)). Partage par
adresse : lecteur A < 8C150000 (≈ 2 870 anonymes), lecteur B ≥ 8C150000 (≈ 4 400). Chacun écrit
son propre fichier de lot (`build/p7-us2/names.csv`, `build/p7-us3/names.csv`, format de
`analysis-names.csv`) ; l'agent principal fusionne dans `symbols/analysis-names.csv` après
relecture. Aucun des deux ne modifie `name_functions.py`.

## R3. Signatures par analyse (chantier 4)

**Decision** : `symbols/analysis-signatures.csv` (format de `signatures.csv`, provenance
`analysis`), lu par `tools/gen_types.py`, qui le fusionne dans `symbols/signatures.csv` sans
écraser une signature `newserv`/`manual` de confiance supérieure ; les preuves (`proofs.csv`)
promeuvent en `certain`. Cibles : fonctions nommées les plus appelées (méthodes avec `this`
typé, fonctions par analyse, utilitaires). Paramètres lus sur le SH-4 (r4–r7, puis pile ;
fr4–fr11 pour les flottants), largeur et signe d'accès, type pointé (classes de `classes.h`,
structures de `commands.h`, `globals.h`, `data.h`). `ApplyTypes.java` applique déjà
`signatures.csv`.

## R4. Dette (chantier 5)

| # | Point | Approche |
|---|---|---|
| 1 | 4 classes identifiées (`TWindowBase` vt8C272C30, `TWindowAddition` vt8C275420, `TWindowMenuIconLine` vt8C281D98, `TWindowMenuInfomation` vt8C282858) | règle dans `class_hierarchy.py` (nom écrit dans `m_name` par l'init appelée par le ctor) |
| 2 | Doublons de noms de classe (`TObjContainerBase`, `TObjEneDf2Bringer_Eff_TpAbsorb1`, `TObjHexLine`) | désambiguïser dans `class_hierarchy.py` |
| 3 | Plage de la libc Hitachi (≈ 8C12B388–8C130810) | `source-layout.csv` |
| 4 | Règle `ctor-init` (r4 = membre et non `this`) | durcir dans `name_functions.py`, mesurer |
| 5 | `current_area` = étage | renommer `current_floor` dans `globals.csv` et les références |
| 6 | 54 cibles de `game_mode_table` hors `functions.csv` | `function_bounds.py` |
| 7 | Préfixe de 8C05B4C8 | `pso_gc_match.py` / règle de slot partagé |
| 8 | `gen_types` à régénérer à la main après de nouvelles preuves | `rebuild.sh` régénère puis vérifie |
| 9 | Pivots anonymes (8C1AD128…) | transmis aux lecteurs (chantiers 2 et 3) |
