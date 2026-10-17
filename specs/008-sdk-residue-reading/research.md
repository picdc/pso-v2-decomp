# Research — Phase 9

## R1. Unités (US1)
Méthode de [docs/28](../../docs/28-units.md) et [31](../../docs/31-units-2.md). Priorité aux
unités qui augmentent la part **écrite à la main** ; éviter les PNJ, portes et formes touchées
par le blocage « `this` en dernier ».

## R2. Lecteurs E et F (US2)
Méthode de [docs/32](../../docs/32-analysis-names-3.md) ; E < 8C150000, F ≥ 8C150000 (hors SDK) ;
sortie dans `build/p9-us2/` et `build/p9-us3/` ; fusion par l'agent principal.

## R3. Champs (US3)
Méthode de [docs/33](../../docs/33-field-roles-2.md) ; priorité aux champs lus (pas seulement
passés au SDK) et aux classes encore peu nommées ; candidats relevés par les lecteurs de la
phase 8 (docs/32).

## R4. Résidu du SDK (US4)
Sources : aucun en-tête du SDK n'est présent hors dépôt (seulement les bibliothèques) et aucun
n'est téléchargé (FR-003) ; on utilise `../misc/dc-re-ghidra/sdk-symbols.txt`, les tables de
symboles des bibliothèques R10.1 déjà présentes (noms des modules voisins) et les noms déjà
appariés, chaînes
de version et de debug de la zone SDK, ordre des fonctions dans une section (les fonctions
d'un même module se suivent ; les voisins exacts encadrent l'inconnue), appels vers et depuis
des fonctions nommées, prototypes (arité, retour) comparés à `analysis-signatures.csv`.
Sortie : `symbols/sdk-analysis-names.csv` (format de `analysis-names.csv`, provenance
`sdk-analysis`) fusionné par `tools/name_functions.py` (jamais au-dessus d'un `sdk-exact`) ;
corrections d'étiquettes dans le générateur qui les produit (`match_sdk_libs.py`,
`sdk-crc-overrides.txt`…).
