# Feature Specification: Phase 96 — déblocages ciblés (suite)

**Feature Branch**: `095-unblock-2`

**Created**: 2026-12-03

**Status**: Ready (phase 95 close)

**Input**: choix de l'utilisateur après la phase 94 : « déblocages ciblés ». Suite des pistes
ouvertes par la phase 95.

## Contexte (fin de phase 95)

- Recompilation : 13 396 fonctions du jeu, 87,80 %, 1 014 unités ([198]).
- Îlots SHC : 692/1 153 fonctions, 36,73 % des octets.
- Phase 95 : `-size` par objet (P9.540) a levé 11 fonctions de l'objet X.509 ; une `near` de
  taille juste replace les fonctions suivantes ; en mwshc, des formes nouvelles (accesseurs
  inline P8.168, `void *` recopié P8.1981, `for (long k …)` P8.1963, aide inline P8.1942,
  variables mortes P8.1980) se transposent d'une unité à l'autre.

## User Stories

1. **US1 — `dricas_auth` (P1, lot 1)** : options par objet (`-size`, `-macsave=0`, `-speed`)
   sur tous les fichiers `dricas_*.c` qui gardent des `near` ; `x509_parse_attribute`.
2. **US2 — ASK et PPP (P1, lot 2)** : `ask_match_attached_chain` 8C1FA160 (470 contre 444,
   placerait `ask_match_affix_table`) ; mêmes options sur les fichiers d'`access_ppp_tcp` qui
   gardent des `near`.
3. **US3 — mwshc (P1, lot 3)** : balayage des formes des phases 94 et 95 sur les `near` du jeu où
   elles s'appliquent (modèles lus par `entry[k]`, paramètres `void *` de gestionnaires, boucles
   d'indice `int`, expressions flottantes répétées), quel que soit l'écart.

## Success Criteria

- **SC-001** : ≥ 87,9 % des octets du jeu ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 37,5 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [199] (fonctions et jetons par lot).
