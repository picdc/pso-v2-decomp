# Contrat : fichiers de la phase 4

Conventions générales : celles des phases 2 et 3 (CSV UTF-8, adresses sur 8 chiffres
hexadécimaux en majuscules, triées, colonnes `provenance`/`confidence`/`note`, règles
d'application 1 à 4). Nouvelles provenances : `sdk-exact`, `class-layout`, `bounds-fix`.

## `symbols/sdk-matches.csv` (chantier 1)

```
address,name,library,member,sdk_version,variant,size,masked,provenance,confidence,note
```
- `variant` : `mwerks`, `gnu` ou `hitachi`.
- `name` : symbole C, sans le `_` ELF de tête.
- Seules les correspondances uniques et exactes figurent, toutes avec `confidence=certain`.
- Les ambiguïtés et les quasi-correspondances sont décrites dans la doc, pas dans le CSV.

## `symbols/class-fields.csv` + `symbols/types/classes.h` (chantier 2)

```
class,offset,size,type,name,provenance,confidence,note
```
`classes.h` est **généré** depuis le CSV, la hiérarchie et les tailles d'allocation, avec un
mode `--check`. Il ne redéfinit pas les types de `objects.h` : il les remplace s'il les reprend,
et `objects.h` est alors réduit en conséquence. Ce choix est documenté.

## `tools/gen_sources.py` → `build/src/` + `symbols/source-layout.csv` (chantier 3)

`symbols/source-layout.csv` liste les règles de placement par ordre de priorité
(`pattern,target,reason`). L'arborescence elle-même n'est pas versionnée. `index.csv` est
généré dans `build/src/`.

## `symbols/function-bounds.csv` (chantier 4)

```
address,action,provenance,confidence,note
```
`action` vaut `create` (forcer une entrée), `delete` (faux début) ou `split` (couper une
fonction fusionnée). Il est appliqué par un pré-script avant l'auto-analyse.
