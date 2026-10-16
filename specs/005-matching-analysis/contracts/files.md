# Contrat : fichiers de la phase 6

Conventions générales des phases précédentes : CSV UTF-8, adresses sur 8 chiffres hexa
majuscules, lignes triées, colonnes `provenance`/`confidence`/`note`, aucune ligne sans note.

Nouvelle provenance : `analysis` (lecture du code par un agent ; la note cite les indices :
chaînes, appels SDK ou nommés, champs, constantes, appelants).

## Chantier 1 — `tests/mwshc/`

Format des fichiers de preuve inchangé (`docs/14-proofs.md`). Ajouts :
- `tests/mwshc/include/*.h` : déclarations partagées, incluses par `#include "include/x.h"` ;
- `tools/match_candidates.py` → `build/match-candidates.csv` (dérivé, non versionné) ;
- `symbols/proofs.csv` : une ligne par hypothèse confirmée (format inchangé) ;
- `tools/coverage.py` : colonnes `matched` (fonctions recompilées) et `matched_bytes_pct`
  (part des octets du code du jeu), lues dans `build/logs/00-proofs.log` ou recalculées.

## Chantier 2 — `symbols/analysis-names.csv`

```
address,name,provenance,confidence,note
```

Lu par `tools/name_functions.py`. Un nom `analysis` remplace un nom généré de confiance
inférieure ou égale ; jamais un nom `certain` d'une autre source, un nom de méthode
(`method-names.csv`) ou SDK.

## Chantier 3 — `symbols/analysis-fields.csv`

```
class,offset,name,type,provenance,confidence,note
```

Lu par `tools/field_names.py`, prioritaire sur `pointee-type` et les noms numérotés ;
fusionné ensuite par `class_layouts.py` comme les autres noms de champs.

## Chantier 4 — `symbols/globals.csv`

Format de la phase 3 inchangé ; types dans `symbols/types/globals.h`. `check_globals.py`
doit sortir à 0.
