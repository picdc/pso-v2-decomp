# Data model — Phase 7

| Entité | Champs | Règles |
|---|---|---|
| **CompleteUnit** | unité, fichier source, fonctions, octets | Chaque fonction de la plage est prouvée à l'octet |
| **AnalysisName** | (phase 6) | Note d'indices ; pas d'écrasement d'un nom de confiance supérieure |
| **AnalysisSignature** | adresse, nom, prototype, provenance `analysis`, confiance, note | Types connus des en-têtes ; nombre de paramètres cohérent avec les registres lus |
| **OpenPoint** | numéro, statut (`fixed`/`wontfix`), preuve | Correction dans un générateur |
