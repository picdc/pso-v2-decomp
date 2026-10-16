# Data model — Phase 4

| Entité | Champs | Règles |
|---|---|---|
| **SdkMatch** | adresse, nom, bibliothèque, membre, version, variante, taille, octets masqués | Unique et exacte, relocations exceptées ; sinon pas de nom |
| **ClassField** | classe, offset, taille, type, nom, source, confiance | Pas de chevauchement dans une classe. Un champ d'une base est hérité par toutes les dérivées. `sizeof(classe concrète)` = taille allouée par sa fabrique |
| **SourceFile** | chemin, règle, fonctions | Chaque fonction est dans un seul fichier ; le placement est déterministe |
| **OpenPoint** | identifiant, origine, description, statut (`fixed`/`wontfix`), preuve ou raison | Statut final obligatoire |
| **BoundsFix** | adresse, action (`create`/`delete`/`split`), source, confiance | Appliqué avant l'analyse ; impact mesuré |
