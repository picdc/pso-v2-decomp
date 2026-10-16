# Contrat : fichiers de la phase 5

Conventions générales : celles des phases précédentes (CSV UTF-8, adresses sur 8 chiffres hexa
majuscules, lignes triées, colonnes `provenance`/`confidence`/`note`, règles d'application).

Nouvelles provenances : `handler-flow`, `newserv-struct`, `accessor`, `data-table`,
`tu-evidence`, `propagation:<règle>`.

## `symbols/field-names.csv` (chantier 1)

```
class,offset,name,type,provenance,confidence,note
```

`tools/class_layouts.py` fusionne ce fichier. Le nom remplace `f_XXXX`, et le type, s'il est
renseigné, doit être compatible avec la largeur observée.

## `symbols/data-tables.csv` + `symbols/types/data.h` (chantier 2)

```
address,name,entry_type,count,provenance,confidence,note
```

`note` cite la vérification (valeur et source indépendante).

## `symbols/translation-units.csv` (chantier 3)

```
start,end,name,evidence,provenance,confidence,note
```

Les plages sont disjointes et couvrent tout le code du jeu. `evidence` est une liste d'indices
séparés par `;`.

## Propagation (chantier 4)

Entrées ajoutées à `symbols/function-names.csv` (format de la phase 3) avec
`provenance=propagation:<règle>`. La liste des règles et leur score d'échantillon figurent
dans la doc du chantier.
