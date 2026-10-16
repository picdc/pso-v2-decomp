# Data model — Phase 6

| Entité | Champs | Règles |
|---|---|---|
| **MatchedFunction** | adresse, fichier source, symbole, hypothèses | Correspond à l'octet hors relocations ; listée par `run_proofs.sh` |
| **AnalysisName** | adresse, nom, provenance `analysis`, confiance, note (indices) | Identifiant C unique ; ne remplace pas un nom de confiance supérieure ; note non vide |
| **FieldRole** | classe, offset, nom, type, provenance `analysis`, confiance, note | Unique dans la classe et ses ancêtres ; hérité ; largeur compatible |
| **Global** | adresse, nom, type, provenance, confiance, note | Passe `check_globals.py` sur les 23 dumps |
