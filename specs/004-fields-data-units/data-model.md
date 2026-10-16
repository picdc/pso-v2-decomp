# Data model — Phase 5

| Entité | Champs | Règles |
|---|---|---|
| **FieldName** | classe, offset, nom, type, source, confiance | Identifiant C unique dans la classe et ses ancêtres. Hérité par les dérivées. Type compatible avec la largeur d'accès |
| **DataTable** | adresse, nom, type d'entrée, nombre, source du format, vérification | Taille × nombre tient dans une zone de données. Au moins une valeur vérifiée indépendamment pour `certain` |
| **TranslationUnit** | bornes, nom, indices | Plages disjointes, couverture complète du code du jeu, déterministe |
| **PropagatedName** | adresse, nom, règle, appelant | Appelant sémantique unique ; règle validée sur échantillon (≥ 18/20) |
