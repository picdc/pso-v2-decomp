# Research — Phase 11

## R1. Classes anonymes (US1)
Entrée versionnée `symbols/analysis-classes.csv` : `vtable,class,provenance,confidence,note`,
lue par `tools/class_hierarchy.py` (après les noms `m_name` et pso-gc, jamais au-dessus).
Indices : rôle des slots nommés (docs/42), objets des dumps (`symbols/classes.csv`), fabriques
et tables de création par zone, chaînes de debug, constructeurs parents. Noms au style `TObj…`
/ `TItem…` existant ; un nom inventé est marqué comme tel dans la note. `pso_gc_match.py` suit
`class-hierarchy.csv` quand `classes.csv` diverge (8C052284, docs/43).

## R2. Lecteurs I et J (US2)
Méthode des docs 25, 29, 32, 37 et 41 ; I < 8C150000, J ≥ 8C150000 (hors SDK) ; sorties
`build/p11-us2/`, `build/p11-us3/` ; fusion par l'agent principal (`docs/47`).

## R3. Pointeurs typés (US3)
Suite de [34] : structures du SDK reconstruites d'après l'usage (offsets lus et écrits par les
fonctions SDK nommées, tailles d'allocation), dans `symbols/types/sdk.h` (nouveau, provenance
analysis) ; propagation des types d'origine (objets locaux, champs typés de classes.h, rappels
enregistrés) par `tools/signatures/pointers.py`. Aucun en-tête du SDK téléchargé.

## R4. Slots restants et recompilation (US4)
Impasses de docs/42 : nommer le slot dans la classe intermédiaire où le rôle se stabilise
(entrée `slot-names.csv` sur la vtable intermédiaire). Recompilation : verser P2.11 et P6.9
dans `tests/mwshc`, tables de `__sinit` (slime, boss), unités de 2 fonctions ou plus.

## R5. Compilateur et SDK (US5)
Recherche de builds de CodeWarrior for Dreamcast (1.x, 2.x d'autres dates, Engineering Builds)
et du Katana SDK (R9, R10, R11 : en-têtes `include/`) ; téléchargement dans `../misc/` (un
répertoire neuf par archive, données non fiables, rien exécuté avant inspection ; `mwshc` passe
par `wibo` comme aujourd'hui). Chaque build : `tools/run_proofs.sh` avec `MWSHC=` pointé dessus,
puis les sources de §9 (`build/p10-us1/v/`, contre-épreuves) ; résultat dans `docs/50`.
