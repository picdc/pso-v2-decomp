# Feature Specification: Phase 82 — Hitachi SHC, et grosses fonctions mwshc

**Feature Branch**: `081-shc-1`

**Created**: 2026-11-29

**Status**: Ready (phase 81 close)

**Input**: enchaînement des phases ; l'utilisateur autorise le téléchargement de SHC (journal du
2026-11-29).

## Contexte (fin de phase 81)

- recompilation : 13 164 fonctions du jeu, 79,72 %, 1 010 unités ([184]).
- Le gisement mwshc des petites fonctions s'épuise (19,7 k jetons par fonction en phase 81).
- ~1 100 fonctions sont dans des îlots compilés par SHC (`access_ppp_tcp`, `dricas_auth`,
  `hitachi_libc`, `shc_misc_*`). SHC 5.0r10 à 5.1r13 est dans `tools/external/shc/`.

## User Stories

1. **US1 — Outillage SHC (P1)** : `tools/shc.sh` (sous `wibo`) ; annotation
   `// @compiler shc-5.1r13` (ou autre version) reconnue par `tools/run_proofs.sh` et
   `tools/mw_compare.py` ; objet comparable à l'image (ELF par les outils Hitachi, ou listing
   `-show=object`) ; relocations vérifiées comme pour mwshc ; une contre-épreuve. La suite
   mwshc reste identique.
2. **US2 — Calibrage SHC (P1)** : version et options qui reproduisent à l'octet des fonctions
   d'îlots déjà nommées (`hitachi_libc`, `shc_misc_*`, fonctions du SDK de docs/45 P1.11) ;
   premières preuves SHC.
3. **US3 — Grosses fonctions mwshc (P2)** : fonctions de plus de 300 octets jamais tentées des
   unités ouvertes.

## Success Criteria

- **SC-001** : ≥ 80,5 % des octets recompilés ; preuves et `check_proofs_symbols` verts.
- **SC-002** : au moins 10 fonctions d'îlots SHC prouvées à l'octet, version et options notées.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : usage par sous-agent relevé dans [185].
