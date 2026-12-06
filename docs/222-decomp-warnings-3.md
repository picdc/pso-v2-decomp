# 222 — Avertissements du décompilateur, fin (phase 118)

_Chantier de `specs/117-decomp-warnings-3/`. Restes de docs/221. Un sous-agent Opus outilleur ;
l'agent principal intègre. 2026-12-06._

## Bilan

- **Délai de code mort de pile par fonction** : `symbols/deadcode-delays.csv` (37 lignes,
  `tools/deadcode_delays.py --check`), appliqué par `DeadcodeDelays.java` (un décompilateur par jeu de
  délais) dans l'export et les scripts qui décompilent. 12 fonctions au C plus juste (relues une à
  une), 25 au C identique dont un avertissement disparaît. Un délai global est exclu : à 4, 2 555
  fonctions changent.
- **8C3DE7A6 `atcom_cmd_answer`** : nouveau début (ligne MANUAL de `function_bounds.py`, nom dans
  `sdk-analysis-names.csv`). 20 031 fonctions.
- **« Read-only address is written »** 5 → 2 : mots de pool écrits par leur propre code (`mova`,
  stubs d'interruption) ajoutés à `data-writes.csv`. Les 2 restes sont des artefacts du mode SZ.
- **Avertissements** : Heritage pile 32 → 2, Exceeded 22 → 3, Restarted stack 91 → 59.
- **Mesure** : jeu 98,30 % ; SHC 1 041/1 174, 73,87 %. 0 recul de type de retour, 0 contradiction,
  0 échec, contrôles verts. Point fixe dès la passe 1 dans le dépôt principal (`78e7586a`).

## Lot

| Lot | Document | Patterns | Appels | Durée |
|---|---|---|---:|---:|
| 1 (outillage) | [222-lot1](222-decomp-warnings-3-lot1.md) | P1.37 à P1.40 | 221 | 88 min |

## Points tranchés à l'intégration

- **Lignes `avertissement`** (C identique, avertissement levé) : gardées, la sortie est plus propre.

## Restes

- Heritage pile : 8C3B1068 (`fschg` au milieu), 8C3CC2B4. Exceeded : 8C06C5D8, 8C06E1EC, 8C24154C.
- `atcom_cmd_answer` recopie le corps de la fonction suivante (`bra` lu comme saut).
- La piste des avertissements est close ; la phase 119 revient aux `near` SHC.
