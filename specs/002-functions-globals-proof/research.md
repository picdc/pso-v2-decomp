# Research — Phase 3

## R1. Sources de noms pour les fonctions non virtuelles (chantier 1)

**Decision** : quatre sources, appliquées dans cet ordre de confiance décroissante :
1. **Chaînes de journal ou de debug** référencées par une fonction, comme les noms SEGA déjà
   exploités par US2 pour `TProtocol` (`SndLogin2`…), les noms de fichiers et les messages
   d'assertion. Confiance `probable` si la chaîne nomme une action, `speculative` si elle est
   seulement descriptive (dans ce cas : commentaire seulement).
2. **Appelants de constructeurs** : une fonction qui alloue (`operator new` / `malloc9`) puis
   appelle `X_ctor` est une fabrique de `X` (`X_create`) ; une table de pointeurs vers de telles
   fabriques est une table de création, indexée par type d'objet ou d'ennemi. Le recoupement
   avec les identifiants d'ennemis de newserv (`notes/`, `src/`) fournit les noms des index.
3. **Données nommées** : une fonction qui est la seule à écrire une globale nommée, ou qui
   manipule exclusivement une structure typée, en hérite un nom de module.
4. **Propagation par graphe d'appels** : un wrapper trivial (un seul appel, des arguments
   transmis) prend le nom de sa cible avec le suffixe `_wrap`. Ce n'est jamais une source
   indépendante, et la confiance est plafonnée à celle de la cible.

**Rationale** : sources vérifiables dans l'image, sans dépendance externe, qui sert de
contrôle (échantillon 18/20, SC-003).

**Alternatives considered** : BSim ou appariement avec le binaire PAL. Le projet PAL n'a que
des noms mécaniques, et ce serait un chantier en soi. Le dump Ghidra BB est indisponible.

## R2. Globales (chantier 2)

**Decision** : un fichier `symbols/globals.csv`, appliqué par un script Ghidra qui crée label et
type de donnée (types de `symbols/types/*.h`). Validation : la valeur dans chaque dump doit être
compatible avec le type (pointeur dans la RAM DC ou nul, entier dans une plage plausible).

## R3. Suite de preuves (chantier 3)

**Decision** : des fichiers `tests/mwshc/*.cpp` marqués `// @addr ADDR nom`, rejoués par un
script `tools/run_proofs.sh` (code de sortie 0 si tout correspond). Chaque fichier déclare
l'hypothèse qu'il confirme et le symbole impacté (commentaire structuré `// @confirms <fichier
symboles> <adresse>`). La contre-épreuve est un fichier marqué `// @expect-fail`, qui doit
échouer. Les cibles prioritaires sont les fonctions courtes et feuilles : accesseurs de
`TItem`/`TObjPlayer`, handlers 6x simples, runtime (`__ptmf_test`, division).

## R4. Image vierge (chantier 4)

**Constat** : `newserv decrypt-dcv2-executable --simple` sur `2_DP.BIN` (EP) a donné la clé
`00000000`, avec une sortie identique à l'entrée. Le mode non simple demande
`DP_ADDRESS.JPN` + `KATSUO.SEA` + `IWASHI.SEA`. Le projet PAL décode à partir de l'ISO de la
piste de données **et** de la piste 3 brute.

**Decision** : un sous-agent étudie le code source du décodeur newserv
(`src/DCSerialNumbers.cc`), le contenu des pistes (`../pso-solo-enhancement/cdi-work/`) et la
documentation du projet PAL. Il produit `tools/decode_disc_image.py` (ou un appel documenté à
newserv) et un rapport de différences. Les fichiers disque et l'image produite restent dans
`build/`.

## R5. Organisation

**Decision** : quatre sous-agents en parallèle, chacun sur une copie Ghidra (`build/ghidra-p3-N`)
et avec des fichiers disjoints. L'agent principal intègre dans l'ordre : globales → noms → preuves
(mises à jour de confiance) → image. Le pipeline est relancé deux fois (SC-007).
