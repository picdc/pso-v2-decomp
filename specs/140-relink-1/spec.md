# Phase 141 — Relink A complet (banc d'essai à sha1 identique)

Demande de l'utilisateur (2026-12-12) : « Relink et export ghidra ». Étude :
`../pso-v2-ep2/docs/04-edition-des-liens.md` (stratégie A, étape 2 du plan). L'export Ghidra du DOL GC
se fait en parallèle dans `../pso-v2-ep2` (chantier M1), hors de ce dépôt.

## But

Produire `DP_ADDRESS.JPN` décodé (`build/disc/dp_address.dec`, sha1
`cf11fa9ec31cd363cb47f11c0bb62f084fa4ce19`) par une **édition des liens** depuis les sources du dépôt :
objets compilés là où une source exacte existe, morceaux de l'image ailleurs.

## Critères

- `tools/relink.sh` (ou `.py`) depuis un dépôt propre avec `tools/external` : sortie au sha1 de
  `dp_address.dec`.
- Objets compilés : preuves mwshc (`matched`), îlots SHC (`shc_matched`), bibliothèques (`sdk_matched`,
  `sdk_src`). Morceaux de l'image : `near`, assembleur écrit à la main, `FUN_`, données.
- Inventaire chiffré : octets venant d'objets, octets venant de l'image (par catégorie).
- Les 27 conflits de noms globaux et l'addend des `R_SH_DIR32` réglés dans l'outil, sans toucher aux
  preuves.
- Aucun binaire versionné : les morceaux de l'image sont tirés de `build/baserom.bin` à la construction.
- Doc `docs/246-relink-1.md` ; README, journal, CLAUDE.md.
