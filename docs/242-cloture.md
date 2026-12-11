# 242 — Phase 139 : clôture

_Chantier de `specs/138-cloture/`. Quatre sous-agents (trois Opus, un Sonnet), fichiers disjoints.
2026-12-11. Dernière phase de l'enchaînement : la suite se fait à la demande de l'utilisateur._

## Bilan

| Critère | Visé | Obtenu |
|---|---|---|
| SC-001 symboles | 0 contradiction, 0 échec, point fixe ; `arch_check` 0 erreur | 0 contradiction ; 1 427 preuves, 0 échec ; point fixe à la passe 1 (md5 `3c820e1a…`, rc=0) ; `arch_check` 0 erreur sur 20 docs |
| SC-002 relecture de `docs/arch/` | taux d'erreur mesuré, erreurs corrigées | 60 tirages : 53 justes, 6 imprécis, 1 faux (1,7 % faux ; 11,7 % avec les imprécis) ; tout corrigé |
| SC-003 reproductibilité | clone neuf identique | identique (baserom sha1 attendu, 1 427/1 427 preuves, `rebuild.sh` rc 0 en 21 min, `symbols/` et exports identiques au commit) |
| SC-004 reprise | bilan et point de reprise | `docs/243-bilan-projet.md` ; « Point de reprise » de CLAUDE.md condensé |

## Par lot

| Lot | Document | Résultat |
|---|---|---|
| 1 | [242-lot1](242-cloture-lot1.md) | 10 noms de vtable corrigés (`symbols/vtable-class-fixes.csv`, lu par `tools/find_vtables.py`) ; colonne `item` de `proofs.csv` alignée (1 852 lignes) ; champs de `TQuestThread` ; 12 globales nouvelles (tables nommées) ; `text_escape_value_table` déplacée en 8C290020 ; deux propositions réfutées |
| 2 | [242-lot2](242-cloture-lot2.md) | relecture contradictoire de 60 affirmations de `docs/arch/` ; exemple de patch de 41 refait à l'identique ; ABI de 40 conforme à docs/45 |
| 3 | [242-lot3](242-cloture-lot3.md) | reconstruction depuis un clone neuf : identique ; commande de construction de `cw_plugin_host` notée dans CLAUDE.md |
| 4 | [243](243-bilan-projet.md) | bilan du projet ; point de reprise condensé |

## Décisions

- `symbols/classes.csv` reste l'observation brute des dumps ; `symbols/vtables.csv` suit
  `symbols/vtable-class-fixes.csv` (contrôlé contre `class-hierarchy.csv`). Les 989 vtables sans nom
  restent sans nom (sinon ~27 000 lignes de `build/decomp` changent pour un nom de position).
- `pso_gc_match.py` lit l'étiquette « dumps » dans `classes.csv` : une correction manuelle ne devient pas
  « certain ».
- La borne de fin de `game_text` (8C26C140) reste : partagée par une vingtaine d'outils ; la note dit que
  le délai et le pool du dernier `rts` débordent.
- Taille de 8C048F80 (4 668 octets) gardée : `functions.csv` compte le code atteint, la preuve compte aussi
  pools et tables de saut.
- Slots 45, 48, 49 de `TObjAction` : noms de `symbols/` gardés (`update_*`) ; les déclarations `is_*` de
  `tests/mwshc/units/TObjEneBm3FlyNest.cpp` sont locales et sans effet sur les octets.

## Contrôles

- Passes : point fixe à la passe 1 ; 0 contradiction ; types de retour : 0 changé.
- `build/decomp` : seuls les commentaires de classe des méthodes des 10 vtables renommées changent.
- Comptes (`tools/coverage.py --no-append`) inchangés : 20 087 fonctions ; jeu 13 886 ; 1 174 unités ;
  SHC 1 157/1 188 ; `sdk_matched` 4 756/4 924 ; `sdk_equiv` 12 ; `sdk_src` 137 ; vtables nommées 1 138/1 147
  (compte de `classes.csv`, inchangé). Globales : 6 014 lignes (+12).

## Restes signalés, non traités

- Le fichier de preuve `tests/mwshc/units/THunterGuildSeqOnlineTask_8C052214.cpp` garde l'ancien nom.
- 8C174820, 8C174B68, 8C174B8C portent le préfixe `TQuestThread_` alors que `this` est une fenêtre.
- `coverage.py` sans `--no-append` réécrit les anciennes lignes de `coverage-history.csv` (virgules de
  remplissage) : seul écart d'un clone neuf après `rebuild.sh`.
- SHC et MACH : non testé (MACL conservé, docs/arch/41-patch-recette.md §7).
