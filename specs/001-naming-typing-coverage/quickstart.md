# Quickstart — valider la phase 2

## Prérequis

Ceux de la phase 1 (README) : Ghidra 12 headless, Java 21, Python 3 + numpy, les dumps dans
`../pso-solo-enhancement/dumps`, dc-re-ghidra dans `../misc/dc-re-ghidra`.

## Reconstruire et mesurer

```bash
tools/rebuild.sh                 # pipeline complet, fondation et chantiers compris
python3 tools/coverage.py        # instantané de couverture (functions.csv + fichiers de symboles)
```

Résultat attendu : `coverage.py` affiche une ligne par indicateur de SC-001 à SC-005, avec la
valeur de la phase 1 et la valeur courante.

## Scénarios de validation

| Scénario | Commande | Attendu |
|---|---|---|
| Fondation : constantes résolues | `tools/ghidra/decomp.sh 8C01E920 \| head -20` | plus de `in_FPSCR_SZ`, ni de `DAT_8c01ec1c` ; appel direct à `FUN_8c043774`/son nom |
| Fondation : aucune donnée figée | `python3 tools/check_memory_map.py` | `0` mot variable dans les plages en lecture seule |
| Chantier 1 : non-régression | `python3 tools/class_hierarchy.py --validate` | accord ≥ 95 % avec `classes.csv` (SC-003) |
| Chantier 1 : arbre valide | idem | 0 cycle ; `n_slots(parent) ≤ n_slots(enfant)` partout |
| Chantier 2 : échantillon | `python3 tools/sample_methods.py --seed 2026 -n 20` | 20 noms à vérifier à la main, chacun avec sa justification |
| Chantier 3 : reproductibilité | commandes listées dans `docs/07-compiler.md` | chaque indice se reproduit |
| Chantier 4 : tailles | `python3 tools/check_types.py` | chaque struct a la taille documentée par newserv |
| Déterminisme | `tools/rebuild.sh` deux fois, puis `git diff --stat symbols/` | aucune différence |
