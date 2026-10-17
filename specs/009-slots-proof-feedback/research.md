# Research — Phase 10

## R1. Unités (US1)
Méthode des docs 28, 31 et 36. Priorité aux unités de 2 fonctions ou plus et à la part écrite à
la main ; initialiseurs statiques volumineux (Boss4, slime) ; éviter le blocage de l'ordre de
`this`.

## R2. Lecteurs G et H (US2)
Méthode des docs 25, 29, 32 et 37 ; G < 8C150000, H ≥ 8C150000 (hors SDK) ; sortie dans
`build/p10-us2/` et `build/p10-us3/` ; fusion par l'agent principal.

## R3. Slots virtuels (US3)
Entrée `symbols/slot-names.csv` : `vtable,slot,name,provenance,confidence,note`. La vtable est
celle de la classe qui **définit** le slot ; le nom est un verbe de rôle sans préfixe de classe.
`tools/pso_gc_match.py` le lit et produit pour chaque redéfinition `Classe_<nom>`, avec une
provenance `slot-analysis`. Sont prioritaires sur ce nom : les noms pso-gc, `certain`, ceux de
`method-names.csv` par une autre couche, et les noms d'analyse de la fonction elle-même.
Indices : appels virtuels `(*(vtable + 4*slot))(this…)` dans les fonctions nommées, rôle commun
des redéfinitions, constantes, appels SDK. Priorité aux slots qui ont le plus de redéfinitions
encore structurelles.

## R4. Retour des preuves (US4)
Inventaire des contradictions (docs 24, 28, 31, 36, et notes des preuves), puis correction dans
le générateur concerné :
- signatures : `symbols/proof-signatures.csv` (nouveau ; format de `signatures.csv`, provenance
  `proof`, `certain`), fusionné par `gen_types.py` au-dessus de `analysis` ;
- bornes : `function_bounds.py` / `function-bounds.csv` ;
- types de globales : `globals.csv` / `globals.h` ;
- classes et vptr décalés : `class_hierarchy.py` ou `class_layouts.py` ;
- noms trompeurs : propositions dans `build/p10-us5/analysis-name-fixes.csv`, appliquées par
  l'agent principal.

## R5. Champs (US5)
Méthode des docs 26, 33 et 38 ; priorité aux champs lus et testés.
