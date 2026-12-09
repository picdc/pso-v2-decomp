# Feature Specification: Phase 131 — `near` du jeu, lectures `(void)` des constructeurs, SHC, données de NETSDK104

**Feature Branch**: `130-near-12`

**Created**: 2026-12-09

**Status**: Ready (phase 130 close)

**Input**: docs/234. Jeu : 41 `near`, aucune baisse en phase 130 ; `PcWarp` explique une moitié
de l'écart des constructeurs de `TObjPlayerBase` (P8.2920). 60 artifices restent, dont les lectures
`(void)` de 16 constructeurs d'ennemis. SHC : 29 non prouvées. NETSDK104 : 66 symboles de données
placés sans ligne de `globals.csv`.

## Décisions du coordinateur (phase 130)

- `ssl2_write_record` : copies chaînées `k2 = keylen; kl = k2;` acceptées (même sens).
- `&n;` et `&v;` retirés : acceptés.
- `ssl_read_data` : forme à deux copies simples (`t0 = s->nread`, `u = len`) acceptée (copies dans
  des locales, même sens). À verser au lot 4.
- `ppp_is_abort` : pas de masque de numéros de ligne dans `mw_compare.py`. Reste `near`.
- Noms de bibliothèque NETSDK104 pour les 242 fonctions : appliqués (phase 130).

## User Stories

1. **US1 (P1)** : `near` du jeu jamais revues en phase 130 (lot 1).
2. **US2 (P1)** : `near` du jeu revues en phase 130 : `PcWarp`, autres compilateurs, fonctions
   sœurs prouvées (lot 2).
3. **US3 (P1)** : lectures `(void)` des constructeurs et autres artifices restants (lot 3) : aide en
   ligne de la classe de base, constructeur en ligne d'un membre, ordre des membres.
4. **US4 (P2)** : SHC restantes (lot 4).
5. **US5 (P2)** : données et bornes (lot 5) : 66 symboles NETSDK104, `pCallbackTx`, BSG de
   `roc_k56`, bornes `certain` de 8C3C1400 et 8C3C14E0, restes de `sdk_text`.

## Success Criteria

- **SC-001** : fonctions prouvées ou artifices en baisse, sinon impasses documentées ; 0 échec,
  0 contradiction ; point fixe.
- **SC-002** : bilan dans [235].
