# Contrat : fichiers de la phase 3

Conventions générales identiques au contrat de la phase 2
(`specs/001-naming-typing-coverage/contracts/symbol-files.md`) : CSV UTF-8, adresses hexadécimales
sur 8 chiffres en majuscules, lignes triées par adresse, colonnes `provenance`/`confidence`/`note`,
et les mêmes règles d'application 1 à 4.

Nouvelles valeurs de `provenance` : `string`, `ctor-caller`, `create-table`, `data-ref`,
`callgraph`, `mwshc-proof`.

## `symbols/function-names.csv` (chantier 1)

```
address,name,source,provenance,confidence,note
```
- `source` : `string:<adresse de la chaîne>`, `ctor:<adresse du ctor>`, `table:<adresse>[index]`,
  `global:<adresse>`, `callee:<adresse>`.
- `name` est un identifiant C valide. Pas de nom `speculative` appliqué comme nom de fonction.

## `symbols/globals.csv` (chantier 2)

```
address,name,type,provenance,confidence,note
```
- `type` : un type C résolu par les en-têtes `symbols/types/*.h` ou un type de base, par exemple
  `TObjPlayer *[12]`, `u32` ou `char[16]`.
- `note` cite la valeur observée dans au moins un dump (`pso-ram.bin=0x8CFA2AE0`).

## `tests/mwshc/*.cpp|*.c` + `tools/run_proofs.sh` (chantier 3)

En-tête de chaque fichier :
```
// @hypothesis <texte court>
// @confirms <symbols/fichier.csv|.h> <adresse ou nom de type>      (zéro ou plusieurs)
// @expect-fail                                                     (contre-épreuve seulement)
```
puis des fonctions marquées `// @addr ADDR sous-chaîne-du-symbole`. `tools/run_proofs.sh` sort
avec 0 si chaque fichier normal correspond entièrement et si chaque fichier `@expect-fail`
échoue.

## `symbols/image-sources.md` + `tools/decode_disc_image.*` (chantier 4)

Le rapport donne :
- l'empreinte de l'image décodée et celle de la baserom ;
- le tableau des différences classées : patch EP, état d'exécution, `.bss`, relocation,
  inexpliquée ;
- la commande de reproduction.

L'image elle-même reste dans `build/`.
