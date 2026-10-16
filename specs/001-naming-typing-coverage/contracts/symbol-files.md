# Contrat : fichiers de symboles produits en phase 2

Tous les fichiers sont en CSV UTF-8 avec en-tête, séparateur `,`, sans guillemets (aucun champ
ne contient de virgule). Les adresses sont en hexadécimal majuscule sur 8 chiffres, sans `0x`.
Les lignes sont triées par adresse. Colonnes communes :

- `provenance` : `newserv` | `solo-enhancement` | `sdk-signature` | `vtable` | `dumps` |
  `ctor-chain` | `dtor-chain` | `pso-gc` | `bb` | `manual` | `heuristic:<script>`
- `confidence` : `certain` | `probable` | `speculative`
- `note` : texte libre court, sans virgule (justification, conflit, adresse de preuve)

## `symbols/memory-map.csv` (fondation)

```
start,end,name,perms,note
8C010000,8C26C140,game_text,r-x,...
```
`end` est exclusif. Aucune plage ne doit en chevaucher une autre.

## `symbols/class-hierarchy.csv` (chantier 1)

```
vtable,class,parent_vtable,status,ctor,dtor,provenance,confidence,note
```
- `class` : nom issu d'une chaîne `"T…"` de l'image, ou vide.
- `parent_vtable` : adresse, ou vide si `status` vaut `root` ou `orphan`.
- `status` : `named` | `unnamed` | `root` | `orphan`.
- `ctor`, `dtor` : adresses de fonctions, séparées par `;` s'il y en a plusieurs.

## `symbols/method-names.csv` (chantier 2)

```
address,name,class,slot,provenance,confidence,note
```
- `slot` : index dans la vtable, ou `-` pour une méthode non virtuelle.
- `name` : identifiant C valide, forme `Classe_methode`.

## `symbols/compiler.md` (chantier 3)

Ce n'est pas un CSV : c'est le document de conclusion (cf. FR-007), reproduit dans
`docs/07-compiler.md`.

## `symbols/types/*.h` + `symbols/signatures.csv` (chantier 4)

En-têtes C analysables par le parseur de Ghidra : types `u8/u16/u32/s*/f32` définis dans
`symbols/types/base.h`, sans `#include` système.

```
address,name,signature,provenance,confidence,note
```
- `signature` : prototype C complet, avec `;` remplacé par rien et sans virgule hors liste de
  paramètres. Les paramètres sont séparés par ` | ` dans le CSV, et le script les reconvertit en
  virgules.

## Règles d'application (tous scripts Ghidra)

1. Ne jamais renommer une fonction dont le symbole est `USER_DEFINED` ou `IMPORTED`.
2. Remplacer un nom `ANALYSIS` seulement si la confiance de la nouvelle entrée est
   `probable` ou plus. L'ancien nom est alors ajouté au commentaire de plateau.
3. Écrire en commentaire de plateau : `[provenance/confidence] note`.
4. Afficher un résumé `Script: N appliqués, M ignorés (raison)` en fin d'exécution.
