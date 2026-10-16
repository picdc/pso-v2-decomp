# Research — Phase 8

## R1. Unités (US1)
Même méthode que [docs/28](../../docs/28-units.md). Cibles : unités de `translation-units.csv`
petites et homogènes non encore couvertes (objets de carte `TO*`, effets, fenêtres simples,
ennemis à peu de fonctions). Blocage « `this` chargé en dernier dans le délai du `jsr` » :
hypothèses à tester — idiome source (appel via pointeur de membre, `this` recopié dans une
locale, appel virtuel qualifié), options `-opt` de `mwshc` (ordonnancement, `-inline`),
`#pragma` d'ordonnancement ; si rien ne marche, consigner « autre build du compilateur ».

## R2. Lecteurs C et D (US2)
Méthode de [docs/25](../../docs/25-analysis-names.md) et [29](../../docs/29-analysis-names-2.md).
Partage : C < 8C150000 (2 445 anonymes), D ≥ 8C150000 hors SDK (≈ 4 000). Sortie dans
`build/p8-us2/` et `build/p8-us3/`, fusion par l'agent principal.

## R3. Champs (US3)
Méthode de [docs/26](../../docs/26-field-roles.md) ; priorité aux classes du jeu les plus
instanciées (entités, ennemis, joueur, fenêtres) et aux champs les plus accédés de l'export
typé. Sortie `symbols/analysis-fields.csv` (même fichier, chantier propriétaire unique).

## R4. Pointeurs typés (US4)
Dans `tools/signatures/` (synth) : un paramètre `void *` devient `T *` si (a) les appelants
passent tous une valeur de type `T *` connu (variable typée, `this` d'une méthode, retour d'une
fonction typée, globale typée) ou (b) le paramètre est passé à un appelé dont le paramètre est
`T *`, et (c) les accès de l'appelé restent dans `sizeof(T)`. Point fixe sur le graphe d'appels.
Contrôle : `check_types`, preuves (`tests/mwshc`).

## R5. Globales (US5)
Méthode de [docs/27](../../docs/27-globals.md) ; candidates déjà relevées (8C428D58 chef de
partie, 8C42D640/644/648 requêtes, 8C42D608 séquence de retour, 8C4794F0, 8C291C20, 8C4ED1C0/C4,
8C4ECFD4, 8C477C80 unitxt, règles 8C4EBF94, fenêtres du lobby 8C42D104–8C42D120).
