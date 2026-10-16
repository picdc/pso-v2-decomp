# Data model — Phase 3

| Entité | Champs | Règles |
|---|---|---|
| **FunctionName** | adresse, nom, source, provenance, confiance, note | Identifiant C valide, unique : en cas de collision, suffixe `_<ADDR>`. `speculative` → commentaire seulement. Une propagation (`callgraph`) a au plus la confiance de sa cible |
| **Global** | adresse, nom, type, provenance, confiance, note (valeur observée) | Le type est résolu par `symbols/types` ou est un type de base. Valeur compatible dans **tous** les dumps où la globale est initialisée |
| **Proof** | fichier, hypothèse, symboles confirmés, fonctions (adresse, symbole), attendu (match / échec) | Rejouable, sans octet masqué hors relocations. Une preuve réussie fait passer les symboles `@confirms` à `certain` (provenance `mwshc-proof`) |
| **ImageSource** | origine, sha1, taille, différences classées | Classes : `ep-patch`, `runtime-state`, `bss`, `relocation`, `unexplained` (doit être vide pour réussir) |
