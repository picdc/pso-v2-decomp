# Implementation Plan: Phase 3 — fonctions non virtuelles, globales, preuves, image vierge

**Branch**: `002-functions-globals-proof` | **Date**: 2026-10-16 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/002-functions-globals-proof/spec.md`

## Summary

Faire passer la part de fonctions nommées au-dessus de 45 % en nommant des fonctions non
virtuelles (chaînes, appelants de constructeurs et tables de création, données nommées,
propagation). On type aussi les variables globales, on constitue une suite de preuves par
recompilation `mwshc`, et on tente d'obtenir une image vierge depuis le disque. Le travail se
fait en quatre chantiers parallèles confiés à des sous-agents, puis intégrés par l'agent
principal. Les décisions sont dans [research.md](research.md), les formats dans
[contracts/files.md](contracts/files.md).

## Technical Context

**Language/Version**: Python 3.14 (+ numpy) ; Java 21 (scripts Ghidra 12.1.2 headless) ; C/C++
pour les preuves, compilé par `mwshc` 2.4 sous wibo

**Primary Dependencies**: Ghidra headless, sh-elf-binutils 2.45.1, `mwshc` 2.4 + wibo 1.2.0
(hors dépôt), newserv local (décodeur `decrypt-dcv2-executable`, notes, formats)

**Storage**: fichiers texte versionnés (`symbols/`, `tests/mwshc/`) ; artefacts dans `build/`

**Testing**: `tools/run_proofs.sh`, `check_globals.py`, échantillon `--sample`, double reconstruction

**Target Platform**: Linux (Arch), 20 cœurs

**Project Type**: pipeline d'analyse (CLI)

**Performance Goals**: pipeline complet ≤ 45 min ; suite de preuves ≤ 2 min

**Constraints**: un écrivain par projet Ghidra ; aucun binaire propriétaire versionné ;
documentation en français ; code du projet PAL non réutilisé (pas de licence)

**Scale/Scope**: 9 420 fonctions anonymes, environ 8 500 chaînes ASCII, 914 constructeurs,
23 dumps

## Constitution Check

| Principe | Application | Statut |
|---|---|---|
| I. Reproductibilité | Chaque chantier a un script branché dans `rebuild.sh`. L'image disque est reconstructible par commande | ✅ |
| II. Traçabilité | `source`, `provenance` et `confidence` sur chaque entrée ([contrat](contracts/files.md)) | ✅ |
| III. Vérification empirique | Échantillon relu (SC-003), globales confrontées aux dumps, preuves à l'octet avec contre-épreuve | ✅ |
| IV. Noms établis | Règles 1 à 4 de la phase 2 reconduites | ✅ |
| V. Documentation | `docs/12` (noms de fonctions) à `docs/15` (image disque) et journal | ✅ |
| VI. Commits | Un commit par chantier intégré, avec effet mesuré ; chemins explicites seulement | ✅ |

## Project Structure

```text
tools/
├── name_functions.py              # chantier 1 → symbols/function-names.csv
├── check_globals.py               # chantier 2 → valide symbols/globals.csv
├── run_proofs.sh                  # chantier 3
├── decode_disc_image.*            # chantier 4
└── ghidra/
    ├── ApplyFunctionNames.java    # chantier 1 (ou réutiliser ApplyMethodNames.java si compatible)
    └── ApplyGlobals.java          # chantier 2
symbols/
├── function-names.csv, globals.csv, image-sources.md
tests/mwshc/*.cpp                  # chantier 3
docs/12-function-names.md, 13-globals.md, 14-proofs.md, 15-disc-image.md
```

**Structure Decision** : même organisation qu'en phase 2. Fichiers disjoints par chantier ;
`tools/rebuild.sh`, `README.md` et `docs/journal.md` sont réservés à l'agent principal.

## Orchestration

1. Copies Ghidra `build/ghidra-p3-{1,2,3,4}` depuis `build/ghidra` (état fin de phase 2).
2. Quatre sous-agents en parallèle, sans commit.
3. Intégration séquentielle : globales → noms de fonctions → mises à jour de confiance (preuves)
   → option d'image source. Reconstruction, mesure, un commit par chantier.
4. Double reconstruction (SC-007), bilan dans le README et le journal.

## Complexity Tracking

Aucune violation à justifier.
