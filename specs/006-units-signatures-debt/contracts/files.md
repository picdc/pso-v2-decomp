# Contrat : fichiers de la phase 7

Conventions des phases précédentes (CSV triés, adresses en 8 chiffres hexa majuscules,
`provenance`/`confidence`/`note`, note non vide).

## Chantier 1
- `tests/mwshc/units/<unité>.cpp` : une source par unité complète (format de preuve inchangé,
  annotation `// @unit <nom de translation-units.csv>`).
- `tools/match_units.py` (ou option de `mw_compare.py`) : liste des unités complètes/partielles.
- `tools/coverage.py` : colonne `units_complete`.

## Chantiers 2 et 3
- `build/p7-us2/names.csv` et `build/p7-us3/names.csv` : format de `symbols/analysis-names.csv`.
  Fusion par l'agent principal.

## Chantier 4
- `symbols/analysis-signatures.csv` : `address,name,signature,provenance,confidence,note`,
  provenance `analysis` ; fusion par `tools/gen_types.py` dans `symbols/signatures.csv`.

## Chantier 5
- Corrections dans les générateurs ; `docs/19-open-points.md` complété par une section phase 7.
