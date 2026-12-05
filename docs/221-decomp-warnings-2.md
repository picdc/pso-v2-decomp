# 221 — Avertissements du décompilateur, suite (phase 117)

_Chantier de `specs/116-decomp-warnings-2/`. Restes de docs/220. Un sous-agent Opus outilleur ;
l'agent principal intègre. 2026-12-05 et 2026-12-06._

## Bilan

- **Attentes actives** : 160 boucles sans sortie dans le C, 156 vraies. Les 4 fausses attendent un
  compteur de vblank (`kmi_vblank_count`, écrit par le gestionnaire d'interruption) ou un registre
  MMIO (TCR1). `tools/volatile_vars.py` → `symbols/volatile.csv` (1 ligne, `--check`) ;
  `ApplyMutability.java volatile` marque aussi `VOLATILE` les 266 registres MMIO que `DreamcastRE`
  marquait `CONSTANT`. Conforme à la règle du projet sur `volatile` (matériel, interruption).
- **Bruit `shld`/`shad`/`div1`** : 995 blocs « unreachable » retirés, vérifiés par instruction ; aucun
  C ne change. Restent 562 blocs (1 692 avant).
- **`_quick_mvn`** : table chargée par littéral lue (`jump_tables.py`), `switch` exact de 17 cas.
  Quatre `jmp` vers l'intérieur d'une fonction deviennent des appels.
- **Délai de code mort `ram` à 3** (`SetDeadcodeDelay.java`, en mémoire seulement) : corrige des
  lectures avant écriture (`njSetCamera`, `mpdrv_init`) et une écriture perdue (8C3C8F20).
  « Restarted ram » 17 → 0.
- **Types** : `CONCAT31` de 8C35B7EA et 8C35B802 levé (retours `s8`, `s16`). Aucun recul de type de
  retour sur tout `build/decomp`.
- **Effet** : 63 fonctions changent de C. Échantillon de 20 (graine 2026) : 7 plus justes,
  13 neutres, 0 moins juste.
- **Mesure** : 20 030 fonctions ; jeu 98,30 % ; SHC 1 041/1 174, 73,87 % (73,91 avant : `_quick_mvn`,
  non prouvée, grandit avec ses cas). 0 contradiction, 0 échec, contrôles verts. Point fixe dès la
  passe 1 dans le dépôt principal (`315fc450`).

## Lot

| Lot | Document | Patterns | Appels | Durée |
|---|---|---|---:|---:|
| 1 (outillage) | [221-lot1](221-decomp-warnings-2-lot1.md) | P1.31 à P1.36 | 194 | 78 min |

## Points tranchés à l'intégration

- **Délai de code mort de pile à 3** (« Exceeded » 22 → 3) : non retenu. L'effet est mêlé sur 37
  fonctions (gains et reculs). Le réglage tient en une ligne (`ram 3 stack 3`) si l'on y revient.
- **`kmi_vblank_count` lu à chaque tour** : c'est le sens de `volatile`, accepté.

## Restes

- 8C3DE7A6 : entrée de fonction probable (après un `rts`, cible de queue de `FUN_8c3e1462`).
- 5 « Read-only is written » dans `sdk_text` ; 2 « Heritage ram » (C juste) ; « Heritage pile » 32 ;
  « Exceeded » 22 ; tables `evn`/`odd` partagées sans borne (vrais appels de queue).
